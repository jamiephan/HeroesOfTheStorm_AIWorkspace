# Rhy-al, Revenger of the Nexus: Try Mode 2.0 showcase

A custom hero for Heroes of the Storm, built from a community hero concept and installed into Try Mode 2.0. Her data is catalog XML, plus one small Galaxy module for the mechanics that data can't express.

> *The world of Nexus is a vast universe, home to many empires born to conquer. Among them walks a notorious assassin: Rhy-al, the best assassin of the Nexus.*

## Showcase video

<video src="showcase_video.mp4" controls width="100%"></video>

[▶ showcase_video.mp4](showcase_video.mp4) (4 min 27 s, 720p) is a Try Mode demo of Rhy-al's abilities and talents.

| | |
|---|---|
| Internal ids | hero `RhyAl`, unit `HeroRhyAl`, attribute `RhyA`, Galaxy library `HRHY` |
| Role | Melee Assassin (`Damage`) |
| Difficulty | Hard |
| Ratings | Damage 9 · Utility 4 · Survivability 4 · Complexity 8 |
| Health | 1660 (regen 3.5/s); health, regen, mana, attack and ability values scale 4% per level |
| Mana | 500 (regen 3/s) |
| Basic attack | sword, 120 damage, 1.5 range, 1.25 attacks/s |
| Built against | Try Mode 2.0 commit `53bda15` |

## Abilities

| Key | Ability | Cost / cooldown | Effect |
|---|---|---|---|
| Trait (D) | **Trials** | 1 s | Press to cycle **Wind → Decline → Stone**. The button and a buff show the active Trial. The choice locks the first time she damages an enemy Hero; picking a Heroic at level 10 allows one more change. Training dummies don't lock it. |
| | Trial of Wind | | +20% basic attack damage. Damaging enemy Heroes grants +4% Attack Speed for 3 s, stacking to 20%. |
| | Trial of Decline | | Basic attacks slow the target's Attack Speed by 20% for 1 s. Damaging enemy Heroes reduces their damage by 4% for 3 s, stacking to 20%. |
| | Trial of Stone | | +20% healing received. Each Hero takedown grants +4% maximum Health, up to 5 times. |
| Q | **Slash Strike** | 60 mana · 10 s | Mark a point within 7.5. After 0.5 s she dashes there and slashes: 50 damage in a 2.5 radius, plus 150 more in the inner 1.25 radius. |
| W | **Kunais Storm** | 30 mana | Basic attacks build Kunai stacks (1, or 2 against Heroes). At 6 stacks, unleash them: 80 damage to enemies within 5.5, healing her 50 per Hero hit. |
| E | **Rapid Assault** | 60 mana · 15 s | Teleport behind an enemy within 5.5, dealing 30 damage. For 3 s, recast to **Swing**: a 120° arc of 2.5 reach that deals 100 damage and knocks enemies back. |
| R1 | **Counterattack** (Heroic) | 90 mana · 90 s | Channel for 3 s, taking 60% less damage. Then, for 3 s, recast to send a **Shockwave** 7.5 long and 2 wide that deals 100% of the damage absorbed. |
| R2 | **Release the Power** (Heroic) | 60 mana · 60 s | For 3 s, crowd-control durations on her are halved and her damage is recorded. Then she slashes everything within 2.5 for 150 + 50% of the recorded damage. |

## Talents

