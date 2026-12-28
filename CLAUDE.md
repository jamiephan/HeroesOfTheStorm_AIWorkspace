# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## HARD RULE: `mods/` is read-only

**Never create, edit, move, rename, or delete anything under `mods/`.** This applies to every tool: Edit/Write, and shell commands (`sed -i`, `>`/`>>` redirects, `mv`, `rm`, `cp` into it, `touch`, `git checkout`, archive extraction, formatters, and so on). It is the reference copy of the extracted game data and there is no backup or version control. If a task needs modified files, copy them to a folder **outside** `mods/` (for example `D:\heroes-assets\work\`) and change the copy. Scripts and output files also go outside `mods/`. If a request would require writing into `mods/`, stop and ask the user first.

## What this is

`mods/` holds game files extracted from Heroes of the Storm (HotS). HotS runs on the StarCraft II engine, so everything follows SC2 mod conventions: XML data catalogs, Galaxy script, and SC2 asset formats. Blizzard's `.StormMod`/`.StormMap` archives have been unpacked into folders with the same names. This is not a source project. There is no build, lint, or test tooling and no git repo. The work here is reading, searching, and analyzing data.

## Working at this scale

- About 1.2M files. Most are audio (`.ogg` and `.wav`, ~750k) and facial-animation `.fxe` files (~330k). They sit under `heroes.stormmod/*.stormassets` and `core.stormmod/*.stormassets`.
- Always scope searches to `*.stormdata` folders and filter by type (`glob: "**/*.xml"`, `**/*.galaxy`, `**/gamestrings.txt`). A search over all of `mods/` without a filter is very slow. Avoid `du`, `find .`, and similar commands on the whole tree.
- File and folder names on disk are **all lowercase**. References inside files use mixed case (`GameData/AlarakData.xml`, `Mods/HeroMods/Alarak.StormMod`, `Assets\Textures\...dds`). Lowercase a reference before resolving it to a path.

## Writable workspace: Try Mode 2.0

`HeroesOfTheStorm_TryMode2.0/` is a git clone of the community Try Mode 2.0 map (Node toolchain plus an unpacked `(10)trymemode.stormmap`). The game loads it through a junction in the HotS install, so this is where mods get built and tested. Use the **`trymode-modding`** skill.

## Commands

`tools/hots/hots.py` (stdlib Python, read-only on `mods/`) is the query and lint tool. Run it with `python -I tools/hots/hots.py <find|show|field|const|tooltip|refs|lint> ...` from the repo root. The index cache goes in `.cache/`, and `index --rebuild` refreshes it after re-extracting `mods/`. Skills `hots-resolve` and `hots-lint` cover its use.

Asset tools (`tools/hots/tex.py`, `tools/hots/m3.sh`, portable Blender 4.5 in `tools/blender45/`, a Pillow venv in `tools/.venv`) are covered by the **`hots-assets`** skill. Test output goes in `tools/tmp/`, and downloads are kept in `tools/dl/` with their checksums.

## Layout in one line

`core.stormmod` (engine defaults, native Galaxy API) → `heroesdata.stormmod` (main data mod, original-roster heroes, core trigger libs, all AI trees) → `heromods/*` (newer heroes, one mod each) → map, brawl and gameplay mods. `heroes.stormmod` is mostly assets. A hero's data is in `heroesdata.stormmod/base.stormdata/gamedata/heroes/<x>data/` **or** `heromods/<x>.stormmod/`, so check both.

For the full folder structure, the catalog XML and Galaxy logic, and the steps for creating a hero or unit, use the **`hots-modding` skill** (`.claude/skills/hots-modding/`).

## Internal IDs vs. display names

Many original heroes use dev codenames for catalog IDs and folder names. Examples: `Barbarian`=Sonya, `Crusader`=Johanna, `DemonHunter`=Valla, `Wizard`=Li-Ming, `Monk`=Kharazim, `WitchDoctor`=Nazeebo, `Necromancer`=Xul, `Amazon`=Cassia, `Dryad`=Lunara, `Medic`=Lt. Morales, `Tinker`=Gazlowe, `L90ETC`=E.T.C., `SgtHammer`=Sgt. Hammer, `LostVikings`=The Lost Vikings, `NexusHunter`=Qhira, `MeiOW`=Mei, `TheFirelords`=Ragnaros. To map between them, look up `Hero/Name/<Id>=` in `gamestrings.txt`.
