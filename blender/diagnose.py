import bpy
import os

print("FILE", bpy.data.filepath)
for obj in bpy.data.objects:
    if obj.type == 'MESH' and (obj.name.startswith("CHR_lorrie") or obj.name.startswith("CHR_mina")):
        print("OBJ", obj.name, "verts", len(obj.data.vertices), "mods", [m.type for m in obj.modifiers],
              "vgroups", [vg.name for vg in obj.vertex_groups])
        for mi, mat in enumerate(obj.data.materials):
            vids = set()
            for p in obj.data.polygons:
                if p.material_index == mi:
                    vids.update(p.vertices)
            if not vids:
                continue
            xs = [obj.data.vertices[i].co.x for i in vids]
            ys = [obj.data.vertices[i].co.y for i in vids]
            zs = [obj.data.vertices[i].co.z for i in vids]
            print("  MAT", mi, mat.name if mat else None, "v", len(vids),
                  "x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]" % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
    elif obj.type not in ('MESH', 'EMPTY', 'ARMATURE', 'CAMERA', 'LIGHT'):
        print("OTHER", obj.name, obj.type)
