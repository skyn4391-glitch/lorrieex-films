# Zach D. Films — reference study (user-supplied clips)

These are the five reference Shorts added by the user on 2026-12-26. They were
turned into 1 fps and 3 fps contact sheets, scene-cut lists and loudness
metadata by `.github/workflows/zach-study.yml`; the sheets are in
`_references/zach_films/analysis/`.

| clip | duration | cut pattern | structure |
|---|---|---|---|
| `01_farmer_tractor` | 41.8 s | ~30 shots, 0.8–2 s | event hook (crushed leg) → trapped under tractor → might die → family behind → carves will into tractor → night wait → rescue nine hours later → courtroom → will validated |
| `02_wedding_ring_tree` | 40.6 s | ~32 shots, 0.6–1.5 s | action hook (glove off, ring flies) → sawing tree → loading truck → searched everywhere → metal detector → sold farm → note on corkboard → years later → new owner finds ring → returns it |
| `03_placenta_sight` | 27.8 s | ~30 shots, 0.4–1.2 s | medical hook → extraction → thin transparent layer → cleaned and cut → grafted over eye → eye heals → woman sees again |
| `04_spiderman_tray` | 32.0 s | ~38 shots, 0.4–1.2 s | overhead prop insert → failed catches → crew repositions → clapperboard slate close-ups → 155 attempts → finally lands |
| `05_wall_street` | 31.7 s | ~28 shots, 1–2 s | wall built → aerial island → redcoats → British take over → street laid → wall torn down → traders meet → stocks and bonds → exchange and street sign |

## Exact style grammar (what every clip does)

1. **No greeting, start on a physical detail.** The first shot is an extreme
   close-up of the hero object/action (glove and ring, tractor wheel, tray,
   surgical tray, picket wall) and the first spoken line is already the hook.
2. **Cut on every beat.** Every 0.5–2 s is a new angle; never one long take.
   16:9-style coverage inside a 9:16 frame: wide → extreme insert → reaction →
   low-angle hero → overhead/aerial → wide payoff, repeated.
3. **Alternate wide and tight.** Every establishing shot is followed by a
   close-up (hands, face, object) before the next action beat. Insert shots
   carry the explanation instead of labels.
4. **Camera energy.** Fast push-ins, snap zooms, dutch tilts (3–6°), low-angle
   hero frames (camera below waist), tracking drifts, crane drops, top-down
   system shots, handheld impact shake. Cuts are hard; transitions are
   motivated by a whoosh/impact rather than a fade.
5. **Explain with 3D diagrams / staged props.** Aerial maps, clapperboard,
   corkboard note, surgical close-ups, glowing eye scan — real 3D objects and
   miniatures inserted between drama beats.
6. **Caption style.** Short 2–5 word sentence-case fragments in a rounded
   bold white font with a dark outline/shadow, centred low-middle (~72–75% of
   height), no all-caps, no text boxes. Captions track the voice word by word.
7. **Sound edit.** Continuous energetic soundtrack under the voice, with a
   whoosh/impact/tick on nearly every cut; loudness ≈ −13 to −15 dB mean,
   peaks at 0 dB.
8. **Story sequence.** hook → first consequence → mechanism (tiny pieces,
   tools, procedure) → complication/escalation → repetition/effort montage →
   reveal/twist → final wide payoff or brand image. No static shot survives
   longer than ~2 s.

## One-to-one translation applied to the LorrieEX remake

| reference grammar | LorrieEX v2 implementation (`blender/editplan.py`) |
|---|---|
| Open on hero detail | `hook_heel` extreme low close-up on Lorrie's stiletto heel striking the floor |
| Fast lateral establish | `hook_sweep` low wide travelling sweep across the four dancers |
| Hero pose cut | `hook_group_snap` snap-zoom to the four-dancer freeze |
| Tiny-pieces inserts | `insert_feet`, `insert_torso`, `insert_arms`, `insert_*_lorrie` extreme close-ups |
| Reaction close-up | `solo_face`, `stage_face_snap`, Lorrie wink/smile shape keys |
| Weight mechanism | low floor track + heel tap + profile + hips close-up |
| Body isolation | shoulder / chest / arm macro cuts, one per spoken word |
| Repetition montage | three rehearsal passes with three different angles ending on the rear three-quarter turn |
| Overhead system shot | straight top-down formation shot into a descending crane |
| Stage payoff | low-angle stage reveal, close face, body insert, group sync, final hero crane |
| Captions | 66 px Fredoka bold, sentence case, 2–4 words, ~75% height, dark outline + shadow |
| Cut sound design | numpy whoosh / impact / tick SFX generated from every edit-plan cut |
| Pace | 37 shots across ~39 s (0.6–1.8 s per shot), 108 bpm original soundtrack |

All characters are original fictional adults (21+); choreography, sets,
models, music and sound design are original Blender/numpy assets.
