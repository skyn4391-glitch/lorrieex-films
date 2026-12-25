# The locked look — LorrieEX Films style bible

This is the series contract. The values below are repeated in `kit/look.js` and re-exported as `LOOK` from `kit/engine.js`. They are not changed per video. Per-video choices live in `story.json` (narration, stations, subjects and small camera overrides only).

## 1. Locked values

| | value |
|---|---|
| Frame | 1080 × 1920, 30 fps, H.264, yuv420p |
| Lens | 42° vertical field of view, subject centred at 44% of frame height |
| Backdrop | screen-space radial gradient: centre `#98bfd0`, edge `#58abc5` (no floor line, no horizon) |
| Fog | `#6db3ca`, from 2.2 m to 7.5 m |
| Hemisphere light | sky `#f4fbff`, ground `#9a8478`, intensity 0.8 |
| Key light | warm `#ffe8d0`, intensity 2.0, direction (-0.9, 2.3, 1.5), soft shadows (jittered) |
| Sky fill | `#dff2ff`, intensity 0.85 |
| Reflections | studio + set captured once, intensity 0.6 |
| Motion blur | shutter 0.5 of a frame (180°), sub-frame accumulation; whip moves 1.5× |
| Depth of field | focus on the subject; aperture 0.0042 at macro, falling to 0.0005 on wide shots |
| Sub-frames | 4 per frame in preview, 16 in final (blur, focus, soft shadows and anti-aliasing all come from these) |
| Bloom | strength 0.1, radius 0.5, threshold 0.92 |
| Grade | soft highlight shoulder from 0.72, saturation 1.08, grain 0.012 |
| Vignette | edge brightness 0.93 |
| Captions | Fredoka 600, 70 px, white, dark outline `rgba(38,36,36,.95)` 7 px, centred at 78% of height, max 3 words, lower-case as spoken, word-synced |
| Transitions | continuous camera; card flip to a station; whip with blur. No fades, no hard cuts |
| Sound | voice only + optional effects on visible events; −14 LUFS, true peak under −1.5 dB; no music |

## 2. Why every video looks like the same series

- **One room, one light rig, one finish.** The cyan cyclorama, warm key, cool sky fill, heavy bloom threshold and soft highlight shoulder are the series signature. A new topic gets new props and stations, never a new grade.
- **One lens.** The camera never zooms; 42° vertical FOV is fixed. Framing changes by moving along `az / el / fill` only.
- **The subject always sits at 44% of frame height.** This leaves the bottom quarter for the caption (78%) and keeps the platform UI from covering the action.
- **The surface language is clean and slightly glossy.** Anything organic uses `wet(color)`, dry things use `matte(color)`, see-through walls use `membrane(color, opacity)`, and hard objects use `std(color, roughness, metalness)` from `kit/props.js`.
- **Tissue colours live in `TISSUE`** (`kit/anatomy.js`): skin, dermis, fat, muscle, bone, cartilage, organ, artery, vein, nerve. Reuse them for every body shot.
- **No text or labels inside the 3D scene** except the LorrieEX watermarks. Captions carry the words. Arrows (`makeArrow`) and glowing 3D geometry carry meaning.
- **Every pixel is built from sub-frames.** Motion blur, depth of field, soft shadow jitter and anti-aliasing all come from accumulating 4 preview / 16 final samples. Nothing is a flat overlay.

## 3. What was learned from Zack D. Films

These notes come from the three reference Shorts analysed in the brief (seal-gut parka, Martingale strategy, the honest mechanic) and from the public Zack D. Films Shorts feed.

### Camera and pacing
- No static tripod shots. The camera is a weightless jib + macro probe; it starts on a tiny prop detail, cranes up and then continues travelling.
- Wide-to-macro continuous cranes are the opening move (dollar bill → penny in the Martingale film). One continuous move is more expensive-looking than several cuts.
- Whip transitions last only 8–10 frames (~0.3 s). The action swaps inside the blur: pose changes, props change, even the location changes without a readable jump cut.
- Over-the-shoulder → portal push-in: push past a foreground shoulder into the subject (toward a thought bubble, an X-ray view or a screen).
- Top-down orbital tracking is used for explaining systems (cash sorting, counts, zones). The overhead angle makes the diagram read instantly.
- Shallow depth of field on props and faces; macro shots have heavy background bokeh. Focus is always on the hero object or the eyes.

