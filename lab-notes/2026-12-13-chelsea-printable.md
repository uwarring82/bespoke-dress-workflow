# 2026-12-13 — Chelsea printable reference

## Revision

The initial miniature block used a nominal 152.4 mm height and guessed sewing
dimensions. The new reference uses the published measurements of one 139 mm
Chelsea specimen from [Chelly Wood](https://chellywood.com/2026/07/14/what-are-the-sewing-measurements-for-a-mattel-chelsea-doll-tapemeasuretuesday-sewingmama/):
67 mm chest, 35 mm neck, 75 mm hips, 35 mm sleeve inseam and 32 mm sleeve
clearance. The user's own doll has not been measured. No universal conversion
from advertised height to sewing girths is assumed.

## Decisions

- Keep an original straight-sleeve knit block with a full back opening.
- Separate 3 mm seams, 2 mm neck turn, 4 mm hems and 5 mm back folds; retain a
  6 mm finished back overlap.
- Deliver an A4 PDF with 1:1 templates on the first page and illustrated sewing
  instructions afterwards. Include 50 mm and 100 mm print checks.
- Generate the site's reference PDF, SVG and summary from the current YAML
  during each build. Browser sliders do not regenerate those downloads.
- Attribute the measurement source; do not copy or redistribute its patterns.

## Still to verify

Print at actual size, check both calibration marks and sew a test in the
intended knit. Physical fit, fabric stretch, hand passage and closure bulk
remain untested. See [the current handoff](../docs/chelsea.md) for measurements,
draft choices and build commands.


## Verification completed in this revision

- 65 Python tests passed: 22 existing adult-pipeline tests and 43 Chelsea tests.
- The PDF has four A4 pages. Tests inspect its actual vector paths to check the
  five printed cut-outline sizes, 50 mm square and 100 mm line independently.
- Seam-pair mismatches are zero; finished nominal chest/hem/cuff circumferences
  are 75/79/34 mm. Full hem-strip reflection and distinct closure allowances are
  checked. These are geometric values, not measurements of a sewn garment.
- All four PDF pages were rendered for visual inspection; the sewing sequence
  received an independent review.
- The static site builds and its three Chelsea downloads match the reference
  PDF, SVG and JSON. Browser controls still describe a separate schematic view.
- The GitHub repository lookup returned 404 in this session. No remote commit,
  Pages deployment or new live URL is claimed.
