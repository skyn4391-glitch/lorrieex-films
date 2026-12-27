"""Rocketbox realistic cast, styling, clips, jiggle and baking for the overhaul.

Imports the MIT-licensed Rocketbox GLB avatars already in assets/avatars (the
same photographed faces, hair, hands and outfits the web preview uses) and
drives them with their own 13 mocap clips. Every cut gets a fresh held/live
clip segment, ARKit facial expressions and spring jiggle shape keys; Lorrie
gets a ported corset/stockings/heels overlay so she keeps her signature look.
"""
import bpy
import bmesh
import math
import os
import time
from mathutils import Vector, Matrix, Quaternion

from common import (
    get_coll, link_obj, move_to_coll, select_only, join_objects,
    make_mat, flat_mat, add_sphere, add_cube, add_cylinder, add_cone, add_torus,
)
import editplan
from choreo import ORDER, FPS, STAGE_X, formation, JiggleSim

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AVATAR_DIR = os.path.join(ROOT, "assets", "avatars")

AVATAR_FILES = {
    "lorrie": "mei.glb",
    "mina": "priya.glb",
    "aeri": "sophia.glb",
    "nova": "olivia.glb",
}
KEEP_ORIGINAL = ["Body", "Hair", "Outfit_original", "Skin_original", "Shoes"]
KEEP_FORMAL = ["Body", "Hair", "Outfit_formal", "Skin_formal", "Shoes"]

CLIPS = ["Idle", "Wave", "Confident", "Argue", "Cheer", "Laugh", "Clap", "Think", "Shrug"]

# Held-pose fractions from the clip-sheet review (each is a strong single pose).
CLIP_HOLDS = {
    "Idle": [0.20, 0.50, 0.78],
    "Wave": [0.32, 0.50],
    "Confident": [0.28, 0.50, 0.72],
    "Argue": [0.30, 0.50, 0.72],
    "Cheer": [0.30, 0.45, 0.72],
    "Laugh": [0.28, 0.60],
    "Clap": [0.30, 0.55],
    "Think": [0.30, 0.62],
    "Shrug": [0.35, 0.60],
}

# Clip pool per line for Lorrie and the other dancers (shot index cycles it).
LINE_CLIPS = {
    "lorrie": [
        ["Confident", "Wave", "Cheer"],
        ["Confident", "Wave", "Argue"],
        ["Argue", "Confident", "Wave"],
        ["Wave", "Confident", "Argue", "Cheer"],
        ["Confident", "Wave", "Cheer"],
        ["Clap", "Cheer", "Confident"],
        ["Cheer", "Wave", "Confident"],
        ["Cheer", "Wave", "Confident"],
    ],
    "other": [
        ["Cheer", "Clap", "Confident"],
        ["Idle", "Confident", "Shrug"],
        ["Idle", "Argue", "Shrug"],
        ["Clap", "Confident", "Wave"],
        ["Clap", "Clap", "Cheer"],
        ["Clap", "Cheer", "Confident"],
        ["Cheer", "Clap", "Wave"],
        ["Cheer", "Clap", "Wave"],
    ],
}

# ARKit expression presets (same shapes as the web kit).
def _both(l, r, v):
    return {l: v, r: v}


EXPRESSIONS = {
    "Neutral": {},
    "Smile": {**_both("mouthSmileLeft", "mouthSmileRight", 0.68), **_both("cheekSquintLeft", "cheekSquintRight", 0.32), **_both("eyeSquintLeft", "eyeSquintRight", 0.16)},
    "Excited": {**_both("mouthSmileLeft", "mouthSmileRight", 0.85), "jawOpen": 0.28, "browInnerUp": 0.45, **_both("browOuterUpLeft", "browOuterUpRight", 0.55), **_both("eyeWideLeft", "eyeWideRight", 0.32)},
    "Confident": {**_both("mouthSmileLeft", "mouthSmileRight", 0.32), "browOuterUpRight": 0.30, **_both("eyeSquintLeft", "eyeSquintRight", 0.15), **_both("mouthPressLeft", "mouthPressRight", 0.12)},
    "Wink": {"eyeBlinkLeft": 0.95, **_both("mouthSmileLeft", "mouthSmileRight", 0.48), "cheekSquintLeft": 0.35},
}
EXPR_KEYS = sorted({k for e in EXPRESSIONS.values() for k in e.keys()} | {"eyeBlinkLeft", "eyeBlinkRight"})

