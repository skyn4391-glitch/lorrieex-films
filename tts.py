#!/usr/bin/env python3
"""Generate narration, word timings, subtle SFX and the final mix.

Run on the cloud renderer:  python3 tts.py
Voice: edge-tts (no API key). Output: output/timing.json, output/narration.wav,
output/preview-audio.m4a and output/tts-report.txt.
"""

import asyncio
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
import edge_tts

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
STORY_PATH = ROOT / "story.json"
SR = 48000
FFMPEG = os.environ.get("FFMPEG_BIN", "ffmpeg")
VOICE = os.environ.get("TTS_VOICE", "en-US-ChristopherNeural")
RATE = os.environ.get("TTS_RATE", "+12%")
PITCH = os.environ.get("TTS_PITCH", "-2Hz")
FINAL_TAIL = float(os.environ.get("FINAL_TAIL", "0.5"))


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw)


def decode_mp3(mp3_path: Path) -> np.ndarray:
    proc = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(mp3_path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
        check=True, capture_output=True,
    )
    return np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0


async def synth_line(text: str, idx: int, tmpdir: Path):
    comm = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)

    async def collect():
        audio = bytearray()
        boundaries = []
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                audio.extend(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                boundaries.append({
                    "text": chunk.get("text", ""),
                    "offset": float(chunk.get("offset", 0)) / 1e7,
                    "duration": float(chunk.get("duration", 0)) / 1e7,
                })
        return audio, boundaries

    audio, boundaries = await asyncio.wait_for(collect(), timeout=14.0)
    if not audio:
        raise RuntimeError("edge-tts returned no audio")
    mp3 = tmpdir / f"line_{idx:02d}.mp3"
    mp3.write_bytes(bytes(audio))
    pcm = decode_mp3(mp3)
    return pcm, boundaries


def synth_fallback(text: str, idx: int, tmpdir: Path):
    """Network fallback voices so a blocked edge-tts endpoint never stops the film."""
    try:
        from gtts import gTTS
        mp3 = tmpdir / f"line_{idx:02d}_gtts.mp3"
        gTTS(text=text, lang="en", tld="com", slow=False).save(str(mp3))
        return decode_mp3(mp3), [], "gtts"
    except Exception:
        pass
    # last resort: local espeak-ng if the runner has it
    wav = tmpdir / f"line_{idx:02d}.wav"
    last = None
    for voice in ["en-us+m3", "en-us"]:
        try:
            subprocess.run(["espeak-ng", "-v", voice, "-s", "158", "-p", "38", "-w", str(wav), text],
                           check=True, capture_output=True)
            last = None
            break
        except Exception as e:
            last = e
    if last is not None:
        raise last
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


def align_words(tokens, boundaries, line_start, speech_dur):
    """Map display tokens to spoken word times.

    If the tokenizer produced the same number of words we use edge-tts's
    word boundaries directly. Otherwise (e.g. 'ILLIT' pronounced 'ill it')
    we distribute the display tokens over the spoken span by character weight.
    """
    n = len(tokens)
    if n == 0:
        return []
    if boundaries and len(boundaries) == n:
        out = []
        for tok, b in zip(tokens, boundaries):
            s = line_start + max(0.0, b["offset"])
            e = s + max(0.06, b["duration"])
            out.append({"w": tok, "s": round(s, 4), "e": round(e, 4)})
        return out

    if boundaries:
        spoken_start = line_start + max(0.0, boundaries[0]["offset"])
        last = boundaries[-1]
        spoken_end = line_start + max(last["offset"] + last["duration"], boundaries[0]["offset"] + 0.2)
    else:
        spoken_start = line_start + 0.04
        spoken_end = line_start + max(0.25, speech_dur - 0.04)
    spoken_end = max(spoken_end, spoken_start + 0.18)
    weights = [len(t) + 1 for t in tokens]
    total = sum(weights)
    acc = 0
    out = []
    span = spoken_end - spoken_start
    for tok, wgt in zip(tokens, weights):
        a = spoken_start + span * (acc / total)
        acc += wgt
        b = spoken_start + span * (acc / total)
        out.append({"w": tok, "s": round(a, 4), "e": round(max(a + 0.05, b - 0.01), 4)})
    return out


def add_whoosh(buf, t0, dur=0.30, amp=0.085, lp=0.18, pan=0.0):
    n = int(dur * SR)
    if n <= 0:
        return
    rng = np.random.default_rng(int(t0 * 1000) + 17)
    noise = rng.standard_normal(n).astype(np.float32)
    # cheap low-passed noise with a moving average
    k = max(2, int(lp * 70))
    kernel = np.ones(k, dtype=np.float32) / k
    noise = np.convolve(noise, kernel, mode="same")
    u = np.linspace(0, 1, n, dtype=np.float32)
    env = np.clip(np.sin(np.pi * u), 0.0, None) ** 1.3 * np.exp(-u * 1.4)
    # add a soft falling tone so it reads as a card / camera whip
    freq = 780.0 * (1.0 - 0.55 * u) + 180.0
    tone = np.sin(2 * np.pi * np.cumsum(freq) / SR).astype(np.float32) * 0.18
    sig = (noise * 0.9 + tone) * env * amp
    add_at(buf, t0, sig, pan)


def add_tick(buf, t0, freq=1100.0, dur=0.10, amp=0.055, pan=0.0):
    n = int(dur * SR)
    if n <= 0:
        return
    u = np.linspace(0, 1, n, dtype=np.float32)
    env = np.exp(-u * 14.0)
    sig = (np.sin(2 * np.pi * freq * u * dur) + 0.3 * np.sin(2 * np.pi * freq * 2.01 * u * dur)) * env * amp
    add_at(buf, t0, sig, pan)


def add_chime(buf, t0, freq=660.0, dur=0.55, amp=0.055, pan=0.0):
    n = int(dur * SR)
    if n <= 0:
        return
    u = np.linspace(0, 1, n, dtype=np.float32)
    env = np.exp(-u * 5.0) * (1.0 - np.exp(-u * 80.0))
    sig = (np.sin(2 * np.pi * freq * u * dur)
           + 0.34 * np.sin(2 * np.pi * freq * 2.0 * u * dur)
           + 0.16 * np.sin(2 * np.pi * freq * 3.01 * u * dur)) * env * amp
    add_at(buf, t0, sig, pan)


def add_shimmer(buf, t0, dur=1.6, amp=0.035, seed=3):
    n = int(dur * SR)
    if n <= 0:
        return
    rng = np.random.default_rng(seed)
    u = np.linspace(0, 1, n, dtype=np.float32)
    env = np.clip(np.sin(np.pi * u), 0.0, None) ** 1.4 * np.exp(-u * 1.2)
    sig = np.zeros(n, dtype=np.float32)
    for k in range(9):
        f = 1300.0 + rng.random() * 2600.0
        ph = rng.random() * 6.28
        sig += np.sin(2 * np.pi * f * u * dur + ph) * (0.08 + 0.06 * rng.random())
    sig *= env * amp
    add_at(buf, t0, sig, 0.0)


def add_at(buf, t0, sig, pan=0.0):
    """Add mono sig into stereo buf (2, N) at time t0."""
    i0 = int(round(t0 * SR))
    if i0 >= buf.shape[1]:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), buf.shape[1] - i0)
    if n <= 0:
        return
    left = math.sqrt(max(0.0, 0.5 * (1.0 - pan)))
    right = math.sqrt(max(0.0, 0.5 * (1.0 + pan)))
    buf[0, i0:i0 + n] += sig[:n] * left * 1.414
    buf[1, i0:i0 + n] += sig[:n] * right * 1.414


