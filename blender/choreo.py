"""Original choreography, camera plan and baking for the bible v2 remake."""
import bpy
import math
import copy
from mathutils import Vector, Matrix

from common import apply_pose

STAGE_X = 22.0
FPS = 30

BASE_POSE = {
    "hips_off": [0.0, 0.0, -0.02],
    "hips": [0.0, 0.0, 0.0],
    "spine": [0.0, 0.0, 0.0],
    "chest": [0.0, 0.0, 0.0],
    "neck": [0.0, 0.0, 0.0],
    "head": [0.0, 0.0, 0.0],
    "shoulder_L": [0.0, 0.0, 0.0],
    "shoulder_R": [0.0, 0.0, 0.0],
    "upperarm_L": [0.0, -8.0, 0.0],
    "upperarm_R": [0.0, 8.0, 0.0],
    "forearm_L": [-12.0, 0.0, 0.0],
    "forearm_R": [-12.0, 0.0, 0.0],
    "hand_L": [0.0, 0.0, 0.0],
    "hand_R": [0.0, 0.0, 0.0],
    "feet": {"L": [0.0, 0.0, 0.0, 0.0], "R": [0.0, 0.0, 0.0, 0.0]},
}


def pose_with(base=None, **kw):
    p = copy.deepcopy(base or BASE_POSE)
    for k, v in kw.items():
        if k == "feet":
            for side, off in v.items():
                p["feet"][side] = list(off)
        else:
            p[k] = list(v)
    return p


def lerp_num(a, b, u):
    return a + (b - a) * u


def lerp_pose(a, b, u):
    out = {}
    for k in BASE_POSE:
        va = a.get(k, BASE_POSE[k])
        vb = b.get(k, BASE_POSE[k])
        if k == "feet":
            out[k] = {s: [lerp_num(va[s][i], vb[s][i], u) for i in range(4)] for s in ("L", "R")}
        else:
            out[k] = [lerp_num(va[i], vb[i], u) for i in range(3)]
    return out


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def ease_io(u):
    u = max(0.0, min(1.0, u))
    return 0.5 - 0.5 * math.cos(math.pi * u)


def keyed_pose(keys, u):
    """keys: list of (time_fraction, pose). Smooth interpolation between poses."""
    if u <= keys[0][0]:
        return keys[0][1]
    for i in range(len(keys) - 1):
        t0, p0 = keys[i]
        t1, p1 = keys[i + 1]
        if u <= t1:
            s = smooth((u - t0) / max(1e-5, t1 - t0))
            return lerp_pose(p0, p1, s)
    return keys[-1][1]


def add_motion(pose, *, hips_x=0.0, hips_z=0.0, chest_arch=0.0, head_tilt=0.0, sway=0.0):
    p = copy.deepcopy(pose)
    p["hips_off"][0] += hips_x
    p["hips_off"][2] += hips_z
    p["chest"][0] += chest_arch
    p["head"][2] += head_tilt
    p["hips"][1] += sway
    return p


# ---------------------------------------------------------------------------
# pose library (armature-axis degrees, tested in the pose proofs)
# ---------------------------------------------------------------------------

def pose_ready(amp=1.0):
    return pose_with(BASE_POSE,
                     hips_off=[0.0, 0.0, -0.052 * amp],
                     spine=[5, 0, 0], chest=[3, 0, 0], head=[2, 0, 0],
                     upperarm_L=[-8, -18, 0], forearm_L=[-52, 12, 0],
                     upperarm_R=[-8, 18, 0], forearm_R=[-52, -12, 0])


def pose_freeze(flirty=False, sharp=1.0):
    """Strong presentable freeze pose used for the hook split."""
    if flirty:
        p = pose_with(BASE_POSE,
                      hips_off=[0.055 * sharp, 0, -0.038], hips=[0, -11 * sharp, 7 * sharp],
                      spine=[-1, 7 * sharp, -4 * sharp], chest=[-7 * sharp, 6 * sharp, -10 * sharp],
                      neck=[1, -3, 3], head=[3, -8, 11 * sharp],
                      upperarm_L=[4, -26, 0], forearm_L=[-15, 96, 0], hand_L=[0, 0, -15],
                      upperarm_R=[-12, 142 * sharp, 0], forearm_R=[-18, 26, 0], hand_R=[0, 0, 14],
                      feet={"L": [0, 0, 0, 0], "R": [-0.05, -0.11 * sharp, 0.012, -14]})
    else:
        p = pose_with(BASE_POSE,
                      hips_off=[-0.035, 0, -0.040], hips=[0, 8, -6],
                      spine=[0, -5, 5], chest=[-5, -6, 10], head=[2, 6, -8],
                      upperarm_L=[-12, -142, 0], forearm_L=[-18, -24, 0],
                      upperarm_R=[8, 36, 0], forearm_R=[-25, -86, 0])
    return p


