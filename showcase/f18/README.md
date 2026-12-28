# F18, Hornet of the Nexus: Try Mode 2.0 showcase

A custom hero for Heroes of the Storm, built entirely in catalog XML (no Galaxy script) and installed into Try Mode 2.0.

> *A carrier-launched strike fighter that answered a distress call nobody remembers sending. It strafes, it bombs, and it is gone before the smoke clears.*

## Showcase video

<video src="showcase_video.mp4" controls width="100%"></video>

[▶ showcase_video.mp4](showcase_video.mp4) (3 min 2 s, 1080p) is a Try Mode demo of F18's abilities and talents.

| | |
|---|---|
| Internal ids | hero `F18`, unit `HeroF18`, attribute `F18A` |
| Role | Ranged Assassin (`Damage` / `RangedAssassin`) |
| Difficulty | Medium |
| Ratings | Damage 8 · Utility 4 · Survivability 4 · Complexity 5 |
| Health | 1480 (regen 3.08/s); health, regen and damage scale 4% per level |
| Basic attack | **M61 Vulcan**: 95 damage, 5.5 range, 1.25 attacks/s, hitscan |
| Resource | Mana |
| Mount | none; Afterburner takes its place |
| Built against | Try Mode 2.0 commit `53bda15` |

## Abilities

| Key | Ability | Cost / cooldown | Effect |
|---|---|---|---|
| Trait (D) | **Afterburner** | 18 s | Gain 75% Movement Speed, decaying over 3 s. |
| Q | **Sidewinder** | 40 mana · 6 s | Fire a skillshot missile (10 range) that explodes on the first enemy hit for 240 damage. |
| W | **Strafing Run** | 60 mana · 10 s | After 0.4 s, fire 3 bursts 0.25 s apart along an 8 × 2.5 line. Each burst deals 70 damage and Slows by 25% for 1.5 s. |
| E | **Barrel Roll** | 50 mana · 12 s | Dash to a point (up to 5 range) and Evade Basic Attacks for 1.5 s. |
| R1 | **Carpet Bombing** (Heroic) | 100 mana · 70 s | Target a point within 12 range. 5 bombs land along a 10-long path through it, one every 0.25 s after a 1.25 s warning. Each deals 220 damage in a 2.5 radius. |
| R2 | **Sonic Boom** (Heroic) | 80 mana · 50 s | After 0.5 s, unleash a shockwave in a 7-range, 70° cone, dealing 300 damage and Stunning for 1 s. |

## Talents

| Level | Talents |
|---|---|
| 1 | **Fox Two**: Sidewinder hitting a Hero cuts its cooldown by 3 s · **Strafe Fire**: Basic Attacks against Heroes cut Strafing Run's cooldown by 0.75 s · **Full Throttle**: Afterburner cooldown −6 s · **Ram Air Intake**: Basic Attacks restore 3 mana |
| 4 | **Warhead Upgrade**: Sidewinder +60 damage · **Extended Ammo Belt**: Strafing Run fires a 4th burst · **Chaff and Flares**: Barrel Roll also grants 25 Armor for 2 s |
| 7 | **Supercruise**: Afterburner decays over 5 s instead of 3 · **Target Rich Environment**: Sidewinder hits grant 40% Attack Speed for 3 s · **High-G Roll**: Barrel Roll cooldown −3 s |
| 10 | **Carpet Bombing** · **Sonic Boom** |
| 13 | **Proximity Fuze**: Sidewinder also deals 120 damage to other enemies within 2 of the target · **Danger Close**: Strafing Run Slow 40% · **Extended Flares**: Barrel Roll Evade +1.5 s |
| 16 | **Hot Pursuit**: Afterburner also grants 30% Attack Speed for 3 s · **Gun Run**: Strafing Run +25 damage per burst · **Air Superiority**: Basic Attack range +1 · **Armored Cockpit**: 15 permanent Armor |
| 20 | **Rolling Thunder**: Carpet Bombing cooldown −30 s · **Mach Breaker**: Sonic Boom Stun +0.5 s and cooldown −15 s · **Danger Zone**: Basic Attacks +35 damage · **Hornet Swarm**: Sidewinder cooldown −2 s and mana cost −15 |

Known design limits:
- The jet is a normal ground unit. The hover is part of the model, so it is blocked by terrain like any other hero.
- Sidewinder launches from the jet's centre, not from a wing pylon.

## What's in this folder

All paths are relative to the Try Mode 2.0 clone root, so they sit under `HeroesOfTheStorm_TryMode2.0/` next to this README.

**New data** in `(10)trymemode.stormmap/base.stormdata/Mods/GameData/F18Mod/`. It follows the naming of Blizzard's Alarak mod.

