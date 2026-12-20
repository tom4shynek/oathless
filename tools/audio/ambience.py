"""The sounds of Wildwood, made from noise and sine waves (no recordings): birdsong over
a soft wind, the wind in high pines, a brook, rain, thunder, a burst of wings, crows.
Loops are filtered in the frequency domain, so they join seamlessly.

Run with Blender's Python (it has numpy):
  $(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1) tools/audio/ambience.py [only=brook,rain]
Writes assets/audio/*.wav (16-bit, 32 kHz); re-import in Godot afterwards.
"""
import os
import sys
import wave

import numpy as np

RATE = 32000
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "audio")
rng = np.random.default_rng(1919)


def band_noise(seconds, low, high, tilt=0.0, channels=1):
    """Noise between low and high Hz (soft edges), periodic over its length. tilt < 0 = darker."""
    n = int(seconds * RATE)
    out = []
    for _ in range(channels):
        spec = np.fft.rfft(rng.standard_normal(n))
        f = np.fft.rfftfreq(n, 1.0 / RATE)
        gain = 1.0 / (1.0 + (low / np.maximum(f, 1.0)) ** 4) / (1.0 + (f / high) ** 4)
        gain *= np.maximum(f, 20.0) ** tilt
        x = np.fft.irfft(spec * gain, n)
        out.append(x / (np.abs(x).max() + 1e-9))
    return np.array(out)


def slow_wave(seconds, cycles, depth, phase=0.0):
    """A slow swell that repeats a whole number of times over the loop."""
    t = np.arange(int(seconds * RATE)) / RATE
    return 1.0 - depth * 0.5 * (1.0 + np.sin(2 * np.pi * cycles * t / seconds + phase))


def add_at(buf, sound, start):
    """Adds `sound` (channels, n) at sample `start`, wrapping round the end of the loop."""
    n = buf.shape[1]
    idx = (np.arange(sound.shape[1]) + start) % n
    for c in range(buf.shape[0]):
        np.add.at(buf[c], idx, sound[min(c, sound.shape[0] - 1)])


def chirp(f0, f1, dur, harm=0.25, shape=2.0):
    t = np.arange(int(dur * RATE)) / RATE
    k = t / dur
    f = f0 + (f1 - f0) * k ** shape if shape > 0 else f0 * (f1 / f0) ** k
    ph = 2 * np.pi * np.cumsum(f) / RATE
    env = np.sin(np.pi * k) ** 1.5
    return (np.sin(ph) + harm * np.sin(2 * ph)) * env


def trill(f, dur, rate, width):
    t = np.arange(int(dur * RATE)) / RATE
    ph = 2 * np.pi * np.cumsum(f + width * np.sin(2 * np.pi * rate * t)) / RATE
    env = np.minimum(1.0, t / 0.03) * np.minimum(1.0, (dur - t) / 0.08)
    am = 0.55 + 0.45 * np.sin(2 * np.pi * rate * t)
    return np.sin(ph) * env * am


