"""
Siege Skeleton (fcl_siege_skeleton) - Beat-Synced 6.92s Animation Builder
=========================================================================
Generates `gfx/models/units/infantry/fcl_siege_skeleton/fcl_siege_skeleton_besiege.anim`
by smoothly time-warping CK3 1.19's vanilla `infantry_01_besiege.anim` (all 61
THE_RIG bones, preserving grounded feet, hand grip, and shield recoil) so that
the skeleton's shield bangs and skeletal head-shake roars match the exact rhythm
of the 6.920 s Skyrim Siege Skeleton meme audio:

  - Burst 1 (1x speed, 0.00-2.20s): 3 heavy bangs at 0.40s, 0.90s, 1.40s + roar shake
  - Pause 1 (2.20-3.30s):           calm ready stance sway (silence)
  - Burst 2 (2x speed, 3.30-4.45s): 3 double-time bangs at 3.50s, 3.75s, 4.00s + roar shake
  - Pause 2 (4.45-5.25s):           calm ready stance sway (silence)
  - Burst 3 (4x speed, 5.25-6.00s): 3 rapid-fire bangs at 5.40s, 5.53s, 5.65s + quick shake
  - Pause 3 (6.00-6.92s):           calm ready stance return to frame 0 (seamless loop)

Usage:
  python tools/build_siege_anim.py --ck3-game "G:\\SteamLibrary\\steamapps\\common\\Crusader Kings III\\game"
"""

import argparse
import math
import os
import struct
import sys

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
MOD_ROOT = os.path.dirname(TOOLS_DIR)
OUT_ANIM_PATH = os.path.join(
    MOD_ROOT,
    "gfx",
    "models",
    "units",
    "infantry",
    "fcl_siege_skeleton",
    "fcl_siege_skeleton_besiege.anim",
)


# ---------------------------------------------------------------------------
# Pure-Python PDX `@@b@` Binary Reader & Writer (verified against CK3 1.19)
# ---------------------------------------------------------------------------
def parse_pdx_anim(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"@@b@":
        raise RuntimeError(f"Not a PDX binary file: {path}")
    pos = 4
    n = len(data)
    root = {"_name": "__root__", "_depth": 0, "_props": {}, "_children": []}
    stack = [root]

    while pos < n:
        ch = data[pos]
        if ch == ord("!"):
            pos += 1
            nlen = data[pos]
            pos += 1
            name = data[pos : pos + nlen].decode("latin1")
            pos += nlen
            dtype = chr(data[pos])
            pos += 1
            cnt = struct.unpack_from("<I", data, pos)[0]
            pos += 4
            if dtype == "i":
                vals = struct.unpack_from(f"<{cnt}i", data, pos)
                pos += 4 * cnt
            elif dtype == "f":
                vals = struct.unpack_from(f"<{cnt}f", data, pos)
                pos += 4 * cnt
            elif dtype == "s":
                vals = []
                for _ in range(cnt):
                    slen = struct.unpack_from("<I", data, pos)[0]
                    pos += 4
                    vals.append(data[pos : pos + slen].rstrip(b"\x00").decode("latin1"))
                    pos += slen
            else:
                raise ValueError(f"Unknown PDX property type {dtype!r} at {pos}")
            stack[-1]["_props"][name] = (dtype, vals)
        elif ch == ord("["):
            depth = 0
            while pos < n and data[pos] == ord("["):
                depth += 1
                pos += 1
            end = data.index(b"\x00", pos)
            name = data[pos:end].decode("latin1")
            pos = end + 1
            node = {"_name": name, "_depth": depth, "_props": {}, "_children": []}
            while len(stack) > depth:
                stack.pop()
            stack[-1]["_children"].append(node)
            stack.append(node)
        else:
            raise ValueError(f"Unexpected byte {ch:#x} at {pos}")
    return root


class PdxBinWriter:
    def __init__(self):
        self.buf = bytearray(b"@@b@")

    def prop_i(self, name, vals):
        nb = name.encode("latin1")
        self.buf += b"!" + bytes([len(nb)]) + nb + b"i" + struct.pack("<I", len(vals))
        self.buf += struct.pack(f"<{len(vals)}i", *vals)

    def prop_f(self, name, vals):
        nb = name.encode("latin1")
        self.buf += b"!" + bytes([len(nb)]) + nb + b"f" + struct.pack("<I", len(vals))
        self.buf += struct.pack(f"<{len(vals)}f", *vals)

    def prop_s(self, name, vals):
        nb = name.encode("latin1")
        self.buf += b"!" + bytes([len(nb)]) + nb + b"s" + struct.pack("<I", len(vals))
        for s in vals:
            sb = s.encode("latin1") + b"\x00"
            self.buf += struct.pack("<I", len(sb)) + sb

    def obj(self, depth, name):
        self.buf += (b"[" * depth) + name.encode("latin1") + b"\x00"

    def save(self, path):
        with open(path, "wb") as f:
            f.write(self.buf)


# ---------------------------------------------------------------------------
# Quaternion & Interpolation Math
# ---------------------------------------------------------------------------
def q_norm(q):
    ln = math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3])
    if ln < 1e-8:
        return (0.0, 0.0, 0.0, 1.0)
    return (q[0] / ln, q[1] / ln, q[2] / ln, q[3] / ln)


