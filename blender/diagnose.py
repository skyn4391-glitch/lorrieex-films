import bpy
import bmesh
from mathutils import Vector

print("FILE", bpy.data.filepath)
# all objects whose world bounds intersect near Lorrie's lower legs
for obj in bpy.data.objects:
    if obj.type not in ('MESH',):
        continue
    if obj.name.startswith("CHR_"):
        continue
    try:
        pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    except Exception:
        continue
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    if max(xs) > -0.8 and min(xs) < 0.8 and max(ys) > -0.8 and min(ys) < 1.2 and max(zs) > -0.1 and min(zs) < 1.0:
        print("NEAROBJ", obj.name, "x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]" % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))

# connected components per material on Lorrie body
obj = bpy.data.objects.get("CHR_lorrie_Body")
if obj:
    for mi, mat in enumerate(obj.data.materials):
        vids = set()
        for p in obj.data.polygons:
            if p.material_index == mi:
                vids.update(p.vertices)
        if not vids:
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        # keep only material faces to find components
        visited = set()
        comps = []
        adj = {}
        for e in bm.edges:
            a, b = e.verts[0].index, e.verts[1].index
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
        for v in vids:
            if v in visited:
                continue
            stack = [v]; comp = []
            while stack:
                cur = stack.pop()
                if cur in visited:
                    continue
                visited.add(cur); comp.append(cur)
                for nb in adj.get(cur, ()):
                    if nb in vids and nb not in visited:
                        stack.append(nb)
            if len(comp) >= 3:
                comps.append(comp)
        comps.sort(key=len, reverse=True)
        print("MATISLANDS", mi, mat.name if mat else None, "islands", len(comps))
        for comp in comps[:8]:
            cs = [obj.data.vertices[i].co for i in comp]
            print("   island v=%d x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]" % (
                len(comp), min(c.x for c in cs), max(c.x for c in cs),
                min(c.y for c in cs), max(c.y for c in cs),
                min(c.z for c in cs), max(c.z for c in cs)))
        bm.free()
