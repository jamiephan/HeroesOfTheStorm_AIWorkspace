# Folder structure

All paths are relative to `mods/`. Everything on disk is lowercase.

## Mod layering (load order)

Each mod layer overrides and extends the layers below it:

| Layer | Path | Holds |
|---|---|---|
| Engine base | `core.stormmod` | Default catalog entries (`CHero default="1"` with `##id##` substitution), `NativeLib` (`triggerlibs/nativelib*.galaxy`; `natives.galaxy` is only type documentation), shaders, base textures |
| Main data mod | `heroesdata.stormmod` | Shared catalogs, the original-roster heroes, core trigger libraries, every hero AI tree. Mod ID: `Heroes of the Storm (Data Mod)` |
| Hero mods | `heromods/<hero>.stormmod` | One self-contained mod per newer hero (Alarak onward), plus `herointeractions` |
| Battleground mods | `heroesmapmods/battlegroundmapmods/<map>.stormmod` | Map mechanics, map units, AI think trees, VO. Some maps are split into `<map>` and `<map>data` |
| Modes | `heroesbrawlmods/` (`arenamodemods`, `brawlmapmods`, `heroselectionmods`, `heroesbrawl.stormmod`), `gameplaymods/` (`lootbox`, `progression20`), `testmods/` | Brawls, arenas, loot and progression, dev tests |
| Assets | `heroes.stormmod` | `base.stormassets/assets/` (units, effects, sounds, portraits, textures and more), plus the official unpacked maps in `base.stormmaps/maps/heroes/singleplayermaps/`: `(10)trymemode.stormmap` and `startingexperience/tutorial01`, `tutorialmapmechanics`, `tutorialveteran` |

`heroesdata.stormmod/base.stormdata/includes.xml` is the **loader manifest**. It lists every hero mod plus `HeroesBrawl`, `LootBox`, `Progression20` and `HeroInteractions`. A mod is only loaded if it appears there, in a map's own `base.stormdata/Includes.xml` (same `<Includes id="Mods/HeroesData.StormMod">` format, which is how Try Mode 2.0 adds mods), or as a dependency of something that loads.

## Inside a `.stormmod`

As extracted. To build one yourself, see [STORMMOD.md](STORMMOD.md).

```
<name>.stormmod/
  documentinfo                   XML <DocInfo>: Dependencies (e.g. bnet:...Data Mod..., file:Mods/HeroesData.StormMod), Flags
  componentlist.stormcomponents  Components: GameData, GameText per locale, Triggers, Objects, Cutscenes, FontStyles
  documentheader, objects, triggers, *.version
  triggers                       XML <TriggerData><Library Id="XXXX"> - trigger-editor source for the Galaxy lib
  base.stormdata/
    gamedata.xml                 <Includes><Catalog path="GameData/..."/> - every catalog file this mod loads
    gamedata/*.xml               Catalog XML (data). Sub-folders: <hero>skindata/, <hero>sounddata/
    lib<xxxx>.galaxy, lib<xxxx>_h.galaxy    Compiled Galaxy library (hero mods)
    triggerlibs/                 Galaxy libraries + librarylist.xml (core and heroesdata)
    ai/*.aitree                  Behavior trees (heroesdata holds every hero's AI)
    ui/layout/*.stormlayout      UI frames; descindex.stormlayout includes the others
    ui/fontstyles.stormstyle
    cutscenes/*.stormcutscene    Draft/pick-screen scenes
  <locale>.stormdata/localizeddata/
    gamestrings.txt              Key=Value strings
    conversationstrings.txt      Hero-interaction VO lines
    gamehotkeys.txt              (heroesdata only)
  <locale>.stormassets/assets/   Localized VO .ogg and .fxe (heroes, core only)
```

Binary asset types: `.m3` (model), `.m3a` (animation set), `.dds` (texture), `.lvl0` (lower-mip texture), `.ogg`/`.wav` (audio), `.fxe` (facial animation for VO lines). `assets.txt` in `gamedata/` defines asset path constants.

Locales: `enus dede eses esmx frfr itit kokr plpl ptbr ruru zhcn zhtw`. `teen` exists for assets only.

## Original roster (`heroesdata.stormmod/base.stormdata/gamedata/heroes/`)

There are 48 folders named `<id>data/`. Each holds `<id>data.xml` plus `<id>skindata/` and `<id>sounddata/`. `heroes/common/` holds generic hero cursor, effect, glaze and material-impact data. These heroes have no individual Galaxy library: their trigger logic lives inside the heroesdata libraries (`heroeslib`, `gamelib`, and so on). The UI layouts for both rosters sit in `heroesdata.stormmod/base.stormdata/ui/layout/`.

## Other heroesdata sub-folders

The ones worth knowing: `gamedata/maps/`, `mercenaries/`, `bosses/`, `mounts/`, `lootbox/` (sprays, banners and so on), `announcers/`, `events/`, `tilesets/` (map art and sound sets).
