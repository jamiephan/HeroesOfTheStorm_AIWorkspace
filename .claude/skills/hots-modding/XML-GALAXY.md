# XML and Galaxy logic

## Catalog XML

A catalog file is `<Catalog>` with one child per **entry**. The element name is the class (`CUnit`, `CAbilEffectTarget`, `CEffectDamage`, ...) and `id` is the key. Most gameplay XML is **data-driven SC2 logic**: no code runs, only entries that reference each other.

### Merging and inheritance

- **Same id + same catalog in a later mod = merge.** Fields override, and array elements append. This is how a mod patches shared entries without copying them. For example, Alarak's `configdata.xml` adds `<CConfig id="Config"><MountArray .../></CConfig>`, and its `gamedata.xml` adds `<CGame id="Dflt"><TriggerLibs Id="HALA"/></CGame>`.
- `parent="X"`: inherit every field from entry X, then override.
- `default="1"`: a template entry. Without an `id` it applies to **every** entry of that class; with one it acts as an abstract parent. In defaults, `##id##` is replaced by the inheriting entry's id. For example, `CHero default` sets `<Unit value="Hero##id##"/>`, so `CHero id="Alarak"` resolves to the unit `HeroAlarak` without saying so; the core `CActorSound` default sets `<Sound value="##id##"/>`. Struct types carry defaults too (core `SSoundAsset` sets `FacialGroup="Default"`). When an entry behaves unexpectedly, check the defaults for its class first.
- `removed="1"` on an indexed element removes an inherited element: `<On index="0" removed="1"/>`.
- Arrays: `<Flags index="Name" value="1"/>` sets a named flag. `<AbilArray Link="..."/>` appends.

### Values

- `<const id="$Name" value="..."/>` is a named constant, used as `value="$Name"`. With `evaluateAsExpression="1"` the value is **prefix** math: `*($A $B)`, `/($A $B)`. Resolve these before you report a number.
- Links between catalogs are written `Catalog/Id` inside fields (`Link="Abil/AbathurSymbiote"`). Field paths are written `Entry,Field[index]`, as in `AbilCmd="AlarakDiscordStrike,Execute"` (ability, command).
- Search filters look like `"Enemy;Self,Structure,Dead"`: required flags `;` excluded flags.

### The hero entry graph

```
CHero (Alarak) ─ Unit=Hero##id## ─▶ CUnit (HeroAlarak, parent StormHeroMounted)
 │  HeroAbilArray / TalentTreeArray (Tier 1-7, Column) / LevelScalingArray / SkinArray / VariationArray
 │
CUnit ─ AbilArray ─▶ CAbil* ─ Effect / PrepEffect / CursorEffect ─▶ CEffect* chain
  │     CardLayouts/LayoutButtons (Face=CButton, AbilCmd=abil,cmd, Slot=Ability1..3/Heroic/Trait)
  │     WeaponArray ─▶ CWeaponLegacy ─ Effect ─▶ CEffect*
  │     BehaviorArray ─▶ CBehavior* (passives, tokens, quests)
  │     InitializerFunction / DestructionFunction ─▶ Galaxy functions
  │     AIThinkTree ─▶ AI/<Hero>.aitree (heroesdata/ai/)
  │
CActorUnit (same id as the unit, unitName=...) ─ On Terms="..." Send="..." ─▶ CModel ─▶ .m3/.m3a
CButton (Face) ─ Icon, TooltipAppender ─ strings: Button/Name|Tooltip|SimpleDisplayText/<id>
CTalent ─ Face=CButton, Abil, RankArray/BehaviorArray, AbilityModificationArray (catalog field edits)
CSkin / CModel / CTexture (in <hero>skindata/) ─ skins and tints via ModelMacroRun + TextureSelectById
```

Effect chains are where the logic lives: `CEffectSet` (run several), `CEffectSwitch` (branch on a validator), `CEffectEnumArea` (search an area and apply to each hit), `CEffectCreatePersistent` (delayed or periodic), `CEffectLaunchMissile`, `CEffectDamage`, `CEffectApplyBehavior` / `CEffectRemoveBehavior`, `CEffectModifyUnit`, `CEffectCreateUnit` (`SpawnUnit`). **Validators** (`CValidatorCombine`, `CValidatorPlayerTalent`, `CValidatorUnitCompareBehaviorCount`, ...) gate effects, talents and tooltips. **Accumulators** compute scaling values. A talent usually works by having a validator check `CValidatorPlayerTalent` somewhere along the ability's effect chain.

Point targeting and movement, the two places custom abilities most often go wrong:

