"""Original Chelsea knit-top block, millimetres, with A4 print/guide export.

Construction-checked prototype, not a physically fitted pattern. Published
measurements describe one reference doll; height never scales the block.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

import yaml
from shapely.geometry import LineString, Polygon

ROOT = Path(__file__).resolve().parents[1]
VERSION = '0.2.0'
A4 = (210.0, 297.0)
MARGIN = 12.0
INK, SEAM, FOLD = '#263440', '#245f84', '#a84f27'


def _length(points):
    return LineString(points).length


def _offset(vertices, allowances):
    """Outward parallel edges with per-edge allowances and mitered joins.

    Curves are densely sampled; the parabolic neck minimum radius exceeds its
    reference turnunder. The flared hem is reflected before this operation.
    """
    if len(vertices) != len(allowances):
        raise ValueError(f'one allowance per edge: {len(vertices)} != {len(allowances)}')
    area = sum(x * vertices[(i + 1) % len(vertices)][1]
               - vertices[(i + 1) % len(vertices)][0] * y
               for i, (x, y) in enumerate(vertices)) / 2
    outward = 1 if area > 0 else -1
    edges = []
    for i, p in enumerate(vertices):
        q = vertices[(i + 1) % len(vertices)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        le = math.hypot(dx, dy)
        if le <= 1e-10:
            raise ValueError('zero length outline edge')
        nx, ny = outward * dy / le, -outward * dx / le
        d = allowances[i]
        edges.append(((p[0] + nx * d, p[1] + ny * d), (dx, dy)))
    result = []
    for i, (b, v) in enumerate(edges):
        a, u = edges[i - 1]
        cross = u[0] * v[1] - u[1] * v[0]
        if abs(cross) < 1e-10:
            point = b
        else:
            t = ((b[0] - a[0]) * v[1] - (b[1] - a[1]) * v[0]) / cross
            point = (a[0] + t * u[0], a[1] + t * u[1])
        if math.dist(point, vertices[i]) > 25:
            raise ValueError('allowance creates an excessive corner')
        result.append(point)
    poly = Polygon(result)
    if not poly.is_valid or poly.area <= 0:
        raise ValueError('invalid cut outline; revise measurements or allowances')
    return poly


def _parabola(n, depth, start=-1, end=1):
    return [(n * (start + (end - start) * i / 64),
             depth * (1 - (start + (end - start) * i / 64) ** 2))
            for i in range(65)]


def _piece(key, name, finished, construction, allowances, seams, folds, marks,
           grain_x, centre=None):
    cut = _offset(construction, allowances)
    shape = Polygon(finished)
    if not shape.is_valid or not cut.buffer(1e-7).covers(shape):
        raise ValueError(f'{key}: cut outline does not cover finished shape')
    return dict(key=key, name=name, finished=shape, cut=cut, seams=seams,
                folds=folds, marks=marks, grain_x=grain_x, centre=centre, extensions={})


def _mirror(piece, key, name):
    def line(points):
        return [(-x, y) for x, y in points]
    return dict(key=key, name=name,
                finished=Polygon(line(piece['finished'].exterior.coords)),
                cut=Polygon(line(piece['cut'].exterior.coords)),
                seams={k: line(v) for k, v in piece['seams'].items()},
                extensions={k: line(v) for k, v in piece.get('extensions', {}).items()},
                folds={k: line(v) for k, v in piece['folds'].items()},
                marks={k: (-v[0], v[1]) for k, v in piece['marks'].items()},
                grain_x=-piece['grain_x'],
                centre=line(piece['centre']) if piece['centre'] else None)


def validate(spec):
    if spec.get('schema') != 'dresswork/doll-top/v2' or spec.get('units') != 'mm':
        raise ValueError('dresswork/doll-top/v2 with millimetres is required')
    body = ('chest', 'neck', 'hip', 'sleeve_inseam', 'sleeve_clearance',
            'collar_to_waist', 'underarm_to_waist', 'shoulder_to_cuff')
    design = ('body_length', 'chest_ease', 'hip_ease', 'sleeve_ease',
              'seam_allowance', 'neck_turnunder', 'hem_allowance',
              'cuff_allowance', 'back_turnunder', 'back_overlap',
              'front_neck_depth', 'back_neck_depth')
    for section, keys in [('body', body), ('design', design)]:
        for key in keys:
            value = spec[section].get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) \
                    or not math.isfinite(value) or value <= 0:
                raise ValueError(f'{section}.{key} must be finite and positive')


def draft(spec):
    validate(spec)
    b, d = spec['body'], spec['design']
    q = (b['chest'] + d['chest_ease']) / 4
    qh = max(b['chest'] + d['chest_ease'], b['hip'] + d['hip_ease']) / 4
    a = (b['sleeve_clearance'] + d['sleeve_ease']) / 2
    n = b['neck'] / 4
    length = d['body_length']
    sleeve = b['sleeve_inseam']
    e = d['back_overlap'] / 2
    sa, na, hem, cuff, turn = (d[k] for k in ('seam_allowance', 'neck_turnunder',
                                            'hem_allowance', 'cuff_allowance', 'back_turnunder'))
    fd, bd = d['front_neck_depth'], d['back_neck_depth']
    if not 0 < n < q or length - a <= hem or max(fd, bd) >= a:
        raise ValueError('neck, armhole, or body dimensions are incompatible')
    if na >= min(n * n / (2 * fd), n * n / (2 * bd)):
        raise ValueError('neck turnunder exceeds minimum neckline radius')
    if cuff >= sleeve or turn <= e:
        raise ValueError('cuff too deep or back facing does not reach centre back')
    qraw = qh - (qh - q) * hem / (length - a)
    front_neck = _parabola(n, fd, 1, -1)
    back_neck = _parabola(n, bd, 0, 1)
    f = [(-n, 0), (-q, 0), (-q, a), (-qh, length),
         (qh, length), (q, a), (q, 0), (n, 0)] + front_neck[1:-1]
    fc = [(-n, 0), (-q, 0), (-q, a), (-qh, length),
          (-qraw, length + hem), (qraw, length + hem), (qh, length),
          (q, a), (q, 0), (n, 0)] + front_neck[1:-1]
    fallow = [sa, sa, sa, sa, 0, sa, sa, sa, sa] + [na] * 64
    front = _piece('A', 'Front', f, fc, fallow,
                   dict(shoulder_left=[(-n, 0), (-q, 0)],
                        shoulder_right=[(n, 0), (q, 0)],
                        armhole_left=[(-q, 0), (-q, a)],
                        armhole_right=[(q, 0), (q, a)],
                        side_left=[(-q, a), (-qh, length)],
                        side_right=[(q, a), (qh, length)]),
                   dict(neck=front_neck, hem=[(-qh, length), (qh, length)]),
                   dict(SL=(-q, 0), SR=(q, 0), UL=(-q, a), UR=(q, a)), 0)
    front['extensions'] = dict(hem_left=[(-qh, length), (-qraw, length+hem)],
                               hem_right=[(qh, length), (qraw, length+hem)])
    back_base = [(-e, bd)] + back_neck + [(q, 0), (q, a), (qh, length), (-e, length)]
    back_construct = [(-e, bd)] + back_neck + [(q, 0), (q, a), (qh, length),
                                              (qraw, length + hem), (-e, length + hem)]
    ballow = [na] * 65 + [sa] * 4 + [0, turn]
    back = _piece('B', 'Back', back_base, back_construct, ballow,
                  dict(shoulder=[(n, 0), (q, 0)], armhole=[(q, 0), (q, a)],
                       side=[(q, a), (qh, length)]),
                  dict(neck=[(-e, bd)] + back_neck,
                       hem=[(-e, length), (qh, length)],
                       back=[(-e, bd), (-e, length)]),
                  dict(S=(q, 0), U=(q, a)), (n + q) / 2,
                  centre=[(0, bd), (0, length)])
    back['extensions'] = dict(hem_side=[(qh, length), (qraw, length+hem)])
    sp = [(-a, 0), (a, 0), (a, sleeve), (-a, sleeve)]
    sc = [(-a, 0), (a, 0), (a, sleeve + cuff), (-a, sleeve + cuff)]
    arm = _piece('D', 'Sleeve', sp, sc, [sa, sa, 0, sa],
                 dict(attachment=[(-a, 0), (a, 0)],
                      side_left=[(-a, 0), (-a, sleeve)],
                      side_right=[(a, 0), (a, sleeve)]),
                 dict(cuff=[(-a, sleeve), (a, sleeve)]),
                 dict(S=(0, 0), UL=(-a, 0), UR=(a, 0)), 0)
    dims = dict(quarter_chest=q, quarter_hem=qh, armhole_depth=a,
                neck_half_width=n, body_length=length, sleeve_length=sleeve,
                closed_chest=4 * q, closed_hem=4 * qh,
                sleeve_circumference=2 * a, cuff_circumference=2 * a,
                neck_opening=_length(front_neck) + 2 * _length(back_neck),
                back_overlap=2 * e, back_fold=-e, back_raw=-e-turn,
                hem_reflected_side=qraw, source_clearance=b['sleeve_clearance'])
    pairs = [dict(name='shoulder', left=_length(front['seams']['shoulder_right']),
                  right=_length(back['seams']['shoulder'])),
             dict(name='body side', left=_length(front['seams']['side_right']),
                  right=_length(back['seams']['side'])),
             dict(name='sleeve attachment', left=_length(arm['seams']['attachment']),
                  right=_length(front['seams']['armhole_right']) + _length(back['seams']['armhole'])),
             dict(name='sleeve underarm', left=_length(arm['seams']['side_left']),
                  right=_length(arm['seams']['side_right']))]
    for check in pairs:
        check['mismatch_mm'] = abs(check['left'] - check['right'])
        if check['mismatch_mm'] > 1e-7:
            raise ValueError('unmatched sewing seams')
    pattern = dict(spec=spec, dimensions=dims, checks=pairs,
                   pieces=[front, back, _mirror(back, 'C', 'Back (mirror)'),
                           arm, _mirror(arm, 'E', 'Sleeve (mirror)')])
    layout(pattern)
    return pattern


def pieces(spec):
    """Compatibility helper: finished shapes, without seam/hem allowances."""
    return [(p['name'], p['finished']) for p in draft(spec)['pieces']]


def layout(pattern):
    anchors = [(20, 72), (85, 72), (134, 72), (24, 150), (84, 150)]
    result = []
    for p, (x, y) in zip(pattern['pieces'], anchors):
        x0, y0, x1, y1 = p['cut'].bounds
        box = (x, y, x + x1 - x0, y + y1 - y0)
        if box[2] > A4[0] - MARGIN or box[3] > (126 if y < 100 else 201):
            raise ValueError('custom measurements exceed this one-sheet A4 layout; do not shrink to fit')
        if x < MARGIN or y < MARGIN:
            raise ValueError('pattern lies in printer margin')
        for previous in result:
            ax, ay, bx, by = previous['box']
            if x < bx + 8 and box[2] + 8 > ax and y < by + 8 and box[3] + 8 > ay:
                raise ValueError('A4 pattern pieces overlap')
        result.append(dict(piece=p, dx=x-x0, dy=y-y0, box=box))
    return result


def summary(pattern):
    source = pattern['spec']
    digest = hashlib.sha256(json.dumps(source, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return dict(schema='dresswork/doll-pattern-checks/v1', version=VERSION,
                units='mm', input_sha256=digest, reference=source['reference'],
                body=source['body'], design=source['design'],
                dimensions=pattern['dimensions'], seam_checks=pattern['checks'],
                page_mm=list(A4), print_scale_percent=100,
                calibration_square_mm=50, calibration_line_mm=100,
                cut_pieces=5, physical_fit_validated=False,
                layout=[dict(piece=x['piece']['key'], cut_bounds_mm=x['box']) for x in layout(pattern)])


def render(spec):
    p = draft(spec)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
           '<title>Chelsea winter top - A4 1:1 original prototype pattern</title>',
           '<desc>Five pieces, included seam and hem allowances. Print at actual size. Verify 50 mm square. Illustrations and sources are in the accompanying PDF.</desc>',
           '<defs><marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10" fill="none" stroke="#5d6468" stroke-width="1.5"/></marker></defs>',
           '<g fill="none" stroke-linejoin="round" stroke-linecap="round">']
    def text(x, y, s, size=3, weight='normal'):
        out.append(f'<text x="{x:.3f}" y="{y:.3f}" fill="{INK}" stroke="none" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}">{escape(s)}</text>')
    def path(points, color=INK, width=.3, dash=''):
        ps = ' '.join(f'{x:.5f},{y:.5f}' for x, y in points)
        out.append(f'<polyline points="{ps}" stroke="{color}" stroke-width="{width}"'+(f' stroke-dasharray="{dash}"' if dash else '')+'/>')
    text(14, 15, 'DRESSWORK / CHELSEA 01', 3)
    text(14, 25, 'Winter long-sleeve top', 6, 'bold')
    text(14, 33, 'A4 | 100% actual size | v0.2 | reference specimen: 139 mm', 3.2)
    text(14, 43, 'Print without Fit / Shrink. Check both calibration marks below.', 3.3, 'bold')
    text(14, 49, 'Original prototype: confirm your doll measurements and test in scrap knit first.', 3)
    text(14, 55, 'Cut each of A-E once, single layer; allowances are already included.', 3)
    for item in layout(p):
        pc, dx, dy = item['piece'], item['dx'], item['dy']
        tr = lambda pts: [(x+dx, y+dy) for x,y in pts]
        bx, by, ex, ey = item['box']
        out.append(f'<g id="piece-{pc["key"]}">')
        text(bx, by-5, f'{pc["key"]} / {pc["name"]}', 3.3, 'bold')
        path(tr(pc['cut'].exterior.coords), width=.35)
        for points in list(pc['seams'].values()) + list(pc['extensions'].values()):
            path(tr(points), SEAM, .25, '1.8 1')
        for points in pc['folds'].values(): path(tr(points), FOLD, .25, '3 1 .5 1')
        if pc['centre']: path(tr(pc['centre']), '#707070', .2, '.5 1')
        gx = pc['grain_x']+dx
        out.append(f'<line x1="{gx}" y1="{dy+13}" x2="{gx}" y2="{dy+24}" stroke="#5d6468" stroke-width=".22" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
        text(gx-8 if pc['key'] == 'B' else gx+2, dy+18, 'grain', 2.3)
        cx = (bx+ex)/2
        out.append(f'<line x1="{cx-5}" y1="{dy+28}" x2="{cx+5}" y2="{dy+28}" stroke="#5d6468" stroke-width=".22" marker-start="url(#arrow)" marker-end="url(#arrow)"/>')
        text(cx-5, dy+32, 'stretch', 2.3)
        for key,(mx,my) in pc['marks'].items():
            out.append(f'<circle cx="{mx+dx}" cy="{my+dy}" r=".65" fill="white" stroke="{INK}" stroke-width=".22"/>')
            text(mx+dx+1.3, my+dy-1, key[0], 2.3)
        text(bx, ey+5, 'cut 1 / no extra allowance', 2.7)
        out.append('</g>')
    text(14, 211, 'S = shoulder match. U = underarm match. Dotted = true centre back.', 3)
    path([(14,219),(29,219)],INK,.35); text(33,220,'Cut line / allowances included',3)
    path([(14,226),(29,226)],SEAM,.25,'1.8 1'); text(33,227,'Sewing seam: 3 mm',3)
    path([(14,233),(29,233)],FOLD,.25,'3 1 .5 1'); text(33,234,'Fold: neck 2 / hems 4 / back 5 mm',3)
    text(14,244,'Back: match dotted centre lines for 6 mm overlap.',2.8)
    text(14,250,'Keep the back open. See PDF for illustrated steps.',2.8)
    out.append('<rect id="calibration-square" x="145" y="220" width="50" height="50" stroke="#000" stroke-width=".3"/>')
    text(150,241,'50 x 50 mm',3.6,'bold'); text(150,248,'measure BOTH axes',2.5)
    path([(15,270),(115,270)], '#000', .3)
    for tick in range(0,101,10): path([(15+tick,268),(15+tick,272)],'#000',.25)
    text(15,278,'0',2.6); text(61,278,'50',2.6); text(106,278,'100 mm',2.6)
    text(14,287,'Print page 1 only for cutting. PDF guide: preparation, sewing, sources.',2.8)
    out.append('</g></svg>')
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spec', type=Path, default=ROOT/'specs/dolls/chelsea.yaml')
    parser.add_argument('--out', type=Path, required=True, help='A4 SVG output')
    parser.add_argument('--pdf', type=Path, help='A4 PDF pattern and illustrated guide')
    parser.add_argument('--summary', type=Path, help='machine-readable dimensions and checks')
    args = parser.parse_args(argv)
    spec = yaml.safe_load(args.spec.read_text(encoding='utf-8'))
    pattern = draft(spec)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(spec), encoding='utf-8')
    if args.pdf:
        from chelsea_print import make_pdf
        args.pdf.parent.mkdir(parents=True, exist_ok=True)
        make_pdf(pattern, args.pdf)
    if args.summary:
        args.summary.parent.mkdir(parents=True, exist_ok=True)
        args.summary.write_text(json.dumps(summary(pattern), indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(f'A4 pattern: {args.out}; geometric checks passed; physical fit untested')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