def pose_pop(side, flirty=False, amp=1.0):
    """side +1 = weight on character's left hip (+X), -1 = right."""
    sx = 1.0 if side > 0 else -1.0
    a = amp
    if flirty:
        p = pose_with(BASE_POSE,
                      hips_off=[0.058 * sx * a, 0, -0.036], hips=[0, -11 * sx * a, 7 * sx * a],
                      spine=[1, 7 * sx * a, -5 * sx * a], chest=[-7 * a, 6 * sx * a, -10 * sx * a],
                      neck=[0, -3 * sx, 3 * sx], head=[3, -8 * sx, 11 * sx * a],
                      upperarm_L=[4, -26, 0], forearm_L=[-15, 96, 0], hand_L=[0, 0, -15],
                      upperarm_R=[6, 30, 0], forearm_R=[-25, -18, 0], hand_R=[0, 0, 10])
        if side < 0:  # mirror arms
            p = pose_with(p,
                          upperarm_R=[4, 26, 0], forearm_R=[-15, -96, 0], hand_R=[0, 0, 15],
                          upperarm_L=[6, -30, 0], forearm_L=[-25, 18, 0], hand_L=[0, 0, -10])
    else:
        p = pose_with(BASE_POSE,
                      hips_off=[0.042 * sx * a, 0, -0.042], hips=[0, -9 * sx * a, 5 * sx * a],
                      spine=[2, 5 * sx * a, -3 * sx * a], chest=[-4, 4 * sx * a, -7 * sx * a],
                      head=[2, -5 * sx, 6 * sx],
                      upperarm_L=[-6, -24, 0], forearm_L=[-46, 22, 0],
                      upperarm_R=[-6, 24, 0], forearm_R=[-46, -22, 0])
        if side > 0:
            p.update({"upperarm_L": [4, -26, 0], "forearm_L": [-15, 96, 0], "hand_L": [0, 0, -15],
                      "upperarm_R": [-6, 38, 0], "forearm_R": [-28, -12, 0]})
        else:
            p.update({"upperarm_R": [4, 26, 0], "forearm_R": [-15, -96, 0], "hand_R": [0, 0, 15],
                      "upperarm_L": [-6, -38, 0], "forearm_L": [-28, 12, 0]})
    return p


def pose_reach(side, flirty=False, amp=1.0):
    """One arm high diagonal on 'side' (+1 left, -1 right), other hand on hip."""
    a = amp
    if side > 0:
        p = pose_with(BASE_POSE,
                      hips_off=[-0.038, 0, -0.032], hips=[0, 9 * a, -7 * a],
                      spine=[0, -6 * a, 6 * a], chest=[-7 * a, -7 * a, 12 * a],
                      neck=[1, 4, -4], head=[2, 7 * a, -10 * a],
                      upperarm_L=[-12, -146 * a, 0], forearm_L=[-18, -26, 0], hand_L=[0, 0, 12],
                      upperarm_R=[4, 26, 0], forearm_R=[-15, -96, 0], hand_R=[0, 0, 15])
    else:
        p = pose_with(BASE_POSE,
                      hips_off=[0.038, 0, -0.032], hips=[0, -9 * a, 7 * a],
                      spine=[0, 6 * a, -6 * a], chest=[-7 * a, 7 * a, -12 * a],
                      neck=[1, -4, 4], head=[2, -7 * a, 10 * a],
                      upperarm_R=[-12, 146 * a, 0], forearm_R=[-18, 26, 0], hand_R=[0, 0, -12],
                      upperarm_L=[4, -26, 0], forearm_L=[-15, 96, 0], hand_L=[0, 0, -15])
    return p


