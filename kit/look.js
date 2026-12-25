// kit/look.js — the locked look. Re-exported as LOOK from kit/engine.js.
// Every video in the series uses these exact numbers; per-video changes do not
// belong here, only in story.json's per-line camera overrides.

export const LOOK = {
  frame: { width: 1080, height: 1920, fps: 30, codec: 'h264', pixFmt: 'yuv420p' },
  lens: { fovY: 42, subjectY: 0.44 },
  backdrop: { centre: '#98bfd0', edge: '#58abc5' },
  fog: { color: '#6db3ca', near: 2.2, far: 7.5 },
  hemisphere: { sky: '#f4fbff', ground: '#9a8478', intensity: 0.8 },
  key: { color: '#ffe8d0', intensity: 2.0, direction: [-0.9, 2.3, 1.5], softShadows: true },
  skyFill: { color: '#dff2ff', intensity: 0.85 },
  reflections: { intensity: 0.6 },
  motionBlur: { shutter: 0.5, whipMultiplier: 1.5 },
  dof: { macroAperture: 0.0042, wideAperture: 0.0005 },
  subframes: { preview: 4, final: 16 },
  bloom: { strength: 0.1, radius: 0.5, threshold: 0.92 },
  grade: { highlightShoulder: 0.72, saturation: 1.08, grain: 0.012 },
  vignette: { edgeBrightness: 0.93 },
  captions: {
    font: 'Fredoka',
    weight: 600,
    size: 70,
    color: '#ffffff',
    outline: 'rgba(38,36,36,.95)',
    outlineWidth: 7,
    y: 0.78,
    maxWords: 3,
  },
  transitions: { flipOut: 0.16, flipIn: 0.25 },
  sound: { targetLufs: -14, truePeakDb: -1.5 },
};
