"""Render transparent portrait shots of a hero model for UI images (Workbench, textured).

  tools/hots/m3.sh run tools/hots/m3portrait.py <in.blend|.m3> <out_dir> [--action NAME] [--frame 20] [--head BONE]
Writes bust.png (512x512, the input of texkit.hero_ui_set), wide.png (1024x384) and full.png (512x768).
--head defaults to the first bone whose name contains "head"; --action to the first action containing "idle" or
"stand". Objects without a material get a flat grey one so they still show up.
"""
import bpy, sys, os, math, argparse
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--action'); ap.add_argument('--frame', type=int, default=20); ap.add_argument('--head')
a = ap.parse_args(sys.argv[1:])
a.src, a.out = os.path.abspath(a.src), os.path.abspath(a.out)

if a.src.lower().endswith('.blend'):
    bpy.ops.wm.open_mainfile(filepath=a.src)
else:
    import m3blender as M
    M.load(a.src)
os.makedirs(a.out, exist_ok=True)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')


def pick(names, words):
    return next((n for n in names if any(w in n.lower() for w in words)), None)


act = a.action or pick([x.name for x in bpy.data.actions], ('idle', 'stand'))
if act:
    arm.animation_data_create(); arm.animation_data.action = bpy.data.actions[act]
sc = bpy.context.scene
sc.frame_set(a.frame)
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_specular_highlight = True
sh.show_cavity = True; sh.cavity_type = 'WORLD'
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.data.materials:
        m = bpy.data.materials.new('PreviewGrey'); m.diffuse_color = (0.6, 0.6, 0.65, 1); o.data.materials.append(m)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam); sc.camera = cam
hb = a.head or pick([b.name for b in arm.pose.bones], ('head',))
if not hb:
    sys.exit('no head bone found; pass --head')
head = arm.matrix_world @ arm.pose.bones[hb].head


def shot(name, target, dist, yaw, lens, res, pitch=0.0):
    cam.data.lens = lens
    d = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), math.sin(math.radians(pitch))))
    cam.location = target + d * dist
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(a.out, name + '.png')
    bpy.ops.render.render(write_still=True)


shot('bust', head + Vector((0, 0, -0.05)), 3.2, 20, 85, (512, 512), 4)
shot('wide', head + Vector((0, 0, -0.25)), 3.6, 25, 85, (1024, 384), 4)
shot('full', Vector((0, 0, head.z * 0.6)), 9.0, 25, 50, (512, 768), 6)
print('PORTRAITS', a.out, 'head bone', hb, 'action', act)
