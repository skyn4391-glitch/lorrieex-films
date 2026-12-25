import bpy
import sys
import os
import time
import math
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (clear_scene, make_mat, configure_render, add_camera, add_area_light,
                    add_sphere, add_cube, link_obj, get_coll)
from characters import build_character, CAST_BY_ID
from env import build_studio

OUT = os.environ.get("PROOF_OUT", "/tmp/blender-proofs")
os.makedirs(OUT, exist_ok=True)

t0 = time.time()
print("BUILD_START")
clear_scene()
scene = bpy.context.scene
configure_render(scene, 540, 960, 30, 'BLENDER_EEVEE_NEXT', samples=24)

# neutral dark world for the proof
w = bpy.data.worlds.new("ProofWorld")
w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.03, 0.035, 0.045, 1.0)
bg.inputs['Strength'].default_value = 0.35
scene.world = w

# studio
studio = build_studio()
print("STUDIO_DONE", round(time.time() - t0, 1))

# hero dancer Lorrie
char = build_character(CAST_BY_ID['lorrie'])
print("CHAR_DONE", round(time.time() - t0, 1), "verts", len(char['mesh'].data.vertices),
      "headverts", len(char['head'].data.vertices))

# helper to render a proof view
def render_proof(name, loc, target, lens=50.0, fstop=2.8, focus=None):
    cam = add_camera(f"CAM_{name}", loc, target, lens=lens)
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = fstop
    if focus is not None:
        cam.data.dof.focus_distance = (Vector(loc) - Vector(focus)).length
    scene.camera = cam
    scene.render.filepath = os.path.join(OUT, f"{name}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name, round(time.time() - t, 1), "s", os.path.getsize(scene.render.filepath))
    cam.hide_render = True

# full-body front, three-quarter, face close-up, studio wide
render_proof("lorrie_front", (0.0, -3.55, 1.05), (0.0, 0.0, 0.96), lens=52.0, fstop=2.8, focus=(0, 0, 1.4))
render_proof("lorrie_threequarter", (1.9, -2.95, 1.30), (0.0, 0.0, 1.02), lens=55.0, fstop=2.5, focus=(0, 0, 1.3))
render_proof("lorrie_face", (0.32, -1.15, 1.62), (0.0, 0.0, 1.60), lens=78.0, fstop=1.9, focus=(0, 0, 1.62))
render_proof("lorrie_calves", (0.95, -1.35, 0.62), (0.0, 0.0, 0.55), lens=65.0, fstop=2.2, focus=(0, 0, 0.55))
# hide character for the empty studio wide? keep her in frame
render_proof("studio_wide", (0.25, -4.5, 1.35), (0.0, 0.35, 1.15), lens=30.0, fstop=4.0, focus=(0, 0, 1.2))

# speed / look comparison with Cycles on the hero frame
from common import configure_render
configure_render(scene, 540, 960, 30, 'CYCLES', samples=24)
render_proof("lorrie_front_cycles", (0.0, -3.55, 1.05), (0.0, 0.0, 0.96), lens=52.0, fstop=2.8, focus=(0, 0, 1.4))

# save proof blend
try:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "proof.blend"))
    print("SAVED_BLEND", os.path.getsize(os.path.join(OUT, "proof.blend")))
except Exception as e:
    print("SAVE_BLEND_FAIL", e)

print("TOTAL", round(time.time() - t0, 1))
