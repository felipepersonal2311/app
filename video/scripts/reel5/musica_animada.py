# trilha lo-fi instrumental sintetizada (sem samples externos)
import numpy as np, wave, sys
SR = 44100; BPM = 104; BEAT = 60 / BPM; BAR = 4 * BEAT
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 60
N = int(SR * DUR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
def add(sig, t, pan=0.0, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i >= N: return
    L[i:j] += sig[:j - i] * g * (1 - pan) ; R[i:j] += sig[:j - i] * g * (1 + pan)
def env(n, a, d):
    t = np.arange(n) / SR; e = np.exp(-t / d); k = int(a * SR)
    if k: e[:k] *= np.linspace(0, 1, k)
    return e
mid = lambda m: 440 * 2 ** ((m - 69) / 12)
def epiano(m, dur):
    n = int(dur * SR); t = np.arange(n) / SR; f = mid(m)
    s = (np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2*f*t)*np.exp(-t/0.4) + 0.12*np.sin(2*np.pi*3*f*t)*np.exp(-t/0.2)
         + 0.05*np.sin(2*np.pi*f*t*7.0)*np.exp(-t/0.05))
    s *= 1 + 0.08*np.sin(2*np.pi*4.5*t)
    return s * env(n, 0.01, 1.6) * np.minimum(1, (dur - t) / 0.08 + 1e-9).clip(0, 1)
def kick():
    n = int(0.45*SR); t = np.arange(n)/SR; f = 45 + 80*np.exp(-t/0.04)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * env(n, 0.002, 0.16)
def snare():
    n = int(0.3*SR); t = np.arange(n)/SR
    nz = rng.standard_normal(n); nz = np.convolve(nz, np.ones(4)/4, 'same') - np.convolve(nz, np.ones(40)/40, 'same')
    return (0.6*nz*env(n, 0.001, 0.07) + 0.5*np.sin(2*np.pi*185*t)*env(n, 0.001, 0.05))
def hat(d=0.035):
    n = int(0.12*SR); nz = rng.standard_normal(n); nz = nz - np.convolve(nz, np.ones(6)/6, 'same')
    return nz * env(n, 0.0005, d)
def bass(m, dur):
    n = int(dur*SR); t = np.arange(n)/SR; f = mid(m)
    s = np.sin(2*np.pi*f*t) + 0.15*np.sin(2*np.pi*2*f*t)
    return s * env(n, 0.01, 1.2) * np.clip((dur - t)/0.05, 0, 1)
# Am9 - Fmaj7 - Cmaj7 - G6
CH = [([57, 60, 64, 67, 71], 45), ([53, 57, 60, 64], 41), ([48, 55, 59, 64], 36), ([55, 59, 62, 64], 43)]
nbar = int(DUR / BAR) + 1
for b in range(nbar):
    t0 = b * BAR; notas, raiz = CH[b % 4]
    for k, m in enumerate(notas):
        add(epiano(m, BAR * 0.95), t0 + 0.012 * k + (BEAT * 2.5 if False else 0), pan=(k - 2) * 0.12, g=0.16)
    add(epiano(notas[-1] + 12, BEAT * 1.2), t0 + BEAT * 2.5, pan=0.3, g=0.06)
    add(bass(raiz, BEAT * 1.6), t0, g=0.42); add(bass(raiz, BEAT * 0.9), t0 + BEAT * 2.5, g=0.32)
    for s in range(8):
        tt = t0 + s * BEAT / 2 + 0  # swing
        add(hat(0.03 if s % 2 else 0.045), tt, pan=0.25, g=0.10 if s % 2 else 0.14)
    for bt in range(4): add(kick(), t0 + BEAT * bt, g=0.7)
    add(snare(), t0 + BEAT, g=0.38); add(snare(), t0 + BEAT * 3, g=0.38)
    for s16 in range(16):  # pluck arpejado em semicolcheias
        m = notas[[0, 2, 1, 3, 2, 4 % len(notas), 1, 3][s16 % 8] % len(notas)] + 12
        n = int(BEAT / 4 * SR); tt_ = np.arange(n) / SR
        pl = (np.sin(2*np.pi*mid(m)*tt_) + 0.3*np.sin(2*np.pi*2*mid(m)*tt_)) * np.exp(-tt_/0.09)
        add(pl, t0 + s16 * BEAT / 4, pan=0.35 if s16 % 2 else -0.35, g=0.07)
# chiado de vinil leve + low-pass suave
cr = rng.standard_normal(N) * 0.004; pops = rng.random(N) < 3e-5; cr[pops] += rng.standard_normal(pops.sum()) * 0.15
L += cr; R += cr
def lp(x, a=0.35):
    y = np.empty_like(x); acc = 0.0
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)
try:
    L, R = lp(L), lp(R)
except Exception: pass
st = np.stack([L, R], 1)
fade = np.ones(N); k = int(1.5*SR); fade[:k] = np.linspace(0, 1, k); fade[-k:] = np.linspace(1, 0, k)
st *= fade[:, None]; st /= np.abs(st).max() / 0.8
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype('<i2').tobytes())