# Cast styling: tints multiply each avatar's own outfit texture.
CAST_STYLE = {
    "lorrie": {"tint": (0.62, 0.045, 0.095), "trim_frac": 0.555, "jiggle": 1.25, "satin": 0.30},
    "mina": {"tint": (0.80, 0.99, 1.04), "jiggle": 0.85},
    "aeri": {"tint": (1.02, 0.86, 1.08), "jiggle": 0.80},
    "nova": {"tint": (0.85, 0.92, 1.10), "jiggle": 0.88},
}


def _hex_rgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


def _clip_name(action_name):
    for c in CLIPS + ["Walk", "Talk", "Drink", "Phone"]:
        if action_name.startswith(c + "_") or action_name == c:
            return c
    head = action_name.split("_")[0].split(".")[0]
    return head


def _clear_nla(arm):
    if arm.animation_data is None:
        arm.animation_data_create()
    ad = arm.animation_data
    ad.action = None
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    return ad


def _tint_material(mat, tint):
    """Multiply a PBR base-colour texture by a tint so outfits read as cast colours."""
    if mat is None or not mat.use_nodes:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    inp = bsdf.inputs.get("Base Color")
    if inp is None or not inp.is_linked:
        if inp is not None:
            inp.default_value = (tint[0], tint[1], tint[2], 1.0)
        return
    src = inp.links[0].from_socket
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[2].default_value = (tint[0], tint[1], tint[2], 1.0)
    nt.links.new(src, mix.inputs[1])
    nt.links.new(mix.outputs[0], inp)


def _setup_materials(av_mats, cid, style, is_lorrie, outfit_mats=()):
    for m in av_mats:
        if m is None:
            continue
        if m.name.startswith("Hair") or "opacity" in m.name.lower() or "hair" in m.name.lower():
            try:
                m.blend_method = "HASHED"
            except Exception:
                pass
            try:
                m.surface_render_method = "DITHERED"
            except Exception:
                pass
            try:
                m.use_backface_culling = False
            except Exception:
                pass
            try:
                m.show_transparent_back = True
            except Exception:
                pass
        if m in outfit_mats:
            _tint_material(m, style["tint"])
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.use_nodes else None
            if bsdf is not None:
                try:
                    bsdf.inputs["Roughness"].default_value = style.get("satin", 0.58) if is_lorrie else 0.55
                except Exception:
                    pass
                try:
                    bsdf.inputs["Sheen Weight"].default_value = 0.25 if is_lorrie else 0.0
                except Exception:
                    pass


def _trim_shorts(obj, frac):
    """Cut the trousers of the original outfit into high-cut satin shorts."""
    zs = [v.co.z for v in obj.data.vertices]
    zmin, zmax = min(zs), max(zs)
    cut = zmin + frac * (zmax - zmin)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z < cut:
            kill.append(f)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(obj.data)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True
    return cut


