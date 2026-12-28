"""Preview the mesh parts of a built effect .blend (particles are not shown).

tools/hots/m3.sh run tools/hots/m3preview_fx.py <fx.blend> <png_dir> <out_dir> <Group:frame> ...
<fx.blend>: saved by m3fx (FX(..., blend_dir=...)). <png_dir>: the texture PNGs, found by the bitmap's file name
(Storm_FX_X_Star.dds -> Storm_FX_X_Star.png or Star.png, case-insensitive).
Top-down-ish camera like the game; a cone marks the unit's forward (-Y); grey disc = 1-unit hero footprint.
"""
import bpy, sys, os, math
from mathutils import Vector

blend, png_dir, out = (os.path.abspath(p) for p in sys.argv[1:4])
shots = sys.argv[4:]
bpy.ops.wm.open_mainfile(filepath=blend)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
os.makedirs(out, exist_ok=True)

PNGS = {f.lower(): os.path.join(png_dir, f) for f in os.listdir(png_dir) if f.lower().endswith('.png')}


def find_png(bitmap):
    stem = os.path.basename(bitmap.replace('\\', '/'))[:-4].lower()
    for k in [stem] + [stem.split('_', i)[-1] for i in range(1, stem.count('_') + 1)]:
        if k + '.png' in PNGS:
            return PNGS[k + '.png']
    sys.exit('no PNG for ' + bitmap + ' in ' + png_dir)


# preview materials from the m3 material layers
lay_by_handle = {l.bl_handle: (i, l) for i, l in enumerate(arm.m3_materiallayers)}
mat_by_ref = {}
for ref in arm.m3_materialrefs:
    m = next(x for x in arm.m3_materials_standard if x.bl_handle == ref.mat_handle)
    i, lay = lay_by_handle[m.layer_diff]
    ai, _ = lay_by_handle[m.layer_alpha1]
    tex = find_png(lay.color_bitmap)
    bm = bpy.data.materials.new(ref.name); bm.use_nodes = True
    nt = bm.node_tree; nt.nodes.clear()
    img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(tex)
    img.extension = 'REPEAT' if lay.uv_wrap_x else 'CLIP'
    mapn = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    mapn.inputs['Scale'].default_value = (lay.uv_tiling[0], lay.uv_tiling[1], 1)
    nt.links.new(tc.outputs['UV'], mapn.inputs['Vector']); nt.links.new(mapn.outputs['Vector'], img.inputs['Vector'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.6
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.name = 'AlphaMul'
    outn = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(img.outputs['Color'], em.inputs['Color'])
    nt.links.new(img.outputs['Alpha'], mul.inputs[0]); mul.inputs[1].default_value = 1.0
    nt.links.new(mul.outputs[0], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], outn.inputs['Surface'])
    bm.blend_method = 'BLEND' if hasattr(bm, 'blend_method') else None
    mat_by_ref[ref.bl_handle] = (bm, 'm3_materiallayers[%d].color_multiply' % ai)
for o in arm.children:
    if o.type == 'MESH' and o.m3_mesh_batches:
        bm, _ = mat_by_ref[o.m3_mesh_batches[0].material.handle]
        o.data.materials.clear(); o.data.materials.append(bm)

# reference props: forward cone and a hero footprint
bpy.ops.mesh.primitive_cone_add(radius1=0.25, depth=0.8, location=(0, -0.9, 0.05), rotation=(math.pi / 2, 0, 0))
bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=0.02, location=(0, 0, 0))
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -0.01))
ground = bpy.context.object
gm = bpy.data.materials.new('ground'); gm.diffuse_color = (0.12, 0.13, 0.12, 1); ground.data.materials.append(gm)

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x = sc.render.resolution_y = 512
sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.color = (0.05, 0.05, 0.05)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
ext = max(arm.m3_bounds.right, 3.0)
cam.location = (0, -ext * 1.4, ext * 2.6)
cam.rotation_euler = (math.radians(28), 0, 0)
cam.data.lens = 30
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)

groups = {g.name: g for g in arm.m3_animation_groups}
arm.animation_data_create()
for shot in shots:
    gname, frame = shot.split(':'); frame = float(frame)
    act = groups[gname].animations[0].action
    arm.animation_data.action = act
    sc.frame_set(int(frame))
    for bm, path in mat_by_ref.values():
        fc = act.fcurves.find(path)
        bm.node_tree.nodes['AlphaMul'].inputs[1].default_value = fc.evaluate(frame) if fc else 1.0
    sc.render.filepath = os.path.join(out, '%s_%s_%03d.png' % (arm.name, gname, int(frame)))
    bpy.ops.render.render(write_still=True)
    print('RENDER', sc.render.filepath)
