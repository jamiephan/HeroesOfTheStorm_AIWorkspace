---
name: trymode-modding
description: Modify the Try Mode 2.0 map in HeroesOfTheStorm_TryMode2.0/ and test changes in game. Use when overriding hero/ability/unit data in Try Mode, adding XML, Galaxy modules or chat commands, replacing assets, loading a .stormmod into Try Mode, or running its npm tools (build:xml, patch:libraries, mimics, build:stormmap).
---

# Modding Try Mode 2.0

`HeroesOfTheStorm_TryMode2.0/` is a clone of `jamiephan/HeroesOfTheStorm_TryMode2.0`: an unpacked `(10)trymemode.stormmap` plus a Node toolchain. A directory junction in `<HotS install>/maps/heroes/singleplayermaps/` makes the game load this folder as Try Mode, so a saved edit shows up the next time you enter Try Mode. No packing is needed. This is the **writable** workspace. `mods/` stays read-only, and you use it only to look up ids and paths (skills `hots-modding`, `hots-resolve`).

Run all `npm` commands from `HeroesOfTheStorm_TryMode2.0/`. Below, `MAP` means `HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap` and `BSD` means `MAP/base.stormdata`.

## 0. Preflight (once per session, before the first in-game test)

1. **`.env`** must exist: copy `.env.example` and set `HEROES_OF_THE_STORM_INSTALL_LOCATION`. Every npm script fails at `checkEnv` without it. **Ask the user** for the install path rather than guessing.
2. **The junction has to point at this clone.** `npm run util:symlink` creates it but skips if one already exists, so an old junction to another checkout stays silently. Check it:
   `powershell -c "(Get-Item '<install>/maps/heroes/singleplayermaps/(10)trymemode.stormmap').Target"`
   If it points somewhere else, tell the user. They must delete or redirect it themselves, because it's outside the workspace.
3. `node_modules/` exists; otherwise run `npm install`.

## 1. XML data mods (most changes)

1. Look up the ids you need with `hots-resolve` (`find`, `show`, `refs`, `tooltip`).
2. Create `BSD/Mods/GameData/<YourMod>/<Name>.xml` as a `<Catalog>`. Write **only the fields you change** on the existing ids. Same id = merge into the game entry, so you don't copy whole entries (merge rules: `hots-modding` → XML-GALAXY.md). For example:
   ```xml
   <CAbilEffectTarget id="MaievFanOfKnives"><Cost><Cooldown TimeUse="0"/></Cost></CAbilEffectTarget>
   ```
   New entries (units, behaviors, abilities) follow `hots-modding` → NEW-HERO.md section A.
3. Run `npm run build:xml` (or `watch:xml`). This **regenerates `BSD/GameData.xml` from `BSD/Mods/**/*.xml` only**, so a catalog stored anywhere else gets dropped from the include list on the next build. Keep every XML under `BSD/Mods/`. The script doesn't validate XML.
4. Check from `D:\heroes-assets`:
   ```bash
   python -I tools/hots/hots.py lint "$MAP" --ignore '*mimic.xml'                     # baseline is 2 errors, both stale Blizzard map data
   python -I tools/hots/hots.py --mod "$MAP" field "Abil,MaievFanOfKnives,Cost[0].Cooldown.TimeUse"   # value with your override applied
   ```
   Mimic files are excluded because they deliberately reference ids from brawl and co-op mods that Try Mode doesn't load. That produces thousands of harmless hits.
5. Test it (section 4).

Your files in `Mods/GameData/<YourMod>/` are **git-ignored** (`.gitignore` ignores `Mods/GameData/*` except the tracked HeroesMod files). They won't show up in `git status`, so use `git add -f` if they should be committed. `GameData.xml` is tracked, so a rebuild shows up as a diff.

## 2. Assets

Put a file at the same relative path the game uses, under `MAP/base.stormassets/`, and the game loads it instead of its own. Example: `Assets/Textures/storm_ui_loading_startup.dds` replaces Try Mode's loading screen. Get the exact path from the XML that references the asset (`hots-resolve show`), or from `mods/heroes.stormmod/base.stormassets/assets/` (stored lowercase there). Save `.dds` files **without mipmaps**.

## 3. Loading a `.stormmod` (e.g. a hero mod built with `hots-modding`)

1. Lint it first (`hots-lint`).
2. Copy it to `<HotS install>/mods/<name>.stormmod`. That's outside the workspace, so confirm with the user first.
3. Add `<Path value="Mods/<name>.stormmod"/>` to `BSD/Includes.xml` (`<Includes id="Mods/HeroesData.StormMod">`). The commented-out lines there list every built-in mod. Uncommenting one loads it, but some crash Try Mode.

## 4. Testing in game

- **Reload**: data and Galaxy changes apply after you fully exit and re-enter Try Mode, or after the `restartgame` chat command.
- **Smoke test**: the loading screen shows Try Mode 2.0, debug messages appear on the left ("Module Loader Lib Initialized"), and typing `hi` in allies/all chat gets a reply with your name. A **"Map script error"** screen means a Galaxy compile error, either yours or from a game patch.
- **Chat commands** (allies/all chat only) put your change on a unit: `adb <Behavior>` (addbehavior), `summon <Unit>`, plus the full reference in `docs/usage/*.md`. The mimic generators wrap every ability (`M<AbilId>` behavior), buff (`MB<BehaviorId>` ability) and model (`UN<ModelId>` unit), so anything in the game can be tried without new XML. Example: `adb MZeratulCleave`. Ultimates may also need `adb Ultimate1Unlocked` / `Ultimate2Unlocked`.

## Galaxy modules, chat commands and the npm tools

For Galaxy scripts, new modules, new chat commands, the usage docs, the mimic generators, `build:stormmap`, or syncing with upstream after a game patch, read [GALAXY-AND-TOOLS.md](GALAXY-AND-TOOLS.md).
