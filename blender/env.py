"""Blender-built rehearsal studio and performance stage (bible v2)."""
import bpy
import math
import random
from mathutils import Vector, Matrix
from common import (
    add_sphere, add_cube, add_cylinder, add_cone, add_capsule, add_torus,
    add_tube_curve, join_objects, make_mat, flat_mat, link_obj, move_to_coll,
    get_coll, add_area_light, add_spot_light, add_point_light, select_only,
)
from characters import hex_rgb


def make_text_mesh(name, text, loc, rot, size, extrude, mat, coll="05_PROPS_SET_DRESSING", align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = text
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.space_character = 1.05
    obj = bpy.data.objects.new(name, cu)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, coll)
    if mat is not None:
        cu.materials.append(mat)
    select_only(obj)
    bpy.ops.object.convert(target='MESH')
    return bpy.context.object


def build_wood_floor(name, coll, x0=-4.6, x1=4.6, y0=-4.8, y1=3.1, seed=7):
    rnd = random.Random(seed)
    wood_mats = []
    tones = [
        ("#a86e3c", "#7c4a24", 0.42),
        ("#b77a45", "#865129", 0.45),
        ("#9b6233", "#6d3f1e", 0.40),
        ("#c1834c", "#8d572d", 0.46),
    ]
    for i, (a, b, r) in enumerate(tones):
        m = make_mat(f"WoodFloor_{i}", hex_rgb(a)[:3], rough=r, spec=0.45, coat=0.35,
                     color_b=hex_rgb(b)[:3], bump_scale=90.0, bump_strength=0.12)
        # wood grain via wave + noise on roughness and color
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        tex = nt.nodes.new("ShaderNodeTexWave")
        tex.wave_type = 'BANDS'
        tex.bands_direction = 'Y'
        tex.inputs["Scale"].default_value = 4.5
        tex.inputs["Distortion"].default_value = 7.0
        tex.inputs["Detail"].default_value = 3.0
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 0.28
        mix.inputs[1].default_value = (*hex_rgb(a)[:3], 1)
        mix.inputs[2].default_value = (*hex_rgb(b)[:3], 1)
        nt.links.new(tex.outputs["Fac"], mix.inputs[0])
        nt.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
        wood_mats.append(m)
    planks = []
    pw = 0.118
    n = int(round((x1 - x0) / pw))
    for ix in range(n):
        x = x0 + (ix + 0.5) * pw
        # stagger plank segments unevenly along y
        cuts = [y0]
        y = y0 + rnd.uniform(1.2, 2.8)
        while y < y1 - 0.9:
            cuts.append(y)
            y += rnd.uniform(1.8, 3.4)
        cuts.append(y1)
        for k in range(len(cuts) - 1):
            ya, yb = cuts[k], cuts[k + 1]
            L = yb - ya
            b = add_cube(f"plank_{ix}_{k}", (x, (ya + yb) / 2, -0.012), (pw - 0.006, L - 0.006, 0.024),
                         wood_mats[rnd.randrange(len(wood_mats))], bevel=0.003, seg=1)
            planks.append(b)
    floor = join_objects(planks, name)
    move_to_coll(floor, coll)
    # subfloor dark strip visible at edges
    sub = add_cube("ENV_SubFloor", ((x0 + x1) / 2, (y0 + y1) / 2, -0.06), (x1 - x0 + 0.2, y1 - y0 + 0.2, 0.07),
                   flat_mat("SubFloor", (0.035, 0.03, 0.026), rough=0.8), bevel=0, )
    move_to_coll(sub, coll)
    return floor, wood_mats


def camera_frame_planes(name, width, height):
    return width, height