def pose_hair_stroke(amp=1.0):
    return pose_with(BASE_POSE,
                     hips_off=[0.062 * amp, 0, -0.045], hips=[0, -12 * amp, 8 * amp],
                     spine=[2, 8 * amp, -6 * amp], chest=[-7 * amp, 6 * amp, -10 * amp],
                     neck=[2, -4, 5], head=[4, -10 * amp, 12 * amp],
                     upperarm_L=[-20, -108, 0], forearm_L=[-42, 70, 0], hand_L=[-10, 18, 0],
                     upperarm_R=[8, 34, 0], forearm_R=[-20, -86, 0], hand_R=[0, 0, 12])


def pose_hands_frame(flirty=False, amp=1.0):
    return pose_with(BASE_POSE,
                     hips_off=[0.040 if flirty else 0.0, 0.015, -0.036],
                     hips=[0, -7 if flirty else 0, 5 if flirty else 0],
                     spine=[-3, 4 if flirty else 0, -2], chest=[-8 * amp, 3 if flirty else 0, 4],
                     head=[5, -4 if flirty else 0, 7 if flirty else 0],
                     upperarm_L=[-58, -24, 0], forearm_L=[-102, 26, 0], hand_L=[-15, 20, 0],
                     upperarm_R=[-58, 24, 0], forearm_R=[-102, -26, 0], hand_R=[-15, -20, 0])


def pose_open(flirty=False, amp=1.0):
    a = amp
    p = pose_with(BASE_POSE,
                  hips_off=[0.03 if flirty else 0.0, 0, -0.034],
                  hips=[0, -5 if flirty else 0, 3 if flirty else 0],
                  spine=[-3, 2, 0], chest=[-8 * a, 0, 0], head=[4, -3 if flirty else 0, 5 if flirty else 0],
                  upperarm_L=[-12, -124 * a, 0], forearm_L=[-18, -16, 0],
                  upperarm_R=[-12, 124 * a, 0], forearm_R=[-18, 16, 0])
    return p


def pose_torso_pop(twist=0.0):
    return pose_with(BASE_POSE,
                     hips_off=[0.03 * twist, 0.0, -0.050],
                     hips=[0, -5 * twist, 4 * twist],
                     spine=[2, 6 * twist, 2 * twist], chest=[8, 8 * twist, 6 * twist],
                     head=[4, 4 * twist, 0],
                     upperarm_L=[0, -24, 0], forearm_L=[-64, 18, 0],
                     upperarm_R=[0, 24, 0], forearm_R=[-64, -18, 0])


def pose_shoulders(up=1.0):
    return pose_with(BASE_POSE,
                     hips_off=[0.020 * up, 0, -0.045],
                     spine=[3, 0, 0], chest=[2, 0, 4 * up], head=[3, 0, -3 * up],
                     shoulder_L=[0, -16 * up, 0], shoulder_R=[0, 16 * up, 0],
                     upperarm_L=[4, -20, 0], forearm_L=[-38, 20, 0],
                     upperarm_R=[4, 20, 0], forearm_R=[-38, -20, 0])


def pose_final(flirty=False):
    if flirty:
        return pose_with(BASE_POSE,
                         hips_off=[0.060, 0, -0.032], hips=[0, -12, 8],
                         spine=[-1, 8, -6], chest=[-8, 7, -11],
                         neck=[1, -4, 4], head=[4, -10, 13],
                         upperarm_L=[4, -26, 0], forearm_L=[-15, 96, 0], hand_L=[0, 0, -15],
                         upperarm_R=[-14, 150, 0], forearm_R=[-16, 24, 0], hand_R=[0, 0, 16],
                         feet={"L": [0, 0, 0, 0], "R": [-0.05, -0.14, 0.015, -18]})
    return pose_with(BASE_POSE,
                     hips_off=[-0.02, 0, -0.035], hips=[0, 4, -3],
                     spine=[-1, -3, 3], chest=[-6, -3, 6], head=[3, 3, -5],
                     upperarm_L=[-8, -88, 0], forearm_L=[-26, -20, 0],
                     upperarm_R=[-14, 150, 0], forearm_R=[-16, 24, 0])


# ---------------------------------------------------------------------------
# formations
# ---------------------------------------------------------------------------

