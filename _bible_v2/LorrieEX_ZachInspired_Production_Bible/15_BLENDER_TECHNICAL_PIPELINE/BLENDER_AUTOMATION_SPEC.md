# BLENDER AUTOMATION SPECIFICATION

## Operating model
Control Blender through a reliable local or remote Blender Python workflow. Create `.py` scripts, run them in Blender, inspect logs, save checkpoints, render proofs, and reopen the project to verify it. Do not assume a particular MCP exists. Inspect available integrations first; if none exists, use Blender's Python API through an available permitted execution route. Never claim a save or render succeeded without checking the file and log.

## Recommended project layout
```
episode/
  project_master.blend
  scripts/
    00_scene_setup.py
    01_character_build.py
    02_character_rig.py
    03_environment_build.py
    04_props_build.py
    05_materials_lighting.py
    06_animation.py
    07_cameras.py
    08_render.py
    09_validate.py
  assets/characters/ props/ environments/ materials/
  renders/proofs/ shots/ final/
  qa/asset_manifest.csv shot_review.md render_log.txt
```

## Script engineering
Make scripts idempotent where practical; use explicit units and deterministic seeds; log Blender version, render engine, resolution, frame range, samples, output path, and elapsed time. Save checkpoints after major stages. Validate camera, render settings, missing textures, linked libraries, and output directories. Avoid destructive operations on unrelated collections. Fail loudly when required assets are missing. Separate asset generation from final shot assembly.

## Render strategy
Render clay previews, material previews, a short motion proof, then final shots only after approval. Keep color management and exposure consistent. Confirm aspect ratio and frame rate. Inspect rendered frames, not just the viewport.

## Delivery validation
Check that `.blend` opens, scripts run, textures are packed or paths valid, assets are organized, camera and frame range are set, final render exists, audio is synchronized, and final MP4 plays end-to-end.
