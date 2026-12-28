# Showcase

Finished mods built in this workspace. Each one is packaged so you can **drag and drop** it into your own Try Mode 2.0 clone.

## Folder structure

```
showcase/
└── <name>/
    ├── README.md                           what the mod is, credits, install notes
    └── HeroesOfTheStorm_TryMode2.0/        mirrors the root of a Try Mode 2.0 clone
        └── (10)trymemode.stormmap/         only the files the mod adds or changes, at their real paths
            ├── base.stormdata/
            │   ├── GameData.xml            changed: catalog list, includes the mod's files
            │   ├── GameData/...            changed shared catalogs (e.g. SoundData.xml)
            │   └── Mods/GameData/<Name>Mod/  the mod's own catalog XML
            ├── base.stormassets/Assets/    new models, effects, textures, sounds
            └── enus.stormdata/LocalizedData/GameStrings.txt   changed: strings added
```

Each `HeroesOfTheStorm_TryMode2.0` folder holds only that mod's files. All of them sit at exactly the paths they have in the map.

## Installing a showcase

1. Set up the Try Mode 2.0 clone first, using the root [README](../README.md).
2. Drag `showcase/<name>/HeroesOfTheStorm_TryMode2.0` onto the folder that **contains** your clone, and choose to merge folders and replace files. Alternatively, copy the folder's contents into the clone root.
3. Enter Try Mode in game.

**Replaced files.** A few shared files, such as `GameData.xml`, `GameData/SoundData.xml` and `GameStrings.txt`, are copied whole. They match the Try Mode commit named in the showcase's README, plus the mod's additions. If your copies have edits of your own, merge by hand rather than replacing them:

- copy the mod's entries, which are marked in each showcase README;
- then run `npm run build:xml` to rebuild `GameData.xml`.

## Showcases

| Folder | What |
|---|---|
| [`twilight/`](twilight/README.md) | Twilight, the Duskblade: a custom Melee Assassin hero with her own model, VFX, sounds, icons and talents |
| [`f18/`](f18/README.md) | F18, Hornet of the Nexus: a custom Ranged Assassin fighter jet with its own model, VFX, sounds, icons and talents |
| [`rhyal/`](rhyal/README.md) | Rhy-al, Revenger of the Nexus: a Melee Assassin from a HeroesFire concept, a Valeera re-skin with her own VFX, sounds, icons, talents and a Galaxy module |

## Compressing a showcase video

A showcase can include a demo video at `<name>/showcase_video.mp4`, linked from its README. GitHub only accepts files up to 10 MB here, so compress the recording with a two-pass ffmpeg encode first. The commands are for Git Bash. Twilight's video was made this way.

```bash
IN="recording.mp4"                    # the raw recording
OUT="showcase_video.mp4"

# Step 1: analyse the video (only writes a stats log)
ffmpeg -y -i "$IN" -vf fps=30 -c:v libx264 -preset slower -b:v 450k -pass 1 -passlogfile x264pass -an -f mp4 pass1_tmp.mp4

# Step 2: the real encode, using that log
ffmpeg -y -i "$IN" -vf fps=30 -c:v libx264 -preset slower -b:v 450k -pass:v 2 -passlogfile:v x264pass -pix_fmt yuv420p -profile:v high -c:a aac -b:a 64k -movflags +faststart "$OUT"

# Step 3: delete the temporary files
rm -f pass1_tmp.mp4 x264pass*
```

**Choosing `-b:v`.** For a video of a different length, change `450k` in both steps. Work out the number like this:

```
video kbps = (9.5 × 8000 ÷ length in seconds) − 64
```

| Length | `-b:v` |
|---|---|
| 1 min | 1200k |
| 2 min | 570k |
| 2.5 min | 450k |
| 4 min | 250k |

- The formula aims for 9.5 MB so the file stays safely under GitHub's 10 MB limit. The 64 is the audio bitrate.
- Below about 300k the picture starts to look blocky. At that point, trim the video or make it smaller by adding a scale step after the frame rate: `-vf fps=30,scale=1280:-2`. Use that in both steps.
- If the result is over 10 MB, lower the `-b:v` number a bit and run steps 1 and 2 again.
- In Windows cmd instead of Git Bash, put the file names directly in the commands instead of `"$IN"` and `"$OUT"`, and replace `rm -f` with `del pass1_tmp.mp4 x264pass*`.
