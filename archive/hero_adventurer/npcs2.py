"""The people of the Wildwood with the face and limbs of the new hero. A proposal: writes only where `to=` says."""
import os, sys, time
import numpy as np, bpy
sys.dont_write_bytecode = True
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, "/Users/tomashynek/Claude/oathless/tools/blender")
import npcs as M, hero_faces as F, hero_body as HB, npc_body as NB, npc_faces as NF, sculpt as S, hero_sculpt as HS
from sculpt import V, smoothstep as s, rgb, noise, fbm
from creatures import mat, mix
G = np.load(W + "/face.npz"); GD, GL, GC = G["d"], G["lo"], float(G["cell"])
GS = GD.copy()
for a in range(3):  # a softer copy, for women and the young
    for _ in range(5):
        p = np.pad(GS, [(1, 1) if i == a else (0, 0) for i in range(3)], mode="edge"); t = lambda o: np.take(p, np.arange(GS.shape[a]) + 1 + o, a)
        GS = .25 * t(-1) + .5 * t(0) + .25 * t(1)

def look(D, q):
    f = (q - GL) / GC; f = np.clip(f, 0, np.array(D.shape) - 1.001); i = f.astype(int); t = (f - i).astype(np.float32); out = 0
    for k in range(8):
        b = np.array([k & 1, (k >> 1) & 1, k >> 2]); j = i + b
        out = out + D[j[..., 0], j[..., 1], j[..., 2]] * np.prod(np.where(b, t, 1 - t), -1)
    return out

