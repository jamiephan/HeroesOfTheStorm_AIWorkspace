"""Build effect models (.m3) from scratch in headless Blender: bones, quads/arcs/spheres, particle systems,
lights and keyed animation groups. Import inside a script run by `tools/hots/m3.sh run` (PYTHONPATH has tools/hots).

    import m3fx
    fx = m3fx.FX('Storm_FX_MyHero_Hit', tex='Assets/Textures/Storm_FX_MyHero_%s.dds', out=effects_dir)
    fx.bone('Root'); fx.bone('Particle_Hit', (0, 0, 0.5), 'Root'); fx.build_bones()   # bones before anything bound to them
    fx.material('Flash', 'Star', emis=2.0)                      # texture key 'Star' -> tex % 'Star'
    p = fx.particles('Particle_Flash', 'Particle_Hit', 'Flash', emit_max=4, lifespan=0.25, size=(0.6, 1.6, 0.4))
    fx.burst('Birth', p, 1, 2)                                  # emit_count 0 -> 2 -> 0 at frame 1
    fx.groups([('Birth', 15, False)])                           # one-shot: Birth only; continuous: Birth, Stand (loop), Death
    fx.export(top=1.5)

Effect space: forward is -Y, up +Z, frames at 30 fps; bones point +Y with roll 0 so m3 local Z = up.
Full worked effects (arc swipe, impacts, shield, trail, ground sigil, tiered slam, vanish, cross slash): m3fx_recipes.py.
Only the m3 *format version numbers* are read from a game file (VERSION_REF) so the output matches what HotS loads.
"""
import bpy, os, math
from mathutils import Vector, Quaternion
import m3blender as M
from io_scene_m3studio import shared

VERSION_REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mods', 'heroes.stormmod/base.stormassets/assets/effects/storm_fx_alarak_base_charge_buff/storm_fx_alarak_base_charge_buff.m3')
DEG = math.pi / 180
_versions = None


def format_versions(ref_path=VERSION_REF):
    """m3_*_version numbers and m3_options of a game effect, read once (the loaded objects are removed again)"""
    global _versions
    if _versions is None:
        ref = M.load(ref_path)
        v = {p.identifier: getattr(ref, p.identifier) for p in ref.bl_rna.properties
             if p.identifier.startswith('m3_') and p.identifier.endswith('_version')}
        o = {}
        if hasattr(ref, 'm3_options'):
            o = {p.identifier: getattr(ref.m3_options, p.identifier) for p in ref.m3_options.bl_rna.properties
                 if p.identifier != 'rna_type' and not p.is_readonly}
        for ob in [ref] + list(ref.children):
            bpy.data.objects.remove(ob, do_unlink=True)
        _versions = (v, o)
    return _versions


def rgba(c, a):
    return (c[0], c[1], c[2], a)


def verify(paths):
    """re-import each exported .m3 and print its summary"""
    for p in paths:
        wipe()
        s = M.summary(M.load(p))
        print(os.path.basename(p), os.path.getsize(p), {k: s[k] for k in ('bones', 'meshes', 'verts', 'materials', 'particles', 'lights', 'anim_names')})
        print('    textures', [t.split('/')[-1] for t in s['textures']])
    wipe()


def wipe():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.actions, bpy.data.materials, bpy.data.images):
        for x in list(coll):
            coll.remove(x)