def _rigid_bind(obj, arm, bone_name):
    """Rigidly skin an overlay mesh to one Mixamo bone."""
    select_only(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    # keep the overlay in the same root space as the armature so both scale together
    root = arm.parent if arm.parent is not None else arm
    obj.parent = root
    obj.matrix_parent_inverse = Matrix.Identity(4)
    move_to_coll(obj, "01_CHARACTERS_HERO")
    return obj


def _open_tube(name, p1, p2, r1, r2, mat, verts=24, sy=1.0):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    L = max(0.02, d.length)
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=L,
                                    end_fill_type="NOTHING", location=(p1 + p2) / 2)
    o = bpy.context.object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = d.to_track_quat("Z", "Y")
    if sy != 1.0:
        o.scale = (1.0, sy, 1.0)
    if mat is not None:
        o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def _add_lorrie_overlay(char, arm, spec, cut_z):
    """Port of the web kit's corset, stockings, garters and stilettos."""
    black = make_mat("OV_black_satin", (0.014, 0.011, 0.018), rough=0.34, spec=0.45, coat=0.08, bump_strength=0.0)
    crimson = make_mat("OV_crimson", _hex_rgb("#a31731"), rough=0.28, spec=0.55, coat=0.2, bump_strength=0.0)
    redsole = make_mat("OV_redsole", _hex_rgb("#b01824"), rough=0.36, spec=0.5, bump_strength=0.0)
    gold = make_mat("OV_gold", _hex_rgb("#ffd36b"), rough=0.18, metal=1.0, bump_strength=0.0)
    stocking = make_mat("OV_stocking", (0.016, 0.012, 0.020), rough=0.42, spec=0.38, coat=0.08, bump_strength=0.0)

    bones = arm.data.bones
    def bh(n):
        b = bones.get("mixamorig:" + n)
        return b.head_local.copy(), b.tail_local.copy()

    # ---- waist corset (under the bust, tapered at the natural waist) ------
    sp0, _ = bh("Spine")
    sp1, _ = bh("Spine1")
    sp2, _ = bh("Spine2")
    h = 0.195
    zc = sp1.z - 0.020
    z_bot = zc - h / 2
    z_top = zc + h / 2
    parts = []
    parts.append(_open_tube("corset_shell", (0, 0, z_bot), (0, 0, z_top),
                            0.149, 0.132, black, verts=32, sy=0.76))
    for zz, rr in ((z_bot, 0.149), (z_top, 0.132), (z_bot + 0.025, 0.146)):
        t = add_torus("corset_trim", (0, 0, zz), rr, 0.0070, crimson, seg=32, ring=8)
        t.scale = (1.0, 0.76, 1.0)
        parts.append(t)
    parts.append(add_cube("corset_buckle", (0, -0.111, zc + 0.002), (0.036, 0.010, 0.050), gold, bevel=0.004))
    for p in parts:
        if p.type == "MESH":
            for poly in p.data.polygons:
                poly.use_smooth = True
    corset = join_objects(parts, "OV_Lorrie_Corset")
    _rigid_bind(corset, arm, "mixamorig:Spine1")

    # ---- stockings, garters and stilettos ---------------------------------
    top_z = max(cut_z + 0.045, bh("LeftUpLeg")[0].z - 0.055)
    legs = (("L", "Left"), ("R", "Right"))
    for side, mix in legs:
        hip, knee = bh(f"{mix}UpLeg")[0], bh(f"{mix}Leg")[0]
        ankle = bh(f"{mix}Foot")[0]
        d_th = (knee - hip).normalized()
        top_pt = knee + (hip - knee).normalized() * max(0.08, (top_z - knee.z))
        # thigh tube is weighted to the upper leg bone
        th = _open_tube(f"stock_thigh_{side}", knee, top_pt, 0.062, 0.094, stocking, verts=24)
        _rigid_bind(th, arm, f"mixamorig:{mix}UpLeg")
        # shin + knee cap weighted to the lower leg bone
        sh = _open_tube(f"stock_shin_{side}", ankle, knee, 0.036, 0.062, stocking, verts=24)
        kn = add_sphere(f"stock_knee_{side}", knee, (0.062, 0.062, 0.062), stocking, 20, 12)
        for p in (sh, kn):
            p.data.materials.clear()
            p.data.materials.append(stocking)
            for poly in p.data.polygons:
                poly.use_smooth = True
        shin = join_objects([sh, kn], f"OV_Lorrie_Shin_{side}")
        _rigid_bind(shin, arm, f"mixamorig:{mix}Leg")
        # crimson thigh band + gold stud
        band = add_torus(f"garter_{side}", (0, 0, 0), 0.094, 0.0075, crimson, seg=28, ring=8)
        band.location = (top_pt.x, top_pt.y, top_pt.z - 0.035)
        band.scale = (1.0, 0.96, 1.0)
        stud = add_sphere(f"garter_stud_{side}", (band.location.x + 0.093, band.location.y, band.location.z),
                          (0.009, 0.007, 0.009), gold, 12, 8)
        band_j = join_objects([band, stud], f"OV_Lorrie_Band_{side}")
        _rigid_bind(band_j, arm, f"mixamorig:{mix}UpLeg")
        # stiletto pump with pointed toe, thin red sole and needle heel
        ay = ankle.y
        ax = ankle.x
        heel_parts = []
        heel_parts.append(add_cone(f"pump_toe_{side}", (ax, ay - 0.135, 0.042), 0.034, 0.012, 0.145, black,
                                   rot=(math.radians(96), 0, 0), vertices=18))
        heel_parts.append(add_sphere(f"pump_vamp_{side}", (ax, ay - 0.045, 0.060), (0.038, 0.068, 0.034), black, 20, 12))
        heel_parts.append(add_sphere(f"pump_heel_{side}", (ax, ay + 0.020, 0.078), (0.035, 0.042, 0.046), black, 18, 10))
        heel_parts.append(add_sphere(f"pump_sole_{side}", (ax, ay - 0.060, 0.005), (0.036, 0.118, 0.006), redsole, 24, 12))
        heel_parts.append(add_cone(f"pump_stiletto_{side}", (ax, ay + 0.043, 0.050), 0.0035, 0.0095, 0.100, black,
                                   vertices=12))
        strap = add_torus(f"pump_strap_{side}", (ax, ay + 0.002, ankle.z + 0.008), 0.036, 0.0045, black, seg=24, ring=8)
        strap.scale = (1.0, 1.1, 1.0)
        heel_parts.append(strap)
        heel_parts.append(add_sphere(f"pump_stud_{side}", (ax + 0.036, ay + 0.004, ankle.z + 0.008), (0.007, 0.007, 0.007), gold, 10, 8))
        for p in heel_parts:
            if p.type == "MESH":
                for poly in p.data.polygons:
                    poly.use_smooth = True
        shoe = join_objects(heel_parts, f"OV_Lorrie_Heel_{side}")
        _rigid_bind(shoe, arm, f"mixamorig:{mix}Foot")
    return {"corset": corset}


