// kit/actors.js — the stylized dancers: Lorrie, Mai Linhi and Nova.
// Built from real-scale primitives (metres), with rigged arms, legs, hands,
// faces, hair, stage outfits, heels and the LorrieEX watermark.

import * as THREE from '../vendor/three/three.module.js';
import { DIM, TISSUE } from './anatomy.js';
import {
  skinMat, wet, std, matte, makeFabricMaterial, stockingMat, glow,
  makeLogoPlane, markNoEnv,
} from './props.js';

const OUTFITS = {
  lorrie: {
    main: '#7c1228', trim: '#140b10', accent: '#ff7ab8', lip: '#d02a47',
    hair: '#120c10', skin: '#e4ae8b', shoe: '#0a0a0d', sole: '#d11c2e',
    metal: '#ffd36b', stocking: '#17131a', stockingOpacity: 0.33,
    bust: 1.08, hip: 1.04, height: 1.0, coveredTorso: true, thong: true,
    boots: 'stiletto', jewelry: 'gold', hairStyle: 'ponytail', logoColor: '#ffffff',
    fabric: 'gloss',
  },
  mai: {
    main: '#111217', trim: '#ff5fa2', accent: '#7fe6ff', lip: '#d94b6a',
    hair: '#2a1a18', skin: '#e6b594', shoe: '#0a0a0c', sole: '#121216',
    metal: '#e8eef5', stocking: '#17131a', stockingOpacity: 0.0,
    bust: 0.98, hip: 0.98, height: 0.975, coveredTorso: false, thong: false,
    boots: 'knee', jewelry: 'silver', hairStyle: 'ponytail', logoColor: '#ffffff',
    fabric: 'weave',
  },
  nova: {
    main: '#1b3a8f', trim: '#c8b6ff', accent: '#5bcffa', lip: '#7a2a56',
    hair: '#100d14', skin: '#d9a181', shoe: '#090a10', sole: '#141522',
    metal: '#e7e9f4', stocking: '#14121a', stockingOpacity: 0.30,
    bust: 1.0, hip: 1.0, height: 1.015, coveredTorso: true, thong: false,
    boots: 'ankle', jewelry: 'silver', hairStyle: 'long', logoColor: '#ffffff',
    fabric: 'gloss',
  },
};

const _m = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _v0 = new THREE.Vector3();
const _v1 = new THREE.Vector3();

function add(parent, geo, mat, pos = [0, 0, 0], rot = [0, 0, 0], scale = [1, 1, 1], shadow = true) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(pos[0], pos[1], pos[2]);
  m.rotation.set(rot[0], rot[1], rot[2]);
  m.scale.set(scale[0], scale[1], scale[2]);
  m.castShadow = shadow;
  m.receiveShadow = false;
  parent.add(m);
  return m;
}

function makeStrap(a, b, radius, mat, parent) {
  const start = new THREE.Vector3(...a), end = new THREE.Vector3(...b);
  const len = start.distanceTo(end);
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, len, 8), mat);
  m.position.copy(start).add(end).multiplyScalar(0.5);
  _q.setFromUnitVectors(new THREE.Vector3(0, 1, 0), end.clone().sub(start).normalize());
  m.quaternion.copy(_q);
  m.castShadow = false;
  parent.add(m);
  return m;
}

function makeHand(skin, sideSign) {
  const g = new THREE.Group();
  const palm = add(g, new THREE.SphereGeometry(0.032, 12, 10), skin, [0, -0.026, 0], [0, 0, 0], [0.86, 1.14, 0.42], false);
  const fingers = new THREE.Group();
  for (let i = 0; i < 4; i++) {
    const f = add(fingers, new THREE.CapsuleGeometry(0.006, 0.036, 4, 8), skin,
      [(i - 1.5) * 0.013, -0.058 + Math.abs(i - 1.5) * 0.004, 0], [0.1, 0, 0], [1, 1, 1], false);
    f.userData.baseY = f.position.y;
  }
  g.add(fingers);
  const thumb = add(g, new THREE.CapsuleGeometry(0.0065, 0.028, 4, 8), skin,
    [sideSign * 0.027, -0.034, 0.006], [0.2, 0, -sideSign * 0.72], [1, 1, 1], false);
  g.add(thumb);
  return { group: g, fingers, thumb, palm };
}

function makeFoot(shoeMat, soleMat, outfit, sideSign) {
  const g = new THREE.Group();
  const floor = -DIM.heel;
  // sculpted toe / instep
  const toe = add(g, new THREE.CylinderGeometry(0.022, 0.047, 0.19, 10), shoeMat,
    [0, floor + 0.048, 0.062], [Math.PI / 2, 0, 0], [1, 1, 0.8], false);
  const instep = add(g, new THREE.SphereGeometry(0.045, 12, 10), shoeMat,
    [0, floor + 0.075, -0.006], [0, 0, 0], [0.82, 0.62, 0.9], false);
  // sole
  const sole = add(g, new THREE.BoxGeometry(0.074, 0.012, 0.205), soleMat,
    [0, floor + 0.016, 0.060], [0.03, 0, 0], [1, 1, 1], false);
  // heel
  if (outfit.boots === 'stiletto') {
    add(g, new THREE.CylinderGeometry(0.019, 0.007, DIM.heel, 12), shoeMat,
      [0, floor + DIM.heel / 2 + 0.006, -0.058], [0.05, 0, 0], [1, 1, 1], false);
    add(g, new THREE.BoxGeometry(0.062, 0.012, 0.065), soleMat,
      [0, floor + 0.016, -0.052], [0, 0, 0], [1, 1, 1], false);
  } else if (outfit.boots === 'knee') {
    add(g, new THREE.BoxGeometry(0.058, DIM.heel, 0.055), shoeMat,
      [0, floor + DIM.heel / 2 + 0.004, -0.052], [0, 0, 0], [1, 1, 1], false);
    add(g, new THREE.BoxGeometry(0.088, 0.042, 0.225), soleMat,
      [0, floor + 0.022, 0.055], [0, 0, 0], [1, 1, 1], false);
    add(g, new THREE.BoxGeometry(0.088, 0.04, 0.23), shoeMat,
      [0, floor + 0.05, 0.055], [0, 0, 0], [1, 1, 1], false);
  } else {
    add(g, new THREE.BoxGeometry(0.052, 0.085, 0.052), shoeMat,
      [0, floor + 0.055, -0.05], [0, 0, 0], [1, 1, 1], false);
    add(g, new THREE.BoxGeometry(0.086, 0.032, 0.22), soleMat,
      [0, floor + 0.016, 0.055], [0, 0, 0], [1, 1, 1], false);
  }
  // ankle strap
  const strap = add(g, new THREE.TorusGeometry(0.041, 0.006, 8, 28), shoeMat,
    [0, -0.018, -0.004], [Math.PI / 2, 0, 0], [1, 0.9, 1], false);
  g.userData = { toe, instep, sole, strap };
  return g;
}

