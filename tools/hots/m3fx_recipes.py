"""Ready-made effect recipes built with m3fx: the full kit made for the custom hero Twilight, parameterised
by hero name and palette. Use them as a starting kit or as worked examples of each effect type.

    import m3fx_recipes as R          # inside `tools/hots/m3.sh run <script>`
    R.configure('MyHero', effects_dir, blend_dir=None, palette={'pink': (1, .6, .2)})
    paths = R.build_kit()             # 12 effects -> <effects_dir>/Storm_FX_MyHero_Base_<Suffix>/<...>.m3
    m3fx.verify(paths)

Textures: texture keys (ArcTrail, Star, Mote, Ring, Sigil, Shell, Smoke, Slash, Crescent, Streak) resolve to
Assets/Textures/Storm_FX_<Hero>_<Key>.dds, which texkit.fx_texture_set() produces.
Actor wiring for each model type (one-shot vs continuous, At Caster/At Target, aiming): hots-modding ACTORS.md.
"""
import math
from m3fx import FX, rgba, DEG

PALETTE = dict(white=(1.0, 0.97, 1.0), pink=(1.0, 0.55, 0.92), violet=(0.70, 0.45, 1.0), indigo=(0.35, 0.22, 0.85),
               light=(0.70, 0.40, 1.0))
_cfg = dict(hero='Hero', out='.', blend_dir=None)
C_WHITE, C_PINK, C_VIOLET, C_INDIGO, L_VIOLET = (PALETTE[k] for k in ('white', 'pink', 'violet', 'indigo', 'light'))


def configure(hero, out, blend_dir=None, palette=None):
    """palette keys: white, pink, violet, indigo (particle colour stops, hot -> cool) and light (point lights)"""
    global C_WHITE, C_PINK, C_VIOLET, C_INDIGO, L_VIOLET
    _cfg.update(hero=hero, out=out, blend_dir=blend_dir)
    pal = dict(PALETTE, **(palette or {}))
    C_WHITE, C_PINK, C_VIOLET, C_INDIGO, L_VIOLET = (pal[k] for k in ('white', 'pink', 'violet', 'indigo', 'light'))


def _fx(suffix):
    h = _cfg['hero']
    return FX('Storm_FX_%s_Base_%s' % (h, suffix), tex='Assets/Textures/Storm_FX_%s_%%s.dds' % h,
              out=_cfg['out'], blend_dir=_cfg['blend_dir'])


# =================================================================== arc swipe (cone attack cast, aimed by the actor at the target point)
def swipe_cast(name='Swipe_Cast', reach=3.3, z=0.9):
    fx = _fx(name)
    fx.bone('Root')
    fx.bone('Sweep', (0, 0, 0), 'Root')
    fx.bone('Particle_Edge', (0, -reach * 0.85, z), 'Sweep')
    fx.bone('Light_Omni', (0, -reach * 0.5, z), 'Root')
    fx.build_bones()
    fx.material('Trail', 'ArcTrail', emis=1.6, two_sided=True, wrap=False)
    fx.material('Spark', 'Star', emis=2.0, soft=0.2)
    fx.material('Mote', 'Mote', emis=1.2, soft=0.2)
    # leading edge at angle 0 (forward); the trail stretches 110 degrees behind it
    fx.arc('Mesh_Trail', 'Sweep', 0.55, reach, -110, 0, z, 'Trail', tilt=0.08)
    sp = fx.particles('Particle_EdgeStars', 'Particle_Edge', 'Spark', emit_max=48, lifespan=0.35, lifespan_random=0.55, lifespan_randomize=True,
                      emit_speed=1.2, emit_speed_random=2.6, emit_speed_randomize=True, drag=3.0,
                      size=(0.42, 0.3, 0.0), size2=(0.25, 0.18, 0.0), size_randomize=True,
                      rotation=(0, 3.0, 6.0), rotation2=(1.5, -2.0, -4.0), rotation_randomize=True,
                      color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0))
    mo = fx.particles('Particle_EdgeMotes', 'Particle_Edge', 'Mote', emit_max=40, lifespan=0.45, emit_type='ZAXIS', emit_speed=0.8, drag=1.0,
                      emit_shape='SPHERE', emit_shape_radius=0.35,
                      size=(0.7, 0.5, 0.2), color_init=rgba(C_PINK, 0.9), color_mid=rgba(C_VIOLET, 0.7), color_end=rgba(C_INDIGO, 0))
    li = fx.light('Light_Omni', L_VIOLET, reach * 1.6)
    # 0-5: sweep from her right (-70) across to her left (+70); trail fades by frame 14
    fx.bone_spin('Birth', 'Sweep', 0, 5, -70, 70, step=35)
    fx.bone_spin('Birth', 'Sweep', 6, 14, 72, 80, step=35)
    fx.bone_scale('Birth', 'Sweep', [(0, 0.85), (4, 1.0), (14, 1.06)])
    fx.alpha('Birth', 'Trail', [(0, 0.0), (1, 1.0), (6, 1.0), (14, 0.0), (24, 0.0)])
    fx.emit('Birth', sp, [(0, 0), (1, 160), (5, 160), (6, 0), (24, 0)])
    fx.emit('Birth', mo, [(0, 0), (1, 90), (5, 90), (6, 0), (24, 0)])
    fx.light_key('Birth', li, [(0, 0), (2, 1.6), (8, 0.4), (14, 0), (24, 0)])
    fx.groups([('Birth', 24, False)])
    return fx.export(2.0)


