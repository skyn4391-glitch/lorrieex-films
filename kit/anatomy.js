// kit/anatomy.js — tissue palette and the Fresnel X-ray dancer used by the
// isolation station, so every explainer reads as the same series.

import * as THREE from '../vendor/three/three.module.js';
import { fresnelMaterial, glow } from './props.js';

// Reuse these so every video reads the same. Millimetres are real metres.
export const TISSUE = {
  skin: '#e4b090',
  skinDeep: '#c98c70',
  dermis: '#c98770',
  fat: '#f0d48e',
  muscle: '#b64a4a',
  bone: '#efe8dc',
  cartilage: '#b8dce3',
  organ: '#9e566b',
  artery: '#d63c3c',
  vein: '#3a70b2',
  nerve: '#f1d34f',
  hair: '#1a1216',
  eye: '#111114',
  lip: '#c43b52',
};

// One skeleton, one scale for all the dancers (metres, standing on y = 0).
export const DIM = {
  heel: 0.12,
  thigh: 0.43,
  shin: 0.41,
  hipY: 0.96,
  hipX: 0.095,
  pelvisY: 1.00,
  waistY: 1.17,
  chestY: 1.34,
  shoulderY: 1.46,
  shoulderX: 0.174,
  upperArm: 0.27,
  foreArm: 0.25,
  neckY: 1.50,
  headY: 1.63,
  headR: 0.095,
};

function mesh(geo, mat) {
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = false;
  m.receiveShadow = false;
  return m;
}

function torsoGeometry() {
  const pts = [
    [0.150, 0.96], [0.195, 0.99], [0.205, 1.05], [0.175, 1.11],
    [0.125, 1.17], [0.112, 1.21], [0.135, 1.27], [0.170, 1.33],
    [0.185, 1.38], [0.176, 1.44], [0.140, 1.48], [0.060, 1.50],
  ].map(([r, y]) => new THREE.Vector2(r, y));
  const geo = new THREE.LatheGeometry(pts, 32);
  geo.scale(1.0, 1.0, 0.74);
  return geo;
}

function jointRing(radius, tube, color, opacity = 0.28) {
  const mat = glow(color, opacity);
  const m = new THREE.Mesh(new THREE.TorusGeometry(radius, tube, 8, 44), mat);
  m.userData = { baseOpacity: opacity, mat };
  return m;
}

