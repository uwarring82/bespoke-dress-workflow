# 2026-12-05 — Configurator

## Request

Colour wheels for the dress fabric and the accessories (belt, bow, piping),
a monogram add-on with a choice of yarn colours — using the W of the family
Christmas cards — and a final selection that is kept for the definitive,
detailed render.

## What was built

- `viewer/configurator.html` → `site/konfigurator.html`: live 3D configurator
  (three.js r160) on the example size-38 geometry, both models.
- Colour wheel (hue/saturation disc + brightness, hex input, sixteen 1950s
  presets, nearest colour name) for fabric, belt, bow, piping and yarn.
- Accessories: belt, bow at the front of the belt, piping along neckline and
  armholes (paths are the boundary loops of the dress mesh,
  `model3d.boundary_loops`).
- Monogram W: outline copied unchanged from the Christmas-card design system
  (`design-system/ornamente/monogramm.js`, Giddyup outline of the 2021/22
  cards). Embroidered as a decal with procedural satin-stitch texture and bump;
  satin or contour stitch; five positions; 2–8 cm; ten named yarns (three
  metallic, default gold as on the card) or a custom yarn colour.
- Final selection: stored in the artifact database at `auswahl/final` (history
  in `auswahl-verlauf`), schema `dresswork/selection/v1`; six detail stills
  (full view, back, monogram, neckline, waist, fabric and hem) with shadows and
  a weave bump map; YAML snippet to copy, JSON and JPEG downloads.
- Dress mesh now carries UVs (cm) and periodic normals; belt can be forced on
  for either model.

## Open

- Feed `auswahl/final` back into the Python pipeline (design override) and the
  Blender stage for the definitive photographic render.
- Embroidery size and stitch density to be confirmed with the atelier.