def song(kind):
    """One phrase of a made-up bird of the given kind."""
    parts = []
    if kind == "warbler":
        base = rng.uniform(3200, 4200)
        for i in range(rng.integers(4, 8)):
            parts.append(chirp(base * rng.uniform(0.9, 1.15), base * rng.uniform(1.2, 1.5), rng.uniform(0.05, 0.09)))
            parts.append(np.zeros(int(RATE * rng.uniform(0.03, 0.06))))
        parts.append(trill(base * 0.8, rng.uniform(0.4, 0.7), rng.uniform(26, 34), 300))
    elif kind == "thrush":
        for i in range(rng.integers(2, 4)):
            f = rng.uniform(1800, 2800)
            parts.append(chirp(f, f * rng.uniform(0.7, 1.4), rng.uniform(0.12, 0.25), 0.35, -1))
            parts.append(np.zeros(int(RATE * rng.uniform(0.05, 0.12))))
            parts.append(chirp(f * 1.3, f * 1.1, rng.uniform(0.08, 0.14), 0.3))
            parts.append(np.zeros(int(RATE * rng.uniform(0.25, 0.4))))
    elif kind == "tit":
        f = rng.uniform(4500, 5600)
        for i in range(rng.integers(3, 6)):
            parts.append(chirp(f, f * 0.95, 0.09, 0.1))
            parts.append(np.zeros(int(RATE * 0.05)))
            parts.append(chirp(f * 0.72, f * 0.7, 0.11, 0.1))
            parts.append(np.zeros(int(RATE * 0.09)))
    elif kind == "dove":
        for i in range(rng.integers(2, 4)):
            for d, f in ((0.35, 520), (0.5, 470), (0.3, 500)):
                t = np.arange(int(d * RATE)) / RATE
                env = np.sin(np.pi * t / d) ** 2
                parts.append((np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * env * 0.9)
                parts.append(np.zeros(int(RATE * 0.06)))
            parts.append(np.zeros(int(RATE * 0.5)))
    elif kind == "woodpecker":
        t = np.arange(int(0.012 * RATE)) / RATE
        knock = np.sin(2 * np.pi * 900 * t) * np.exp(-t * 400)
        for i in range(rng.integers(14, 24)):
            parts.append(knock)
            parts.append(np.zeros(int(RATE * 0.045)))
    return np.concatenate(parts)


def place(buf, sound, start, gain, pan, far):
    """A call at a distance: quieter, duller (far 0 .. 1) and with a little echo of the wood."""
    if far > 0:
        spec = np.fft.rfft(sound)
        f = np.fft.rfftfreq(len(sound), 1.0 / RATE)
        sound = np.fft.irfft(spec / (1.0 + (f / (9000 - 6000 * far)) ** 2), len(sound))
    tail = np.zeros(len(sound) + int(RATE * 0.5))
    tail[:len(sound)] += sound
    for d, g in ((0.07, 0.35), (0.13, 0.22), (0.23, 0.13), (0.37, 0.07)):
        o = int(d * RATE)
        tail[o:o + len(sound)] += sound * g * (0.4 + far)
    s = np.array([tail * (1.0 - pan) * gain, tail * (1.0 + pan) * gain]) * 0.5
    add_at(buf, s, start)


def forest_day(seconds=48.0):
    """Birds near and far over a soft wind in the leaves."""
    wind = band_noise(seconds, 150, 1600, -0.5, 2) * 0.09
    wind *= slow_wave(seconds, 3, 0.7) * slow_wave(seconds, 7, 0.3, 1.0)
    buf = wind.copy()
    n = buf.shape[1]
    kinds = ["warbler", "thrush", "tit", "woodpecker"]  # the "dove" (three clean tones) sounded like a machine, not a bird
    weights = [0.34, 0.29, 0.28, 0.09]
    t = 0.0
    while t < seconds - 0.5:
        kind = rng.choice(kinds, p=weights)
        far = rng.uniform(0.15, 0.9)
        place(buf, song(kind), int(t * RATE) % n, rng.uniform(0.18, 0.4) * (1.1 - far * 0.7), rng.uniform(-0.8, 0.8), far)
        t += rng.uniform(0.6, 2.4)
    return buf


def wind_high(seconds=40.0):
    """Wind through high pine crowns: a deep breath that swells and falls."""
    roar = band_noise(seconds, 90, 900, -0.8, 2) * 0.4
    hiss = band_noise(seconds, 800, 5000, -0.3, 2) * 0.08
    return (roar + hiss) * slow_wave(seconds, 4, 0.75) * slow_wave(seconds, 9, 0.35, 2.0)


def brook(seconds=24.0):
    """Water over stones: a bright rush and many small bubbles."""
    rush = band_noise(seconds, 300, 4500, -0.4, 1) * 0.28
    rush *= slow_wave(seconds, 11, 0.25)
    buf = rush.copy()
    for i in range(int(seconds * 55)):
        d = rng.uniform(0.012, 0.04)
        t = np.arange(int(d * RATE)) / RATE
        f0 = rng.uniform(350, 1500)
        f = f0 * (1.0 + 1.8 * t / d)
        bub = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.exp(-t * rng.uniform(60, 140)) * rng.uniform(0.05, 0.2)
        add_at(buf, bub[None, :], int(rng.uniform(0, seconds) * RATE))
    return buf


def rain(seconds=24.0):
    """Steady rain on leaves, a drop here and there close by."""
    hiss = band_noise(seconds, 600, 9000, -0.2, 2) * 0.32
    patter = band_noise(seconds, 2000, 7000, 0.0, 2)
    patter *= (rng.random(patter.shape) < 0.002) * 3.0
    buf = hiss * slow_wave(seconds, 5, 0.2) + patter * 0.05
    for i in range(int(seconds * 22)):
        d = 0.03
        t = np.arange(int(d * RATE)) / RATE
        drop = np.sin(2 * np.pi * rng.uniform(1800, 4000) * t) * np.exp(-t * 160) * rng.uniform(0.04, 0.12)
        c = rng.integers(0, 2)
        s = np.zeros((2, len(drop)))
        s[c] = drop
        add_at(buf, s, int(rng.uniform(0, seconds) * RATE))
    return buf


def thunder(seconds=7.0):
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    rumble = band_noise(seconds, 25, 260, -1.0, 1)[0]
    crack = band_noise(seconds, 300, 4000, 0.0, 1)[0]
    env = np.minimum(1.0, t / 0.05) * np.exp(-t * 0.55) * (0.75 + 0.25 * np.sin(2 * np.pi * 1.3 * t) ** 2)
    out = rumble * env + crack * np.exp(-t * 7.0) * 0.45
    out /= np.abs(out).max()
    out[-int(RATE * 0.5):] *= np.linspace(1, 0, int(RATE * 0.5))
    return out[None, :] * 0.9


def wings(seconds=1.4):
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    flap = band_noise(seconds, 200, 2500, -0.3, 1)[0]
    beat = 0.5 + 0.5 * np.sin(2 * np.pi * (16 - 6 * t) * t) ** 2
    env = np.minimum(1.0, t / 0.02) * np.exp(-t * 2.4)
    out = flap * beat * env
    return (out / np.abs(out).max())[None, :] * 0.7


def crows(seconds=9.0):
    """Two or three crows calling, far apart."""
    buf = np.zeros((1, int(seconds * RATE)))
    for start in (0.3, 0.95, 3.4, 4.0, 4.65, 7.1):
        d = rng.uniform(0.28, 0.4)
        t = np.arange(int(d * RATE)) / RATE
        f = rng.uniform(520, 640) * (1.0 - 0.18 * t / d)
        ph = 2 * np.pi * np.cumsum(f) / RATE
        saw = sum(np.sin(k * ph) / k for k in range(1, 12))
        rough = 1.0 + 0.5 * band_noise(d, 40, 160, 0.0, 1)[0]
        env = np.sin(np.pi * t / d) ** 0.6
        caw = saw * rough * env
        spec = np.fft.rfft(caw)
        fr = np.fft.rfftfreq(len(caw), 1.0 / RATE)
        caw = np.fft.irfft(spec * (np.exp(-((fr - 1300) / 500) ** 2) + 0.5 * np.exp(-((fr - 2600) / 700) ** 2)), len(caw))
        add_at(buf, (caw / np.abs(caw).max() * rng.uniform(0.35, 0.6))[None, :], int(start * RATE))
    return buf


def write(name, data):
    os.makedirs(OUT, exist_ok=True)
    data = np.clip(data / max(1.0, np.abs(data).max()), -1.0, 1.0)
    pcm = (data.T * 32000).astype("<i2")
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(data.shape[0])
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    print("wrote", name, "%.1f s" % (data.shape[1] / RATE), data.shape[0], "ch")


SOUNDS = {"forest_day": forest_day, "wind_high": wind_high, "brook": brook, "rain": rain,
          "thunder": thunder, "wings": wings, "crows": crows}

if __name__ == "__main__":
    only = []
    for a in sys.argv[1:]:
        if a.startswith("only="):
            only = a[5:].split(",")
    for name, make in SOUNDS.items():
        if not only or name in only:
            write(name, make())
