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

- **Lorrie** — Korean American, 24, dance captain. Hourglass proportions, deep
  crimson satin corset cups and black waist corset, gold buckle, high-cut
  black thong with exposed buttocks, black thigh-high stockings with crimson
  bands, red-soled stiletto heels, sleek high ponytail. Flirty hip pops, hair
  stroke, wrist flourish, smile and wink; strongest jiggle physics.
- **Mina** — 25, grounded anchor in teal hoodie and cargo trousers.
- **Aeri** — 23, expressive stylist in lavender tee and wide trousers.
- **Nova** — 26, trans woman closer in cobalt track jacket and track trousers.

Every dancer carries `jiggle_bust`, `jiggle_bust_side`, `jiggle_glute`,
`jiggle_glute_side` shape keys driven by a spring simulation from pelvis
acceleration and beat pulse.

## Style (Zack D. Films one-to-one grammar)

Cold-open detail insert → fast wide → hard cuts every 0.5–1.7 s → extreme
close-up inserts and reaction shots → low-angle Dutch hero shots → overhead /
high-angle system shot and crane → stage payoff → final wide with the LorrieEX
sign. 37 shots across ~40 s, 108 bpm original soundtrack, cut-synced
whoosh/impact/tick SFX, sentence-case rounded bold captions at ~75% height
(Titan One 92 px, heavy outline and shadow).

Visual overhaul (Zack D. Films study pass): bright high-key daylight studio
with floor-to-ceiling windows, sky and hills backdrop, sheer curtains, mirror
wall with ballet barre, plants, speakers, bench, bags and bottles; closer
medium, insert and face cameras with shallow depth of field, gentle handheld
drift and motion blur; redesigned stylised-real cast (larger expressive eyes,
defined brows and lips, layered hair, matte satin bustier and corset, fabric
stockings, sleek red-soled stilettos, defined sneakers/trackwear); AgX Punchy
grade; every character body-skinned once and garments weighted from the same
clean surface so sleeves and trousers deform without tearing.

## Known limitations

- Characters and sets are original procedural Blender geometry with stylised
  faces/materials (no scanned human assets or external models). This is the
  deliberate Blender-only asset factory required by the bible; the result is a
  clean stylised 3D Short rather than a photoreal human render.
- Music/SFX are synthesised with numpy; narration is edge-tts.
- Cloud render uses software EEVEE Next (CPU); final delivery quality is
  capped by that renderer rather than a path-traced studio.
