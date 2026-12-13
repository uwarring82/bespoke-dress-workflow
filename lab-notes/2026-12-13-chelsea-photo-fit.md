# 2026-12-13 — Chelsea photo-informed winter fit

Compared two supplied doll photographs with baseline
`8c65bae5b433743a0e87436979af9844a5c78915`; see the
[review and deliverables](../docs/chelsea-photo-fit.md).
The reference YAML, cutting SVG and sewing PDF are preserved.

The apparent inner-arm length (26–30 mm) motivates a trial against the 35 mm
reference, not a confirmed correction. Projection, armhole placement and drape
remain unresolved. No girths were inferred or physical fit validated. Original
photographs are not published.

Code inspection and in-memory drafting confirmed the reference sleeve's
40 × 42 mm cutting rectangle. Three recorded body-length fields do not affect
geometry; this limitation is documented. The viewer remains a separate form
study.

Measurements are deferred; no action is needed now.
[Issue #1](https://github.com/uwarring82/bespoke-dress-workflow/issues/1)
remains open for direct measurements, scrap fitting and a separate corrected
profile. This documentation does not resolve it. Hand knitting would also need
a gauge swatch and stitch/row plan.

[The online sizing cross-check](../docs/chelsea-sizing-sources.md) records
Mattel's provisional HJY17 identification, a separate product's nominal
6-inch height, and original measurements from Wood and Caywood. These remain
separate specimens and conventions; no missing target girth is filled by
averaging them. Issue #1 remains open.

## Verification

The existing Python suite passes: 65 tests. Git blob hashes confirm that the
original Chelsea reference YAML, pattern generator, SVG, PDF and dimension
summary are unchanged. The photo-review JSON keeps all unavailable direct
measurements as null and physical fit as unverified. The generated preview
is recorded with its prompt and input/output hashes; it is not dimensionally
validated. The printable worksheet has its own reproducible builder.

The two-page worksheet rebuilds byte-identically. Both pages are A4 and were
rendered and visually inspected. Vector checks confirm the 40 x 42 mm reference
sleeve, 50 x 50 mm calibration square and 100 mm line. The PDF requests no
print scaling; printer settings still need 100% / actual size.

Rebuild the supplement with `python tools/chelsea_photo_fit.py`. Its input
checks authenticate the dated reference files and preview asset. No website
or existing pattern-generation behavior was changed.

## Publication follow-up

The subsequent publication work adds the preview, comparison, source review,
worksheet and JSON to the Chelsea atelier and GitHub Pages build. It preserves
the reference inputs and replaces the worksheet's feature-branch links with
durable public URLs. See [the publication handoff](2026-12-13-chelsea-pages.md)
for the reviewed implementation, validation and final deployment receipt.
