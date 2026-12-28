# Audio: authoring, CSound fields, debugging silence

Read this when synthesizing new sounds, filling in a CSound beyond the minimum, or when a sound does not play. The format, encode commands and the registration rule are in [SKILL.md](SKILL.md#audio-ogg-wav). Tool: `tools/hots/sfx.py` (stdlib synthesis primitives, `write()` normalises and encodes in game format, `hero_kit()` = a full 17-sound kit). Worked example: Twilight. Her CSounds are in the Try Mode map's `GameData/SoundData.xml`, between the `Twilight BEGIN`/`END` markers. The CActorSounds that play them, with the same ids, are in `HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap/base.stormdata/Mods/GameData/TwilightMod/TwilightData.xml`. The files are in `MAP/base.stormassets/Assets/Sounds/Heroes/Twilight_Base/`. File naming follows `hots-modding` → STORMMOD.md.

## Synthesis (stdlib only, no numpy)

Render float samples in Python, write a **raw PCM copy** with `wave`, then encode it to IMA-ADPCM as the last step. Keeping the PCM lets you re-encode or audition it without synthesizing again. These recipes worked:

| Sound | Recipe |
|---|---|
| swing, dash | band-passed noise **whoosh**: a one-pole low-pass minus a slower one, with the cutoff swept up and then down over the duration |
| chime, shield | inharmonic **bell** partials (non-integer frequency ratios), each with an exponential decay |
| blade hit | a short noise **snap** plus metal-ring partials that decay quickly |
| boom, impact | a downward sine **sweep** plus low-passed noise |
| kit identity | a **sparkle** layer: scattered short, high bell grains (about 2.6–6.2 kHz) mixed into every sound of the hero |

**Lengths.** One-shots run 0.2–1.5 s. Loops and charges are authored at their full gameplay duration. For example, a 3 s charge has a chime at each tier step.

**Loudness.** Blizzard SFX average about **-10 dB** mean. Raw synth output came out near -17 dB and sounded quiet in game. Fix it with `norm()`: normalise, then apply a tanh soft-limit (drive about 2.2) so peaks sit near -0.3 dB.

## CSound fields

- **Parents:** `_FX_Hero_Spell_Launch`, `_FX_Hero_Spell_Impact`, `_FX_Hero_Spell_End` and `_FX_Hero_Spell_Loop` for abilities, `_FX_Hero_Attack_Launch` and `_FX_Hero_Attack_Impact` for basic attacks. All are 3D world sounds with rolloff from 10 to 20.
- **Optional:** `Volume`, `Pitch`, `PlayDelay`, `VolumeRolloffPoints`. A CSound works without any of them (87 of 726 Blizzard spell sounds omit `Volume`).
- **`Select`** (how one AssetArray entry is picked): `Random` or `Sequential`. If you leave it out, the default is `Shuffle`.
- **`FacialGroup=""`** on every `AssetArray` entry, the way Blizzard writes 7,019 of 7,282 entries (core's `SSoundAsset` default is `Default`). This is for parity only. It was **not** the cause of silence, so don't spend time on it.

How a CActorSound is wired to an ability event is covered by skill `hots-modding`, ACTORS.md. Checking references is covered by `hots-lint`.

## When a sound is silent: A/B in one session

Lint only proves that references resolve. It does not check that a CSound is registered or that the file plays, so a clean lint tells you nothing about audio. First confirm the map-registration rule (skill `trymode-modding`, section 1), because it caused total silence on Twilight. Then split the chain in a single test session:

1. **Point your CActorSound at a Blizzard CSound id.** If it is still silent, the fault is in the actor or event wiring.
2. **Point your CSound at a Blizzard sound file.** If that plays, the fault is in your file. If it doesn't, the fault is in the CSound definition or its registration.
3. **Try different containers** (`.ogg`, plain PCM `.wav`, IMA-ADPCM `.wav`) on different abilities at the same time, so one session tests all of them.
