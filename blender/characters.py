"""Original Blender-built cast of four fictional adult K-pop cover dancers (bible v2)."""
import bpy
import math
import random
from mathutils import Vector, Matrix
from common import (
    add_sphere, add_cube, add_cylinder, add_cone, add_capsule, add_torus,
    add_tube_curve, join_objects, voxel_union, assign_materials, select_only,
    make_mat, flat_mat, link_obj, move_to_coll, create_humanoid_armature,
    parent_mesh_auto, fallback_skin, parent_to_bone, get_coll, add_area_light,
)


def hex_rgb(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)


# Cast identity lock. All performers are fictional, adult (21+), and not
# depictions of any real person.
CAST_SPECS = [
    {
        "id": "lorrie", "name": "Lorrie", "age": "24", "height": 1.70,
        "shoulder": 0.174, "hip": 0.116, "waist": 0.78, "bust": 1.24, "curvy": True,
        "skin": "#e3ad8b", "hair": "#191217", "hair_style": "ponytail",
        "brunette_tip": "#3a2228", "lips": "#bb4a60", "eye": "#3a2318",
        "top": "lingerie_corset", "bottom": "lingerie_bottom", "shoes": "heels",
        "top_main": "#941530", "top_trim": "#141015", "top_accent": "#e7bf6c",
        "bottom_main": "#121016", "bottom_trim": "#a6192f", "bottom_accent": "#e7bf6c",
        "shoe_main": "#141017", "shoe_trim": "#c22135", "shoe_accent": "#e7bf6c",
        "sleeve": "none", "waist_z": 1.06, "top_z": 1.43,
        "personality": "leader; precise and calm",
    },
    {
        "id": "mina", "name": "Mina", "age": "25", "height": 1.67,
        "shoulder": 0.176, "hip": 0.100, "waist": 0.92, "bust": 1.03, "curvy": False,
        "skin": "#e6b494", "hair": "#15100f", "hair_style": "long_straight",
        "brunette_tip": "#3a2418", "lips": "#b8505f", "eye": "#3a241a",
        "top": "hoodie", "bottom": "cargo", "shoes": "sneakers",
        "top_main": "#207381", "top_trim": "#f2ede2", "top_accent": "#8ad6d1",
        "bottom_main": "#2b2c31", "bottom_trim": "#17181c", "bottom_accent": "#6fc7c2",
        "shoe_main": "#f0ece4", "shoe_trim": "#1f2227", "shoe_accent": "#207381",
        "sleeve": "long", "waist_z": 1.02, "top_z": 1.43,
        "personality": "steady anchor; grounded weight transfer",
    },
    {
        "id": "aeri", "name": "Aeri", "age": "23", "height": 1.61,
        "shoulder": 0.170, "hip": 0.097, "waist": 0.91, "bust": 1.04, "curvy": False,
        "skin": "#e2b192", "hair": "#3a241e", "hair_style": "bob",
        "brunette_tip": "#6b4433", "lips": "#c25a69", "eye": "#43291e",
        "top": "tee", "bottom": "wide", "shoes": "sneakers",
        "top_main": "#e3d6f5", "top_trim": "#6650a0", "top_accent": "#fbf7ff",
        "bottom_main": "#443c66", "bottom_trim": "#e3d6f5", "bottom_accent": "#f0e7ff",
        "shoe_main": "#f7f4ef", "shoe_trim": "#6650a0", "shoe_accent": "#b9a5e6",
        "sleeve": "elbow", "waist_z": 1.04, "top_z": 1.43,
        "personality": "expressive stylist; crisp arm shapes",
    },
    {
        "id": "nova", "name": "Nova", "age": "26", "height": 1.74,
        "shoulder": 0.188, "hip": 0.104, "waist": 0.93, "bust": 1.08, "curvy": False,
        "skin": "#c99472", "hair": "#120f18", "hair_style": "waves",
        "brunette_tip": "#2b2340", "lips": "#aa4a5c", "eye": "#2e1b15",
        "top": "track_jacket", "bottom": "track", "shoes": "sneakers",
        "top_main": "#22409c", "top_trim": "#f1f3fa", "top_accent": "#86c8ff",
        "bottom_main": "#161a2a", "bottom_trim": "#cfd9f4", "bottom_accent": "#5a86ff",
        "shoe_main": "#1c2030", "shoe_trim": "#f2f4fa", "shoe_accent": "#5a86ff",
        "sleeve": "long", "waist_z": 1.03, "top_z": 1.43,
        "personality": "confident closer; long lines and big finish",
    },
]

CAST_BY_ID = {c["id"]: c for c in CAST_SPECS}


def sk(spec, x=0, y=0, z=0):
    S = spec["height"] / 1.68
    return (x * S, y * S, z * S)


def build_materials(spec):
    S = spec["height"] / 1.68
    cid = spec["id"]
    m = {}
    m["skin"] = make_mat(f"{cid}_skin", hex_rgb(spec["skin"])[:3], rough=0.46,
                         subsurface=0.22, spec=0.34, bump_strength=0.018,
                         subsurface_color=hex_rgb(spec["skin"])[:3])
    m["skin_deep"] = make_mat(f"{cid}_skin_deep", hex_rgb(spec["skin"])[:3], rough=0.5, spec=0.3)
    m["hair"] = make_mat(f"{cid}_hair", hex_rgb(spec["hair"])[:3], rough=0.34, spec=0.42,
                         coat=0.14, bump_strength=0.06, sheen=0.25)
    m["hair_hi"] = make_mat(f"{cid}_hair_hi", hex_rgb(spec["brunette_tip"])[:3], rough=0.3, spec=0.5, sheen=0.3)
    m["eye_white"] = flat_mat(f"{cid}_eye_white", (0.74, 0.72, 0.69), rough=0.12)
    m["iris"] = flat_mat(f"{cid}_iris", hex_rgb(spec["eye"])[:3], rough=0.06)
    m["pupil"] = flat_mat(f"{cid}_pupil", (0.004, 0.003, 0.003), rough=0.05)
    m["lash"] = flat_mat(f"{cid}_lash", (0.012, 0.010, 0.012), rough=0.4)
    m["brow"] = flat_mat(f"{cid}_brow", hex_rgb(spec["hair"])[:3], rough=0.5)
    m["lip"] = make_mat(f"{cid}_lip", hex_rgb(spec["lips"])[:3], rough=0.24, spec=0.6, coat=0.25)
    is_lingerie = spec["top"] == "lingerie_corset"
    m["top_main"] = make_mat(f"{cid}_top_main", hex_rgb(spec["top_main"])[:3],
                             rough=0.38 if is_lingerie else (0.84 if spec["top"] in ("hoodie", "tee") else 0.62),
                             spec=0.55 if is_lingerie else 0.24,
                             cloth=True, sheen=0.45 if is_lingerie else (0.28 if spec["top"] in ("hoodie", "tee") else 0.1))
    m["top_trim"] = make_mat(f"{cid}_top_trim", hex_rgb(spec["top_trim"])[:3], rough=0.56, spec=0.28, cloth=True, sheen=0.2)
    m["top_accent"] = make_mat(f"{cid}_top_accent", hex_rgb(spec["top_accent"])[:3],
                               rough=0.5, spec=0.3, cloth=True, sheen=0.18)
    m["bottom_main"] = make_mat(f"{cid}_bottom_main", hex_rgb(spec["bottom_main"])[:3],
                                 rough=0.88 if spec["bottom"] in ("cargo", "wide") else 0.66,
                                 spec=0.2, cloth=True, sheen=0.25 if spec["bottom"] in ("cargo", "wide") else 0.08)
    m["bottom_trim"] = make_mat(f"{cid}_bottom_trim", hex_rgb(spec["bottom_trim"])[:3], rough=0.58, spec=0.26, cloth=True)
    m["bottom_accent"] = make_mat(f"{cid}_bottom_accent", hex_rgb(spec["bottom_accent"])[:3], rough=0.5, spec=0.26, cloth=True)
    m["shoe_main"] = make_mat(f"{cid}_shoe_main", hex_rgb(spec["shoe_main"])[:3], rough=0.42, cloth=True, sheen=0.15)
    m["shoe_trim"] = make_mat(f"{cid}_shoe_trim", hex_rgb(spec["shoe_trim"])[:3], rough=0.55, cloth=True)
    m["shoe_accent"] = make_mat(f"{cid}_shoe_accent", hex_rgb(spec["shoe_accent"])[:3], rough=0.36, spec=0.4)
    m["sole"] = flat_mat(f"{cid}_sole", (0.78, 0.76, 0.72), rough=0.66)
    m["stocking"] = make_mat(f"{cid}_stocking", (0.016, 0.014, 0.020), rough=0.64, spec=0.2,
                             coat=0.0, sheen=0.12, cloth=True)
    m["lace"] = make_mat(f"{cid}_lace", hex_rgb(spec["top_main"])[:3], rough=0.55, cloth=True, sheen=0.35)
    return m


