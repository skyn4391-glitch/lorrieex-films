// kit/engine.js — the locked-look renderer.
// Three.js scene + sub-frame accumulation (motion blur, depth of field,
// soft shadows, AA) + bloom/grade/vignette/grain + captions + card flips.

import * as THREE from '../vendor/three/three.module.js';
import { LOOK } from './look.js';
import {
  MOVES, buildCameraPaths, evalCamera, flipTransitions, FRAME,
} from './cam.js';
import {
  SUBJECTS, resolveSubject, loadFilmData,
} from './story.js';
import {
  buildStudio, buildIsolation, buildBeatGridSet, buildStage,
} from './sets.js';
import {
  AVATAR_DEFS, EXPRESSIONS, loadAvatar, applyBlendedState, applyIsolationOverlay,
  boneWorld, rootForward, blendExpression, updateLorrieOverlay,
} from './avatars.js';
import { makeSparkles, makeLogoTexture, makeGlowTexture, markNoEnv } from './props.js';

export { LOOK, MOVES, FRAME };

const subjectRegistry = new Map(Object.entries(SUBJECTS));

export const film = {
  LOOK,
  MOVES,
  subject(name, def) {
    if (def) subjectRegistry.set(name, { front: [0, 0, 1], ...def });
    return subjectRegistry.get(name);
  },
  subjects: subjectRegistry,
  resolve(name, t) {
    const s = subjectRegistry.get(name) || subjectRegistry.get('mai') || SUBJECTS.mai;
    return typeof s === 'function' ? s(t) : s;
  },
};

// ---------- small deterministic helpers ----------

function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };

// ---------- GLSL ----------

const BG_VERT = /* glsl */`
  varying vec2 vUv;
  void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;
const BG_FRAG = /* glsl */`
  uniform vec3 cCentre;
  uniform vec3 cEdge;
  varying vec2 vUv;
  void main() {
    vec2 p = (vUv - vec2(0.5, 0.46)) * vec2(0.78, 1.0);
    float d = clamp(length(p) / 0.66, 0.0, 1.0);
    float t = smoothstep(0.0, 1.0, d);
    vec3 col = mix(cCentre, cEdge, t);
    gl_FragColor = vec4(col, 1.0);
  }
`;

const ACCUM_FRAG = /* glsl */`
  uniform sampler2D tDiffuse;
  uniform float weight;
  varying vec2 vUv;
  void main() {
    vec4 c = texture2D(tDiffuse, vUv);
    gl_FragColor = vec4(c.rgb * weight, 1.0);
  }
`;

const BRIGHT_FRAG = /* glsl */`
  uniform sampler2D tDiffuse;
  uniform float threshold;
  uniform float knee;
  varying vec2 vUv;
  vec3 linearToSRGB(vec3 c) {
    vec3 lo = c * 12.92;
    vec3 hi = 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055;
    return mix(hi, lo, step(c, vec3(0.0031308)));
  }
  void main() {
    vec3 c = linearToSRGB(texture2D(tDiffuse, vUv).rgb);
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    float w = smoothstep(threshold - knee, threshold + knee, l);
    gl_FragColor = vec4(c * w, 1.0);
  }
`;

const BLUR_FRAG = /* glsl */`
  uniform sampler2D tDiffuse;
  uniform vec2 direction;
  uniform vec2 texel;
  uniform float radius;
  varying vec2 vUv;
  void main() {
    vec2 px = direction * texel;
    float r = 0.75 + radius * 1.5;
    vec3 c = texture2D(tDiffuse, vUv).rgb * 0.227027;
    c += texture2D(tDiffuse, vUv + px * (1.3846 * r)).rgb * 0.316216;
    c += texture2D(tDiffuse, vUv - px * (1.3846 * r)).rgb * 0.316216;
    c += texture2D(tDiffuse, vUv + px * (3.2307 * r)).rgb * 0.070270;
    c += texture2D(tDiffuse, vUv - px * (3.2307 * r)).rgb * 0.070270;
    gl_FragColor = vec4(c, 1.0);
  }
`;

const COMPOSITE_FRAG = /* glsl */`
  uniform sampler2D tAccum;
  uniform sampler2D tBloom;
  uniform float bloomStrength;
  uniform float saturation;
  uniform float grain;
  uniform float shoulder;
  uniform float edgeBrightness;
  uniform float time;
  uniform vec2 resolution;
  varying vec2 vUv;

  vec3 linearToSRGB(vec3 c) {
    vec3 lo = c * 12.92;
    vec3 hi = 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055;
    return mix(hi, lo, step(c, vec3(0.0031308)));
  }
  float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
  }
  void main() {
    vec3 c = linearToSRGB(texture2D(tAccum, vUv).rgb);
    vec3 bloom = texture2D(tBloom, vUv).rgb;
    c += bloom * bloomStrength;

    // soft highlight shoulder from 0.72
    float sh = max(shoulder, 0.001);
    float span = max(1.0 - sh, 0.001);
    vec3 over = max(c - vec3(sh), vec3(0.0));
    vec3 soft = vec3(sh) + span * (1.0 - exp(-over * 1.4 / span));
    c = mix(c, soft, step(vec3(sh), c));

    // saturation 1.08
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = vec3(l) + (c - vec3(l)) * saturation;

    // vignette: edge brightness 0.93
    float d = length(vUv - 0.5);
    float vig = mix(edgeBrightness, 1.0, smoothstep(0.16, 0.70, d));
    c *= vig;

    // film grain 0.012
    float n = hash21(gl_FragCoord.xy + vec2(time * 71.3, time * 37.1));
    c += (n - 0.5) * grain;

    gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
  }