ORDER = ["lorrie", "mina", "aeri", "nova"]
STUDIO_ROW = {
    "lorrie": (0.30, 0.05, -0.06),
    "mina": (-0.90, 0.20, 0.06),
    "aeri": (-0.30, 0.10, 0.0),
    "nova": (0.90, 0.20, -0.06),
}
SOLO_STUDIO = {
    "lorrie": (0.0, -0.12, 0.0),
    "mina": (-0.95, 1.55, 0.15),
    "aeri": (0.0, 1.80, 0.0),
    "nova": (0.95, 1.55, -0.15),
}
STAGE_ROW = {
    "lorrie": (0.30, 0.28, -0.05),
    "mina": (-0.88, 0.30, 0.05),
    "aeri": (-0.30, 0.24, 0.0),
    "nova": (0.88, 0.30, 0.05),
}


def formation(line_idx, key, u, style):
    """Return (world x, y, z, yaw_deg) for a character this frame."""
    if line_idx in (0, 1):
        x, y, yaw = STUDIO_ROW[key]
        return (x, y, 0.0, math.degrees(yaw))
    if line_idx in (2, 3):
        x, y, yaw = SOLO_STUDIO[key]
        return (x, y, 0.0, math.degrees(yaw))
    if line_idx == 4:
        if key == "lorrie":
            # Each rehearsal pass turns her further; the last pass ends in a
            # flirty rear three-quarter turn so the stage look reads from behind.
            turn = 152.0 * smooth(max(0.0, min(1.0, (u - 0.42) / 0.48)))
            return (0.0, -0.08, 0.0, math.radians(turn))
        # spectators in the back line, mostly out of the locked side view
        idx = {"mina": 0, "aeri": 1, "nova": 2}[key]
        return (-1.9, -0.55 + idx * 0.55, 0.0, math.radians(35))
    if line_idx == 5:
        x, y, yaw = STUDIO_ROW[key]
        # spacing correction during the overhead formation beat
        offs = {"lorrie": (0.42, -0.38), "mina": (-0.35, 0.40), "aeri": (0.38, 0.42), "nova": (-0.42, -0.34)}
        ox, oy = offs[key]
        k = 1.0 - smooth((u - 0.04) / 0.36)
        return (x + ox * k, y + oy * k, 0.0, math.degrees(yaw))
    # stage lines 6-7
    x, y, yaw = STAGE_ROW[key]
    return (STAGE_X + x, y, 0.0, math.degrees(yaw))


# ---------------------------------------------------------------------------
# choreography per line
# ---------------------------------------------------------------------------

def groove_poses(flirty=False):
    return [
        pose_pop(1, flirty, 1.0),
        pose_pop(-1, flirty, 1.0),
        pose_reach(1, flirty, 1.0),
        pose_hair_stroke(1.0) if flirty else pose_open(False, 1.0),
    ]


def groove_pose(flirty, t_sync, cycle_beats=2.0, phrase_offset=1):
    """4-count phrase; t_sync is seconds on the shared beat grid."""
    count = 2.0 * 0.5555556  # two beats per count
    phase = t_sync / count + phrase_offset
    idx = int(math.floor(phase)) % 4
    frac = phase - math.floor(phase)
    seq = groove_poses(flirty)
    a = seq[idx]
    b = seq[(idx + 1) % 4]
    s = smooth(frac)
    p = lerp_pose(a, b, s)
    bob = math.sin(2.0 * math.pi * t_sync / 0.5555556)
    p["hips_off"][2] += -0.026 * abs(bob) * (1.15 if flirty else 0.9)
    p["hips_off"][0] += 0.018 * math.sin(math.pi * t_sync / 0.5555556) * (1.2 if flirty else 0.7)
    p["chest"][1] += 4.0 * math.sin(math.pi * t_sync / 0.5555556 + 0.4) * (1.15 if flirty else 0.7)
    p["head"][2] += 5.0 * math.sin(math.pi * t_sync / 0.5555556 + 0.8) * (1.3 if flirty else 0.8)
    return p