# =================================================================== hit impact (on the target)
def hit_impact(name, scale=1.0, shards=12, moon=True):
    fx = _fx(name)
    fx.bone('Root')
    fx.bone('Particle_Hit', (0, 0, 0), 'Root')
    fx.bone('Light_Omni', (0, 0, 0.3), 'Root')
    fx.build_bones()
    fx.material('Flash', 'Star', emis=2.2, soft=0.15)
    fx.material('Moon', 'Crescent', emis=1.8, soft=0.15)
    fx.material('Shard', 'Streak', emis=2.0)
    s = scale
    fl = fx.particles('Particle_Flash', 'Particle_Hit', 'Flash', emit_max=2, lifespan=0.22,
                      size=(0.6 * s, 1.7 * s, 0.4 * s), rotation=(0, 0.6, 0.9), rotation2=(0.8, 1.4, 1.7), rotation_randomize=True,
                      color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0), size_anim_mid=0.3)
    sh = fx.particles('Particle_Shards', 'Particle_Hit', 'Shard', particle_type='TAIL', tail_type='CLAMP', instance_tail=0.5 * s,
                      emit_max=shards + 4, lifespan=0.25, lifespan_random=0.4, lifespan_randomize=True,
                      emit_speed=7.0 * s, emit_speed_random=11.0 * s, emit_speed_randomize=True, drag=4.0,
                      size=(0.16 * s, 0.12 * s, 0.0), color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0))
    li = fx.light('Light_Omni', L_VIOLET, 3.0 * s)
    fx.burst('Birth', fl, 1, 1)
    fx.burst('Birth', sh, 1, shards)
    if moon:
        mo = fx.particles('Particle_Moon', 'Particle_Hit', 'Moon', emit_max=2, lifespan=0.35,
                          size=(0.5 * s, 1.3 * s, 1.5 * s), rotation=(0, 0.25, 0.4), rotation2=(6.2, 6.45, 6.6), rotation_randomize=True,
                          color_init=rgba(C_PINK, 1), color_mid=rgba(C_VIOLET, 0.9), color_end=rgba(C_INDIGO, 0), size_anim_mid=0.25)
        fx.burst('Birth', mo, 1, 1)
    fx.light_key('Birth', li, [(0, 0), (1, 1.2 * s), (6, 0), (15, 0)])
    fx.groups([('Birth', 15, False)])
    return fx.export(1.5)


