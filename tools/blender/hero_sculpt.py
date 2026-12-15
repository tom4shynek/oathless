"""The hero, sculpted like the creatures (Blender, headless): a bearded wanderer in a quilted
gambeson, leather bracers and belt, tall boots and a worn red cloak with the hood down.

Same skeleton (bone names, places) and animations as hero.py, so the game code stays as it is.
Every piece of clothing is its own mesh (Head, Torso, Belt, Arms, Hands, Legs, Boots, Cloak) that
shares one baked texture set: armour can later replace a piece by hiding it.

Run:
  Blender -b --factory-startup --python tools/blender/hero_sculpt.py -- look=/dir     detailed model, check pictures only
  Blender -b --factory-startup --python tools/blender/hero_sculpt.py -- [look=/dir game]  game model
    -> assets/source_models/hero/wanderer.gltf + wanderer_textures/ (hero/textures is hidden from Godot)
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import hero as H  # noqa: E402
import sculpt as S  # noqa: E402
from creatures import angle, band, eye_mask, grime, hand, mat, mix, rag  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep  # noqa: E402

OUT = os.path.join(C.ROOT, "assets", "source_models", "hero")
h = V(0, -0.012, 1.675)  # middle of the head, at eye height
SKIN, HAIR = rgb("#a8775a"), rgb("#2e1f15")
LINEN, WOOL, TROUSERS = rgb("#7f735d"), rgb("#5c1d16"), rgb("#312c26")
LE0, LE1, LE2 = rgb("#4a3020"), rgb("#2a1b12"), rgb("#6d4a2c")
IRON, BRASS = rgb("#6a6661"), rgb("#8f7440")


def dirt(P, N, col):
    return grime(P, col, 0.4, 3)


def joints(s):
    """Hip, knee, ankle, shoulder, elbow, wrist of one side, from the skeleton."""
    b = {n: (V(*a), V(*c)) for n, a, c, _ in H.BONES}
    n = "L" if s > 0 else "R"
    return (b["thigh." + n][0], b["shin." + n][0], b["foot." + n][0], b["upper_arm." + n][0], b["forearm." + n][0], b["hand." + n][0])


# ------------------------------------------------------------------ head

def head():
    rng = np.random.default_rng(12)
    f = Sdf()
    f.ell(h + V(0, 0.022, 0.045), (0.074, 0.094, 0.083), k=0.03, col=SKIN)
    f.ell(h + V(0, -0.035, 0.055), (0.06, 0.048, 0.05), k=0.04, col=SKIN)
    f.ell(h + V(0, -0.03, -0.035), (0.057, 0.058, 0.078), k=0.04, col=SKIN)
    f.cone(h + V(0.054, 0.005, -0.045), h + V(0.018, -0.066, -0.098), 0.02, 0.017, k=0.035, col=SKIN, sym=True)
    f.ell(h + V(0, -0.078, -0.1), (0.023, 0.016, 0.017), k=0.025, col=SKIN)
    f.ell(h + V(0.045, -0.058, -0.016), (0.021, 0.019, 0.014), k=0.028, col=SKIN, sym=True)
    f.cone(h + V(0.012, -0.086, 0.027), h + V(0.052, -0.066, 0.03), 0.0125, 0.0105, k=0.016, col=SKIN, sym=True)
    f.ell(h + V(0.032, -0.1, 0.006), (0.021, 0.0185, 0.0135), k=0.012, mode="-", sym=True)
    # Nose.
    f.chain([tuple(h + V(0, -0.084, 0.022)), tuple(h + V(0, -0.1, -0.002)), tuple(h + V(0, -0.113, -0.026))], [0.0062, 0.0074, 0.0092], k=0.011, col=SKIN)
    f.ell(h + V(0.0105, -0.099, -0.03), (0.0065, 0.01, 0.0068), k=0.007, col=SKIN, sym=True)
    f.ell(h + V(0.006, -0.107, -0.0385), (0.0035, 0.006, 0.004), k=0.003, mode="-", sym=True)
    # Lids round the eyeballs.
    for z0, z1, r in ((0.0148, 0.0145, 0.0042), (-0.0046, -0.001, 0.0028)):
        f.chain([tuple(h + V(0.0165, -0.079, 0.005)), tuple(h + V(0.03, -0.0862, z0)), tuple(h + V(0.047, -0.073, z1 * 0.5 + 0.003))], [0.003, r, 0.003], k=0.006, col=SKIN * 0.86)
        f.chain([tuple(h + V(-0.0165, -0.079, 0.005)), tuple(h + V(-0.03, -0.0862, z0)), tuple(h + V(-0.047, -0.073, z1 * 0.5 + 0.003))], [0.003, r, 0.003], k=0.006, col=SKIN * 0.86)
    # Mouth.
    lip = rgb("#7a4a3a")
    f.ell(h + V(0, -0.084, -0.06), (0.026, 0.016, 0.02), k=0.02, col=SKIN)
    f.cone(h + V(0, -0.0985, -0.0595), h + V(0.02, -0.088, -0.063), 0.0052, 0.003, k=0.006, col=lip, sym=True)
    f.cone(h + V(0, -0.0965, -0.0705), h + V(0.017, -0.087, -0.0675), 0.006, 0.0035, k=0.006, col=lip, sym=True)
    f.cone(h + V(0, -0.104, -0.065), h + V(0.023, -0.091, -0.0655), 0.0016, 0.0012, k=0.003, mode="-", sym=True)
    # Ears, neck.
    f.ell(h + V(0.077, 0.014, 0.0), (0.0075, 0.018, 0.03), rot(x=-12, z=-18), k=0.01, col=SKIN, sym=True)
    f.ell(h + V(0.084, 0.008, 0.002), (0.005, 0.01, 0.018), rot(x=-12, z=-18), k=0.005, mode="-", sym=True)
    f.chain([tuple(h + V(0, 0.03, -0.05)), (0, 0.02, 1.53), (0, 0.016, 1.42)], [0.056, 0.058, 0.07], k=0.03, col=SKIN)
    f.cone((0.052, 0.025, 1.6), (0.014, -0.04, 1.47), 0.014, 0.012, k=0.02, col=SKIN, sym=True)

    def beardy(q):
        """1 where the beard grows."""
        x = np.abs(q[:, 0])
        line = -0.032 - 0.034 * smoothstep(0.06, 0.018, x) + 0.04 * smoothstep(-0.03, -0.006, q[:, 1])  # cheek line, rising to the ears
        g = smoothstep(line + 0.006, line - 0.008, q[:, 2]) * smoothstep(0.03, 0.005, q[:, 1]) * smoothstep(-0.122, -0.108, q[:, 2])
        lips = (x < 0.026) & (np.abs(q[:, 2] + 0.065) < 0.0115)
        tache = (x < 0.034) & (q[:, 2] < -0.043) & (q[:, 2] > -0.07) & (q[:, 1] < -0.07)
        return np.where(lips, 0, np.maximum(g, tache * 1.0))

    def facep(P, N, col):
        q = P - h
        n = fbm(P, 30, 4, 4)
        col = mix(col, rgb("#b5634a"), eye_mask(q, (0.046, -0.066, -0.022), 0.008, 0.034) * 0.35)
        col = mix(col, rgb("#b5634a"), eye_mask(q, (0.0, -0.114, -0.028), 0.006, 0.02) * 0.45)
        col = mix(col, rgb("#5b3529"), eye_mask(q, (0.032, -0.084, 0.004), 0.013, 0.027) * 0.28)
        col = mix(col, rgb("#6b4737"), smoothstep(0.5, 0.72, fbm(P, 16, 4, 9)) * 0.3)
        col = mix(col, HAIR * 1.2, beardy(q) * 0.75)
        scar = np.abs(q[:, 0] - 0.046 - (q[:, 2] - 0.01) * 0.28) + np.maximum(np.abs(q[:, 2] - 0.012) - 0.036, 0) * 2
        col = mix(col, rgb("#c99a84"), smoothstep(0.0035, 0.0012, scar) * (q[:, 1] < 0) * 0.8)
        return col * (0.78 + 0.44 * n)[:, None]
    face = S.body("face", f, mat("skin"), 0.0034, 14000, facep, uv=7, width=0.006, ao=0.5)
    out = [face]
    eye = [(h + V(s * 0.0315, -0.0718, 0.0058), 0.0146, rgb("#887c6c")) for s in (-1, 1)]
    iris = [(h + V(s * 0.0312, -0.0808, 0.0054), 0.0072, rgb("#3f4d46")) for s in (-1, 1)]
    pupil = [(h + V(s * 0.0311, -0.0856, 0.0055), 0.0034, rgb("#0b0908")) for s in (-1, 1)]
    out += [S.eyes("ew", eye, mat("wet"), 16), S.eyes("ei", iris, mat("wet"), 12), S.eyes("ep", pupil, mat("wet"), 8)]
    # Hair grows on a slightly larger skull; brows and beard straight on the face.
    sk = Sdf()
    sk.ell(h + V(0, 0.024, 0.047), (0.079, 0.098, 0.087), k=0.03, col=HAIR)
    sk.ell(h + V(0, -0.033, 0.056), (0.064, 0.053, 0.055), k=0.04, col=HAIR)
    sk.ell(h + V(0, 0.055, -0.02), (0.068, 0.062, 0.075), k=0.05, col=HAIR)

    def hairline(P):  # forehead, temples, before the ears, nape
        y, x = P[..., 1] - h[1], np.abs(P[..., 0])
        z = 0.079 - 0.05 * smoothstep(-0.052, -0.022, y) - 0.055 * smoothstep(-0.018, 0.004, y) - 0.07 * smoothstep(0.012, 0.04, y)
        return z + 0.012 * smoothstep(0.02, 0.04, x) * (y < -0.03) + (noise(P, 70, 3) - 0.5) * 0.008 - (P[..., 2] - h[2])
    sk.clip(hairline, k=0.004)
    cap = S.body("cap", sk, mat("fur"), 0.0055, 3500, lambda P, N, c: c * (0.7 + 0.6 * fbm(P * V(3, 1, 1), 40, 3))[:, None], uv=6)
    out.append(cap)

    def hflow(P, N):
        q = P - h
        side = np.sign(q[:, 0]) * smoothstep(0.0, 0.05, np.abs(q[:, 0] - 0.012))
        return np.stack([side * 0.35, 0.95 - 0.5 * smoothstep(0.02, 0.1, q[:, 1]), -0.25 - 1.3 * smoothstep(-0.02, 0.1, q[:, 1]) - 0.5 * smoothstep(0.06, 0.0, q[:, 2])], 1)
    tone = [HAIR, HAIR * 1.35, HAIR * 0.8, HAIR * 1.1, rgb("#4a3524")]
    out.append(S.fur("hair", cap, sk, mat("fur"), hflow, lambda P, N: (0.088, 0.017), rng, tries=16000, split=3, stations=5, lift=0.1, spacing=0.3, tip=1.35, root=0.65, curl=0.16, pal=tone))

    def bregion(P, N):
        q = P - h
        g = beardy(q)
        ln = 0.026 + 0.026 * smoothstep(-0.05, -0.1, q[:, 2]) * smoothstep(0.06, 0.02, np.abs(q[:, 0]))
        ln = np.where(q[:, 2] > -0.06, 0.018, ln)
        return np.where(g > 0.5, ln, 0), np.where(g > 0.5, 0.0062, 0)

    def bflow(P, N):
        q = P - h
        t = (q[:, 2] > -0.06) & (q[:, 1] < -0.06) & (np.abs(q[:, 0]) < 0.036)
        return np.where(t[:, None], np.stack([np.sign(q[:, 0]) * 0.9, q[:, 1] * 0, -0.7 + q[:, 2] * 0], 1), np.stack([-q[:, 0] * 4, q[:, 1] * 0 - 0.25, q[:, 2] * 0 - 1], 1))
    out.append(S.fur("beard", face, f, mat("fur"), bflow, bregion, rng, tries=60000, split=1, stations=4, lift=0.16, spacing=0.42, tip=1.4, root=0.7, curl=0.2, pal=tone))

    def brow(P, N):
        q = P - h
        x = np.abs(q[:, 0])
        z = 0.0235 + 0.2 * (x - 0.012) * (x < 0.04) + (0.0056 - 0.3 * (x - 0.04)) * (x >= 0.04)
        g = (x > 0.011) & (x < 0.054) & (np.abs(q[:, 2] - z) < 0.0034) & (q[:, 1] < -0.05)
        return np.where(g, 0.013, 0), np.where(g, 0.003, 0)
    out.append(S.fur("brows", face, f, mat("fur"), lambda P, N: np.stack([np.sign(P[:, 0]), P[:, 1] * 0 + 0.3, P[:, 2] * 0 + 0.25], 1), brow, rng, tries=90000, split=1, stations=4, lift=0.06,
                     spacing=0.34, tip=1.2, root=0.8, curl=0.12, pal=[HAIR * 0.8, HAIR]))
    return out


# ------------------------------------------------------------------ clothes

def trunk(grow=0.0):
    t = Sdf()
    t.chain([(0, 0.012, 0.96), (0, 0.008, 1.1), (0, 0.004, 1.27), (0, 0.012, 1.4)], [0.152 + grow, 0.139 + grow, 0.163 + grow, 0.15 + grow], k=0.05, col=LINEN, squash=((0, 1, 0), 0.8))
    t.ell((0.078, -0.038, 1.33), (0.094 + grow, 0.083 + grow, 0.085 + grow), k=0.06, col=LINEN, sym=True)
    t.ell((0.12, 0.03, 1.36), (0.09 + grow, 0.085 + grow, 0.11 + grow), k=0.06, col=LINEN, sym=True)
    t.ell((0.155, 0.012, 1.42), (0.075 + grow, 0.072 + grow, 0.062 + grow), k=0.05, col=LINEN, sym=True)
    t.cone((0.0, 0.018, 1.462), (0.16, 0.014, 1.43), 0.06 + grow, 0.05 + grow, k=0.04, col=LINEN, sym=True)
    return t


def quilt(P):
    """Sewn channels of the gambeson, deeper than wide, with a few cross seams."""
    a = np.arctan2(P[..., 0], -(P[..., 1] - 0.01) * 1.25)
    w = np.abs(np.sin(a * 11 + (noise(P, 6, 1) - 0.5) * 0.35))
    return 0.0095 * (1 - w ** 0.45) + 0.0016 * np.sin(P[..., 2] * 120 + noise(P, 11, 3) * 11)


def torso():
    t = trunk()
    g = trunk()
    g.chain([(0, 0.012, 0.99), (0, 0.012, 0.88), (0, 0.012, 0.7)], [0.155, 0.183, 0.201], k=0.04, col=LINEN, squash=((0, 1, 0), 0.82))
    g.chain([(0, 0.012, 0.9), (0, 0.012, 0.8), (0, 0.012, 0.55)], [0.08, 0.168, 0.191], k=0.01, mode="-", squash=((0, 1, 0), 0.82))
    g.disp(quilt)
    g.disp(C.folds(7, 0.008, 0.98, 0.72, 5))
    g.clip(rag(0.715, 0.012, 6, 4))
    g.clip(lambda P: 0.012 + np.clip(0.9 - P[..., 2], 0, 0.3) * 0.1 - np.abs(P[..., 0]) - np.clip(P[..., 2] - 0.9, 0, 1) * 4)  # slit front and back
    g.ell((0, -0.06, 1.54), (0.075, 0.11, 0.095), k=0.015, mode="-")

    def paint(P, N, col):
        col = mix(col, rgb("#4d4334"), smoothstep(0.45, 0.75, fbm(P, 5, 4, 8)) * 0.55)
        a = np.arctan2(P[:, 0], -(P[:, 1] - 0.01) * 1.25)
        seam = 1 - np.abs(np.sin(a * 11 + (noise(P, 6, 1) - 0.5) * 0.35)) ** 0.45
        col = mix(col, rgb("#2f271d"), np.clip(seam * 1.3 - 0.25, 0, 0.75))
        col = mix(col, rgb("#3a3026"), smoothstep(0.86, 0.72, P[:, 2]) * 0.55)
        return dirt(P, N, col)
    out = [S.body("gambeson", g, mat("cloth"), 0.0065, 30000, paint, uv=5)]
    # Leather edge down the front with toggles, and a collar.
    tr = Sdf()

    def placket(P):
        return np.maximum(np.maximum(np.abs(g_smooth.eval(P)) - 0.008, np.abs(P[..., 0] - 0.012) - 0.019), P[..., 1]) * 0.8
    g_smooth = t
    tr.fn(placket, (-0.02, -0.25, 1.03), (0.045, 0.0, 1.415), k=0.004, col=LE0)
    for i in range(6):
        z = 1.06 + i * 0.066
        p = S.hit(t, (0.012, 0, z), (0, -1, 0)) + V(0, -0.011, 0)
        tr.cone(p + V(-0.02, 0, 0), p + V(0.02, 0, 0), 0.0055, k=0.002, col=rgb("#8a7350"))
        tr.cone(p + V(0, 0.002, -0.007), p + V(0, 0.002, 0.007), 0.0062, k=0.002, col=LE1)
    out.append(S.body("placket", tr, mat("leather"), 0.005, 3000, dirt, uv=6, width=0.005))
    return out


def belt():
    t = trunk(0.004)
    t.chain([(0, 0.012, 0.99), (0, 0.012, 0.88)], [0.159, 0.186], k=0.04, col=LINEN, squash=((0, 1, 0), 0.82))
    s, me = Sdf(), Sdf()
    lo, hi = (-0.3, -0.3, 0.85), (0.3, 0.3, 1.6)
    band(s, t, (0.0, 0, 1), 1.035, 0.029, 0.012, (-0.3, -0.3, 0.98), (0.3, 0.3, 1.1), LE0)
    band(s, t, (0.06, 0, 1), 0.975, 0.016, 0.011, (-0.3, -0.3, 0.9), (0.3, 0.3, 1.05), LE1)
    band(s, t, (0.78, 0, 0.66), 0.826, 0.021, 0.013, lo, hi, LE1)
    for o in (0.016, -0.016):
        band(s, t, (0.78, 0, 0.66), 0.826 + o, 0.003, 0.0155, lo, hi, LE2, k=0.002)
        band(s, t, (0.0, 0, 1), 1.035 + o * 1.5, 0.003, 0.0145, (-0.3, -0.3, 0.98), (0.3, 0.3, 1.1), LE2, k=0.002)
    # Pouches, a rolled strap end and a small flask.
    for c, r, z, col in (((0.135, -0.105, 0.955), (0.044, 0.028, 0.052), 48, LE2), ((-0.14, -0.1, 0.965), (0.034, 0.024, 0.042), -50, LE0)):
        R = rot(z=z)
        s.box(c, r, R, round=0.018, k=0.01, col=col)
        s.box(V(*c) + V(0, 0, r[2] * 0.5) + R @ V(0, -0.004, 0), (r[0] * 1.06, r[1] * 1.1, r[2] * 0.52), R, round=0.013, k=0.003, col=col * 0.78)
        me.ell(V(*c) + R @ V(0, -r[1] * 1.12, 0.002), (0.007, 0.005, 0.007), k=0.002, col=BRASS)
    s.chain([(0.03, -0.15, 1.035), (0.045, -0.158, 0.98), (0.04, -0.162, 0.87)], [0.014, 0.014, 0.013], k=0.004, col=LE0, squash=((0, 1, 0), 0.32))
    by = float(S.hit(t, (0, 0, 1.035), (0, -1, 0))[1]) - 0.015
    me.box((0, by, 1.035), (0.036, 0.0075, 0.036), round=0.006, k=0.003, col=BRASS).box((0, by, 1.035), (0.022, 0.03, 0.023), round=0.004, k=0.003, mode="-")
    me.cone((-0.03, by - 0.004, 1.035), (0.03, by - 0.005, 1.035), 0.0042, k=0.002, col=BRASS)
    q = S.hit(t, V(0.045, 0, 1.2), (0, -1, 0)) + V(0, -0.014, 0)
    R = rot(y=50)
    me.box(q, (0.019, 0.005, 0.029), R, round=0.004, k=0.003, col=IRON).box(q, (0.012, 0.03, 0.02), R, round=0.003, k=0.003, mode="-")
    wear = lambda P, N, c: c * (0.65 + 0.7 * fbm(P, 22, 3))[:, None]  # noqa: E731
    return [S.body("straps", s, mat("leather"), 0.0058, 20000, dirt, uv=5, width=0.006), S.body("buckles", me, mat("metal"), 0.0038, 5000, wear, uv=6)]


def arms():
    sl, br, me = Sdf(), Sdf(), Sdf()
    for sx in (-1, 1):
        _, _, _, a, b, c = joints(sx)
        sl.ell(a + V(-sx * 0.002, 0, -0.008), (0.07, 0.074, 0.074), k=0.03, col=LINEN)
        sl.chain([a + V(sx * 0.004, 0, -0.03), lerp(a, b, 0.5) + V(sx * 0.004, -0.004, 0), b], [0.07, 0.062, 0.05], k=0.03, col=LINEN)
        sl.chain([b, lerp(b, c, 0.25), lerp(b, c, 0.4)], [0.05, 0.048, 0.034], k=0.02, col=LINEN)
        d = nrm(c - b)
        M = np.array(Vector(d.tolist()).to_track_quat("Z", "Y").to_matrix(), np.float32)
        br.chain([lerp(b, c, 0.27), lerp(b, c, 0.5), lerp(b, c, 0.97)], [0.0575, 0.056, 0.0405], k=0.01, col=LE0)
        for q, r in ((0.25, 0.0615), (0.98, 0.0435)):
            br.ell(lerp(b, c, q), (r, r, 0.008), M, k=0.004, col=LE2)
        for q, r in ((0.42, 0.0605), (0.62, 0.0565), (0.82, 0.0505)):
            br.ell(lerp(b, c, q), (r, r, 0.0115), M, k=0.003, col=LE1)
            me.box(lerp(b, c, q) + V(sx * (r - 0.001), -0.01, 0), (0.004, 0.011, 0.011), rot(y=-sx * 4), round=0.002, k=0.002, col=IRON)
    sl.disp(lambda P: np.sin(P[..., 2] * 125 + noise(P, 12, 1) * 10) * 0.0034 + 0.003 * (1 - np.abs(np.sin(np.arctan2(np.abs(P[..., 0]) - 0.22, P[..., 1]) * 4)) ** 0.5) * smoothstep(1.2, 1.3, P[..., 2]))

    def paint(P, N, col):
        return dirt(P, N, mix(col * 0.92, rgb("#3f362a"), smoothstep(0.45, 0.75, fbm(P, 6, 4, 2)) * 0.5))
    return [S.body("sleeves", sl, mat("cloth"), 0.0068, 12000, paint, uv=5), S.body("bracers", br, mat("leather"), 0.0055, 12000, dirt, uv=5, width=0.005),
            S.body("bracer_buckles", me, mat("metal"), 0.0035, 900, None, uv=6)]


GRIP = (0.242, -0.046, 0.802)  # middle of the fist


def hands():
    s = Sdf()
    for sx in (-1, 1):
        c = joints(sx)[5]
        g = V(sx * GRIP[0], GRIP[1], GRIP[2])
        hand(s, g, (0, -1, 0.05), (sx * 0.95, 0, 0.32), 0.0165, 0.0112, SKIN, side=-sx, arc=(40, 225))
        s.ell(g + V(sx * 0.03, 0.004, 0.014), (0.0155, 0.04, 0.042), rot(y=sx * 8), k=0.018, col=SKIN)
        s.chain([c + V(0, 0, 0.03), c + V(sx * 0.003, 0, -0.01), g + V(sx * 0.026, 0.006, 0.04)], [0.031, 0.028, 0.026], k=0.02, col=SKIN, squash=((1, 0, 0), 0.82))

    def paint(P, N, col):
        col = mix(col, rgb("#a3573f"), smoothstep(0.45, 0.7, fbm(P, 34, 3, 2)) * 0.3)
        return mix(col, rgb("#3a281d"), smoothstep(0.5, 0.75, fbm(P, 18, 4, 5)) * 0.45) * 0.95
    return [S.body("hands", s, mat("skin"), 0.0036, 14000, paint, uv=7)]


def legs():
    s = Sdf()
    for sx in (-1, 1):
        a, b, c = joints(sx)[:3]
        s.chain([a + V(0, 0.01, 0.0), lerp(a, b, 0.3) + V(sx * 0.008, 0.006, 0), lerp(a, b, 0.7), b + V(0, -0.006, 0)], [0.083, 0.084, 0.071, 0.061], k=0.03, col=TROUSERS)
        s.chain([b + V(0, -0.006, 0), lerp(b, c, 0.22) + V(0, 0.008, 0), lerp(b, c, 0.4)], [0.06, 0.053, 0.04], k=0.02, col=TROUSERS)
    s.ell((0, 0.014, 0.95), (0.14, 0.108, 0.09), k=0.05, col=TROUSERS)
    s.disp(lambda P: np.sin(P[..., 2] * 92 + noise(P, 9, 1) * 10) * 0.0042 * (0.4 + smoothstep(0.75, 0.5, P[..., 2])))
    return [S.body("trousers", s, mat("cloth"), 0.0085, 9000, dirt, uv=5)]


def boots():
    s, me = Sdf(), Sdf()
    for sx in (-1, 1):
        b, c = joints(sx)[1:3]
        ax = lambda q: lerp(b, c, q) + V(0, 0.018 * math.sin(math.pi * min(q * 1.3, 1)), 0)  # noqa: E731,B023
        s.chain([ax(0.17), ax(0.36), ax(0.65), ax(0.97)], [0.073, 0.0715, 0.056, 0.047], k=0.015, col=LE0 * 0.8)
        s.chain([ax(0.15), ax(0.24)], [0.08, 0.0775], k=0.004, col=LE2 * 0.7)
        g = V(c[0], c[1], 0)
        s.ell(g + V(0, 0.012, 0.055), (0.043, 0.056, 0.055), k=0.03, col=LE0 * 0.8)
        s.chain([tuple(g + V(0, -0.02, 0.075)), tuple(g + V(sx * 0.006, -0.085, 0.05)), tuple(g + V(sx * 0.01, -0.14, 0.036))], [0.044, 0.042, 0.032], k=0.03, col=LE0 * 0.8)
        s.ell(g + V(sx * 0.012, -0.12, 0.034), (0.046, 0.058, 0.03), k=0.02, col=LE0 * 0.8)
        s.chain([tuple(g + V(0, 0.03, 0.008)), tuple(g + V(sx * 0.004, -0.05, 0.008)), tuple(g + V(sx * 0.012, -0.125, 0.008))], [0.046, 0.045, 0.053], k=0.004, col=LE1, squash=((0, 0, 1), 0.28))
        for q, r in ((0.45, 0.0735), (0.66, 0.062), (0.87, 0.0545)):
            s.ell(ax(q), (r, r, 0.0105), rot(x=7), k=0.003, col=LE1)
            me.box(ax(q) + V(sx * (r - 0.001), -0.008, 0), (0.004, 0.012, 0.012), round=0.002, k=0.002, col=IRON)
        s.ell(g + V(0, -0.035, 0.083), (0.052, 0.02, 0.05), rot(x=35), k=0.004, col=LE1)
    s.disp(lambda P: np.sin(P[..., 2] * 150 + noise(P, 14, 2) * 9) * 0.0022 * smoothstep(0.1, 0.16, P[..., 2]) * smoothstep(0.34, 0.2, P[..., 2]))
    s.box((0, 0, -0.05), (1, 1, 0.05), mode="-", k=0.002, round=0.001)

    def paint(P, N, col):
        return mix(dirt(P, N, col), rgb("#3b3022"), smoothstep(0.12, 0.0, P[:, 2] + (fbm(P, 14, 3) - 0.5) * 0.15) * 0.7)
    return [S.body("boots", s, mat("leather"), 0.0062, 17000, paint, uv=4, width=0.006), S.body("boot_buckles", me, mat("metal"), 0.0035, 900, None, uv=6)]


def cloak():
    d = Sdf()
    d.ell((0, 0.02, 1.42), (0.292, 0.135, 0.108), k=0.06, col=WOOL)
    d.chain([(0, 0.045, 1.28), (0, 0.05, 1.1), (0, 0.07, 0.8), (0, 0.09, 0.4)], [0.215, 0.232, 0.262, 0.3], k=0.06, col=WOOL, squash=((0, 1, 0), 0.66))

    def fold(P):
        a = np.arctan2(P[..., 0], P[..., 1] + 0.05)
        return np.sin(a * 10 + noise(P * V(1, 1, 0.35), 4, 2) * 5) * 0.021 * smoothstep(1.42, 0.75, P[..., 2]) + np.sin(a * 23 + noise(P, 5, 7) * 6) * 0.004 * smoothstep(1.45, 1.2, P[..., 2])
    c = Sdf()

    def sheet(P):  # even thickness: distance divided by its slope
        f = lambda Q: d.eval(Q) + fold(Q)  # noqa: E731
        v = f(P)
        slope = np.sqrt(sum((f(P + e) - v) ** 2 for e in np.eye(3, dtype=np.float32) * 0.004)) / 0.004
        return np.abs(v) / np.clip(slope, 0.35, 3) - 0.0085
    c.fn(sheet, (-0.36, -0.2, 0.35), (0.36, 0.34, 1.56), k=0.002, col=WOOL)

    def edge(P):  # open in front: over the collarbones, then behind the arms
        z = P[..., 2]
        return lerp(-0.035, 0.075, smoothstep(1.5, 1.34, z)) + np.sin(z * 17) * 0.008 - P[..., 1]
    c.clip(edge, k=0.004)
    c.clip(lambda P: -(0.098 - np.sqrt((P[..., 0] / 1.05) ** 2 + (P[..., 1] + 0.0) ** 2)) * -1, k=0.01)  # hole for the neck
    c.clip(rag(0.46, 0.035, 5, 2, (0, -0.1)), k=0.004)

    def paint(P, N, col):
        n = fbm(P, 6, 4, 6)
        col = mix(col, rgb("#2c100d"), smoothstep(0.45, 0.75, n) * 0.6)
        col = mix(col, rgb("#7c3324"), smoothstep(0.5, 0.8, fbm(P, 11, 3, 1)) * 0.35)
        return mix(col * (0.75 + 0.5 * fbm(P, 24, 3))[:, None], rgb("#2a211a"), smoothstep(0.8, 0.42, P[:, 2] + (n - 0.5) * 0.35) * 0.75)
    out = [S.body("cloak", c, mat("cloth"), 0.0078, 26000, paint, uv=4)]
    # Wolf fur over the shoulders, held by a strap with two brooches.
    rng = np.random.default_rng(31)
    grey = rgb("#5b5249")
    m = Sdf()
    m.ell((0, 0.05, 1.452), (0.235, 0.12, 0.07), k=0.05, col=grey)
    m.ell((0.185, 0.025, 1.445), (0.1, 0.105, 0.07), k=0.05, col=grey, sym=True)
    m.ell((0, 0.1, 1.49), (0.12, 0.06, 0.055), k=0.05, col=grey)
    m.chain([(0.1, 0.0, 1.5), (0.115, -0.07, 1.475), (0.1, -0.12, 1.41)], [0.045, 0.045, 0.028], k=0.04, col=grey, sym=True)
    m.ell((0, -0.05, 1.54), (0.082, 0.125, 0.12), k=0.03, mode="-")
    mo = S.body("mantle", m, mat("fur"), 0.011, 4000, None, uv=4)

    def mflow(P, N):
        return np.stack([P[:, 0] * 3.2, np.where(P[:, 1] > 0.02, 0.8, -0.35), P[:, 2] * 0 - 0.75], 1)
    tone = [grey, grey * 0.7, grey * 1.3, rgb("#4a4038"), rgb("#7a6f62")]
    out += [mo, S.fur("mantle_fur", mo, m, mat("fur"), mflow, lambda P, N: (0.085, 0.024), rng, split=3, stations=5, lift=0.2, spacing=0.4, tip=1.6, root=0.5, pal=tone)]
    t = trunk(0.004)
    me, st = Sdf(), Sdf()
    pts = [S.hit(t, (x, 0, z), (0, -1, 0)) + V(0, -0.012, 0) for x, z in ((-0.068, 1.39), (-0.035, 1.38), (0, 1.377), (0.035, 1.38), (0.068, 1.39))]
    st.chain(pts, [0.012] * 5, k=0.004, col=LE1, squash=((0, 1, 0), 0.35))
    for q in (pts[0], pts[-1]):
        q = q + V(0, -0.012, 0)
        me.ell(q, (0.024, 0.008, 0.024), k=0.003, col=BRASS).ell(q + V(0, -0.006, 0), (0.017, 0.006, 0.017), k=0.002, mode="-").ell(q + V(0, -0.005, 0), (0.009, 0.006, 0.009), k=0.002, col=BRASS)
    out += [S.body("clasp", st, mat("leather"), 0.0045, 1500, None, uv=6), S.body("brooch", me, mat("metal"), 0.003, 2000, None, uv=6)]
    return out


PIECES = {"Head": head, "Torso": torso, "Belt": belt, "Arms": arms, "Hands": hands, "Legs": legs, "Boots": boots, "Cloak": cloak}


# ------------------------------------------------------------------ game model

TRIS, SIZE, REACH = 22000, 2048, 0.007
FACE_DETAIL = 2.3  # the face gets this many times finer texture than the clothes
PARTS_OF_FACE = ("face", "ew", "ei", "ep", "cap")


def weights(piece, name, P):
    """Bone weights by place, piece by piece (elbows, knees and waist bend softly)."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    s = smoothstep
    one = np.ones(len(P))
    left = s(-0.04, 0.04, x)

    def sides(bone, w, lf=left):
        return {bone + ".L": w * lf, bone + ".R": w * (1 - lf)}

    def spine():
        a, b = s(1.0, 1.12, z), s(1.18, 1.32, z)
        return {"hips": 1 - a, "spine": a * (1 - b), "chest": a * b}
    if piece == "Head":
        if name != "face":
            return {"head": one}
        hd, ch = s(1.535, 1.575, z + np.clip(-y - 0.03, 0, 0.1)), 1 - s(1.45, 1.51, z)
        return {"head": hd * (1 - ch), "chest": ch, "neck": (1 - hd) * (1 - ch)}
    if piece in ("Torso", "Belt"):
        w = spine()
        k = s(1.0, 0.86, z)  # the skirt goes where the thighs go
        w["hips"] = w["hips"] * (1 - k)
        return {**w, **sides("thigh", k, s(-0.02, 0.02, x))}
    if piece == "Arms":
        e = one if name.startswith("bracer") else s(1.2, 1.1, z)
        return {**sides("upper_arm", 1 - e), **sides("forearm", e)}
    if piece == "Hands":
        e = s(0.9, 0.865, z)
        return {**sides("forearm", 1 - e), **sides("hand", e)}
    if piece == "Legs":
        t, k = s(1.0, 0.87, z), s(0.58, 0.48, z)
        return {"hips": 1 - t, **sides("thigh", t * (1 - k)), **sides("shin", t * k)}
    if piece == "Boots":
        e = s(0.13, 0.07, z + np.clip(y, 0, 0.1) * 0.3)
        return {**sides("shin", 1 - e), **sides("foot", e)}
    w = spine()
    wide = s(-0.16, 0.16, x)
    if name in ("mantle", "mantle_fur", "cloak"):  # shoulders lift it a little
        u = s(0.17, 0.29, np.abs(x)) * s(1.3, 1.4, z) * 0.45
        w = {b: v * (1 - u) for b, v in w.items()}
        w.update(sides("upper_arm", u))
    k = s(0.98, 0.5, z) * 0.6
    w["hips"] = w["hips"] * (1 - k)
    return {**w, **sides("thigh", k, wide)}


