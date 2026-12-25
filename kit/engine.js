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
  makeDancer, computePose, blendTargets, applyTarget, applyXrayTarget,
} from './actors.js';
import { makeXrayDancer } from './anatomy.js';
import { makeSparkles } from './props.js';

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

const CHOREO = [
  // 0 macro heel
  { mai: { pose: 'point', side: 1 }, lorrie: { pose: 'sultry', side: 1 }, nova: { pose: 'confident', side: -1 } },
  // 1 It looks easy, right?
  { mai: { pose: 'confident', side: 1 }, lorrie: { pose: 'listen', side: 1 }, nova: { pose: 'idle', side: -1 } },
  // 2 But she doesn't just dance it.
  { mai: { pose: 'practice', side: 1 }, lorrie: { pose: 'listen', side: 1 }, nova: { pose: 'idle', side: -1 } },
  // 3 She breaks the move into pieces. (isolation)
  { xray: { pose: 'point', side: 1 } },
  // 4 Head. Shoulders. Hips. Knees.
  { xray: { pose: 'confident', side: 1 } },
  // 5 Each part drilled...
  { xray: { pose: 'armsUp', side: 1 } },
  // 6 Then she locks it to the count. (grid)
  { mai: { pose: 'practice', side: 1 } },
  // 7 Eight counts. Half-time. Double-time.
  { mai: { pose: 'armsUp', side: 1 } },
  // 8 Her face stays soft while her core does the work.
  { mai: { pose: 'confident', side: 1, core: 1 }, lorrie: { pose: 'listen', side: 1 }, nova: { pose: 'idle', side: -1 } },
  // 9 That's the trick.
  { mai: { pose: 'confident', side: 1 }, lorrie: { pose: 'sultry', side: 1 }, nova: { pose: 'idle', side: -1 } },
  // 10 The hard part hides in the practice room.
  { mai: { pose: 'practice', side: 1 }, lorrie: { pose: 'listen', side: 1 }, nova: { pose: 'confident', side: -1 } },
  // 11 Record it. Rewind it. Fix the angle...
  { mai: { pose: 'practice', side: 1 }, lorrie: { pose: 'listen', side: 1 }, nova: { pose: 'idle', side: -1 } },
  // 12 Then run the whole thing again.
  { mai: { pose: 'point', side: 1 }, lorrie: { pose: 'sultry', side: 1 }, nova: { pose: 'confident', side: -1 } },
  // 13 And again.
  { mai: { pose: 'practice', side: 1 }, lorrie: { pose: 'listen', side: 1, turn: 1.0 }, nova: { pose: 'idle', side: -1 } },
  // 14 ILLIT. KATSEYE. IVE. NewJeans.
  { mai: { pose: 'point', side: 1 }, lorrie: { pose: 'sultry', side: 1 }, nova: { pose: 'confident', side: -1 } },
  // 15 Every cover hides the same routine.
  { mai: { pose: 'finalMai', side: 1 }, lorrie: { pose: 'finalLorrie', side: 1 }, nova: { pose: 'finalNova', side: -1 } },
  // 16 By the time the camera rolls...
  { mai: { pose: 'finalMai', side: 1 }, lorrie: { pose: 'sultry', side: 1 }, nova: { pose: 'confident', side: -1 } },
  // 17 So when Mai smiles and makes it look easy...
  { mai: { pose: 'finalMai', side: 1 }, lorrie: { pose: 'finalLorrie', side: 1 }, nova: { pose: 'finalNova', side: -1 } },
  // 18 The effort was always there.
  { mai: { pose: 'finalMai', side: 1 }, lorrie: { pose: 'finalLorrie', side: 1 }, nova: { pose: 'finalNova', side: -1 } },
];

function choreoFor(lineIndex, actorKey) {
  const row = CHOREO[Math.max(0, Math.min(CHOREO.length - 1, lineIndex))] || {};
  return row[actorKey] || { pose: 'idle', side: 1 };
}