| Level | Talents |
|---|---|
| 1 | **Wild Hunt**: from stealth or a bush, the next ability deals +100% damage (20 s cooldown) · **Phases Blade**: each basic attack +1% basic damage for 10 s (2% vs Heroes); quest: a Hero takedown makes the bonus permanent · **Thirsty Hunter**: a Hero takedown grants 15 s of +20 Armor (Tank/Bruiser), +20% damage (Assassin) or a 20% max-Health shield (Healer/Support) |
| 4 | **Shadow Shape** [Q]: quest: hit Heroes 10 times each with Q, W and E; reward: every basic ability also releases a 25% Slash Strike in front of her after 1 s · **Sustain** [E]: each Q or W use adds +50% Rapid Assault teleport damage, up to 5 stacks · **Rain-cross** [W]: +25% Kunais Storm radius; quest: hit Heroes 100 times; reward: +50% damage to Heroes below 75% Health |
| 7 | **Death Shot** [W]: Hero hits with basic or heroic abilities add a Kunai stack; W costs 20 mana · **Executioner**: after a basic ability, the next basic attack deals +30%; a Hero kill with it resets that ability · **Swap Knight** [Q, E]: after E, the next Q passes walls; after Q, the next E has +40% range and stuns for 1 s |
| 10 | **Counterattack** · **Release the Power** |
| 13 | **Slash of Fate** [Q]: Q radius +20%, inner damage doubled, heals for 30% of damage to Heroes in the inner area · **Drain Hit** [W]: each Hero hit makes the next Kunais Storm heal 25% more, up to 100% · **Mending Strikes**: basic attacks deal and heal 1.5% of her max Health (healing doubled vs Heroes) |
| 16 | **Flow of Death** [Q]: each Hero hit cuts Q's cooldown by 2 s; Q costs 30 mana · **Alpha Kill** [E]: a Hero kill with E refunds it and grants 20% Spell Power for 10 s (stacks 3) · **Eyes Bolt** (active): teleport up to 7 and gain Stealth for 3 s (30 s cooldown) |
| 20 | **Advance Counterattack** [R1]: each absorbed hit cuts the cooldown by 1 s and adds 1% Shockwave damage · **Huntress** [R2]: each damage instance cuts the cooldown by 1 s; after the slash, recast within 3 s to teleport up to 7.5 and slash again · **Final Strike**: every 3rd basic attack hits everything nearby for bonus damage that ignores Armor · **Slaughter**: Thirsty Hunter grants every bonus at once |

**Where the build differs from the concept.** All of these are listed, with reasons, in [DEVIATIONS.md](DEVIATIONS.md):
- Release the Power has a base 150 damage, so its slash never hits for 0, and she can move and attack during it.
- Slash Strike can't cross walls unless you take Swap Knight.
- Eyes Bolt teleports to any point, not only into a bush.
- Shadow Shape's quest counts 10 Hero hits per basic ability.

**Known design limits:**
- **Model:** a re-skin of Valeera, so it keeps her silhouette (shoulder spikes, ponytail, outfit), her pale skin and her reverse-grip animations.
- **Skirt:** its cloth simulation is removed, because the converter broke it, so the skirt moves rigidly with her hips.
- **Voice:** she has no voice lines.

## What's in this folder

All paths are relative to the Try Mode 2.0 clone root, so they sit under `HeroesOfTheStorm_TryMode2.0/` next to this README.

**New data** in `(10)trymemode.stormmap/base.stormdata/Mods/GameData/RhyAlMod/`. It follows the naming of Blizzard's Alarak mod.

| File | Contents |
|---|---|
| `RhyAlData.xml` | hero, unit, weapon, abilities, effects, behaviours, talents, buttons, all actors (including sound actors) |
| `RhyAlSkinData/RhyAlBaseData/RhyAlBaseData.xml` | `CModel` entries for the hero, death ragdoll, portrait and every effect |
| `ConfigData.xml` | adds Rhy-al to the hero list (`HeroArray`) |

**New Galaxy module:** `(10)trymemode.stormmap/base.stormdata/Modules/LibRhyAl.galaxy`. It records the damage Counterattack absorbs and the damage dealt during Release the Power. It also drives the takedown talents: Trial of Stone, Thirsty Hunter, Slaughter and the Phases Blade quest.

**Changed shared files.** These are copied whole: commit `53bda15` plus Rhy-al's additions only. Her additions are listed here in case you need to merge them by hand.

| File | Rhy-al's addition |
|---|---|
| `base.stormdata/GameData.xml` | the three `Mods/GameData/RhyAlMod/...` catalog lines. `npm run build:xml` regenerates them. |
| `base.stormdata/GameData/SoundData.xml` | the 22 `CSound` entries between `<!-- RhyAlMod BEGIN` and `<!-- RhyAlMod END -->`. Try Mode only registers `CSound`s from this file, so they can't live in `RhyAlMod/`. |
| `base.stormdata/Modules/LibModuleLoader.galaxy` | two lines: `include "Modules/LibRhyAl"` after the other includes, and `libHRHY_InitLib();` at the end of `libMODL_InitLibraries()`. Edit this file only as text, never through the SC2 Editor. |
| `enus.stormdata/LocalizedData/GameStrings.txt` | 184 lines: every key containing `RhyAl` |