def bind(ob, piece, parts):
    """parts: [(name, vertex count)] in the order they were joined."""
    P, at = S.verts(ob), 0
    W = {}
    for name, n in parts:
        for b, w in weights(piece, name, P[at:at + n]).items():
            W.setdefault(b, np.zeros(len(P)))[at:at + n] = w
        at += n
    assert at == len(P)
    for b, w in W.items():
        g = ob.vertex_groups.new(name=b)
        for i in np.nonzero(w > 0.01)[0]:
            g.add([int(i)], float(w[i]), "REPLACE")


def stance(fn, idle):
    """The old motions, standing less like a soldier: arms off the body, feet apart."""
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

    def f(t):
        r, up = fn(t)
        add = {"upper_arm.L": [(Y, -8)], "upper_arm.R": [(Y, 8)], "forearm.L": [(Y, 5)], "forearm.R": [(Y, -5)]}
        if idle:
            add.update({"thigh.L": [(X, -9), (Y, -3)], "shin.L": [(X, 9)], "thigh.R": [(X, 5), (Y, 3)], "shin.R": [(X, 4)], "foot.R": [(X, -9)], "foot.L": [(X, 0)],
                        "hips": [(Z, -6)], "spine": [(Z, 3)], "head": [(Z, 3)]})
        else:  # a bent back knee, so that the front heel can land
            for side, ph in (("L", 0.0), ("R", math.pi)):
                sw = math.sin(2 * math.pi * t + ph)
                add["thigh." + side] = [(X, 4 * sw)]
                add["shin." + side] = [(X, 22 * max(0.0, -sw) ** 2)]
        for b, a in add.items():
            r[b] = r.get(b, []) + a
        return r, up - (0.004 if idle else 0)
    return f