### Character presentation
- Stylised semi-realistic adults: realistic proportions, readable poses, slightly clean skin, no pore-level noise.
- Hair is groomed and layered (cards, ponytails, long silhouettes), never a helmet.
- Pose-to-pose animation with anticipation, overshoot and settle. Motion is readable and theatrical, not subtle mocap.
- IK hand-to-prop contact: hands wrap around the object on contact frames. Eyes and brows lead the reaction.
- Facial expressions are exaggerated for readability: wide eyes + raised inner brows + open mouth on surprise; furrowed brows and downturned mouth on loss; puffed cheeks on effort; a single raised brow on a smirk.
- Constant micro-life: blinks, eye darts toward the active prop, breathing, tiny head and shoulder motion even when a line is held.

### Environments
- **Mode A — signature studio cyclorama.** Seamless cyan-blue curved backdrop and floor (`#55b4d0`–`#6bb9d3`), glossy floor with roughness variation, soft-edged specular reflections and crisp contact shadows. Even motion-graphic beats (counters, arrows, cards) stay inside the lit 3D studio so they cast real reflections and glow onto the floor.
- **Mode B — focused diorama sets.** Only what the camera sees is built in detail: an Arctic shore, a dock, water, a sewing rack; or an auto-shop bay with lifts, a red sedan, a tow truck, a tool chest. Dressing is concentrated where the frame looks.
- **Hero prop materials.** Copper is metallic with roughness 0.22–0.30; cash has crisp printed-paper roughness ~0.75; fresh organic material is wet with clearcoat; dried membrane is matte and crinkly; clothing has visible woven bump. Flat colour reads as fake, so every hero material gets a texture, roughness break-up or weave.

### Lighting and colour
- Three-point rig: warm-neutral key at ~45° front-side, cool sky/environment fill, subtle rim to separate hair and shoulders. Contact shadows stay readable.
- Punchy, clean contrast; lifted midtones; high saturation on hero props and outfits against cool teal/cyan backgrounds.
- Sampled palettes from the references:
  - Arctic survival: `#587B94`, `#294D67`, `#C9C3BF`, `#9D9DA2`, `#928072`, `#65615C`, `#513B34`, `#110E0F`.
  - Cyan studio explainer: `#6BB9D3`, `#55B4D0`, `#40A4BF`, `#1F4B5D`; coral shirt accent `#A44F2E`; skin/cash/neutral `#B49A77`, `#BECBC5`, `#B7BAA1`.
  - Auto-shop fable: teal-grey sky and denim `#6E9398`, `#95A8AE`, `#5A6669`; concrete and charcoal `#2B2B2A`, `#111E28`, `#06080C`; interior tan and wood `#7F7771`, `#4E403D`.

### Signature 3D explainer language
- 3D thought-bubble portals: soft emissive spheres pop in, leading to a sculpted frosted-cloud frame that houses a miniature 3D object.
- Fresnel X-ray shell: outer shell becomes translucent cyan glass; the target component pulses bright emissive red/coral three times.
- Fresnel highlight glow: a temporary magenta/purple rim (`#B042FF`) flashes on a hero prop (stick, shifter) to direct the eye instantly.
- Floating 3D counters and zones: glowing numbers rise above cash stacks; translucent blue UI cards and red/green tabletop mats sit on the tabletop, not as a flat overlay.
- Our series adapts these into: joint rings that pulse on each spoken body part (isolation lab), eight-count pads and half/double-time rings (beat grid), a core orb that pulses through the outfit, rep rings that stack one by one, and four colour-coded cover arches that light on the four group names. Text inside the scene stays limited to the LorrieEX watermark; captions carry the explanation.

