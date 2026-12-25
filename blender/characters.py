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
        "id": "lorrie", "name": "Lorrie", "age": "24", "height": 1.69,
        "shoulder": 0.185, "hip": 0.097, "waist": 0.96, "bust": 1.00,
        "skin": "#c78e6c", "hair": "#171116", "hair_style": "ponytail",
        "brunette_tip": "#5a2a3d", "lips": "#a94d5b", "eye": "#4a2b1d",
        "top": "crop_jacket", "bottom": "leggings",
        "top_main": "#6d1427", "top_trim": "#141016", "top_accent": "#d9a441",
        "bottom_main": "#17161c", "bottom_trim": "#b08c4e", "bottom_accent": "#b01f32",
        "shoe_main": "#16151a", "shoe_trim": "#f1ece4", "shoe_accent": "#b01f32",
        "sleeve": "long", "waist_z": 1.06, "top_z": 1.43,
        "personality": "leader; precise and calm",
    },
    {
        "id": "mina", "name": "Mina", "age": "25", "height": 1.67,
        "shoulder": 0.180, "hip": 0.094, "waist": 0.98, "bust": 0.96,
        "skin": "#d6a17f", "hair": "#0e1116", "hair_style": "long_straight",
        "brunette_tip": "#1e3a42", "lips": "#b45c66", "eye": "#3b2418",
        "top": "hoodie", "bottom": "cargo",
        "top_main": "#1c5d68", "top_trim": "#e9e4da", "top_accent": "#8ad6d1",
        "bottom_main": "#2b2c31", "bottom_trim": "#17181c", "bottom_accent": "#6fc7c2",
        "shoe_main": "#e8e4dc", "shoe_trim": "#1f2227", "shoe_accent": "#1c5d68",
        "sleeve": "long", "waist_z": 1.02, "top_z": 1.43,
        "personality": "steady anchor; grounded weight transfer",
    },
    {
        "id": "aeri", "name": "Aeri", "age": "23", "height": 1.61,
        "shoulder": 0.174, "hip": 0.094, "waist": 0.95, "bust": 0.98,
        "skin": "#d9ae92", "hair": "#3d2420", "hair_style": "bob",
        "brunette_tip": "#7a4c38", "lips": "#bf6672", "eye": "#4b2e20",
        "top": "tee", "bottom": "wide",
        "top_main": "#d8c9ee", "top_trim": "#5b3e8c", "top_accent": "#f6f1ff",
        "bottom_main": "#3a3458", "bottom_trim": "#d8c9ee", "bottom_accent": "#f0e7ff",
        "shoe_main": "#f4f1ec", "shoe_trim": "#5b3e8c", "shoe_accent": "#b9a5e6",
        "sleeve": "elbow", "waist_z": 1.04, "top_z": 1.43,
        "personality": "expressive stylist; crisp arm shapes",
    },
    {
        "id": "nova", "name": "Nova", "age": "26", "height": 1.74,
        "shoulder": 0.194, "hip": 0.101, "waist": 0.97, "bust": 1.02,
        "skin": "#b97c5a", "hair": "#0c1020", "hair_style": "waves",
        "brunette_tip": "#2748a0", "lips": "#a84a5e", "eye": "#2f1c14",
        "top": "track_jacket", "bottom": "track",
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
    m["skin"] = make_mat(f"{cid}_skin", hex_rgb(spec["skin"])[:3], rough=0.44,
                         subsurface=0.18, spec=0.45, bump_strength=0.05)
    m["skin_deep"] = make_mat(f"{cid}_skin_deep", hex_rgb(spec["skin"])[:3], rough=0.5, spec=0.4)
    m["hair"] = make_mat(f"{cid}_hair", hex_rgb(spec["hair"])[:3], rough=0.32, spec=0.55,
                         coat=0.2, color_b=hex_rgb(spec["brunette_tip"])[:3])
    m["hair_hi"] = make_mat(f"{cid}_hair_hi", hex_rgb(spec["brunette_tip"])[:3], rough=0.36, spec=0.5)
    m["eye_white"] = flat_mat(f"{cid}_eye_white", (0.82, 0.80, 0.78), rough=0.18)
    m["iris"] = flat_mat(f"{cid}_iris", hex_rgb(spec["eye"])[:3], rough=0.12)
    m["pupil"] = flat_mat(f"{cid}_pupil", (0.006, 0.005, 0.005), rough=0.1)
    m["lash"] = flat_mat(f"{cid}_lash", (0.015, 0.012, 0.014), rough=0.45)
    m["brow"] = flat_mat(f"{cid}_brow", hex_rgb(spec["hair"])[:3], rough=0.55)
    m["lip"] = make_mat(f"{cid}_lip", hex_rgb(spec["lips"])[:3], rough=0.32, spec=0.5)
    m["top_main"] = make_mat(f"{cid}_top_main", hex_rgb(spec["top_main"])[:3],
                             rough=0.72 if spec["top"] in ("hoodie", "tee") else 0.42,
                             cloth=True, sheen=0.25 * (spec["top"] in ("hoodie", "tee")))
    m["top_trim"] = make_mat(f"{cid}_top_trim", hex_rgb(spec["top_trim"])[:3], rough=0.55, cloth=True)
    m["top_accent"] = make_mat(f"{cid}_top_accent", hex_rgb(spec["top_accent"])[:3],
                               rough=0.48, cloth=True, sheen=0.2)
    m["bottom_main"] = make_mat(f"{cid}_bottom_main", hex_rgb(spec["bottom_main"])[:3],
                                 rough=0.78 if spec["bottom"] in ("cargo", "wide") else 0.5,
                                 cloth=True, sheen=0.15 if spec["bottom"] in ("cargo", "wide") else 0.0)
    m["bottom_trim"] = make_mat(f"{cid}_bottom_trim", hex_rgb(spec["bottom_trim"])[:3], rough=0.55, cloth=True)
    m["bottom_accent"] = make_mat(f"{cid}_bottom_accent", hex_rgb(spec["bottom_accent"])[:3], rough=0.48, cloth=True)
    m["shoe_main"] = make_mat(f"{cid}_shoe_main", hex_rgb(spec["shoe_main"])[:3], rough=0.5, cloth=True)
    m["shoe_trim"] = make_mat(f"{cid}_shoe_trim", hex_rgb(spec["shoe_trim"])[:3], rough=0.62, cloth=True)
    m["shoe_accent"] = make_mat(f"{cid}_shoe_accent", hex_rgb(spec["shoe_accent"])[:3], rough=0.42)
    m["sole"] = flat_mat(f"{cid}_sole", (0.72, 0.70, 0.66), rough=0.7)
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
    parts.append(add_sphere("pelvis", sk(spec, 0, 0.008, 0.97), (0.155 * S * (hw / 0.095), 0.108 * S, 0.135 * S), skin))
    parts.append(add_sphere("glute_L", sk(spec, 0.068, 0.065, 0.955), (0.075 * S, 0.072 * S, 0.082 * S), skin))
    parts.append(add_sphere("glute_R", sk(spec, -0.068, 0.065, 0.955), (0.075 * S, 0.072 * S, 0.082 * S), skin))
    if bust > 0.9:
        bx = 0.071
        bz = 1.285
        parts.append(add_sphere("bust_L", sk(spec, bx, -0.080, bz), (0.066 * S * bust, 0.060 * S * bust, 0.061 * S * bust), skin))
        parts.append(add_sphere("bust_R", sk(spec, -bx, -0.080, bz), (0.066 * S * bust, 0.060 * S * bust, 0.061 * S * bust), skin))

    # shoulders and neck
    parts.append(add_sphere("shoulder_L", sk(spec, sw, 0.0, 1.385), (0.060 * S, 0.056 * S, 0.058 * S), skin))
    parts.append(add_sphere("shoulder_R", sk(spec, -sw, 0.0, 1.385), (0.060 * S, 0.056 * S, 0.058 * S), skin))
    parts.append(add_sphere("trap", sk(spec, 0, 0.012, 1.40), (0.135 * S, 0.070 * S, 0.050 * S), skin))
    parts += add_capsule("neck", sk(spec, 0, 0.004, 1.43), sk(spec, 0, 0.0, 1.545), 0.050 * S, 0.045 * S, skin, vertices=24)

    # head (stylised realistic adult proportions)
    parts.append(add_sphere("skull", sk(spec, 0, -0.004, 1.625), (0.091 * S, 0.103 * S, 0.118 * S), skin, 36, 20))
    parts.append(add_sphere("jaw", sk(spec, 0, -0.024, 1.555), (0.073 * S, 0.082 * S, 0.071 * S), skin, 28, 16))
    parts.append(add_sphere("cheek_L", sk(spec, 0.047, -0.055, 1.585), (0.034 * S, 0.038 * S, 0.040 * S), skin))
    parts.append(add_sphere("cheek_R", sk(spec, -0.047, -0.055, 1.585), (0.034 * S, 0.038 * S, 0.040 * S), skin))
    parts.append(add_sphere("nose", sk(spec, 0, -0.109, 1.602), (0.013 * S, 0.021 * S, 0.027 * S), skin))
    parts.append(add_sphere("nose_bridge", sk(spec, 0, -0.101, 1.625), (0.011 * S, 0.016 * S, 0.030 * S), skin))
    parts.append(add_sphere("ear_L", sk(spec, 0.091, 0.003, 1.612), (0.012 * S, 0.022 * S, 0.032 * S), skin))
    parts.append(add_sphere("ear_R", sk(spec, -0.091, 0.003, 1.612), (0.012 * S, 0.022 * S, 0.032 * S), skin))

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
            parts += add_capsule(f"finger_{side}_{fi}", base, tip, 0.0095 * S, 0.0072 * S, skin, vertices=12)
        thumb_base = palm_c + Vector((-0.028 * sx * S, -0.012 * S, -0.010 * S))
        thumb_tip = thumb_base + Vector((-0.028 * sx * S, -0.024 * S, -0.038 * S))
        parts += add_capsule(f"thumb_{side}", thumb_base, thumb_tip, 0.011 * S, 0.008 * S, skin, vertices=12)

    # legs
    for side, sx in (("L", 1), ("R", -1)):
        hx = hw * sx
        hipj = Vector(sk(spec, hx, 0.0, 0.92))
        knee = Vector(sk(spec, hx + 0.006 * sx, 0.0, 0.50))
        ankle = Vector(sk(spec, hx + 0.006 * sx, 0.006, 0.095))
        parts += add_capsule(f"thigh_{side}", hipj, knee, 0.082 * S, 0.052 * S, skin, vertices=24)
        parts += add_capsule(f"shin_{side}", knee, ankle, 0.050 * S, 0.033 * S, skin, vertices=24)
        parts.append(add_sphere(f"calf_{side}", sk(spec, hx + 0.006 * sx, 0.022, 0.33), (0.050 * S, 0.052 * S, 0.085 * S), skin))
        parts.append(add_sphere(f"ankle_{side}", ankle, (0.034 * S, 0.036 * S, 0.042 * S), skin))
        parts.append(add_sphere(f"foot_{side}", sk(spec, hx + 0.006 * sx, -0.060, 0.045), (0.044 * S, 0.112 * S, 0.038 * S), skin))
    return parts


def _outfit_parts(spec, mats):
    """Each garment is modelled as a real shell over the body and remeshed separately."""
    S = spec["height"] / 1.68
    sw = spec["shoulder"]
    hw = spec["hip"]
    wst = spec["waist"]
    top_main = mats["top_main"]
    bot_main = mats["bottom_main"]

    # ---- top ----
    top_parts = []
    top = spec["top"]
    crop = top == "crop_jacket"
    top_main = mats["top_main"]
    if crop:
        top_parts.append(add_sphere("top_chest", sk(spec, 0, -0.006, 1.315), (0.170 * S, 0.116 * S, 0.125 * S), top_main))
        top_parts.append(add_sphere("top_ribs", sk(spec, 0, 0.0, 1.205), (0.150 * S * wst, 0.104 * S, 0.100 * S), top_main))
        top_parts.append(add_sphere("top_waist", sk(spec, 0, 0.0, 1.16), (0.146 * S * wst, 0.102 * S, 0.060 * S), top_main))
    else:
        top_parts.append(add_sphere("top_chest", sk(spec, 0, -0.006, 1.30), (0.176 * S, 0.118 * S, 0.155 * S), top_main))
        top_parts.append(add_sphere("top_ribs", sk(spec, 0, 0.0, 1.19), (0.158 * S * wst, 0.108 * S, 0.13 * S), top_main))
        top_parts.append(add_sphere("top_waist", sk(spec, 0, 0.0, 1.11), (0.148 * S * wst, 0.103 * S, 0.115 * S), top_main))
    if top == "hoodie":
        top_parts.append(add_sphere("top_hem", sk(spec, 0, 0.0, 1.04), (0.160 * S * (hw / 0.095), 0.115 * S, 0.09 * S), top_main))
        # hood folded behind neck
        top_parts.append(add_sphere("hood", sk(spec, 0, 0.095, 1.43), (0.105 * S, 0.075 * S, 0.080 * S), top_main))
    elif top == "track_jacket":
        top_parts.append(add_sphere("top_hem", sk(spec, 0, 0.0, 1.04), (0.158 * S * (hw / 0.095), 0.112 * S, 0.085 * S), top_main))
    if top in ("crop_jacket", "track_jacket"):
        top_parts.append(add_torus("collar", sk(spec, 0, 0.0, 1.435), 0.056 * S, 0.020 * S, top_main))
    # sleeves
    for side, sx in (("L", 1), ("R", -1)):
        sh = Vector(sk(spec, sw * sx, 0.0, 1.385))
        el = Vector(sk(spec, (sw + 0.062) * sx, 0.016 * sx, 1.10))
        wr = Vector(sk(spec, (sw + 0.117) * sx, 0.0, 0.845))
        r_sh, r_el, r_wr = 0.066, 0.057, 0.045
        if top in ("hoodie", "tee"):
            r_sh, r_el, r_wr = 0.072, 0.064, 0.050
        top_parts += add_capsule(f"sleeve_u_{side}", sh, sh + (el - sh) * 0.35, r_sh * S, (r_sh * 0.92) * S, top_main, vertices=24)
        if spec["sleeve"] == "long":
            top_parts += add_capsule(f"sleeve_m_{side}", sh + (el - sh) * 0.30, el, r_sh * 0.92 * S, r_el * S, top_main, vertices=24)
            top_parts += add_capsule(f"sleeve_f_{side}", el, wr, r_el * S, r_wr * S, top_main, vertices=24)
        elif spec["sleeve"] == "elbow":
            top_parts += add_capsule(f"sleeve_m_{side}", sh + (el - sh) * 0.30, el, r_sh * 0.92 * S, r_el * S, top_main, vertices=24)
        else:
            top_parts += add_capsule(f"sleeve_m_{side}", sh + (el - sh) * 0.30, sh + (el - sh) * 0.70, r_sh * 0.92 * S, r_el * S, top_main, vertices=24)

    # ---- bottom ----
    bot_parts = []
    bottom = spec["bottom"]
    waist_top = 1.055 if bottom in ("leggings", "track") else 1.035
    pelvis_r = 0.170 if bottom in ("leggings", "track") else 0.180
    bot_parts.append(add_sphere("bot_pelvis", sk(spec, 0, 0.008, 0.985), (pelvis_r * S * (hw / 0.095), 0.120 * S, 0.125 * S), bot_main))
    bot_parts.append(add_sphere("bot_glute_L", sk(spec, 0.068, 0.068, 0.955), (0.082 * S, 0.080 * S, 0.088 * S), bot_main))
    bot_parts.append(add_sphere("bot_glute_R", sk(spec, -0.068, 0.068, 0.955), (0.082 * S, 0.080 * S, 0.088 * S), bot_main))
    bot_parts.append(add_sphere("bot_waist", sk(spec, 0, 0.0, waist_top - 0.03), (0.145 * S * wst + 0.012 * S, 0.105 * S, 0.065 * S), bot_main))
    for side, sx in (("L", 1), ("R", -1)):
        hx = hw * sx
        hipj = Vector(sk(spec, hx, 0.0, 0.92))
        knee = Vector(sk(spec, hx + 0.006 * sx, 0.0, 0.50))
        ankle = Vector(sk(spec, hx + 0.006 * sx, 0.006, 0.095))
        if bottom == "leggings":
            r_h, r_k, r_a = 0.091, 0.060, 0.042
            bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
            bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)
        elif bottom == "cargo":
            r_h, r_k, r_a = 0.100, 0.084, 0.064
            bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
            bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)
            # cargo pockets on outer thighs
            px = (hx + 0.070 * sx)
            bot_parts.append(add_cube(f"cargo_pocket_{side}", sk(spec, px, -0.015, 0.72),
                                      (0.055 * S, 0.12 * S, 0.14 * S), bot_main, bevel=0.018 * S))
        elif bottom == "wide":
            r_h, r_k, r_a = 0.098, 0.094, 0.108
            bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
            bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)
        else:  # track
            r_h, r_k, r_a = 0.096, 0.075, 0.055
            bot_parts += add_capsule(f"bot_thigh_{side}", hipj, knee, r_h * S, r_k * S, bot_main, vertices=24)
            bot_parts += add_capsule(f"bot_shin_{side}", knee, ankle, r_k * S, r_a * S, bot_main, vertices=24)

    # sneakers (real construction: sole layers, upper, tongue, laces, trim)
    shoes = []
    for side, sx in (("L", 1), ("R", -1)):
        hx = hw * sx + 0.006 * sx
        cx = hx
        cy = -0.055
        cz = 0.0
        # outsole and midsole
        shoes.append(add_cube(f"shoe_sole_{side}", sk(spec, cx, cy - 0.015, 0.014), (0.092 * S, 0.265 * S, 0.028 * S),
                              mats["sole"], bevel=0.022 * S))
        shoes.append(add_cube(f"shoe_midsole_{side}", sk(spec, cx, cy - 0.015, 0.034), (0.088 * S, 0.250 * S, 0.022 * S),
                              mats["shoe_trim"], bevel=0.018 * S))
        # upper body
        shoes.append(add_sphere(f"shoe_upper_{side}", sk(spec, cx, cy + 0.005, 0.062), (0.044 * S, 0.118 * S, 0.052 * S), mats["shoe_main"]))
        shoes.append(add_sphere(f"shoe_toe_{side}", sk(spec, cx, cy - 0.095, 0.052), (0.040 * S, 0.050 * S, 0.038 * S), mats["shoe_trim"]))
        shoes.append(add_sphere(f"shoe_heel_{side}", sk(spec, cx, cy + 0.088, 0.070), (0.040 * S, 0.042 * S, 0.058 * S), mats["shoe_main"]))
        shoes.append(add_sphere(f"shoe_tongue_{side}", sk(spec, cx, cy + 0.020, 0.092), (0.027 * S, 0.050 * S, 0.030 * S), mats["shoe_accent"]))
        # ankle collar
        shoes.append(add_torus(f"shoe_collar_{side}", sk(spec, cx, cy + 0.070, 0.105), 0.038 * S, 0.012 * S, mats["shoe_main"]))
        # laces (three bars)
        for li in range(3):
            ly = cy - 0.055 + li * 0.032
            shoes.append(add_cylinder(f"shoe_lace_{side}_{li}", sk(spec, cx, ly, 0.100 - li * 0.007),
                                      0.005 * S, 0.050 * S, mats["shoe_trim"], rot=(0, math.radians(90), 0), vertices=8))
    return top_parts, bot_parts, shoes