`;

// ---------- card flip texture ----------

function makeCardTexture() {
  const w = 540, h = 960;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(w * 0.5, h * 0.44, 20, w * 0.5, h * 0.5, w * 0.85);
  g.addColorStop(0, LOOK.backdrop.centre);
  g.addColorStop(1, LOOK.backdrop.edge);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  // glossy sheen
  const sheen = ctx.createLinearGradient(0, 0, w, h);
  sheen.addColorStop(0.0, 'rgba(255,255,255,.28)');
  sheen.addColorStop(0.32, 'rgba(255,255,255,.02)');
  sheen.addColorStop(0.7, 'rgba(255,255,255,.12)');
  sheen.addColorStop(1.0, 'rgba(255,255,255,.0)');
  ctx.fillStyle = sheen;
  ctx.fillRect(0, 0, w, h);
  // border
  ctx.strokeStyle = 'rgba(255,255,255,.32)';
  ctx.lineWidth = 8;
  ctx.strokeRect(18, 18, w - 36, h - 36);
  // watermark
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = '700 92px Fredoka, "Arial Black", Arial, sans-serif';
  ctx.shadowColor = '#ff4fa3';
  ctx.shadowBlur = 34;
  ctx.fillStyle = '#ffffff';
  ctx.fillText('LorrieEX', w / 2, h * 0.44);
  ctx.shadowBlur = 0;
  const tex = new THREE.CanvasTexture(c);
  // The card is drawn after the composite directly to the canvas, which our
  // composite shader already writes in sRGB. Keep the texture bytes raw.
  tex.colorSpace = THREE.NoColorSpace;
  return tex;
}

function makeOrthoCam() {
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 2);
  cam.position.z = 1;
  return cam;
}

function makeFullscreenScene(material) {
  const scene = new THREE.Scene();
  const cam = makeOrthoCam();
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  quad.frustumCulled = false;
  scene.add(quad);
  return { scene, cam, quad };
}

// ---------- choreography / performance ----------
// Each line selects a mocap clip + ARKit expression per visible character.
// The rigs are real Rocketbox/Mixamo skeletons, so the mocap drives weight,
// breathing, footwork and gestures while the engine adds a subtle beat sway.
const P = (clip, expr = 'Confident', energy = 0.35, sway = 0.45, extra = {}) => ({
  clip, expr, energy, sway, ...extra,
});
// Held mocap poses: freeze a clip at a good dance frame and let the overlay
// supply sway/bounce. Argue 0.35 = hands on hips, Cheer 0.35 = arm high,
// Cheer 0.55 = arms open, Wave 0.35 = single arm raised, Idle 0.5 = relaxed.
const H = (clip, hold, expr = 'Confident', energy = 0.35, sway = 0.45, extra = {}) => ({
  clip, hold, expr, energy, sway, ...extra,
});
const IDLE = H('Idle', 0.5, 'Confident', 0.28, 0.42);

const PERFORMANCE = [
  // 0 opening on Mai's outfit
  { mai: H('Argue', 0.15, 'Confident', 0.35, 0.55), lorrie: IDLE, nova: IDLE, xray: IDLE },
  // 1 It looks easy, right?
  { mai: H('Argue', 0.15, 'Smile', 0.30, 0.50), lorrie: P('Talk', 'Confident', 0.35, 0.50, { rate: 0.85, offset: 0.2 }), nova: IDLE, xray: IDLE },
  // 2 But she doesn't just dance it.
  { mai: H('Argue', 0.35, 'Confident', 0.70, 0.65), lorrie: IDLE, nova: IDLE, xray: IDLE },
  // 3 She breaks the move into pieces. (isolation)
  { mai: IDLE, lorrie: IDLE, nova: IDLE, xray: H('Idle', 0.5, 'Neutral', 0.12, 0.12) },
  // 4 Head. Shoulders. Hips. Knees.
  { mai: IDLE, lorrie: IDLE, nova: IDLE, xray: H('Idle', 0.5, 'Neutral', 0.08, 0.08) },
  // 5 Each part drilled...
  { mai: IDLE, lorrie: IDLE, nova: IDLE, xray: H('Cheer', 0.35, 'Neutral', 0.20, 0.20) },
  // 6 Then she locks it to the count. (grid)
  { mai: P('Clap', 'Confident', 0.70, 0.65, { rate: 1.15 }), lorrie: IDLE, nova: IDLE, xray: IDLE },
  // 7 Eight counts. Half-time. Double-time.
  { mai: H('Cheer', 0.35, 'Excited', 0.75, 0.60), lorrie: IDLE, nova: IDLE, xray: IDLE },
  // 8 Her face stays soft while her core does the work.
  { mai: H('Argue', 0.15, 'Confident', 0.30, 0.50), lorrie: IDLE, nova: IDLE, xray: IDLE },
  // 9 That's the trick.
  { mai: IDLE, lorrie: H('Argue', 0.35, 'Wink', 0.55, 1.00), nova: IDLE, xray: IDLE },
  // 10 The hard part hides in the practice room.
  { mai: P('Talk', 'Smile', 0.40, 0.40, { rate: 0.85, offset: 0.1 }), lorrie: P('Talk', 'Confident', 0.38, 0.55, { rate: 0.8, offset: 0.45 }), nova: IDLE, xray: IDLE },
  // 11 Record it. Rewind it. Fix the angle...
  { mai: H('Argue', 0.15, 'Confident', 0.30, 0.45), lorrie: P('Talk', 'Smile', 0.38, 0.55, { rate: 0.8, offset: 0.25 }), nova: IDLE, xray: IDLE },
  // 12 Then run the whole thing again.
  { mai: P('Clap', 'Confident', 0.70, 0.65, { rate: 1.15 }), lorrie: H('Argue', 0.35, 'Smile', 0.60, 0.80), nova: IDLE, xray: IDLE },
  // 13 And again.
  { mai: H('Argue', 0.35, 'Confident', 0.42, 0.50), lorrie: H('Argue', 0.15, 'Confident', 0.42, 0.50, { turn: 1.0 }), nova: IDLE, xray: IDLE },
  // 14 ILLIT. KATSEYE. IVE. NewJeans.
  { mai: H('Wave', 0.35, 'Confident', 0.50, 0.55), lorrie: H('Argue', 0.35, 'Smile', 0.58, 0.82), nova: H('Cheer', 0.55, 'Smile', 0.48, 0.58), xray: IDLE },
  // 15 Every cover hides the same routine.
  { mai: H('Cheer', 0.35, 'Smile', 0.65, 0.60), lorrie: H('Argue', 0.35, 'Smile', 0.60, 0.82), nova: H('Cheer', 0.55, 'Smile', 0.58, 0.62), xray: IDLE },
  // 16 By the time the camera rolls...
  { mai: H('Argue', 0.15, 'Confident', 0.40, 0.50), lorrie: H('Argue', 0.35, 'Smile', 0.48, 0.65), nova: H('Cheer', 0.55, 'Confident', 0.42, 0.52), xray: IDLE },
  // 17 So when Mai smiles and makes it look easy...
  { mai: H('Cheer', 0.35, 'Excited', 0.75, 0.56), lorrie: H('Argue', 0.35, 'Smile', 0.60, 0.82), nova: H('Cheer', 0.55, 'Excited', 0.62, 0.64), xray: IDLE },
  // 18 The effort was always there.
  { mai: H('Cheer', 0.35, 'Excited', 0.80, 0.60), lorrie: H('Argue', 0.35, 'Smile', 0.62, 0.84), nova: H('Cheer', 0.55, 'Excited', 0.66, 0.66), xray: IDLE },
];

function perfFor(lineIndex, actorKey) {
  const row = PERFORMANCE[Math.max(0, Math.min(PERFORMANCE.length - 1, lineIndex))] || {};
  return row[actorKey] || IDLE;
}

const ACTOR_KEYS = ['mai', 'lorrie', 'nova'];
const STATION_CAST = {
  studio: { mai: { pos: [0, 0, 0], baseTurn: 0 }, lorrie: { pos: [0.82, 0, 0.12], baseTurn: -0.18 }, nova: { pos: [-0.82, 0, 0.12], baseTurn: 0.18 } },
  grid: { mai: { pos: [0, 0, 0.12], baseTurn: 0 } },
  stage: { mai: { pos: [0, 0, 0], baseTurn: 0 }, lorrie: { pos: [-0.82, 0, 0.10], baseTurn: 0.18 }, nova: { pos: [0.82, 0, 0.10], baseTurn: -0.18 } },
  isolation: {},
};

// ---------- engine ----------

export async function createEngine(options = {}) {
  const canvas = options.canvas;
  if (!canvas) throw new Error('createEngine needs a canvas');
  const width = options.width || LOOK.frame.width;
  const height = options.height || LOOK.frame.height;
  const fps = LOOK.frame.fps;
  const renderMode = !!options.renderMode;
  const subframes = Math.max(1, options.subframes || (renderMode ? LOOK.subframes.final : LOOK.subframes.preview));
  const captionEl = options.captionEl || null;

  const data = options.timeline
    ? { story: options.story, timing: options.timing, timeline: options.timeline }
    : await loadFilmData(options.storyUrl || 'story.json', options.timingUrl || 'output/timing.json');
  const timeline = data.timeline;

  if (document.fonts && document.fonts.load) {
    try {
      await document.fonts.load(`600 ${LOOK.captions.size}px ${LOOK.captions.font}`);
      await document.fonts.ready;
    } catch (e) { /* font fallback is fine */ }
  }

  // ---- renderer ----
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: false,
    alpha: false,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
    stencil: false,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.autoClear = false;
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = true;

  const gl = renderer.getContext();
  const canFloat = !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'));
  const rtType = canFloat ? THREE.HalfFloatType : THREE.UnsignedByteType;

  // ---- scenes ----
  const scene = new THREE.Scene();
  scene.background = null;
  scene.fog = new THREE.Fog(new THREE.Color(LOOK.fog.color), LOOK.fog.near, LOOK.fog.far);

  const camera = new THREE.PerspectiveCamera(LOOK.lens.fovY, width / height, 0.02, 140);
  camera.up.set(0, 1, 0);

  // screen-space radial backdrop
  const bgMat = new THREE.ShaderMaterial({
    uniforms: {
      cCentre: { value: new THREE.Color(LOOK.backdrop.centre) },
      cEdge: { value: new THREE.Color(LOOK.backdrop.edge) },
    },
    vertexShader: BG_VERT,
    fragmentShader: BG_FRAG,
    depthTest: false,
    depthWrite: false,
  });
  const bg = makeFullscreenScene(bgMat);

  // ---- lights ----
  const hemi = new THREE.HemisphereLight(LOOK.hemisphere.sky, LOOK.hemisphere.ground, LOOK.hemisphere.intensity);
  scene.add(hemi);

  const keyDir = new THREE.Vector3(...LOOK.key.direction).normalize();
  const keyBase = keyDir.clone().multiplyScalar(6.0);
  const key = new THREE.DirectionalLight(LOOK.key.color, LOOK.key.intensity);
  key.position.copy(keyBase);
  key.target.position.set(0, 0.9, 0);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.left = -4.2;
  key.shadow.camera.right = 4.2;
  key.shadow.camera.top = 5.2;
  key.shadow.camera.bottom = -1.6;
  key.shadow.camera.near = 0.8;
  key.shadow.camera.far = 16;
  key.shadow.bias = -0.00025;
  key.shadow.normalBias = 0.022;
  scene.add(key, key.target);

  const skyFill = new THREE.DirectionalLight(LOOK.skyFill.color, LOOK.skyFill.intensity);
  skyFill.position.set(3.0, 3.6, -3.0);
  skyFill.target.position.set(0, 1.0, 0);
  scene.add(skyFill, skyFill.target);

  // a cool rim just above the backdrop separates hair and shoulders
  const rim = new THREE.DirectionalLight('#cfefff', 0.55);
  rim.position.set(-1.5, 3.2, -4.5);
  rim.target.position.set(0, 1.2, 0);
  scene.add(rim, rim.target);

  // ---- sets ----
  const sets = {
    studio: buildStudio(),
    isolation: buildIsolation(),
    grid: buildBeatGridSet(),
    stage: buildStage(),
  };
  for (const s of Object.values(sets)) {
    s.group.visible = false;
    scene.add(s.group);
  }

  // ---- cast: Rocketbox avatars (MIT) with real mocap, ARKit faces and outfits ----
  const castGroup = new THREE.Group();
  castGroup.name = 'cast';
  scene.add(castGroup);
  const [mai, lorrie, nova, xray] = await Promise.all([
    loadAvatar(AVATAR_DEFS.mai),
    loadAvatar(AVATAR_DEFS.lorrie),
    loadAvatar(AVATAR_DEFS.nova),
    loadAvatar(AVATAR_DEFS.xray),
  ]);
  const actors = { mai, lorrie, nova };
  for (const d of Object.values(actors)) castGroup.add(d.root);
  castGroup.add(xray.root);
  xray.root.visible = false;

  // ---- reflection capture: studio + set, once per station ----
  const envTextures = {};
  const envTargets = [];
  try {
    renderer.setClearColor(0x000000, 1);
    const oldBg = scene.background;
    scene.background = new THREE.Color(LOOK.backdrop.edge);
    castGroup.visible = false;
    for (const [name, s] of Object.entries(sets)) {
      for (const o of Object.values(sets)) o.group.visible = o === s;
      const rt = new THREE.WebGLCubeRenderTarget(256, {
        generateMipmaps: true,
        minFilter: THREE.LinearMipmapLinearFilter,
        magFilter: THREE.LinearFilter,
      });
      const cubeCam = new THREE.CubeCamera(0.15, 60, rt);
      cubeCam.position.set(0, 1.5, 0.3);
      cubeCam.update(renderer, scene);
      envTextures[name] = rt.texture;
      envTargets.push(rt);
    }
    scene.background = oldBg;
    castGroup.visible = true;
    renderer.setClearColor(0x000000, 0);
    for (const s of Object.values(sets)) s.group.visible = false;
  } catch (e) {
    console.warn('Reflection capture skipped:', e && e.message ? e.message : e);
    scene.background = null;
    renderer.setClearColor(0x000000, 0);
    for (const s of Object.values(sets)) s.group.visible = false;
    castGroup.visible = true;
  }

  // ---- avatar FX: X-ray joint markers, core glow, clothing watermarks ----
  const ringTex = (() => {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(128, 128, 62, 128, 128, 120);
    g.addColorStop(0.0, 'rgba(255,255,255,0)');
    g.addColorStop(0.55, 'rgba(255,255,255,0.08)');
    g.addColorStop(0.72, 'rgba(255,255,255,0.95)');
    g.addColorStop(0.82, 'rgba(255,255,255,0.30)');
    g.addColorStop(1.0, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 256, 256);
    const t = new THREE.CanvasTexture(c);
    t.colorSpace = THREE.SRGBColorSpace;
    return t;
  })();
  const glowTex = makeGlowTexture(128);
  function makeFxSprite(map, color, opacity = 1.0, depthTest = false) {
    const m = new THREE.SpriteMaterial({
      map, color: new THREE.Color(color), transparent: true, opacity,
      depthWrite: false, depthTest, blending: THREE.AdditiveBlending, toneMapped: false,
    });
    m.fog = false;
    markNoEnv(m);
    const s = new THREE.Sprite(m);
    s.renderOrder = 8;
    return s;
  }
  const xrayFx = {
    head: makeFxSprite(ringTex, '#8feaff', 0.8, false),
    shL: makeFxSprite(ringTex, '#8feaff', 0.8, false),
    shR: makeFxSprite(ringTex, '#8feaff', 0.8, false),
    hipL: makeFxSprite(ringTex, '#ff8bd0', 0.8, false),
    hipR: makeFxSprite(ringTex, '#ff8bd0', 0.8, false),
    kneeL: makeFxSprite(ringTex, '#8feaff', 0.8, false),
    kneeR: makeFxSprite(ringTex, '#8feaff', 0.8, false),
    core: makeFxSprite(glowTex, '#ff7568', 0.95, false),
  };
  for (const s of Object.values(xrayFx)) { s.visible = false; scene.add(s); }
  xrayFx.head.scale.set(0.40, 0.40, 1);
  xrayFx.shL.scale.set(0.25, 0.25, 1); xrayFx.shR.scale.set(0.25, 0.25, 1);
  xrayFx.hipL.scale.set(0.27, 0.27, 1); xrayFx.hipR.scale.set(0.27, 0.27, 1);
  xrayFx.kneeL.scale.set(0.24, 0.24, 1); xrayFx.kneeR.scale.set(0.24, 0.24, 1);
  xrayFx.core.scale.set(0.38, 0.38, 1);

  const coreFx = {
    glow: makeFxSprite(glowTex, '#ff6b5c', 0.95, false),
    ring: makeFxSprite(ringTex, '#ff9a8a', 0.9, false),
    light: new THREE.PointLight('#ff7a6b', 0, 1.6, 2),
  };
  coreFx.glow.visible = false; coreFx.ring.visible = false;
  coreFx.light.visible = false;
  scene.add(coreFx.glow, coreFx.ring, coreFx.light);

  const logoMap = makeLogoTexture('LorrieEX', { width: 512, height: 160, color: '#ffffff', glow: false, fontPx: 124 });
  const logoSprites = {};
  for (const key of ACTOR_KEYS) {
    const mk = () => {
      const m = new THREE.SpriteMaterial({ map: logoMap, color: '#ffffff', transparent: true, opacity: 0.88, depthTest: false, depthWrite: false, toneMapped: false });
      m.fog = false; markNoEnv(m);
      const s = new THREE.Sprite(m);
      s.scale.set(0.12, 0.038, 1);
      s.renderOrder = 9;
      s.visible = false;
      scene.add(s);
      return s;
    };
    logoSprites[key] = { front: mk(), back: mk() };
  }

  // ---- post-processing pipeline ----
  const rtOpts = {
    type: rtType,
    format: THREE.RGBAFormat,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    depthBuffer: true,
    stencilBuffer: false,
  };
  const subRT = new THREE.WebGLRenderTarget(width, height, rtOpts);
  const accumRT = new THREE.WebGLRenderTarget(width, height, { ...rtOpts, depthBuffer: false });
  const halfW = Math.max(2, Math.floor(width / 2));
  const halfH = Math.max(2, Math.floor(height / 2));
  const brightRT = new THREE.WebGLRenderTarget(halfW, halfH, { ...rtOpts, depthBuffer: false, type: THREE.UnsignedByteType });
  const blurRT = new THREE.WebGLRenderTarget(halfW, halfH, { ...rtOpts, depthBuffer: false, type: THREE.UnsignedByteType });

  const accumMat = new THREE.ShaderMaterial({
    uniforms: { tDiffuse: { value: subRT.texture }, weight: { value: 1 / subframes } },
    vertexShader: BG_VERT,
    fragmentShader: ACCUM_FRAG,
    depthTest: false, depthWrite: false,
    transparent: true,
    blending: THREE.AdditiveBlending,
  });
  const accumPass = makeFullscreenScene(accumMat);

  const brightMat = new THREE.ShaderMaterial({
    uniforms: {
      tDiffuse: { value: accumRT.texture },
      threshold: { value: LOOK.bloom.threshold },
      knee: { value: 0.08 },
    },
    vertexShader: BG_VERT,
    fragmentShader: BRIGHT_FRAG,
    depthTest: false, depthWrite: false,
  });
  const brightPass = makeFullscreenScene(brightMat);

  const blurMat = new THREE.ShaderMaterial({
    uniforms: {
      tDiffuse: { value: brightRT.texture },
      direction: { value: new THREE.Vector2(1, 0) },
      texel: { value: new THREE.Vector2(1 / halfW, 1 / halfH) },
      radius: { value: LOOK.bloom.radius },
    },
    vertexShader: BG_VERT,
    fragmentShader: BLUR_FRAG,
    depthTest: false, depthWrite: false,
  });
  const blurPass = makeFullscreenScene(blurMat);

  const compMat = new THREE.ShaderMaterial({
    uniforms: {
      tAccum: { value: accumRT.texture },
      tBloom: { value: blurRT.texture },
      bloomStrength: { value: LOOK.bloom.strength },
      saturation: { value: LOOK.grade.saturation },
      grain: { value: LOOK.grade.grain },
      shoulder: { value: LOOK.grade.highlightShoulder },
      edgeBrightness: { value: LOOK.vignette.edgeBrightness },
      time: { value: 0 },
      resolution: { value: new THREE.Vector2(width, height) },
    },
    vertexShader: BG_VERT,
    fragmentShader: COMPOSITE_FRAG,
    depthTest: false, depthWrite: false,
  });
  const compPass = makeFullscreenScene(compMat);

  // card-flip overlay
  const cardTex = makeCardTexture();
  const cardMat = new THREE.MeshBasicMaterial({
    map: cardTex, transparent: true, opacity: 1, depthTest: false, depthWrite: false, toneMapped: false,
  });
  cardMat.fog = false;
  const flipPass = makeFullscreenScene(cardMat);
  flipPass.quad.visible = false;

  // ---- camera paths & flips ----
  const paths = buildCameraPaths(timeline, (name, t) => film.resolve(name, t));
  const flips = flipTransitions(timeline);
  const totalFrames = Math.max(1, Math.round(timeline.total * fps));

  function flipAt(t) {
    for (const f of flips) {
      if (t >= f.outStart && t < f.cut) return { ...f, phase: 'out', u: (t - f.outStart) / Math.max(1e-4, f.cut - f.outStart) };
      if (t >= f.cut && t < f.inEnd) return { ...f, phase: 'in', u: (t - f.cut) / Math.max(1e-4, f.inEnd - f.cut) };
    }
    return null;
  }

  // ---- caption setup ----
  if (captionEl) {
    const scale = width / LOOK.frame.width;
    captionEl.style.fontFamily = `"${LOOK.captions.font}", "Arial Rounded MT Bold", "Arial Black", Arial, sans-serif`;
    captionEl.style.fontWeight = String(LOOK.captions.weight);
    captionEl.style.fontSize = `${LOOK.captions.size * scale}px`;
    captionEl.style.color = LOOK.captions.color;
    captionEl.style.webkitTextStroke = `${LOOK.captions.outlineWidth * scale}px ${LOOK.captions.outline}`;
    captionEl.style.textTransform = 'lowercase';
    captionEl.style.position = 'absolute';
    captionEl.style.left = '50%';
    captionEl.style.top = `${LOOK.captions.y * 100}%`;
    captionEl.style.transform = 'translate(-50%, -50%)';
    captionEl.style.textAlign = 'center';
    captionEl.style.width = '92%';
    captionEl.style.lineHeight = '1.06';
    captionEl.style.letterSpacing = '0.02em';
    captionEl.style.pointerEvents = 'none';
    captionEl.style.paintOrder = 'stroke fill';
    captionEl.style.opacity = '0';
  }

  function updateCaption(t) {
    if (!captionEl) return;
    const cap = timeline.captionAt(t);
    if (!cap) {
      captionEl.style.opacity = '0';
      captionEl.style.transform = 'translate(-50%, -50%) scale(0.94)';
      return;
    }
    const age = t - cap.start;
    const pop = clamp(age / 0.10, 0, 1);
    const scale = 0.94 + 0.06 * smooth(pop);
    captionEl.textContent = cap.text;
    captionEl.style.opacity = '1';
    captionEl.style.transform = `translate(-50%, -50%) scale(${scale.toFixed(4)})`;
  }

  // ---- per-time scene preparation ----
  function blendedTurn(actorKey, line, t, baseTurn) {
    const cur = perfFor(line.index, actorKey);
    const curTurn = baseTurn + (cur.turn || 0);
    const prevIndex = line.index - 1;
    if (prevIndex >= 0 && t < line.start + 0.34) {
      const prevLine = timeline.lines[prevIndex];
      if (prevLine.station === line.station) {
        const prev = perfFor(prevIndex, actorKey);
        const prevTurn = baseTurn + (prev.turn || 0);
        const u = smooth((t - line.start) / 0.34);
        return lerp(prevTurn, curTurn, u);
      }
    }
    return curTurn;
  }

  function perfBlend(actorKey, line, t) {
    const cur = perfFor(line.index, actorKey);
    const prevIndex = line.index - 1;
    if (prevIndex >= 0 && t < line.start + 0.34) {
      const prevLine = timeline.lines[prevIndex];
      if (prevLine.station === line.station) {
        const prev = perfFor(prevIndex, actorKey);
        return { prev, cur, u: smooth((t - line.start) / 0.34) };
      }
    }
    return { prev: cur, cur, u: 1 };
  }

  const _lf = new THREE.Vector3();
  const _lc = new THREE.Vector3();
  function updateLogos(visibleCast, lineIndex) {
    for (const key of ACTOR_KEYS) {
      const pair = logoSprites[key];
      pair.front.visible = false;
      pair.back.visible = false;
      if (!visibleCast.includes(key)) continue;
      const d = actors[key];
      boneWorld(d, 'Spine2', _lc);
      rootForward(d, _lf);
      if (lineIndex === 9 && key === 'lorrie') {
        pair.back.position.copy(_lc).addScaledVector(_lf, -0.112);
        pair.back.position.y += 0.02;
        pair.back.visible = true;
      } else {
        pair.front.position.copy(_lc).addScaledVector(_lf, 0.112);
        pair.front.position.y += 0.012;
        pair.front.visible = true;
      }
    }
  }

  function prepareScene(t) {
    const line = timeline.lineAt(t);
    const lineIndex = line.index;
    const station = line.station || 'studio';
    const activeSet = sets[station] || sets.studio;

    // station visibility + reflections
    for (const [name, s] of Object.entries(sets)) {
      s.group.visible = name === station;
    }
    scene.environment = envTextures[station] || null;

    // cast positions / visibility
    const castSpec = STATION_CAST[station] || {};
    castGroup.visible = true;
    const xrayOn = station === 'isolation';
    xray.root.visible = xrayOn;
    for (const s of Object.values(xrayFx)) s.visible = false;
    for (const key of ACTOR_KEYS) {
      const d = actors[key];
      const spec = castSpec[key];
      d.root.visible = !!spec;
      if (!spec) continue;
      d.root.position.set(spec.pos[0], spec.pos[1], spec.pos[2]);
      d.root.rotation.y = blendedTurn(key, line, t, spec.baseTurn);
    }

    let jointPulses = [0, 0, 0, 0];
    if (xrayOn) {
      // Realistic Mei as a translucent cyan hologram on the scan pedestal.
      xray.root.position.set(0, 0.185, 0);
      xray.root.rotation.set(0, 0, 0);
      const b = perfBlend('xray', line, t);
      applyBlendedState(xray, b.prev, b.cur, b.u, t, 1.7);
      if (lineIndex === 4) {
        jointPulses = [0, 1, 2, 3].map((i) => {
          if (t < line.words[i].s) return 0;
          return Math.exp(-(t - line.words[i].s) * 2.2) + 0.22;
        });
        applyIsolationOverlay(xray, jointPulses, t);
      } else {
        jointPulses = [0, 1, 2, 3].map((i) => 0.14 + 0.10 * Math.sin(t * 2.0 + i * 1.3));
      }
      const put = (sprite, bone, off = [0, 0, 0]) => {
        boneWorld(xray, bone, sprite.position);
        sprite.position.x += off[0]; sprite.position.y += off[1]; sprite.position.z += off[2];
        sprite.visible = true;
      };
      put(xrayFx.head, 'Head', [0, 0.09, 0]);
      put(xrayFx.shL, 'LeftArm'); put(xrayFx.shR, 'RightArm');
      put(xrayFx.hipL, 'LeftUpLeg'); put(xrayFx.hipR, 'RightUpLeg');
      put(xrayFx.kneeL, 'LeftLeg'); put(xrayFx.kneeR, 'RightLeg');
      put(xrayFx.core, 'Spine1', [0, 0.02, 0]);
      const pulseFor = (sprite, v, base) => {
        const q = Math.max(0, v);
        sprite.material.opacity = 0.20 + 0.80 * q;
        const s = base * (1 + 0.26 * q);
        sprite.scale.set(s, s, 1);
      };
      pulseFor(xrayFx.head, jointPulses[0], 0.40);
      pulseFor(xrayFx.shL, jointPulses[1], 0.25); pulseFor(xrayFx.shR, jointPulses[1], 0.25);
      pulseFor(xrayFx.hipL, jointPulses[2], 0.27); pulseFor(xrayFx.hipR, jointPulses[2], 0.27);
      pulseFor(xrayFx.kneeL, jointPulses[3], 0.24); pulseFor(xrayFx.kneeR, jointPulses[3], 0.24);
      const cp = 0.55 + 0.45 * Math.sin(t * 4.2);
      xrayFx.core.material.opacity = 0.62 + 0.34 * cp;
      const cs = 0.38 * (0.95 + 0.20 * cp);
      xrayFx.core.scale.set(cs, cs, 1);
      updateLogos([], lineIndex);
    } else {
      const visibleCast = ACTOR_KEYS.filter((k) => castSpec[k]);
      for (const key of visibleCast) {
        const b = perfBlend(key, line, t);
        const phase = (key.charCodeAt(0) * 0.73) % 6.28;
        applyBlendedState(actors[key], b.prev, b.cur, b.u, t, phase);
      }
      updateLogos(visibleCast, lineIndex);
      if (lorrie.root.visible) updateLorrieOverlay(lorrie);
    }

    // The visible core working through Mai's outfit (line 9).
    const showCore = station === 'studio' && lineIndex === 8;
    coreFx.glow.visible = showCore;
    coreFx.ring.visible = showCore;
    coreFx.light.visible = showCore;
    if (showCore) {
      boneWorld(mai, 'Spine1', _lc);
      rootForward(mai, _lf);
      const p = _lc.clone().addScaledVector(_lf, 0.105);
      p.y += 0.015;
      const cp = 0.55 + 0.45 * Math.sin(t * 5.0);
      coreFx.glow.position.copy(p); coreFx.ring.position.copy(p);
      const gs = 0.18 * (0.92 + 0.22 * cp); coreFx.glow.scale.set(gs, gs, 1);
      const rs = 0.27 * (0.92 + 0.22 * cp); coreFx.ring.scale.set(rs, rs, 1);
      coreFx.glow.material.opacity = 0.80 + 0.18 * cp;
      coreFx.ring.material.opacity = 0.48 + 0.38 * cp;
      coreFx.light.position.copy(p);
      coreFx.light.intensity = 1.2 + 1.1 * cp;
    } else {
      coreFx.light.intensity = 0;
    }

    // ---- set-specific, word-synced cues ----
    const info = {
      showReps: station === 'studio' && lineIndex === 13,
      repProgress: station === 'studio' && lineIndex === 13
        ? clamp((t - line.start) / Math.max(0.25, line.end - line.start), 0, 1)
        : 0,
      showCovers: station === 'studio' && (lineIndex === 14 || lineIndex === 15),
      archPulse: [0, 0, 0, 0],
      jointPulse: [0, 0, 0, 0],
      padPulse: [],
      halfPulse: 0,
      doublePulse: 0,
      gridSpeed: 1.0,
      finalK: 0,
      flashBoost: 0.28,
    };

    if (station === 'studio' && lineIndex === 14) {
      for (let i = 0; i < 4; i++) {
        if (t >= line.words[i].s) {
          info.archPulse[i] = Math.exp(-(t - line.words[i].s) * 2.2) + 0.30;
        }
      }
    } else if (station === 'studio' && lineIndex === 15) {
      info.archPulse = [0.12, 0.12, 0.12, 0.12];
    }

    if (station === 'grid' && lineIndex === 7) {
      const w = line.words;
      const eight = Math.max(
        t >= w[0].s ? Math.exp(-(t - w[0].s) * 1.8) : 0,
        t >= w[1].s ? Math.exp(-(t - w[1].s) * 1.8) : 0
      );
      info.padPulse = new Array(8).fill(eight * 0.85);
      if (t >= w[2].s) info.halfPulse = Math.exp(-(t - w[2].s) * 1.6);
      if (t >= w[3].s) info.doublePulse = Math.exp(-(t - w[3].s) * 1.6);
      if (t >= w[3].s) info.gridSpeed = 2.0;
      else if (t >= w[2].s) info.gridSpeed = 0.5;
    }

    if (station === 'isolation') {
      info.jointPulse = jointPulses;
    }

    if (station === 'stage') {
      info.flashBoost = lineIndex >= 16 ? 1.0 : 0.35;
      if (lineIndex === 18) {
        info.finalK = clamp((t - line.start) / Math.max(0.4, line.end - line.start - 1.3), 0, 1);
      } else if (lineIndex === 17) {
        info.finalK = 0.35;
      } else {
        info.finalK = 0.12;
      }
    }

    activeSet.update(t, info);
    return { line, station, activeSet, info };
  }

  // ---- camera sampling for one sub-frame ----
  const _right = new THREE.Vector3();
  const _up = new THREE.Vector3();
  const _fwd = new THREE.Vector3();
  const _pos = new THREE.Vector3();
  const _tgt = new THREE.Vector3();
  const _zero = new THREE.Vector3();
  const _proj = new THREE.Matrix4();

  function placeCamera(camState, jitter) {
    if (!camState) return;
    _pos.set(camState.pos[0], camState.pos[1], camState.pos[2]);
    _tgt.set(camState.target[0], camState.target[1], camState.target[2]);
    _fwd.copy(_tgt).sub(_pos).normalize();
    _right.crossVectors(_fwd, new THREE.Vector3(0, 1, 0));
    if (_right.lengthSq() < 1e-6) _right.set(1, 0, 0);
    _right.normalize();
    _up.crossVectors(_right, _fwd).normalize();

    // thin-lens aperture sampling, scaled with the locked aperture value
    const focusDist = Math.max(0.08, camState.focus || _pos.distanceTo(_tgt));
    const pupil = (camState.aperture != null ? camState.aperture : 0.0005) * focusDist * 0.85;
    const ang = jitter.lensAngle;
    const rad = Math.sqrt(jitter.lensR) * pupil;
    _pos.addScaledVector(_right, Math.cos(ang) * rad);
    _pos.addScaledVector(_up, Math.sin(ang) * rad);

    camera.position.copy(_pos);
    camera.up.set(0, 1, 0);
    camera.lookAt(_tgt);
    camera.updateMatrixWorld(true);
    camera.updateProjectionMatrix();

    // sub-pixel antialiasing jitter
    const jx = (jitter.px - 0.5) * 2.0 / width;
    const jy = (jitter.py - 0.5) * 2.0 / height;
    camera.projectionMatrix.elements[8] += jx;
    camera.projectionMatrix.elements[9] += jy;
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  }

  // ---- render one time (used by preview and renderer) ----
  let lastTime = 0;

  function renderAtTime(t) {
    t = clamp(t, 0, Math.max(0, timeline.total - 1 / fps));
    lastTime = t;
    prepareScene(t);

    const state0 = evalCamera(paths, t, (name, tt) => film.resolve(name, tt));
    let blurMul = 1.0;
    if (state0 && state0.move === 'whip') blurMul = LOOK.motionBlur.whipMultiplier;
    const shutterSec = (LOOK.motionBlur.shutter / fps) * blurMul;
    const N = subframes;

    // clear accumulation target
    renderer.setRenderTarget(accumRT);
    renderer.setClearColor(0x000000, 1);
    renderer.clear();
    renderer.setClearColor(0x000000, 0);

    for (let i = 0; i < N; i++) {
      const u = N === 1 ? 0.5 : (i + 0.5) / N;
      const tSub = clamp(t + (u - 0.5) * shutterSec, 0, Math.max(0, timeline.total - 1 / fps));
      const rand = mulberry32((Math.floor(tSub * 1000) * 2654435761 + i * 1013904223) >>> 0);

      // if the sub-frame crosses into a new line (facing a flip), prepare that state
      prepareScene(tSub);
      const camState = evalCamera(paths, tSub, (name, tt) => film.resolve(name, tt));
      const jitter = {
        lensAngle: rand() * Math.PI * 2,
        lensR: rand(),
        px: rand(),
        py: rand(),
      };
      placeCamera(camState, jitter);

      // soft shadow jitter
      key.position.set(
        keyBase.x + (rand() - 0.5) * 0.16,
        keyBase.y + (rand() - 0.5) * 0.10,
        keyBase.z + (rand() - 0.5) * 0.16
      );

      renderer.setRenderTarget(subRT);
      renderer.setClearColor(0x000000, 1);
      renderer.clear();
      renderer.render(bg.scene, bg.cam);
      renderer.render(scene, camera);

      // accumulate sub-frame with weight 1/N
      accumMat.uniforms.weight.value = 1 / N;
      renderer.setRenderTarget(accumRT);
      renderer.render(accumPass.scene, accumPass.cam);
    }

    // reset key light after the sub-frame loop
    key.position.copy(keyBase);

    // bloom: bright pass -> horizontal blur -> vertical blur
    renderer.setRenderTarget(brightRT);
    renderer.clear();
    renderer.render(brightPass.scene, brightPass.cam);

    blurMat.uniforms.tDiffuse.value = brightRT.texture;
    blurMat.uniforms.direction.value.set(1, 0);
    blurMat.uniforms.radius.value = LOOK.bloom.radius;
    renderer.setRenderTarget(blurRT);
    renderer.clear();
    renderer.render(blurPass.scene, blurPass.cam);

    blurMat.uniforms.tDiffuse.value = blurRT.texture;
    blurMat.uniforms.direction.value.set(0, 1);
    renderer.setRenderTarget(brightRT);
    renderer.clear();
    renderer.render(blurPass.scene, blurPass.cam);

    compMat.uniforms.tAccum.value = accumRT.texture;
    compMat.uniforms.tBloom.value = brightRT.texture;
    compMat.uniforms.time.value = t;
    renderer.setRenderTarget(null);
    renderer.setClearColor(0x000000, 1);
    renderer.clear();
    renderer.render(compPass.scene, compPass.cam);

    // card flip overlay
    const fl = flipAt(t);
    if (fl) {
      flipPass.quad.visible = true;
      const e = smooth(fl.u);
      if (fl.phase === 'out') {
        const s = Math.max(0.015, e);
        flipPass.quad.scale.set(s, 1, 1);
        flipPass.quad.rotation.set(0, (1 - e) * 0.9, (1 - e) * -0.05);
        cardMat.opacity = 1.0;
      } else {
        const s = Math.max(0.01, 1 - e);
        flipPass.quad.scale.set(s, 1, 1);
        flipPass.quad.rotation.set(0, e * 1.15, e * 0.045);
        cardMat.opacity = 1.0;
      }
      renderer.clearDepth();
      renderer.render(flipPass.scene, flipPass.cam);
    } else {
      flipPass.quad.visible = false;
    }

    updateCaption(t);
    return { line: timeline.lineAt(t), t };
  }

  async function renderAtTimeAndWait(t) {
    renderAtTime(t);
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  }

  async function renderFrame(frameIndex) {
    await renderAtTimeAndWait(frameIndex / fps);
  }

  // ---- live preview loop ----
  let rafId = 0;
  let previewTime = 0;
  let audioEl = options.audioEl || null;
  let playing = false;

  function tick(now) {
    if (!playing) return;
    const dt = Math.min(0.12, (now - (tick.last || now)) / 1000);
    tick.last = now;
    if (audioEl && !audioEl.paused && !audioEl.ended) {
      previewTime = audioEl.currentTime;
    } else {
      previewTime += dt;
    }
    if (previewTime >= timeline.total - 0.05) {
      previewTime = 0;
      if (audioEl) { try { audioEl.currentTime = 0; audioEl.play(); } catch (e) { /* ignore */ } }
    }
    renderAtTime(previewTime);
    rafId = requestAnimationFrame(tick);
  }

  function startPreview() {
    if (playing) return;
    playing = true;
    tick.last = 0;
    if (audioEl) {
      try { audioEl.currentTime = previewTime; audioEl.play(); } catch (e) { /* ignore */ }
    }
    rafId = requestAnimationFrame(tick);
  }
  function stopPreview() {
    playing = false;
    cancelAnimationFrame(rafId);
    if (audioEl) { try { audioEl.pause(); } catch (e) { /* ignore */ } }
  }
  function seekPreview(t) {
    previewTime = clamp(t, 0, timeline.total - 0.05);
    if (audioEl) { try { audioEl.currentTime = previewTime; } catch (e) { /* ignore */ } }
    renderAtTime(previewTime);
  }

  // initial frame
  renderAtTime(options.startTime || 0);

  return {
    LOOK, timeline, paths, sets, actors, xray, scene, camera, renderer,
    width, height, fps, subframes, totalFrames,
    duration: timeline.total,
    renderAtTime, renderAtTimeAndWait, renderFrame,
    startPreview, stopPreview, seekPreview,
    get previewTime() { return previewTime; },
    dispose() {
      stopPreview();
      renderer.dispose();
      subRT.dispose(); accumRT.dispose(); brightRT.dispose(); blurRT.dispose();
    },
  };
}