def build_studio():
    """Premium rehearsal studio at world origin; dancers perform around (0,0,0)."""
    coll_env = "03_ENVIRONMENT_ARCHITECTURE"
    coll_props = "05_PROPS_SET_DRESSING"
    root = bpy.data.objects.new("ENV_Studio_Root", None)
    link_obj(root, coll_env)

    # ---- architecture: floor, walls, ceiling ----
    floor, wood_mats = build_wood_floor("ENV_Studio_Floor", coll_env)
    floor.parent = root

    wall_dark = make_mat("Studio_Wall_Dark", hex_rgb("#232a2d")[:3], rough=0.72, cloth=True, bump_strength=0.05)
    wall_trim = make_mat("Studio_Wall_Trim", hex_rgb("#14181b")[:3], rough=0.48, metal=0.15)
    ceil_mat = flat_mat("Studio_Ceiling", (0.022, 0.024, 0.028), rough=0.85)
    mirror_mat = make_mat("Studio_Mirror", (0.12, 0.16, 0.19), rough=0.16, metal=0.75, spec=0.6)
    mirror_frame = make_mat("Studio_MirrorFrame", hex_rgb("#171c20")[:3], rough=0.3, metal=0.7)
    window_light = flat_mat("Studio_Daylight", hex_rgb("#fff0d8")[:3], rough=0.3,
                            emission=hex_rgb("#ffe9ce")[:3], strength=3.2)
    window_frame = make_mat("Studio_WindowFrame", hex_rgb("#2b3236")[:3], rough=0.35, metal=0.5)

    # back wall (behind mirror at y=+2.52)
    back_y = 2.52
    back_wall = add_cube("ENV_Studio_BackWall", (0, back_y + 0.12, 1.8), (9.4, 0.20, 3.6), wall_dark)
    back_wall.parent = root
    # side walls
    for sx in (-1, 1):
        w = add_cube(f"ENV_Studio_SideWall_{sx}", (sx * 4.62, -0.85, 1.8), (0.20, 7.5, 3.6), wall_dark)
        w.parent = root
        # baseboard
        bb = add_cube(f"ENV_Studio_Baseboard_{sx}", (sx * 4.50, -0.85, 0.075), (0.045, 7.3, 0.15), wall_trim)
        bb.parent = root
    # front wall behind camera (keeps closed room; barely seen)
    fw = add_cube("ENV_Studio_FrontWall", (0, -4.85, 1.8), (9.4, 0.20, 3.6), wall_dark)
    fw.parent = root
    # ceiling
    ceiling = add_cube("ENV_Studio_Ceiling", (0, -0.85, 3.62), (9.4, 7.6, 0.12), ceil_mat)
    ceiling.parent = root
    # acoustic slat panels on side walls (visual depth + lived-in)
    slat_mat = make_mat("Studio_AcousticSlat", hex_rgb("#3a2a20")[:3], rough=0.62, cloth=True, bump_strength=0.08)
    slats = []
    for sx in (-1, 1):
        for i in range(22):
            y = -4.2 + i * 0.26
            if sx == 1 and 0.6 < y < 1.3:
                continue
            b = add_cube(f"slat_{sx}_{i}", (sx * 4.50, y, 1.5), (0.045, 0.09, 2.5), slat_mat)
            slats.append(b)
    sl = join_objects(slats, "ENV_Studio_AcousticSlats")
    sl.parent = root

    # mirror wall: 4 framed tall panels with seams
    mirror_group = []
    panel_w = 1.16
    for i in range(4):
        cx = -1.80 + i * 1.20
        # frame
        fr = add_cube(f"mirror_frame_{i}", (cx, back_y - 0.02, 1.46), (panel_w, 0.07, 2.70), mirror_frame, bevel=0.012)
        mirror_group.append(fr)
        gl = add_cube(f"mirror_glass_{i}", (cx, back_y - 0.062, 1.46), (panel_w - 0.07, 0.012, 2.62), mirror_mat)
        mirror_group.append(gl)
    # thin divider seams (emissive-ish strip) above mirror
    mirror_group.append(add_cube("mirror_header", (0, back_y - 0.03, 2.86), (4.95, 0.12, 0.12), wall_trim))
    mirror_group.append(add_cube("mirror_floor_rail", (0, back_y - 0.04, 0.07), (4.95, 0.12, 0.14), wall_trim))
    mirror_obj = join_objects(mirror_group, "ENV_MirrorWall_Main")
    mirror_obj.parent = root

    # window on left wall with daylight glow and mullions
    window_parts = []
    window_parts.append(add_cube("studio_window_glow", (-4.50, 0.30, 2.02), (0.04, 2.20, 1.35), window_light))
    for i in range(5):
        yy = -0.62 + i * 0.46
        window_parts.append(add_cube(f"window_v_{i}", (-4.47, yy, 2.02), (0.055, 0.045, 1.40), window_frame))
    for k in range(4):
        zz = 1.42 + k * 0.40
        window_parts.append(add_cube(f"window_h_{k}", (-4.47, 0.30, zz), (0.055, 2.24, 0.04), window_frame))
    win = join_objects(window_parts, "ENV_Studio_Window")
    win.parent = root

    # ---- studio props ----
    # wall clock on right wall
    clock_face = flat_mat("Clock_Face", (0.82, 0.80, 0.76), rough=0.35)
    clock_rim = make_mat("Clock_Rim", hex_rgb("#15191c")[:3], rough=0.3, metal=0.7)
    clock_hand = flat_mat("Clock_Hand", (0.02, 0.02, 0.025), rough=0.4)
    cl = []
    cl.append(add_cylinder("clock_body", (4.47, 1.45, 2.42), 0.24, 0.05, clock_rim, rot=(0, math.radians(90), 0), vertices=40))
    cl.append(add_cylinder("clock_face", (4.435, 1.45, 2.42), 0.21, 0.012, clock_face, rot=(0, math.radians(90), 0), vertices=40))
    cl.append(add_cube("clock_h1", (4.425, 1.45, 2.50), (0.012, 0.018, 0.13), clock_hand))
    cl.append(add_cube("clock_h2", (4.422, 1.39, 2.42), (0.012, 0.11, 0.016), clock_hand))
    cl.append(add_cube("clock_pin", (4.417, 1.45, 2.42), (0.014, 0.03, 0.03), clock_rim))
    clock = join_objects(cl, "PROP_WallClock")
    clock.parent = root
    move_to_coll(clock, coll_props)

    # speaker on floor right back
    spk_parts = []
    cab_mat = make_mat("Speaker_Cabinet", hex_rgb("#14171b")[:3], rough=0.55, cloth=True)
    grille_mat = make_mat("Speaker_Grille", hex_rgb("#2b2f34")[:3], rough=0.38, metal=0.55)
    driver_mat = make_mat("Speaker_Driver", hex_rgb("#0b0c0f")[:3], rough=0.3, metal=0.25)
    led_mat = flat_mat("Speaker_LED", (0.1, 0.9, 0.7), emission=(0.1, 0.9, 0.7), strength=3.0)
    spk_parts.append(add_cube("spk_cab", (2.55, 1.85, 0.38), (0.46, 0.34, 0.72), cab_mat, bevel=0.035))
    spk_parts.append(add_cube("spk_grille", (2.55, 1.67, 0.40), (0.36, 0.025, 0.56), grille_mat, bevel=0.01))
    for zz in (0.54, 0.28):
        spk_parts.append(add_cylinder(f"spk_driver_{zz}", (2.55, 1.655, zz), 0.115, 0.03, driver_mat,
                                      rot=(math.radians(90), 0, 0), vertices=32))
        spk_parts.append(add_torus(f"spk_ring_{zz}", (2.55, 1.64, zz), 0.118, 0.012, grille_mat,
                                   rot=(math.radians(90), 0, 0)))
    spk_parts.append(add_cube("spk_top", (2.55, 1.85, 0.755), (0.30, 0.22, 0.035), grille_mat, bevel=0.01))
    spk_parts.append(add_cube("spk_led", (2.38, 1.655, 0.66), (0.035, 0.01, 0.012), led_mat))
    for sx in (-1, 1):
        for sy in (-1, 1):
            spk_parts.append(add_cylinder(f"spk_foot_{sx}_{sy}", (2.55 + sx * 0.18, 1.85 + sy * 0.12, 0.02),
                                          0.025, 0.04, driver_mat, vertices=12))
    spk = join_objects(spk_parts, "PROP_Speaker_A")
    spk.parent = root
    move_to_coll(spk, coll_props)

    # bench (right wall near mirror)
    bench_parts = []
    bench_wood = wood_mats[1]
    bench_metal = make_mat("Bench_Metal", hex_rgb("#1a1d21")[:3], rough=0.34, metal=0.8)
    bench_parts.append(add_cube("bench_seat", (3.55, 0.30, 0.46), (0.62, 1.65, 0.07), bench_wood, bevel=0.02))
    for yy in (-0.38, 0.98):
        bench_parts.append(add_cube(f"bench_leg_a_{yy}", (3.42, yy, 0.23), (0.05, 0.06, 0.46), bench_metal))
        bench_parts.append(add_cube(f"bench_leg_b_{yy}", (3.68, yy, 0.23), (0.05, 0.06, 0.46), bench_metal))
        bench_parts.append(add_cube(f"bench_brace_{yy}", (3.55, yy, 0.38), (0.58, 0.04, 0.035), bench_metal))
    bench = join_objects(bench_parts, "PROP_Bench")
    bench.parent = root
    move_to_coll(bench, coll_props)

    # dance bag on bench and one on floor
    def make_bag(name, loc, rot, main_hex, accent_hex, scale=1.0):
        main = make_mat(f"{name}_Fabric", hex_rgb(main_hex)[:3], rough=0.68, cloth=True, sheen=0.2)
        accent = make_mat(f"{name}_Trim", hex_rgb(accent_hex)[:3], rough=0.42, metal=0.1)
        strap = make_mat(f"{name}_Strap", hex_rgb("#17191c")[:3], rough=0.62, cloth=True)
        parts = []
        S = scale
        parts.append(add_sphere(f"{name}_body", (0, 0, 0.20 * S), (0.21 * S, 0.40 * S, 0.19 * S), main, 28, 16))
        parts.extend(add_capsule(f"{name}_upper", (-0.09 * S, 0, 0.25 * S), (0.09 * S, 0, 0.25 * S), 0.16 * S, 0.16 * S, main, vertices=20))
        parts.append(add_cube(f"{name}_office", (0, 0, 0.37 * S), (0.20 * S, 0.34 * S, 0.05 * S), accent, bevel=0.015 * S))
        parts.append(add_tube_curve(f"{name}_zip", [[(-0.20 * S, 0, 0.29 * S), (0, -0.02 * S, 0.34 * S), (0.20 * S, 0, 0.29 * S)]], 0.012 * S, accent))
        for sx in (-1, 1):
            parts.append(add_tube_curve(f"{name}_strap_{sx}", [[
                (sx * 0.17 * S, -0.20 * S, 0.33 * S), (sx * 0.15 * S, 0, 0.46 * S), (sx * 0.17 * S, 0.20 * S, 0.33 * S)
            ]], 0.018 * S, strap))
        select_only(parts)
        bpy.ops.object.convert(target='MESH')
        obj = join_objects(list(bpy.context.selected_objects), name)
        obj.location = loc
        obj.rotation_euler = rot
        obj.parent = root
        move_to_coll(obj, coll_props)
        return obj

    make_bag("PROP_DanceBag_A", (3.55, 0.00, 0.50), (0, 0.08, 0.15), "#7d1a2c", "#d5b36a", 0.95)
    make_bag("PROP_DanceBag_B", (2.95, 1.60, 0.0), (0, 0, 1.2), "#1f5c66", "#d9d2c2", 1.0)

    # water bottles
    def make_bottle(name, loc, cap_hex, body_hex="#d9e8ea"):
        cap = make_mat(f"{name}_Cap", hex_rgb(cap_hex)[:3], rough=0.35)
        body = make_mat(f"{name}_Body", hex_rgb(body_hex)[:3], rough=0.25, transmission=0.25, alpha=0.88)
        labelm = make_mat(f"{name}_Label", hex_rgb(cap_hex)[:3], rough=0.55, cloth=True)
        parts = []
        parts.append(add_cylinder(f"{name}_b", (0, 0, 0.10), 0.036, 0.20, body, vertices=28))
        parts.append(add_cylinder(f"{name}_l", (0, 0, 0.10), 0.0375, 0.075, labelm, vertices=28))
        parts.append(add_cylinder(f"{name}_n", (0, 0, 0.205), 0.022, 0.025, body, vertices=20))
        parts.append(add_cylinder(f"{name}_c", (0, 0, 0.226), 0.024, 0.032, cap, vertices=20))
        o = join_objects(parts, name)
        o.location = loc
        o.parent = root
        move_to_coll(o, coll_props)
        return o

    make_bottle("PROP_WaterBottle_A", (3.15, 1.15, 0.0), "#e06a85")
    make_bottle("PROP_WaterBottle_B", (-2.05, 0.95, 0.0), "#69ccd7")
    make_bottle("PROP_WaterBottle_C", (3.52, 0.72, 0.50), "#e6c36b")
    make_bottle("PROP_WaterBottle_D", (-3.20, 1.85, 0.0), "#b7a5e8")

    # towels
    towel_mat = make_mat("Towel_Cloth", hex_rgb("#e7e0d4")[:3], rough=0.86, cloth=True, sheen=0.35)
    towel_accent = make_mat("Towel_Trim", hex_rgb("#9d3a4e")[:3], rough=0.8, cloth=True)
    tw1 = add_cube("PROP_Towel_Folded", (3.52, 0.87, 0.535), (0.34, 0.40, 0.075), towel_mat, bevel=0.035)
    tw1.parent = root
    move_to_coll(tw1, coll_props)
    tw2 = add_cube("PROP_Towel_Trim", (3.52, 0.87, 0.575), (0.342, 0.06, 0.02), towel_accent, bevel=0.008)
    tw2.parent = root
    move_to_coll(tw2, coll_props)
    tw3 = add_cube("PROP_Towel_Floor", (-2.75, 0.10, 0.045), (0.42, 0.55, 0.09), towel_mat, bevel=0.045)
    tw3.parent = root
    move_to_coll(tw3, coll_props)

    # floor tape marks (formation positions: subtle, physical matte tape)
    tape_mat = flat_mat("FloorTape", hex_rgb("#d6a33c")[:3], rough=0.62)
    tape_teal = flat_mat("FloorTape_Teal", hex_rgb("#4fb7bc")[:3], rough=0.62)
    marks = []
    marks.append(add_cube("PROP_FloorTape_Center", (0, -0.35, 0.002), (0.05, 0.85, 0.003), tape_mat))
    for x in (-1.62, -0.54, 0.54, 1.62):
        marks.append(add_cube(f"PROP_FloorTape_X_{x}", (x, -0.10, 0.002), (0.26, 0.038, 0.003), tape_teal))
        marks.append(add_cube(f"PROP_FloorTape_Y_{x}", (x, -0.10, 0.002), (0.038, 0.26, 0.003), tape_teal))
    # small L-shaped marker on right-front
    marks.append(add_cube("PROP_FloorTape_L1", (2.15, -1.25, 0.002), (0.36, 0.035, 0.003), tape_mat))
    marks.append(add_cube("PROP_FloorTape_L2", (2.33, -1.07, 0.002), (0.035, 0.36, 0.003), tape_mat))
    tape = join_objects(marks, "PROP_FloorTape")
    tape.parent = root
    move_to_coll(tape, coll_props)

    # door on back wall right side (simple but real)
    door_parts = []
    door_mat = make_mat("Door_Panel", hex_rgb("#31383d")[:3], rough=0.5, metal=0.1)
    door_parts.append(add_cube("door_panel", (3.75, back_y - 0.02, 1.06), (0.92, 0.06, 2.12), door_mat, bevel=0.015))
    door_parts.append(add_cube("door_jamb_l", (3.25, back_y - 0.05, 1.07), (0.06, 0.10, 2.16), wall_trim))
    door_parts.append(add_cube("door_jamb_r", (4.25, back_y - 0.05, 1.07), (0.06, 0.10, 2.16), wall_trim))
    door_parts.append(add_cube("door_jamb_t", (3.75, back_y - 0.05, 2.15), (1.04, 0.10, 0.06), wall_trim))
    door_parts.append(add_cube("door_handle", (3.40, back_y - 0.08, 1.02), (0.12, 0.04, 0.035), bench_metal, bevel=0.01))
    door = join_objects(door_parts, "ENV_Studio_Door")
    door.parent = root

    # power outlets on side wall
    out_mat = flat_mat("Outlet_Plate", (0.72, 0.70, 0.66), rough=0.45)
    outlets = []
    for sx, yy in ((1, 0.15), (1, -1.8), (-1, 1.2)):
        outlets.append(add_cube(f"outlet_{sx}_{yy}", (sx * 4.485, yy, 0.42), (0.02, 0.12, 0.09), out_mat))
        outlets.append(add_cube(f"outlet_slot_{sx}_{yy}", (sx * 4.470, yy, 0.42), (0.012, 0.05, 0.03), wall_trim))
    outlet = join_objects(outlets, "PROP_Outlets")
    outlet.parent = root

    # LorrieEX wall brand sign (physical 3D lettering above mirror header)
    brand_mat = make_mat("Brand_Metal", hex_rgb("#d8d2c8")[:3], rough=0.28, metal=0.65,
                         emission=hex_rgb("#fff1e0")[:3], emission_strength=0.18)
    sign = make_text_mesh("PROP_LorrieEX_Sign", "LORRIE EX", (0, back_y - 0.11, 3.18),
                          (math.radians(90), 0, 0), 0.34, 0.022, brand_mat, coll_props)
    sign.parent = root

    # ceiling track lights with visible fixtures + practical softboxes
    track_mat = make_mat("Studio_Track", hex_rgb("#111315")[:3], rough=0.4, metal=0.75)
    lens_mat = flat_mat("Studio_Lens_Warm", hex_rgb("#fff2dc")[:3], emission=hex_rgb("#ffe9c8")[:3], strength=8.0)
    lparts = []
    for yy in (-1.45, 0.35, 1.85):
        lparts.append(add_cube(f"track_{yy}", (0, yy, 3.52), (7.2, 0.06, 0.06), track_mat))
        for xx in (-2.7, -1.35, 0.0, 1.35, 2.7):
            lparts.append(add_cylinder(f"fixture_body_{xx}_{yy}", (xx, yy, 3.40), 0.085, 0.22, track_mat, vertices=20))
            lparts.append(add_sphere(f"fixture_lens_{xx}_{yy}", (xx, yy - 0.02, 3.27), (0.072, 0.072, 0.03), lens_mat, 20, 10))
    track = join_objects(lparts, "ENV_Studio_TrackLights")
    track.parent = root

    # studio lighting (motivated, warm key + cool fill + warm rim)
    key = add_area_light("LIGHT_Studio_Key", (-2.4, -2.6, 3.15), (0, 0, 1.15), 330, color=(1.0, 0.86, 0.72), size=2.6)
    fill = add_area_light("LIGHT_Studio_Fill", (3.4, -2.0, 2.2), (0, 0, 1.1), 95, color=(0.72, 0.86, 1.0), size=3.2)
    rim = add_area_light("LIGHT_Studio_Rim", (0.6, 2.2, 2.9), (0, 0, 1.35), 190, color=(1.0, 0.78, 0.58), size=2.0)
    bounce = add_area_light("LIGHT_Studio_WindowFill", (-4.1, 0.3, 2.0), (0, 0, 1.1), 150, color=(1.0, 0.92, 0.82), size=1.6)
    for l in (key, fill, rim, bounce):
        l.parent = root

    # world / ceiling dull practical fill
    return {
        "root": root, "coll": coll_env, "mirror_y": back_y,
        "lights": [key, fill, rim, bounce], "floor": floor,
    }


