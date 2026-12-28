"""Read-only: dump particle systems, materials and animated paths of an .m3 (effects especially).
usage: tools/hots/m3.sh run tools/hots/m3inspect.py <in.m3> [full]"""
import bpy, sys
import m3blender as M
ob = M.load(sys.argv[1])
FULL = len(sys.argv) > 2
def val(v):
    if isinstance(v, (str, int, float, bool)) or v is None: return v
    try: return tuple(round(x, 4) if isinstance(x, float) else x for x in v)
    except TypeError: return v
def dump(pg, pre='', depth=0):
    out = []
    for p in pg.bl_rna.properties:
        k = p.identifier
        if k in ('rna_type', 'name', 'bl_handle') or k.endswith('_header'): continue
        v = getattr(pg, k)
        if p.type == 'POINTER':
            if v is not None and depth < 2: out += dump(v, pre + k + '.', depth + 1)
        elif p.type == 'COLLECTION':
            out.append('%s%s: [%d]' % (pre, k, len(v)))
        else:
            out.append('%s%s = %r' % (pre, k, val(v)))
    return out
print('=== SUMMARY'); print(M.summary(ob))
for coll in ('m3_materialrefs', 'm3_materials_standard', 'm3_materiallayers', 'm3_particlesystems', 'm3_ribbons', 'm3_animation_groups', 'm3_animations'):
    c = getattr(ob, coll, None)
    if c is None: print('no', coll); continue
    for i, it in enumerate(c):
        print('=== %s[%d] %s' % (coll, i, it.name))
        for l in dump(it): print('  ', l)
print('=== ACTIONS')
for a in bpy.data.actions:
    print(a.name, tuple(a.frame_range))
    for fc in a.fcurves:
        if not fc.data_path.startswith('pose.bones') or FULL:
            print('    ', fc.data_path, fc.array_index, [(round(k.co[0]), round(k.co[1], 3)) for k in fc.keyframe_points][:8])
print('=== BONES', [(b.name, b.parent.name if b.parent else None) for b in ob.data.bones])
print('=== CHILDREN', [(c.name, c.type) for c in ob.children])
