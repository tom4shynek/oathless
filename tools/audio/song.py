"""A finished song (wav) as the game plays it: OGG, with the silence before its first note and after its last cut off.
Run: Blender -b --factory-startup --python tools/audio/song.py -- /abs/song.wav home   -> assets/audio/music/home.ogg; then re-import."""
import os, sys
import aud
import numpy as np

src, name = sys.argv[sys.argv.index("--") + 1:][:2]
out = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets/audio/music")
os.makedirs(out, exist_ok=True)
s = aud.Sound(src)
rate, channels = int(s.specs[0]), int(s.specs[1])
heard = np.abs(s.data()).max(axis=1) > 0.0007
a = max(0, int(np.argmax(heard)) - int(rate * 0.05)) / rate
b = (len(heard) - int(np.argmax(heard[::-1]))) / rate
path = os.path.join(out, name + ".ogg")
s.limit(a, b).fadeout(b - a - 1.0, 1.0).write(path, rate, channels, aud.FORMAT_S16, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 160000)
print("SONG %.2f to %.2f s, %.1f MB" % (a, b, os.path.getsize(path) / 1e6))
