// kit/cam.js — the locked camera language for LorrieEX Films.
// 42° vertical lens, subject at 44% of frame height, monotone cubic paths
// through key framings, card flips between stations, whip with 1.5x blur.

import * as THREE from '../vendor/three/three.module.js';

export const FRAME = { w: 1080, h: 1920, fps: 30, aspect: 9 / 16 };
export const LENS = { fovY: 42, subjectY: 0.44 };

// Every move is from -> (mid) -> to in (az, el, fill). az is degrees round
// the subject (+ = camera to our right), el is degrees above level and
// fill is subject width / frame width. Numbers come straight from the look bible.
export const MOVES = {
  macroPush: { from: [-10, 6, 1.5], to: [-4, 9, 1.8] },
  pullBack: { from: [-4, 8, 1.5], to: [10, 13, 0.55] },
  pushIn: { from: [-8, 11, 0.5], to: [0, 8, 0.85] },
  slowPush: { from: [4, 9, 0.62], to: [0, 8, 0.74] },
  orbit: { from: [-32, 12, 0.66], to: [32, 12, 0.7], orbit: true },
  whip: { from: [14, 10, 0.7], to: [6, 9, 0.8], whip: true },
  flip: { from: [-6, 6, 0.7], to: [0, 7, 0.82] },
  reveal: { from: [0, 3, 0.78], mid: [-10, 14, 0.9], to: [-18, 24, 0.98] },
  follow: { from: [20, 10, 0.6], to: [8, 10, 0.66], follow: true },
  topDown: { from: [0, 66, 0.75], to: [6, 74, 0.9] },
  lowAngle: { from: [-14, -8, 0.6], to: [-6, -4, 0.7] },
};

const DEG = Math.PI / 180;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };

export function mergeMove(moveName, overrides = {}) {
  const base = MOVES[moveName] || MOVES.slowPush;
  const out = {
    name: moveName,
    from: [...base.from],
    to: [...base.to],
    mid: base.mid ? [...base.mid] : null,
    orbit: !!base.orbit,
    whip: !!base.whip,
    follow: !!base.follow,
  };
  const apply = (target, src) => {
    if (!src) return;
    if (Array.isArray(src)) {
      // [az, el, fill] or partial object
      for (let i = 0; i < Math.min(3, src.length); i++) if (src[i] != null) target[i] = src[i];
    } else if (typeof src === 'object') {
      const keys = ['az', 'el', 'fill'];
      // allow { from: { fill: 0.9 } } style too
      for (let i = 0; i < 3; i++) if (src[keys[i]] != null) target[i] = src[keys[i]];
      if (src[0] != null) target[0] = src[0];
      if (src[1] != null) target[1] = src[1];
      if (src[2] != null) target[2] = src[2];
    }
  };
  apply(out.from, overrides.from);
  apply(out.to, overrides.to);
  if (overrides.mid) {
    if (!out.mid) out.mid = [...out.from];
    apply(out.mid, overrides.mid);
  }
  if (overrides.travel != null) out.travel = overrides.travel;
  return out;
}

// Distance so that the half-width r fills the requested fraction of frame width.
export function distanceFor(r, fill) {
  const halfW = Math.tan((LENS.fovY * DEG) / 2) * FRAME.aspect;
  return (r / Math.max(fill, 0.05)) / halfW;
}

// Aperture locked to the look: macro 0.0042 falling to 0.0005 on wide shots.
export function apertureFor(fill) {
  const t = clamp((fill - 0.55) / (1.5 - 0.55), 0, 1);
  return lerp(0.0005, 0.0042, Math.pow(t, 1.6));
}

function frontBasis(front) {
  const f = new THREE.Vector3(...(front || [0, 0, 1]));
  if (f.lengthSq() < 1e-6) f.set(0, 0, 1);
  f.normalize();
  const up = new THREE.Vector3(0, 1, 0);
  let right = new THREE.Vector3().crossVectors(up, f);
  if (right.lengthSq() < 1e-6) right.set(1, 0, 0);
  right.normalize();
  const trueUp = new THREE.Vector3().crossVectors(f, right).normalize();
  return { front: f, right, up: trueUp };
}

