// kit/avatars.js — realistic rigged avatars from the Microsoft Rocketbox
// library (via Avatar Studio, MIT licence). Replaces the old primitive rigs.
// Each GLB carries an ARKit face rig, Mixamo skeleton and 13 mocap clips.

import * as THREE from '../vendor/three/three.module.js';
import { GLTFLoader } from '../vendor/three/GLTFLoader.js';
import { wet, std, glow } from './props.js';

// ARKit expressions (same names as Avatar Studio's catalog).
const both = (l, r, v) => ({ [l]: v, [r]: v });
export const EXPRESSIONS = {
  Neutral: {},
  Smile: { ...both('mouthSmileLeft', 'mouthSmileRight', 0.62), ...both('cheekSquintLeft', 'cheekSquintRight', 0.28), ...both('eyeSquintLeft', 'eyeSquintRight', 0.12) },
  'Big laugh': {
    ...both('mouthSmileLeft', 'mouthSmileRight', 0.9), jawOpen: 0.36, ...both('cheekSquintLeft', 'cheekSquintRight', 0.5),
    ...both('eyeSquintLeft', 'eyeSquintRight', 0.35),
  },
  Excited: { ...both('mouthSmileLeft', 'mouthSmileRight', 0.8), jawOpen: 0.28, browInnerUp: 0.45, ...both('browOuterUpLeft', 'browOuterUpRight', 0.55), ...both('eyeWideLeft', 'eyeWideRight', 0.35) },
  Confident: { ...both('mouthSmileLeft', 'mouthSmileRight', 0.3), browOuterUpRight: 0.3, ...both('eyeSquintLeft', 'eyeSquintRight', 0.15), ...both('mouthPressLeft', 'mouthPressRight', 0.12) },
  Serious: { ...both('browDownLeft', 'browDownRight', 0.42), ...both('mouthPressLeft', 'mouthPressRight', 0.35), ...both('eyeSquintLeft', 'eyeSquintRight', 0.18) },
  Surprised: { browInnerUp: 0.85, ...both('browOuterUpLeft', 'browOuterUpRight', 0.85), ...both('eyeWideLeft', 'eyeWideRight', 0.75), jawOpen: 0.28 },
  Wink: { eyeBlinkLeft: 0.95, ...both('mouthSmileLeft', 'mouthSmileRight', 0.45), cheekSquintLeft: 0.35 },
};

export function blendExpression(a, b, u) {
  const out = {};
  const keys = new Set([...Object.keys(a || {}), ...Object.keys(b || {})]);
  for (const k of keys) {
    const va = (a && a[k]) || 0;
    const vb = (b && b[k]) || 0;
    const v = va + (vb - va) * u;
    if (v > 0.001) out[k] = v;
  }
  return out;
}

export const AVATAR_DEFS = {
  mai: {
    url: 'assets/avatars/priya.glb', label: 'Mai Linhi', height: 1.67, seed: 3,
    tint: '#515763', outfitRoughness: 0.58, outfitMetalness: 0.0, outfitEnv: 0.7,
    castShadow: true, xray: false,
    shape: { Hips: [1.03, 1, 1.04], Spine2: [1.02, 1, 1.03] },
  },
  lorrie: {
    url: 'assets/avatars/mei.glb', label: 'Lorrie', height: 1.71, seed: 11,
    recolor: 'crimson', outfitRoughness: 0.32, outfitMetalness: 0.02, outfitEnv: 0.95,
    castShadow: true, xray: false, overlay: 'lorrie', hideShoes: true, shorts: 0.43,
    shape: { Hips: [1.08, 1, 1.12], Spine1: [0.97, 1, 0.96], Spine2: [1.03, 1, 1.10] },
  },
  nova: {
    url: 'assets/avatars/olivia.glb', label: 'Nova', height: 1.77, seed: 23,
    tint: '#b9c9ff', outfitRoughness: 0.42, outfitMetalness: 0.0, outfitEnv: 0.8,
    castShadow: true, xray: false,
    shape: { Hips: [1.02, 1, 1.03], Spine2: [1.02, 1, 1.03] },
  },
  xray: {
    url: 'assets/avatars/mei.glb', label: 'X-ray body', height: 1.70, seed: 7,
    castShadow: false, xray: true,
  },
};

