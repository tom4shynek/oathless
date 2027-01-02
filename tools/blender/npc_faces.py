"""Faces, hair and headwear of the people of the Wildwood: the recipe of hero_faces.py with features of their own for
each person (FACES). Used by npcs.py, which gives them their bodies; run that one."""
import numpy as np

import hero_faces as F
from creatures import mat
from sculpt import rgb

BUDGET = dict(face=8500, cap=3500, beardmass=2600, braid=1600, hat=3600)  # people stand in groups: lighter than the hero

SHE = dict(woman=True, nose=0.78, brow=0.0, jaw=0.80, chin=0.80, wide=0.93, cheek=0.80, lean=0.0, lid=-0.0011, neck=0.84, beard="none", lip="#8f4a42")
# Skin, hair colour and hat come from npcs.LOOKS; here is what the face adds. child = how much bigger the head is for its body.
FACES = {
    "bram": dict(hairs="swept", beard="long", age=1.0, iris="#6b7c86", lean=0.7, cheek=1.1, brow=1.15, nose=1.05, lid=0.0008),
    "joan": dict(SHE, hairs="bun", age=0.15, iris="#4a3220", jaw=0.90, wide=1.02, cheek=1.02, lip="#7a4238", freckles=False),
    "maud": dict(SHE, hairs="bun", age=0.4, iris="#6a5a3a", jaw=0.88, wide=1.00),
    "tor": dict(hairs="bald", beard="short", age=0.35, iris="#5a4630", jaw=1.12, chin=1.12, brow=1.35, wide=1.06, lean=0.1, nose=1.08, neck=1.14),
    "wren": dict(SHE, hairs="braid", hair="#5e3020", loose=1, age=0.0, iris="#5f8258", freckles=True),
    "fenwick": dict(hairs="crop", beard="stubble", age=0.9, iris="#7b919c", jaw=0.95, lean=0.9, cheek=1.12, nose=1.06),
    "edric": dict(hairs="swept", beard="short", age=0.4, iris="#6d7a6c", lean=0.7, cheek=1.08, scar="cheek"),
    "tansy": dict(SHE, hairs="braid", plaits=2, age=0.0, iris="#5b7f9c", nose=0.64, jaw=0.74, chin=0.70, wide=0.96, lid=-0.0014, neck=0.78, lip="#9c5a50", child=1.17),
    "hobb": dict(hairs="crop", beard="stubble", age=0.4, iris="#6a5236", jaw=1.04, wide=1.10, soft=1, stubble=0.7, lean=0.0, chin=1.05, cheek=1.0, nose=1.06, neck=1.08),
    "silas": dict(hairs="long", beard="full", age=0.4, iris="#4a3524", lean=0.4, cheek=1.08, lip="#6f4237"),
    "aldous": dict(hairs="swept", beard="tache", age=0.85, iris="#6f7f8a", jaw=1.04, chin=1.08, lean=0.6, brow=1.15),
    "ysolde": dict(SHE, hairs="bun", age=0.5, iris="#6d7568", lean=0.2),
    "nan": dict(SHE, hairs="long", age=1.0, iris="#5d6a4a", milky=True, lean=0.8, cheek=1.1, nose=0.96, chin=0.95, lip="#7d5048", lid=0.0008),
    "ingrith": dict(SHE, loose=1, hairs="bun", age=0.7, iris="#62748a", lean=0.2, cheek=0.95, nose=0.84),
    "gideon": dict(hairs="crop", beard="stubble", age=0.65, iris="#71808a", lean=0.65, stubble=0.75, cheek=1.08, jaw=0.98, lid=0.0008),
    "rook": dict(hairs="crop", beard="stubble", age=0.1, iris="#5c5a3c", lean=0.3, stubble=0.72, brow=1.15, jaw=1.0),
    "cuthbert": dict(hairs="tonsure", beard="long", age=0.9, iris="#6e8492", wide=1.10, jaw=1.04, soft=1, lean=0.0, cheek=1.0, nose=1.05, neck=1.08),
    "mother_elm": dict(SHE, hairs="long", age=0.0, iris="#8fb05a", bark=True, lip="#5f5a48"),
}