def weight_pose(phase, flirty=True, amp=1.0):
    keys = [
        (0.00, pose_ready(0.9)),
        (0.10, pose_with(pose_ready(0.85), feet={"R": [-0.07, -0.01, 0.050, -8]})),
        (0.22, pose_with(pose_ready(0.8), feet={"R": [-0.13, -0.02, 0.0, -10]})),
        (0.34, pose_with(pose_pop(-1, flirty, amp), feet={"R": [-0.13, -0.02, 0.0, -10]})),
        (0.46, pose_with(pose_ready(0.85), feet={"R": [-0.09, -0.01, 0.045, -4]})),
        (0.56, pose_ready(0.85)),
        (0.66, pose_with(pose_ready(0.85), feet={"L": [0.07, -0.01, 0.050, 8]})),
        (0.78, pose_with(pose_ready(0.8), feet={"L": [0.13, -0.02, 0.0, 10]})),
        (0.88, pose_with(pose_pop(1, flirty, amp), feet={"L": [0.13, -0.02, 0.0, 10]})),
        (0.96, pose_with(pose_ready(0.85), feet={"L": [0.08, -0.01, 0.04, 4]})),
        (1.00, pose_ready(0.9)),
    ]
    return keyed_pose(keys, phase)


def isolation_pose(u, flirty=True):
    keys = [
        (0.00, pose_ready(0.95)),
        (0.13, pose_shoulders(1.0)),
        (0.25, pose_shoulders(-0.25)),
        (0.37, pose_torso_pop(0.0)),
        (0.49, pose_torso_pop(1.0)),
        (0.61, pose_reach(1, flirty, 1.0)),
        (0.73, pose_hair_stroke(1.05) if flirty else pose_open(False, 1.0)),
        (0.85, pose_hands_frame(flirty, 1.0)),
        (1.00, pose_final(flirty)),
    ]
    return keyed_pose(keys, u)


def repeat_pose(pass_u, strength=1.0, flirty=True):
    keys = [
        (0.00, pose_ready(strength)),
        (0.25, pose_with(pose_pop(1, flirty, strength))),
        (0.50, pose_pop(-1, flirty, strength)),
        (0.75, pose_open(flirty, 0.92 * strength)),
        (1.00, pose_ready(strength)),
    ]
    return keyed_pose(keys, pass_u)


def eval_dancer_pose(line_idx, key, u, t, line, flirty_style=True):
    """Return the pose dict for a dancer at this time."""
    line_dur = max(0.1, line["end"] - line["start"])
    is_lorrie = key == "lorrie"
    flirty = is_lorrie and flirty_style
    if line_idx == 0:
        keys = [
            (0.00, pose_pop(1, flirty, 1.0)),
            (0.34, pose_reach(1, flirty, 1.0)),
            (0.62, pose_pop(-1, flirty, 1.0)),
            (0.84, pose_hands_frame(flirty, 1.0)),
            (1.00, pose_freeze(flirty, 1.0)),
        ]
        p = keyed_pose(keys, u)
    elif line_idx == 1:
        p = pose_freeze(flirty, 0.92)
        if u > 0.84:
            s = smooth((u - 0.84) / 0.16)
            p = lerp_pose(p, pose_freeze(flirty, 1.06), s)
        # tiny breathing life while frozen
        p["chest"][0] += 1.2 * math.sin(t * 2.0)
        p["hips_off"][2] += 0.006 * math.sin(t * 2.0)
    elif line_idx == 2:
        phase = (u * 2.0) % 1.0
        if is_lorrie:
            p = weight_pose(phase, True, 1.15)
        else:
            p = weight_pose(phase * 1.0, False, 0.55)
            p = lerp_pose(pose_pop(1 if int(u * 4) % 2 == 0 else -1, False, 0.55), p, 0.45)
    elif line_idx == 3:
        if is_lorrie:
            p = isolation_pose(u, True)
        else:
            pu = max(0.0, min(1.0, (u - 0.08)))
            p = isolation_pose(pu, False)
            p = lerp_pose(pose_ready(0.8), p, 0.62)
    elif line_idx == 4:
        if is_lorrie:
            frag = min(2.999, u * 3.0)
            pass_i = int(frag)
            pu = frag - pass_i
            strength = [0.76, 0.92, 1.08][pass_i]
            p = repeat_pose(pu, strength, True)
        else:
            p = pose_ready(0.8)
            p = add_motion(p, hips_x=0.015 * math.sin(2 * math.pi * t * 0.5 + ORDER.index(key)),
                           hips_z=-0.01 * abs(math.sin(2 * math.pi * t * 0.5 + ORDER.index(key))))
    elif line_idx == 5:
        if u < 0.42:
            # stepping to marks on the count grid
            mark_phase = (t - line["start"]) / (2.0 * 0.5555556)
            p = pose_pop(1 if int(math.floor(mark_phase)) % 2 == 0 else -1, flirty, 0.9)
            p = lerp_pose(pose_ready(0.9), p, 0.72)
        else:
            p = groove_pose(flirty, t - line["start"])
            # final shared accent on the last beat
            if u > 0.80:
                s = smooth((u - 0.80) / 0.12)
                p = lerp_pose(p, pose_final(flirty) if is_lorrie else pose_freeze(False, 1.0), s)
            p = lerp_pose(p, p if is_lorrie else pose_freeze(False, 1.0), 0.0)
    elif line_idx == 6:
        p = groove_pose(flirty, t - line["start"])
        if u > 0.78:
            s = smooth((u - 0.78) / 0.16)
            p = lerp_pose(p, pose_final(flirty), s)
        p = add_motion(p, hips_z=-0.012 * abs(math.sin(2 * math.pi * t / 0.5555556)),
                       chest_arch=-3.5 * abs(math.sin(2 * math.pi * t / 0.5555556)))
    elif line_idx == 7:
        p = pose_final(flirty)
        p["hips_off"][2] += 0.006 * math.sin(t * 2.0)
        p["chest"][0] += 1.2 * math.sin(t * 2.0)
        p["head"][2] += 2.0 * math.sin(t * 1.4)
    else:
        p = pose_ready(0.9)
    return p