# =================================================================== bubble shield (continuous, on the caster)
def veil_shield(name='Veil_Shield', r=1.35, cz=1.35):
    fx = _fx(name)
    fx.bone('Root')
    fx.bone('Mesh_Shell', (0, 0, cz), 'Root')
    fx.bone('Mesh_Base', (0, 0, 0), 'Root')
    fx.bone('Orbit', (0, 0, cz), 'Root')
    fx.bone('Particle_OrbitA', (r * 1.05, 0, cz + 0.25), 'Orbit')
    fx.bone('Particle_OrbitB', (-r * 1.05, 0, cz - 0.35), 'Orbit')
    fx.build_bones()
    fx.material('Shell', 'Shell', emis=1.3, two_sided=True, tiling=(3, 2), soft=0.3)
    fx.material('Base', 'Sigil', emis=1.0, wrap=False)
    fx.material('Mote', 'Mote', emis=1.4, soft=0.2)
    fx.material('Spark', 'Star', emis=2.0, soft=0.2)
    fx.sphere('Mesh_Shell', 'Mesh_Shell', r, (0, 0, cz), 'Shell')
    fx.disc('Mesh_Base', 'Mesh_Base', r * 0.95, 0.06, 'Base')
    ps = []
    for b in ('Particle_OrbitA', 'Particle_OrbitB'):
        ps.append(fx.particles(b + '_Motes', b, 'Mote', emit_max=40, lifespan=0.55, size=(0.55, 0.4, 0.05),
                               color_init=rgba(C_PINK, 0.9), color_mid=rgba(C_VIOLET, 0.7), color_end=rgba(C_INDIGO, 0)))
        ps.append(fx.particles(b + '_Stars', b, 'Spark', emit_max=16, lifespan=0.4, size=(0.3, 0.22, 0.0),
                               rotation=(0, 2, 4), color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0)))
    uvp = fx.layer_path('Shell', 'diff', 'uv_offset'); uve = fx.layer_path('Shell', 'emis1', 'uv_offset')
    # Birth: pop in
    fx.bone_scale('Birth', 'Mesh_Shell', [(0, 0.3), (5, 1.12), (8, 1.0)])
    fx.bone_scale('Birth', 'Mesh_Base', [(0, 1.5), (8, 1.0)])
    fx.alpha('Birth', 'Shell', [(0, 0.0), (4, 1.0), (8, 0.6)])
    fx.alpha('Birth', 'Base', [(0, 0.0), (8, 0.7)])
    fx.bone_spin('Birth', 'Orbit', 0, 8, 0, 64)
    for p in ps:
        fx.emit('Birth', p, [(0, 0), (8, 0 if p % 2 else 0)])
    # Stand: slow scroll, breathing alpha, orbiting sparkles (90 frames loop)
    fx.bone_scale('Stand', 'Mesh_Shell', [(0, 1.0), (45, 1.03), (90, 1.0)])
    fx.alpha('Stand', 'Shell', [(0, 0.6), (45, 0.42), (90, 0.6)])
    fx.alpha('Stand', 'Base', [(0, 0.7), (45, 0.5), (90, 0.7)])
    fx.bone_spin('Stand', 'Mesh_Base', 0, 90, 0, -60)
    fx.bone_spin('Stand', 'Orbit', 0, 90, 64, 64 + 720)
    fx.key_vec('Stand', uvp, [(0, (0, 0)), (90, (0, 1))], 2)
    fx.key_vec('Stand', uve, [(0, (0, 0)), (90, (0, 1))], 2)
    for p in ps:
        fx.emit('Stand', p, [(0, 18 if p % 2 else 45), (90, 18 if p % 2 else 45)])
    # Death: swell and fade
    fx.bone_scale('Death', 'Mesh_Shell', [(0, 1.0), (8, 1.35)])
    fx.alpha('Death', 'Shell', [(0, 0.8), (8, 0.0), (15, 0.0)])
    fx.alpha('Death', 'Base', [(0, 0.7), (8, 0.0), (15, 0.0)])
    for p in ps:
        fx.emit('Death', p, [(0, 0), (15, 0)])
    fx.groups([('Birth', 8, False), ('Stand', 90, True), ('Death', 15, False)])
    return fx.export(cz + r)


