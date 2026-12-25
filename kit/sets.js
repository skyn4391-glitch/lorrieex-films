// kit/sets.js — the four stations: studio, isolation lab, beat grid and stage.
// Each set is a complete physical place with lights, haze, reflections and
// its own LorrieEX watermarks, so a card flip can move the film anywhere.

import * as THREE from '../vendor/three/three.module.js';
import {
  std, wet, matte, membrane, glow, markNoEnv, makeNoiseTexture,
  makeLogoPlane, makeGlowTexture, makeMirrorWall, makeTripod, makeSpeaker,
  makeWaterBottle, makeRepStack, makeCoverWall, makeBeatGrid, makeSparkles,
  makeSkylinePlane, makeSpotBeam, makeSoftBox, makeRing,
} from './props.js';

function canvasTexture(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d');
  draw(ctx, w, h);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

function floorTexture() {
  return canvasTexture(512, 512, (ctx, w, h) => {
    const g = ctx.createRadialGradient(w * 0.5, h * 0.48, 10, w * 0.5, h * 0.5, w * 0.72);
    g.addColorStop(0.0, '#6cc1d3');
    g.addColorStop(0.35, '#4aa3ba');
    g.addColorStop(0.75, '#2f7e96');
    g.addColorStop(1.0, '#276c83');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, h);
    // faint scuffs and polish variation so the floor is not a flat colour
    let s = 90210;
    const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
    for (let i = 0; i < 900; i++) {
      const x = rnd() * w, y = rnd() * h, r = 2 + rnd() * 28;
      ctx.fillStyle = rnd() > 0.5 ? 'rgba(255,255,255,.028)' : 'rgba(10,40,55,.028)';
      ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
    }
  });
}

function floorMaterial(color = '#3b93aa', rough = 0.26) {
  const tex = floorTexture();
  const mat = new THREE.MeshPhysicalMaterial({
    map: tex,
    color: new THREE.Color(color),
    roughness: rough,
    metalness: 0.04,
    clearcoat: 0.85,
    clearcoatRoughness: 0.16,
    roughnessMap: makeNoiseTexture(256, 9),
    envMapIntensity: 0.6,
  });
  mat.roughnessMap.repeat.set(7, 7);
  return mat;
}

function halo(color, scale = [2, 1, 1], opacity = 0.35, pos = [0, 0, 0]) {
  const mat = new THREE.SpriteMaterial({
    map: makeGlowTexture(128),
    color: new THREE.Color(color),
    transparent: true,
    opacity,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    toneMapped: false,
  });
  mat.fog = false;
  markNoEnv(mat);
  const s = new THREE.Sprite(mat);
  s.scale.set(scale[0], scale[1], scale[2]);
  s.position.set(pos[0], pos[1], pos[2]);
  s.renderOrder = 4;
  return s;
}

function glassPanel(w, h, color, opacity = 0.16) {
  const g = new THREE.Group();
  const plane = new THREE.Mesh(new THREE.PlaneGeometry(w, h), membrane(color, opacity));
  g.add(plane);
  const edgeMat = glow(color, 0.75);
  const t = 0.012;
  for (const [x, y, sx, sy] of [[0, h / 2, w, t], [0, -h / 2, w, t], [-w / 2, 0, t, h], [w / 2, 0, t, h]]) {
    const e = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, 0.006), edgeMat);
    e.position.set(x, y, 0.005);
    g.add(e);
  }
  // abstract data bars — no text in the 3D scene; captions carry the words
  for (let i = 0; i < 3; i++) {
    const bar = new THREE.Mesh(new THREE.BoxGeometry(w * (0.5 - i * 0.1), 0.014, 0.006), glow(color, 0.5));
    bar.position.set(-w * 0.16 + i * 0.03, h * (0.18 - i * 0.14), 0.008);
    g.add(bar);
  }
  return g;
}

function noFog(obj) {
  if (!obj) return obj;
  obj.traverse((o) => {
    if (!o.material) return;
    const arr = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of arr) if (m && 'fog' in m) m.fog = false;
  });
  return obj;
}

// ---------------- STUDIO ----------------