def build_stage(offset=(22.0, 0.0, 0.0)):
    """Compact contemporary performance stage at an offset so it sits in the same file."""
    cx, cy, cz = offset
    root = bpy.data.objects.new("ENV_Stage_Root", None)
    root.location = offset
    link_obj(root, "03_ENVIRONMENT_ARCHITECTURE")
    coll_props = "05_PROPS_SET_DRESSING"

    dark_metal = make_mat("Stage_DarkMetal", hex_rgb("#101216")[:3], rough=0.38, metal=0.75)
    truss_metal = make_mat("Stage_Truss", hex_rgb("#6a7178")[:3], rough=0.32, metal=0.9)
    stage_floor_mat = make_mat("Stage_Floor", hex_rgb("#13161e")[:3], rough=0.30, metal=0.18, coat=0.22, spec=0.55)
    stage_edge = make_mat("Stage_Edge", hex_rgb("#202630")[:3], rough=0.45, metal=0.35)

    # stage platform (top z=0.0 in stage local? keep top at 0.30 above studio floor? Both sets at different x; final shots only see stage, so stage floor can be z=0)
    stage = add_cube("ENV_Stage_Platform", (0, -0.1, -0.14), (9.2, 6.6, 0.28), stage_floor_mat, bevel=0.03)
    stage.parent = root
    edge = add_cube("ENV_Stage_Edge", (0, -3.46, -0.03), (9.3, 0.14, 0.10), stage_edge, bevel=0.02)
    edge.parent = root
    # reflective stage floor inset panel
    floor_inset = add_cube("ENV_Stage_FloorInset", (0, 0.3, 0.002), (7.8, 4.6, 0.012), stage_floor_mat, bevel=0.01)
    floor_inset.parent = root

    # LED wall: 5 x 3 modular panels at back y=+2.7
    led_colors = [hex_rgb("#a3135a")[:3], hex_rgb("#0b5d85")[:3], hex_rgb("#3d2494")[:3],
                  hex_rgb("#9c4c10")[:3], hex_rgb("#0c7565")[:3]]
    led_mats = []
    for i, c in enumerate(led_colors):
        m = flat_mat(f"Stage_LED_{i}", c, rough=0.25, emission=c, strength=0.95)
        led_mats.append(m)
    panels = []
    for row in range(3):
        for col in range(5):
            x = -2.44 + col * 1.22
            z = 0.72 + row * 1.02
            mat = led_mats[(row * 2 + col) % len(led_mats)]
            b = add_cube(f"led_panel_{row}_{col}", (x, 2.72, z), (1.14, 0.08, 0.94), mat, bevel=0.02)
            panels.append(b)
            # dark separator frame around panel
            panels.append(add_cube(f"led_frame_{row}_{col}", (x, 2.74, z), (1.20, 0.05, 1.00), dark_metal))
    led = join_objects(panels, "ENV_Stage_LEDWall")
    led.parent = root

    # large emissive stage brand sign in front of LED wall
    brand_mat = flat_mat("Stage_BrandGlow", (1.0, 0.92, 0.95), emission=hex_rgb("#ffe5f0")[:3], strength=5.0)
    sign1 = make_text_mesh("ENV_Stage_Sign_Lorrie", "LORRIE", (-0.78, 2.66, 1.78),
                           (math.radians(90), 0, 0), 0.62, 0.035, brand_mat, coll_props)
    sign1.parent = root
    sign1.location = (-0.85, 2.66, 1.78)
    sign2 = make_text_mesh("ENV_Stage_Sign_EX", "EX", (0.95, 2.66, 1.78),
                           (math.radians(90), 0, 0), 0.62, 0.035, brand_mat, coll_props)
    sign2.parent = root
    sign2.location = (1.08, 2.66, 1.78)
    sign_parent = bpy.data.objects.new("ENV_Stage_Sign", None)
    sign_parent.parent = root
    sign_parent.location = (0, 0, 0)
    sign1.parent = sign_parent
    sign2.parent = sign_parent

    # overhead lighting truss and moving-head fixtures
    truss_parts = []
    for yy in (-1.6, 1.4):
        # top/bottom chords + zigzag diagonals approximated by bars
        for dz in (-0.10, 0.10):
            truss_parts.append(add_cylinder(f"truss_chord_{yy}_{dz}", (0, yy, 3.55 + dz), 0.035, 8.4, truss_metal,
                                            rot=(0, math.radians(90), 0), vertices=10))
        for i in range(21):
            xx = -4.0 + i * 0.4
            truss_parts.append(add_cylinder(f"truss_diag_{yy}_{i}", (xx, yy, 3.55), 0.02, 0.26, truss_metal,
                                            rot=(0, math.radians(30 if i % 2 else -30), 0), vertices=8))
    for xx in (-4.0, 0.0, 4.0):
        for yy in (-1.6, 1.4):
            truss_parts.append(add_cylinder(f"truss_v_{xx}_{yy}", (xx, yy, 3.55), 0.03, 0.24, truss_metal, vertices=8))
    truss = join_objects(truss_parts, "ENV_Stage_Truss")
    truss.parent = root

    fixture_parts = []
    lens_warm = flat_mat("Stage_Lens_Warm", hex_rgb("#fff0d6")[:3], emission=hex_rgb("#ffe5bd")[:3], strength=12.0)
    lens_pink = flat_mat("Stage_Lens_Pink", hex_rgb("#ff7fc4")[:3], emission=hex_rgb("#ff4fa8")[:3], strength=12.0)
    lens_cyan = flat_mat("Stage_Lens_Cyan", hex_rgb("#8de6ff")[:3], emission=hex_rgb("#55cfff")[:3], strength=12.0)
    heads = []
    for i, xx in enumerate((-2.7, -0.9, 0.9, 2.7)):
        zz = 3.22
        lens = [lens_cyan, lens_warm, lens_warm, lens_pink][i]
        fixture_parts.append(add_cylinder(f"mh_base_{i}", (xx, -1.6, zz + 0.22), 0.09, 0.16, dark_metal, vertices=20))
        fixture_parts.append(add_sphere(f"mh_head_{i}", (xx, -1.62, zz), (0.14, 0.15, 0.17), dark_metal, 20, 12))
        fixture_parts.append(add_cylinder(f"mh_lens_{i}", (xx, -1.76, zz - 0.05), 0.085, 0.04, lens,
                                          rot=(math.radians(65), 0, 0), vertices=24))
        heads.append((xx, zz))
    fixtures = join_objects(fixture_parts, "ENV_Stage_Fixtures")
    fixtures.parent = root

    # audience silhouettes in front of the stage (out-of-focus dark shapes)
    aud_parts = []
    aud_mat = flat_mat("Stage_Audience", (0.02, 0.022, 0.03), rough=0.7)
    rnd = random.Random(42)
    for row in range(3):
        yy = -3.9 - row * 0.55
        n = 8 + row * 2
        for i in range(n):
            xx = -4.1 + (8.2 / (n - 1)) * i + rnd.uniform(-0.15, 0.15)
            h = 0.62 + rnd.uniform(-0.04, 0.05)
            aud_parts.append(add_sphere(f"aud_head_{row}_{i}", (xx, yy, h), (0.115, 0.11, 0.135), aud_mat, 16, 10))
            aud_parts.append(add_sphere(f"aud_body_{row}_{i}", (xx, yy, h - 0.33), (0.24, 0.16, 0.31), aud_mat, 16, 10))
    audience = join_objects(aud_parts, "ENV_Stage_Audience")
    audience.parent = root

    # stage lights (motivated, colorful, preserve skin)
    key = add_area_light("LIGHT_Stage_Key", (-2.8, -3.4, 4.0), (0, 0, 1.15), 900, color=(1.0, 0.9, 0.78), size=2.4)
    fill = add_area_light("LIGHT_Stage_Fill", (3.6, -2.2, 2.8), (0, 0, 1.1), 230, color=(0.68, 0.82, 1.0), size=3.0)
    rim_p = add_area_light("LIGHT_Stage_RimPink", (-3.2, 2.0, 3.2), (0, 0, 1.35), 520, color=(1.0, 0.35, 0.65), size=1.8)
    rim_c = add_area_light("LIGHT_Stage_RimCyan", (3.2, 2.0, 3.2), (0, 0, 1.35), 520, color=(0.35, 0.8, 1.0), size=1.8)
    back = add_area_light("LIGHT_Stage_BackWash", (0, 2.0, 3.6), (0, 0, 0.9), 260, color=(0.7, 0.75, 1.0), size=2.0)
    for l in (key, fill, rim_p, rim_c, back):
        l.parent = root
    # motivated beams from the truss for floor colour pools
    spot_p = add_spot_light("LIGHT_Stage_SpotPink", (-2.6, -1.6, 3.2), (-0.4, 0.2, 0.0), 700, color=(1.0, 0.38, 0.62), angle=34, blend=0.55)
    spot_c = add_spot_light("LIGHT_Stage_SpotCyan", (2.6, -1.6, 3.2), (0.4, 0.2, 0.0), 700, color=(0.35, 0.78, 1.0), angle=34, blend=0.55)
    spot_p.parent = root
    spot_c.parent = root
    # fix rotations because parenting translated them with the stage root
    stage_lights = [key, fill, rim_p, rim_c, back, spot_p, spot_c]
    # redirect parent transform does not update rotation target; lights already oriented at local positions before offset:
    # fix rotation explicitly after offset (target in local coords already included in rotation)
    return {
        "root": root, "offset": offset,
        "lights": [key, fill, rim_p, rim_c, back],
        "truss": truss, "led": led, "sign": sign_parent,
    }
