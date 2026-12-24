"""New heads for the hero, proposals (Blender, headless): one anatomical face with numbers for its features,
lids that really close over the eyes, hair and beard that grow out of the skin instead of sitting on it.

Each variant is the piece "Head" on the hero's skeleton with its own small texture, light enough for the game.
Nothing in the game uses them yet: the chosen one replaces head() of hero_sculpt.py.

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
C.MATS["clay"] = ("none", 0.60, 0.0, 0.0, False)  # clean planes, no grain
C.MATS["strand"] = ("none", 0.72, 0.0, 0.0, False)
EX, EY, EZ = 0.0318, -0.0640, 0.0030  # middle of an eyeball
ER, LID = 0.0128, 0.0030  # its radius, thickness of a lid
HALF = 0.0146  # half the width of the opening

BASE = dict(
    skin="#a87c62", lip="#7f5543", hair="#2e2017", grey=0.0, iris="#5f7466", age=0.4,
    jaw=1.08, chin=1.10, cheek=1.0, lean=0.15, brow=1.0, nose=1.0, bridge=0.0, wide=1.0, lid=0.0, tilt=0.0, neck=1.0,
    hairs="swept", beard="full", scar=None, loose=None, tache=0.0, bent=0.0, browz=0.0, seed=7)
VARIANTS = {
    # Today's hero grown into a character: hair combed back in thick locks, one loose by each ear, full beard with a moustache.
    "a_wanderer": dict(age=0.5, loose="temples", tache=1.0),
    # Younger: short hair with a tousled top, stubble, a straight strong nose.
    "b_hunter": dict(skin="#b08468", hair="#4a3020", iris="#6f8b9c", age=0.25, jaw=1.05, brow=0.95, nose=0.95, hairs="crop", beard="stubble", seed=3),
    # Big northerner: heavy brow and jaw, hair tied back over shaved sides, long beard, great moustache.
    "c_northman": dict(skin="#ad8069", hair="#6b4125", iris="#7f9caa", age=0.55, jaw=1.14, chin=1.15, cheek=1.1, brow=1.35, nose=1.12, bridge=0.0012, wide=1.06, hairs="tied", beard="long", neck=1.10, tache=1.4, seed=5),
    # Old soldier: greying, lined, a nose once broken, scars, short beard.
    "d_veteran": dict(skin="#9f7259", hair="#3a332d", grey=0.75, iris="#7c8886", age=1.0, jaw=1.10, cheek=1.1, lean=0.4, brow=1.25, nose=1.08, bridge=0.0022, bent=0.0020, lid=0.0004, beard="short", scar="cheek", tache=0.8, seed=11),
    # Ranger: long loose hair, a strand in the face, pointed short beard.
    "e_ranger": dict(skin="#9c7259", hair="#2a1e18", iris="#8a7040", age=0.35, jaw=1.04, chin=1.12, cheek=1.1, lean=0.3, brow=1.1, nose=1.0, bridge=0.0010, tilt=0.0006, hairs="long", beard="goatee", loose="face", tache=0.3, seed=2),
}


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
    return mid + (0.0025 - p["lid"]) * a * (1 - 0.12 * u), mid - 0.0037 * a * (1 + 0.15 * u)


#        height, how far the back stands out, half its flat width, half the width at the foot
NOSE = [(0.0150, -0.0800, 0.0042, 0.0110), (0.0065, -0.0834, 0.0037, 0.0106), (-0.0020, -0.0899, 0.0041, 0.0122), (-0.0090, -0.0958, 0.0046, 0.0138), (-0.0180, -0.1008, 0.0043, 0.0150),
        (-0.0260, -0.1050, 0.0050, 0.0160), (-0.0320, -0.1068, 0.0060, 0.0164), (-0.0375, -0.1046, 0.0056, 0.0150), (-0.0440, -0.0960, 0.0045, 0.0125)]


def nose(p):
    """One continuous wedge: a flat back, side planes down to the cheeks, wider over the bone and again at the ball."""
    c = S.spline(NOSE, 8)[::-1]
    n = p["nose"]

    def fn(P):
        q = P - h
        z = q[..., 2]
        back, w, b = (np.interp(z, c[:, 0], c[:, i]).astype(np.float32) for i in (1, 2, 3))
        back = back - p["bridge"] * np.exp(-((z + 0.007) / 0.007) ** 2) - 0.022 * (n - 1) * smoothstep(0.0, -0.028, z)
        x = np.abs(q[..., 0] - p["bent"] * np.exp(-((z + 0.010) / 0.009) ** 2))
        w, b = w * n, b * n
        fall = -0.0715 - back
        u = (x - w) / (b - w)
        soft = 0.16
        down = soft * np.logaddexp(0, u / soft)  # flat, a rounded edge, then a plane
        steep = fall / (b - w) / (1 + np.exp(-u / soft))
        d = (back + 0.0005 * (x / w) ** 2 * (x < w) + fall * down - q[..., 1]) / np.sqrt(1 + steep * steep)
        return np.maximum(np.maximum(d, z - 0.0150), -0.0425 - (q[..., 1] + 0.093) * 0.16 - z)
    return fn


def face(p):
    sk = rgb(p["skin"])
    j, w, n = p["jaw"], p["wide"], p["nose"]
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
    cone((0.0425 * w, 0.012, -0.018), (0.0385 * j, 0.002, -0.060), 0.012, 0.0135 * j, k=0.03, sym=True)
    cone((0.0385 * j, 0.002, -0.060), (0.0205 * j, -0.064, -0.0965), 0.0135 * j, 0.0145 * j, k=0.045, sym=True)
    ell((0.0300 * j, 0.024, -0.056), (0.0190, 0.032, 0.044), k=0.040, sym=True)  # behind it the neck begins, no step
    ell((0, -0.0735, -0.0975 * (0.5 + 0.5 * p["chin"])), (0.0215 * p["chin"], 0.0150, 0.0145), k=0.022)
    cone((0.0405 * w, -0.008, -0.028), (0.0360 * j, -0.016, -0.066), 0.0145, 0.0125, k=0.032, sym=True)  # the chewing muscle fills the side
    # Cheekbones, and the hollow under them.
    ell((0.0440 * w, -0.0490, -0.0215), (0.0185, 0.0165 * p["cheek"], 0.0115), rot(z=-32), k=0.036, sym=True)
    cone((0.0515 * w, -0.040, -0.0175), (0.0650, 0.002, -0.004), 0.0085, 0.0060, k=0.030, sym=True)
    # Brow, sockets, lids over the eyeballs, the opening between them.
    b = p["brow"]
    cone((0.011, -0.0800 - 0.0022 * b, 0.0165), (0.046, -0.0665 - 0.0015 * b, 0.0225), 0.0088 * (0.75 + 0.25 * b), 0.0085, k=0.014, sym=True)
    ell((0, -0.0775 - 0.0012 * b, 0.0195), (0.0130, 0.0105, 0.0100), k=0.014)
    ell((0.0310, -0.0935, 0.0025), (0.0200, 0.0165, 0.0098), k=0.011, mode="-", sym=True)
    f.ell(h + V(EX, EY, EZ), ER + LID, k=0.0075, col=sk * 0.93, sym=True)
    fold = []
    for u in np.linspace(-0.95, 1.12, 7):  # crease of the upper lid
        x = EX + u * HALF
        z = float(lids(p, x)[0]) + 0.0036 - 0.0008 * u * u
        d = V(x - EX, 0, z - EZ)
        fold.append((x, EY - math.sqrt(max((ER + LID) ** 2 - float(d @ d), 2e-5)), z))
    chain(fold, [0.0004, 0.0007, 0.0008, 0.0008, 0.0008, 0.0007, 0.0004], n=2, k=0.0030, mode="-", sym=True)
    ell((0.0320, -0.0655, -0.0140), (0.0190, 0.0105, 0.0105), k=0.016, sym=True)  # the cheek goes on up to the lid
    if p["age"] > 0.9:  # tired eyes
        bag = [(EX + u * 0.013, EY - 0.0125 + 0.004 * u * u, EZ - 0.0125 + 0.0030 * u * u) for u in (-1, 0, 1)]
        chain(bag, [0.0004, 0.0008, 0.0004], n=3, k=0.004, mode="-", sym=True)

    def opening(P):
        q = P - h
        up, lo = lids(p, q[..., 0])
        return np.maximum(np.maximum(q[..., 2] - up, lo - q[..., 2]) * 0.8, q[..., 1] - EY + 0.0040)
    f.fn(opening, h + V(EX - 0.019, -0.10, EZ - 0.010), h + V(EX + 0.019, EY, EZ + 0.010), k=0.0010, sym=True, mode="-")
    # Nose: a wedge, not a stick.
    f.fn(nose(p), h + V(-0.024, -0.118, -0.046), h + V(0.024, -0.060, 0.018), k=0.0075, col=sk)
    ell((0.0034 * n, -0.0992 - 0.010 * (n - 1), -0.0330), (0.0064 * n, 0.0074 * n, 0.0072 * n), k=0.0055, sym=True)  # two domes make the ball
    ell((0.0120 * n, -0.0905, -0.0350), (0.0056 * n, 0.0106, 0.0068 * n), rot(z=16), k=0.0050, sym=True)  # wings
    chain([(0.0108 * n, -0.1000, -0.0296), (0.0150 * n, -0.0945, -0.0274), (0.0186 * n, -0.0865, -0.0296), (0.0190 * n, -0.0805, -0.0370)], [0.0003, 0.0007, 0.0008, 0.0004], n=3, k=0.0035, mode="-", sym=True)
    ell((0, -0.0965, -0.0405), (0.0028, 0.0085, 0.0036), k=0.0045)  # the partition
    ell((0.0070 * n, -0.0952, -0.0416), (0.0031, 0.0062, 0.0030), rot(z=22), k=0.0022, mode="-", sym=True)
    # Mouth.
    lip = rgb(p["lip"])
    ell((0, -0.0650, -0.0600), (0.0310, 0.0265, 0.0250), k=0.026)
    cone((0, -0.0990, -0.0430), (0, -0.0975, -0.0530), 0.0012, 0.0018, k=0.005, mode="-")
    chain([(0.0030, -0.0905, -0.0572), (0.0120, -0.0868, -0.0588), (0.0265, -0.0765, -0.0636)], [0.0033, 0.0030, 0.0012], n=3, k=0.005, col=lip, sym=True)
    chain([(0.0000, -0.0880, -0.0684), (0.0100, -0.0860, -0.0678), (0.0235, -0.0768, -0.0652)], [0.0041, 0.0037, 0.0014], n=3, k=0.005, col=lip, sym=True)
    chain([(0.0000, -0.0975, -0.0632), (0.0060, -0.0955, -0.0628), (0.0140, -0.0915, -0.0634), (0.0285, -0.0795, -0.0648)], [0.0014, 0.0014, 0.0012, 0.0007], n=3, k=0.0022, mode="-", sym=True)
    ell((0, -0.0945, -0.0820), (0.0150, 0.0062, 0.0040), k=0.010, mode="-")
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
    f.ell((0, -0.0275 * m, 1.545), (0.0085, 0.0075, 0.0120), k=0.014, col=sk)
    def hollow(P):  # under the cheekbone, fading out all round
        q = P - h
        a = (np.abs(q[..., 0]) - 0.060) / 0.022, (q[..., 1] + 0.040) / 0.024, (q[..., 2] + 0.048) / 0.017
        return (0.0010 + 0.0050 * p["lean"]) * np.exp(-(a[0] ** 2 + a[1] ** 2 + a[2] ** 2))
    f.disp(hollow)
    f.disp(lambda P: wrinkles(P - h) * (0.0004 + 0.0013 * p["age"]))
    return f


def wrinkles(q):
    """1 in the lines of the face: forehead, frown, corners of the eyes, across the nose, down the cheeks."""
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]
    s, front, out = smoothstep, q[..., 1] < -0.030, 0

    def line(pts, w):  # a cut along some points in the front view, fading to its ends
        best, at = np.full(x.shape, 9.0, np.float32), np.zeros(x.shape, np.float32)
        n = len(pts) - 1
        for i in range(n):
            a, b = np.array(pts[i], np.float32), np.array(pts[i + 1], np.float32)
            u = np.clip(((x - a[0]) * (b - a)[0] + (z - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1)
            d = np.hypot(x - a[0] - u * (b - a)[0], z - a[1] - u * (b - a)[1])
            at = np.where(d < best, (i + u) / n, at)
            best = np.minimum(best, d)
        return np.exp(-(best / w) ** 2) * s(0, 0.25, at) * s(1.0, 0.7, at)
    for z0, wd, a in ((0.0365, 0.034, 0.9), (0.0465, 0.041, 1.0), (0.0570, 0.032, 0.8)):
        d = z - z0 - 0.0022 * np.sin(q[..., 0] * 105 + z0 * 900) - 0.004 * s(0.0, 0.03, x)
        out = out + a * np.exp(-(d / 0.0021) ** 2) * s(wd, wd - 0.02, x)
    out = out + 1.1 * line([(0.0040, 0.008), (0.0058, 0.018), (0.0052, 0.030), (0.0070, 0.036)], 0.0020)  # frown
    for a, b in (((0.0470, 0.0060), (0.0620, 0.0140)), ((0.0485, 0.0015), (0.0650, 0.0020)), ((0.0490, -0.0025), (0.0630, -0.0085))):
        out = out + line([(a[0] - 0.004, a[1]), a, b], 0.0014)
    out = out + 0.6 * line([(0.0000, 0.0045), (0.0060, 0.0050), (0.0110, 0.0020)], 0.0011)
    out = out + 0.45 * line([(0.0380, -0.0330), (0.0420, -0.0430), (0.0430, -0.0540), (0.0410, -0.0650)], 0.0018)  # cheek
    out = out + 1.5 * line([(0.0180, -0.0330), (0.0245, -0.0430), (0.0310, -0.0560), (0.0335, -0.0700)], 0.0030)  # from the nose past the mouth
    return out * front


# ------------------------------------------------------------------ where hair grows (metres inside its edge)

def beard_edge(q, kind):
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]
    front = smoothstep(-0.020, -0.070, y)
    cheek = -0.020 - 0.036 * smoothstep(0.070, 0.030, x) * front - 0.004 * front  # from the sideburn down to the corner of the mouth
    under = z + 0.121 - 0.030 * smoothstep(-0.06, 0.02, y)  # throat
    d = np.minimum(np.minimum(cheek - z, under), (0.028 if kind == "stubble" else 0.007) - y - 0.35 * np.maximum(-0.045 - z, 0))
    if kind in ("goatee",):
        d = np.minimum(d, 0.0285 - x - 0.10 * np.maximum(-0.080 - z, 0))
    tache = np.minimum(np.minimum(-0.0435 - 0.22 * np.maximum(x - 0.006, 0) - z, z + 0.0590 + 0.62 * np.maximum(x - 0.017, 0)), 0.033 - x)
    tache = np.where(y < -0.055, tache, -1)
    mouth = np.sqrt((np.maximum(x - 0.010, 0) / 1.0) ** 2 + ((z + 0.0640) * 1.45) ** 2) - 0.0155  # lips stay free
    below = np.where(z < -0.064, np.sqrt((x / 1.9) ** 2 + (z + 0.0650) ** 2) - 0.0118, mouth)
    return np.maximum(np.minimum(d, below), tache)


def hair_edge(q, kind):
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]
    s = smoothstep
    line = 0.0690 - 0.0045 * np.exp(-(x / 0.011) ** 2) + 0.0065 * s(0.022, 0.036, x) * s(0.060, 0.045, x)  # forehead, a little recession
    line = line - 0.050 * s(-0.052, -0.030, y)  # temple
    line = line - (0.044 if kind == "crop" else 0.055) * s(-0.026, -0.018, y)  # sideburn
    if kind != "long":
        line = line + 0.057 * s(-0.007, 0.001, y) * s(0.040, 0.030, y)  # over the ear
    line = line - (0.018 if kind == "crop" else 0.034) * s(0.026, 0.050, y)  # nape
    return z - line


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


# ------------------------------------------------------------------ hair as a sculptor makes it: big solid locks with grooves and a point

class Strands:
    """Tapered, flattened, grooved bodies along curves. eval -> distance, how far along (0 root .. 1 tip), ridge 0..1, which."""
    SEG = 12

    def __init__(self):
        self.items = []

    def add(self, pts, up, w, flat=0.42, tone=1.0, root=0.55, seed=0):
        c = S.spline([tuple(q) for q in pts], 5).astype(np.float32) if len(pts) < 8 else np.asarray(pts, np.float32)
        at = np.linspace(0, len(c) - 1, self.SEG + 1)
        c = np.stack([np.interp(at, np.arange(len(c)), c[:, i]) for i in range(3)], 1).astype(np.float32)
        up = np.broadcast_to(np.asarray(up, np.float32), (len(up), 3) if np.ndim(up) > 1 else c.shape)
        if len(up) != len(c):
            iu = np.linspace(0, len(up) - 1, len(c))
            up = np.stack([np.interp(iu, np.arange(len(up)), up[:, i]) for i in range(3)], 1)
        t = nrm(np.gradient(c, axis=0))
        up = nrm(up - t * (up * t).sum(1, keepdims=True))
        s = np.linspace(0, 1, len(c))
        half = 0.5 * w * np.minimum(root + 2.2 * s, 1) * (1 - 0.93 * np.clip((s - 0.35) / 0.65, 0, 1) ** 1.5)
        m = w * 0.5 + 0.010
        self.items.append((c, np.cross(t, up).astype(np.float32), up.astype(np.float32), half.astype(np.float32), flat, tone, seed, c.min(0) - m, c.max(0) + m))

    def eval(self, P, k=0.0016):
        shape = P.shape[:-1]
        Q = np.asarray(P, np.float32).reshape(-1, 3)
        n = len(Q)
        D, T, R, I = np.full(n, 0.05, np.float32), np.zeros(n, np.float32), np.ones(n, np.float32), np.full(n, -1, np.int32)
        for j, (c, side, up, half, flat, tone, seed, lo, hi) in enumerate(self.items):
            i = np.nonzero(((Q > lo) & (Q < hi)).all(1))[0]
            for i in np.array_split(i, max(1, len(i) // 200000)):
                if not len(i):
                    continue
                q = Q[i]
                a, ab = c[:-1], c[1:] - c[:-1]
                l2 = (ab * ab).sum(1)
                u = np.clip((q @ ab.T - (a * ab).sum(1)) / l2, 0, 1)
                d2 = (q * q).sum(1)[:, None] - 2 * (q @ a.T) + (a * a).sum(1) - 2 * u * (q @ ab.T - (a * ab).sum(1)) + u * u * l2
                b = d2.argmin(1)
                f = u[np.arange(len(i)), b][:, None]
                e = q - (a[b] + f * ab[b])
                sd, un = side[b] * (1 - f) + side[b + 1] * f, up[b] * (1 - f) + up[b + 1] * f
                w = half[b] * (1 - f[:, 0]) + half[b + 1] * f[:, 0]
                x, y = (e * sd).sum(1), (e * un).sum(1)
                z = np.sqrt(np.maximum((e * e).sum(1) - x * x - y * y, 0))
                ux, h2 = x / w, w * flat + 0.0006
                k0 = np.sqrt(ux * ux + (y / h2) ** 2 + (z / w) ** 2)
                k1 = np.sqrt((x / w ** 2) ** 2 + (y / h2 ** 2) ** 2 + (z / w ** 2) ** 2)
                d = k0 * (k0 - 1) / np.maximum(k1, 1e-6)
                # Two or three deep grooves and fine ones between, as if drawn with a comb.
                along = (b + f[:, 0]) / self.SEG
                g = np.abs(np.sin(ux * 2.5 + seed * 1.7 + 0.5 * np.sin(along * 4 + seed)))
                fine = np.abs(np.sin(ux * 7.3 + seed * 2.9 + 0.7 * np.sin(along * 5 + seed * 3)))
                rd = np.minimum(g * 1.7, 1) * (0.75 + 0.25 * np.minimum(fine * 1.8, 1))
                d = d + (1 - rd) * w * 0.17
                old = D[i]
                near = d < old
                hh = np.maximum(k - np.abs(old - d), 0) / k
                D[i] = np.minimum(old, d) - hh * hh * k * 0.25
                T[i] = np.where(near, along, T[i])
                R[i] = np.where(near, rd * smoothstep(0, 0.0016, np.abs(old - d) + 0.0002), R[i] * smoothstep(0, 0.0016, np.abs(old - d) + 0.0002))
                I[i] = np.where(near, j, I[i])
        return D.reshape(shape), T.reshape(shape), R.reshape(shape), I.reshape(shape)

    def into(self, sdf, k):
        lo, hi = np.min([a[7] for a in self.items], 0), np.max([a[8] for a in self.items], 0)
        sdf.fn(lambda P: self.eval(P)[0], lo, hi, k=k, col=V(1, 1, 1))


def walk(skin, bare, starts, flow, length, lift, stick=None, steps=14):
    """Curves over the skin from the given places; where stick falls to 0 they hang free. -> points, ups (lock, step, 3)"""
    q = np.array(starts, np.float32)
    n = len(q)
    L = np.broadcast_to(np.asarray(length, np.float32), (n,))
    out, ups = [], []
    for i in range(steps + 1):
        s = i / steps
        nn = bare.normal(q, 0.010)
        hold = 1.0 if stick is None else stick(s, q - h)
        want = np.broadcast_to(lift(s), (n,))
        e = skin.eval(q)
        gap = want - e
        gap = np.where(gap > 0, gap, gap * hold)
        q = q + nn * np.clip(gap, -0.01, 0.01)[:, None]
        out.append(q)
        ups.append(nn)
        d = nrm(flow(q, nn, s))
        d = nrm(d - nn * (d * nn).sum(1, keepdims=True) * np.reshape(hold, (-1, 1)))
        q = q + d * (L / steps)[:, None]
    P = np.stack(out, 1)
    P[:, 1:-1] = (P[:, :-2] + 2 * P[:, 1:-1] + P[:, 2:]) / 4
    return P, np.stack(ups, 1)


def ray(f, o, d, reach=0.16):
    """First meeting with the field from o along d."""
    o, d = np.array(o, np.float32), nrm(np.array(d, np.float32))
    t = np.linspace(0, reach, 640)[:, None]
    e = f.eval(o + t * d)
    i = np.nonzero(e < 0)[0]
    return o + d * t[i[0] if len(i) else np.argmin(e)]


def front(f, x, z):
    return ray(f, h + V(x, -0.150, z), (0, 1, 0))


def around(f, az, z=None, el=None):
    """On the skin at an angle from the front (degrees, + = his left): at a height, or an elevation from the skull's middle."""
    a = math.radians(az)
    if el is None:
        d = V(math.sin(a), -math.cos(a), 0)
        return ray(f, h + V(0, -0.005, z) + d * 0.15, -d)
    e = math.radians(el)
    d = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
    return ray(f, h + V(0, 0.020, 0.045) + d * 0.16, -d)