def q_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return q_norm((
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    ))


def q_from_axis_angle(axis, rad):
    ax, ay, az = axis
    ln = math.sqrt(ax * ax + ay * ay + az * az)
    if ln < 1e-8 or abs(rad) < 1e-8:
        return (0.0, 0.0, 0.0, 1.0)
    s = math.sin(0.5 * rad) / ln
    return (ax * s, ay * s, az * s, math.cos(0.5 * rad))


def q_slerp(q0, q1, t):
    x0, y0, z0, w0 = q0
    x1, y1, z1, w1 = q1
    dot = x0 * x1 + y0 * y1 + z0 * z1 + w0 * w1
    if dot < 0.0:
        x1, y1, z1, w1 = -x1, -y1, -z1, -w1
        dot = -dot
    if dot > 0.9995:
        return q_norm((
            x0 + (x1 - x0) * t,
            y0 + (y1 - y0) * t,
            z0 + (z1 - z0) * t,
            w0 + (w1 - w0) * t,
        ))
    theta0 = math.acos(max(-1.0, min(1.0, dot)))
    sin0 = math.sin(theta0)
    s0 = math.sin((1.0 - t) * theta0) / sin0
    s1 = math.sin(t * theta0) / sin0
    return q_norm((
        x0 * s0 + x1 * s1,
        y0 * s0 + y1 * s1,
        z0 * s0 + z1 * s1,
        w0 * s0 + w1 * s1,
    ))


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


# ---------------------------------------------------------------------------
# Time-Warp Curve Matching the 6.920s Skyrim Siege Skeleton Meme Audio
# ---------------------------------------------------------------------------
# Verified impact & windup keyframes inside vanilla `infantry_01_besiege.anim` (0..170):
#   f=0/170: ready stance
#   f=30:    windup 1       -> f=42:  BANG 1 (dist=51.9)
#   f=60:    windup 2       -> f=72:  BANG 2 (dist=47.4)
#   f=117:   windup 3       -> f=129: BANG 3 (dist=44.7, heaviest slam)
#
# Verified meme audio timing (6.920 s):
#   Burst 1 (1x): bangs at 0.40s, 0.90s, 1.40s; roar ring-out 1.45-2.10s; pause 2.20-3.30s
#   Burst 2 (2x): bangs at 3.50s, 3.75s, 4.00s; roar ring-out 4.02-4.35s; pause 4.45-5.25s
#   Burst 3 (4x): bangs at 5.40s, 5.53s, 5.65s; quick shake   5.66-5.90s; pause 6.00-6.92s
DURATION_SEC = 6.920
OUT_NFRAMES = 416
OUT_FPS = (OUT_NFRAMES - 1) / DURATION_SEC  # 59.971098 fps -> exact 6.9200 s duration

