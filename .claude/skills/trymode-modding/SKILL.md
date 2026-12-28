---
name: trymode-modding
description: Modify the Try Mode 2.0 map in HeroesOfTheStorm_TryMode2.0/ and test changes in game. Use when overriding hero/ability/unit data in Try Mode, adding XML, Galaxy modules or chat commands, installing a custom hero or replacing assets, loading a .stormmod into Try Mode, debugging a change that lints clean but does nothing in game, or running its npm tools (build:xml, patch:libraries, mimics, build:stormmap).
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
3. Run `npm run build:xml` (or `watch:xml`). This **regenerates `BSD/GameData.xml` from `BSD/Mods/**/*.xml` only**, so a catalog stored anywhere else gets dropped from the include list on the next build. Keep every XML under `BSD/Mods/`, with one exception, below. The script doesn't validate XML.
4. Check from `D:\heroes-assets`:
   ```bash
   python -I tools/hots/hots.py lint "$MAP" --ignore '*mimic.xml'                     # baseline: 2 errors + 4 warnings, all pre-existing Blizzard data
   python -I tools/hots/hots.py --mod "$MAP" field "Abil,MaievFanOfKnives,Cost[0].Cooldown.TimeUse"   # value with your override applied
   ```
   Mimic files are excluded because they deliberately reference ids from brawl and co-op mods that Try Mode doesn't load. That produces thousands of harmless hits. Anything above the baseline is yours. Reaching the baseline proves only that references resolve (blind spots: `hots-lint`).
5. Test it (section 4).

**The exception: new `CSound` entries go in `BSD/GameData/SoundData.xml`.** A CSound anywhere else loads without error and passes lint, but it never registers, so it stays silent even when it points at a Blizzard file. That includes an included `Mods/GameData` catalog and **any file of a `.stormmod` loaded through `Includes.xml`**, whether it's the mod's `GameData/SoundData.xml` or an Alarak-style listed `<Id>SoundData/...` file. `preload.xml` entries don't change this. All of this was confirmed in game on 2026-12-28 with Twilight, by A/B tests. Every other type works from `Mods/` and from such a mod, including `CActorSound`s that play a CSound defined in `SoundData.xml`. Keep the CSounds in their own source file and have your deploy step rewrite a marked block in `SoundData.xml` idempotently (`tools/hots/heroinstall.py` does this from a `map_sounds` file). `build:xml` doesn't touch that file. Encoding and CSound fields: `hots-assets` → AUDIO.md.

Your files in `Mods/GameData/<YourMod>/` are **git-ignored** (`.gitignore` ignores `Mods/GameData/*` except the tracked HeroesMod files). They won't show up in `git status`, so use `git add -f` if they should be committed. `GameData.xml` is tracked, so a rebuild shows up as a diff.

## 2. Assets

Put a file under `MAP/base.stormassets/` at exactly the path the XML references, and the game loads it. That works both for **new** paths (your own textures, hero `.m3`, effect `.m3`, `.wav`) and for **replacing** a game file at its existing path. Example: `Assets/Textures/storm_ui_loading_startup.dds` replaces Try Mode's loading screen. Get an existing path from the XML that references it (`hots-resolve show`), or from `mods/heroes.stormmod/base.stormassets/assets/` (stored lowercase there). Save `.dds` files **without mipmaps**. Texture paths baked inside an `.m3` must also exist under `Assets/Textures/`; lint doesn't read them (`hots-lint`). Authoring the files: `hots-assets`.

## 3. Installing a custom hero

### Into the map (the preferred way; no install-folder access needed)

The user prefers this over a separate `.stormmod`: everything stays in the Try Mode clone.

| What | Where | Note |
|---|---|---|
| Catalog XML | `BSD/Mods/GameData/<Hero>Mod/`, using Alarak's file names: `<Hero>Data.xml` (data and all actors), `<Hero>SkinData/<Hero>BaseData/<Hero>BaseData.xml` (CModels), `ConfigData.xml` (roster entry) | then `npm run build:xml`, which lists every XML under `BSD/Mods/` recursively. Naming table: `hots-modding` → STORMMOD.md |
| New `CSound`s | marked block in `BSD/GameData/SoundData.xml` | section 1 |
| Textures, models, effects, sounds | `MAP/base.stormassets/Assets/...` with Alarak-style names (`Sounds/Heroes/<Hero>_Base/`, `Storm_FX_<Hero>_Base_*`, `Storm_Hero_<Hero>_Base`) | section 2 |
| Strings | merged by key into `MAP/enus.stormdata/LocalizedData/GameStrings.txt` | keep UTF-8 with BOM and CRLF line endings |
| Hero registration | `<CConfig id="Config"><HeroArray value="<Hero>"/></CConfig>` in your XML | without it the hero isn't selectable |

