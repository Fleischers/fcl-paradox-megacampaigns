"""
Siege Skeleton (fcl_siege_skeleton) - Procedural Royalty-Free Siege Audio Synth
===============================================================================
Generates a 48 kHz 16-bit mono WAV (`tools/audio/fcl_siege_skeleton_besiege.wav`)
timed to CK3 1.19's `infantry_01_besiege.anim` (171 frames @ 60.353 fps = 2.833 s):
  - Rhythmic wooden oak shield thuds + corroded iron rim/axe clangs at the exact
    animation hand-impact timestamps: 0.75 s, 1.23 s, and 2.14 s.
  - Gravelly Skyrim-style hollow skeletal war-cry / raspy rattle layered beneath.
  - Dry bone-clatter transients + seamless 40 ms loop crossfade.

Zero external dependencies (pure Python stdlib: math, random, struct, wave).
"""

import math
import os
import random
import struct
import wave

SR = 48000
DURATION = 2.833333  # exact infantry_01_besiege.anim loop length (171 / 60.353)
N = int(round(SR * DURATION))

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(TOOLS_DIR, "audio")
OUT_WAV = os.path.join(AUDIO_DIR, "fcl_siege_skeleton_besiege.wav")
FMOD_ASSET_WAV = os.path.join(TOOLS_DIR, "fmod_project", "Assets", "fcl_siege_skeleton_besiege.wav")


def add_shield_bang(buf, t_hit, gain=1.0, pitch_mul=1.0, seed=1):
    """Synthesize a battered oak shield thud + rusted iron rim/axe clang."""
    rng = random.Random(seed)
    i0 = int(t_hit * SR)
    hit_len = int(0.42 * SR)

    # Metallic inharmonic partials (corroded iron boss & axe blade)
    metal_freqs = [1140.0 * pitch_mul, 1875.0 * pitch_mul, 2690.0 * pitch_mul, 3860.0 * pitch_mul]
    metal_amps = [0.22, 0.16, 0.11, 0.07]
    metal_decays = [9.5, 13.0, 18.0, 25.0]
    metal_phases = [rng.uniform(0, 6.283) for _ in metal_freqs]

    # Hollow oak shield cavity modes
    wood_freqs = [195.0 * pitch_mul, 325.0 * pitch_mul, 540.0 * pitch_mul]
    wood_amps = [0.34, 0.22, 0.10]
    wood_decays = [16.0, 22.0, 32.0]

    # Running low-pass state for impact crack noise
    lp = 0.0
    for k in range(hit_len):
        idx = (i0 + k) % N
        t = k / SR
        # 1. Pitch-dropping oak body thump (175 Hz -> 68 Hz)
        f_thump = (68.0 + 107.0 * math.exp(-t * 28.0)) * pitch_mul
        env_thump = math.exp(-t * 14.5) * (1.0 - math.exp(-t * 900.0))
        s_thump = 0.52 * env_thump * math.sin(2.0 * math.pi * f_thump * t)

        # 2. Hollow wooden shield resonance
        s_wood = 0.0
        for wf, wa, wd in zip(wood_freqs, wood_amps, wood_decays):
            s_wood += wa * math.exp(-t * wd) * math.sin(2.0 * math.pi * wf * t)

        # 3. Corroded iron clang
        s_metal = 0.0
        for mf, ma, md, mp in zip(metal_freqs, metal_amps, metal_decays, metal_phases):
            s_metal += ma * math.exp(-t * md) * math.sin(2.0 * math.pi * mf * t + mp)

        # 4. Sharp contact crack transient (filtered noise burst)
        raw = rng.uniform(-1.0, 1.0)
        lp = 0.62 * lp + 0.38 * raw
        s_crack = 0.45 * math.exp(-t * 75.0) * (raw - 0.5 * lp)

        buf[idx] += gain * (s_thump + s_wood + s_metal + s_crack)


def add_bone_clack(buf, t_hit, gain=0.35, freq=1450.0, seed=10):
    """Short dry skeletal bone-on-bone clack transient."""
    rng = random.Random(seed)
    i0 = int(t_hit * SR)
    clen = int(0.055 * SR)
    p1 = rng.uniform(0, 6.283)
    p2 = rng.uniform(0, 6.283)
    for k in range(clen):
        idx = (i0 + k) % N
        t = k / SR
        env = math.exp(-t * 95.0) * (1.0 - math.exp(-t * 2200.0))
        sig = (
            0.55 * math.sin(2.0 * math.pi * freq * t + p1)
            + 0.35 * math.sin(2.0 * math.pi * (freq * 1.63) * t + p2)
            + 0.30 * rng.uniform(-1.0, 1.0) * math.exp(-t * 160.0)
        )
        buf[idx] += gain * env * sig


