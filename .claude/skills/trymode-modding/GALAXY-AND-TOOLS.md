# Galaxy modules and the npm tools

`MAP` and `BSD` mean the same as in [SKILL.md](SKILL.md).

## How the map's script loads

```
MAP/MapScript.galaxy   InitLibs() → libTRYM_InitLib()            (BSD/LibTryMeMode.galaxy)
  libTRYM_InitLibraries() → libMODL_InitLib()                    (BSD/Modules/LibModuleLoader.galaxy)
    libMODL_InitLibraries() → libUTIL/libFPSM/libBULM/libFUNY/libUNIT/libPLYR/libFRCM_InitLib()
    libMODL_InitLib() also sets libCore_gv_dEBUGDebuggingEnabled = true (unlocks Blizzard debug triggers)
```

Modules live in `BSD/Modules/Lib*.galaxy` and follow the trigger-editor library shape described in `hots-modding` → XML-GALAXY.md (InitLib → InitLibraries/InitVariables/InitTriggers, `lib<ID>_gt_<Name>_Init` and `_Func`). The ids are `UTIL` Utilities, `UNIT` Units, `PLYR` Players, `BULM` Builder Mode, `FPSM` FPS Mode, `FRCM` Free Camera, `FUNY` Funny, and `MODL` the loader.

## Two ways to edit: pick one per library

- **SC2 Editor (the upstream workflow).** Open `BSD/Modules/Modules_Editor.SC2Mod` (or `BSD/LibTryMeMode_Editor.SC2Mod`), edit the triggers, then View Script (Ctrl+F11) → File → Export over the matching `.galaxy`. Picking the wrong target file stops the map from loading. Heroes-only code goes in a Custom Script action prefixed `//_heroes_replace_//`. Then run `npm run patch:libraries` (or `watch:libraries`) to strip the marker. This route needs the user, because it's GUI work.
- **Text editing the `.galaxy` directly.** This is the one you can do yourself. The catch: the `.SC2Mod` editor project no longer matches, and the next editor export of that library overwrites your edits. Tell the user which libraries you changed by hand. New modules written as text have no editor project, so no export can overwrite them.

**Never open or export `LibModuleLoader` through the SC2 Editor.** Upstream says doing so breaks the whole setup. Edit it only as text.

## Adding a module

1. Create `BSD/Modules/Lib<Name>.galaxy` with a new, unused 4-character id. Grep `BSD` and `mods/` for `lib<ID>_` before using it. Start with `include "TriggerLibs/NativeLib"` and include whatever else you call, using `LibFreeCameraMode.galaxy` (112 lines) as the template.
2. Register it in `LibModuleLoader.galaxy`. Add `include "Modules/Lib<Name>"` next to the other includes (no `.galaxy` extension), and add `lib<ID>_InitLib();` (with the semicolon) at the end of `libMODL_InitLibraries()`.
3. Run `hots.py lint "$MAP" --ignore '*mimic.xml'`. It reports a library whose `InitLib` is never called, plus effect and behavior ids in trigger events that don't exist.

## Chat commands

The pattern from `LibUnits.galaxy`:

```c
TriggerAddEventChatMessage(t, c_playerAny, "summon", false);   // false = prefix match, so arguments are allowed
TriggerAddEventChatMessage(t, c_playerAny, "sum", false);      // every command has a short alias
// in _Func, conditions: StringWord(EventChatMessage(false), 1) == "summon" || == "sum"
// arguments: StringWord(EventChatMessage(false), 2) ...; check them with CatalogEntryIsValid(c_gameCatalogUnit, ...)
// output:   UIDisplayMessage(PlayerGroupAll(), c_messageAreaDebug, StringToText("..."))
```

Use `true` as the last argument for commands without arguments (exact match). Before taking a name, grep the modules and `docs/gen/usage.json` for it, so no two commands share a name.

**Document every new command** in `docs/gen/usage.json`. Each library has `_metadata` plus `commands[]`, and each command has `shortCommand`, `command`, `description[]`, `uiAvailable`, `parameters[]`, and `examples[]`, where examples use `{shortCommand}`/`{command}` placeholders. Then run `npm run build:usagedoc`. It **deletes and regenerates `docs/usage/`**, so never edit those `.md` files directly.

## Heroes vs SC2 natives

Heroes adds natives (`SetTalentEnabled`), and it changes or removes some SC2 ones (`UnitItem`). Code that compiles in the SC2 Editor can still fail with "Map script error". The extracted data doesn't contain native declarations, so check a native by finding an existing call to it: grep `mods/**/*.galaxy` (for example the tutorial `mapscript.galaxy` files under `mods/heroes.stormmod/base.stormmaps/`) and copy the argument types from that call. There's no debug window in Heroes, so debug by printing messages with `UIDisplayMessage(..., c_messageAreaDebug, ...)`.

## npm tools

| Command | Does | Notes |
|---|---|---|
| `build:xml` / `watch:xml` | Regenerates `GameData.xml` from `BSD/Mods/**/*.xml` | Run after adding or removing any XML |
| `patch:libraries` / `watch:libraries` | Strips `//_heroes_replace_//` from `BSD/Modules/**/*.galaxy` | Only needed after SC2 Editor exports |
| `build:mimicabilities` / `mimicbehaviors` / `mimicmodels` / `mimiclib` / `allmimic` | Regenerates the mimic XML and Galaxy from **the game install** (or online CASC with `TOOLS_USE_CASC_ONLINE_MODE=true`) | Upstream CI regenerates and commits these every night. Get them with `git pull` instead of regenerating, which rewrites huge files (BehaviorMimic and ModelMimic are 4–6 MB each) |
| `build:stormmap -- -m <maps> -c <comps> -o <dir>` | Downloads official maps and patches Try Mode 2.0 into them | Compositions: `default`, `spectator`, `XvY`. Rate limits are lifted by `GITHUB_TOKEN` in `.env`. The `--` is required |
| `extract:s2ma` | Dumps the game's `.s2ma` archives to `./s2ma` | |
| `build:usagedoc` / `build:showcasedoc` | Rebuild `docs/usage/` and `docs/showcase/` from `docs/gen/` | |
| `util:symlink` | Creates the install junction | Skips if one already exists |
| `util:clearcasccache` | Deletes the online CASC cache | |

Mimic libs (`ModuleMimicLibs/`, ids prefixed `Mimic*`, chat commands prefixed `m`) are **disabled**. Enabling them means uncommenting `include "ModuleMimicLibs/MimicLibsLoader"` and `libMICL_InitLib();` in `BSD/LibTryMeMode.galaxy`. Upstream says they're incompatible with some maps, so only enable them when asked.

## After a game patch, or syncing upstream

1. If the map shows "Map script error" or the mimics are out of date, `git pull` in `HeroesOfTheStorm_TryMode2.0/` (the nightly CI has usually regenerated the mimics already), then run `npm install`.
2. Run `npm run build:xml` so your own `Mods/` XML is back in `GameData.xml`. A pull can overwrite the tracked `GameData.xml`.
3. Re-extract `mods/` if the reference data needs to match the new patch, then run `python -I tools/hots/hots.py index --rebuild`.
4. Re-lint and re-test.