old_face = F.face
def furrows(x, z):
    """1 in the lines of an old face: from the nose to the mouth, under it, under the eyes."""
    def line(a, b, w):
        a, b = np.array(a), np.array(b); ab = b - a
        t = np.clip(((x - a[0]) * ab[0] + (z - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        return np.exp(-((x - a[0] - t * ab[0]) ** 2 + (z - a[1] - t * ab[1]) ** 2) / w ** 2) * (.35 + .65 * np.sin(np.pi * np.clip(t, .08, .92)))
    return np.maximum.reduce([line((.0170, -.036), (.0300, -.061), .0024), line((.0250, -.068), (.0270, -.088), .0020) * .7, line((.0200, -.0125), (.0420, -.0130), .0020) * .6, line((.0400, -.030), (.0480, -.050), .0022) * .4])
def face(p):
    """The new hero's features on our skull, ears and neck; each person's own measures bend them."""
    base = old_face(p if p.get("child") else {**p, "wide": 1 + (p["wide"] - 1) * .4, "woman": False, "soft": 0, "brow": .3, "lean": .15, "jaw": p["jaw"] * 1.02, "cheek": .9, "neck": p["neck"] * .97} if p["woman"] else {**p, "wide": 1 + (p["wide"] - 1) * .4, "soft": 0}); sk = rgb(p["skin"]); f = F.Local(); h = F.h; w_ = p["woman"]
    if not p.get('child'): base.ell(h + V(.0500, -.0440, .0040), (.0120, .0140, .0140), k=.022, col=sk, sym=True)  # the temple, smooth
    if w_:  # no hollow before the ear
        base.ell(h + V(.0560, -.0200, -.0240), (.0105, .0240, .0270), k=.030, col=sk, sym=True)
    soft = .9 if w_ else .45 * p.get("soft", 0); jaw, chin, wide, nose, lean = p["jaw"], p["chin"], p["wide"], p["nose"], p["lean"]
    n_ = 1 + (nose - 1) * (.55 if w_ else 1.3)
    def bent(P):
        q = P - h; x, y, z = np.abs(q[..., 0]), q[..., 1] + .003, q[..., 2]
        low = s(-.020, -.085, z)
        kx = (1 + (wide - 1) * .8) * (1 + (jaw - 1) * .9 * low)
        x = x / np.where(z < .01, kx, 1 + (kx - 1) * .5)
        y = y + (chin - 1) * .030 * s(-.075, -.100, z) * s(.035, .010, x)
        z = np.where(z < -.07, -.07 + (z + .07) / (1 + (chin - 1) * .55), z)
        nz = np.exp(-((z + .022) / .020) ** 2) * s(.026, .010, x) * s(-.070, -.085, y)  # the nose, longer or smaller
        y = y + (n_ - 1) * .033 * nz
        x = x + (1 / n_ - 1) * x * nz * .8
        q = np.stack([x, y, z], -1)
        d = look(GD, q)
        if soft: d = d + (look(GS, q) - d) * soft * (1 - .7 * np.exp(-((x - .0318) / .016) ** 2 - ((z - .003) / .010) ** 2))
        d = d + lean * .0042 * np.exp(-((x - .050) / .014) ** 2 - ((z + .052) / .018) ** 2) * (0 if w_ else 1)  # hollow cheeks
        if w_: d = d + .0024 * np.exp(-((z - .0185) / .008) ** 2) * s(.055, .040, x) - .0009 * np.exp(-(x / .016) ** 2 - ((z + .064) / .007) ** 2)  # fuller lips
        if w_ and p["age"] > .6: d = d + furrows(x, z) * .0017 * (p["age"] - .6) / .4 + .0030 * (p["age"] - .6) / .4 * np.exp(-((x - .047) / .014) ** 2 - ((z + .050) / .018) ** 2)
        return d
    def fld(P):
        q = P - h; x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]
        w = s(.046 - .30 * np.maximum(x - .030, 0), .029 - .30 * np.maximum(x - .030, 0), z) * s(-.022, -.056, y) * np.maximum(s(.0620, .0440, x), s(.0600, .0480, x) * s(.016, .008, np.abs(z - .004)) * s(-.030, -.046, y)) * s(-.135, -.112, z)
        if p.get('child'): w = w * np.clip(.62 - .25 * s(-.055, -.085, z), 0, 1)  # a girl keeps her round face
        a = base.eval(P); i = w > .001
        if i.any():  # never far from our own head, less so at its sides: no stray hair of his
            a = a.copy(); lim = .0045 + .016 * s(.052, .030, x[i]); b = np.clip(bent(P[i]), a[i] - lim, a[i] + lim); a[i] = a[i] * (1 - w[i]) + b * w[i]
        return a
    f.fn(fld, h + V(-.13, -.16, -.37), h + V(.13, .16, .16), k=1e-4, col=sk)
    # the eyes: our lids over our eyeballs, in his sockets
    f.ell(h + V(F.EX, F.EY, F.EZ), F.ER + .0016, k=.0045, col=sk * .93, sym=True)
    def opening(P):
        q = P - h; up, lo = F.lids(p, q[..., 0])
        return np.maximum(np.maximum(q[..., 2] - up, lo - q[..., 2]) * .8, q[..., 1] - F.EY + .0040)
    f.fn(opening, h + V(F.EX - .019, -.10, F.EZ - .010), h + V(F.EX + .019, F.EY, F.EZ + .010), k=.0010, sym=True, mode="-")
    if p["age"] > .6: f.disp(lambda P: F.wrinkles(P - h) * .0011 * p["age"])
    if p["bark"]: f.disp(lambda P: (1 - np.abs(np.sin(P[..., 0] * 160 + noise(P, 18, 4) * 7))) ** 2 * .0018)
    plain = f.colour; lip = rgb(p["lip"])
    def colour(P, *a, **k):
        c = plain(P, *a, **k)
        if w_ and p['age'] > .6: q = P - h; c = c * (1 - .30 * (p['age'] - .6) / .4 * furrows(np.abs(q[:, 0]), q[:, 2]) * (q[:, 1] < -.04))[:, None]
        if w_: return c
        q = P - h; x, z, y = np.abs(q[:, 0]), q[:, 2], q[:, 1]
        on = s(1.15, .80, np.hypot(x / .0235, (z + .0640) / .0068)) * (y < -.06)
        return mix(c, lip, on * .75)
    f.colour = colour; f.soft_ao = True
    return f
F.face = face
occ = S.occlusion
def gentle(f, *a, **k):
    o = occ(f, *a, **k); return 1 - (1 - o) * .5 if getattr(f, "soft_ao", False) else o
S.occlusion = gentle
# calmer brow and eyes: lids a little lower, no stare
F.BASE["lid"] = .0006
HB.VIEWS["face"] = (-18, 3, (0, 0, 1.665), 0.80, (700, 800)); HB.VIEWS["profile"] = (62, 3, (0, 0, 1.665), 0.80, (700, 800))

KIT = dict(np.load(W + "/kit.npz")); ARMW = np.load(W + "/armw.npy"); HIPW = np.load(W + "/hipw.npy")
def kit(what, zlo, zhi, paint, slim=False):
    """A part of the new body as a dense object, coloured at its points."""
    v, f, uv, m = KIT["v"], KIT["f"], KIT["uv"], KIT["mask"]; n = m.shape[0]
    z, x = v[f, 2].mean(1), np.abs(v[f, 0]).mean(1)
    px = np.clip((uv.mean(1) * n).astype(int), 0, n - 1); mk = m[px[:, 1], px[:, 0]].astype(np.float32)
    side = x > .19 if what == "hands" else x < .30
    k = (z > zlo) & (z < zhi) & side
    if what == "hands": k &= ARMW[f].min(1) > .6
    else:  # without the sword that hangs there
        c = v[f].mean(1); k &= np.hypot(np.abs(c[:, 0]) - np.interp(c[:, 2], [.07, .53, .95], [.112, .105, .095]), c[:, 1] - np.interp(c[:, 2], [0, .07, .53, .95], [-.03, .01, -.005, 0])) < np.interp(c[:, 2], [.10, .14, .45, .58, .62, .75], [.30, .10, .115, .115, .100, .108])
    if what != "hands": k &= (ARMW[f].max(1) < .2) & (HIPW[f].max(1) < .5)
    if what == "boots": k &= (mk[:, 0] < .35) | (z < .42)
    if what == "legs": k &= (mk[:, 0] > .35) | (z > .495)
    f, uv = f[k], uv[k]
    if slim:  # a bare wrist: no glove round it
        v = v.copy(); i = np.unique(f); q = v[i]; sx = np.sign(q[:, 0]); z_ = q[:, 2]
        cx, cy = np.interp(z_, [.806, .89, .95], [.2585, .255, .250]), np.interp(z_, [.806, .89, .95], [-.046, -.035, -.027])
        dx, dy = sx * q[:, 0] - cx, q[:, 1] - cy; r_ = np.hypot(dx, dy); lim = np.interp(z_, [.815, .845, .870, .95], [.065, .043, .030, .0285]); g = np.where(r_ > lim * .8, lim * .8 + (r_ - lim * .8) * .12, r_) / np.maximum(r_, 1e-5)
        v[i] = np.stack([sx * (cx + dx * g), cy + dy * g, z_], 1)
    # cut each triangle in sixteen, points shared
    key = np.round(v * 1e5).astype(np.int64)
    P, T = v, f
    for _ in range(2 if what == "hands" else 1):
        E = np.sort(np.stack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1).reshape(-1, 2), 1); u, i = np.unique(E, axis=0, return_inverse=True); i = i.reshape(-1, 3) + len(P)
        P = np.vstack([P, P[u].mean(1)]); a, b, c = T.T; d, e, g = i.T
        um = np.stack([uv, (uv + np.roll(uv, -1, 1)) / 2], 2); A, B_, C_ = uv[:, 0], uv[:, 1], uv[:, 2]; D, E_, G_ = (A + B_) / 2, (B_ + C_) / 2, (C_ + A) / 2
        T = np.vstack([np.stack(q, 1) for q in ((a, d, g), (d, b, e), (g, e, c), (d, e, g))]); uv = np.vstack([np.stack(q, 1) for q in ((A, D, G_), (D, B_, E_), (G_, E_, C_), (D, E_, G_))])
    used, inv = np.unique(T, return_inverse=True); P = P[used]; T = inv.reshape(-1, 3)
    px = np.clip((uv * n).astype(int), 0, n - 1).reshape(-1, 2); sm = lambda A_: np.stack([np.bincount(T.ravel(), A_[px[:, 1], px[:, 0]].reshape(len(px), -1)[:, j].astype(float), len(P)) for j in range(A_.shape[2] if A_.ndim == 3 else 1)], 1) / np.maximum(np.bincount(T.ravel(), minlength=len(P)), 1)[:, None]
    col = paint(P, sm(KIT["col"]), sm(m), sm(KIT["lum"])[:, 0])
    kind = {"hands": "skin" if M.L.p.get("gloves") is False else "leather", "legs": "cloth", "boots": "leather"}[what]
    o = S.to_object({"hands": "hands", "legs": "trousers", "boots": "boots"}[what], P.astype(np.float32), T, mat(kind), np.clip(col, 0, 1).astype(np.float32)); S.box_uv(o, 7); return o

def rel(l, lo=.55, hi=1.5): return np.clip(l / max(np.median(l), 1e-4), lo, hi)[:, None]
def hands(p):
    bare = p.get("gloves") is False; top = .935
    def paint(P, c, m, l):
        sk = M.L.skin * rel(l * 0 + 1) * (.9 + .2 * fbm(P, 60, 3))[:, None]
        if M.L.d.get("arm") == "never": pass
        g = mix(sk, sk * .5, .0) if bare else rgb(p["dark"]) * 1.5 * rel(l) * (.7 + .6 * fbm(P, 30, 3))[:, None]
        t = np.clip(m[:, 2:3] * 1.3, 0, 1); return sk * t + g * (1 - t)
    o = kit("hands", .60, top, paint, bare); return [o]
def boots(p):
    b = rgb(p["boots"]); return [kit("boots", -.1, .497, lambda P, c, m, l: mix(b * 1.25 * rel(l, .4, 1.9) * (.65 + .7 * fbm(P, 12, 4))[:, None], rgb(p["brass"]), np.clip(m[:, 3], 0, 1)) * (1 - .35 * s(.16, 0, P[:, 2]))[:, None])]
def legs(p):
    b = rgb(p["trousers"]); old = old_legs(p); z0 = .655
    for o in old:  # ours stay above, under the skirt
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[q for q in bm.verts if q.co.z < z0 - .02], context="VERTS"); bm.to_mesh(o.data); bm.free()
    old = [o for o in old if len(o.data.vertices) > 50] 
    return [kit("legs", .41, .705, lambda P, c, m, l: b * 1.1 * rel(l, .6, 1.5) * (.75 + .5 * fbm(P, 9, 4))[:, None])] + old
