"""Zack D. Films-style shot edit plan for the LorrieEX Blender v2 remake.

The shortcut grammar is copied from the reference Shorts the user supplied:
- a single object / body-detail hook,
- hard cuts every 0.5-2 s,
- an extreme-close insert or reaction shot after every wide,
- low-angle / tilted hero shots, top-down system shots, crane reveals,
- one punch-in or camera drift inside every shot,
- captions cut to the spoken three-word beat,
- dense whoosh / impact edits on the cuts.

Pure Python (no bpy) so both the Blender bake and the audio edit can use it.
"""
import math

STAGE_X = 22.0


def _norm(w):
    return "".join(ch for ch in str(w).lower() if ch.isalnum())


def _ws(line, word, frac):
    target = _norm(word)
    for w in line.get("words", []):
        if _norm(w.get("w", "")) == target:
            return float(w["s"])
    return line["start"] + (line["end"] - line["start"]) * frac


def P(x, y, z):
    return [x, y, z]


def S(loc, tgt, loc2=None, tgt2=None, lens=35.0, lens2=None, fstop=4.0,
      roll=0.0, roll2=None, shake=0.0, snap=0.0, sfx="cut", focus=None, rot=None):
    """One shot. loc -> loc2 is the in-shot camera drift / push."""
    return {
        "loc": loc, "tgt": tgt,
        "loc2": loc2 if loc2 is not None else loc,
        "tgt2": tgt2 if tgt2 is not None else tgt,
        "lens": float(lens), "lens2": float(lens2 if lens2 is not None else lens),
        "fstop": float(fstop),
        "roll": float(roll), "roll2": float(roll2 if roll2 is not None else roll),
        "shake": float(shake), "snap": float(snap),
        "sfx": sfx, "focus": focus, "rot": rot,
    }


# ---------------------------------------------------------------------------
# Studio / stage shot recipes (all positions are real metres, floor z=0)
# ---------------------------------------------------------------------------