// Turn one (subject, az, el, fill) framing into a world camera position and
// look-at point. The subject is deliberately placed at 44% of frame height.
export function frameCamera(subject, azDeg, elDeg, fill) {
  const base = subject.c || [0, 0, 0];
  const c = new THREE.Vector3(base[0], base[1], base[2]);
  const r = Math.max(subject.r || 0.5, 0.02);
  const d = distanceFor(r, fill);
  const az = azDeg * DEG;
  const el = elDeg * DEG;
  const basis = frontBasis(subject.front);
  const dir = new THREE.Vector3()
    .addScaledVector(basis.front, Math.cos(el) * Math.cos(az))
    .addScaledVector(basis.right, Math.cos(el) * Math.sin(az))
    .addScaledVector(basis.up, Math.sin(el));
  const pos = c.clone().addScaledVector(dir, d);

  // Find the camera's screen-up vector from an initial centre look, then
  // lower the aim point so the subject sits 6% above the middle of frame.
  const cam = new THREE.PerspectiveCamera(LENS.fovY, FRAME.aspect, 0.02, 100);
  cam.position.copy(pos);
  cam.up.set(0, 1, 0);
  cam.lookAt(c);
  cam.updateMatrixWorld(true);
  const camUp = new THREE.Vector3(0, 1, 0).applyQuaternion(cam.quaternion);
  const offset = 0.12 * d * Math.tan((LENS.fovY * DEG) / 2);
  const target = c.clone().addScaledVector(camUp, -offset);
  return {
    pos: [pos.x, pos.y, pos.z],
    target: [target.x, target.y, target.z],
    focus: d,
    fill,
    aperture: apertureFor(fill),
  };
}

// ---------- monotone cubic (Fritsch-Carlson), no overshoot ----------

function monotoneSlopes(xs, ys) {
  const n = xs.length;
  if (n === 1) return [0];
  const dx = [], dy = [], delta = [];
  for (let i = 0; i < n - 1; i++) {
    dx[i] = xs[i + 1] - xs[i];
    dy[i] = ys[i + 1] - ys[i];
    delta[i] = dx[i] === 0 ? 0 : dy[i] / dx[i];
  }
  const m = new Array(n).fill(0);
  m[0] = delta[0];
  m[n - 1] = delta[n - 2];
  for (let i = 1; i < n - 1; i++) {
    if (delta[i - 1] * delta[i] <= 0) {
      m[i] = 0;
    } else {
      const h0 = dx[i - 1], h1 = dx[i];
      const w1 = 2 * h1 + h0;
      const w2 = h1 + 2 * h0;
      m[i] = (w1 + w2) / (w1 / delta[i - 1] + w2 / delta[i]);
    }
  }
  // clamp end slopes so the first/last segment cannot overshoot
  if (delta.length) {
    const lim0 = 3 * Math.abs(delta[0]);
    m[0] = Math.sign(m[0]) * Math.min(Math.abs(m[0]), lim0);
    const limN = 3 * Math.abs(delta[delta.length - 1]);
    m[n - 1] = Math.sign(m[n - 1]) * Math.min(Math.abs(m[n - 1]), limN);
  }
  return m;
}

export function evalMonotone(xs, ys, slopes, x) {
  const n = xs.length;
  if (n === 0) return 0;
  if (n === 1 || x <= xs[0]) return ys[0];
  if (x >= xs[n - 1]) return ys[n - 1];
  let lo = 0, hi = n - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (xs[mid] <= x) lo = mid; else hi = mid;
  }
  const h = xs[hi] - xs[lo];
  if (h <= 1e-9) return ys[hi];
  const t = (x - xs[lo]) / h;
  const t2 = t * t, t3 = t2 * t;
  const h00 = 2 * t3 - 3 * t2 + 1;
  const h10 = t3 - 2 * t2 + t;
  const h01 = -2 * t3 + 3 * t2;
  const h11 = t3 - t2;
  return h00 * ys[lo] + h10 * h * slopes[lo] + h01 * ys[hi] + h11 * h * slopes[hi];
}

function makePath(start, end) {
  return {
    start, end,
    keys: [],
    _xs: null, _channels: null,
    follow: [],
  };
}