- **Clamped point ability** (dash or blink to the cursor without first walking into range): on the `CAbilEffectTarget` set `Range` (max), `MinimumRange`, `CursorRangeFlags index="ClampMin"` and `index="ClampMax"` to `1`, and `Flags index="RangeUseCasterRadius" value="0"`. Pattern: `HeroGenericSelfTeleportAbility`.
- **`CEffectCreatePersistent` offsets** run along the vector `OffsetVectorStartLocation` → `OffsetVectorEndLocation` (End defaults to the target point), and **-Y points toward End**: `DeckardLorenadoLaunchPersistent` (Start `OriginPoint`, `Y="-22"`) travels to the target. When Start and End are the same point (Start `TargetPoint` with the default End), the direction is undefined and the effect goes the wrong way. Use Start `CasterPoint`, End `TargetPoint` to offset along the cast direction.
- **Self-dash**: a `CEffectLaunchMissile` with no `AmmoUnit` launches the caster itself (Lunara's pattern; `TwilightDuskStepLaunch` in `HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap/base.stormdata/Mods/GameData/TwilightMod/TwilightData.xml`).

Actor `On` events (`Terms` = trigger message plus `;` conditions, `Send` = actor message) and the FX, targeting-guide and sound actors they create: [ACTORS.md](ACTORS.md).

### Strings (`gamestrings.txt`)

Format: `Key=Value`, UTF-8 with a BOM. Keys use the default templates: `Hero/Name|Title|Description/<HeroId>`, `Unit/Name/<UnitId>`, `Abil/Name/<id>`, `Button/Name|Tooltip|SimpleDisplayText/<id>`. Tooltip markup:

- `<c val="#TooltipNumbers">` sets a colour style.
- `<n/>` is a newline.
- `<img path=.../>` inserts an icon.
- `<d ref="Effect,AlarakDiscordStrikeDamage,Amount"/>` inserts a live data value. Variants: `ref="$BehaviorStackCount:Id$*2"`, `precision="2"`.

## Galaxy script

Galaxy is SC2's C-like language: no pointers, typed handles (`unit`, `unitgroup`, `point`, `trigger`, `text`), fixed arrays, `include "Path"`. It is generated by the trigger editor, so the code has a regular shape.

### Libraries

- `librarylist.xml` maps a 4-character **library Id** to a file: `Ntve` = NativeLib (core), and in heroesdata `Core` = HeroesLib, `Game` = GameLib, `MapM` = MapMechanicsLib, `AIAI` = AILib, `UIUI` = UILib, `Sond` = SoundLib, `GDHL` = GameDataHelperLib, `Sprt` = SupportLib, `StEx` = StartingExperienceLib.
- A hero mod declares its own Id in `triggers` (`<Library Id="HALA">`), ships `lib<id>.galaxy` plus `lib<id>_h.galaxy`, and activates them with `<CGame id="Dflt"><TriggerLibs Id="HALA"/></CGame>` in its `gamedata/gamedata.xml`.
- Prefixes: `lib<Id>_gv_` globals, `_gf_` functions, `_gt_` triggers, `_gs_` structs, `_ge_` enums, `lv_` locals, `lp_` params. Native API functions have no prefix (`UnitGetType`, `TriggerCreate`). Their declarations are built into the engine and **are not in the extracted data**. Heroes adds some natives (`SetTalentEnabled`) and changes or removes some SC2 ones (`UnitItem`), so the only proof that a native exists in Heroes is an existing call to it: grep `mods/**/*.galaxy` for the name. Find a shared helper by its prefix in the matching library: `libGame_gf_HeroSpawn` is in `heroesdata.stormmod/.../triggerlibs/gamelib.galaxy`.

### Library and trigger shape

```
lib<ID>_InitLib()              → InitLibraries() (calls dependencies' InitVariables) → InitVariables() → InitTriggers()
lib<ID>_gt_<Name>_Init()       → t = TriggerCreate("lib<ID>_gt_<Name>_Func"); TriggerEnable(t,false); TriggerAddEvent...(t, ...)
bool lib<ID>_gt_<Name>_Func(bool testConds, bool runActions)   → conditions under testConds, then actions
```

Common hero patterns:

- **Lazy enable.** The `CUnit` field `InitializerFunction` calls `..._IncrementHeroCountFunction`. When the count reaches 1, it enables that hero's triggers. `DestructionFunction` decrements the count and disables them when it reaches 0. As a result, triggers only run when the hero is in the game.
- **Data → script bridge.** Use `TriggerAddEventPlayerEffectUsed(t, c_playerAny, "<EffectId>")` with a dummy effect (often named `...Dummy`) in the XML chain. `TriggerAddEventUnitBehaviorChange(t, null, "<BehaviorId>", c_unitBehaviorChangeCreate|Destroy|Activate|Deactivate)` works the same way for behaviors.
- **Script → data.** `CatalogFieldValueGet/Set`, `UnitBehaviorAdd`, `UnitCreateEffectUnit`, and `UnitSetTokenCount`.
- **Library hooks.** `libGame_gf_HeroSpawn(t)` for hero spawn (the player comes from `libGame_gf_HeroSpawnPlayer()`). `libCore_gf_IncludeModInitialization(t)` for UI setup. Per-player state goes in arrays sized `[libCore_gv_bALMaxPlayers + 1]`.
- **Custom UI.** `CHero/HeroSpecificUIArray DescName="Alarak/AlarakFrame"` points at the `.stormlayout` frames. Galaxy then uses `DialogControlHookup(libUIUI_gv_heroSpecificStatusContainer, c_triggerControlTypePanel, "AlarakFrame")` to bind them.

## AI trees (`.aitree`)

These are XML `<tree>` files with `<include file="AI/HeroMutator.aitree"/>`, `<mod id=...>` variable blocks and behavior nodes. A unit references its tree with `<AIThinkTree value="AI\Alarak.aitree"/>`.
