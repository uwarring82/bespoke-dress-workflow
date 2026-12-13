# AI contribution

Initial scaffold (v0.1, 2026-12-05) was written by Claude (Anthropic) in a chat
session at U. Warring's request, from his decisions recorded in
`lab-notes/2026-12-05-kickoff.md`.

## What was generated

All code under `src/`, `tests/`, `blender/`, `viewer/preview_template.html`,
the YAML specs, and these docs.

## What is verified

- 22 automated tests (`make test`): plausible measurements, closed and valid
  pattern pieces, equal dart legs, seam-length matches (shoulder, side, waist
  seam bodice↔skirt), seam-allowance offset, body girths reproduced by the 3D
  proxy (±0.3 cm), dress outside the body, mesh validity, byte-identical
  rebuilds.
- Previews of both reference designs were rendered headlessly and inspected.

## What is not verified

- **Drafting rules** (armhole depth = bust/10 + 10.5, neck width = neck/6 + 0.5,
  suppression shares, dart placement) are simplified textbook-style choices,
  not checked against a professional system or a real toile.
- **Size table** used in garment mode is approximate, not an official standard.
- **Drape model** (fold count/amplitude from stiffness and excess hem) is
  phenomenological; not calibrated against real fabric.
- **Fabric estimate** is a bounding-box packing with margins, not a lay plan.
- **Blender stage** has never been run.

Treat the pattern as a communication and consistency tool until a toile has
been fitted and the corrections are recorded.


## Chelsea A4 revision (2026-12-13)

OpenAI-assisted work added the independent millimetre-scale knit-top generator,
A4 SVG/PDF exports and original vector sewing illustrations. The measurement
source is attributed in the PDF, YAML and `docs/chelsea.md`. The previous
illustrative body guesses were replaced by one published Chelsea specimen.
Physical fitting is still unverified. Automated geometry/print checks and a
separate construction review do not substitute for sewing a trial garment.

## Chelsea photograph review (2026-12-13)

OpenAI-assisted work compared the supplied front/back photographs with the
existing pattern, documented projected estimates, and prepared an A4 fitting
worksheet and machine-readable review. An AI-generated cream knit visualization
illustrates the design; it is not a pattern, an exact construction reproduction
or evidence of fit. Original photographs are not published. No direct girths,
fabric behavior or physical fit were verified. The reference pattern is
preserved; see [the comparison and its limits](chelsea-photo-fit.md).

## Chelsea website publication (2026-12-13)

OpenAI-assisted work added the German [visitor comparison and sources](chelsea-winter-look.md),
integrated the concept and downloads into the atelier, and converted the full
documentation into linked HTML. A separate review checked source distinctions,
fit qualifications, privacy and the preservation of the reference. The PDF now
links to durable published pages. Automated checks cover missing assets and
links, download bytes, desktop/mobile layouts, calibrated PDF geometry and
reproducibility; these checks do not establish physical fit. Direct measurements
and fitting remain deferred in issue #1.