const loader = new GLTFLoader();

function rgbToHsv(r, g, b) {
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn;
  let h = 0;
  if (d > 1e-6) {
    if (mx === r) h = ((g - b) / d) % 6;
    else if (mx === g) h = (b - r) / d + 2;
    else h = (r - g) / d + 4;
    h /= 6;
    if (h < 0) h += 1;
  }
  const s = mx <= 1e-6 ? 0 : d / mx;
  return [h, s, mx];
}
function hsvToRgb(h, s, v) {
  const i = Math.floor(h * 6), f = h * 6 - i;
  const p = v * (1 - s), q = v * (1 - f * s), t = v * (1 - (1 - f) * s);
  switch (((i % 6) + 6) % 6) {
    case 0: return [v, t, p];
    case 1: return [q, v, p];
    case 2: return [p, v, t];
    case 3: return [p, q, v];
    case 4: return [t, p, v];
    default: return [v, p, q];
  }
}

function recolourOutfitMap(material, kind) {
  if (kind !== 'crimson') return;
  const map = material.map;
  if (!map || !map.image) return;
  const img = map.image;
  const w = img.width || img.videoWidth || 0;
  const h = img.height || img.videoHeight || 0;
  if (!w || !h) return;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(img, 0, 0, w, h);
  const data = ctx.getImageData(0, 0, w, h);
  const p = data.data;
  for (let i = 0; i < p.length; i += 4) {
    let [hh, ss, vv] = rgbToHsv(p[i] / 255, p[i + 1] / 255, p[i + 2] / 255);
    // Mei's camisole is purple/magenta; pants are near-black, skin is warm.
    if (hh >= 0.68 && hh <= 0.95 && ss > 0.22 && vv > 0.10) {
      const [r, g, b] = hsvToRgb(0.962, Math.min(1, ss * 1.08 + 0.08), Math.min(1, vv * 0.76 + 0.04));
      p[i] = Math.round(r * 255);
      p[i + 1] = Math.round(g * 255);
      p[i + 2] = Math.round(b * 255);
    }
  }
  ctx.putImageData(data, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = map.colorSpace;
  tex.flipY = map.flipY;
  tex.wrapS = map.wrapS;
  tex.wrapT = map.wrapT;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  material.map = tex;
  material.needsUpdate = true;
}

function findBone(root, key) {
  const target = key.toLowerCase();
  let found = null;
  root.traverse((o) => {
    if (found || !o.isBone) return;
    const n = (o.name || '').toLowerCase();
    // GLTFLoader strips colons from "mixamorig:Spine1" -> "mixamorigSpine1",
    // and some exporters use underscores or spaces. Normalise both sides.
    const norm = n.replace(/[^a-z0-9]/g, '');
    if (norm === target || norm === `mixamorig${target}` || norm.endsWith(target)) found = o;
  });
  return found;
}

function makeXrayMaterial() {
  const mat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color('#0b3a4d'),
    emissive: new THREE.Color('#1590bd'),
    emissiveIntensity: 1.05,
    roughness: 0.22,
    metalness: 0.0,
    transparent: true,
    opacity: 0.30,
    depthWrite: false,
    side: THREE.DoubleSide,
    envMapIntensity: 0.25,
  });
  mat.fog = false;
  mat.userData = { ...(mat.userData || {}), noEnv: true };
  return mat;
}

function trimMeshBelowFraction(mesh, frac) {
  const geo = mesh.geometry;
  if (!geo) return;
  const pos = geo.attributes.position;
  if (!pos) return;
  if (!geo.boundingBox) geo.computeBoundingBox();
  const bb = geo.boundingBox;
  const cut = bb.min.y + (bb.max.y - bb.min.y) * frac;
  let src;
  if (geo.index) src = geo.index.array;
  else {
    src = new Uint32Array(pos.count);
    for (let i = 0; i < pos.count; i++) src[i] = i;
  }
  const keep = [];
  for (let i = 0; i < src.length; i += 3) {
    const a = src[i], b = src[i + 1], c = src[i + 2];
    const cy = (pos.getY(a) + pos.getY(b) + pos.getY(c)) / 3;
    if (cy >= cut) keep.push(a, b, c);
  }
  if (keep.length) {
    geo.setIndex(keep);
    geo.computeBoundingSphere();
  }
}

