# AUDIO, EDITING & DELIVERY BIBLE

## 1. Sound identity
Use an original or properly licensed upbeat instrumental with a clean rhythmic pulse. Do not use commercial K-pop tracks, vocals, stems or samples without the required rights. Avoid imitating a specific song. Keep the music under narration.

## 2. Sound effects
Use a small, consistent library: sneaker contact, soft floor squeak where plausible, fabric swish, count-in, room tone, speaker ambience, restrained whoosh, beat impact and subtle transition ticks. Sound effects should reinforce visible actions. Do not add a whoosh to every cut.

## 3. Voiceover
Natural, energetic, conversational documentary delivery. Clear consonants, controlled pace, no exaggerated announcer voice. Record or synthesize only with tools and voices the user is permitted to use. Avoid over-compression and robotic cadence. Leave short pauses for visual comprehension.

## 4. Captions
Use concise captions, ideally 2–6 words per beat. Use a bold, highly legible sans-serif with consistent weight, shadow/outline only as needed. Keep text away from face, hands and feet. Check spelling and timing. Do not use long blocks of text.

## 5. Edit plan
Start on action. No intro logo. Use match cuts, cutaways and visual comparisons. Keep the rhythm varied: short hook, slower teaching beat, quick escalation, clear group payoff. Do not overuse transitions or speed ramps. End on the resolved visual and brief branding.

## 6. Render spec
- Container: MP4
- Video: H.264, 1080×1920, 30 fps, progressive, constant frame rate
- Pixel format: yuv420p
- Color: Rec.709 SDR
- Audio: AAC, 48 kHz, stereo
- Audio peaks: leave headroom; avoid clipping
- No black frames, dropped frames, watermark from tools, editor UI, borders or phone screen recording UI
- Confirm duration and final file plays from start to end

## 7. Blender/FFmpeg notes
Use the render engine actually available and tested. Eevee may be appropriate for fast previews; Cycles only if the machine can render within constraints. Do not promise GPU acceleration unless Blender detects the GPU and the render log confirms it. Use FFmpeg only if installed and verified. Preserve project files and pack or document external assets.

## 8. Deliverables
1. `LorrieEX_MaiLinhi_DanceExplainer_FINAL.mp4`
2. Editable Blender project or actual project format
3. Final narration script
4. Captions `.srt`
5. Asset manifest with licenses/attribution
6. Render settings and software versions
7. QA report and known limitations