# =================================================================== body trail (continuous, during a dash)
def dusk_trail(name='DuskStep_Trail'):
    fx = _fx(name)
    fx.bone('Root')
    fx.bone('Particle_Body', (0, 0, 1.2), 'Root')
    fx.bone('Particle_Feet', (0, 0, 0.1), 'Root')
    fx.build_bones()
    fx.material('Smoke', 'Smoke', emis=0.0, soft=0.4)
    fx.material('Mote', 'Mote', emis=1.4, soft=0.3)
    fx.material('Spark', 'Star', emis=2.0, soft=0.2)
    sm = fx.particles('Particle_Smoke', 'Particle_Body', 'Smoke', emit_max=60, emit_shape='CYLINDER', emit_shape_radius=0.45,
                      emit_shape_size=(0.45, 0.45, 1.6), emit_type='RANDOM', emit_speed=0.4, lifespan=0.55, lifespan_random=0.8,
                      lifespan_randomize=True, size=(1.0, 1.5, 1.9), rotation=(0, 0.8, 1.4), rotation2=(3.1, 2.4, 1.9), rotation_randomize=True,
                      color_init=(1, 1, 1, 0.0), color_mid=(1, 1, 1, 0.75), color_end=(1, 1, 1, 0), alpha_anim_mid=0.25)
    mo = fx.particles('Particle_Motes', 'Particle_Body', 'Mote', emit_max=60, emit_shape='CYLINDER', emit_shape_radius=0.5,
                      emit_shape_size=(0.5, 0.5, 1.6), emit_type='RANDOM', emit_speed=0.3, lifespan=0.45,
                      size=(0.9, 0.6, 0.1), color_init=rgba(C_PINK, 0.8), color_mid=rgba(C_VIOLET, 0.6), color_end=rgba(C_INDIGO, 0))
    st = fx.particles('Particle_Stars', 'Particle_Feet', 'Spark', emit_max=30, emit_shape='DISC', emit_shape_radius=0.6,
                      emit_type='ZAXIS', emit_speed=1.5, emit_speed_random=3.0, emit_speed_randomize=True, drag=1.5,
                      lifespan=0.5, size=(0.32, 0.25, 0.0), rotation=(0, 3, 6),
                      color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0))
    rates = {sm: 70, mo: 80, st: 40}
    for p, r in rates.items():
        fx.emit('Birth', p, [(0, 0), (2, r)])
        fx.emit('Stand', p, [(0, r), (30, r)])
        fx.emit('Death', p, [(0, 0), (20, 0)])
    fx.groups([('Birth', 2, False), ('Stand', 30, True), ('Death', 20, False)])
    return fx.export(3.0)


# =================================================================== ground mark (continuous debuff under a unit)
def mark_debuff(name='Mark_Debuff', r=0.95):
    fx = _fx(name)
    fx.bone('Root')
    fx.bone('Mesh_Sigil', (0, 0, 0), 'Root')
    fx.bone('Particle_Rise', (0, 0, 0.1), 'Root')
    fx.build_bones()
    fx.material('Sigil', 'Sigil', emis=1.2, wrap=False)
    fx.material('Mote', 'Crescent', emis=1.3, soft=0.2)
    fx.disc('Mesh_Sigil', 'Mesh_Sigil', r, 0.07, 'Sigil')
    rise = fx.particles('Particle_Rise', 'Particle_Rise', 'Mote', emit_max=12, emit_shape='DISC', emit_shape_radius=r * 0.8,
                        emit_type='ZAXIS', emit_speed=1.1, lifespan=0.8, size=(0.12, 0.32, 0.18),
                        rotation=(0, 0.5, 1.0), rotation2=(6.2, 5.6, 5.0), rotation_randomize=True,
                        color_init=rgba(C_PINK, 0), color_mid=rgba(C_VIOLET, 0.9), color_end=rgba(C_INDIGO, 0))
    fx.bone_scale('Birth', 'Mesh_Sigil', [(0, 1.7), (6, 1.0)])
    fx.alpha('Birth', 'Sigil', [(0, 0.0), (4, 1.0), (6, 0.8)])
    fx.bone_spin('Birth', 'Mesh_Sigil', 0, 6, -40, 0)
    fx.emit('Birth', rise, [(0, 0), (6, 0)])
    fx.alpha('Stand', 'Sigil', [(0, 0.8), (60, 0.55), (120, 0.8)])
    fx.bone_spin('Stand', 'Mesh_Sigil', 0, 120, 0, 120)
    fx.emit('Stand', rise, [(0, 7), (120, 7)])
    fx.bone_scale('Death', 'Mesh_Sigil', [(0, 1.0), (8, 0.5)])
    fx.alpha('Death', 'Sigil', [(0, 0.8), (8, 0.0), (20, 0.0)])
    fx.emit('Death', rise, [(0, 0), (20, 0)])
    fx.groups([('Birth', 6, False), ('Stand', 120, True), ('Death', 20, False)])
    return fx.export(1.5)