export async function loadAvatar(def) {
  const gltf = await loader.loadAsync(def.url);
  const model = gltf.scene;
  model.updateMatrixWorld(true);

  const meshes = [];
  model.traverse((o) => {
    if (o.isMesh) meshes.push(o);
  });

  const names = new Set(meshes.map((m) => m.name));
  const hasOriginal = names.has('Outfit_original');
  const keep = def.xray
    ? (hasOriginal ? ['Body', 'Hair', 'Outfit_original', 'Skin_original', 'Shoes'] : ['Body', 'Hair', 'Outfit_formal', 'Skin_formal', 'Shoes'])
    : (hasOriginal ? ['Body', 'Hair', 'Outfit_original', 'Skin_original', 'Shoes'] : ['Body', 'Hair', 'Outfit_formal', 'Skin_formal', 'Shoes']);

  const xrayMat = def.xray ? makeXrayMaterial() : null;
  const materials = new Map();

  for (const mesh of meshes) {
    mesh.visible = keep.includes(mesh.name);
    mesh.frustumCulled = false;
    mesh.castShadow = !!def.castShadow && mesh.name !== 'Hair' && mesh.name !== 'f003_opacity';
    mesh.receiveShadow = false;
    if (!mesh.visible) continue;
    if (def.xray) {
      mesh.material = xrayMat;
      mesh.castShadow = false;
      continue;
    }
    const src = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material;
    const mat = src.clone();
    mat.fog = false;
    mat.envMapIntensity = 0.7;
    if (mesh.name === 'Hair') {
      mat.transparent = true;
      mat.alphaTest = 0.22;
      mat.depthWrite = false;
      mat.side = THREE.DoubleSide;
      mat.envMapIntensity = 0.9;
    }
    if (mesh.name === 'Body' || mesh.name === 'Skin_original' || mesh.name === 'Skin_formal') {
      // realistic skin: a little less plastic, keep the photographed albedo/normal maps
      mat.roughness = Math.max(0.42, Math.min(0.62, mat.roughness ?? 0.5));
      mat.envMapIntensity = 0.55;
    }
    if (mesh.name === 'Outfit_original' || mesh.name === 'Outfit_formal') {
      if (def.tint) mat.color.multiply(new THREE.Color(def.tint));
      if (def.recolor) recolourOutfitMap(mat, def.recolor);
      mat.roughness = def.outfitRoughness ?? 0.5;
      mat.metalness = def.outfitMetalness ?? 0.0;
      mat.envMapIntensity = def.outfitEnv ?? 0.75;
      if (mat.map) mat.map.anisotropy = 4;
    }
    if (def.shorts && mesh.name === 'Outfit_original') {
      // cut the trousers into short shorts; the legs (Body) show underneath
      trimMeshBelowFraction(mesh, def.shorts);
    }
    if (mesh.name === 'Shoes') {
      if (def.recolor === 'crimson') {
        mat.color.multiply(new THREE.Color('#3a2b2e'));
        mat.roughness = 0.3;
      } else if (def.tint) {
        mat.color.multiply(new THREE.Color('#555b66'));
        mat.roughness = 0.38;
      }
      mat.envMapIntensity = 0.8;
    }
    mesh.material = mat;
    materials.set(mesh.name, mat);
  }

  const bones = {};
  for (const k of ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head',
    'LeftShoulder', 'RightShoulder', 'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm',
    'LeftHand', 'RightHand', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg',
    'LeftFoot', 'RightFoot', 'LeftEye', 'RightEye']) {
    const b = findBone(model, k);
    if (b) bones[k] = b;
  }

  const mixer = new THREE.AnimationMixer(model);
  const actions = {};
  for (const clip of gltf.animations) {
    const action = mixer.clipAction(clip);
    action.play();
    action.enabled = false;
    action.setEffectiveWeight(0);
    actions[clip.name] = action;
  }

  // morph targets for ARKit expressions, shared by all skinned meshes
  const morphMeshes = [];
  for (const mesh of meshes) {
    if (mesh.visible && mesh.morphTargetDictionary && mesh.morphTargetInfluences) morphMeshes.push(mesh);
  }

  const actor = {
    id: def.label || 'avatar',
    def,
    root: new THREE.Group(),
    model,
    meshes,
    materials,
    bones,
    mixer,
    actions,
    morphMeshes,
    morphMaps: morphMeshes.map((m) => m.morphTargetDictionary),
    xrayMat,
    seed: def.seed || 1,
    height: def.height,
    currentClip: 'Idle',
    currentState: { clip: 'Idle', offset: 0, rate: 1 },
  };
  actor.root.name = actor.id;
  actor.root.add(model);
  actor.root.visible = true;

  // pose once in Idle so the scaling box reflects the standing figure
  setClipWeights(actor, [{ name: 'Idle', weight: 1, offset: 0.9, rate: 1 }], 0);
  model.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(model);
  const size = box.getSize(new THREE.Vector3());
  const s = def.height / Math.max(size.y, 0.01);
  model.scale.multiplyScalar(s);
  model.updateMatrixWorld(true);
  const box2 = new THREE.Box3().setFromObject(model);
  model.position.x -= (box2.min.x + box2.max.x) / 2;
  model.position.z -= (box2.min.z + box2.max.z) / 2;
  model.position.y -= box2.min.y;
  model.updateMatrixWorld(true);
  actor.scaleFactor = s;

  if (def.shape) {
    for (const [key, vals] of Object.entries(def.shape)) {
      const b = bones[key];
      if (b) b.scale.multiply(new THREE.Vector3(vals[0], vals[1], vals[2]));
    }
  }
  if (def.hideShoes) {
    for (const mesh of meshes) if (mesh.name === 'Shoes') mesh.visible = false;
  }

  if (def.overlay === 'lorrie') createLorrieOverlay(actor);

  if (def.xray) {
    // Hologram shell: no shadows, no fog, always glowing.
    for (const mesh of meshes) {
      if (!mesh.visible) continue;
      mesh.castShadow = false;
      mesh.receiveShadow = false;
    }
  }
  return actor;
}

