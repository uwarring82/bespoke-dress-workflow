"""A4 vector PDF: exact cutting sheet and original illustrated sewing guide.

All pattern geometry comes from chelsea_pattern. Instruction sketches are
original explanatory vectors and intentionally are not cutting templates.
"""
from __future__ import annotations

import math
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from shapely.geometry import box

from chelsea_pattern import A4, INK, SEAM, FOLD, VERSION, layout

PAPER = '#ffffff'
MUTED = '#57636b'
LINE = '#d7dfdf'
SOFT = '#f3efe4'
WRONG = '#e3ecec'
WARM = '#f5e4d7'


class Page:
    def __init__(self, c):
        self.c = c

    def text(self, x, y, text, size=9, bold=False, color=INK, align='left'):
        self.c.setFillColor(HexColor(color))
        self.c.setFont('Helvetica-Bold' if bold else 'Helvetica', size)
        draw = dict(left=self.c.drawString, center=self.c.drawCentredString,
                    right=self.c.drawRightString)[align]
        draw(x * mm, (A4[1] - y) * mm, text)

    def para(self, x, y, width, text, size=9, leading=4.2, color=INK, bold=False):
        font = 'Helvetica-Bold' if bold else 'Helvetica'
        for paragraph in text.split('\n'):
            line = ''
            for word in paragraph.split():
                candidate = f'{line} {word}'.strip()
                if line and stringWidth(candidate, font, size) > width * mm:
                    self.text(x, y, line, size, bold, color)
                    y += leading
                    line = word
                else:
                    line = candidate
            if line:
                self.text(x, y, line, size, bold, color)
                y += leading
        return y

    def path(self, points, stroke=INK, width=.3, dash=None, fill=None, close=False):
        pts = list(points)
        self.c.setLineWidth(width * mm)
        self.c.setStrokeColor(HexColor(stroke))
        self.c.setDash([v * mm for v in dash] if dash else [])
        self.c.setLineJoin(1)
        p = self.c.beginPath()
        p.moveTo(pts[0][0] * mm, (A4[1] - pts[0][1]) * mm)
        for x, y in pts[1:]: p.lineTo(x * mm, (A4[1] - y) * mm)
        if close: p.close()
        if fill: self.c.setFillColor(HexColor(fill))
        self.c.drawPath(p, fill=bool(fill), stroke=True)
        self.c.setDash([])

    def line(self, x1, y1, x2, y2, **kwargs):
        self.path([(x1, y1), (x2, y2)], **kwargs)

    def rect(self, x, y, w, h, fill=None, stroke=LINE, width=.25):
        self.path([(x, y), (x+w, y), (x+w, y+h), (x, y+h)],
                  fill=fill, stroke=stroke, width=width, close=True)

    def circle(self, x, y, r, fill=PAPER, stroke=INK, width=.22):
        self.c.setFillColor(HexColor(fill))
        self.c.setStrokeColor(HexColor(stroke))
        self.c.setLineWidth(width * mm)
        self.c.circle(x * mm, (A4[1]-y) * mm, r * mm, fill=True, stroke=True)

    def arrow(self, x1, y1, x2, y2, both=False, color=MUTED, width=.3):
        self.line(x1, y1, x2, y2, stroke=color, width=width)
        angle = math.atan2(y2-y1, x2-x1)
        for x, y, a in [(x2, y2, angle)] + ([(x1, y1, angle+math.pi)] if both else []):
            size = 1.7
            self.path([(x-size*math.cos(a-.45), y-size*math.sin(a-.45)),
                       (x, y),
                       (x-size*math.cos(a+.45), y-size*math.sin(a+.45))],
                      stroke=color, width=width)

    def link(self, x, y, label, url, size=8):
        self.text(x, y, label, size, color=SEAM)
        w = stringWidth(label, 'Helvetica', size)
        self.c.linkURL(url, (x*mm, (A4[1]-y)*mm-1,
                           x*mm+w, (A4[1]-y)*mm+size), relative=0)

    def header(self, section, title, subtitle):
        self.text(14, 15, f'DRESSWORK / CHELSEA 01 / {section}', 8, color=MUTED)
        self.text(14, 26, title, 21, True)
        self.para(14, 34, 182, subtitle, 9.3)

    def footer(self, number, note='Original prototype | 13 Dec 2026 | physical fit not yet tested'):
        self.line(14, 281, 196, 281, stroke=LINE)
        self.text(14, 287, note, 7.7, color=MUTED)
        self.text(196, 287, f'{number} / 4', 8, align='right', color=MUTED)


