import bpy
import math
import os
import time

print("BLENDER_VERSION", bpy.app.version_string)
print("PYTHON", bpy.app.version)

# clean scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.render.image_settings.file_format = 'PNG'
scene.frame_set(1)

# simple stylized subject: beveled sphere head + capsule body + floor
def mat(name, color, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m

bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.18, location=(0, 0, 1.62))
head = bpy.context.object
head.name = "PROBE_Head"
bpy.ops.object.shade_smooth()
head.data.materials.append(mat("ProbeSkin", (0.62, 0.40, 0.30), 0.45))

bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.16, depth=0.62, location=(0, 0, 1.18))
body = bpy.context.object
body.name = "PROBE_Body"
body.data.materials.append(mat("ProbeCloth", (0.10, 0.12, 0.16), 0.75))

bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
floor = bpy.context.object
floor.data.materials.append(mat("ProbeFloor", (0.34, 0.19, 0.09), 0.42))

# camera
bpy.ops.object.camera_add(location=(0, -4.2, 1.35), rotation=(math.radians(84), 0, 0))
cam = bpy.context.object
cam.data.lens = 50
scene.camera = cam

# lights
bpy.ops.object.light_add(type='AREA', location=(-2.5, -3.0, 3.5))
key = bpy.context.object
key.data.energy = 550
key.data.shape = 'DISK'
key.data.size = 3.0
key.rotation_euler = (math.radians(50), 0, math.radians(-35))
bpy.ops.object.light_add(type='AREA', location=(2.5, -2.0, 2.6))
fill = bpy.context.object
fill.data.energy = 140
fill.data.size = 3.0
fill.rotation_euler = (math.radians(60), 0, math.radians(45))

world = bpy.data.worlds.new("ProbeWorld")
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
scene.world = world

out_dir = os.environ.get("PROBE_OUT", "/tmp/blender-probe")
os.makedirs(out_dir, exist_ok=True)
print("XVFB", os.environ.get("DISPLAY", "none"))

for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH", "CYCLES"):
    try:
        scene.render.engine = eng
        if eng == "CYCLES":
            scene.cycles.device = 'CPU'
            scene.cycles.samples = 16
            scene.cycles.use_denoising = True
        elif eng == "BLENDER_EEVEE_NEXT":
            try:
                scene.eevee.taa_render_samples = 32
            except Exception:
                pass
        path = os.path.join(out_dir, f"probe_{eng}.png")
        scene.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        size = os.path.getsize(path) if os.path.exists(path) else -1
        print(f"PROBE_OK {eng} seconds={dt:.2f} bytes={size}")
    except Exception as e:
        print(f"PROBE_FAIL {eng} {type(e).__name__}: {e}")
