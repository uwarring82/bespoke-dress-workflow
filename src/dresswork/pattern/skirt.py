"""Skirt drafts: pencil, circle (fraction of a full circle), gathered.

Waist lengths are taken from the bodice so the waist seam closes exactly:
`front_waist` and `back_waist` are the stitched half-body waist lengths of the
bodice front and back.
"""

from __future__ import annotations

import math

import numpy as np

from ..measurements import Measurements
from ..spec import Design
from .geometry import Dart, P, Piece, Segment, arc, bezier, line

FRONT_DART_LENGTH = 9.0
BACK_DART_LENGTH = 13.0
MAX_SIDE_SHAPING = 3.0
MAX_SINGLE_DART = 3.0


def _pencil_panel(key, name, cut, on_fold, centre_seg, waist_len, hip_half, length,
                  waist_to_hip, taper, dart_x, dart_len, hem_allowance) -> Piece:
    diff = hip_half - waist_len
    side_shape = min(max(diff * 0.5, 0.0), MAX_SIDE_SHAPING)
    dart = diff - side_shape
    w_out = waist_len + dart
    w_side = P(w_out, 0.0)
    h_side = P(hip_half, waist_to_hip)
    hem_side = P(hip_half - taper, length)
    hem_centre = P(0.0, length)
    centre_top = P(0.0, 0.0)
    hip_curve = bezier(w_side, w_side + P(0.6 * (hip_half - w_out), 0.35 * waist_to_hip),
                       h_side - P(0, 0.45 * waist_to_hip), h_side, 20)
    allowance_centre = 0.0 if on_fold else None
    piece = Piece(
        key=key, name=name, cut=cut, placements=1, on_fold=on_fold,
        segments=[
            Segment("waist", line(centre_top, w_side)),
            Segment("side", np.vstack([hip_curve, line(h_side, hem_side)[1:]])),
            Segment("hem", line(hem_side, hem_centre), allowance=hem_allowance),
            Segment(centre_seg, line(hem_centre, centre_top), allowance=allowance_centre),
        ],
        grain=(P(0.35 * hip_half, waist_to_hip + 4), P(0.35 * hip_half, length - 8)),
        marks={"hip_line_side": h_side},
    )
    if dart >= 0.5:
        # Split large intakes into two darts (each <= MAX_SINGLE_DART), 3.5 cm apart.
        count = 1 if dart <= MAX_SINGLE_DART else 2
        each = dart / count
        off = 1.75 + each / 2
        xs = [dart_x] if count == 1 else [dart_x - off, dart_x + off]
        for i, x in enumerate(xs):
            length = dart_len if i == 0 else dart_len - 1.5
            piece.darts.append(Dart(f"{key}_dart{i + 1}", "waist",
                                    apex=P(x, length),
                                    leg_a=P(x - each / 2, 0.0),
                                    leg_b=P(x + each / 2, 0.0)))
    return piece


def draft_pencil(m: Measurements, d: Design, front_waist: float, back_waist: float,
                 front_dart_x: float, back_dart_x: float) -> list[Piece]:
    girth_hip = m.hip + d.skirt.ease_hip
    L = d.skirt.length
    front = _pencil_panel("skirt_front", "Vorderteil Rock", "1× im Stoffbruch", True,
                          "centre_front", front_waist, girth_hip / 4 + 1.0, L,
                          m.waist_to_hip, d.skirt.hem_taper, front_dart_x, FRONT_DART_LENGTH, d.hem_allowance)
    back = _pencil_panel("skirt_back", "Rückenteil Rock", "2× gegengleich (hintere Mitte, Schlitz)",
                         False, "centre_back", back_waist, girth_hip / 4 - 1.0, L,
                         m.waist_to_hip, d.skirt.hem_taper, back_dart_x, BACK_DART_LENGTH, d.hem_allowance)
    return [front, back]


def circle_geometry(waist_girth: float, fullness: float, length: float) -> tuple[float, float]:
    """Inner (waist) radius and outer radius of a circle skirt."""
    r = waist_girth / (2 * math.pi * fullness)
    return r, r + length


def draft_circle(m: Measurements, d: Design, waist_girth: float) -> list[Piece]:
    n = d.skirt.panels
    r, R = circle_geometry(waist_girth, d.skirt.fullness, d.skirt.length)
    theta = 2 * math.pi * d.skirt.fullness / n
    # Panel symmetric about the vertical (grain) axis, apex at origin.
    a0 = math.pi / 2 - theta / 2
    a1 = math.pi / 2 + theta / 2
    inner = arc((0.0, 0.0), r, a0, a1, 40)
    outer = arc((0.0, 0.0), R, a1, a0, 72)
    piece = Piece(
        key="skirt_panel",
        name="Rockbahn (Tellerrock)",
        cut=f"{n}× ({n // 2} Paare), Fadenlauf Bahnmitte" if n % 2 == 0 else f"{n}×",
        placements=math.ceil(n / 2),
        segments=[
            Segment("waist", inner),
            Segment("side_a", line(inner[-1], outer[0])),
            Segment("hem", outer, allowance=d.hem_allowance),
            Segment("side_b", line(outer[-1], inner[0])),
        ],
        grain=(P(0.0, r + 5.0), P(0.0, R - 8.0)),
    )
    return [piece]


def draft_gathered(m: Measurements, d: Design, waist_girth: float) -> list[Piece]:
    n = d.skirt.panels
    width = waist_girth * d.skirt.fullness / n
    L = d.skirt.length
    piece = Piece(
        key="skirt_panel",
        name="Rockbahn (gekräuselt)",
        cut=f"{n}×",
        placements=math.ceil(n / 2),
        segments=[
            Segment("waist", line(P(0, 0), P(width, 0))),
            Segment("side_a", line(P(width, 0), P(width, L))),
            Segment("hem", line(P(width, L), P(0, L)), allowance=d.hem_allowance),
            Segment("side_b", line(P(0, L), P(0, 0))),
        ],
        grain=(P(width / 2, 5.0), P(width / 2, L - 8.0)),
        gather_to={"waist": waist_girth / n},
    )
    return [piece]