def _pattern_page(p, pattern):
    p.header('CUTTING SHEET', 'Winter long-sleeve top',
             'A4 | 100% actual size | v0.2 | reference specimen: 139 mm')
    p.text(14, 43, 'Print without Fit / Shrink. Check both calibration marks below.', 9.4, True)
    p.text(14, 49, 'Original prototype: confirm your doll measurements and test in scrap knit first.', 8.6)
    p.text(14, 55, 'Cut each of A-E once, single layer; allowances are already included.', 9)
    for item in layout(pattern):
        pc, dx, dy = item['piece'], item['dx'], item['dy']
        tr = lambda pts: [(x+dx, y+dy) for x,y in pts]
        bx, by, ex, ey = item['box']
        p.text(bx, by-5, f'{pc["key"]} / {pc["name"]}', 9.4, True)
        p.path(tr(pc['cut'].exterior.coords), width=.35)
        for pts in list(pc['seams'].values()) + list(pc['extensions'].values()):
            p.path(tr(pts), stroke=SEAM, width=.25, dash=[1.8, 1])
        for pts in pc['folds'].values(): p.path(tr(pts), stroke=FOLD, width=.25, dash=[3, 1, .5, 1])
        if pc['centre']: p.path(tr(pc['centre']), stroke=MUTED, width=.2, dash=[.5, 1])
        gx = pc['grain_x']+dx
        p.arrow(gx, dy+13, gx, dy+24, both=True, width=.22)
        p.text(gx-8 if pc['key'] == 'B' else gx+2, dy+18, 'grain', 6.7, color=MUTED)
        cx = (bx+ex)/2
        p.arrow(cx-5, dy+28, cx+5, dy+28, both=True, width=.22)
        p.text(cx-5, dy+32, 'stretch', 6.7, color=MUTED)
        for key,(mx,my) in pc['marks'].items():
            p.circle(mx+dx, my+dy, .65)
            p.text(mx+dx+1.3, my+dy-1, key[0], 6.7)
        p.text(bx, ey+5, 'cut 1 / no extra allowance', 7.5)
    p.text(14, 211, 'S = shoulder match. U = underarm match. Dotted = true centre back.', 8.4)
    p.line(14,219,29,219,width=.35); p.text(33,220,'Cut line / allowances included',8.5)
    p.line(14,226,29,226,stroke=SEAM,width=.25,dash=[1.8,1]); p.text(33,227,'Sewing seam: 3 mm',8.5)
    p.line(14,233,29,233,stroke=FOLD,width=.25,dash=[3,1,.5,1]); p.text(33,234,'Fold: neck 2 / hems 4 / back 5 mm',8.5)
    p.text(14,244,'Back: match dotted centre lines for 6 mm overlap.',8)
    p.text(14,250,'Keep the back open. Follow the illustrated guide.',8)
    p.rect(145,220,50,50,stroke='#000000',width=.3)
    p.text(170,241,'50 x 50 mm',11,True,align='center')
    p.text(170,248,'measure BOTH axes',7.4,align='center')
    p.line(15,270,115,270,stroke='#000000',width=.3)
    for tick in range(0,101,10): p.line(15+tick,268,15+tick,272,stroke='#000000',width=.25)
    p.text(15,278,'0',7.5); p.text(65,278,'50',7.5,align='center'); p.text(115,278,'100 mm',7.5,align='right')
    p.footer(1, 'Print this page for cutting | No page assembly | A4 210 x 297 mm')