export function buildStudio() {
  const group = new THREE.Group();
  group.name = 'studio';
  const floorMat = floorMaterial('#3f9bb3', 0.24);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(6.4, 96), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  group.add(floor);

  // mirror wall
  const mirror = makeMirrorWall(4.9, 3.45);
  mirror.position.set(0, 0.02, -2.28);
  noFog(mirror);
  group.add(mirror);

  // LorrieEX neon on the mirror
  const neon = makeLogoPlane('LorrieEX', 2.25, 0.70, {
    color: '#ffe5f2', glowColor: '#ff4fa3', glowBlur: 46, fontPx: 92, outline: 'rgba(255,79,163,.55)',
  });
  neon.position.set(0, 2.55, -2.16);
  group.add(neon);
  const neonHalo = halo('#ff4fa3', [3.6, 1.5, 1], 0.28, [0, 2.55, -2.20]);
  group.add(neonHalo);

  // barre
  const chrome = std('#c9dce3', 0.16, 0.95);
  chrome.fog = false;
  const barre = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 4.3, 16), chrome);
  barre.rotation.z = Math.PI / 2;
  barre.position.set(0, 0.98, -1.94);
  group.add(barre);
  for (const sx of [-1.85, 1.85]) {
    const br = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.86, 12), chrome);
    br.position.set(sx, 0.53, -1.97);
    group.add(br);
    const foot = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.035, 20), chrome);
    foot.position.set(sx, 0.02, -1.97);
    group.add(foot);
  }

  // speakers, bottle, tripod, rep stack and the cover wall (hidden until needed)
  const speakerL = makeSpeaker();
  speakerL.position.set(-2.35, 0, -0.95);
  speakerL.rotation.y = 0.42;
  noFog(speakerL);
  group.add(speakerL);
  const speakerR = makeSpeaker();
  speakerR.position.set(2.35, 0, -0.95);
  speakerR.rotation.y = -0.42;
  noFog(speakerR);
  group.add(speakerR);

  const bottle = makeWaterBottle('#7fe6ff');
  bottle.position.set(1.18, 0, 0.26);
  bottle.rotation.y = -0.3;
  noFog(bottle);
  group.add(bottle);
  const bottle2 = makeWaterBottle('#ff78b7');
  bottle2.position.set(-1.10, 0, 0.30);
  bottle2.rotation.y = 0.2;
  noFog(bottle2);
  group.add(bottle2);

  const tripod = makeTripod(1.22);
  tripod.position.set(0.94, 0, 1.20);
  tripod.rotation.y = -0.15;
  noFog(tripod);
  group.add(tripod);
  const phone = tripod.userData.phone;
  const ringLight = tripod.userData.ringLight;

  const repStack = makeRepStack(18);
  repStack.position.set(2.05, 0, -0.30);
  repStack.visible = false;
  noFog(repStack);
  group.add(repStack);

  const coverWall = makeCoverWall();
  coverWall.position.set(0, 0.14, -1.48);
  coverWall.visible = false;
  noFog(coverWall);
  group.add(coverWall);

  // softboxes and overhead ring
  const softL = makeSoftBox(1.2, 2.0, '#dff6ff', 0.34);
  softL.position.set(-2.9, 2.25, -0.35);
  softL.rotation.y = 0.88;
  group.add(softL);
  const softR = makeSoftBox(1.2, 2.0, '#dff6ff', 0.34);
  softR.position.set(2.9, 2.25, -0.35);
  softR.rotation.y = -0.88;
  group.add(softR);
  const topRing = makeRing(1.45, 0.045, '#f4fdff', { segments: 64 });
  topRing.rotation.x = Math.PI / 2;
  topRing.position.set(0, 3.55, -0.35);
  group.add(topRing);
  const topHalo = halo('#dff6ff', [4.4, 2.2, 1], 0.2, [0, 3.5, -0.6]);
  group.add(topHalo);

  // floor watermark decal
  const floorLogo = makeLogoPlane('LorrieEX', 1.4, 0.42, {
    color: '#eafcff', glowColor: '#7fe6ff', glow: false, fontPx: 110, opacity: 0.30,
  });
  floorLogo.rotation.x = -Math.PI / 2;
  floorLogo.rotation.z = 0;
  floorLogo.position.set(0, 0.008, 0.86);
  group.add(floorLogo);

  // air motes
  const motes = makeSparkles(70, '#eafcff');
  motes.material.opacity = 0.16;
  motes.material.size = 0.03;
  group.add(motes);

  const refs = {
    group, floor, mirror, neon, neonHalo, tripod, phone, ringLight,
    repStack, coverWall, speakerL, speakerR,
    bottle, bottle2, softL, softR, topRing, floorLogo, motes,
  };
  return {
    ...refs,
    update(t, info = {}) {
      // keep the mirror neon for the studio / practice shots, hide it when the
      // cover wall becomes the backdrop so the four arches stay readable
      const showNeon = !info.showCovers;
      neon.visible = showNeon;
      neonHalo.visible = showNeon;
      neon.material.opacity = 0.90 + 0.08 * Math.sin(t * 2.2);
      neonHalo.material.opacity = 0.24 + 0.08 * Math.sin(t * 2.2 + 0.8);
      topHalo.material.opacity = 0.18 + 0.04 * Math.sin(t * 1.3);
      ringLight.material.color.set('#f8fdff');

      // phone screen glows and the play icon pulses
      const phoneScreen = phone.children.find((c) => c.isMesh && c.material && c.material.isMeshBasicMaterial && c.geometry.type === 'PlaneGeometry');
      if (phoneScreen) phoneScreen.material.color.setHSL(0.52, 0.55, 0.62 + 0.08 * Math.sin(t * 4.0));
      if (phoneScreen && phoneScreen.material.color) {
        phoneScreen.material.color.set('#8fe7ff');
      }

      // rep rings rise sequentially during the "and again" line
      const ringCount = repStack.children.length - 1;
      const showRings = info.showReps;
      repStack.visible = !!showRings;
      if (showRings) {
        const prog = info.repProgress == null ? 1 : info.repProgress;
        repStack.children.slice(0, ringCount).forEach((ring, i) => {
          const u = (i + 1) / ringCount;
          const active = u <= Math.max(0.08, prog);
          ring.visible = active;
          if (active) {
            const s = 0.86 + 0.14 * Math.sin(t * 9.0 - i * 0.55);
            ring.scale.set(s, s, s);
            ring.material.opacity = 0.55 + 0.35 * Math.sin(t * 8.0 - i * 0.4);
          }
        });
      }

      // cover-wall arches light up on ILLIT / KATSEYE / IVE / NewJeans
      coverWall.visible = !!info.showCovers;
      if (info.showCovers) {
        const pulses = info.archPulse || [0, 0, 0, 0];
        coverWall.userData.arches.forEach((arch, i) => {
          const p = 0.28 + 0.72 * Math.max(0, pulses[i] || 0);
          arch.userData.rimMat.opacity = 0.40 + 0.60 * p;
          arch.userData.silMat.opacity = 0.14 + 0.42 * p;
          arch.scale.setScalar(0.985 + 0.045 * p);
          arch.position.z = 0.06 * p;
        });
      }

      // motes drift
      motes.rotation.y = t * 0.035;
      motes.material.opacity = 0.13 + 0.04 * Math.sin(t * 0.9);
    },
  };
}