def scarf():
    """Maud's headscarf: from the hairline over the ears to a knot at the nape."""
    h, V, s = F.h, F.V, F.smoothstep
    b = F.Sdf()
    b.ell(h + V(0, 0.022, 0.049), (0.0880, 0.1110, 0.0960), k=0.03)
    b.ell(h + V(0, 0.050, -0.015), (0.0840, 0.0740, 0.0800), k=0.05)
    d = F.Sdf()

    def shell(P):
        q = P - h
        y, z = q[..., 1], q[..., 2]
        edge = 0.060 - 0.105 * s(-0.070, 0.015, y) - 0.030 * s(0.015, 0.060, y)  # its hem, high on the forehead, low behind the ears
        return np.maximum(np.abs(b.eval(P) - 0.0012 * np.sin((y * 0.9 + z) * 150 + F.noise(P, 14, 2) * 7)) - 0.0040, (edge - z) * 0.7)
    d.fn(shell, h + V(-0.12, -0.14, -0.12), h + V(0.12, 0.16, 0.17), k=0.002, col=HAT.colour)
    d.ell(h + V(0, 0.122, -0.030), (0.024, 0.018, 0.020), k=0.010, col=HAT.colour)
    for x in (-1, 1):
        d.chain([tuple(h + V(x * 0.008, 0.126, -0.036)), tuple(h + V(x * 0.022, 0.134, -0.075)), tuple(h + V(x * 0.030, 0.128, -0.115))], [0.010, 0.014, 0.007], k=0.006, col=HAT.colour)
    return [F.S.body("hat", d, mat("cloth"), 0.0030, 9000, lambda P, _, c: c * (0.72 + 0.5 * F.fbm(P, 20, 3))[:, None], uv=6)]


class HAT:  # whose is made now, and its colour
    name, colour = "", None


def cloth(P, N_, c):
    return c * (0.72 + 0.5 * F.fbm(P, 20, 3))[:, None]


def cap():
    """Bram's knitted cap with a turned-up edge."""
    h, V = F.h, F.V
    b = F.Sdf()
    b.ell(h + V(0, 0.016, 0.062), (0.0930, 0.1160, 0.0880), k=0.02)
    d = F.Sdf()

    def low(q):  # its lower edge: over the forehead, down behind
        return 0.056 - 0.034 * F.smoothstep(-0.07, 0.07, q[..., 1])

    def shell(P):
        q = P - h
        a = np.arctan2(q[..., 0], q[..., 1] - 0.016)
        up = q[..., 2] - low(q)
        rib = 0.0011 * np.sin(a * 46)
        fold = 0.0062 * F.smoothstep(0.030, 0.024, up)
        return np.maximum(np.abs(b.eval(P) - 0.5 * fold) - 0.0032 - 0.5 * fold - rib, -up) * 0.8
    d.fn(shell, h + V(-0.13, -0.14, 0.0), h + V(0.13, 0.17, 0.18), k=0.002, col=HAT.colour)
    return [F.S.body("hat", d, mat("cloth"), 0.0028, 9000, cloth, uv=6)]


