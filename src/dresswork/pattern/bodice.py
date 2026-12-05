"""Fitted bodice block (half body), simplified flat-pattern draft.

This is a transparent, measurement-driven construction meant for preview and
communication with the atelier, not a replacement for a professional drafting
system (Müller & Sohn, Aldrich, …). Every construction rule is written out
below so a tailor can check it.

Coordinates: x from centre back / centre front (x = 0) towards the side seam,
y downwards from the level of the side neck point (y = 0).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..measurements import Measurements
from ..spec import Design
from .geometry import Dart, P, Piece, Segment, bezier, equal_leg_apex, line, unit

BACK_NECK_DEPTH_BLOCK = 2.0   # nape below side neck point
BACK_SHOULDER_DROP = 4.5
FRONT_SHOULDER_DROP = 5.0
SIDE_DART_BELOW_UNDERARM = 6.0
SIDE_DART_STOP_BEFORE_BP = 2.5
WAIST_DART_STOP_BELOW_BP = 2.5
BACK_DART_APEX_BELOW_UNDERARM = 2.0
MIN_DART = 0.5

# Share of the half-body waist suppression (bust/2 - waist/2, with ease)
SUPPRESSION = {"back_side": 0.20, "front_side": 0.20, "back_dart": 0.28, "front_dart": 0.32}


@dataclass(frozen=True)
class BodiceFrame:
    """Key construction values, exposed for the 3D model and the tech pack."""

    girth_bust: float
    girth_waist: float
    half_back: float
    half_front: float
    armhole_depth: float
    neck_width: float
    underarm_y: float
    back_waist_y: float
    front_waist_y: float
    bust_point: np.ndarray
    back_dart_x: float


def armhole_depth(m: Measurements) -> float:
    return m.bust / 10.0 + 10.5


def frame(m: Measurements, d: Design) -> BodiceFrame:
    gb = m.bust + d.bodice.ease_bust
    gw = m.waist + d.bodice.ease_waist
    ad = armhole_depth(m)
    nw = m.neck / 6.0 + 0.5
    bp_x = m.bust_point_distance / 2.0
    bp_y = float(np.sqrt(m.bust_depth**2 - (bp_x - nw) ** 2))
    return BodiceFrame(
        girth_bust=gb,
        girth_waist=gw,
        half_back=gb / 4.0 - 1.0,
        half_front=gb / 4.0 + 1.0,
        armhole_depth=ad,
        neck_width=nw,
        underarm_y=BACK_NECK_DEPTH_BLOCK + ad,
        back_waist_y=BACK_NECK_DEPTH_BLOCK + m.back_length,
        front_waist_y=m.front_length,
        bust_point=P(bp_x, bp_y),
        back_dart_x=m.back_width / 4.0,
    )


def _shoulder_point(neck_pt, length: float, drop: float) -> np.ndarray:
    dx = np.sqrt(length**2 - drop**2)
    return P(neck_pt[0] + dx, neck_pt[1] + drop)


def _neck_curve(cx_y: float, neck_pt: np.ndarray, style: str, n: int = 28) -> np.ndarray:
    """From the centre line (x = 0, y = cx_y) to the (moved) neck point."""
    c = P(0.0, cx_y)
    if style == "v":
        return line(c, neck_pt, n)
    sx, sy = neck_pt
    if style == "bateau":
        return bezier(c, P(0.55 * sx, cx_y), P(sx - 0.25 * sx, sy + 0.25 * (cx_y - sy)), neck_pt, n)
    # scoop
    return bezier(c, P(0.55 * sx, cx_y), P(sx, sy + 0.6 * (cx_y - sy)), neck_pt, n)


def _armhole(shoulder_pt, width_pt, underarm_pt, n: int = 20) -> np.ndarray:
    """Shoulder point -> across-width point (vertical tangent) -> underarm (horizontal)."""
    sp, wp, up = map(np.asarray, (shoulder_pt, width_pt, underarm_pt))
    h1 = wp[1] - sp[1]
    upper = bezier(sp, sp + 0.45 * (wp - sp) + P(0, 0), wp - P(0, 0.4 * h1), wp, n)
    k2 = 0.55 * (up[1] - wp[1])
    k3 = 0.55 * (up[0] - wp[0])
    lower = bezier(wp, wp + P(0, k2), up - P(k3, 0), up, n)
    return np.vstack([upper, lower[1:]])


def draft(m: Measurements, d: Design) -> tuple[Piece, Piece, BodiceFrame]:
    f = frame(m, d)
    nl = d.bodice.neckline
    supp = f.girth_bust / 2.0 - f.girth_waist / 2.0
    if supp <= 0:
        raise ValueError("bust girth must exceed waist girth (incl. ease)")

    # ---------------- back ----------------
    snp_b = P(f.neck_width, 0.0)
    sp_b0 = _shoulder_point(snp_b, m.shoulder_length, BACK_SHOULDER_DROP)
    sh_dir_b = unit(sp_b0 - snp_b)
    sp_b = sp_b0 - d.bodice.armhole_cut_in * sh_dir_b
    neck_b = snp_b + nl.widen * sh_dir_b
    u_b = P(f.half_back, f.underarm_y)
    bw_b = P(m.back_width / 2.0, 0.5 * (sp_b[1] + u_b[1]))
    w_side_b = P(f.half_back - SUPPRESSION["back_side"] * supp, f.back_waist_y)
    cb_waist = P(0.0, f.back_waist_y)
    cb_top = P(0.0, nl.back_depth)

    back = Piece(
        key="bodice_back",
        name="Rückenteil Oberteil",
        cut="2× gegengleich (hintere Mitte mit Reißverschluss)",
        placements=1,
        segments=[
            Segment("centre_back", line(cb_waist, cb_top)),
            Segment("neckline", _neck_curve(nl.back_depth, neck_b, nl.style)),
            Segment("shoulder", line(neck_b, sp_b)),
            Segment("armhole", _armhole(sp_b, bw_b, u_b)),
            Segment("side", line(u_b, w_side_b)),
            Segment("waist", line(w_side_b, cb_waist)),
        ],
        grain=(P(f.back_dart_x + 3.0, f.underarm_y - 6.0), P(f.back_dart_x + 3.0, f.back_waist_y - 6.0)),
    )
    bd = SUPPRESSION["back_dart"] * supp
    if bd >= MIN_DART:
        x = f.back_dart_x
        back.darts.append(
            Dart(
                "back_waist_dart",
                "waist",
                apex=P(x, f.underarm_y + BACK_DART_APEX_BELOW_UNDERARM),
                leg_a=P(x - bd / 2, f.back_waist_y),
                leg_b=P(x + bd / 2, f.back_waist_y),
            )
        )

    # ---------------- front ----------------
    snp_f = P(f.neck_width, 0.0)
    sp_f0 = _shoulder_point(snp_f, m.shoulder_length, FRONT_SHOULDER_DROP)
    sh_dir_f = unit(sp_f0 - snp_f)
    sp_f = sp_f0 - d.bodice.armhole_cut_in * sh_dir_f
    neck_f = snp_f + nl.widen * sh_dir_f
    u_f = P(f.half_front, f.underarm_y)
    cw_f = P(m.chest_width / 2.0, 0.5 * (sp_f[1] + u_f[1]))
    w_side_f = P(f.half_front - SUPPRESSION["front_side"] * supp, f.front_waist_y)
    cf_waist = P(0.0, f.front_waist_y)
    cf_top = P(0.0, nl.front_depth)

    front = Piece(
        key="bodice_front",
        name="Vorderteil Oberteil",
        cut="1× im Stoffbruch",
        placements=1,
        on_fold=True,
        segments=[
            Segment("centre_front", line(cf_top, cf_waist), allowance=0.0),
            Segment("waist", line(cf_waist, w_side_f)),
            Segment("side", line(w_side_f, u_f)),
            Segment("armhole", _armhole(sp_f, cw_f, u_f)[::-1]),
            Segment("shoulder", line(sp_f, neck_f)),
            Segment("neckline", _neck_curve(nl.front_depth, neck_f, nl.style)[::-1]),
        ],
        grain=(P(4.0, f.underarm_y - 4.0), P(4.0, f.front_waist_y - 6.0)),
        marks={"bust_point": f.bust_point},
    )
    fd = SUPPRESSION["front_dart"] * supp
    if fd >= MIN_DART:
        x = f.bust_point[0]
        front.darts.append(
            Dart(
                "front_waist_dart",
                "waist",
                apex=P(x, f.bust_point[1] + WAIST_DART_STOP_BELOW_BP),
                leg_a=P(x - fd / 2, f.front_waist_y),
                leg_b=P(x + fd / 2, f.front_waist_y),
            )
        )

    # Side bust dart: makes the stitched front side seam equal to the back's.
    excess = front.length("side") - back.length("side")
    if excess >= MIN_DART:
        down = unit(w_side_f - u_f)
        a = u_f + SIDE_DART_BELOW_UNDERARM * down
        b = a + excess * down
        apex = equal_leg_apex(a, b, f.bust_point + P(SIDE_DART_STOP_BEFORE_BP, 0.0))
        front.darts.append(Dart("bust_dart", "side", apex=apex, leg_a=a, leg_b=b))
    elif excess < -MIN_DART:
        raise ValueError(
            f"front side seam shorter than back by {-excess:.1f} cm — check front_length/back_length"
        )

    for piece in (back, front):
        piece.check_closed()
    return back, front, f