// ---------- deterministic clip + expression evaluation ----------

export function setClipWeights(actor, list, t) {
  const active = new Map();
  for (const item of list) {
    if (!item || item.weight <= 0.0001) continue;
    const a = actor.actions[item.name];
    if (!a) continue;
    active.set(item.name, item);
  }
  if (!active.size) {
    const a = actor.actions.Idle || Object.values(actor.actions)[0];
    if (a) active.set('Idle', { name: a.getClip().name, weight: 1, offset: 0, rate: 1 });
  }
  actor._applyParity = (actor._applyParity || 0) ^ 1;
  const eps = actor._applyParity ? 0.0004 : -0.0004;
  for (const [name, action] of Object.entries(actor.actions)) {
    const item = active.get(name);
    if (!item) {
      action.enabled = false;
      action.setEffectiveWeight(0);
      continue;
    }
    const dur = action.getClip().duration || 1;
    // A held pose freezes the clip at a chosen fraction (e.g. Cheer 0.35 is a
    // great one-arm-up dance pose) while the overlay supplies the sway.
    const raw = item.hold != null ? item.hold * dur : t * (item.rate ?? 1) + (item.offset ?? 0);
    action.enabled = true;
    action.paused = false;
    action.timeScale = 1;
    // PropertyMixer skips writing an unchanged pose back onto the bones. The
    // procedural dance overlay then accumulates rotations on top frame after
    // frame, tipping the cast over during long renders. A sub-millisecond
    // alternating probe keeps every bound bone re-written each evaluation.
    action.time = ((((raw + eps) % dur) + dur) % dur);
    action.setEffectiveWeight(item.weight);
  }
  actor.mixer.update(0);
  actor.currentClip = list.find((i) => i && i.weight > 0.5)?.name || 'Idle';
}

export function setExpression(actor, weights, t) {
  const seed = actor.seed || 0;
  const period = 3.0 + ((seed * 7) % 9) * 0.16;
  const phase = ((t + seed * 0.47) % period + period) % period;
  let blink = 0;
  if (phase < 0.14) blink = Math.sin((phase / 0.14) * Math.PI);
  const w = { ...(weights || {}) };
  const bl = Math.max(w.eyeBlinkLeft || 0, blink * 0.95);
  const br = Math.max(w.eyeBlinkRight || 0, blink * 0.95);
  if (bl > 0.001) w.eyeBlinkLeft = bl;
  if (br > 0.001) w.eyeBlinkRight = br;
  for (let mi = 0; mi < actor.morphMeshes.length; mi++) {
    const mesh = actor.morphMeshes[mi];
    const dict = actor.morphMaps[mi];
    const inf = mesh.morphTargetInfluences;
    if (!dict || !inf) continue;
    inf.fill(0);
    for (const k of Object.keys(w)) {
      const idx = dict[k];
      if (idx != null && idx < inf.length) inf[idx] = Math.max(0, Math.min(1, w[k]));
    }
    mesh.morphTargetInfluences = inf;
  }
}

