# Rhy-al: deviations from the concept / SPEC

Each entry says what differs and why. Values not listed follow SPEC.md exactly.

## Abilities

- **Release the Power (R2) base damage.** The slash deals 150 + 50% of the recorded damage. The concept has only the
  recorded part, which can be 0 (SPEC asks for this base).
- **Release the Power anim.** No looping Spell Channel anim while it is active, because she keeps walking and
  attacking. A channel loop would freeze her walk/attack anims. Only the aura FX shows the window, and the slash plays
  Spell N.
- **Recording damage (R1/R2) is done in Galaxy** (`galaxy/LibRhyAl.galaxy`). Data cannot add a damage amount to a
  token. Counterattack records 1.5x the damage that landed during the stance, which equals the 60% it prevented. This
  is measured after armor, and shields absorbing part of a hit count as landed. Without the module the Shockwave deals 0
  and the slash deals 150.
- **Counterattack cancel** is a separate button that shows in the Heroic slot during the stance ("End
  Counterattack"). Re-pressing R ends it. Stop/move orders do not end it, because the stance disables move and attack.
  The stance also ends early when she is stunned, silenced, put in stasis or killed (Shockwave still becomes available
  unless she died).
- **Shockwave shape.** Eight R 1.0 searches 0.9 apart along a 7.5 line (one hit per enemy), timed to the visual missile
  (speed 15). It covers 7.5 x 2 with slightly rounded edges.
- **Kunais Storm** has a 0.5 s cooldown (SPEC). The stack count shows as a buff counter (`RhyAlKunaiStacks`, 6 stacks).
  It is not a charge count on the button. The button is usable only while `RhyAlKunaiReady` is present.
- **Slash Strike walls.** "Ignores terrain" exists only with Swap Knight. Untalented, the cast fails if the walking path
  to the point is longer than 10 (`RhyAlSlashStrikePathRange`), so she cannot dash over walls. The 0.5 s wind-up
  disables moving and attacking.
- **Rapid Assault** lands 1.5 past the target on the caster-target line ("behind"), with a 2 placement radius when that
  spot is unpathable.
- **Swing** knockback is a 0.25 s push (ApplyForce 8 per 1/16 s, Butcher Ruthless Onslaught pattern). It travels about 2
  but is not an exact distance. The arc is 120 degrees with reach 2.5. Swing hits count for Alpha Kill and Death Shot.

## Trait

- **Trial lock / level 10 change.** Locks the first time she damages an enemy Hero (`RhyAlTrialLocked`). Both Heroic
  talents grant `RhyAlTrialSecondChance`, which removes the lock once. It locks again on the next Hero damage. The D
  button is disabled while locked (not hidden).
- **Trial of Decline** "slows attack speed" uses `StormDamageReductionAttackSpeedSlow` (-20%, 1 s) on every basic attack
  target, Heroes or not.
- **Trial of Stone** max-Health stacks are kept while she switches Trials. They are disabled, not lost, while another
  Trial is active.

## Talents

- **Wild Hunt.** "Next ability +100% damage" is a 2 s window of +100% Ability damage after casting an ability from
  stealth or a bush. Wild Hunt runs before the cast decloaks her, so the empowered ability is the one that was cast.
  It works on Q, W, E, R1 and R2. Eyes Bolt cannot trigger it.
- **Phases Blade** quest: on each Hero takedown, the permanent bonus rises to the current stack count, max 20 (Galaxy).
  Stacks last 10 s (+2 stacks vs Heroes).
- **Thirsty Hunter / Slaughter** need Galaxy for takedown and victim role. The victim's ExpandedRole maps Tank/Bruiser to
  armor, Healer/Support to shield, and everything else to damage. "Latest only" removes the other two bonuses.
- **Shadow Shape** quest: 10 hits on enemy Heroes per ability (Q, W, E teleport strike; Swing does not count), 30 total. The echo lands 2.5
  in front of her facing 1 s after any basic-ability cast (12.5 / 37.5 dmg, untalented). It uses
  `OffsetFacingFallback CasterUnit`. Check the echo position in game.
- **Sustain.** The concept's "refresh when all abilities' cooldowns reset" is replaced by SPEC's version: Q/W uses add a
  stack (max 5), and E consumes them for +50% per stack on the teleport strike.
- **Rain-cross** quest counts every Kunais Storm hit on an enemy Hero (100). The cast FX is drawn 25% larger with the
  talent.
- **Death Shot.** Every enemy Hero hit by a Basic or Heroic ability grants 1 Kunai stack. Kunais Storm costs 20.
- **Executioner.** The empowered attack buff lasts 6 s (the concept gives no window). It carries the ability that armed
  it. A kill by that attack resets that ability's cooldown (Rapid Assault shares its cooldown with the Swap Knight long
  version).
- **Swap Knight.** Each buff lasts 10 s (the concept gives no window). The "after E" Slash Strike is an instant teleport
  to the point (no wind-up or dash), which is how it ignores walls. The long Rapid Assault is a separate ability shown
  in the E slot while the buff is up.
- **Slash of Fate.** Heal = 30% of the inner-area damage dealt to Heroes (leech on the inner hit). Radii +20% (2.5 to 3,
  1.25 to 1.5). Inner damage 150 to 300.
- **Drain Hit.** Each Hero hit adds +25% heal to the NEXT cast (max +100%), using two alternating counters so hits only
  count for the next cast.
- **Mending Strikes.** Bonus damage and heal are 1.5% of max Health (3% vs Heroes). The bonus damage counts as basic
  attack damage.
- **Alpha Kill** also triggers on kills by Swing. Refund = cooldown reset + 60 mana.
- **Eyes Bolt.** Teleports to any point within 7 (the concept says "to a bush"). It does not require one, per SPEC.
- **Advance Counterattack.** Each absorbed instance gives -1 s cooldown and +1% Shockwave damage (multiplier
  1 + 0.01 x hits).
- **Huntress.** -1 s per enemy hit by the slash plus -1 s per damage instance recorded during the window (Galaxy). The
  re-cast (teleport 7.5 + slash) is in the Heroic slot for 3 s after the closing slash, and the second slash does not
  open another window.
- **Final Strike.** 33% of the 120 base attack = 40 damage around her (R 1.5). It scales with level. It ignores armor
  (`ArmorMitigationRule None`) and bypasses shields (`ResponseExclusionFlags Shield`). Two counter stacks inside 3 s,
  then the third attack triggers.

## Presentation

- No voice-over lines exist, so the unit actor has no VO SoundArray / AbilSoundArray (defaults from StormHeroStandard).
- Universe is Nexus (`Retro`), and the Universe icon is the Nexus store icon.

## Fixes after in-game testing (2026-12-29)

- **Trial lock vs training dummies.** Try Mode's `TargetHeroDummy` counts as a Hero, so hitting it locked the Trait
  and greyed out D. Damage to `TargetHeroDummy` now still triggers the Wind/Decline on-hit effects but never locks the
  Trial. The lock is now a visible debuff, "Trial Locked", so a greyed-out D explains itself.