// ---------------- ISOLATION LAB ----------------

export function buildIsolation() {
  const group = new THREE.Group();
  group.name = 'isolation';

  const floorMat = floorMaterial('#236b82', 0.24);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(6.4, 96), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  group.add(floor);

  // dark lab backdrop, so the translucent X-ray shell and joint rings read
  // against the same cyan world without turning into a white mannequin
  const labBackMat = new THREE.MeshBasicMaterial({
    color: new THREE.Color('#0a2e3b'), transparent: true, opacity: 0.62,
    depthWrite: false, toneMapped: false, fog: false,
  });
  markNoEnv(labBackMat);
  const labBack = new THREE.Mesh(new THREE.PlaneGeometry(16, 16), labBackMat);
  labBack.position.set(0, 2.4, -3.2);
  group.add(labBack);
  const labHalo = halo('#7fe6ff', [5.4, 4.6, 1], 0.20, [0, 1.9, -2.85]);
  group.add(labHalo);

  // pedestal
  const pedMat = wet('#0c2b37');
  const pedestal = new THREE.Mesh(new THREE.CylinderGeometry(1.18, 1.36, 0.18, 64), pedMat);
  pedestal.position.y = 0.09;
  pedestal.receiveShadow = true;
  pedestal.castShadow = true;
  noFog(pedestal);
  group.add(pedestal);
  const pedTop = new THREE.Mesh(new THREE.CircleGeometry(1.17, 64), std('#1b5b70', 0.18, 0.2));
  pedTop.rotation.x = -Math.PI / 2;
  pedTop.position.y = 0.183;
  noFog(pedTop);
  group.add(pedTop);
  const pedRing = makeRing(1.20, 0.022, '#7fe6ff', { segments: 72, opacity: 0.85 });
  pedRing.position.y = 0.19;
  group.add(pedRing);
  const pedRing2 = makeRing(1.38, 0.014, '#ff78b7', { segments: 72, opacity: 0.55 });
  pedRing2.position.y = 0.12;
  group.add(pedRing2);

  // floor scan rings
  const scanRings = [];
  for (const [r, op] of [[1.85, 0.35], [2.55, 0.24], [3.35, 0.16]]) {
    const ring = makeRing(r, 0.016, '#7fe6ff', { segments: 96, opacity: op });
    ring.position.y = 0.02;
    group.add(ring);
    scanRings.push(ring);
  }

  // overhead scan column
  const beam = makeSpotBeam('#7fe6ff', 0.085, 1.05, 4.2);
  beam.position.set(0, 4.7, 0);
  group.add(beam);

  // floating translucent HUD panels, placed at different depths
  const panels = [];
  const panelSpecs = [
    { pos: [-2.05, 1.62, -0.80], rot: [0, 0.56, 0], w: 0.95, h: 1.15, color: '#7fe6ff' },
    { pos: [2.10, 2.02, -1.02], rot: [0, -0.52, 0], w: 0.86, h: 1.42, color: '#ff78b7' },
    { pos: [0.05, 2.95, -1.78], rot: [0, 0.04, 0], w: 1.25, h: 0.62, color: '#9cecff' },
  ];
  for (const sp of panelSpecs) {
    const p = glassPanel(sp.w, sp.h, sp.color, 0.13);
    p.position.set(...sp.pos);
    p.rotation.set(...sp.rot);
    p.userData.baseY = sp.pos[1];
    noFog(p);
    group.add(p);
    panels.push(p);
  }

  // pedestal watermark
  const logo = makeLogoPlane('LorrieEX', 0.68, 0.21, {
    color: '#eafcff', glowColor: '#7fe6ff', glow: false, fontPx: 112, opacity: 0.62,
  });
  logo.position.set(0, 0.105, 1.30);
  group.add(logo);

  // side practical lights (no shadows)
  const lightL = new THREE.PointLight('#7fe6ff', 5.5, 6, 2);
  lightL.position.set(-2.2, 1.9, 1.1);
  group.add(lightL);
  const lightR = new THREE.PointLight('#ff78b7', 4.5, 6, 2);
  lightR.position.set(2.2, 1.7, 1.1);
  group.add(lightR);

  return {
    group, floor, pedestal, pedTop, pedRing, pedRing2, scanRings, beam, panels, logo, lightL, lightR,
    update(t, info = {}) {
      const pulses = info.jointPulse || [0, 0, 0, 0];
      pedRing.material.opacity = 0.65 + 0.25 * Math.sin(t * 3.1);
      pedRing.scale.setScalar(1.0 + 0.012 * Math.sin(t * 3.1));
      pedRing2.material.opacity = 0.40 + 0.18 * Math.sin(t * 2.2 + 1.0);
      // The scan column brightens after the body has been explained.
      beam.material.opacity = 0.065 + 0.025 * Math.max(...pulses, 0.2) + 0.015 * Math.sin(t * 2.0);
      scanRings.forEach((ring, i) => {
        const u = (t * 0.22 + i * 0.31) % 1;
        ring.scale.setScalar(0.94 + 0.10 * u);
        ring.material.opacity = (0.32 - i * 0.07) * (0.7 + 0.3 * Math.sin(t * 1.7 - i));
      });
      panels.forEach((p, i) => {
        p.position.y = p.userData.baseY + 0.035 * Math.sin(t * 0.7 + i * 1.9);
        p.rotation.z = 0.018 * Math.sin(t * 0.5 + i);
      });
      lightL.intensity = 4.5 + 2.0 * Math.max(pulses[0] || 0, pulses[1] || 0);
      lightR.intensity = 3.8 + 2.0 * Math.max(pulses[2] || 0, pulses[3] || 0);
      logo.material.opacity = 0.50 + 0.10 * Math.sin(t * 1.6);
    },
  };
}