def studio_shots():
    # Lorrie studio row position (0.30, 0.05, 0); solo position (0, -0.12, 0)
    lx, ly = 0.30, 0.05
    sx, sy = 0.0, -0.12
    return {
        # --- hook: extreme detail first, like the reference opening insert ---
        "hook_heel": S(P(lx + 0.35, ly - 0.78, 0.22), P(lx, ly, 0.12),
                       P(lx + 0.28, ly - 0.62, 0.20), P(lx, ly, 0.12),
                       lens=58, lens2=62, fstop=2.2, roll=-5, shake=0.35,
                       snap=0.30, sfx="impact"),
        "hook_sweep": S(P(1.55, -2.35, 1.32), P(-0.55, 0.12, 1.06),
                        P(-0.45, -2.55, 1.26), P(0.0, 0.12, 1.06),
                        lens=34, lens2=31, fstop=3.2, roll=3, roll2=0,
                        shake=0.38, snap=0.12, sfx="whoosh"),
        "hook_group_snap": S(P(0.0, -2.35, 1.18), P(0.0, 0.16, 1.10),
                             P(0.0, -1.98, 1.16), P(0.0, 0.16, 1.10),
                             lens=40, lens2=45, fstop=3.0, roll=1.5,
                             shake=0.35, snap=0.34, sfx="impact"),
        "wide_freeze": S(P(0.0, -2.85, 1.30), P(0.0, 0.15, 1.05),
                         P(0.0, -2.66, 1.28), P(0.0, 0.15, 1.06),
                         lens=36, fstop=3.4, roll=-1.0, shake=0.14, sfx="whoosh"),
        "insert_feet": S(P(0.75, -1.00, 0.30), P(lx, ly, 0.15),
                         P(0.62, -1.10, 0.26), P(lx, ly, 0.15),
                         lens=58, lens2=66, fstop=2.4, roll=-3, shake=0.24,
                         snap=0.22, sfx="tick"),
        "insert_torso": S(P(0.60, -1.10, 1.26), P(lx, 0.08, 1.22),
                          P(0.52, -0.98, 1.25), P(lx, 0.05, 1.22),
                          lens=58, lens2=66, fstop=2.0, roll=2, shake=0.18,
                          snap=0.18, sfx="tick"),
        "insert_arms": S(P(0.72, -1.48, 1.40), P(lx, 0.06, 1.33),
                         P(0.58, -1.30, 1.38), P(lx, 0.04, 1.33),
                         lens=62, lens2=72, fstop=2.0, roll=-2, shake=0.18,
                         snap=0.22, sfx="tick"),
        "insert_lorrie_face": S(P(lx + 0.22, ly - 0.98, 1.62), P(lx, ly + 0.02, 1.56),
                                P(lx + 0.15, ly - 0.84, 1.60), P(lx, ly + 0.02, 1.56),
                                lens=64, lens2=72, fstop=1.8, roll=2.0, shake=0.14,
                                snap=0.20, sfx="tick"),
        "insert_lorrie_cleavage": S(P(lx + 0.20, ly - 1.10, 1.36), P(lx, ly - 0.03, 1.28),
                                    P(lx + 0.13, ly - 0.96, 1.35), P(lx, ly - 0.03, 1.28),
                                    lens=56, lens2=64, fstop=1.9, roll=-1.5, shake=0.12,
                                    snap=0.18, sfx="tick"),
        "insert_lorrie_hips": S(P(lx + 0.44, ly - 0.96, 1.02), P(lx, ly, 0.96),
                                P(lx + 0.30, ly - 0.80, 1.02), P(lx, ly, 0.96),
                                lens=56, lens2=64, fstop=2.0, roll=-2, shake=0.16,
                                snap=0.18, sfx="tick"),
        "solo_intro": S(P(0.34, -2.02, 1.06), P(sx, sy, 1.04),
                        P(0.18, -1.82, 1.04), P(sx, sy, 1.04),
                        lens=40, lens2=47, fstop=2.8, roll=-4, shake=0.22,
                        snap=0.22, sfx="whoosh"),
        "solo_feet_track": S(P(0.42, -1.12, 0.30), P(sx, -0.10, 0.16),
                             P(0.10, -1.24, 0.34), P(sx, -0.10, 0.16),
                             lens=52, lens2=58, fstop=4.0, roll=4, shake=0.22,
                             sfx="cut"),
        "solo_heel_tap": S(P(0.36, -0.92, 0.22), P(sx + 0.10, sy, 0.10),
                           P(0.26, -0.80, 0.20), P(sx + 0.10, sy, 0.10),
                           lens=60, lens2=68, fstop=2.4, roll=-4, shake=0.30,
                           snap=0.24, sfx="tick"),
        "solo_face": S(P(sx + 0.22, sy - 0.96, 1.62), P(sx, sy + 0.02, 1.56),
                       P(sx + 0.15, sy - 0.84, 1.60), P(sx, sy + 0.02, 1.56),
                       lens=64, lens2=72, fstop=1.8, roll=1.5, shake=0.12,
                       snap=0.18, sfx="whoosh"),
        "solo_profile": S(P(2.70, -0.45, 1.12), P(sx, -0.05, 1.02),
                          P(2.42, -0.40, 1.10), P(sx, -0.05, 1.02),
                          lens=50, lens2=55, fstop=2.8, roll=0, shake=0.08,
                          sfx="whoosh"),
        "solo_hips": S(P(0.54, -1.10, 1.00), P(sx, sy, 0.96),
                       P(0.42, -0.96, 0.98), P(sx, sy, 0.96),
                       lens=54, lens2=62, fstop=2.0, roll=-2, shake=0.14,
                       snap=0.16, sfx="tick"),
        "iso_orbit_b": S(P(1.05, -2.02, 1.24), P(sx, -0.05, 1.22),
                         P(0.37, -2.27, 1.24), P(sx, -0.05, 1.22),
                         lens=50, lens2=54, fstop=2.6, roll=3, shake=0.18,
                         sfx="whoosh"),
        "iso_shoulders": S(P(0.92, -1.18, 1.55), P(0.0, sy + 0.02, 1.46),
                           P(0.76, -1.04, 1.54), P(0.0, sy + 0.02, 1.46),
                           lens=56, lens2=62, fstop=2.2, roll=-3, shake=0.20,
                           snap=0.22, sfx="tick"),
        "iso_chest": S(P(0.34, -1.18, 1.33), P(0.0, sy - 0.02, 1.27),
                       P(0.24, -1.04, 1.32), P(0.0, sy - 0.02, 1.27),
                       lens=54, lens2=60, fstop=2.0, roll=2, shake=0.18,
                       snap=0.22, sfx="tick"),
        "iso_arms": S(P(0.86, -1.58, 1.38), P(0.0, sy, 1.28),
                      P(0.66, -1.40, 1.36), P(0.0, sy, 1.28),
                      lens=54, lens2=60, fstop=2.2, roll=-4, shake=0.22,
                      snap=0.22, sfx="tick"),
        "iso_ensemble": S(P(0.0, -2.55, 1.18), P(0.0, 0.20, 1.10),
                          P(0.0, -2.22, 1.16), P(0.0, 0.20, 1.10),
                          lens=36, lens2=40, fstop=3.0, roll=2, shake=0.18,
                          snap=0.16, sfx="whoosh"),
        "iso_close_snap": S(P(0.72, -1.26, 1.37), P(0.0, -0.02, 1.32),
                            P(0.47, -1.08, 1.35), P(0.0, -0.02, 1.32),
                            lens=70, lens2=82, fstop=1.8, roll=2, shake=0.16,
                            snap=0.24, sfx="tick"),
        "repeat_side_wide": S(P(2.95, -0.35, 1.14), P(0.0, -0.05, 0.98),
                              P(2.75, -0.32, 1.12), P(0.0, -0.05, 0.98),
                              lens=48, lens2=52, fstop=3.2, roll=-1.5, shake=0.10,
                              sfx="whoosh"),
        "repeat_side_mid": S(P(2.05, -0.95, 1.16), P(0.0, -0.06, 1.00),
                             P(1.82, -1.05, 1.14), P(0.0, -0.06, 1.00),
                             lens=44, lens2=48, fstop=2.6, roll=1.5, shake=0.14,
                             snap=0.12, sfx="whoosh"),
        "repeat_rear_close": S(P(1.15, -1.35, 1.18), P(0.0, -0.04, 0.94),
                               P(0.96, -1.16, 1.16), P(0.0, -0.04, 0.94),
                               lens=38, lens2=44, fstop=2.0, roll=-3, shake=0.16,
                               snap=0.16, sfx="impact"),
        "overhead_formation": S(P(0.0, -1.62, 3.18), P(0.0, 0.16, 0.96),
                                P(0.0, 0.10, 2.82), P(0.0, 0.16, 0.96),
                                lens=25, lens2=28, fstop=5.2, roll=3, roll2=0,
                                shake=0.16, sfx="whoosh"),
        "overhead_crane": S(P(0.0, -0.90, 3.05), P(0.0, 0.15, 1.02),
                            P(0.0, -2.40, 1.80), P(0.0, 0.15, 1.02),
                            lens=27, lens2=31, fstop=4.2, roll=3, shake=0.28,
                            snap=0.18, sfx="whoosh"),
        "sync_low_group": S(P(0.0, -2.45, 0.72), P(0.0, 0.18, 1.16),
                            P(0.0, -2.14, 0.78), P(0.0, 0.18, 1.14),
                            lens=34, lens2=38, fstop=2.8, roll=-2.5, shake=0.24,
                            snap=0.16, sfx="whoosh"),
        "sync_medium_pair": S(P(0.45, -1.75, 1.22), P(0.0, 0.12, 1.10),
                              P(0.28, -1.58, 1.20), P(0.0, 0.12, 1.10),
                              lens=42, lens2=47, fstop=2.2, roll=1.5, shake=0.16,
                              snap=0.16, sfx="tick"),
        "sync_wide_hit": S(P(0.0, -2.78, 1.20), P(0.0, 0.15, 1.04),
                           P(0.0, -2.35, 1.18), P(0.0, 0.15, 1.04),
                           lens=34, lens2=38, fstop=3.0, roll=1, shake=0.30,
                           snap=0.20, sfx="impact"),
        "stage_reveal_low": S(P(STAGE_X + 0.0, -2.75, 0.74), P(STAGE_X, 0.30, 1.24),
                              P(STAGE_X + 0.0, -2.30, 0.88), P(STAGE_X, 0.30, 1.20),
                              lens=28, lens2=32, fstop=3.0, roll=-3, shake=0.26,
                              snap=0.18, sfx="impact"),
        "stage_face_snap": S(P(STAGE_X + 0.30, -0.60, 1.60), P(STAGE_X + 0.30, 0.26, 1.56),
                             P(STAGE_X + 0.27, -0.49, 1.59), P(STAGE_X + 0.30, 0.26, 1.56),
                             lens=64, lens2=72, fstop=1.8, roll=1.5, shake=0.14,
                             snap=0.22, sfx="tick"),
        "stage_balance_med": S(P(STAGE_X + 1.20, -1.60, 1.20), P(STAGE_X + 0.30, 0.26, 1.04),
                               P(STAGE_X + 0.92, -1.34, 1.17), P(STAGE_X + 0.30, 0.26, 1.04),
                               lens=46, lens2=52, fstop=2.2, roll=-3, shake=0.18,
                               snap=0.16, sfx="tick"),
        "stage_body_insert": S(P(STAGE_X + 0.68, -0.96, 1.33), P(STAGE_X + 0.30, 0.22, 1.25),
                               P(STAGE_X + 0.54, -0.83, 1.31), P(STAGE_X + 0.30, 0.22, 1.25),
                               lens=56, lens2=64, fstop=1.9, roll=2, shake=0.15,
                               snap=0.18, sfx="tick"),
        "stage_sync_group": S(P(STAGE_X - 1.45, -2.15, 1.45), P(STAGE_X, 0.30, 1.12),
                              P(STAGE_X - 0.95, -1.85, 1.36), P(STAGE_X, 0.30, 1.12),
                              lens=36, lens2=41, fstop=2.6, roll=1.5, shake=0.20,
                              snap=0.14, sfx="whoosh"),
        "stage_final_wide": S(P(STAGE_X, -3.05, 1.22), P(STAGE_X, 0.28, 1.14),
                              P(STAGE_X, -2.72, 1.18), P(STAGE_X, 0.28, 1.12),
                              lens=32, lens2=35, fstop=3.0, roll=1, shake=0.24,
                              snap=0.18, sfx="impact"),
        "stage_final_snap": S(P(STAGE_X + 0.76, -1.42, 1.31), P(STAGE_X + 0.30, 0.26, 1.30),
                              P(STAGE_X + 0.58, -1.20, 1.29), P(STAGE_X + 0.30, 0.26, 1.30),
                              lens=56, lens2=66, fstop=1.9, roll=1.5, shake=0.20,
                              snap=0.24, sfx="tick"),
        "stage_hero_crane": S(P(STAGE_X, -2.95, 0.74), P(STAGE_X, 0.28, 1.24),
                              P(STAGE_X, -2.58, 1.20), P(STAGE_X, 0.28, 1.14),
                              lens=28, lens2=31, fstop=3.2, roll=-2, shake=0.26,
                              snap=0.16, sfx="impact"),
    }