def bare_head(p):
    """Skull, jaw and neck without features: where hair lies."""
    f = Local()
    f.ell(h + V(0, 0.022, 0.047), (0.0755, 0.095, 0.082), k=0.03)
    f.ell(h + V(0, -0.030, 0.050), (0.0605, 0.0525, 0.052), k=0.04)
    f.ell(h + V(0, -0.020, -0.035), (0.0610, 0.062, 0.072), k=0.04)
    f.ell(h + V(0, -0.052, -0.080), (0.036 * p["jaw"], 0.034, 0.030), k=0.04)
    f.cone(h + V(0, 0.030, -0.050), h + V(0, 0.030, -0.20), 0.050, 0.055, k=0.04)
    return f


# ------------------------------------------------------------------ the whole head

def head(p):
    f, bare = face(p), bare_head(p)
    skin, hair = rgb(p["skin"]), rgb(p["hair"])
    old = rgb("#a39d92")
    kind, style = p["beard"], p["hairs"]
    k = p.get("rough", 1.0)  # coarser for a quick look
    s = smoothstep
    rng = np.random.default_rng(p["seed"])

    def paint(P, N, col):
        q = P - h
        x, z = np.abs(q[:, 0]), q[:, 2]
        n = fbm(P, 22, 3, 4)

        def spot(c, r):
            return np.exp(-(((np.stack([x, q[:, 1], z], 1) - V(*c)) / V(*r)) ** 2).sum(1))
        red, deep = rgb("#a34a34"), rgb("#5a3226")
        col = mix(col, red, spot((0.046, -0.060, -0.024), (0.022, 0.035, 0.018)) * 0.30)
        col = mix(col, red, spot((0.0, -0.106, -0.030), (0.017, 0.022, 0.014)) * 0.36)
        col = mix(col, red, spot((0.080, 0.014, 0.0), (0.014, 0.03, 0.034)) * 0.30)
        # The shade round the eyes makes the look: dark under the brow and at the nose, softer below.
        col = mix(col, deep, spot((0.030, -0.078, 0.0090), (0.021, 0.03, 0.0075)) * 0.62)
        col = mix(col, deep, spot((0.0175, -0.080, 0.0040), (0.008, 0.03, 0.0100)) * 0.40)
        col = mix(col, deep, spot((0.032, -0.074, -0.0060), (0.019, 0.03, 0.0065)) * 0.26)
        col = mix(col, deep, spot((0.066, -0.040, -0.040), (0.016, 0.03, 0.020)) * 0.20)  # below the cheekbone
        up, lo = lids(p, x)
        inner = (np.abs(x - EX) < HALF + 0.0022) & (q[:, 1] < EY)
        col = mix(col, rgb("#150d0b"), inner * s(0.0030, 0.0012, np.abs(z - up - 0.0006)) * 0.95)  # upper lashes, a strong line
        col = mix(col, rgb("#4a2820"), inner * s(0.0018, 0.0005, np.abs(z - lo)) * 0.75)
        hole = (np.maximum(z - up, lo - z) < 0.0002) & (np.abs(x - EX) < HALF + 0.001) & (q[:, 1] < EY + 0.004)
        col = np.where(hole[:, None], rgb("#4f2c25"), col)
        shade = hair * 0.55 + skin * 0.28
        if kind != "none":
            e = beard_edge(q, kind)
            dots = 0.86 + 0.5 * (noise(P, 420, 5) - 0.5)
            col = mix(col, shade if kind == "stubble" else hair * 0.7 + skin * 0.1, s(-0.010, 0.012, e) * s(0.026, -0.030, q[:, 1]) * (dots if kind == "stubble" else 0.85))
            if kind == "goatee":
                col = mix(col, shade, s(-0.006, 0.010, beard_edge(q, "stubble")) * s(0.026, -0.030, q[:, 1]) * 0.62)
        e = hair_edge(q, style if style != "tied" else "swept")
        col = mix(col, hair * 0.7 + skin * 0.1, s(-0.004, 0.006 if style != "tied" else 0.016, e) * (0.9 if style != "tied" else 0.68))
        col = mix(col, col * V(0.62, 0.44, 0.38), np.clip(wrinkles(q), 0, 1) * (0.20 + 0.35 * p["age"]))
        cave = np.clip(1 - f.eval(P + N * 0.006) / 0.006, 0, 1)
        ridge = np.clip(1 + f.eval(P - N * 0.008) / 0.008, 0, 1)
        col = mix(col, col * V(0.60, 0.42, 0.36), np.clip(cave * 1.4 - 0.10, 0, 1) * 0.55) * (1 + 0.40 * ridge)[:, None]
        if p["scar"] == "cheek":
            for x0, z0, sl, ln in ((-0.040, -0.024, 0.55, 0.026), (0.034, 0.030, -0.35, 0.022)):
                d = np.abs(q[:, 0] - x0 - (z - z0) * sl) + np.maximum(np.abs(z - z0) - ln, 0) * 2 + noise(P, 120, 3) * 0.0008
                col = mix(col, rgb("#cf9f88"), s(0.0032, 0.0012, d) * (q[:, 1] < 0) * 0.75)
        m = fbm(P, 70, 3, 9)
        col = mix(col, col * V(1.10, 0.86, 0.80), s(0.45, 0.75, noise(P, 34, 13)) * 0.45)
        return col * (0.82 + 0.20 * n + 0.16 * m)[:, None]
    skinned = S.body("face", f, mat("clay"), 0.00125 * k, 260000, paint, uv=9, width=0.0022, ao=0.35)
    out = [skinned] + eyes(p)

    tones = [0.86, 1.0, 1.12, 0.94, 1.06]
    grey = p["grey"]

    def add(st, P, U, w, flat=0.42, root=0.55):
        w = np.broadcast_to(w, (len(P),))
        for a, b, c in zip(P, U, w):
            st.add(a, b, float(c) * rng.uniform(0.92, 1.12), flat, tones[int(rng.integers(5))], root, float(rng.uniform(0, 9)))

    def painter(st, white):
        """Dark at the root and in the grooves, light on the ridges and towards the tip."""
        tone = np.array([a[5] for a in st.items] + [0.8], np.float32)

        def go(P, N, c):
            d, t, r, i = st.eval(P)
            i = np.where(d > 0.0025, -1, i)
            t, r = np.where(i < 0, 0.2, t), np.where(i < 0, 0.45, r)
            v = tone[i] * (0.62 + 0.52 * t) * (0.50 + 0.62 * r)
            c = hair * v[:, None] * np.where(i < 0, 0.6, 1.0)[:, None]
            if grey:
                pick = np.where(i >= 0, np.modf(np.sin(i * 12.99) * 43758.5)[0] * 0.5 + 0.5, 0.4)
                c = mix(c, old * v[:, None] * 0.75, np.clip(grey * white(P - h) + (pick - 0.5) * 0.7, 0, 1))
            return c
        return go

    # Hair
    hf, st = Sdf(), Strands()

    def hmask(q):
        e = hair_edge(q, "swept" if style == "tied" else style)
        return np.minimum(e, q[..., 2] - 0.052 + 0.25 * np.maximum(q[..., 1] - 0.03, 0)) if style == "tied" else e
    base = {"swept": 0.0060, "crop": 0.0045, "tied": 0.0035, "long": 0.0065}[style]

    def cap(P):
        e = hmask(P - h)
        return f.eval(P) - base * s(-0.002, 0.022, e) + 0.007 * (1 - s(-0.004, 0.003, e))
    hf.fn(cap, h + V(-0.10, -0.115, -0.10), h + V(0.10, 0.145, 0.15), k=0.002, col=hair)

    over = Sdf()  # locks lie on the cap
    over.eval = lambda P: np.minimum(f.eval(P), hf_cap.eval(P))
    hf_cap = Sdf()
    hf_cap.ops = list(hf.ops)

    def line(az):  # the hairline at an angle
        for el in np.arange(-45, 88, 1.0):
            q = around(bare, az, el=el)
            if hmask(q - h) > 0.001 and q[2] - h[2] > 0.046:
                return q
        return q
    sides = lambda *a: [x for b in a for x in (b, -b)]  # noqa: E731

    def comb(P, N, t):  # back over the skull, then down
        q = P - h
        back, low = s(0.02, 0.085, q[:, 1]), s(0.070, 0.010, q[:, 2])
        return np.stack([q[:, 0] * 1.0 * (1 - back) * s(0.09, 0.05, q[:, 2]) * s(-0.060, -0.030, q[:, 1]) - 1.5 * q[:, 0] * s(0.05, 0.09, q[:, 2]) * s(-0.02, 0.05, q[:, 1]) - q[:, 0] * 2 * back * low, 1 - 0.75 * back, -0.05 - 1.5 * back - 0.50 * low * s(-0.060, -0.030, q[:, 1]) + 0.7 * s(-0.045, -0.065, q[:, 1])], 1)
    burn = lambda P, N, t: np.stack([0 * P[:, 0], 0.12 + 0 * P[:, 0], -1 + 0 * P[:, 0]], 1)  # noqa: E731
    if style == "swept":
        for el, a, L, w in ((-36, sides(150, 167) + [180], 0.032, 0.020), (-20, sides(150, 170), 0.045, 0.022), (2, sides(118, 134, 150, 166) + [180], 0.070, 0.024), (26, sides(98, 114, 130, 146, 163) + [180], 0.080, 0.026), (52, sides(110, 140) + [180], 0.085, 0.028)):
            X, U = walk(over, bare, [around(bare, z, el=el) for z in a], comb, L * rng.uniform(0.9, 1.1, len(a)), lambda t: -0.001 + 0.007 * t)
            add(st, X, U, w)
        a = np.array([-80, -69, -58, -47, -37, -27, -17, -7, 4, 14, 24, 34, 45, 57, 69, 80])
        rise = 0.010 * np.exp(-((a - 6) / 42.0) ** 2)
        X, U = walk(over, bare, [line(z) for z in a], comb, np.where(np.abs(a) > 55, 0.125, 0.180) * rng.uniform(0.86, 1.08, len(a)), lambda t: -0.001 + rise * math.sin(math.pi * min(t * 1.3 + 0.03, 1)) + 0.0045 * min(t * 5, 1))
        add(st, X, U, 0.0235, 0.46)
        X, U = walk(over, bare, [around(bare, z, z=0.040) for z in sides(74, 84)], burn, 0.060, lambda t: 0.001 + 0.002 * t)
        add(st, X, U, 0.016)
    if style == "crop":
        def down(P, N, t):
            return np.stack([0 * P[:, 0], 0.9 - 0.8 * s(0.02, 0.09, P[:, 1] - h[1]), -0.70 + 0 * P[:, 0]], 1)
        for el, a, L in ((-36, sides(150, 167) + [180], 0.026), (-22, sides(152, 170), 0.034), (-4, sides(126, 142, 158) + [174, -174], 0.040), (14, sides(98, 113, 128, 143, 158) + [173, -173], 0.044), (48, sides(72, 90), 0.050), (34, sides(64, 80, 96, 112, 128, 144, 160) + [176, -176], 0.050)):
            X, U = walk(over, bare, [around(bare, z + rng.uniform(-4, 4), el=el + rng.uniform(-3, 3)) for z in a], down, L * rng.uniform(0.85, 1.2, len(a)), lambda t: -0.001 + 0.0070 * t)
            add(st, X, U, 0.019, 0.40)
        X, U = walk(over, bare, [line(z) for z in sides(62, 72)], down, 0.050, lambda t: 0.000 + 0.006 * t)
        add(st, X, U, 0.017, 0.40)
        X, U = walk(over, bare, [around(bare, z, z=0.036) for z in sides(76, 85)], burn, 0.042, lambda t: 0.0005 + 0.002 * t)
        add(st, X, U, 0.0135, 0.40)

        def tousle(P, N, t):  # up and back, falling to one side
            q = P - h
            return np.stack([0.30 + 1.0 * q[:, 0], 1.0 + 0 * q[:, 0], 0.15 + 0.6 * s(-0.045, -0.065, q[:, 1]) - 0.6 * s(0.03, 0.09, q[:, 1])], 1)
        free = lambda t, q: 1 - s(0.5, 1.0, t)  # noqa: E731
        for el, a, L, up in ((58, range(100, 261, 26), 0.056, 0.008), (78, range(0, 360, 45), 0.062, 0.006), (60, range(-95, 96, 19), 0.064, 0.009), (42, range(-76, 77, 15), 0.062, 0.010)):
            a = np.array(a) + rng.uniform(-5, 5, len(a))
            X, U = walk(over, bare, [around(bare, z, el=el + rng.uniform(-4, 4)) for z in a], tousle, L * rng.uniform(0.95, 1.4, len(a)), lambda t: -0.001 + up * t, free)
            add(st, X, U, 0.0215, 0.44)
        a = np.array([-58, -49, -40, -31, -22, -13, -4, 5, 14, 23, 32, 41, 50, 58])
        hi = (0.012 * np.exp(-((a + 10) / 36.0) ** 2) + 0.005) * rng.uniform(0.75, 1.25, len(a))
        X, U = walk(over, bare, [line(z) for z in a], tousle, (0.056 + 0.5 * hi) * rng.uniform(0.85, 1.15, len(a)), lambda t: -0.001 + hi * min(t * 1.5, 1), free)
        add(st, X, U, 0.0205, 0.48)
    if style == "tied":
        knot = h + V(0, 0.124, 0.074)

        def to(P, N, t):
            return knot - P
        a = np.array([-72, -60, -49, -38, -28, -18, -9, 0, 9, 18, 28, 38, 49, 60, 72] + sides(88, 108, 130, 155))
        q = np.array([line(z) for z in a])
        X, U = walk(over, bare, q, to, np.linalg.norm(knot - q, axis=1) * 1.13, lambda t: 0.000 + 0.0055 * math.sin(math.pi * min(t * 0.9 + 0.08, 1)))
        add(st, X, U, 0.0225 + 0.0045 * np.exp(-(a / 40.0) ** 2), 0.36, 0.55)
        hf.ell(knot + V(0, 0.002, 0), (0.019, 0.017, 0.019), k=0.004, col=hair)
        for i, (x, y) in enumerate(((0, 0.012), (0.012, 0.004), (-0.012, 0.004), (0.006, 0.010), (-0.006, 0.010))):
            st.add([knot + V(x * 0.5, 0.004 + y * 0.3, 0.004), knot + V(x, 0.022 + y * 0.6, -0.022), knot + V(x * 1.4, 0.026 + y * 0.4, -0.068), knot + V(x * 0.7, 0.016 + y * 0.3, -0.112 - 0.016 * (i % 2))], V(x * 40, 1, 0.3), 0.021, 0.5, tones[i], 0.6, i * 2.3)
    if style == "long":
        def fall(P, N, t):  # back off the forehead, over the side, then straight down behind the temple
            q = P - h
            sg = np.where(q[:, 0] >= 0, 1, -1)
            low, ahead = s(0.095, 0.040, q[:, 2]) * s(-0.050, -0.022, q[:, 1]), s(0.005, -0.040, q[:, 1])
            return np.stack([sg * 0.75 * (1 - low) - q[:, 0] * 2.0 * low * s(0.0, -0.06, q[:, 2]), 0.35 * (1 - low) + ahead * (1.4 - 0.9 * low), -0.05 - 1.3 * low], 1)
        hang = lambda t, q: s(-0.015, 0.030, q[:, 2])  # noqa: E731
        for el, a, L in ((-14, sides(130, 146, 162) + [178], 0.110), (10, sides(108, 122, 137, 152, 167) + [180], 0.140), (40, sides(66, 82), 0.200), (36, sides(98, 114, 130, 146, 163) + [180], 0.180)):
            X, U = walk(over, bare, [around(bare, z, el=el) for z in a], fall, L * rng.uniform(0.88, 1.1, len(a)), lambda t: 0.000 + 0.008 * t, hang)
            add(st, X, U, 0.026)
        st0 = [around(bare, z, el=el) for el, z0 in ((80, 140), (84, 70), (74, 28), (62, 14), (56, 42), (48, 9), (36, 10), (70, 9)) for z in (z0, -z0)] + [line(z) for z in (4, -4, 14, -14, 26, -26, 39, -39, 52, -52)]
        X, U = walk(over, bare, st0, fall, np.array([0.21] * 16 + [0.235, 0.235, 0.225, 0.225, 0.21, 0.21, 0.195, 0.195, 0.18, 0.18]) * rng.uniform(0.92, 1.06, 26), lambda t: 0.000 + 0.009 * min(t * 3, 1), hang)
        add(st, X, U, 0.0250, 0.44)
    H3 = lambda *a: h + V(*a)  # noqa: E731
    if p["loose"] == "temples":
        for sx in (1, -1):
            st.add([H3(sx * 0.060, -0.040, 0.066), H3(sx * 0.080, -0.036, 0.034), H3(sx * 0.083, -0.036, -0.018), H3(sx * 0.076, -0.044, -0.078 - 0.010 * sx)], V(sx, -0.5, 0), 0.0165, 0.45, 1.05, 0.6, 2.0 + sx)
    if p["loose"] == "face":
        st.add([H3(0.012, -0.070, 0.082), H3(0.040, -0.088, 0.062), H3(0.063, -0.075, 0.015), H3(0.066, -0.066, -0.040)], V(0.6, -1, 0), 0.0125, 0.45, 1.05, 0.6, 1.0)
    st.into(hf, 0.0015)
    capob = S.body("cap", hf, mat("strand"), 0.00125 * k, 200000, painter(st, lambda q: 0.35 + 0.65 * s(0.05, 0.0, q[:, 2])), uv=6, ao=0.35)
    outer(capob)
    trim(capob, f)

    # Beard, moustache and brows
    bf, bs = Sdf(), Strands()
    if kind not in ("none", "stubble"):
        size = {"short": 0.62, "full": 1.0, "long": 1.75, "goatee": 0.85}[kind]

        def mass(P):
            q = P - h
            e = beard_edge(q, kind)
            low = s(-0.050, -0.105, q[..., 2]) * s(0.070, 0.020, np.abs(q[..., 0]))
            return f.eval(P) - (0.0025 + 0.0085 * low * min(size, 1.2)) * s(-0.001, 0.020, e) + 0.007 * (1 - s(-0.004, 0.002, e))
        bf.fn(mass, h + V(-0.09, -0.125, -0.150), h + V(0.09, 0.02, 0.005), k=0.002, col=hair)
        if kind == "long":
            bf.chain([tuple(H3(*q)) for q in ((0, -0.070, -0.100), (0, -0.080, -0.135), (0, -0.080, -0.172))], [0.032, 0.026, 0.008], k=0.02, col=hair)

        def hangs(P, N, t):
            q = P - h
            pull = {"long": 13.0, "goatee": 12.0}.get(kind, 8.0)
            return np.stack([-q[:, 0] * pull * s(-0.05, -0.12, q[:, 2]), -0.30 * s(0.02, 0.05, np.abs(q[:, 0])) - 0.02, -1 + 0 * q[:, 0]], 1)
        free = lambda t, q: 1 - s(0.45, 0.8, t)  # noqa: E731
        lay, under = Sdf(), Sdf()
        under.ops = list(bf.ops)
        lay.eval = lambda P: np.minimum(f.eval(P), under.eval(P))
        rows = [([-40, -24, -8, 8, 24, 40], -0.106, 0.030, 0.0165), (sides(54, 70, 86), -0.076, 0.030, 0.0160), ([-32, -16, 0, 16, 32], -0.095, 0.038, 0.0165), (sides(46, 60, 74, 88), -0.064, 0.036, 0.0155),
                ([-26, -9, 9, 26], -0.085, 0.042, 0.0155), (sides(40, 53, 67, 81), -0.054, 0.040, 0.0150), (sides(95, 103), -0.044, 0.036, 0.0140), (sides(62, 75, 88), -0.038, 0.038, 0.0135), (sides(97,), -0.026, 0.036, 0.0130), (sides(50, 66, 80), -0.029, 0.034, 0.0115), (sides(88,), -0.012, 0.036, 0.0125)]
        if kind == "long":  # further locks from lower down lengthen the point
            rows = [([-60, -36, -12, 12, 36, 60], -0.128, 0.026, 0.0165)] + rows
        if kind == "goatee":
            rows = [([-14, 0, 14], -0.102, 0.034, 0.0150), ([-22, -8, 8, 22], -0.087, 0.042, 0.0145)]
        for r, (a, z, L, w) in enumerate(rows):
            mid = np.exp(-(np.array(a) / 45.0) ** 2)
            ln = L * (0.75 + 0.25 * size + (size - 1) * 0.95 * mid if size > 1 else size) * rng.uniform(0.9, 1.12, len(a))
            X, U = walk(lay, bare, [around(lay, x + rng.uniform(-3, 3), z=z + rng.uniform(-0.002, 0.002)) for x in a], hangs, ln, lambda t: -0.0008 + (0.0030 + 0.0006 * r) * min(size, 1.15) * min(t * 2, 1), free)
            add(bs, X, U, w * (0.85 + 0.15 * size), 0.42)
        X, U = walk(lay, bare, [front(lay, x, -0.0800) for x in (-0.006, 0.006)], hangs, 0.026 * min(size, 1.2), lambda t: 0.000 + 0.005 * t, free)  # under the lip
        add(bs, X, U, 0.0110)
        m = p["tache"]
        for sx in (1, -1):  # wings from under the nose past the corners of the mouth
            sharp = kind == "goatee"
            for a, (x1, z1, x2, z2, w) in enumerate(((0.023, -0.0590, 0.041, -0.080 - 0.014 * m, 0.0140), (0.021, -0.0530, 0.042 + 0.004 * m, -0.066 - 0.012 * m, 0.0150), (0.016, -0.0475, 0.034, -0.057 - 0.006 * m, 0.0105))):
                x1, x2, z2 = (x1 * 0.95, x2 * 0.80, z2 - 0.010) if sharp else (x1, x2, z2)
                pts = [front(f, sx * 0.0015, -0.0470 - 0.0020 * (a == 0)), front(f, sx * x1 * 0.55, (z1 - 0.047) / 2 + 0.0012), front(f, sx * x1, z1), front(f, sx * x2, z2)]
                pts = [q + V(0, -o, 0) for q, o in zip(pts, (0.0010, 0.0035, 0.0045, 0.0060 + 0.003 * m))]
                bs.add(pts, V(sx * 0.45, -1, 0.10), w * (0.85 + 0.22 * m), 0.46, tones[(a * 2 + (sx > 0)) % 5], 0.5, 3.1 * a + sx)
    b = p["brow"]
    for sx in (1, -1):  # brows: strokes that start upright by the nose and lie down outwards
        for i, (x0, z0, x1, z1, w) in enumerate(((0.0095, 0.0085, 0.0170, 0.0185, 0.0052), (0.0115, 0.0098, 0.0250, 0.0205, 0.0062), (0.0165, 0.0118, 0.0345, 0.0222, 0.0066), (0.0225, 0.0135, 0.0450, 0.0232, 0.0068), (0.0300, 0.0160, 0.0540, 0.0212, 0.0066), (0.0380, 0.0190, 0.0605, 0.0160, 0.0058))):
            z0, z1 = z0 + p["browz"], z1 + p["browz"]
            pts = [front(f, sx * (x0 + (x1 - x0) * t), z0 + (z1 - z0) * (t ** 0.75)) + V(sx * 0.3, -1, 0) * (0.0004 + 0.0016 * b * math.sin(math.pi * min(t + 0.12, 1))) for t in (0, 0.33, 0.66, 1)]
            bs.add(pts, V(sx * 0.25, -1, 0.15), w * (0.70 + 0.35 * b), 0.42, tones[i % 5] * 0.9, 0.6, i * 1.3 + sx)
    bs.into(bf, 0.0012)
    mass = S.body("beardmass", bf, mat("strand"), 0.0010 * k, 160000, painter(bs, lambda q: 0.55 + 0.6 * s(0.05, 0.0, np.abs(q[:, 0]))), uv=7, ao=0.3)
    outer(mass)
    trim(mass, f)
    trim(skinned, hf, 0.0060)  # nor is the scalp under the hair ever seen
    out += [capob, mass]
    return out


