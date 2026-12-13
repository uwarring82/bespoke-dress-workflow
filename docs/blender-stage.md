# Blender stage (planned)

Goal: a photographic render with real drape, as a second render stage after
the browser preview. The browser preview stays the fast iteration loop.

## Contract

- **Input:** `build/<design>/model.obj` (cm, +Y up, +Z front; objects `form`,
  `stand`, `dress`, optional `belt`) and `summary.json` (fabric stiffness and
  weight, model levels).
- **Method:** the dress mesh is already pre-shaped by `model3d.py`; Blender only
  relaxes it under gravity with the form as collider, bodice pinned above the
  waist. Fabric → cloth parameters: mass from g/m², tension/bending stiffness
  from `stiffness` (mapping in `blender/render_cloth.py`, to be calibrated).
- **Output:** `build/<design>/render.png`.

```bash
blender -b -P blender/render_cloth.py -- build/new-look/model.obj build/new-look/render.png
```

## Status

`blender/render_cloth.py` is a first draft and has **not been executed**. Open
points before it counts as working:

1. Run once on Blender 4.x; check importer axes and the pin group.
2. Calibrate stiffness → bending/tension against two real swatches (sateen,
   wool crepe) by comparing a draped circle of fabric with the simulation.
3. Petticoat as a separate collider (cone) rather than pre-shaped volume.
4. Fabric texture and colour management (sRGB swatch photo → material).
5. Add a CI job only once the script is stable (Blender in CI is heavy).
