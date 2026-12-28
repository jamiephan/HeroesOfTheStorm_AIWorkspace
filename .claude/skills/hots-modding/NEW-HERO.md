# Creating a new hero or unit

All output goes in a working folder **outside `mods/`**, for example `D:\heroes-assets\work\<name>.stormmod\`. Use an existing hero mod as the **template** and copy its file structure, not just its ideas. `heromods/alarak.stormmod` is the reference used below: one Galaxy library, a custom UI panel, talents, skins. For a pet or summon pattern, look at `JunkratRIPTire` in `heromods/junkrat.stormmod`. Pick an internal id (`Myhero`) and a 4-character library Id (`HMYH`) that don't collide with anything already in `mods/`. Grep for both before using them.

Work through the steps in order. Each step is done when every id it introduces resolves to an entry, either one you wrote or one already in `mods/`.

## A. A plain unit (summon, pet, minion)

1. **`CUnit`** with a fitting parent: `StormSummonActive` (controllable), `StormSummonPassive`, `StormSummonFigment`, `StormHeroPet`, `MISSILE_INVULNERABLE` (missiles), or `StormPowerup`. Set `LifeStart`/`LifeMax`, `Speed`, `Radius`, `AbilArray` (`stop`/`attack`/`move` plus custom abilities), `WeaponArray`, `BehaviorArray`, `CardLayouts/LayoutButtons`, and `AIThinkTree` if it acts by itself.
2. **`CActorUnit`** with the same id and `unitName="<id>"`. Parent: `StormMinionStandard`, `StormUnitBase` or `GenericUnitStandard`. Add `Model`/`BuildModel`/`PlacementModel` pointing to a **`CModel`** whose `Model` path is a `.m3` file. Reusing an existing model path from `heroes.stormmod/base.stormassets/assets/` is fine.
3. A **spawn path**. Usually that's a `CEffectCreateUnit` with `SpawnUnit`=<id>, reached from an ability's effect chain. It can also be `ProducedUnitArray` on the creating ability.
4. **String** `Unit/Name/<id>=` in `enus.stormdata/localizeddata/gamestrings.txt`.

## B. A hero

1. **Mod skeleton.** Copy these from `heromods/alarak.stormmod` (the minimum set, binary header files and asset layout: [STORMMOD.md](STORMMOD.md)):
   - `documentinfo`, which depends on `bnet:Heroes of the Storm (Data Mod)/0.0/999,file:Mods/HeroesData.StormMod`.
   - `componentlist.stormcomponents`.
   - `triggers`, with the Library Id changed.
   - `base.stormdata/gamedata.xml`, which lists your catalog files.
2. **Unit.** In `gamedata/<id>data.xml`, add `CUnit id="Hero<Id>" parent="StormHeroMounted"` (the name must be `Hero` + the CHero id). Give it life, regen, `Radius`/`InnerRadius`, `AbilArray`, `WeaponArray` → `CWeaponLegacy` (parent `StormHeroFastWeapon` or similar), `BehaviorArray`, `CardLayouts` (slots `Ability1`, `Ability2`, `Ability3`, `Heroic`, `Trait`), `HeroPlaystyleFlags` and `AIThinkTree`.
3. **Abilities.** Per ability:
   - A `CAbil*` (`CAbilEffectTarget`, `CAbilEffectInstant`, ...) with `Cost` (`Vital index="Energy"`, `Cooldown TimeUse`), `Range` and `Effect`, plus `CmdButtonArray index="Execute" DefaultButtonFace=<button>`.
   - The effect chain (`CEffectSet` → `CEffectEnumArea` / `CEffectLaunchMissile` → `CEffectDamage` parent `StormSpell` ...).
   - A `CButton` (parent `StormButtonParent`) with `Icon`.
   - A matching `LayoutButtons` entry on the unit.
4. **Trait and passives.** Use `CBehavior*` entries (`CBehaviorBuff`, `CBehaviorTokenCounter` parent `StormQuestToken`). Reference them from the unit's `BehaviorArray` and show them as `LayoutButtons Type="Passive" Slot="Trait"`.
5. **Talents.** For each one, add:
   - A `CTalent`: `Face`, `Abil`, `RankArray/BehaviorArray`, `AbilityModificationArray`.
   - Its `CButton`.
   - A `CValidatorPlayerTalent` wherever the talent changes logic.
   - A slot in `CHero/TalentTreeArray Talent= Tier="1..7" Column=`. Look at Alarak for the column count each tier usually has.
6. **Hero.** Add `CHero id="<Id>"` with `AttributeId` (4 characters, unique), `Role`/`RolesMultiClass`, `Melee`, `HeroAbilArray` (Abil + Button, flags `ShowInHeroSelect`/`Heroic`/`Trait`), `HeroicAbilArray`, `TalentTreeArray`, `LevelScalingArray` (use 0.04 per level for life, regen and damage entries), `DefaultMount`, `AllowedMountCategoryArray`, `Ratings`, `Difficulty`, `ReleaseDate`, `TalentAIBuildsArray`, `SkinArray`/`VariationArray`. Anything you leave out comes from `##id##` defaults. Those include **texture paths** (`UI_targetportrait_Hero_##id##.dds`, `storm_ui_ingame_heroselect_btn_##id##.dds`, ...). Either provide those textures or override the fields.
7. **Art**, split the way Alarak does it (file names: [STORMMOD.md](STORMMOD.md#naming-follow-alarak)):
   - In `<Id>Data.xml`, next to the gameplay data: the `CActorUnit id="Hero<Id>" parent="StormHeroStandard"` with its `On` events, plus per ability, following [ACTORS.md](ACTORS.md), its FX actors, a **targeting guide or range splat** (none appears without one), and its sound actors.
   - In `<Id>SkinData/<Id>BaseData/<Id>BaseData.xml`: the `CModel` entries (a `CModel default="1"` common model with `RequiredAnims`), plus `CSkin` entries for skins and tints.
   - In `<Id>SoundData/<Id>BaseSoundData.xml`: the `CSound` entries. For a mod tested through Try Mode they must go in the map's `SoundData.xml` instead (`trymode-modding` §3).

   Complete example: Twilight, at `HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap/base.stormdata/Mods/GameData/TwilightMod/`.
8. **Galaxy library** (only if the data can't express the logic). Write `lib<id>.galaxy` and `lib<id>_h.galaxy` following the shape in [XML-GALAXY.md](XML-GALAXY.md):
   - The Increment/Decrement count functions, wired up through `InitializerFunction`/`DestructionFunction`.
   - Triggers driven by dummy effects.
   - `<CGame id="Dflt"><TriggerLibs Id="<LibId>"/></CGame>` in the mod's `gamedata/gamedata.xml`.
9. **UI** (optional): `ui/layout/<id>.stormlayout` plus `descindex.stormlayout`, `CHero/HeroSpecificUIArray`, and a Galaxy `DialogControlHookup` call.
10. **AI**: `AI/<Id>.aitree`, which includes `AI/HeroMutator.aitree`. Copy a hero with a similar kit.
11. **Strings** in `enus.stormdata/localizeddata/gamestrings.txt`:
    - `Hero/Name|Title|Description/<Id>`
    - `Unit/Name/Hero<Id>`
    - `Abil/Name/<abil>`
    - `Button/Name|Tooltip|SimpleDisplayText/<button>` for every button, talents included.
12. **Registration.** Put these inside your own mod so the original files stay untouched (catalog merge appends):
    - `<CConfig id="Config"><HeroArray value="<Id>"/></CConfig>` adds the hero to the roster.
    - Add mounts with `MountArray` if needed.
    - Loading: heroesdata's `includes.xml` can't be edited (and lives in read-only `mods/`). Load the mod through a map's own `base.stormdata/Includes.xml` instead. For testing that's Try Mode 2.0: put the unpacked mod folder in `<HotS install>/mods/` and add `<Path value="mods/<name>.stormmod"/>`. See the **`trymode-modding`** skill.

## Final check

Run the **`hots-lint`** skill (`python -I tools/hots/hots.py lint <work-mod>`) and keep going until it reports 0 errors. Preview resolved values and tooltips with `python -I tools/hots/hots.py --mod <work-mod> tooltip <ButtonId>` (see **`hots-resolve`**).
