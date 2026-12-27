#!/usr/bin/env python3
"""Bible v2 audio: original voiceover, original instrumental, SFX, captions, timing."""
import asyncio
import json
import math
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import edge_tts

import editplan

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output" / "v2"
AUDIO = ROOT / "blender" / "episode" / "audio"
for d in (OUT, AUDIO):
    d.mkdir(parents=True, exist_ok=True)
SR = 48000
FFMPEG = os.environ.get("FFMPEG_BIN", "ffmpeg")
VOICE = os.environ.get("TTS_VOICE", "en-US-BrianNeural")
PITCH = os.environ.get("TTS_PITCH", "-3Hz")
BASE_RATE = 12  # percent faster, energetic Shorts delivery

LINES = [
    "How can a K-pop cover team hit a move like they share one body?",
    "It looks effortless, but every clean move is built from tiny pieces.",
    "First, they shift their weight before the next step. That keeps the movement grounded instead of wobbly.",
    "Then they control each section of the body: shoulders, chest, arms, so every shape lands exactly where it should.",
    "They repeat the same counts until the transitions become consistent, not accidental.",
    "And the group practices spacing and timing, so every dancer reaches the same picture at the same moment.",
    "So the secret isn't magic. It's balance, control, repetition, and a team moving on the same count.",
    "That's how effort turns into effortless.",
]
# Target slot lengths in eighth-note steps (108 bpm -> 0.2778 s per step).
# Tight 39-40 s Shorts pace, matching the supplied Zach D. Films references
# (30-42 s, every line cut to a fast 0.5-1.5 s shot).
TARGET_STEPS = [12, 15, 21, 20, 20, 22, 22, 8]
BPM = 108.0
BEAT = 60.0 / BPM
STEP = BEAT / 2.0


def ensure_caption_font():
    """Rename the static Poppins ExtraBold so libass/fontconfig always finds it."""
    src = ROOT / "assets" / "fonts" / "Poppins-ExtraBold.ttf"
    dst = ROOT / "assets" / "fonts" / "LorrieCaption.ttf"
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(str(src))
        for rec in f["name"].names:
            if rec.nameID in (1, 16):
                rec.string = "LorrieCaption"
            elif rec.nameID in (2, 17):
                rec.string = "Regular"
            elif rec.nameID == 4:
                rec.string = "LorrieCaption"
            elif rec.nameID == 6:
                rec.string = "LorrieCaption"
        f["OS/2"].usWeightClass = 800
        f.save(str(dst))
        print("CAPTION_FONT", dst)
    except Exception as exc:
        print("CAPTION_FONT_SKIPPED", exc)


def ensure_bold_font():
    """Instantiate a static 700-weight Fredoka so libass renders chunky captions."""
    src = ROOT / "assets" / "fonts" / "Fredoka.ttf"
    dst = ROOT / "assets" / "fonts" / "Fredoka-Bold.ttf"
    try:
        from fontTools.ttLib import TTFont
        from fontTools.varLib.instancer import instantiateVariableFont
        f = TTFont(str(src))
        inst = instantiateVariableFont(f, {"wght": 700, "wdth": 100})
        for rec in inst["name"].names:
            if rec.nameID in (2, 17):
                rec.string = "Bold"
            elif rec.nameID == 6:
                rec.string = "Fredoka-Bold"
        inst["OS/2"].usWeightClass = 700
        inst.save(str(dst))
        return True
    except Exception as exc:
        print("BOLD_FONT_SKIPPED", exc)
        return False


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True)


