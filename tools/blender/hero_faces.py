"""New heads for the hero, proposals (Blender, headless): one anatomical face with numbers for its features,
lids that really close over the eyes, hair and beard that grow out of the skin instead of sitting on it.

Each variant is the piece "Head" on the hero's skeleton with its own small texture, light enough for the game.
The chosen one, a_wanderer, is the hero's head in the game (FACE in hero_sculpt.py); the others stay proposals.

Run:
  Blender -b --factory-startup --python tools/blender/hero_faces.py -- out=/dir [only=a_wanderer] [look]
    -> /dir/<variant>.gltf (look = the detailed model with painted vertices, quick, for checking)
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import hero as H  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import sculpt as S  # noqa: E402
from creatures import mat, mix  # noqa: E402
from sculpt import Sdf, V, fbm, noise, nrm, rgb, rot, smoothstep  # noqa: E402

h = HS.h
EX, EY, EZ = 0.0318, -0.0640, 0.0030  # middle of an eyeball
ER, LID = 0.0128, 0.0030  # its radius, thickness of a lid
HALF = 0.0146  # half the width of the opening

BASE = dict(
    skin="#a87c62", lip="#8c5f4e", hair="#2e2017", grey=0.0, iris="#5f7466", age=0.25,
    jaw=1.0, chin=1.0, cheek=1.0, lean=0.4, brow=1.0, wide=1.0, lid=0.0, tilt=0.0, neck=1.0,
    hairs="swept", beard="full", scar=None,
    woman=False, nose=1.0, hatted=False, freckles=False, bark=False, milky=False, plaits=1, sparse=1.0, soft=0.0, stubble=0.50, loose=0, brim=False)  # these for the people of the Wildwood (npc_faces.py)
VARIANTS = {
    # Today's hero, only as a real man: swept hair, full trimmed beard, the scar.
    "a_wanderer": dict(scar="brow"),
    # Younger and leaner, short tousled hair, stubble.
    "b_hunter": dict(skin="#b08468", hair="#4a3322", iris="#6b7f8a", age=0.0, jaw=0.93, cheek=1.0, lean=0.6, brow=0.8, hairs="crop", beard="stubble", neck=0.96),
    # Big northerner: heavy brow and jaw, hair tied back over shaved sides, long beard.
    "c_northman": dict(skin="#ad8069", hair="#573a26", iris="#6d8794", age=0.35, jaw=1.07, chin=1.08, cheek=1.1, lean=0.3, brow=1.25, wide=1.08, hairs="tied", beard="long", neck=1.05),
    # Old soldier: greying, lined, moustache and short beard, two scars.
    "d_veteran": dict(skin="#9f7259", hair="#3a332d", grey=0.55, iris="#66706c", age=0.95, jaw=1.02, cheek=1.12, lean=0.85, brow=1.15, lid=0.0008, hairs="swept", beard="short", scar="cheek"),
    # Dark ranger: longer loose hair to the collar, goatee, sharp features.
    "e_ranger": dict(skin="#9c7259", hair="#1c1613", iris="#7a6238", age=0.15, jaw=0.97, chin=1.04, cheek=1.12, lean=0.7, brow=1.0, tilt=0.0008, hairs="long", beard="goatee"),
}


KNOT = {"tied": (0, 0.105, 0.070), "bun": (0, 0.108, 0.030), "braid": (0, 0.105, -0.020)}  # where the hair is gathered


class Local(Sdf):
    """The same field, asked only near its parts: exact within REACH of the surface, far quicker."""
    REACH = 0.035

    def eval(self, P):
        P = np.asarray(P, np.float32)
        Q = P.reshape(-1, 3)
        D = np.full(len(Q), 9.0, np.float32)
        for mode, fn, lo, hi, k, _ in self.ops:
            if lo is None:
                D = D + fn(Q) if mode == "d" else self._mix(mode, D, fn(Q), max(k, 1e-5))
                continue
            m = k + (self.REACH if mode == "+" else 0.002)
            i = np.nonzero(((Q > lo - m) & (Q < hi + m)).all(1))[0]
            if len(i):
                D[i] = self._mix(mode, D[i], fn(Q[i]), max(k, 1e-5))
        return D.reshape(P.shape[:-1])


# ------------------------------------------------------------------ face

def lids(p, x):
    """Upper and lower edge of the opening at |x|, above h."""
    u = (x - EX) / HALF
    a = 1 - u * u
    mid = EZ + (0.0010 + p["tilt"]) * u
    return mid + (0.0037 - p["lid"]) * a * (1 - 0.12 * u), mid - 0.0040 * a * (1 + 0.15 * u)


def face(p):
    sk = rgb(p["skin"])
    j, w = p["jaw"], p["wide"]
    f = Local()

    def ell(c, r, R=None, **kw):
        f.ell(h + V(*c), r, R, col=kw.pop("col", sk), **kw)

    def cone(a, b, *r, **kw):
        f.cone(h + V(*a), h + V(*b), *r, col=kw.pop("col", sk), **kw)

    def chain(pts, r, **kw):
        f.chain([tuple(h + V(*q)) for q in pts], r, col=kw.pop("col", sk), **kw)
    # Skull, forehead, the mass of the face.
    ell((0, 0.022, 0.047), (0.0745, 0.094, 0.081), k=0.03)
    ell((0, -0.030, 0.050), (0.0605, 0.0525, 0.052), k=0.04)
    ell((0, -0.024, -0.030), (0.0565 * w, 0.056, 0.070), k=0.04)
    # Jaw: from the ear down to its angle, along to the chin.
    cone((0.0565 * w, 0.014, -0.018), (0.0515 * j, 0.006, -0.062), 0.013, 0.0155 * j, k=0.03, sym=True)
    cone((0.0515 * j, 0.006, -0.062), (0.0205 * j, -0.064, -0.0965), 0.0155 * j, 0.0145 * j, k=0.03, sym=True)
    ell((0, -0.0735, -0.0975 * (0.5 + 0.5 * p["chin"])), (0.0215 * p["chin"], 0.0150, 0.0145), k=0.022)
    cone((0.0510 * w, -0.006, -0.028), (0.0470 * j, -0.014, -0.066), 0.0145, 0.0125, k=0.032, sym=True)  # the chewing muscle fills the side
    # Cheekbones, and the hollow under them.
    ell((0.0440 * w, -0.0490, -0.0215), (0.0185, 0.0165 * p["cheek"], 0.0115), rot(z=-32), k=0.036, sym=True)
    cone((0.0515 * w, -0.040, -0.0175), (0.0650, 0.002, -0.004), 0.0085, 0.0060, k=0.030, sym=True)
    if p["lean"]:
        ell((0.0715 * w, -0.052, -0.060), (0.0060 + 0.0050 * p["lean"], 0.026, 0.028), k=0.040, mode="-", sym=True)
    if p["woman"] or p["soft"]:  # full, soft cheeks: no edge from the cheekbone to the jaw
        ell((0.0405 * w, -0.0400, -0.0440), (0.0170, 0.0230, 0.0270), k=0.034, sym=True)
        ell((0.0500 * w, -0.0100, -0.0380), (0.0130, 0.0230, 0.0250), k=0.030, sym=True)
    # Brow, sockets, lids over the eyeballs, the opening between them.
    b = p["brow"]
    cone((0.013, -0.0785 - 0.0012 * b, 0.0215), (0.047, -0.0625, 0.0245), 0.0088 * (0.75 + 0.25 * b), 0.0062 if p["woman"] else 0.0080, k=0.020, sym=True)
    ell((0, -0.0775 - 0.0012 * b, 0.0195), (0.0130, 0.0105, 0.0100), k=0.014)
    ell((0.0320, -0.0935, 0.0050), (0.0195, 0.0165, 0.0112), k=0.013, mode="-", sym=True)
    f.ell(h + V(EX, EY, EZ), ER + LID, k=0.0075, col=sk * 0.93, sym=True)
    fold = []
    for u in np.linspace(-0.95, 1.12, 7):  # crease of the upper lid
        x = EX + u * HALF
        z = float(lids(p, x)[0]) + 0.0044 - 0.0008 * u * u
        d = V(x - EX, 0, z - EZ)
        fold.append((x, EY - math.sqrt(max((ER + LID) ** 2 - float(d @ d), 2e-5)), z))
    chain(fold, [0.0004, 0.0007, 0.0008, 0.0008, 0.0008, 0.0007, 0.0004], n=2, k=0.0030, mode="-", sym=True)
    if p["age"] > 0.6:  # tired eyes
        bag = [(EX + u * 0.013, EY - 0.0125 + 0.004 * u * u, EZ - 0.0125 + 0.0030 * u * u) for u in (-1, 0, 1)]
        chain(bag, [0.0006, 0.0011, 0.0006], n=3, k=0.004, mode="-", sym=True)

    def opening(P):
        q = P - h
        up, lo = lids(p, q[..., 0])
        return np.maximum(np.maximum(q[..., 2] - up, lo - q[..., 2]) * 0.8, q[..., 1] - EY + 0.0040)
    f.fn(opening, h + V(EX - 0.019, -0.10, EZ - 0.010), h + V(EX + 0.019, EY, EZ + 0.010), k=0.0010, sym=True, mode="-")
    # Nose: exactly the one of the first hero (hero_sculpt.py), set back by as much as this face is flatter.
    b, n = 0.008 - 0.084, p["nose"]
    chain([(0, b, 0.022), (0, b - 0.016 * n, -0.002), (0, b - 0.029 * n, -0.026)], [0.0062 * n, 0.0074 * n, 0.0092 * n], k=0.011)
    cone((0.0040, -0.0760, 0.0000), (0.0060, -0.0830, -0.0260), 0.0062 * n, 0.0078 * n, k=0.009, sym=True)  # joins it to the cheeks: no hole behind it
    ell((0.0105 * n, b - 0.015 * n, -0.030), (0.0065 * n, 0.0100, 0.0068 * n), k=0.007, sym=True)
    ell((0.0060 * n, b - 0.023 * n, -0.0385), (0.0035 * n, 0.0060, 0.0040), k=0.003, mode="-", sym=True)
    # Mouth.
    lip, full = sk if p["woman"] else rgb(p["lip"]), 0.80 if p["woman"] else 1.0
    g, soft = (0.90, 0.45) if p["woman"] else (1.0, 1.0)  # a smaller mouth, weaker lines round it
    up = 0.0014 if p["woman"] else 0.0  # its corners
    ell((0, -0.0650, -0.0600), (0.0310 * g, 0.0265, 0.0250), k=0.026)
    cone((0, -0.0990, -0.0430), (0, -0.0975, -0.0530), 0.0012, 0.0018, k=0.005, mode="-")
    chain([(0.0030 * g, -0.0905, -0.0572), (0.0120 * g, -0.0868, -0.0588), (0.0240 * g, -0.0765, -0.0632 + up)], [0.0034 * full, 0.0030 * full, 0.0012], n=3, k=0.005, col=lip, sym=True)
    chain([(0.0000, -0.0880, -0.0684), (0.0100 * g, -0.0860, -0.0678), (0.0215 * g, -0.0768, -0.0648 + up)], [0.0043 * full, 0.0038 * full, 0.0014], n=3, k=0.005, col=lip, sym=True)
    chain([(0.0000, -0.0975, -0.0632), (0.0060 * g, -0.0955, -0.0628), (0.0140 * g, -0.0915, -0.0634), (0.0262 * g, -0.0815, -0.0642 + up)], [0.0010, 0.0011, 0.0011, 0.0007], n=3, k=0.0022, mode="-", sym=True)
    ell((0, -0.0945, -0.0820), (0.0150, 0.0062, 0.0040), k=0.010, mode="-")
    if not p["woman"] or p["age"] > 0.6:
        chain([(0.0175, -0.0925, -0.0360), (0.0255, -0.0850, -0.0480), (0.0310, -0.0770, -0.0610)], [0.0006 * soft, 0.0012 * soft, 0.0006 * soft], n=3, k=0.004 + 0.006 * p["age"], mode="-", sym=True)
    # Ears: a dish with a rolled edge and a lobe.
    R = rot(x=-10, z=-20)
    ell((0.0760, 0.0140, -0.0020), (0.0050, 0.0150, 0.0245), R, k=0.008, sym=True)
    ell((0.0830, 0.0110, 0.0000), (0.0050, 0.0100, 0.0175), R, k=0.004, mode="-", sym=True)
    rim = [h + V(0.0790, 0.0140, -0.0020) + R @ V(0.0010, 0.0140 * math.cos(t), 0.0245 * math.sin(t)) for t in np.radians([200, 150, 110, 70, 30, -10, -50, -80])]
    f.chain([tuple(q) for q in rim], [0.0020, 0.0025, 0.0028, 0.0030, 0.0028, 0.0026, 0.0030, 0.0036], n=3, k=0.004, col=sk, sym=True)
    cone((0.0735, -0.0020, -0.0050), (0.0735, -0.0010, -0.0120), 0.0040, 0.0040, k=0.006, sym=True)
    # Neck.
    m = p["neck"]
    f.chain([tuple(h + V(0, 0.030, -0.050)), (0, 0.021, 1.53), (0, 0.016, 1.42)], [0.0475 * m, 0.0500 * m, 0.068], k=0.03, col=sk)
    f.cone((0.049, 0.026, 1.608), (0.014, -0.036, 1.470), 0.0115, 0.0100, k=0.020, col=sk, sym=True)
    if not p["woman"]:
        f.ell((0, -0.0275 * m, 1.545), (0.0085, 0.0075, 0.0120), k=0.014, col=sk)
    # Nobody is even: the features are off by a hair.
    def uneven(P):
        q = P - h
        eye = np.sqrt((np.abs(q[..., 0]) - EX) ** 2 + (q[..., 1] - EY) ** 2 + (q[..., 2] - EZ) ** 2)
        return ((noise(P, 24, 5) - 0.5) * 0.0012 + (noise(P, 60, 8) - 0.5) * 0.0005) * smoothstep(0.018, 0.028, eye)
    f.disp(uneven)
    if p["age"] > 0.6:
        f.disp(lambda P: wrinkles(P - h) * 0.0011 * p["age"])
    if p["bark"]:
        f.disp(lambda P: (1 - np.abs(np.sin(P[..., 0] * 160 + noise(P, 18, 4) * 7))) ** 2 * 0.0022)
    return f


def wrinkles(q):
    """1 in the lines of the forehead and at the corners of the eyes."""
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]
    out = 0
    for z0, wd in ((0.040, 0.036), (0.050, 0.042), (0.0605, 0.034)):
        d = z - z0 - 0.002 * np.sin(q[..., 0] * 110 + z0 * 900)
        out = out + np.exp(-(d / 0.0011) ** 2) * smoothstep(wd, wd - 0.018, x) * (y < -0.04)
    for a in (-0.35, 0.0, 0.35):  # crow's feet
        d = (z - EZ) - (x - 0.049) * a - a * 0.004
        out = out + 0.8 * np.exp(-(d / 0.0009) ** 2) * smoothstep(0.049, 0.053, x) * smoothstep(0.066, 0.058, x) * (y < -0.02)
    d = x - 0.0055  # the frown
    return out + np.exp(-(d / 0.0011) ** 2) * smoothstep(0.012, 0.018, z) * smoothstep(0.034, 0.026, z) * (y < -0.06)


# ------------------------------------------------------------------ where hair grows (metres inside its edge)

def beard_edge(q, kind):
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]
    front = smoothstep(-0.020, -0.070, y)
    cheek = -0.020 - 0.036 * smoothstep(0.070, 0.030, x) * front - 0.004 * front  # from the sideburn down to the corner of the mouth
    under = z + 0.121 - 0.030 * smoothstep(-0.06, 0.02, y)  # throat
    d = np.minimum(np.minimum(cheek - z, under), 0.010 - y)
    if kind in ("goatee",):
        d = np.minimum(d, 0.0285 - x - 0.10 * np.maximum(-0.080 - z, 0))
    tache = np.minimum(np.minimum(-0.0435 - 0.22 * np.maximum(x - 0.006, 0) - z, z + 0.0590 + 0.62 * np.maximum(x - 0.017, 0)), 0.033 - x)
    tache = np.where(y < -0.055, tache, -1)
    mouth = np.sqrt((np.maximum(x - 0.010, 0) / 1.0) ** 2 + ((z + 0.0640) * 1.45) ** 2) - 0.0155  # lips stay free
    below = np.where(z < -0.064, np.sqrt((x / 1.9) ** 2 + (z + 0.0650) ** 2) - 0.0118, mouth)
    if kind == "tache":
        return tache
    return np.maximum(np.minimum(d, below), tache)


def hair_edge(q, kind):
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]
    s = smoothstep
    line = 0.0740 - 0.004 * s(0.0, 0.03, x) + 0.0065 * s(0.022, 0.036, x) * s(0.060, 0.045, x)  # forehead, a little recession
    line = line - 0.050 * s(-0.052, -0.030, y)  # temple
    line = line - (0.044 if kind == "crop" else 0.020 if kind in ("bun", "braid") else 0.055) * s(-0.026, -0.018, y)  # sideburn
    if kind != "long":
        line = line + 0.057 * s(-0.007, 0.001, y) * s(0.040, 0.030, y)  # over the ear
    line = line - (0.018 if kind == "crop" else 0.034) * s(0.026, 0.050, y)  # nape
    return z - line + (noise(q, 70, 3) - 0.5) * 0.006


def strands(P, flow, fine=1.0):
    """-1..1 ridges that run along the flow (a noise stretched along it)."""
    d = nrm(flow)
    a = nrm(np.cross(d, V(0.31, 0.22, 0.92)))
    b = np.cross(d, a)
    q = np.stack([(P * a).sum(-1) * 330 * fine, (P * b).sum(-1) * 330 * fine, (P * d).sum(-1) * 22], -1)
    return (noise(q, 1.0, 3) + 0.5 * noise(q * 2.1, 1.0, 9)) / 0.75 - 1


# ------------------------------------------------------------------ locks

def locks(name, field, root, flow, length, width, rng, spacing, lift, pal, stations=7, curl=0.10, tries=30000, wave=0.0, tip=1.25, dark=0.62, gravity=0.0, clump=0.0):
    """Ribbons that walk along the flow over the field's surface. root(P, N) -> density 0..1; lift(s) -> height over it (m)."""
    P, _ = S.surface_samples(root[0], tries, rng)
    N = field.normal(P)
    dens = root[1](P, N)
    ok = dens > rng.random(len(P)) * 0.98 + 0.01
    P, N = P[ok], N[ok]
    keep, table = [], {}
    for i, c in enumerate(P):
        k = tuple(np.floor(c / spacing).astype(int))
        near = [j for a in (-1, 0, 1) for b in (-1, 0, 1) for d in (-1, 0, 1) for j in table.get((k[0] + a, k[1] + b, k[2] + d), ())]
        if all(((c - P[j]) ** 2).sum() > spacing ** 2 for j in near):
            table.setdefault(k, []).append(i)
            keep.append(i)
    P, N = P[keep], N[keep]
    n = len(P)
    L = length(P - h) * rng.uniform(0.78, 1.18, n)
    W = width(P - h) * rng.uniform(0.75, 1.25, n)
    # Neighbours lean the same way, single hairs a little on their own.
    lean = (np.stack([noise(P, 45, s) for s in (21, 22, 23)], 1) - 0.5) * 2 * curl * 2.0 + rng.normal(0, curl * 0.5, (n, 3))
    phase = noise(P, 30, 31) * 9
    shade = (0.74 + 0.52 * noise(P, 55, 12)) * rng.uniform(0.84, 1.16, n)
    col = np.array(pal, np.float32)[rng.integers(0, len(pal), n)] * shade[:, None]
    q = P.copy()
    Vt, Nt, Ct, Uv = [], [], [], []
    br = rng.random(n)
    for i in range(stations):
        s = i / (stations - 1)
        nn = field.normal(q, 0.006)
        d = nrm(flow(q, nn) + lean + V(0, 0, -gravity * s))
        d = nrm(d - (d * nn).sum(1, keepdims=True) * nn * (1 - 0.35 * s))
        if wave:
            d = nrm(d + np.cross(nn, d) * (wave * np.sin(phase + s * 7))[:, None])
        side = nrm(np.cross(nn, d))
        at = q - nn * np.clip(field.eval(q), -0.02, 0.02)[:, None] + nn * (lift(s) * (0.7 + 0.6 * br))[:, None]
        wd = W * 0.5 * (0.75 + 0.25 * min(s / 0.3, 1)) * (1 - max(s - 0.3, 0) / 0.7 * 0.55 if s < 1 else 0.10)
        twist = 0.35 * (br - 0.5)
        for off in (-1, 1):
            Vt.append(at + side * (wd * off)[:, None] - nn * (wd * (0.25 + off * twist))[:, None])
            Nt.append(nrm(nn + side * off * 0.45))
            Ct.append(np.clip(col * (dark + (tip - dark) * s ** 0.8), 0, 1))
            Uv.append(np.stack([(off * 0.5 + 0.5) * W * 7 + br * 9, s * L * 7 + br * 5], 1))
        q = q + d * (L / (stations - 1))[:, None]
    Vt, Nt, Ct, Uv = (np.stack(a, 1).astype(np.float32) for a in (Vt, Nt, Ct, Uv))
    m = stations * 2
    # Light at once: the last pair is one point.
    F = []
    for i in range(stations - 1):
        a = i * 2
        F.append((a, a + 2, a + 1))
        if i < stations - 2:
            F.append((a + 1, a + 2, a + 3))
    Vt[:, -2] = (Vt[:, -2] + Vt[:, -1]) / 2
    F = (np.array(F)[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, 3)
    o = S.to_object(name, Vt.reshape(-1, 3), F, mat("fur"), Ct.reshape(-1, 3), Uv.reshape(-1, 2), normals=Nt.reshape(-1, 3))
    o["locks"] = n
    return o


def crumbs(ob):
    """Takes away the little pieces left lying on the skin after trimming."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen, groups = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        seen.add(v)
        group, todo = [v], [v]
        while todo:
            for e in todo.pop().link_edges:
                for w in e.verts:
                    if w not in seen:
                        seen.add(w)
                        group.append(w)
                        todo.append(w)
        groups.append(group)
    most = max(len(g) for g in groups)
    bmesh.ops.delete(bm, geom=[v for g in groups if len(g) < most * 0.04 for v in g], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def plait(b, pts, r, col):
    """Three strands woven round a curve (from the head's middle), thinner downwards, tied at its end."""
    c = S.spline([tuple(h + V(*q)) for q in pts], 14)
    t = np.linspace(0, 1, len(c))
    turn = t * np.linalg.norm(np.diff(c, axis=0), axis=1).sum() / (r * 1.15)
    size = r * (1 - 0.35 * t)
    for i in range(3):
        a = turn + i * 2 * math.pi / 3
        way = c + np.stack([size * 0.62 * np.sin(a), size * 0.36 * np.sin(2 * a), 0 * a], 1)
        b.chain([tuple(q) for q in way], list(size * 0.60), n=1, k=0.0016, col=col)
    end, d = c[-1], nrm(c[-1] - c[-4])
    b.cone(end - d * 0.004, end + d * 0.006, r * 0.72, r * 0.72, k=0.002, col=rgb("#5a4030"))
    b.cone(end + d * 0.006, end + d * 0.040, r * 0.66, r * 0.15, k=0.004, col=col)


def outer(ob):
    """Leaves only outer surfaces: hollows closed in between locks would eat the light model's triangles."""
    me = ob.data
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    T, P = T.reshape(-1, 3), S.verts(ob) - h
    lab = np.arange(len(P))
    while True:
        new = lab.copy()
        low = lab[T].min(1)
        for i in range(3):
            np.minimum.at(new, T[:, i], low)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    vol = np.bincount(lab[T[:, 0]], (P[T[:, 0]] * np.cross(P[T[:, 1]], P[T[:, 2]])).sum(1) / 6, len(P))
    size = np.bincount(lab, minlength=len(P))
    sign = np.sign(vol[np.argmax(size)])  # the biggest piece is an outside
    bad = (vol[lab] * sign < 2e-9) | (size[lab] < 40)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(bad)[0]], context="VERTS")
    bm.to_mesh(me)
    bm.free()


