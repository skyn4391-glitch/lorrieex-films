"""Blender-built bright rehearsal studio and performance stage (Zack D. Films look overhaul)."""
import bpy
import math
import random
from mathutils import Vector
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


def build_wood_floor(name, coll, x0=-5.2, x1=5.2, y0=-5.4, y1=3.8, seed=7):
    rnd = random.Random(seed)
    wood_mats = []
    tones = [
        ("#d9a468", "#b0783f", 0.36),
        ("#e0ad74", "#b98248", 0.38),
        ("#c8965c", "#a06a36", 0.34),
        ("#e6b47e", "#c08a52", 0.40),
    ]
    for i, (a, b, r) in enumerate(tones):
        m = make_mat(f"WoodFloor_{i}", hex_rgb(a)[:3], rough=r, spec=0.4, coat=0.25,
                     color_b=hex_rgb(b)[:3], bump_scale=90.0, bump_strength=0.08)
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        tex = nt.nodes.new("ShaderNodeTexWave")
        tex.wave_type = 'BANDS'
        tex.bands_direction = 'Y'
        tex.inputs["Scale"].default_value = 4.0
        tex.inputs["Distortion"].default_value = 6.0
        tex.inputs["Detail"].default_value = 3.0
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 0.25
        mix.inputs[1].default_value = (*hex_rgb(a)[:3], 1)
        mix.inputs[2].default_value = (*hex_rgb(b)[:3], 1)
        nt.links.new(tex.outputs["Fac"], mix.inputs[0])
        nt.links.new(mix.outputs[0], bsdf.inputs["Base Color"])
        wood_mats.append(m)
    planks = []
    pw = 0.128
    n = int(round((x1 - x0) / pw))
    for ix in range(n):
        x = x0 + (ix + 0.5) * pw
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
    sub = add_cube("ENV_SubFloor", ((x0 + x1) / 2, (y0 + y1) / 2, -0.06), (x1 - x0 + 0.2, y1 - y0 + 0.2, 0.07),
                   flat_mat("SubFloor", (0.06, 0.05, 0.04), rough=0.8), bevel=0)
    move_to_coll(sub, coll)
    return floor, wood_mats


def _plant(name, loc, coll_props, parent, height=1.55, seed=1, pot_hex="#f0ebe2"):
    rnd = random.Random(seed)
    pot_mat = make_mat(f"{name}_Pot", hex_rgb(pot_hex)[:3], rough=0.35, spec=0.4)
    soil = flat_mat(f"{name}_Soil", (0.09, 0.065, 0.04), rough=0.9)
    leaf_a = make_mat(f"{name}_LeafA", hex_rgb("#2f6b3d")[:3], rough=0.56, spec=0.35, cloth=True, bump_strength=0.03)
    leaf_b = make_mat(f"{name}_LeafB", hex_rgb("#3f7d48")[:3], rough=0.5, spec=0.4, cloth=True, bump_strength=0.03)
    stem = flat_mat(f"{name}_Stem", (0.16, 0.12, 0.07), rough=0.7)
    parts = []
    ph = height * 0.34
    pparts = [add_cone(f"{name}_pot", (0, 0, ph / 2), 0.15, 0.21, ph, pot_mat, vertices=28),
              add_cylinder(f"{name}_soil", (0, 0, ph - 0.02), 0.185, 0.03, soil, vertices=24)]
    pot = join_objects(pparts, f"{name}_Pot")
    pot.location = loc
    pot.parent = parent
    move_to_coll(pot, coll_props)
    s_top = Vector(loc) + Vector((0, 0, ph))
    # stems
    n_leaves = 12
    for i in range(n_leaves):
        ang = i / n_leaves * math.pi * 2 + rnd.uniform(-0.3, 0.3)
        lean = 0.18 + 0.22 * rnd.random()
        hh = height * (0.55 + 0.42 * rnd.random())
        top = Vector((loc[0] + math.cos(ang) * lean * hh * 0.45,
                      loc[1] + math.sin(ang) * lean * hh * 0.45,
                      loc[2] + ph + hh))
        mid = (s_top + top) / 2 + Vector((math.cos(ang) * 0.08, math.sin(ang) * 0.08, 0.05))
        parts += add_capsule(f"{name}_stem_{i}", s_top, mid, 0.014, 0.008, stem, vertices=8)
        # broad stylised leaf (flattened ellipsoid)
        leaf_c = mid + Vector((math.cos(ang) * 0.16, math.sin(ang) * 0.16, 0.06))
        leaf = add_sphere(f"{name}_leaf_{i}", leaf_c, (0.16, 0.09, 0.022), leaf_a if i % 2 else leaf_b, 18, 10)
        leaf.rotation_euler = (0.55 * math.sin(ang), 0.55 * math.cos(ang), ang)
        parts.append(leaf)
    obj = join_objects(parts, name)
    obj.parent = parent
    move_to_coll(obj, coll_props)
    return obj