CAM = studio_shots()


# ---------------------------------------------------------------------------
# Per-line edit list. Boundaries are word-synced where the reference cuts on
# a spoken word, otherwise even across the line.
# ---------------------------------------------------------------------------

def line_shots(line, idx):
    s0 = float(line["start"])
    s1 = float(line["end"])
    dur = max(0.1, s1 - s0)
    if idx == 0:
        c1 = _ws(line, "cover", 0.22)
        c2 = _ws(line, "move", 0.58)
        return [(s0, c1, CAM["hook_heel"]), (c1, c2, CAM["hook_sweep"]), (c2, s1, CAM["hook_group_snap"])]
    if idx == 1:
        c1 = _ws(line, "but", 0.20)
        c2 = _ws(line, "move", 0.46)
        c3 = _ws(line, "built", 0.64)
        c4 = _ws(line, "tiny", 0.86)
        return [
            (s0, c1, CAM["wide_freeze"]),
            (c1, c2, CAM["insert_feet"]),
            (c2, c3, CAM["insert_torso"]),
            (c3, c4, CAM["insert_arms"]),
            (c4, s1, CAM["wide_freeze"]),
        ]
    if idx == 2:
        c1 = _ws(line, "shift", 0.10)
        c2 = _ws(line, "next", 0.36)
        c3 = _ws(line, "That", 0.52)
        c4 = _ws(line, "grounded", 0.74)
        c5 = _ws(line, "wobbly", 0.92)
        return [
            (s0, c1, CAM["solo_intro"]),
            (c1, c2, CAM["solo_feet_track"]),
            (c2, c3, CAM["solo_heel_tap"]),
            (c3, c4, CAM["solo_face"]),
            (c4, c5, CAM["solo_profile"]),
            (c5, s1, CAM["solo_hips"]),
        ]
    if idx == 3:
        c1 = _ws(line, "control", 0.12)
        c2 = _ws(line, "shoulders", 0.34)
        c3 = _ws(line, "chest", 0.44)
        c4 = _ws(line, "arms", 0.54)
        c5 = _ws(line, "so", 0.62)
        c6 = _ws(line, "exactly", 0.84)
        return [
            (s0, c1, CAM["solo_intro"]),
            (c1, c2, CAM["iso_orbit_b"]),
            (c2, c3, CAM["iso_shoulders"]),
            (c3, c4, CAM["iso_chest"]),
            (c4, c5, CAM["iso_arms"]),
            (c5, c6, CAM["iso_ensemble"]),
            (c6, s1, CAM["iso_close_snap"]),
        ]
    if idx == 4:
        c1 = s0 + dur * 0.34
        c2 = s0 + dur * 0.67
        return [
            (s0, c1, CAM["repeat_side_wide"]),
            (c1, c2, CAM["repeat_side_mid"]),
            (c2, s1, CAM["repeat_rear_close"]),
        ]
    if idx == 5:
        c1 = _ws(line, "spacing", 0.16)
        c2 = _ws(line, "so", 0.36)
        c3 = _ws(line, "reaches", 0.62)
        c4 = _ws(line, "picture", 0.80)
        return [
            (s0, c1, CAM["overhead_formation"]),
            (c1, c2, CAM["overhead_crane"]),
            (c2, c3, CAM["sync_low_group"]),
            (c3, c4, CAM["sync_medium_pair"]),
            (c4, s1, CAM["sync_wide_hit"]),
        ]
    if idx == 6:
        c1 = _ws(line, "magic", 0.22)
        c2 = _ws(line, "balance", 0.34)
        c3 = _ws(line, "control", 0.42)
        c4 = _ws(line, "repetition", 0.52)
        c5 = _ws(line, "same", 0.86)
        return [
            (s0, c1, CAM["stage_reveal_low"]),
            (c1, c2, CAM["stage_face_snap"]),
            (c2, c3, CAM["stage_balance_med"]),
            (c3, c4, CAM["stage_body_insert"]),
            (c4, c5, CAM["stage_sync_group"]),
            (c5, s1, CAM["stage_final_wide"]),
        ]
    if idx == 7:
        c1 = _ws(line, "turns", 0.42)
        return [
            (s0, c1, CAM["stage_final_snap"]),
            (c1, s1, CAM["stage_hero_crane"]),
        ]
    return [(s0, s1, CAM["wide_freeze"])]


