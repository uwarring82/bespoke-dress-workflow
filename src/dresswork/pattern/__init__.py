"""Assemble the full dress pattern and run seam-consistency checks."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..measurements import Measurements
from ..spec import Design
from . import bodice, skirt
from .geometry import Piece

SEAM_TOLERANCE = 0.5  # cm a tailor can ease into a seam


@dataclass
class Check:
    name: str
    a: float
    b: float
    tolerance: float = SEAM_TOLERANCE

    @property
    def diff(self) -> float:
        return self.a - self.b

    @property
    def ok(self) -> bool:
        return bool(abs(self.diff) <= self.tolerance)


@dataclass
class Pattern:
    design: Design
    measurements: Measurements
    frame: bodice.BodiceFrame
    pieces: list[Piece]
    checks: list[Check] = field(default_factory=list)

    def piece(self, key: str) -> Piece:
        for p in self.pieces:
            if p.key == key:
                return p
        raise KeyError(key)

    @property
    def ok(self) -> bool:
        return all(c.ok for c in self.checks)


def draft(m: Measurements, d: Design) -> Pattern:
    back, front, f = bodice.draft(m, d)
    half_waist_front = front.stitched_length("waist")
    half_waist_back = back.stitched_length("waist")
    waist_girth = 2 * (half_waist_front + half_waist_back)

    if d.skirt.style == "pencil":
        back_dart_x = back.darts[0].apex[0] if back.darts else f.back_dart_x
        skirts = skirt.draft_pencil(m, d, half_waist_front, half_waist_back,
                                    f.bust_point[0], back_dart_x)
    elif d.skirt.style == "circle":
        skirts = skirt.draft_circle(m, d, waist_girth)
    else:
        skirts = skirt.draft_gathered(m, d, waist_girth)

    pattern = Pattern(design=d, measurements=m, frame=f, pieces=[front, back, *skirts])
    pattern.checks = run_checks(pattern)
    return pattern


def run_checks(p: Pattern) -> list[Check]:
    front, back = p.piece("bodice_front"), p.piece("bodice_back")
    d = p.design
    checks = [
        Check("Schulternaht vorne = hinten", front.length("shoulder"), back.length("shoulder")),
        Check("Seitennaht Oberteil vorne = hinten (nach Abnäher)",
              front.stitched_length("side"), back.stitched_length("side")),
        Check("Taillenweite Oberteil = Taille + Zugabe",
              2 * (front.stitched_length("waist") + back.stitched_length("waist")),
              p.frame.girth_waist, tolerance=0.05),
    ]
    bodice_waist = 2 * (front.stitched_length("waist") + back.stitched_length("waist"))
    if d.skirt.style == "pencil":
        sf, sb = p.piece("skirt_front"), p.piece("skirt_back")
        checks += [
            Check("Taillennaht vorne: Rock = Oberteil", sf.stitched_length("waist"),
                  front.stitched_length("waist"), tolerance=0.05),
            Check("Taillennaht hinten: Rock = Oberteil", sb.stitched_length("waist"),
                  back.stitched_length("waist"), tolerance=0.05),
            Check("Seitennaht Rock vorne = hinten", sf.length("side"), sb.length("side")),
            Check("Hüftweite Rock ≥ Hüfte + Zugabe",
                  2 * (sf.marks["hip_line_side"][0] + sb.marks["hip_line_side"][0]),
                  p.measurements.hip + d.skirt.ease_hip, tolerance=0.05),
        ]
    else:
        panel = p.piece("skirt_panel")
        checks.append(Check("Taillennaht: Rock (alle Bahnen) = Oberteil",
                            d.skirt.panels * panel.stitched_length("waist"), bodice_waist,
                            tolerance=0.05))
        checks.append(Check("Seitennähte Rockbahn gleich lang",
                            panel.length("side_a"), panel.length("side_b"), tolerance=0.05))
    return checks
