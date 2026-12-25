// kit/props.js — shared materials, textures, logo watermarks and small props.
// Surfaces stay clean and slightly glossy; every video reads as the same series.

import * as THREE from '../vendor/three/three.module.js';
import { LOOK } from './look.js';

const ENV_INTENSITY = LOOK.reflections.intensity;

export function markNoEnv(mat) {
  mat.userData = { ...(mat.userData || {}), noEnv: true };
  return mat;
}

export function std(color, roughness = 0.5, metalness = 0.0) {
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(color),
    roughness,
    metalness,
    envMapIntensity: ENV_INTENSITY,
  });
  return mat;
}

export function wet(color) {
  const mat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(color),
    roughness: 0.21,
    metalness: 0.0,
    clearcoat: 0.9,
    clearcoatRoughness: 0.16,
    envMapIntensity: ENV_INTENSITY,
  });
  return mat;
}

export function matte(color) {
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(color),
    roughness: 0.92,
    metalness: 0.0,
    envMapIntensity: ENV_INTENSITY * 0.55,
  });
  return mat;
}

export function membrane(color, opacity = 0.32) {
  const mat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(color),
    roughness: 0.1,
    metalness: 0.0,
    transparent: true,
    opacity,
    depthWrite: false,
    side: THREE.DoubleSide,
    envMapIntensity: ENV_INTENSITY * 0.5,
  });
  mat.userData = { ...(mat.userData || {}), membrane: true };
  return mat;
}

export function skinMat(color) {
  const mat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(color),
    roughness: 0.52,
    metalness: 0.0,
    sheen: 0.38,
    sheenColor: new THREE.Color('#ffd9c8'),
    sheenRoughness: 0.55,
    clearcoat: 0.035,
    clearcoatRoughness: 0.6,
    envMapIntensity: ENV_INTENSITY,
  });
  return mat;
}

export function stockingMat(color = '#17131a', opacity = 0.5) {
  const mat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(color),
    roughness: 0.22,
    metalness: 0.0,
    transparent: true,
    opacity,
    depthWrite: false,
    clearcoat: 0.85,
    clearcoatRoughness: 0.18,
    envMapIntensity: ENV_INTENSITY,
  });
  mat.userData = { ...(mat.userData || {}), membrane: true };
  return mat;
}

export function glow(color, opacity = 1.0) {
  const mat = new THREE.MeshBasicMaterial({
    color: new THREE.Color(color),
    transparent: opacity < 1.0,
    opacity,
    toneMapped: false,
  });
  mat.fog = false;
  return markNoEnv(mat);
}

export function emissive(color, intensity = 2.2) {
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(color),
    roughness: 0.3,
    metalness: 0.0,
    emissive: new THREE.Color(color),
    emissiveIntensity: intensity,
  });
  mat.userData = { ...(mat.userData || {}), noEnv: true };
  return mat;
}

