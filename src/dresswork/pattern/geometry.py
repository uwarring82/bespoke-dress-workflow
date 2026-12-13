"""2D pattern geometry. Coordinates in cm, x to the right, y downwards (paper)."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union


def P(x: float, y: float) -> np.ndarray:
    return np.array([float(x), float(y)])


def bezier(p0, p1, p2, p3, n: int = 24) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    p0, p1, p2, p3 = map(np.asarray, (p0, p1, p2, p3))
    return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t**2 * p2 + t**3 * p3


def line(a, b, n: int = 2) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n)[:, None]
    return (1 - t) * np.asarray(a) + t * np.asarray(b)


def arc(center, radius: float, a0: float, a1: float, n: int = 48) -> np.ndarray:
    a = np.linspace(a0, a1, n)
    return np.stack([center[0] + radius * np.cos(a), center[1] + radius * np.sin(a)], axis=1)


def polyline_length(pts: np.ndarray) -> float:
    return float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))


def unit(v) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


@dataclass
class Segment:
    name: str
    pts: np.ndarray
    allowance: float | None = None  # None -> piece default; 0 -> fold / no allowance

    @property
    def length(self) -> float:
        return polyline_length(self.pts)


@dataclass
class Dart:
    """A dart drawn inside the piece. Legs end on `segment`; intake = |leg_a - leg_b|."""

    name: str
    segment: str
    apex: np.ndarray
    leg_a: np.ndarray
    leg_b: np.ndarray

    @property
    def intake(self) -> float:
        return float(np.linalg.norm(self.leg_a - self.leg_b))

    @property
    def leg_lengths(self) -> tuple[float, float]:
        return (
            float(np.linalg.norm(self.leg_a - self.apex)),
            float(np.linalg.norm(self.leg_b - self.apex)),
        )


@dataclass
class Piece:
    key: str
    name: str
    cut: str
    placements: int  # how many times the piece is laid out on doubled fabric
    segments: list[Segment]
    grain: tuple[np.ndarray, np.ndarray]
    darts: list[Dart] = field(default_factory=list)
    marks: dict[str, np.ndarray] = field(default_factory=dict)
    on_fold: bool = False
    gather_to: dict[str, float] = field(default_factory=dict)  # segment -> target length

    def seg(self, name: str) -> Segment:
        for s in self.segments:
            if s.name == name:
                return s
        raise KeyError(f"{self.key}: no segment {name!r}")

    def length(self, name: str) -> float:
        return self.seg(name).length

    def stitched_length(self, name: str) -> float:
        """Seam length after closing darts (or gathering) on that seam."""
        if name in self.gather_to:
            return self.gather_to[name]
        return self.length(name) - sum(d.intake for d in self.darts if d.segment == name)

    def outline(self) -> np.ndarray:
        parts = []
        for i, s in enumerate(self.segments):
            pts = s.pts if i == 0 else s.pts[1:]
            parts.append(pts)
        out = np.vstack(parts)
        if np.linalg.norm(out[0] - out[-1]) < 1e-6:
            out = out[:-1]
        return out

    def check_closed(self, tol: float = 1e-6) -> None:
        segs = self.segments
        for a, b in zip(segs, segs[1:] + segs[:1]):
            gap = np.linalg.norm(a.pts[-1] - b.pts[0])
            if gap > tol:
                raise ValueError(f"{self.key}: gap {gap:.3g} cm between {a.name} and {b.name}")

    def polygon(self) -> Polygon:
        return Polygon(self.outline())

    def cut_polygon(self, default_allowance: float) -> Polygon:
        """Cutting outline: seam line offset outwards by per-segment allowances.

        Corners are rounded at the smaller neighbouring allowance; the tech pack
        asks the atelier to cut corners square (standard practice).
        """
        base = self.polygon()
        if not base.is_valid:
            base = base.buffer(0)
        outward = -1.0 if base.exterior.is_ccw else 1.0
        parts = [base]
        allowances = []
        for s in self.segments:
            a = default_allowance if s.allowance is None else s.allowance
            allowances.append(a)
            if a <= 0:
                continue
            ls = LineString(s.pts)
            off = ls.offset_curve(outward * a, join_style="mitre", mitre_limit=3.0)
            if off.is_empty:
                continue
            off_pts = np.asarray(off.coords)
            # offset_curve keeps direction; build the strip between seam and offset
            strip = Polygon(np.vstack([s.pts, off_pts[::-1]]))
            if not strip.is_valid:
                strip = strip.buffer(0)
            parts.append(strip)
        n = len(self.segments)
        for i in range(n):
            a, b = allowances[i], allowances[(i + 1) % n]
            r = min(a, b)
            if r > 0:
                parts.append(Point(self.segments[i].pts[-1]).buffer(r, quad_segs=8))
        return unary_union(parts)

    def bbox(self, default_allowance: float) -> tuple[float, float, float, float]:
        return self.cut_polygon(default_allowance).bounds


def equal_leg_apex(leg_a, leg_b, target) -> np.ndarray:
    """Point on the perpendicular bisector of the legs closest to `target`."""
    leg_a, leg_b, target = map(np.asarray, (leg_a, leg_b, target))
    m = 0.5 * (leg_a + leg_b)
    d = unit(leg_b - leg_a)
    n = np.array([-d[1], d[0]])
    return m + n * float(np.dot(target - m, n))