# (time_sec, vanilla_src_frame, ease_mode)
# ease_mode: "linear" for crisp snappy strike motion, "smooth" for relaxed idle sway/recovery
TIME_WARP_KEYS = [
    # --- Burst 1 (1x speed: 0.40s, 0.90s, 1.40s) ---
    (0.00, 0.0, "smooth"),
    (0.24, 30.0, "smooth"),
    (0.40, 42.0, "linear"),   # BANG 1
    (0.49, 48.0, "smooth"),
    (0.68, 60.0, "smooth"),
    (0.90, 72.0, "linear"),   # BANG 2
    (0.98, 78.0, "smooth"),
    (1.18, 117.0, "smooth"),
    (1.40, 129.0, "linear"),  # BANG 3
    (1.52, 136.0, "smooth"),
    (2.15, 170.0, "smooth"),  # seamless wrap to f=0

    # --- Pause 1 (2.15s - 3.30s: calm menacing sway during silence) ---
    (2.1501, 0.0, "smooth"),
    (2.72, 13.0, "smooth"),
    (3.30, 0.0, "smooth"),

    # --- Burst 2 (2x double-time speed: 3.50s, 3.75s, 4.00s) ---
    (3.41, 30.0, "linear"),
    (3.50, 42.0, "linear"),   # BANG 4
    (3.63, 60.0, "linear"),
    (3.75, 72.0, "linear"),   # BANG 5
    (3.88, 117.0, "linear"),
    (4.00, 129.0, "linear"),  # BANG 6
    (4.45, 170.0, "smooth"),

    # --- Pause 2 (4.45s - 5.25s: calm sway before rapid finale) ---
    (4.4501, 0.0, "smooth"),
    (4.85, 10.0, "smooth"),
    (5.25, 0.0, "smooth"),

    # --- Burst 3 (4x manic speed: 5.40s, 5.53s, 5.65s) ---
    (5.33, 30.0, "linear"),
    (5.40, 42.0, "linear"),   # BANG 7
    (5.46, 60.0, "linear"),
    (5.53, 72.0, "linear"),   # BANG 8
    (5.59, 117.0, "linear"),
    (5.65, 129.0, "linear"),  # BANG 9 (grand slam!)
    (6.02, 170.0, "smooth"),

    # --- Pause 3 (6.02s - 6.92s: settle cleanly back to frame 0) ---
    (6.0201, 0.0, "smooth"),
    (6.48, 8.0, "smooth"),
    (DURATION_SEC, 0.0, "smooth"),
]

# Roar windows (start_s, end_s, intensity, shake_hz) for subtle manic skull roar + rattle
ROAR_WINDOWS = [
    (1.42, 2.10, 1.00, 10.0),
    (4.00, 4.38, 1.05, 14.0),
    (5.64, 5.95, 1.15, 18.0),
]


def eval_src_frame(t):
    for i in range(len(TIME_WARP_KEYS) - 1):
        t0, f0, _ = TIME_WARP_KEYS[i]
        t1, f1, mode = TIME_WARP_KEYS[i + 1]
        if t <= t1 or i == len(TIME_WARP_KEYS) - 2:
            if t1 <= t0 + 1e-9:
                return f1
            u = (t - t0) / (t1 - t0)
            u = smoothstep(u) if mode == "smooth" else max(0.0, min(1.0, u))
            return f0 + (f1 - f0) * u
    return 0.0


def eval_roar_overlay(t):
    """Return (pitch_back_rad, yaw_shake_rad) for neck/head roar during war-cry windows."""
    pitch = 0.0
    yaw = 0.0
    for ts, te, amp, hz in ROAR_WINDOWS:
        if ts <= t <= te:
            u = (t - ts) / (te - ts)
            env = math.sin(math.pi * u) ** 0.7
            pitch += amp * env * 0.24  # tilt skull back ~14 deg roaring
            yaw += amp * env * 0.14 * math.sin(2.0 * math.pi * hz * (t - ts))
    return pitch, yaw


