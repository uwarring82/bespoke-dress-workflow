# bespoke-dress-workflow

[Visitor site](https://uwarring82.github.io/bespoke-dress-workflow/) · [Chelsea atelier](https://uwarring82.github.io/bespoke-dress-workflow/chelsea.html) · [Winter-look comparison and sources](https://uwarring82.github.io/bespoke-dress-workflow/chelsea-fotovergleich.html) · [A4 sewing guide](examples/chelsea-winter-top-a4.pdf)

Reproducible workflow for one-off, made-to-measure garments: from body
measurements and a design spec to a parametric pattern, a 3D pre-render and a
hand-over pack for a professional atelier — with every fitting correction fed
back into the specs so the final garment can be rebuilt from the repository.

First case: a 1950s/60s day dress in two parametric silhouettes, sharing one
bodice block.

| `new-look` | `etui` |
|---|---|
| fitted bodice, full circle skirt over petticoat, boat neck, belt | fitted bodice, pencil skirt, high boat neck |

> **Status:** public prototype. Pattern = simplified, transparent block for
> communication with the atelier, not a professional drafting system. Render =
> parametric drape model, not a cloth simulation (Blender stage scaffolded,
> not yet run). See [docs/ai-contribution.md](docs/ai-contribution.md).

## Pipeline

```
specs/measurements/*.yaml ─┐
specs/designs/*.yaml ──────┼─► pattern (bodice block + skirt) ─► seam checks
specs/fabrics/*.yaml ──────┘        │                │
                                    ▼                ▼
                         pattern.svg (1:1)   3D model ─► preview.html (offline, three.js)
                         fabric estimate        │    └─► model.obj ─► blender/ (cloth render, later)
                                    ▼           ▼
                              techpack.md (German, for the atelier) + manifest.json
                                    │
                        fittings ─► adjustments in specs ─► rebuild
```

## Quick start

```bash
pip install -e '.[dev,print]'
make reference          # builds both silhouettes for the example size-38 set
make test

# your own measurements stay out of git:
cp specs/measurements/example-from-garment.yaml private/measurements.yaml
dresswork check private/measurements.yaml
dresswork build --design specs/designs/new-look.yaml \
                --measurements private/measurements.yaml --out private/build/new-look
open private/build/new-look/preview.html
```

Optional PNG views of the render: install `pip install -e '.[snapshot]'` and
`python -m playwright install chromium`, then run
`dresswork snapshot build/new-look/preview.html`.

## Configurator and project site

`python tools/build_site.py` (after `make reference` and
`python tools/render_snapshots.py`) assembles a static site: overview, 3D
previews, pattern sheets, tech packs and a **configurator** with colour wheels
for fabric, belt, bow and piping, the family monogram W with yarn colours, and a
final step that renders detail stills and downloads the selection
(`dresswork/selection/v1`) as JSON. The site only ever uses example measurements; the exporter
refuses files under `private/`.

## Outputs (per build)

| file | content |
|---|---|
| `preview.html` | self-contained 3D pre-render (rotate, front/side/back, form on/off) |
| `pattern.svg` | pattern sheet 1:1 in mm, seam + cut lines, darts, grain, fold, 10 cm test square |
| `techpack.md` | German hand-over: silhouette, measurements + ease, fabric, pieces, checks, fitting plan, open questions |
| `model.obj` | geometry for the Blender stage |
| `summary.json` | machine-readable seam lengths, checks, model levels |
| `manifest.json` | input/output SHA-256, version, commit — provenance of the build |

All outputs except `manifest.json` are deterministic: the same specs and commit
give byte-identical files (tested).

## Repository map

```
specs/          measurements (example only), designs, fabrics, fitting-log template
src/dresswork/  measurements · spec · pattern/ (bodice, skirt, layout) · model3d · exports · build · cli
viewer/         preview template + vendored three.js r160 (MIT)
blender/        cloth-render stage (scaffold)
docs/           workflow, measuring guide, Blender stage, AI contribution
lab-notes/      dated decisions
private/        git-ignored: real measurements, builds, fitting photos
```

## Workflow

The full stage-by-stage process (brief → measurements → design → build →
review → atelier → toile → fittings → final) is in
[docs/workflow.md](docs/workflow.md). Measuring from a garment for a surprise
gift: [docs/measuring.md](docs/measuring.md).

## Licence

Project licensing has not yet been selected. Publication does not assign a new licence to the original project code.
Vendored three.js: MIT, see `viewer/vendor/LICENSE-three.txt`.

## Experimental doll garments

The Chelsea winter top uses a separate millimetre-scale profile, not a scaled
adult dress. The first design is a plain warm off-white (`#F3EFE4`) stretch-knit
long-sleeved top with a full back opening and straight sleeves. Its current
reference is one **139 mm Chelsea specimen measured by Chelly Wood**, with a
67 mm chest; it is not a measurement of the target doll. The draft's allowances
and ease are explicit in the [measurement profile](specs/dolls/chelsea.yaml).
Generate the A4 pattern and illustrated sewing guide:

```bash
pip install -e '.[print]'
python tools/doll_top.py \
  --out build/chelsea/pattern.svg \
  --pdf build/chelsea/pattern-and-guide.pdf \
  --summary build/chelsea/summary.json
```

The PDF's first page contains all pattern templates at 1:1 on A4 (210 × 297 mm);
the following pages illustrate assembly. Print at **100% / actual size**, with
page fitting disabled, and measure the **50 mm square and 100 mm line** before
cutting. Confirm the doll's chest, hips, sleeve length and hand passage, then sew
a test in the intended knit. Advertised height alone is not a sewing size.
See [the handoff, sources and fit limitations](docs/chelsea.md).

The [particular-doll photo comparison](docs/chelsea-photo-fit.md) adds a realistic
cream knit visualization and a two-page A4 fitting worksheet. Its approximate
photo observations guide a sleeve trial; they do not establish girths or a
verified custom fit. The original reference cutting pattern is preserved.

The atelier links to a German visitor page with the front/back **AI concept**,
the qualified photo comparison, the separate Mattel and independent specimen
sources, the [two-page A4 fitting worksheet](https://uwarring82.github.io/bespoke-dress-workflow/pattern/chelsea-photo-fit-a4.pdf)
and the [review JSON](https://uwarring82.github.io/bespoke-dress-workflow/data/chelsea-photo-review-2026-12-13.json).
The full comparison, source review, reference guide and AI contribution are
also published as readable HTML. The original photographs are not published.
[Issue #1](https://github.com/uwarring82/bespoke-dress-workflow/issues/1) remains
open for the deferred direct measurements and physical fitting.

### Public configurator (GitHub Pages)

The Pages workflow builds the public reference examples and deploys `site/` on
pushes to `main`. In GitHub repository Settings → Pages, select GitHub Actions
as the source. Locally:

```bash
pip install -e '.[dev,print,snapshot]' markdown
make reference
python -m playwright install chromium
python tools/render_snapshots.py
python tools/build_site.py
python tools/check_publication.py
python tools/check_configurators.py
python -m http.server 8000 --directory site
```

On Linux, use `python -m playwright install --with-deps chromium` when Chromium's
system libraries are missing. The Pages workflow installs these automatically.
Run `python tools/check_configurators.py` after building the site to exercise
both real WebGL views and their native downloads, as the deployment does. It
also checks the Chelsea publication at 1100, 390 and 320 px widths, source
citations, navigation, image loading and the worksheet/review downloads.
Both browser scripts accept `--chrome /path/to/chromium` for an existing
Chromium installation.

The Pages build and its publication/browser checks run on pull requests;
deployment runs only from `main`. A generated `publication.json` records the
commit and hashes of the twelve Chelsea pages/assets. After deployment, check
the served files rather than relying on a successful build alone:

```bash
python tools/check_publication.py \
  --base-url https://uwarring82.github.io/bespoke-dress-workflow/ \
  --expected-commit FULL_DEPLOYED_COMMIT_SHA
```

The worksheet is rebuilt with authenticated reference inputs during every
site build. A stale committed PDF fails the build; the print extra pins
ReportLab 4.4.9 for byte-reproducible output. To update the worksheet after an
intentional supplement change, run `python tools/chelsea_photo_fit.py`. Its
baseline hash checks remain active.

Each site build regenerates the Chelsea reference SVG, printable PDF with
illustrated guide, and measurement/seam summary from the current YAML.
The Chelsea atelier supports two provisional size presets, individual
height/chest/arm controls, color selection and JSON export. Its 3D view is a
geometric preview, not cloth simulation. **The downloaded PDF and SVG are the
fixed 139 mm reference and do not follow the browser sliders.** The adult
configurator remains at reference size 38.


## Source history

The four original signed commits from the supplied project are retained in
`history/original-source.bundle`, with original head
`9e266e50c6a1d656c8ea4d501e73bd71a7f2674a`. That history is available under
`archive/original-source`; the public integration connects it to the current
source snapshot without rewriting its signed objects. A read-only workflow
verifies the bundle, archive branch and ancestry.
See [history/README.md](history/README.md).
