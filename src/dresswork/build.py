"""End-to-end build: specs -> pattern, preview, OBJ, tech pack, manifest.

All outputs except manifest.json are deterministic functions of the inputs and
the code version, so two builds of the same commit produce identical files.
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import __version__, export_preview, export_svg, measurements, model3d, spec, techpack
from .pattern import draft
from .pattern.layout import estimate

OUTPUTS = {
    "pattern": "pattern.svg",
    "preview": "preview.html",
    "geometry": "model.obj",
    "techpack": "techpack.md",
    "summary": "summary.json",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_commit(cwd: Path) -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "--short=12", "HEAD"], cwd=cwd,
                             capture_output=True, text=True, check=True)
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=cwd,
                               capture_output=True, text=True, check=True).stdout.strip()
        return out.stdout.strip() + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return None


def build(design_path: str | Path, measurements_path: str | Path, out_dir: str | Path,
          fabric_path: str | Path | None = None) -> dict:
    design_path, measurements_path = Path(design_path), Path(measurements_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    m = measurements.load(measurements_path)
    d = spec.load_design(design_path, fabric_path)
    fabric_file = Path(fabric_path) if fabric_path else (design_path.parent / _fabric_ref(design_path))

    inputs = {"design": design_path, "measurements": measurements_path, "fabric": fabric_file}
    input_hashes = {k: sha256(v) for k, v in inputs.items()}
    build_id = hashlib.sha256(
        ("|".join(input_hashes[k] for k in sorted(input_hashes)) + "|" + __version__).encode()
    ).hexdigest()[:12]

    pattern = draft(m, d)
    layout = estimate(pattern.pieces, d.fabric.width_cm, d.seam_allowance)
    header = f"{d.name} · {m.label} · build {build_id}"

    (out / OUTPUTS["pattern"]).write_text(export_svg.render(pattern, header), encoding="utf-8")

    meshes, info = model3d.build(pattern)
    L = info["levels_cm"]
    meta = {
        "title": d.title,
        "subtitle": f"Vorab-Render · Maßsatz {m.label}",
        "fabric_color": d.fabric.color,
        "facts": [
            ["Stoff", f"{d.fabric.name}, {d.fabric.weight_gsm:g} g/m²"],
            ["Rock", techpack.skirt_label(pattern)],
            ["Länge", f"{d.skirt.length:g} cm ab Taille"],
            ["Ausschnitt", techpack.NECKLINE_DE[d.bodice.neckline.style]],
            ["Zugaben", f"Brust +{d.bodice.ease_bust:g} · Taille +{d.bodice.ease_waist:g} · Hüfte +{d.skirt.ease_hip:g} cm"],
        ],
        "footer": f"dresswork {__version__} · build {build_id} · Vorschau, keine Stoffsimulation",
        "target_y": round((info["hem_height_cm"] + L["neck_top"]) / 2, 1),
        "distance": 420,
    }
    (out / OUTPUTS["preview"]).write_text(export_preview.render_html(meshes, meta), encoding="utf-8")
    export_preview.write_obj(meshes, out / OUTPUTS["geometry"])

    files = {k: v for k, v in OUTPUTS.items()}
    (out / OUTPUTS["techpack"]).write_text(techpack.render(pattern, layout, build_id, files), encoding="utf-8")

    summary = {
        "build_id": build_id,
        "design": d.name,
        "measurements_label": m.label,
        "checks_ok": bool(pattern.ok),
        "checks": [{"name": c.name, "a": round(c.a, 3), "b": round(c.b, 3), "ok": c.ok} for c in pattern.checks],
        "fabric_m": layout.length_m_rounded,
        "fabric": {"name": d.fabric.name, "stiffness": d.fabric.stiffness,
                   "weight_gsm": d.fabric.weight_gsm, "width_cm": d.fabric.width_cm},
        "pieces": [{"key": p.key, "cut": p.cut,
                    "seams_cm": {s.name: round(s.length, 2) for s in p.segments}} for p in pattern.pieces],
        "model": info,
    }
    (out / OUTPUTS["summary"]).write_text(json.dumps(summary, indent=2, ensure_ascii=False, sort_keys=True),
                                          encoding="utf-8")

    manifest = {
        "build_id": build_id,
        "dresswork_version": __version__,
        "git_commit": git_commit(Path(__file__).resolve().parent),
        "built_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "inputs": {k: {"path": str(v), "sha256": input_hashes[k]} for k, v in inputs.items()},
        "outputs": {name: sha256(out / name) for name in OUTPUTS.values()},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return {"out": str(out), "build_id": build_id, "checks_ok": bool(pattern.ok), "summary": summary}


def _fabric_ref(design_path: Path) -> str:
    import yaml
    with open(design_path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)["fabric"]