# =================================================================== charge circle (3 s channel that steps up in 3 tiers)
def slam_charge(name='EclipseSlam_Charge', R=5.0, tiers=(2.75, 3.75)):
    fx = _fx(name)
    fx.bone('Root')
    fx.bone('Mesh_Sigil', (0, 0, 0), 'Root')
    fx.bone('Mesh_Ring', (0, 0, 0), 'Root')
    fx.bone('Particle_Pillar', (0, 0, 0.1), 'Root')
    fx.bone('Particle_Blade', (-0.35, -0.55, 2.5), 'Root')
    fx.bone('Light_Omni', (0, 0, 1.0), 'Root')
    fx.build_bones()
    fx.material('Sigil', 'Sigil', emis=1.1, wrap=False)
    fx.material('Ring', 'Ring', emis=1.6, wrap=False)
    fx.material('Mote', 'Mote', emis=1.4, soft=0.3)
    fx.material('Spark', 'Star', emis=2.2, soft=0.2)
    fx.disc('Mesh_Sigil', 'Mesh_Sigil', R, 0.05, 'Sigil')
    fx.disc('Mesh_Ring', 'Mesh_Ring', R * 1.03, 0.08, 'Ring')
    pil = fx.particles('Particle_Pillar', 'Particle_Pillar', 'Mote', emit_max=80, emit_shape='DISC', emit_shape_radius=1.1,
                       emit_type='ZAXIS', emit_speed=2.6, emit_speed_random=4.2, emit_speed_randomize=True, lifespan=0.7,
                       size=(0.5, 0.35, 0.05), color_init=rgba(C_INDIGO, 0), color_mid=rgba(C_VIOLET, 0.85), color_end=rgba(C_PINK, 0))
    bl = fx.particles('Particle_Blade', 'Particle_Blade', 'Spark', emit_max=40, emit_shape='SPHERE', emit_shape_radius=0.45,
                      emit_type='RANDOM', emit_speed=0.5, lifespan=0.35, size=(0.1, 0.45, 0.0), rotation=(0, 2, 4),
                      color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0))
    li = fx.light('Light_Omni', L_VIOLET, 3.5)
    t1, t2, t3 = tiers[0] / R, tiers[1] / R, 1.0    # tier radii (match the ability's search radii)
    # Birth = the 3 s charge; steps up at 1 s and 2 s when the tier changes
    for b in ('Mesh_Sigil', 'Mesh_Ring'):
        fx.bone_scale('Birth', b, [(0, t1 * 0.6), (6, t1), (28, t1), (33, t2), (58, t2), (63, t3), (90, t3)])
    fx.bone_spin('Birth', 'Mesh_Sigil', 0, 90, 0, 150)
    fx.alpha('Birth', 'Sigil', [(0, 0.0), (6, 0.55), (28, 0.55), (31, 0.95), (36, 0.6), (58, 0.6), (61, 1.0), (66, 0.7), (90, 0.75)])
    fx.alpha('Birth', 'Ring', [(0, 0.0), (6, 0.8), (28, 0.8), (31, 1.0), (36, 0.85), (58, 0.85), (61, 1.0), (90, 1.0)])
    fx.emit('Birth', pil, [(0, 20), (30, 35), (60, 60), (90, 70)])
    fx.emit('Birth', bl, [(0, 15), (30, 30), (60, 50), (90, 60)])
    fx.light_key('Birth', li, [(0, 0.2), (30, 0.6), (60, 1.0), (90, 1.3)])
    # Stand: fully charged loop (only reached if the hold outlasts the authored 3 s)
    for b in ('Mesh_Sigil', 'Mesh_Ring'):
        fx.bone_scale('Stand', b, [(0, t3), (15, t3 * 1.02), (30, t3)])
    fx.bone_spin('Stand', 'Mesh_Sigil', 0, 30, 150, 200)
    fx.alpha('Stand', 'Sigil', [(0, 0.75), (15, 0.95), (30, 0.75)])
    fx.alpha('Stand', 'Ring', [(0, 1.0), (30, 1.0)])
    fx.emit('Stand', pil, [(0, 70), (30, 70)])
    fx.emit('Stand', bl, [(0, 60), (30, 60)])
    fx.light_key('Stand', li, [(0, 1.3), (30, 1.3)])
    # Death: collapse quickly (the slam impact takes over)
    fx.alpha('Death', 'Sigil', [(0, 0.7), (4, 0.0), (12, 0.0)])
    fx.alpha('Death', 'Ring', [(0, 1.0), (4, 0.0), (12, 0.0)])
    fx.emit('Death', pil, [(0, 0), (12, 0)])
    fx.emit('Death', bl, [(0, 0), (12, 0)])
    fx.light_key('Death', li, [(0, 1.0), (4, 0), (12, 0)])
    fx.groups([('Birth', 90, False), ('Stand', 30, True), ('Death', 12, False)])
    return fx.export(3.0)


