import bpy
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# args after --: start end outdir
argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
start = int(args[0]) if len(args) > 0 else 0
end = int(args[1]) if len(args) > 1 else 10
outdir = args[2] if len(args) > 2 else os.path.join(ROOT, "frames")

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = int(os.environ.get('PROOF_PERCENT','100'))
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
try:
    scene.eevee.taa_render_samples = int(os.environ.get('PROOF_SAMPLES', '16'))
except Exception:
    pass
try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass
try:
    scene.view_settings.exposure = -0.12
except Exception:
    pass
try:
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35
except Exception:
    pass
os.makedirs(outdir, exist_ok=True)
t0 = time.time()
for f in range(start, end):
    path = os.path.join(outdir, f"frame_{f:05d}.png")
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        continue
    scene.frame_set(f)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    done = f - start + 1
    if done % 5 == 0 or f == end - 1:
        el = time.time() - t0
        print(f"[render] {f}/{end} rate={el/max(1,done):.2f}s/frame", flush=True)
print("CHUNK_DONE", start, end, round(time.time() - t0, 1))