def eyes(p):
    """Two balls, white, iris and pupil painted on: rings of points where the colour changes, sharp without any texture."""
    out = []
    iris = rgb(p["iris"]) * 0.62
    for sx in (-1, 1):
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
        col = mix(col, rgb("#070505"), s(0.0031, 0.0026, r))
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

BUDGET = {"face": 8500, "cap": 6000, "beardmass": 5000}
DENSER = {"cap": 0.7, "beardmass": 0.9}  # share of the texture


def light_face(ob, target):
    """Fewer triangles, but not round the eyes, nose, mouth and ears."""
    lo = ob.copy()
    lo.data = ob.data.copy()
    lo.name = "face_lo"
    bpy.context.scene.collection.objects.link(lo)
    q = S.verts(lo) - h
    x = np.abs(q[:, 0])

    def near(c, a, b):
        return smoothstep(b, a, np.sqrt(((np.stack([x, q[:, 1], q[:, 2]], 1) - V(*c)) ** 2).sum(1)))
    fine = np.maximum.reduce([near((EX, -0.077, EZ), 0.018, 0.026), 0.55 * near((0.004, -0.098, -0.032), 0.018, 0.026), 0.5 * near((0.010, -0.088, -0.063), 0.018, 0.026)])
    g = lo.vertex_groups.new(name="coarse")
    lv = np.round((1 - fine) * 10).astype(int)
    for v in range(11):
        i = np.nonzero(lv == v)[0]
        if len(i):
            g.add(i.tolist(), 0.3 + 0.07 * v, "REPLACE")
    m = lo.modifiers.new("dec", "DECIMATE")
    m.ratio = target / G.tris(ob)
    m.vertex_group = "coarse"
    m.vertex_group_factor = 1.0
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.modifier_apply(modifier="dec")
    lo.vertex_groups.clear()
    lo.data.polygons.foreach_set("use_smooth", np.ones(len(lo.data.polygons), bool))
    d = lo.modifiers.new("n", "DATA_TRANSFER")  # shaded as the detailed face: long triangles don't show
    d.object, d.use_loop_data, d.data_types_loops, d.loop_mapping = ob, True, {"CUSTOM_NORMAL"}, "POLYINTERP_NEAREST"
    bpy.ops.object.modifier_apply(modifier="n")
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


def game(parts, name, folder, size=2048):
    solid = [o for o in parts if "locks" not in o]
    soft = [o for o in parts if "locks" in o]
    names = [o.name for o in solid]
    lows = [light_face(o, BUDGET[o.name]) if o.name == "face" else G.decimated(o, BUDGET[o.name]) for o in solid]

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
    im = G.bake("head_" + name, [(lo, [hi]) for lo, hi in zip(lows, solid)], size, 0.0025)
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
    export(pieces, name, folder)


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
