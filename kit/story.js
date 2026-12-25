// kit/story.js — loads story.json + output/timing.json, builds the timeline,
// word-synced caption chunks, stations and camera subjects.

import { MOVES } from './cam.js';

export const SUBJECTS = {
  heel: { c: [0.10, 0.06, 0.06], r: 0.13, front: [0, 0, 1] },
  mai_body: { c: [0.0, 1.24, 0.03], r: 0.17, front: [0, 0, 1] },
  mai_face: { c: [0.025, 1.59, 0.09], r: 0.085, front: [0, 0, 1] },
  mai_eye: { c: [0.056, 1.592, 0.100], r: 0.055, front: [0, 0, 1] },
  mai: { c: [0.0, 1.02, 0.02], r: 0.34, front: [0, 0, 1] },
  mai_core: { c: [0.0, 1.14, 0.02], r: 0.30, front: [0, 0, 1] },
  lorrie: { c: [0.80, 1.00, 0.12], r: 0.34, front: [0, 0, 1] },
  body: { c: [0.0, 1.18, 0.0], r: 0.62, front: [0, 0, 1] },
  grid: { c: [0.0, 0.40, 0.0], r: 1.12, front: [0, 0, 1] },
  studio_wide: { c: [0.20, 1.09, 0.05], r: 0.92, front: [0, 0, 1] },
  phone: { c: [0.94, 1.36, 1.20], r: 0.22, front: [0, 0, 1] },
  rep_stack: { c: [2.05, 0.95, -0.30], r: 0.44, front: [0, 0, 1] },
  cover_wall: { c: [0.0, 1.35, -1.48], r: 1.48, front: [0, 0, 1] },
  trio: { c: [0.0, 1.15, 0.06], r: 1.0, front: [0, 0, 1] },
  mai_stage: { c: [0.0, 1.00, 0.02], r: 0.36, front: [0, 0, 1] },
  stage_wide: { c: [0.0, 1.18, 0.0], r: 0.95, front: [0, 0, 1] },
};

export function resolveSubject(name, t) {
  const s = SUBJECTS[name];
  if (!s) return SUBJECTS.mai;
  return s;
}

function estimateTimeline(story) {
  let cursor = 0.12;
  const lines = story.lines.map((ln, i) => {
    const tokens = ln.text.trim().split(/\s+/);
    const gap = ln.gap == null ? 0.16 : ln.gap;
    const post = ln.post || 0;
    const audioDur = Math.max(0.55, tokens.length / 3.25 + 0.12);
    const start = cursor + (i === 0 ? Math.min(gap, 0.08) : gap);
    const speechEnd = start + audioDur;
    const end = speechEnd + post;
    const per = audioDur / tokens.length;
    const words = tokens.map((w, wi) => ({
      w,
      s: start + wi * per + per * 0.08,
      e: start + (wi + 1) * per - per * 0.06,
    }));
    cursor = end;
    return { ...ln, index: i, start, end, speechEnd, words };
  });
  return { fps: 30, lines, total: cursor + 0.6, estimated: true };
}

function normaliseTiming(story, timing) {
  if (!timing || !Array.isArray(timing.lines) || timing.lines.length !== story.lines.length) {
    return estimateTimeline(story);
  }
  const lines = story.lines.map((ln, i) => {
    const tl = timing.lines[i];
    const tokens = ln.text.trim().split(/\s+/);
    let words = Array.isArray(tl.words) ? tl.words : [];
    // If the TTS tokenizer produced a different count, distribute the display
    // words across the spoken span so captions still pop on the phrase.
    if (words.length !== tokens.length) {
      const ta = (tl.speechStart != null ? tl.speechStart : tl.start) + 0.04;
      const tb = Math.max(ta + 0.25, tl.speechEnd != null ? tl.speechEnd : tl.end - 0.04);
      const totalChars = tokens.reduce((a, w) => a + w.length + 1, 0);
      let acc = 0;
      words = tokens.map((w) => {
        const a = ta + (tb - ta) * (acc / totalChars);
        acc += w.length + 1;
        const b = ta + (tb - ta) * (acc / totalChars);
        return { w, s: a, e: Math.max(a + 0.06, b) };
      });
    } else {
      words = words.map((w, wi) => ({ ...w, w: tokens[wi] }));
    }
    return {
      ...ln,
      index: i,
      start: tl.start,
      end: Math.max(tl.end, tl.start + 0.3),
      speechEnd: tl.speechEnd != null ? tl.speechEnd : Math.max(...words.map((w) => w.e), tl.end),
      words,
    };
  });
  return { fps: timing.fps || 30, lines, total: timing.total || (lines[lines.length - 1].end + 0.6) };
}

