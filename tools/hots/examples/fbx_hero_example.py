"""WORKED EXAMPLE, adapt before use: converts one fan-made Unreal FBX (CAT rig, separate animation FBXs) into a HotS
hero .m3 with embedded animations. It was written for the custom hero Twilight; the bone prefix (P), file names,
the procedural sword mesh and the authored animation key lists are specific to that model.

What carries over to any FBX -> hero conversion (see hots-assets M3.md "Third-party FBX"):
  - un-parent from rig helpers, normalise scale/orientation to HEIGHT units, face -Y
  - fit meshes back onto the skeleton when the export moved them off the bind pose (Kabsch fit, mesh -> skeleton)
  - retarget animation-only FBXs whose rest pose is the idle pose (keys re-expressed against the real rest pose)
  - Ref_* attachment bones oriented like Blizzard's: head -> tail along +X, roll 0 (else attached FX tip 90 degrees)
  - author missing attack/spell/death clips as armature-space rotation keys over the idle pose
  - copy material/layer settings from a known-good hero (TPL = Alarak) instead of filling them in by hand

Run:  tools/hots/m3.sh run tools/hots/examples/fbx_hero_example.py <src_dir> <out.m3> [<out.blend>]
Preview: tools/hots/m3preview.py (Workbench shots per Group:frame), tools/hots/m3portrait.py (UI renders).
"""
import bpy, sys, os, math
import mathutils
from mathutils import Vector, Matrix, Quaternion
import m3blender as M
from io_scene_m3studio import shared

args = sys.argv[1:]
SRC, OUT = args[0], args[1]
BLEND = args[2] if len(args) > 2 else None
HEIGHT = 3.0
TEX = 'Assets/Textures/Storm_Hero_Twilight_'
TPL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'mods', 'heroes.stormmod/base.stormassets/assets/units/heroes/storm_hero_alarak_base/storm_hero_alarak_base.m3')
P = 'TwilightCAT'


def new_objects(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


# ---------------------------------------------------------------- template
tpl = M.load(TPL)

# ---------------------------------------------------------------- character
objs = new_objects(lambda: bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, 'Twilight_Character.FBX')))
arm = next(o for o in objs if o.type == 'ARMATURE')
cat = arm.parent
meshes = [o for o in objs if o.type == 'MESH' and o.parent == arm]

# The animation-only FBX files use the idle pose as their rest pose, so their keys can't be reused
# as-is. Retarget: copy each bone's world matrix onto the character rig frame by frame and key it.
for o in meshes:
    for m in o.modifiers:
        m.show_viewport = False
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'
char_order = sorted(arm.pose.bones, key=lambda pb: len(pb.parent_recursive))
actions = {}
for n in ['Idle', 'Walk', 'Run']:
    new = new_objects(lambda: bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, 'Animations', 'Twilight_%s.FBX' % n)))
    src_arm = next(o for o in new if o.type == 'ARMATURE')
    src_act = src_arm.animation_data.action
    act = bpy.data.actions.new('TW_' + n); act.use_fake_user = True
    f0, f1 = (int(x) for x in src_act.frame_range)
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        cinv = arm.matrix_world.inverted() @ src_arm.matrix_world
        for pb in char_order:
            pb.matrix = cinv @ src_arm.pose.bones[pb.name].matrix
            bpy.context.view_layer.update()
        for pb in arm.pose.bones:
            for path, val in (('location', pb.location), ('rotation_quaternion', pb.rotation_quaternion), ('scale', pb.scale)):
                dp = pb.path_from_id(path)
                for i in range(len(val)):
                    fc = act.fcurves.find(dp, index=i) or act.fcurves.new(dp, index=i, action_group=pb.name)
                    fc.keyframe_points.insert(f - f0, val[i], options={'FAST'})
    actions[n] = act
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
for pb in arm.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
for o in meshes:
    for m in o.modifiers:
        m.show_viewport = True
bpy.context.scene.frame_set(0)

# un-parent from the CAT helper, normalise orientation/scale/position
mw = arm.matrix_world.copy()
mesh_w = {o: o.matrix_world.copy() for o in meshes}
arm.parent = None
arm.matrix_world = mw
bpy.context.view_layer.update()
for o in meshes:
    o.matrix_world = mesh_w[o]