// ---------------- BEAT GRID ----------------

export function buildBeatGridSet() {
  const group = new THREE.Group();
  group.name = 'grid';

  const floorMat = floorMaterial('#1e5a6d', 0.2);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(6.4, 96), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  group.add(floor);

  const grid = makeBeatGrid();
  grid.position.y = 0.012;
  // Stretch the mat along z so a circular beat map fills the tall 9:16
  // top-down frame instead of leaving a dark band at the bottom.
  grid.scale.set(1, 1, 1.45);
  noFog(grid);
  group.add(grid);

  // glowing count bars around the back semicircle
  const bars = [];
  for (let i = 0; i < 8; i++) {
    const a = -Math.PI * 0.86 + (i / 7) * Math.PI * 0.72;
    const h = 0.75 + (i % 2 ? 0.25 : 0);
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.055, h, 0.055), glow(i % 2 ? '#ff78b7' : '#7fe6ff', 0.55));
    bar.position.set(Math.cos(a) * 3.2, h / 2, Math.sin(a) * 3.2);
    bar.userData.baseH = h;
    group.add(bar);
    bars.push(bar);
  }

  const floorLogo = makeLogoPlane('LorrieEX', 1.2, 0.36, {
    color: '#eafcff', glowColor: '#7fe6ff', glow: false, fontPx: 114, opacity: 0.4,
  });
  floorLogo.rotation.x = -Math.PI / 2;
  floorLogo.position.set(0, 0.03, 2.7);
  group.add(floorLogo);

  return {
    group, floor, grid, bars, floorLogo,
    update(t, info = {}) {
      const g = grid.userData;
      const speed = info.gridSpeed || 1.0;
      const beat = (t * 120 / 60 * speed) % 1;
      const hit = Math.exp(-beat * 6.0);

      const padPulse = info.padPulse || [];
      g.pads.forEach((p, i) => {
        const seq = Math.exp(-(((t * 2.0 * speed - i / 8) % 1 + 1) % 1) * 7.0);
        const pExtra = Math.max(seq * 0.55, padPulse[i] || 0, 0);
        const s = 0.86 + 0.30 * pExtra;
        p.scale.set(s, s, s);
        p.material.opacity = 0.45 + 0.55 * pExtra;
      });

      const halfP = info.halfPulse || 0;
      const doubleP = info.doublePulse || 0;
      // half-time ring breathes once every two beats; double-time ring doubles
      const halfS = 1.0 + 0.045 * Math.sin(t * Math.PI * 2.0 * (0.5 * speed)) + 0.10 * halfP;
      const doubleS = 1.0 + 0.055 * Math.sin(t * Math.PI * 2.0 * (2.0 * speed)) + 0.14 * doubleP;
      g.halfRing.scale.set(halfS, halfS, 1);
      g.doubleRing.scale.set(doubleS, doubleS, 1);
      g.halfRing.material.opacity = 0.42 + 0.25 * Math.abs(Math.sin(t * Math.PI * speed)) + 0.30 * halfP;
      g.doubleRing.material.opacity = 0.35 + 0.25 * Math.abs(Math.sin(t * Math.PI * 4 * speed)) + 0.35 * doubleP;

      const orbS = 1.0 + 0.20 * hit + 0.08 * Math.sin(t * 3.0);
      g.orb.scale.setScalar(orbS);
      g.orbRing.scale.setScalar(1.0 + 0.10 * hit);
      g.orbRing.rotation.z = t * 0.8;
      g.orb.position.y = 0.38 + 0.025 * Math.sin(t * 2.4);
      g.orbRing.position.y = g.orb.position.y;
      g.orbRing.position.x = g.orb.position.x;
      g.orbRing.position.z = g.orb.position.z;

      bars.forEach((bar, i) => {
        const u = 0.5 + 0.5 * Math.sin(t * 2.4 + i * 0.8);
        bar.scale.y = 0.72 + 0.42 * u + 0.55 * (padPulse[i] || 0);
        bar.material.opacity = 0.35 + 0.4 * u;
      });
      floorLogo.material.opacity = 0.30 + 0.10 * Math.sin(t * 1.8);
    },
  };
}