// ---------- procedural dance / isolation layers ----------

function rotateBone(bone, x, y, z) {
  if (!bone) return;
  if (x) bone.rotateX(x);
  if (y) bone.rotateY(y);
  if (z) bone.rotateZ(z);
}

export function applyDanceOverlay(actor, t, energy = 0.3, sway = 0.3, phase = 0) {
  const b = actor.bones;
  if (!b.Hips) return;
  const beat = t * 2.0; // 120 bpm feel
  const s1 = Math.sin(t * 1.9 + phase);
  const s2 = Math.sin(beat * Math.PI * 2 + phase);
  const s3 = Math.sin(beat * Math.PI + phase * 0.7);
  const e = Math.max(0, Math.min(1.2, energy));
  const w = Math.max(0, Math.min(1.2, sway));
  rotateBone(b.Hips, 0.012 * e * s2, 0.055 * w * s1, 0.032 * w * s3);
  rotateBone(b.Spine1, 0.018 * e * s3, -0.035 * w * s1, -0.022 * w * s3);
  rotateBone(b.Spine2, 0.010 * e * s2, -0.025 * w * s1, -0.012 * w * s3);
  rotateBone(b.Head, 0.018 * s2, 0.04 * w * s1, -0.025 * w * s3);
  rotateBone(b.LeftArm, 0, 0, 0.03 * e * s2);
  rotateBone(b.RightArm, 0, 0, -0.03 * e * s2);
}

// Line 5 ("Head. Shoulders. Hips. Knees.") drives one isolated part per word.
export function applyIsolationOverlay(actor, p, t) {
  const b = actor.bones;
  if (!b.Hips) return;
  const pulse = (i) => p[i] || 0;
  // head
  rotateBone(b.Head, 0.12 * pulse(0), 0.32 * pulse(0), 0.14 * pulse(0));
  // shoulders
  rotateBone(b.LeftShoulder, 0, 0, -0.20 * pulse(1));
  rotateBone(b.RightShoulder, 0, 0, 0.20 * pulse(1));
  rotateBone(b.LeftArm, 0, 0, -0.22 * pulse(1));
  rotateBone(b.RightArm, 0, 0, 0.22 * pulse(1));
  // hips
  rotateBone(b.Hips, 0, 0.16 * pulse(2), 0.13 * pulse(2));
  // knees
  rotateBone(b.LeftUpLeg, -0.14 * pulse(3), 0, 0);
  rotateBone(b.RightUpLeg, -0.14 * pulse(3), 0, 0);
  rotateBone(b.LeftLeg, 0.34 * pulse(3), 0, 0);
  rotateBone(b.RightLeg, 0.34 * pulse(3), 0, 0);
}

// ---------- world-space helpers ----------

const _v = new THREE.Vector3();
const _q = new THREE.Quaternion();
export function boneWorld(actor, name, target = new THREE.Vector3()) {
  const b = actor.bones[name];
  if (!b) return target.set(0, 0, 0);
  b.updateWorldMatrix(true, false);
  return b.getWorldPosition(target);
}

export function rootForward(actor, target = new THREE.Vector3()) {
  // characters face +Z in their own frame; include the holder yaw
  actor.root.updateMatrixWorld(true);
  return target.set(0, 0, 1).applyQuaternion(actor.root.getWorldQuaternion(_q)).normalize();
}

export function rootUp(actor, target = new THREE.Vector3()) {
  return target.set(0, 1, 0);
}

