import bpy
import os
import sys
import json
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))
import editplan
EP = os.path.join(ROOT, "blender", "episode")
OUT = os.environ.get("PROOF_OUT", os.path.join(ROOT, "output", "blender-v2-proofs"))
os.makedirs(OUT, exist_ok=True)

with open(os.path.join(EP, "audio", "timing.json"), "r", encoding="utf-8") as f:
    timing = json.load(f)
lines = timing["lines"]
fps = timing.get("fps", 30)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
try:
    scene.eevee.taa_render_samples = 8
except Exception:
    pass
scene.render.resolution_x = 360
scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Punchy'
except Exception:
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
try:
    scene.view_settings.exposure = 0.18
except Exception:
    pass

# One proof per signature shot of the Zack-style edit (line, shot index, name).
PICKS = [
    (0, 0, "01_hook_detail"),
    (0, 2, "02_hook_group"),
    (1, 1, "03_feet_insert"),
    (1, 2, "04_torso_insert"),
    (1, 3, "05_arms_insert"),
    (2, 1, "06_weight_feet"),
    (2, 3, "07_weight_face"),
    (3, 2, "08_shoulders"),
    (3, 3, "09_chest"),
    (3, 4, "10_arms"),
    (4, 2, "11_repeat_rear"),
    (5, 0, "12_formation_overhead"),
    (5, 4, "13_sync_wide"),
    (6, 1, "14_stage_face"),
    (6, 3, "15_stage_body"),
    (7, 1, "16_final_hero"),
]
t0 = time.time()
for li, shot_i, name in PICKS:
    ln = lines[min(li, len(lines) - 1)]
    shots = editplan.line_shots(ln, li)
    a, b, st = shots[min(shot_i, len(shots) - 1)]
    t = a + (b - a) * 0.55
    frame = max(0, min(scene.frame_end, int(round(t * fps))))
    scene.frame_set(frame)
    scene.render.filepath = os.path.join(OUT, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("PROOF_FRAME", name, "frame", frame, "t", round(t, 2))
print("PROOFS_DONE", round(time.time() - t0, 1))