# ---------------------------------------------------------------------------
# shots and cameras
# ---------------------------------------------------------------------------

def cam_state(line_idx, u, t, line):
    dur = max(0.1, line["end"] - line["start"])
    def L(a, b, s):
        return [a[i] + (b[i] - a[i]) * s for i in range(3)]
    def C(loc, target, lens, fstop, focus=None, rot=None):
        d = dict(loc=loc, target=target, lens=lens, fstop=fstop, rot=rot)
        if focus is not None:
            d["focus"] = focus
        else:
            d["focus"] = Vector(target)
        return d
    if line_idx == 0:
        if u < 0.42:
            s = smooth(u / 0.42)
            loc = L((2.15, -3.35, 1.34), (-0.55, -3.70, 1.22), s)
            tgt = L((-0.75, 0.12, 1.00), (0.0, 0.12, 1.02), s)
            return C(loc, tgt, 27.0, 4.2)
        s = smooth((u - 0.42) / 0.58)
        return C(L((-0.30, -3.85, 1.22), (0.0, -4.05, 1.18), s), (0.0, 0.12, 0.98), 25.0, 4.5)
    if line_idx == 1:
        lx = 0.30
        ly = 0.05
        if u < 0.28:
            return C((lx + 0.45, -1.00, 0.30), (lx, ly, 0.15), 54.0, 5.0, focus=(lx, ly, 0.15))
        if u < 0.55:
            s = smooth((u - 0.28) / 0.27)
            return C(L((lx + 0.55, -1.45, 1.24), (lx + 0.40, -1.35, 1.28), s), (lx, ly + 0.05, 1.20), 58.0, 2.8, focus=(lx, ly, 1.25))
        if u < 0.80:
            s = smooth((u - 0.55) / 0.25)
            return C(L((lx + 0.60, -1.85, 1.40), (lx + 0.42, -1.65, 1.38), s), (lx, ly + 0.02, 1.34), 62.0, 2.4, focus=(lx, ly, 1.36))
        return C((0.0, -3.95, 1.22), (0.0, 0.15, 0.98), 25.0, 4.5)
    if line_idx == 2:
        if u < 0.50:
            s = smooth(u / 0.50)
            return C(L((0.42, -1.12, 0.30), (0.10, -1.24, 0.34), s), (0.0, -0.10, 0.16), 55.0, 4.6, focus=(0.0, -0.05, 0.18))
        s = smooth((u - 0.50) / 0.50)
        return C(L((2.85, -0.45, 1.08), (2.55, -0.40, 1.05), s), (0.0, -0.05, 0.96), 48.0, 3.4, focus=(0.0, -0.05, 1.02))
    if line_idx == 3:
        if u < 0.60:
            s = ease_io(u / 0.60)
            az = math.radians(30.0 - 20.0 * s)
            dist = 2.15
            loc = [math.sin(az) * dist, -math.cos(az) * dist - 0.15, 1.24]
            tgt = [0.0, -0.05, 1.22]
            return C(loc, tgt, 52.0, 2.6, focus=(0.0, -0.05, 1.26))
        s = smooth((u - 0.60) / 0.40)
        return C(L((0.88, -1.60, 1.34), (0.58, -1.40, 1.32), s), (0.0, -0.02, 1.30), 68.0, 2.2, focus=(0.0, -0.02, 1.32))
    if line_idx == 4:
        s = smooth(u)
        return C(L((2.95, -0.35, 1.14), (2.78, -0.32, 1.12), s), (0.0, -0.05, 0.96), 48.0, 4.0, focus=(0.0, -0.05, 1.0))
    if line_idx == 5:
        if u < 0.42:
            return C((0.0, 0.55, 3.42), (0.0, 0.55, 0.0), 22.0, 5.6, focus=(0.0, 0.2, 1.0), rot=(0.0, 0.0, 0.0))
        s = smooth((u - 0.42) / 0.58)
        return C(L((0.0, -3.95, 1.22), (0.0, -3.70, 1.18), s), (0.0, 0.15, 1.02), 25.0, 4.6)
    if line_idx == 6:
        if u < 0.55:
            s = smooth(u / 0.55)
            loc = L((STAGE_X - 2.1, -3.7, 1.38), (STAGE_X + 0.55, -4.0, 1.24), s)
            tgt = L((STAGE_X - 0.62, 0.25, 1.02), (STAGE_X + 0.28, 0.25, 1.06), s)
            return C(loc, tgt, 26.0, 4.2)
        s = smooth((u - 0.55) / 0.45)
        return C(L((STAGE_X + 0.55, -4.05, 1.22), (STAGE_X, -4.25, 1.18), s), (STAGE_X, 0.25, 1.06), 25.0, 4.4)
    if line_idx == 7:
        s = smooth(u)
        return C(L((STAGE_X, -4.30, 1.20), (STAGE_X, -3.80, 1.15), s), (STAGE_X, 0.20, 1.06), 25.0, 4.2)
    return C((0.0, -4.15, 1.2), (0.0, 0.1, 1.0), 28.0, 4.2)