# =================================================================== ground slam (one model per tier)
def slam_impact(name, R, tier):
    fx = _fx(name)
    fx.bone('Root')
    fx.bone('Mesh_Wave', (0, 0, 0), 'Root')
    fx.bone('Mesh_Scorch', (0, 0, 0), 'Root')
    fx.bone('Particle_Ground', (0, 0, 0.1), 'Root')
    fx.bone('Particle_Moon', (0, 0, 1.6), 'Root')
    fx.bone('Light_Omni', (0, 0, 1.0), 'Root')
    fx.build_bones()
    fx.material('Wave', 'Ring', emis=2.0, wrap=False)
    fx.material('Scorch', 'Sigil', emis=1.2, wrap=False)
    fx.material('Spark', 'Star', emis=2.2, soft=0.2)
    fx.material('Dust', 'Smoke', emis=0.0, soft=0.5)
    fx.material('Moon', 'Crescent', emis=2.0, soft=0.2)
    fx.disc('Mesh_Wave', 'Mesh_Wave', 1.0, 0.1, 'Wave')
    fx.disc('Mesh_Scorch', 'Mesh_Scorch', R, 0.05, 'Scorch')
    n_star = int(14 + 8 * tier)
    st = fx.particles('Particle_Stars', 'Particle_Ground', 'Spark', emit_max=n_star + 4, emit_shape='DISC', emit_shape_radius=R * 0.85,
                      emit_type='ZAXIS', emit_speed=4.0 + tier, emit_speed_random=8.0 + 2 * tier, emit_speed_randomize=True,
                      gravity=9.0, lifespan=0.55, lifespan_random=0.9, lifespan_randomize=True,
                      size=(0.45, 0.35, 0.0), size2=(0.3, 0.22, 0.0), size_randomize=True, rotation=(0, 3, 6),
                      color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0))
    du = fx.particles('Particle_Dust', 'Particle_Ground', 'Dust', emit_max=24, emit_shape='DISC', emit_shape_radius=R * 0.35,
                      emit_type='RADIAL', emit_speed=R * 1.8, drag=2.5, lifespan=0.9, lifespan_random=1.2, lifespan_randomize=True,
                      size=(1.0, 1.9, 2.6), rotation=(0, 0.6, 1.0), rotation2=(3.0, 2.5, 2.1), rotation_randomize=True,
                      color_init=(1, 1, 1, 0.0), color_mid=(1, 1, 1, 0.8), color_end=(1, 1, 1, 0), alpha_anim_mid=0.2)
    li = fx.light('Light_Omni', L_VIOLET, R * 1.5)
    fx.bone_scale('Birth', 'Mesh_Wave', [(0, 0.2), (3, R * 0.7), (8, R * 1.08), (14, R * 1.15)])
    fx.alpha('Birth', 'Wave', [(0, 1.0), (6, 1.0), (14, 0.0), (45, 0.0)])
    fx.alpha('Birth', 'Scorch', [(0, 0.0), (1, 1.0), (10, 0.7), (40, 0.0), (45, 0.0)])
    fx.bone_spin('Birth', 'Mesh_Scorch', 0, 40, 0, 25)
    fx.burst('Birth', st, 1, n_star)
    fx.burst('Birth', du, 1, 8 + 4 * tier)
    fx.light_key('Birth', li, [(0, 0), (1, 1.5 + 0.5 * tier), (10, 0.4), (20, 0), (45, 0)])
    if tier >= 3:
        mo = fx.particles('Particle_Moon', 'Particle_Moon', 'Moon', emit_max=2, lifespan=0.6, size=(1.0, 3.2, 3.8),
                          rotation=(0.3, 0.45, 0.5), color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 0.9),
                          color_end=rgba(C_VIOLET, 0), size_anim_mid=0.25)
        fx.burst('Birth', mo, 1, 1)
    fx.groups([('Birth', 45, False)])
    return fx.export(3.0)


