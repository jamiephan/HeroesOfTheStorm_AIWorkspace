# Twilight, the Duskblade: Try Mode 2.0 showcase

A custom hero for Heroes of the Storm, built entirely in catalog XML (no Galaxy script) and installed into Try Mode 2.0.

> *A swift swordswoman who marks everything she cuts. The more she fights, the faster her blade returns.*

## Showcase video

<video src="showcase_video.mp4" controls width="100%"></video>

[▶ showcase_video.mp4](showcase_video.mp4) (2 min 31 s, 1080p) is a Try Mode demo of all her abilities and talents.

| | |
|---|---|
| Role | Melee Assassin (`Damage` / `MeleeAssassin`) |
| Difficulty | Medium |
| Ratings | Damage 8 · Utility 4 · Survivability 5 · Complexity 6 |
| Health | 1850 (regen 3.85/s) |
| Basic attack | 105 damage, 1.5 range (fast melee weapon) |
| Resource | Mana |
| Built against | Try Mode 2.0 commit `53bda15` |

## Abilities

| Key | Ability | Cost / cooldown | Effect |
|---|---|---|---|
| Trait | **Dusk Marks** | passive | Damaging an enemy grants a Mark for 4 s, and damaging a Hero grants 5 Marks. Each Mark makes Swipe, Twilight Veil and Dusk Step recharge 5% faster, up to 50% at 10 Marks. |
| Q | **Swipe** | 20 mana · 4 s | Swing in a wide arc toward the target area, dealing 150 damage to every enemy hit. |
| W | **Twilight Veil** | 40 mana · 12 s | Gain a 320-damage Shield for 3 s. **Passive:** while Twilight has any Shield, her Basic Attacks and Abilities heal her for 30% of the damage dealt. |
| E | **Dusk Step** | 35 mana · 9 s | Dash toward a point (up to 4.5 range), then automatically cast Swipe in that direction and gain 20% Movement Speed for 3 s. |
| R1 | **Eclipse Slam** (Heroic) | 60 s | Raise the sword and charge for up to 3 s while moving slower. Press again to slam around her; it also slams when the charge runs out. Damage by charge time: under 1 s, 170; 1 s, 280 in a larger area; 2 s, 400 in a huge area plus a 0.75 s Stun. |
| R2 | **Nightfall** (Heroic) | 60 mana · 45 s | Vanish, Invulnerable for 0.75 s, then reappear at the target enemy Hero (7 range) and strike for 300 damage. Twilight immediately gains the maximum number of Dusk Marks. |

## Talents

| Level | Talents |
|---|---|
| 1 | **Crescent Reach**: Swipe radius +25% · **Hungering Dusk**: Veil life steal 30% → 45% · **Gathering Gloom**: Dusk Marks last 2 s longer |
| 4 | **Sharpened Twilight**: Swipe +40 damage · **Lingering Veil**: Veil Shield +50% and +1 s · **Fleet Step**: Dusk Step speed 35%, +1 s |
| 7 | **Edge of Night**: Swipe cooldown −1 s · **Shadow Recoil**: Dusk Step cooldown −3 s · **Duskblade Ward**: 15 Armor at maximum Marks |
| 10 | **Eclipse Slam** · **Nightfall** |
| 13 | **Moonlit Bulwark**: 25 Armor while Veil's Shield is up · **Twin Steps**: Dusk Step resets Swipe · **Dark Momentum**: +1.5% Movement Speed per Mark (up to 15%) |
| 16 | **Night Reaver**: Swipe Slows 30% for 1.5 s · **Undying Hunger**: always heal for 15% of damage dealt · **Twilight Frenzy**: +25% Attack Speed at maximum Marks |
| 20 | **Total Eclipse**: Eclipse Slam charges twice as fast, cooldown −20 s · **Endless Night**: Nightfall cooldown −20 s · **Eventide**: Veil cooldown −4 s, and casting it grants 5 Marks · **Dusk Blades**: Basic Attacks +40 damage |

Known design limits:
- Eclipse Slam is press-again-to-release, because catalog data has no key-release event.
- The slam is centred on Twilight.
- Dusk Marks speed up Q, W and E only, not the Heroics.

## What's in this folder

All paths are relative to the Try Mode 2.0 clone root, so they sit under `HeroesOfTheStorm_TryMode2.0/` next to this README.

