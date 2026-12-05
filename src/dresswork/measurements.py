"""Body measurements: loading, garment-based estimation, validation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path

import numpy as np
import yaml


class MeasurementError(ValueError):
    """Raised when measurements are missing or implausible."""


@dataclass(frozen=True)
class Measurements:
    label: str
    height: float
    bust: float
    waist: float
    hip: float
    neck: float
    back_length: float
    front_length: float
    shoulder_length: float
    back_width: float
    chest_width: float
    bust_point_distance: float
    bust_depth: float
    waist_to_hip: float
    waist_to_knee: float

    def as_dict(self) -> dict:
        return asdict(self)


NUMERIC_FIELDS = [f.name for f in fields(Measurements) if f.name != "label"]

# German labels, used in the tech pack.
LABELS_DE = {
    "height": "Körpergröße",
    "bust": "Brustumfang",
    "waist": "Taillenumfang",
    "hip": "Hüftumfang",
    "neck": "Halsumfang",
    "back_length": "Rückenlänge",
    "front_length": "Vordere Länge",
    "shoulder_length": "Schulterlänge",
    "back_width": "Rückenbreite",
    "chest_width": "Brustbreite",
    "bust_point_distance": "Brustpunktabstand",
    "bust_depth": "Brusttiefe",
    "waist_to_hip": "Hüfttiefe",
    "waist_to_knee": "Knielänge ab Taille",
}

# Plausible adult ranges [cm]. Outside these we refuse to draft.
PLAUSIBLE = {
    "height": (140, 200),
    "bust": (70, 140),
    "waist": (52, 130),
    "hip": (78, 150),
    "neck": (28, 46),
    "back_length": (35, 48),
    "front_length": (38, 56),
    "shoulder_length": (9, 16),
    "back_width": (28, 46),
    "chest_width": (26, 44),
    "bust_point_distance": (14, 28),
    "bust_depth": (20, 36),
    "waist_to_hip": (15, 26),
    "waist_to_knee": (50, 70),
}

# Approximate German women's size table (orientation values, not a standard).
# Columns follow NUMERIC_FIELDS order except height, which is held fixed.
_SIZE_TABLE_FIELDS = [
    "bust", "waist", "hip", "neck", "back_length", "front_length", "shoulder_length",
    "back_width", "chest_width", "bust_point_distance", "bust_depth", "waist_to_hip",
    "waist_to_knee",
]
_SIZE_TABLE = np.array([
    # bust waist hip  neck  bl    fl    sl    bw    cw    bpd   bd    wh    wk
    [80,  64,  90,  34.0, 41.0, 43.5, 12.0, 32.5, 30.5, 18.0, 24.5, 20.0, 58.0],  # 34
    [84,  68,  94,  34.5, 41.3, 44.2, 12.2, 33.5, 31.5, 18.6, 25.2, 20.3, 58.0],  # 36
    [88,  72,  97,  35.0, 41.5, 45.0, 12.4, 34.5, 32.5, 19.2, 26.0, 20.6, 58.5],  # 38
    [92,  76, 100,  35.5, 41.8, 45.8, 12.6, 35.5, 33.5, 19.8, 26.8, 20.9, 58.5],  # 40
    [96,  80, 103,  36.5, 42.0, 46.6, 12.8, 36.5, 34.5, 20.4, 27.6, 21.2, 59.0],  # 42
    [100, 84, 106,  37.0, 42.3, 47.4, 13.0, 37.5, 35.5, 21.0, 28.4, 21.5, 59.0],  # 44
    [104, 88, 109,  37.5, 42.5, 48.2, 13.2, 38.5, 36.5, 21.6, 29.2, 21.8, 59.5],  # 46
])

# Ease typically built into ready-to-wear garments, subtracted in garment mode.
GARMENT_EASE = {
    "fitted": {"bust": 6.0, "waist": 3.0, "hip": 5.0},
    "regular": {"bust": 10.0, "waist": 8.0, "hip": 8.0},
}


def size_table_estimate(bust: float) -> dict:
    """Interpolate the approximate size table at a given bust girth."""
    col = _SIZE_TABLE[:, 0]
    return {
        name: float(np.interp(bust, col, _SIZE_TABLE[:, i]))
        for i, name in enumerate(_SIZE_TABLE_FIELDS)
    }


def validate(m: Measurements) -> list[str]:
    """Return a list of problems (empty if plausible and self-consistent)."""
    problems = []
    for name in NUMERIC_FIELDS:
        v = getattr(m, name)
        lo, hi = PLAUSIBLE[name]
        if not (lo <= v <= hi):
            problems.append(f"{name}={v} outside plausible range [{lo}, {hi}]")
    if m.waist >= m.bust:
        problems.append("waist must be smaller than bust for a fitted bodice")
    if m.waist >= m.hip:
        problems.append("waist must be smaller than hip")
    if m.chest_width >= m.bust / 2:
        problems.append("chest_width must be smaller than half the bust")
    if m.back_width >= m.bust / 2:
        problems.append("back_width must be smaller than half the bust")
    half_bp = m.bust_point_distance / 2
    if m.bust_depth <= half_bp:
        problems.append("bust_depth too small for the bust point distance")
    return problems


def _apply_adjustments(values: dict, adjustments: dict | None) -> dict:
    out = dict(values)
    for key, delta in (adjustments or {}).items():
        if key not in NUMERIC_FIELDS:
            raise MeasurementError(f"unknown adjustment key: {key}")
        out[key] = float(out[key]) + float(delta)
    return out


def from_dict(data: dict) -> Measurements:
    """Build measurements from a parsed YAML document (schema v1)."""
    if data.get("schema") != "dresswork/measurements/v1":
        raise MeasurementError("expected schema: dresswork/measurements/v1")
    if data.get("units", "cm") != "cm":
        raise MeasurementError("only cm are supported")
    label = str(data.get("label", "unnamed"))
    mode = data.get("mode", "body")

    if mode == "body":
        body = data.get("body") or {}
        missing = [k for k in NUMERIC_FIELDS if k not in body]
        if missing:
            raise MeasurementError(f"missing body measurements: {', '.join(missing)}")
        values = {k: float(body[k]) for k in NUMERIC_FIELDS}
    elif mode == "garment":
        g = dict(data.get("garment") or {})
        fit = g.pop("fit", "fitted")
        if fit not in GARMENT_EASE:
            raise MeasurementError(f"unknown garment fit: {fit}")
        for k in ("bust", "waist", "hip"):
            if k not in g:
                raise MeasurementError(f"garment mode needs garment.{k}")
        ease = GARMENT_EASE[fit]
        body_bust = float(g["bust"]) - ease["bust"]
        values = size_table_estimate(body_bust)
        values["height"] = 168.0
        values["bust"] = body_bust
        values["waist"] = float(g["waist"]) - ease["waist"]
        values["hip"] = float(g["hip"]) - ease["hip"]
        for k, v in g.items():
            if k in ("bust", "waist", "hip"):
                continue
            if k not in NUMERIC_FIELDS:
                raise MeasurementError(f"unknown garment key: {k}")
            values[k] = float(v)
        for k, v in (data.get("overrides") or {}).items():
            if k not in NUMERIC_FIELDS:
                raise MeasurementError(f"unknown override key: {k}")
            values[k] = float(v)
    else:
        raise MeasurementError(f"unknown mode: {mode}")

    values = _apply_adjustments(values, data.get("adjustments"))
    m = Measurements(label=label, **values)
    problems = validate(m)
    if problems:
        raise MeasurementError("implausible measurements:\n  - " + "\n  - ".join(problems))
    return m


def load(path: str | Path) -> Measurements:
    with open(path, encoding="utf-8") as fh:
        return from_dict(yaml.safe_load(fh))


def with_changes(m: Measurements, **changes) -> Measurements:
    return replace(m, **changes)