Install with `tools/hots/heroinstall.py <hero.json> stage|trymode|uninstall` (config format in its docstring; keep the sources and the JSON in `work/<hero>/`). It is re-runnable: strings merge by key, `GameData.xml` lines are added once, the sound block is rewritten between markers, and it refuses any path under `mods/`. `uninstall` removes exactly what `trymode` added. Lint the staged mod (`hots-lint`, expect 0 errors), then the map (section 1).

What a first custom hero is easily shipped without, so check before the first test: targeting splats and range guides (`hots-modding`), sounds on every ability, and its own VFX rather than reused game effects (`hots-assets`).

### As a separate `.stormmod` in the install

Use this only when the user asks for it: Twilight was moved back into the map at the user's request on 2026-12-28. Build the mod by `hots-modding` → STORMMOD.md. If the hero was first installed into the map, remove the map-side copy at the same time (it lists what).

1. Lint it first (`hots-lint`).
2. Put the unpacked folder at `<HotS install>/mods/<name>.stormmod` (create `mods/` if missing). That's outside the workspace, so confirm with the user first.
3. Add `<Path value="mods/<name>.stormmod"/>` to `BSD/Includes.xml` (`<Includes id="Mods/HeroesData.StormMod">`). Do this in the same step as 2: a line pointing at a missing mod can break the map loading. The commented-out lines there list every built-in mod. Uncommenting one loads it, but some crash Try Mode.
4. Put the mod's **CSounds in a marked block in `BSD/GameData/SoundData.xml`** (section 1). The mod's own CSounds are ignored. The `.wav` files and the `CActorSound`s stay in the mod, which plays them fine. Linting the mod alone reports its sound actors as "exists only as actor" (info), because the CSounds it uses live in the map.
5. Restart the game. Confirmed working 2026-12-28 with Twilight: a hand-built folder mod with a `stormdoc.py` header, catalogs, strings and assets, plus only its CSound block in the map. `Includes.xml` is tracked, so the line shows up in `git status`.

## 4. Testing in game

- **Reload**: have the user **restart the game** after every deploy; that reliably picks up new data, assets and sounds. For data and Galaxy edits alone, fully exiting and re-entering Try Mode, or the `restartgame` chat command, is enough.
- **Smoke test**: the loading screen shows Try Mode 2.0, debug messages appear on the left ("Module Loader Lib Initialized"), and typing `hi` in allies/all chat gets a reply with your name. A **"Map script error"** screen means a Galaxy compile error, either yours or from a game patch.
- **Chat commands** (allies/all chat only) put your change on a unit: `adb <Behavior>` (addbehavior), `summon <Unit>`, plus the full reference in `docs/usage/*.md`. The mimic generators wrap every ability (`M<AbilId>` behavior), buff (`MB<BehaviorId>` ability) and model (`UN<ModelId>` unit), so anything in the game can be tried without new XML. Example: `adb MZeratulCleave`. Ultimates may also need `adb Ultimate1Unlocked` / `Ultimate2Unlocked`.
- **Clean lint, nothing happens in game**: A/B isolate in **one** session, since each round trip costs a restart. Give each ability a different variant of the suspect piece (Q points at a known-good Blizzard id, W uses the moved or rewritten definition, E adds the extra fields), deploy once, and ask the user which abilities work. Mark every test edit with a `SOUND TEST`-style comment, and remove them all once the answer is in. Which link to swap for actors and sounds: `hots-modding` → ACTORS.md, "When an actor does nothing".

## Galaxy modules, chat commands and the npm tools

For Galaxy scripts, new modules, new chat commands, the usage docs, the mimic generators, `build:stormmap`, or syncing with upstream after a game patch, read [GALAXY-AND-TOOLS.md](GALAXY-AND-TOOLS.md).
