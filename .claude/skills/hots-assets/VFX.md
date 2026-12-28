# Effect (VFX) models from scratch

An effect `.m3` is an armature with no hero mesh: particle-emitter bones, optional quad/arc/disc/sphere meshes skinned 100% to one bone, lights, and its own embedded animations. Driver, `m3blender` helpers and the `bl_handle` rule are in [M3.md](M3.md); actor wiring (one-shot vs continuous actor parents, host sites, BSD bracket) is in skill `hots-modding`, ACTORS.md.

When the user asks for a hero's own VFX, **author new models and textures**. Reusing, recolouring or rescaling Blizzard's effect models is not what they want (recorded preference). Read game effects only for layout and for the `m3_*_version` format props.

Builder: `tools/hots/m3fx.py` (`FX` class, run inside `m3.sh run`). Starting kit and worked examples: `tools/hots/m3fx_recipes.py` (12 effects: arc swipe, impacts, shield, dash trail, ground mark, tiered charge and slam, vanish, cross slash), parameterised by hero name and palette. Each step below ends when its check passes.

## 1. Textures

`texkit.fx_texture_set()` in `tools/hots/texkit.py` makes the 10 textures the recipes use (Pillow, run with `tools/.venv/Scripts/python -I`): RGB carries the colour, A the mask. 256–512 px, encoded **DXT5 with mips** (`tex.py build x.png out.dds --format DXT5`). Done when each `.dds` is in the build's `Assets/Textures/` and `tex.py info` shows DXT5 with mips.

## 2. Space and bones

- Effect space is the hero's: forward **−Y**, up +Z, hero's right hand at −X. Build arcs with angle 0 = −Y, positive toward +X. The effect inherits the frame of the `Ref_*` bone it's attached to, so the hero's Ref bones must be oriented as in M3.md "Hero model: frame and attachments" or everything tips 90°.
- A bone with head→tail along +Y, roll 0 has m3 local Z = world up (m3studio's rot_fix), so `CONSTANT`/`ZAXIS` emitters fire upward.
- Spin a bone with quaternion keys at most ~60° apart (larger steps take the short way round).

## 3. Materials

Recipe for every effect material: `blend_mode='ALPHAB'`, `unshaded`, shadows neither cast nor received, `no_hittest`. Layers: `diff` = texture `RGB`; `emis1` = texture `RGB` × multiplier (glow strength); `alpha1` = texture `A` (`color_channels` is one of `RGB`/`ARGB`/`A`/`R`/`G`/`B`). `uv_wrap_x/y` True = repeat (tiling shells), False for single-image discs and trails. `depth_blend_falloff` ~0.2 gives soft particles; **0 for ground discs**, which otherwise fade into the ground.

## 4. Meshes

Ground sigils and rings are flat discs just above Z=0. A shield is a lat-long UV sphere with a duplicated seam column; `bmesh.ops.create_uvsphere` makes no UV layer unless you add one (`me.uv_layers.new`) and fill it. Fade a mesh by keying its `alpha1` layer's `color_multiply`. Done when `tools/hots/m3preview_fx.py <fx.blend> <png_dir> <out_dir> <Group:frame> ...` renders the meshes where you intended (camera like the game, cone = forward, grey disc = 1-unit hero footprint).

## 5. Particles

Particles can't be previewed in Blender; they are judged in game. The fields that decide the look:

| Field | Meaning |
|---|---|
| `particle_type` | `BILLBOARD`, `TAIL` (stretched along velocity), … |
| `emit_type` | direction: `CONSTANT`, `RADIAL`, `ZAXIS`, `RANDOM` |
| `emit_shape` + `emit_shape_radius`/`size` | `POINT`, `SPHERE`, `DISC`, `CYLINDER`, … |
| `emit_max`, `lifespan` (+random), `emit_speed` (+random), `drag`, `gravity` | count and motion |
| `color_init/mid/end` (RGBA), `size` and `rotation` as (init, mid, end), `*_anim_mid` | over-life curves; mid point as a 0–1 fraction |
| `world_space` | True = particles stay where emitted (trails behind a moving unit) |
| `vertex_alpha` | colour alpha drives transparency |

## 6. Animation

- Animated m3 props are fcurves on the armature action: `m3_particlesystems[i].emit_rate` / `.emit_count`, `m3_lights[i].intensity`, `m3_materiallayers[i].uv_offset` / `.color_multiply`, plus bone transforms.
- A burst is `emit_count` keyed 0 → N → 0 on consecutive frames.
- One action per animation group (its animation named `full`), plus an `m3_animations_default` action for rest values.
- **One-shot** effects have only `Birth`, long enough to cover the longest particle lifetime. **Continuous** effects have `Birth`, looping `Stand`, `Death`. The actor side must match (skill `hots-modding`).

## 7. Verify

Export with animations, then re-import: `m3fx.verify()` (or `m3inspect.py`) shows every particle system, material and animated path you built, each particle pointing at the intended material. Then the user checks it in Try Mode, attached to the hero; any effect tipped on its side means the Ref bone, not the effect.
