import bpy
import os
import json
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.35
except Exception:
    pass

picks = [
    (0, 0.62, "01_hook_master"),
    (1, 0.14, "02_split_feet"),
    (1, 0.42, "03_split_torso"),
    (1, 0.68, "04_split_arms"),
    (2, 0.22, "05_weight_feet"),
    (2, 0.72, "06_weight_profile"),
    (3, 0.28, "07_iso_medium"),
    (3, 0.78, "08_iso_close"),
    (4, 0.42, "09_repeat_pass"),
    (4, 0.90, "10_repeat_pass3"),
    (5, 0.20, "11_sync_overhead"),
    (5, 0.74, "12_sync_wide"),
    (6, 0.30, "13_stage_track"),
    (6, 0.92, "14_stage_pose"),
    (7, 0.72, "15_final_hold"),
    (6, 0.58, "16_stage_wide"),
]
t0 = time.time()
for idx, (li, u, name) in enumerate(picks):
    ln = lines[min(li, len(lines) - 1)]
    t = ln["start"] + (ln["end"] - ln["start"]) * u
    frame = max(0, min(scene.frame_end, int(round(t * fps))))
    scene.frame_set(frame)
    scene.render.filepath = os.path.join(OUT, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("PROOF_FRAME", name, "frame", frame, "t", round(t, 2))
print("PROOFS_DONE", round(time.time() - t0, 1))
