---
name: hots-resolve
description: Get actual HotS values from mods/ data. Use when asked for a number (damage, cooldown, health, range, duration), a rendered tooltip, a fully resolved entry after inheritance, a $const value, or what references an id.
---

# Resolving HotS data

Use `tools/hots/hots.py` to get values. Don't work them out by hand: the tool applies the engine's rules (load order, `parent=` and class-default inheritance, field merging, `removed="1"`, `##id##`/`<?token?>` substitution, prefix-math consts). Run it from `D:\heroes-assets` with `python -I`. It only reads `mods/`. The first run builds `.cache/hots-index.pickle` (about 20 s), and later runs take 1–5 s.

```bash
H="python -I tools/hots/hots.py"
$H find '^AlarakDisc'                                  # ids matching a regex, with catalog and class
$H show AlarakDiscordStrike --cat abil --trace         # resolved entry; --trace adds the source file of each field
$H field "Abil,AlarakDiscordStrike,Cost[0].Cooldown.TimeUse"        # -> 8
$H field "100*Behavior,ChoOgreRage,Modification.DamageDealtFraction[Ability]"   # arithmetic works, as in tooltips
$H const '$AbathurLocustLifeDecayRate'                 # every definition and the evaluated value
$H tooltip AlarakDiscordStrike [--raw]                 # Button Name/SimpleDisplayText/Tooltip rendered; also accepts a full String/Key
$H refs AlarakSadismToken [--galaxy]                   # entries (with field paths) and Galaxy lines that use the id
```

`show` with no `--cat` prints every catalog that has the id. A hero usually shares one id between `unit/HeroX` and `actor/HeroX`.

## Reading results

- **Field paths** use the tooltip `<d ref>` syntax: `Field[index].Sub`. The index is a position or an `index=` name (`[Ability]`, `[Life]`). An attribute can be joined to its tag (`Cost[0].CooldownTimeUse`).
- `(not set - engine default)` means no XML in the chain sets the field. The engine falls back to its built-in default, usually 0.
- In tooltips, `[$BehaviorStackCount:...$]`-style placeholders are **runtime** values (stacks, quest progress). They can't be resolved from data, so report them as runtime, not as missing.
- Shown values are **level-1** values. `CHero/LevelScalingArray` lists the fields that scale per level (usually +4% each, `AffectedByOverdrive`) and doesn't change these numbers. When you report one of those fields, say that it scales.
- Talents change values at runtime through `CTalent/AbilityModificationArray` or behaviors. To find what changes an ability, run `refs <AbilId>` and read the `talent/...` hits.

## Load order and map data

By default the tool loads core → heroesdata → every mod in `includes.xml`, which matches a normal game. Battleground and brawl mods only apply on their own maps. Add them with `--mod mods/heroesmapmods/battlegroundmapmods/<map>.stormmod`. A work mod outside `mods/` can be added the same way, so you can preview its values and tooltips.