# ---------------------------------------------------------------------------
# Camera sampling
# ---------------------------------------------------------------------------

def _lerp3(a, b, s):
    return [a[i] + (b[i] - a[i]) * s for i in range(3)]


def _ease(s):
    s = max(0.0, min(1.0, s))
    return s * s * (3.0 - 2.0 * s)


def cam_state(idx, t, line):
    shots = line_shots(line, idx)
    chosen = shots[-1]
    for sh in shots:
        if sh[0] - 1e-6 <= t <= sh[1] + 1e-6:
            chosen = sh
            break
    else:
        if t < shots[0][0]:
            chosen = shots[0]
    t0, t1, st = chosen
    d = max(0.08, t1 - t0)
    s = max(0.0, min(1.0, (t - t0) / d))
    e = _ease(s)
    loc = _lerp3(st["loc"], st["loc2"], e)
    tgt = _lerp3(st["tgt"], st["tgt2"], e)
    lens = st["lens"] + (st["lens2"] - st["lens"]) * e
    roll = st["roll"] + (st["roll2"] - st["roll"]) * e
    # fast snap-zoom punch-in at the head of the cut
    if st["snap"] > 0:
        snap_in = 1.0 - _ease(min(1.0, s * 3.6))
        lens *= (1.0 - 0.22 * st["snap"] * snap_in)
    # handheld / impact shake decays through the shot
    if st["shake"] > 0:
        amp = st["shake"] * (0.28 + 0.72 * math.exp(-5.5 * s))
        loc[0] += amp * 0.030 * math.sin(t * 57.0 + 0.7)
        loc[1] += amp * 0.025 * math.sin(t * 49.0 + 2.1)
        loc[2] += amp * 0.022 * math.sin(t * 63.0 + 4.2)
        tgt[0] += amp * 0.014 * math.sin(t * 43.0 + 1.4)
        tgt[1] += amp * 0.010 * math.sin(t * 51.0 + 3.3)
        tgt[2] += amp * 0.012 * math.sin(t * 47.0 + 5.0)
        roll += amp * 1.15 * math.sin(t * 61.0 + 0.7)
    cs = {
        "loc": loc, "target": tgt, "lens": lens, "fstop": st["fstop"],
        "focus": st["focus"] if st["focus"] is not None else tgt,
        "roll": roll,
    }
    if st.get("rot") is not None:
        cs["rot"] = tuple(st["rot"])
    return cs


def sfx_events(lines):
    """Cut-driven whooshes / impacts / ticks for the audio edit (t, kind, gain)."""
    out = []
    for idx, line in enumerate(lines):
        shots = line_shots(line, idx)
        for k, (t0, t1, st) in enumerate(shots):
            kind = st.get("sfx", "cut")
            if idx == 0 and k == 0:
                out.append((max(0.0, t0 + 0.04), "impact", 0.9))
                continue
            if kind == "impact":
                out.append((max(0.0, t0 - 0.015), "impact", 1.0))
                out.append((max(0.0, t0 - 0.09), "whoosh", 0.9))
            elif kind == "whoosh":
                out.append((max(0.0, t0 - 0.05), "whoosh", 0.85))
            elif kind == "tick":
                out.append((max(0.0, t0 - 0.02), "tick", 0.8))
                out.append((max(0.0, t0 - 0.07), "whoosh", 0.35))
            else:
                out.append((max(0.0, t0 - 0.04), "whoosh", 0.55))
    # final stage reveal hit
    if lines:
        out.append((max(0.0, lines[-1]["start"] - 0.04), "impact", 1.0))
    out.sort(key=lambda x: x[0])
    return out
