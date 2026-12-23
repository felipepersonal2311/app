# batida de treino sintetizada (sem samples externos): 808, kick, clap, hats com rolls, pluck escuro em menor.
# Uso: python3 batida.py saida.wav duracao [t_cta]
import numpy as np, wave, sys
SR = 44100; BPM = 140; BEAT = 60 / BPM; BAR = 4 * BEAT
OUT, DUR = sys.argv[1], float(sys.argv[2]); CTA = float(sys.argv[3]) if len(sys.argv) > 3 else DUR
N = int(SR * (DUR + 1)); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)
def add(sig, t, pan=0.0, g=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i >= N or j <= i: return
    L[i:j] += sig[:j - i] * g * (1 - pan); R[i:j] += sig[:j - i] * g * (1 + pan)
def env(n, a, d):
    t = np.arange(n) / SR; e = np.exp(-t / d); k = int(a * SR)
    if k: e[:k] *= np.linspace(0, 1, k)
    return e
mid = lambda m: 440 * 2 ** ((m - 69) / 12)
def kick():
    n = int(0.35 * SR); t = np.arange(n) / SR; f = 48 + 140 * np.exp(-t / 0.025)
    return np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.12))
def clap():
    n = int(0.35 * SR); nz = rng.standard_normal(n); nz = nz - np.convolve(nz, np.ones(8) / 8, 'same')
    e = np.zeros(n)
    for o in (0, 0.011, 0.022): k = int(o * SR); e[k:] += env(n - k, 0.0005, 0.012 if o < 0.02 else 0.11)
    return 0.55 * nz * e
def hat(d=0.03):
    n = int(0.1 * SR); nz = rng.standard_normal(n); nz = nz - np.convolve(nz, np.ones(3) / 3, 'same')
    return 0.25 * nz * env(n, 0.0005, d)
def b808(m, dur, glide_to=None):
    n = int(dur * SR); t = np.arange(n) / SR; f = np.full(n, mid(m))
    if glide_to is not None: f = mid(m) + (mid(glide_to) - mid(m)) * np.clip((t - dur * 0.6) / (dur * 0.25), 0, 1)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return np.tanh(1.8 * s) * env(n, 0.003, 0.9) * np.clip((dur - t) / 0.03, 0, 1)
def pluck(m, dur=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; f = mid(m)
    s = sum(np.sign(np.sin(2 * np.pi * f * (1 + dt) * t)) * g for dt, g in ((0, 1), (0.006, 0.6), (-0.006, 0.6)))
    s = np.convolve(s, np.ones(6) / 6, 'same')
    return 0.12 * s * env(n, 0.002, 0.18)
def riser(dur):
    n = int(dur * SR); t = np.arange(n) / SR; nz = rng.standard_normal(n)
    nz = nz - np.convolve(nz, np.ones(30) / 30, 'same')
    return 0.25 * nz * (t / dur) ** 2
def impacto():
    n = int(1.2 * SR); t = np.arange(n) / SR; f = 38 + 60 * np.exp(-t / 0.05)
    nz = rng.standard_normal(n); nz = np.convolve(nz, np.ones(20) / 20, 'same')
    return 0.9 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.35) + 0.4 * nz * env(n, 0.001, 0.08)

# progressão em Fá menor: Fm - Db - Ab - Eb (raízes do 808)
RAIZ = [29, 25, 32, 27]
MEL = [[65, 68, 72, 68, 70, 68, 65, 63], [61, 65, 68, 65, 70, 68, 65, 61], [68, 72, 75, 72, 70, 68, 72, 68], [63, 67, 70, 67, 70, 68, 67, 63]]
add(impacto(), 0.0, g=0.8)
nb = int(DUR / BAR) + 1
for b in range(nb):
    t0 = b * BAR; r = RAIZ[b % 4]
    fim_cta = t0 >= CTA - 0.01
    for k in (0, 2.5):          # kick trap: 1 e "e do 3"
        add(kick(), t0 + k * BEAT, g=0.9)
    if b % 2 == 1: add(kick(), t0 + 3.5 * BEAT, g=0.6)
    add(clap(), t0 + 2 * BEAT, g=0.7)
    for i in range(8):          # hats em colcheia, roll em semicolcheias no último tempo a cada 2 compassos
        add(hat(), t0 + i * BEAT / 2, pan=0.15, g=0.8 if i % 2 == 0 else 0.5)
    if b % 2 == 1:
        for i in range(6): add(hat(0.015), t0 + 3 * BEAT + i * BEAT / 6, pan=0.15, g=0.45)
    add(b808(r, BAR * 0.62, glide_to=r + 3 if b % 4 == 3 else None), t0, g=0.55)
    add(b808(r, BAR * 0.3), t0 + 2.5 * BEAT, g=0.45)
    for i, m in enumerate(MEL[b % 4]):
        add(pluck(m), t0 + i * BEAT / 2, pan=(-0.3 if i % 2 else 0.3), g=0.9)
if CTA < DUR: add(riser(1.2), CTA - 1.2, g=0.7); add(impacto(), CTA, g=0.5)
mx = np.stack([L, R], 1)[:int(DUR * SR)]
fade = int(0.8 * SR); mx[-fade:] *= np.linspace(1, 0, fade)[:, None]
mx = np.tanh(1.2 * mx / np.abs(mx).max()) * 0.85
with wave.open(OUT, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mx * 32767).astype("<i2").tobytes())
print("ok")