function tubeMesh(points, radius, mat, parent, segments = 24, radial = 8) {
  const curve = new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p)));
  const geo = new THREE.TubeGeometry(curve, segments, radius, radial, false);
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = false;
  parent.add(m);
  return m;
}

function buildHair(headGroup, hairMat, accentMat, outfit, metalMat) {
  const parts = {};
  // skull cap — fitted to the slimmer head, not a helmet
  const cap = add(headGroup, new THREE.SphereGeometry(0.102, 28, 20), hairMat,
    [0, 0.018, -0.028], [0, 0, 0], [0.92, 1.04, 0.98], false);
  parts.cap = cap;

  if (outfit.hairStyle === 'ponytail') {
    // face-framing fringe / bangs
    if (outfit === OUTFITS.mai) {
      // curtain bangs with a centre part
      add(headGroup, new THREE.SphereGeometry(0.052, 16, 12), hairMat,
        [0.034, 0.083, 0.056], [0.1, 0, -0.30], [0.92, 0.38, 0.46], false);
      add(headGroup, new THREE.SphereGeometry(0.052, 16, 12), hairMat,
        [-0.034, 0.083, 0.056], [0.1, 0, 0.30], [0.92, 0.38, 0.46], false);
      add(headGroup, new THREE.SphereGeometry(0.022, 12, 8), hairMat,
        [0.0, 0.092, 0.060], [0.1, 0, 0], [0.75, 0.55, 0.5], false);
      tubeMesh([[0.070, 0.060, 0.050], [0.081, -0.005, 0.058], [0.078, -0.085, 0.048]], 0.014, hairMat, headGroup, 12, 6);
      tubeMesh([[-0.070, 0.060, 0.050], [-0.081, -0.005, 0.058], [-0.078, -0.085, 0.048]], 0.014, hairMat, headGroup, 12, 6);
    } else {
      // Lorrie: side-swept fringe and a long lock over one shoulder
      add(headGroup, new THREE.SphereGeometry(0.060, 18, 12), hairMat,
        [0.028, 0.082, 0.058], [0.08, 0, 0.32], [1.05, 0.36, 0.48], false);
      const lock = tubeMesh([[0.064, 0.045, 0.048], [0.083, -0.06, 0.068], [0.078, -0.20, 0.082], [0.056, -0.35, 0.068], [0.042, -0.46, 0.044]], 0.022, hairMat, headGroup, 22, 8);
      lock.castShadow = true;
      parts.lock = lock;
      tubeMesh([[-0.072, 0.052, 0.035], [-0.085, -0.03, 0.045], [-0.083, -0.115, 0.035]], 0.013, hairMat, headGroup, 12, 6);
    }
    // high ponytail
    const pivot = new THREE.Group();
    pivot.position.set(0, 0.082, -0.090);
    headGroup.add(pivot);
    const ponyPoints = outfit === OUTFITS.mai
      ? [[0, 0, 0], [0.005, -0.10, -0.11], [0.01, -0.28, -0.13], [0.0, -0.47, -0.08], [0.0, -0.58, 0.0]]
      : [[0, 0, 0], [0.0, -0.11, -0.12], [0.0, -0.32, -0.15], [0.0, -0.55, -0.09], [0.0, -0.68, 0.02]];
    tubeMesh(ponyPoints, 0.036, hairMat, pivot, 28, 10);
    add(pivot, new THREE.TorusGeometry(0.036, 0.009, 8, 24), accentMat, [0, 0.005, -0.005], [Math.PI / 2, 0, 0], [1, 1, 1], false);
    parts.ponytail = pivot;
  } else {
    // Nova: sleek centre part, long straight hair down the back
    tubeMesh([[0, 0.085, -0.040], [0, 0.04, -0.105], [0, -0.16, -0.115], [0, -0.42, -0.105], [0, -0.62, -0.08]], 0.055, hairMat, headGroup, 22, 10);
    tubeMesh([[0.060, 0.070, -0.035], [0.092, -0.02, -0.085], [0.098, -0.26, -0.10], [0.085, -0.54, -0.09]], 0.042, hairMat, headGroup, 22, 8);
    tubeMesh([[-0.060, 0.070, -0.035], [-0.092, -0.02, -0.085], [-0.098, -0.26, -0.10], [-0.085, -0.54, -0.09]], 0.042, hairMat, headGroup, 22, 8);
    tubeMesh([[0.078, 0.055, 0.040], [0.088, -0.04, 0.052], [0.082, -0.16, 0.048]], 0.014, hairMat, headGroup, 12, 6);
    tubeMesh([[-0.078, 0.055, 0.040], [-0.088, -0.04, 0.052], [-0.082, -0.16, 0.048]], 0.014, hairMat, headGroup, 12, 6);
    add(headGroup, new THREE.BoxGeometry(0.028, 0.014, 0.012), metalMat, [0.078, 0.048, 0.020], [0, 0, -0.25], [1, 1, 1], false);
    parts.ponytail = null;
  }
  return parts;
}