bpy.data.objects.remove(cat, do_unlink=True)

def bone_w(name):
    return arm.matrix_world @ arm.data.bones[name].head_local

# The FBX places the meshes away from their bind pose (CAT rig export quirk). Fit mesh->skeleton:
# pair each bone's mid-point with the centroid of the vertices weighted > 0.5 to it, Kabsch, snap to 90 deg.
import numpy as np
A, B = [], []
for o in meshes:
    names = {g.index: g.name for g in o.vertex_groups}
    acc = {}
    for v in o.data.vertices:
        for g in v.groups:
            if g.weight > 0.5 and names[g.group] in arm.data.bones:
                acc.setdefault(names[g.group], []).append(o.matrix_world @ v.co)
    for n, vs in acc.items():
        if len(vs) >= 8:
            bn = arm.data.bones[n]
            A.append(tuple(sum(vs, Vector()) / len(vs))); B.append(tuple(arm.matrix_world @ ((bn.head_local + bn.tail_local) / 2)))
A, B = np.array(A), np.array(B)
ca, cb = A.mean(0), B.mean(0)
U, S_, Vt = np.linalg.svd((A - ca).T @ (B - cb))
Rm = (Vt.T @ U.T)
Rm = np.round(Rm)                                   # snap to an axis permutation
sc = np.sqrt(((B - cb) ** 2).sum() / ((A - ca) ** 2).sum())
sc = 1.0 if abs(sc - 1) < 0.1 else sc
t = cb - sc * Rm @ ca
fix = Matrix([[*(sc * Rm[i]), t[i]] for i in range(3)] + [[0, 0, 0, 1]])
resid = np.abs((sc * (Rm @ A.T)).T + t - B).mean()
print('ALIGN pairs %d scale %.3f residual %.3f rot %s' % (len(A), sc, resid, Rm.tolist()))
for o in meshes:
    o.matrix_world = fix @ o.matrix_world
bpy.context.view_layer.update()

up = (bone_w(P + 'Head') - bone_w(P + 'Pelvis')).normalized()
q1 = up.rotation_difference(Vector((0, 0, 1)))
fwd = q1 @ (bone_w(P + 'LLegFinger1') - bone_w(P + 'LLegAnkle'))
fwd.z = 0
q2 = fwd.normalized().rotation_difference(Vector((0, -1, 0)))
C = (q2 @ q1).to_matrix().to_4x4()
tmp = C @ arm.matrix_world
pts = [C @ o.matrix_world @ Vector(b) for o in meshes for b in o.bound_box]
h = max(p.z for p in pts) - min(p.z for p in pts)
s = HEIGHT / h
off = Vector((-(max(p.x for p in pts) + min(p.x for p in pts)) / 2, -(max(p.y for p in pts) + min(p.y for p in pts)) / 2, -min(p.z for p in pts)))
F = Matrix.Diagonal((s, s, s, 1)) @ Matrix.Translation(off) @ C
for o in [arm] + meshes:
    o.matrix_world = F @ o.matrix_world
bpy.context.view_layer.update()
for o in bpy.context.view_layer.objects:
    o.select_set(o in [arm] + meshes)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
k = mw.to_scale()[0] * s
for a in actions.values():
    for fc in a.fcurves:
        if fc.data_path.endswith('.location'):
            for kp in fc.keyframe_points:
                kp.co.y *= k; kp.handle_left.y *= k; kp.handle_right.y *= k
print('NORMALISE height %.3f -> %.2f, bone-loc scale %.5f' % (h, HEIGHT, k))