def ground(arm, amount):
    """Lowers or lifts the hips of the current action so that the lower foot meets the floor."""
    sc = bpy.context.scene
    hips = arm.pose.bones["hips"]
    soles = [(n, arm.data.bones[n].matrix_local.inverted() @ Vector((sx * 0.11, y, 0))) for n, sx in (("foot.L", 1), ("foot.R", -1)) for y in (0.07, -0.05, -0.18)]
    act = arm.animation_data.action
    fix = []
    for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
        sc.frame_set(f)
        low = min((arm.pose.bones[n].matrix @ p).z for n, p in soles)
        fix.append((f, hips.location.y - low * amount))
    for f, up in fix:
        hips.location = Vector((0, up, 0))
        hips.keyframe_insert("location", frame=f)


def game(made):
    bpy.context.scene.render.fps = H.FPS
    solid, owner, locks = [], [], []
    for piece, parts in made.items():
        for p in parts:
            if "stations" in p:
                locks.append((piece, p.name, p))
            else:
                solid.append(p)
                owner.append((piece, p.name))
    heavy = sum(G.tris(p) for p in solid) + sum(G.tris(p) for _, _, p in locks)
    lows = [G.decimated(p, t) for p, t in zip(solid, G.budget(solid, TRIS))]
    fine = [n in PARTS_OF_FACE for _, n in owner]

    def scale(obs, k):
        for o, f in zip(obs, fine):
            if f:
                o.data.vertices.foreach_set("co", (S.verts(o) * k).ravel())
                o.data.update()
    scale(lows, FACE_DETAIL)
    lows = G.unwrap(lows, SIZE)
    scale(lows, 1 / FACE_DETAIL)
    im = G.bake("wanderer", [(lo, [hi]) for lo, hi in zip(lows, solid)], SIZE, REACH)
    im.pop("glow")
    m = G.baked_material("wanderer", im)
    pieces = {}
    for (piece, name), lo in zip(owner, lows):
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
        pieces.setdefault(piece, []).append((name, lo))
    for piece, name, p in locks:
        pieces[piece].append((name, G.light_locks(p)))
    for p in solid + [p for _, _, p in locks]:
        bpy.data.objects.remove(p)
    arm = H.make_armature()
    out, total = [], 0
    for piece, parts in pieces.items():
        counts = [(n, len(o.data.vertices)) for n, o in parts]
        ob = S.join(piece, [o for _, o in parts])
        bind(ob, piece, counts)
        ob.parent = arm
        ob.modifiers.new("rig", "ARMATURE").object = arm
        total += G.tris(ob)
        print("  %-6s %6d tris" % (piece, G.tris(ob)))
        out.append(ob)
    for name, fn, frames, loop in (("idle", stance(H.idle_pose, True), 75, True), ("walk", stance(H.walk_pose, False), 18, True), ("chop", H.chop_pose, 20, False),
                                   ("slash", H.slash_pose, 15, False), ("zap", H.zap_pose, 15, False), ("hurt", H.hurt_pose, 9, False), ("die", H.die_pose, 35, False)):
        act = H.make_action(arm, name, fn, frames, loop)
        if name != "die":
            arm.animation_data.action = act
            for tr in arm.animation_data.nla_tracks:
                tr.mute = True
            ground(arm, 0.95 if name == "walk" else 1.0)
            arm.animation_data.action = None
    print("HERO: %d -> %d tris" % (heavy, total))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "wanderer.gltf"), export_format="GLTF_SEPARATE", export_texture_dir="wanderer_textures", export_apply=False, export_yup=True,
                              export_vertex_color="MATERIAL", export_animations=True, export_animation_mode="ACTIONS", export_skins=True, export_cameras=False, export_lights=False, export_extras=False)
    return arm