function buildFace(headGroup, outfit, mats) {
  const parts = { eyes: {}, brows: {}, mouth: null };
  const { skin, skinDeep, hairMat, lipMat, jewelryMat, blushMat } = mats;

  // slim V-line chin
  add(headGroup, new THREE.SphereGeometry(0.048, 16, 12), skin, [0, -0.076, 0.030], [0, 0, 0], [0.80, 0.72, 0.86], false);
  // ears + hoops
  for (const sx of [-1, 1]) {
    add(headGroup, new THREE.SphereGeometry(0.017, 10, 8), skin, [sx * 0.084, 0.0, 0.0], [0, 0, 0], [0.8, 1.3, 1.0], false);
    const hoop = add(headGroup, new THREE.TorusGeometry(0.018, 0.0042, 8, 22), jewelryMat,
      [sx * 0.100, -0.036, 0.012], [0, 0, 0], [1, 1.18, 1], false);
    parts[`earring${sx < 0 ? 'L' : 'R'}`] = hoop;
  }

  // eyes (groups so they can blink and widen)
  for (const [name, sx] of [['L', -1], ['R', 1]]) {
    const group = new THREE.Group();
    group.position.set(sx * 0.036, 0.022, 0.079);
    headGroup.add(group);
    const white = add(group, new THREE.SphereGeometry(0.020, 18, 12), mats.eyeWhite,
      [0, 0, 0], [0, 0, 0], [1.08, 0.64, 0.55], false);
    const iris = add(group, new THREE.SphereGeometry(0.0100, 16, 12), mats.iris,
      [0, 0, 0.0075], [0, 0, 0], [1, 1, 0.55], false);
    const highlight = add(group, new THREE.SphereGeometry(0.0026, 8, 6), mats.whiteGlow,
      [0.0035, 0.0020, 0.0144], [0, 0, 0], [1, 1, 1], false);
    const lash = add(group, new THREE.CapsuleGeometry(0.0032, 0.036, 4, 8), mats.lash,
      [sx * 0.002, 0.0170, 0.0160], [0, 0, Math.PI / 2 + sx * 0.10], [1, 1, 1], false);
    // upper and lower lids make an almond eye instead of a round ball
    add(group, new THREE.SphereGeometry(0.0205, 16, 10), mats.skin,
      [sx * 0.002, 0.0135, 0.0035], [0, 0, 0], [1.10, 0.33, 0.58], false);
    add(group, new THREE.SphereGeometry(0.0200, 16, 10), mats.skin,
      [sx * 0.002, -0.0148, 0.0025], [0, 0, 0], [1.04, 0.20, 0.54], false);
    // soft eyeshadow
    add(group, new THREE.SphereGeometry(0.018, 12, 8), mats.shadowMat,
      [sx * 0.002, 0.010, 0.003], [0, 0, 0], [1.16, 0.66, 0.24], false);
    group.userData = { iris, highlight, white, lash, irisBase: iris.position.clone() };
    parts.eyes[name] = group;
  }

  // brows — softly arched, friendly rather than stern
  for (const [name, sx] of [['L', -1], ['R', 1]]) {
    const brow = add(headGroup, new THREE.CapsuleGeometry(0.0030, 0.029, 4, 8), mats.brow,
      [sx * 0.037, 0.050, 0.080], [0, 0, Math.PI / 2 + sx * 0.10], [1, 1, 0.8], false);
    brow.userData = { baseY: brow.position.y, baseX: brow.position.x, baseRot: brow.rotation.z, sx };
    parts.brows[name] = brow;
  }

  // nose bridge + slim tip
  add(headGroup, new THREE.CapsuleGeometry(0.005, 0.024, 4, 8), skin, [0, 0.030, 0.083], [0, 0, 0], [1, 1, 0.8], false);
  add(headGroup, new THREE.SphereGeometry(0.0115, 14, 10), skin, [0, 0.000, 0.089], [0, 0, 0], [0.70, 1.10, 0.80], false);

  // mouth with corners that lift on a smile
  const mouth = new THREE.Group();
  mouth.position.set(0, -0.043, 0.083);
  headGroup.add(mouth);
  add(mouth, new THREE.SphereGeometry(0.021, 14, 10), lipMat, [0, 0.003, 0], [0, 0, 0], [1.00, 0.25, 0.43], false);
  add(mouth, new THREE.SphereGeometry(0.020, 14, 10), lipMat, [0, -0.003, 0.002], [0, 0, 0], [0.96, 0.33, 0.46], false);
  parts.mouth = mouth;
  parts.corners = [];
  for (const sx of [-1, 1]) {
    const c = add(mouth, new THREE.SphereGeometry(0.0038, 8, 6), lipMat, [sx * 0.021, 0.000, 0.004], [0, 0, 0], [1, 0.7, 0.8], false);
    c.userData = { baseX: c.position.x, baseY: c.position.y, sx };
    parts.corners.push(c);
  }

  // blush — small and soft, not painted circles
  for (const sx of [-1, 1]) {
    add(headGroup, new THREE.SphereGeometry(0.018, 12, 8), blushMat, [sx * 0.051, -0.012, 0.070], [0, 0, 0], [1.0, 0.60, 0.14], false);
  }

  // eyeliner wings at the outer corners
  for (const sx of [-1, 1]) {
    add(headGroup, new THREE.ConeGeometry(0.0035, 0.012, 6), mats.lash,
      [sx * 0.057, 0.034, 0.094], [0, 0, sx * -0.9], [1, 1, 1], false);
  }
  return parts;
}