# ---------------------------------------------------------------- edit bones: Ref_ attachment bones
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
def ebh(n): return eb[P + n].head.copy()
# CAT 'L' bones are her right side (-X)
palm, idx, thumb = ebh('LArmPalm'), ebh('LArmIndex1'), ebh('LArmThumb1')
a_dir = (idx - palm).normalized()
d = thumb - palm; d = (d - d.dot(a_dir) * a_dir).normalized()   # blade direction (thumb side of the fist)
grip = palm + (idx - palm) * 0.55
SWORD = dict(grip=grip.copy(), d=d.copy(), a=a_dir.copy())
top = max(v.co.z for o in meshes for v in o.data.vertices)
refs = {
    'Ref_Origin': (Vector((0, 0, 0)), None), 'Ref_Overhead': (Vector((0, 0, top + 0.6)), None),
    'Ref_Center': (ebh('Spine3'), 'Spine3'), 'Ref_Target': (ebh('Spine3'), 'Spine3'), 'Ref_Chest': (ebh('Spine4'), 'Spine4'),
    'Ref_Shield': (ebh('Spine3'), 'Spine3'), 'Ref_Back': (ebh('Spine4') + Vector((0, 0.15, 0)), 'Spine4'),
    'Ref_Head': (ebh('Head'), 'Head'), 'Ref_Face': (ebh('Head') + Vector((0, -0.15, 0.1)), 'Head'),
    'Ref_Hand Right': (palm, 'LArmPalm'), 'Ref_Hand Left': (ebh('RArmPalm'), 'RArmPalm'),
    'Ref_Weapon Right': (grip + d * 0.65, 'LArmPalm'), 'Ref_Weapon Left': (ebh('RArmPalm'), 'RArmPalm'),
    'Ref_Foot Right': (ebh('LLegAnkle'), 'LLegAnkle'), 'Ref_Foot Left': (ebh('RLegAnkle'), 'RLegAnkle'),
}
for name, (head, parent) in refs.items():
    b = eb.new(name)
    # Blizzard's Ref_ bones point along +X with roll 0 (bone Y = world +X, bone Z = world up); attached
    # effects take this frame, so a Ref bone pointing up tips every effect onto its side.
    b.head = head; b.tail = head + Vector((0.1, 0, 0)); b.roll = 0
    if parent:
        b.parent = eb[P + parent]
bpy.ops.object.mode_set(mode='OBJECT')