### Narrative formula
- 0–3 s hook: start mid-action, no greeting, no throat-clearing. The first frame is a macro detail and the first sentence is already a claim.
- Middle 60–75%: rapid causal chain (then → next → once → before → finally, or a doubling sequence). Every clause triggers a visual state change.
- Final 15–20%: concise rule or ironic reversal. The last line should be quotable on its own.
- Sentences are short, present tense, and easy to cut into 2–4 word caption chunks.
- Subtitle chunks sit in the bottom third (~78% down), centred, bold, white with a dark outline, max 3 words, popping in on the spoken cadence.
- Voice: tight close-mic, deadpan/informative, no music; micro-SFX (ding, pop, click, whoosh) timed to visible events.

## 4. What was learned from the cinema-skill zip

The supplied `cinema-skill.zip` is a Blender production method. Its house rules still apply to this Three.js pipeline and were used as a checklist.

- **Agree on a picture first.** Fix the frame that carries the idea before building the whole animation. In this repo the equivalent is the test sheet (`output/test/contact-sheet.jpg`) and the hero still (`output/test/hero.jpg`), rendered before the final.
- **One idea per shot.** Reveal elements one after another, never all at once. Every clause gets one visual beat.
- **Vertical video is recomposed, not cropped.** 9:16 is designed tall; subjects are brought closer and stacked vertically; keep the action and captions out of the top and bottom platform UI bands.
- **Never a 3D demo on black.** Use a lit backdrop, a clear key direction and fog/haze so the subject sits in air. Our screen-space cyan gradient, fog 2.2–7.5 m and softboxes do this.
- **Light with a key, a rim and a little fill.** A subject lost in black is missing, not moody. The cool rim light separates hair and shoulders from the backdrop.
- **Edge glow must not look cheap.** A flat uniform halo reads as a demo. Use a thin Fresnel rim + layered haze or a real rim light. Our `fresnelMaterial` and staged bloom do this.
- **Texture over flat colour.** Paper fibres, wood grain, worn metal, smudged glass, dust. We use noise roughness maps, weave bump maps, floor scuff gradients, hair gloss and skin sheen.
- **Very little grain.** Let the image stay clean. Our grain is 0.012 and is added after the grade, not baked into every material.
- **Floating displays are real objects at different depths.** They must parallax against the subject. Our isolation HUD panels sit at three depths and bob independently.
- **Check the first, middle and last frame.** Camera, labels and hero props must be inside frame for the entire move. Our camera framing is checked at the keyframes, and the test sheet samples start/middle/end of every beat.
- **Time one frame before the full render.** If a render is too slow, lower samples before resolution. Our final render is split into 150-frame chunks across parallel GitHub Actions runners; the preview uses 4 sub-frames and the final uses 16.
- **No hero animal, person or hand from scratch** is a Blender rule that would have blocked this production (no Blender MCP was connected). We solved it by importing real scanned-avatar assets instead: Microsoft Rocketbox rigged adults via Avatar Studio (MIT licence) in `assets/avatars/*.glb`, each with an ARKit face rig, Mixamo skeleton and 13 mocap clips. `kit/avatars.js` loads them, recolours and shapes them, applies held mocap poses blended with a procedural dance overlay, and drives facial expressions from ARKit blendshapes. The old procedural primitive rigs in `kit/actors.js` and `kit/anatomy.js` are kept as reference only.
- **Originality.** Every logo, cover, name and design is original. The only real names are used as factual subject labels (Mai Linhi, ILLIT, KATSEYE, IVE, NewJeans) and are spoken by the narrator/captions, not rendered as brand logos in the scene.
- **Sound is not in the Blender skill.** We extended it: edge-tts narration, word-boundary caption timing, subtle procedural SFX on visible events, no music, −14 LUFS / −1.5 dB true peak.

## 5. Mai Linhi research notes (used for the first film)

Public channel: `https://youtube.com/@mai_linhi` (checked for this production). At the time of research the channel listed about 729K subscribers and 3.2K videos, with contact `mai-linhi@dragonheart.agency`.