def trim(ob, skin, depth=0.0022):
    """Cuts off what lies under the skin: in the light model it would come through."""
    deep = skin.eval(S.verts(ob)) < -depth
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(deep)[0]], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


# ------------------------------------------------------------------ the whole head

def head(p):
    rng = np.random.default_rng(7)
    f = face(p)
    skin, hair = rgb(p["skin"]), rgb(p["hair"])
    old = rgb("#9a948a")
    kind, style = p["beard"], p["hairs"]
    k = p.get("rough", 1.0)  # coarser for a quick look
    s = smoothstep

    def paint(P, N, col):
        q = P - h
        x = np.abs(q[:, 0])
        n = fbm(P, 26, 4, 4)

        def spot(c, r):
            return np.exp(-(((np.stack([x, q[:, 1], q[:, 2]], 1) - V(*c)) / V(*r)) ** 2).sum(1))
        red = rgb("#a5523c")
        col = mix(col, red, spot((0.045, -0.062, -0.026), (0.018, 0.03, 0.014)) * 0.22)
        col = mix(col, red, spot((0.0, -0.112, -0.028), (0.014, 0.016, 0.010)) * 0.26)
        col = mix(col, red, spot((0.080, 0.014, 0.0), (0.012, 0.03, 0.034)) * 0.22)
        col = mix(col, rgb("#6e4434"), spot((0.030, -0.078, 0.004), (0.020, 0.02, 0.011)) * (0.30 + 0.12 * p["age"]))  # sockets
        up, lo = lids(p, x)
        z = q[:, 2]
        inner = (np.abs(x - EX) < HALF + 0.001) & (q[:, 1] < EY)
        col = mix(col, rgb("#1d1210"), inner * s(0.0029 if p["woman"] else 0.0021, 0.0008 if p["woman"] else 0.0006, np.abs(z - up - 0.0002)) * 0.85)  # lashes
        col = mix(col, rgb("#7a4238"), inner * s(0.0016, 0.0004, np.abs(z - lo)) * 0.55)
        hole = (np.maximum(z - up, lo - z) < 0.0002) & (np.abs(x - EX) < HALF + 0.001) & (q[:, 1] < EY + 0.004)
        col = np.where(hole[:, None], rgb("#6b3f35"), col)  # the moist corners
        # Brows are painted first, a few hairs lie over them.
        col = mix(col, hair * 1.1, brow(q, p) * 0.72)
        if kind != "none":
            e = beard_edge(q, kind if kind not in ("stubble", "tache") else "full")
            col = mix(col, hair * 0.9 + skin * 0.12, s(-0.006, 0.006, e + (noise(P, 260, 2) - 0.5) * 0.008) * (p["stubble"] if kind in ("stubble", "goatee", "tache") else 0.80))
            if kind == "goatee":
                col = mix(col, hair * 0.8 + skin * 0.2, s(-0.004, 0.008, beard_edge(q, "full") + (noise(P, 260, 2) - 0.5) * 0.01) * 0.34)
        e = hair_edge(q, "swept" if style in ("tied", "tonsure", "bald") else style)
        if style == "tonsure":
            e = np.minimum(e, 0.060 - q[:, 2])
        col = mix(col, hair * 0.9 + skin * 0.1, s(-0.005, 0.005 if style != "tied" else 0.014, e + (noise(P, 260, 6) - 0.5) * 0.009) * {"tied": 0.42, "bald": 0.10}.get(style, 0.85))
        if p["age"] > 0.6:
            col = col * (1 - 0.34 * np.clip(wrinkles(q), 0, 1))[:, None]
        if p["woman"]:
            col = mix(col, red, spot((0.046, -0.066, -0.028), (0.016, 0.03, 0.013)) * 0.16)
        if p["woman"]:  # painted lips with a clean edge
            u = np.clip(x / 0.0222, 0, 1.2)
            mid = -0.0632 + 0.0006 * u * u
            top = mid + (0.0068 - 0.0012 * np.exp(-(x / 0.0035) ** 2)) * np.clip(1 - u ** 2.2, 0, 1)
            low = mid - 0.0082 * np.clip(1 - u ** 2.0, 0, 1)
            on = s(0.0006, -0.0006, np.maximum(q[:, 2] - top, low - q[:, 2])) * (q[:, 1] < -0.06) * (u < 1)
            col = mix(col, rgb(p["lip"]) * (0.92 + 0.16 * noise(P * V(1, 1, 0.3), 420, 3))[:, None], on * 0.80)
            col = mix(col, rgb("#4a211c"), s(0.0008, 0.0002, np.abs(q[:, 2] - mid)) * (q[:, 1] < -0.06) * s(1.12, 1.0, u) * 0.55)
        if p["brim"]:  # the shade right under a hat, which the sun's shadow leaves out
            col = col * (1 - 0.62 * s(0.034, 0.060, q[:, 2] + 0.16 * (q[:, 1] + 0.09)))[:, None]
        if p["freckles"]:
            fr = s(0.70, 0.80, noise(P, 420, 9)) * np.clip(spot((0.024, -0.080, -0.018), (0.034, 0.05, 0.020)) * 1.6, 0, 1)
            col = mix(col, rgb("#7a4326"), fr * 0.55)
        if p["bark"]:
            col = mix(col, rgb("#3a3a30"), s(0.4, 0.75, fbm(P * V(4, 4, 1), 25, 4, 3)) * 0.6)
            col = mix(col, rgb("#6e7e3a"), s(0.6, 0.8, fbm(P, 30, 3, 5)) * 0.5)
        pale = rgb("#c79c86")
        if p["scar"] == "brow":
            d = np.abs(q[:, 0] - 0.043 - (z - 0.012) * 0.25) + np.maximum(np.abs(z - 0.010) - 0.030, 0) * 2 + noise(P, 120, 3) * 0.0008
            col = mix(col, pale, s(0.0021, 0.0009, d) * (q[:, 1] < 0) * 0.65)
        if p["scar"] == "cheek":
            for x0, z0, sl, ln in ((-0.040, -0.030, 0.55, 0.026), (0.020, 0.046, -0.5, 0.017)):
                d = np.abs(q[:, 0] - x0 - (z - z0) * sl) + np.maximum(np.abs(z - z0) - ln, 0) * 2 + noise(P, 120, 3) * 0.0008
                col = mix(col, pale, s(0.0023, 0.0009, d) * (q[:, 1] < 0) * 0.7)
        return col * (0.86 + 0.28 * n)[:, None]
    skinned = S.body("face", f, mat("skin"), 0.00135 * k, 260000, paint, uv=9, width=0.0022, ao=0.45)
    out = [skinned]
    out += eyes(p)

    # Hair: a combed mass that swells out of the scalp, locks over it.
    tone = [hair, hair * 1.3, hair * 0.8, hair * 1.12, hair * 0.68 + rgb("#4a3524") * 0.2]
    grey = p["grey"]
    if grey:
        tone = [hair * (1 - g) + old * 0.62 * g for g in np.array([0.05, 0.2, 0.35, 0.5, 0.75, 1.0]) * min(grey * 1.4, 1)]

    FIELD.update(face=f, hair=None, paint=paint, lined=p["age"] > 0.6)
    if style != "bald":
        def hflow(P, N):
            q = P - h
            x, y, z = q[:, 0], q[:, 1], q[:, 2]
            if style == "crop":  # forward and to one side, whirled at the crown
                back = s(0.03, 0.08, y)
                low = s(0.055, 0.02, z)
                return np.stack([0.75 + 0 * x - 0.2 * low, -0.75 + 0.6 * back + low * 0.7, -0.15 - 1.3 * back - 1.3 * low], 1)
            side = np.sign(x) * s(0.0, 0.03, np.abs(x - (0.016 if style != "tied" else 0.0)))
            if style == "tonsure":
                return np.stack([0.2 * np.sign(x), 0.35 + 0 * x, -1 + 0 * x], 1)
            if style in KNOT:
                to = V(*KNOT[style]) - q
                if p["plaits"] == 2:
                    to = np.stack([np.sign(x) * 0.066, 0 * x + 0.050, 0 * x - 0.040], 1) - q
                if p["plaits"] == 1:  # off the forehead over the crown, down only behind
                    to[:, 2] *= s(-0.02, 0.07, y)
                    to[:, 0] *= 0.35
                out_ = nrm(to) + V(0, 0.35, 0)
                loose = (s(0.058, 0.064, np.abs(x)) * s(-0.014, -0.022, y) * s(0.052, 0.038, z) * p["loose"])[:, None]
                return out_ * (1 - loose) + V(0, 0, -1) * loose
            fall = s(0.02, 0.09, y)
            low = s(0.075, 0.0, z)
            edge = s(-0.046, -0.066, y) * s(0.055, 0.075, z)  # off the forehead: up and back
            if style == "long":
                return np.stack([side * (0.60 - 0.60 * low), 0.75 - 0.55 * low - 0.35 * fall, -0.15 - 1.7 * low - 0.8 * fall + 2.2 * edge], 1)
            burn = s(0.004, -0.010, y) * s(0.045, 0.015, z)
            return np.stack([side * 0.24 * (1 - fall) * (1 - burn), (0.95 - 0.55 * fall) * (1 - 0.8 * burn), -0.10 - 1.35 * fall - 0.45 * low - burn + 1.5 * edge], 1)

        thick = {"swept": 0.0125, "crop": 0.0085, "tied": 0.0065, "long": 0.0125, "bun": 0.0135, "braid": 0.0135, "tonsure": 0.0090}[style]
        if p["plaits"] == 2:  # parted: flat on the head
            thick = 0.0090

        def hmask(q):
            e = hair_edge(q, "swept" if style in ("tied", "tonsure") else style)
            if style == "tied":  # shaved round the sides: only the crown is long
                e = np.minimum(e, q[..., 2] - 0.050 - 0.030 * s(0.0, 0.07, q[..., 1]) * 0 + 0.02 * s(0.02, 0.09, q[..., 1]))
            if style == "tonsure":
                e = np.minimum(e, 0.055 - q[..., 2])
            if p["loose"]:  # clear of the ear, the lock hangs before it
                e = np.where((q[..., 1] > -0.028) & (q[..., 1] < 0.034), np.minimum(e, q[..., 2] - 0.034), e)
            if p["hatted"]:  # only what shows under the hat
                e = np.minimum(e, 0.040 - q[..., 2])
            return e

        def hair_field(P):
            q = P - h
            e = hmask(q)
            m = s(-0.001, 0.016, e) * (0.45 + 0.55 * s(0.004, 0.040, e))  # thin where it leaves the skin
            N = nrm(q - V(0, 0.02, 0.02))
            t = thick * m * (0.42 + 0.75 * s(-0.02, 0.09, q[..., 2])) * (1 - 0.5 * s(0.006, -0.006, q[..., 1]) * s(0.045, 0.015, q[..., 2]) * (style != "long")) - 0.003 * (1 - s(-0.001, 0.003, hmask(q)))
            r = strands(P.reshape(-1, 3), hflow(P.reshape(-1, 3), N.reshape(-1, 3))).reshape(P.shape[:-1])
            big = 0
            if style in ("swept", "long", "bun", "braid"):  # parts in thick strands
                big = strands(P.reshape(-1, 3), hflow(P.reshape(-1, 3), N.reshape(-1, 3)), 0.30).reshape(P.shape[:-1]) * {"swept": 0.0034, "long": 0.0040}.get(style, 0.0020) * s(0.0, 0.02, e)
            if style in ("bun", "braid") and p["plaits"] == 1:  # calm in the middle, where the flow turns
                r, big = r * s(0.0, 0.012, np.abs(q[..., 0])), big * s(0.0, 0.016, np.abs(q[..., 0]))
            return f.eval(P) - t - r * 0.0016 * m - big
        hf = Sdf()
        hf.fn(hair_field, h + V(-0.10, -0.115, -0.10), h + V(0.10, 0.145, 0.15), k=0.002, col=hair)
        if style == "tied":  # the knot and a short tail
            hf.ell(h + V(0, 0.122, 0.072), (0.021, 0.019, 0.021), k=0.008, col=hair)
            hf.cone(h + V(0, 0.111, 0.071), h + V(0, 0.114, 0.0715), 0.0165, 0.0165, k=0.002, col=rgb("#5a3c26"))
            hf.chain([tuple(h + V(*q)) for q in ((0, 0.130, 0.066), (0.003, 0.146, 0.030), (0.004, 0.142, -0.020), (0.002, 0.132, -0.058))], [0.0150, 0.0160, 0.0125, 0.0040], k=0.008, col=hair)
        if style == "bun":
            hf.ell(h + V(0, 0.120, 0.030), (0.036, 0.028, 0.034), k=0.006, col=hair)
            hf.chain([tuple(h + V(0.034 * math.sin(a), 0.128 + 0.012 * math.cos(2 * a), 0.030 + 0.032 * math.cos(a))) for a in np.linspace(0, 2 * math.pi, 9)], [0.0095] * 9, n=3, k=0.002, col=hair)
        if p["loose"]:  # a lock at each temple
            hf.chain([tuple(h + V(*q)) for q in ((0.0600, -0.034, 0.066), (0.0700, -0.036, 0.030), (0.0725, -0.036, -0.010), (0.0670, -0.040, -0.048), (0.0600, -0.044, -0.078))], [0.006, 0.0066, 0.0060, 0.0046, 0.0014], n=4, k=0.008, col=hair, sym=True)
        if style == "long":  # hangs over the ears down to the collar
            hf.chain([tuple(h + V(*q)) for q in ((0.062, 0.006, 0.045), (0.0755, 0.016, 0.000), (0.071, 0.024, -0.050), (0.061, 0.030, -0.098))], [0.012, 0.0140, 0.0125, 0.004], n=4, k=0.022, col=hair, sym=True, squash=((1, 0, 0), 0.75))
            hf.chain([tuple(h + V(*q)) for q in ((0.038, 0.072, 0.020), (0.040, 0.066, -0.045), (0.034, 0.066, -0.110))], [0.034, 0.028, 0.010], n=4, k=0.030, col=hair, sym=True)
            hf.ell(h + V(0, 0.080, -0.045), (0.036, 0.022, 0.066), k=0.03, col=hair)

        def hpaint(P, N, c):
            r = strands(P, hflow(P, N), 1.2)
            c = c * (0.72 + 0.40 * r)[:, None] * (0.8 + 0.4 * noise(P, 40, 5))[:, None]
            if grey:
                c = mix(c, old * 0.6, s(0.25, 0.85, noise(P * V(1, 0.3, 0.6), 160, 8)) * grey * 0.8 * (0.4 + 0.6 * s(0.05, 0.0, P[:, 2] - h[2])))
            return c
        cap = S.body("cap", hf, mat("fur"), 0.0021 * k, 60000, hpaint, uv=6, ao=0.4)
        FIELD["hair"] = hf
        outer(cap)
        trim(cap, f)
        out.append(cap)

        def hroot(P, N):
            e = hmask(P - h)
            if style in ("tied", "long") or p["loose"]:
                e = np.where(f.eval(P) > (0.008 if style == "long" or p["loose"] else 0.013), np.maximum(e, 0.02), e)
            if style in KNOT and style != "tied":
                q = P - h
                x = np.abs(q[:, 0])
                e = np.where((x > 0.066) & (q[:, 1] > -0.012) & (q[:, 1] < 0.040) & (q[:, 2] < 0.030), -1, e)  # none on the ears
                if p["plaits"] == 1:
                    e = e - 0.010 * s(-0.040, -0.060, q[:, 1]) * (x < 0.055)
                    e = np.where((x < 0.012) & (q[:, 1] < 0.02), -1, e)  # the parting: the cap alone
                e = np.where((q[:, 2] < -0.048) & (q[:, 1] < 0), -1, e)  # the loose lock ends in a point, not in a brush
            return s(0.0005, 0.006, e)
        over = Sdf()  # hair or, past its edge, skin
        over.eval = lambda P: np.minimum(hf.eval(P), f.eval(P))
        look = {"swept": dict(length=lambda q: 0.018 + 0.060 * s(0.0, 0.07, q[:, 2]) + 0.03 * s(0.03, 0.07, q[:, 1]) * s(0.07, 0.0, q[:, 2]), width=lambda q: 0 * q[:, 0] + 0.0105, spacing=0.0064, lift=lambda t: 0.0003 + 0.0062 * math.sin(math.pi * min(t * 0.75 + 0.05, 1)), curl=0.24, wave=0.22),
                "crop": dict(length=lambda q: 0.020 + 0.018 * s(0.02, 0.1, q[:, 2]), width=lambda q: 0.0060 + 0.0035 * s(0.02, 0.1, q[:, 2]), spacing=0.0056, lift=lambda t: 0.0002 + 0.0085 * t ** 1.3, curl=0.26, wave=0.15),
                "tied": dict(length=lambda q: 0.070 + 0 * q[:, 0], width=lambda q: 0 * q[:, 0] + 0.0085, spacing=0.0066, lift=lambda t: 0.0002 + 0.0020 * math.sin(math.pi * t), curl=0.05, wave=0.03),
                "tonsure": dict(length=lambda q: 0.030 + 0 * q[:, 0], width=lambda q: 0 * q[:, 0] + 0.0080, spacing=0.0062, lift=lambda t: 0.0002 + 0.0060 * t, curl=0.25, wave=0.2),
                "long": dict(length=lambda q: 0.085 + 0 * q[:, 0], width=lambda q: 0 * q[:, 0] + 0.0115, spacing=0.0072, lift=lambda t: 0.0003 + 0.0065 * math.sin(math.pi * min(t * 0.7 + 0.05, 1)), curl=0.20, wave=0.30)}["tied" if style in KNOT else style]
        look["spacing"] *= p["sparse"]
        out.append(locks("hair", over, (cap, hroot), hflow, rng=rng, pal=tone, stations=5 if style != "crop" else 4, **look))

    if style == "braid":
        b = Sdf()
        runs = [[(0, 0.098, -0.015), (0.040, 0.092, -0.068), (0.084, 0.042, -0.120), (0.098, -0.040, -0.165), (0.088, -0.112, -0.250), (0.080, -0.150, -0.380)]] if p["plaits"] == 1 else \
            [[(sx * 0.066, 0.048, -0.030), (sx * 0.080, 0.036, -0.075), (sx * 0.092, 0.000, -0.150), (sx * 0.094, -0.050, -0.240)] for sx in (-1, 1)]
        for run in runs:
            plait(b, run, 0.0185 if p["plaits"] == 1 else 0.0130, hair)
        out.append(S.body("braid", b, mat("fur"), 0.0018 * k, 26000, lambda P, N, c: c * (0.62 + 0.75 * noise(P * V(1, 1, 0.3), 260, 4))[:, None], uv=6, ao=0.5))

    # Beard: the same, out of the face; short at its edge, longest at the chin.
    if kind not in ("none", "stubble"):
        size = {"tache": 0.8, "short": 0.55, "full": 1.0, "long": 1.35, "goatee": 0.75}[kind]

        def bflow(P, N):
            q = P - h
            x = np.abs(q[:, 0])
            ta = (q[:, 2] > -0.064) & (q[:, 1] < -0.055) & (x < 0.037)
            sg = np.sign(q[:, 0])
            t = np.stack([sg * 0.95, 0.35 + 0 * x, -0.45 - 12 * x], 1)
            b = np.stack([-q[:, 0] * 5 * s(-0.04, -0.12, q[:, 2]) + 0 * x, -0.32 * s(0.0, 0.05, x) - 0.05, -1 + 0 * x], 1)
            return np.where(ta[:, None], t, b)

        def deep(q):
            e = beard_edge(q, kind)
            low = s(-0.050, -0.105, q[..., 2]) * s(0.066, 0.020, np.abs(q[..., 0]))
            return s(0.0, 0.012, e), low, e

        def beard_field(P):
            q = P - h
            m, low, e = deep(q)
            t = size * (0.0014 + 0.0040 * s(-0.030, -0.070, q[..., 2]) + 0.0095 * low) * m - 0.003 * (1 - s(-0.001, 0.002, e))
            N = nrm(q - V(0, 0.0, -0.04))
            r = strands(P.reshape(-1, 3), bflow(P.reshape(-1, 3), N.reshape(-1, 3))).reshape(P.shape[:-1])
            return f.eval(P) - t - r * 0.0013 * m
        bf = Sdf()
        bf.fn(beard_field, h + V(-0.09, -0.125, -0.150), h + V(0.09, 0.02, 0.005), k=0.002, col=hair)
        if kind == "long":
            bf.chain([tuple(h + V(*q)) for q in ((0, -0.076, -0.100), (0, -0.084, -0.135), (0, -0.082, -0.172))], [0.031, 0.027, 0.010], k=0.030, col=hair)
            bf.ell(h + V(0.030, -0.058, -0.112), (0.020, 0.022, 0.026), k=0.026, col=hair, sym=True)
        if kind == "goatee":
            bf.chain([tuple(h + V(*q)) for q in ((0, -0.083, -0.100), (0, -0.090, -0.120))], [0.014, 0.004], k=0.014, col=hair)

        def bpaint(P, N, c):
            r = strands(P, bflow(P, N), 1.2)
            c = c * (0.76 + 0.40 * r)[:, None] * (0.8 + 0.4 * noise(P, 50, 5))[:, None]
            if grey:
                c = mix(c, old * 0.65, s(0.2, 0.85, noise(P * V(1, 1, 0.25), 200, 8)) * grey * (0.5 + 0.8 * s(0.03, 0.0, np.abs(P[:, 0]))))
            return c
        mass = S.body("beardmass", bf, mat("fur"), 0.0019 * k, 50000, bpaint, uv=7, ao=0.4)
        outer(mass)
        trim(mass, f)
        crumbs(mass)
        out.append(mass)

        def broot(P, N):
            e = beard_edge(P - h, kind)
            if kind in ("long", "goatee"):
                e = np.where(f.eval(P) > 0.010, np.maximum(e, 0.01), e)
            return s(-0.0005, 0.003, e)
        out.append(locks("beard", bf, (mass, broot), bflow, rng=rng, pal=tone, stations=4, spacing=(0.0050 if kind != "long" else 0.0056) * p["sparse"], curl=0.16, wave=0.12, tip=1.3,
                         length=lambda q: size * (0.005 + 0.007 * s(-0.025, -0.060, q[:, 2]) + 0.018 * s(-0.05, -0.10, q[:, 2])) + 0.004, width=lambda q: 0.0036 + 0.0024 * s(-0.05, -0.10, q[:, 2]),
                         lift=lambda t: 0.0001 + 0.0030 * size * t ** 1.2))

    def bw(P, N):
        return (brow(P - h, p) > 0.45) * 1.0
    out.append(locks("brows", f, (skinned, bw), lambda P, N: np.stack([np.sign(P[:, 0]), 0.3 + 0 * P[:, 0], 0.42 - 13 * np.maximum(np.abs(P[:, 0]) - 0.026, 0)], 1), rng=rng, pal=[hair * 0.8, hair, hair * 1.15] + ([old * 0.7] if grey else []),
                     stations=3, spacing=0.0017, curl=0.16, tries=120000, length=lambda q: 0 * q[:, 0] + 0.0085, width=lambda q: 0 * q[:, 0] + 0.0017, lift=lambda t: 0.0001 + 0.0011 * t, dark=0.8, tip=1.1))
    return out


