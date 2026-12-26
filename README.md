# LorrieEX Films

A Zack D. Films-style 3D Shorts studio. Two render paths live in this repo:

- **Blender v2 remake (current):** original cast, sets, props, choreography,
  music and edit built entirely with Blender Python scripts in `blender/`,
  rendered on the cloud with EEVEE Next. Deliverables and QA are in
  [README_DELIVERY.md](README_DELIVERY.md), [qa/shot_review.md](qa/shot_review.md)
  and [qa/asset_manifest.csv](qa/asset_manifest.csv); the reference study is in
  [_references/zach_films/STUDY.md](_references/zach_films/STUDY.md).
- **Original Three.js pipeline:** the first Mai Linhi film in `kit/`, rendered
  with headless Chrome/SwiftShader (`preview.html`, `index.html`).

**Film:** How Mai Linhi and Other K-pop Cover Dancers Make Dancing Look So Effortless  
**Channel:** LorrieEX · **Recurring character:** Lorrie  
**Repository:** https://github.com/skyn4391-glitch/lorrieex-films

## Watch and preview

- `index.html` — film landing page. It plays the rendered MP4 when it exists and links to the live preview.
- `preview.html` — the live Three.js engine (4 sub-frames), with captions and narration audio when available.
- `output/lorrieex-mai-linhi-short.mp4` — the final cloud render (1080×1920, 30 fps, H.264 yuv420p, AAC).
- `output/blender-v2-proofs/storyboard.jpg` — the Blender v2 16-shot storyboard, with `motion.mp4`, `motion.jpg` and caption burn-in proof alongside it.
- `blender/episode/project_master.blend` — editable Blender 4.2 project (cast, sets, props, rigs, animation, cameras).
- `output/poster.jpg`, `output/v2/stills/` — poster and representative frames.
- `output/test/contact-sheet.jpg` — the fast 15-frame test sheet used before the full render.

## How it is made

| file | job |
|---|---|
| `style.md` | the locked look, Zack D. Films analysis, cinema-skill lessons, Mai Linhi research, casting and watermark rules |
| `camera.md` | the locked 42° move set, monotone-cubic camera paths, subjects, card flips, sub-frame DoF/motion blur/AA, this film's shot list |
| `story.json` | 19 narration lines, moves, stations, subjects and per-line camera overrides |
| `kit/look.js` | `LOOK`: the locked series values (re-exported from `kit/engine.js`) |
| `kit/cam.js` | lens, moves, monotone-cubic paths, flip transitions |
| `kit/props.js` | materials, procedural textures, LorrieEX watermarks, props |
| `kit/avatars.js` | realistic Rocketbox GLB avatars (ARKit face rigs, Mixamo skeletons, 13 mocap clips), outfit recolour, body shaping, clip-hold pose blending, Lorrie stage overlay |
| `assets/avatars/*.glb` | Microsoft Rocketbox avatars via Avatar Studio (MIT licence): `priya` = Mai Linhi, `mei` = Lorrie and the X-ray body, `olivia` = Nova |
| `kit/anatomy.js` | legacy `TISSUE`, real-scale `DIM`, Fresnel X-ray dancer (reference only) |
| `kit/actors.js` | legacy procedural Lorrie/Mai/Nova rigs (reference only) |
| `kit/sets.js` | studio, isolation lab, beat grid and stage stations |
| `kit/story.js` | timeline, word-synced captions, subjects |
| `kit/engine.js` | scene composition, one-time reflection capture, sub-frame accumulation, bloom/grade/vignette/grain, card flips, captions |
| `tts.py` | edge-tts narration, word boundaries, SFX on visible events, −14 LUFS mix |
| `renderer/render.mjs` | Puppeteer/SwiftShader frame renderer (test sheet + final chunks) |
| `.github/workflows/render-test.yml` | test render on every push to the film files; commits contact sheet, hero and timing |
| `.github/workflows/render-final.yml` | parallel 16-sub-frame cloud render + ffmpeg + GitHub release asset, triggered by a commit with `[final]` or manually |

## Cloud render

1. Push the film changes. The test workflow generates narration/timing, renders 15 frames across every station plus a 1080×1920 hero still, and commits `output/test/contact-sheet.jpg`, `output/test/hero.jpg` and `output/timing.json`.
2. Look at the contact sheet. Adjust `story.json` subjects/camera overrides or `kit/*` if needed.
3. Trigger the final render by committing a small change with `[final]` in the commit message (for example `Render final [final]`) or run **Render final film** from the Actions tab.
4. The final workflow prepares the voice, fans the frames out into 150-frame chunks, encodes `output/lorrieex-mai-linhi-short.mp4` with ffmpeg, publishes a GitHub Release asset and commits the result. The first full run took about two hours on free public-repo runners: the 16-sub-frame 1080×1920 software render was CPU-bound, and the slowest chunk (the opening close-up) took 117 minutes. The finished MP4 is already committed, so no render is needed to watch it.

The project never needs a local build step: `index.html` and `preview.html` are plain static files. `package.json` only holds the Puppeteer renderer dependency.

## Credits and sources

- Method and house rules: the extracted `cinema-skill` kit in `_kit_unpacked/cinema-skill/` (Blender playbook, craft and techniques, recipes). The original zip is preserved in git history.
- Reference style: Zack D. Films public Shorts, including the three 4K reference breakdowns in the brief (seal-gut parka, Martingale strategy, the honest mechanic).
- Subject research: Mai Linhi’s public YouTube channel, `https://youtube.com/@mai_linhi` (729K subscribers, 3.2K videos at the time of research; ILLIT, KATSEYE, IVE, NewJeans, KPOP in public, fancams, one-take covers, bloopers, karaoke and practice-room clips).
- All characters and outfits are original designs. All characters are adults. The rendered 3D scenes are original and contain no third-party footage or music.
- Character avatars: Microsoft Rocketbox library via Avatar Studio (`https://github.com/memoriesrohit/avatar-studio`), MIT licence; the GLB models in `assets/avatars/` are converted from those open assets and the rest of the scene, animation, styling and rendering is original.
