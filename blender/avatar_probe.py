"""Probe: verify Rocketbox GLB import, rig, actions, orientation and lighting in Blender 4.2."""
import bpy
import os
import math
import time
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "avatar-probe")
os.makedirs(OUT, exist_ok=True)

lines = []


def log(*a):
    s = " ".join(str(x) for x in a)
    lines.append(s)
    print(s, flush=True)


def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)


def probe_one(name, render=False):
    t0 = time.time()
    clear()
    path = os.path.join(ROOT, "assets", "avatars", f"{name}.glb")
    bpy.ops.import_scene.gltf(filepath=path)
    objs = list(bpy.context.scene.objects)
    arms = [o for o in objs if o.type == 'ARMATURE']
    meshes = [o for o in objs if o.type == 'MESH']
    log("=== ", name, "objects", len(objs), "meshes", len(meshes), "arms", len(arms), "import_s", round(time.time() - t0, 2))
    log("meshes:", [(m.name, m.parent.name if m.parent else None, len(m.data.vertices), len(m.data.polygons), [a.type for a in m.modifiers]) for m in meshes])
    log("actions:", [(a.name, tuple(round(x, 1) for x in a.frame_range), len(a.fcurves)) for a in bpy.data.actions][:20])
    for arm in arms:
        log("armature", arm.name, "loc", tuple(round(v, 3) for v in arm.location),
            "rot", tuple(round(math.degrees(v), 1) for v in arm.rotation_euler),
            "scale", tuple(round(v, 3) for v in arm.scale),
            "parent", arm.parent.name if arm.parent else None,
            "bones", len(arm.data.bones), "action", arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None,
            "nla", len(arm.animation_data.nla_tracks) if arm.animation_data else 0)
        # bone rest heads for a few
        for bn in ("mixamorig:Hips", "mixamorig:Head", "mixamorig:LeftFoot"):
            b = arm.data.bones.get(bn)
            if b:
                log("  bone", bn, "head", tuple(round(v, 3) for v in b.head_local), "tail", tuple(round(v, 3) for v in b.tail_local))
    # world bbox of all meshes at imported pose
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for m in meshes:
        for c in m.bound_box:
            p = m.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], p[i])
                mx[i] = max(mx[i], p[i])
    log("bbox", tuple(round(v, 3) for v in mn), tuple(round(v, 3) for v in mx), "size", tuple(round(mx[i] - mn[i], 3) for i in range(3)))

    if render and arms:
        arm = arms[0]
        scn = bpy.context.scene
        scn.render.engine = 'BLENDER_EEVEE_NEXT'
        scn.render.resolution_x = 540
        scn.render.resolution_y = 960
        scn.render.resolution_percentage = 100
        try:
            scn.eevee.taa_render_samples = 8
        except Exception:
            pass
        try:
            scn.view_settings.view_transform = 'AgX'
            scn.view_settings.look = 'AgX - Punchy'
        except Exception:
            pass
        # play Idle / Wave
        for clip, frac in (("Idle", 0.2), ("Wave", 0.35), ("Cheer", 0.35), ("Confident", 0.6)):
            act = None
            for a in bpy.data.actions:
                if a.name.lower().endswith(clip.lower()) or clip.lower() in a.name.lower():
                    act = a
                    break
            if not act:
                continue
            if arm.animation_data is None:
                arm.animation_data_create()
            arm.animation_data.action = act
            scn.frame_set(int(frac * (act.frame_range[1] - act.frame_range[0]) + act.frame_range[0]))
            # world with simple 3-point light + floor
            for o in list(scn.objects):
                if o.type in ('LIGHT', 'CAMERA'):
                    bpy.data.objects.remove(o, do_unlink=True)
            w = bpy.data.worlds.get("W") or bpy.data.worlds.new("W")
            w.use_nodes = True
            w.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.04, 0.06, 1)
            w.node_tree.nodes["Background"].inputs[1].default_value = 0.5
            scn.world = w
            for nm, loc, tgt, en, col in (
                ("key", (-2.2, -2.6, 2.6), (0, 0, 1.2), 700, (1.0, 0.86, 0.72)),
                ("fill", (2.4, -2.2, 1.8), (0, 0, 1.2), 250, (0.55, 0.75, 1.0)),
                ("rim", (1.5, 2.6, 2.4), (0, 0, 1.3), 900, (1.0, 0.35, 0.5)),
            ):
                ld = bpy.data.lights.new(nm, 'AREA')
                ld.energy = en
                ld.color = col
                ld.size = 1.5
                lo = bpy.data.objects.new(nm, ld)
                lo.location = loc
                lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
                scn.collection.objects.link(lo)
            cd = bpy.data.cameras.new("cam")
            cd.lens = 50
            cam = bpy.data.objects.new("cam", cd)
            cam.location = (0, -3.6, 1.25)
            cam.rotation_euler = (Vector((0, 0, 1.05)) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
            scn.collection.objects.link(cam)
            scn.camera = cam
            scn.frame_set(scn.frame_current)
            scn.render.filepath = os.path.join(OUT, f"{name}_{clip}.png")
            bpy.ops.render.render(write_still=True)
            log("rendered", scn.render.filepath, "frame", scn.frame_current)
        # direction test: print head/foot positions in world at Wave
        arm.animation_data.action = next((a for a in bpy.data.actions if "Idle" in a.name), None)
        bpy.context.view_layer.update()
        pb = arm.pose.bones.get("mixamorig:Head")
        if pb:
            p = arm.matrix_world @ pb.head
            log("idle head world", tuple(round(v, 3) for v in p))
    log("done", name, round(time.time() - t0, 1))


for n in ("mei", "priya", "hannah", "sophia", "olivia"):
    try:
        probe_one(n, render=(n in ("mei", "hannah")))
    except Exception as e:
        import traceback
        log("ERROR", n, e)
        log(traceback.format_exc())

with open(os.path.join(OUT, "probe.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
print("PROBE_DONE", len(lines))