def brow(q, p):
    x, z = np.abs(q[..., 0]), q[..., 2]
    s = smoothstep
    mid = 0.0185 + 0.17 * np.clip(x - 0.012, 0, 0.026) - 0.42 * np.maximum(x - 0.039, 0)
    half = (0.0021 if p["woman"] else 0.0035) * s(0.0565, 0.030, x) + 0.0004
    return s(half + 0.0008, half - 0.0010, np.abs(z - mid)) * s(0.0095, 0.0135, x) * s(0.056, 0.053, x) * (q[..., 1] < -0.03)


def eyes(p):
    """Two balls, white, iris and pupil painted on: rings of points where the colour changes, sharp without any texture."""
    out = []
    iris = rgb(p["iris"]) * 0.62
    for sx in (-1, 1):
        if p["milky"] and sx == 1:
            iris = rgb("#a9aba4") * 0.8
        seg = 20
        a = np.array([0, 0.0014, 0.0027, 0.0031, 0.0042, 0.0053, 0.0064, 0.0070, 0.0095, 0.0125, 0.0165, 0.0205]) * 1.10 / ER
        rows = len(a) - 1
        b = np.arange(seg) * 2 * math.pi / seg
        A, B = np.meshgrid(a, b, indexing="ij")
        d = np.stack([np.sin(A) * np.cos(B), -np.cos(A), np.sin(A) * np.sin(B)], -1).reshape(-1, 3).astype(np.float32)  # pole = where he looks
        r = A.reshape(-1) * ER / 1.10
        ang = B.reshape(-1)
        s = smoothstep
        col = np.repeat(rgb("#a39584")[None], len(d), 0)
        col = mix(col, rgb("#8a4a3c"), s(0.008, 0.016, r) * 0.55)
        fib = 0.75 + 0.5 * noise(np.stack([np.cos(ang) * 6, np.sin(ang) * 6, r * 60], -1), 1.0, 4)
        ir = iris * fib[:, None] * (0.75 + 0.75 * s(0.0022, 0.0045, r))[:, None]
        ir = mix(ir, iris * 0.16, s(0.0052, 0.0067, r))
        col = np.where((r < 0.0070)[:, None], mix(ir, col, s(0.0065, 0.0070, r)), col)
        col = mix(col, rgb("#8d8f8a") if p["milky"] and sx == 1 else rgb("#070505"), s(0.0031, 0.0026, r))
        col = col * (1 - 0.55 * s(0.0010, 0.0062, d[:, 2] * ER))[:, None]  # shade of the upper lid
        P = h + V(sx * EX, EY, EZ) + d * ER * np.where(r < 0.0064, 1 + 0.018 * (1 - (r / 0.0064) ** 2), 1)[:, None]
        i = np.arange(rows)[:, None] * seg + np.arange(seg)[None]
        j = np.arange(rows)[:, None] * seg + (np.arange(seg)[None] + 1) % seg
        F = np.stack([i, i + seg, j + seg, j], -1).reshape(-1, 4)
        ob = S.to_object("eye%d" % sx, P, F, mat("wet"), col, P[:, [0, 2]] * 9)
        me = ob.data
        n = np.empty(len(me.polygons) * 3, np.float32)
        me.polygons.foreach_get("normal", n)
        if (n.reshape(-1, 3)[seg * 5] @ d[seg * 5]) < 0:
            me.flip_normals()
        ob["locks"] = 1  # not baked
        out.append(ob)
    return out


