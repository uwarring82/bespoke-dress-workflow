# Workflow

Each stage has an input, an output that lives in the repo (or in `private/`),
and a gate before the next stage. Decisions go into `lab-notes/` as dated notes.

| # | Stage | Input | Output | Gate |
|---|---|---|---|---|
| 0 | Brief | occasion, deadline, surprise yes/no, budget | lab note | scope agreed |
| 1 | Measurements | body (direct) or garment (surprise mode) | `private/measurements.yaml` | `dresswork check` passes |
| 2 | Design | sketch, references | `specs/designs/<name>.yaml` | silhouette + details fixed |
| 3 | Fabric | swatch, supplier data | `specs/fabrics/<name>.yaml` | swatch in hand, drape judged |
| 4 | Build | specs + commit | pattern, preview, tech pack, manifest | all seam checks ✓ |
| 5 | Review | preview from several angles | lab note, spec edits | proportions accepted |
| 6 | Atelier hand-over | tech pack, pattern, preview, swatch | quote, dates | atelier confirms |
| 7 | Toile (Nessel) | atelier's toile | fitting log | corrections recorded |
| 8 | Fittings | garment basted, then sewn | fitting logs → `adjustments` → rebuild | final fit accepted |
| 9 | Final | finished dress | final manifest archived | done |

## Principles

- **Specs are the source of truth.** Every change to the garment is a change to a
  YAML file plus a rebuild. The tech pack carries the build id, so the atelier
  and we always talk about the same version.
- **Corrections flow back.** A fitting correction ("waist 1 cm too wide") becomes
  an `adjustments` entry in the measurements file or an ease change in the
  design (`specs/fittings/TEMPLATE.yaml` records which).
- **Private stays private.** Real measurements, builds made from them, and
  fitting photos live in `private/` (git-ignored).
- **The atelier decides on construction.** Our pattern communicates proportions
  and checks consistency; the tailor drafts or corrects in her own system.

## Typical timeline for a single dress

| week | step |
|---|---|
| 1 | measurements, design iteration with the preview, fabric swatches |
| 1–2 | contact 2–3 ateliers with tech pack + preview; choose; order fabric |
| 3 | toile fitting |
| 4–5 | cut, first fitting (basted) |
| 6 | second fitting, hem (circle skirts hang 24 h first), finishing |

Ateliers often close between Christmas and early January — plan around it.

## Surprise variant

Without the wearer present, steps 7–8 cannot happen before the gift. The
workflow then splits:

1. Build from garment-mode measurements (stage 1 via `docs/measuring.md`).
2. Gift = preview print / tech pack + fabric swatch, or the garment made up to
   the last fitting.
3. Toile and fittings with the wearer afterwards; the repo carries all decisions
   so far, so nothing is lost.
