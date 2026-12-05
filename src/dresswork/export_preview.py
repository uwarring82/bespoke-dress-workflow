"""Standalone preview.html (three.js inlined, works offline) and OBJ export."""

from __future__ import annotations

import base64
import json
from pathlib import Path

import numpy as np

from .model3d import Mesh

REPO_ROOT = Path(__file__).resolve().parents[2]
THREE_JS = REPO_ROOT / "viewer" / "vendor" / "three-0.160.0.min.js"
TEMPLATE = REPO_ROOT / "viewer" / "preview_template.html"


def _b64(arr: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(arr).tobytes()).decode("ascii")


def mesh_payload(meshes: list[Mesh]) -> list[dict]:
    out = []
    for m in meshes:
        pos = m.positions.astype("<f4")
        out.append({
            "name": m.name,
            "color": m.color,
            "opacity": m.opacity,
            "roughness": m.roughness,
            "positions_f32": _b64(np.round(pos, 3).astype("<f4")),
            "indices_u32": _b64(m.faces.astype("<u4")),
        })
    return out


def render_html(meshes: list[Mesh], meta: dict) -> str:
    template = TEMPLATE.read_text(encoding="utf-8")
    three = THREE_JS.read_text(encoding="utf-8")
    data = {"meta": meta, "meshes": mesh_payload(meshes)}
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    payload = payload.replace("</", "<\\/")
    return (template
            .replace("/*__THREE__*/", three)
            .replace('"__DATA__"', payload)
            .replace("__TITLE__", meta["title"]))


def write_obj(meshes: list[Mesh], path: Path) -> None:
    """Wavefront OBJ (cm, y up) with one object per mesh — input for the Blender stage."""
    lines = ["# dresswork preview geometry, units: cm, +Y up, +Z front"]
    offset = 1
    for m in meshes:
        lines.append(f"o {m.name}")
        lines += [f"v {x:.3f} {y:.3f} {z:.3f}" for x, y, z in m.positions]
        lines += [f"f {a + offset} {b + offset} {c + offset}" for a, b, c in m.faces]
        offset += len(m.positions)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