def _prep_page(p, pattern):
    b, d, r = (pattern['spec'][k] for k in ('body', 'design', 'reference'))
    p.header('PREPARE', 'Check the doll, then cut',
             'This draft uses the published measurements of one 139 mm Chelsea specimen [1].\n'
             'Mattel advertises HXM95 as 6 inches [2]; height alone does not determine clothing fit.')
    p.rect(14,49,182,8,fill=WRONG)
    p.text(17,54.5,'Measurement (mm)',8.5,True)
    p.text(112,54.5,'Reference [1]',8.5,True)
    p.text(160,54.5,'Your doll',8.5,True)
    rows = [('Chest circumference',b['chest']), ('Neck circumference',b['neck']),
            ('Hip circumference',b['hip']), ('Arm / hand sleeve clearance',b['sleeve_clearance']),
            ('Underarm to cuff (sleeve inseam)',b['sleeve_inseam'])]
    for i,(name,value) in enumerate(rows):
        y = 57+i*8
        p.line(14,y+8,196,y+8,stroke=LINE,width=.18)
        p.text(17,y+5.4,name,8.8); p.text(119,y+5.4,str(value),9,True)
        p.text(161,y+5.4,'________',9,color=MUTED)
    dm = pattern['dimensions']
    p.para(14,105,182,
           f'Finished draft: chest {dm["closed_chest"]:g}; hem {dm["closed_hem"]:g}; cuff {dm["cuff_circumference"]:g}; '
           f'sleeve inseam {dm["sleeve_length"]:g}; neck opening about {dm["neck_opening"]:.1f} mm. '
           'These include ease and assume the 6 mm back overlap. This is a roomy top with a full back opening.',8.8)
    p.text(14,122,'Materials and first checks',12,True)
    p.para(14,129,182,
           'Use thin, soft off-white cotton jersey or fine stretch knit. A 20 x 20 cm scrap is ample for the five pieces. '
           'Add matching thread, a suitable fine knit needle, and low-profile sew-on hook-and-loop, trimmed to about 4 x 20 mm. '
           'Test a small, shallow zigzag or a flexible hand stitch on a scrap. Avoid bulky sweater knit for this draft.',9)
    # Original schematic: fabric loop passing over a doll hand.
    p.rect(14,151,87,56,fill='#fafbfa')
    p.text(19,159,'Check hand passage first',10,True)
    hand = [(33,185),(33,177),(31,174),(31,170),(33,169),(36,175),
            (36,166),(38,165),(39,174),(40,165),(42,165),(43,175),
            (44,167),(46,168),(46,177),(48,172),(50,173),(49,183),
            (46,189),(46,197),(36,197),(36,189),(33,185)]
    p.path(hand,fill=SOFT,stroke=MUTED,width=.35)
    p.rect(32,185,17,5,fill=WRONG,stroke=SEAM)
    p.arrow(55,191,55,175,color=SEAM)
    p.para(61,171,34,'Sew a trial loop with 34 mm between seam lines. It should pass the whole hand without force.',8.1,3.8)
    p.text(19,203,'Reference 32 mm + 2 mm ease; test your fabric.',7.3,color=MUTED)
    # Original grain/stretch schematic.
    p.rect(109,151,87,56,fill='#fafbfa')
    p.text(114,159,'Stretch around body and arms',10,True)
    p.rect(117,166,35,27,fill=SOFT,stroke=MUTED)
    for x in range(120,151,3): p.line(x,168,x,191,stroke=LINE,width=.18)
    p.arrow(122,180,147,180,both=True,color=SEAM)
    p.arrow(134,168,134,190,both=True,color=MUTED)
    p.para(158,171,32,'Grain / knit columns run along the body and sleeves. Greatest stretch goes across.',8.1,3.8)
    p.text(114,203,'Page 1 arrows show the cutting direction.',7.5,color=MUTED)
    p.text(14,217,'Sources and scope',11,True)
    p.link(14,225,'[1] Chelly Wood - Chelsea measurements (14 July 2026)',r['source'])
    p.link(20,231,'Original measurement chart / source of numeric values',r['source_image'],7.8)
    p.link(14,238,'[2] Mattel - Chelsea HXM95 product description',r['manufacturer_source'])
    p.link(14,245,'[3] Lisa Press, Phoebe&Egg - Doll Dressmaking: T-Shirts',r['construction_source'])
    p.para(14,253,182,
           'Measurements describe the author\'s specimen, not yours. The source\'s sleeve circumference can include hand clearance; '
           'it is not a measured upper-arm girth. Ease, curves, length, allowances and illustrations here are original draft choices. '
           'The straight armhole depth is inferred. Sew a trial before using the final fabric.',8,3.7)
    p.footer(2)