function addKey(path, key) {
  const last = path.keys[path.keys.length - 1];
  if (last && Math.abs(last.t - key.t) < 1e-4) {
    // Same instant: keep the later intent so shots do not get stuck.
    Object.assign(last, key);
  } else if (!last || key.t > last.t) {
    path.keys.push(key);
  }
}

function finalisePath(path) {
  path.keys.sort((a, b) => a.t - b.t);
  path._xs = path.keys.map((k) => k.t);
  const ch = (get) => {
    const ys = path.keys.map(get);
    return { ys, ms: monotoneSlopes(path._xs, ys) };
  };
  path._channels = {
    px: ch((k) => k.pos[0]),
    py: ch((k) => k.pos[1]),
    pz: ch((k) => k.pos[2]),
    tx: ch((k) => k.target[0]),
    ty: ch((k) => k.target[1]),
    tz: ch((k) => k.target[2]),
    focus: ch((k) => k.focus),
    aperture: ch((k) => k.aperture),
    fill: ch((k) => k.fill),
  };
}

// Build all continuous paths from the timed story. Each line is one shot.
// A flip starts a new path; the join is hidden by the engine's card flip.
export function buildCameraPaths(timeline, subjectResolver) {
  const paths = [];
  let path = null;
  let prevSubject = null;
  let prevStation = null;

  for (const line of timeline.lines) {
    const D = Math.max(0.2, line.end - line.start);
    const station = line.station || 'studio';
    const shots = Array.isArray(line.shots) && line.shots.length
      ? line.shots
      : [{ move: line.move || 'slowPush', on: line.on || 'subject', span: [0, 1], cam: line.cam }];

    const firstMove = shots[0].move || 'slowPush';
    const isFlip = firstMove === 'flip' || station !== prevStation;

    if (!path || isFlip) {
      path = makePath(line.start, line.end);
      paths.push(path);
      prevSubject = null;
    }
    path.end = line.end;

    for (let si = 0; si < shots.length; si++) {
      const shot = shots[si];
      const span = shot.span || [0, 1];
      const t0 = line.start + span[0] * D;
      const t1 = line.start + span[1] * D;
      const dur = Math.max(0.16, t1 - t0);
      const moveName = shot.move || 'slowPush';
      const on = shot.on || line.on || 'subject';
      const overrides = { ...(line.cam || {}), ...(shot.cam || {}) };
      const move = mergeMove(moveName, overrides);

      const sameSubject = prevSubject === on && path.keys.length > 0;
      let travel = move.travel != null ? move.travel
        : (move.whip ? 0.28 : (sameSubject ? 0.45 : 0.6));
      if (path.keys.length === 0) travel = 0;
      travel = clamp(travel, 0, 0.45 * dur);
      const moveStart = t0 + travel;
      const moveDur = Math.max(0.08, t1 - moveStart);

      const stationHere = station;
      const mkKey = (t, sph, extra = {}) => {
        const subj = subjectResolver(on, t);
        const fc = frameCamera(subj, sph[0], sph[1], sph[2]);
        return {
          t,
          pos: fc.pos,
          target: fc.target,
          focus: fc.focus,
          aperture: fc.aperture,
          fill: fc.fill,
          station: stationHere,
          subject: on,
          move: moveName,
          lineIndex: line.index,
          ...extra,
        };
      };

      if (moveName === 'orbit') {
        const n = 5;
        for (let k = 0; k < n; k++) {
          const u = k / (n - 1);
          const tt = moveStart + u * moveDur;
          const sph = [
            lerp(move.from[0], move.to[0], u),
            lerp(move.from[1], move.to[1], u),
            lerp(move.from[2], move.to[2], u),
          ];
          addKey(path, mkKey(tt, sph));
        }
      } else if (move.follow) {
        // Re-aim every 0.3 s at the moving subject; also seed the path ends.
        const n = Math.max(2, Math.ceil(moveDur / 0.3) + 1);
        for (let k = 0; k < n; k++) {
          const u = k / (n - 1);
          const tt = moveStart + u * moveDur;
          const sph = [
            lerp(move.from[0], move.to[0], smooth(u)),
            lerp(move.from[1], move.to[1], smooth(u)),
            lerp(move.from[2], move.to[2], smooth(u)),
          ];
          addKey(path, mkKey(tt, sph, { follow: true, moveStart, moveEnd: t1, from: move.from, to: move.to }));
        }
      } else {
        addKey(path, mkKey(moveStart, move.from));
        if (move.mid) {
          const tt = moveStart + 0.5 * moveDur;
          addKey(path, mkKey(tt, move.mid));
        }
        addKey(path, mkKey(t1, move.to));
      }

      prevSubject = on;
      prevStation = station;
    }
  }

  for (const p of paths) finalisePath(p);
  return paths;
}

