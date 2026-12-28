---
name: hots-assets
description: Create or modify HotS binary assets with scripts. Use for .dds/.lvl0 textures (convert, recolor, new icons/skins), .m3 models and .m3a animations (import, edit, export through headless Blender), .ogg/.wav sounds, or when deciding which formats can be authored at all (.fxe cannot).
---

# HotS assets

Every output goes in a work folder **outside `mods/`**: a Try Mode `base.stormassets/` or a work mod (skill `trymode-modding`). Originals in `mods/` are only read and copied. Game files are stored lowercase, but XML references them in mixed case (`Assets\Textures\Storm_Hero_Alarak_Base_Diff.dds`). Name an override with the **same relative path** as the asset it replaces, or create a new name and point the XML or model at it.

## Toolchain (installed and verified on 2026-12-28)

| Tool | Location | Used for |
|---|---|---|
| texconv 2026.12.15 (DirectXTex, MIT) | WinGet: `%LOCALAPPDATA%\Microsoft\WinGet\Packages\Microsoft.DirectXTex.Texconv_*\texconv.exe` (not on PATH; `tex.py` finds it) | DDS encode/decode |
| `tools/hots/tex.py` | stdlib Python | `info`, `topng`, `build --like`, `lvl0` |
| Pillow 12.3.0 | `tools/.venv/Scripts/python.exe` | editing image pixels (recolor, resize, composite, text); also reads DXT `.dds` directly |
| Blender **4.5.18 LTS** portable | `tools/blender45/` (official zip, SHA-256 checked) | runs m3studio. **Blender 5.x can't**: 5.0 removed `Action.fcurves`, which m3studio uses |
| m3studio (GPL-2.0) at commit `bef1b08` | `tools/blender/scripts/addons/io_scene_m3studio/` (official GitHub source zip; `PINNED_COMMIT`) | `.m3`/`.m3a` import/export |
| `tools/hots/m3.sh` + `m3blender.py` | | headless model driver, isolated from the user's Blender profile |
| ffmpeg (WinGet) | on PATH | `.ogg` Vorbis, IMA-ADPCM `.wav` |
| custom-hero kit in `tools/hots/` | usage in each file's docstring | `m3fx.py` + `m3fx_recipes.py` (effect models), `texkit.py` (FX textures, PBR body maps, UI images, icons), `sfx.py` (synth + SFX encode), `heroinstall.py` (stage / install / uninstall into Try Mode), `m3inspect.py`, `m3preview.py`, `m3preview_fx.py`, `m3portrait.py`, `montage.py`, `examples/fbx_hero_example.py` |

## Textures (`.dds`, `.lvl0`)

What the game uses (measured on a sample of 3,000): legacy DX9 headers only. **DXT5** (54%) > **DXT1** (32%) > uncompressed 32-bit **BGRA** (14%). Mipmapped textures (models, effects) are power-of-two. UI images usually have **no mips** and can be any size.

```bash
T="python -I tools/hots/tex.py"
$T info  <ref.dds>                                    # format, size, mips, has .lvl0?
$T topng <ref.dds> tools/tmp/work                      # edit the PNG (Pillow), then:
$T build tools/tmp/work/x.png <out>/Assets/Textures/<name>.dds --like <ref.dds>   # same format + mips (+ .lvl0 if ref has one)
$T build in.png out.dds --format DXT5 --nomips         # explicit; BGRA = lossless uncompressed
```

- **Always `--like` the texture being replaced.** A wrong format or mip setting usually still loads, but looks wrong: blurry UI, or a missing alpha channel with DXT1.
- `.lvl0` is the low-resolution streaming copy: the same file with its top mips removed, cut to 64 px. It exists only for mipmapped textures, and some textures don't have one. `tex.py lvl0` makes one that's byte-identical to the game's own in 256 of 263 sampled cases. Ship a `.lvl0` whenever the original has one, or the old low-resolution image can appear before the new one loads.
- Re-encoding through texconv measured 48 dB PSNR against the original, which is visually lossless.
- Pillow: `from PIL import Image; Image.open('x.dds')` works for DXT1/5. Write PNGs and let texconv do the DDS encoding.

## Audio (`.ogg`, `.wav`)

Formats: hero **SFX** are **IMA-ADPCM `.wav`**, 48 kHz mono, **256-byte blocks** (505 samples per block), with only the fmt, fact and data RIFF chunks. **VO and music** are **Vorbis `.ogg`** at 44.1 kHz (VO mono, ambience stereo, about 100–350 kbps). The encoding was not what kept custom sounds silent, but matching Blizzard's header costs nothing. ffmpeg's defaults (1024-byte blocks plus a LIST chunk) do not match it, so pass the flags:

```bash
ffmpeg -i in.wav -c:a adpcm_ima_wav -ar 48000 -ac 1 -block_size 256 -map_metadata -1 -fflags +bitexact -flags:a +bitexact out.wav   # SFX
ffmpeg -i in.wav -c:a libvorbis -q:a 5 -ar 44100 [-ac 1] out.ogg                                                                # VO, music
```

- **Registration.** In Try Mode, a new CSound only plays if it is defined in the map's own `GameData/SoundData.xml`. A CSound in an included `Mods/GameData/` catalog, or in any file of a `.stormmod` loaded through `Includes.xml`, loads, passes lint, and stays silent. Sound files themselves can live in the mod. This was the cause of total silence. See skill `trymode-modding`, section 1.
- **Reference.** XML points at a file through `<AssetArray File="Assets\Sounds\...\X.wav" FacialGroup="" />` on a CSound that inherits from an `_FX_Hero_*` parent. VO is stored in `<locale>.stormassets/.../sounds/` and referenced as `LocalizedData\Sounds\VO\...`.
- **Loudness.** Aim for Blizzard's SFX mean of about -10 dB. Raw synthesized sound comes out much quieter.

Read [AUDIO.md](AUDIO.md) when you **synthesize** sounds (recipes, lengths, loudness), set **CSound fields** (parents, optional fields, `Select`, `FacialGroup`), or **debug silence** (the A/B method).

## Models and animations (`.m3`, `.m3a`)

Read [M3.md](M3.md) for the import/edit/export workflow, export options, and building a hero model from FBX (Ref_ bone orientation). Read [VFX.md](VFX.md) when authoring a new effect model (particles, effect materials, FX textures).

## What can't be authored

- **`.fxe`** (FaceFX lip-sync, a `FACE`/`SC2` header) is a proprietary format with no free authoring tool. Copy and rename an existing `.fxe` of similar length, or ship the VO without one.
- **New art from scratch**: scripted edits of existing assets (recolor, retexture, rescale, re-time, recombine meshes or animations) and simple procedural geometry are fine. Production-quality new models or paintings are not. Say so instead of producing something poor. Procedural effect models and FX textures are fine, and preferred for a custom hero's own VFX ([VFX.md](VFX.md)).
- **In-game rendering checks**: everything here is verified structurally (header, counts, re-import). How something actually looks has to be confirmed by the user in Try Mode.