def _poster(name, loc, rot, w, h, base_hex, accent_hex, parent, coll_props):
    frame = make_mat(f"{name}_Frame", hex_rgb("#2a2320")[:3], rough=0.5, metal=0.2)
    base = make_mat(f"{name}_Base", hex_rgb(base_hex)[:3], rough=0.7, cloth=True)
    accent = make_mat(f"{name}_Accent", hex_rgb(accent_hex)[:3], rough=0.65, cloth=True)
    paper = flat_mat(f"{name}_Paper", hex_rgb("#f6f1e6")[:3], rough=0.75)
    parts = [add_cube(f"{name}_f", (0, 0, 0), (w + 0.05, 0.035, h + 0.05), frame, bevel=0.008),
             add_cube(f"{name}_p", (0, -0.02, 0), (w, 0.012, h), base),
             add_sphere(f"{name}_art1", (0.06 * w, -0.032, 0.12 * h), (w * 0.24, 0.012, h * 0.22), accent, 20, 12),
             add_cube(f"{name}_art2", (-0.10 * w, -0.032, -0.10 * h), (w * 0.32, 0.012, h * 0.06), paper)]
    obj = join_objects(parts, name)
    obj.location = loc
    obj.rotation_euler = rot
    obj.parent = parent
    move_to_coll(obj, coll_props)
    return obj


