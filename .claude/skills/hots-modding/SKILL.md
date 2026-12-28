---
name: hots-modding
description: Heroes of the Storm / SC2-engine data in mods/. Use when locating or explaining hero, unit, ability, talent, effect, behavior or actor data; reading catalog XML or Galaxy trigger code; wiring ability FX, targeting guides or sound actors; navigating or packaging a .stormmod folder; or authoring a new hero or unit.
---

# HotS modding

`mods/` holds the extracted Heroes of the Storm game data. HotS runs on the StarCraft II engine. **`mods/` is read-only**: new or modified files go in a working folder outside it (for example `D:\heroes-assets\work\`), and existing files are used only as references to copy from.

Pick the reference that matches the task:

- **Where something lives**, i.e. which mod, which folder, and what loads what: [FOLDERS.md](FOLDERS.md)
- **How the data works**: catalog XML (entries, inheritance, links, consts, strings) and Galaxy script (libraries, triggers, how XML and Galaxy hook into each other): [XML-GALAXY.md](XML-GALAXY.md)
- **Actors**: effect FX, targeting guides and range splats, sound actors, and isolating an actor that does nothing in game: [ACTORS.md](ACTORS.md)
- **Creating a new hero or unit**, as an ordered checklist: [NEW-HERO.md](NEW-HERO.md)
- **Packaging work as its own `.stormmod`** (minimum files, catalog loading, asset paths, where it must live, moving content out of a map): [STORMMOD.md](STORMMOD.md)

## Tracing an entry

Everything is linked by string `id`. To explain any piece of data, follow it like a **tracer**: find the entry, then search for each id it references, and keep going until you reach engine parents (`Storm*`, `MISSILE_*`, entries with `default="1"`).

```
Grep pattern: id="AlarakDiscordStrike"      glob: **/*.stormdata/**/*.xml
Grep pattern: AlarakDiscordStrike           glob: **/enus.stormdata/**/gamestrings.txt
```

For final values (inheritance, consts, rendered tooltips), use **`hots-resolve`** (`tools/hots/hots.py`) rather than working them out by hand. To check a work mod, use **`hots-lint`**.

Look for a hero's data in two places: `heroesdata.stormmod/base.stormdata/gamedata/heroes/<x>data/` for the original roster, and `heromods/<x>.stormmod/` for heroes from Alarak (2016) on. Folder names are lowercase, internal ids are CamelCase, and many ids are codenames (`Barbarian` = Sonya). `Hero/Name/<Id>=` in `gamestrings.txt` gives the display name.

Unless the user asks for a single locale, read strings from `enus.stormdata`.