// ---------------- STAGE / KPOP IN PUBLIC ----------------

export function buildStage() {
  const group = new THREE.Group();
  group.name = 'stage';

  const floorMat = floorMaterial('#1b4c60', 0.16);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(6.8, 96), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  group.add(floor);

  const stageRing = makeRing(2.35, 0.032, '#7fe6ff', { segments: 90, opacity: 0.55 });
  stageRing.position.y = 0.025;
  group.add(stageRing);
  const stageRing2 = makeRing(3.15, 0.025, '#ff78b7', { segments: 90, opacity: 0.45 });
  stageRing2.position.y = 0.025;
  group.add(stageRing2);
  const stageGlow = halo('#7fe6ff', [5.0, 5.0, 1], 0.10, [0, 0.02, 0]);
  group.add(stageGlow);

  // city skyline backdrop
  const skyline = makeSkylinePlane();
  skyline.position.set(0, 2.25, -4.2);
  skyline.material.opacity = 0.58;
  group.add(skyline);

  // compact neon billboard + truss directly behind the stage (keeps the
  // LorrieEX sign inside the 2.2–7.5 m fog range and inside the final frame)
  const trussMat = std('#0b171f', 0.32, 0.85);
  trussMat.fog = false;
  for (const sx of [-2.15, 2.15]) {
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.085, 3.2, 12), trussMat);
    col.position.set(sx, 1.6, -2.45);
    group.add(col);
    for (let k = 0; k < 5; k++) {
      const cross = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.03, 0.05), trussMat);
      cross.position.set(sx, 0.52 + k * 0.56, -2.42);
      cross.rotation.z = k % 2 ? 0.65 : -0.65;
      group.add(cross);
    }
  }
  const topTruss = new THREE.Mesh(new THREE.BoxGeometry(4.65, 0.09, 0.13), trussMat);
  topTruss.position.set(0, 3.22, -2.45);
  group.add(topTruss);

  const billboard = makeLogoPlane('LorrieEX', 2.9, 0.88, {
    color: '#ffe6f3', glowColor: '#ff4fa3', glowBlur: 48, fontPx: 92, outline: 'rgba(255,79,163,.55)',
  });
  billboard.position.set(0, 2.55, -2.28);
  group.add(billboard);
  const billboardHalo = halo('#ff4fa3', [5.6, 2.1, 1], 0.24, [0, 2.55, -2.34]);
  group.add(billboardHalo);

  // stage floor logo
  const floorLogo = makeLogoPlane('LorrieEX', 1.35, 0.40, {
    color: '#eafcff', glowColor: '#7fe6ff', glow: false, fontPx: 112, opacity: 0.42,
  });
  floorLogo.rotation.x = -Math.PI / 2;
  floorLogo.position.set(0, 0.012, 1.72);
  group.add(floorLogo);

  // spot beams from a lighting truss
  const beams = [];
  const beamSpecs = [
    { pos: [-1.5, 3.10, -1.55], color: '#ff78b7', aim: [-0.32, 0.0, 0.1], op: 0.058 },
    { pos: [0.0, 3.20, -1.5], color: '#eafcff', aim: [0.0, 0.0, 0.15], op: 0.048 },
    { pos: [1.5, 3.10, -1.55], color: '#7fe6ff', aim: [0.32, 0.0, 0.1], op: 0.058 },
  ];
  for (const sp of beamSpecs) {
    const beam = makeSpotBeam(sp.color, sp.op, 0.36, 3.6);
    beam.position.set(...sp.pos);
    const target = new THREE.Vector3(...sp.aim);
    const dir = target.clone().sub(new THREE.Vector3(...sp.pos)).normalize();
    beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir);
    beam.userData = { basePos: sp.pos.slice(), dir: dir.toArray(), color: sp.color, baseQuat: beam.quaternion.clone() };
    group.add(beam);
    beams.push(beam);
    // fixture housing
    const housing = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.10, 0.26, 14), trussMat);
    housing.position.set(...sp.pos);
    housing.quaternion.copy(beam.quaternion);
    group.add(housing);
  }
  const trussBar = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 4.1, 12), trussMat);
  trussBar.rotation.z = Math.PI / 2;
  trussBar.position.set(0, 3.20, -1.55);
  group.add(trussBar);

  // colored practicals near the neon
  const neonLightPink = new THREE.PointLight('#ff5aa8', 10, 7, 2);
  neonLightPink.position.set(-1.5, 3.1, -1.6);
  group.add(neonLightPink);
  const neonLightCyan = new THREE.PointLight('#7fe6ff', 9, 7, 2);
  neonLightCyan.position.set(1.5, 3.1, -1.6);
  group.add(neonLightCyan);

  // crowd silhouettes with raised phones
  const crowd = new THREE.Group();
  let s = 4421;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  for (let i = 0; i < 12; i++) {
    const x = -2.9 + (i / 11) * 5.8 + (rnd() - 0.5) * 0.22;
    const z = 2.05 + rnd() * 1.15;
    const h = 0.48 + rnd() * 0.24;
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.15, h * 0.75, 4, 10), matte('#0a2531'));
    body.position.set(x, h * 0.65, z);
    crowd.add(body);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.11, 12, 10), matte('#0c2b38'));
    head.position.set(x, h * 1.32, z);
    crowd.add(head);
    if (i % 2 === 0) {
      const phone = new THREE.Mesh(new THREE.PlaneGeometry(0.075, 0.13), glow(i % 4 === 0 ? '#bff2ff' : '#ffe6a8', 0.75));
      phone.position.set(x + 0.10, h * 1.72, z - 0.02);
      phone.rotation.y = 0.1;
      phone.userData.phase = rnd() * 6.28;
      crowd.add(phone);
    }
  }
  group.add(crowd);

  // sparkles for the final hold
  const sparkles = makeSparkles(170, '#ffe9a8');
  sparkles.material.opacity = 0;
  group.add(sparkles);

  // camera flashes (short additive pops, deterministic)
  const flashes = [];
  for (let i = 0; i < 6; i++) {
    const f = halo(i % 2 ? '#eafcff' : '#ffe6a8', [0.8, 0.8, 1], 0, [
      -2.4 + (i * 0.96) % 4.8, 1.25 + (i % 3) * 0.42, 1.7 + (i % 2) * 1.1,
    ]);
    f.userData = { phase: i * 0.73 + 0.2, rate: 0.9 + (i % 3) * 0.23 };
    group.add(f);
    flashes.push(f);
  }

  return {
    group, floor, skyline, billboard, billboardHalo, floorLogo, beams, crowd, sparkles, flashes,
    stageRing, stageRing2, stageGlow, neonLightPink, neonLightCyan,
    update(t, info = {}) {
      billboard.material.opacity = 0.90 + 0.08 * Math.sin(t * 1.7);
      billboardHalo.material.opacity = 0.22 + 0.07 * Math.sin(t * 1.7 + 0.4);
      stageRing.material.opacity = 0.42 + 0.20 * Math.sin(t * 2.6);
      stageRing.scale.setScalar(1.0 + 0.012 * Math.sin(t * 2.6));
      stageRing2.material.opacity = 0.34 + 0.16 * Math.sin(t * 2.0 + 1.0);
      stageRing2.scale.setScalar(1.0 + 0.014 * Math.sin(t * 2.0 + 1.0));
      const _sway = new THREE.Quaternion();
      const _euler = new THREE.Euler();
      beams.forEach((beam, i) => {
        _euler.set(0.025 * Math.sin(t * 1.1 + i * 1.4), 0, 0.065 * Math.sin(t * 0.75 + i * 1.8));
        _sway.setFromEuler(_euler);
        beam.quaternion.copy(beam.userData.baseQuat).multiply(_sway);
        beam.material.opacity = (i === 1 ? 0.048 : 0.058) + 0.018 * Math.sin(t * 1.5 + i);
      });
      neonLightPink.intensity = 8 + 3 * Math.sin(t * 1.6);
      neonLightCyan.intensity = 7 + 3 * Math.sin(t * 1.4 + 1.2);

      const finalK = info.finalK == null ? 0 : info.finalK;
      sparkles.material.opacity = 0.55 * finalK + 0.10 * Math.max(0, Math.sin(t * 1.2));
      sparkles.rotation.y = t * 0.08;
      sparkles.position.y = 0.08 * Math.sin(t * 0.6);

      const flashBoost = info.flashBoost == null ? 0.35 : info.flashBoost;
      flashes.forEach((f) => {
        const { phase, rate } = f.userData;
        const p = (t * rate + phase) % 3.4;
        const pop = p < 0.16 ? Math.sin((p / 0.16) * Math.PI) : 0;
        f.material.opacity = pop * flashBoost;
        const s = 0.55 + 0.85 * pop;
        f.scale.set(s, s, 1);
      });

      crowd.children.forEach((c) => {
        if (c.userData && c.userData.phase != null) {
          c.material.opacity = 0.55 + 0.3 * Math.sin(t * 2.0 + c.userData.phase);
        }
      });
      floorLogo.material.opacity = 0.34 + 0.10 * Math.sin(t * 1.5);
      floorLogo.rotation.z = 0;
    },
  };
}
