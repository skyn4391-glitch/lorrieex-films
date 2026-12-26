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
        "shoulder": 0.180, "hip": 0.114, "waist": 0.82, "bust": 1.32, "curvy": True,
        "skin": "#d7a489", "hair": "#151015", "hair_style": "ponytail",
        "brunette_tip": "#2a1c22", "lips": "#a84456", "eye": "#3f251a",
        "top": "lingerie_corset", "bottom": "lingerie_bottom", "shoes": "heels",
        "top_main": "#7d1026", "top_trim": "#100c11", "top_accent": "#e3b75f",
        "bottom_main": "#121016", "bottom_trim": "#8c142b", "bottom_accent": "#e3b75f",
        "shoe_main": "#100e14", "shoe_trim": "#c21c30", "shoe_accent": "#e3b75f",
        "sleeve": "none", "waist_z": 1.06, "top_z": 1.43,
        "personality": "leader; precise and calm",
    },
    {
        "id": "mina", "name": "Mina", "age": "25", "height": 1.67,
        "shoulder": 0.180, "hip": 0.098, "waist": 0.95, "bust": 1.02, "curvy": False,
        "skin": "#dcb096", "hair": "#0d1015", "hair_style": "long_straight",
        "brunette_tip": "#1b2a30", "lips": "#a84b5a", "eye": "#38221a",
        "top": "hoodie", "bottom": "cargo", "shoes": "sneakers",
        "top_main": "#1c5d68", "top_trim": "#e9e4da", "top_accent": "#8ad6d1",
        "bottom_main": "#2b2c31", "bottom_trim": "#17181c", "bottom_accent": "#6fc7c2",
        "shoe_main": "#e8e4dc", "shoe_trim": "#1f2227", "shoe_accent": "#1c5d68",
        "sleeve": "long", "waist_z": 1.02, "top_z": 1.43,
        "personality": "steady anchor; grounded weight transfer",
    },
    {
        "id": "aeri", "name": "Aeri", "age": "23", "height": 1.61,
        "shoulder": 0.174, "hip": 0.096, "waist": 0.93, "bust": 1.04, "curvy": False,
        "skin": "#d9ad90", "hair": "#33201d", "hair_style": "bob",
        "brunette_tip": "#5b3a2e", "lips": "#b25a67", "eye": "#43291e",
        "top": "tee", "bottom": "wide", "shoes": "sneakers",
        "top_main": "#d8c9ee", "top_trim": "#5b3e8c", "top_accent": "#f6f1ff",
        "bottom_main": "#3a3458", "bottom_trim": "#d8c9ee", "bottom_accent": "#f0e7ff",
        "shoe_main": "#f4f1ec", "shoe_trim": "#5b3e8c", "shoe_accent": "#b9a5e6",
        "sleeve": "elbow", "waist_z": 1.04, "top_z": 1.43,
        "personality": "expressive stylist; crisp arm shapes",
    },
    {
        "id": "nova", "name": "Nova", "age": "26", "height": 1.74,
        "shoulder": 0.194, "hip": 0.103, "waist": 0.94, "bust": 1.10, "curvy": False,
        "skin": "#c08f6d", "hair": "#0c0f1a", "hair_style": "waves",
        "brunette_tip": "#1c2a4a", "lips": "#9c4055", "eye": "#2c1a14",
        "top": "track_jacket", "bottom": "track", "shoes": "sneakers",
        "top_main": "#1b2f7a", "top_trim": "#eef0f7", "top_accent": "#7fc4ff",
        "bottom_main": "#141826", "bottom_trim": "#c9d4f2", "bottom_accent": "#4f7dff",
        "shoe_main": "#1a1d2a", "shoe_trim": "#f0f2f8", "shoe_accent": "#4f7dff",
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
    m["skin"] = make_mat(f"{cid}_skin", hex_rgb(spec["skin"])[:3], rough=0.57,
                         subsurface=0.12, spec=0.28, bump_strength=0.035)
    m["skin_deep"] = make_mat(f"{cid}_skin_deep", hex_rgb(spec["skin"])[:3], rough=0.58, spec=0.26)
    m["hair"] = make_mat(f"{cid}_hair", hex_rgb(spec["hair"])[:3], rough=0.44, spec=0.30,
                         coat=0.10, bump_strength=0.04)
    m["hair_hi"] = make_mat(f"{cid}_hair_hi", hex_rgb(spec["brunette_tip"])[:3], rough=0.38, spec=0.45)
    m["eye_white"] = flat_mat(f"{cid}_eye_white", (0.62, 0.60, 0.58), rough=0.22)
    m["iris"] = flat_mat(f"{cid}_iris", hex_rgb(spec["eye"])[:3], rough=0.12)
    m["pupil"] = flat_mat(f"{cid}_pupil", (0.006, 0.005, 0.005), rough=0.1)
    m["lash"] = flat_mat(f"{cid}_lash", (0.015, 0.012, 0.014), rough=0.45)
    m["brow"] = flat_mat(f"{cid}_brow", hex_rgb(spec["hair"])[:3], rough=0.55)
    m["lip"] = make_mat(f"{cid}_lip", hex_rgb(spec["lips"])[:3], rough=0.32, spec=0.5)
    m["top_main"] = make_mat(f"{cid}_top_main", hex_rgb(spec["top_main"])[:3],
                             rough=0.78 if spec["top"] in ("hoodie", "tee") else 0.5,
                             spec=0.22, cloth=True, sheen=0.10 * (spec["top"] in ("hoodie", "tee")))
    m["top_trim"] = make_mat(f"{cid}_top_trim", hex_rgb(spec["top_trim"])[:3], rough=0.62, spec=0.25, cloth=True)
    m["top_accent"] = make_mat(f"{cid}_top_accent", hex_rgb(spec["top_accent"])[:3],
                               rough=0.55, spec=0.25, cloth=True, sheen=0.12)
    m["bottom_main"] = make_mat(f"{cid}_bottom_main", hex_rgb(spec["bottom_main"])[:3],
                                 rough=0.86 if spec["bottom"] in ("cargo", "wide") else 0.62,
                                 spec=0.2, cloth=True, sheen=0.08 if spec["bottom"] in ("cargo", "wide") else 0.0)
    m["bottom_trim"] = make_mat(f"{cid}_bottom_trim", hex_rgb(spec["bottom_trim"])[:3], rough=0.62, spec=0.24, cloth=True)
    m["bottom_accent"] = make_mat(f"{cid}_bottom_accent", hex_rgb(spec["bottom_accent"])[:3], rough=0.55, spec=0.24, cloth=True)
    m["shoe_main"] = make_mat(f"{cid}_shoe_main", hex_rgb(spec["shoe_main"])[:3], rough=0.5, cloth=True)
    m["shoe_trim"] = make_mat(f"{cid}_shoe_trim", hex_rgb(spec["shoe_trim"])[:3], rough=0.62, cloth=True)
    m["shoe_accent"] = make_mat(f"{cid}_shoe_accent", hex_rgb(spec["shoe_accent"])[:3], rough=0.42)
    m["sole"] = flat_mat(f"{cid}_sole", (0.72, 0.70, 0.66), rough=0.7)
    m["stocking"] = make_mat(f"{cid}_stocking", (0.018, 0.016, 0.022), rough=0.43, spec=0.34,
                             coat=0.08, sheen=0.15, cloth=True)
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

    # torso core (adult female, athletic dance build)
    parts.append(add_sphere("torso_chest", sk(spec, 0, -0.005, 1.28), (0.160 * S, 0.105 * S, 0.175 * S), skin))
    parts.append(add_sphere("torso_ribs", sk(spec, 0, 0.0, 1.18), (0.142 * S * wst, 0.094 * S, 0.13 * S), skin))
    parts.append(add_sphere("torso_waist", sk(spec, 0, 0.0, 1.09), (0.128 * S * wst, 0.088 * S, 0.12 * S), skin))
    curvy = bool(spec.get("curvy"))
    glute_m = 1.28 if curvy else 1.0
    parts.append(add_sphere("pelvis", sk(spec, 0, 0.008, 0.97), (0.155 * S * (hw / 0.095), 0.108 * S, 0.135 * S), skin))
    parts.append(add_sphere("glute_L", sk(spec, 0.070, 0.070, 0.952),
                            (0.078 * S * glute_m, 0.078 * S * glute_m, 0.090 * S * glute_m), skin))
    parts.append(add_sphere("glute_R", sk(spec, -0.070, 0.070, 0.952),
                            (0.078 * S * glute_m, 0.078 * S * glute_m, 0.090 * S * glute_m), skin))
    if bust > 0.9:
        bx = 0.074
        bz = 1.288
        parts.append(add_sphere("bust_L", sk(spec, bx, -0.082, bz), (0.060 * S * bust, 0.066 * S * bust, 0.066 * S * bust), skin))
        parts.append(add_sphere("bust_R", sk(spec, -bx, -0.082, bz), (0.060 * S * bust, 0.066 * S * bust, 0.066 * S * bust), skin))

    # shoulders and neck
    parts.append(add_sphere("shoulder_L", sk(spec, sw, 0.0, 1.385), (0.055 * S, 0.052 * S, 0.052 * S), skin))
    parts.append(add_sphere("shoulder_R", sk(spec, -sw, 0.0, 1.385), (0.055 * S, 0.052 * S, 0.052 * S), skin))
    parts.append(add_sphere("trap", sk(spec, 0, 0.012, 1.40), (0.130 * S, 0.068 * S, 0.048 * S), skin))
    parts += add_capsule("neck", sk(spec, 0, 0.004, 1.43), sk(spec, 0, 0.0, 1.545), 0.047 * S, 0.043 * S, skin, vertices=24)

    # head (stylised realistic adult proportions)
    parts.append(add_sphere("skull", sk(spec, 0, -0.004, 1.625), (0.086 * S, 0.097 * S, 0.113 * S), skin, 36, 20))
    parts.append(add_sphere("jaw", sk(spec, 0, -0.020, 1.566), (0.060 * S, 0.072 * S, 0.058 * S), skin, 28, 16))
    parts.append(add_sphere("chin", sk(spec, 0, -0.056, 1.535), (0.032 * S, 0.036 * S, 0.030 * S), skin, 20, 12))
    parts.append(add_sphere("cheek_L", sk(spec, 0.043, -0.050, 1.590), (0.028 * S, 0.033 * S, 0.035 * S), skin))
    parts.append(add_sphere("cheek_R", sk(spec, -0.043, -0.050, 1.590), (0.028 * S, 0.033 * S, 0.035 * S), skin))
    parts.append(add_sphere("nose", sk(spec, 0, -0.101, 1.602), (0.010 * S, 0.016 * S, 0.020 * S), skin))
    parts.append(add_sphere("nose_bridge", sk(spec, 0, -0.096, 1.622), (0.008 * S, 0.012 * S, 0.025 * S), skin))
    parts.append(add_sphere("ear_L", sk(spec, 0.086, 0.003, 1.612), (0.012 * S, 0.021 * S, 0.031 * S), skin))
    parts.append(add_sphere("ear_R", sk(spec, -0.086, 0.003, 1.612), (0.012 * S, 0.021 * S, 0.031 * S), skin))

    # arms and hands
    for side, sx in (("L", 1), ("R", -1)):
        sh = Vector(sk(spec, sw * sx, 0.0, 1.385))
        el = Vector(sk(spec, sw + 0.062, sx * 0, 0.0))
        el = Vector(sk(spec, (sw + 0.062) * sx, 0.016 * sx, 1.10))
        wr = Vector(sk(spec, (sw + 0.117) * sx, 0.0, 0.845))
        parts += add_capsule(f"upperarm_{side}", sh, el, 0.052 * S, 0.044 * S, skin, vertices=24)
        parts += add_capsule(f"forearm_{side}", el, wr, 0.043 * S, 0.032 * S, skin, vertices=24)
        # palm
        palm_c = wr + Vector((0.006 * sx * S, -0.008 * S, -0.052 * S))
        parts.append(add_sphere(f"palm_{side}", palm_c, (0.040 * S, 0.024 * S, 0.062 * S), skin))
        # fingers (softly curled, slightly separated)
        for fi in range(4):
            fx = (-0.027 + fi * 0.018) * S
            base = palm_c + Vector((fx, -0.004 * S, -0.050 * S))
            tip = base + Vector((0.004 * sx * S, -0.020 * S, -0.068 * S + fi * 0.004 * S))
            parts += add_capsule(f"finger_{side}_{fi}", base, tip, 0.0125 * S, 0.0095 * S, skin, vertices=12)
        thumb_base = palm_c + Vector((-0.028 * sx * S, -0.012 * S, -0.010 * S))
        thumb_tip = thumb_base + Vector((-0.028 * sx * S, -0.024 * S, -0.038 * S))
        parts += add_capsule(f"thumb_{side}", thumb_base, thumb_tip, 0.013 * S, 0.010 * S, skin, vertices=12)

    # legs
    for side, sx in (("L", 1), ("R", -1)):
        hx = hw * sx
        hipj = Vector(sk(spec, hx, 0.0, 0.92))
        knee = Vector(sk(spec, hx + 0.006 * sx, 0.0, 0.50))
        ankle = Vector(sk(spec, hx + 0.006 * sx, 0.006, 0.095))
        parts += add_capsule(f"thigh_{side}", hipj, knee, (0.088 if curvy else 0.082) * S, (0.058 if curvy else 0.052) * S, skin, vertices=24)
        parts += add_capsule(f"shin_{side}", knee, ankle, (0.054 if curvy else 0.050) * S, 0.033 * S, skin, vertices=24)
        parts.append(add_sphere(f"calf_{side}", sk(spec, hx + 0.006 * sx, 0.022, 0.33), (0.050 * S, 0.052 * S, 0.085 * S), skin))
        parts.append(add_sphere(f"ankle_{side}", ankle, (0.034 * S, 0.036 * S, 0.042 * S), skin))
        parts.append(add_sphere(f"foot_{side}", sk(spec, hx + 0.006 * sx, -0.060, 0.045), (0.044 * S, 0.112 * S, 0.038 * S), skin))
    return parts


def _outfit_parts(spec, mats):
    """Garments are real shells over the body, remeshed; crisp trims stay separate."""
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
        # two satin cups with an open sweetheart neckline for cleavage
        for sx in (-1, 1):
            top_parts.append(add_sphere(f"cup_{sx}", sk(spec, sx * 0.092, -0.082, 1.288),
                                        (0.082 * S, 0.080 * S * (bust / 1.32), 0.088 * S * (bust / 1.32)), top_main))
        # satin bridge joining the cups into a bustier (sweetheart neckline)
        top_parts.append(add_sphere("cup_bridge", sk(spec, 0, -0.072, 1.240),
                                    (0.118 * S, 0.058 * S, 0.046 * S), top_main))
        # fitted waist corset (black satin) — kept as its own clean mesh so the
        # red satin cups and black corset never share a jagged material seam
        top_trim_parts.append(add_sphere("corset_mid", sk(spec, 0, 0.0, 1.10), (0.121 * S, 0.094 * S, 0.125 * S), mats["top_trim"]))
        top_trim_parts.append(add_sphere("corset_low", sk(spec, 0, 0.0, 1.025), (0.138 * S, 0.104 * S, 0.070 * S), mats["top_trim"]))
        top_trim_parts.append(add_sphere("corset_high", sk(spec, 0, 0.0, 1.19), (0.132 * S, 0.100 * S, 0.065 * S), mats["top_trim"]))
        # back band linking the cups
        top_trim_parts.append(add_sphere("back_band", sk(spec, 0, 0.078, 1.262), (0.148 * S, 0.044 * S, 0.042 * S), mats["top_trim"]))
        # strapless bustier: no thin shoulder-strap capsules (they broke up in
        # the voxel union and poked out as dots / jagged fins on the back)
        # crisp corset trim band and gold buckle (upper rigid hoops removed:
        # they poked out as fins when the torso twisted)
        ring("trim_corset_bottom", sk(spec, 0, 0, 1.006), 0.144 * S, 0.010 * S, top_main, 0.77)
        trims.append(add_cube("buckle_corset", sk(spec, 0, -0.104, 1.108), (0.042 * S, 0.010 * S, 0.050 * S),
                              mats["top_accent"], bevel=0.006 * S))

    else:
        top_parts = []
        crop = top == "crop_jacket"
        if crop:
            top_parts.append(add_sphere("top_chest", sk(spec, 0, -0.012, 1.315), (0.178 * S, 0.128 * S, 0.125 * S), top_main))
            top_parts.append(add_sphere("top_ribs", sk(spec, 0, -0.002, 1.205), (0.158 * S * max(wst, 0.88), 0.112 * S, 0.100 * S), top_main))
            top_parts.append(add_sphere("top_waist", sk(spec, 0, 0.0, 1.155), (0.150 * S * max(wst, 0.88), 0.108 * S, 0.060 * S), top_main))
        else:
            top_parts.append(add_sphere("top_chest", sk(spec, 0, -0.012, 1.30), (0.184 * S, 0.128 * S, 0.155 * S), top_main))
            top_parts.append(add_sphere("top_ribs", sk(spec, 0, -0.002, 1.19), (0.164 * S * max(wst, 0.88), 0.116 * S, 0.13 * S), top_main))
            top_parts.append(add_sphere("top_waist", sk(spec, 0, 0.0, 1.11), (0.152 * S * max(wst, 0.88), 0.110 * S, 0.115 * S), top_main))
        if top == "hoodie":
            top_parts.append(add_sphere("top_hem", sk(spec, 0, 0.0, 1.04), (0.164 * S * (hw / 0.095), 0.118 * S, 0.09 * S), top_main))
            top_parts.append(add_sphere("hood", sk(spec, 0, 0.095, 1.43), (0.105 * S, 0.075 * S, 0.080 * S), top_main))
        elif top == "track_jacket":
            top_parts.append(add_sphere("top_hem", sk(spec, 0, 0.0, 1.04), (0.160 * S * (hw / 0.095), 0.116 * S, 0.085 * S), top_main))
        bust = spec["bust"]
        loose = 0.012 if top in ("hoodie", "tee", "track_jacket") else 0.007
        for sx in (-1, 1):
            top_parts.append(add_sphere(f"top_bust_{sx}", sk(spec, sx * 0.074, -0.082, 1.288),
                                        ((0.066 * bust + loose) * S, (0.062 * bust + loose) * S, (0.063 * bust + loose) * S),
                                        top_main))
        # sleeves
        for side, sx in (("L", 1), ("R", -1)):
            sh = Vector(sk(spec, sw * sx, 0.0, 1.385))
            el = Vector(sk(spec, (sw + 0.062) * sx, 0.016 * sx, 1.10))
            wr = Vector(sk(spec, (sw + 0.117) * sx, 0.0, 0.845))
            r_sh, r_el, r_wr = 0.060, 0.052, 0.041
            if top in ("hoodie", "tee"):
                r_sh, r_el, r_wr = 0.066, 0.059, 0.046
            top_parts += add_capsule(f"sleeve_u_{side}", sh, sh + (el - sh) * 0.35, r_sh * S, (r_sh * 0.92) * S, top_main, vertices=24)
            if spec["sleeve"] == "long":
                top_parts += add_capsule(f"sleeve_m_{side}", sh + (el - sh) * 0.30, el, r_sh * 0.92 * S, r_el * S, top_main, vertices=24)
                top_parts += add_capsule(f"sleeve_f_{side}", el, wr, r_el * S, r_wr * S, top_main, vertices=24)
                d = (wr - el).normalized()
                cuff = add_torus(f"TRIM_cuff_{side}", wr, r_wr * S * 1.08, 0.010 * S, mats["top_trim"],
                                 rot=tuple(d.to_track_quat('Z', 'Y').to_euler()), seg=24, ring=8)
                trims.append(cuff)
            elif spec["sleeve"] == "elbow":
                top_parts += add_capsule(f"sleeve_m_{side}", sh + (el - sh) * 0.30, el, r_sh * 0.92 * S, r_el * S, top_main, vertices=24)
                d = (el - sh).normalized()
                cuff = add_torus(f"TRIM_cuff_{side}", el, r_el * S * 1.08, 0.010 * S, mats["top_trim"],
                                 rot=tuple(d.to_track_quat('Z', 'Y').to_euler()), seg=24, ring=8)
                trims.append(cuff)
            else:
                top_parts += add_capsule(f"sleeve_m_{side}", sh + (el - sh) * 0.30, sh + (el - sh) * 0.70, r_sh * 0.92 * S, r_el * S, top_main, vertices=24)
        # crisp collar and hem band
        if top in ("crop_jacket", "track_jacket", "hoodie"):
            band = add_torus("TRIM_collar", sk(spec, 0, 0, 1.438), 0.062 * S, 0.017 * S, mats["top_trim"], seg=32, ring=10)
            band.scale = (1.0, 0.86, 1.0)
            trims.append(band)
        if crop:
            ring("TRIM_hem_top", sk(spec, 0, 0, 1.116), 0.151 * S * max(wst, 0.88), 0.013 * S, mats["top_trim"], 0.72)
        elif top == "tee":
            ring("TRIM_hem_top", sk(spec, 0, 0, 1.018), 0.164 * S * (hw / 0.095), 0.014 * S, mats["top_trim"], 0.72)
        else:
            ring("TRIM_hem_top", sk(spec, 0, 0, 1.024), 0.166 * S * (hw / 0.095), 0.014 * S, mats["top_trim"], 0.72)

    # =================== BOTTOMS ===================
    bot_parts = []
    if bottom == "lingerie_bottom":
        # high-cut satin front brief, narrow gusset and bare buttocks with a
        # thin back thong; the hip straps ride the hip bone so the glutes stay
        # exposed from the rear three-quarter shot.
        bot_parts.append(add_sphere("brief_front", sk(spec, 0, -0.080, 0.978),
                                    (0.138 * S, 0.025 * S, 0.060 * S), bot_main))
        bot_parts += add_capsule("brief_gusset", sk(spec, 0, -0.062, 0.930),
                                 sk(spec, 0, 0.012, 0.902), 0.024 * S, 0.020 * S, bot_main, vertices=16)
        # thin back strap sitting on the glute cleft
        bot_parts += add_capsule("thong_back", sk(spec, 0, 0.160, 1.012), sk(spec, 0, 0.152, 0.905),
                                 0.009 * S, 0.007 * S, bot_main, vertices=12)
        for side, sx in (("L", 1), ("R", -1)):
            # high-cut hip straps: front waist -> hip bone -> back thong
            bot_parts += add_capsule(f"thong_side_f_{side}", sk(spec, sx * 0.102, -0.078, 1.020),
                                     sk(spec, sx * 0.188, 0.010, 1.006), 0.006 * S, 0.006 * S, bot_main, vertices=12)
            bot_parts += add_capsule(f"thong_side_b_{side}", sk(spec, sx * 0.188, 0.010, 1.006),
                                     sk(spec, sx * 0.046, 0.152, 0.982), 0.006 * S, 0.006 * S, bot_main, vertices=12)
            # thigh-high stockings from upper thigh to ankle
            hx = hw * sx
            hipj = Vector(sk(spec, hx, 0.0, 0.92))
            knee = Vector(sk(spec, hx + 0.006 * sx, 0.0, 0.50))
            ankle = Vector(sk(spec, hx + 0.006 * sx, 0.006, 0.095))
            top_p = hipj + (knee - hipj) * 0.70
            bot_stockings += add_capsule(f"stocking_thigh_{side}", top_p, knee, 0.085 * S, 0.073 * S, mats["stocking"], vertices=24)
            bot_stockings += add_capsule(f"stocking_shin_{side}", knee, ankle, 0.075 * S, 0.049 * S, mats["stocking"], vertices=24)
            # crisp crimson stocking-top band with a gold charm
            band = add_torus(f"TRIM_stocktop_{side}", (top_p.x, top_p.y, top_p.z), 0.083 * S, 0.011 * S, mats["bottom_trim"], seg=28, ring=10)
            trims.append(band)
            trims.append(add_sphere(f"TRIM_stockcharm_{side}", (top_p.x + sx * 0.081 * S, top_p.y - 0.010 * S, top_p.z),
                                    (0.010 * S, 0.010 * S, 0.010 * S), mats["bottom_accent"], 12, 8))
        ring("TRIM_thong_waist", sk(spec, 0, 0.005, 1.020), 0.146 * S, 0.007 * S, mats["bottom_trim"], 0.78)
        trims.append(add_cube("TRIM_thong_buckle", sk(spec, 0, -0.128, 1.020), (0.036 * S, 0.009 * S, 0.034 * S),
                              mats["bottom_accent"], bevel=0.005 * S))
    else:
        waist_top = 1.055 if bottom in ("leggings", "track") else 1.035
        pelvis_r = 0.170 if bottom in ("leggings", "track") else 0.180
        bot_parts.append(add_sphere("bot_pelvis", sk(spec, 0, 0.008, 0.985), (pelvis_r * S * (hw / 0.095), 0.122 * S, 0.125 * S), bot_main))
        bot_parts.append(add_sphere("bot_glute_L", sk(spec, 0.070, 0.070, 0.955), (0.086 * S, 0.084 * S, 0.092 * S), bot_main))
        bot_parts.append(add_sphere("bot_glute_R", sk(spec, -0.070, 0.070, 0.955), (0.086 * S, 0.084 * S, 0.092 * S), bot_main))
        bot_parts.append(add_sphere("bot_crotch", sk(spec, 0, -0.012, 0.935), (0.136 * S * (hw / 0.095), 0.114 * S, 0.120 * S), bot_main))
        bot_parts.append(add_sphere("bot_front", sk(spec, 0, -0.015, 0.99), (0.158 * S * (hw / 0.095), 0.114 * S, 0.112 * S), bot_main))
        bot_parts.append(add_sphere("bot_waist", sk(spec, 0, 0.0, waist_top - 0.03), (0.150 * S * wst + 0.012 * S, 0.112 * S, 0.075 * S), bot_main))
        for side, sx in (("L", 1), ("R", -1)):
            hx = hw * sx
            hipj = Vector(sk(spec, hx, 0.0, 0.92))
            knee = Vector(sk(spec, hx + 0.006 * sx, 0.0, 0.50))
            ankle = Vector(sk(spec, hx + 0.006 * sx, 0.006, 0.095))
            if bottom == "cargo":
                r_h, r_k, r_a = 0.102, 0.086, 0.066
                bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
                bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)
                px = (hx + 0.072 * sx)
                bot_parts.append(add_cube(f"cargo_pocket_{side}", sk(spec, px, -0.015, 0.72),
                                          (0.055 * S, 0.12 * S, 0.14 * S), bot_main, bevel=0.018 * S))
                band = add_torus(f"TRIM_ankle_{side}", (ankle.x, ankle.y, ankle.z + 0.015), r_a * S * 1.07, 0.011 * S,
                                 mats["bottom_trim"], seg=24, ring=8)
                trims.append(band)
            elif bottom == "wide":
                r_h, r_k, r_a = 0.100, 0.096, 0.110
                bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
                bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)
                band = add_torus(f"TRIM_hem_leg_{side}", (ankle.x, ankle.y, 0.145), r_a * S * 0.99, 0.012 * S,
                                 mats["bottom_trim"], seg=28, ring=8)
                trims.append(band)
            else:  # leggings / track
                r_h, r_k, r_a = 0.094, 0.062, 0.043
                bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
                bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)
                band = add_torus(f"TRIM_ankle_{side}", (ankle.x, ankle.y, ankle.z + 0.012), r_a * S * 1.06, 0.010 * S,
                                 mats["bottom_trim"], seg=24, ring=8)
                trims.append(band)
        ring("TRIM_waist", sk(spec, 0, 0.0, waist_top - 0.012), (0.151 * S * wst + 0.012 * S), 0.013 * S,
             mats["bottom_trim"], 0.745)

    # =================== SHOES ===================
    shoes = []
    for side, sx in (("L", 1), ("R", -1)):
        hx = hw * sx + 0.006 * sx
        cx = hx
        if spec.get("shoes") == "heels":
            # red-soled stiletto pumps
            shoes.append(add_cube(f"heel_toesole_{side}", sk(spec, cx, -0.100, 0.016), (0.072 * S, 0.170 * S, 0.014 * S),
                                  mats["shoe_trim"], bevel=0.020 * S))
            shoes.append(add_sphere(f"heel_arch_{side}", sk(spec, cx, -0.010, 0.055), (0.034 * S, 0.088 * S, 0.028 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"heel_vamp_{side}", sk(spec, cx, -0.092, 0.046), (0.036 * S, 0.075 * S, 0.026 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"heel_toe_{side}", sk(spec, cx, -0.170, 0.036), (0.028 * S, 0.055 * S, 0.020 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"heel_counter_{side}", sk(spec, cx, 0.020, 0.080), (0.032 * S, 0.038 * S, 0.042 * S), mats["shoe_main"]))
            shoes.append(add_cone(f"heel_spike_{side}", sk(spec, cx, 0.022, 0.038), 0.0035 * S, 0.011 * S, 0.074 * S, mats["shoe_main"], vertices=12))
            shoes.append(add_sphere(f"heel_tip_{side}", sk(spec, cx, 0.022, 0.003), (0.006 * S, 0.006 * S, 0.004 * S), mats["shoe_trim"], 10, 8))
        else:
            cy = -0.065
            shoes.append(add_cube(f"shoe_sole_{side}", sk(spec, cx, cy - 0.020, 0.016), (0.104 * S, 0.292 * S, 0.032 * S),
                                  mats["sole"], bevel=0.024 * S))
            shoes.append(add_cube(f"shoe_midsole_{side}", sk(spec, cx, cy - 0.020, 0.038), (0.100 * S, 0.274 * S, 0.024 * S),
                                  mats["shoe_trim"], bevel=0.020 * S))
            shoes.append(add_sphere(f"shoe_upper_{side}", sk(spec, cx, cy + 0.004, 0.070), (0.050 * S, 0.130 * S, 0.057 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"shoe_toe_{side}", sk(spec, cx, cy - 0.102, 0.058), (0.045 * S, 0.055 * S, 0.043 * S), mats["shoe_trim"]))
            shoes.append(add_sphere(f"shoe_heel_{side}", sk(spec, cx, cy + 0.094, 0.080), (0.045 * S, 0.047 * S, 0.064 * S), mats["shoe_main"]))
            shoes.append(add_sphere(f"shoe_tongue_{side}", sk(spec, cx, cy + 0.022, 0.102), (0.030 * S, 0.055 * S, 0.033 * S), mats["shoe_accent"]))
            shoes.append(add_torus(f"shoe_collar_{side}", sk(spec, cx, cy + 0.078, 0.114), 0.043 * S, 0.013 * S, mats["shoe_main"]))
            for li in range(3):
                ly = cy - 0.058 + li * 0.034
                shoes.append(add_cylinder(f"shoe_lace_{side}_{li}", sk(spec, cx, ly, 0.112 - li * 0.008),
                                          0.0055 * S, 0.056 * S, mats["shoe_trim"], rot=(0, math.radians(90), 0), vertices=8))
    return top_parts, top_trim_parts, bot_parts, bot_stockings, shoes, trims


def _build_hair_and_face(spec, mats):
    """Head-rigid detail: eyes, lids, brows, lashes, lips, designed hair."""
    S = spec["height"] / 1.68
    objs = []
    skin = mats["skin"]
    # almond eyes set into the face with sculpted lids (East Asian features)
    for sx in (1, -1):
        ex = 0.033 * sx
        objs.append(add_sphere(f"eye_white_{sx}", sk(spec, ex, -0.0885, 1.632),
                               (0.0155 * S, 0.010 * S, 0.0112 * S), mats["eye_white"], 24, 14))
        objs.append(add_sphere(f"iris_{sx}", sk(spec, ex, -0.0960, 1.632),
                               (0.0076 * S, 0.0042 * S, 0.0078 * S), mats["iris"], 20, 12))
        objs.append(add_sphere(f"pupil_{sx}", sk(spec, ex, -0.0982, 1.632),
                               (0.0034 * S, 0.0020 * S, 0.0036 * S), mats["pupil"], 16, 10))
        objs.append(add_sphere(f"glint_{sx}", sk(spec, ex - 0.0028 * sx, -0.1000, 1.6340),
                               (0.0013 * S, 0.0009 * S, 0.0013 * S), mats["eye_white"], 10, 8))
        objs.append(add_sphere(f"lid_upper_{sx}", sk(spec, ex, -0.0935, 1.6415),
                               (0.0190 * S, 0.0095 * S, 0.0068 * S), skin, 20, 12))
        objs.append(add_sphere(f"lid_lower_{sx}", sk(spec, ex, -0.0928, 1.6215),
                               (0.0165 * S, 0.0075 * S, 0.0038 * S), skin, 20, 12))
        # soft epicanthic inner corner
        objs.append(add_sphere(f"lid_inner_{sx}", sk(spec, sx * 0.0155, -0.0965, 1.6290),
                               (0.0065 * S, 0.0055 * S, 0.0052 * S), skin, 16, 10))
        # extended eyeliner flick at the outer corner
        objs.append(add_tube_curve(f"lash_{sx}", [[
            sk(spec, ex - 0.0165 * sx, -0.0988, 1.6380),
            sk(spec, ex, -0.1030, 1.6428),
            sk(spec, ex + 0.0180 * sx, -0.0988, 1.6400),
            sk(spec, ex + 0.0230 * sx, -0.0950, 1.6435),
        ]], 0.0017 * S, mats["lash"]))
        objs.append(add_tube_curve(f"brow_{sx}", [[
            sk(spec, ex - 0.020 * sx, -0.0940, 1.6570),
            sk(spec, ex + 0.004 * sx, -0.0995, 1.6605),
            sk(spec, ex + 0.024 * sx, -0.0945, 1.6560),
        ]], 0.0024 * S, mats["brow"]))
    # lips (soft, refined)
    objs.append(add_sphere("lip_upper_L", sk(spec, 0.0075, -0.1020, 1.5635),
                           (0.0105 * S, 0.0058 * S, 0.0038 * S), mats["lip"]))
    objs.append(add_sphere("lip_upper_R", sk(spec, -0.0075, -0.1020, 1.5635),
                           (0.0105 * S, 0.0058 * S, 0.0038 * S), mats["lip"]))
    objs.append(add_sphere("lip_lower", sk(spec, 0, -0.1030, 1.5570),
                           (0.0145 * S, 0.0068 * S, 0.0052 * S), mats["lip"]))

    hair = mats["hair"]
    hi = mats["hair_hi"]
    style = spec["hair_style"]

    # single scalp cap (shared base); hair is pulled back/side-parted per style
    if style != "bob":
        cap = add_sphere("hair_cap", sk(spec, 0, 0.014, 1.648),
                         (0.099 * S, 0.104 * S, 0.109 * S), hair, 32, 18)
        objs.append(cap)

    def strand(name, pts, r, m=None, res=3):
        objs.append(add_tube_curve(name, [pts], r * S, m or hair, resolution=res))

    if style == "ponytail":
        # sleek pulled-back hair with high ponytail
        tie = Vector(sk(spec, 0, 0.100, 1.680))
        objs.append(add_torus("hair_tie", tie, 0.034 * S, 0.011 * S, mats["top_accent"],
                              rot=(math.radians(70), 0, 0)))
        # ponytail: layered strands flowing from the tie
        for k in range(28):
            ang = k / 28.0 * math.pi * 2
            rad = 0.016 + 0.012 * (k % 3) / 2.0
            pts = []
            for i in range(10):
                u = i / 9.0
                z = 1.672 - u * 0.66
                y = 0.103 + 0.045 * math.sin(u * math.pi * 0.9) + 0.082 * u
                wave = 0.018 * math.sin(u * 6.5 + k * 0.6) * (0.35 + u)
                pts.append(sk(spec, math.cos(ang) * rad * (1 + 0.9 * u) + wave,
                              y + math.sin(ang) * rad * 0.55, z))
            strand(f"pony_strand_{k}", pts, 0.0125 * (1.05 - 0.45 * (k % 4) / 3.0),
                   hair if k % 5 else hi, res=4)
        for k in range(4):
            pts = []
            for i in range(9):
                u = i / 8.0
                pts.append(sk(spec, 0.012 * math.sin(u * 5 + k),
                              0.108 + 0.045 * math.sin(u * math.pi * 0.9) + 0.080 * u,
                              1.670 - u * 0.64))
            strand(f"pony_core_{k}", pts, 0.023, hair, res=4)
    elif style == "long_straight":
        # sleek long dark hair with curtain bangs
        objs.append(add_sphere("hair_back", sk(spec, 0, 0.105, 1.385),
                               (0.100 * S, 0.050 * S, 0.300 * S), hair, 28, 18))
        for k in range(11):
            xk = (-0.086 + 0.172 * k / 10.0)
            pts = []
            for i in range(7):
                u = i / 6.0
                z = 1.64 - u * 0.58
                pts.append(sk(spec, xk * (1 + 0.16 * u), 0.153 + 0.014 * math.sin(u * 3 + k), z))
            strand(f"long_back_strand_{k}", pts, 0.0090, hair if k % 5 else hi, res=4)
        for side in (1, -1):
            for k in range(2):
                pts = []
                for i in range(6):
                    u = i / 5.0
                    pts.append(sk(spec, side * (0.086 + 0.030 * u + k * 0.010),
                                  -0.030 + 0.085 * u, 1.65 - 0.40 * u))
                strand(f"long_front_{side}_{k}", pts, 0.0095, hair if k % 2 else hi, res=4)
            # solid curtain-bang sweep framing the forehead
            objs.append(add_sphere(f"curtain_{side}", sk(spec, side * 0.052, -0.082, 1.680),
                                   (0.044 * S, 0.026 * S, 0.062 * S), hair, 24, 14))
    elif style == "bob":
        # chin-length bob with a clean straight fringe
        objs.append(add_sphere("bob_volume", sk(spec, 0, 0.014, 1.612),
                               (0.108 * S, 0.103 * S, 0.130 * S), hair, 30, 18))
        for side in (1, -1):
            objs.append(add_sphere(f"bob_side_{side}", sk(spec, side * 0.078, -0.030, 1.592),
                                   (0.036 * S, 0.062 * S, 0.108 * S), hair, 24, 14))
        objs.append(add_sphere("bob_fringe", sk(spec, 0, -0.076, 1.698),
                               (0.076 * S, 0.032 * S, 0.042 * S), hair, 28, 16))
        for k in range(6):
            xk = -0.058 + 0.116 * k / 5.0
            strand(f"bob_fringe_detail_{k}", [sk(spec, xk, -0.104, 1.706),
                                              sk(spec, xk * 0.98, -0.108, 1.672),
                                              sk(spec, xk * 0.95, -0.106, 1.656)], 0.0032, hi if k % 3 == 0 else hair)
        for k in range(10):
            ang = -1.25 + 2.50 * k / 9.0
            xk = 0.094 * math.sin(ang)
            yy = 0.014 + 0.098 * math.cos(ang) * 0.72
            strand(f"bob_end_{k}", [sk(spec, xk * 1.02, yy, 1.532),
                                    sk(spec, xk * 1.03, yy - 0.004, 1.495),
                                    sk(spec, xk * 1.00, yy + 0.004, 1.468)], 0.0075, hair if k % 4 else hi)
    else:  # waves
        # long side-parted waves
        objs.append(add_sphere("wave_back", sk(spec, 0, 0.105, 1.380),
                               (0.105 * S, 0.054 * S, 0.320 * S), hair, 28, 18))
        objs.append(add_sphere("wave_fringe", sk(spec, 0.040, -0.078, 1.688),
                               (0.066 * S, 0.030 * S, 0.046 * S), hair, 24, 14))
        for k in range(4):
            strand(f"wave_fringe_detail_{k}", [sk(spec, 0.014 + k * 0.016, -0.104, 1.700),
                                               sk(spec, 0.050 + k * 0.015, -0.106, 1.674),
                                               sk(spec, 0.082 + k * 0.012, -0.094, 1.652)], 0.0032, hi if k == 0 else hair)
        for k in range(16):
            base_x = (-0.094 + 0.188 * k / 15.0)
            side = 1 if base_x >= 0 else -1
            pts = []
            for i in range(9):
                u = i / 8.0
                wave = 0.032 * math.sin(u * 6.5 + k * 0.5) * (0.3 + u)
                z = 1.65 - u * 0.55
                pts.append(sk(spec, base_x * (1 + 0.24 * u) + wave + side * 0.02 * u,
                              0.152 + 0.026 * math.cos(u * 5.5 + k * 0.4), z))
            strand(f"wave_back_strand_{k}", pts, 0.0115, hair if k % 5 else hi, res=4)
        for side in (1, -1):
            for k in range(3):
                pts = []
                for i in range(8):
                    u = i / 7.0
                    wave = 0.024 * math.sin(u * 6.0 + k)
                    pts.append(sk(spec, side * (0.094 + 0.034 * u + k * 0.011) + wave,
                                  -0.018 + 0.080 * u, 1.63 - 0.46 * u))
                strand(f"wave_lock_{side}_{k}", pts, 0.0125, hair if k % 3 else hi, res=4)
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

    bcen = [(0.074 * S, -0.082 * S, 1.288 * S), (-0.074 * S, -0.082 * S, 1.288 * S)]
    brad = (0.060 * bust * S * 1.85, 0.066 * bust * S * 1.85, 0.066 * bust * S * 1.85)
    b_amp = (0.048 if curvy else 0.030) * S
    specs.append(("jiggle_bust", (0.0, -0.42, 0.38), bcen, brad, b_amp))
    specs.append(("jiggle_bust_side", (0.55, 0.0, 0.05), bcen, brad, b_amp * 0.85))

    gcen = [(0.070 * S, 0.070 * S, 0.952 * S), (-0.070 * S, 0.070 * S, 0.952 * S)]
    grad = (0.078 * glute_m * S * 1.75, 0.078 * glute_m * S * 1.75, 0.090 * glute_m * S * 1.75)
    g_amp = (0.050 if curvy else 0.032) * S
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
                f -= 0.30 * wc
            # front brief area
            if y < 0.06 and 0.85 < z < 1.07 and ax < 0.215:
                wf = (1.0 - sstep(0.00, 0.05, y)) * sstep(0.86, 0.91, z) * (1.0 - sstep(1.01, 1.06, z))
                f -= 0.12 * wf
            # bust skin tucked under the satin cups
            if y < 0.04 and 1.20 < z < 1.40 and ax < 0.175:
                wb = (1.0 - sstep(-0.01, 0.04, y)) * sstep(1.21, 1.26, z) * (1.0 - sstep(1.34, 1.39, z))
                f -= 0.09 * wb
            # upper back tucked under the corset back band so bent/reaching
            # poses never push skin spikes through the black satin
            if y > 0.035 and 0.96 < z < 1.33 and ax < 0.165:
                wbb = sstep(0.96, 1.01, z) * (1.0 - sstep(1.27, 1.33, z))
                f -= 0.20 * wbb
            # lower legs are inside the stockings
            if z < 0.72:
                wl = 1.0 - sstep(0.58, 0.72, z)
                f -= 0.32 * wl
            if f < 0.98:
                v.co.x *= f
                v.co.y *= f
    else:
        prune_hidden_body(body, spec)

    # Lorrie's multi-shell satin/stocking mesh is bound from the clean body
    # surface (bone heat on the joined mesh failed on some Blender builds);
    # the other dancers' loose hoodie/track garments use Blender's regular
    # auto weights on the joined mesh, as before.
    arm = None
    if spec['id'] == 'lorrie':
        arm = create_humanoid_armature(f"RIG_{spec['id']}", h=S,
                                       shoulder_w=spec["shoulder"], hip_w=spec["hip"])
        move_to_coll(arm, collection)
        ok = parent_mesh_auto(body, arm)
        if not ok:
            print("BODY_WEIGHT_FALLBACK", spec["id"], "ok", ok)
            fallback_skin(body, arm)
        else:
            fix_unweighted(body, arm)
        # delete skin that sits under the opaque corset/brief/stockings so it
        # can never poke through the satin shells when the torso bends
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(body.data)
        kill = []
        for f in bm.faces:
            c = f.calc_center_median()
            ax, y, z = abs(c.x) / S, c.y / S, c.z / S
            hidden = False
            if 0.99 < z < 1.242 and ax < 0.165:
                hidden = True
            if y > 0.01 and z < 1.312 and ax < 0.136:
                hidden = True
            if z < 0.675:
                hidden = True
            if hidden:
                kill.append(f)
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bm.to_mesh(body.data)
        bm.free()

    top_parts, top_trim_parts, bot_parts, bot_stockings, shoes, trims = _outfit_parts(spec, mats)
    if spec["top"] == "lingerie_corset":
        # Separate red satin cups and black corset/straps unions: each stays
        # one smooth single-material mesh, so there is no zig-zag seam where
        # the colours meet.
        top_pieces = []
        if top_parts:
            top_pieces.append(voxel_union(top_parts, f"CHR_{spec['id']}_Top_Cups",
                                          voxel=0.0096 * S, smooth=4, decimate=0.56, mat=mats["top_main"]))
        if top_trim_parts:
            top_pieces.append(voxel_union(top_trim_parts, f"CHR_{spec['id']}_Top_Corset",
                                          voxel=0.0100 * S, smooth=4, decimate=0.54, mat=mats["top_trim"]))
        if len(top_pieces) > 1:
            top = join_objects(top_pieces, f"CHR_{spec['id']}_Top")
        else:
            top = top_pieces[0]
    else:
        top = voxel_union(top_parts, f"CHR_{spec['id']}_Top",
                          voxel=0.0086 * spec["height"] / 1.68, smooth=3, decimate=0.72)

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
                      voxel=(0.0112 if spec["bottom"] == "lingerie_bottom" else 0.0086) * spec["height"] / 1.68,
                      smooth=(2 if spec["bottom"] == "lingerie_bottom" else 3),
                      decimate=(0.30 if spec["bottom"] == "lingerie_bottom" else 0.72))

    if spec["bottom"] == "lingerie_bottom":
        # black brief/thong shell, clean single material
        bot.data.materials.clear()
        bot.data.materials.append(mats["bottom_main"])
        for p in bot.data.polygons:
            p.material_index = 0
            p.use_smooth = True
        if bot_stockings:
            st = voxel_union(bot_stockings, f"CHR_{spec['id']}_Stockings",
                             voxel=0.0098 * S, smooth=3, decimate=0.48, mat=mats["stocking"])
            for p in st.data.polygons:
                p.material_index = 0
                p.use_smooth = True
            bot = join_objects([bot, st], f"CHR_{spec['id']}_Bottom")
    else:
        def bot_chooser(c):
            S = spec["height"] / 1.68
            z = c.z / S
            ax = abs(c.x) / S
            wb = 1.025 if spec["bottom"] in ("leggings", "track") else 1.000
            if z > wb:
                return 1
            if z < 0.135:
                return 1
            return 0
        bot_mats = [mats["bottom_main"], mats["bottom_trim"], mats["bottom_accent"]]
        assign_materials(bot, bot_mats, bot_chooser)

    if spec['id'] == 'lorrie':
        # satin corset/cups use a smooth height-based torso bind (no lateral
        # hand/arm weights -> no poking fins when the torso twists); the
        # brief/stockings follow the torso and leg bones from the body.
        skip_arms = ("shoulder", "upperarm", "forearm", "hand")
        bind_torso_smooth(top, arm, S)
        transfer_weights_nearest(body, bot, arm, exclude=skip_arms)

    # main deformable mesh: body + garments (body stays active so its clean
    # auto-weight armature modifier and groups win)
    select_only([body, top, bot])
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    char_mesh = bpy.context.object
    char_mesh.name = f"CHR_{spec['id']}_Body"
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    if arm is None:
        arm = create_humanoid_armature(f"RIG_{spec['id']}", h=S,
                                       shoulder_w=spec["shoulder"], hip_w=spec["hip"])
        move_to_coll(arm, collection)
        ok = parent_mesh_auto(char_mesh, arm)
        if not ok:
            print("BODY_WEIGHT_FALLBACK", spec["id"], "ok", ok)
            fallback_skin(char_mesh, arm)
        else:
            fix_unweighted(char_mesh, arm)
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
        if y < -.094 and 1.547 < z < 1.571:
            smile.data[v.index].co.z += .005*S*(abs(x)/.019)**2
            smile.data[v.index].co.x *= 1.14
        if y < -.08 and .008 < x < .061 and 1.615 < z < 1.651:
            wink.data[v.index].co.z = S*(1.631+.09*(z-1.631))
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