# =================================================================== vanish puff + cross slash
def nightfall_vanish(name='Nightfall_Vanish'):
    fx = _fx(name)
    fx.bone('Root')
    fx.bone('Particle_Body', (0, 0, 1.2), 'Root')
    fx.build_bones()
    fx.material('Smoke', 'Smoke', emis=0.0, soft=0.4)
    fx.material('Moon', 'Crescent', emis=2.0, soft=0.2)
    fx.material('Spark', 'Star', emis=2.0, soft=0.2)
    sm = fx.particles('Particle_Smoke', 'Particle_Body', 'Smoke', emit_max=24, emit_shape='SPHERE', emit_shape_radius=0.6,
                      emit_type='RADIAL', emit_speed=2.6, drag=2.2, lifespan=0.7, lifespan_random=1.0, lifespan_randomize=True,
                      size=(0.9, 1.8, 2.3), rotation=(0, 0.7, 1.1), rotation2=(3.0, 2.4, 2.0), rotation_randomize=True,
                      color_init=(1, 1, 1, 0.0), color_mid=(1, 1, 1, 0.9), color_end=(1, 1, 1, 0), alpha_anim_mid=0.2)
    mo = fx.particles('Particle_Moon', 'Particle_Body', 'Moon', emit_max=2, lifespan=0.4, size=(2.4, 1.2, 0.2),
                      rotation=(0, -0.5, -0.8), color_init=rgba(C_WHITE, 1), color_mid=rgba(C_VIOLET, 0.9), color_end=rgba(C_INDIGO, 0))
    st = fx.particles('Particle_Stars', 'Particle_Body', 'Spark', emit_max=20, emit_shape='SPHERE', emit_shape_radius=1.6,
                      emit_type='RADIAL', emit_speed=-3.5, lifespan=0.35, size=(0.35, 0.25, 0.0), rotation=(0, 3, 6),
                      color_init=rgba(C_WHITE, 0), color_mid=rgba(C_PINK, 1), color_end=rgba(C_WHITE, 0))
    fx.burst('Birth', sm, 1, 14)
    fx.burst('Birth', mo, 1, 1)
    fx.burst('Birth', st, 1, 16)
    fx.groups([('Birth', 30, False)])
    return fx.export(3.0)


