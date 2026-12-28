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

Game sounds are **Vorbis `.ogg` at 44.1 kHz** (VO is mono, ambience stereo, ~100–350 kbps) plus some **IMA-ADPCM `.wav`** at 44.1 kHz mono.

```bash
ffmpeg -i in.wav -c:a libvorbis -q:a 5 -ar 44100 [-ac 1] out.ogg
ffmpeg -i in.wav -c:a adpcm_ima_wav -ar 44100 -ac 1 out.wav
```

Sounds are referenced from `CSound/AssetArray File=` in catalog XML. VO lives in `<locale>.stormassets/.../sounds/` and gets referenced as `LocalizedData\Sounds\VO\...`.

## Models and animations (`.m3`, `.m3a`)

Read [M3.md](M3.md) for the import/edit/export workflow, the verified round-trip results, and the export options that matter.

## What can't be authored

- **`.fxe`** (FaceFX lip-sync, a `FACE`/`SC2` header) is a proprietary format with no free authoring tool. Copy and rename an existing `.fxe` of similar length, or ship the VO without one.
- **New art from scratch**: scripted edits of existing assets (recolor, retexture, rescale, re-time, recombine meshes or animations) and simple procedural geometry are fine. Production-quality new models or paintings are not. Say so instead of producing something poor.
- **In-game rendering checks**: everything here is verified structurally (header, counts, re-import). How something actually looks has to be confirmed by the user in Try Mode.
