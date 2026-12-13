# Chelsea winter look: photo-informed fit review

[Deutsch: Winterlook, Fotovergleich und Quellen](chelsea-winter-look.md).

Two front/back photographs supplied on 2026-12-13 inform this review of the
particular doll. The original photographs remain attachments and are not
published here. The existing pattern remains the reference for a different
specimen; no physical fitting has been completed.

[Two-page A4 comparison and fitting worksheet](../examples/chelsea-photo-fit-a4.pdf)
· [Machine-readable review](../specs/dolls/chelsea-photo-review-2026-12-13.json)
· [Manufacturer and independent sizing sources](chelsea-sizing-sources.md)

![AI visualization of the cream knit winter top, front and back](../examples/chelsea-photo-knit-preview.png)

The AI image conveys the proposed appearance. It is not an exact construction
reproduction, a calibrated scale drawing or evidence of fit. The A4 worksheet
records comparisons and fitting observations; the original cutting sheet
remains the reference.

## What the photographs support

The tape's zero is not aligned with the head. Its centimetre intervals give a
local scale, but the doll is raised above the tape's plane. Perspective, pose
and landmark selection remain unresolved. These projected ranges are not
direct measurements or statistical confidence intervals.

| Quantity | Current reference / pattern | Photograph estimate |
|---|---|---|
| Head to toes, excluding hair | 139 mm source specimen | Apparent 140–150 mm; not a calibrated true height |
| Underarm to cuff / wrist | 35 mm reference; 35 mm finished sleeve seam | Approximately 26–30 mm anatomical projection |
| Shoulder to wrist | 40 mm profile field; does not drive drafting | Approximately 38–43 mm |
| High shoulder to upper hip | 35 mm finished body length is a design choice | Approximately 29–33 mm to upper hip |
| Chest / hip / neck girth | 67 / 75 / 35 mm reference body | Cannot be established from these views |
| Arm and hand passage | 32 mm reference clearance | Must be checked around the actual hand |

The anatomical underarm projection and the garment's underarm seam have
different starting points once dressed. The shorter projection identifies a
sleeve fitting question; it does not prove a particular shortening. Do not
uniformly scale the pattern by the apparent height or derive girths from
silhouette widths.

## Exact printable dimensions and controls

At [the reviewed baseline](https://github.com/uwarring82/bespoke-dress-workflow/tree/8c65bae5b433743a0e87436979af9844a5c78915),
the [generator](https://github.com/uwarring82/bespoke-dress-workflow/blob/8c65bae5b433743a0e87436979af9844a5c78915/tools/chelsea_pattern.py)
produces 75 mm closed chest, 79 mm hem, 35 mm body length, 34 mm
sleeve/cuff circumference and approximately 38.9 mm neckline circumference.
The back overlap is 6 mm. Each sleeve attaches to 17 mm front + 17 mm back.
Its cutting rectangle is **40 × 42 mm**: 34 mm circumference plus two 3 mm
seam allowances; 35 mm length plus 3 mm attachment and 4 mm cuff allowances.

`body.sleeve_inseam` controls sleeve length; `design.body_length` controls body
length. `shoulder_to_cuff`, `collar_to_waist` and `underarm_to_waist` are recorded
and validated but do not change the generated geometry. Changing those fields
alone will not correct the fit.

The [atelier](../viewer/chelsea.html) starts with provisional 152.4 mm height,
75 mm chest and 39 mm arm controls. Its separate form study does not regenerate
the fixed reference PDF. The comparison above concerns the printable pattern.

## First fitting

Use the intended thin, fine stretch knit. Check chest, hip and neck girths,
hand passage, and actual underarm-to-desired-cuff distance directly. Trial the
original top with its full back opening; check shoulder placement before
judging sleeve length. Optionally baste a 30 mm sleeve length alongside the
35 mm reference, retaining the extension until the fit is assessed. Keep the
sleeve/hand-passage width unchanged for this length trial. Record the chosen
cuff line and body hem position before revising a separate measured profile.

This is a sewing workflow for knitted fabric. Hand knitting requires a washed
gauge swatch and a stitch/row construction plan; the sewing allowances are not
knitting instructions.

## Open tasks for a later fitting

Measurements are deferred at the user's request; no action is needed now.
[Issue #1](https://github.com/uwarring82/bespoke-dress-workflow/issues/1)
remains open for these fitting tasks:

- [ ] Measure chest, hip and neck circumferences on this doll.
- [ ] Check the widest hand/arm passage and underarm-to-desired-cuff distance.
- [ ] Fit a scrap top; record shoulder, cuff and body-hem positions.
- [ ] Record corrections in a separate target-doll profile and rebuild.
- [ ] If hand knitting is chosen, measure washed stitch/row gauge first.

The original source is [Chelly Wood's measurement article](https://chellywood.com/2026/07/14/what-are-the-sewing-measurements-for-a-mattel-chelsea-doll-tapemeasuretuesday-sewingmama/)
and [measurement infographic](https://chellywood.com/wp-content/uploads/2026/07/Chelsea-Doll-Measurements.jpg).
Its specimen and measurement definitions remain distinct from the photographed
doll. See [the reference guide](chelsea.md) for construction and printing.