export function applyBlendedState(actor, prev, cur, u, t, phase = 0) {
  const pc = prev || cur;
  const item = (s, weight) => ({ name: s.clip, weight, hold: s.hold, offset: s.offset || 0, rate: s.rate ?? 1 });
  let clips;
  if (pc.clip === cur.clip) {
    if (pc.hold != null || cur.hold != null) {
      const h0 = pc.hold ?? cur.hold;
      const h1 = cur.hold ?? pc.hold;
      clips = [{ name: cur.clip, weight: 1, hold: h0 + (h1 - h0) * u }];
    } else {
      clips = [item(cur, 1)];
    }
  } else if (u < 0.999) {
    clips = [item(pc, 1 - u), item(cur, u)];
  } else {
    clips = [item(cur, 1)];
  }
  setClipWeights(actor, clips, t);
  const expr = blendExpression(EXPRESSIONS[pc.expr || 'Neutral'], EXPRESSIONS[cur.expr || 'Confident'], u);
  setExpression(actor, expr, t);
  applyDanceOverlay(actor, t, cur.energy ?? 0.3, cur.sway ?? 0.3, phase);
}

// ---------- Lorrie's signature stage look: corset, garters, thigh bands, heels ----------
// Rigid accessories follow the real skeleton in actor-root local space, on top
// of the recoloured Rocketbox camisole and trousers.

function addMesh(parent, geo, mat, pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1]) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(pos[0], pos[1], pos[2]);
  m.rotation.set(rot[0], rot[1], rot[2]);
  m.scale.set(scale[0], scale[1], scale[2]);
  m.castShadow = true;
  m.receiveShadow = false;
  parent.add(m);
  return m;
}

function makeStrapMesh(radius, mat) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, 1, 8), mat);
  m.castShadow = false;
  m.userData.base = 1;
  return m;
}