# ---------------------------------------------------------------------------
# jiggle physics (spring driven by torso/pelvis acceleration)
# ---------------------------------------------------------------------------

class JiggleSim:
    def __init__(self, keys, fps=FPS, soft=1.0, amp=1.0):
        self.fps = fps
        self.soft = soft
        self.amp = amp
        self.state = {k: [0.0, 0.0] for k in keys}
        self.prev_x = None
        self.prev_vx = 0.0
        self.prev_z = None
        self.prev_vz = 0.0

    def update(self, bx, bz, beat_t, flirty=False):
        dt = 1.0 / self.fps
        if self.prev_x is None:
            self.prev_x, self.prev_z = bx, bz
        vx = (bx - self.prev_x) / dt
        vz = (bz - self.prev_z) / dt
        ax = (vx - self.prev_vx) / dt
        az = (vz - self.prev_vz) / dt
        self.prev_vx, self.prev_vz = vx, vz
        self.prev_x, self.prev_z = bx, bz
        # clamp drive (teleport / IK snaps)
        ax = max(-30.0, min(30.0, ax))
        az = max(-30.0, min(30.0, az))
        out = {}
        for k in self.state:
            st = self.state[k]
            if k.startswith("jiggle_bust"):
                drive = ax if k.endswith("side") else az
                kspring = 78.0 / self.soft
                damp = 4.6 / max(0.6, self.soft)
                gain = 34.0 * self.amp
            else:
                drive = ax if k.endswith("side") else az
                kspring = 64.0 / self.soft
                damp = 4.2 / max(0.6, self.soft)
                gain = 38.0 * self.amp
            force = gain * drive + (15.0 * self.amp if flirty else 9.0 * self.amp) * math.sin(2 * math.pi * beat_t / 0.5555556 + (0.9 if "glute" in k else 0.0))
            acc = -kspring * st[0] - damp * st[1] + force
            st[1] += acc * dt
            st[0] += st[1] * dt
            if st[0] > 1.0:
                st[0] = 1.0
                st[1] *= -0.35
            elif st[0] < -1.0:
                st[0] = -1.0
                st[1] *= -0.35
            if abs(st[0]) < 0.002 and abs(st[1]) < 0.02:
                st[0] = 0.0
                st[1] = 0.0
            out[k] = max(-1.0, min(1.0, st[0]))
        return out


# ---------------------------------------------------------------------------
# baking
# ---------------------------------------------------------------------------