export function makeDancer(opts = {}) {
  const outfit = OUTFITS[opts.outfit || 'mai'] || OUTFITS.mai;
  const id = opts.id || opts.outfit || 'mai';
  const root = new THREE.Group();
  root.name = id;
  const h = outfit.height;
  root.scale.setScalar(h);

  const mainMat = outfit.fabric === 'weave'
    ? makeFabricMaterial(outfit.main, { roughness: 0.68, bumpScale: 0.005, repeat: 6 })
    : wet(outfit.main);
  const trimMat = std(outfit.trim, 0.22, 0.55);
  const accentMat = wet(outfit.accent);
  const metalMat = std(outfit.metal, 0.2, 1.0);
  const goldMat = std(outfit.metal, 0.18, 1.0);
  const shoeMat = wet(outfit.shoe);
  const soleMat = std(outfit.sole, 0.4, 0.0);
  const skin = skinMat(outfit.skin);
  const skinDeep = skinMat('#cf967a');
  const hairMat = wet(outfit.hair);
  hairMat.roughness = 0.18;
  const lipMat = wet(outfit.lip);
  const stocking = stockingMat(outfit.stocking, outfit.stockingOpacity);
  const eyeWhite = std('#f7f2ee', 0.35, 0.0);
  const iris = std(outfit === OUTFITS.nova ? '#2a1d24' : '#32201a', 0.18, 0.0);
  const whiteGlow = glow('#ffffff', 1.0);
  const lash = matte('#0c0a0d');
  const browMat = matte('#241715');
  const shadowMat = markNoEnv(new THREE.MeshBasicMaterial({
    color: new THREE.Color(outfit === OUTFITS.lorrie ? '#7d2b63' : outfit === OUTFITS.nova ? '#5a3c8c' : '#b45a6f'),
    transparent: true, opacity: 0.24, depthWrite: false, side: THREE.DoubleSide,
  }));
  const blushMat = markNoEnv(new THREE.MeshBasicMaterial({
    color: new THREE.Color('#ff8fa3'), transparent: true, opacity: 0.11, depthWrite: false,
  }));
  const mats = { skin, skinDeep, mainMat, trimMat, accentMat, metalMat, goldMat, shoeMat, soleMat, hairMat, lipMat, stocking, eyeWhite, iris, whiteGlow, lash, browMat, shadowMat, blushMat, brow: browMat, jewelryMat: goldMat };
  // The cast stays crisp in front of the fogged sets.
  for (const m of Object.values(mats)) {
    if (m && 'fog' in m) m.fog = false;
  }

  // ---------- legs ----------
  const legs = {};
  for (const [name, sx] of [['L', -1], ['R', 1]]) {
    const hip = new THREE.Group();
    hip.position.set(sx * DIM.hipX, DIM.hipY, 0);
    root.add(hip);
    const thigh = add(hip, new THREE.CapsuleGeometry(0.078, DIM.thigh, 8, 16), skin,
      [0, -DIM.thigh / 2, 0], [0, 0, 0], [1, 1, 1]);
    if (outfit.stockingOpacity > 0) {
      add(hip, new THREE.CapsuleGeometry(0.082, DIM.thigh, 8, 16), stocking,
        [0, -DIM.thigh / 2, 0], [0, 0, 0], [1, 1, 1], false);
    }
    const knee = new THREE.Group();
    knee.position.y = -DIM.thigh;
    hip.add(knee);
    const shin = add(knee, new THREE.CapsuleGeometry(0.052, DIM.shin, 8, 16), skin,
      [0, -DIM.shin / 2, 0], [0, 0, 0], [1, 1, 1]);
    if (outfit.stockingOpacity > 0 && outfit.boots !== 'knee') {
      add(knee, new THREE.CapsuleGeometry(0.056, DIM.shin, 8, 16), stocking,
        [0, -DIM.shin / 2, 0], [0, 0, 0], [1, 1, 1], false);
    }
    if (outfit.boots === 'knee') {
      add(knee, new THREE.CylinderGeometry(0.068, 0.055, 0.38, 18), shoeMat,
        [0, -0.195, 0.0], [0, 0, 0], [1, 0.94, 1]);
      add(knee, new THREE.TorusGeometry(0.066, 0.008, 8, 26), trimMat,
        [0, -0.020, 0], [Math.PI / 2, 0, 0], [1, 1, 1], false);
    } else if (outfit.boots === 'ankle') {
      add(knee, new THREE.CylinderGeometry(0.058, 0.051, 0.16, 16), shoeMat,
        [0, -0.33, 0.0], [0, 0, 0], [1, 0.95, 1]);
    }
    if (outfit.stockingOpacity > 0 && outfit.boots === 'stiletto') {
      add(hip, new THREE.TorusGeometry(0.080, 0.008, 8, 24), trimMat,
        [0, -0.19, 0], [Math.PI / 2, 0, 0], [1, 1, 1], false);
      // garter straps from the hip to the stocking band
      makeStrap([sx * 0.130, 0.075, 0.035], [sx * 0.090, -0.43, 0.020], 0.0065, trimMat, hip);
      makeStrap([sx * 0.130, 0.075, -0.050], [sx * 0.088, -0.43, -0.040], 0.0065, trimMat, hip);
    }
    const foot = makeFoot(shoeMat, soleMat, outfit, sx);
    foot.position.y = -DIM.shin;
    knee.add(foot);
    legs[name] = { hip, knee, foot, thigh, shin };
  }

  // ---------- pelvis ----------
  const pelvis = new THREE.Group();
  pelvis.position.y = DIM.pelvisY;
  root.add(pelvis);

  const hipScale = outfit.hip;
  // front pelvis / bodysuit bottom
  add(pelvis, new THREE.SphereGeometry(1, 26, 20), mainMat,
    [0, 0.004, 0.018], [0, 0, 0], [0.160 * hipScale, 0.105, 0.105], true);
  // glutes: Lorrie's are sheer-stockinged and exposed by the high-cut back
  for (const sx of [-1, 1]) {
    const gx = sx * 0.070 * hipScale;
    add(pelvis, new THREE.SphereGeometry(1, 22, 18), outfit.thong ? skin : mainMat,
      [gx, -0.006, -0.064], [0, 0, 0], [0.098 * hipScale, 0.100, 0.098], true);
    if (outfit.stockingOpacity > 0) {
      add(pelvis, new THREE.SphereGeometry(1, 22, 18), stocking,
        [gx, -0.006, -0.068], [0, 0, 0], [0.102 * hipScale, 0.104, 0.102], false);
    }
  }
  if (outfit.thong) {
    // high-cut thong straps + centre back strap
    add(pelvis, new THREE.BoxGeometry(0.030, 0.136, 0.014), trimMat, [0, -0.010, -0.140], [0.08, 0, 0], [1, 1, 1], false);
    makeStrap([0.132 * hipScale, 0.070, 0.020], [0.048, 0.024, -0.126], 0.010, trimMat, pelvis);
    makeStrap([-0.132 * hipScale, 0.070, 0.020], [-0.048, 0.024, -0.126], 0.010, trimMat, pelvis);
    makeStrap([0, 0.062, 0.126], [0, -0.066, 0.096], 0.009, trimMat, pelvis);
  } else {
    // waistband / belt
    add(pelvis, new THREE.TorusGeometry(0.130, 0.012, 8, 36), trimMat,
      [0, 0.122, 0.0], [Math.PI / 2, 0, 0], [1, 1, 0.82], false);
    if (outfit === OUTFITS.mai) {
      add(pelvis, new THREE.BoxGeometry(0.050, 0.036, 0.020), metalMat, [0, 0.122, 0.110], [0, 0, 0], [1, 1, 1], false);
    }
  }
  // waist ring always
  add(pelvis, new THREE.TorusGeometry(0.122, 0.009, 8, 36), outfit === OUTFITS.lorrie ? trimMat : metalMat,
    [0, 0.128, 0.0], [Math.PI / 2, 0, 0], [1, 1, 0.82], false);

  // small waist connector
  add(pelvis, new THREE.CylinderGeometry(0.104, 0.132, 0.14, 20), outfit.coveredTorso ? mainMat : skin,
    [0, 0.075, 0.0], [0, 0, 0], [1, 0.9, 0.80], true);

  // ---------- torso ----------
  const torso = new THREE.Group();
  torso.position.y = 0.17;
  pelvis.add(torso);

  // waist + ribcage
  if (outfit.coveredTorso) {
    add(torso, new THREE.CylinderGeometry(0.145, 0.118, 0.20, 22), mainMat,
      [0, 0.075, 0.0], [0, 0, 0], [1, 0.92, 0.76], true);
  } else {
    add(torso, new THREE.CylinderGeometry(0.135, 0.118, 0.15, 22), skin,
      [0, 0.065, 0.0], [0, 0, 0], [1, 0.9, 0.76], true);
    add(torso, new THREE.CylinderGeometry(0.153, 0.138, 0.20, 22), mainMat,
      [0, 0.225, 0.0], [0, 0, 0], [1, 0.94, 0.78], true);
    add(torso, new THREE.TorusGeometry(0.139, 0.009, 8, 32), trimMat,
      [0, 0.129, 0.0], [Math.PI / 2, 0, 0], [1, 1, 0.78], false);
  }
  // ribcage / bust
  add(torso, new THREE.SphereGeometry(1, 24, 18), mainMat,
    [0, 0.205, 0.0], [0, 0, 0], [0.154, 0.144, 0.108], true);
  for (const sx of [-1, 1]) {
    add(torso, new THREE.SphereGeometry(1, 22, 16), mainMat,
      [sx * 0.066, 0.226, 0.088], [0, 0, 0], [0.090 * outfit.bust, 0.097 * outfit.bust, 0.080 * outfit.bust], true);
  }
  // neckline / cleavage wedge (flat V, not a protruding piece)
  add(torso, new THREE.SphereGeometry(1, 14, 10), skin,
    [0, 0.258, 0.128], [0, 0, 0], [0.028, 0.052, 0.014], false);
  // upper chest and bare shoulders
  add(torso, new THREE.SphereGeometry(1, 22, 14), skin,
    [0, 0.335, 0.0], [0, 0, 0], [0.170, 0.055, 0.094], true);
  // thin straps
  for (const sx of [-1, 1]) {
    makeStrap([sx * 0.092, 0.318, 0.086], [sx * 0.070, 0.392, 0.022], 0.007, mainMat, torso);
  }
  // neck
  add(torso, new THREE.CylinderGeometry(0.035, 0.042, 0.095, 16), skin, [0, 0.385, 0.0], [0, 0, 0], [1, 1, 0.95], true);
  // choker + pendant
  add(torso, new THREE.TorusGeometry(0.043, 0.006, 8, 26), goldMat,
    [0, 0.402, 0.006], [Math.PI / 2, 0, 0], [1, 1, 0.95], false);
  if (outfit === OUTFITS.lorrie) {
    add(torso, new THREE.SphereGeometry(0.011, 10, 8), goldMat, [0, 0.372, 0.056], [0, 0, 0], [0.8, 1.2, 0.6], false);
  }
  // Nova's subtle trans-colour ribbon on the wrist is added below; a belt pin here
  if (outfit === OUTFITS.nova) {
    for (const [i, c] of ['#5bcffa', '#f5a9b8', '#ffffff'].entries()) {
      add(pelvis, new THREE.SphereGeometry(0.008, 8, 6), glow(c, 0.95), [0.152, 0.128 - i * 0.019, 0.045], [0, 0, 0], [0.7, 1, 0.7], false);
    }
  }

  // core glow (shown in the studio for the "core does the work" line)
  const coreGlow = new THREE.Group();
  coreGlow.position.set(0, 0.01, 0.02);
  torso.add(coreGlow);
  const coreSphere = add(coreGlow, new THREE.SphereGeometry(0.050, 16, 12), glow('#ff7a6b', 0.95), [0, 0, 0], [0, 0, 0], [1, 1, 0.7], false);
  const coreRing = add(coreGlow, new THREE.TorusGeometry(0.105, 0.008, 8, 42), glow('#ffb3a6', 0.9), [0, 0, 0.036], [0, 0, 0], [1, 1, 1], false);
  coreGlow.visible = false;
  const coreLight = new THREE.PointLight('#ff7a6b', 0, 1.4, 2);
  coreLight.position.set(0, 0.01, 0.12);
  torso.add(coreLight);
  coreLight.visible = false;

  // ---------- head ----------
  const head = new THREE.Group();
  head.position.y = 0.46;
  torso.add(head);
  add(head, new THREE.SphereGeometry(DIM.headR, 28, 22), skin, [0, 0, 0], [0, 0, 0], [0.86, 1.10, 0.94], true);
  const face = buildFace(head, outfit, mats);
  const hair = buildHair(head, hairMat, accentMat, outfit, metalMat);

  // ---------- arms ----------
  const arms = {};
  for (const [name, sx] of [['L', -1], ['R', 1]]) {
    const shoulder = new THREE.Group();
    shoulder.position.set(sx * DIM.shoulderX, 0.29, 0.0);
    torso.add(shoulder);
    add(shoulder, new THREE.SphereGeometry(0.044, 14, 10), skin, [0, 0.0, 0], [0, 0, 0], [1, 1, 1], true);
    const upper = add(shoulder, new THREE.CapsuleGeometry(0.042, DIM.upperArm, 8, 14), skin,
      [0, -DIM.upperArm / 2, 0], [0, 0, 0], [1, 1, 1]);
    const elbow = new THREE.Group();
    elbow.position.y = -DIM.upperArm;
    shoulder.add(elbow);
    add(elbow, new THREE.SphereGeometry(0.034, 12, 10), skin, [0, 0, 0], [0, 0, 0], [1, 1, 1], false);
    const fore = add(elbow, new THREE.CapsuleGeometry(0.033, DIM.foreArm, 8, 14), skin,
      [0, -DIM.foreArm / 2, 0], [0, 0, 0], [1, 1, 1]);
    // bracelet / cuff
    add(elbow, new THREE.TorusGeometry(0.038, 0.006, 8, 24), goldMat,
      [0, -DIM.foreArm + 0.025, 0], [Math.PI / 2, 0, 0], [1, 1, 1], false);
    if (outfit === OUTFITS.nova) {
      for (const [i, c] of ['#5bcffa', '#f5a9b8', '#ffffff'].entries()) {
        add(elbow, new THREE.TorusGeometry(0.040, 0.0035, 6, 22), glow(c, 0.95),
          [0, -DIM.foreArm + 0.047 - i * 0.010, 0], [Math.PI / 2, 0, 0], [1, 1, 1], false);
      }
    }
    const hand = makeHand(skin, sx);
    hand.group.position.y = -DIM.foreArm;
    elbow.add(hand.group);
    arms[name] = { shoulder, elbow, hand: hand.group, fingers: hand.fingers, upper, fore };
  }

  // ---------- watermarks on clothes ----------
  const backLogo = makeLogoPlane('LorrieEX', 0.095, 0.030, {
    color: outfit === OUTFITS.lorrie ? '#ffe9f2' : '#ffffff',
    glowColor: outfit.accent, glow: false, fontPx: 118, opacity: 0.92,
  });
  backLogo.position.set(0, 0.100, -0.150);
  backLogo.rotation.y = Math.PI;
  pelvis.add(backLogo);
  const frontLogo = makeLogoPlane('LorrieEX', 0.075, 0.024, {
    color: '#ffffff', glowColor: outfit.accent, glow: false, fontPx: 122, opacity: 0.9,
  });
  frontLogo.position.set(-0.104, 0.085, 0.118);
  frontLogo.rotation.y = -0.28;
  torso.add(frontLogo);

  const dancer = {
    id, outfitName: opts.outfit || 'mai', outfit, root, pelvis, torso, head,
    arms, legs, face, hair, coreGlow, coreSphere, coreRing, coreLight, mats,
    logo: backLogo,
    base: { pelvisY: DIM.pelvisY, torsoY: 0.17, headY: 0.46 },
    seed: (id.charCodeAt(0) * 37 + (id.charCodeAt(1) || 11) * 13) % 100,
    isXray: false,
    expression: { smile: 0.08, eyeWide: 0, browRaise: 0, smirk: 0 },
  };
  return dancer;
}

