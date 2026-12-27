import bpy
import sys
import os
import json
import time
import math
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (clear_scene, configure_render, add_camera, add_area_light, get_coll, link_obj)
from characters import CAST_SPECS, CAST_BY_ID
from avatars import build_avatar_character, setup_clips, bake_frame
from env import build_studio, build_stage
from choreo import (ORDER, FPS, STAGE_X, make_actions_linear, JiggleSim)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EP = os.path.join(ROOT, "blender", "episode")
os.makedirs(EP, exist_ok=True)


def load_timing():
    for p in (os.path.join(EP, "audio", "timing.json"), os.path.join(ROOT, "output", "v2", "timing.json")):
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
    raise RuntimeError("timing.json missing; run blender/audio_v2.py first")


def main():
    t0 = time.time()
    clear_scene()
    scene = bpy.context.scene
    configure_render(scene, 1080, 1920, FPS, 'BLENDER_EEVEE_NEXT', samples=16)
    # bright high-key daylight world to match the airy studio
    w = bpy.data.worlds.new("LorrieEX_World")
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.56, 0.63, 0.72, 1.0)
    bg.inputs['Strength'].default_value = 0.28
    scene.world = w

    studio = build_studio()
    stage = build_stage(offset=(STAGE_X, 0.0, 0.0))
    # cinematic colour separation: hard magenta / cyan rims on the studio cast
    add_area_light("LIGHT_Cine_RimPink", (-1.8, 1.7, 2.7), (0.0, 0.05, 1.25), 160,
                   color=(1.0, 0.20, 0.45), size=1.2)
    add_area_light("LIGHT_Cine_RimCyan", (1.8, 1.4, 2.5), (0.0, 0.05, 1.25), 140,
                   color=(0.20, 0.65, 1.0), size=1.2)
    print("SETS_DONE", round(time.time() - t0, 1))

    chars = {}
    for spec in CAST_SPECS:
        c = build_avatar_character(spec)
        chars[spec["id"]] = c
        print("CHAR", spec["id"], round(time.time() - t0, 1), "meshes", len(c["meshes"]))
    print("CAST_DONE", round(time.time() - t0, 1))

    # film camera
    cam = add_camera("CAM_Film", (0.0, -2.8, 1.28), (0.0, 0.1, 1.12), lens=45.0)
    scene.camera = cam
    cam.rotation_mode = 'XYZ'
    cam.data.dof.use_dof = True

    timing = load_timing()
    lines = timing["lines"]
    total = float(timing["total"])
    fps = int(timing.get("fps", 30))
    nframes = max(1, int(round(total * fps)))
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.frame_start = 0
    scene.frame_end = nframes - 1

    jiggles = {}
    for key in ORDER:
        ch = chars[key]
        lorrie = key == "lorrie"
        jiggles[key] = JiggleSim(ch.get("jiggle_keys", []), fps=fps,
                                 soft=1.45 if lorrie else 1.15,
                                 amp=1.35 if lorrie else 1.08)

    setup_clips(chars, lines, timing)
    print("BAKE_START", nframes, "frames")
    # precompute line boundaries for lookup
    for f in range(nframes):
        t = f / float(fps)
        li = 0
        for i in range(len(lines)):
            if t >= lines[i]["start"] - 1e-6:
                li = i
        line = lines[li]
        bake_frame(chars, cam, li, t, line, timing, jiggles, f)
        if f % 120 == 0:
            print("BAKED", f, "/", nframes, "line", li, round(time.time() - t0, 1))
    make_actions_linear()
    print("BAKE_DONE", round(time.time() - t0, 1))

    # manifest / delivery metadata inside the blend text block
    manifest = {
        "production": "LorrieEX Blender First Production Bible v2",
        "episode": "How Mai Linhi and Other K-pop Cover Dancers Make Dancing Look So Effortless",
        "fps": fps, "frames": nframes, "duration": total,
        "resolution": [1080, 1920], "render_engine": "BLENDER_EEVEE_NEXT",
        "cast": [{"id": s["id"], "name": s["name"], "age": s["age"], "height": s["height"],
                  "ethnicity": "Korean American" if s["id"] == "lorrie" else "fictional adult",
                  "personality": s["personality"]} for s in CAST_SPECS],
        "note": "All performers are fictional adults (21+). Lorrie is Korean American; choreography is original.",
        "collections": [c.name for c in bpy.data.collections],
    }
    with open(os.path.join(EP, "episode_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    txt = bpy.data.texts.new("LorrieEX_Delivery_Manifest")
    txt.write(json.dumps(manifest, indent=2))

    # studio + stage collection organization
    for c in bpy.data.collections:
        print("COLLECTION", c.name, len(c.objects))

    blend_path = os.path.join(EP, "project_master.blend")
    scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)
    print("SAVED", blend_path, os.path.getsize(blend_path))
    print("BUILD_TOTAL", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