# ------------------------------------------------------------------ the light version

BUDGET = {"face": 15000, "cap": 6000, "beardmass": 4000, "braid": 1600, "hat": 3000}
DENSER = {"cap": 0.7, "beardmass": 0.9}  # share of the texture


FIELD = {}  # what the light face is made and painted from


def light_face(ob, target):
    """Fewer triangles, but not round the eyes, nose, mouth and ears. It keeps the detailed face's own material and
    paint (no baking: a baked skin got seams and lost its grain) and is shaded with its normals."""
    f, hair = FIELD["face"], FIELD["hair"]
    P, quads = f.mesh(0.0016)
    lo = S.to_object("face_lo", P, quads, ob.data.materials[0])
    if hair is not None:
        trim(lo, hair, 0.0060)
    q = S.verts(lo) - h
    x = np.abs(q[:, 0])

    def near(c, a, b):
        return smoothstep(b, a, np.sqrt(((np.stack([x, q[:, 1], q[:, 2]], 1) - V(*c)) ** 2).sum(1)))
    fine = np.maximum.reduce([near((EX, -0.077, EZ), 0.018, 0.026), 0.85 * near((0.004, -0.098, -0.024), 0.022, 0.032), 0.8 * near((0.010, -0.088, -0.063), 0.018, 0.028),
                              0.75 * near((0.079, 0.012, -0.002), 0.026, 0.034), 0.6 * near((0.030, -0.075, 0.020), 0.020, 0.034), 0.6 * near((0.010, -0.080, 0.050), 0.034, 0.050) * FIELD["lined"]])
    g = lo.vertex_groups.new(name="coarse")
    lv = np.round((1 - fine) * 10).astype(int)
    for v in range(11):
        i = np.nonzero(lv == v)[0]
        if len(i):
            g.add(i.tolist(), 0.3 + 0.07 * v, "REPLACE")
    m = lo.modifiers.new("dec", "DECIMATE")
    m.ratio = target / G.tris(lo)
    m.vertex_group = "coarse"
    m.vertex_group_factor = 1.0
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.modifier_apply(modifier="dec")
    lo.vertex_groups.clear()
    lo.data.polygons.foreach_set("use_smooth", np.ones(len(lo.data.polygons), bool))
    lo.data.normals_split_custom_set_from_vertices(f.normal(S.verts(lo), 0.0015).tolist())
    P = S.verts(lo)
    N = f.normal(P)
    S.set_colour(lo.data, FIELD["paint"](P, N, f.colour(P, 0.0022)) * (0.55 + 0.45 * S.occlusion(f, P, N))[:, None])
    S.box_uv(lo, 9)
    lo["locks"] = 1  # not baked
    return lo