function isSentenceEnd(word) {
  return /[.!?…]["')\]]?$/.test(word);
}

function buildCaptions(lines) {
  const all = [];
  for (const line of lines) {
    const chunks = [];
    let cur = [];
    const flush = () => {
      if (cur.length) { chunks.push(cur); cur = []; }
    };
    for (const w of line.words) {
      if (cur.length >= 3) flush();
      cur.push(w);
      if (isSentenceEnd(w.w)) flush();
    }
    flush();
    for (let i = 0; i < chunks.length; i++) {
      const words = chunks[i];
      const next = chunks[i + 1];
      const start = Math.max(line.start, words[0].s - 0.03);
      let end = next ? next[0].s - 0.02 : Math.min(line.speechEnd + 0.12, line.end);
      end = Math.max(start + 0.10, end);
      all.push({
        lineIndex: line.index,
        text: words.map((w) => w.w).join(' ').toLowerCase(),
        words,
        start,
        end,
      });
    }
  }
  // Never let a caption bleed into the next line's speech.
  for (let i = 0; i < all.length - 1; i++) {
    const next = all[i + 1];
    if (next.lineIndex !== all[i].lineIndex) {
      all[i].end = Math.min(all[i].end, Math.max(all[i].start + 0.08, next.start - 0.03));
    }
  }
  return all;
}

export function buildTimeline(story, timing) {
  const t = normaliseTiming(story, timing);
  const captions = buildCaptions(t.lines);
  return {
    ...t,
    captions,
    captionAt(time) {
      // linear scan is fine: a Short has fewer than 120 caption chunks
      for (const c of captions) {
        if (time >= c.start && time < c.end) return c;
      }
      return null;
    },
    lineAt(time) {
      let found = t.lines[0];
      for (const line of t.lines) {
        if (time >= line.start - 1e-6) found = line;
        else break;
      }
      return found;
    },
    lineIndexAt(time) {
      return this.lineAt(time).index;
    },
    activeWordIndex(line, time) {
      let idx = -1;
      for (let i = 0; i < line.words.length; i++) {
        if (time >= line.words[i].s - 1e-4) idx = i; else break;
      }
      return idx;
    },
    wordPulse(line, idx, time, decay = 4.0) {
      if (!line || idx < 0 || idx >= line.words.length) return 0;
      const dt = time - line.words[idx].s;
      if (dt < 0) return 0;
      return Math.exp(-dt * decay);
    },
    wordHeld(line, idx, time) {
      if (!line || idx < 0 || idx >= line.words.length) return 0;
      if (time < line.words[idx].s) return 0;
      return 1;
    },
  };
}

export async function loadFilmData(storyUrl = 'story.json', timingUrl = 'output/timing.json') {
  const storyRes = await fetch(storyUrl, { cache: 'no-store' });
  if (!storyRes.ok) throw new Error(`story.json failed to load (${storyRes.status})`);
  const story = await storyRes.json();
  let timing = null;
  try {
    const timingRes = await fetch(timingUrl, { cache: 'no-store' });
    if (timingRes.ok) timing = await timingRes.json();
  } catch (e) {
    timing = null;
  }
  return { story, timing, timeline: buildTimeline(story, timing) };
}

export { MOVES };