def _add_jiggle_keys(mesh_obj, spec, style):
    """Create bust/glute spring shape keys on the visible outfit mesh."""
    me = mesh_obj.data
    if me.shape_keys is None:
        mesh_obj.shape_key_add(name="Basis", from_mix=False)
    else:
        # morph target meshes already carry a Basis; reuse it
        if not me.shape_keys.key_blocks:
            mesh_obj.shape_key_add(name="Basis", from_mix=False)
    basis = me.shape_keys.key_blocks[0]
    keys = {}
    for name in ("jiggle_bust", "jiggle_bust_side", "jiggle_glute", "jiggle_glute_side"):
        kb = mesh_obj.shape_key_add(name=name, from_mix=False)
        keys[name] = kb

    def smooth(a, b, x):
        u = max(0.0, min(1.0, (x - a) / max(1e-4, b - a)))
        return u * u * (3.0 - 2.0 * u)

    for i, v in enumerate(me.vertices):
        base = basis.data[i].co
        p = base
        x, y, z = p.x, p.y, p.z
        ax = abs(x)
        # bust region (front of chest)
        wb = smooth(1.20, 1.27, z) * (1.0 - smooth(1.36, 1.43, z)) * (1.0 - smooth(0.02, 0.07, y)) * (1.0 - smooth(0.15, 0.20, ax))
        # glute region (back of hips)
        wg = smooth(0.80, 0.88, z) * (1.0 - smooth(0.97, 1.04, z)) * smooth(0.01, 0.06, y) * (1.0 - smooth(0.13, 0.18, ax))
        if wb > 0.002:
            d1 = Vector((0.0, -0.026, 0.0))
            d2 = Vector((0.014 if x > 0 else -0.014, 0.0, 0.0))
            keys["jiggle_bust"].data[i].co = base + d1 * wb
            keys["jiggle_bust_side"].data[i].co = base + d2 * wb
        if wg > 0.002:
            d1 = Vector((0.0, 0.024, 0.0))
            d2 = Vector((0.012 if x > 0 else -0.012, 0.0, 0.0))
            keys["jiggle_glute"].data[i].co = base + d1 * wg
            keys["jiggle_glute_side"].data[i].co = base + d2 * wg
    return list(keys.keys())


