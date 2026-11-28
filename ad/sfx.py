"""Sound design for the ad (no music): heartbeat, whooshes, snaps, impacts, riser, shimmer.
Writes sfx.wav and beats.js (heartbeat times shared with the visuals)."""
import json, os
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
DUR = 35.4
N = int(SR * DUR)
rng = np.random.default_rng(7)
out = np.zeros((N, 2))
tl = json.load(open(os.path.join(HERE, 'timeline.json')))


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, 'low', fs=SR, output='sos'), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, 'high', fs=SR, output='sos'), x)


def add(t0, sig, pan=0.0, gain=1.0):
    i = int(t0 * SR)
    if i < 0:
        sig = sig[-i:]; i = 0
    if i >= N:
        return
    sig = sig[: N - i] * gain
    out[i:i + len(sig), 0] += sig * (1 - pan) ** 0.5
    out[i:i + len(sig), 1] += sig * (1 + pan) ** 0.5


def tau(d):
    return np.arange(int(d * SR)) / SR


def thump(amp, f=52):
    T = tau(0.45)
    s = np.sin(2 * np.pi * f * T * (1 - 0.35 * T)) * np.exp(-T * 14)
    s += 0.25 * lp(rng.standard_normal(len(T)), 300) * np.exp(-T * 60)
    return amp * s


def heartbeat(t0, amp):
    add(t0, thump(amp))
    add(t0 + 0.17, thump(amp * 0.65, 46))


def whoosh(t0, d=0.42, amp=0.35):
    T = tau(d)
    n = rng.standard_normal(len(T))
    env = np.sin(np.pi * T / d) ** 2
    lo = bp(n, 300, 1800) * env
    hi = bp(n, 1800, 6000) * env * np.linspace(0.2, 1, len(T))
    s = lo + 0.5 * hi
    add(t0 - d * 0.5, s / np.abs(s).max() * amp, pan=float(rng.uniform(-.5, .5)))


def snap(t0, amp=0.5):
    T = tau(0.9)
    crack = hp(rng.standard_normal(len(T)), 1500) * np.exp(-T * 45)
    glass = sum(np.sin(2 * np.pi * f * T) * np.exp(-T * k) for f, k in [(2150, 22), (3370, 28), (4710, 35), (6200, 40)])
    s = 0.7 * crack + 0.18 * glass
    th = thump(0.9, 70)
    s[: len(th)] += th
    add(t0, s / np.abs(s).max() * amp, pan=float(rng.uniform(-.4, .4)))


def impact(t0, amp=0.9, f=42, d=3.0):
    T = tau(d)
    s = np.sin(2 * np.pi * f * T * (1 - 0.12 * T)) * np.exp(-T * 2.2)
    s += 0.6 * lp(rng.standard_normal(len(T)), 600) * np.exp(-T * 5)
    s += 0.25 * hp(rng.standard_normal(len(T)), 3000) * np.exp(-T * 18)
    add(t0, s / np.abs(s).max() * amp)


def soft_hit(t0, amp=0.25):
    T = tau(1.2)
    s = np.sin(2 * np.pi * 60 * T) * np.exp(-T * 6) + 0.3 * lp(rng.standard_normal(len(T)), 400) * np.exp(-T * 10)
    add(t0, s / np.abs(s).max() * amp)


def riser(t0, t1, amp=0.45):
    d = t1 - t0
    T = tau(d)
    k = T / d
    n = rng.standard_normal(len(T))
    # sweep by crossfading a bank of bands
    bands = [(200, 600), (500, 1400), (1200, 3200), (3000, 8000)]
    s = np.zeros(len(T))
    for j, (lo, hi) in enumerate(bands):
        c = j / (len(bands) - 1)
        w = np.clip(1 - np.abs(k - c) * 2.2, 0, 1)
        s += bp(n, lo, hi) * w
    s = s / np.abs(s).max() * (k ** 2.2)
    sub = np.sin(2 * np.pi * np.cumsum(40 + 50 * k) / SR) * k ** 2 * 0.6
    add(t0, (s + sub) * amp)


def shimmer(t0, amp=0.3):
    T = tau(5.0)
    s = hp(rng.standard_normal(len(T)), 5000) * np.exp(-T * 0.9)
    s += 0.4 * bp(rng.standard_normal(len(T)), 1500, 4000) * np.exp(-T * 1.6)
    add(t0, s / np.abs(s).max() * amp)


# ---------------- heartbeat schedule ----------------
beats = []
b = 0.35
while b < 15.2:  # steady, fading as lights go out
    beats.append([round(b, 3), round(1.0 - 0.55 * b / 15.2, 3)]); b += 0.86
for b, a in [(15.75, .45), (16.85, .4), (18.15, .32)]:  # slowing... then flatline
    beats.append([b, a])
b = tl['burst'] + 0.75
while b < 35.0:  # calm, strong, alive
    beats.append([round(b, 3), 0.9]); b += 0.95
for b, a in beats:
    heartbeat(b, 0.55 * a)

# ---------------- events ----------------
for it in tl['items']:
    whoosh(it['s'] - 0.05, amp=0.28)
    snap(it['snap'], 0.55)
whoosh(15.45, d=0.8, amp=0.3)
for w in tl['v1'] + tl['v2'][:-1]:
    soft_hit(w, 0.22)
impact(tl['v2'][-1], 1.0, 38, 3.5)  # ضنكا
whoosh(19.2, d=0.6, amp=0.2)
riser(25.8, tl['burst'], 0.5)
impact(tl['burst'], 1.0, 45, 4.0)
shimmer(tl['burst'], 0.32)
for i in range(8):
    T = tau(0.8)
    f = 2400 + 180 * i
    add(tl['burst'] + 0.2 + 0.11 * i, np.sin(2 * np.pi * f * T) * np.exp(-T * 9) * 0.05, pan=(i - 3.5) / 5)
soft_hit(31.4, 0.3)

# ambience: dark wind, then warm air
amb = lp(np.cumsum(rng.standard_normal(N)) * 0.02, 400)
amb = amb - lp(amb, 30)
t = np.arange(N) / SR
envA = np.clip(t / 2, 0, 1) * (0.5 + 0.5 * np.clip((t - 10) / 6, 0, 1)) * (1 - np.clip((t - tl['burst']) / 0.3, 0, 1))
air = bp(rng.standard_normal(N), 800, 5000) * 0.015 * np.clip((t - tl['burst']) / 1.5, 0, 1)
amb = amb / np.abs(amb).max() * 0.08 * envA + air
out[:, 0] += amb; out[:, 1] += amb

# reverb
ir_t = tau(1.8)
ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.45)
ir /= np.sqrt((ir ** 2).sum())
for c in range(2):
    wet = fftconvolve(out[:, c], ir)[:N]
    out[:, c] = out[:, c] + 0.35 * wet
fade = np.clip((DUR - 0.1 - t) / 0.8, 0, 1)
out *= fade[:, None]
out /= np.abs(out).max() / 0.9
wavfile.write(os.path.join(HERE, 'sfx.wav'), SR, (out * 32767).astype(np.int16))
open(os.path.join(HERE, 'beats.js'), 'w').write('window.BEATS=' + json.dumps(beats) + ';\n')
print('beats', len(beats))