def _build_hair_and_face(spec, mats):
    """Head-rigid detail: eyes, brows, lashes, lips, designed hair. Returns list of objects to join."""
    S = spec["height"] / 1.68
    objs = []
    face_y = -0.101
    # eyes
    for sx in (1, -1):
        ex = 0.034 * sx
        objs.append(add_sphere(f"eye_white_{sx}", sk(spec, ex, face_y, 1.633),
                               (0.0165 * S, 0.010 * S, 0.0165 * S), mats["eye_white"], 24, 14))
        objs.append(add_sphere(f"iris_{sx}", sk(spec, ex - 0.001 * sx, face_y - 0.0075, 1.632),
                               (0.0085 * S, 0.0045 * S, 0.0092 * S), mats["iris"], 20, 12))
        objs.append(add_sphere(f"pupil_{sx}", sk(spec, ex - 0.001 * sx, face_y - 0.0105, 1.632),
                               (0.0043 * S, 0.0024 * S, 0.0048 * S), mats["pupil"], 16, 10))
        objs.append(add_sphere(f"glint_{sx}", sk(spec, ex - 0.003 * sx, face_y - 0.0128, 1.636),
                               (0.0018 * S, 0.0012 * S, 0.0018 * S), mats["eye_white"], 10, 8))
        # upper lash line
        objs.append(add_tube_curve(f"lash_{sx}", [[
            sk(spec, ex - 0.018 * sx, face_y - 0.009, 1.642),
            sk(spec, ex, face_y - 0.012, 1.649),
            sk(spec, ex + 0.018 * sx, face_y - 0.008, 1.642),
        ]], 0.0028 * S, mats["lash"]))
        # brow
        objs.append(add_tube_curve(f"brow_{sx}", [[
            sk(spec, ex - 0.020 * sx, face_y - 0.004, 1.667),
            sk(spec, ex + 0.004 * sx, face_y - 0.007, 1.674),
            sk(spec, ex + 0.026 * sx, face_y - 0.002, 1.664),
        ]], 0.0038 * S, mats["brow"]))
    # lips (soft stylised, slight confident smile)
    objs.append(add_sphere("lip_upper_L", sk(spec, 0.010, face_y - 0.008, 1.567),
                           (0.016 * S, 0.008 * S, 0.0055 * S), mats["lip"]))
    objs.append(add_sphere("lip_upper_R", sk(spec, -0.010, face_y - 0.008, 1.567),
                           (0.016 * S, 0.008 * S, 0.0055 * S), mats["lip"]))
    objs.append(add_sphere("lip_lower", sk(spec, 0, face_y - 0.009, 1.558),
                           (0.021 * S, 0.009 * S, 0.008 * S), mats["lip"]))

    hair = mats["hair"]
    style = spec["hair_style"]

    def scaled(x, y, z, r):
        return sk(spec, x, y, z), (r * S, r * S, r * S)

    # scalp cap sits behind hairline
    cap = add_sphere("hair_cap", sk(spec, 0, 0.022, 1.648), (0.100 * S, 0.106 * S, 0.114 * S), hair, 32, 18)
    objs.append(cap)
    # back volume down to nape
    objs.append(add_sphere("hair_nape", sk(spec, 0, 0.052, 1.585), (0.088 * S, 0.072 * S, 0.105 * S), hair))

    if style == "ponytail":
        # sleek centre-parted crown, high ponytail
        objs.append(add_sphere("hair_crown", sk(spec, 0, 0.010, 1.700), (0.088 * S, 0.086 * S, 0.060 * S), hair))
        tie_pos = Vector(sk(spec, 0, 0.078, 1.715))
        objs.append(add_torus("hair_tie", tie_pos, 0.036 * S, 0.010 * S, mats["top_accent"]))
        # ponytail core + flowing strands
        tail_pts = []
        for i in range(16):
            u = i / 15.0
            z = 1.70 - u * 0.58
            y = 0.085 + 0.085 * math.sin(u * math.pi * 0.85) + 0.03 * u
            x = 0.012 * math.sin(u * 5.0)
            r = (0.048 - 0.030 * u) * S * (1.0 - 0.55 * u)
            objs.append(add_sphere(f"pony_{i}", sk(spec, x, y, z), (r * 1.15, r, r * 1.25), hair, 16, 10))
        for strand in range(22):
            ang = strand / 22.0 * math.pi * 2
            rad = 0.032 + 0.010 * math.sin(strand * 1.7)
            pts = []
            for i in range(9):
                u = i / 8.0
                z = 1.705 - u * 0.57
                y = 0.085 + 0.095 * math.sin(u * math.pi * 0.85) + 0.02 * u
                wav = 0.018 * math.sin(u * 6.0 + strand)
                pts.append(sk(spec, math.cos(ang) * rad * (1 - 0.3 * u) + wav,
                              y + math.sin(ang) * rad * 0.55, z))
            objs.append(add_tube_curve(f"pony_strand_{strand}", [pts], 0.0075 * S, hair if strand % 4 else mats["hair_hi"]))
        # side-swept fringe framing face
        for strand in range(10):
            side = 1 if strand % 2 == 0 else -1
            pts = []
            for i in range(5):
                u = i / 4.0
                pts.append(sk(spec, side * (0.020 + 0.072 * u), -0.085 + 0.010 * u - 0.012 * math.sin(u * 3),
                              1.708 - 0.075 * u))
            objs.append(add_tube_curve(f"fringe_{strand}", [pts], 0.008 * S, hair))
    elif style == "long_straight":
        # long straight hair with curtain bangs
        for i in range(25):
            x = (-0.085 + 0.17 * i / 24.0)
            depth = 0.045 + 0.032 * math.sin((i / 24.0) * math.pi)
            pts = []
            for k in range(8):
                u = k / 7.0
                z = 1.69 - u * 0.72
                pts.append(sk(spec, x * (1 + 0.10 * u), 0.040 + depth * u + 0.020 * math.sin(u * 3 + i), z))
            objs.append(add_tube_curve(f"long_hair_{i}", [pts], 0.010 * S, hair if i % 5 else mats["hair_hi"]))
        # back hair sheet volume
        for i in range(5):
            objs.append(add_sphere(f"long_sheet_{i}", sk(spec, 0, 0.058 + i * 0.008, 1.48 - i * 0.085),
                                   ((0.095 - i * 0.006) * S, 0.045 * S, 0.105 * S), hair, 20, 12))
        # curtain fringe
        for side in (1, -1):
            for strand in range(5):
                pts = []
                for i in range(5):
                    u = i / 4.0
                    pts.append(sk(spec, side * (0.012 + 0.085 * u), -0.092 + 0.030 * u, 1.700 - 0.085 * u - strand * 0.006))
                objs.append(add_tube_curve(f"curtain_{side}_{strand}", [pts], 0.0085 * S, hair))
    elif style == "bob":
        # rounded chin-length bob with straight fringe
        objs.append(add_sphere("bob_back", sk(spec, 0, 0.036, 1.585), (0.108 * S, 0.092 * S, 0.135 * S), hair, 28, 16))
        for side in (1, -1):
            objs.append(add_sphere(f"bob_side_{side}", sk(spec, side * 0.075, 0.008, 1.585),
                                   (0.048 * S, 0.078 * S, 0.135 * S), hair, 24, 14))
        # fringe straight across forehead
        for strand in range(15):
            x = -0.078 + 0.156 * strand / 14.0
            pts = []
            for i in range(4):
                u = i / 3.0
                pts.append(sk(spec, x, -0.094 + 0.020 * u, 1.715 - 0.062 * u - 0.006 * math.cos(x * 30)))
            objs.append(add_tube_curve(f"bob_fringe_{strand}", [pts], 0.008 * S, hair))
        # choppy ends
        for strand in range(14):
            ang = -1.25 + 2.5 * strand / 13.0
            x = 0.088 * math.sin(ang)
            y = 0.015 + 0.085 * math.cos(ang) * 0.6
            pts = []
            for i in range(4):
                u = i / 3.0
                pts.append(sk(spec, x * (1.02 + 0.05 * u), y, 1.52 - 0.10 * u))
            objs.append(add_tube_curve(f"bob_end_{strand}", [pts], 0.009 * S, hair if strand % 4 else mats["hair_hi"]))
    else:  # waves
        # long side-swept waves (distinct silhouette, blue-black)
        objs.append(add_sphere("wave_crown", sk(spec, 0.015, 0.020, 1.685), (0.100 * S, 0.095 * S, 0.085 * S), hair))
        # side part fringe
        for strand in range(7):
            pts = []
            for i in range(5):
                u = i / 4.0
                pts.append(sk(spec, 0.020 + 0.060 * u, -0.094 + 0.055 * u, 1.712 - 0.045 * u))
            objs.append(add_tube_curve(f"wave_fringe_{strand}", [pts], 0.009 * S, hair))
        # cascading waves down back and one shoulder
        for strand in range(26):
            side = -1 if strand % 3 == 0 else 1
            base_x = (-0.088 + 0.176 * strand / 25.0)
            pts = []
            for i in range(10):
                u = i / 9.0
                wave = 0.045 * math.sin(u * 7.0 + strand * 0.8)
                z = 1.69 - u * 0.76
                x = base_x * (1 + 0.25 * u) + wave * (0.75 if side < 0 else 1.0) + side * 0.02 * u
                y = 0.065 + 0.035 * u + 0.035 * math.cos(u * 6.0 + strand)
                pts.append(sk(spec, x, y, z))
            objs.append(add_tube_curve(f"wave_strand_{strand}", [pts], 0.0105 * S,
                                       hair if strand % 5 else mats["hair_hi"]))
        for i in range(6):
            objs.append(add_sphere(f"wave_vol_{i}", sk(spec, 0, 0.070 + i * 0.008, 1.52 - i * 0.105),
                                   ((0.100 - i * 0.005) * S, 0.052 * S, 0.115 * S), hair, 20, 12))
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


