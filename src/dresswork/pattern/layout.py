"""Fabric consumption estimate by shelf-packing bounding boxes.

Model: fabric folded lengthwise (selvedges together). A piece laid on the
doubled fabric yields a mirrored pair, or one piece if placed on the fold.
Pieces wider than the doubled width are cut single-layer on open fabric.
Grain lines stay parallel to the selvedge (no rotation except 180°).
Bounding-box packing over-estimates nested pieces (quarter circles interlock)
but ignores facings, belt, waist stay, pattern matching and shrinkage, so a
15 % margin and 20 cm for facings are added. The atelier makes the final lay plan.
"""

from __future__ import annotations

from dataclasses import dataclass

from .geometry import Piece

GAP = 1.0           # cm between pieces
END_ALLOWANCE = 10  # cm for straightening the cut edge
FACINGS = 20        # cm for neck/armhole facings, belt, waist stay
MARGIN = 0.15       # safety margin on the packed length


@dataclass
class Placement:
    key: str
    layer: str      # "doubled" | "open"
    x: float
    y: float
    w: float
    h: float


@dataclass
class LayoutResult:
    fabric_width: float
    length_cm: float
    placements: list[Placement]
    utilisation: float

    @property
    def length_m_rounded(self) -> float:
        """Rounded up to the next 10 cm, in metres (how fabric is sold)."""
        import math
        return math.ceil(self.length_cm / 10.0) / 10.0


def _shelf_pack(items, width):
    """items: list of (key, w, h). Returns placements and used length."""
    items = sorted(items, key=lambda t: -t[2])
    shelves = []  # [y, height, x_cursor]
    out = []
    y_total = 0.0
    for key, w, h in items:
        placed = False
        for shelf in shelves:
            if shelf[2] + w <= width + 1e-9 and h <= shelf[1] + 1e-9:
                out.append((key, shelf[2], shelf[0], w, h))
                shelf[2] += w + GAP
                placed = True
                break
        if not placed:
            shelves.append([y_total, h, w + GAP])
            out.append((key, 0.0, y_total, w, h))
            y_total += h + GAP
    return out, y_total


def estimate(pieces: list[Piece], fabric_width: float, seam_allowance: float) -> LayoutResult:
    half = fabric_width / 2.0
    doubled, open_ = [], []
    area_used = 0.0
    for p in pieces:
        poly = p.cut_polygon(seam_allowance)
        x0, y0, x1, y1 = poly.bounds
        w, h = x1 - x0, y1 - y0
        # On doubled fabric every placement yields two layers of the outline
        # (a mirrored pair, or both halves of a piece cut on the fold).
        area_used += poly.area * 2 * p.placements
        if w <= half:
            doubled += [(p.key, w, h)] * p.placements
        elif w <= fabric_width:
            # single layer: a mirrored pair needs two placements
            open_ += [(p.key, w, h)] * (p.placements * (1 if p.on_fold else 2))
        else:
            raise ValueError(f"{p.key} ({w:.0f} cm) is wider than the fabric ({fabric_width:.0f} cm)")
    placements = []
    pd, len_d = _shelf_pack(doubled, half)
    placements += [Placement(k, "doubled", x, y, w, h) for k, x, y, w, h in pd]
    po, len_o = _shelf_pack(open_, fabric_width)
    placements += [Placement(k, "open", x, y + len_d, w, h) for k, x, y, w, h in po]
    length = (len_d + len_o) * (1 + MARGIN) + END_ALLOWANCE + FACINGS
    utilisation = area_used / (fabric_width * length) if length > 0 else 0.0
    return LayoutResult(fabric_width, length, placements, utilisation)