// ---------- pose targets (pure functions of time, deterministic) ----------

function blankTarget() {
  return {
    rootRot: [0, 0, 0],
    pelvisPos: [0, DIM.pelvisY, 0],
    pelvisRot: [0, 0, 0],
    torsoPos: [0, 0.17, 0],
    torsoRot: [0, 0, 0],
    headRot: [0, 0, 0],
    armL: { shoulder: [0, 0, 0], elbow: [0, 0, 0], hand: [0, 0, 0] },
    armR: { shoulder: [0, 0, 0], elbow: [0, 0, 0], hand: [0, 0, 0] },
    legL: { hip: [0, 0, 0], knee: [0, 0, 0], foot: [0, 0, 0] },
    legR: { hip: [0, 0, 0], knee: [0, 0, 0], foot: [0, 0, 0] },
    smile: 0.10, eyeWide: 0.0, browRaise: 0.0, smirk: 0.0,
    eyeX: 0.0, eyeY: 0.0, core: 0.0,
  };
}

function pulse(t, bpm = 118) {
  const p = (t * bpm / 60) % 1;
  return Math.exp(-p * 6.5);
}

function setHandOnHip(T, side) {
  // side: 'L' or 'R' — the arm on that side rests on the hip.
  const a = side === 'L' ? T.armL : T.armR;
  const s = side === 'L' ? -1 : 1;
  a.shoulder = [0.05, 0.0, s * 0.74];
  a.elbow = [-0.42, 0.0, -s * 1.42];
  a.hand = [0.15, 0.0, s * 0.10];
}
function setRelaxedArm(T, side) {
  const a = side === 'L' ? T.armL : T.armR;
  const s = side === 'L' ? -1 : 1;
  a.shoulder = [0.10, 0.0, s * 0.14];
  a.elbow = [0.16, 0.0, s * 0.16];
  a.hand = [0.0, 0.0, 0.0];
}
function setPointArm(T, side) {
  const a = side === 'L' ? T.armL : T.armR;
  const s = side === 'L' ? -1 : 1;
  a.shoulder = [-1.36, 0.0, s * 0.20];
  a.elbow = [-0.10, 0.0, s * 0.04];
  a.hand = [0.05, 0.0, 0.0];
}
function setArmUp(T, side, bend = 0.55) {
  const a = side === 'L' ? T.armL : T.armR;
  const s = side === 'L' ? -1 : 1;
  a.shoulder = [-0.30, 0.0, s * 2.38];
  a.elbow = [-0.30, 0.0, s * bend];
  a.hand = [0.0, 0.0, 0.0];
}
function setArmToHair(T, side) {
  const a = side === 'L' ? T.armL : T.armR;
  const s = side === 'L' ? -1 : 1;
  a.shoulder = [-0.55, 0.0, s * 1.55];
  a.elbow = [-1.55, 0.0, s * 0.55];
  a.hand = [0.25, 0.0, 0.0];
}
function setStandLegs(T, weightSide, bounce = 0.0) {
  const b = bounce;
  // planted leg + relaxed bent leg
  if (weightSide === 'R') {
    T.legR.hip = [0.02, 0, 0.02];
    T.legR.knee = [0.04 + 0.13 * b, 0, 0];
    T.legL.hip = [-0.11, 0.0, -0.055];
    T.legL.knee = [0.23 + 0.10 * b, 0, 0];
    T.legL.foot = [-0.08, 0, 0];
  } else {
    T.legL.hip = [0.02, 0, -0.02];
    T.legL.knee = [0.04 + 0.13 * b, 0, 0];
    T.legR.hip = [-0.11, 0.0, 0.055];
    T.legR.knee = [0.23 + 0.10 * b, 0, 0];
    T.legR.foot = [-0.08, 0, 0];
  }
}