class FX:
    def __init__(self, name, tex='%s', out=None, blend_dir=None):
        """tex: pattern turning a material's texture key into the m3 bitmap path,
        e.g. 'Assets/Textures/Storm_FX_MyHero_%s.dds'. out: export dir (one <name>/<name>.m3 per effect)."""
        versions, options = format_versions()
        wipe()
        self.name, self.tex, self.out, self.blend_dir = name, tex, out, blend_dir
        data = bpy.data.armatures.new(name)
        self.arm = arm = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(arm)
        for k, v in versions.items():
            try: setattr(arm, k, v)
            except Exception: pass
        for k, v in options.items():
            try: setattr(arm.m3_options, k, v)
            except Exception: pass
        self.bones = []          # (name, head, parent)
        self.meshes = []         # (name, bone, verts, faces, uvs, matref)
        self.mats = {}
        self.acts = {}
        self.extent = 1.0

    # -------------------------------------------------------------- skeleton
    def bone(self, name, head=(0, 0, 0), parent=None):
        self.bones.append((name, Vector(head), parent))
        return name

    def build_bones(self):
        arm = self.arm
        bpy.context.view_layer.objects.active = arm
        arm.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        for name, head, parent in self.bones:
            eb = arm.data.edit_bones.new(name)
            eb.head = head; eb.tail = head + Vector((0, 0.1, 0)); eb.roll = 0
            if parent:
                eb.parent = arm.data.edit_bones[parent]
        bpy.ops.object.mode_set(mode='OBJECT')
        for b in arm.data.bones:
            b['bl_handle'] = shared.m3_handle_gen()
        for pb in arm.pose.bones:
            pb.m3_location_hex_id = ''
            pb.rotation_mode = 'QUATERNION'

    # -------------------------------------------------------------- materials
    def material(self, name, tex, blend='ALPHAB', emis=1.0, two_sided=False, wrap=True, soft=0.0, tiling=(1, 1)):
        arm = self.arm
        ref = shared.m3_item_add(arm.m3_materialrefs, name)
        mat = shared.m3_item_add(arm.m3_materials_standard, name)
        ref.mat_type = 'm3_materials_standard'; ref.mat_handle = mat.bl_handle
        mat.blend_mode = blend
        mat.unshaded = True
        mat.no_shadows_cast = True
        mat.no_shadows_receive = True
        mat.no_hittest = True
        mat.two_sided = two_sided
        mat.transparent_shadows = True
        mat.depth_blend_falloff = soft
        mat.priority = 8
        layers = {}
        slots = [('diff', 'RGB', 1.0), ('alpha1', 'A', 1.0)]
        if emis > 0:
            slots.insert(1, ('emis1', 'RGB', emis))
        for slot, ch, mult in slots:
            lay = shared.m3_item_add(arm.m3_materiallayers, name + '_' + slot)
            lay.color_type = 'BITMAP'
            lay.color_bitmap = self.tex % tex
            lay.color_channels = ch
            lay.color_multiply = mult
            lay.color_brightness = 1.0
            lay.uv_source = 'UV0'
            lay.uv_wrap_x = lay.uv_wrap_y = wrap
            lay.uv_tiling = tiling
            if slot == 'alpha1':
                lay.color_clamp = True
            setattr(mat, 'layer_' + slot, lay.bl_handle)
            layers[slot] = (len(arm.m3_materiallayers) - 1, lay.bl_handle)
        # store handles, not item references: Blender reallocates collections as they grow
        self.mats[name] = (str(ref.bl_handle), layers)
        return name

    def layer_path(self, mat, slot, field):
        idx = self.mats[mat][1][slot][0]
        return 'm3_materiallayers[%d].%s' % (idx, field)

    # -------------------------------------------------------------- geometry (built after bones exist)
    def mesh(self, name, bone, verts, faces, uvs, mat):
        self.meshes.append((name, bone, verts, faces, uvs, mat))
        for v in verts:
            self.extent = max(self.extent, Vector(v).length)

    def disc(self, name, bone, radius, z, mat):
        r = radius
        self.mesh(name, bone, [(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)], [(0, 1, 2, 3)],
                  [(0, 0), (1, 0), (1, 1), (0, 1)], mat)

    def arc(self, name, bone, r0, r1, a0, a1, z, mat, seg=28, tilt=0.0):
        """flat ring sector; angle 0 = forward (-Y), positive toward +X; u runs a0->a1, v runs r0->r1"""
        verts, uvs, faces = [], [], []
        for i in range(seg + 1):
            t = i / seg
            a = (a0 + (a1 - a0) * t) * DEG
            for j, r in enumerate((r0, r1)):
                verts.append((r * math.sin(a), -r * math.cos(a), z + tilt * r * math.sin(a)))
                uvs.append((t, j))
        for i in range(seg):
            a, b = 2 * i, 2 * (i + 1)
            faces.append((a, a + 1, b + 1, b))
        self.mesh(name, bone, verts, faces, uvs, mat)

    def sphere(self, name, bone, radius, center, mat, seg=28, rings=16):
        """lat-long sphere with a duplicated seam column so U runs 0..1 cleanly"""
        c = Vector(center)
        V, U, F = [], [], []
        for j in range(rings + 1):
            th = math.pi * j / rings                    # 0 = top
            for i in range(seg + 1):
                ph = 2 * math.pi * i / seg
                V.append(tuple(c + Vector((radius * math.sin(th) * math.cos(ph), radius * math.sin(th) * math.sin(ph), radius * math.cos(th)))))
                U.append((i / seg, 1 - j / rings))
        w = seg + 1
        for j in range(rings):
            for i in range(seg):
                a, b = j * w + i, j * w + i + 1
                F.append((a, a + w, b + w, b))
        self.mesh(name, bone, V, F, U, mat)

    def build_meshes(self):
        arm = self.arm
        for name, bone, verts, faces, uvs, mat in self.meshes:
            me = bpy.data.meshes.new(name)
            me.from_pydata([tuple(v) for v in verts], [], faces)
            me.update()
            uvl = me.uv_layers.new(name='UVMap')
            for poly in me.polygons:
                for li in poly.loop_indices:
                    uvl.data[li].uv = uvs[me.loops[li].vertex_index]
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            ob.parent = arm
            vg = ob.vertex_groups.new(name=bone)
            vg.add(list(range(len(verts))), 1.0, 'REPLACE')
            mod = ob.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
            b = shared.m3_item_add(ob.m3_mesh_batches)
            b.material.handle = self.mats[mat][0]

    # -------------------------------------------------------------- particles / lights
    def particles(self, name, bone, mat, **kw):
        arm = self.arm
        p = shared.m3_item_add(arm.m3_particlesystems, name)
        p.bone.handle = arm.pose.bones[bone].bl_handle
        p.material.handle = self.mats[mat][0]
        base = dict(particle_type='BILLBOARD', emit_type='RADIAL', emit_shape='POINT', emit_max=64, emit_rate=0.0, emit_count=0,
                    emit_speed=0.0, lifespan=0.5, mass=1.0, friction=1.0, drag=0.0, gravity=0.0,
                    color_init=(1, 1, 1, 1), color_mid=(1, 1, 1, 1), color_end=(1, 1, 1, 0),
                    color_anim_mid=0.5, alpha_anim_mid=0.5, size_anim_mid=0.5, rotation_anim_mid=0.5,
                    size=(0.5, 0.5, 0.5), rotation=(0, 0, 0), world_space=True, vertex_alpha=True,
                    relative=True, always_set=True, lod_reduce='NULL', lod_cut='NULL')
        base.update(kw)
        for k, v in base.items():
            setattr(p, k, v)
        return len(arm.m3_particlesystems) - 1

    def light(self, bone, color, far, near=None):
        arm = self.arm
        l = shared.m3_item_add(arm.m3_lights, 'Light')
        l.bone.handle = arm.pose.bones[bone].bl_handle
        l.shape = 'POINT'; l.color = color; l.intensity = 0.0
        l.attenuation_far = far; l.attenuation_near = near if near is not None else far * 0.4
        return len(arm.m3_lights) - 1

    # -------------------------------------------------------------- animation
    def act(self, group):
        if group not in self.acts:
            a = bpy.data.actions.new('%s_%s' % (self.name, group)); a.use_fake_user = True
            self.acts[group] = a
        return self.acts[group]

    def key(self, group, path, pts, index=0):
        a = self.act(group)
        fc = a.fcurves.find(path, index=index) or a.fcurves.new(path, index=index)
        for f, v in pts:
            kp = fc.keyframe_points.insert(f, v, options={'FAST'})
            kp.interpolation = 'LINEAR'

    def key_vec(self, group, path, pts, n):
        for i in range(n):
            self.key(group, path, [(f, v[i]) for f, v in pts], index=i)

    def emit(self, group, ps, pts, field='emit_rate'):
        self.key(group, 'm3_particlesystems[%d].%s' % (ps, field), pts)

    def burst(self, group, ps, frame, count):
        self.key(group, 'm3_particlesystems[%d].emit_count' % ps, [(0, 0), (frame - 1 if frame > 0 else 0, 0), (frame, count), (frame + 1, 0)])

    def alpha(self, group, mat, pts):
        self.key(group, self.layer_path(mat, 'alpha1', 'color_multiply'), pts)

    def bone_scale(self, group, bone, pts):
        pts = [(f, (s, s, s) if isinstance(s, (int, float)) else s) for f, s in pts]
        self.key_vec(group, 'pose.bones["%s"].scale' % bone, pts, 3)

    def bone_spin(self, group, bone, f0, f1, deg0, deg1, step=60.0):
        """rotation about Z, keyed in steps so quaternion interpolation can't take the short way round"""
        n = max(1, int(math.ceil(abs(deg1 - deg0) / step)))
        pts = []
        for i in range(n + 1):
            t = i / n
            q = Quaternion((0, 0, 1), (deg0 + (deg1 - deg0) * t) * DEG)
            pts.append((f0 + (f1 - f0) * t, tuple(q)))
        self.key_vec(group, 'pose.bones["%s"].rotation_quaternion' % bone, pts, 4)

    def light_key(self, group, li, pts):
        self.key(group, 'm3_lights[%d].intensity' % li, pts)

    def groups(self, spec):
        """spec: [(name, end_frame, loops)]"""
        arm = self.arm
        for name, end, loop in spec:
            g = shared.m3_item_add(arm.m3_animation_groups, name)
            g.frame_start, g.frame_end = 0, int(end)
            g.not_looping = not loop
            an = shared.m3_item_add(g.animations, 'full')
            an.action = self.act(name)
        arm.m3_animation_groups_index = 0
        arm.m3_animations_default = bpy.data.actions.new(self.name + '_DEFAULTS')

    # -------------------------------------------------------------- export
    def export(self, top=3.0):
        arm = self.arm
        self.build_meshes()
        e = self.extent
        bd = arm.m3_bounds
        bd.left, bd.back, bd.bottom = -e, -e, 0.0
        bd.right, bd.front, bd.top = e, e, max(top, 1.0)
        d = os.path.join(self.out, self.name)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, self.name + '.m3')
        M.export(arm, path, output_anims=True, cull_unused_bones=False)
        if self.blend_dir:
            os.makedirs(self.blend_dir, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(self.blend_dir, self.name + '.blend'), copy=True)
        print('EXPORTED', path)
        return path