def build_studio():
    """Bright airy daylight rehearsal studio with windows, mirrors, barre and plants."""
    coll_env = "03_ENVIRONMENT_ARCHITECTURE"
    coll_props = "05_PROPS_SET_DRESSING"
    root = bpy.data.objects.new("ENV_Studio_Root", None)
    link_obj(root, coll_env)

    floor, wood_mats = build_wood_floor("ENV_Studio_Floor", coll_env)
    floor.parent = root

    def hex_m(name, h, **kw):
        return make_mat(name, hex_rgb(h)[:3], **kw)

    wall_cream = hex_m("Studio_Wall_Cream", "#f2ece1", rough=0.82, cloth=True, bump_strength=0.02)
    wall_warm = hex_m("Studio_Wall_Warm", "#e6dccb", rough=0.85, cloth=True, bump_strength=0.02)
    trim_white = make_mat("Studio_Trim_White", (0.86, 0.83, 0.78), rough=0.55, spec=0.3)
    frame_bronze = hex_m("Studio_WindowFrame", "#3a332e", rough=0.42, metal=0.45)
    ceil_mat = flat_mat("Studio_Ceiling", (0.82, 0.80, 0.76), rough=0.9)
    mirror_mat = make_mat("Studio_Mirror", (0.72, 0.76, 0.80), rough=0.06, metal=0.92, spec=0.8)
    mirror_frame = hex_m("Studio_MirrorFrame", "#2f2a26", rough=0.4, metal=0.4)

    back_y = 3.15
    height = 4.05
    # back wall with large daylight windows
    back_wall = add_cube("ENV_Studio_BackWall", (0, back_y + 0.14, height / 2), (10.8, 0.22, height), wall_cream)
    back_wall.parent = root
    for sx in (-1, 1):
        w = add_cube(f"ENV_Studio_SideWall_{sx}", (sx * 5.25, -0.90, height / 2), (0.22, 8.9, height), wall_warm)
        w.parent = root
        bb = add_cube(f"ENV_Studio_Baseboard_{sx}", (sx * 5.13, -0.90, 0.10), (0.05, 8.8, 0.20), trim_white, bevel=0.01)
        bb.parent = root
    front_wall = add_cube("ENV_Studio_FrontWall", (0, -5.35, height / 2), (10.8, 0.22, height), wall_cream)
    front_wall.parent = root
    ceiling = add_cube("ENV_Studio_Ceiling", (0, -1.1, height + 0.03), (10.8, 8.9, 0.10), ceil_mat)
    ceiling.parent = root
    # ceiling beams
    beams = []
    for yy in (-3.6, -1.6, 0.4, 2.4):
        beams.append(add_cube(f"beam_{yy}", (0, yy, height - 0.12), (10.4, 0.16, 0.24), trim_white, bevel=0.02))
    beam_obj = join_objects(beams, "ENV_Studio_CeilingBeams")
    beam_obj.parent = root

    # ---- huge back windows with daylight sky, hills and sheer curtains ----
    sky_mat = flat_mat("Studio_Sky", hex_rgb("#cfe7fb")[:3], rough=0.5,
                       emission=hex_rgb("#d6ebff")[:3], strength=2.6)
    sky_low = flat_mat("Studio_SkyWarm", hex_rgb("#ffe9c9")[:3], rough=0.5,
                       emission=hex_rgb("#ffe3bd")[:3], strength=2.2)
    hill_mat = flat_mat("Studio_Hills", hex_rgb("#5d7d63")[:3], rough=0.8,
                        emission=hex_rgb("#4b6c55")[:3], strength=0.45)
    cloud_mat = flat_mat("Studio_Clouds", hex_rgb("#ffffff")[:3], rough=0.7,
                         emission=(1.0, 1.0, 1.0), strength=3.0)
    window_parts = []
    # sky backdrop plane behind the openings
    window_parts.append(add_cube("sky_plane", (0, back_y + 0.02, 2.0), (9.2, 0.03, 3.2), sky_mat))
    window_parts.append(add_cube("sky_warm", (0, back_y + 0.01, 0.82), (9.2, 0.03, 0.72), sky_low))
    # soft hill silhouette
    for i, (hx, hw, hh) in enumerate(((-3.1, 2.2, 0.85), (-0.6, 2.6, 0.62), (2.4, 2.4, 0.95))):
        window_parts.append(add_sphere(f"hill_{i}", (hx, back_y - 0.00, 0.42), (hw / 2, 0.04, hh), hill_mat, 28, 12))
    # fluffy clouds
    for i, (cx, cz, cs) in enumerate(((-2.6, 2.6, 1.0), (0.4, 2.9, 1.25), (2.7, 2.45, 0.9))):
        for k in range(3):
            window_parts.append(add_sphere(f"cloud_{i}_{k}", (cx + (k - 1) * 0.35 * cs, back_y - 0.004, cz + (k % 2) * 0.12 * cs),
                                           (0.42 * cs, 0.03, 0.20 * cs), cloud_mat, 18, 10))
    win_glass = join_objects(window_parts, "ENV_Studio_WindowView")
    win_glass.parent = root

    # window mullions: 5 tall panes spanning the back wall
    mull = []
    pane_x = [-4.05, -2.02, 0.0, 2.02, 4.05]
    for xx in (-4.10, -2.06, 0.0, 2.06, 4.10):
        mull.append(add_cube(f"mull_v_{xx}", (xx, back_y - 0.06, 2.0), (0.085, 0.14, 3.30), frame_bronze, bevel=0.01))
    for zz in (0.32, 1.45, 3.65):
        mull.append(add_cube(f"mull_h_{zz}", (0, back_y - 0.06, zz), (8.35, 0.14, 0.10), frame_bronze, bevel=0.01))
    mullions = join_objects(mull, "ENV_Studio_WindowFrames")
    mullions.parent = root
    # sheer curtains at the sides of the windows
    curtain_mat = make_mat("Studio_Curtain", (0.96, 0.95, 0.92), rough=0.9, cloth=True, sheen=0.4, alpha=0.62)
    curtains = []
    for sx in (-1, 1):
        for k in range(5):
            xx = sx * (3.55 + k * 0.14)
            curtains.append(add_cube(f"curtain_{sx}_{k}", (xx, back_y - 0.16, 2.0), (0.11, 0.035, 3.25), curtain_mat, bevel=0.03))
    curtain = join_objects(curtains, "ENV_Studio_Curtains")
    curtain.parent = root

    # ---- left wall mirror panels with ballet barre ----
    mirror_group = []
    for i in range(4):
        cy = -3.35 + i * 1.50
        fr = add_cube(f"mirror_frame_{i}", (-5.13, cy, 1.62), (0.07, 1.42, 2.85), mirror_frame, bevel=0.01)
        mirror_group.append(fr)
        gl = add_cube(f"mirror_glass_{i}", (-5.09, cy, 1.62), (0.015, 1.34, 2.77), mirror_mat)
        mirror_group.append(gl)
    mirror_obj = join_objects(mirror_group, "ENV_MirrorWall_Left")
    mirror_obj.parent = root
    # barre along mirror wall
    barre_mat = make_mat("Studio_Barre", hex_rgb("#c8b089")[:3], rough=0.32, metal=0.35)
    barre_parts = [add_cube("barre_rail", (-4.78, -0.9, 1.02), (0.045, 7.4, 0.045), barre_mat, bevel=0.012),
                   add_cube("barre_low", (-4.78, -0.9, 0.56), (0.04, 7.4, 0.04), barre_mat, bevel=0.01)]
    for yy in (-4.2, -2.2, -0.2, 1.8, 2.9):
        barre_parts.append(add_cube(f"barre_post_{yy}", (-4.92, yy, 1.02), (0.48, 0.035, 0.035), barre_mat))
    barre = join_objects(barre_parts, "ENV_Studio_Barre")
    barre.parent = root

    # ---- right wall details: posters, shelf, door ----
    _poster("ENV_Poster_A", (5.12, -1.7, 2.25), (0, math.radians(90), 0), 1.05, 1.45, "#d97a5f", "#2a5b7c", root, coll_props)
    _poster("ENV_Poster_B", (5.12, 0.2, 2.25), (0, math.radians(90), 0), 1.05, 1.45, "#4f8f8a", "#e8c25f", root, coll_props)
    door_parts = [add_cube("door_panel", (4.15, back_y - 0.02, 1.08), (0.95, 0.06, 2.16), hex_m("Door_Panel", "#d9cdbb", rough=0.55, cloth=True), bevel=0.015),
                  add_cube("door_jamb_l", (3.62, back_y - 0.05, 1.09), (0.07, 0.11, 2.20), trim_white),
                  add_cube("door_jamb_r", (4.68, back_y - 0.05, 1.09), (0.07, 0.11, 2.20), trim_white),
                  add_cube("door_jamb_t", (4.15, back_y - 0.05, 2.19), (1.13, 0.11, 0.07), trim_white),
                  add_cube("door_handle", (3.80, back_y - 0.09, 1.02), (0.13, 0.04, 0.035), frame_bronze, bevel=0.01)]
    door = join_objects(door_parts, "ENV_Studio_Door")
    door.parent = root

    # wall brand sign over the windows
    brand_mat = make_mat("Brand_Metal", hex_rgb("#2e2a26")[:3], rough=0.35, metal=0.5)
    sign = make_text_mesh("PROP_LorrieEX_Sign", "LORRIE EX", (0, back_y - 0.10, 3.82),
                          (math.radians(90), 0, 0), 0.30, 0.02, brand_mat, coll_props)
    sign.parent = root

    # ---- props: speakers, bench, bags, bottles, towels, plants, floor tape ----
    def make_speaker(name, loc, yaw, parent=root, scale=1.0):
        cab_mat = hex_m(f"{name}_Cab", "#1d1e22", rough=0.52, cloth=True)
        grille_mat = hex_m(f"{name}_Grille", "#4a4e55", rough=0.4, metal=0.45)
        driver_mat = hex_m(f"{name}_Driver", "#0d0e11", rough=0.35, metal=0.2)
        parts = [add_cube(f"{name}_cab", (0, 0, 0.44 * scale), (0.42 * scale, 0.34 * scale, 0.82 * scale), cab_mat, bevel=0.04 * scale),
                 add_cube(f"{name}_grille", (0, -0.165 * scale, 0.45 * scale), (0.33 * scale, 0.03 * scale, 0.64 * scale), grille_mat, bevel=0.01 * scale)]
        for zz in (0.60, 0.28):
            parts.append(add_cylinder(f"{name}_d_{zz}", (0, -0.18 * scale, zz * scale), 0.105 * scale, 0.03 * scale, driver_mat,
                                      rot=(math.radians(90), 0, 0), vertices=28))
            parts.append(add_torus(f"{name}_r_{zz}", (0, -0.19 * scale, zz * scale), 0.108 * scale, 0.012 * scale, grille_mat,
                                   rot=(math.radians(90), 0, 0)))
        obj = join_objects(parts, name)
        obj.location = loc
        obj.rotation_euler = (0, 0, yaw)
        obj.parent = parent
        move_to_coll(obj, coll_props)
        return obj

    make_speaker("PROP_Speaker_L", (-3.6, 2.72, 0.0), math.radians(18), root, 1.05)
    make_speaker("PROP_Speaker_R", (3.6, 2.72, 0.0), math.radians(-18), root, 1.05)

    bench_wood = wood_mats[1]
    bench_metal = make_mat("Bench_Metal", hex_rgb("#2a2a2c")[:3], rough=0.34, metal=0.75)
    bench_parts = [add_cube("bench_seat", (4.52, -0.20, 0.46), (0.62, 1.75, 0.07), bench_wood, bevel=0.02)]
    for yy in (-1.0, 0.6):
        bench_parts.append(add_cube(f"bench_leg_a_{yy}", (4.40, yy, 0.23), (0.05, 0.06, 0.46), bench_metal))
        bench_parts.append(add_cube(f"bench_leg_b_{yy}", (4.65, yy, 0.23), (0.05, 0.06, 0.46), bench_metal))
    bench = join_objects(bench_parts, "PROP_Bench")
    bench.parent = root
    move_to_coll(bench, coll_props)

    def make_bag(name, loc, rot, main_hex, accent_hex, scale=1.0):
        main = make_mat(f"{name}_Fabric", hex_rgb(main_hex)[:3], rough=0.72, cloth=True, sheen=0.25)
        accent = make_mat(f"{name}_Trim", hex_rgb(accent_hex)[:3], rough=0.42, metal=0.1)
        strap = make_mat(f"{name}_Strap", hex_rgb("#1c1b1d")[:3], rough=0.65, cloth=True)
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

    make_bag("PROP_DanceBag_A", (4.52, -0.45, 0.50), (0, 0.08, 0.15), "#c2576b", "#e6c57a", 0.95)
    make_bag("PROP_DanceBag_B", (3.45, 2.55, 0.0), (0, 0, 1.2), "#3b8a95", "#f0e6d2", 1.0)
    make_bag("PROP_DanceBag_C", (4.52, 0.10, 0.50), (0.1, -0.1, 2.2), "#e6d9c4", "#b0475c", 0.8)

    def make_bottle(name, loc, cap_hex, body_hex="#cfe4e8"):
        cap = make_mat(f"{name}_Cap", hex_rgb(cap_hex)[:3], rough=0.35)
        body = make_mat(f"{name}_Body", hex_rgb(body_hex)[:3], rough=0.18, transmission=0.3, alpha=0.82)
        labelm = make_mat(f"{name}_Label", hex_rgb(cap_hex)[:3], rough=0.55, cloth=True)
        parts = [add_cylinder(f"{name}_b", (0, 0, 0.10), 0.036, 0.20, body, vertices=28),
                 add_cylinder(f"{name}_l", (0, 0, 0.10), 0.0375, 0.075, labelm, vertices=28),
                 add_cylinder(f"{name}_n", (0, 0, 0.205), 0.022, 0.025, body, vertices=20),
                 add_cylinder(f"{name}_c", (0, 0, 0.226), 0.024, 0.032, cap, vertices=20)]
        o = join_objects(parts, name)
        o.location = loc
        o.parent = root
        move_to_coll(o, coll_props)
        return o

    make_bottle("PROP_WaterBottle_A", (4.10, 1.15, 0.0), "#e06a85")
    make_bottle("PROP_WaterBottle_B", (-2.15, 2.15, 0.0), "#69ccd7")
    make_bottle("PROP_WaterBottle_C", (4.50, 0.40, 0.50), "#e6c36b")
    make_bottle("PROP_WaterBottle_D", (4.06, 1.55, 0.0), "#b7a5e8")

    towel_mat = make_mat("Towel_Cloth", hex_rgb("#f2ece2")[:3], rough=0.88, cloth=True, sheen=0.4)
    towel_accent = make_mat("Towel_Trim", hex_rgb("#b8485e")[:3], rough=0.8, cloth=True)
    tw1 = add_cube("PROP_Towel_Folded", (4.50, 0.32, 0.535), (0.34, 0.40, 0.075), towel_mat, bevel=0.035)
    tw1.parent = root
    move_to_coll(tw1, coll_props)
    tw2 = add_cube("PROP_Towel_Trim", (4.50, 0.32, 0.575), (0.342, 0.06, 0.02), towel_accent, bevel=0.008)
    tw2.parent = root
    move_to_coll(tw2, coll_props)
    tw3 = add_cube("PROP_Towel_Floor", (-2.85, 1.15, 0.045), (0.42, 0.55, 0.09), towel_mat, bevel=0.045)
    tw3.parent = root
    move_to_coll(tw3, coll_props)

    # plants in the back corners and near the barre
    _plant("PROP_Plant_A", (-4.35, 2.55, 0.0), coll_props, root, 1.9, seed=11)
    _plant("PROP_Plant_B", (4.55, 2.60, 0.0), coll_props, root, 1.7, seed=23, pot_hex="#e3d3c0")
    _plant("PROP_Plant_C", (-2.85, 2.85, 0.0), coll_props, root, 1.35, seed=31, pot_hex="#d9ddd6")

    # floor tape marks (subtle matte gaffer tape)
    tape_mat = flat_mat("FloorTape", hex_rgb("#e8b64c")[:3], rough=0.65)
    tape_teal = flat_mat("FloorTape_Teal", hex_rgb("#54b9be")[:3], rough=0.65)
    marks = [add_cube("PROP_FloorTape_Center", (0, -0.35, 0.002), (0.04, 0.85, 0.003), tape_mat)]
    for x in (-1.62, -0.54, 0.54, 1.62):
        marks.append(add_cube(f"PROP_FloorTape_X_{x}", (x, -0.10, 0.002), (0.24, 0.034, 0.003), tape_teal))
        marks.append(add_cube(f"PROP_FloorTape_Y_{x}", (x, -0.10, 0.002), (0.034, 0.24, 0.003), tape_teal))
    tape = join_objects(marks, "PROP_FloorTape")
    tape.parent = root
    move_to_coll(tape, coll_props)

    # ceiling track lights (white architectural spots)
    track_mat = make_mat("Studio_Track", hex_rgb("#dedad2")[:3], rough=0.4, metal=0.2)
    lens_mat = flat_mat("Studio_Lens_Warm", hex_rgb("#fff6e8")[:3], emission=hex_rgb("#fff0d6")[:3], strength=7.0)
    lparts = []
    for yy in (-2.2, 0.0, 2.0):
        lparts.append(add_cube(f"track_{yy}", (0, yy, height - 0.22), (8.6, 0.07, 0.07), track_mat))
        for xx in (-3.2, -1.6, 0.0, 1.6, 3.2):
            lparts.append(add_cylinder(f"fixture_body_{xx}_{yy}", (xx, yy, height - 0.34), 0.075, 0.20, track_mat, vertices=18))
            lparts.append(add_sphere(f"fixture_lens_{xx}_{yy}", (xx, yy - 0.01, height - 0.46), (0.068, 0.068, 0.03), lens_mat, 18, 8))
    track = join_objects(lparts, "ENV_Studio_TrackLights")
    track.parent = root

    # ---- bright natural lighting ----
    # window daylight flood from the back wall
    window_light = add_area_light("LIGHT_Studio_Window", (0.0, back_y - 0.35, 2.15), (0.0, -1.2, 1.15),
                                  1100, color=(0.92, 0.96, 1.0), size=7.4)
    key = add_area_light("LIGHT_Studio_Key", (-2.9, -2.9, 3.30), (0.0, 0.05, 1.25),
                         850, color=(1.0, 0.94, 0.86), size=3.4)
    fill = add_area_light("LIGHT_Studio_Fill", (3.4, -2.4, 2.55), (0.0, 0.05, 1.20),
                          380, color=(0.86, 0.92, 1.0), size=3.8)
    rim = add_area_light("LIGHT_Studio_Rim", (0.6, 2.4, 3.10), (0.0, 0.0, 1.40),
                         420, color=(1.0, 0.88, 0.72), size=2.2)
    floor_bounce = add_area_light("LIGHT_Studio_Bounce", (0.0, -2.2, 0.25), (0.0, 0.0, 1.4),
                                  160, color=(1.0, 0.92, 0.82), size=4.0)
    # visually bright practical softboxes in the ceiling (also light sources)
    for sx in (-1, 1):
        add_cube(f"ENV_Softbox_{sx}", (sx * 2.2, -0.8, height - 0.3), (0.9, 0.6, 0.08),
                 flat_mat(f"Studio_Softbox_{sx}", (1.0, 0.98, 0.94), emission=(1.0, 0.96, 0.9), strength=4.0))
    for l in (window_light, key, fill, rim, floor_bounce):
        l.parent = root
    return {
        "root": root, "coll": coll_env, "mirror_y": back_y,
        "lights": [window_light, key, fill, rim, floor_bounce], "floor": floor,
    }


