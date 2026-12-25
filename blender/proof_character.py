import bpy
import sys
import os
import time
import math
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (clear_scene, make_mat, configure_render, add_camera, add_area_light,
                    add_sphere, add_cube, link_obj, get_coll)
from characters import build_character, CAST_BY_ID, CAST_SPECS
from env import build_studio

OUT = os.environ.get("PROOF_OUT", "/tmp/blender-proofs")
os.makedirs(OUT, exist_ok=True)

t0 = time.time()
print("BUILD_START")
clear_scene()
scene = bpy.context.scene
configure_render(scene, 540, 960, 30, 'BLENDER_EEVEE_NEXT', samples=20)

w = bpy.data.worlds.new("ProofWorld")
w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.025, 0.03, 0.04, 1.0)
bg.inputs['Strength'].default_value = 0.3
scene.world = w

studio = build_studio()
print("STUDIO_DONE", round(time.time() - t0, 1))

def render_proof(name, loc, target, lens=50.0, fstop=2.8, focus=None, w=540, h=960):
    scene.render.resolution_x = w
    scene.render.resolution_y = h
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

# hero Lorrie first, solo views
lorrie = build_character(CAST_BY_ID['lorrie'])
print("LORRIE_DONE", round(time.time() - t0, 1), "verts", len(lorrie['mesh'].data.vertices),
      "keys", lorrie['jiggle_keys'], "headverts", len(lorrie['head'].data.vertices))

render_proof("lorrie_front", (0.0, -3.35, 1.02), (0.0, 0.0, 0.94), lens=50.0, fstop=2.8, focus=(0, 0, 1.4))
render_proof("lorrie_threequarter", (1.85, -2.85, 1.28), (0.0, 0.0, 1.00), lens=52.0, fstop=2.5, focus=(0, 0, 1.3))
render_proof("lorrie_back", (1.35, 2.15, 1.22), (0.0, 0.02, 0.96), lens=52.0, fstop=2.8, focus=(0, 0, 1.2))
render_proof("lorrie_face", (0.30, -1.10, 1.60), (0.0, 0.0, 1.60), lens=78.0, fstop=2.0, focus=(0, 0, 1.62))
render_proof("lorrie_legs", (0.85, -1.45, 0.52), (0.0, 0.0, 0.48), lens=62.0, fstop=2.4, focus=(0, 0, 0.5))

# build the rest of the cast and line them up
roots = {}
for spec in CAST_SPECS:
    if spec['id'] == 'lorrie':
        ch = lorrie
    else:
        ch = build_character(spec)
        print("CHAR_DONE", spec['id'], round(time.time() - t0, 1), "verts", len(ch['mesh'].data.vertices))
    roots[spec['id']] = ch['root']
lorrie['root'].location = (-1.24, 0, 0)
roots['mina'].location = (-0.42, 0, 0)
roots['aeri'].location = (0.42, 0, 0)
roots['nova'].location = (1.24, 0, 0)
print("CAST_DONE", round(time.time() - t0, 1))
render_proof("lineup", (0.0, -4.15, 1.22), (0.0, 0.0, 0.98), lens=38.0, fstop=4.0, focus=(0, 0, 1.3), w=1280, h=720)

try:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "proof.blend"))
    print("SAVED_BLEND", os.path.getsize(os.path.join(OUT, "proof.blend")))
except Exception as e:
    print("SAVE_BLEND_FAIL", e)

print("TOTAL", round(time.time() - t0, 1))
