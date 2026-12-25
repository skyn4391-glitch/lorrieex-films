# BLENDER ASSET FACTORY BIBLE

## 1. The principle
Blender is not merely the renderer. It is the workshop in which the AI designs and manufactures the episode's visual world. Every asset must be intentional, reusable, named, organized, and quality-tested.

## 2. Asset tiers
- **Tier A — Hero:** featured adult dancers, faces, hair, clothing, shoes, hero props, close-up objects. Custom model and detailed materials required.
- **Tier B — Supporting:** mirrors, speakers, benches, stage lights, floor markings, bags, water bottles, studio furniture. Custom modeled; details scaled to camera distance.
- **Tier C — Background:** distant architecture, wall details, ceiling fixtures, background decor. Procedural generation is encouraged.
Do not spend hero-level geometry on invisible details, but never let a close-up reveal unfinished work.

## 3. Blender project architecture
Use collections: `00_SCENE_ROOT`, `01_CHARACTERS_HERO`, `02_CHARACTERS_SUPPORT`, `03_ENVIRONMENT_ARCHITECTURE`, `04_PROPS_HERO`, `05_PROPS_SET_DRESSING`, `06_LIGHTS`, `07_CAMERAS`, `08_FX`, `09_RIGS_CONTROLS`, `10_RENDER_HELPERS`.

Use descriptive names such as `CHR_Dancer_A_Body`, `CHR_Dancer_A_Hair_Main`, `PROP_WaterBottle_A`, `ENV_MirrorWall_Main`. Never leave final objects named `Cube.001`.

## 4. Modeling standards
Start with blockout proportions and silhouette; validate in camera before detailing. Use clean topology around shoulders, elbows, hips, knees, ankles, wrists, fingers, eyes, and mouth. Use subdivision only when topology supports it. Apply bevels intentionally. Avoid paper-thin geometry, intersecting surfaces, accidental holes, non-manifold hero meshes, and inconsistent scale. Add secondary details only when they improve silhouette, close-up readability, or story comprehension.

## 5. Materials
Use Principled BSDF as the normal material foundation. Define physically plausible roughness, metallic response, transmission, coat, and subsurface only when appropriate. Skin, hair, cotton, denim, leather, rubber, metal, glass, painted wood, and mirror surfaces must read differently. Avoid one universal glossy material.

## 6. Hair
Hair is a hero feature. Build a designed silhouette with layered masses, groomed strands or curves, controlled flyaways, and a readable hairline. Test from front, profile, back, and moving camera angles. Hair must not look like a helmet, disconnected noodles, or a single opaque cap.

## 7. Clothing and footwear
Model clothing as separate garments or carefully designed mesh layers. Add seams, hems, waistbands, folds, paneling, laces, soles, and material variation where visible. Test high kicks, arm raises, turns, crouches, and floor-level poses for clipping.

## 8. Face and expression
Design a consistent face with readable eye shapes, eyelids, brows, nose, lips, ears, and jaw. Build expression controls or shape keys for blink, smile, focused expression, surprise, effort, and neutral. Avoid uncanny dead eyes and frozen mouths.

## 9. Reusability
Save hero assets as linked or appendable collections in a reusable asset library. Each asset needs an ID/version, source `.blend`, dependencies, intended scale, material list, rig requirements, source/license notes, front/side/back screenshots, and QA status.

## 10. Camera-distance detail
Hero close-up assets require detailed face, hands, hair, fabric edges, and surface response. Wide background assets may use simpler geometry but must have correct silhouette, scale, lighting, and shadow.

## 11. Originality
Use references to understand broad craft principles. Do not reproduce another creator's exact character, scene composition, model, or shot sequence. Design original characters and visual metaphors.