export function computePose(poseName, t, opts = {}) {
  const T = blankTarget();
  const side = opts.side === -1 ? -1 : 1;
  const bpm = opts.bpm || 118;
  const b = pulse(t, bpm);
  const sway = Math.sin(t * 1.55 + (opts.phase || 0));
  const slow = Math.sin(t * 0.9 + (opts.phase || 0) * 0.7);
  const weight = side === 1 ? 'R' : 'L';
  const free = side === 1 ? 'L' : 'R';

  switch (poseName) {
    case 'point':
    case 'pointMirror': {
      const pointSide = poseName === 'pointMirror' ? free : weight;
      setStandLegs(T, weight, b);
      T.pelvisPos[0] = 0.024 * side;
      T.pelvisRot = [0.0, 0.05 * side, -0.055 * side];
      T.torsoRot = [0.035 * b, -0.12 * side, 0.065 * side];
      T.headRot = [0.02, 0.06 * side, -0.04 * side];
      setPointArm(T, pointSide);
      setHandOnHip(T, pointSide === 'L' ? 'R' : 'L');
      T.smile = 0.34; T.browRaise = 0.08; T.smirk = 0.25;
      break;
    }
    case 'armsUp':
    case 'hairFlip': {
      setStandLegs(T, weight, b);
      T.pelvisPos[0] = 0.018 * side;
      T.pelvisRot = [0.0, 0.06 * side, 0.045 * side * (0.6 + 0.4 * sway)];
      T.torsoRot = [-0.10 + 0.03 * sway, -0.06 * side, -0.055 * side];
      T.headRot = [-0.05, 0.05 * side, 0.06 * side];
      setArmUp(T, 'L', 0.58 + 0.08 * sway);
      setArmUp(T, 'R', 0.58 - 0.08 * sway);
      T.smile = 0.62; T.browRaise = 0.15; T.eyeWide = 0.1; T.smirk = 0.1;
      break;
    }
    case 'bodyRoll': {
      setStandLegs(T, weight, b);
      T.pelvisPos[0] = 0.02 * side;
      T.pelvisRot = [0.02 * slow, 0.08 * slow, 0.05 * side];
      T.torsoRot = [-0.18 + 0.06 * slow, -0.10 * slow, -0.04 * side];
      T.headRot = [-0.10 + 0.05 * slow, 0.06 * slow, 0.05 * side];
      setArmUp(T, 'L', 0.78 + 0.06 * b);
      setArmUp(T, 'R', 0.78 + 0.06 * b);
      T.smile = 0.44; T.browRaise = 0.12; T.smirk = 0.35; T.eyeWide = 0.05;
      break;
    }
    case 'frameFace': {
      setStandLegs(T, weight, b);
      T.pelvisPos[0] = 0.02 * side;
      T.pelvisRot = [0, 0.04 * side, -0.05 * side];
      T.torsoRot = [0.04, 0.04 * side, 0.04 * side];
      T.headRot = [0.0, -0.05 * side, 0.10 * side];
      for (const s of ['L', 'R']) {
        const a = s === 'L' ? T.armL : T.armR;
        const sg = s === 'L' ? -1 : 1;
        a.shoulder = [-0.72, 0.0, sg * 1.45];
        a.elbow = [-1.35, 0.0, -sg * 0.78];
        a.hand = [0.15, 0.0, 0.0];
      }
      T.smile = 0.78; T.browRaise = 0.2; T.smirk = 0.2; T.eyeWide = 0.08;
      break;
    }
    case 'sultry': {
      // Lorrie's signature: weight on one hip, hand in hair, slow controlled sway.
      setStandLegs(T, weight, b * 0.7);
      T.pelvisPos[0] = 0.03 * side;
      T.pelvisRot = [0.01, 0.07 * slow, -0.075 * side];
      T.torsoRot = [-0.045 + 0.02 * slow, -0.10 * side, 0.07 * side];
      T.headRot = [-0.02, 0.08 * side + 0.04 * slow, 0.06 * side];
      setHandOnHip(T, free);
      setArmToHair(T, weight);
      T.smile = 0.36; T.browRaise = 0.14; T.smirk = 0.55; T.eyeWide = 0.06;
      break;
    }
    case 'listen': {
      // leaning toward the phone / practice monitor
      setStandLegs(T, weight, 0.3 * b);
      T.pelvisPos[0] = 0.025 * side;
      T.pelvisRot = [0.0, 0.05 * side, -0.05 * side];
      T.torsoRot = [0.13, -0.08 * side, 0.03 * side];
      T.headRot = [0.16, -0.06 * side, 0.03 * side];
      setHandOnHip(T, free);
      setPointArm(T, weight);
      T.smile = 0.22; T.browRaise = 0.05; T.smirk = 0.45;
      break;
    }
    case 'practice': {
      setStandLegs(T, weight, b);
      T.pelvisPos = [0.02 * side, DIM.pelvisY - 0.028 - 0.012 * b, 0];
      T.pelvisRot = [0.0, 0.04 * side, -0.035 * side];
      T.torsoRot = [0.09 + 0.03 * b, -0.10 * side, 0.035 * side];
      T.headRot = [0.03, 0.06 * side, -0.025 * side];
      // one arm across the body, the other out to the side
      T.armR.shoulder = [-0.82, 0.0, -0.26];
      T.armR.elbow = [-0.35, 0.0, -1.30];
      T.armR.hand = [0.1, 0.0, 0.0];
      T.armL.shoulder = [-0.25, 0.0, -1.28];
      T.armL.elbow = [-0.15, 0.0, -0.34];
      T.armL.hand = [0.0, 0.0, 0.0];
      // extra groove in the knees
      T.legL.hip[0] -= 0.10 * b;
      T.legR.hip[0] -= 0.10 * b;
      T.legL.knee[0] += 0.22 * b;
      T.legR.knee[0] += 0.22 * b;
      T.smile = 0.16; T.browRaise = -0.05; T.smirk = 0.0; // focused
      break;
    }
    case 'confident': {
      setStandLegs(T, weight, 0.35 * b);
      T.pelvisPos[0] = 0.028 * side;
      T.pelvisRot = [0.0, 0.07 * side, -0.065 * side];
      T.torsoRot = [-0.055 + 0.02 * slow, -0.11 * side, 0.055 * side];
      T.headRot = [-0.035, 0.07 * side, 0.045 * side];
      setHandOnHip(T, free);
      setRelaxedArm(T, weight);
      T.smile = 0.42; T.browRaise = 0.16; T.smirk = 0.42;
      break;
    }
    case 'finalMai': {
      setStandLegs(T, weight, 0.5 * b);
      T.pelvisPos[0] = 0.02 * side;
      T.pelvisRot = [0.0, 0.04 * side, -0.05 * side];
      T.torsoRot = [-0.06, -0.08 * side, 0.045 * side];
      T.headRot = [-0.02, 0.03 * side, 0.06 * side];
      setArmUp(T, free, 0.42);
      setHandOnHip(T, weight);
      T.smile = 0.86; T.browRaise = 0.22; T.smirk = 0.18; T.eyeWide = 0.08;
      break;
    }
    case 'finalLorrie': {
      setStandLegs(T, weight, 0.4 * b);
      T.pelvisPos[0] = 0.03 * side;
      T.pelvisRot = [0.0, 0.06 * side, -0.08 * side];
      T.torsoRot = [-0.05, -0.10 * side, 0.06 * side];
      T.headRot = [-0.03, 0.06 * side, 0.075 * side];
      setHandOnHip(T, free);
      setArmToHair(T, weight);
      T.smile = 0.56; T.browRaise = 0.16; T.smirk = 0.62; T.eyeWide = 0.06;
      break;
    }
    case 'finalNova': {
      setStandLegs(T, weight, 0.4 * b);
      T.pelvisPos[0] = 0.02 * side;
      T.pelvisRot = [0.0, 0.04 * side, -0.06 * side];
      T.torsoRot = [-0.05, 0.08 * side, 0.04 * side];
      T.headRot = [-0.03, -0.04 * side, -0.05 * side];
      setHandOnHip(T, weight);
      setArmUp(T, free, 0.22);
      T.smile = 0.5; T.browRaise = 0.14; T.smirk = 0.34; T.eyeWide = 0.04;
      break;
    }
    case 'idle':
    default: {
      setStandLegs(T, weight, 0.5 * b);
      T.pelvisPos[0] = 0.024 * side;
      T.pelvisRot = [0.0, 0.05 * side, -0.05 * side + 0.012 * sway];
      T.torsoRot = [0.015, -0.08 * side, 0.035 * side + 0.02 * sway];
      T.headRot = [0.0, 0.07 * side + 0.035 * slow, -0.035 * side];
      setHandOnHip(T, free);
      setRelaxedArm(T, weight);
      T.smile = 0.22; T.browRaise = 0.05; T.smirk = 0.28;
      break;
    }
  }

  // small shared micro-life
  T.headRot[0] += 0.012 * Math.sin(t * 1.3 + (opts.phase || 0));
  T.headRot[1] += 0.020 * Math.sin(t * 0.85 + (opts.phase || 0) * 1.7);
  T.torsoPos[1] += 0.0025 * Math.sin(t * 2.1 + (opts.phase || 0) * 2.2);
  T.eyeX = 0.25 * Math.sin(t * 0.65 + (opts.phase || 0)) + (opts.eyeX || 0);
  T.eyeY = 0.12 * Math.sin(t * 0.9 + (opts.phase || 0) * 1.3) + (opts.eyeY || 0);
  return T;
}