def nightfall_strike(name='Nightfall_Strike'):
    fx = _fx(name)
    fx.bone('Root')
    fx.bone('Particle_Hit', (0, 0, 0), 'Root')
    fx.bone('Light_Omni', (0, 0, 0.3), 'Root')
    fx.build_bones()
    fx.material('Slash', 'Slash', emis=2.4, soft=0.1)
    fx.material('Flash', 'Star', emis=2.2, soft=0.15)
    fx.material('Shard', 'Streak', emis=2.0)
    fx.material('Smoke', 'Smoke', emis=0.0, soft=0.4)
    s1 = fx.particles('Particle_Slash1', 'Particle_Hit', 'Slash', emit_max=2, lifespan=0.32, size=(1.0, 3.4, 3.7),
                      rotation=(0.62, 0.66, 0.68), size_anim_mid=0.2,
                      color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0))
    s2 = fx.particles('Particle_Slash2', 'Particle_Hit', 'Slash', emit_max=2, lifespan=0.32, size=(1.0, 3.4, 3.7),
                      rotation=(-0.62 + math.pi, -0.66 + math.pi, -0.68 + math.pi), size_anim_mid=0.2,
                      color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0))
    fl = fx.particles('Particle_Flash', 'Particle_Hit', 'Flash', emit_max=2, lifespan=0.25, size=(0.8, 2.6, 0.5),
                      rotation=(0, 0.785, 1.2), size_anim_mid=0.3,
                      color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0))
    sh = fx.particles('Particle_Shards', 'Particle_Hit', 'Shard', particle_type='TAIL', tail_type='CLAMP', instance_tail=0.8,
                      emit_max=24, lifespan=0.3, lifespan_random=0.5, lifespan_randomize=True,
                      emit_speed=9.0, emit_speed_random=14.0, emit_speed_randomize=True, drag=4.0,
                      size=(0.2, 0.15, 0.0), color_init=rgba(C_WHITE, 1), color_mid=rgba(C_PINK, 1), color_end=rgba(C_VIOLET, 0))
    sm = fx.particles('Particle_Smoke', 'Particle_Hit', 'Smoke', emit_max=12, emit_shape='SPHERE', emit_shape_radius=0.4,
                      emit_type='RADIAL', emit_speed=2.0, drag=2.0, lifespan=0.6, size=(0.8, 1.5, 1.9),
                      rotation=(0, 0.6, 1.0), rotation2=(3, 2.5, 2.1), rotation_randomize=True,
                      color_init=(1, 1, 1, 0), color_mid=(1, 1, 1, 0.7), color_end=(1, 1, 1, 0), alpha_anim_mid=0.2)
    li = fx.light('Light_Omni', L_VIOLET, 4.0)
    fx.burst('Birth', s1, 1, 1)
    fx.burst('Birth', s2, 4, 1)
    fx.burst('Birth', fl, 4, 1)
    fx.burst('Birth', sh, 4, 18)
    fx.burst('Birth', sm, 2, 8)
    fx.light_key('Birth', li, [(0, 0), (1, 1.2), (4, 2.2), (12, 0), (24, 0)])
    fx.groups([('Birth', 24, False)])
    return fx.export(2.0)


def build_kit(slam_tiers=((1, 2.75), (2, 3.75), (3, 5.0))):
    """every recipe once; slam_tiers = (tier, radius) for EclipseSlam_Impact<tier>"""
    paths = [swipe_cast(),
             hit_impact('Swipe_Impact', 1.0, 12, True),
             hit_impact('Attack_Impact', 0.6, 6, False),
             veil_shield(), dusk_trail(), mark_debuff(), slam_charge(R=slam_tiers[-1][1], tiers=[r for _, r in slam_tiers[:2]])]
    paths += [slam_impact('EclipseSlam_Impact%d' % t, R, t) for t, R in slam_tiers]
    paths += [nightfall_vanish(), nightfall_strike()]
    return paths