# ----------------------------------------------------------------------------
# character mesh construction
# ----------------------------------------------------------------------------

def _body_parts(spec, mats):
    S = spec["height"] / 1.68
    skin = mats["skin"]
    parts = []
    sw = spec["shoulder"]
    hw = spec["hip"]
    wst = spec["waist"]
    bust = spec["bust"]

    # torso core: refined athletic hourglass silhouette
    parts.append(add_sphere("torso_chest", sk(spec, 0, -0.004, 1.272), (0.144 * S, 0.096 * S, 0.164 * S), skin))
    parts.append(add_sphere("torso_ribs", sk(spec, 0, 0.0, 1.162), (0.126 * S * wst, 0.085 * S, 0.120 * S), skin))
    parts.append(add_sphere("torso_waist", sk(spec, 0, 0.002, 1.072), (0.104 * S * wst, 0.074 * S, 0.102 * S), skin))
    curvy = bool(spec.get("curvy"))
    glute_m = 1.28 if curvy else 1.0
    parts.append(add_sphere("pelvis", sk(spec, 0, 0.008, 0.966), (0.144 * S * (hw / 0.095), 0.103 * S, 0.124 * S), skin))
    parts.append(add_sphere("glute_L", sk(spec, 0.064, 0.064, 0.944),
                            (0.074 * S * glute_m, 0.074 * S * glute_m, 0.084 * S * glute_m), skin))
    parts.append(add_sphere("glute_R", sk(spec, -0.064, 0.064, 0.944),
                            (0.074 * S * glute_m, 0.074 * S * glute_m, 0.084 * S * glute_m), skin))
    if bust > 0.9:
        bx = 0.066
        bz = 1.282
        parts.append(add_sphere("bust_L", sk(spec, bx, -0.076, bz), (0.054 * S * bust, 0.058 * S * bust, 0.058 * S * bust), skin))
        parts.append(add_sphere("bust_R", sk(spec, -bx, -0.076, bz), (0.054 * S * bust, 0.058 * S * bust, 0.058 * S * bust), skin))

    # shoulders, collarbone and neck
    parts.append(add_sphere("shoulder_L", sk(spec, sw, 0.0, 1.374), (0.048 * S, 0.046 * S, 0.046 * S), skin))
    parts.append(add_sphere("shoulder_R", sk(spec, -sw, 0.0, 1.374), (0.048 * S, 0.046 * S, 0.046 * S), skin))
    parts.append(add_sphere("trap", sk(spec, 0, 0.010, 1.394), (0.118 * S, 0.062 * S, 0.042 * S), skin))
    parts.append(add_capsule("neck", sk(spec, 0, 0.004, 1.415), sk(spec, 0, 0.0, 1.532), 0.040 * S, 0.035 * S, skin, vertices=24))
    for sx in (-1, 1):
        parts += add_capsule(f"clav_{sx}", sk(spec, sx * 0.018, -0.057, 1.392), sk(spec, sx * 0.086, -0.048, 1.384),
                             0.0062 * S, 0.0048 * S, skin, vertices=10)

    # head (refined stylised adult proportions)
    parts.append(add_sphere("skull", sk(spec, 0, -0.004, 1.620), (0.080 * S, 0.090 * S, 0.103 * S), skin, 36, 20))
    parts.append(add_sphere("jaw", sk(spec, 0, -0.020, 1.560), (0.056 * S, 0.068 * S, 0.052 * S), skin, 28, 16))
    parts.append(add_sphere("chin", sk(spec, 0, -0.054, 1.531), (0.026 * S, 0.030 * S, 0.024 * S), skin, 20, 12))
    for sx in (-1, 1):
        parts.append(add_sphere(f"cheek_{sx}", sk(spec, sx * 0.038, -0.050, 1.586), (0.026 * S, 0.030 * S, 0.030 * S), skin, 20, 12))
        parts.append(add_sphere(f"ear_{sx}", sk(spec, sx * 0.083, 0.006, 1.606), (0.0095 * S, 0.017 * S, 0.028 * S), skin, 16, 10))
    parts.append(add_sphere("nose_bridge", sk(spec, 0, -0.091, 1.617), (0.0068 * S, 0.010 * S, 0.024 * S), skin, 16, 10))
    parts.append(add_sphere("nose", sk(spec, 0, -0.094, 1.596), (0.0090 * S, 0.013 * S, 0.017 * S), skin, 16, 12))
    for sx in (-1, 1):
        parts.append(add_sphere(f"nostril_{sx}", sk(spec, sx * 0.0078, -0.101, 1.590), (0.0052 * S, 0.0058 * S, 0.0048 * S), skin, 12, 8))

    # arms and hands (softly curled fingers)
    for side, sx in (("L", 1), ("R", -1)):
        sh = Vector(sk(spec, sw * sx, 0.0, 1.375))
        el = Vector(sk(spec, (sw + 0.055) * sx, 0.012 * sx, 1.095))
        wr = Vector(sk(spec, (sw + 0.105) * sx, -0.006, 0.842))
        parts += add_capsule(f"upperarm_{side}", sh, el, 0.043 * S, 0.036 * S, skin, vertices=24)
        parts += add_capsule(f"forearm_{side}", el, wr, 0.035 * S, 0.026 * S, skin, vertices=24)
        palm_c = wr + Vector((0.004 * sx * S, -0.006 * S, -0.048 * S))
        parts.append(add_sphere(f"palm_{side}", palm_c, (0.034 * S, 0.020 * S, 0.054 * S), skin))
        for fi in range(4):
            fx = (-0.0235 + fi * 0.0157) * S
            base = palm_c + Vector((fx, -0.003 * S, -0.042 * S))
            tip = base + Vector((0.003 * sx * S, -0.012 * S, -0.056 * S + fi * 0.003 * S))
            parts += add_capsule(f"finger_{side}_{fi}", base, tip, 0.0105 * S, 0.0082 * S, skin, vertices=12)
        thumb_base = palm_c + Vector((-0.026 * sx * S, -0.010 * S, -0.008 * S))
        thumb_tip = thumb_base + Vector((-0.024 * sx * S, -0.020 * S, -0.032 * S))
        parts += add_capsule(f"thumb_{side}", thumb_base, thumb_tip, 0.0115 * S, 0.009 * S, skin, vertices=12)

    # legs
    for side, sx in (("L", 1), ("R", -1)):
        hx = hw * sx
        hipj = Vector(sk(spec, hx, 0.0, 0.928))
        knee = Vector(sk(spec, hx + 0.004 * sx, 0.0, 0.512))
        ankle = Vector(sk(spec, hx + 0.004 * sx, 0.008, 0.100))
        parts += add_capsule(f"thigh_{side}", hipj, knee, (0.086 if curvy else 0.080) * S, (0.056 if curvy else 0.050) * S, skin, vertices=24)
        parts += add_capsule(f"shin_{side}", knee, ankle, 0.052 * S, 0.031 * S, skin, vertices=24)
        parts.append(add_sphere(f"calf_{side}", sk(spec, hx + 0.004 * sx, 0.024, 0.345), (0.046 * S, 0.050 * S, 0.080 * S), skin))
        parts.append(add_sphere(f"ankle_{side}", ankle, (0.031 * S, 0.033 * S, 0.040 * S), skin))
        parts.append(add_sphere(f"foot_{side}", sk(spec, hx + 0.004 * sx, -0.058, 0.045), (0.042 * S, 0.108 * S, 0.036 * S), skin))
    return parts