def build_character(spec, collection="01_CHARACTERS_HERO"):
    """Build one complete dancer: body, clothing, sneakers, face details, hair, rig."""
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
                       voxel=0.0115 * spec["height"] / 1.68, smooth=3, decimate=0.32)
    body.data.materials.clear()
    body.data.materials.append(mats["skin"])
    for p in body.data.polygons:
        p.use_smooth = True

    top_parts, bot_parts, shoes = _outfit_parts(spec, mats)
    top = voxel_union(top_parts, f"CHR_{spec['id']}_Top",
                      voxel=0.013 * spec["height"] / 1.68, smooth=2, decimate=0.28)
    # assign top materials
    def top_chooser(c):
        S = spec["height"] / 1.68
        z = c.z / S
        ax = abs(c.x) / S
        if spec["top"] == "crop_jacket" and z < 1.128:
            return 1
        if spec["top"] in ("hoodie", "track_jacket") and z < 1.06:
            return 1
        if ax > 0.295 and z < 0.92:
            return 1
        if ax > 0.155 and 1.11 < z < 1.35:
            return 2
        if z > 1.39 and abs(c.y) < 0.06 and abs(c.x) < 0.07:
            return 1
        return 0
    assign_materials(top, [mats["top_main"], mats["top_trim"], mats["top_accent"]], top_chooser)

    bot = voxel_union(bot_parts, f"CHR_{spec['id']}_Bottom",
                      voxel=0.0135 * spec["height"] / 1.68, smooth=2, decimate=0.28)

    def bot_chooser(c):
        S = spec["height"] / 1.68
        z = c.z / S
        ax = abs(c.x) / S
        if z > (1.035 if spec["bottom"] in ("leggings", "track") else 1.015):
            return 1
        if ax > 0.16 and 0.28 < z < 0.98:
            return 2
        if z < 0.135:
            return 1
        return 0
    assign_materials(bot, [mats["bottom_main"], mats["bottom_trim"], mats["bottom_accent"]], bot_chooser)

    # shoes: group by material into 3 joined objects to keep scene light? keep as primitives joined into char mesh directly
    shoes_joined = join_objects(shoes, f"CHR_{spec['id']}_Shoes")
    for p in shoes_joined.data.polygons:
        p.use_smooth = True

    # join body + top + bottom + shoes into one deformable mesh (multi-material)
    from common import select_only as _sel
    _sel([body, top, bot, shoes_joined])
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    char_mesh = bpy.context.object
    char_mesh.name = f"CHR_{spec['id']}_Body"
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')

    # armature
    arm = create_humanoid_armature(f"RIG_{spec['id']}", h=spec["height"] / 1.68,
                                   shoulder_w=spec["shoulder"], hip_w=spec["hip"])
    move_to_coll(arm, collection)
    ok = parent_mesh_auto(char_mesh, arm)
    if not ok:
        fallback_skin(char_mesh, arm)
    char_mesh.modifiers[0].use_deform_preserve_volume = True
    move_to_coll(char_mesh, collection)

    # head-rigid details (face + hair)
    face_parts = _build_hair_and_face(spec, mats)
    # convert curves to meshes so they can be joined/skinned
    select_only(face_parts)
    bpy.ops.object.convert(target='MESH')
    head_rigid = join_objects(list(bpy.context.selected_objects), f"CHR_{spec['id']}_HeadDetails")
    move_to_coll(head_rigid, collection)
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
    }
    # parent armature to root empty (root at origin for local build)
    arm.parent = root
    arm.matrix_parent_inverse = root.matrix_world.inverted()
    head_rigid.parent = arm
    head_rigid.matrix_parent_inverse = arm.matrix_world.inverted()
    return char
