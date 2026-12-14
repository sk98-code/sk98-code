"""Procedural sound bed: tanpura-style drone, river ambience, one effect per event (no SFX pack uploaded)."""
import wave
import numpy as np
import film

SR = 48000
T = film.TOTAL
N = int(T * SR) + SR
rng = np.random.default_rng(1)
t = np.arange(N) / SR
mix = np.zeros(N, np.float32)


def lowpass(x, a):
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y


def lp_fast(x, k):
    """Cheap moving-average lowpass."""
    c = np.cumsum(np.concatenate([[0], x]))
    return ((c[k:] - c[:-k]) / k).astype(np.float32)


def add(sig, at, gain=1.0):
    i = int(at * SR)
    j = min(N, i + len(sig))
    if i < N:
        mix[i:j] += sig[:j - i] * gain


def env(n, a=0.005, d=0.3):
    tt = np.arange(n) / SR
    return np.minimum(tt / a, 1) * np.exp(-tt / d)


# ---- drone: Sa + Pa with slow jiva shimmer, plucked every 2 s ----
for k, (f, g) in enumerate([(110, 0.5), (165, 0.35), (220, 0.3), (110 * 0.5, 0.25)]):
    for start in np.arange(0, T, 2.2):
        n = int(2.6 * SR); tt = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * f * h * tt + h) / h ** 1.3 for h in range(1, 9))
        s *= (1 + 0.3 * np.sin(2 * np.pi * 3.1 * tt)) * env(n, 0.02, 1.6)
        add(s.astype(np.float32), start + k * 0.55, 0.018 * g)

# ---- river ambience for the river shots ----
river_end = sum(sh["dur"] for sh in film.SHOTS[:7])
noise = rng.normal(0, 1, N).astype(np.float32)
water = lp_fast(noise, 30)[:N]
water = np.pad(water, (0, N - len(water)))
swell = 0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * t) * np.sin(2 * np.pi * 0.13 * t + 1)
fade = np.clip((river_end - t) / 0.3, 0, 1)
mix += water * swell * fade * 0.20
# court ambience: soft low murmur afterwards
murmur = lp_fast(rng.normal(0, 1, N).astype(np.float32), 120)[:N]
murmur = np.pad(murmur, (0, N - len(murmur)))
mix += murmur * np.clip((t - river_end) / 0.3, 0, 1) * 0.35


# ---- effects ----
def fx(kind):
    if kind == "whoosh":
        n = int(0.45 * SR); tt = np.arange(n) / SR
        x = rng.normal(0, 1, n).astype(np.float32)
        k = (6 + 40 * (tt / tt[-1]) ** 2).astype(int)
        y = np.array([x[max(0, i - kk):i + 1].mean() for i, kk in zip(range(n), k)], np.float32)
        return y * np.sin(np.pi * tt / tt[-1]) ** 2 * 1.4
    if kind == "hit":
        n = int(0.5 * SR); tt = np.arange(n) / SR
        return (np.sin(2 * np.pi * (70 - 30 * tt) * tt) * env(n, 0.002, 0.18) + rng.normal(0, 1, n) * env(n, 0.001, 0.015) * 0.4).astype(np.float32)
    if kind == "splash":
        n = int(0.7 * SR)
        x = lp_fast(rng.normal(0, 1, n + 8).astype(np.float32), 6)[:n]
        return x * env(n, 0.01, 0.22) * 1.6
    if kind == "sting":
        n = int(1.0 * SR); tt = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * f * (1 - 0.04 * tt) * tt) for f in (311, 330, 466, 622))
        return (s * env(n, 0.003, 0.35) * 0.35).astype(np.float32)
    if kind == "chime":
        n = int(1.6 * SR); tt = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * 880 * r * tt) * env(n, 0.002, 0.9 / r) / r for r in (1, 2.76, 5.4))
        return (s * 0.4).astype(np.float32)
    if kind == "coin":
        n = int(0.5 * SR); tt = np.arange(n) / SR
        s = np.sin(2 * np.pi * 1760 * tt) * env(n, 0.001, 0.12) + np.sin(2 * np.pi * 2637 * tt) * env(n, 0.001, 0.08)
        return (s * 0.35).astype(np.float32)
    if kind == "puff":
        n = int(0.35 * SR); tt = np.arange(n) / SR
        x = lp_fast(rng.normal(0, 1, n + 20).astype(np.float32), 20)[:n]
        return x * np.sin(np.pi * tt / tt[-1]) * 2.0
    if kind == "rumble":
        n = int(2.0 * SR); tt = np.arange(n) / SR
        x = lp_fast(rng.normal(0, 1, n + 200).astype(np.float32), 200)[:n]
        return x * np.sin(np.pi * tt / tt[-1]) * 6.0
    if kind == "chuckle":
        n = int(0.9 * SR); tt = np.arange(n) / SR
        bursts = (np.sin(2 * np.pi * 7 * tt) > 0.3).astype(np.float32)
        s = np.sin(2 * np.pi * 140 * tt + 3 * np.sin(2 * np.pi * 7 * tt)) * bursts * env(n, 0.01, 0.5)
        return (s * 0.3).astype(np.float32)
    raise ValueError(kind)


GAIN = dict(whoosh=0.35, hit=0.55, splash=0.35, sting=0.30, chime=0.28, coin=0.30, puff=0.35, rumble=0.45, chuckle=0.35)
for i, sh in enumerate(film.SHOTS):
    if sh["whip_out"]:
        add(fx("whoosh"), sh["t0"] + sh["dur"] - 0.25, GAIN["whoosh"])
    for at, kind in sh["sfx"]:
        if kind == "whoosh":
            continue
        add(fx(kind), sh["t0"] + at, GAIN[kind])

mix = mix[:int(T * SR)]
mix /= max(1e-6, np.abs(mix).max()) / 0.85
fade = np.minimum(1, np.arange(len(mix)) / (0.05 * SR)) * np.minimum(1, (len(mix) - np.arange(len(mix))) / (0.6 * SR))
mix *= fade
pcm = (mix * 32767).astype(np.int16)
with wave.open("out/audio.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("audio", len(mix) / SR, "s")