def add_skeletal_warcry(buf, t_start, dur, base_f0=82.0, end_f0=58.0, gain=0.48, seed=42):
    """
    Gravelly hollow Skyrim-style skeletal war-cry / dry undead rasp:
    Vocal-fry modulated glottal pulse + breathy hiss filtered through two
    resonant hollow-throat formants (410 Hz + 1180 Hz) and subtle bone-jaw rattle.
    """
    rng = random.Random(seed)
    i0 = int(t_start * SR)
    length = int(dur * SR)

    # Simple 2-pole biquad resonant bandpass filters for hollow skeletal formants
    def make_bp(fc, q):
        w0 = 2.0 * math.pi * fc / SR
        alpha = math.sin(w0) / (2.0 * q)
        b0 = alpha
        b2 = -alpha
        a0 = 1.0 + alpha
        a1 = -2.0 * math.cos(w0)
        a2 = 1.0 - alpha
        return (b0 / a0, 0.0, b2 / a0, a1 / a0, a2 / a0)

    bp1 = make_bp(410.0, 4.2)   # hollow skull cavity resonance
    bp2 = make_bp(1180.0, 5.5)  # raspy skeletal throat hiss formant
    bp3 = make_bp(2250.0, 4.0)  # dry airy sibilance

    st1 = [0.0, 0.0, 0.0, 0.0]  # x1, x2, y1, y2
    st2 = [0.0, 0.0, 0.0, 0.0]
    st3 = [0.0, 0.0, 0.0, 0.0]

    def run_bq(x, coef, st):
        b0, b1, b2, a1, a2 = coef
        y = b0 * x + b1 * st[0] + b2 * st[1] - a1 * st[2] - a2 * st[3]
        st[1], st[0] = st[0], x
        st[3], st[2] = st[2], y
        return y

    phase = 0.0
    fry_phase = 0.0
    for k in range(length):
        idx = (i0 + k) % N
        u = k / max(1, length - 1)
        # Envelope: sharp snarl attack, sustained rasp, hollow decay
        attack = min(1.0, u / 0.12)
        release = min(1.0, (1.0 - u) / 0.28)
        env = (attack ** 0.7) * (release ** 1.4)

        # Pitch drop + menacing jitter
        f0 = base_f0 + (end_f0 - base_f0) * (u ** 0.85) + 4.5 * math.sin(2.0 * math.pi * 6.5 * u)
        phase += 2.0 * math.pi * f0 / SR
        # Gravelly vocal-fry flutter (~31 Hz)
        fry_phase += 2.0 * math.pi * (31.0 - 7.0 * u) / SR
        fry = 0.45 + 0.55 * max(0.0, math.sin(fry_phase))

        # Saw-like glottal pulse + dry breath noise
        saw = ((phase / math.pi) % 2.0) - 1.0
        pulse = math.tanh(2.4 * saw) * fry
        breath = rng.uniform(-1.0, 1.0) * (0.45 + 0.55 * fry)

        exc = 0.62 * pulse + 0.58 * breath
        f1 = run_bq(exc, bp1, st1)
        f2 = run_bq(exc, bp2, st2)
        f3 = run_bq(breath, bp3, st3)

        # Soft saturate for gritty undead rasp
        out = math.tanh(2.8 * (1.25 * f1 + 1.05 * f2 + 0.55 * f3))
        buf[idx] += gain * env * out


def generate_wav():
    os.makedirs(AUDIO_DIR, exist_ok=True)
    buf = [0.0] * N

    # 1. Skeletal war-cry snarls (open-jaw roar at start of siege loop + shorter snarl before final bang)
    add_skeletal_warcry(buf, t_start=0.08, dur=0.92, base_f0=86.0, end_f0=56.0, gain=0.46, seed=101)
    add_skeletal_warcry(buf, t_start=1.68, dur=0.72, base_f0=74.0, end_f0=52.0, gain=0.38, seed=202)

    # 2. Rhythmic shield bangs synced to verified `infantry_01_besiege.anim` impact frames:
    #    frame 45 (0.75 s), frame 74 (1.23 s), frame 129 (2.14 s)
    add_shield_bang(buf, t_hit=0.75, gain=0.92, pitch_mul=1.00, seed=11)
    add_shield_bang(buf, t_hit=1.23, gain=0.84, pitch_mul=1.06, seed=22)
    add_shield_bang(buf, t_hit=2.14, gain=1.00, pitch_mul=0.95, seed=33)

    # 3. Subtle dry bone-rattle clacks during arm swings & jaw snaps
    clacks = [
        (0.22, 0.22, 1320.0), (0.29, 0.16, 1680.0), (0.64, 0.20, 1480.0),
        (1.08, 0.18, 1240.0), (1.42, 0.15, 1790.0), (1.96, 0.24, 1380.0),
        (2.44, 0.18, 1560.0), (2.52, 0.13, 1920.0),
    ]
    for ci, (ct, cg, cf) in enumerate(clacks):
        add_bone_clack(buf, ct, gain=cg, freq=cf, seed=500 + ci)

    # 4. Seamless loop crossfade (40 ms edge taper)
    fade = int(0.04 * SR)
    for k in range(fade):
        w = k / fade
        buf[k] *= w
        buf[N - 1 - k] *= w

    # 5. Soft limiter + normalize to -1.5 dBFS peak
    peak = max(abs(x) for x in buf) or 1.0
    scale = 0.84 / peak
    pcm = bytearray()
    for x in buf:
        v = math.tanh(x * scale * 1.15) / math.tanh(1.15)
        s16 = max(-32767, min(32767, int(round(v * 32767.0))))
        pcm += struct.pack("<h", s16)

    for target in (OUT_WAV, FMOD_ASSET_WAV):
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with wave.open(target, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm)
        print(f"[AUDIO] Wrote {target} ({DURATION:.3f}s, {SR} Hz, 16-bit mono)")


if __name__ == "__main__":
    generate_wav()
