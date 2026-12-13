"""Geometry + defaults for the browser configurator, one JSON file per design.

    python tools/export_configurator.py [--measurements specs/measurements/example-size-38.yaml]
    -> site/data/<design>.json, site/vendor/three.min.js, site/konfigurator.html

Binary arrays are base64 (little endian): positions float32, normals int8
(x127), uv float32 (cm), indices uint16 or uint32.
"""

from __future__ import annotations

import argparse
import base64
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dresswork import measurements, model3d, spec  # noqa: E402
from dresswork.pattern import draft  # noqa: E402

DESIGNS = {"new-look": ("Modell A", "New-Look"), "etui": ("Modell B", "Etui")}


def b64(a: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode("ascii")


def pack(mesh: model3d.Mesh) -> dict:
    n = len(mesh.positions)
    idx_dtype = "<u2" if n < 65536 else "<u4"
    out = {
        "p": b64(np.round(mesh.positions, 3).astype("<f4")),
        "i": b64(mesh.faces.astype(idx_dtype)),
        "i32": idx_dtype == "<u4",
        "count": n,
    }
    if mesh.normals is not None:
        out["n"] = b64(np.clip(np.round(mesh.normals * 127), -127, 127).astype("i1"))
    if mesh.uv is not None:
        out["uv"] = b64(np.round(mesh.uv, 3).astype("<f4"))
    return out


def export(design_key: str, m: measurements.Measurements) -> dict:
    d = spec.load_design(ROOT / "specs" / "designs" / f"{design_key}.yaml")
    p = draft(m, d)
    body = model3d.Body(m)
    dress = model3d.Dress(p, body)
    form, stand = model3d.body_mesh(body)
    dm = model3d.dress_mesh(dress)
    belt = model3d.belt_mesh(dress, width=d.belt.width if d.belt else 3.5)
    loops = model3d.boundary_loops(dm, body.L.waist + 2.0)
    label, short = DESIGNS[design_key]
    sheen = "satin" in d.fabric.name.lower()
    return {
        "design": design_key,
        "label": label,
        "short": short,
        "title": d.title,
        "measurements_label": m.label,
        "levels": {k: round(v, 2) for k, v in body.L.__dict__.items()},
        "hem_h": round(dress.hem_h, 2),
        "halfwidth": round(max(dress.R_hem * (1 + dress.A_hem), m.hip / (2 * np.pi) * 1.15) + 4, 1),
        "neck": {"front_depth": d.bodice.neckline.front_depth, "back_depth": d.bodice.neckline.back_depth},
        "skirt": {"style": d.skirt.style, "length": d.skirt.length, "petticoat": d.skirt.petticoat},
        "fabric": {"name": d.fabric.name, "composition": d.fabric.composition,
                   "weight_gsm": d.fabric.weight_gsm, "stiffness": d.fabric.stiffness, "sheen": sheen},
        "defaults": {
            "kleid": d.fabric.color,
            "guertel": d.belt.color if d.belt else "#1a1a1a",
            "schleife": d.belt.color if d.belt else "#1a1a1a",
            "paspel": "#f1e9d8",
            "garn": "#a8874e",
            "guertel_an": d.belt is not None,
            "schleife_an": False,
            "paspel_an": False,
        },
        "meshes": {"form": pack(form), "stand": pack(stand), "dress": pack(dm), "belt": pack(belt)},
        "piping": [b64(np.round(l, 3).astype("<f4")) for l in loops],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--measurements", default=str(ROOT / "specs/measurements/example-size-38.yaml"))
    ap.add_argument("--site", default=str(ROOT / "site"))
    args = ap.parse_args()
    if "private" in Path(args.measurements).parts:
        print("refusing to export private measurements into the site", file=sys.stderr)
        return 1
    m = measurements.load(args.measurements)
    site = Path(args.site)
    (site / "data").mkdir(parents=True, exist_ok=True)
    (site / "vendor").mkdir(parents=True, exist_ok=True)
    for key in DESIGNS:
        data = export(key, m)
        path = site / "data" / f"{key}.json"
        path.write_text(json.dumps(data, separators=(",", ":"), sort_keys=True), encoding="utf-8")
        print(path, f"{path.stat().st_size / 1e6:.2f} MB")
    shutil.copy(ROOT / "viewer" / "vendor" / "three-0.160.0.min.js", site / "vendor" / "three.min.js")
    shutil.copy(ROOT / "viewer" / "configurator.html", site / "konfigurator.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