const _keys = ['rootRot', 'pelvisPos', 'pelvisRot', 'torsoPos', 'torsoRot', 'headRot',
  'armL.shoulder', 'armL.elbow', 'armL.hand', 'armR.shoulder', 'armR.elbow', 'armR.hand',
  'legL.hip', 'legL.knee', 'legL.foot', 'legR.hip', 'legR.knee', 'legR.foot'];

function getP(T, path) {
  const [a, b] = path.split('.');
  return b ? T[a][b] : T[a];
}
function mixArr(a, b, u) {
  return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
}
export function blendTargets(A, B, u) {
  const C = blankTarget();
  for (const k of _keys) {
    const a = getP(A, k), b = getP(B, k);
    const v = mixArr(a, b, u);
    if (k.includes('.')) {
      const [g, j] = k.split('.');
      C[g][j] = v;
    } else C[k] = v;
  }
  for (const k of ['smile', 'eyeWide', 'browRaise', 'smirk', 'eyeX', 'eyeY', 'core']) {
    C[k] = A[k] + (B[k] - A[k]) * u;
  }
  return C;
}

export function applyTarget(d, T, t, opts = {}) {
  if (d.isXray) {
    applyXrayTarget(d, T, t, opts);
    return;
  }
  d.pelvis.position.set(T.pelvisPos[0], T.pelvisPos[1], T.pelvisPos[2]);
  d.pelvis.rotation.set(T.pelvisRot[0], T.pelvisRot[1], T.pelvisRot[2]);
  d.torso.position.set(T.torsoPos[0], T.torsoPos[1], T.torsoPos[2]);
  d.torso.rotation.set(T.torsoRot[0], T.torsoRot[1], T.torsoRot[2]);
  d.head.rotation.set(T.headRot[0], T.headRot[1], T.headRot[2]);
  for (const side of ['L', 'R']) {
    const a = d.arms[side];
    const ta = T[`arm${side}`];
    a.shoulder.rotation.set(ta.shoulder[0], ta.shoulder[1], ta.shoulder[2]);
    a.elbow.rotation.set(ta.elbow[0], ta.elbow[1], ta.elbow[2]);
    a.hand.rotation.set(ta.hand[0], ta.hand[1], ta.hand[2]);
    const lg = d.legs[side];
    const tl = T[`leg${side}`];
    lg.hip.rotation.set(tl.hip[0], tl.hip[1], tl.hip[2]);
    lg.knee.rotation.set(tl.knee[0], tl.knee[1], tl.knee[2]);
    lg.foot.rotation.set(tl.foot[0], tl.foot[1], tl.foot[2]);
  }

  // expression + micro-life
  const seed = d.seed || 0;
  const blinkPeriod = 2.9 + ((seed * 7) % 11) / 10 * 1.35;
  const bp = ((t + seed * 0.37) % blinkPeriod + blinkPeriod) % blinkPeriod;
  const blink = bp < 0.14 ? Math.sin((bp / 0.14) * Math.PI) : 0;

  const smile = Math.max(0, Math.min(1, T.smile));
  const eyeWide = T.eyeWide;
  const browRaise = T.browRaise;
  const smirk = T.smirk;

  for (const side of ['L', 'R']) {
    const e = d.face.eyes[side];
    const open = Math.max(0.08, 1.0 + 0.18 * eyeWide - 0.22 * smile);
    e.scale.set(1.0 + 0.12 * eyeWide, open * (1.0 - 0.92 * blink), 1.0);
    // iris darts slightly
    const iris = e.userData.iris;
    const ib = e.userData.irisBase;
    iris.position.set(ib.x + T.eyeX * 0.0042, ib.y + T.eyeY * 0.0032, ib.z);
    e.userData.highlight.position.set(0.0035 + T.eyeX * 0.0042, 0.0020 + T.eyeY * 0.0032, 0.0144);

    const brow = d.face.brows[side];
    brow.position.y = brow.userData.baseY + 0.008 * browRaise + 0.002 * Math.sin(t * 1.1 + seed);
    brow.position.x = brow.userData.baseX - brow.userData.sx * 0.004 * browRaise;
    brow.rotation.z = brow.userData.baseRot - brow.userData.sx * 0.14 * browRaise;
  }

  const mouth = d.face.mouth;
  mouth.scale.set(1.0 + 0.13 * smile - 0.03 * smirk, 1.0 - 0.10 * smile, 1.0);
  mouth.position.y = -0.044 + 0.004 * smile;
  for (const c of d.face.corners) {
    const ud = c.userData;
    c.position.x = ud.baseX + ud.sx * (0.0032 * smile - 0.001 * (1 - smile));
    c.position.y = ud.baseY + 0.0085 * smile + 0.0035 * smirk * (ud.sx > 0 ? 1 : -0.3);
  }

  // hair / ponytail
  const pony = d.hair.ponytail;
  if (pony) {
    pony.rotation.x = 0.07 * Math.sin(t * 1.9 + seed) + 0.10 * T.headRot[0] - 0.05 * T.pelvisRot[2];
    pony.rotation.z = 0.09 * Math.sin(t * 1.45 + seed * 2.1) - 0.18 * T.headRot[2] + 0.10 * T.pelvisRot[2];
  }

  // core glow
  const core = T.core || 0;
  d.coreGlow.visible = core > 0.01;
  d.coreLight.visible = core > 0.01;
  if (core > 0.01) {
    const k = 0.92 + 0.16 * Math.sin(t * 11.0);
    d.coreGlow.scale.setScalar(k);
    d.coreSphere.material.opacity = 0.95;
    d.coreRing.scale.setScalar(0.92 + 0.22 * Math.sin(t * 11.0 + 1.2));
    d.coreLight.intensity = 1.4 * core;
  } else {
    d.coreLight.intensity = 0;
  }
}