def bake_frame(chars, cam, line_idx, t, line, timing, jiggles, frame):
    line_dur = max(0.1, line["end"] - line["start"])
    u = max(0.0, min(1.0, (t - line["start"]) / line_dur))
    beat_t = t - line["start"]

    # camera
    cs = cam_state(line_idx, u, t, line)
    cam.location = Vector(cs["loc"])
    if cs.get("rot") is not None:
        cam.rotation_euler = cs["rot"]
    else:
        cam.rotation_euler = (Vector(cs["target"]) - Vector(cs["loc"])).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = cs["lens"]
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = cs["fstop"]
    focus_pt = Vector(cs["focus"])
    cam.data.dof.focus_distance = max(0.2, (Vector(cs["loc"]) - focus_pt).length)
    cam.keyframe_insert(data_path="location", frame=frame)
    cam.keyframe_insert(data_path="rotation_euler", frame=frame)
    cam.data.keyframe_insert(data_path="lens", frame=frame)
    cam.data.keyframe_insert(data_path="dof.focus_distance", frame=frame)
    cam.data.keyframe_insert(data_path="dof.aperture_fstop", frame=frame)

    for key in ORDER:
        ch = chars[key]
        root = ch["root"]
        fx, fy, fz, yaw = formation(line_idx, key, u, None)
        pose = eval_dancer_pose(line_idx, key, u, t, line, True)
        # whole-character root
        root.location = (fx, fy, fz)
        root.rotation_euler = (0.0, 0.0, math.radians(yaw))
        root.keyframe_insert(data_path="location", frame=frame)
        root.keyframe_insert(data_path="rotation_euler", frame=frame)
        if key == 'lorrie':
            # Lead the wrist flourish with the eyes; settle into a tilted smile.
            cue = math.sin(math.pi * u) ** 2
            phase = 2 * math.pi * beat_t / (4 * timing['beat'])
            beat_phase = 2 * math.pi * beat_t / 0.5555556
            sway = math.sin(beat_phase * 0.5)
            pose['hips'][1] += 3.4 * sway
            pose['hips'][2] += 1.9 * math.sin(beat_phase * 0.5 + 0.7)
            pose['chest'][0] += -2.2 * abs(math.sin(beat_phase * 0.5))
            pose['head'][2] += 2.6 * math.cos(beat_phase * 0.5 + 0.5)
            pose['head'][1] += 8 * cue * math.cos(phase + .4)
            pose['hand_R'][2] += 26 * cue * math.sin(phase - .5)
            pose['shoulder_L'][1] -= 6 * cue * math.sin(phase)
            for name, value in [('Smile', .45 + .5 * cue), ('Wink', math.exp(-((t-line['start']-.82)/.105)**2) if line_idx in (0,3,7) else 0)]:
                block = ch['head'].data.shape_keys.key_blocks[name]
                block.value = value
                block.keyframe_insert(data_path='value', frame=frame)
        apply_pose(ch["arm"], pose)
        arm = ch["arm"]
        for pb in arm.pose.bones:
            pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
            pb.keyframe_insert(data_path="location", frame=frame)
        # jiggle springs driven by pelvis motion
        hx = pose["hips_off"][0]
        hz = pose["hips_off"][2]
        jvals = jiggles[key].update(hx, hz, beat_t, key == "lorrie")
        if ch["mesh"].data.shape_keys:
            for kname in ch["jiggle_keys"]:
                kb = ch["mesh"].data.shape_keys.key_blocks[kname]
                kb.value = jvals.get(kname, 0.0)
                kb.keyframe_insert(data_path="value", frame=frame)


def make_actions_linear():
    for obj in list(bpy.data.objects):
        if obj.animation_data and obj.animation_data.action:
            act = obj.animation_data.action
            try:
                for fc in act.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
            except Exception:
                pass
    for datablock in list(bpy.data.cameras) + list(bpy.data.lights):
        if datablock.animation_data and datablock.animation_data.action:
            act = datablock.animation_data.action
            try:
                for fc in act.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
            except Exception:
                pass
    for mesh in bpy.data.meshes:
        if mesh.shape_keys and mesh.shape_keys.animation_data and mesh.shape_keys.animation_data.action:
            act = mesh.shape_keys.animation_data.action
            try:
                for fc in act.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
            except Exception:
                pass