function placeStrap(mesh, a, b) {
  const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z;
  const len = Math.max(0.01, Math.hypot(dx, dy, dz));
  mesh.position.set((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2);
  _q.setFromUnitVectors(new THREE.Vector3(0, 1, 0), _v.set(dx, dy, dz).normalize());
  mesh.quaternion.copy(_q);
  mesh.scale.set(1, len, 1);
}

function makeHeelGroup(black, red, metal) {
  const g = new THREE.Group();
  // sculpted front / instep, red sole and a proper stiletto
  addMesh(g, new THREE.CylinderGeometry(0.019, 0.044, 0.19, 12), black, [0, 0.062, 0.068], [Math.PI / 2, 0, 0], [1, 1, 0.82]);
  addMesh(g, new THREE.SphereGeometry(0.045, 14, 10), black, [0, 0.092, -0.008], [0, 0, 0], [0.82, 0.62, 0.9]);
  addMesh(g, new THREE.BoxGeometry(0.074, 0.012, 0.215), red, [0, 0.014, 0.060], [0.03, 0, 0]);
  addMesh(g, new THREE.CylinderGeometry(0.017, 0.006, 0.11, 10), black, [0, 0.058, -0.054]);
  addMesh(g, new THREE.TorusGeometry(0.040, 0.0055, 8, 24), black, [0, 0.115, -0.004], [Math.PI / 2, 0, 0], [1, 0.9, 1]);
  addMesh(g, new THREE.SphereGeometry(0.008, 8, 6), metal, [0.039, 0.115, 0.005]);
  return g;
}

export function createLorrieOverlay(actor) {
  const root = actor.root;
  const black = wet('#0b0a0e');
  black.roughness = 0.24;
  const crimson = std('#a31731', 0.24, 0.25);
  crimson.emissive = new THREE.Color('#31040b');
  crimson.emissiveIntensity = 0.35;
  const redSole = std('#b01824', 0.35, 0.0);
  const metal = std('#ffd36b', 0.18, 1.0);
  for (const m of [black, crimson, redSole, metal]) { if ('fog' in m) m.fog = false; }

  const group = new THREE.Group();
  group.name = 'lorrie-overlay';
  root.add(group);

  // fitted waist corset (deep black satin with crimson trim and gold buckle)
  const corset = new THREE.Group();
  const corsetH = 0.175;
  const bandMat = black.clone(); bandMat.side = THREE.DoubleSide;
  addMesh(corset, new THREE.CylinderGeometry(0.116, 0.132, corsetH, 28, 1, true), bandMat, [0, 0, 0], [0, 0, 0], [1, 1, 0.74]);
  addMesh(corset, new THREE.TorusGeometry(0.116, 0.007, 8, 32), crimson, [0, corsetH / 2, 0], [Math.PI / 2, 0, 0], [1, 0.74, 1]);
  addMesh(corset, new THREE.TorusGeometry(0.132, 0.008, 8, 32), crimson, [0, -corsetH / 2, 0], [Math.PI / 2, 0, 0], [1, 0.74, 1]);
  addMesh(corset, new THREE.SphereGeometry(0.013, 10, 8), metal, [0, corsetH / 2 - 0.008, 0.088]);
  addMesh(corset, new THREE.BoxGeometry(0.036, 0.012, 0.006), crimson, [0, corsetH / 2 - 0.008, 0.092]);
  group.add(corset);

  // stiletto heels
  const heelL = makeHeelGroup(black, redSole, metal);
  const heelR = makeHeelGroup(black, redSole, metal);
  group.add(heelL, heelR);

  // sheer black stockings over the bare legs (cut shorts show the tops)
  const stockingMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color('#0d0b11'),
    roughness: 0.38,
    metalness: 0.0,
    transparent: true,
    opacity: 0.62,
    side: THREE.DoubleSide,
    depthWrite: false,
    envMapIntensity: 0.55,
  });
  stockingMat.fog = false;
  const stockingGeoThigh = new THREE.CylinderGeometry(0.058, 0.082, 1, 14, 1, true);
  const stockingGeoShin = new THREE.CylinderGeometry(0.039, 0.060, 1, 14, 1, true);
  const stockings = [];
  for (let i = 0; i < 4; i++) {
    const m = new THREE.Mesh(i % 2 === 0 ? stockingGeoThigh : stockingGeoShin, stockingMat);
    m.castShadow = false;
    m.receiveShadow = false;
    m.renderOrder = 1;
    group.add(m);
    stockings.push(m);
  }

  // The Rocketbox avatar only carries head/hands in its Body mesh (the
  // original outfit is long trousers), so bare legs are built on the leg
  // bones under the sheer stockings.
  const skinMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color('#d8b29a'),
    roughness: 0.5,
    metalness: 0.0,
    envMapIntensity: 0.5,
  });
  skinMat.fog = false;
  const skinThighGeo = new THREE.CylinderGeometry(0.052, 0.077, 1, 16, 1, true);
  const skinShinGeo = new THREE.CylinderGeometry(0.035, 0.053, 1, 16, 1, true);
  const skins = [];
  for (let i = 0; i < 4; i++) {
    const m = new THREE.Mesh(i % 2 === 0 ? skinThighGeo : skinShinGeo, skinMat);
    m.castShadow = true;
    m.receiveShadow = false;
    group.add(m);
    skins.push(m);
  }
  const knees = [];
  for (let i = 0; i < 2; i++) {
    const k = new THREE.Mesh(new THREE.SphereGeometry(0.054, 16, 12), skinMat);
    k.castShadow = true;
    group.add(k);
    knees.push(k);
  }

  // garter straps + thigh bands
  const straps = [makeStrapMesh(0.0055, crimson), makeStrapMesh(0.0055, crimson), makeStrapMesh(0.0055, crimson), makeStrapMesh(0.0055, crimson)];
  for (const s of straps) group.add(s);
  const bands = [];
  for (let i = 0; i < 2; i++) {
    const b = addMesh(group, new THREE.TorusGeometry(0.084, 0.0065, 8, 30), crimson, [0, 0, 0], [0, 0, 0]);
    addMesh(b, new THREE.SphereGeometry(0.009, 8, 6), metal, [0, 0.086, 0]);
    bands.push(b);
  }

  actor.overlay = { group, corset, heelL, heelR, straps, bands, stockings, skins, knees };
  return actor.overlay;
}

const _lv = new THREE.Vector3();
const _lh = new THREE.Vector3();
const _ls = new THREE.Vector3();
const _lk = new THREE.Vector3();
const _lf2 = new THREE.Vector3();
const _topF = new THREE.Vector3();
const _topB = new THREE.Vector3();
const _botF = new THREE.Vector3();
const _botB = new THREE.Vector3();
const _bp = new THREE.Vector3();
const _dir = new THREE.Vector3();
const _segA = new THREE.Vector3();
const _segB = new THREE.Vector3();
const _spineDir = new THREE.Vector3();
const _cb = new THREE.Vector3();

