"""The small signs of the menus and the screen (a page, a new level, a quest), made from sine waves and noise: no recordings.
Writes tools/audio/raw/signs/<id>_<n>_t1.wav; tools/audio/prepare.py takes them from there.
Run: python3 tools/audio/signs.py"""
import os
import wave
import numpy as np

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw/signs")
rng = np.random.default_rng(5)
D, E, F, G, A, C = 293.66, 329.63, 349.23, 392.0, 440.0, 523.25  # the game sounds in D minor


def t(secs):
    return np.arange(int(secs * RATE)) / RATE


def pluck(freq, secs, bright=0.5):
    """A harp string: harmonics that die the sooner the higher they are."""
    x = t(secs)
    s = sum(bright ** (k - 1) / k * np.sin(2 * np.pi * freq * k * (1 + 0.0004 * k * k) * x) * np.exp(-x * (2.2 + 1.7 * k)) for k in range(1, 8))
    return s * np.minimum(x / 0.004, 1.0)


def bell(freq, secs):
    x = t(secs)
    return sum(a * np.sin(2 * np.pi * freq * r * x) * np.exp(-x * d) for r, a, d in ((1, 1, 3), (2.0, 0.5, 4.5), (2.76, 0.3, 7), (5.4, 0.14, 11))) * np.minimum(x / 0.003, 1)


def breath(secs, low, high, rise=0.3):
    """Noise between two frequencies, swelling and going: paper, leather."""
    n = int(secs * RATE)
    f = np.fft.rfft(rng.standard_normal(n))
    hz = np.fft.rfftfreq(n, 1 / RATE)
    f *= np.exp(-(((np.log(hz + 1) - np.log((low * high) ** 0.5)) / (np.log(high / low) / 2)) ** 2))
    s = np.fft.irfft(f, n)
    x = np.linspace(0, 1, n)
    return s / np.abs(s).max() * np.where(x < rise, (x / rise) ** 1.5, ((1 - x) / (1 - rise)) ** 2)


def knock(freq, secs=0.12):
    x = t(secs)
    return np.sin(2 * np.pi * freq * x * (1 - 0.6 * x)) * np.exp(-x * 45) + 0.25 * breath(secs, 900, 4000, 0.02) * np.exp(-x * 60)


def rustle(k):
    """A small thing slipped into a cloth bag: two or three soft brushes, no note in it."""
    own = np.random.default_rng(100 + k)
    return mix(*[(i * own.uniform(0.045, 0.08), breath(own.uniform(0.1, 0.16), own.uniform(450, 700), own.uniform(2600, 3800), own.uniform(0.25, 0.45)),
                  own.uniform(0.55, 1.0) * 0.8 ** i) for i in range(2 + k % 2)])


def mix(*parts):
    """[(start, sound, loudness)] over each other."""
    n = max(int(at * RATE) + len(s) for at, s, _ in parts)
    out = np.zeros(n)
    for at, s, loud in parts:
        i = int(at * RATE)
        out[i:i + len(s)] += s * loud
    return out


def harp(notes, gap, secs, bright=0.5):
    return mix(*[(i * gap, pluck(f, secs, bright), 1.0) for i, f in enumerate(notes)])


SIGNS = {
    "ui_open": [mix((0, breath(0.34, 700, 5000), 1), (0.05, knock(180), 0.5))],
    "ui_close": [mix((0, breath(0.22, 600, 3500, 0.2), 0.8), (0.12, knock(150), 0.8))],
    "ui_refused": [mix((0, knock(170), 1), (0.11, knock(140), 1))],
    "pickup": [rustle(k) for k in range(5)],
    "heal": [mix((0, pluck(A, 0.9, 0.25), 1), (0.12, pluck(D * 2, 0.9, 0.25), 1))],
    "skill_ready": [bell(D * 4, 0.45)],
    "level_up": [mix((0, harp([D, F, A, D * 2, F * 2, A * 2], 0.09, 1.9), 1), (0.5, bell(D * 2, 1.9), 0.4))],
    "talent": [mix((0, harp([A, D * 2, E * 2], 0.07, 1.1), 1))],
    "quest_new": [harp([D, A], 0.16, 1.3)],
    "quest_step": [mix((0, pluck(A, 0.8, 0.35), 1), (0, bell(A * 2, 0.6), 0.2))],
    "quest_done": [mix((0, harp([D, A, D * 2, F * 2], 0.14, 1.8), 1), (0.42, pluck(A * 2, 1.8), 0.8))],
    "discover": [mix((0, pluck(D / 2, 2.2), 1), (0.05, pluck(A / 2, 2.2), 0.9), (0.22, pluck(E, 2.0), 0.8), (0.4, pluck(A, 2.0), 0.7))],
    "collection_done": [mix(*[(i * 0.12, bell(f, 1.8), 0.8) for i, f in enumerate([D * 2, A * 2, C * 2, D * 4])])],
    "recipe_new": [mix((0, breath(0.28, 1800, 7000), 0.5), (0.24, pluck(D * 2, 0.9), 1))],
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, takes in SIGNS.items():
        for i, s in enumerate(takes):
            s = np.concatenate([s, np.zeros(200)]) / np.abs(s).max() * 0.8
            with wave.open(os.path.join(OUT, "%s_%d_t1.wav" % (name, i + 1)), "wb") as w:
                w.setparams((1, 2, RATE, 0, "NONE", ""))
                w.writeframes((s * 32767).astype("<i2").tobytes())
    print(len(SIGNS), "signs")
