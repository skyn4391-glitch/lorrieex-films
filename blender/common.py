"""Shared Blender helpers for the LorrieEX Blender-first production (bible v2)."""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler, Quaternion

# ----------------------------------------------------------------------------
# scene / collections
# ----------------------------------------------------------------------------

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for coll in list(bpy.data.collections):
        if coll.name != "Collection":
            bpy.data.collections.remove(coll)
    base = bpy.data.collections.get("Collection")
    if base:
        base.name = "00_SCENE_ROOT"


def get_coll(name, parent=None):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        p = bpy.data.collections.get(parent) if parent else bpy.data.collections.get("00_SCENE_ROOT")
        if p is None:
            p = bpy.context.scene.collection
        p.children.link(coll)
    return coll


def move_to_coll(obj, coll_name):
    coll = get_coll(coll_name)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def link_obj(obj, coll_name="00_SCENE_ROOT"):
    get_coll(coll_name).objects.link(obj)
    return obj


# ----------------------------------------------------------------------------
# materials
# ----------------------------------------------------------------------------

def _set_input(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def make_mat(name, color, rough=0.5, metal=0.0, spec=0.5, alpha=1.0,
             transmission=0.0, emission=None, emission_strength=0.0,
             subsurface=0.0, subsurface_color=None, coat=0.0, sheen=0.0,
             cloth=False, bump_scale=None, bump_strength=0.15, color_b=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    if color_b is not None:
        # subtle two-tone gradient variation for cloth / hair
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 9.0
        n.inputs["Detail"].default_value = 4.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (*color, 1)
        ramp.color_ramp.elements[1].position = 0.68
        ramp.color_ramp.elements[1].color = (*color_b, 1)
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = 'MIX'
        mix.inputs[0].default_value = 0.35
        nt.links.new(n.outputs["Fac"], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    else:
        _set_input(bsdf, "Base Color", (*color, 1))
    _set_input(bsdf, "Roughness", rough)
    _set_input(bsdf, "Metallic", metal)
    _set_input(bsdf, "Specular IOR Level", spec)
    _set_input(bsdf, "Coat Weight", coat)
    _set_input(bsdf, "Sheen Weight", sheen)
    if subsurface > 0:
        _set_input(bsdf, "Subsurface Weight", subsurface)
        sc = subsurface_color or tuple(min(1.0, c * 1.25 + 0.08) for c in color)
        _set_input(bsdf, "Subsurface Radius", (1.0, 0.35, 0.2))
        _set_input(bsdf, "Subsurface Scale", 0.06)
    if transmission > 0:
        _set_input(bsdf, "Transmission Weight", transmission)
        _set_input(bsdf, "IOR", 1.45)
    if alpha < 1.0:
        _set_input(bsdf, "Alpha", alpha)
        m.blend_method = 'BLEND'
        try:
            m.use_transparency_overlap = False
        except Exception:
            pass
    if emission is not None:
        _set_input(bsdf, "Emission Color", (*emission, 1))
        _set_input(bsdf, "Emission Strength", emission_strength)
    if cloth or bump_strength:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = 55.0 if cloth else 18.0
        n2.inputs["Detail"].default_value = 5.0
        n2.inputs["Roughness"].default_value = 0.6
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.008
        nt.links.new(n2.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        if cloth:
            n3 = nt.nodes.new("ShaderNodeTexNoise")
            n3.inputs["Scale"].default_value = 25.0
            n3.inputs["Detail"].default_value = 3.0
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["To Min"].default_value = max(0.25, rough - 0.12)
            mr.inputs["To Max"].default_value = min(1.0, rough + 0.12)
            nt.links.new(n3.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs[0], bsdf.inputs["Roughness"])
    return m


def flat_mat(name, color, rough=0.4, metal=0.0, emission=None, strength=0.0, alpha=1.0):
    return make_mat(name, color, rough=rough, metal=metal, emission=emission,
                    emission_strength=strength, alpha=alpha, cloth=False, bump_strength=0.0)


# ----------------------------------------------------------------------------
# geometry primitives
# ----------------------------------------------------------------------------

def _active(o):
    bpy.context.view_layer.objects.active = o
    return o


def add_sphere(name, loc, scale, mat=None, seg=28, ring=14):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=1.0, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    if mat is not None:
        o.data.materials.append(mat)
    return o


def add_cube(name, loc, size, mat=None, rot=(0, 0, 0), bevel=0.0, seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    o.rotation_euler = rot
    if mat is not None:
        o.data.materials.append(mat)
    if bevel > 0:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bv = o.modifiers.new("Bevel", "BEVEL")
        bv.width = bevel
        bv.segments = seg
        bv.limit_method = 'ANGLE'
        bpy.ops.object.modifier_apply(modifier=bv.name)
    return o


def add_cylinder(name, loc, radius, depth, mat=None, rot=(0, 0, 0), vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    if mat is not None:
        o.data.materials.append(mat)
    return o


def add_cone(name, loc, r1, r2, depth, mat=None, rot=(0, 0, 0), vertices=24):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    if mat is not None:
        o.data.materials.append(mat)
    return o


def add_torus(name, loc, major, minor, mat=None, rot=(0, 0, 0), seg=32, ring=12):
    bpy.ops.mesh.primitive_torus_add(major_segments=seg, minor_segments=ring,
                                     major_radius=major, minor_radius=minor,
                                     location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    if mat is not None:
        o.data.materials.append(mat)
    return o


def add_capsule(name, p1, p2, r1, r2, mat=None, vertices=20, sphere_ends=True):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    L = d.length
    mid = (p1 + p2) / 2
    o = add_cone(name, mid, r1, r2, L, mat, vertices=vertices)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    parts = [o]
    if sphere_ends:
        parts.append(add_sphere(name + "_a", p1, (r1, r1, r1), mat, 16, 10))
        parts.append(add_sphere(name + "_b", p2, (r2, r2, r2), mat, 16, 10))
    return parts


def add_tube_curve(name, splines, radius, mat, resolution=4, bevel_res=2, cyclic=False, radii=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.resolution_u = 8
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = True
    for si, pts in enumerate(splines):
        sp = cu.splines.new('NURBS')
        sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts):
            sp.points[i].co = (p[0], p[1], p[2], 1.0)
            if radii is not None and si == 0 and i < len(radii):
                sp.points[i].radius = radii[i]
            else:
                sp.points[i].radius = 1.0
        sp.order_u = min(4, len(pts))
        sp.use_endpoint_u = True
        sp.resolution_u = resolution
        sp.use_cyclic_u = cyclic
    o = bpy.data.objects.new(name, cu)
    link_obj(o)
    if mat is not None:
        o.data.materials.append(mat)
    return o


# ----------------------------------------------------------------------------
# remesh / join
# ----------------------------------------------------------------------------

def select_only(objs):
    bpy.ops.object.select_all(action='DESELECT')
    if not isinstance(objs, (list, tuple)):
        objs = [objs]
    for o in objs:
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]


def join_objects(objs, name, material=None):
    objs = [o for o in objs if o is not None]
    if not objs:
        return None
    select_only(objs)
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    return obj


def voxel_union(objs, name, voxel=0.012, smooth=2, decimate=0.35, mat=None, recalc=True):
    obj = join_objects(objs, name)
    select_only(obj)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if recalc:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    mod = obj.modifiers.new("Remesh", "REMESH")
    mod.mode = 'VOXEL'
    mod.voxel_size = voxel
    mod.use_smooth_shade = True
    mod.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if smooth and smooth > 0:
        sm = obj.modifiers.new("Smooth", "SMOOTH")
        sm.factor = 0.55
        sm.iterations = smooth
        bpy.ops.object.modifier_apply(modifier=sm.name)
    if decimate and decimate < 1.0:
        dec = obj.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = decimate
        bpy.ops.object.modifier_apply(modifier=dec.name)
    for p in obj.data.polygons:
        p.use_smooth = True
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj


def assign_materials(obj, mats, chooser):
    """Append materials list and assign polygon material index via chooser(center)."""
    obj.data.materials.clear()
    for m in mats:
        obj.data.materials.append(m)
    for poly in obj.data.polygons:
        c = poly.center
        poly.material_index = max(0, min(len(mats) - 1, chooser(c)))


# ----------------------------------------------------------------------------
# armature / skinning
# ----------------------------------------------------------------------------

def create_humanoid_armature(name, h=1.0, shoulder_w=0.19, hip_w=0.095):
    """Create an original FK humanoid armature in T/A rest, facing -Y."""
    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    link_obj(arm)
    select_only(arm)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones
    S = h

    def mk(n, head, tail, parent=None, deform=True):
        b = eb.new(n)
        b.head = (head[0] * S, head[1] * S, head[2] * S)
        b.tail = (tail[0] * S, tail[1] * S, tail[2] * S)
        b.roll = 0.0
        b.use_deform = deform
        if parent:
            b.parent = eb[parent]
            b.use_connect = False
        return b

    mk("root", (0, 0, 0), (0, 0, 0.12), None, deform=False)
    mk("hips", (0, 0, 0.94), (0, 0, 1.05), "root")
    mk("spine", (0, 0, 1.05), (0, 0, 1.18), "hips")
    mk("chest", (0, 0, 1.18), (0, 0, 1.38), "spine")
    mk("neck", (0, 0, 1.43), (0, 0, 1.53), "chest")
    mk("head", (0, 0, 1.53), (0, 0, 1.73), "neck")
    for side, sx in (("L", 1), ("R", -1)):
        sh_x = shoulder_w * sx
        elbow = (sh_x + 0.06 * sx, 0.015, 1.10)
        wrist = (sh_x + 0.115 * sx, 0.0, 0.845)
        hand_end = (sh_x + 0.13 * sx, -0.01, 0.745)
        mk(f"shoulder.{side}", (0.035 * sx, 0, 1.375), (sh_x, 0, 1.385), "chest")
        mk(f"upperarm.{side}", (sh_x, 0, 1.385), elbow, f"shoulder.{side}")
        mk(f"forearm.{side}", elbow, wrist, f"upperarm.{side}")
        mk(f"hand.{side}", wrist, hand_end, f"forearm.{side}")
        hipx = hip_w * sx
        mk(f"thigh.{side}", (hipx, 0, 0.92), (hipx + 0.008 * sx, 0, 0.50), "hips")
        mk(f"shin.{side}", (hipx + 0.008 * sx, 0, 0.50), (hipx + 0.008 * sx, 0.005, 0.095), f"thigh.{side}")
        mk(f"foot.{side}", (hipx + 0.008 * sx, 0.005, 0.095), (hipx + 0.008 * sx, -0.165, 0.035), f"shin.{side}")
        mk(f"toe.{side}", (hipx + 0.008 * sx, -0.165, 0.035), (hipx + 0.008 * sx, -0.235, 0.03), f"foot.{side}")
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.show_in_front = True
    arm.data.display_type = 'OCTAHEDRAL'
    return arm


def parent_mesh_auto(mesh_obj, arm):
    """Bind a mesh to an armature with Blender's automatic heat weights."""
    select_only([mesh_obj, arm])
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    # verify weights exist
    ok = len(mesh_obj.vertex_groups) >= 4
    print("AUTO_WEIGHTS", mesh_obj.name, "groups", len(mesh_obj.vertex_groups), "ok", ok)
    return ok


def fallback_skin(mesh_obj, arm):
    """Deterministic nearest-bone skinning used only if heat weights fail."""
    print("FALLBACK_SKIN", mesh_obj.name)
    mesh = mesh_obj.data
    if mesh_obj.vertex_groups:
        for vg in list(mesh_obj.vertex_groups):
            mesh_obj.vertex_groups.remove(vg)
    bones = [b for b in arm.data.bones if b.use_deform]
    segs = []
    for b in bones:
        segs.append((b.name, arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local))
        mesh_obj.vertex_groups.new(name=b.name)
    for v in mesh.vertices:
        p = mesh_obj.matrix_world @ v.co
        ds = []
        for name, a, b in segs:
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.length_squared)))
            d = (p - (a + ab * t)).length
            ds.append((d, name))
        ds.sort()
        top = ds[:2]
        ws = [1.0 / (d * d + 0.0004) for d, _ in top]
        s = sum(ws)
        for (d, name), w in zip(top, ws):
            mesh_obj.vertex_groups[name].add([v.index], w / s, 'REPLACE')
    if not any(m.type == 'ARMATURE' for m in mesh_obj.modifiers):
        mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm
    mesh_obj.parent = arm


def parent_to_bone(obj, arm, bone_name):
    """Rigidly parent a mesh/curve to a bone (keeps current transform)."""
    obj.parent = arm
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name
    # Blender bone parenting keeps the object's transform relative to the bone tail
    # so compensate the bone tail offset.
    bpy.context.view_layer.update()
    bone = arm.data.bones.get(bone_name)
    if bone:
        tail = arm.matrix_world @ bone.tail_local
        head = arm.matrix_world @ bone.head_local
        # current world matrix of object: set inverse so it stays put
        obj.matrix_parent_inverse = (arm.matrix_world @ Matrix.Translation(tail)).inverted()
    return obj


def parent_keep(obj, parent):
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


# ----------------------------------------------------------------------------
# pose helpers (global-axis rotations in armature space)
# ----------------------------------------------------------------------------

def world_rot_quat(pb, rx=0.0, ry=0.0, rz=0.0):
    """Return a pose-bone local quaternion rotating around armature-space axes."""
    R = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ').to_matrix()
    rest = pb.bone.matrix_local.to_3x3()
    local = rest.inverted() @ R @ rest
    return local.to_quaternion()


def set_pose(arm, rotations, translations=None):
    """rotations: {bone: (rx,ry,rz) degrees in armature axes}; translations: {bone:(dx,dy,dz) m}."""
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    for name, rot in (rotations or {}).items():
        pb = arm.pose.bones.get(name)
        if pb is None:
            continue
        pb.rotation_quaternion = world_rot_quat(pb, *rot)
    for name, tr in (translations or {}).items():
        pb = arm.pose.bones.get(name)
        if pb is None:
            continue
        rest = pb.bone.matrix_local.to_3x3()
        pb.location = rest.inverted() @ Vector(tr)


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def foot_rest(arm, side):
    return arm.data.bones[f"foot.{side}"].head_local.copy()


def leg_rest(arm, side):
    th = arm.data.bones[f"thigh.{side}"]
    sh = arm.data.bones[f"shin.{side}"]
    return th.length, sh.length


def solve_leg_ik(arm, side, ankle_target, yaw_deg=0.0, knee_out=0.35):
    """Two-bone IK in armature space; sole stays flat like the rest pose."""
    pb_th = arm.pose.bones[f"thigh.{side}"]
    pb_sh = arm.pose.bones[f"shin.{side}"]
    pb_ft = arm.pose.bones[f"foot.{side}"]
    bpy.context.view_layer.update()
    hip = pb_th.head.copy()
    target = Vector(ankle_target)
    l1 = pb_th.bone.length
    l2 = pb_sh.bone.length
    d = target - hip
    dist = d.length
    if dist < 1e-4:
        return
    dist = max(abs(l1 - l2) + 0.006, min(l1 + l2 - 0.006, dist))
    dn = d.normalized()
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2.0 * dist)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    sgn = 1.0 if side == "L" else -1.0
    pole = Vector((sgn * knee_out, -1.0, 0.02))
    pole = pole - dn * pole.dot(dn)
    if pole.length < 1e-4:
        pole = Vector((0, -1, 0))
    pole.normalize()
    knee = hip + dn * a + pole * h
    # thigh matrix: bone Y along hip -> knee
    y1 = (knee - hip).normalized()
    q1 = y1.to_track_quat('Y', 'Z')
    m1 = q1.to_matrix().to_4x4()
    m1.translation = hip
    pb_th.matrix = m1
    bpy.context.view_layer.update()
    knee_actual = pb_sh.head.copy()
    y2 = (target - knee_actual).normalized()
    q2 = y2.to_track_quat('Y', 'Z')
    m2 = q2.to_matrix().to_4x4()
    m2.translation = knee_actual
    pb_sh.matrix = m2
    bpy.context.view_layer.update()
    # flat foot with yaw
    rest_rot = pb_ft.bone.matrix_local.to_3x3()
    Rz = Matrix.Rotation(math.radians(yaw_deg), 3, 'Z')
    m3 = (Rz @ rest_rot).to_4x4()
    m3.translation = pb_ft.head.copy()
    pb_ft.matrix = m3
    bpy.context.view_layer.update()


def _basis_matrix(pb):
    return Matrix.Translation(pb.location) @ pb.rotation_quaternion.to_matrix().to_4x4()


def apply_pose(arm, pose):
    """Apply a pose dict analytically (torso/arms FK + two-bone IK legs).

    No depsgraph updates are needed, so this can be baked for every frame fast.
    Rotations are degrees in armature axes; foot offsets are metres from rest.
    """
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    rot_keys = ("hips", "spine", "chest", "neck", "head",
                "shoulder_L", "shoulder_R", "upperarm_L", "upperarm_R",
                "forearm_L", "forearm_R", "hand_L", "hand_R",
                "thigh_L", "thigh_R", "shin_L", "shin_R")
    bone_map = {
        "hips": "hips", "spine": "spine", "chest": "chest", "neck": "neck", "head": "head",
        "shoulder_L": "shoulder.L", "shoulder_R": "shoulder.R",
        "upperarm_L": "upperarm.L", "upperarm_R": "upperarm.R",
        "forearm_L": "forearm.L", "forearm_R": "forearm.R",
        "hand_L": "hand.L", "hand_R": "hand.R",
    }
    for key in rot_keys:
        if key in pose:
            pb = arm.pose.bones.get(bone_map.get(key, key))
            if pb is not None:
                pb.rotation_quaternion = world_rot_quat(pb, *pose[key])
    hips_pb = arm.pose.bones["hips"]
    hips_bone = arm.data.bones["hips"]
    if "hips_off" in pose:
        rest_rot = hips_bone.matrix_local.to_3x3()
        hips_pb.location = rest_rot.inverted() @ Vector(pose["hips_off"])
    M_hips = hips_bone.matrix_local @ _basis_matrix(hips_pb)
    feet = pose.get("feet") or {}
    for side in ("L", "R"):
        off = feet.get(side) or (0.0, 0.0, 0.0, 0.0)
        th_b = arm.data.bones[f"thigh.{side}"]
        sh_b = arm.data.bones[f"shin.{side}"]
        ft_b = arm.data.bones[f"foot.{side}"]
        th_pb = arm.pose.bones[f"thigh.{side}"]
        sh_pb = arm.pose.bones[f"shin.{side}"]
        ft_pb = arm.pose.bones[f"foot.{side}"]
        M_th0 = M_hips @ hips_bone.matrix_local.inverted() @ th_b.matrix_local
        hip = M_th0.translation.copy()
        rest_ankle = ft_b.head_local
        target = Vector((rest_ankle.x + off[0], rest_ankle.y + off[1], rest_ankle.z + off[2]))
        l1 = th_b.length
        l2 = sh_b.length
        d = target - hip
        dist = d.length
        if dist < 1e-4:
            continue
        dist_c = max(abs(l1 - l2) + 0.006, min(l1 + l2 - 0.006, dist))
        dn = d.normalized()
        ankle = hip + dn * dist_c
        a = (l1 * l1 - l2 * l2 + dist_c * dist_c) / (2.0 * dist_c)
        h = math.sqrt(max(0.0, l1 * l1 - a * a))
        sgn = 1.0 if side == "L" else -1.0
        pole = Vector((sgn * 0.35, -1.0, 0.02))
        pole = pole - dn * pole.dot(dn)
        if pole.length < 1e-4:
            pole = Vector((0, -1, 0))
        pole.normalize()
        knee = hip + dn * a + pole * h
        # thigh pose matrix
        y1 = (knee - hip).normalized()
        def swing(bone, direction):
            rest = bone.matrix_local.to_3x3()
            axis = rest @ Vector((0, 1, 0))
            return (axis.rotation_difference(direction).to_matrix() @ rest).to_4x4()
        M1 = swing(th_b, y1)
        M1.translation = hip
        b1 = M_th0.inverted() @ M1
        loc1, rot1, _s = b1.decompose()
        th_pb.location = loc1
        th_pb.rotation_quaternion = rot1
        # shin
        M_sh0 = M1 @ th_b.matrix_local.inverted() @ sh_b.matrix_local
        y2 = (ankle - knee).normalized()
        M2 = swing(sh_b, y2)
        M2.translation = knee
        b2 = M_sh0.inverted() @ M2
        loc2, rot2, _s = b2.decompose()
        sh_pb.location = loc2
        sh_pb.rotation_quaternion = rot2
        # foot flat with yaw
        M_ft0 = M2 @ sh_b.matrix_local.inverted() @ ft_b.matrix_local
        yaw = off[3] if len(off) > 3 else 0.0
        M3 = (Matrix.Rotation(math.radians(yaw), 3, 'Z') @ ft_b.matrix_local.to_3x3()).to_4x4()
        M3.translation = ankle
        b3 = M_ft0.inverted() @ M3
        loc3, rot3, _s = b3.decompose()
        ft_pb.location = loc3
        ft_pb.rotation_quaternion = rot3


# ----------------------------------------------------------------------------
# lighting / camera / render
# ----------------------------------------------------------------------------

def add_area_light(name, loc, target, energy, color=(1, 1, 1), size=2.0, shape='DISK', coll="06_LIGHTS"):
    data = bpy.data.lights.new(name, type='AREA')
    data.energy = energy
    data.color = color
    data.shape = shape
    data.size = size
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    direction = Vector(target) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    link_obj(obj, coll)
    return obj


def add_spot_light(name, loc, target, energy, color=(1, 1, 1), angle=35, blend=0.4, coll="06_LIGHTS"):
    data = bpy.data.lights.new(name, type='SPOT')
    data.energy = energy
    data.color = color
    data.spot_size = math.radians(angle)
    data.spot_blend = blend
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    link_obj(obj, coll)
    return obj


def add_point_light(name, loc, energy, color=(1, 1, 1), radius=0.2, coll="06_LIGHTS"):
    data = bpy.data.lights.new(name, type='POINT')
    data.energy = energy
    data.color = color
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    link_obj(obj, coll)
    return obj


def add_camera(name, loc, target, lens=50.0, coll="07_CAMERAS"):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_fit = 'VERTICAL'
    data.sensor_height = 36.0
    data.dof.use_dof = True
    data.dof.aperture_fstop = 2.8
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    link_obj(obj, coll)
    return obj


def configure_render(scene, width=1080, height=1920, fps=30, engine='BLENDER_EEVEE_NEXT', samples=48):
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.render.engine = engine
    if engine == 'BLENDER_EEVEE_NEXT':
        try:
            scene.eevee.taa_render_samples = samples
        except Exception:
            pass
        for attr, val in (
            ("use_shadows", True),
            ("use_raytracing", True),
            ("use_gtao", True),
            ("use_bloom", False),
            ("use_volumetric_shadows", True),
        ):
            if hasattr(scene.eevee, attr):
                try:
                    setattr(scene.eevee, attr, val)
                except Exception:
                    pass
    elif engine == 'CYCLES':
        scene.cycles.device = 'CPU'
        scene.cycles.samples = max(8, samples)
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 4
        scene.cycles.diffuse_bounces = 2
        scene.cycles.glossy_bounces = 2
        scene.cycles.transmission_bounces = 2
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
        scene.view_settings.exposure = -0.12
    except Exception:
        pass
    try:
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.35
    except Exception:
        pass
    try:
        scene.render.use_file_extension = True
    except Exception:
        pass