| File | Contents |
|---|---|
| `F18Data.xml` | hero, unit, weapon, abilities, effects, behaviours, talents, buttons, all actors (including sound actors) |
| `F18SkinData/F18BaseData/F18BaseData.xml` | `CModel` entries for the hero model and every effect |
| `ConfigData.xml` | adds F18 to the hero list (`HeroArray`) |

**Changed shared files.** These are copied whole: commit `53bda15` plus F18's additions only. F18's additions are listed here in case you need to merge them by hand.

| File | F18's addition |
|---|---|
| `base.stormdata/GameData.xml` | the three `Mods/GameData/F18Mod/...` catalog lines. `npm run build:xml` regenerates them. |
| `base.stormdata/GameData/SoundData.xml` | the 14 `CSound` entries between `<!-- F18Mod BEGIN` and `<!-- F18Mod END -->`. Try Mode only registers `CSound`s from this file, so they can't live in `F18Mod/`. |
| `enus.stormdata/LocalizedData/GameStrings.txt` | 111 lines: every key containing `F18` |

**Installing alongside Twilight.** The Twilight showcase ships its own whole copies of the same three files, and each copy contains only its own hero's entries. Whichever showcase you copy last wins. To have both, install one, then merge the other's additions by hand as listed above, and run `npm run build:xml`.

**Assets** in `(10)trymemode.stormmap/base.stormassets/Assets/`. There are 76 files.

| Path | What |
|---|---|
| `Units/Heroes/Storm_Hero_F18_Base/Storm_Hero_F18_Base.m3` | hero model with 8 embedded animations (hover, fly, fire, spell, barrel roll, crash, entry swoop, victory roll), converted from the source STL |
| `Textures/Storm_Hero_F18_Base_*` (`.dds` + `.lvl0`) | diffuse, specular, normal and emissive body textures (procedural navy-grey paint) |
| `Effects/Storm_FX_F18_Base_*/` (13 models) | muzzle flash, attack impact, Sidewinder missile and explosion, Strafing Run line and hits, Afterburner flames, Barrel Roll vapor trails, bomb warning disc and explosion, Sonic Boom vapor cone and shockwave, crash explosion |
| `Textures/Storm_FX_F18_*.dds` (15) | the VFX textures: debris, fire, flame, flash, glow, missile, ring, red ring, scorch, shock, smoke, spark, streak, target, vapor |
| `Textures/storm_ui_icon_f18_*.dds` (14) | ability and talent icons |
| `Textures/storm_ui_ingame_*_F18.dds`, `UI_targetportrait_Hero_F18.dds` | hero-select button, loading screen, leaderboard, party frame and panel, target portrait |
| `Sounds/Heroes/F18_Base/F18_<Ability>_<Event>NN.wav` (19) | Vulcan cannon, Afterburner, Sidewinder, Strafing Run, Barrel Roll, Carpet Bombing flyby and blasts, Sonic Boom, crash and engine hum |

## Install

1. Have a working Try Mode 2.0 clone, as described in the workspace [README](../../README.md).
2. Drag the `HeroesOfTheStorm_TryMode2.0` folder next to this README onto the folder that contains your clone. Merge the folders and replace files. If you've edited the three shared files yourself, or have Twilight installed, merge them as described above instead.
3. Optionally check the map with `python -I tools/hots/hots.py lint "HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap" --ignore '*mimic.xml'`. The expected baseline is 2 errors and 4 warnings, all from Blizzard's own data.
4. Restart the game, enter Try Mode and pick F18.

To uninstall:
- delete the `F18Mod/` folder and the assets listed above;
- remove the F18Mod block from `SoundData.xml` and the `F18` lines from `GameStrings.txt`;
- run `npm run build:xml`.

## Credits

- **3D model:** "F-18A" from Thingiverse, <https://www.thingiverse.com/thing:7456781>. The model belongs to its author on Thingiverse. It was oriented, rigged, animated and textured for HotS. Used and redistributed here under licence from the model's author; the licence requires this attribution, so keep it with any copy of the model.
- **VFX, sounds, icons, textures and UI art:** made for this hero with the workspace tools (`tools/hots/m3fx.py`, `texkit.py`, `sfx.py`, `m3portrait.py`) and the build scripts in `work/f18/scripts/`. They are original work, not recolours or resizes of Blizzard assets.
- **Kit design:** the hero concept and model are the author's. The abilities, talents and assets were designed and built with Claude Code.
- **Engine and map:** Heroes of the Storm by Blizzard Entertainment. Try Mode 2.0 by jamiephan, <https://github.com/jamiephan/HeroesOfTheStorm_TryMode2.0>.

Fan project, not affiliated with or endorsed by Blizzard Entertainment or by the makers of the F/A-18 aircraft.
