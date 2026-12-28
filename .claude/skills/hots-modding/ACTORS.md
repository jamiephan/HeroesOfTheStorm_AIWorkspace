# Actors: effect FX, targeting guides, sound actors

Actors are the client-side layer: they react to gameplay **events** (`On Terms=`) and never change game state. A broken actor fails silently, so wire each one by copying a Blizzard actor that already works. The worked example of every pattern below is `HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap/base.stormdata/Mods/GameData/TwilightMod/TwilightData.xml` (custom hero, verified in game).

## Events and hosts

`<On Terms="<event>; <conditions>" Send="<message>"/>`. The event decides **where** a `Send="Create"` actor lives (its host):

| Event | Host |
|---|---|
| `Effect.<id>.Start; At Caster` | the caster |
| `Effect.<id>.Start; At Target` | the effect's target unit/point |
| `Behavior.<id>.On` / `.Off` | the unit carrying the behavior. A non-stacking buff (`MaxStack 1`, `RefreshStack`) fires On/Off once, however often it is refreshed |
| `Abil.<id>.SourceCastStart`, `WeaponStart.<weapon>.AttackStart` | the casting/attacking unit |

Messages: `AnimPlay`, `Create`, `Create <OtherActorId>` (spawn a second actor), `Destroy` / `Destroy Immediate`, `StatusSet`, `SetOpacity`, `AnimBracketStop BSD`. Timers: `Send="TimerSet 1.000000 Die"` with a handler `Terms="TimerExpired; TimerName Die"` (use one as a fallback stop for continuous FX).

## Effect FX (`CActorModel` + `CModel`)

| Kind | `CActorModel parent` | `CModel parent` | Lifetime |
|---|---|---|---|
| One-shot (cast, impact) | `StormModelAnimationStyleOneShotUnit` | `OneShotSpellFX` | plays Birth via the BSD bracket, destroys itself |
| Continuous (buff, channel, trail) | `StormModelAnimationStyleContinuousUnit` | `BuffFX` | Birth → Stand loop → Death; end it with `Send="AnimBracketStop BSD"` |

The `...Unit` parents need a **unit** host. For FX at a **ground point** with no unit (a delayed bomb, a persistent's warning disc, an area search's explosion), use `StormModelAnimationStyleOneShot` / `StormModelAnimationStyleContinuous`. Write the event without `; At Target`, or with `; At Effect`, and leave out unit `HostSiteOps`. Blizzard does this in `KaelthasFlamestrikeWarning` and Abathur's `...SearchArea.Start; At Effect`. F18's Carpet Bombing art was missing until its bomb actors were switched this way.

An actor without `<Model>` uses the `CModel` with its own id. The `.m3` side (Birth/Stand/Death clips, attachment bones): skill **`hots-assets`**.

`HostSiteOps Ops="..."` places the actor on its host:

- `SOpAttachOrigin` (feet) or `SOpAttachCenter` (chest; use for impacts on a target).
- `SOpForwardTargetPoint` aims along caster → effect target point. It is undefined when the target point is the caster's own position; aim at a point offset from the caster instead.
- `HoldPosition="1" HoldRotation="1"` freeze the actor where it spawned (cast FX that must not follow the hero). `HoldRotation` alone keeps ground sigils from spinning with the unit.
- Attached FX take the orientation of the host model's `Ref_` attachment bone. If every effect on one hero is tipped over, the hero's model is at fault (skill **`hots-assets`**, M3.md), not the actors.

## Targeting guides and range splats

A custom ability shows **no** cursor shape or range indicator until you add one. One actor per ability, `abil="<AbilId>"`:

| Shape | Entry | Size comes from |
|---|---|---|
| Cone | `<CActorArc parent="StormGuideVisualArcFantasy" abil="X"/>` | the abil's `CursorEffect` (a `CEffectEnumArea` with `Arc`/`Radius`) |
| Dash / skillshot lane | `<CActorQuad parent="StormGuideVisualQuadDownFantasy" abil="X">` + `<Height/>` `<Width/>` | its own fields; no CursorEffect needed (`DVaPilotTorpedoDashGuide`) |
| Circle (AoE at cursor) | `<CActorSplat parent="StormGuideVisualCircle" abil="X"/>` (`AlarakLastLaughCursorSplat`) | not verified on a custom hero; copy the Blizzard example |
| Range ring | `<CActorRange id="R" parent="StormRangeAbilPlusSplat" abil="X"/>` **plus** `<CActorSplat id="RSplat" parent="StormRangeSplat"><Scale value="<range>"/>` | the splat's `Scale` |

The range parent creates `##id##Splat`, so the splat id must be exactly the range id + `Splat`. Range splats also show on `ButtonHoverOn`, which is the only way to preview an instant (no-target) ability's radius.

## Sound actors (data side)

The chain is `CActorSound` → `CSound` → audio file. Encoding and file facts: skill **`hots-assets`**.

```xml
<CActorSound id="MySpellSound" parent="SoundOneShot">
  <On Terms="Effect.MySpellLaunch.Start; At Caster" Send="Create"/>
  <Sound value="MySpell_Launch"/>          <!-- omitted: core default is <Sound value="##id##"/> -->
</CActorSound>
<CSound id="MySpell_Launch" parent="_FX_Hero_Spell_Launch">
  <AssetArray File="Assets\Sounds\MySpell_Launch.wav" FacialGroup=""/>
</CSound>
```

- CSound parents: `_FX_Hero_Spell_Launch` / `_Impact` / `_End` / `_Loop`, `_FX_Hero_Attack_Launch` / `_Impact`.
- `FacialGroup=""` clears the core `SSoundAsset` default `FacialGroup="Default"`, which is for VO lines with `.fxe` files.
- Sounds can also come from the model: a `CModel`/`.m3` event fires them (Alarak's attack impact has no CActorSound). Search for a hero's sound ids with `refs` before assuming a CActorSound exists.
- **In a map (Try Mode)** a new CSound only registers from the map's own `GameData/SoundData.xml`; one in an included catalog file is silently ignored. Placement: skill **`trymode-modding`**.

## When an actor does nothing

Isolate with **A/B swaps**: replace one link at a time with a known-good Blizzard id (point your CActorSound at a Blizzard CSound; point your CSound at a Blizzard file; point your actor's event at a Blizzard effect) and wire several variants to different abilities so one game session tests them all. The link whose swap brings the effect back is the broken one. Then check the `default="1"` entries for that class (see `##id##` in [XML-GALAXY.md](XML-GALAXY.md)): a template default you did not override is the usual culprit.
