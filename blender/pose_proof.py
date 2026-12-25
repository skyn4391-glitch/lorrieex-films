import bpy
import sys
import os
import time
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (clear_scene, configure_render, add_camera, apply_pose)
from characters import build_character, CAST_BY_ID
from env import build_studio

OUT = os.environ.get("PROOF_OUT", "/tmp/blender-poses")
os.makedirs(OUT, exist_ok=True)
clear_scene()
scene = bpy.context.scene
configure_render(scene, 400, 640, 30, 'BLENDER_EEVEE_NEXT', samples=12)
w = bpy.data.worlds.new("PoseWorld")
w.use_nodes = True
bg = w.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.025, 0.03, 0.04, 1.0)
bg.inputs['Strength'].default_value = 0.3
scene.world = w
build_studio()
char = build_character(CAST_BY_ID['lorrie'])
arm = char['arm']


def pose_neutral():
    return {
        "hips_off": (0, 0, -0.015),
        "upperarm_L": (0, -8, 0), "upperarm_R": (0, 8, 0),
        "forearm_L": (-12, 0, 0), "forearm_R": (-12, 0, 0),
        "head": (0, 0, 0),
    }


def pose_hip_pop():
    return {
        "hips_off": (0.050, 0, -0.035), "hips": (0, -10, 6),
        "spine": (2, 6, -4), "chest": (-4, 5, -8),
        "neck": (0, -2, 2), "head": (2, -6, 8),
        "upperarm_L": (4, -26, 0), "forearm_L": (-15, 96, 0), "hand_L": (0, 0, -15),
        "upperarm_R": (8, 30, 0), "forearm_R": (-22, -18, 0), "hand_R": (0, 0, 10),
    }


def pose_reach_up():
    return {
        "hips_off": (-0.035, 0, -0.025), "hips": (0, 8, -6),
        "spine": (0, -5, 5), "chest": (-5, -6, 10), "head": (2, 6, -8),
        "upperarm_L": (-12, -146, 0), "forearm_L": (-18, -28, 0), "hand_L": (0, 0, 12),
        "upperarm_R": (10, 38, 0), "forearm_R": (-32, -15, 0),
    }


def pose_hands_face():
    return {
        "hips_off": (0.0, 0.02, -0.025), "hips": (0, 0, 0),
        "spine": (-4, 0, 0), "chest": (-8, 0, 0), "head": (6, 0, 6),
        "upperarm_L": (-58, -24, 0), "forearm_L": (-102, 26, 0), "hand_L": (-15, 20, 0),
        "upperarm_R": (-58, 24, 0), "forearm_R": (-102, -26, 0), "hand_R": (-15, -20, 0),
    }


def pose_hair_stroke():
    return {
        "hips_off": (0.060, 0, -0.045), "hips": (0, -12, 8),
        "spine": (2, 8, -6), "chest": (-6, 6, -10),
        "neck": (2, -4, 5), "head": (4, -10, 12),
        "upperarm_L": (-20, -108, 0), "forearm_L": (-42, 70, 0), "hand_L": (-10, 18, 0),
        "upperarm_R": (8, 34, 0), "forearm_R": (-20, -86, 0), "hand_R": (0, 0, 12),
    }


def pose_flirty_kick():
    return {
        "hips_off": (-0.045, -0.01, -0.055), "hips": (4, 12, -8),
        "spine": (4, -7, 6), "chest": (-2, -6, 10), "head": (0, 5, -8),
        "upperarm_L": (12, 26, 0), "forearm_L": (-18, 24, 0),
        "upperarm_R": (-32, 64, 0), "forearm_R": (-36, -88, 0),
        "feet": {"L": (0.02, -0.06, 0.0, 12), "R": (-0.03, -0.24, 0.09, -15)},
    }


poses = [
    ("pose_01_neutral", pose_neutral()),
    ("pose_02_hip_pop", pose_hip_pop()),
    ("pose_03_reach_up", pose_reach_up()),
    ("pose_04_hands_face", pose_hands_face()),
    ("pose_05_hair_stroke", pose_hair_stroke()),
    ("pose_06_flirty_kick", pose_flirty_kick()),
]

cam = add_camera("CAM_Pose", (1.35, -3.35, 1.15), (0.0, 0.0, 0.96), lens=46.0)
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 3.2
cam.data.dof.focus_distance = 3.4
scene.camera = cam

# subtle jiggle shape values for a visible test in the last pose
for i, (name, pose) in enumerate(poses):
    apply_pose(arm, pose)
    for key_name in char['jiggle_keys']:
        kb = char['mesh'].data.shape_keys.key_blocks[key_name]
        kb.value = 0.0
    if i == 5:
        for key_name in char['jiggle_keys']:
            char['mesh'].data.shape_keys.key_blocks[key_name].value = 0.45
    scene.render.filepath = os.path.join(OUT, f"{name}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("POSED", name, round(time.time() - t, 1))
print("DONE")