def wide():
    """The slouched felt hat: one brim, sitting on the brow, a little tilted back so that the face is seen."""
    h, V = F.h, F.V
    c = h + V(0, 0.018, 0.058)
    R = F.rot(x=-9)  # the front up
    crown = F.Sdf()
    crown.ell((0, 0, 0.014), (0.0900, 0.1110, 0.0870), k=0.02)
    d = F.Sdf()

    def shell(P):
        q = (P - c) @ R
        x, y, z = q[..., 0], q[..., 1], q[..., 2]
        a = np.arctan2(x, y)
        far = np.sqrt((x / 0.0900) ** 2 + (y / 0.1110) ** 2) - 1
        dent = 0.010 * np.exp(-((x / 0.020) ** 2)) * F.smoothstep(0.05, 0.10, z)
        top = np.maximum(np.abs(crown.eval(q) + dent) - 0.0030, -z)
        sag = -0.016 * F.smoothstep(0.15, 1.0, far) * (0.7 + 0.5 * np.cos(2 * a)) + 0.006 * np.sin(a * 3 + 1.0) * F.smoothstep(0.2, 1.0, far)
        rim = 0.92 + 0.05 * np.sin(a * 2 + 0.6) + 0.03 * np.sin(a * 5)
        brim = np.maximum.reduce([np.abs(z - sag) - 0.0032, (far - rim) * 0.085, (-0.02 - far) * 0.085])
        return np.minimum(top, brim) * 0.8
    d.fn(shell, c - V(0.21, 0.24, 0.09), c + V(0.21, 0.24, 0.14), k=0.002, col=HAT.colour)

    def band(P):
        q = (P - c) @ R
        return np.maximum(np.abs(crown.eval(q) - 0.0035) - 0.0022, np.abs(q[..., 2] - 0.013) - 0.010) * 0.8
    d.fn(band, c - V(0.13, 0.15, 0.05), c + V(0.13, 0.15, 0.06), k=0.002, col=rgb("#3a2c20"))
    if HAT.name == "hobb":  # a feather
        d.cone(c + R @ V(0.090, 0.030, 0.010), c + R @ V(0.125, 0.095, 0.105), 0.0035, 0.0100, k=0.003, col=rgb("#8a3a2a"), squash=((1, 0, 0), 0.3))
    if HAT.name == "nan":  # dried herbs
        for i, (dx, dz) in enumerate(((0.0, 0.060), (0.018, 0.045), (-0.012, 0.050))):
            d.cone(c + R @ V(0.088, 0.010 + i * 0.012, 0.010), c + R @ V(0.112 + dx, 0.035 + i * 0.022, dz), 0.0022, 0.0060, k=0.003, col=rgb(("#6d7a46", "#8a7a4a", "#5c6a3c")[i]))
    return [F.S.body("hat", d, mat("cloth"), 0.0030, 16000, cloth, uv=6)]


def hood():
    """The hood up, round the hair, down over the shoulders."""
    h, V = F.h, F.V
    s, col = F.Sdf(), HAT.colour
    s.ell(h + V(0, 0.040, 0.050), (0.1220, 0.1620, 0.1360), k=0.03, col=col)
    s.cone(h + V(0, 0.120, 0.110), h + V(0, 0.205, 0.060), 0.065, 0.020, k=0.06, col=col)
    s.chain([tuple(h + V(0, 0.098, -0.045)), (0, 0.050, 1.46)], [0.112, 0.160], k=0.05, col=col)
    s.ell(h + V(0, 0.030, 0.035), (0.1090, 0.1500, 0.1220), k=0.012, mode="-")

    def face(P):  # an oval opening, leaning back towards the throat
        q = P - h
        y = q[..., 1] + 0.030 + 0.25 * (q[..., 2] + 0.02)
        oval = (np.sqrt((q[..., 0] / 0.0860) ** 2 + ((q[..., 2] + 0.012) / 0.1020) ** 2) - 1) * 0.086
        return np.maximum(oval, y)
    s.fn(face, h + V(-0.10, -0.20, -0.13), h + V(0.10, 0.03, 0.11), k=0.012, mode="-")
    s.clip(lambda P: (-(P[..., 1] - h[1]) - 0.094 - 0.35 * np.minimum(P[..., 2] - h[2] - 0.06, 0)) * F.smoothstep(1.50, 1.56, P[..., 2]) - 0.05 * F.smoothstep(1.56, 1.50, P[..., 2]), k=0.006)
    s.ell((0, 0.030, 1.42), (0.150, 0.130, 0.100), k=0.02, mode="-")
    s.clip(lambda P: 1.36 - P[..., 2], k=0.004)
    s.disp(lambda P: np.sin((P[..., 1] - P[..., 2] * 0.6) * 95 + F.noise(P, 9, 2) * 7) * 0.0022 * F.smoothstep(-0.02, 0.05, P[..., 1]))
    return [F.S.body("hat", s, mat("cloth"), 0.0045, 14000, cloth, uv=5)]


def head(name, d, rough=1.0):
    """Detailed parts of the head of `name`; d = their entry in npcs.LOOKS."""
    F.BUDGET.update(BUDGET)
    p = {**F.BASE, "skin": d["skin"], "hair": d["hair"], "sparse": 1.2, "hatted": d.get("hat") in ("cap", "wide", "scarf"), "brim": d.get("hat") == "wide", "rough": rough, **FACES[name]}
    parts = F.head(p)
    if d.get("hat"):
        HAT.name, HAT.colour = name, rgb(d["hatc"])
        parts += {"scarf": scarf, "cap": cap, "wide": wide, "hood": hood}[d["hat"]]()
    return parts