async def main():
    story = json.loads(STORY_PATH.read_text(encoding="utf-8"))
    lines = story["lines"]
    tmpdir = Path(tempfile.mkdtemp(prefix="lorrieex-tts-"))
    pcm_chunks = []
    tts_boundaries = []
    voice_engine = "edge-tts"
    try:
        for i, line in enumerate(lines):
            say = line.get("say") or line["text"]
            print(f"[tts] {i + 1:02d}/{len(lines)} {say[:70]}", flush=True)
            pcm = None
            bounds = []
            if voice_engine == "edge-tts":
                try:
                    pcm, bounds = await synth_line(say, i, tmpdir)
                except Exception as e:
                    # Endpoint blocked or too slow: switch the whole film to the
                    # offline voice rather than waiting on retries for every line.
                    print(f"[tts] edge-tts unavailable ({e}); switching to espeak-ng fallback", flush=True)
                    voice_engine = "espeak-ng"
            if pcm is None:
                pcm, bounds, voice_engine = synth_fallback(say, i, tmpdir)
            pcm_chunks.append(pcm)
            tts_boundaries.append(bounds)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    # layout the spoken lines on the timeline
    cursor = 0.0
    timing_lines = []
    placements = []
    for i, (line, pcm, bounds) in enumerate(zip(lines, pcm_chunks, tts_boundaries)):
        gap = float(line.get("gap", 0.16))
        post = float(line.get("post", 0.0))
        line_start = cursor + gap
        speech_start = line_start
        speech_dur = len(pcm) / SR
        speech_end = speech_start + speech_dur
        line_end = speech_end + post
        tokens = line["text"].strip().split()
        words = align_words(tokens, bounds, line_start, speech_dur)
        # keep captions honest: words never run before the line starts
        for w in words:
            w["s"] = max(line_start, w["s"])
            w["e"] = max(w["s"] + 0.05, w["e"])
        timing_lines.append({
            "index": i,
            "start": round(line_start, 4),
            "end": round(line_end, 4),
            "speechStart": round(speech_start, 4),
            "speechEnd": round(speech_end, 4),
            "text": line["text"],
            "station": line.get("station", "studio"),
            "move": line.get("move", "slowPush"),
            "on": line.get("on", "subject"),
            "words": words,
        })
        placements.append((line_start, pcm))
        cursor = line_end

    total = round(cursor + FINAL_TAIL, 4)
    timeline = {"fps": 30, "total": total, "voice": VOICE if voice_engine == "edge-tts" else voice_engine, "engine": voice_engine, "range": RATE, "pitch": PITCH, "lines": timing_lines}
    (OUT / "timing.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")

    n_total = int(math.ceil(total * SR))
    voice_buf = np.zeros(n_total, dtype=np.float32)
    for line_start, pcm in placements:
        i0 = int(round(line_start * SR))
        n = min(len(pcm), n_total - i0)
        if n > 0:
            voice_buf[i0:i0 + n] += pcm[:n]

    # ---- SFX on visible events only ----
    sfx = np.zeros((2, n_total), dtype=np.float32)
    for ln in timing_lines:
        move = ln["move"]
        idx = ln["index"]
        start = ln["start"]
        words = ln["words"]
        if move == "flip" and idx > 0:
            add_whoosh(sfx, max(0.0, start - 0.16), dur=0.38, amp=0.075, lp=0.20)
        if move == "whip":
            add_whoosh(sfx, start, dur=0.30, amp=0.075, lp=0.16, pan=0.15)

    # heel / beat ticks on the opening
    if timing_lines:
        add_tick(sfx, timing_lines[0]["start"] + 0.02, freq=1480, dur=0.08, amp=0.035, pan=0.1)

    def line_by_index(idx):
        return next((l for l in timing_lines if l["index"] == idx), None)

    # Head / Shoulders / Hips / Knees
    l4 = line_by_index(4)
    if l4:
        for i, w in enumerate(l4["words"][:4]):
            add_tick(sfx, w["s"], freq=[494, 587, 698, 831][i], dur=0.14, amp=0.050, pan=(-0.18 + i * 0.12))

    # Eight counts / half-time / double-time
    l7 = line_by_index(7)
    if l7:
        for i, w in enumerate(l7["words"][:2]):
            add_tick(sfx, w["s"], freq=880, dur=0.09, amp=0.040)
        if len(l7["words"]) > 2:
            add_tick(sfx, l7["words"][2]["s"], freq=330, dur=0.24, amp=0.055)
            add_whoosh(sfx, l7["words"][2]["s"], dur=0.26, amp=0.035, lp=0.08)
        if len(l7["words"]) > 3:
            for k in range(4):
                add_tick(sfx, l7["words"][3]["s"] + k * 0.075, freq=990 + k * 70, dur=0.07, amp=0.035)

    # ILLIT / KATSEYE / IVE / NewJeans
    l14 = line_by_index(14)
    if l14:
        notes = [523.25, 587.33, 659.25, 783.99]
        for i, w in enumerate(l14["words"][:4]):
            add_chime(sfx, w["s"], freq=notes[i], dur=0.48, amp=0.052, pan=(-0.22 + i * 0.15))

    # final shimmer into the payoff
    l18 = line_by_index(18)
    if l18:
        add_shimmer(sfx, max(0.0, l18["end"] - 3.2), dur=2.8, amp=0.040, seed=11)
        add_chime(sfx, l18["end"] - 1.9, freq=659.25, dur=0.9, amp=0.035)
        add_chime(sfx, l18["end"] - 1.7, freq=783.99, dur=0.9, amp=0.030)

    # ---- mix and loudness ----
    mix = np.zeros((2, n_total), dtype=np.float32)
    mix[0] = voice_buf + sfx[0]
    mix[1] = voice_buf + sfx[1]
    # gentle safety clip before loudnorm
    peak = float(np.max(np.abs(mix))) or 1.0
    if peak > 1.8:
        mix *= 1.8 / peak
    mix16 = (np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16)
    inter = np.empty(n_total * 2, dtype=np.int16)
    inter[0::2] = mix16[0]
    inter[1::2] = mix16[1]
    wav = OUT / "_premix.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(inter.tobytes())

    loudness = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostats", "-i", str(wav),
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.84:attack=5:release=60",
         "-ar", "48000", "-ac", "2", str(OUT / "narration.wav")],
        capture_output=True, text=True,
    )
    if loudness.returncode != 0:
        raise RuntimeError("ffmpeg loudnorm failed:\n" + loudness.stderr[-1500:])
    run([FFMPEG, "-y", "-v", "error", "-i", str(OUT / "narration.wav"),
         "-c:a", "aac", "-b:a", "96k", "-ac", "2", str(OUT / "preview-audio.m4a")])
    try:
        wav.unlink()
    except OSError:
        pass

    report = [
        "LorrieEX narration report",
        f"engine: {voice_engine}  voice: {VOICE if voice_engine == 'edge-tts' else voice_engine}  rate: {RATE}  pitch: {PITCH}",
        f"lines: {len(timing_lines)}",
        f"total duration: {total:.2f} s  ({int(round(total * 30))} frames @ 30 fps)",
        f"loudness target: -14 LUFS, true peak under -1.5 dB",
        "",
        loudness.stderr[-900:].strip(),
    ]
    (OUT / "tts-report.txt").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report[:6]))
    print("[tts] wrote output/timing.json, output/narration.wav, output/preview-audio.m4a")


if __name__ == "__main__":
    asyncio.run(main())