def export(pieces, name, folder):
    arm = H.make_armature()
    counts = [(n, len(o.data.vertices)) for n, o in pieces]
    ob = S.join("Head", [o for _, o in pieces])
    HS.bind(ob, "Head", counts)
    ob.parent = arm
    ob.modifiers.new("rig", "ARMATURE").object = arm
    print("HEAD %s: %d tris" % (name, G.tris(ob)))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(folder, name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir=name + "_textures", export_yup=True,
                              export_vertex_color="MATERIAL", export_animations=False, export_skins=True, export_cameras=False, export_lights=False, export_extras=False)


def light(parts, name, size=2048):
    """The game version of a head: [(name, object)], ready to be joined and bound."""
    face = next(o for o in parts if o.name == "face")
    skin = light_face(face, BUDGET["face"])
    parts = [skin] + [o for o in parts if o is not face]
    bpy.data.objects.remove(face)
    solid = [o for o in parts if "locks" not in o]
    soft = [o for o in parts if "locks" in o]
    names = [o.name for o in solid]
    lows = [G.decimated(o, BUDGET[o.name]) for o in solid]

    def scale(obs, up):
        for o, n in zip(obs, names):
            k = DENSER.get(n, 1.0)
            c = S.verts(o)
            o.data.vertices.foreach_set("co", (c * (k if up else 1 / k)).ravel())
            o.data.update()
    scale(lows, True)
    lows = G.unwrap(lows, size)
    scale(lows, False)
    G.PASSES = [m for m in G.PASSES if m != "glow"]
    im = G.bake("head_" + name, [(lo, [hi]) for lo, hi in zip(lows, solid)], size, 0.0040)
    im.pop("glow", None)
    m = G.baked_material("head_" + name, im)
    pieces = []
    for n, lo in zip(names, lows):
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
        pieces.append((n, lo))
    pieces += [(o.name, o) for o in soft]
    print("  " + ", ".join("%s %d" % (n, G.tris(o)) for n, o in pieces))
    for o in solid:
        bpy.data.objects.remove(o)
    return pieces


def game(parts, name, folder, size=2048):
    export(light(parts, name, size), name, folder)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    folder = next(a[4:] for a in argv if a.startswith("out="))
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), list(VARIANTS))
    os.makedirs(folder, exist_ok=True)
    for v in only:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        made = head({**BASE, **VARIANTS[v], "rough": 1.45 if "look" in argv else 1.0})
        if "look" in argv:
            export([(o.name, o) for o in made], v, folder)
        else:
            game(made, v, folder)