old_legs, old_boots = HB.legs, HB.boots
HB.hands = hands; HB.legs = legs
HB.boots = lambda p: old_boots(p) if p["boot"] == "bound" else boots(p)
# build: what the new hero has over the old one: broader at the shoulders, leaner at the waist, arms nearer the body
old_fig = NB.figure
def figure(piece, P, f):
    f = dict(f); man = not f.get("bust")
    if piece not in ("Arms", "Hands", "Legs", "Boots"):
        f["chest"] = f.get("chest", 1) * (1.045 if man else 1.0); f["waist"] = f.get("waist", 1) * (.965 if man else .95)
        if man: f["bust"] = -.013; f["deep"] = f.get("deep", 1) * 1.02
    elif piece == "Arms" and man: f["arm"] = f.get("arm", 1) * 1.06
    P = old_fig(piece, P, f)
    if man and piece in ("Arms", "Torso", "Cloak"):  # broad, level shoulders
        k = s(1.28, 1.42, P[:, 2]) * s(.10, .20, np.abs(P[:, 0])); P = P.copy(); P[:, 0] *= 1 + .055 * k; P[:, 2] += .010 * k
    return P
NB.figure = figure

if __name__ == "__main__":
    opt = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if "=" in a)
    for name in opt["only"].split(","):
        bpy.ops.wm.read_factory_settings(use_empty=True); M.look_of(name); t = time.time()
        if "look" in opt: HB.ROUGH = M.L.rough = 1.5
        if "heads" in opt: made = {"Head": M.head()}
        else:
            made = {"Head": M.head(), **NB.dress(M.L.p, M.L.rng)}; th = M.prop()
            if th: made["Prop"] = th
        print("## MADE %s %.0f s" % (name, time.time() - t), flush=True)
        if "look" in opt: os.makedirs(opt["look"], exist_ok=True); M.picture(name, made, opt["look"], opt.get("views", "front,back").split(","))
        else: M.OUT = opt["to"]; M.C.ROOT = opt["root"]; M.game(name, made)