// The X-ray dancer shares the same arm and leg channels; the whole body is the
// torso, so we rotate the body group for the sway/lean instead of a waist pivot.
export function applyXrayTarget(x, T, t, opts = {}) {
  const pel = x.body;
  pel.position.set(T.pelvisPos[0] * 0.7, T.pelvisPos[1] - DIM.pelvisY, T.pelvisPos[2] * 0.7);
  pel.rotation.set(T.torsoRot[0] * 0.5, T.pelvisRot[1] + T.torsoRot[1], T.pelvisRot[2] + T.torsoRot[2]);
  for (const side of ['L', 'R']) {
    const a = x.arms[side];
    const ta = T[`arm${side}`];
    a.shoulder.rotation.set(ta.shoulder[0], ta.shoulder[1], ta.shoulder[2]);
    a.elbow.rotation.set(ta.elbow[0], ta.elbow[1], ta.elbow[2]);
    a.hand.rotation.set(ta.hand[0], ta.hand[1], ta.hand[2]);
    const lg = x.legs[side];
    const tl = T[`leg${side}`];
    lg.hip.rotation.set(tl.hip[0], tl.hip[1], tl.hip[2]);
    lg.knee.rotation.set(tl.knee[0], tl.knee[1], tl.knee[2]);
    lg.foot.rotation.set(tl.foot[0], tl.foot[1], tl.foot[2]);
  }
  // shell pulse and joint highlight are driven by the set/engine
  x.ponyPivot.rotation.x = 0.10 * Math.sin(t * 1.8 + 0.7);
  x.ponyPivot.rotation.z = 0.14 * Math.sin(t * 1.3 + 1.1);
}

export function setCorePulse(mats, t, pulse) {
  // pulse runs 0..1 and multiplies the Fresnel shell's inner glow
  if (mats && mats.uniforms && mats.uniforms.pulse) mats.uniforms.pulse.value = pulse;
}
