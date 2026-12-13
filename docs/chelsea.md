# Chelsea winter top — printable prototype v2

An original, simple stretch-knit top with straight sleeves and a full back
opening. The PDF contains an A4 sheet of 1:1 pattern templates followed by an
illustrated sewing guide. This is a draft for a first fabric test; no physical
fit has been verified on the user's doll.

## Reference and provenance

The reference measurements come from **one 139 mm Chelsea specimen** published
by doll-clothes designer Chelly Wood. They replace the initial draft's guessed
chest, upper-arm and hand dimensions. These are measurements of the source's
specimen, not measurements of the target doll.

| Source measurement | Reference value |
|---|---:|
| Height | 139 mm |
| Bust/chest circumference | 67 mm |
| Neck circumference | 35 mm |
| Hip circumference | 75 mm |
| Sleeve inseam | 35 mm |
| Sleeve circumference / clearance | 32 mm |

The source defines sleeve circumference by the widest arm region, including
hand spread when needed to pass the hand through. It must not be interpreted
as a measured upper-arm girth. Check hand passage on the actual doll.

Sources: [Chelly Wood's measurement article](https://chellywood.com/2026/07/14/what-are-the-sewing-measurements-for-a-mattel-chelsea-doll-tapemeasuretuesday-sewingmama/)
and [original measurement infographic](https://chellywood.com/wp-content/uploads/2026/07/Chelsea-Doll-Measurements.jpg).
[Mattel's HXM95 product page](https://shop.mattel.com/products/barbie-chelsea-doll-small-doll-wearing-removable-checked-dress-with-blonde-hair-blue-eyes-hxm95)
describes a nominal 6-inch Chelsea but supplies no sewing girths. Neither that
nominal height nor the browser's size presets establish a universal fit or a
uniform scaling rule. Measure the doll instead of scaling all dimensions by
height.

The geometry is independently drafted from the stated measurements and design
choices; no third-party pattern is copied. The source images are linked for
attribution and are not part of the printable pattern.

## Draft choices

| Feature | Value / construction |
|---|---|
| Fabric | Fine, soft stretch knit; warm off-white `#F3EFE4` is a color choice |
| Chest ease | 8 mm, giving 75 mm finished circumference |
| Hip/hem ease | 4 mm, giving 79 mm finished circumference |
| Sleeve ease | 2 mm, giving 34 mm at both attachment and cuff |
| Arm openings | Straight, 17 mm on front and 17 mm on back per sleeve |
| Seam allowance | 3 mm |
| Neck turn | 2 mm |
| Sleeve and body hems | 4 mm |
| Back closure | 5 mm turn-under on each back edge; 6 mm finished overlap |

The straight sleeve attachment is 34 mm, matching the two 17 mm arm-opening
sewing lines. Seam and fold markings distinguish the sewing dimensions from
cutting allowances. The full back opening lets the top be dressed around the
body; it does not depend on pulling the neckline over the head.

## Build and print

```bash
pip install -e '.[print]'
python tools/doll_top.py \
  --out build/chelsea/pattern.svg \
  --pdf build/chelsea/pattern-and-guide.pdf \
  --summary build/chelsea/summary.json
```

For a custom measured profile, copy the YAML into `private/` and pass
`--spec private/chelsea.yaml`. All required measurements should describe the
same doll; changing height alone does not redraft the fit.

Use the **PDF** for printing. Page 1 is A4, 210 × 297 mm, with the templates at
1:1. Select **100% / actual size** and disable “fit to page” or “shrink to
printable area.” Before cutting, measure both sides of the **50 mm test square**
and the **100 mm reference line**. Use the cut quantities and mirroring marks on
the sheet. The SVG is also an A4 millimetre document, but a browser may rescale
it when printing.

The site build generates this reference directly from the YAML. Its downloadable
PDF, SVG and summary remain the **fixed reference**; they do not follow the
atelier's sliders or exported design-selection JSON.

## Sewing and first fitting

Follow the illustrated PDF: prepare the back folds and shoulder seams, finish
the neckline and sleeve hems, attach each sleeve while the body lies open, then
close the sleeve/side seams and finish the body hem and closure. Keep the 3 mm
sewing allowance distinct from the 4 mm hems and 5 mm back folds. At this scale,
fabric thickness and bulky closures can dominate the fit.

First make a test from a scrap of the intended knit. Check chest and hip room,
hand passage, shoulder position, sleeve length, the neckline and the back
overlap. The geometry checks establish matching seam lengths and a calibrated
print layout; they do not establish fabric stretch, ease suitability, comfort
of dressing, closure behavior or physical fit. Record any correction in the
profile and rebuild before cutting the final fabric.

Project licence remains undecided. Retain the vendored three.js MIT licence
when distributing the site.

## Particular-doll photo review

The [2026-12-13 photo comparison](chelsea-photo-fit.md) adds a realistic knit
visualization, A4 fitting worksheet and machine-readable observations for the
supplied doll photographs. It identifies a sleeve-length fitting question while
preserving this reference pattern. Photograph estimates and the visualization
do not establish girths or a verified custom fit.
