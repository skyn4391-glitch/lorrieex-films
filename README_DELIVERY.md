# LorrieEX — Blender v2 remake delivery

**Film:** How Mai Linhi and Other K-pop Cover Dancers Make Dancing Look So Effortless  
**Channel:** LorrieEX · **Runtime:** ~40 s · **Frame:** 1080 × 1920, 30 fps, H.264/AAC  
**Production bible:** `_bible_v2/LorrieEX_ZachInspired_Production_Bible/`  
**Reference study:** `_references/zach_films/STUDY.md` and `_references/zach_films/analysis/`

## Deliverables

| deliverable | path |
|---|---|
| final MP4 (repo/preview) | `output/lorrieex-mai-linhi-short.mp4` |
| final MP4 master (release v2.0.0) | GitHub Release `v2.0.0` asset `master_short.mp4` |
| editable Blender project | `blender/episode/project_master.blend` |
| storyboard + proofs | `output/blender-v2-proofs/storyboard.jpg`, `01_hook_detail.png` … `16_final_hero.png` |
| storyboard / motion test | `output/blender-v2-proofs/motion.mp4`, `motion.jpg`, `caption-test.jpg` |
| stills / poster | `output/v2/stills/*.jpg`, `output/poster.jpg` |
| captions | `output/v2/captions.ass`, `output/v2/captions.srt` |
| audio report | `output/v2/audio-report.txt`, `output/v2/preview-audio.m4a` |
| scripts | `blender/*.py` |
| QA | `qa/shot_review.md`, `qa/asset_manifest.csv` |

## Rebuild (cloud, no local Blender needed)

- Test build: push a change under `blender/**` → **Blender v2 build and storyboard**
  workflow builds characters/sets from scratch in Blender 4.2, bakes the
  animation, renders the 16-frame storyboard, a 4 s motion test and a caption
  burn-in check, then commits artifacts.
- Final film: commit a change with `[v2final]` in the message
  (`Blender v2 final film` workflow): prepare → 16 parallel EEVEE Next chunks of
  76 frames at 1080×1920 16 samples → ffmpeg H.264 High / yuv420p / AAC 192k,
  ASS caption burn-in, release v2.0.0 upload, and commit.

## Cast (all fictional adults 21+)

- **Lorrie** — Korean American, 24, dance captain. Realistic Rocketbox avatar
  styled with a deep crimson satin stage top and high-cut crimson shorts, black
  waist corset with gold buckle and crimson trim, black thigh-high stockings
  with garters, red-soled stiletto pumps, long dark hair. She gets the strongest
  bust/glute jiggle physics, expressive ARKit smile/wink and the performance
  clips on every cut.
- **Mina** — 25, grounded anchor in a tinted casual outfit.
- **Aeri** — 23, expressive stylist in a tinted dark outfit.
- **Nova** — 26, trans woman closer in blue shirt and black skirt.

Every dancer is a rigged Rocketbox adult (MIT) driven by real mocap clips
(Confident, Wave, Cheer, Clap, Argue, Idle and more) with a fresh clip and
held pose on every shot cut, plus bust/glute spring jiggle shape keys and ARKit
facial expressions.

## Style (Zack D. Films one-to-one grammar)

Cold-open detail insert → fast wide → hard cuts every 0.5–1.7 s → extreme
close-up inserts and reaction shots → low-angle Dutch hero shots → overhead /
high-angle system shot and crane → stage payoff → final wide with the LorrieEX
sign. 37 shots across ~40 s, deep male narrator, 108 bpm original soundtrack,
cut-synced whoosh/impact/tick SFX, bold Poppins ExtraBold white captions with
heavy dark outline at ~74% height, a subtle LorrieEX corner watermark, and a
cinematic film pass (teal/orange balance, contrast curve, sharpening, vignette
and fine film grain).

Visual overhaul (Zack D. Films study pass): realistic MIT-licensed Rocketbox
scanned cast with ARKit faces and real mocap clips, a fresh clip/held pose on
every cut, recentred on every floor mark; Lorrie styled in deep crimson stage
top and high-cut shorts with black corset, gold buckle, crimson trim, gartered
thigh-high stockings and red-soled stilettos; bright high-key studio with
windows, mirror wall + barre, plants, speakers, bench, bags and bottles, plus
a pastel LED stage with truss and moving heads; closer medium/insert/face
cameras with shallow depth of field, handheld drift and motion blur.

## Known limitations

- The cast uses the pre-made Rocketbox scanned avatars (hair and clothing
  atlases recoloured per character); sets, props, Lorrie's overlay, lighting,
  cameras, edit, music and sound design are original Blender/numpy assets.
- Music/SFX are synthesised with numpy; narration is edge-tts.
- Cloud render uses software EEVEE Next (CPU); final delivery quality is
  capped by that renderer rather than a path-traced studio.