def build_stage(offset=(22.0, 0.0, 0.0)):
    """Contemporary concert stage with pastel LED wall, truss and warm key light."""
    cx, cy, cz = offset
    root = bpy.data.objects.new("ENV_Stage_Root", None)
    root.location = offset
    link_obj(root, "03_ENVIRONMENT_ARCHITECTURE")
    coll_props = "05_PROPS_SET_DRESSING"

    dark_metal = make_mat("Stage_DarkMetal", hex_rgb("#17181c")[:3], rough=0.4, metal=0.7)
    truss_metal = make_mat("Stage_Truss", hex_rgb("#c9ccd2")[:3], rough=0.3, metal=0.85)
    stage_floor_mat = make_mat("Stage_Floor", hex_rgb("#22242c")[:3], rough=0.22, metal=0.1, coat=0.3, spec=0.6)
    stage_edge = make_mat("Stage_Edge", hex_rgb("#14151a")[:3], rough=0.45, metal=0.3)

    stage = add_cube("ENV_Stage_Platform", (0, -0.1, -0.14), (9.4, 6.8, 0.28), stage_floor_mat, bevel=0.03)
    stage.parent = root
    edge = add_cube("ENV_Stage_Edge", (0, -3.52, -0.03), (9.5, 0.14, 0.10), stage_edge, bevel=0.02)
    edge.parent = root
    floor_inset = add_cube("ENV_Stage_FloorInset", (0, 0.3, 0.002), (8.0, 4.8, 0.012), stage_floor_mat, bevel=0.01)
    floor_inset.parent = root

    # LED wall: glowing pastel gradient panels at the back
    led_colors = [hex_rgb(c)[:3] for c in ("#ff6e9c", "#ff9a5c", "#ffd166", "#63d2c4", "#5c9bf0", "#9a7bf0", "#f26aa8")]
    led_mats = [flat_mat(f"Stage_LED_{i}", c, rough=0.25, emission=c, strength=1.4) for i, c in enumerate(led_colors)]
    panels = []
    for row in range(4):
        for col in range(7):
            x = -3.0 + col * 1.0
            z = 0.70 + row * 0.86
            if col in (0, 6) and row in (2, 3):
                continue
            mat = led_mats[(row * 2 + col) % len(led_mats)]
            panels.append(add_cube(f"led_panel_{row}_{col}", (x, 2.82, z), (0.93, 0.08, 0.78), mat, bevel=0.015))
            panels.append(add_cube(f"led_frame_{row}_{col}", (x, 2.85, z), (0.99, 0.05, 0.84), dark_metal))
    led = join_objects(panels, "ENV_Stage_LEDWall")
    led.parent = root

    brand_mat = flat_mat("Stage_BrandGlow", (1.0, 0.95, 0.97), emission=hex_rgb("#fff0f6")[:3], strength=4.2)
    sign1 = make_text_mesh("ENV_Stage_Sign_Lorrie", "LORRIE", (-0.78, 2.74, 2.05),
                           (math.radians(90), 0, 0), 0.62, 0.035, brand_mat, coll_props)
    sign2 = make_text_mesh("ENV_Stage_Sign_EX", "EX", (0.95, 2.74, 2.05),
                           (math.radians(90), 0, 0), 0.62, 0.035, brand_mat, coll_props)
    sign_parent = bpy.data.objects.new("ENV_Stage_Sign", None)
    sign_parent.parent = root
    sign1.parent = sign_parent
    sign1.location = (-0.85, 2.74, 2.05)
    sign2.parent = sign_parent
    sign2.location = (1.08, 2.74, 2.05)

    truss_parts = []
    for yy in (-1.6, 1.4):
        for dz in (-0.10, 0.10):
            truss_parts.append(add_cylinder(f"truss_chord_{yy}_{dz}", (0, yy, 3.60 + dz), 0.035, 8.8, truss_metal,
                                            rot=(0, math.radians(90), 0), vertices=10))
        for i in range(22):
            xx = -4.2 + i * 0.4
            truss_parts.append(add_cylinder(f"truss_diag_{yy}_{i}", (xx, yy, 3.60), 0.02, 0.26, truss_metal,
                                            rot=(0, math.radians(30 if i % 2 else -30), 0), vertices=8))
    for xx in (-4.2, 0.0, 4.2):
        for yy in (-1.6, 1.4):
            truss_parts.append(add_cylinder(f"truss_v_{xx}_{yy}", (xx, yy, 3.60), 0.03, 0.24, truss_metal, vertices=8))
    truss = join_objects(truss_parts, "ENV_Stage_Truss")
    truss.parent = root

    fixture_parts = []
    lens_warm = flat_mat("Stage_Lens_Warm", hex_rgb("#fff0d6")[:3], emission=hex_rgb("#ffe5bd")[:3], strength=12.0)
    lens_pink = flat_mat("Stage_Lens_Pink", hex_rgb("#ff9bcf")[:3], emission=hex_rgb("#ff5fb0")[:3], strength=12.0)
    lens_cyan = flat_mat("Stage_Lens_Cyan", hex_rgb("#9be8ff")[:3], emission=hex_rgb("#5fd3ff")[:3], strength=12.0)
    for i, xx in enumerate((-2.7, -0.9, 0.9, 2.7)):
        zz = 3.28
        lens = [lens_cyan, lens_warm, lens_warm, lens_pink][i]
        fixture_parts.append(add_cylinder(f"mh_base_{i}", (xx, -1.6, zz + 0.22), 0.09, 0.16, dark_metal, vertices=20))
        fixture_parts.append(add_sphere(f"mh_head_{i}", (xx, -1.62, zz), (0.14, 0.15, 0.17), dark_metal, 20, 12))
        fixture_parts.append(add_cylinder(f"mh_lens_{i}", (xx, -1.76, zz - 0.05), 0.085, 0.04, lens,
                                          rot=(math.radians(65), 0, 0), vertices=24))
    fixtures = join_objects(fixture_parts, "ENV_Stage_Fixtures")
    fixtures.parent = root

    # audience silhouettes in front of the stage (out-of-focus foreground)
    aud_parts = []
    aud_mat = flat_mat("Stage_Audience", (0.025, 0.026, 0.034), rough=0.75)
    rnd = random.Random(42)
    for row in range(3):
        yy = -3.95 - row * 0.55
        n = 8 + row * 2
        for i in range(n):
            xx = -4.2 + (8.4 / (n - 1)) * i + rnd.uniform(-0.15, 0.15)
            h = 0.62 + rnd.uniform(-0.04, 0.05)
            aud_parts.append(add_sphere(f"aud_head_{row}_{i}", (xx, yy, h), (0.115, 0.11, 0.135), aud_mat, 16, 10))
            aud_parts.append(add_sphere(f"aud_body_{row}_{i}", (xx, yy, h - 0.33), (0.24, 0.16, 0.31), aud_mat, 16, 10))
    audience = join_objects(aud_parts, "ENV_Stage_Audience")
    audience.parent = root

    key = add_area_light("LIGHT_Stage_Key", (-2.8, -3.4, 4.2), (0, 0, 1.25), 1700, color=(1.0, 0.93, 0.84), size=2.8)
    fill = add_area_light("LIGHT_Stage_Fill", (3.6, -2.2, 2.9), (0, 0, 1.15), 500, color=(0.82, 0.90, 1.0), size=3.2)
    rim_p = add_area_light("LIGHT_Stage_RimPink", (-3.2, 2.0, 3.3), (0, 0, 1.35), 620, color=(1.0, 0.42, 0.68), size=1.8)
    rim_c = add_area_light("LIGHT_Stage_RimCyan", (3.2, 2.0, 3.3), (0, 0, 1.35), 620, color=(0.42, 0.82, 1.0), size=1.8)
    back = add_area_light("LIGHT_Stage_BackWash", (0, 2.0, 3.8), (0, 0, 0.9), 350, color=(0.8, 0.82, 1.0), size=2.4)
    for l in (key, fill, rim_p, rim_c, back):
        l.parent = root
    spot_p = add_spot_light("LIGHT_Stage_SpotPink", (-2.6, -1.6, 3.2), (-0.4, 0.2, 0.0), 600, color=(1.0, 0.42, 0.66), angle=34, blend=0.55)
    spot_c = add_spot_light("LIGHT_Stage_SpotCyan", (2.6, -1.6, 3.2), (0.4, 0.2, 0.0), 600, color=(0.4, 0.8, 1.0), angle=34, blend=0.55)
    spot_p.parent = root
    spot_c.parent = root
    return {
        "root": root, "offset": offset,
        "lights": [key, fill, rim_p, rim_c, back],
        "truss": truss, "led": led, "sign": sign_parent,
    }
