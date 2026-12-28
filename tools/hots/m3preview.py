"""Render preview PNGs of a hero/unit model: m3.sh run tools/hots/m3preview.py <in.m3|.blend> <out_dir> <Group:frame> [...]
Each shot is rendered front (-Y) and side (+X) with the Workbench engine."""
import bpy, sys, os, math
from mathutils import Vector
import m3blender as M

src, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
shots = sys.argv[3:] or ['Stand:0']
if src.endswith('.blend'):
    bpy.ops.wm.open_mainfile(filepath=src); ob = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
else:
    ob = M.load(src)
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'OBJECT'
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.film_transparent = False
for c in ob.children:
    if c.type == 'MESH':
        c.color = (0.85, 0.75, 0.95, 1) if 'Sword' not in c.name else (0.2, 0.9, 1.0, 1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 4.2
groups = {g.name: g for g in ob.m3_animation_groups}

def set_anim(name):
    g = groups[name]
    act = g.animations[0].action
    ob.animation_data_create(); ob.animation_data.action = act
    return g

for shot in shots:
    name, f = shot.rsplit(':', 1)
    set_anim(name); sc.frame_set(int(f))
    for view, loc, rot in (('front', (0, -10, 1.5), (math.radians(90), 0, 0)), ('side', (10, 0, 1.5), (math.radians(90), 0, math.radians(90)))):
        cam.location = loc; cam.rotation_euler = rot
        sc.render.filepath = os.path.join(out, '%s_%s_%s.png' % (name.replace(' ', ''), f, view))
        bpy.ops.render.render(write_still=True)
print('RENDERED', out)
