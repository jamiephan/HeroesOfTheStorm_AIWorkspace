---
name: hots-lint
description: Check a HotS mod built outside mods/ for broken references before testing it. Use after creating or editing a work mod (new hero, unit, ability, talent, strings, Galaxy library), or when a mod fails to load or something in it does nothing.
---

# Linting a work mod

```bash
python -I tools/hots/hots.py lint <path/to/work/name.stormmod> [-v]
```

Run it from `D:\heroes-assets`. The tool reads the work mod plus the indexed `mods/` data, and never writes anything. It exits with code 1 if there are errors. `-v` also lists INFO lines, mostly "this id also exists in the game data, so yours merges into or overrides it", which matters when you didn't intend to override something.

## What it checks

- **Structure**: `documentinfo` and `componentlist.stormcomponents` exist. Every `Catalog path` in `base.stormdata/gamedata.xml` exists. Every XML file under `gamedata/` gets loaded (a file outside the top level that isn't listed never loads). XML parses.
- **References**: every field that points at another entry resolves, in the right catalog. "Reference field" isn't a hard-coded list: it's learned from the game data (a field counts as one when ≥95% of its values in the shipped data are existing ids). `Catalog`-qualified fields (`Modifications`, `ReplacementArray`) are checked against the catalog named on the field. `parent=` and token arguments (`abil="..."` on `StormRangeAbilPlusSplat` children) are checked too.
- **Hero wiring**: the `CHero`'s `Unit` exists (default `Hero##id##`), that unit has a `CActorUnit`, and the resolved hero's UI images (mostly `##id##` default paths) exist as assets.
- **Strings**: every `CButton` and `CHero` has its Name string. Every `<d ref>` in the mod's `gamestrings.txt` points at an existing entry and a field that's actually set.
- **Galaxy**: `InitializerFunction`/`DestructionFunction` name an existing function. A `lib<ID>_InitLib` has a matching `<CGame id="Dflt"><TriggerLibs Id="<ID>"/>`. Effect and behavior ids passed to `TriggerAddEventPlayerEffectUsed` / `TriggerAddEventUnitBehaviorChange` exist.

## Working the results

Fix ERRORs first, then rerun until the error count is 0. Treat WARNs case by case: missing hero UI images are expected until you have art.

**Blizzard's own data has dead references.** Linting an untouched copy of `heromods/alarak.stormmod` gives 27 errors, left behind by removed talents (Sustaining Power, Cycle of Discord), a missing knockback behavior, and missing VO entries. When your mod started as a copy of an existing one, lint that original copy too. Errors that also appear there aren't yours, so don't "fix" them by inventing entries.

The work mod has to be its own folder **outside `mods/`**. Both rules from `CLAUDE.md` still apply: `mods/` is read-only, and the lint target is the only thing you edit.