function localBone(actor, key, target) {
  boneWorld(actor, key, target);
  return actor.root.worldToLocal(target);
}

export function updateLorrieOverlay(actor) {
  const o = actor.overlay;
  if (!o) return;
  const root = actor.root;
  root.updateMatrixWorld(true);

  // corset hugs the natural waist and leans with the torso
  localBone(actor, 'Hips', _lh);
  localBone(actor, 'Spine1', _ls);
  _spineDir.copy(_ls).sub(_lh);
  const cx = _lh.x + _spineDir.x * 0.72, cy = _lh.y + _spineDir.y * 0.72, cz = _lh.z + _spineDir.z * 0.72;
  o.corset.position.set(cx, cy, cz);
  if (_spineDir.lengthSq() > 1e-5) {
    _q.setFromUnitVectors(new THREE.Vector3(0, 1, 0), _v.copy(_spineDir).normalize());
    o.corset.quaternion.copy(_q);
  }
  _cb.copy(_lh).addScaledVector(_spineDir, 0.62);

  // heels follow the feet in local space
  localBone(actor, 'LeftFoot', _lv);
  o.heelL.position.set(_lv.x, Math.max(0, _lv.y - 0.090), _lv.z);
  localBone(actor, 'RightFoot', _lv);
  o.heelR.position.set(_lv.x, Math.max(0, _lv.y - 0.090), _lv.z);

  // stockings, thigh bands and garter straps
  const legs = [
    { side: 'Left', band: o.bands[0], sF: o.straps[0], sB: o.straps[1], th: o.stockings[0], sh: o.stockings[1], skTh: o.skins[0], skSh: o.skins[1], knee: o.knees[0] },
    { side: 'Right', band: o.bands[1], sF: o.straps[2], sB: o.straps[3], th: o.stockings[2], sh: o.stockings[3], skTh: o.skins[2], skSh: o.skins[3], knee: o.knees[1] },
  ];
  for (const L of legs) {
    localBone(actor, `${L.side}UpLeg`, _lh);
    localBone(actor, `${L.side}Leg`, _lk);
    localBone(actor, `${L.side}Foot`, _lf2);

    // thigh: skin leg from just under the shorts hem, stocking over it down past the knee
    _dir.copy(_lk).sub(_lh);
    const tlen = Math.max(0.05, _dir.length());
    _dir.normalize();
    _segA.copy(_lh).addScaledVector(_dir, tlen * 0.40);
    _segB.copy(_lh).addScaledVector(_dir, tlen * 1.05);
    placeStrap(L.skTh, _segA, _segB);
    _segA.copy(_lh).addScaledVector(_dir, tlen * 0.39);
    _segB.copy(_lh).addScaledVector(_dir, tlen * 1.06);
    placeStrap(L.th, _segA, _segB);
    L.knee.position.copy(_lk);

    // shin: knee to above the ankle, skin under sheer stocking
    _dir.copy(_lf2).sub(_lk);
    const slen = Math.max(0.05, _dir.length());
    _dir.normalize();
    _segA.copy(_lk).addScaledVector(_dir, -slen * 0.04);
    _segB.copy(_lk).addScaledVector(_dir, slen * 0.98);
    placeStrap(L.skSh, _segA, _segB);
    _segB.copy(_lk).addScaledVector(_dir, slen * 0.93);
    placeStrap(L.sh, _segA, _segB);

    // thigh band sits on the stocking top
    _dir.copy(_lk).sub(_lh).normalize();
    _bp.copy(_lh).addScaledVector(_dir, tlen * 0.58);
    L.band.position.copy(_bp);
    _q.setFromUnitVectors(new THREE.Vector3(0, 0, 1), _dir);
    L.band.quaternion.copy(_q);

    _topF.set(cx + (_bp.x - cx) * 0.62, _cb.y + 0.01, cz + 0.056);
    _topB.set(cx + (_bp.x - cx) * 0.62, _cb.y + 0.01, cz - 0.056);
    _botF.set(_bp.x, _bp.y, _bp.z + 0.074);
    _botB.set(_bp.x, _bp.y, _bp.z - 0.074);
    placeStrap(L.sF, _topF, _botF);
    placeStrap(L.sB, _topB, _botB);
  }
}
