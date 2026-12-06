"""Bande-son entièrement synthétisée (aucun fichier tiers) → render/<film>/audio.wav
Calée sur les images de build_scene.py (30 i/s), étirée à la durée du film. FILM=<id> python3 scripts/make_audio.py"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film  # noqa: E402

CFG = film.load()
SR, DUR, FPS = 48000, float(CFG["duree"]), film.FPS
OUT = film.paths(CFG["id"])["audio"]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
mix = np.zeros(int(SR * DUR))
rng = np.random.default_rng(3)


def t(n):
    return np.arange(n) / SR


def env(n, a=0.005, r=None):
    e = np.ones(n)
    na = max(1, int(a * SR))
    e[:na] = np.linspace(0, 1, na)
    r = r or n / SR
    return e * np.exp(-t(n) / (r / 4))


def add(sig, at, gain=1.0):
    i = int(at * SR)
    j = min(len(mix), i + len(sig))
    mix[i:j] += sig[: j - i] * gain


def tone(freq, dur, kind="sine", a=0.005):
    n = int(dur * SR)
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(freq, n) if np.ndim(freq) else np.full(n, freq)) / SR
    s = np.sin(ph) if kind == "sine" else np.sign(np.sin(ph)) * 0.5
    return s * env(n, a, dur)


MUS = {"tonalite": 0, "tempo": 120, **CFG.get("musique", {})}  # identité sonore du film (JSON : musique.tonalite / tempo)


def note(midi):
    return 440 * 2 ** ((midi + MUS["tonalite"] - 69) / 12)


f = lambda frame: (film.T(frame, CFG) - 1) / FPS  # image de l'animation de base → secondes du film

# --- musique de fond : 120 bpm, Do-La m-Fa-Sol, arpèges doux + kick/hat légers
beat = 60 / MUS["tempo"]
chords = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]
for b in range(int(DUR / beat)):
    tb = b * beat
    ch = chords[(b // 4) % 4]
    if tb < f(300):  # coupe pour laisser la place à l'accord final
        add(tone(note(ch[b % 3] + 12), 0.45, a=0.01), tb, 0.06)
        add(tone(note(ch[b % 3] + 19), 0.3, a=0.01), tb + beat / 2, 0.03)
        if b % 4 == 0:
            add(tone(note(ch[0] - 12), 1.9, a=0.02), tb, 0.08)
        kick_n = int(0.18 * SR)
        add(np.sin(2 * np.pi * np.cumsum(np.linspace(140, 45, kick_n)) / SR) * env(kick_n, 0.002, 0.18), tb, 0.18)
        hat = rng.standard_normal(int(0.04 * SR))
        hat = np.diff(hat, prepend=0) * env(len(hat), 0.001, 0.04)
        add(hat, tb + beat / 2, 0.025)

# --- « whoosh » à chaque coupe (bruit filtré qui monte puis retombe)
def whoosh(dur=0.32):
    n = int(dur * SR)
    noise = rng.standard_normal(n)
    out, y, amp = np.zeros(n), 0.0, np.sin(np.linspace(0, np.pi, n)) ** 2
    cut = np.linspace(0.02, 0.25, n)  # filtre passe-bas qui s'ouvre
    for k in range(n):
        y += cut[k] * (noise[k] - y)
        out[k] = y
    return out * amp


for fr in (46, 121, 166, 256, 301):
    add(whoosh(), f(fr) - 0.16, 0.22)

# --- robot : bips perplexes (plans 1-2)
for fr, a, b in ((10, 82, 77), (32, 79, 74), (58, 84, 76), (88, 77, 81), (108, 80, 73)):
    add(tone(note(a), 0.07, "square"), f(fr), 0.07)
    add(tone(note(b), 0.09, "square"), f(fr) + 0.08, 0.07)

# --- claquement de doigts (image 143)
snap = rng.standard_normal(int(0.05 * SR))
snap = np.diff(np.diff(snap, prepend=0), prepend=0) * env(len(snap), 0.0005, 0.05)
add(snap, f(143), 0.35)
add(tone(note(96), 0.25, a=0.001), f(143), 0.05)

# --- « pop » de chaque bocal qui se range (gamme montante)
scale = [72, 74, 76, 79, 81, 84, 86, 88, 91, 93, 96, 98]
for n in range(12):
    land = f(170 + n * 6 + 12)
    pop = tone(np.linspace(note(scale[n]) * 1.6, note(scale[n]), int(0.12 * SR)), 0.12, a=0.001)
    add(pop, land, 0.16)

# --- compris ! (✓ image 262) + sauts + bocal sur la tête + clin d'œil
add(tone(note(84), 0.12, "square"), f(262), 0.07)
add(tone(note(91), 0.25, "square"), f(262) + 0.12, 0.07)
for fr in (266, 286):
    add(tone(np.linspace(300, 900, int(0.22 * SR)), 0.22), f(fr), 0.12)
add(tone(np.linspace(900, 500, int(0.1 * SR)), 0.1, a=0.001), f(302), 0.15)
for k, m in enumerate((96, 100, 103)):
    add(tone(note(m), 0.6, a=0.001), f(327) + k * 0.05, 0.05)

# --- accord final
for m in (48, 60, 64, 67, 72):
    add(tone(note(m), 2.2, a=0.03), f(330), 0.09)

mix = np.tanh(mix * 1.2) * 0.8
fade = int(0.4 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)
pcm = (np.stack([mix, mix], 1) * 32767).astype("<i2")
with wave.open(OUT, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("AUDIO OK", OUT, f"{DUR}s", "crête", round(float(np.abs(mix).max()), 3))