def build_synced_anim(src_anim_path, out_anim_path):
    tree = parse_pdx_anim(src_anim_path)
    info = next(c for c in tree["_children"] if c["_name"] == "info")
    samples = next(c for c in tree["_children"] if c["_name"] == "samples")

    src_nframes = info["_props"]["sa"][1][0]
    bones = info["_children"]
    nbones = len(bones)

    t_all = samples["_props"]["t"][1]
    q_all = samples["_props"]["q"][1]
    s_all = samples["_props"]["s"][1]

    t_bones = [i for i, b in enumerate(bones) if "t" in b["_props"]["sa"][1][0]]
    q_bones = [i for i, b in enumerate(bones) if "q" in b["_props"]["sa"][1][0]]
    s_bones = [i for i, b in enumerate(bones) if "s" in b["_props"]["sa"][1][0]]

    nt = len(t_bones)
    nq = len(q_bones)
    ns = len(s_bones)

    bone_names = [b["_name"] for b in bones]
    q_bone_pos = {bi: k for k, bi in enumerate(q_bones)}
    neck_bi = next((i for i, nm in enumerate(bone_names) if nm.endswith("Character1_Neck")), -1)
    head_bi = next((i for i, nm in enumerate(bone_names) if nm.endswith("Character1_Head")), -1)

    def sample_t(fi, k):
        o = (fi * nt + k) * 3
        return (t_all[o], t_all[o + 1], t_all[o + 2])

    def sample_q(fi, k):
        o = (fi * nq + k) * 4
        return (q_all[o], q_all[o + 1], q_all[o + 2], q_all[o + 3])

    def sample_s(fi, k):
        return s_all[fi * ns + k]

    out_t = []
    out_q = []
    out_s = []

    frame0_t = {}
    frame0_q = {}
    frame0_s = {}

    for ofi in range(OUT_NFRAMES):
        t_sec = ofi / OUT_FPS
        sf = eval_src_frame(t_sec)
        sf = max(0.0, min(float(src_nframes - 1), sf))
        f0 = int(math.floor(sf))
        f1 = min(src_nframes - 1, f0 + 1)
        alpha = sf - f0

        # Interpolate translations
        for k, bi in enumerate(t_bones):
            a = sample_t(f0, k)
            b = sample_t(f1, k)
            tv = (
                a[0] + (b[0] - a[0]) * alpha,
                a[1] + (b[1] - a[1]) * alpha,
                a[2] + (b[2] - a[2]) * alpha,
            )
            out_t.extend(tv)
            if ofi == 0:
                frame0_t[bi] = tv

        # Interpolate rotations + add skeletal war-cry head tilt/rattle overlay
        pitch_roar, yaw_roar = eval_roar_overlay(t_sec)
        for k, bi in enumerate(q_bones):
            qa = sample_q(f0, k)
            qb = sample_q(f1, k)
            qv = q_slerp(qa, qb, alpha)
            if bi == neck_bi and (abs(pitch_roar) > 1e-5 or abs(yaw_roar) > 1e-5):
                dq = q_mul(
                    q_from_axis_angle((1.0, 0.0, 0.0), pitch_roar * 0.45),
                    q_from_axis_angle((0.0, 1.0, 0.0), yaw_roar * 0.45),
                )
                qv = q_mul(qv, dq)
            elif bi == head_bi and (abs(pitch_roar) > 1e-5 or abs(yaw_roar) > 1e-5):
                dq = q_mul(
                    q_from_axis_angle((1.0, 0.0, 0.0), pitch_roar * 0.65),
                    q_from_axis_angle((0.0, 1.0, 0.0), yaw_roar * 0.65),
                )
                qv = q_mul(qv, dq)
            out_q.extend(qv)
            if ofi == 0:
                frame0_q[bi] = qv

        # Interpolate scales
        for k, bi in enumerate(s_bones):
            sa = sample_s(f0, k)
            sb = sample_s(f1, k)
            sv = sa + (sb - sa) * alpha
            out_s.append(sv)
            if ofi == 0:
                frame0_s[bi] = sv

    # Write CK3 1.19 `@@b@` binary `.anim` file
    w = PdxBinWriter()
    w.prop_i("pdxasset", [1, 0])
    w.obj(1, "info")
    w.prop_f("fps", [OUT_FPS])
    w.prop_i("sa", [OUT_NFRAMES])
    w.prop_i("j", [nbones])
    for bi, b in enumerate(bones):
        w.obj(2, b["_name"])
        w.prop_s("sa", list(b["_props"]["sa"][1]))
        w.prop_f("t", list(frame0_t.get(bi, b["_props"]["t"][1])))
        w.prop_f("q", list(frame0_q.get(bi, b["_props"]["q"][1])))
        w.prop_f("s", [frame0_s.get(bi, b["_props"]["s"][1][0])])
    w.obj(1, "samples")
    w.prop_f("t", out_t)
    w.prop_f("q", out_q)
    w.prop_f("s", out_s)

    os.makedirs(os.path.dirname(out_anim_path), exist_ok=True)
    w.save(out_anim_path)
    print(
        f"[ANIM] Wrote {os.path.basename(out_anim_path)} "
        f"({OUT_NFRAMES} frames @ {OUT_FPS:.3f} fps = {(OUT_NFRAMES - 1) / OUT_FPS:.3f}s, "
        f"{os.path.getsize(out_anim_path)} bytes)"
    )


def main():
    parser = argparse.ArgumentParser(
        description="Build beat-synced 6.92s Siege Skeleton `.anim` from CK3 vanilla infantry_01_besiege.anim."
    )
    parser.add_argument(
        "--ck3-game",
        default=os.environ.get(
            "CK3_GAME_DIR",
            r"G:\SteamLibrary\steamapps\common\Crusader Kings III\game",
        ),
        help="Path to Crusader Kings III/game directory.",
    )
    args = parser.parse_args()

    src_anim = os.path.join(
        args.ck3_game,
        "gfx",
        "models",
        "units",
        "infantry",
        "animations",
        "infantry_01_besiege.anim",
    )
    if not os.path.isfile(src_anim):
        print(f"ERROR: Vanilla CK3 animation not found: {src_anim}", file=sys.stderr)
        sys.exit(1)

    build_synced_anim(src_anim, OUT_ANIM_PATH)


if __name__ == "__main__":
    main()