def _card(p, x, y, number, title, body):
    p.rect(x,y,87,106,stroke=LINE,width=.3)
    p.circle(x+7,y+8,3.5,fill=INK,stroke=INK)
    p.text(x+7,y+9.2,str(number),10,True,color=PAPER,align='center')
    p.text(x+13,y+9.4,title,11,True)
    bottom = p.para(x+5,y+69,77,body,8.8,4.0)
    if bottom > y+103:
        raise ValueError(f'instruction card {number} overflows')


def _shape(p, piece, cx, cy, scale=1, fill=SOFT, mirror_y=False, raw=False):
    pts = piece['cut' if raw else 'finished'].exterior.coords
    transform = lambda points: [(cx+scale*x,cy+scale*y*(-1 if mirror_y else 1)) for x,y in points]
    p.path(transform(pts),fill=fill,stroke=MUTED,width=.28,close=True)
    return transform


def _sew_page_one(p, pattern):
    pcs = pattern['pieces']
    p.header('SEW / 1-4', 'Prepare the body',
             'Right side = the outside of the finished garment. Wrong side = the inside.\n'
             'The following sketches are enlarged illustrations; cut only from page 1.')
    x,y=14,48
    _card(p,x,y,1,'Cut and mark',
          'Cut A, B, C, D and E once each from one layer, with all grain arrows along the knit columns. '
          'B and C are already mirrored. Transfer S, U, fold lines and dotted centre-back lines. '
          'Do not add allowances or cut any piece on a fold.')
    for pc,cx,cy in [(pcs[0],x+19,y+23),(pcs[1],x+41,y+23),
                     (pcs[2],x+66,y+23),(pcs[3],x+25,y+44),(pcs[4],x+55,y+44)]:
        _shape(p,pc,cx,cy,.43,raw=True)
        p.text(cx,cy+10,pc['key'],8,True,align='center')
    p.text(x+44,y+64,'5 fabric pieces / single layer',8,align='center',color=MUTED)

    x,y=109,48
    _card(p,x,y,2,'Prepare back edges',
          'On B and C, turn the full straight back edge 5 mm to the wrong side, on the dash-dot line. '
          'Press gently or finger-press and baste. The dotted centre-back line is not the fold. '
          'Leave the whole back opening free.')
    pc=pcs[1]
    tr=_shape(p,pc,x+35,y+22,1,fill=WRONG,raw=True)
    p.rect(x+32,y+24,5,31,fill=WARM,stroke=FOLD,width=.2)
    p.line(x+32,y+24,x+32,y+57,stroke=FOLD,width=.3,dash=[3,1,.5,1])
    p.line(x+35,y+24,x+35,y+57,stroke=MUTED,width=.25,dash=[.5,1])
    p.arrow(x+24,y+39,x+36,y+39,color=FOLD)
    p.text(x+9,y+33,'turn 5 mm',8,color=FOLD)
    p.text(x+45,y+45,'wrong side',8,color=MUTED)
    p.text(x+44,y+64,'Fold first; do not sew the backs together.',7.6,align='center',color=MUTED)

    x,y=14,165
    _card(p,x,y,3,'Sew both shoulders',
          'Place each back on the front, right sides together. Match the shoulder ends and S marks. '
          'Sew only the two shoulder seams on the dashed lines, 3 mm from the cut edge. '
          'Open the garment flat; side seams remain open.')
    cx,cy,s=x+44,y+23,.9
    _shape(p,pcs[0],cx,cy,s,fill=SOFT,raw=True)
    _shape(p,pcs[1],cx,cy,s,fill=WRONG)
    _shape(p,pcs[2],cx,cy,s,fill=WRONG)
    for key in ('shoulder_left','shoulder_right'):
        p.path([(cx+px,cy+py) for px,py in pcs[0]['seams'][key]],stroke=SEAM,width=.65,dash=[1,1])
    p.arrow(x+18,y+16,x+29,y+23,color=SEAM)
    p.arrow(x+70,y+16,x+59,y+23,color=SEAM)
    p.text(x+44,y+15,'3 mm seam allowance',8,align='center',color=SEAM)
    p.text(x+44,y+64,'A below; B and C on top, right sides together.',7.1,align='center',color=MUTED)

    x,y=109,165
    _card(p,x,y,4,'Finish the neckline',
          'With the shoulders joined, turn the neckline 2 mm to the wrong side on its fold line. '
          'Ease the tiny curve and shoulder joins gently; baste, then stitch flexibly near the raw edge. '
          'Do not stretch the opening. Trial the finish on scrap knit.')
    cx,cy,s=x+44,y+27,1.3
    # Enlarged FRONT neck detail with its actual cut edge and turn-under line.
    clipped=pcs[0]['cut'].intersection(box(-100,-10,100,23))
    p.path([(cx+s*nx,cy+s*ny) for nx,ny in clipped.exterior.coords],
           fill=WRONG,stroke=MUTED,width=.3,close=True)
    fn=pcs[0]['folds']['neck']
    p.path([(cx+s*nx,cy+s*ny) for nx,ny in fn],stroke=FOLD,width=.5,dash=[3,1,.5,1])
    p.path([(cx+s*nx,cy+s*(ny+.9)) for nx,ny in fn],stroke=SEAM,width=.25,dash=[1,1])
    p.arrow(cx,cy+18,cx,cy+8,color=FOLD)
    p.text(x+44,y+16,'2 mm turn-under / front neck detail',8,align='center',color=FOLD)
    p.text(x+44,y+64,'Ease the shoulder joins; keep the back slit open.',7.3,align='center',color=MUTED)
    p.footer(3)