// Evaluate the continuous camera at time t. Returns null if t is before the
// first path or after the last one. Follow segments re-aim on the fly.
export function evalCamera(paths, t, subjectResolver) {
  if (!paths.length) return null;
  let path = paths[0];
  for (const p of paths) {
    if (t >= p.start - 1e-6) path = p;
  }
  if (t < path.start - 0.5) path = paths[0];
  if (!path.keys.length) return null;
  const keys = path.keys;
  if (t <= keys[0].t) return { ...keys[0], blur: 1 };
  if (t >= keys[keys.length - 1].t) return { ...keys[keys.length - 1], blur: 1 };

  // Follow override: if bracketed keys form a follow segment, compute directly.
  let lo = 0, hi = keys.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (keys[mid].t <= t) lo = mid; else hi = mid;
  }
  const kLo = keys[lo], kHi = keys[hi];
  if (kLo.follow && kHi.follow && kLo.moveEnd != null) {
    const subj = subjectResolver(kLo.subject, t);
    const u = clamp((t - kLo.moveStart) / Math.max(1e-4, kLo.moveEnd - kLo.moveStart), 0, 1);
    const su = smooth(u);
    const sph = [
      lerp(kLo.from[0], kLo.to[0], su),
      lerp(kLo.from[1], kLo.to[1], su),
      lerp(kLo.from[2], kLo.to[2], su),
    ];
    const fc = frameCamera(subj, sph[0], sph[1], sph[2]);
    return {
      t, pos: fc.pos, target: fc.target, focus: fc.focus, aperture: fc.aperture,
      fill: fc.fill, station: kLo.station, subject: kLo.subject, move: kLo.move,
      lineIndex: kLo.lineIndex, blur: kLo.move === 'whip' ? 1.5 : 1,
    };
  }

  const ch = path._channels;
  const xs = path._xs;
  const pos = [
    evalMonotone(xs, ch.px.ys, ch.px.ms, t),
    evalMonotone(xs, ch.py.ys, ch.py.ms, t),
    evalMonotone(xs, ch.pz.ys, ch.pz.ms, t),
  ];
  const target = [
    evalMonotone(xs, ch.tx.ys, ch.tx.ms, t),
    evalMonotone(xs, ch.ty.ys, ch.ty.ms, t),
    evalMonotone(xs, ch.tz.ys, ch.tz.ms, t),
  ];
  const focus = evalMonotone(xs, ch.focus.ys, ch.focus.ms, t);
  const aperture = evalMonotone(xs, ch.aperture.ys, ch.aperture.ms, t);
  const fill = evalMonotone(xs, ch.fill.ys, ch.fill.ms, t);
  const active = t >= kLo.t ? kLo : kLo;
  let blur = active.move === 'whip' ? 1.5 : 1;
  return {
    t, pos, target, focus, aperture, fill,
    station: active.station, subject: active.subject, move: active.move,
    lineIndex: active.lineIndex, blur,
  };
}

// Card flip timing around a line boundary (0.16 s out, 0.25 s in).
export function flipTransitions(timeline) {
  const out = [];
  for (let i = 0; i < timeline.lines.length; i++) {
    const line = timeline.lines[i];
    const move = (line.shots && line.shots[0] && line.shots[0].move) || line.move;
    if (i > 0 && move === 'flip') {
      out.push({
        lineIndex: i,
        cut: line.start,
        outStart: line.start - 0.16,
        inEnd: line.start + 0.25,
        station: line.station || 'studio',
      });
    }
  }
  return out;
}