const ACTOR_KEYS = ['mai', 'lorrie', 'nova'];
const STATION_CAST = {
  studio: { mai: { pos: [0, 0, 0], baseTurn: 0 }, lorrie: { pos: [0.95, 0, 0.12], baseTurn: -0.18 }, nova: { pos: [-0.95, 0, 0.12], baseTurn: 0.18 } },
  grid: { mai: { pos: [0, 0, 0.12], baseTurn: 0 } },
  stage: { mai: { pos: [0, 0, 0], baseTurn: 0 }, lorrie: { pos: [-0.95, 0, 0.10], baseTurn: 0.18 }, nova: { pos: [0.95, 0, 0.10], baseTurn: -0.18 } },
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

  // ---- cast ----
  const castGroup = new THREE.Group();
  castGroup.name = 'cast';
  scene.add(castGroup);
  const mai = makeDancer({ id: 'mai', outfit: 'mai' });
  const lorrie = makeDancer({ id: 'lorrie', outfit: 'lorrie' });
  const nova = makeDancer({ id: 'nova', outfit: 'nova' });
  const xray = makeXrayDancer({ id: 'xray' });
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
  function blendPoseFor(actorKey, line, t) {
    const cur = choreoFor(line.index, actorKey);
    const curTarget = computePose(cur.pose, t, {
      side: cur.side,
      phase: (actorKey.charCodeAt(0) * 0.7) % 6.28,
    });
    if (cur.core) curTarget.core = cur.core;

    const prevIndex = line.index - 1;
    if (prevIndex >= 0 && t < line.start + 0.34) {
      const prevLine = timeline.lines[prevIndex];
      if (prevLine.station === line.station) {
        const prev = choreoFor(prevIndex, actorKey);
        const prevTarget = computePose(prev.pose, t, {
          side: prev.side,
          phase: (actorKey.charCodeAt(0) * 0.7) % 6.28,
        });
        if (prev.core) prevTarget.core = prev.core;
        const u = smooth((t - line.start) / 0.34);
        return blendTargets(prevTarget, curTarget, u);
      }
    }
    return curTarget;
  }

  function blendedTurn(actorKey, line, t, baseTurn) {
    const cur = choreoFor(line.index, actorKey);
    const curTurn = baseTurn + (cur.turn || 0);
    const prevIndex = line.index - 1;
    if (prevIndex >= 0 && t < line.start + 0.34) {
      const prevLine = timeline.lines[prevIndex];
      if (prevLine.station === line.station) {
        const prev = choreoFor(prevIndex, actorKey);
        const prevTurn = baseTurn + (prev.turn || 0);
        const u = smooth((t - line.start) / 0.34);
        return lerp(prevTurn, curTurn, u);
      }
    }
    return curTurn;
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
    xray.root.visible = station === 'isolation';
    if (station === 'isolation') {
      xray.root.position.set(0, 0.185, 0);
      xray.root.rotation.set(0, 0, 0);
    }
    for (const key of ACTOR_KEYS) {
      const d = actors[key];
      const spec = castSpec[key];
      d.root.visible = !!spec;
      if (!spec) continue;
      d.root.position.set(spec.pos[0], spec.pos[1], spec.pos[2]);
      d.root.rotation.y = blendedTurn(key, line, t, spec.baseTurn);
    }

    // poses
    if (station === 'isolation') {
      // The isolation line uses the X-ray dancer; blend from the previous line.
      let target = blendPoseFor('xray', line, t);
      if (lineIndex === 4) {
        // Head. Shoulders. Hips. Knees. — the body isolates on each word.
        const pulses = [0, 1, 2, 3].map((i) => {
          if (t < line.words[i].s) return 0;
          return Math.exp(-(t - line.words[i].s) * 2.2) + 0.22;
        });
        applyXrayTarget(xray, target, t);
        const p = pulses;
        xray.body.rotation.z += 0.10 * p[0] + 0.12 * p[2];
        xray.body.rotation.y += 0.16 * p[0];
        xray.body.position.x += 0.035 * p[2];
        xray.body.position.y += 0.025 * p[1] - 0.055 * p[3];
        xray.arms.L.shoulder.rotation.z -= 0.55 * p[1];
        xray.arms.R.shoulder.rotation.z += 0.55 * p[1];
        xray.legs.L.knee.rotation.x += 0.55 * p[3];
        xray.legs.R.knee.rotation.x += 0.55 * p[3];
        // joint rings
        const ringPulse = (mesh, v) => {
          if (!mesh) return;
          mesh.material.opacity = 0.18 + 0.72 * v;
          mesh.scale.setScalar(1 + 0.32 * v);
        };
        xray.joints.head.forEach((m) => ringPulse(m, pulses[0]));
        xray.joints.shoulders.forEach((m) => ringPulse(m, pulses[1]));
        xray.joints.hips.forEach((m) => ringPulse(m, pulses[2]));
        xray.joints.knees.forEach((m) => ringPulse(m, pulses[3]));
        xray.shellMat.uniforms.pulse.value = 0.25 + 0.55 * Math.max(...pulses);
        xray.rimMat.uniforms.pulse.value = 0.15 + 0.40 * Math.max(...pulses);
      } else {
        applyXrayTarget(xray, target, t);
        const glowPulse = 0.16 + 0.12 * Math.sin(t * 2.4);
        for (const group of ['head', 'shoulders', 'hips', 'knees']) {
          xray.joints[group].forEach((m) => {
            m.material.opacity = 0.22 + 0.10 * Math.sin(t * 1.8 + group.length);
            m.scale.setScalar(1 + 0.03 * Math.sin(t * 2.0));
          });
        }
        xray.shellMat.uniforms.pulse.value = glowPulse;
        xray.rimMat.uniforms.pulse.value = glowPulse * 0.7;
      }
      const cp = 0.55 + 0.45 * Math.sin(t * 4.2);
      xray.coreRing.material.opacity = 0.35 + 0.55 * cp;
      xray.coreRing.scale.setScalar(0.95 + 0.22 * cp);
      xray.core.scale.setScalar(0.92 + 0.18 * cp);
      xray.coreRing.rotation.z = 0;
    } else {
      for (const key of ACTOR_KEYS) {
        const d = actors[key];
        if (!d.root.visible) continue;
        const target = blendPoseFor(key, line, t);
        applyTarget(d, target, t, { phase: (key.charCodeAt(0) * 0.7) % 6.28 });
      }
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

    if (station === 'isolation' && lineIndex === 4) {
      info.jointPulse = [0, 1, 2, 3].map((i) => {
        if (t < line.words[i].s) return 0;
        return Math.exp(-(t - line.words[i].s) * 2.2) + 0.22;
      });
    } else if (station === 'isolation') {
      info.jointPulse = [0, 1, 2, 3].map((i) => 0.15 + 0.10 * Math.sin(t * 2.0 + i * 1.3));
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