def _sew_page_two(p, pattern):
    pcs=pattern['pieces']; dm=pattern['dimensions']
    p.header('SEW / 5-8', 'Add sleeves and finish',
             'Hem each cuff while it is flat. Attach sleeves before closing the body sides.\n'
             'Sew on the marked lines, keeping the fabric relaxed.')
    x,y=14,48
    _card(p,x,y,5,'Hem the cuffs flat',
          'On D and E, turn each cuff edge 4 mm to the wrong side, on its dash-dot line. '
          'Stitch close to the raw edge with a small zigzag or flexible hand stitch. '
          'Keep the sleeve sides open. The hem is a single turn, not a separate ribbed cuff.')
    p.rect(x+22,y+21,43,33,fill=WRONG,stroke=MUTED)
    p.rect(x+22,y+49,43,5,fill=WARM,stroke=FOLD)
    zig=[(x+24+i*.8,y+50.5+(i%2)*.7) for i in range(49)]
    p.path(zig,stroke=SEAM,width=.24)
    p.arrow(x+70,y+49,x+70,y+54,both=True,color=FOLD)
    p.text(x+71,y+52.5,'4 mm',7.5,color=FOLD)
    p.text(x+44,y+37,'wrong side',8,align='center',color=MUTED)
    p.text(x+44,y+64,'Flat hem first; sleeve tube later.',8,align='center',color=MUTED)

    x,y=109,48
    _card(p,x,y,6,'Attach sleeves flat',
          'Open the body at the shoulders. Put a sleeve against each arm opening, right sides together. '
          'Match S to the shoulder seam and U to both underarm ends. Sew 3 mm from the edge. '
          'The 34 mm sleeve top matches 17 mm front + 17 mm back; no gathering.')
    cx,cy,s=x+28,y+39,.59
    _shape(p,pcs[0],cx,cy,s)
    _shape(p,pcs[1],cx,cy,s,mirror_y=True)
    _shape(p,pcs[2],cx,cy,s,mirror_y=True)
    q=dm['quarter_chest']; a=dm['armhole_depth']; gap=6
    sleeve_pts=[(cx+s*(q+gap+sy),cy+s*sx) for sx,sy in pcs[3]['finished'].exterior.coords]
    p.path(sleeve_pts,fill=WRONG,stroke=MUTED,close=True)
    p.line(cx+s*q,cy-s*a,cx+s*q,cy+s*a,stroke=SEAM,width=.55,dash=[1,1])
    p.line(cx+s*(q+gap),cy-s*a,cx+s*(q+gap),cy+s*a,stroke=SEAM,width=.55,dash=[1,1])
    for yy,lbl in [(-a,'U'),(0,'S'),(a,'U')]:
        p.circle(cx+s*q,cy+s*yy,.7,stroke=SEAM)
        p.circle(cx+s*(q+gap),cy+s*yy,.7,stroke=SEAM)
        p.text(cx+s*(q+gap)+2,cy+s*yy-1,lbl,7,True,color=SEAM)
    p.text(x+44,y+17,'body opened out / sleeve wrong side up',7.4,align='center',color=MUTED)
    p.text(x+44,y+64,'Match three points; repeat for the other sleeve.',7.6,align='center',color=MUTED)

    x,y=14,165
    _card(p,x,y,7,'Close the side seams',
          'Fold the top right sides together. Match each cuff edge and underarm junction. '
          'Sew from cuff to underarm, then down the body to the raw hem edge, using the 3 mm seam allowance. '
          'Repeat on the other side. Turn right side out and test the fit.')
    cx,cy,s=x+44,y+29,.64
    q,qh,a,l,sl=(dm[k] for k in ('quarter_chest','quarter_hem','armhole_depth','body_length','sleeve_length'))
    outline=[(-q-sl,0)] + list(reversed(pcs[0]['folds']['neck'])) + [(q+sl,0),(q+sl,a),
             (q,a),(qh,l),(-qh,l),(-q,a),(-q-sl,a)]
    p.path([(cx+s*px,cy+s*py) for px,py in outline],fill=WRONG,stroke=MUTED,close=True)
    for sign in (-1,1):
        seam=[(sign*(q+sl),a),(sign*q,a),(sign*qh,l)]
        p.path([(cx+s*px,cy+s*py) for px,py in seam],stroke=SEAM,width=.65,dash=[1.1,.8])
        p.arrow(cx+sign*s*(q+sl-5),cy+s*a+4,cx+sign*s*(q+5),cy+s*a+4,color=SEAM)
    p.text(x+44,y+19,'3 mm / right sides together',8,align='center',color=SEAM)
    p.text(x+44,y+64,'One continuous seam on each side.',8,align='center',color=MUTED)

    x,y=109,165
    _card(p,x,y,8,'Hem and close the back',
          'Turn the body hem 4 mm inside and stitch. Overlap the back edges by 6 mm, aligning the dotted centre lines. '
          'Sew soft loop tape to the outside of the underlap and hook tape to the inside of the overlap, centred on those lines. '
          'Keep the back fully openable.')
    cx,cy,s=x+44,y+22,.94
    _shape(p,pcs[1],cx,cy,s)
    _shape(p,pcs[2],cx,cy,s)
    p.rect(cx-3*s,cy+3*s,6*s,30*s,fill=WARM,stroke=FOLD,width=.25)
    p.rect(cx-2*s,cy+9*s,4*s,20*s,fill=WRONG,stroke=SEAM,width=.25)
    p.line(cx,cy+2*s,cx,cy+35*s,stroke=MUTED,width=.25,dash=[.5,1])
    p.line(cx-qh*s,cy+31*s,cx+qh*s,cy+31*s,stroke=SEAM,width=.3,dash=[1,1])
    p.arrow(cx-3*s,cy-3,cx+3*s,cy-3,both=True,color=FOLD)
    p.text(x+44,y+15,'6 mm finished overlap',8,align='center',color=FOLD)
    p.text(x+67,y+37,'tape',7.5,color=SEAM)
    p.line(x+64,y+37,cx+2*s,cy+18*s,stroke=SEAM,width=.25)
    p.text(x+44,y+64,'Soft loop outside / hook inside the covering edge.',7.2,align='center',color=MUTED)
    p.footer(4, 'Fit check: hands pass, arms move, back closes without pulling, hems lie flat.')


def make_pdf(pattern, destination):
    """Write four deterministic A4 vector pages without scaling the pattern."""
    destination=Path(destination)
    c=canvas.Canvas(str(destination), pagesize=(A4[0]*mm,A4[1]*mm),
                    invariant=1, pageCompression=1)
    c.setTitle('Chelsea winter top - A4 sewing pattern and illustrated guide')
    c.setAuthor('Ulrich Warring project / OpenAI-assisted original draft')
    c.setSubject('Reference specimen measurements; original prototype, physical fitting required')
    c.setCreator('dresswork / chelsea_pattern '+VERSION)
    # PDF readers may honour this; the user must still check both print marks.
    c.setViewerPreference('PrintScaling','None')
    p=Page(c)
    for draw in (_pattern_page, _prep_page, _sew_page_one, _sew_page_two):
        draw(p,pattern)
        c.showPage()
    c.save()