**New data** in `(10)trymemode.stormmap/base.stormdata/Mods/GameData/TwilightMod/`. It follows the naming of Blizzard's Alarak mod.

| File | Contents |
|---|---|
| `TwilightData.xml` | hero, unit, weapon, abilities, effects, behaviours, talents, buttons, all actors (including sound actors) |
| `TwilightSkinData/TwilightBaseData/TwilightBaseData.xml` | `CModel` entries for the hero model and every effect |
| `ConfigData.xml` | adds Twilight to the hero list (`HeroArray`) |

**Changed shared files.** These are copied whole. Twilight's additions are listed here in case you need to merge them by hand.

| File | Twilight's addition |
|---|---|
| `base.stormdata/GameData.xml` | the three `Mods/GameData/TwilightMod/...` catalog lines. `npm run build:xml` regenerates them. |
| `base.stormdata/GameData/SoundData.xml` | the 13 `CSound` entries between `<!-- Twilight BEGIN` and `<!-- Twilight END -->`. Try Mode only registers `CSound`s from this file, so they can't live in `TwilightMod/`. |
| `enus.stormdata/LocalizedData/GameStrings.txt` | 109 lines: every key containing `Twilight` |

**Assets** in `(10)trymemode.stormmap/base.stormassets/Assets/`. There are 68 files.

| Path | What |
|---|---|
| `Units/Heroes/Storm_Hero_Twilight_Base/Storm_Hero_Twilight_Base.m3` | hero model with animations, converted from the source model to `.m3` |
| `Textures/Storm_Hero_Twilight_Base_*`, `Storm_Hero_Twilight_Blade_*` (`.dds` + `.lvl0`) | body and sword diffuse, normal, specular and emissive textures |
| `Effects/Storm_FX_Twilight_Base_*/` (12 models) | Swipe cast and impact, Veil shield, Dusk Step trail, Mark debuff, Eclipse Slam charge and 3 impact sizes, Nightfall vanish and strike |
| `Textures/Storm_FX_Twilight_*.dds` (10) | the VFX textures: arc trail, crescent, mote, ring, shell, sigil, slash, smoke, star, streak |
| `Textures/storm_ui_icon_twilight_*.dds` | ability and talent icons |
| `Textures/storm_ui_ingame_*_Twilight.dds`, `UI_targetportrait_Hero_Twilight.dds` | hero-select button, loading screen, leaderboard, party frame and panel, target portrait |
| `Sounds/Heroes/Twilight_Base/Twilight_<Ability>_<Event>NN.wav` (17) | attack, Swipe, Veil, Dusk Step, Marks, Eclipse Slam and Nightfall sounds |

## Install

1. Have a working Try Mode 2.0 clone, as described in the workspace [README](../../README.md).
2. Drag the `HeroesOfTheStorm_TryMode2.0` folder next to this README onto the folder that contains your clone. Merge the folders and replace files. If you've edited the three shared files yourself, merge them as described above instead.
3. Optionally check the map with `python -I tools/hots/hots.py lint "HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap" --ignore '*mimic.xml'`. The expected baseline is 2 errors and 4 warnings, all from Blizzard's own data.
4. Enter Try Mode and pick Twilight.

To uninstall:
- delete the `TwilightMod/` folder and the assets listed above;
- remove the Twilight block from `SoundData.xml` and the `Twilight` lines from `GameStrings.txt`;
- run `npm run build:xml`.

## Credits

- **3D model:** "3D Twilight Model (animated)" from Free3D, <https://free3d.com/3d-model/3d-twilight-model-animated-627891.html>. The character belongs to its rights holder, and the model to its author on Free3D. It was converted to `.m3` and retextured for HotS. Used and redistributed here under licence from the model's author; the licence requires this attribution, so keep it with any copy of the model.
- **VFX, sounds, icons and UI art:** made for this hero with the workspace tools (`tools/hots/m3fx.py`, `m3fx_recipes.py`, `texkit.py`, `sfx.py`, `m3portrait.py`). They are original work, not recolours or resizes of Blizzard assets.
- **Kit design:** the trait, Q, W and E are the author's design. Nightfall and the non-Heroic talents were designed with Claude Code.
- **Engine and map:** Heroes of the Storm by Blizzard Entertainment. Try Mode 2.0 by jamiephan, <https://github.com/jamiephan/HeroesOfTheStorm_TryMode2.0>.

Fan project, not affiliated with or endorsed by Blizzard Entertainment.