What the channel actually does:
- K-pop cover dance, both in a studio and **KPOP in public**: KATSEYE “Pinky Up” one-take dance cover, IVE “BANG BANG” public fancam, ILLIT “TICK TACK” Iroha fancam, ILLIT “You’re Under Arrest” Moka intro/outro, ILLIT “POP” holiday version, NewJeans “DITTO” in public, BTS “Boy In Luv”, BESTie “Love Options”.
- Formats: full dance covers, short fancams, mirrored/duo trends, “non dancer vs dancer”, bloopers, karaoke sessions, “we don’t speak Korean but…” clips and behind-the-scenes vlogs.
- The short-form feed is built on hooks around a specific member’s part (for example “Moka’s intro” or “Moka’s part”) and on the contrast between the polished result and the messy rehearsal.

Why the dancing reads as effortless (the explanation used in the narration):
1. **Isolation.** Head, shoulders, hips and knees are drilled separately until each one fires on cue. The clean full-body move is a chain of simple, automatic pieces.
2. **Counts.** The body is locked to an eight-count; half-time and double-time are separate gears the dancer can switch between without changing the face.
3. **Core, not face.** The effort is kept in the core and legs; the face stays soft, the breath stays calm and the smile stays available.
4. **The practice room is the real trick.** Record, rewind, fix one angle (a wrist, a foot), run the whole thing again. The rep stack is the real cost of a “one-take” cover.
5. **Cover repertoire.** ILLIT, KATSEYE, IVE and NewJeans all use point choreography and repeated hooks; the same practice method hides behind every cover.
6. **Muscle memory on camera.** By the time the stage or public cover starts, the move is automatic; the only thing left is to make it look like it costs nothing.

The film does not claim private knowledge of Mai Linhi’s routine. It names her public work and explains the general, observable craft that makes K-pop cover dancers look effortless; the recurring LorrieEX characters (Lorrie and Nova) act as the studio’s other cover dancers and demonstrate the same method.

## 6. LorrieEX casting and wardrobe

The channel’s creative direction is adult, confident and glamorous. All characters are adults and are portrayed by adult Rocketbox avatars. All skin, hair, face and outfit textures come from the avatars themselves; colour, body shape, clothing recolour and Lorrie’s accessories are applied on top in `kit/avatars.js`.

- **Lorrie** (recurring LorrieEX character) — `assets/avatars/mei.glb`, height 1.71 m, hourglass shape via Hips [1.08, 1, 1.12] / Spine1 [0.97, 1, 0.96] / Spine2 [1.03, 1, 1.10] bone scaling. Her camisole is recoloured to deep crimson in-texture and the trousers are trimmed into short shorts so the legs show; on top of the rig `createLorrieOverlay` adds a black waist corset with crimson trim and gold buckle, sheer black stockings sheathed over the legs, four crimson garter straps, two thigh bands with gold studs and red-soled stiletto heels (the avatar’s flat shoes are hidden). She wears a small LorrieEX chest mark and the line 10 rear whip shows her LorrieEX back mark. She is always styled as the most sexualised person in the frame; styling stays in the lane of lingerie-inspired stage wear, not nudity.
- **Mai Linhi** (subject of the first film) — `assets/avatars/priya.glb`, height 1.67 m, long dark hair, casual tee and jeans tinted dark slate `#515763`, shaped with Hips [1.03, 1, 1.04] / Spine2 [1.02, 1, 1.03]. She is the best dancer in the room and the camera treats her as the star.
- **Nova** (trans woman cover dancer in the crew) — `assets/avatars/olivia.glb`, height 1.77 m, auburn hair, blue shirt with black pencil skirt and knee boots, tinted pale blue `#b9c9ff`, shaped with Hips [1.02, 1, 1.03] / Spine2 [1.02, 1, 1.03]. She is presented as glamorous, confident and fully one of the dancers, never as a punchline.
- **X-ray body** — a second load of `mei.glb` (height 1.70 m) whose meshes are replaced with translucent glowing cyan material, used on the isolation lab pedestal.
- All three have distinct silhouettes, hair and colour accents so they read in a 360-pixel contact sheet.