// Fresnel X-ray shell used for the isolation station and core pulses.
export function fresnelMaterial(baseColor = '#2fb8e8', rimColor = '#9ef3ff', opacity = 0.16) {
  const mat = new THREE.ShaderMaterial({
    uniforms: {
      baseColor: { value: new THREE.Color(baseColor) },
      rimColor: { value: new THREE.Color(rimColor) },
      opacity: { value: opacity },
      pulse: { value: 0.0 },
    },
    vertexShader: /* glsl */`
      varying vec3 vN;
      varying vec3 vV;
      varying vec3 vWorld;
      void main() {
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vN = normalize(normalMatrix * normal);
        vV = normalize(-mv.xyz);
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorld = wp.xyz;
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: /* glsl */`
      uniform vec3 baseColor;
      uniform vec3 rimColor;
      uniform float opacity;
      uniform float pulse;
      varying vec3 vN;
      varying vec3 vV;
      varying vec3 vWorld;
      void main() {
        float f = pow(1.0 - clamp(dot(normalize(vN), normalize(vV)), 0.0, 1.0), 3.0);
        float rim = smoothstep(0.34, 0.96, f + pulse * 0.16);
        vec3 col = mix(baseColor, rimColor, rim) * (0.42 + 0.64 * rim + pulse * 0.78);
        float a = clamp(opacity + rim * 0.34 + pulse * 0.08, 0.0, 0.82);
        gl_FragColor = vec4(col, a);
      }
    `,
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  return markNoEnv(mat);
}

// ---------- procedural textures (flat colour reads as fake) ----------

function canvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c;
}

export function makeNoiseTexture(size = 256, seed = 1) {
  const c = canvas(size, size);
  const ctx = c.getContext('2d');
  const img = ctx.createImageData(size, size);
  let s = seed >>> 0;
  const rnd = () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
  for (let i = 0; i < size * size; i++) {
    const v = 150 + Math.floor((rnd() - 0.5) * 90);
    img.data[i * 4] = v;
    img.data[i * 4 + 1] = v;
    img.data[i * 4 + 2] = v;
    img.data[i * 4 + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.NoColorSpace;
  return tex;
}

export function makeWeaveTexture(size = 128, contrast = 38) {
  const c = canvas(size, size);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#808080';
  ctx.fillRect(0, 0, size, size);
  for (let y = 0; y < size; y += 2) {
    for (let x = 0; x < size; x += 2) {
      const v = ((x / 2 + y / 2) % 2 === 0) ? 128 + contrast : 128 - contrast;
      ctx.fillStyle = `rgb(${v},${v},${v})`;
      ctx.fillRect(x, y, 1, 1);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.NoColorSpace;
  return tex;
}

export function makeFabricMaterial(color, opts = {}) {
  const mat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(color),
    roughness: opts.roughness ?? 0.62,
    metalness: opts.metalness ?? 0.0,
    bumpMap: makeWeaveTexture(128, 46),
    bumpScale: opts.bumpScale ?? 0.006,
    clearcoat: opts.clearcoat ?? 0.08,
    clearcoatRoughness: 0.5,
    envMapIntensity: ENV_INTENSITY,
  });
  mat.bumpMap.repeat.set(opts.repeat ?? 8, opts.repeat ?? 8);
  return mat;
}

export function makeFlakeMaterial(color = '#ff4fa3') {
  const mat = std(color, 0.18, 0.9);
  mat.flatShading = true;
  mat.emissive = new THREE.Color(color);
  mat.emissiveIntensity = 0.25;
  return mat;
}

export function makeLogoTexture(text = 'LorrieEX', opts = {}) {
  const w = opts.width || 512, h = opts.height || 160;
  const c = canvas(w, h);
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, w, h);
  const color = opts.color || '#ffffff';
  const glowColor = opts.glowColor || '#ff4fa3';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = `700 ${opts.fontPx || 86}px Fredoka, "Arial Black", Arial, sans-serif`;
  ctx.lineJoin = 'round';
  if (opts.glow !== false) {
    ctx.shadowColor = glowColor;
    ctx.shadowBlur = opts.glowBlur ?? 22;
  }
  ctx.fillStyle = color;
  ctx.fillText(text, w / 2, h / 2 + 4);
  ctx.shadowBlur = 0;
  ctx.lineWidth = 3;
  ctx.strokeStyle = opts.outline || 'rgba(22,28,34,.55)';
  ctx.strokeText(text, w / 2, h / 2 + 4);
  ctx.fillStyle = color;
  ctx.fillText(text, w / 2, h / 2 + 4);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

export function makeLogoPlane(text = 'LorrieEX', width = 0.7, height = 0.22, opts = {}) {
  const tex = makeLogoTexture(text, opts);
  const mat = new THREE.MeshBasicMaterial({
    map: tex,
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    toneMapped: false,
    opacity: opts.opacity ?? 1.0,
  });
  mat.fog = false;
  markNoEnv(mat);
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, height), mat);
  mesh.renderOrder = 6;
  return mesh;
}

export function makeGlowTexture(size = 128) {
  const c = canvas(size, size);
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  g.addColorStop(0.0, 'rgba(255,255,255,1)');
  g.addColorStop(0.25, 'rgba(255,255,255,.75)');
  g.addColorStop(0.6, 'rgba(255,255,255,.18)');
  g.addColorStop(1.0, 'rgba(255,255,255,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, size, size);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeGradientTexture(stops, w = 256, h = 512, vertical = true) {
  const c = canvas(w, h);
  const ctx = c.getContext('2d');
  const g = vertical ? ctx.createLinearGradient(0, 0, 0, h) : ctx.createLinearGradient(0, 0, w, 0);
  for (const [p, col] of stops) g.addColorStop(p, col);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeSkylineTexture() {
  const w = 1024, h = 512;
  const c = canvas(w, h);
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, w, h);
  let s = 77;
  const rnd = () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; };
  for (let layer = 0; layer < 3; layer++) {
    const base = h;
    let x = -20;
    const col = ['#0b2634', '#0e3142', '#123b4f'][layer];
    ctx.fillStyle = col;
    while (x < w + 20) {
      const bw = 34 + rnd() * 80;
      const bh = (130 + rnd() * 260) * (1 - layer * 0.16);
      ctx.fillRect(x, base - bh, bw, bh);
      // windows
      const cols = Math.floor(bw / 16), rows = Math.floor(bh / 22);
      for (let r = 0; r < rows; r++) {
        for (let cc = 0; cc < cols; cc++) {
          if (rnd() < 0.28) {
            ctx.fillStyle = rnd() < 0.72 ? 'rgba(255,225,170,.72)' : 'rgba(127,230,255,.7)';
            ctx.fillRect(x + 5 + cc * 16, base - bh + 8 + r * 22, 5, 8);
          }
        }
      }
      ctx.fillStyle = col;
      x += bw + 6 + rnd() * 16;
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function makeSparkTexture() {
  return makeGlowTexture(64);
}

// ---------- reusable props ----------

export function makeArrow(from, to, color = '#7fe6ff', opts = {}) {
  const a = new THREE.Vector3(...from), b = new THREE.Vector3(...to);
  const dir = b.clone().sub(a);
  const len = dir.length();
  const headLen = opts.headLen ?? Math.min(0.14, len * 0.3);
  const bodyLen = Math.max(0.02, len - headLen);
  const radius = opts.radius ?? 0.012;
  const g = new THREE.Group();
  const mat = glow(color, opts.opacity ?? 1.0);
  const body = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, bodyLen, 10), mat);
  body.position.y = bodyLen / 2;
  const head = new THREE.Mesh(new THREE.ConeGeometry(radius * 2.6, headLen, 14), mat);
  head.position.y = bodyLen + headLen / 2;
  g.add(body, head);
  g.position.copy(a);
  g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  return g;
}

export function makeRing(radius, tube = 0.02, color = '#7fe6ff', opts = {}) {
  const mat = opts.standard ? std(color, 0.25, opts.metalness ?? 0.2) : glow(color, opts.opacity ?? 1.0);
  if (opts.standard && opts.emissiveIntensity) {
    mat.emissive = new THREE.Color(color);
    mat.emissiveIntensity = opts.emissiveIntensity;
  }
  const m = new THREE.Mesh(new THREE.TorusGeometry(radius, tube, 10, opts.segments ?? 64), mat);
  m.rotation.x = Math.PI / 2;
  if (opts.renderOrder) m.renderOrder = opts.renderOrder;
  return m;
}

export function makeSoftBox(w = 1.2, h = 0.7, color = '#eafcff', opacity = 0.85) {
  const mat = new THREE.MeshBasicMaterial({
    color: new THREE.Color(color), transparent: true, opacity, side: THREE.DoubleSide, toneMapped: false,
  });
  mat.fog = false;
  markNoEnv(mat);
  return new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
}

export function makeSpotBeam(color = '#7fe6ff', opacity = 0.12, radius = 0.55, length = 4.5) {
  const geo = new THREE.ConeGeometry(radius, length, 28, 1, true);
  geo.translate(0, -length / 2, 0);
  const mat = new THREE.MeshBasicMaterial({
    color: new THREE.Color(color),
    transparent: true,
    opacity,
    side: THREE.DoubleSide,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    toneMapped: false,
  });
  mat.fog = false;
  markNoEnv(mat);
  const m = new THREE.Mesh(geo, mat);
  m.renderOrder = 2;
  return m;
}

export function makePhone() {
  const g = new THREE.Group();
  const bodyMat = std('#0b0d10', 0.18, 0.7);
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.18, 0.012), bodyMat);
  g.add(body);
  const screenMat = new THREE.MeshBasicMaterial({ color: new THREE.Color('#8fe7ff'), toneMapped: false });
  markNoEnv(screenMat);
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.078, 0.158), screenMat);
  screen.position.z = 0.0068;
  g.add(screen);
  const play = new THREE.Mesh(new THREE.CircleGeometry(0.018, 24), glow('#ff4fa3'));
  play.position.set(0, 0.005, 0.0072);
  g.add(play);
  const tri = new THREE.Mesh(new THREE.ConeGeometry(0.008, 0.016, 3), glow('#ffffff'));
  tri.rotation.z = -Math.PI / 2;
  tri.position.set(0.002, 0.005, 0.0076);
  g.add(tri);
  // LorrieEX watermark on the back / case
  const logo = makeLogoPlane('LorrieEX', 0.075, 0.022, { color: '#ffffff', glowColor: '#ff4fa3', fontPx: 110, glowBlur: 10 });
  logo.position.set(0, -0.07, -0.0075);
  logo.rotation.y = Math.PI;
  g.add(logo);
  return g;
}

export function makeTripod(height = 1.22) {
  const g = new THREE.Group();
  const mat = std('#14181d', 0.28, 0.8);
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.018, height, 12), mat);
  pole.position.y = height / 2;
  g.add(pole);
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2 + 0.4;
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.009, 0.012, 0.72, 8), mat);
    leg.position.set(Math.cos(a) * 0.16, 0.34, Math.sin(a) * 0.16);
    leg.rotation.z = Math.cos(a) * 0.3;
    leg.rotation.x = -Math.sin(a) * 0.3;
    g.add(leg);
  }
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.045, 0.12), mat);
  head.position.y = height + 0.02;
  g.add(head);
  const phone = makePhone();
  phone.position.set(0, height + 0.13, 0.015);
  phone.rotation.x = -0.12;
  g.add(phone);
  const ringLight = makeRing(0.09, 0.012, '#f8fdff', { segments: 40 });
  ringLight.position.set(0, height + 0.14, -0.05);
  g.add(ringLight);
  g.userData.phone = phone;
  g.userData.ringLight = ringLight;
  return g;
}

export function makeSpeaker() {
  const g = new THREE.Group();
  const cabinet = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.68, 0.34), std('#10151b', 0.32, 0.35));
  cabinet.position.y = 0.34;
  g.add(cabinet);
  const wooferMat = std('#1b232b', 0.25, 0.6);
  for (const [y, r] of [[0.48, 0.15], [0.22, 0.11]]) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(r, 0.02, 10, 44), std('#2d3a44', 0.2, 0.8));
    ring.position.set(0, y, 0.172);
    g.add(ring);
    const cone = new THREE.Mesh(new THREE.CircleGeometry(r * 0.82, 40), wooferMat);
    cone.position.set(0, y, 0.173);
    g.add(cone);
  }
  const logo = makeLogoPlane('LorrieEX', 0.32, 0.1, { color: '#ffffff', glowColor: '#7fe6ff', fontPx: 96, glowBlur: 12 });
  logo.position.set(0, 0.62, 0.173);
  g.add(logo);
  return g;
}

export function makeWaterBottle(color = '#7fe6ff') {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.038, 0.20, 20), wet(color));
  body.position.y = 0.10;
  g.add(body);
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.035, 20), std('#e8f6ff', 0.25, 0.5));
  cap.position.y = 0.217;
  g.add(cap);
  const label = makeLogoPlane('LorrieEX', 0.08, 0.024, { color: '#10242c', glowColor: '#ffffff', glow: false, fontPx: 120 });
  label.position.set(0, 0.10, 0.0385);
  g.add(label);
  return g;
}

export function makeMirrorWall(width = 4.2, height = 3.2) {
  const g = new THREE.Group();
  const frame = new THREE.Mesh(new THREE.BoxGeometry(width + 0.16, height + 0.16, 0.08), std('#15313f', 0.24, 0.7));
  frame.position.y = height / 2;
  g.add(frame);
  const glassMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color('#2b7388'),
    roughness: 0.08,
    metalness: 0.72,
    envMapIntensity: 1.25,
  });
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(width, height), glassMat);
  glass.position.set(0, height / 2, 0.044);
  g.add(glass);
  // the mirror catches the locked cyan cyclorama wash so the studio stays bright
  const c = document.createElement('canvas');
  c.width = 256; c.height = 256;
  const ctx = c.getContext('2d');
  const grad = ctx.createRadialGradient(128, 118, 12, 128, 128, 176);
  grad.addColorStop(0, '#98bfd0');
  grad.addColorStop(0.55, '#74b7ca');
  grad.addColorStop(1, '#58abc5');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 256, 256);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const backGlow = new THREE.Mesh(
    new THREE.PlaneGeometry(width, height),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0.86, depthWrite: false })
  );
  backGlow.position.set(0, height / 2, 0.046);
  g.add(backGlow);
  // a soft reflection smear of the studio light, so the mirror reads as glass
  const smear = makeSoftBox(width * 0.72, 0.5, '#bff2ff', 0.10);
  smear.position.set(-0.4, height * 0.62, 0.05);
  smear.rotation.z = -0.2;
  g.add(smear);
  return g;
}

export function makeRepStack(count = 18) {
  const g = new THREE.Group();
  const mat = glow('#ff4fa3', 0.9);
  const mat2 = glow('#7fe6ff', 0.85);
  for (let i = 0; i < count; i++) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.26 - i * 0.004, 0.018, 8, 40), i % 2 ? mat : mat2);
    ring.rotation.x = Math.PI / 2;
    ring.position.y = 0.12 + i * 0.075;
    ring.userData.baseY = ring.position.y;
    ring.userData.index = i;
    g.add(ring);
  }
  const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.09, 1.42, 20, 1, true), membrane('#7fe6ff', 0.12));
  pillar.position.y = 0.72;
  g.add(pillar);
  return g;
}

export function makeCoverWall(colors = ['#ff78b7', '#ff8a5c', '#6db7ff', '#63e0cf']) {
  const g = new THREE.Group();
  const arches = [];
  for (let i = 0; i < 4; i++) {
    const x = -1.47 + i * 0.98;
    const arch = new THREE.Group();
    const mat = std('#122a36', 0.24, 0.55);
    const left = new THREE.Mesh(new THREE.BoxGeometry(0.07, 2.35, 0.28), mat);
    left.position.set(-0.37, 1.18, 0);
    const right = left.clone(); right.position.x = 0.37;
    const top = new THREE.Mesh(new THREE.BoxGeometry(0.81, 0.07, 0.28), mat);
    top.position.set(0, 2.35, 0);
    arch.add(left, right, top);
    const rimMat = glow(colors[i], 0.95);
    for (const [px, py, sx, sy] of [[-0.37, 1.18, 0.025, 2.35], [0.37, 1.18, 0.025, 2.35], [0, 2.35, 0.81, 0.025]]) {
      const rim = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, 0.035), rimMat);
      rim.position.set(px, py, 0.16);
      arch.add(rim);
    }
    // an abstract colour-coded LED portal rather than a stick figure
    const silMat = glow(colors[i], 0.34);
    const portal = new THREE.Mesh(new THREE.PlaneGeometry(0.52, 1.86), membrane(colors[i], 0.10));
    portal.position.set(0, 1.22, -0.06);
    arch.add(portal);
    for (const px of [-0.16, 0, 0.16]) {
      const bar = new THREE.Mesh(new THREE.BoxGeometry(0.022, 1.55, 0.018), silMat);
      bar.position.set(px, 1.22, 0.02);
      arch.add(bar);
    }
    const halo = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.015, 8, 36), silMat);
    halo.position.set(0, 1.62, 0.04);
    arch.add(halo);
    const base = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.09, 0.55), std('#0e222c', 0.2, 0.5));
    base.position.y = 0.045;
    arch.add(base);
    arch.position.set(x, 0, 0);
    arch.userData = { rimMat, silMat, color: colors[i], index: i };
    arches.push(arch);
    g.add(arch);
  }
  g.userData.arches = arches;
  return g;
}

export function makeBeatGrid() {
  const g = new THREE.Group();
  // glossy floor disc with a subtle grid
  const floorMat = wet('#2c8da8');
  floorMat.roughness = 0.26;
  const floor = new THREE.Mesh(new THREE.CircleGeometry(3.1, 72), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = 0;
  g.add(floor);
  // 8 count pads around the centre
  const pads = [];
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    const r = 1.18;
    const pad = new THREE.Mesh(
      new THREE.CircleGeometry(0.20, 32),
      glow(i % 2 ? '#ff78b7' : '#7fe6ff', 0.85)
    );
    pad.rotation.x = -Math.PI / 2;
    pad.position.set(Math.cos(a) * r, 0.012, Math.sin(a) * r);
    pad.userData = { index: i, baseOpacity: 0.85 };
    pads.push(pad);
    g.add(pad);
    const tick = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.012, 0.16), std('#d6fbff', 0.3, 0.4));
    tick.position.set(Math.cos(a) * (r + 0.32), 0.012, Math.sin(a) * (r + 0.32));
    tick.rotation.y = -a;
    g.add(tick);
  }
  // half-time and double-time rings
  const ringMatA = glow('#7fe6ff', 0.6);
  const ringMatB = glow('#ff4fa3', 0.55);
  const halfRing = new THREE.Mesh(new THREE.TorusGeometry(1.85, 0.035, 10, 72), ringMatA);
  halfRing.rotation.x = Math.PI / 2; halfRing.position.y = 0.02;
  const doubleRing = new THREE.Mesh(new THREE.TorusGeometry(0.66, 0.028, 10, 60), ringMatB);
  doubleRing.rotation.x = Math.PI / 2; doubleRing.position.y = 0.025;
  const outerRing = new THREE.Mesh(new THREE.TorusGeometry(2.55, 0.03, 10, 80), std('#133949', 0.2, 0.7));
  outerRing.rotation.x = Math.PI / 2; outerRing.position.y = 0.02;
  g.add(halfRing, doubleRing, outerRing);
  // central tempo orb (pushed behind the dancer so the body and grid both read)
  const orb = new THREE.Mesh(new THREE.SphereGeometry(0.16, 32, 20), glow('#eafcff', 0.95));
  orb.position.set(0, 0.38, -0.86);
  const orbRing = makeRing(0.28, 0.018, '#7fe6ff', { segments: 48 });
  orbRing.position.set(0, 0.38, -0.86);
  g.add(orb, orbRing);
  g.userData = { pads, halfRing, doubleRing, orb, orbRing };
  return g;
}

export function makeSparkles(count = 90, color = '#fff1a8') {
  const geo = new THREE.BufferGeometry();
  const pos = new Float32Array(count * 3);
  let s = 991;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  for (let i = 0; i < count; i++) {
    pos[i * 3] = (rnd() - 0.5) * 5.6;
    pos[i * 3 + 1] = 0.3 + rnd() * 4.2;
    pos[i * 3 + 2] = (rnd() - 0.5) * 3.2 - 0.6;
  }
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const mat = new THREE.PointsMaterial({
    color: new THREE.Color(color),
    size: 0.055,
    map: makeSparkTexture(),
    transparent: true,
    opacity: 0.0,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    sizeAttenuation: true,
    toneMapped: false,
  });
  mat.fog = false;
  markNoEnv(mat);
  const points = new THREE.Points(geo, mat);
  points.userData = { base: pos.slice() };
  return points;
}

export function makeSkylinePlane() {
  const tex = makeSkylineTexture();
  const mat = new THREE.MeshBasicMaterial({
    map: tex,
    transparent: true,
    depthWrite: false,
    toneMapped: false,
    opacity: 0.9,
  });
  mat.fog = false;
  markNoEnv(mat);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(11, 5.5), mat);
  m.position.set(0, 2.6, -5.4);
  return m;
}