def build_avatar_character(spec, collection="01_CHARACTERS_HERO"):
    t0 = time.time()
    cid = spec["id"]
    style = CAST_STYLE.get(cid, {"tint": (1, 1, 1), "jiggle": 0.85})
    is_lorrie = cid == "lorrie"
    glb = os.path.join(AVATAR_DIR, AVATAR_FILES[cid])

    before_objs = set(bpy.data.objects)
    acts_before = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=glb)
    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    new_acts = [a for a in bpy.data.actions if a not in acts_before]

    arm = next(o for o in new_objs if o.type == "ARMATURE")
    meshes = [o for o in new_objs if o.type == "MESH"]
    names = {m.name.split(".")[0] for m in meshes}
    keep = KEEP_ORIGINAL if "Outfit_original" in names else KEEP_FORMAL
    kept = []
    for m in meshes:
        base = m.name.split(".")[0]
        if base in keep and base != "Icosphere":
            kept.append(m)
        else:
            bpy.data.objects.remove(m, do_unlink=True)
    if is_lorrie:
        for m in list(kept):
            if m.name.split(".")[0] == "Shoes":
                bpy.data.objects.remove(m, do_unlink=True)
                kept.remove(m)

    # root empty + armature hierarchy; scale to cast height
    root = bpy.data.objects.new(f"CHR_{cid}_Root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.25
    link_obj(root, collection)
    arm.parent = root
    arm.matrix_parent_inverse = Matrix.Identity(4)
    S = spec["height"] / 1.74
    root.scale = (S, S, S)
    arm.name = f"RIG_{cid}"
    move_to_coll(arm, collection)

    av_mats = []
    outfit_mats = []
    for m in kept:
        base = m.name.split(".")[0]
        for i, slot in enumerate(m.material_slots):
            if slot.material is None:
                continue
            if base == "Outfit_original":
                # each Rocketbox outfit shares its atlas with skin/body; give
                # the outfit its own copy so the cast tint only recolours cloth
                own = slot.material.copy()
                slot.material = own
                outfit_mats.append(own)
                av_mats.append(own)
            elif slot.material not in av_mats:
                av_mats.append(slot.material)
    _setup_materials(av_mats, cid, style, is_lorrie, outfit_mats=outfit_mats)
    for m in kept:
        move_to_coll(m, collection)
        for p in m.data.polygons:
            p.use_smooth = True

    cut_z = 0.0
    outfit = next((m for m in kept if m.name.split(".")[0] == "Outfit_original"), None)
    if is_lorrie and outfit is not None and "trim_frac" in style:
        cut_z = _trim_shorts(outfit, style["trim_frac"])

    # actions from this import only
    actions = {}
    for a in new_acts:
        clip = _clip_name(a.name)
        if clip not in actions:
            actions[clip] = a
    ad = _clear_nla(arm)

    # expression shape keys on kept meshes
    expr_meshes = []
    for m in kept:
        if m.data.shape_keys and m.data.shape_keys.key_blocks:
            blocks = m.data.shape_keys.key_blocks
            if any(k in blocks for k in ("mouthSmileLeft", "eyeBlinkLeft")):
                expr_meshes.append(m)

    # jiggle shape keys on the visibly deforming outfit
    jiggle_keys = []
    if outfit is not None:
        jiggle_keys = _add_jiggle_keys(outfit, spec, style)

    overlay = None
    if is_lorrie:
        overlay = _add_lorrie_overlay(None, arm, spec, cut_z)

    body = next((m for m in kept if m.name.split(".")[0] == "Body"), kept[0])
    char = {
        "id": cid, "arm": arm, "root": root, "meshes": kept, "mesh": body,
        "actions": actions, "style": style, "scale": S,
        "head": next((m for m in kept if m.data.shape_keys), body),
        "expr_meshes": expr_meshes, "jiggle_keys": jiggle_keys,
        "jiggle_mesh": outfit, "overlay": overlay, "height": spec["height"],
        "fps": FPS,
    }
    print("AVATAR", cid, os.path.basename(glb), "objs", len(kept), "acts", len(actions),
          "jiggle", len(jiggle_keys), "expr", len(expr_meshes), round(time.time() - t0, 2))
    return char


# ---------------------------------------------------------------------------
# NLA clip strips: one held/live mocap segment per shot cut
# ---------------------------------------------------------------------------

def _choose_clip(line_idx, cid, shot_k, shot_count, char_idx):
    pool_table = LINE_CLIPS["lorrie"] if cid == "lorrie" else LINE_CLIPS["other"]
    pool = pool_table[min(line_idx, len(pool_table) - 1)]
    return pool[(shot_k * 2 + char_idx) % len(pool)]


def setup_clips(chars, lines, timing):
    fps = int(timing.get("fps", FPS))
    total_frames = int(round(float(timing["total"]) * fps))
    for ci, key in enumerate(ORDER):
        ch = chars[key]
        arm = ch["arm"]
        ad = _clear_nla(arm)
        track = ad.nla_tracks.new()
        track.name = "SHOT_CLIPS"
        for li, line in enumerate(lines):
            shots = editplan.line_shots(line, li)
            for k, (t0, t1, st) in enumerate(shots):
                f0 = int(round(float(t0) * fps))
                f1 = int(round(float(t1) * fps))
                if f1 <= f0:
                    continue
                clip = _choose_clip(li, key, k, len(shots), ci)
                act = ch["actions"].get(clip) or ch["actions"].get("Idle")
                if act is None:
                    continue
                ar0, ar1 = act.frame_range[0], act.frame_range[1]
                span = max(1.0, ar1 - ar0)
                # slow-mo holds on cutaways for a cinematic, dance-video feel
                rate = 0.72 if (key == "lorrie" or st.get("sfx") == "tick") else 0.85
                needed = (f1 - f0) * rate
                if needed > span - 3.0:
                    needed = span - 3.0
                    rate = needed / max(1.0, (f1 - f0))
                holds = CLIP_HOLDS.get(clip, [0.4])
                frac = holds[(k + ci) % len(holds)]
                center = ar0 + frac * span
                a0 = max(ar0 + 1.0, min(ar1 - needed - 1.0, center - needed * 0.45))
                a1 = a0 + max(2.0, needed)
                strip = track.strips.new(f"{clip}_{li}_{k}", f0, act)
                strip.name = f"{clip}_{li}_{k}"
                strip.extrapolation = "NOTHING"
                strip.blend_type = "REPLACE"
                strip.blend_in = 0.0
                strip.blend_out = 0.0
                strip.use_auto_blend = False
                strip.mute = False
                strip.action_frame_start = a0
                strip.action_frame_end = a1
                strip.frame_start = f0
                strip.frame_end = f1
        ad.use_nla = True
        print("CLIPS", key, "strips", len(track.strips), "total_frames", total_frames)


# ---------------------------------------------------------------------------
# baking: camera, root blocking, expressions, jiggle (NLA drives the bodies)
# ---------------------------------------------------------------------------

def _set_expr(char, weights, blink, frame):
    for m in char["expr_meshes"]:
        blocks = m.data.shape_keys.key_blocks
        for k in EXPR_KEYS:
            blk = blocks.get(k)
            if blk is None:
                continue
            v = weights.get(k, 0.0)
            if k in ("eyeBlinkLeft", "eyeBlinkRight"):
                v = max(v, blink)
            if abs(blk.value - v) > 1e-4 or True:
                blk.value = max(0.0, min(1.0, v))
                blk.keyframe_insert(data_path="value", frame=frame)


def _line_expression(line_idx, key, u, t, line):
    if key == "lorrie":
        base = ["Smile", "Smile", "Confident", "Excited", "Confident", "Smile", "Excited", "Smile"][min(line_idx, 7)]
    else:
        base = ["Confident", "Smile", "Confident", "Smile", "Confident", "Smile", "Excited", "Excited"][min(line_idx, 7)]
    w = dict(EXPRESSIONS[base])
    # Lorrie winks at the end of the hook and final tag
    if key == "lorrie" and line_idx in (0, 3, 7):
        g = math.exp(-((u - 0.82) / 0.11) ** 2)
        if g > 0.02:
            for k, v in EXPRESSIONS["Wink"].items():
                w[k] = max(w.get(k, 0.0), v * g)
    return w


def bake_frame(chars, cam, line_idx, t, line, timing, jiggles, frame):
    scene = bpy.context.scene
    # let NLA evaluate each armature's mocap pose for this frame first
    scene.frame_set(frame)
    u = max(0.0, min(1.0, (t - line["start"]) / max(0.1, line["end"] - line["start"])))
    beat_t = t - line["start"]
    # camera from the edit plan
    cs = editplan.cam_state(line_idx, t, line)
    cam.location = Vector(cs["loc"])
    if cs.get("rot") is not None:
        cam.rotation_euler = cs["rot"]
    else:
        q = (Vector(cs["target"]) - Vector(cs["loc"])).to_track_quat("-Z", "Y")
        if cs.get("roll"):
            q = q @ Quaternion((0.0, 0.0, 1.0), math.radians(cs["roll"]))
        cam.rotation_euler = q.to_euler("XYZ")
    cam.data.lens = cs["lens"]
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = cs["fstop"]
    cam.data.dof.focus_distance = max(0.2, (Vector(cs["loc"]) - Vector(cs["focus"])).length)
    cam.keyframe_insert(data_path="location", frame=frame)
    cam.keyframe_insert(data_path="rotation_euler", frame=frame)
    cam.data.keyframe_insert(data_path="lens", frame=frame)
    cam.data.keyframe_insert(data_path="dof.focus_distance", frame=frame)
    cam.data.keyframe_insert(data_path="dof.aperture_fstop", frame=frame)

    for ci, key in enumerate(ORDER):
        ch = chars[key]
        root = ch["root"]
        fx, fy, fz, yaw = formation(line_idx, key, u, None)
        # subtle body-root life on performance lines (kept tiny to avoid foot slide)
        if line_idx in (5, 6):
            fx += 0.03 * math.sin(2 * math.pi * beat_t / 0.5555556 + ci * 1.3)
            fz += 0.012 * abs(math.sin(2 * math.pi * beat_t / 1.1111111 + ci))
        # cancel the mocap hips' horizontal drift so every dancer stays on
        # their floor mark and tight close-up framing never loses the face
        arm = ch["arm"]
        hips_pb = arm.pose.bones.get("mixamorig:Hips")
        hips_b = arm.data.bones.get("mixamorig:Hips")
        if hips_pb is not None and hips_b is not None:
            hp = hips_pb.matrix.translation
            S = ch.get("scale", 1.0)
            dx = (hp.x - hips_b.head_local.x) * S
            dy = (hp.y - hips_b.head_local.y) * S
            off = Quaternion((0.0, 0.0, 1.0), math.radians(yaw)) @ Vector((dx, dy, 0.0))
            fx -= off.x
            fy -= off.y
        root.location = (fx, fy, fz)
        root.rotation_euler = (0.0, 0.0, math.radians(yaw))
        root.keyframe_insert(data_path="location", frame=frame)
        root.keyframe_insert(data_path="rotation_euler", frame=frame)

        # facial expression + organic blink
        w = _line_expression(line_idx, key, u, t, line)
        period = 3.4 + ((ci * 7) % 5) * 0.23
        ph = (t + ci * 0.61) % period
        blink = 0.0
        if ph < 0.13:
            blink = math.sin(ph / 0.13 * math.pi) * 0.95
        _set_expr(ch, w, blink, frame)

        # jiggle spring from root movement + beat pulse
        jvals = jiggles[key].update(fx * 4.0, fz * 6.0, beat_t, key == "lorrie")
        jm = ch.get("jiggle_mesh")
        if jm is not None and jm.data.shape_keys:
            for kname in ch["jiggle_keys"]:
                kb = jm.data.shape_keys.key_blocks.get(kname)
                if kb is not None:
                    amp = 0.55 if key == "lorrie" else 0.38
                    kb.value = jvals.get(kname, 0.0) * amp
                    kb.keyframe_insert(data_path="value", frame=frame)
