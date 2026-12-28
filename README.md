# HeroesOfTheStorm_AIWorkspace

A workspace for modding Heroes of the Storm (HotS) with an AI coding agent (Claude Code). It brings together:

- **`mods/`**: the game data extracted from your HotS install. It is read-only reference material.
- **`HeroesOfTheStorm_TryMode2.0/`**: a clone of [Try Mode 2.0](https://github.com/jamiephan/HeroesOfTheStorm_TryMode2.0). This is where changes are built and tested in game.
- **`tools/`**: scripts to query and lint the data and to author assets (textures, models, VFX, sounds).
- **`.claude/skills/`**: instructions that teach the agent how HotS data, Try Mode and the asset formats work.

> [!WARNING]
> **Experimental, and Windows only.** The toolchain depends on Windows binaries (`texconv.exe`, the Windows build of portable Blender, the HotS client itself) and Git Bash paths. It is tested on Windows 10 only, and nothing here is supported or stable. Keep backups of anything you care about.

## Layout

```
HeroesOfTheStorm_AIWorkspace/
├── CLAUDE.md                     agent rules (mods/ is read-only, search scoping, id naming)
├── .claude/
│   ├── settings.json             denies agent edits under mods/
│   └── skills/                   hots-modding, hots-resolve, hots-lint, hots-assets, trymode-modding
├── mods/                         extracted game data (git-ignored, never edited)
├── HeroesOfTheStorm_TryMode2.0/  Try Mode 2.0 clone (its own git repo)
├── tools/
│   ├── casc_extract.mjs          bulk CASC extractor (see step 3)
│   ├── hots/                     hots.py (query/lint), tex.py, m3.sh, m3fx.py, sfx.py, stormdoc.py, ...
│   ├── blender/scripts/addons/   m3studio add-on (.m3 import/export)
│   ├── blender45/                portable Blender 4.5 (git-ignored)
│   ├── .venv/                    Python venv with Pillow (git-ignored)
│   ├── dl/                       downloaded archives and their checksums (git-ignored)
│   └── tmp/                      scratch output (git-ignored)
├── showcase/                     finished mods packaged to drag into a Try Mode clone (see showcase/README.md)
├── work/                         scratch and backup copies of mods (git-ignored)
└── .cache/                       hots.py index cache
```

## Requirements

- Windows 10 or 11
- Heroes of the Storm installed through Battle.net
- [Git for Windows](https://git-scm.com/download/win), which includes Git Bash. The scripts assume a Bash shell.
- [Node.js](https://nodejs.org/) (tested with v24) for Try Mode's tooling and `@jamiephan/casclib`
- Python 3.10 or later. `hots.py` uses only the standard library.
- [Claude Code](https://claude.com/claude-code), to use the skills
- Optional, for asset work: texconv, ffmpeg, Blender 4.5 with m3studio, and Pillow (step 5)

## Setup

The commands below run in **Git Bash**. Set `HOTS` to your install folder, which is the one that contains `HeroesData/`, `Support64/` and `Versions/`:

```bash
HOTS="C:/Program Files/Heroes of the Storm"
```

### 1. Clone this workspace

```bash
git clone <this-repo-url> HeroesOfTheStorm_AIWorkspace
cd HeroesOfTheStorm_AIWorkspace
```

### 2. Clone Try Mode 2.0

`HeroesOfTheStorm_TryMode2.0/` is a separate repository. It is recorded here only as a commit pointer, not as a submodule, so clone it yourself:

```bash
rm -rf HeroesOfTheStorm_TryMode2.0   # only if an empty placeholder folder exists
git clone https://github.com/jamiephan/HeroesOfTheStorm_TryMode2.0
cd HeroesOfTheStorm_TryMode2.0
npm ci
cp .env.example .env                 # then set HEROES_OF_THE_STORM_INSTALL_LOCATION=$HOTS
npm run util:symlink                 # junction: <HotS>/maps/heroes/singleplayermaps/(10)trymemode.stormmap -> this clone
cd ..
```

Once the junction exists, the game loads Try Mode straight from the unpacked `(10)trymemode.stormmap` folder. A saved edit shows up the next time you enter Try Mode, with no packing step. `util:symlink` skips creating the junction if one already exists, so confirm it points at this clone:

```bash
cmd //c dir //AL "$(cygpath -w "$HOTS/maps/heroes/singleplayermaps")"
```

See Try Mode's own [docs](HeroesOfTheStorm_TryMode2.0/docs/tools.md) for its npm tools (`build:xml`, mimic generators, `build:stormmap`).

### 3. Extract the game files into `mods/` with `@jamiephan/casclib`

[`@jamiephan/casclib`](https://www.npmjs.com/package/@jamiephan/casclib) reads the game's CASC storage at `$HOTS/HeroesData`. Try Mode's `npm ci` has already installed it.

**The CLI** is good for looking around and pulling a few files:

```bash
CASC="npx --prefix HeroesOfTheStorm_TryMode2.0 casclib"   # or: npm i -g @jamiephan/casclib, then use `casclib`
$CASC info "$HOTS/HeroesData"
$CASC list "$HOTS/HeroesData" --mask 'mods\heromods\alarak.stormmod\*.xml'
$CASC cat  "$HOTS/HeroesData" 'mods\core.stormmod\base.stormdata\databuildid.txt'
```

Storage names are lowercase and use backslashes (`mods\heroesdata.stormmod\base.stormdata\...`), which is the layout `mods/` expects. `extract` writes one file to a path whose parent must already exist, and it never overwrites. A list-and-extract loop therefore works:

```bash
$CASC list "$HOTS/HeroesData" --mask 'mods\core.stormmod\base.stormdata\*.txt' | tr -d '\r' |
while IFS= read -r f; do
  p="${f//\\//}"; mkdir -p "$(dirname "$p")"
  $CASC extract "$HOTS/HeroesData" "$f" "$p"
done
```

Each `extract` call starts a new process and reopens the storage, which takes seconds per file. **For the full tree (~1.2M files)**, use `tools/casc_extract.mjs`. It uses the same package's library API, opens the storage once, and writes the same lowercase paths:

```bash
# everything (large: mostly audio and .fxe facial animation; takes a long time)
node tools/casc_extract.mjs "$HOTS/HeroesData" . 'mods\*'

# or only the data files the query tools need (much faster)
node tools/casc_extract.mjs "$HOTS/HeroesData" . 'mods\*.xml' 'mods\*.galaxy' 'mods\*.txt'
```

The script skips files that already exist, so an interrupted run resumes when you run it again. In a test, 1,051 files from `core.stormmod` extracted this way matched an existing `mods/` tree byte for byte. After a game patch, extract into an empty folder and swap it in rather than mixing builds.

Then build the query index:

```bash
python -I tools/hots/hots.py index --rebuild
python -I tools/hots/hots.py show AlarakTelekinesis    # smoke test
```

### 4. Treat `mods/` as read-only

`mods/` is the reference copy, and nothing in it is ever edited. `CLAUDE.md` states this as a hard rule, and `.claude/settings.json` denies the agent's edit tools there. Changes go into the Try Mode map or into `work/`.

### 5. Asset tools (optional; Windows binaries)

Download only from official sources, and record each archive's checksum in `tools/dl/`.

| Tool | Install | Used by |
|---|---|---|
| texconv (DirectXTex) | `winget install Microsoft.DirectXTex.Texconv`. `tex.py` finds it in the WinGet packages folder, so it doesn't need to be on PATH. | `.dds` encode/decode |
| ffmpeg | `winget install ffmpeg` (on PATH) | `.ogg`/`.wav` sounds |
| Blender **4.5.18 LTS**, portable zip | Get [blender-4.5.18-windows-x64.zip](https://download.blender.org/release/Blender4.5/) and check its SHA-256 (`a30713554b8f...a6c34`, in `tools/dl/blender-4.5.18.sha256`). Unzip it to `tools/blender45/`. Blender 5.x does **not** work, because m3studio uses `Action.fcurves`, which 5.0 removed. | `tools/hots/m3.sh` |
| m3studio add-on | Already vendored in `tools/blender/scripts/addons/io_scene_m3studio/` from [Solstice245/m3studio](https://github.com/Solstice245/m3studio), pinned at commit `bef1b08` | `.m3`/`.m3a` import/export |
| Pillow | `python -m venv tools/.venv && tools/.venv/Scripts/pip install Pillow==12.3.0` | image editing |

`m3.sh` runs Blender with `--factory-startup` and its own scripts folder, so your normal Blender preferences and add-ons are never read or changed.

## Using it

Open Claude Code in the workspace root. The skills load on demand:

| Skill | For |
|---|---|
| `hots-modding` | where hero, ability and actor data lives, catalog XML, Galaxy, `.stormmod` layout, authoring a new hero |
| `hots-resolve` | actual values: damage, cooldowns, resolved entries, rendered tooltips, `$const` values |
| `hots-lint` | checking a mod for broken references before testing in game |
| `hots-assets` | textures, models, VFX and sounds |
| `trymode-modding` | putting changes into Try Mode and testing them in game |

The usual loop:

1. Look up the ids in `mods/`.
2. Write the data into `HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap/base.stormdata/Mods/GameData/<Name>Mod/`, using Blizzard's file naming (Alarak's mod is the model).
3. Run `npm run build:xml`.
4. Lint the map with `python -I tools/hots/hots.py lint "HeroesOfTheStorm_TryMode2.0/(10)trymemode.stormmap" --ignore '*mimic.xml'`. The current baseline is 2 errors and 4 warnings, all from Blizzard's own data.
5. Enter Try Mode in game.

## Notes

- Heroes of the Storm and its data belong to Blizzard Entertainment. Extracted game files (`mods/`) are for local use and must not be redistributed. Third-party assets, like the model in the Twilight showcase, are included only with the owner's licence and need the attribution given in that showcase's README.
- Many original heroes use dev codenames as ids, for example `Barbarian` for Sonya and `Wizard` for Li-Ming. `CLAUDE.md` lists them.