// A simplified see-through body: Fresnel shell + glowing joint rings.
export function makeXrayDancer(opts = {}) {
  const root = new THREE.Group();
  root.name = opts.id || 'xray';
  const shellMat = fresnelMaterial('#0a4f6a', '#57d6ff', 0.05);
  const rimMat = fresnelMaterial('#0c5f7e', '#7fe6ff', 0.075);

  const body = new THREE.Group();
  root.add(body);

  // pelvis + torso (a single readable hourglass shell)
  const pelvis = new THREE.Group();
  pelvis.position.y = DIM.pelvisY;
  body.add(pelvis);

  const torsoMesh = mesh(torsoGeometry(), shellMat);
  torsoMesh.position.y = -DIM.pelvisY;
  body.add(torsoMesh);

  for (const sx of [-1, 1]) {
    const glute = mesh(new THREE.SphereGeometry(0.115, 20, 16), rimMat);
    glute.position.set(sx * 0.078, 0.99, -0.075);
    glute.scale.set(1.02, 1.1, 1.05);
    body.add(glute);
    const bust = mesh(new THREE.SphereGeometry(0.10, 20, 16), rimMat);
    bust.position.set(sx * 0.078, 1.38, 0.078);
    bust.scale.set(1.05, 1.1, 1.0);
    body.add(bust);
  }

  // neck + head + hair silhouette
  const neck = mesh(new THREE.CylinderGeometry(0.038, 0.045, 0.11, 14), shellMat);
  neck.position.y = DIM.neckY;
  body.add(neck);
  const head = mesh(new THREE.SphereGeometry(DIM.headR, 24, 18), rimMat);
  head.position.y = DIM.headY;
  head.scale.set(0.92, 1.08, 0.95);
  body.add(head);
  const hair = mesh(new THREE.SphereGeometry(0.105, 20, 16), shellMat);
  hair.position.set(0, DIM.headY + 0.012, -0.026);
  hair.scale.set(0.96, 1.04, 1.0);
  body.add(hair);

  // ponytail
  const ponyPivot = new THREE.Group();
  ponyPivot.position.set(0, DIM.headY + 0.06, -0.10);
  const curve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0, -0.18, -0.10),
    new THREE.Vector3(0, -0.42, -0.08),
    new THREE.Vector3(0, -0.56, -0.02),
  ]);
  const pony = mesh(new THREE.TubeGeometry(curve, 20, 0.036, 8, false), shellMat);
  ponyPivot.add(pony);
  body.add(ponyPivot);

  // arms
  const arms = {};
  for (const [name, sx] of [['L', -1], ['R', 1]]) {
    const shoulder = new THREE.Group();
    shoulder.position.set(sx * DIM.shoulderX, DIM.shoulderY, 0);
    const upper = mesh(new THREE.CapsuleGeometry(0.046, DIM.upperArm, 6, 12), shellMat);
    upper.position.y = -DIM.upperArm / 2;
    shoulder.add(upper);
    const elbow = new THREE.Group();
    elbow.position.y = -DIM.upperArm;
    const fore = mesh(new THREE.CapsuleGeometry(0.036, DIM.foreArm, 6, 12), shellMat);
    fore.position.y = -DIM.foreArm / 2;
    elbow.add(fore);
    const hand = mesh(new THREE.SphereGeometry(0.045, 14, 10), rimMat);
    hand.scale.set(0.82, 1.25, 0.48);
    hand.position.y = -DIM.foreArm - 0.04;
    elbow.add(hand);
    shoulder.add(elbow);
    body.add(shoulder);
    arms[name] = { shoulder, elbow, hand };
  }

  // legs
  const legs = {};
  for (const [name, sx] of [['L', -1], ['R', 1]]) {
    const hip = new THREE.Group();
    hip.position.set(sx * DIM.hipX, DIM.hipY, 0);
    const thigh = mesh(new THREE.CapsuleGeometry(0.068, DIM.thigh, 6, 14), shellMat);
    thigh.position.y = -DIM.thigh / 2;
    hip.add(thigh);
    const knee = new THREE.Group();
    knee.position.y = -DIM.thigh;
    const shin = mesh(new THREE.CapsuleGeometry(0.047, DIM.shin, 6, 12), shellMat);
    shin.position.y = -DIM.shin / 2;
    knee.add(shin);
    const foot = mesh(new THREE.BoxGeometry(0.08, 0.05, 0.20), rimMat);
    foot.position.set(0, -DIM.shin - 0.015, 0.055);
    knee.add(foot);
    hip.add(knee);
    body.add(hip);
    legs[name] = { hip, knee, foot };
  }

  // glowing target rings for "head / shoulders / hips / knees"
  const joints = { head: [], shoulders: [], hips: [], knees: [], core: [] };

  const headRing = jointRing(0.15, 0.008, '#d9fbff', 0.22);
  headRing.rotation.x = Math.PI / 2;
  headRing.position.set(0, DIM.headY + 0.02, 0);
  body.add(headRing);
  joints.head.push(headRing);

  for (const sx of [-1, 1]) {
    const sr = jointRing(0.075, 0.009, '#7fe6ff', 0.22);
    sr.position.set(sx * DIM.shoulderX, DIM.shoulderY, 0.045);
    body.add(sr);
    joints.shoulders.push(sr);

    const kr = jointRing(0.075, 0.008, '#7fe6ff', 0.2);
    kr.position.set(sx * DIM.hipX, 0.53, 0.055);
    body.add(kr);
    joints.knees.push(kr);
  }
  const hipRing = jointRing(0.245, 0.010, '#ff8bd0', 0.22);
  hipRing.rotation.x = Math.PI / 2;
  hipRing.position.set(0, 0.99, 0);
  body.add(hipRing);
  joints.hips.push(hipRing);

  // core orb in the abdomen
  const coreMat = glow('#ff6b6b', 0.98);
  const core = mesh(new THREE.SphereGeometry(0.058, 18, 14), coreMat);
  core.position.set(0, 1.18, 0.02);
  body.add(core);
  const coreRing = jointRing(0.11, 0.008, '#ff8f8f', 0.35);
  coreRing.position.set(0, 1.18, 0.04);
  body.add(coreRing);
  joints.core.push(coreRing, core);

  // spine line for a legible inside-the-body read
  const spine = mesh(new THREE.CylinderGeometry(0.011, 0.011, 0.48, 8), glow('#c8f7ff', 0.35));
  spine.position.set(0, 1.27, -0.015);
  body.add(spine);

  return {
    root, body, pelvis, torso: body, head: body,
    arms, legs, joints, shellMat, rimMat, core, coreRing, ponyPivot,
    isXray: true,
    parts: { head, hair, neck, pony },
  };
}