# ---------------------------------------------------------------- sword mesh, skinned to the right palm
def sword_mesh():
    g, d, a = SWORD['grip'], SWORD['d'], SWORD['a']
    n = d.cross(a).normalized()
    verts, faces, uvs = [], [], []
    def box(c0, c1, w0, w1, t, u0, u1):           # prism from c0 to c1 along d, width along a, thickness along n
        i = len(verts)
        for c, w in ((c0, w0), (c1, w1)):
            for sa, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                verts.append(c + a * (sa * w) + n * (sn * t))
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)):
            faces.append(tuple(i + x for x in f))
        return i
    # blade (tapered, with tip), guard, grip, pommel
    L = 1.15
    box(g + d * 0.06, g + d * (L - 0.18), 0.055, 0.05, 0.012, 0, 1)
    i = len(verts)
    base = g + d * (L - 0.18)
    verts.extend([base - a * 0.05 - n * 0.012, base + a * 0.05 - n * 0.012, base + a * 0.05 + n * 0.012, base - a * 0.05 + n * 0.012, g + d * L])
    faces.extend([(i, i + 1, i + 4), (i + 1, i + 2, i + 4), (i + 2, i + 3, i + 4), (i + 3, i, i + 4)])
    box(g + d * 0.02, g + d * 0.07, 0.16, 0.16, 0.03, 0, 1)        # guard
    box(g - d * 0.20, g + d * 0.02, 0.022, 0.022, 0.022, 0, 1)      # grip
    box(g - d * 0.26, g - d * 0.20, 0.035, 0.035, 0.035, 0, 1)      # pommel
    me = bpy.data.meshes.new('Twilight_Sword')
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:                       # u: across the width, v: along the blade
        for li in poly.loop_indices:
            p = me.vertices[me.loops[li].vertex_index].co - g
            uv.data[li].uv = (0.5 + p.dot(a) / 0.34, 0.02 + (p.dot(d) + 0.26) / (L + 0.26) * 0.96)
    ob = bpy.data.objects.new('Twilight_Sword', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = arm
    vg = ob.vertex_groups.new(name=P + 'LArmPalm')
    vg.add(list(range(len(verts))), 1.0, 'REPLACE')
    mod = ob.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
    return ob
sword = sword_mesh()

# ---------------------------------------------------------------- m3 data copied from the template
def copy_pg(src, dst):
    for p in src.bl_rna.properties:
        k = p.identifier
        if k == 'rna_type':
            continue
        if p.type == 'COLLECTION':
            dc = getattr(dst, k); dc.clear()
            for it in getattr(src, k):
                copy_pg(it, dc.add())
        elif p.type == 'POINTER':
            v = getattr(src, k)
            if isinstance(v, bpy.types.PropertyGroup):
                copy_pg(v, getattr(dst, k))
            elif not p.is_readonly:
                try: setattr(dst, k, v)
                except Exception: pass
        elif not p.is_readonly:
            try: setattr(dst, k, getattr(src, k))
            except Exception: pass

for p in tpl.bl_rna.properties:
    if p.identifier.startswith('m3_') and p.identifier.endswith('_version'):
        try: setattr(arm, p.identifier, getattr(tpl, p.identifier))
        except Exception: pass
copy_pg(tpl.m3_options, arm.m3_options) if hasattr(tpl, 'm3_options') else None

tmat = tpl.m3_materials_standard[0]
tlayers = {l.bl_handle: l for l in tpl.m3_materiallayers}

def make_material(name, bitmaps):
    ref = shared.m3_item_add(arm.m3_materialrefs, name)
    mat = shared.m3_item_add(arm.m3_materials_standard, name)
    h = mat.bl_handle
    copy_pg(tmat, mat); mat.bl_handle = h; mat['name'] = name
    ref.mat_type = 'm3_materials_standard'; ref.mat_handle = h
    cache = {}
    for p in mat.bl_rna.properties:
        k = p.identifier
        if not k.startswith('layer_'):
            continue
        slot = k[6:]
        th = getattr(tmat, k)
        if not th or slot not in bitmaps or bitmaps[slot] is None:
            setattr(mat, k, '')
            continue
        bmp = bitmaps[slot]
        if bmp not in cache:
            lay = shared.m3_item_add(arm.m3_materiallayers, name + '_' + slot)
            lh = lay.bl_handle
            copy_pg(tlayers[th], lay); lay.bl_handle = lh; lay['name'] = name + '_' + slot
            lay.color_bitmap = bmp
            cache[bmp] = lh
        setattr(mat, k, cache[bmp])
    return ref

body = make_material('Storm_Hero_Twilight_Base', {
    'diff': TEX + 'Base_Diff.dds', 'spec': TEX + 'Base_Spec.dds', 'gloss': TEX + 'Base_Spec.dds',
    'envi': 'Assets/Textures/Storm_BlurredCube_Generic.dds', 'envi_mask': TEX + 'Base_Spec.dds', 'norm': TEX + 'Base_Norm.dds'})
blade = make_material('Storm_Hero_Twilight_Blade', {
    'diff': TEX + 'Blade_Diff.dds', 'spec': TEX + 'Blade_Spec.dds', 'gloss': TEX + 'Blade_Spec.dds', 'emis1': TEX + 'Blade_Emis.dds',
    'envi': 'Assets/Textures/Storm_BlurredCube_Generic.dds', 'envi_mask': TEX + 'Blade_Spec.dds'})

for o in meshes + [sword]:
    o.m3_mesh_batches.clear()
    b = shared.m3_item_add(o.m3_mesh_batches)
    b.material.handle = (blade if o is sword else body).bl_handle

# bone ids (m3studio creates these lazily via the UI; seed them here)
for pb in arm.pose.bones:
    if not arm.data.bones[pb.name].get('bl_handle'):
        arm.data.bones[pb.name]['bl_handle'] = shared.m3_handle_gen()
for pb in arm.pose.bones:
    pb.m3_location_hex_id = ''

for name in refs:
    pt = shared.m3_item_add(arm.m3_attachmentpoints, name)
    pt.bone.handle = arm.pose.bones[name].bl_handle

# ---------------------------------------------------------------- animations
for pb in arm.pose.bones:
    pb.rotation_mode = 'QUATERNION'
order = sorted(arm.pose.bones, key=lambda pb: len(pb.parent_recursive))

def eval_action(act, f):
    vals = {}
    for pb in arm.pose.bones:
        loc = [0.0] * 3; rot = [1.0, 0, 0, 0]; scl = [1.0] * 3
        for i in range(3):
            fc = act.fcurves.find(pb.path_from_id('location'), index=i)
            if fc: loc[i] = fc.evaluate(f)
            fc = act.fcurves.find(pb.path_from_id('scale'), index=i)
            if fc: scl[i] = fc.evaluate(f)
        for i in range(4):
            fc = act.fcurves.find(pb.path_from_id('rotation_quaternion'), index=i)
            if fc: rot[i] = fc.evaluate(f)
        vals[pb.name] = (Vector(loc), Quaternion(rot).normalized(), Vector(scl))
    return vals

def set_pose(vals):
    for pb in arm.pose.bones:
        pb.location, pb.rotation_quaternion, pb.scale = vals[pb.name]
    bpy.context.view_layer.update()

def key_pose(act, f):
    for pb in arm.pose.bones:
        for path, val in (('location', pb.location), ('rotation_quaternion', pb.rotation_quaternion), ('scale', pb.scale)):
            for i in range(len(val)):
                dp = pb.path_from_id(path)
                fc = act.fcurves.find(dp, index=i) or act.fcurves.new(dp, index=i, action_group=pb.name)
                fc.keyframe_points.insert(f, val[i], options={'FAST'})

R_ = {'x': Vector((1, 0, 0)), 'y': Vector((0, 1, 0)), 'z': Vector((0, 0, 1))}

def pose_from(base, deltas):
    """deltas: {bone: [(axis, degrees), ...] or 'loc': Vector} applied in armature space, parents first."""
    set_pose(base)
    for pb in order:
        n = pb.name[len(P):] if pb.name.startswith(P) else pb.name
        n = {'L': 'R', 'R': 'L'}[n[0]] + n[1:] if n[:4] in ('RArm', 'LArm') else n   # deltas are written as her R/L
        if n not in deltas:
            continue
        spec = deltas[n]
        m = pb.matrix.copy()
        q = Quaternion()
        pivot = m.translation.copy()
        for item in spec:
            if item[0] == 'loc':
                m = Matrix.Translation(item[1]) @ m
            elif item[0] == 'pivot':
                pivot = item[1]
            else:
                q = Quaternion(R_[item[0]], math.radians(item[1])) @ q
        m = Matrix.Translation(pivot) @ q.to_matrix().to_4x4() @ Matrix.Translation(-pivot) @ m
        pb.matrix = m
        bpy.context.view_layer.update()

def make_anim(name, keys, base_frame=0):
    act = bpy.data.actions.new('TW_' + name); act.use_fake_user = True
    base = eval_action(actions['Idle'], base_frame)
    for f, deltas in keys:
        pose_from(base, deltas)
        key_pose(act, f)
    set_pose(base)
    return act

arm.animation_data_create(); arm.animation_data.action = None

RA = ['RArm1'];
attack = [(0, {}),
          (7, {'Spine2': [('z', -30)], 'RArm1': [('y', 95), ('z', -35)], 'RArm21': [('x', -40)]}),
          (11, {'Spine2': [('z', 25)], 'RArm1': [('y', 80), ('z', 70)], 'RArm21': [('x', -10)]}),
          (14, {'Spine2': [('z', 35)], 'RArm1': [('y', 70), ('z', 110)]}),
          (24, {})]
spell = [(0, {}),
         (6, {'Pelvis': [('loc', Vector((0, 0, -0.08)))], 'Spine2': [('z', -45)], 'RArm1': [('y', 100), ('z', -50)]}),
         (10, {'Pelvis': [('loc', Vector((0, 0, -0.12)))], 'Spine2': [('z', 30)], 'RArm1': [('y', 85), ('z', 90)]}),
         (13, {'Pelvis': [('loc', Vector((0, 0, -0.12)))], 'Spine2': [('z', 50)], 'RArm1': [('y', 75), ('z', 135)]}),
         (22, {})]
dash = [(0, {'Pelvis': [('loc', Vector((0, 0, -0.15)))], 'Spine1': [('x', 30)], 'RArm1': [('x', 45), ('y', 30)], 'LArm1': [('x', 45), ('y', -30)]}),
        (12, {'Pelvis': [('loc', Vector((0, 0, -0.18)))], 'Spine1': [('x', 35)], 'RArm1': [('x', 55), ('y', 35)], 'LArm1': [('x', 50), ('y', -35)]})]
channel = [(0, {'Spine2': [('x', -12)], 'RArm1': [('x', -150), ('y', 20)], 'RArm21': [('x', -30)], 'LArm1': [('x', -140), ('y', -25)], 'LArm21': [('x', -30)]}),
           (15, {'Spine2': [('x', -15)], 'Pelvis': [('loc', Vector((0, 0, -0.04)))], 'RArm1': [('x', -155), ('y', 20)], 'RArm21': [('x', -30)], 'LArm1': [('x', -145), ('y', -25)], 'LArm21': [('x', -30)]}),
           (30, {'Spine2': [('x', -12)], 'RArm1': [('x', -150), ('y', 20)], 'RArm21': [('x', -30)], 'LArm1': [('x', -140), ('y', -25)], 'LArm21': [('x', -30)]})]
slam = [(0, channel[0][1]),
        (5, {'Pelvis': [('loc', Vector((0, 0, -0.25)))], 'Spine1': [('x', 40)], 'RArm1': [('x', -40), ('y', 15)], 'LArm1': [('x', -35), ('y', -15)]}),
        (16, {'Pelvis': [('loc', Vector((0, 0, -0.25)))], 'Spine1': [('x', 40)], 'RArm1': [('x', -40), ('y', 15)], 'LArm1': [('x', -35), ('y', -15)]}),
        (28, {})]
death = [(0, {}),
         (10, {'Pelvis': [('pivot', Vector((0, 0.3, 0))), ('x', -50), ('loc', Vector((0, 0, -0.3)))], 'Spine2': [('x', 15)], 'RArm1': [('x', -60)], 'LArm1': [('x', -60)]}),
         (20, {'Pelvis': [('pivot', Vector((0, 0.5, 0))), ('x', -88), ('loc', Vector((0, 0, -0.75)))], 'RArm1': [('y', 70)], 'LArm1': [('y', -70)]}),
         (60, {'Pelvis': [('pivot', Vector((0, 0.5, 0))), ('x', -88), ('loc', Vector((0, 0, -0.75)))], 'RArm1': [('y', 70)], 'LArm1': [('y', -70)]})]
custom = {'Attack': attack, 'Spell': spell, 'Spell B': dash, 'Spell Channel': channel, 'Spell C': slam, 'Death': death}
made = {n: make_anim(n, k) for n, k in custom.items()}

# walk speed estimate: planted-foot travel in the run cycle
run = actions['Run']; f0, f1 = run.frame_range
ys = []
for f in range(int(f0), int(f1) + 1):
    set_pose(eval_action(run, f)); ys.append(arm.pose.bones[P + 'LLegAnkle'].head.y)
speed = (max(ys) - min(ys)) * 2 / ((f1 - f0) / 30.0)
print('RUN stride speed %.2f u/s' % speed)

groups = [  # name, action, start, end, loops, movement speed
    ('Stand', actions['Idle'], *actions['Idle'].frame_range, True, 0),
    ('Walk', run, f0, f1, True, speed * 100),
    ('Stand Work', actions['Walk'], *actions['Walk'].frame_range, True, 0),
] + [(n, a, 0, custom[n][-1][0], n in ('Spell Channel', 'Spell B'), 0) for n, a in made.items()]
for name, act, fs, fe, loop, spd in groups:
    g = shared.m3_item_add(arm.m3_animation_groups, name)
    g.frame_start, g.frame_end = int(fs), int(fe)
    g.not_looping = not loop
    g.movement_speed = spd
    an = shared.m3_item_add(g.animations, 'full')
    an.action = act
arm.m3_animation_groups_index = 0
if not arm.m3_animations_default:
    arm.m3_animations_default = bpy.data.actions.new(arm.name + '_DEFAULTS')

# bounds
pts = [v.co for o in meshes + [sword] for v in o.data.vertices]
bd = arm.m3_bounds
bd.left, bd.back, bd.bottom = (min(p[i] for p in pts) for i in range(3))
bd.right, bd.front, bd.top = (max(p[i] for p in pts) for i in range(3))

# drop the template model
for o in [tpl] + list(tpl.children):
    bpy.data.objects.remove(o, do_unlink=True)
arm.name = 'Storm_Hero_Twilight'

os.makedirs(os.path.dirname(OUT), exist_ok=True)
M.export(arm, OUT, output_anims=True, cull_unused_bones=False)
if BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('EXPORTED', OUT)
print(M.summary(M.load(OUT)))