def motions(arm, folder):
    sc, cam = C.studio((700, 800), 24, extent=1.05, centre=(0, 0, 1.0))
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True
    for name, act, frame, yaw, pitch in (("idle", "idle", 10, -25, 6), ("walk", "walk", 5, 60, 8), ("walkb", "walk", 14, 150, 12), ("chop", "chop", 8, 40, 8), ("slash", "slash", 8, -30, 8), ("zap", "zap", 7, -50, 8)):
        arm.animation_data.action = bpy.data.actions[act]
        sc.frame_set(frame)
        C.shoot(sc, cam, os.path.join(folder, "m_%s.png" % name), (0, 0, 1.0), yaw, pitch, 5.3)


def look(obs, folder, views):
    P = np.vstack([S.verts(o) for o in obs])
    sc, cam = C.studio((900, 1200), 32, extent=1.05, centre=(0, 0, 1.0))
    for name, yaw, pitch, box, size in views:
        sc.render.resolution_x, sc.render.resolution_y = size
        q = P if box is None else P[(P[:, 2] > box[0]) & (np.abs(P[:, 0]) < box[1])]
        C.fit(sc, cam, q, yaw, pitch, margin=1.08)
        sc.render.filepath = os.path.join(folder, name + ".png")
        bpy.ops.render.render(write_still=True)


VIEWS = [("h_front", -22, 6, None, (1150, 1150)), ("h_back", 155, 8, None, (1150, 1150)), ("h_face", -24, 3, (1.5, 0.13), (900, 900)), ("h_face0", 0, 2, (1.5, 0.13), (900, 900))]


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    folder = next((a[5:] for a in argv if a.startswith("look=")), None)
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), list(PIECES))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    made = {n: PIECES[n]() for n in only}
    if "game" in argv or not folder:
        rig = game(made)
        if folder:
            motions(rig, folder)
    elif folder:
        look([o for p in made.values() for o in p], folder, VIEWS if len(only) > 1 else VIEWS[2:])