### Mocap performance
The Rocketbox mocap clips are everyday gestures rather than K-pop choreography. The film therefore **holds** each clip on its best frame (for example `Argue` at 0.15 = hand on hip, `Argue` at 0.35 = hands on hips, `Cheer` at 0.35 = one arm high, `Cheer` at 0.55 = arms open, `Wave` at 0.35 = arm raised, `Idle` at 0.5 = relaxed) while `applyDanceOverlay` supplies beat sway and bounce, and `applyIsolationOverlay` adds the head/shoulders/hips/knees isolation on line 5. When consecutive lines use the same clip, `applyBlendedState` interpolates the hold fraction for a continuous pose change. `Clap` and `Talk` are played moving for count and explaining lines.

### Watermark rules
- Every outfit has a small `LorrieEX` tag on the back waistband; Lorrie and Nova also get a small front/hip mark.
- The studio mirror carries a large `LorrieEX` neon; the stage has a full `LorrieEX` billboard; the card flip shows a `LorrieEX` title card.
- Props carry the mark where it makes sense: phone case, speaker grille, water bottles, the practice floor decal and the beat-grid floor.
- A small `LorrieEX` corner bug sits at the top-left of the captioned frame. It is subtle (about 58% opacity) so it never fights the captions.

## 7. Series pipeline

- `story.json` — narration lines, station, move, subject and small per-line camera overrides.
- `kit/look.js` — the locked table above, re-exported as `LOOK` from `kit/engine.js`.
- `kit/cam.js` — lens, moves, monotone-cubic camera paths, card flip timing.
- `kit/props.js` — materials, procedural textures, watermarks, small props.
- `kit/anatomy.js` — legacy `TISSUE`, real-scale skeleton `DIM`, Fresnel X-ray dancer (reference only; the film now uses the translucent Rocketbox X-ray body).
- `kit/actors.js` — legacy procedural Lorrie/Mai/Nova rigs (reference only).
- `kit/avatars.js` — Rocketbox GLB loader, avatar defs/shape, outfit recolour, ARKit expressions, clip-hold blending, dance/isolation overlays, Lorrie corset/garter/stiletto overlay.
- `kit/sets.js` — studio, isolation lab, beat grid and stage.
- `kit/story.js` — timing + word-synced caption chunks + subjects.
- `kit/engine.js` — Three.js scene, reflections, sub-frame accumulation, bloom/grade, card flips.
- `tts.py` — edge-tts narration, word boundaries, SFX on visible events, loudness to −14 LUFS.
- `renderer/render.mjs` — Puppeteer on SwiftShader; test contact sheet and final frame chunks on GitHub Actions.
- Cloud render: `.github/workflows/render-test.yml` (fast contact sheet) and `.github/workflows/render-final.yml` (16-sub-frame parallel chunks + pinned ffmpeg-static H.264 + GitHub release asset). The render uses the runner's preinstalled Google Chrome instead of downloading a second browser, so jobs start in seconds without apt installs.

## 8. House rules for the next video

1. Keep `LOOK` untouched. If a shot needs to be closer, change `r` or the per-line `cam` numbers in `story.json`, not the lens.
2. Write the hook as a visual detail, not a greeting. Start on the smallest interesting thing and pull back.
3. Every sentence must trigger a visible state change. If a line has no visual event, rewrite it or add one.
4. Build only the station the camera sees, but dress it properly. No empty cyan voids, no flat untextured hero props.
5. Run the test workflow first. Look at the contact sheet and hero still before spending 16 sub-frames on the full film.
6. Keep captions lowercase, max 3 words, sentence-punctuation aware, and word-synced to the spoken line.
7. Watermark the assets, not just the corner: mirror, billboard, clothes, phone, speaker, bottle, floor.
8. No music. Voice + optional effects on visible events only. Loudness target −14 LUFS, true peak under −1.5 dB.
