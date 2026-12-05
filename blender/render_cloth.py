"""Blender stage (scaffold, NOT YET EXECUTED): cloth-simulated render from model.obj.

Status: interface contract + first draft. This script has not been run yet —
treat every parameter below as a starting point. See docs/blender-stage.md.

Usage (Blender 4.x):
    blender -b -P blender/render_cloth.py -- build/new-look/model.obj build/new-look/render.png

Contract with the Python pipeline:
    * model.obj, units cm, +Y up, +Z front, objects: form, stand, dress, [belt]
    * the dress mesh is the *pre-shaped* garment from model3d.py; the cloth
      simulation only relaxes it under gravity with the form as collider
    * fabric parameters come from summary.json -> design fabric (stiffness 0..1)
"""

import json
import math
import sys
from pathlib import Path

import bpy  # noqa: provided by Blender

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
obj_path = Path(argv[0])
out_path = Path(argv[1]) if len(argv) > 1 else obj_path.with_name("render.png")
summary = json.loads((obj_path.parent / "summary.json").read_text()) if (obj_path.parent / "summary.json").exists() else {}

bpy.ops.wm.read_factory_settings(use_empty=True)
# OBJ importer (Blender >= 3.3); axes: OBJ is +Y up already
bpy.ops.wm.obj_import(filepath=str(obj_path), forward_axis="NEGATIVE_Z", up_axis="Y")
scale = 0.01  # cm -> m
for ob in bpy.context.scene.objects:
    ob.scale = (scale, scale, scale)

objs = {ob.name.split(".")[0]: ob for ob in bpy.context.scene.objects}

# --- collider -------------------------------------------------------------
form = objs.get("form")
if form:
    form.modifiers.new("Collision", "COLLISION")
    form.collision.thickness_outer = 0.003

# --- cloth ----------------------------------------------------------------
dress = objs["dress"]
cloth = dress.modifiers.new("Cloth", "CLOTH")
s = cloth.settings
fabric = summary.get("fabric", {})
stiffness = float(fabric.get("stiffness", 0.5))
s.quality = 8
s.mass = float(fabric.get("weight_gsm", 180)) / 1000.0  # kg/m^2
s.tension_stiffness = 15 + 35 * stiffness
s.compression_stiffness = s.tension_stiffness
s.bending_stiffness = 0.05 + 2.0 * stiffness
cloth.collision_settings.use_self_collision = True
# pin the bodice: vertex group of everything above the waist.
# The importer converts OBJ +Y-up to Blender +Z-up, so height is co.z (still cm
# in mesh data; the object scale converts to metres).
waist_h = summary.get("model", {}).get("levels_cm", {}).get("waist", 100.0)
vg = dress.vertex_groups.new(name="pin")
vg.add([v.index for v in dress.data.vertices if v.co.z >= waist_h - 1.0], 1.0, "REPLACE")
s.vertex_group_mass = "pin"

scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 60
for f in range(1, 61):
    scene.frame_set(f)

# --- camera, light, render -------------------------------------------------
cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (1.2, -3.6, 1.15)
cam.rotation_euler = (math.radians(86), 0, math.radians(18))
scene.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.render.resolution_x, scene.render.resolution_y = 1200, 1500
scene.render.filepath = str(out_path)
bpy.ops.render.render(write_still=True)
print(f"wrote {out_path}")
