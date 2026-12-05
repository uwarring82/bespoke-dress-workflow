"""1:1 pattern sheet as SVG (1 user unit = 1 mm; print at 100 %)."""

from __future__ import annotations

from xml.sax.saxutils import escape

import numpy as np

from .pattern import Pattern
from .pattern.geometry import Piece

MARGIN = 20.0  # mm
GAP = 30.0     # mm between pieces
INK = "#1a1a1a"
SEA = "#2c5f7c"
SIGNAL = "#c0392b"
STONE = "#6b6b6b"


def _path(pts: np.ndarray, closed: bool) -> str:
    cmds = [f"M{pts[0, 0]:.2f},{pts[0, 1]:.2f}"] + [f"L{x:.2f},{y:.2f}" for x, y in pts[1:]]
    return " ".join(cmds) + (" Z" if closed else "")


def _piece_svg(p: Piece, sa: float, ox: float, oy: float, header: str) -> tuple[str, float, float]:
    cut = p.cut_polygon(sa)
    x0, y0, x1, y1 = cut.bounds
    # cm -> mm and shift so the cut outline starts at (ox, oy)
    def tr(pts):
        pts = np.asarray(pts, dtype=float)
        return (pts - [x0, y0]) * 10.0 + [ox, oy]

    out = [f'<g id="{p.key}">']
    out.append(f'<path d="{_path(tr(np.asarray(cut.exterior.coords)), True)}" '
               f'fill="none" stroke="{INK}" stroke-width="0.8"/>')
    seam = tr(p.outline())
    out.append(f'<path d="{_path(seam, True)}" fill="none" stroke="{SEA}" '
               f'stroke-width="0.5" stroke-dasharray="4 2"/>')
    for s in p.segments:
        if s.allowance == 0.0:
            fold = tr(s.pts)
            out.append(f'<path d="{_path(fold, False)}" fill="none" stroke="{SIGNAL}" '
                       f'stroke-width="1.2" stroke-dasharray="10 3 2 3"/>')
            mid = 0.5 * (fold[0] + fold[-1])
            out.append(f'<text x="{mid[0] + 4:.1f}" y="{mid[1]:.1f}" font-size="9" fill="{SIGNAL}" '
                       f'transform="rotate(90 {mid[0] + 4:.1f} {mid[1]:.1f})">STOFFBRUCH</text>')
    for dart in p.darts:
        a, apex, b = tr([dart.leg_a, dart.apex, dart.leg_b])
        out.append(f'<path d="M{a[0]:.2f},{a[1]:.2f} L{apex[0]:.2f},{apex[1]:.2f} '
                   f'L{b[0]:.2f},{b[1]:.2f}" fill="none" stroke="{SEA}" stroke-width="0.6"/>')
    for name, pt in p.marks.items():
        c = tr([pt])[0]
        out.append(f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="2.5" fill="none" stroke="{STONE}" stroke-width="0.5"/>')
    g0, g1 = tr(list(p.grain))
    out.append(f'<line x1="{g0[0]:.2f}" y1="{g0[1]:.2f}" x2="{g1[0]:.2f}" y2="{g1[1]:.2f}" '
               f'stroke="{INK}" stroke-width="0.6" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
    # label near the grain line
    lx, ly = g0[0] + 6, (g0[1] + g1[1]) / 2
    lines = [p.name, p.cut, header]
    for i, txt in enumerate(lines):
        size = 11 if i == 0 else 8
        out.append(f'<text x="{lx:.1f}" y="{ly + i * 13:.1f}" font-family="IBM Plex Mono, monospace" '
                   f'font-size="{size}" fill="{INK}" stroke="#ffffff" stroke-width="3" '
                   f'paint-order="stroke">{escape(txt)}</text>')
    out.append("</g>")
    return "\n".join(out), (x1 - x0) * 10.0, (y1 - y0) * 10.0


def render(pattern: Pattern, header: str) -> str:
    d = pattern.design
    sa = d.seam_allowance
    body, x, row_h, y = [], MARGIN, 0.0, MARGIN + 140.0
    max_row = 2400.0
    width = 0.0
    for p in pattern.pieces:
        cut = p.cut_polygon(sa)
        w = (cut.bounds[2] - cut.bounds[0]) * 10
        if x + w > max_row and x > MARGIN:
            x = MARGIN
            y += row_h + GAP
            row_h = 0.0
        svg, w, h = _piece_svg(p, sa, x, y, header)
        body.append(svg)
        x += w + GAP
        width = max(width, x)
        row_h = max(row_h, h)
    height = y + row_h + MARGIN
    width = max(width, 900.0)

    legend = f"""
<g id="legend" font-family="IBM Plex Mono, monospace" fill="{INK}">
  <text x="{MARGIN}" y="{MARGIN + 12}" font-size="16">{escape(d.title)}</text>
  <text x="{MARGIN}" y="{MARGIN + 30}" font-size="9">{escape(header)} · Maßstab 1:1 — mit 100 % drucken, Testquadrat prüfen</text>
  <text x="{MARGIN}" y="{MARGIN + 44}" font-size="9">Schnittlinie (inkl. {sa:g} cm Nahtzugabe, Saum {d.hem_allowance:g} cm) durchgezogen · Nahtlinie gestrichelt · Stoffbruch rot</text>
  <rect x="{MARGIN}" y="{MARGIN + 56}" width="100" height="100" fill="none" stroke="{INK}" stroke-width="0.6"/>
  <text x="{MARGIN + 6}" y="{MARGIN + 110}" font-size="9">10 × 10 cm</text>
</g>"""
    # the legend overlaps the first row's top margin; push pieces below it
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}mm" height="{height + 40:.0f}mm"
     viewBox="0 0 {width:.0f} {height + 40:.0f}">
<defs>
  <marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
    <path d="M0,0 L10,5 L0,10 z" fill="{INK}"/>
  </marker>
</defs>
<rect width="100%" height="100%" fill="#ffffff"/>
{legend}
<g transform="translate(0,40)">
{chr(10).join(body)}
</g>
</svg>
"""