**Installing alongside Twilight or F18.** Those showcases ship their own whole copies of the same shared files, each containing only its own hero's entries. Whichever showcase you copy last wins. To have several, install one, merge the others' additions by hand as listed above, and run `npm run build:xml`.

**Assets** in `(10)trymemode.stormmap/base.stormassets/Assets/`. There are 122 files.

| Path | What |
|---|---|
| `Units/Heroes/Storm_Hero_RhyAl_Base/Storm_Hero_RhyAl_Base.m3` | hero model: Valeera's mesh with a new sword and kunai, driven by Valeera's in-game animations |
| `Units/Heroes/Storm_Hero_RhyAl_Base_DeathRagdoll/` | matching death ragdoll |
| `Textures/Storm_Hero_RhyAl_Base_*` (`.dds` + `.lvl0`) | repainted diffuse, specular, emissive, gloss and normal maps (emerald, gold, golden eyes) |
| `Effects/Storm_FX_RhyAl_Base_*/` (20 models) | Slash Strike marker, dash trail and impact; Kunais Storm cast, hits and ready glint; Rapid Assault teleport and swing; Counterattack barrier, shockwave and hits; Release the Power aura and slash; Trial switch flashes; Eyes Bolt; Shadow Shape echo; Final Strike burst; attack impact |
| `Textures/Storm_FX_RhyAl_*.dds` (22) | the VFX textures |
| `Textures/storm_ui_icon_rhyal_*.dds` (31) | ability, Trial and talent icons |
| `Textures/storm_ui_ingame_*_RhyAl.dds`, `UI_targetportrait_Hero_RhyAl.dds`, `storm_ui_minimapicon_rhyal.dds` | hero-select button, loading screen, leaderboard, party frame and panel, target portrait, minimap icon |
| `Sounds/Heroes/RhyAl_Base/RhyAl_<Ability>_<Event>NN.wav` (30) | sword swings and hits, Slash Strike, kunai stacks and storm, Rapid Assault, Counterattack, Release the Power, Trial switch, Eyes Bolt, Shadow Shape, Final Strike |

## Install

1. Have a working Try Mode 2.0 clone, as described in the workspace [README](../../README.md).
2. Drag the `HeroesOfTheStorm_TryMode2.0` folder next to this README onto the folder that contains your clone. Merge the folders and replace files. If you've edited the shared files yourself, or have another showcase installed, merge them as described above instead.
3. Optionally check the map with `python -I tools/hots/hots.py lint "HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap" --ignore '*mimic.xml'`. The expected baseline is 2 errors and 4 warnings, all from Blizzard's own data.
4. Restart the game, enter Try Mode and pick Rhy-al. To try a Heroic without levelling, type `adb Ultimate1Unlocked` or `adb Ultimate2Unlocked` in chat.

To uninstall:
- delete the `RhyAlMod/` folder, `Modules/LibRhyAl.galaxy` and the assets listed above;
- remove the two `LibRhyAl`/`HRHY` lines from `LibModuleLoader.galaxy`, the RhyAlMod block from `SoundData.xml` and the `RhyAl` lines from `GameStrings.txt`;
- run `npm run build:xml`.

## Credits

- **Hero concept:** "NEW HERO: (Hero concept)" by skyhots on HeroesFire, <https://www.heroesfire.com/hots/concept/new-hero-hero-concept-11181>. The name, lore, abilities, talents and base stats come from that concept.
- **Body model and animations:** Valeera from Heroes of the Storm, © Blizzard Entertainment. Re-textured and re-armed for this hero. Her animations are loaded from the game's own files, not copied.
- **Implementation:** data, Galaxy module and assets built with Claude Code.
- **Engine and map:** Heroes of the Storm by Blizzard Entertainment. Try Mode 2.0 by jamiephan, <https://github.com/jamiephan/HeroesOfTheStorm_TryMode2.0>.

Fan project, not affiliated with or endorsed by Blizzard Entertainment or HeroesFire.