def _outfit_parts(spec, mats):
    """Garments are real shells over the body, remeshed; sleeves stay separate so they never webbing-fuse to the torso."""
    S = spec["height"] / 1.68
    sw = spec["shoulder"]
    hw = spec["hip"]
    wst = spec["waist"]
    top_main = mats["top_main"]
    bot_main = mats["bottom_main"]
    top = spec["top"]
    bottom = spec["bottom"]

    trims = []
    top_trim_parts = []
    sleeve_parts = []
    bot_stockings = []

    def ring(name, loc, major, minor, mat, scale_y=1.0, rot=(0, 0, 0)):
        o = add_torus(name, loc, major, minor, mat, rot=rot, seg=32, ring=10)
        o.scale = (1.0, scale_y, 1.0)
        trims.append(o)
        return o

    # =================== LINGERIE STAGE LOOK (Lorrie) ===================
    if top == "lingerie_corset":
        top_parts = []
        bust = spec["bust"]
        bf = bust / 1.24
        # two sculpted satin bustier cups with a sweetheart neckline and
        # natural teardrop fullness (three merged ellipsoids per side)
        for sx in (-1, 1):
            top_parts.append(add_sphere(f"cup_{sx}", sk(spec, sx * 0.080, -0.070, 1.282),
                                        (0.070 * S * bf, 0.070 * S, 0.078 * S * bf), top_main))
            top_parts.append(add_sphere(f"cup_low_{sx}", sk(spec, sx * 0.078, -0.064, 1.244),
                                        (0.062 * S, 0.064 * S, 0.052 * S), top_main))
            top_parts.append(add_sphere(f"cup_in_{sx}", sk(spec, sx * 0.056, -0.076, 1.296),
                                        (0.048 * S, 0.058 * S, 0.060 * S * bf), top_main))
        top_parts.append(add_sphere("cup_bridge", sk(spec, 0, -0.068, 1.228),
                                    (0.098 * S, 0.048 * S, 0.038 * S), top_main))
        # fitted black satin waist corset, cut clean and strapless
        top_trim_parts.append(add_sphere("corset_mid", sk(spec, 0, 0.0, 1.086), (0.116 * S, 0.088 * S, 0.118 * S), mats["top_trim"]))
        top_trim_parts.append(add_sphere("corset_low", sk(spec, 0, 0.0, 1.016), (0.134 * S, 0.100 * S, 0.060 * S), mats["top_trim"]))
        top_trim_parts.append(add_sphere("corset_high", sk(spec, 0, 0.0, 1.172), (0.126 * S, 0.094 * S, 0.060 * S), mats["top_trim"]))
        top_trim_parts.append(add_sphere("back_band", sk(spec, 0, 0.074, 1.256), (0.138 * S, 0.040 * S, 0.038 * S), mats["top_trim"]))
        # thumb-sized gold rings up the corset front edges for a couture read
        for sx in (-1, 1):
            for kz in (1.035, 1.082, 1.129):
                trims.append(add_cube(f"corset_gold_{sx}_{kz}", sk(spec, sx * 0.018, -0.091, kz),
                                      (0.010 * S, 0.007 * S, 0.010 * S), mats["top_accent"], bevel=0.003 * S))
        ring("trim_corset_bottom", sk(spec, 0, 0, 0.994), 0.140 * S, 0.010 * S, top_main, 0.78)
        trims.append(add_cube("buckle_corset", sk(spec, 0, -0.096, 1.086), (0.040 * S, 0.010 * S, 0.046 * S),
                              mats["top_accent"], bevel=0.006 * S))
    else:
        top_parts = []
        crop = top == "crop_jacket"
        if crop:
            top_parts.append(add_sphere("top_chest", sk(spec, 0, -0.010, 1.305), (0.168 * S, 0.118 * S, 0.138 * S), top_main))
            top_parts.append(add_sphere("top_ribs", sk(spec, 0, -0.002, 1.195), (0.146 * S * max(wst, 0.88), 0.104 * S, 0.105 * S), top_main))
            top_parts.append(add_sphere("top_waist", sk(spec, 0, 0.0, 1.145), (0.132 * S * max(wst, 0.88), 0.096 * S, 0.070 * S), top_main))
        else:
            top_parts.append(add_sphere("top_chest", sk(spec, 0, -0.010, 1.292), (0.170 * S, 0.118 * S, 0.152 * S), top_main))
            top_parts.append(add_sphere("top_ribs", sk(spec, 0, -0.002, 1.182), (0.150 * S * max(wst, 0.88), 0.106 * S, 0.128 * S), top_main))
            top_parts.append(add_sphere("top_waist", sk(spec, 0, 0.0, 1.092), (0.132 * S * max(wst, 0.88), 0.098 * S, 0.118 * S), top_main))
        if top == "hoodie":
            top_parts.append(add_sphere("top_hem", sk(spec, 0, 0.0, 1.030), (0.150 * S * (hw / 0.095), 0.112 * S, 0.085 * S), top_main))
            top_parts.append(add_sphere("hood", sk(spec, 0, 0.088, 1.425), (0.098 * S, 0.066 * S, 0.070 * S), top_main))
        elif top == "track_jacket":
            top_parts.append(add_sphere("top_hem", sk(spec, 0, 0.0, 1.030), (0.146 * S * (hw / 0.095), 0.110 * S, 0.080 * S), top_main))
        bust = spec["bust"]
        loose = 0.011 if top in ("hoodie", "tee", "track_jacket") else 0.007
        for sx in (-1, 1):
            top_parts.append(add_sphere(f"top_bust_{sx}", sk(spec, sx * 0.064, -0.076, 1.282),
                                        ((0.055 * bust + loose) * S, (0.054 * bust + loose) * S, (0.057 * bust + loose) * S),
                                        top_main))
        # sleeves built separately (clean capsules, unioned apart from torso)
        for side, sx in (("L", 1), ("R", -1)):
            sh = Vector(sk(spec, sw * sx, 0.0, 1.375))
            el = Vector(sk(spec, (sw + 0.055) * sx, 0.012 * sx, 1.095))
            wr = Vector(sk(spec, (sw + 0.105) * sx, -0.006, 0.842))
            r_sh, r_el, r_wr = 0.054, 0.047, 0.037
            if top in ("hoodie", "tee"):
                r_sh, r_el, r_wr = 0.060, 0.053, 0.042
            sleeve_parts += add_capsule(f"sleeve_u_{side}", sh, sh + (el - sh) * 0.36, r_sh * S, (r_sh * 0.93) * S, top_main, vertices=24)
            if spec["sleeve"] == "long":
                sleeve_parts += add_capsule(f"sleeve_m_{side}", sh + (el - sh) * 0.32, el, r_sh * 0.93 * S, r_el * S, top_main, vertices=24)
                sleeve_parts += add_capsule(f"sleeve_f_{side}", el, wr, r_el * S, r_wr * S, top_main, vertices=24)
                d = (wr - el).normalized()
                cuff = add_torus(f"TRIM_cuff_{side}", wr, r_wr * S * 1.08, 0.010 * S, mats["top_trim"],
                                 rot=tuple(d.to_track_quat('Z', 'Y').to_euler()), seg=24, ring=8)
                trims.append(cuff)
            elif spec["sleeve"] == "elbow":
                sleeve_parts += add_capsule(f"sleeve_m_{side}", sh + (el - sh) * 0.32, el, r_sh * 0.93 * S, r_el * S, top_main, vertices=24)
                d = (el - sh).normalized()
                cuff = add_torus(f"TRIM_cuff_{side}", el, r_el * S * 1.08, 0.010 * S, mats["top_trim"],
                                 rot=tuple(d.to_track_quat('Z', 'Y').to_euler()), seg=24, ring=8)
                trims.append(cuff)
            else:
                sleeve_parts += add_capsule(f"sleeve_m_{side}", sh + (el - sh) * 0.32, sh + (el - sh) * 0.70, r_sh * 0.93 * S, r_el * S, top_main, vertices=24)
        if top in ("crop_jacket", "track_jacket", "hoodie"):
            band = add_torus("TRIM_collar", sk(spec, 0, 0, 1.432), 0.056 * S, 0.016 * S, mats["top_trim"], seg=32, ring=10)
            band.scale = (1.0, 0.86, 1.0)
            trims.append(band)
        if crop:
            ring("TRIM_hem_top", sk(spec, 0, 0, 1.108), 0.132 * S * max(wst, 0.88), 0.012 * S, mats["top_trim"], 0.74)
        elif top == "tee":
            ring("TRIM_hem_top", sk(spec, 0, 0, 1.010), 0.150 * S * (hw / 0.095), 0.013 * S, mats["top_trim"], 0.74)
        else:
            ring("TRIM_hem_top", sk(spec, 0, 0, 1.016), 0.150 * S * (hw / 0.095), 0.013 * S, mats["top_trim"], 0.74)

    # =================== BOTTOMS ===================
    bot_parts = []
    if bottom == "lingerie_bottom":
        # high-cut brief, narrow gusset and bare glutes with a thong back
        bot_parts.append(add_sphere("brief_front", sk(spec, 0, -0.070, 0.982),
                                    (0.124 * S, 0.024 * S, 0.052 * S), bot_main))
        bot_parts += add_capsule("brief_gusset", sk(spec, 0, -0.054, 0.935),
                                 sk(spec, 0, 0.012, 0.905), 0.022 * S, 0.018 * S, bot_main, vertices=16)
        bot_parts += add_capsule("thong_back", sk(spec, 0, 0.156, 1.010), sk(spec, 0, 0.148, 0.900),
                                 0.008 * S, 0.006 * S, bot_main, vertices=12)
        for side, sx in (("L", 1), ("R", -1)):
            bot_parts += add_capsule(f"thong_side_f_{side}", sk(spec, sx * 0.098, -0.070, 1.012),
                                     sk(spec, sx * 0.175, 0.008, 1.002), 0.006 * S, 0.006 * S, bot_main, vertices=12)
            bot_parts += add_capsule(f"thong_side_b_{side}", sk(spec, sx * 0.175, 0.008, 1.002),
                                     sk(spec, sx * 0.040, 0.148, 0.978), 0.006 * S, 0.006 * S, bot_main, vertices=12)
            hx = hw * sx
            hipj = Vector(sk(spec, hx, 0.0, 0.928))
            knee = Vector(sk(spec, hx + 0.004 * sx, 0.0, 0.512))
            ankle = Vector(sk(spec, hx + 0.004 * sx, 0.008, 0.100))
            top_p = hipj + (knee - hipj) * 0.68
            bot_stockings += add_capsule(f"stocking_thigh_{side}", top_p, knee, 0.089 * S, 0.076 * S, mats["stocking"], vertices=24)
            bot_stockings += add_capsule(f"stocking_shin_{side}", knee, ankle, 0.078 * S, 0.050 * S, mats["stocking"], vertices=24)
            band = add_torus(f"TRIM_stocktop_{side}", (top_p.x, top_p.y, top_p.z), 0.087 * S, 0.011 * S, mats["bottom_trim"], seg=28, ring=10)
            trims.append(band)
            trims.append(add_sphere(f"TRIM_stockcharm_{side}", (top_p.x + sx * 0.085 * S, top_p.y - 0.010 * S, top_p.z),
                                    (0.010 * S, 0.010 * S, 0.010 * S), mats["bottom_accent"], 12, 8))
        ring("TRIM_thong_waist", sk(spec, 0, 0.004, 1.010), 0.140 * S, 0.007 * S, mats["bottom_trim"], 0.78)
        trims.append(add_cube("TRIM_thong_buckle", sk(spec, 0, -0.108, 1.010), (0.034 * S, 0.009 * S, 0.032 * S),
                              mats["bottom_accent"], bevel=0.005 * S))
    else:
        waist_top = 1.050 if bottom in ("leggings", "track") else 1.030
        pelvis_r = 0.160 if bottom in ("leggings", "track") else 0.170
        bot_parts.append(add_sphere("bot_pelvis", sk(spec, 0, 0.008, 0.978), (pelvis_r * S * (hw / 0.095), 0.118 * S, 0.122 * S), bot_main))
        bot_parts.append(add_sphere("bot_glute_L", sk(spec, 0.064, 0.064, 0.948), (0.082 * S, 0.080 * S, 0.088 * S), bot_main))
        bot_parts.append(add_sphere("bot_glute_R", sk(spec, -0.064, 0.064, 0.948), (0.082 * S, 0.080 * S, 0.088 * S), bot_main))
        bot_parts.append(add_sphere("bot_crotch", sk(spec, 0, -0.012, 0.932), (0.130 * S * (hw / 0.095), 0.110 * S, 0.116 * S), bot_main))
        bot_parts.append(add_sphere("bot_front", sk(spec, 0, -0.014, 0.985), (0.150 * S * (hw / 0.095), 0.110 * S, 0.108 * S), bot_main))
        bot_parts.append(add_sphere("bot_waist", sk(spec, 0, 0.0, waist_top - 0.03), (0.142 * S * wst + 0.012 * S, 0.108 * S, 0.072 * S), bot_main))
        for side, sx in (("L", 1), ("R", -1)):
            hx = hw * sx
            hipj = Vector(sk(spec, hx, 0.0, 0.928))
            knee = Vector(sk(spec, hx + 0.004 * sx, 0.0, 0.512))
            ankle = Vector(sk(spec, hx + 0.004 * sx, 0.008, 0.100))
            if bottom == "cargo":
                r_h, r_k, r_a = 0.100, 0.082, 0.062
                bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
                bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)
                px = (hx + 0.070 * sx)
                bot_parts.append(add_cube(f"cargo_pocket_{side}", sk(spec, px, -0.015, 0.72),
                                          (0.050 * S, 0.11 * S, 0.13 * S), bot_main, bevel=0.016 * S))
                band = add_torus(f"TRIM_ankle_{side}", (ankle.x, ankle.y, ankle.z + 0.015), r_a * S * 1.07, 0.011 * S,
                                 mats["bottom_trim"], seg=24, ring=8)
                trims.append(band)
            elif bottom == "wide":
                r_h, r_k, r_a = 0.098, 0.092, 0.105
                bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
                bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)
                band = add_torus(f"TRIM_hem_leg_{side}", (ankle.x, ankle.y, 0.140), r_a * S * 0.99, 0.012 * S,
                                 mats["bottom_trim"], seg=28, ring=8)
                trims.append(band)
            else:  # leggings / track
                r_h, r_k, r_a = 0.092, 0.060, 0.042
                bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
                bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)
                band = add_torus(f"TRIM_ankle_{side}", (ankle.x, ankle.y, ankle.z + 0.012), r_a * S * 1.06, 0.010 * S,
                                 mats["bottom_trim"], seg=24, ring=8)
                trims.append(band)
        ring("TRIM_waist", sk(spec, 0, 0.0, waist_top - 0.012), (0.142 * S * wst + 0.012 * S), 0.013 * S,
             mats["bottom_trim"], 0.75)

    # =================== SHOES ===================
    shoes = []
    for side, sx in (("L", 1), ("R", -1)):
        hx = hw * sx + 0.004 * sx
        cx = hx
        if spec.get("shoes") == "heels":
            # refined red-soled stiletto pumps with a slim ankle strap
            shoes.append(add_cube(f"heel_toesole_{side}", sk(spec, cx, -0.098, 0.014), (0.068 * S, 0.166 * S, 0.012 * S),
                                  mats["shoe_trim"], bevel=0.018 * S))
            shoes.append(add_sphere(f"heel_arch_{side}", sk(spec, cx, -0.008, 0.052), (0.032 * S, 0.086 * S, 0.026 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"heel_vamp_{side}", sk(spec, cx, -0.088, 0.045), (0.034 * S, 0.070 * S, 0.024 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"heel_toe_{side}", sk(spec, cx, -0.162, 0.034), (0.027 * S, 0.052 * S, 0.019 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"heel_counter_{side}", sk(spec, cx, 0.020, 0.078), (0.031 * S, 0.037 * S, 0.040 * S), mats["shoe_main"]))
            shoes.append(add_cone(f"heel_spike_{side}", sk(spec, cx, 0.022, 0.038), 0.0035 * S, 0.010 * S, 0.072 * S, mats["shoe_main"], vertices=12))
            shoes.append(add_sphere(f"heel_tip_{side}", sk(spec, cx, 0.022, 0.003), (0.006 * S, 0.006 * S, 0.004 * S), mats["shoe_trim"], 10, 8))
            shoes.append(add_torus(f"heel_strap_{side}", sk(spec, cx, 0.006, 0.112), 0.0355 * S, 0.0055 * S, mats["shoe_main"]))
            shoes.append(add_cube(f"heel_buckle_{side}", sk(spec, cx + 0.034 * sx, 0.006, 0.112),
                                  (0.007 * S, 0.012 * S, 0.012 * S), mats["shoe_accent"], bevel=0.002 * S))
        else:
            cy = -0.062
            shoes.append(add_cube(f"shoe_sole_{side}", sk(spec, cx, cy - 0.020, 0.016), (0.100 * S, 0.282 * S, 0.030 * S),
                                  mats["sole"], bevel=0.024 * S))
            shoes.append(add_cube(f"shoe_midsole_{side}", sk(spec, cx, cy - 0.020, 0.036), (0.096 * S, 0.266 * S, 0.022 * S),
                                  mats["shoe_trim"], bevel=0.020 * S))
            shoes.append(add_sphere(f"shoe_upper_{side}", sk(spec, cx, cy + 0.004, 0.066), (0.048 * S, 0.126 * S, 0.054 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"shoe_toe_{side}", sk(spec, cx, cy - 0.098, 0.056), (0.043 * S, 0.052 * S, 0.041 * S), mats["shoe_trim"]))
            shoes.append(add_sphere(f"shoe_heel_{side}", sk(spec, cx, cy + 0.090, 0.078), (0.043 * S, 0.045 * S, 0.062 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"shoe_tongue_{side}", sk(spec, cx, cy + 0.020, 0.100), (0.029 * S, 0.052 * S, 0.031 * S), mats["shoe_accent"]))
            shoes.append(add_torus(f"shoe_collar_{side}", sk(spec, cx, cy + 0.076, 0.110), 0.042 * S, 0.012 * S, mats["shoe_main"]))
            for li in range(3):
                ly = cy - 0.056 + li * 0.032
                shoes.append(add_cylinder(f"shoe_lace_{side}_{li}", sk(spec, cx, ly, 0.110 - li * 0.007),
                                          0.0052 * S, 0.054 * S, mats["shoe_trim"], rot=(0, math.radians(90), 0), vertices=8))
    return top_parts, top_trim_parts, sleeve_parts, bot_parts, bot_stockings, shoes, trims


def _build_hair_and_face(spec, mats):
    """Head-rigid detail: appealing stylised-real face, lashes, brows, lips and layered hair."""
    S = spec["height"] / 1.68
    objs = []
    skin = mats["skin"]
    hair = mats["hair"]
    hi = mats["hair_hi"]
    style = spec["hair_style"]

    def strand(name, pts, r, mat=None, radii=None, res=3):
        objs.append(add_tube_curve(name, [pts], r * S, mat or hair, resolution=res, bevel_res=2, radii=radii))

    # ---------------- eyes ----------------
    for sx in (1, -1):
        ex = 0.0335 * sx
        objs.append(add_sphere(f"eye_white_{sx}", sk(spec, ex, -0.0855, 1.6335),
                               (0.0190 * S, 0.0088 * S, 0.0122 * S), mats["eye_white"], 28, 16))
        objs.append(add_sphere(f"iris_{sx}", sk(spec, ex, -0.0920, 1.6335),
                               (0.0090 * S, 0.0038 * S, 0.0094 * S), mats["iris"], 24, 14))
        objs.append(add_sphere(f"pupil_{sx}", sk(spec, ex, -0.0942, 1.6335),
                               (0.0042 * S, 0.0018 * S, 0.0044 * S), mats["pupil"], 18, 10))
        objs.append(add_sphere(f"glint_{sx}", sk(spec, ex - 0.0026 * sx, -0.0956, 1.6362),
                               (0.0018 * S, 0.0010 * S, 0.0018 * S), mats["eye_white"], 10, 8))
        # thin sculpted lids sitting above/below the eye (never covering the iris)
        objs.append(add_sphere(f"lid_upper_{sx}", sk(spec, ex, -0.0890, 1.6434),
                               (0.0212 * S, 0.0085 * S, 0.0068 * S), skin, 24, 14))
        objs.append(add_sphere(f"lid_lower_{sx}", sk(spec, ex, -0.0884, 1.6232),
                               (0.0178 * S, 0.0070 * S, 0.0034 * S), skin, 22, 12))
        objs.append(add_sphere(f"lid_inner_{sx}", sk(spec, sx * 0.0158, -0.0912, 1.6300),
                               (0.0060 * S, 0.0050 * S, 0.0052 * S), skin, 16, 10))
        # upper lash line with a lifted wing
        strand(f"lash_{sx}", [
            sk(spec, ex - 0.0170 * sx, -0.0938, 1.6388),
            sk(spec, ex - 0.0010 * sx, -0.0978, 1.6434),
            sk(spec, ex + 0.0160 * sx, -0.0944, 1.6410),
            sk(spec, ex + 0.0245 * sx, -0.0900, 1.6448),
        ], 0.0023, mats["lash"], radii=[0.45, 1.0, 0.95, 0.15])
        strand(f"lash_low_{sx}", [
            sk(spec, ex - 0.0125 * sx, -0.0932, 1.6242),
            sk(spec, ex + 0.0020 * sx, -0.0956, 1.6228),
            sk(spec, ex + 0.0155 * sx, -0.0918, 1.6252),
        ], 0.0008, mats["lash"], radii=[0.4, 0.8, 0.2])
        # soft crease shadow above the eye
        strand(f"crease_{sx}", [
            sk(spec, ex - 0.0150 * sx, -0.0922, 1.6478),
            sk(spec, ex + 0.0010 * sx, -0.0956, 1.6518),
            sk(spec, ex + 0.0170 * sx, -0.0918, 1.6492),
        ], 0.0014, mats["skin_deep"], radii=[0.3, 1.0, 0.2])
        # arched brow
        strand(f"brow_{sx}", [
            sk(spec, ex - 0.0195 * sx, -0.0900, 1.6552),
            sk(spec, ex + 0.0010 * sx, -0.0956, 1.6618),
            sk(spec, ex + 0.0230 * sx, -0.0902, 1.6572),
        ], 0.0026, mats["brow"], radii=[0.45, 1.0, 0.25])

    # ---------------- lips ----------------
    objs.append(add_sphere("lip_upper_L", sk(spec, 0.0072, -0.0918, 1.5560),
                           (0.0112 * S, 0.0058 * S, 0.0042 * S), mats["lip"], 20, 12))
    objs.append(add_sphere("lip_upper_R", sk(spec, -0.0072, -0.0918, 1.5560),
                           (0.0112 * S, 0.0058 * S, 0.0042 * S), mats["lip"], 20, 12))
    objs.append(add_sphere("lip_lower", sk(spec, 0, -0.0926, 1.5495),
                           (0.0145 * S, 0.0066 * S, 0.0056 * S), mats["lip"], 22, 14))

    # ---------------- hair base ----------------
    objs.append(add_sphere("hair_cap", sk(spec, 0, 0.014, 1.650),
                           (0.084 * S, 0.092 * S, 0.090 * S), hair, 32, 18))
    objs.append(add_sphere("hair_crown", sk(spec, 0, 0.000, 1.700),
                           (0.070 * S, 0.078 * S, 0.044 * S), hair, 28, 16))

    if style == "ponytail":
        # sleek high ponytail: crown brushed back into a gold tie, long glossy waves
        tie = Vector(sk(spec, 0, 0.100, 1.678))
        objs.append(add_sphere("pony_root", sk(spec, 0, 0.108, 1.664),
                               (0.040 * S, 0.040 * S, 0.046 * S), hair, 24, 14))
        objs.append(add_torus("hair_tie", tie, 0.034 * S, 0.010 * S, mats["top_accent"],
                              rot=(math.radians(70), 0, 0)))
        # brushed-back top strands from hairline to tie
        for k in range(20):
            u = k / 19.0
            xx = (-0.070 + 0.140 * u)
            pts = []
            for i in range(6):
                t = i / 5.0
                ang = 0.18 + t * 1.05
                pts.append(sk(spec, xx * (1.0 - 0.75 * t), -0.074 + 0.170 * t,
                              1.696 + 0.026 * math.sin(t * math.pi) - 0.030 * t))
            strand(f"pony_crown_{k}", pts, 0.0095 * (1.0 - 0.35 * ((k % 3) / 2.0)),
                   hair if k % 5 else hi, radii=[0.5, 1.0, 1.0, 0.95, 0.8, 0.5])
        # face-framing curtain locks, swept out and down past the jaw
        for side in (1, -1):
            for k in range(3):
                off = 0.008 * k
                strand(f"pony_face_{side}_{k}", [
                    sk(spec, side * (0.018 + off * 0.4), -0.072, 1.706),
                    sk(spec, side * (0.062 + off), -0.078, 1.668),
                    sk(spec, side * (0.079 + off), -0.062, 1.610),
                    sk(spec, side * (0.076 + off), -0.046, 1.548),
                    sk(spec, side * (0.088 + off), -0.022, 1.474),
                    sk(spec, side * (0.104 + off), 0.004, 1.406),
                ], 0.0078 - 0.0016 * k, hair if k else hi,
                    radii=[0.45, 1.0, 1.0, 0.85, 0.55, 0.15])
            for k in range(3):
                strand(f"pony_wisp_{side}_{k}", [
                    sk(spec, side * 0.070, -0.066, 1.686),
                    sk(spec, side * (0.080 + 0.004 * k), -0.056, 1.640),
                    sk(spec, side * (0.082 + 0.006 * k), -0.040, 1.590),
                ], 0.0026, hair, radii=[0.6, 0.9, 0.15])
        # long wavy ponytail made of tapered layered strands
        for k in range(58):
            ang = k / 58.0 * math.pi * 2
            rad = 0.010 + 0.016 * ((k * 7) % 5) / 4.0
            xoff = math.cos(ang) * rad
            yoff = 0.10 + math.sin(ang) * rad * 0.6
            pts = []
            for i in range(11):
                u = i / 10.0
                z = 1.668 - u * 0.66
                y = yoff + 0.052 * math.sin(u * math.pi * 0.85) + 0.070 * u
                wave = 0.022 * math.sin(u * 7.0 + k * 0.42) * (0.25 + u)
                pts.append(sk(spec, xoff * (1.0 + 1.0 * u) + wave, y, z))
            strand(f"pony_strand_{k}", pts, 0.0058 + 0.0030 * ((k * 3) % 4) / 3.0,
                   hair if k % 5 else hi,
                   radii=[0.8, 1.0, 1.0, 0.95, 0.85, 0.75, 0.62, 0.48, 0.34, 0.2, 0.06])
        # subtle gold hoop earrings
        for side in (1, -1):
            objs.append(add_torus(f"earring_{side}", sk(spec, side * 0.085, 0.004, 1.586),
                                  0.011 * S, 0.0022 * S, mats["top_accent"],
                                  rot=(0, math.radians(90), 0)))

    elif style == "long_straight":
        objs.append(add_sphere("hair_back", sk(spec, 0, 0.088, 1.420),
                               (0.098 * S, 0.056 * S, 0.290 * S), hair, 28, 18))
        # center-parted curtain bangs framing the forehead and cheekbones
        for side in (1, -1):
            objs.append(add_sphere(f"curtain_{side}", sk(spec, side * 0.048, -0.060, 1.684),
                                   (0.044 * S, 0.030 * S, 0.046 * S), hair, 24, 14))
            for k in range(4):
                strand(f"long_front_{side}_{k}", [
                    sk(spec, side * (0.016 + 0.006 * k), -0.070, 1.712),
                    sk(spec, side * (0.052 + 0.008 * k), -0.074, 1.678),
                    sk(spec, side * (0.074 + 0.010 * k), -0.058, 1.622),
                    sk(spec, side * (0.080 + 0.012 * k), -0.040, 1.556),
                    sk(spec, side * (0.090 + 0.012 * k), -0.016, 1.478),
                ], 0.0095 - 0.0012 * k, hair if k % 3 else hi,
                    radii=[0.4, 1.0, 0.95, 0.75, 0.2])
        for k in range(26):
            xk = (-0.086 + 0.172 * k / 25.0)
            side = 1 if xk >= 0 else -1
            pts = []
            for i in range(8):
                u = i / 7.0
                z = 1.66 - u * 0.62
                pts.append(sk(spec, xk * (1.05 + 0.22 * u) + side * 0.02 * u,
                              0.118 + 0.030 * math.sin(u * 3.4 + k * 0.3), z))
            strand(f"long_back_strand_{k}", pts, 0.0105 - 0.0025 * ((k * 5) % 3) / 2.0,
                   hair if k % 5 else hi,
                   radii=[0.8, 1.0, 1.0, 0.95, 0.85, 0.65, 0.4, 0.08])

    elif style == "bob":
        objs.append(add_sphere("bob_shell", sk(spec, 0, 0.030, 1.612),
                               (0.100 * S, 0.090 * S, 0.118 * S), hair, 30, 18))
        for side in (1, -1):
            objs.append(add_sphere(f"bob_side_{side}", sk(spec, side * 0.078, -0.008, 1.588),
                                   (0.030 * S, 0.058 * S, 0.096 * S), hair, 24, 14))
        objs.append(add_sphere("bob_fringe", sk(spec, 0, -0.060, 1.692),
                               (0.074 * S, 0.030 * S, 0.036 * S), hair, 28, 16))
        for k in range(7):
            xk = -0.060 + 0.120 * k / 6.0
            strand(f"bob_fringe_{k}", [
                sk(spec, xk, -0.076, 1.712),
                sk(spec, xk * 0.98, -0.090, 1.682),
                sk(spec, xk * 0.95, -0.088, 1.658),
            ], 0.0042, hi if k % 3 == 0 else hair, radii=[0.6, 1.0, 0.15])
        for k in range(14):
            ang = -1.30 + 2.60 * k / 13.0
            xk = 0.090 * math.sin(ang)
            yy = 0.030 + 0.094 * math.cos(ang) * 0.70
            strand(f"bob_end_{k}", [
                sk(spec, xk, yy, 1.556),
                sk(spec, xk * 1.03, yy - 0.006, 1.512),
                sk(spec, xk * 0.99, yy + 0.006, 1.472),
            ], 0.0088, hair if k % 4 else hi, radii=[0.9, 1.0, 0.2])

    else:  # waves
        objs.append(add_sphere("wave_back", sk(spec, 0, 0.090, 1.410),
                               (0.102 * S, 0.058 * S, 0.310 * S), hair, 28, 18))
        objs.append(add_sphere("wave_fringe", sk(spec, 0.038, -0.058, 1.690),
                               (0.070 * S, 0.032 * S, 0.042 * S), hair, 24, 14))
        for side in (1, -1):
            for k in range(3):
                strand(f"wave_fringe_{side}_{k}", [
                    sk(spec, side * (0.014 + 0.010 * k), -0.064, 1.712),
                    sk(spec, side * (0.050 + 0.012 * k), -0.072, 1.680),
                    sk(spec, side * (0.076 + 0.014 * k), -0.052, 1.622),
                    sk(spec, side * (0.084 + 0.016 * k), -0.030, 1.552),
                ], 0.0082, hair if k else hi, radii=[0.4, 1.0, 0.9, 0.2])
        for k in range(28):
            base_x = (-0.094 + 0.188 * k / 27.0)
            side = 1 if base_x >= 0 else -1
            pts = []
            for i in range(9):
                u = i / 8.0
                wave = 0.034 * math.sin(u * 6.2 + k * 0.38) * (0.25 + u)
                z = 1.66 - u * 0.60
                pts.append(sk(spec, base_x * (1.06 + 0.26 * u) + wave + side * 0.016 * u,
                              0.118 + 0.030 * math.cos(u * 5.2 + k * 0.3), z))
            strand(f"wave_back_strand_{k}", pts, 0.0100 - 0.0022 * ((k * 3) % 3) / 2.0,
                   hair if k % 5 else hi,
                   radii=[0.8, 1.0, 1.0, 0.95, 0.85, 0.68, 0.46, 0.26, 0.06])

    return objs


def _assign_outfit_materials(spec, top, bottom):
    S = spec["height"] / 1.68
    mats = top["mats"]

    def top_chooser(c):
        z = c.z / S
        ax = abs(c.x) / S
        # cuffs and hem get trim
        if z < 1.10 + 0.038 and spec["top"] == "crop_jacket":
            return 1
        if z < 1.045 and spec["top"] in ("hoodie", "track_jacket"):
            return 1
        # sleeve cuffs near wrists
        if ax > 0.30 and z < 0.90:
            return 1
        # side accents
        if ax > 0.145 and 1.12 < z < 1.34:
            return 2
        if spec["top"] in ("hoodie", "tee") and abs(z - 1.31) < 0.015 and ax < 0.05:
            return 2
        return 0

    def bot_chooser(c):
        z = c.z / S
        ax = abs(c.x) / S
        if z > (1.025 if spec["bottom"] in ("leggings", "track") else 1.005):
            return 1
        if ax > 0.145 and z > 0.25:
            return 2
        if z < 0.14:
            return 1
        return 0

    assign_materials(top, [mats["top_main"], mats["top_trim"], mats["top_accent"]], top_chooser)
    assign_materials(bottom, [mats["bottom_main"], mats["bottom_trim"], mats["bottom_accent"]], bot_chooser)


def rigidify_trims(trims, spec):
    """Bind each crisp trim piece rigidly to its nearest body bone (no stretched tori)."""
    S = spec["height"] / 1.68
    for obj in trims:
        mw = obj.matrix_world
        cs = [mw @ Vector(c) for c in obj.bound_box]
        cx = sum(c.x for c in cs) / 8.0
        cz = sum(c.z for c in cs) / 8.0
        ax = abs(cx) / S
        z = cz / S
        side = "L" if cx >= 0 else "R"
        if ax > 0.235 and z < 1.02:
            bone = f"forearm.{side}"
        elif 0.04 < ax < 0.225 and z < 0.54:
            bone = f"shin.{side}"
        elif 0.04 < ax < 0.225 and z < 0.93:
            bone = f"thigh.{side}"
        elif z > 1.30:
            bone = "chest"
        elif z > 1.13:
            bone = "spine"
        else:
            bone = "hips"
        vg = obj.vertex_groups.new(name=bone)
        vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')


def transfer_weights_nearest(src, dst, arm, exclude=()):
    """Copy smooth armature weights of the nearest source-surface vertices onto dst."""
    from mathutils.kdtree import KDTree
    src_mesh = src.data
    weights = []
    kd = KDTree(len(src_mesh.vertices))
    for v in src_mesh.vertices:
        ws = []
        for g in v.groups:
            if g.weight <= 0.001:
                continue
            nm = src.vertex_groups[g.group].name
            if exclude and any(nm.startswith(pre) for pre in exclude):
                continue
            ws.append((nm, g.weight))
        if not ws:
            continue
        weights.append(ws)
        kd.insert(v.co, len(weights) - 1)
    kd.balance()
    names = [vg.name for vg in src.vertex_groups]
    for n in names:
        if n not in dst.vertex_groups:
            dst.vertex_groups.new(name=n)
    for v in dst.data.vertices:
        hits = kd.find_n(v.co, 4)
        acc = {}
        for _co, idx, dist in hits:
            ws = weights[idx]
            if not ws:
                continue
            wd = 1.0 / (dist * dist + 0.0004)
            for n, w in ws:
                acc[n] = acc.get(n, 0.0) + w * wd
        tot = sum(acc.values()) or 1.0
        for n, w in acc.items():
            dst.vertex_groups[n].add([v.index], w / tot, 'REPLACE')
    mod = dst.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    dst.parent = arm


def bind_torso_smooth(mesh_obj, arm, S):
    """Smooth hips -> spine -> chest weights along height for a rigid satin corset shell."""
    for nm in ("hips", "spine", "chest"):
        if nm not in mesh_obj.vertex_groups:
            mesh_obj.vertex_groups.new(name=nm)
    for v in mesh_obj.data.vertices:
        z = v.co.z / S
        if z <= 1.04:
            ws = {"hips": 1.0}
        elif z < 1.16:
            t = (z - 1.04) / 0.12
            ws = {"hips": 1.0 - t, "spine": t}
        elif z < 1.30:
            t = (z - 1.16) / 0.14
            ws = {"spine": 1.0 - t, "chest": t}
        else:
            ws = {"chest": 1.0}
        tot = sum(ws.values()) or 1.0
        for n, w in ws.items():
            if w > 1e-4:
                mesh_obj.vertex_groups[n].add([v.index], w / tot, 'REPLACE')
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    mesh_obj.parent = arm


def fix_unweighted(mesh_obj, arm):
    """Repair only the stray unweighted vertices after bone-heat weighting."""
    from mathutils.kdtree import KDTree
    src = mesh_obj.data
    data = []
    kd = KDTree(len(src.vertices))
    unweighted = []
    for v in src.vertices:
        ws = [(mesh_obj.vertex_groups[g.group].name, g.weight) for g in v.groups if g.weight > 0.001]
        tot = sum(w for _n, w in ws)
        if tot > 1e-3:
            data.append(ws)
            kd.insert(v.co, len(data) - 1)
        else:
            unweighted.append(v)
    if not unweighted:
        return 0
    if not data:
        fallback_skin(mesh_obj, arm)
        return len(unweighted)
    kd.balance()
    for v in unweighted:
        _co, idx, _d = kd.find(v.co)
        ws = data[idx]
        tot = sum(w for _n, w in ws) or 1.0
        for n, w in ws:
            mesh_obj.vertex_groups[n].add([v.index], w / tot, 'REPLACE')
    print("FIXED_UNWEIGHTED", mesh_obj.name, len(unweighted))
    return len(unweighted)


def _add_jiggle_shape_keys(mesh_obj, spec):
    """Soft-tissue jiggle shape keys driven by the animation's spring system."""
    S = spec["height"] / 1.68
    curvy = bool(spec.get("curvy"))
    bust = spec["bust"]
    glute_m = 1.28 if curvy else 1.0
    mesh = mesh_obj.data
    verts = mesh.vertices
    keys = []
    specs = []

    bcen = [(0.066 * S, -0.076 * S, 1.282 * S), (-0.066 * S, -0.076 * S, 1.282 * S)]
    brad = (0.054 * bust * S * 1.85, 0.058 * bust * S * 1.85, 0.058 * bust * S * 1.85)
    b_amp = (0.044 if curvy else 0.028) * S
    specs.append(("jiggle_bust", (0.0, -0.42, 0.38), bcen, brad, b_amp))
    specs.append(("jiggle_bust_side", (0.55, 0.0, 0.05), bcen, brad, b_amp * 0.85))

    gcen = [(0.064 * S, 0.064 * S, 0.944 * S), (-0.064 * S, 0.064 * S, 0.944 * S)]
    grad = (0.074 * glute_m * S * 1.75, 0.074 * glute_m * S * 1.75, 0.084 * glute_m * S * 1.75)
    g_amp = (0.048 if curvy else 0.030) * S
    specs.append(("jiggle_glute", (0.0, 0.32, 0.36), gcen, grad, g_amp))
    specs.append(("jiggle_glute_side", (0.55, 0.0, 0.02), gcen, grad, g_amp * 0.85))

    mesh_obj.shape_key_add(name='Basis', from_mix=False)
    for name, direction, centers, rad, amp in specs:
        key = mesh_obj.shape_key_add(name=name, from_mix=False)
        key.slider_min = -1.0
        key.slider_max = 1.0
        key.value = 0.0
        for i, v in enumerate(verts):
            co = v.co
            w = 0.0
            for c in centers:
                d = ((co.x - c[0]) / rad[0]) ** 2 + ((co.y - c[1]) / rad[1]) ** 2 + ((co.z - c[2]) / rad[2]) ** 2
                if d < 1.0:
                    w = max(w, (1.0 - d) ** 2)
            if w > 0.0005:
                key.data[i].co = (co.x + direction[0] * amp * w,
                                  co.y + direction[1] * amp * w,
                                  co.z + direction[2] * amp * w)
        keys.append(name)
    return keys


def prune_hidden_body(body_obj, spec):
    """Delete body skin faces that are always covered by garments, so they never poke through."""
    import bmesh
    S = spec["height"] / 1.68
    bm = bmesh.new()
    bm.from_mesh(body_obj.data)
    kill = []
    top = spec["top"]
    bottom = spec["bottom"]
    for f in bm.faces:
        c = f.calc_center_median()
        x = abs(c.x) / S
        y = c.y / S
        z = c.z / S
        hide = False
        if top == "lingerie_corset":
            if 0.98 < z < 1.216 and x < 0.20:
                hide = True
            if z < 0.660:
                hide = True
            if 0.885 < z < 1.065 and x < 0.158 and y < -0.002:
                hide = True
            if 0.88 < z < 1.05 and x < 0.026 and y > 0.018:
                hide = True
        else:
            waist = 1.055 if bottom in ("leggings", "track") else 1.035
            if z < waist and x < 0.20:
                hide = True
            hem = 1.10 if top == "crop_jacket" else 1.0
            if hem < z < 1.425 and x < 0.185 and abs(y) < 0.14:
                hide = True
        if hide:
            kill.append(f)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bm.to_mesh(body_obj.data)
    bm.free()
    for p in body_obj.data.polygons:
        p.use_smooth = True


def bind_torso_override(mesh_obj, S):
    """Keep torso skin locked to hips/spine/chest so arms never drag it through the corset."""
    vgs = {vg.name: vg for vg in mesh_obj.vertex_groups}
    names = list(vgs.keys())
    for v in mesh_obj.data.vertices:
        x, y, z = v.co.x / S, v.co.y / S, v.co.z / S
        ax = abs(x)
        if 0.92 < z < 1.36 and ax < 0.150 and abs(y) < 0.130:
            for nm in names:
                if nm not in ("hips", "spine", "chest"):
                    vgs[nm].remove([v.index])
            if z <= 1.03:
                ws = {"hips": 1.0}
            elif z < 1.15:
                t = (z - 1.03) / 0.12
                ws = {"hips": 1.0 - t, "spine": t}
            elif z < 1.28:
                t = (z - 1.15) / 0.13
                ws = {"spine": 1.0 - t, "chest": t}
            else:
                ws = {"chest": 1.0}
            for nm, w in ws.items():
                if w > 1e-4:
                    vgs[nm].add([v.index], w, 'REPLACE')


def build_character(spec, collection="01_CHARACTERS_HERO"):
    """Build one complete dancer: body, clothing, sneakers, face details, hair, rig."""
    S = spec["height"] / 1.68
    mats = build_materials(spec)
    coll = get_coll(collection)

    # root empty for world placement
    root = bpy.data.objects.new(f"CHR_{spec['id']}_Root", None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.25
    link_obj(root, collection)

    # body + garments + sneakers
    body_parts = _body_parts(spec, mats)
    body = voxel_union(body_parts, f"CHR_{spec['id']}_BodySkin",
                       voxel=0.0096 * spec["height"] / 1.68, smooth=3, decimate=0.52)
    body.data.materials.clear()
    body.data.materials.append(mats["skin"])
    for p in body.data.polygons:
        p.use_smooth = True
    if spec['id'] == 'lorrie':
        root['identity'] = 'Lorrie, Korean American, 24, dance captain'
        # Keep the body one clean skin surface (no jagged polygon material
        # seams); tuck hidden torso/leg skin smoothly inside the satin shells
        # while leaving the exposed hips, glutes and thighs full.
        def sstep(a, b, t):
            if b <= a:
                return 1.0 if t >= b else 0.0
            u = max(0.0, min(1.0, (t - a) / (b - a)))
            return u * u * (3.0 - 2.0 * u)
        for v in body.data.vertices:
            x, y, z = v.co.x / S, v.co.y / S, v.co.z / S
            ax = abs(x)
            f = 1.0
            # black corset band around waist/lower ribs
            if z > 0.95 and z < 1.26 and ax < (0.215 if z < 1.06 else 0.185):
                wc = sstep(0.96, 1.02, z) * (1.0 - sstep(1.20, 1.25, z))
                f -= 0.31 * wc
            # front brief area
            if y < 0.06 and 0.85 < z < 1.07 and ax < 0.215:
                wf = (1.0 - sstep(0.00, 0.05, y)) * sstep(0.86, 0.91, z) * (1.0 - sstep(1.01, 1.06, z))
                f -= 0.12 * wf
            # bust skin tucked under the satin cups
            if y < 0.04 and 1.20 < z < 1.40 and ax < 0.175:
                wb = (1.0 - sstep(-0.01, 0.04, y)) * sstep(1.21, 1.26, z) * (1.0 - sstep(1.34, 1.39, z))
                f -= 0.12 * wb
            # upper back tucked under the corset back band
            if y > 0.035 and 0.96 < z < 1.33 and ax < 0.165:
                wbb = sstep(0.96, 1.01, z) * (1.0 - sstep(1.27, 1.33, z))
                f -= 0.22 * wbb
            # lower legs are inside the stockings
            if z < 0.72:
                wl = 1.0 - sstep(0.56, 0.72, z)
                f -= 0.24 * wl
            if f < 0.98:
                v.co.x *= f
                v.co.y *= f

    # every character binds its clean body surface with bone heat, then the
    # garments inherit those smooth weights (no multi-shell heat failures and
    # no webbing between raised sleeves and the torso)
    arm = create_humanoid_armature(f"RIG_{spec['id']}", h=S,
                                   shoulder_w=spec["shoulder"], hip_w=spec["hip"])
    move_to_coll(arm, collection)
    ok = parent_mesh_auto(body, arm)
    if not ok:
        print("BODY_WEIGHT_FALLBACK", spec["id"], "ok", ok)
        fallback_skin(body, arm)
    else:
        fix_unweighted(body, arm)
    if spec['id'] == 'lorrie':
        bind_torso_override(body, S)
    else:
        prune_hidden_body(body, spec)

    top_parts, top_trim_parts, sleeve_parts, bot_parts, bot_stockings, shoes, trims = _outfit_parts(spec, mats)
    if spec["top"] == "lingerie_corset":
        # Separate red satin cups and black corset unions: each stays one
        # smooth single-material mesh, so colours never share a jagged seam.
        top_pieces = []
        if top_parts:
            top_pieces.append(voxel_union(top_parts, f"CHR_{spec['id']}_Top_Cups",
                                          voxel=0.0090 * S, smooth=4, decimate=0.62, mat=mats["top_main"]))
        if top_trim_parts:
            top_pieces.append(voxel_union(top_trim_parts, f"CHR_{spec['id']}_Top_Corset",
                                          voxel=0.0094 * S, smooth=4, decimate=0.6, mat=mats["top_trim"]))
        if len(top_pieces) > 1:
            top = join_objects(top_pieces, f"CHR_{spec['id']}_Top")
        else:
            top = top_pieces[0]
    else:
        top = voxel_union(top_parts, f"CHR_{spec['id']}_Top",
                          voxel=0.0086 * spec["height"] / 1.68, smooth=3, decimate=0.72)
        if sleeve_parts:
            sl = voxel_union(sleeve_parts, f"CHR_{spec['id']}_Sleeves",
                             voxel=0.0090 * spec["height"] / 1.68, smooth=2, decimate=0.72,
                             mat=mats["top_main"])
            for p in sl.data.polygons:
                p.material_index = 0
                p.use_smooth = True
            top = join_objects([top, sl], f"CHR_{spec['id']}_Top")

        def top_chooser(c):
            S = spec["height"] / 1.68
            z = c.z / S
            ax = abs(c.x) / S
            y = c.y / S
            if spec["top"] == "crop_jacket":
                if ax < 0.182 and z < 1.135:
                    return 1
                if ax > 0.280 and z < 0.90:
                    return 1
                if ax < 0.014 and y < -0.055 and 1.15 < z < 1.36:
                    return 2
                return 0
            if spec["top"] in ("hoodie", "track_jacket"):
                if ax < 0.198 and z < 1.056:
                    return 1
                if ax > 0.295 and z < 0.90:
                    return 1
                if spec["top"] == "track_jacket" and ax < 0.013 and y < -0.055 and 1.10 < z < 1.36:
                    return 2
                if spec["top"] == "hoodie" and ax < 0.10 and y < -0.08 and 1.28 < z < 1.34:
                    return 2
                return 0
            if ax < 0.188 and z < 1.066:
                return 1
            if ax < 0.105 and y < -0.085 and 1.27 < z < 1.33:
                return 2
            return 0
        assign_materials(top, [mats["top_main"], mats["top_trim"], mats["top_accent"]], top_chooser)

    bot = voxel_union(bot_parts, f"CHR_{spec['id']}_Bottom",
                      voxel=(0.0110 if spec["bottom"] == "lingerie_bottom" else 0.0086) * spec["height"] / 1.68,
                      smooth=(2 if spec["bottom"] == "lingerie_bottom" else 3),
                      decimate=(0.34 if spec["bottom"] == "lingerie_bottom" else 0.72))

    if spec["bottom"] == "lingerie_bottom":
        # black brief/thong shell, clean single material
        bot.data.materials.clear()
        bot.data.materials.append(mats["bottom_main"])
        for p in bot.data.polygons:
            p.material_index = 0
            p.use_smooth = True
        if bot_stockings:
            st = voxel_union(bot_stockings, f"CHR_{spec['id']}_Stockings",
                             voxel=0.0096 * S, smooth=3, decimate=0.55, mat=mats["stocking"])
            for p in st.data.polygons:
                p.material_index = 0
                p.use_smooth = True
            bot = join_objects([bot, st], f"CHR_{spec['id']}_Bottom")
    else:
        def bot_chooser(c):
            S = spec["height"] / 1.68
            z = c.z / S
            ax = abs(c.x) / S
            wb = 1.020 if spec["bottom"] in ("leggings", "track") else 1.000
            if z > wb:
                return 1
            if z < 0.130:
                return 1
            return 0
        bot_mats = [mats["bottom_main"], mats["bottom_trim"], mats["bottom_accent"]]
        assign_materials(bot, bot_mats, bot_chooser)

    if spec['id'] == 'lorrie':
        skip_arms = ("shoulder", "upperarm", "forearm", "hand")
        bind_torso_smooth(top, arm, S)
        transfer_weights_nearest(body, bot, arm, exclude=skip_arms)
    else:
        transfer_weights_nearest(body, top, arm)
        transfer_weights_nearest(body, bot, arm)

    # main deformable mesh: body + garments (body stays active so its clean
    # auto-weight armature modifier and groups win)
    select_only([body, top, bot])
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    char_mesh = bpy.context.object
    char_mesh.name = f"CHR_{spec['id']}_Body"
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    char_mesh.modifiers[0].use_deform_preserve_volume = True
    move_to_coll(char_mesh, collection)
    jiggle_keys = _add_jiggle_shape_keys(char_mesh, spec)

    # shoes: rigid to the foot bones (clean stiletto / sneaker silhouettes)
    shoes_joined = join_objects(shoes, f"CHR_{spec['id']}_Shoes")
    for p in shoes_joined.data.polygons:
        p.use_smooth = True
    vg_l = shoes_joined.vertex_groups.new(name="foot.L")
    vg_r = shoes_joined.vertex_groups.new(name="foot.R")
    lhs = [v.index for v in shoes_joined.data.vertices if v.co.x >= 0]
    rhs = [v.index for v in shoes_joined.data.vertices if v.co.x < 0]
    if lhs:
        vg_l.add(lhs, 1.0, 'REPLACE')
    if rhs:
        vg_r.add(rhs, 1.0, 'REPLACE')
    mod_shoe = shoes_joined.modifiers.new("Armature", "ARMATURE")
    mod_shoe.object = arm
    shoes_joined.parent = arm
    move_to_coll(shoes_joined, collection)

    # trims: each piece is bound rigidly to one body bone; join them with groups intact
    trims_mesh = None
    if trims:
        for t in trims:
            rigidify_trims([t], spec)
        trims_mesh = join_objects(trims, f"CHR_{spec['id']}_Trims")
        for p in trims_mesh.data.polygons:
            p.use_smooth = True
        mod_t = trims_mesh.modifiers.new("Armature", "ARMATURE")
        mod_t.object = arm
        trims_mesh.parent = arm
        move_to_coll(trims_mesh, collection)

    # head-rigid details (face + hair)
    face_parts = _build_hair_and_face(spec, mats)
    # convert curves to meshes so they can be joined/skinned
    select_only(face_parts)
    bpy.ops.object.convert(target='MESH')
    head_rigid = join_objects(list(bpy.context.selected_objects), f"CHR_{spec['id']}_HeadDetails")
    move_to_coll(head_rigid, collection)
    select_only(head_rigid)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    head_rigid.shape_key_add(name='Basis')
    smile = head_rigid.shape_key_add(name='Smile', from_mix=False)
    wink = head_rigid.shape_key_add(name='Wink', from_mix=False)
    for v in head_rigid.data.vertices:
        x,y,z = v.co / S
        if y < -.082 and 1.541 < z < 1.565 and abs(x) < .030:
            smile.data[v.index].co.z += .006*S*(abs(x)/.019)**2
            smile.data[v.index].co.x *= 1.12
        if y < -.080 and .008 < x < .060 and 1.616 < z < 1.652:
            wink.data[v.index].co.z = S*(1.6335+.06*(z-1.6335))
    for p in head_rigid.data.polygons:
        p.use_smooth = True
    vg = head_rigid.vertex_groups.new(name="head")
    vg.add(list(range(len(head_rigid.data.vertices))), 1.0, 'REPLACE')
    mod = head_rigid.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    head_rigid.parent = arm

    # final cleanup
    for o in list(bpy.data.objects):
        if o.name.startswith("eye_white_") or o.name.startswith("hair_cap"):
            pass

    # register character
    char = {
        "id": spec["id"], "spec": spec, "root": root, "arm": arm,
        "mesh": char_mesh, "head": head_rigid, "materials": mats,
        "jiggle_keys": jiggle_keys, "trim_mesh": trims_mesh, "shoe_mesh": shoes_joined,
    }
    # parent armature to root empty (root at origin for local build)
    arm.parent = root
    arm.matrix_parent_inverse = root.matrix_world.inverted()
    head_rigid.parent = arm
    head_rigid.matrix_parent_inverse = arm.matrix_world.inverted()
    return char