def decode_mp3(mp3_path: Path) -> np.ndarray:
    proc = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(mp3_path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
        check=True, capture_output=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0


async def synth_line(text: str, rate_pct: int, tmpdir: Path, idx: int):
    comm = edge_tts.Communicate(text, VOICE, rate=f"{rate_pct:+d}%", pitch=PITCH)

    async def collect():
        audio = bytearray()
        bounds = []
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                audio.extend(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                bounds.append({
                    "text": chunk.get("text", ""),
                    "offset": float(chunk.get("offset", 0)) / 1e7,
                    "duration": float(chunk.get("duration", 0)) / 1e7,
                })
        return audio, bounds

    audio, bounds = await asyncio.wait_for(collect(), timeout=18.0)
    if not audio:
        raise RuntimeError("edge-tts returned no audio")
    mp3 = tmpdir / f"line_{idx:02d}_{rate_pct}.mp3"
    mp3.write_bytes(bytes(audio))
    pcm = decode_mp3(mp3)
    return pcm, bounds


def synth_fallback(text: str, tmpdir: Path, idx: int):
    try:
        from gtts import gTTS
        mp3 = tmpdir / f"line_{idx:02d}_gtts.mp3"
        gTTS(text=text, lang="en", tld="com", slow=False).save(str(mp3))
        return decode_mp3(mp3), [], "gtts"
    except Exception:
        pass
    wav = tmpdir / f"line_{idx:02d}.wav"
    subprocess.run(["espeak-ng", "-v", "en-us+f3", "-s", "165", "-p", "45", "-w", str(wav), text],
                   check=True, capture_output=True)
    with wave.open(str(wav), "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        raw = w.readframes(w.getnframes())
        pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            pcm = pcm.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        proc = subprocess.run(
            [FFMPEG, "-v", "error", "-i", str(wav), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
            check=True, capture_output=True,
        )
        pcm = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return pcm, [], "espeak-ng"


def synth_voice():
    tmpdir = Path(tempfile.mkdtemp())
    out = []
    for idx, text in enumerate(LINES):
        slot = TARGET_STEPS[idx] * STEP
        rate = BASE_RATE
        pcm, bounds, engine = None, [], "edge-tts"
        for attempt in range(3):
            try:
                pcm, bounds = asyncio.run(synth_line(text, rate, tmpdir, idx))
                engine = "edge-tts"
            except Exception as e:
                print(f"LINE {idx} edge-tts failed: {e}; fallback")
                pcm, bounds, engine = synth_fallback(text, tmpdir, idx)
                break
            dur = len(pcm) / SR
            if dur <= slot - 0.26 or rate >= 34:
                break
            rate = min(35, rate + int(max(4, (dur / (slot - 0.26) - 1) * 100)) + 4)
        dur = len(pcm) / SR
        print(f"LINE {idx} {engine} rate={rate} dur={dur:.2f}s slot={slot:.2f}s text={text[:40]}")
        out.append({"pcm": pcm, "bounds": bounds, "speech": dur, "slot": slot, "text": text, "engine": engine})
    return out


def align_words(tokens, bounds, speech_start, speech_dur):
    n = len(tokens)
    if not n:
        return []
    if bounds and len(bounds) == n:
        out = []
        for tok, b in zip(tokens, bounds):
            s = speech_start + max(0.0, b["offset"])
            e = s + max(0.07, b["duration"])
            out.append({"w": tok, "s": round(s, 3), "e": round(e, 3)})
        return out
    if bounds:
        ss = speech_start + max(0.0, bounds[0]["offset"])
        last = bounds[-1]
        se = speech_start + max(last["offset"] + last["duration"], bounds[0]["offset"] + 0.2)
    else:
        ss = speech_start + 0.02
        se = speech_start + max(0.25, speech_dur - 0.03)
    se = max(se, ss + 0.18)
    weights = [len(t) + 1 for t in tokens]
    total = sum(weights)
    acc = 0.0
    out = []
    for tok, w in zip(tokens, weights):
        a = ss + (se - ss) * (acc / total)
        acc += w
        b = ss + (se - ss) * (acc / total)
        out.append({"w": tok, "s": round(a, 3), "e": round(max(a + 0.06, b - 0.01), 3)})
    return out


def build_timeline(vo):
    lines = []
    timeline = []
    steps_cursor = 0
    T = STEP
    lead = 0.22
    for idx, item in enumerate(vo):
        speech = item["speech"]
        slot = max(item["slot"], speech + 0.34)
        # round up to eighth-note grid
        nsteps = math.ceil(slot / T)
        if nsteps < TARGET_STEPS[idx]:
            nsteps = TARGET_STEPS[idx]
        start = steps_cursor * T
        end = (steps_cursor + nsteps) * T
        speech_start = start + lead
        speech_end = speech_start + speech
        if speech_end > end - 0.05:
            # extend grid to fit
            extra = math.ceil((speech_end + 0.10 - end) / T)
            nsteps += extra
            end = (steps_cursor + nsteps) * T
        words = align_words(item["text"].split(), item["bounds"], speech_start, speech)
        lines.append({
            "index": idx, "text": item["text"], "start": round(start, 4), "end": round(end, 4),
            "speechStart": round(speech_start, 4), "speechEnd": round(speech_end, 4),
            "words": words, "engine": item["engine"], "steps": nsteps,
        })
        timeline.append(item)
        steps_cursor += nsteps
    total = round(steps_cursor * T + 0.35, 4)
    return lines, total


def caption_cues(lines):
    cues = []
    for ln in lines:
        words = ln["words"]
        if not words:
            continue
        grp = []
        cur_len = 0
        for w in words:
            word = w["w"]
            add_len = len(word) + (1 if grp else 0)
            if grp and (len(grp) >= 4 or cur_len + add_len > 18):
                cues.append({"start": grp[0]["s"], "end": grp[-1]["e"] + 0.05,
                             "text": " ".join(x["w"] for x in grp)})
                grp = []
                cur_len = 0
                add_len = len(word)
            grp.append(w)
            cur_len += add_len
        if grp:
            cues.append({"start": grp[0]["s"], "end": grp[-1]["e"] + 0.05,
                         "text": " ".join(x["w"] for x in grp)})
    # make cues legible and non-overlapping
    cues.sort(key=lambda c: c["start"])
    out = []
    for i, c in enumerate(cues):
        s = max(0.0, c["start"] - 0.04)
        e = max(s + 0.30, min(c["end"] + 0.10, total_secs[0] - 0.05))
        if i + 1 < len(cues):
            e = min(e, max(s + 0.16, cues[i + 1]["start"] - 0.06))
        if e - s < 0.22:
            e = s + 0.22
        # keep each caption on one clean line (<=~20 chars fits at 80 px)
        text = c["text"]
        out.append({"start": s, "end": e, "text": text})
    return out


total_secs = [0.0]


def fmt_ass_time(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def fmt_srt_time(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_captions(cues):
    ass = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920",
        "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Caption,Poppins,82,&H00FFFFFF,&H00FFFFFF,&H00101014,&H99000000,0,0,0,0,100,100,0.3,0,1,9,4,2,60,60,430,1",
        "Style: Watermark,Poppins,34,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1.5,0,1,2,1,9,40,40,54,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    wm_end = total_secs[0] if total_secs[0] > 0.5 else (cues[-1]["end"] if cues else 1.0)
    ass.append(f"Dialogue: 1,{fmt_ass_time(0)},{fmt_ass_time(wm_end)},Watermark,,0,0,0,,{{\\an9\\pos(1040,58)\\alpha&H58&}}LORRIE EX")
    for c in cues:
        ass.append(f"Dialogue: 0,{fmt_ass_time(c['start'])},{fmt_ass_time(c['end'])},Caption,,0,0,0,,{{\\fad(60,80)}}{c['text']}")
    (OUT / "captions.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
    srt = []
    for i, c in enumerate(cues, 1):
        txt = c["text"].replace("\\N", "\n")
        srt.append(f"{i}\n{fmt_srt_time(c['start'])} --> {fmt_srt_time(c['end'])}\n{txt}\n")
    (OUT / "captions.srt").write_text("\n".join(srt), encoding="utf-8")


# ---------------------------------------------------------------------------
# original instrumental + SFX (numpy synthesis)
# ---------------------------------------------------------------------------

def env_ad(n, a=0.005, d=0.12, s=0.0, r=0.05):
    t = np.linspace(0, n / SR, n, endpoint=False, dtype=np.float32)
    e = np.ones(n, dtype=np.float32)
    na = max(1, int(a * SR))
    nd = max(1, int(d * SR))
    e[:min(na, n)] = np.linspace(0, 1, min(na, n), dtype=np.float32)
    if na < n:
        e[na:min(na + nd, n)] = np.linspace(1, s, min(nd, n - na), dtype=np.float32)
    if na + nd < n:
        e[na + nd:] = s
    nr = max(1, int(r * SR))
    if nr < n:
        e[-nr:] *= np.linspace(1, 0, nr, dtype=np.float32)
    return e


def lowpass(sig, alpha=0.15):
    out = np.empty_like(sig)
    acc = 0.0
    for i in range(len(sig)):
        acc += alpha * (sig[i] - acc)
        out[i] = acc
    return out


def make_music(total, lines):
    n = int(total * SR)
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    rng = np.random.default_rng(20261225)

    def add(buf, sig, t0, gain=1.0, pan=0.0):
        i0 = int(t0 * SR)
        if i0 < 0:
            sig = sig[-i0:]
            i0 = 0
        i1 = min(len(buf), i0 + len(sig))
        if i1 <= i0:
            return
        s = sig[:i1 - i0] * gain
        if pan == 0.0:
            buf[i0:i1] += s
        else:
            gl = math.sqrt((1 - pan) * 0.5) * 1.414
            gr = math.sqrt((1 + pan) * 0.5) * 1.414
            buf[i0:i1] += s * (gl if buf is L else gr)

    def add_stereo(sig_l, sig_r, t0, gain=1.0):
        i0 = int(t0 * SR)
        i1 = min(n, i0 + len(sig_l))
        if i1 <= i0 or i0 < 0:
            return
        L[i0:i1] += sig_l[:i1 - i0] * gain
        R[i0:i1] += sig_r[:i1 - i0] * gain

    def kick():
        ns = int(0.28 * SR)
        t = np.linspace(0, 0.28, ns, endpoint=False, dtype=np.float32)
        f = 95 * np.exp(-t * 18) + 42
        ph = 2 * np.pi * np.cumsum(f) / SR
        body = np.sin(ph) * np.exp(-t * 15)
        click = rng.standard_normal(ns).astype(np.float32) * np.exp(-t * 140) * 0.35
        return (body + click) * env_ad(ns, 0.002, 0.2, 0.0, 0.03)

    def snare():
        ns = int(0.19 * SR)
        t = np.linspace(0, 0.19, ns, endpoint=False, dtype=np.float32)
        noise = rng.standard_normal(ns).astype(np.float32)
        noise = lowpass(noise, 0.5) * 0.6 + noise * 0.15
        tone = np.sin(2 * np.pi * 185 * t) * 0.45
        return (noise * 0.7 + tone) * np.exp(-t * 26) * env_ad(ns, 0.002, 0.1, 0.0, 0.02)

    def hat(open_=False):
        ns = int((0.16 if open_ else 0.055) * SR)
        t = np.linspace(0, ns / SR, ns, endpoint=False, dtype=np.float32)
        noise = rng.standard_normal(ns).astype(np.float32)
        noise = noise - lowpass(noise, 0.08)
        env = np.exp(-t * (18 if open_ else 70)) if not open_ else np.exp(-t * 12)
        return (noise * env).astype(np.float32)

    def clap():
        ns = int(0.2 * SR)
        t = np.linspace(0, 0.2, ns, endpoint=False, dtype=np.float32)
        out = np.zeros(ns, dtype=np.float32)
        for dt in (0.0, 0.012, 0.026):
            k = int(dt * SR)
            n2 = ns - k
            noise = rng.standard_normal(n2).astype(np.float32)
            noise = lowpass(noise, 0.35) - lowpass(noise, 0.05)
            out[k:] += noise * np.exp(-np.linspace(0, 8, n2, dtype=np.float32)) * 0.3
        return out * env_ad(ns, 0.001, 0.08, 0.0, 0.02)

    def bass(freq, dur):
        ns = int(dur * SR)
        t = np.linspace(0, dur, ns, endpoint=False, dtype=np.float32)
        sig = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * 2 * freq * t) + 0.18 * np.sin(2 * np.pi * 3 * freq * t)
        sig = lowpass(sig.astype(np.float32), 0.12)
        return sig * env_ad(ns, 0.004, 0.16, 0.6, 0.05)

    def pad(notes, dur):
        ns = int(dur * SR)
        t = np.linspace(0, dur, ns, endpoint=False, dtype=np.float32)
        out = np.zeros(ns, dtype=np.float32)
        for f in notes:
            det = 1.0 + (rng.random() - 0.5) * 0.004
            out += np.sin(2 * np.pi * f * det * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * 0.5
            out += 0.25 * np.sin(2 * np.pi * 3 * f * t)
        out = lowpass(out.astype(np.float32) / len(notes), 0.06)
        return out * env_ad(ns, 0.35, 0.2, 0.85, 0.4)

    def pluck(freq, dur=0.3):
        ns = int(dur * SR)
        t = np.linspace(0, dur, ns, endpoint=False, dtype=np.float32)
        sig = np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(2 * np.pi * 2 * freq * t) + 0.22 * np.sin(2 * np.pi * 3 * freq * t)
        return (sig * np.exp(-t * 9) * env_ad(ns, 0.003, 0.12, 0.0, 0.03)).astype(np.float32)

    # A minor progression Am - F - C - G (freqs)
    chords = [
        (110.0, [220.0, 261.63, 329.63]),
        (87.31, [174.61, 220.0, 261.63]),
        (130.81, [261.63, 329.63, 392.0]),
        (98.0, [196.0, 246.94, 293.66]),
    ]
    melody_notes = [440.0, 392.0, 523.25, 493.88, 587.33, 523.25, 440.0, 392.0, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 587.33, 523.25]

    nbeats = int(total / BEAT) + 1
    bar_len = 4 * BEAT
    for b in range(nbeats):
        t = b * BEAT
        if t > total - 0.3:
            break
        # section energy based on narration lines
        line_idx = 0
        for i, ln in enumerate(lines):
            if t >= ln["start"] - 0.01:
                line_idx = i
        if line_idx <= 1:
            energy = 0.35
        elif line_idx == 2:
            energy = 0.55
        elif line_idx in (3, 4):
            energy = 0.68
        elif line_idx == 5:
            energy = 0.85
        else:
            energy = 1.0
        beat_in_bar = b % 4
        bar = int(t / bar_len)
        # drums
        if energy < 0.5:
            if beat_in_bar in (0, 2):
                add(L, kick(), t, 0.45 * energy, 0)
            add(L, hat(), t + BEAT * 0.5, 0.18 * energy, 0.2)
        else:
            if beat_in_bar in (0, 2):
                add(L, kick(), t, 0.75 * energy, 0)
                add(R, kick(), t, 0.75 * energy, 0)
            if beat_in_bar in (1, 3):
                sn = snare()
                add(L, sn, t, 0.32 * energy * 0.8, -0.05)
                add(R, sn, t, 0.32 * energy * 0.8, 0.05)
                add(L, clap(), t, 0.22 * energy, 0.1)
            add(L, hat(), t, 0.18 * energy, 0.3)
            add(R, hat(), t + BEAT * 0.5, 0.18 * energy, -0.3)
            if energy > 0.8:
                add(L, hat(True), t + BEAT * 0.75, 0.12 * energy, 0.2)
                add(R, hat(True), t + BEAT * 0.75, 0.12 * energy, -0.2)
        # bass on every beat / offbeat
        root, notes = chords[bar % 4]
        if b % 1 == 0 and energy > 0.4:
            add(L, bass(root, BEAT * 0.85), t, 0.35 * energy, 0)
            add(R, bass(root, BEAT * 0.85), t, 0.35 * energy, 0)
        if energy > 0.6 and b % 2 == 1:
            add(L, bass(root * 2, BEAT * 0.35), t + BEAT * 0.5, 0.20 * energy, 0)
        # pad every bar
        if b % 4 == 0:
            p = pad(notes, bar_len + 0.2)
            add(L, p, t, 0.28 * max(0.5, energy), -0.15)
            add(R, p, t, 0.28 * max(0.5, energy), 0.15)
        # pluck arpeggio from line 3 on
        if line_idx >= 2 and (b % 2 == 0):
            for k in range(4):
                nt = melody_notes[(b * 2 + k + bar * 3) % len(melody_notes)]
                pan = -0.35 + 0.23 * k
                add(L if pan < 0 else R, pluck(nt, 0.26), t + k * BEAT * 0.5, 0.18 * min(1.0, energy + 0.1), pan)
    # final impact at last line start and soft ending chord
    if lines:
        last_start = lines[-1]["start"]
        add(L, kick(), last_start, 0.9, 0)
        add(R, kick(), last_start, 0.9, 0)
        add(L, clap(), last_start, 0.3, 0.1)
        # closing pad
        p = pad([220.0, 261.63, 329.63, 440.0], min(2.2, total - last_start - 0.1))
        add(L, p, last_start, 0.35, -0.2)
        add(R, p, last_start, 0.35, 0.2)

    # gentle fade in/out
    fi = int(0.4 * SR)
    fo = int(0.6 * SR)
    for buf in (L, R):
        buf[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
        buf[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return np.stack([L, R], axis=1)


def make_sfx(total, lines):
    n = int(total * SR)
    sfx = np.zeros((n, 2), dtype=np.float32)
    rng = np.random.default_rng(77)

    def put(sig_l, sig_r, t, gain=1.0):
        i0 = int(max(0.0, t) * SR)
        i1 = min(n, i0 + len(sig_l))
        if i1 <= i0:
            return
        sfx[i0:i1, 0] += sig_l[:i1 - i0] * gain
        sfx[i0:i1, 1] += sig_r[:i1 - i0] * gain

    def whoosh(gain=1.0, dur=0.26):
        ns = int(dur * SR)
        tt = np.linspace(0, 1, ns, endpoint=False, dtype=np.float32)
        nz = rng.standard_normal(ns).astype(np.float32)
        hi = nz - lowpass(nz, 0.12)
        lo = lowpass(nz, 0.05)
        env = np.sin(tt * np.pi) ** 1.6
        # sweep from dark to bright
        sig = (lo * (1 - tt) + hi * tt) * env * 0.5
        return sig * gain

    def impact(gain=1.0):
        ns = int(0.34 * SR)
        tt = np.linspace(0, 0.34, ns, endpoint=False, dtype=np.float32)
        f = 82.0 * np.exp(-tt * 14.0) + 38.0
        ph = 2 * np.pi * np.cumsum(f) / SR
        sub = np.sin(ph) * np.exp(-tt * 11.0)
        snap = rng.standard_normal(ns).astype(np.float32) * np.exp(-tt * 90.0) * 0.35
        return (sub * 0.95 + snap) * gain

    def tick(gain=1.0):
        ns = int(0.075 * SR)
        tt = np.linspace(0, 0.075, ns, endpoint=False, dtype=np.float32)
        nz = rng.standard_normal(ns).astype(np.float32)
        nz = lowpass(nz, 0.45) - lowpass(nz, 0.08)
        snap = np.exp(-tt * 85.0)
        return (nz * 0.35 + np.sin(2 * np.pi * 140 * tt) * 0.25) * snap * gain

    # sound-edited cut punctuation on every shot boundary from editplan
    for t, kind, gain in editplan.sfx_events(lines):
        if t > total - 0.12:
            continue
        if kind == "whoosh":
            w = whoosh(gain)
            put(w * 0.95, w * 0.82, t, 0.14)
        elif kind == "impact":
            b = impact(gain)
            put(b, b, t, 0.30)
        else:
            k = tick(gain)
            put(k, k * 0.9, t, 0.16)

    # sneaker contact / count ticks at line starts and key beat marks
    for ln in lines:
        for off, amp in ((0.0, 0.08), (0.5 * BEAT, 0.05), (1.0 * BEAT, 0.06)):
            t = ln["start"] + 0.05 + off
            if t > total - 0.3:
                continue
            ns = int(0.09 * SR)
            tt = np.linspace(0, 0.09, ns, endpoint=False, dtype=np.float32)
            nz = rng.standard_normal(ns).astype(np.float32)
            nz = lowpass(nz, 0.25)
            thud = np.sin(2 * np.pi * 85 * tt) * np.exp(-tt * 45)
            sig = (nz * 0.55 + thud * 0.8) * env_ad(ns, 0.002, 0.05, 0.0, 0.01) * amp
            i0 = int(t * SR)
            sfx[i0:i0 + ns, 0] += sig
            sfx[i0:i0 + ns, 1] += sig * 0.94
    return sfx


def write_wav(path, stereo):
    stereo = np.clip(stereo, -1.0, 1.0)
    data = (stereo * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def main():
    ensure_caption_font()
    vo = synth_voice()
    lines, total = build_timeline(vo)
    total_secs[0] = total
    cues = caption_cues(lines)
    write_captions(cues)

    # assemble narration mono
    n_total = int(total * SR)
    voice = np.zeros(n_total, dtype=np.float32)
    for idx, item in enumerate(vo):
        ln = lines[idx]
        start = int(ln["speechStart"] * SR)
        pcm = item["pcm"]
        end = min(n_total, start + len(pcm))
        voice[start:end] += pcm[:end - start]

    music = make_music(total, lines)
    sfx = make_sfx(total, lines)
    music *= 0.30
    sfx *= 0.52
    # voice centered, slight stereo width
    mix = music + sfx
    mix[:, 0] += voice * 0.95
    mix[:, 1] += voice * 0.95
    # soft limiter
    peak = np.max(np.abs(mix)) + 1e-6
    if peak > 0.95:
        mix *= 0.95 / peak
    stereo_wav = OUT / "premix.wav"
    write_wav(stereo_wav, mix)

    # loudness to -14 LUFS, true peak -1.5 dB, stereo 48k
    narration_wav = OUT / "narration.wav"
    proc = subprocess.run([
        FFMPEG, "-y", "-v", "error", "-i", str(stereo_wav),
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-ar", str(SR), "-ac", "2", str(narration_wav)
    ], capture_output=True, text=True)
    if proc.returncode != 0:
        print("loudnorm failed, using premix:", proc.stderr[-500:])
        narration_wav.write_bytes(stereo_wav.read_bytes())
    # preview m4a
    subprocess.run([
        FFMPEG, "-y", "-v", "error", "-i", str(narration_wav),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(OUT / "preview-audio.m4a")
    ], check=True)

    timing = {
        "fps": 30, "bpm": BPM, "beat": BEAT, "step": STEP, "total": total,
        "voice": VOICE, "lines": lines, "captions": cues,
    }
    for path in (ROOT / "output" / "v2" / "timing.json", AUDIO / "timing.json"):
        path.write_text(json.dumps(timing, indent=2), encoding="utf-8")
    # report
    rep = [f"LorrieEX v2 audio report", f"voice: {VOICE}", f"bpm: {BPM}", f"total: {total:.2f}s"]
    for i, ln in enumerate(lines):
        rep.append(f"line {i}: {ln['start']:.2f}-{ln['end']:.2f}s speech {ln['speechStart']:.2f}-{ln['speechEnd']:.2f}s words={len(ln['words'])} engine={ln['engine']}")
    rep.append(f"captions: {len(cues)}")
    (OUT / "audio-report.txt").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep))


if __name__ == "__main__":
    main()
