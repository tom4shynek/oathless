"""What each person wears in our own make (see ours.py). Heights and widths are read from the person with hanging arms (work/map pictures)."""
import math, numpy as np
import creatures_game as G, hero_body as HB, sculpt as S
from creatures import mat, mix
from sculpt import V, fbm, noise, nrm, rgb, rot, smoothstep as ss
from hero_body import Sdf, cloth, crest, steel
import ours
from ours import Vol, blur, F32
hex_ = rgb
def rgb(c): return hex_(c) if isinstance(c, str) else np.asarray(c)
BR, IRON, LINEN, DARK = rgb("#94773f"), rgb("#77726b"), rgb("#a3957a"), rgb("#271a12")
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
I = lambda v, a, b: np.interp(v, a, b).astype(F32)
both = lambda *f: (lambda P: np.maximum.reduce([g(P) for g in f]))

def label(p, fn, lo=None, hi=None, vox=.008, sigma=1.):
    """Where the model's own colours say `fn(colour, place) > .5`, as a smooth field: > 0 outside, < 0 inside (about metres)."""
    lo = p.P.min(0) - .05 if lo is None else lo; hi = p.P.max(0) + .05 if hi is None else hi; sh = np.ceil((hi - lo) / vox).astype(int) + 1; X = np.stack(np.meshgrid(*[lo[i] + np.arange(sh[i]) * vox for i in range(3)], indexing="ij"), -1).astype(F32).reshape(-1, 3)
    k = fn(p.vc, p.P0).astype(F32); near = np.nonzero(np.abs(p.B(X)) < .028)[0]; D = np.zeros(len(X), F32); D[near] = [k[[q[1] for q in p.kd.find_n(c, 3)]].mean() for c in X[near].tolist()]; W = np.zeros(len(X), F32); W[near] = 1
    a, b = blur(D.reshape(sh), sigma), blur(W.reshape(sh), sigma); f = Vol(a / np.maximum(b, 1e-3), lo, vox); return lambda P: (.5 - f(P)) * vox * 2.2 * sigma

def lum(c): return c @ np.array([.3, .59, .11], F32)
def sat(c): return (c.max(-1) - c.min(-1)) / np.maximum(c.max(-1), 1e-3)

def folds(p, a=.0045, f=14, k=.55, seed=4): return lambda P: -a * crest(noise(P * V(1, 1, k), f, seed))
def sleeve(p, a=.008):
    ax = p.axis("upper_arm", "forearm", "hand"); el = p.J["forearm.L"][2]; return lambda P: (lambda R: .004 - HB.crumple(R, ax, 2, 1., 15., .03) * (a * .8 + a * HB.bump(R[..., 2], el + .03, .07)))(p.R(P))
def legs(p, a=.007):
    ax = p.axis("thigh", "shin", "foot"); kn = p.J["shin.L"][2]; return lambda P: .003 - HB.crumple(P, ax, 5, 1.2, 12., .035) * (a * .8 + a * HB.bump(P[..., 2], kn, .08))

# ------------------------------------------------------------------ the kit: every garment is a region of the body (< 0 inside), grown by its thickness
def back_of(p): yc = p.J["chest"][1]; return lambda P: P[..., 1] > yc + .02
def pts(q): return [a for a, _ in q], [b for _, b in q]
def neckline(p, front, back):
    """(half width, height) pairs: cloth lies below."""
    bk = back_of(p); f, b = pts(front), pts(back); return lambda P: P[..., 2] - np.where(bk(P), I(np.abs(P[..., 0]), *b), I(np.abs(P[..., 0]), *f))
def torso(p, neck, low, sleeve=None, hole=None, ragged=.008):
    """What covers the trunk down to `low`; sleeves down to `sleeve` (height with hanging arms), or an armhole."""
    rag = lambda P: (noise(P, 13, 3) - .5) * ragged; lo = low if callable(low) else (lambda P: low + rag(P) - P[..., 2]); arm = lambda P: p.aw(P) > .5
    def f(P):
        a = arm(P); d = np.where(a & (sleeve is not None), -1. if sleeve is None else sleeve + rag(P) - p.z(P), lo(P)); d = np.maximum(d, neck(P))
        if sleeve is None: d = np.maximum(d, armhole(p, hole if hole else .17)(P))
        return d
    return f
def armhole(p, x0, lean=.34):
    """> 0 where the arm comes out: a slanting plane that passes `x0` from the middle at the top of the shoulder."""
    if not hasattr(p, "am"): p.am = Vol(blur(p.aw.D, 2.5), p.aw.lo, p.aw.v)
    zt = p.J["upper_arm.L"][2] + .05; c = math.sqrt(1 - lean * lean); return lambda P: np.minimum((np.abs(P[..., 0]) - x0) * c - (P[..., 2] - zt) * lean, (p.am(P) - .22) * .10)
def slit(p, x0, z0, slope, top=9.): """An opening in front below z0, wider downwards."""; bk = back_of(p); return lambda P: np.where(bk(P) | (P[..., 2] > top) | (p.aw(P) > .5), -1., x0 + np.clip(z0 - P[..., 2], 0, 2) * slope - np.abs(P[..., 0]) - np.where(P[..., 2] > z0, 1., 0.) * (x0 <= 0))
def body_only(p): return lambda P: (p.aw(P) - .4) * .05
def patchy(c2, f=5, a=.5, seed=6): return lambda P, N, c: mix(c, rgb(c2) if isinstance(c2, str) else c2, ss(.50, .66, fbm(P, f, 3, seed)) * a)
def dusty(z, col="#4a3d2a", a=.6): return lambda P, N, c: mix(c, rgb(col), ss(z + .28, z, P[:, 2] + (fbm(P, 8, 3) - .5) * .25) * a)
def floor(p):
    """How high the clothes already worn stand over the body at a place: what comes over them never sinks below."""
    w = list(getattr(p, "worn", ()))
    def f(P):
        h = np.full(P.shape[:-1], -1., F32)
        for reg, top in w: k = reg(P) < .008; h[k] = np.maximum(h[k], top(P)[k] + .0028)
        return h
    return f
def garment(p, name, reg, off, col, kind="cloth", disp=None, stain=.35, vox=.0045, tris=32000, paint=(), edges=(), stitch=(), cover=True, tcol=None, pale=None):
    """edges: (line, width, colour) = a strip sewn on; stitch: (line, distance inside, where)."""
    col = rgb(col); raw = disp if disp else folds(p, .0045, 13) if kind == "cloth" else (lambda P: -.0022 * crest(noise(P * V(1, 1, .7), 13, 9)))
    if not hasattr(p, "worn"): p.worn, p.sur = [], {}
    fl = floor(p); dp = lambda P: np.minimum(raw(P), off - fl(P)); s = p.layer(off, reg, k=.003, col=col); s.disp(dp); sur = lambda P: off - dp(P); p.sur[name] = sur
    base = (cloth(amount=stain) if kind == "cloth" else HB.leather(s, rgb(pale) if pale else col * 1.9)) if kind != "metal" else steel
    def pa(P, N, c):
        c = base(P, N, c)
        for f in paint: c = f(P, N, c)
        return c
    o = p.add(name, s, kind, vox, tris, pa, calm=kind != "metal")
    if cover: p.cover.append(reg)
    p.worn.append((reg, (lambda P: sur(P) + .004) if name == "mail" else sur))
    for g, d, w in stitch: p.stitch(o, g, -d, off + .0005, (lambda P, w=w: np.maximum(reg(P) + .002, w(P))) if w else (lambda P: reg(P) + .002), **({} if tcol is None else {"col": rgb(tcol)}))
    if edges:
        t = Sdf()
        for g, w, c in edges: t.fn(lambda P, g=g, w=w: np.maximum(np.maximum(np.abs(p.B(P) - sur(P)) - .0048, np.abs(g(P) + w) - w), reg(P) - .001) * .85, p.B.lo, p.B.hi, k=.002, col=rgb(c) if isinstance(c, str) else c)
        p.add(name + "_edge", t, kind if kind != "metal" else "leather", .0038, 14000, cloth(amount=.3) if kind == "cloth" else HB.leather(t, col * 2))
    return o
def hang(p, top, low, n=11, a=.011, seed=3):
    yc = p.J["chest"][1]
    def f(P): th = np.arctan2(P[..., 0], -(P[..., 1] - yc)); w = th * n + noise(np.stack([np.cos(th), np.sin(th), P[..., 2] * 1.1], -1).astype(F32), 1.7, seed) * 7; return (.45 - np.abs(np.sin(w * .5)) ** .8) * a * ss(top, low + (top - low) * .45, P[..., 2])
    return f
def gown(p, name, top, low, col, off=.001, n=11, a=.011, open_=None, hem="same", stain=.4, paint=(), seed=3, rag=.014, extra=()):
    col = rgb(col) if isinstance(col, str) else col; hz = lambda P: low + (noise(P, 12, 5) - .5) * rag - P[..., 2]; reg = both(lambda P: P[..., 2] - top, body_only(p), hz, *([open_] if open_ else []), *extra); h_ = hang(p, top, low, n, a, seed)
    o = garment(p, name, reg, off, col, disp=h_, stain=stain, vox=.0050, tris=40000, paint=list(paint) + [dusty(low)])
    if hem: u = Sdf().fn(lambda P: np.maximum(np.abs(p.B(P) - p.sur[name](P)) - .0065, np.maximum(reg(P) - .001, P[..., 2] - low - .040)) * .8, p.B.lo, p.B.hi, k=.002, col=col * .6 if hem == "same" else rgb(hem)); p.add(name + "_hem", u, "cloth", .0046, 9000, cloth(amount=.6))
    return o, h_, reg
def trousers(p, top, low, col, a=.008, paint=(), cut=None): col = rgb(col); return garment(p, "trousers", lambda P: np.maximum.reduce([P[..., 2] - top, low - P[..., 2], (p.aw(P) - .4) * .05] + ([cut(P)] if cut else [])), 0., col, disp=legs(p, a), stain=.6, vox=.005, paint=paint)
def rolled(p, z, col, name="cuffs", r=.012, off=.006):
    """A sleeve rolled up: two soft rings."""
    col = rgb(col); t = Sdf()
    for dz, q in ((0., r * .85), (.022, r)): t.fn(lambda P, dz=dz, q=q: np.maximum(np.hypot(np.maximum(np.abs(p.z(P) - z - dz - .008 - .004 * np.sin(P[..., 1] * 60)) - .010, 0), p.B(P) - off) - q, (.5 - p.aw(P)) * .05) * .8, p.B.lo, p.B.hi, k=.006, col=col)
    p.add(name, t, "cloth", .0040, 9000, cloth("#6b5a40", .25)); p.cover.append(lambda P: np.maximum(np.abs(p.z(P) - z - .018) - .024, (.5 - p.aw(P)) * .05))
def roll(p, name, g, col, r=.0062, off=.004, reg=None, kind="cloth"):
    """A soft edge along a line."""
    t = Sdf().fn(lambda P: np.maximum(np.hypot(p.B(P) - off, g(P) * .8) - r, reg(P) if reg else (p.aw(P) - .5) * .05) * .9, p.B.lo, p.B.hi, k=.002, col=rgb(col)); return p.add(name, t, kind, .0034, 8000, cloth("#6b5a40", .25) if kind == "cloth" else HB.leather(t, rgb(col) * 1.8))
def rope_belt(p, z, col="#8d7c5a", r=.0085, off=.008, tilt=0., knot=None, ends=()):
    c = rgb(col); yc = p.J["hips"][1]; tw = lambda P: .0016 * np.cos(np.arctan2(P[..., 0], -(P[..., 1] - yc)) * 46 + P[..., 2] * 330); w = lambda P: P[..., 2] - z + tilt * P[..., 0]
    s = Sdf().fn(lambda P: np.maximum(np.hypot(p.B(P) - off, w(P)) - r + tw(P), (p.aw(P) - .4) * .05) * .85, p.B.lo, p.B.hi, k=.002, col=c)
    if knot is not None:
        q = p.at(knot, z - tilt * knot, off=off + .006); s.ell(q, (.016, .012, .015), k=.004, col=c)
        for x, z1 in ends:
            L = [q] + [p.at(x, v, off=off + .008) for v in np.linspace(z - .07, z1, 5)]; s.chain(L, [r * .9] * 6, n=5, k=.002, col=c); s.ell(L[-1] + V(0, 0, .03), (.012, .012, .010), k=.003, col=c)
        s.disp(lambda P: np.where(P[..., 2] < z - .03, .0014 * np.cos(P[..., 2] * 420 + P[..., 0] * 260), 0))
    return p.add("rope", s, "cloth", .0030, 16000, cloth("#4a3c28", .5), uv=12)
def lacing(p, x, z0, z1, off, n=7, col="#6b4428", r=.0030, bow=False):
    la = Sdf(); zs = np.linspace(z0, z1, n); c = rgb(col)
    for a, b in zip(zs[:-1], zs[1:]):
        for sx in (-1, 1): q, t = p.at(-sx * x, a, off=off + .005), p.at(sx * x, b, off=off + .005); la.chain([q, (q + t) / 2 + V(0, -.002 - .002 * sx, 0), t], [r] * 3, n=2, k=.001, col=c)
    if bow:
        for sx in (-1, 1): q = p.at(sx * .010, z1, off=off + .006); la.chain([q, q + V(sx * .025, -.006, .010), q + V(sx * .038, -.004, -.006), q + V(sx * .012, -.004, -.006)], [r] * 4, k=.001, col=c); la.chain([q, q + V(sx * .014, -.006, -.035), q + V(sx * .020, -.004, -.065)], [r, r, r * 1.2], k=.001, col=c)
    p.add("lace", la, "leather", .0022, 7000)
def patch(p, name, x, z, w, h, col, off, kind="cloth"):
    c = rgb(col); g = lambda P: np.maximum.reduce([np.abs(P[..., 0] - x) - w - (noise(P, 40, 2) - .5) * .004, np.abs(P[..., 2] - z) - h, P[..., 1] - p.J["hips"][1]]); s = p.layer(off, g, k=.002, col=c); o = p.add(name, s, kind, .0034, 5000, cloth(amount=.5)); p.stitch(o, g, -.006, off, None, col=rgb("#1f1813"), gap=.014)
def pauldron(p, name, z0, z1, xin, col, off, kind="leather", rivets=False):
    c = rgb(col); g = lambda P: np.maximum.reduce([z0 + .020 * ss(.0, .08, np.abs(P[..., 1] - p.J["upper_arm.L"][1])) - p.z(P), p.z(P) - z1, xin - np.abs(p.x(P)), (.12 - p.aw(P)) * .05]); o = garment(p, name, g, off, c, kind, vox=.0038, tris=16000, edges=[(g, .007, c * .6)], stitch=[] if rivets else [(g, .018, None)])
    if rivets: p.rivet(o, g, -.007, off + .005, .032, .0042, IRON)
def mail(p, name, reg, off=.001, step=.0112):
    """A dark under-layer with rows of rings baked on."""
    o = garment(p, name, reg, off, "#1b1917", disp=lambda P: P[..., 0] * 0, vox=.0046, tris=26000); key = "mail_rings"
    def make():
        zs = p.z(p.pts); ok = reg(p.pts) < 0; lo, hi = zs[ok].min(), zs[ok].max(); A, B, k = [], [], 0
        for z in np.arange(lo, hi, step * .62):
            q, m = p.curve(p.z, z, step * .82, off, lambda P: reg(P) + .002); k += 1
            if len(q): A.append(q); B.append(np.einsum("nij,jk->nik", m, rot(x=32 if k % 2 else -32)))
        return HB.stamp("rv", "metal", HB.ring(n=8, m=4), np.vstack(A), np.vstack(B), (.0070, .0070, .0066), rgb("#77726b") * .8, .2)
    p.small(o, "rv", make); return o
def quilt(p, s=.052, d=.0060):
    yc = p.J["chest"][1]
    def f(P): R = p.R(P); a = np.where(p.aw(P) > .5, np.arctan2(np.abs(R[..., 0]) - .25, -(R[..., 1] - yc)) * .065, np.arctan2(R[..., 0], -(R[..., 1] - yc)) * .165); u, w = (a + R[..., 2] * .62) / s, (a - R[..., 2] * .62) / s; q = np.minimum(np.abs(u - np.round(u)), np.abs(w - np.round(w))); return d * (1 - ss(0., .42, q) ** .55) - .001
    return f
def fur_piece(p, name, reg, col, off=.002, length=.05, width=.016, flow=None, spacing=.5, split=1, tries=40000, pal=None, lift=.16):
    gy = rgb(col); pl = p.layer(off, reg, col=gy); fl = floor(p); pl.disp(lambda P: np.minimum(0, off - fl(P))); ob = p.add(name, pl, "fur", .0070, 9000); p.cover.append(reg); flow = flow or (lambda P, N: np.stack([P[:, 0] * 1.5, P[:, 1] * 0 + .05, P[:, 2] * 0 - .9], 1)); L = length if callable(length) else (lambda P: np.full(len(P), length))
    o = S.fur(name + "_fur", ob, pl, mat("fur"), flow, lambda P, N: (L(P), np.full(len(P), width)), np.random.default_rng(31), tries=tries, split=split, stations=5, lift=lift, spacing=spacing, tip=1.5, root=.45, curl=.16, pal=pal or [gy, gy * .8, gy * 1.25, gy * .6, gy * 1.4]); p.items.append(("Body", name + "_fur", o)); return pl
def sandals(p, col="#3a2618"):
    c = rgb(col); p.sole(c); t = Sdf(); q = p.P[p.P[:, 2] < .05]; y0, y1 = q[:, 1].min(), q[:, 1].max(); up = lambda P: P[..., 2] - .14
    for o, n in ((y0 + .065, V(0, 1, -.25)), (y0 + .115, V(0, 1, -.5)), (y0 + .165, V(0, 1, -.9))): n = nrm(n); t.fn(lambda P, o=o, n=n: np.maximum.reduce([np.abs(p.B(P) - .002) - .0045, np.abs((P - V(0, o, .03)) @ n) - .0085, .012 - P[..., 2], up(P)]) * .85, (-.5, y0 - .02, .0), (.5, y1 + .02, .16), k=.002, col=c)
    t.fn(lambda P: np.maximum(np.abs(p.B(P) - .002) - .0045, np.abs(P[..., 2] - .105) - .010) * .85, (-.5, -.5, .08), (.5, .5, .13), k=.002, col=c); p.add("sandals", t, "leather", .0032, 14000, HB.leather(t, c * 1.9))

# ------------------------------------------------------------------ the head
def tone(p, x, z, back=False):
    y = p.J["head"][1]; r = .010
    while True:
        k = (np.hypot(p.P0[:, 0] - x, p.P0[:, 2] - z) < r) & ((p.P0[:, 1] > y) == back)
        if k.sum() >= 4: return np.median(p.vc[k], 0)
        r *= 1.5
def tidy(p, who, names, of, lim):
    """Crumbs of a label take the label round them; what holds a sampled place or is big stays."""
    _, ids = np.unique(np.round(p.P0, 4), axis=0, return_inverse=True); ids = ids.ravel(); n = ids.max() + 1; w = np.zeros(n, int); w[ids] = who; Q = np.zeros((n, 3), F32); Q[ids] = p.P0
    for i, a in enumerate(names):
        if a in lim: bad = (w == i) & ~lim[a](Q); w[bad] = names.index("skin")
    T = ids[p.T]; E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E = np.vstack([E, E[:, ::-1]])
    for _ in range(2): votes = np.zeros((n, len(names)), F32); np.add.at(votes, (E[:, 0], w[E[:, 1]]), 1); votes[np.arange(n), w] += 1.5; w = votes.argmax(1)
    e = E[w[E[:, 0]] == w[E[:, 1]]]; c = np.arange(n)
    while True:
        m = c.copy(); np.minimum.at(m, e[:, 0], c[e[:, 1]]); m = m[m]
        if (m == c).all(): break
        c = m
    size = np.bincount(c, minlength=n); ok = np.zeros(n, bool); y = p.J["head"][1]
    for i, a in enumerate(names):
        k = w == i
        if not k.any(): continue
        keep = set(np.unique(c[k])[size[np.unique(c[k])] > .12 * size[c[k]].max()].tolist())
        for q in of[a]:
            side = k & ((Q[:, 1] > y) == (len(q) > 2)); 
            if side.any(): d = np.hypot(Q[:, 0] - q[0], Q[:, 2] - q[1]) + 9 * ~side; j = d.argmin(); keep |= {int(c[j])} if d[j] < .015 else set()
        ok |= k & np.isin(c, list(keep))
    w = np.where(ok, w, -1)
    for _ in range(60):
        b = E[(w[E[:, 0]] < 0) & (w[E[:, 1]] >= 0)]
        if not len(b): break
        w[b[:, 0]] = w[b[:, 1]]
    return np.where(w < 0, names.index("skin"), w)[ids]
def face(p, f):
    """A calm face: broad planes, few tones, our skin, eyes drawn anew. f["of"] = {what: [(x, z[, back])...]} says by its colours what is skin, hair, hat ...; each gets its own piece."""
    lo, hi, pic, sk = p.head(f); nk = p.J["neck"][2] - .01; cx, cz, cr = f["eyes"]; vc = lin(p.vc); names = list(f["of"]); refs = [(i, tone(p, *q)) for i, n in enumerate(names) for q in f["of"][n]]; D = np.stack([np.linalg.norm(p.vc - c, axis=1) for _, c in refs], 1); oval = (np.abs(p.P0[:, 0]) < .060) & (p.P0[:, 2] > cz - .115) & (p.P0[:, 2] < cz + .022) & (p.P0[:, 1] < p.J["head"][1]); D += .6 * oval[:, None] * np.array([names[i] not in (("skin",) if f.get("clean") else ("skin", "hair")) for i, _ in refs]); lim = f.get("where", {}); D += 9 * np.stack([~lim[names[i]](p.P0) if names[i] in lim else np.zeros(len(D), bool) for i, _ in refs], 1); up = (np.abs(p.P0[:, 0]) < f.get("brow_w", .052)) & (p.P0[:, 2] > cz - .040) & (p.P0[:, 2] < cz + f.get("brow_h", .030)) & (p.P0[:, 1] < p.J["head"][1]); D += .6 * up[:, None] * np.array([names[i] != "skin" for i, _ in refs]); who = np.array([i for i, _ in refs])[D.argmin(1)]; who = tidy(p, who, names, f["of"], lim)
    def lab(n):
        g = lim.get(n); i = names.index(n); return label(p, lambda c, P: (who == i) & (g(P) if g else True), lo, hi, .0045, 1.1)
    L = {n: lab(n) for n in names if n != "skin"}
    if "crown" in f:  # above here there is nothing but the hat
        w_, g_ = f["crown"]; l0 = L[w_]; L[w_] = lambda P: np.minimum(l0(P), g_(P) if callable(g_) else g_ + .003 - P[..., 2])
    worn = [n for n in names if n not in ("skin", "hair")]; hl = L.get("hair"); other = (lambda P: np.minimum.reduce([L[n](P) for n in worn])) if worn else None
    med = np.median(np.stack([lin(tone(p, *q)) for q in f["of"]["skin"]]), 0); hair = rgb(f["hair"]); low = f.get("low", nk); d = Sdf().fn(p.H, lo, hi, k=.001, col=sk).clip(lambda P: np.where(hl(P) < 0, low - P[..., 2], nk - P[..., 2]) if hl else nk - P[..., 2], k=.001)
    if other: d.clip(lambda P: -other(P) - .0012, k=.001)
    regs = list(p.cover); d.clip(lambda P: np.where(P[..., 2] < nk + .10, -np.minimum.reduce([g(P) for g in regs]) - .008, -1.), k=.001)
    d.disp(lambda P: .0016 * ss(nk + .030, nk, P[..., 2]) * (1 if low >= nk else (hl(P) > .002 if hl else 1)))
    near = lambda P: np.array([vc[[q[1] for q in p.kd.find_n(c, 6)]].mean(0) for c in P.tolist()], F32); hw = (lambda P: ss(.0015, -.0025, hl(P))) if hl else (lambda P: np.zeros(len(P), F32)); eye = lambda P: (np.abs(P[:, 2] - cz) < .014) & (np.abs(np.abs(P[:, 0]) - cx) < .024) & (P[:, 1] < p.J["head"][1])
    mz = f.get("mouth", cz - .074); hm = f.get("mouth_w", .0245)
    if mz is not None:
        gx, gz = np.linspace(-.021, .021, 29), np.linspace(-.009, .009, 37); X_, Z_ = np.meshgrid(gx, gz, indexing="ij"); Q_ = np.stack([X_, np.full_like(X_, p.J["head"][1] - .1), Z_ + mz], -1).reshape(-1, 3).astype(F32); L_ = lum(pic(Q_)).reshape(29, 37); k_ = np.polyfit(gx ** 2, gz[L_.argmin(1)], 1, w=1.2 - np.abs(gx) / .03); line_ = lambda x: np.clip(k_[1], -.006, .006) + np.clip(k_[0], -14, 14) * np.minimum(x * x, .0007) + mz
        mouth = lambda P: (np.abs(P[..., 0]) < hm + .002) & (P[..., 2] - line_(P[..., 0]) < .0062) & (P[..., 2] - line_(P[..., 0]) > -.0100) & (P[..., 1] < p.J["head"][1])
    else: line_, mouth = None, (lambda P: np.zeros(P.shape[:-1], bool))
    p.mouth = line_
    if f.get("stache"):  # the lip's hair, where the picture is too soft to tell
        h0 = hw; hw = lambda P: np.maximum(np.maximum(h0(P), ss(-.0125, -.0150, P[:, 2] - line_(P[:, 0])) * ss(-.034, -.028, P[:, 2] - line_(P[:, 0])) * ss(.036, .030, np.abs(P[:, 0])) * (P[:, 1] < p.J["head"][1]) * (1 if f["stache"] is True else 0)), ss(.0035, .0060, P[:, 2] - line_(P[:, 0])) * ss(.0185, .0155, P[:, 2] - line_(P[:, 0])) * ss(.040, .034, np.abs(P[:, 0])) * (P[:, 1] < p.J["head"][1]))
    if f.get("jaw"):  # a full beard: no bare spots on the chin
        h1 = hw; jx, jd = f["jaw"]; hw = lambda P: np.maximum(h1(P), ss(-.0125, -.0150, P[:, 2] - line_(P[:, 0])) * ss(-jd, -jd + .006, P[:, 2] - line_(P[:, 0])) * ss(jx, jx - .008, np.abs(P[:, 0])) * (P[:, 1] < p.J["head"][1]))
    def paint(P, N, c):
        front = ss(.15, .55, -N[:, 1]); a = mix(near(P), pic(P), front); q = np.log(np.maximum(a / np.maximum(med, 1e-3), .03)); soft = np.abs(q).max(1); q = q * (f.get("soft", .26 if f.get("clean") else .42) + f.get("hard", .42) * ss(.35, .9, soft))[:, None]; q = np.minimum(q, .10); q = q - (q - q.mean(1)[:, None]) * (.35 * (q.mean(1) > -.5))[:, None]; 
        if f.get("plain"): q = q * (1 - .9 * ss(cz + .024, cz + .031, P[:, 2]) * front)[:, None]  # no dirt on the brow
        if line_: q = q * (1 - .75 * ss(.016, .008, np.abs(P[:, 2] - mz)) * ss(hm + .012, hm, np.abs(P[:, 0])) * front)[:, None]
        q = q * ss(nk - .005, nk + .03, P[:, 2])[:, None]; col = sk * np.exp(q)
        col = mix(col, sk * V(1.05, .72, .66), ss(.45, .75, fbm(P, 9, 3, 2)) * .14); l = S.np.log(np.maximum(lum(a) / lum(med), .02)); brow = (np.abs(P[:, 2] - cz - .021) < .015) & (P[:, 2] < cz + (.029 if f.get("plain") else .036)) & (np.abs(P[:, 0]) < .075) & (np.abs(P[:, 0]) > .008)
        if other: col = mix(col, sk * .42, ss(.007, .001, other(P)))
        col = mix(col, rgb(f.get("brow", f["hair"])), ss(-.55, -1.05, l) * brow * front); col = mix(col, hair * (.72 + .5 * fbm(P * V(1, 1, .2), 60, 2))[:, None], hw(P) * ~eye(P) * ~mouth(P))
        if f.get("makeup"): col = f["makeup"](P, N, col)
        if line_:
            u = np.abs(P[:, 0]) / hm; t_ = P[:, 2] - line_(P[:, 0]); w = np.sqrt(np.clip(1 - u * u, 0, 1)); up_, dn_ = f.get("lip", .0048) * w * (1 - .25 * np.exp(-(u / .14) ** 2)), -f.get("lip", .0048) * 1.35 * w; on = (u < 1) * (N[:, 1] < -.1); lp = ss(up_ + .0012, up_ - .0008, t_) * ss(dn_ - .0016, dn_ + .0010, t_) * on
            col = mix(col, f["lips"] if "lips" in f else sk * V(.88, .55, .52), lp * f.get("lip_a", .8)); col = mix(col, sk * V(.62, .42, .38), ss(.0016, .0006, np.abs(t_)) * (u < 1.04) * (N[:, 1] < -.05) * .85)
            if f.get("teeth"): th = ss(.0006, -.0006, np.abs(t_ + .0005) - .0040 * w) * on * (u < .86); col = mix(col, rgb("#b3a998") * (1 - .22 * (np.abs(np.sin(P[:, 0] * 480)) > .985))[:, None], th)
        for sx in (-1, 1):  # the eye: white, iris, pupil, a dark line of lashes above
            x, z = P[:, 0] - sx * cx, P[:, 2] - cz; u = x / f.get("half", .0145); up = f.get("up", .0054) * np.sqrt(np.clip(1 - u * u, 0, 1)); dn = -f.get("down", .0050) * np.clip(1 - u * u, 0, 1); w = ss(-.0006, .0006, up - z) * ss(-.0006, .0006, z - dn) * (np.abs(u) < 1) * (N[:, 1] < -.2)
            iris = rgb(f["iris"]) if sx < 0 or "iris_l" not in f else rgb(f["iris_l"]); rr = np.hypot(x, z - .0004); e = np.repeat(rgb(f.get("white", "#a99b8a"))[None], len(P), 0); e = mix(e, iris * 1.1, ss(cr + .0005, cr - .0005, rr)); e = mix(e, iris * .25, ss(cr - .0016, cr - .0004, rr) * ss(cr + .0006, cr, rr)); e = mix(e, rgb("#070505"), ss(cr * .48 + .0005, cr * .48 - .0005, rr) * (0 if f.get("glow") else 1)); e = e * (1 - .45 * ss(up - .003, up, z))[:, None]
            e = mix(e, rgb("#cfc8bb"), ss(.0013, .0007, np.hypot(x - .0016, z - .0022))); col = mix(col, e, w); line = ss(.0016, .0007, np.abs(z - up - .0004)) * (np.abs(u) < 1.03) * (N[:, 1] < -.1); col = mix(col, rgb("#1d130e"), line * .85)
        return col
    ob = p.add("face", d, "skin", .0017, 240000, paint, uv=9, ao=.5); p.hw, p.L, p.box, p.faceob = (lambda P: hw(P) * ~eye(P) * ~mouth(P)), L, (lo, hi), ob; return ob
def on_head(p, name, what, col, off=.0025, kind="cloth", hem=None, low=None, cut=None, disp=.0026, paint=None, tris=18000):
    """Hat, scarf or hood, from the model's own shape; what = a label of face()."""
    lo, hi = p.box; g = p.L[what]; col = rgb(col); off = max(off, disp + .0018); d = Sdf().fn(lambda P: p.H(P) - off, lo, hi, k=.001, col=col).clip(g, k=.003); 
    if low: d.clip(lambda P: low - P[..., 2], k=.002)
    if cut: d.clip(lambda P: -cut(P) - .004, k=.002)
    if disp: d.disp(lambda P: -disp * crest(noise(P * V(1, 1, .7), 17, 4)))
    b = cloth("#3b3a38", .35) if kind == "cloth" else HB.leather(d, col * 1.9); o = p.add(name, d, kind, .0032, tris, (lambda P, N, c: paint(P, N, b(P, N, c))) if paint else b, uv=9 if kind == "cloth" else 6, calm=name != "hat" and kind == "cloth")
    if hem: t = Sdf().fn(lambda P: np.maximum(np.hypot(p.H(P) - off - .0005, (g(P) + .004) * .8) - .0042, (low or 0) - P[..., 2]) * .9, lo, hi, k=.002, col=rgb(hem)); p.add(name + "_hem", t, kind, .0030, 7000, cloth("#3b3a38", .3) if kind == "cloth" else HB.leather(t, rgb(hem) * 1.9), uv=9)
    return o
def pal(c): c = rgb(c); return [c, c * 1.12, c * .86, c * 1.2] if lum(c) > .16 else [c, c * 1.3, c * .72, c * 1.65]
def beard(p, col, top, length=.030, width=.0105, spacing=.0062, low=None, side=.095, tip=1.25, curl=.07, lift=.005, back=.01):
    y = p.J["head"][1]; lo = low or p.J["neck"][2] - .01; ln = p.mouth or (lambda x: 0 * x - 9); mu = lambda P: (P[:, 2] > ln(P[:, 0]) + .002) * (P[:, 2] < ln(P[:, 0]) + .035) * (np.abs(P[:, 0]) < .034); L = length if callable(length) else (lambda P: np.full(len(P), length))
    return p.locks("beard", p.faceob, lambda P, N: p.hw(P) * ~((np.abs(P[:, 0]) < .030) & (P[:, 2] < ln(P[:, 0]) + .0080) & (P[:, 2] > ln(P[:, 0]) - .0115)) * (P[:, 2] < top) * (P[:, 2] > lo) * (np.abs(P[:, 0]) < side) * (P[:, 1] < y + back), lambda P, N: np.stack([P[:, 0] * 2. + mu(P) * np.sign(P[:, 0]) * .9, -.20 + P[:, 0] * 0, -1 + P[:, 0] * 0 + .25 * mu(P)], 1), lambda P: np.where(mu(P), np.minimum(L(P), .0115), L(P)), lambda P: np.where(mu(P), width * .68, width), pal(col), spacing=spacing, lift=lift, seed=3, curl=curl, tip=tip)
def hair(p, col, length=.046, width=.013, spacing=.0072, where=None, flow=None, lift=.006, curl=.08, tip=1.25, seed=8, stations=5):
    c = p.J["head"]; flow = flow or (lambda P, N: np.stack([P[:, 0] * 5, .9 + 0 * P[:, 0], -.25 - np.clip(P[:, 1] - c[1], 0, .1) * 12], 1)); return p.locks("hair", p.faceob, lambda P, N: p.hw(P) * (where(P) if where else 1), flow, length, width, pal(col), spacing=spacing, lift=lift, seed=seed, curl=curl, tip=tip, stations=stations)
def parted(p, z, k=16): y = p.J["head"][1]; return lambda P, N: np.stack([np.sign(P[:, 0]) * np.minimum(np.abs(P[:, 0]) * k + .5, 1.6) * np.where((P[:, 1] < y) & (P[:, 2] > z), 1, .15), .30 + 0 * P[:, 0], -.75 + 0 * P[:, 0]], 1)
def down(out=.25, back=.1): return lambda P, N: np.stack([np.sign(P[:, 0]) * out * ss(0, .03, np.abs(P[:, 0])), back + 0 * P[:, 0], -1 + 0 * P[:, 0]], 1)

# ------------------------------------------------------------------ the people
def tor(p):
    le, pale, wool, tr, sk = rgb("#553521"), rgb("#8a5f3a"), rgb("#2f2f2b"), rgb("#33302a"), rgb("#a67860"); yc = p.J["chest"][1]; f = dict(skin="#a67860", hair="#17120f", iris="#3a2a1c", eyes=(.0385, 1.7765, .0052), dark=.42, bald=True, half=.0140, up=.0040, down=.0042, other=None); f.pop("other")
    neck = lambda P: P[..., 2] - np.where(P[..., 1] < yc + .02, I(np.abs(P[..., 0]), [0, .03, .08, .125, .16], [1.475, 1.52, 1.575, 1.635, 1.70]), I(np.abs(P[..., 0]), [0, .09, .14], [1.625, 1.635, 1.70]))
    hole = lambda P: armhole(p, .245)(P) + (noise(P, 22, 3) - .5) * .008; vest = both(neck, lambda P: hole(P) * .7, lambda P: 1.0 - P[..., 2])
    s = p.layer(.0035, vest, col=wool).disp(folds(p, .0050, 12)); o = p.add("vest", s, "cloth", .0045, 30000, cloth(amount=.5))
    t = Sdf(); [t.fn(lambda P, g=g: np.maximum(np.abs(p.B(P) - .0035) - .0040, np.abs(g(P) + .007) - .007) * .8, p.B.lo, p.B.hi, k=.002, col=wool * 1.5) for g in (neck,)]; t.clip(lambda P: hole(P) * .7); p.add("vest_trim", t, "cloth", .0040, 8000, cloth()); p.stitch(o, hole, -.009, .0035, both(neck, lambda P: 1.15 - P[..., 2]))
    s = p.layer(.0, lambda P: P[..., 2] - 1.06, lambda P: .27 - P[..., 2], lambda P: (p.aw(P) - .4) * .05, col=tr).disp(legs(p, .009)); p.add("trousers", s, "cloth", .005, 30000, cloth(amount=.6))
    side = lambda P: np.abs(P[..., 0]) - I(P[..., 2], [.56, .90, 1.10, 1.20, 1.30, 1.50], [.243, .238, .200, .180, .155, .128]); low = lambda P: .572 + (noise(P, 11, 3) - .5) * .020 - P[..., 2]; top = lambda P: P[..., 2] - 1.495; frt = lambda P: P[..., 1] - I(P[..., 2], [.55, .95, 1.10, 1.3], [-.02, -.01, yc - .02, yc - .02]); arm = lambda P: (p.aw(P) - .35) * .05
    ap = p.layer(.0105, side, low, top, frt, arm, k=.003, col=le).disp(lambda P: -.0020 * crest(noise(P * V(1, 1, .7), 13, 9)) - .004 * crest(noise(P * V(1.6, 1, .45), 9, 6)) * ss(1.02, .8, P[..., 2]))
    def soot(P, N, c): return mix(HB.leather(ap, pale)(P, N, c), rgb("#1c1511"), ss(.55, .70, fbm(P, 8, 3, 9)) * .6)
    o = p.add("apron", ap, "leather", .0042, 42000, soot); out = both(low, top, frt, arm); p.stitch(o, side, -.012, .0105, both(low, top, frt)); p.stitch(o, top, -.012, .0105, both(side, frt)); p.stitch(o, low, -.014, .0105, both(side, frt))
    pk = both(lambda P: np.abs(P[..., 0]) - .092, lambda P: np.abs(P[..., 2] - 1.305) - .058, frt); s = p.layer(.0155, pk, k=.003, col=le * .9); q = p.add("pocket", s, "leather", .0036, 8000, HB.leather(s, pale)); p.stitch(q, lambda P: np.maximum(np.abs(P[..., 0]) - .092, np.abs(P[..., 2] - 1.305) - .058), -.009, .0155, frt)
    st, me = Sdf(), Sdf(); ds = []
    for sx in (-1, 1):
        pts = [p.at(sx * .112, 1.465), p.at(sx * .125, 1.55), p.at(sx * .142, 1.615), S.hit(p.base, (sx * .148, yc + .01, 1.45), (0, 0, 1)), p.at(sx * .135, 1.60, 1), p.at(sx * .085, 1.52, 1), p.at(sx * .012, 1.405, 1)]; ds.append(p.strip(st, pts, .0165, .0095, rgb("#3c2517")))
        for x, z in ((.112, 1.475), (.112, 1.45)): me.ell(p.at(sx * x, z, off=.0135), (.0085, .005, .0085), k=.001, col=BR)
    me.ell(p.at(0, 1.42, 1, .011), (.010, .005, .010), k=.001, col=BR); me.ell(p.at(0, 1.395, 1, .011), (.008, .005, .008), k=.001, col=BR)
    o = p.add("braces", st, "leather", .0036, 20000, HB.leather(st, pale)); d = lambda P: np.minimum(ds[0](P), ds[1](P)); p.stitch(o, d, .0125, .0095); p.add("braces_st", me, "metal", .002, 3000, steel)
    p.belt(1.105, .031, rgb("#452a1a"), rgb("#24170f"), BR, off=.013, tilt=.05, big=.040); p.bracers(.965, 1.155, rgb("#4a2f1e"), off=.005); p.boots(.35, rgb("#3f2a1b"), cuff=.10, straps=(.19,))
    p.cover.append(vest); p.skin(sk, 1.60); f = dict(skin="#a67860", hair="#1a1411", iris="#3a2a1c", eyes=(.0385, 1.7765, .0052), half=.0140, up=.0040, down=.0042, low=1.58, stache=True, of=dict(skin=[(0, 1.84), (.045, 1.74), (0, 1.80), (.11, 1.76), (0, 1.80, True), (.06, 1.60), (0, 1.57)], hair=[(0, 1.64), (.06, 1.68), (.08, 1.70)], shirt=[(.13, 1.60)]))
    face(p, f); beard(p, "#1a1411", 1.746, lambda P: I(P[:, 2], [1.60, 1.68, 1.74], [.030, .032, .020]), low=1.60)

def maud(p):
    gr, lin_, ap, le, sk = rgb("#3c5230"), rgb("#a99f88"), rgb("#aaa594"), rgb("#4a2f1e"), rgb("#b98b76"); yc = p.J["chest"][1]; ax = lambda P: np.abs(P[..., 0]); fr = lambda P: P[..., 1] < yc + .03; w0 = 1.083
    n_in = lambda P: P[..., 2] - np.where(fr(P), I(ax(P), [0, .055, .080, .105, .13], [1.322, 1.330, 1.355, 1.405, 1.48]), I(ax(P), [0, .07, .10, .13], [1.365, 1.375, 1.41, 1.48])); n_out = lambda P: n_in(P) + np.where(fr(P), .020, .012)
    sleeves = lambda P: p.z(P); cuff = 1.075
    bl = p.layer(.002, n_in, lambda P: 1.06 - P[..., 2] - 9 * np.maximum(p.aw(P) - .5, 0), lambda P: cuff - p.z(P), col=lin_).disp(lambda P: sleeve(p, .010)(P) * ss(.3, .6, p.aw(P))); p.add("blouse", bl, "cloth", .0042, 34000, cloth("#6b5a40", .22))
    t = Sdf(); far = lambda P: (.5 - p.aw(P)) * .05
    for dz, r in ((.0, .010), (.022, .012)): t.fn(lambda P, dz=dz, r=r: np.maximum(np.hypot(np.maximum(np.abs(p.z(P) - cuff - dz - .008 - .004 * np.sin(P[..., 1] * 60)) - .010, 0), p.B(P) - .006) - r, far(P)) * .8, p.B.lo, p.B.hi, k=.006, col=lin_)
    p.add("cuffs", t, "cloth", .0040, 9000, cloth("#6b5a40", .22)); t = Sdf().fn(lambda P: np.maximum(np.hypot(p.B(P) - .004, (n_in(P) + .006) * .8) - .0062, (p.aw(P) - .5) * .05) * .9, p.B.lo, p.B.hi, k=.002, col=lin_); p.add("neck", t, "cloth", .0034, 6000, cloth("#4a3c28", .2))
    hole = lambda P: armhole(p, 0.145)(P); gap = lambda P: np.where(fr(P), .017 - ax(P) + np.clip(P[..., 2] - 1.27, 0, 1) * 0, -1.)
    bod = both(n_out, hole, lambda P: w0 - .02 - P[..., 2], gap); b = p.layer(.0075, bod, k=.003, col=gr).disp(lambda P: -.0024 * crest(noise(P * V(1, 1, .4), 16, 9)) + .0016 * np.exp(-((ax(P) - .062 - (P[..., 2] - 1.1) * .12) / .0022) ** 2)); o = p.add("bodice", b, "cloth", .0038, 30000, cloth(amount=.5))
    t = Sdf()
    for g in (n_out, hole, gap): t.fn(lambda P, g=g: np.maximum(np.maximum(np.abs(p.B(P) - .0075) - .0042, np.abs(g(P) + .0055) - .0055), bod(P)) * .85, p.B.lo, p.B.hi, k=.002, col=le)
    o = p.add("bodice_trim", t, "leather", .0034, 16000, HB.leather(t, rgb("#7a5535"))); inn = lambda P: bod(P) + .002
    for g in (n_out, hole): p.stitch(o, g, -.0055, .0117, inn)
    la = Sdf(); zs = np.linspace(1.105, 1.285, 7)
    for i, (a, c) in enumerate(zip(zs[:-1], zs[1:])):
        for sx in (-1, 1): q, r = p.at(-sx * .024, a, off=.0135), p.at(sx * .024, c, off=.0135); la.chain([q, (q + r) / 2 + V(0, -.002 - .002 * sx, 0), r], [.0030] * 3, n=2, k=.001, col=rgb("#6b4428"))
    for sx in (-1, 1): q = p.at(sx * .010, 1.285, off=.014); la.chain([q, q + V(sx * .025, -.006, .010), q + V(sx * .038, -.004, -.006), q + V(sx * .012, -.004, -.006)], [.0028] * 4, k=.001, col=rgb("#6b4428")); la.chain([q, q + V(sx * .014, -.008, -.035), q + V(sx * .020, -.006, -.065)], [.0028, .0028, .0036], k=.001, col=rgb("#6b4428"))
    p.add("lace", la, "leather", .0022, 7000)
    def hang(P, n=11, a=.011): th = np.arctan2(P[..., 0], -(P[..., 1] - yc)); w = th * n + noise(np.stack([np.cos(th), np.sin(th), P[..., 2] * 1.1], -1).astype(F32), 1.7, 3) * 7; return (.45 - np.abs(np.sin(w * .5)) ** .8) * a * ss(w0, .55, P[..., 2])
    leg = lambda P: (p.aw(P) - .4) * .05; hemz = lambda P: .125 + (noise(P, 12, 5) - .5) * .014 - P[..., 2]
    sk_ = p.layer(.001, lambda P: P[..., 2] - w0, leg, hemz, col=gr).disp(hang); dirt = cloth(amount=.55)
    o = p.add("skirt", sk_, "cloth", .0050, 40000, lambda P, N, c: mix(dirt(P, N, c), rgb("#4a3d2a"), ss(.42, .12, P[:, 2] + (fbm(P, 8, 3) - .5) * .25) * .65)); u = Sdf().fn(lambda P: np.maximum(np.abs(p.B(P) + hang(P) - .002) - .0098, np.maximum(hemz(P), P[..., 2] - .165)) * .8, (-.5, -.5, .09), (.5, .5, .19), k=.002, col=gr * .55); p.add("skirt_hem", u, "cloth", .0046, 9000, cloth(amount=.8))
    side = lambda P: ax(P) - I(P[..., 2], [.33, .9, 1.06], [.205, .165, .128]); lo_ = lambda P: .335 + (noise(P, 12, 3) - .5) * .008 + .9 * np.maximum(ax(P) - .14, 0) ** 1.3 - P[..., 2]; fa = lambda P: hang(P) + .0035 * np.sin(P[..., 0] * 95 + 3 * noise(P * V(1, 0, .6), 4, 2)) * ss(1.06, .8, P[..., 2])
    a = Sdf().fn(lambda P: p.B(P) + fa(P) - .010, p.B.lo, p.B.hi, k=.002, col=ap)
    for c in (side, lo_, lambda P: P[..., 2] - 1.085, lambda P: P[..., 1] - yc + .01, leg): a.clip(c, k=.003)
    sp = cloth("#6b5a40", .25); edge = lambda P: np.maximum(side(P), lo_(P))
    o = p.add("apron", a, "cloth", .0044, 30000, lambda P, N, c: mix(sp(P, N, c), c * .55, ss(.0022, .0010, np.abs(edge(P) + .013)) * .7)); p.stitch(o, lambda P: P[..., 2], 99, 0)
    t = Sdf().fn(lambda P: np.maximum.reduce([np.abs(p.B(P) - .008) - .0060, np.abs(P[..., 2] - 1.074) - .0145, leg(P)]) * .8, (-.3, -.3, 1.03), (.3, .3, 1.12), k=.003, col=ap * .95); q = p.at(0, 1.074, 1, .016); t.ell(q, (.016, .012, .014), k=.004, col=ap)
    for x in (-1, 1): t.chain([q, q + V(x * .040, .014, .020), q + V(x * .058, .012, -.006), q + V(x * .010, .006, -.006)], [.008] * 4, k=.003, col=ap, squash=((0, 1, 0), .45)); t.chain([q, q + V(x * .022, .030, -.07), q + V(x * .036, .058, -.19)], [.010, .012, .013], k=.003, col=ap, squash=((0, 1, 0), .3))
    p.add("apron_ties", t, "cloth", .0038, 9000, cloth("#6b5a40", .35)); p.boots(.16, rgb("#3f2a1b"))
    p.cover += [lambda P: np.maximum(P[..., 2] - w0, (p.aw(P) - .45) * .05), both(n_in, lambda P: 1.0 - P[..., 2] - 9 * np.maximum(p.aw(P) - .5, 0), lambda P: cuff - p.z(P))]; p.skin(sk, 1.44)
    f = dict(skin="#bd8f7a", hair="#3a2417", iris="#57705f", eyes=(.0330, 1.5590, .0060), half=.0150, up=.0062, down=.0052, clean=True, of=dict(skin=[(0, 1.60), (.045, 1.53), (0, 1.48), (0, 1.50), (.05, 1.49), (0, 1.43)], hair=[(.06, 1.62), (.075, 1.56), (.08, 1.50), (0, 1.48, True)], cap=[(0, 1.67), (.09, 1.60), (0, 1.60, True), (0, 1.66, True), (.07, 1.46)]))
    face(p, f); on_head(p, "cap", "cap", "#70767a", hem="#5b6165"); hair(p, "#3a2417", .040, .0085, .0055, lambda P: ((P[:, 2] > 1.583) | (np.abs(P[:, 0]) > .058)) & (P[:, 2] > 1.48), lambda P, N: np.stack([np.sign(P[:, 0]) * .8, .55 + 0 * P[:, 0], -.75 + 0 * P[:, 0]], 1), lift=.003, curl=.05)

def edric(p):
    yc = p.J["chest"][1]; yn = p.J["neck"][1]; bk = back_of(p); ax = lambda P: np.abs(P[..., 0]); le, dk, pale = rgb("#3d2719"), rgb("#24170f"), "#7a5535"
    trousers(p, .76, .22, "#3a3026", cut=lambda P: np.where(P[..., 2] < .73, P[..., 1] - .085, -1.)); tu = torso(p, neckline(p, [(0, 1.54), (.06, 1.58), (.1, 1.60)], [(0, 1.61)]), .688, sleeve=1.13); garment(p, "tunic", tu, .0035, "#33453a", disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .008)(P), folds(p, .006, 10, .4)(P) + .004), stain=.5, stitch=[(lambda P: .688 - P[..., 2], .014, body_only(p))])
    sl, lo = slit(p, .002, 1.06, .22), lambda P: .782 - .03 * ss(.02, .10, ax(P)) + (noise(P, 12, 7) - .5) * .010 - P[..., 2]; reg = both(torso(p, neckline(p, [(0, 1.47), (.05, 1.50), (.1, 1.52)], [(0, 1.52)]), lo), sl)
    garment(p, "jerkin", reg, .0100, le, "leather", disp=lambda P: -.0022 * crest(noise(P * V(1, 1, .6), 12, 9)) + .0016 * np.exp(-((ax(P) - .105) / .0022) ** 2), pale=pale, stitch=[(lo, .011, None), (sl, .011, lambda P: P[..., 2] - 1.03)]); lacing(p, .024, 1.16, 1.45, .010, 8, "#8a6a42")
    p.belt(1.115, .030, rgb("#4a2f1e"), dk, BR, off=.0135, big=.036); st, me = Sdf(), Sdf(); p.pouch(st, me, 42, 1.02, .038, .044, .019, rgb(pale) * .8, dk, BR, off=.016); p.pouch(st, me, -48, 1.02, .034, .048, .018, le * 1.5, dk, BR, off=.016); p.pouch(st, me, 78, 1.03, .028, .036, .016, le * 1.3, dk, BR, off=.014); p.add("pouches", st, "leather", .0034, 26000, HB.leather(st, rgb(pale))); p.add("pouches_bu", me, "metal", .002, 2000, steel)
    p.bracers(.945, 1.155, rgb("#4a2f1e"), off=.006, straps=2); p.boots(.37, rgb("#3a2618"), straps=(.20, .28))
    armhole(p, .2)
    def pelt(P):
        R = p.R(P); x, z = np.abs(R[..., 0]), R[..., 2]; f_ = np.maximum(I(z, [1.18, 1.25, 1.33, 1.45, 1.6], [.10, .08, .09, .10, .09]) - x, I(x, [.13, .17, .175, .25, .30, .36], [1.18, 1.22, 1.33, 1.34, 1.26, 1.25]) - z); b = np.maximum(.68 - z, x - I(z, [.69, .76, .84, .93, 1.0, 1.1, 1.2, 1.25, 1.3], [0, .12, .20, .215, .215, .21, .235, .33, .42])); return np.maximum(np.where(R[..., 1] > yc + .03, b, f_), z - 1.62) + (noise(P, 24, 5) - .5) * .02
    def hood(P):
        x, z = ax(P), P[..., 2]; f_ = np.maximum(x - I(z, [1.45, 1.52, 1.58, 1.62, 1.70], [.075, .10, .15, .185, .15]), I(z, [1.44, 1.50, 1.55, 1.62], [.005, .030, .055, .075]) - x); b = np.maximum(I(x, [0, .1, .18], [1.54, 1.565, 1.63]) - z, x - .19); return np.maximum.reduce([np.where(P[..., 1] > yn, b, np.maximum(f_, 1.45 - z)), z - 1.71, np.where(z > 1.55, .074 - np.hypot(x, (P[..., 1] - yn + .03) * .85), -1.)])
    gaiter = lambda P: np.maximum(np.abs(P[..., 2] - .37) - .036, .030 - ax(P))  # never from leg to leg
    fur_piece(p, "pelt", lambda P: np.maximum(np.minimum(pelt(P), gaiter(P)), -hood(P) - .01), "#6a6258", off=.0135, tries=90000, length=lambda P: np.where(P[:, 2] < .45, .034, np.where(P[:, 2] < .80, .038, np.where((p.am(P) > .10) & (p.am(P) < .80) & (P[:, 2] < 1.34) & (P[:, 2] > 1.12) & (np.abs(P[:, 0]) > .2), .020, .062))), width=.019, spacing=.48, split=1); garment(p, "hood", hood, .0080, "#4b4c34", disp=folds(p, .0060, 13, .8), stain=.5, stitch=[(hood, .010, None)]); p.skin(rgb("#a87e66"), 1.60)
    face(p, dict(skin="#a87e66", hair="#2e2119", iris="#5d7068", eyes=(.0335, 1.7430, .0054), up=.0046, down=.0046, stache=True, of=dict(skin=[(0, 1.79), (.045, 1.72), (0, 1.56), (.09, 1.73), (.01, 1.72)], hair=[(0, 1.63), (0, 1.86), (.05, 1.66), (.08, 1.80), (0, 1.80, True)], hood=[(.11, 1.64), (.12, 1.60), (0, 1.62, True), (.1, 1.66, True)])))
    beard(p, "#2e2119", 1.715, lambda P: I(P[:, 2], [1.60, 1.68, 1.72], [.026, .020, .012])); y = p.J["head"][1]; hair(p, "#2e2119", .046, .013, .0072, lambda P: (P[:, 2] > 1.795) | ((P[:, 1] > y - .045) & (P[:, 2] > 1.66)))

def aldous(p):
    red, le = rgb("#5a1a18"), rgb("#3a2519"); ax = lambda P: np.abs(P[..., 0]); trousers(p, .70, .36, "#332a22"); sl = slit(p, .004, 1.04, .10)
    mail(p, "mail", torso(p, neckline(p, [(0, 1.60), (.04, 1.63), (.08, 1.665)], [(0, 1.66)]), .79, sleeve=1.19)); roll(p, "collar", neckline(p, [(0, 1.60), (.04, 1.63), (.08, 1.665)], [(0, 1.66)]), "#33241b", .0070, kind="leather")
    nk = neckline(p, [(0, 1.515), (.08, 1.53), (.12, 1.57), (.15, 1.62)], [(0, 1.57), (.10, 1.59), (.15, 1.62)]); lo = lambda P: .60 + (noise(P, 12, 3) - .5) * .008 - P[..., 2]; side = lambda P: ax(P) - I(P[..., 2], [.60, .95, 1.10, 1.25, 1.40, 1.50, 1.6], [.30, .215, .170, .160, .150, .155, .165])
    reg = both(nk, lo, side, sl, body_only(p)); fold = hang(p, 1.10, .60, 9, .010)
    def tower(P, N, c):  # the white tower of the Company
        x, z = P[:, 0], P[:, 2]; a = np.abs(x); t = ((a < .040) & (z > 1.25) & (z < 1.42)) | ((a < .062) & (z > 1.235) & (z < 1.285)) | ((a < .058) & (z > 1.405) & (z < 1.44)) | ((z >= 1.44) & (z < 1.462) & ((a < .012) | ((a > .030) & (a < .058)))); gate = ((a < .015) & (z < 1.275)) | (np.hypot(x, z - 1.275) < .015) | ((a < .009) & (z > 1.34) & (z < 1.365)); return mix(c, rgb("#b3aa98") * (.75 + .4 * fbm(P, 30, 3))[:, None], t & ~gate & (P[:, 1] < p.J["chest"][1]) & (fbm(P, 55, 3, 2) > .28))
    garment(p, "surcoat", reg, .0070, red, disp=lambda P: fold(P) * ss(1.08, 1.0, P[..., 2]) + folds(p, .004, 10, .4)(P), stain=.45, paint=[tower, dusty(.60, a=.5)], vox=.0042, tris=46000, edges=[(nk, .0055, red * .6)], stitch=[(nk, .020, None), (lo, .016, None), (sl, .014, lambda P: P[..., 2] - 1.0)])
    pauldron(p, "pauldron_low", 1.325, 1.44, .17, le * 1.1, .013); pauldron(p, "pauldron", 1.395, 1.60, .155, le * 1.25, .020); dk = rgb("#24170f"); p.belt(1.13, .028, rgb("#43291a"), dk, BR, off=.0115, tilt=.05, big=.036); p.bracers(.965, 1.20, rgb("#43291a"), off=.008, straps=2); p.boots(.445, rgb("#3a2618"), cuff=.05, straps=(.30, .17)); p.skin(rgb("#ab8068"), 1.66)
    grey = "#7c7a74"; face(p, dict(skin="#ab8068", hair=grey, brow="#4a4641", iris="#64727a", eyes=(.0370, 1.757, .0054), calm=.0034, up=.0044, down=.0046, mouth=1.682, of=dict(skin=[(0, 1.80), (.045, 1.72), (0, 1.78), (0, 1.66), (0, 1.60), (.09, 1.73)], hair=[(0, 1.87), (.085, 1.80), (.03, 1.692), (0, 1.80, True), (0, 1.72, True)])))
    beard(p, grey, 1.705, .020, .0085, .0050, low=1.680, side=.05, curl=.04); y = p.J["head"][1]; hair(p, grey, .055, .013, .0072, lambda P: (P[:, 2] > 1.80) | ((P[:, 1] > y - .03) & (P[:, 2] > 1.67)), curl=.05, lift=.005)

def bram(p):
    br, le, gy = rgb("#463626"), rgb("#4a3322"), "#8b8984"; trousers(p, .73, .33, "#26301f", paint=[patchy("#3a2f22", 6, .4)]); sl = slit(p, .004, .99, .05); lo = lambda P: .665 + (noise(P, 14, 3) - .5) * .012 - P[..., 2]
    reg = both(torso(p, neckline(p, [(0, 1.50)], [(0, 1.52)]), lo, sleeve=.895), sl); ho = lambda P: (p.aw(P) - .42) * .06
    o = garment(p, "coat", reg, .0050, br, "leather", disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .009)(P), folds(p, .006, 9, .45)(P) + .003), pale="#8a6a48", vox=.0046, tris=48000, paint=[patchy("#5b4630", 5, .6)], stitch=[(lo, .012, None), (sl, .012, lambda P: P[..., 2] - .97), (lambda P: np.abs(ho(P)) - .0, -.0, lambda P: 1.28 - P[..., 2]), (lambda P: p.z(P), -.915, lambda P: .5 - p.aw(P))])
    la = Sdf()
    for z in (1.345, 1.235, 1.13): la.chain([p.at(-.030, z + .006, off=.012), p.at(0, z, off=.016), p.at(.030, z - .006, off=.012)], [.0062, .0080, .0062], n=3, k=.002, col=rgb("#8a7350")); la.chain([p.at(-.045, z - .004, off=.010), p.at(0, z, off=.011), p.at(.045, z, off=.010)], [.003] * 3, n=2, k=.001, col=rgb("#2c1d12"))
    p.add("toggles", la, "leather", .0026, 7000); patch(p, "patch_a", -.10, .735, .045, .048, "#3a2c1e", .0095, "leather"); patch(p, "patch_b", .13, 1.17, .035, .045, "#5d4a34", .0095, "leather")
    dk = rgb("#24170f"); p.belt(1.055, .028, rgb("#4f3423"), dk, IRON, off=.0105, big=.034); st, me = Sdf(), Sdf()
    for a, c in ((45, le * 1.25), (-45, le * 1.1)): p.pouch(st, me, a, .955, .058, .060, .022, c, dk, IRON, off=.014)
    p.add("pouches", st, "leather", .0036, 20000, HB.leather(st, le * 2)); p.add("pouches_bu", me, "metal", .002, 2000, steel)
    mit = lambda P: np.maximum.reduce([p.z(P) - .915, .795 - p.z(P) + .0 * P[..., 0], (.5 - p.aw(P)) * .05]); garment(p, "mitts", mit, .0030, "#2b2a26", disp=lambda P: -.0012 * np.cos(p.z(P) * 700), vox=.0036, tris=14000); p.boots(.385, le * .9, straps=(.36, .305, .25, .20))
    scarf = "#5a4c3c"; rib = lambda P: .0016 * np.cos(np.arctan2(P[..., 0], -P[..., 1]) * 50); yn = p.J["neck"][1]; rg = lambda P: np.maximum.reduce([1.425 + .020 * ss(.05, .15, np.abs(P[..., 0])) + .05 * (P[..., 1] > yn) - P[..., 2], P[..., 2] - np.where(P[..., 1] > yn, 1.56, I(np.abs(P[..., 0]), [0, .06, .10, .14], [1.447, 1.462, 1.525, 1.56])), (p.aw(P) - .3) * .05]); garment(p, "scarf", rg, .0125, scarf, disp=lambda P: rib(P) - .006 * crest(noise(P * V(.7, .7, 2.2), 11, 4)), stain=.4)
    t = Sdf(); c = rgb(scarf); L = [p.at(.072, z, off=.010) for z in (1.45, 1.36, 1.27, 1.19)]; t.fn(lambda P: np.maximum.reduce([np.abs(p.B(P) - .0125) - .0065 + .0014 * np.cos(P[..., 0] * 480), np.abs(P[..., 0] - .074) - .038, 1.185 - P[..., 2], P[..., 2] - 1.47, P[..., 1] - yn + .02]) * .8, (-.1, -.5, 1.1), (.2, yn, 1.5), k=.003, col=c); p.add("scarf_end", t, "cloth", .0036, 9000, cloth(amount=.4)); p.skin(rgb("#b08a74"), 1.50)
    face(p, dict(skin="#b08670", hair=gy, brow="#6f6a63", iris="#7390a0", eyes=(.0355, 1.637, .0052), calm=.0036, up=.0044, down=.0044, low=1.44, mouth=1.564, of=dict(skin=[(.045, 1.60), (0, 1.66), (.03, 1.68), (.01, 1.61)], hair=[(0, 1.50), (.05, 1.53), (.075, 1.60), (0, 1.56), (0, 1.58, True)], hat=[(0, 1.75), (.07, 1.70), (0, 1.72, True), (0, 1.66, True), (0, 1.71)], scarf=[(.11, 1.50), (0, 1.52, True)]), crown=("hat", 1.69), where=dict(skin=lambda P: P[:, 2] < 1.69, hair=lambda P: P[:, 2] < np.where(P[:, 1] > p.J["head"][1] + .02, 1.60, 1.68), hat=lambda P: P[:, 2] > np.where(P[:, 1] > p.J["head"][1] + .02, 1.595, 1.60), scarf=lambda P: P[:, 2] < 1.58)))
    on_head(p, "hat", "hat", "#3d3226", hem="#332a20", low=1.60); beard(p, gy, 1.612, lambda P: I(P[:, 2], [1.48, 1.55, 1.61], [.040, .045, .024]), .012, .0066, low=1.47, back=.03)

def cuthbert(p):
    p.weave = {"robe": 3., "cowl": 4.}  # a coarser cloth: the fine one makes waves in the picture of a big piece
    br, wh = rgb("#48321f"), "#b9b6ad"; ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; h_ = hang(p, 1.05, .17, 12, .012); reg = torso(p, neckline(p, [(0, 1.47), (.08, 1.55)], [(0, 1.58)]), .172, sleeve=.89)
    o = garment(p, "robe", reg, .0020, br, disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .007)(P), h_(P) + folds(p, .005, 9, .4)(P)), stain=.4, vox=.0052, tris=60000, paint=[dusty(.17)], stitch=[(lambda P: p.z(P), -.905, lambda P: .5 - p.aw(P))])
    u = Sdf().fn(lambda P: np.maximum(np.abs(p.B(P) + h_(P) - .002) - .0065, np.maximum(.168 - P[..., 2], P[..., 2] - .205)) * .8, (-.5, -.5, .14), (.5, .5, .22), k=.002, col=br * .6); p.add("robe_hem", u, "cloth", .0046, 9000, cloth()); cape = lambda P: np.maximum.reduce([I(np.abs(p.x(P)), [0, .12, .20, .32], [1.42, 1.43, 1.45, 1.43]) - p.z(P), P[..., 2] - 1.64, I(P[..., 2], [1.40, 1.46, 1.60], [.0, .035, .085]) - ax(P) - np.where(P[..., 1] > yc, 1., 0.), np.where(P[..., 2] > 1.57, .080 - np.hypot(P[..., 0], P[..., 1] - p.J["neck"][1]), -1.)])
    garment(p, "cowl", cape, .0095, br * 1.12, disp=folds(p, .0065, 11, .8), stain=.35, stitch=[(cape, .012, None)]); rope_belt(p, 1.055, tilt=-.05, off=.010, knot=-.17, ends=((-.20, .63), (-.155, .53))); me = Sdf(); q = p.at(0, 1.365, off=.016); me.box(q, (.019, .009, .034), round=.006, k=.003, col=rgb("#7a5535")).ell(q + V(0, -.008, .004), (.008, .004, .016), k=.002, mode="-")
    for sx in (-1, 1): me.chain([q + V(sx * .006, 0, .036), p.at(sx * .035, 1.44, off=.015), p.at(sx * .065, 1.50, off=.016)], [.0030] * 3, n=4, k=.001, col=rgb("#5a3b26"))
    p.add("amulet", me, "leather", .0024, 5000, HB.leather(me, rgb("#9a7448"))); sandals(p); p.skin(rgb("#b98b74"), 1.54, feet=.30)
    face(p, dict(skin="#b98b74", hair=wh, brow="#aaa79e", iris="#66808a", eyes=(.0385, 1.721, .0054), calm=.0036, up=.0042, down=.0038, low=1.45, mouth=1.646, of=dict(skin=[(0, 1.82), (.05, 1.68), (0, 1.76), (.105, 1.69), (0, 1.84, True), (.01, 1.685)], hair=[(0, 1.55), (.06, 1.60), (.11, 1.76), (0, 1.65), (0, 1.70, True), (.06, 1.50)], cowl=[(.12, 1.58), (.16, 1.55), (0, 1.57, True)]), where=dict(cowl=lambda P: P[:, 2] < 1.64)))
    beard(p, wh, 1.68, lambda P: I(P[:, 2], [1.49, 1.58, 1.67], [.045, .055, .026]), .0135, .0072, low=1.475, back=.01, side=.11); hair(p, wh, .040, .013, .0078, lambda P: (P[:, 2] > 1.665) & (P[:, 1] > p.J["head"][1] - .05), down(.1, .35), lift=.007)

def fenwick(p):
    sh, le, dk = "#5f6a68", rgb("#5a3a20"), rgb("#24170f"); ax = lambda P: np.abs(P[..., 0]); trousers(p, .76, .33, "#262d20", paint=[patchy("#3d2f20", 6, .45)], cut=lambda P: np.where(P[..., 2] < .60, .016 - np.abs(P[..., 0]), -1.)); nk = neckline(p, [(0, 1.415), (.03, 1.48), (.07, 1.515)], [(0, 1.525)]); h_ = hang(p, 1.05, .685, 10, .009)
    lo = lambda P: .690 + (noise(P, 15, 3) - .5) * .014 - P[..., 2]; garment(p, "shirt", torso(p, nk, lo, sleeve=1.14), .0015, sh, disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .009)(P), h_(P)), stain=.5, paint=[dusty(.69, a=.5)], stitch=[(lo, .012, None)], tcol="#3b4342"); rolled(p, 1.135, sh); roll(p, "shirt_neck", nk, "#525c5a")
    vn = neckline(p, [(0, 1.35), (.025, 1.42), (.06, 1.495), (.09, 1.53)], [(0, 1.51), (.09, 1.53)]); op = slit(p, .006, 9., 0.); vl = lambda P: .985 + (noise(P, 12, 9) - .5) * .008 - P[..., 2]; hole = lambda P: armhole(p, 0.210)(P)
    garment(p, "vest", both(vn, vl, hole, op), .0095, le, "leather", pale="#9a6c3e", paint=[patchy("#3a2415", 5, .55)], edges=[(vn, .0055, le * .6), (hole, .0055, le * .6)], stitch=[(vl, .012, None), (hole, .018, None), (vn, .018, None)]); lacing(p, .018, 1.06, 1.36, .0095, 9, "#8a6a42"); p.belt(1.085, .018, rgb("#4a2f1e"), dk, BR, off=.0135, big=.028); rope_belt(p, 1.045, off=.016, tilt=-.02, knot=-.075, ends=((-.075, .83),), r=.0060)
    st, me = Sdf(), Sdf(); q = p.at(-.155, .965, off=.030); c = rgb("#8d8674"); st.ell(q + V(0, 0, -.045), (.046, .034, .060), k=.02, col=c).cone(q + V(0, 0, .0), q + V(0, -.004, .045), .020, .030, k=.02, col=c).fn(lambda P, q=q: np.maximum(np.hypot(P[..., 0] - q[0], P[..., 1] - q[1]) - .024, np.abs(P[..., 2] - q[2] - .018) - .005), q - .05, q + .05, k=.002, col=rgb("#4a3a26")); p.add("sack", st, "cloth", .0036, 9000, cloth(amount=.5))
    s2 = Sdf(); q = p.at(.150, 1.0, off=.024); s2.chain([q + V(0, 0, .03), q + V(.012, -.002, -.05), q + V(.018, -.002, -.13)], [.011, .014, .008], k=.003, col=rgb("#3a2618")); s2.chain([q + V(0, 0, .035), q + V(-.004, 0, .075)], [.009, .010], n=2, k=.002, col=rgb("#b5a98e")); p.add("knife", s2, "leather", .003, 6000, HB.leather(s2, le * 1.8)); p.boots(.395, rgb("#4a3120"), cuff=.105, straps=(.20,)); p.skin(rgb("#a87561"), 1.50)
    wh = "#a19d93"; face(p, dict(skin="#a87561", hair=wh, brow="#8d887e", iris="#6b665a", eyes=(.0370, 1.657, .0046), calm=.0036, up=.0036, down=.0042, low=1.47, wide=.20, mouth=1.585, of=dict(skin=[(.045, 1.62), (0, 1.67), (0, 1.69), (.02, 1.64), (.09, 1.62)], hair=[(0, 1.53), (.05, 1.56), (.085, 1.67), (.07, 1.56), (0, 1.55, True)], hat=[(0, 1.77), (.13, 1.64), (0, 1.75, True), (.1, 1.62, True), (.05, 1.72), (0, 1.64, True)], shirt=[(.07, 1.49), (.1, 1.50), (0, 1.49, True)]), crown=("hat", 1.732), where=dict(skin=lambda P: P[:, 2] < 1.732, hair=lambda P: P[:, 2] < 1.715, hat=lambda P: P[:, 2] > np.where((np.abs(P[:, 0]) < .060) & (P[:, 1] < p.J["head"][1]), 1.718, 1.545), shirt=lambda P: P[:, 2] < 1.56)))
    on_head(p, "hat", "hat", "#54472f", kind="leather", low=1.55, disp=.0035); beard(p, wh, 1.625, lambda P: I(P[:, 2], [1.49, 1.55, 1.62], [.030, .032, .018]), low=1.475); hair(p, wh, .040, .012, .007, lambda P: (P[:, 2] < 1.70) & (P[:, 2] > 1.56) & (np.abs(P[:, 0]) > .06), down(.2, .25))

def gideon(p):
    wh, sk = "#8f8874", rgb("#a67c68"); ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; trousers(p, .95, .33, "#2e2c27", paint=[patchy("#40311f", 6, .5)]); nk = neckline(p, [(0, 1.40), (.02, 1.48), (.06, 1.52), (.1, 1.56)], [(0, 1.56)]); h_ = hang(p, 1.05, .86, 10, .009); lo = lambda P: .875 + (noise(P, 9, 3) - .5) * .05 - P[..., 2]
    soot = patchy("#2a2420", 6, .75, 3); garment(p, "shirt", torso(p, nk, lo, sleeve=1.075, ragged=.05), .0015, wh, disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .009)(P), h_(P) + folds(p, .005, 11, .5)(P)), stain=.5, paint=[soot]); roll(p, "shirt_neck", nk, "#7d7664", .0055)
    op = lambda P: np.where(P[..., 1] < yc + .02, I(P[..., 2], [1.08, 1.3, 1.5, 1.58], [.046, .055, .075, .080]) - ax(P), -1.); vl = lambda P: 1.088 + (noise(P, 12, 9) - .5) * .008 - P[..., 2]; hole = lambda P: armhole(p, .235)(P); top = lambda P: P[..., 2] - 1.585; reg = both(op, vl, hole, top)
    garment(p, "vest", reg, .0125, "#7a6446", "leather", pale="#a98d63", paint=[patchy("#3a2a1c", 7, .6, 4)], stitch=[(vl, .030, None), (op, .030, None)]); cr = rgb("#a59a80"); t = Sdf()
    for g in (op, vl, hole): t.fn(lambda P, g=g: np.maximum(np.hypot(p.B(P) - .016, g(P) + .008) - .0125 + .005 * crest(noise(P, 60, 3)), reg(P) - .012) * .8, p.B.lo, p.B.hi, k=.004, col=cr)
    p.add("fleece", t, "cloth", .0040, 24000, cloth("#4a3c28", .45)); lacing(p, .012, 1.40, 1.47, .0015, 3, "#4a3a28", .0022); p.belt(1.055, .022, rgb("#4a2c1b"), rgb("#24170f"), IRON, off=.007, big=.030); band_ = lambda P: np.maximum.reduce([p.z(P) - 1.085, .925 - p.z(P), (.5 - p.aw(P)) * .05, -P[..., 0]]); garment(p, "bandage", band_, .0035, "#9a917c", disp=lambda P: .0022 * np.abs(np.sin((p.z(P) + P[..., 1] * .35) * 130)) - .001, vox=.0036, tris=10000); p.boots(.18, rgb("#33271d"))
    fur_piece(p, "wraps", lambda P: np.maximum(P[..., 2] - .385, .125 - P[..., 2]), "#8a8272", length=.034, width=.016, spacing=.62, off=.004, lift=.10); t = Sdf()
    for z, k in ((.345, .18), (.285, -.2), (.225, .2), (.165, -.15)): t.fn(lambda P, z=z, k=k: np.maximum(np.abs(p.B(P) - .010) - .0060, np.abs(P[..., 2] - z + k * P[..., 1]) - .0065) * .85, (-.5, -.5, z - .06), (.5, .5, z + .06), k=.002, col=rgb("#5a4630"))
    p.add("cords", t, "leather", .0034, 14000, HB.leather(t, rgb("#8a7350"))); p.skin(sk, 1.57); patch(p, "patch_a", -.11, .52, .050, .055, "#3d3021", .006); dk = "#25211f"
    smut = lambda P, N, c: mix(c, rgb("#3a2f2a"), ss(.56, .70, fbm(P, 16, 3, 4)) * .45 * ss(1.735, 1.715, P[:, 2])); brow_ = lambda P, N, c: mix(smut(P, N, c), sk, ss(1.729, 1.733, P[:, 2]) * ss(1.785, 1.770, P[:, 2]) * ss(.050, .042, np.abs(P[:, 0])) * ss(.15, .5, -N[:, 1])); face(p, dict(skin="#a67c68", hair=dk, iris="#6a7c86", eyes=(.0360, 1.706, .0054), up=.0046, down=.0046, makeup=brow_, mouth=1.628, stache=True, soft=.22, hard=.05, plain=True, brow_w=.064, brow_h=.048, of=dict(skin=[(0, 1.718), (.045, 1.68), (0, 1.56), (.01, 1.68), (.10, 1.69)], hair=[(0, 1.83), (.09, 1.75), (0, 1.615), (0, 1.75, True), (0, 1.65, True), (.05, 1.63)], vest=[(.10, 1.56), (0, 1.57, True)]), where=dict(vest=lambda P: P[:, 2] < 1.59)))
    beard(p, dk, 1.665, .013, .0085, .0062, low=1.60, curl=.10); y = p.J["head"][1]; hair(p, dk, .056, .013, .0072, lambda P: (P[:, 2] > 1.765) | ((P[:, 1] > y - .03) & (P[:, 2] > 1.62)), curl=.13, lift=.008)

def grimble(p):
    gr = "#585c38"; ax = lambda P: np.abs(P[..., 0]); trousers(p, .55, .245, "#23221d", paint=[patchy("#3a3025", 8, .4)]); lo = lambda P: .475 + (noise(P, 16, 3) - .5) * .03 - P[..., 2]; nk = neckline(p, [(0, .88), (.05, .97)], [(0, .98)]); h_ = hang(p, .62, .475, 8, .008)
    garment(p, "tunic", torso(p, nk, lo), .0010, "#54402f", disp=lambda P: h_(P) + folds(p, .004, 14, .5)(P), stain=.5, stitch=[(lo, .012, None)]); R_ = lambda P: np.where(p.aw(P) > .5, .705, np.where((ax(P) < .03) & (P[..., 1] < p.J["chest"][1]), .80, .715)) + (noise(P, 17, 6) - .5) * .05 - p.z(P); op = slit(p, .004, .905, .28, top=.97); nc = neckline(p, [(0, .905), (.05, .95), (.08, .985)], [(0, .985)])
    garment(p, "cape", both(R_, op, nc), .0085, "#958b72", disp=folds(p, .0055, 13, .5), stain=.55, paint=[dusty(.70, "#3a2f22", .6)]); roll(p, "cape_neck", lambda P: np.maximum(nc(P), op(P)), "#857b64", .0070, .009, reg=lambda P: np.maximum(R_(P), (p.aw(P) - .5) * .05)); tie = Sdf(); q = p.at(0, .895, off=.018); c = rgb("#6b5a44"); tie.ell(q, (.014, .011, .012), k=.004, col=c)
    for sx in (-1, 1): tie.chain([q, q + V(sx * .035, -.006, .014), q + V(sx * .048, -.004, -.006), q + V(sx * .010, -.003, -.005)], [.008] * 4, n=4, k=.003, col=c, squash=((0, 1, 0), .5)); tie.chain([q, q + V(sx * .018, -.008, -.04), q + V(sx * .026, -.006, -.085)], [.008, .010, .011], n=4, k=.003, col=c, squash=((0, 1, 0), .4))
    p.add("tie", tie, "cloth", .003, 6000, cloth(amount=.4)); rope_belt(p, .605, off=.006, r=.0070, knot=.035, ends=((.04, .44),)); patch(p, "patch_heart", -.055, .655, .030, .030, "#3f2f22", .0050); dk = rgb("#24170f"); st, me = Sdf(), Sdf(); p.pouch(st, me, 55, .545, .030, .036, .015, rgb("#5a3b26"), dk, BR, off=.010); p.add("pouch", st, "leather", .003, 8000, HB.leather(st, rgb("#8a6040")))
    q = p.at(-.060, .548, off=.008); me.ell(q, (.020, .005, .020), k=.002, col=BR); me.ell(q + V(0, -.004, 0), (.0035, .006, .0035), k=.001, mode="-"); q = p.at(-.115, .55, off=.012); me.chain([q + V(0, 0, .045), q, q + V(0, 0, -.045)], [.0035, .0035, .0045], k=.001, col=IRON * 1.5).ell(q + V(0, 0, -.060), (.013, .005, .020), k=.004, col=IRON * 1.5); q = p.at(.072, .555, off=.010); me.chain([q + V(0, 0, .01), q + V(0, 0, -.055)], [.004, .004], n=2, k=.001, col=IRON * 1.2).box(q + V(.008, 0, -.050), (.008, .003, .006), round=.001, k=.001, col=IRON * 1.2)
    me.chain([q + V(math.cos(a) * .014, 0, .022 + math.sin(a) * .014) for a in np.linspace(0, 2 * math.pi, 9)], [.0035] * 9, n=1, k=.001, col=IRON * 1.2); p.add("trinkets", me, "metal", .0022, 6000, steel); wr = lambda P: np.maximum(np.abs(P[..., 2] - .185) - .045, -P[..., 0]); garment(p, "bandage", wr, .0035, "#8f8672", disp=lambda P: .0024 * np.abs(np.sin((P[..., 2] + P[..., 0] * .5) * 110)) - .001, vox=.0036, tris=8000)
    warts = lambda P, N, c: mix(mix(c, rgb("#7d7f3f"), ss(.45, .7, fbm(P, 12, 3, 4)) * .4), rgb("#3c4522"), ss(.60, .74, fbm(P, 20, 3, 8)) * .5); p.skin(rgb(gr), .96, feet=.40, extra=warts)
    face(p, dict(skin=gr, hair="#2f3020", brow="#39401f", iris="#b98a1c", white="#b5a67c", eyes=(.0525, 1.076, .0080), half=.0210, up=.0085, down=.0075, wide=.28, soft=.6, calm=.0030, makeup=warts, mouth=None, of=dict(skin=[(0, 1.14), (.06, 1.0), (0, 1.02), (.15, 1.07), (0, .99), (0, 1.1, True)], cape=[(.09, .95), (0, .95, True)]), where=dict(cape=lambda P: P[:, 2] < 1.0)))

def hobb(p):
    y_ = p.J["head"][1]
    sh, oc, dk = "#a89d84", rgb("#7a5a2c"), rgb("#24170f"); ax = lambda P: np.abs(P[..., 0]); trousers(p, .98, .28, "#32271c", paint=[patchy("#4a3824", 6, .5)]); nk = neckline(p, [(0, 1.385), (.03, 1.44), (.07, 1.51)], [(0, 1.555)]); garment(p, "shirt", torso(p, nk, .99, sleeve=1.065), .0015, sh, disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .011)(P), 0), stain=.2); rolled(p, 1.06, sh, r=.014)
    col = lambda P: np.maximum.reduce([nk(P) + .004, np.where(P[..., 1] > p.J["neck"][1], 1.50, I(ax(P), [0, .07, .10, .12, .14], [1.60, 1.49, 1.44, 1.44, 1.52])) - P[..., 2], ax(P) - .135]); garment(p, "collar", col, .0135, sh, disp=folds(p, .002, 12), stain=.15, stitch=[(col, .008, None)], tcol="#7d7460")
    vn = neckline(p, [(0, 1.375), (.04, 1.415), (.08, 1.430), (.115, 1.445), (.145, 1.54)], [(0, 1.505), (.12, 1.53)]); vl = lambda P: .82 + (noise(P, 12, 9) - .5) * .008 - P[..., 2]; hole = lambda P: armhole(p, 0.230)(P); op = slit(p, .0035, 9., 0.)
    garment(p, "vest", both(vn, vl, hole, op) , .0085, oc, "leather", pale="#b58d4e", paint=[patchy("#5a3d1c", 4, .5)], edges=[(hole, .005, oc * .6), (vn, .005, oc * .6)], stitch=[(vl, .012, None), (hole, .017, None), (vn, .017, None)], tris=40000); lacing(p, .013, 1.02, 1.36, .0085, 11, "#4a2f1c", .0026); p.belt(.965, .027, rgb("#43291a"), dk, IRON, off=.0125, big=.034); st, me = Sdf(), Sdf()
    for a, z, w, h, c in ((50, .905, .040, .050, "#5a4630"), (-38, .90, .036, .046, "#6b4a2c"), (-66, .905, .040, .052, "#4f3826"), (74, .92, .030, .050, "#6b5a40")): p.pouch(st, me, a, z, w, h, .020, rgb(c), dk, BR, off=.014)
    p.add("pouches", st, "leather", .0036, 26000, HB.leather(st, rgb("#9a7448"))); p.add("pouches_bu", me, "metal", .002, 2500, steel); q = p.at(-.09, .93, off=.032); c = rgb("#8f8468"); t = Sdf().ell(q + V(0, 0, -.035), (.030, .024, .036), k=.015, col=c).cone(q + V(0, 0, 0), q + V(0, 0, .025), .010, .018, k=.01, col=c); p.add("purse", t, "cloth", .0032, 5000, cloth(amount=.5)); p.boots(.36, rgb("#3d2a1b"), cuff=.12, straps=(.16,)); p.skin(rgb("#b5826e"), 1.52)
    face(p, dict(skin="#b5826e", hair="#2b2019", iris="#6a7f86", eyes=(.0365, 1.643, .0050), up=.0040, down=.0036, low=1.465, wide=.20, mouth=1.578, stache=True, jaw=(.072, .050), of=dict(skin=[(0, 1.67), (.045, 1.61), (0, 1.47), (.01, 1.615), (.095, 1.62)], hair=[(0, 1.54), (.06, 1.55), (.035, 1.59), (0, 1.60, True), (.07, 1.56)], hat=[(0, 1.76), (.13, 1.69), (0, 1.77, True), (.1, 1.66, True), (0, 1.72)], shirt=[(.08, 1.49), (.1, 1.47), (0, 1.52, True)]), crown=("hat", 1.703), where=dict(skin=lambda P: P[:, 2] < 1.703, hair=lambda P: (P[:, 2] < 1.685) & ((P[:, 2] > 1.532) | (P[:, 1] > y_)), hat=lambda P: P[:, 2] > 1.585, shirt=lambda P: P[:, 2] < 1.56)))
    hb = lambda P, N, c: mix(c, rgb("#1f1611"), ss(.016, .012, np.abs(P[:, 2] - 1.735 - .10 * P[:, 1] * 0)) * .8); on_head(p, "hat", "hat", "#3b2c1f", kind="leather", low=1.59, disp=.0028, paint=hb); ft = Sdf(); y = p.J["head"][1]; q = V(.105, y - .01, 1.72); ft.chain([q, q + V(.008, .010, .05), q + V(.006, .03, .10)], [.006, .013, .003], n=6, k=.002, col=rgb("#7a1f18"), squash=((0, 1, .2), .35)); p.add("feather", ft, "cloth", .0024, 2500, cloth(amount=.2))
    beard(p, "#2b2019", 1.60, .012, .0085, .0062, low=1.525, side=.10, curl=.10); hair(p, "#2b2019", .030, .012, .007, lambda P: (P[:, 2] < 1.66) & (P[:, 2] > 1.56) & (P[:, 1] > y - .06), down(.1, .3))

def ingrith(p):
    bl, oc, dk = rgb("#33404c"), "#7a6238", rgb("#24170f"); ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; gown(p, "under", 1.08, .165, "#23251f", off=-.006, a=.006, hem=None); sc = neckline(p, [(0, 1.485), (.02, 1.525), (.06, 1.565)], [(0, 1.57)]); garment(p, "shirt", both(sc, lambda P: 1.10 - P[..., 2], lambda P: ax(P) - .11, body_only(p)), .0020, "#a79c83", stain=.2); roll(p, "shirt_neck", sc, "#b0a68d", .0060)
    h_ = hang(p, 1.10, .275, 10, .012); op = lambda P: np.where((P[..., 1] < yc + .02) & (p.aw(P) < .5), np.where(P[..., 2] > 1.06, .008 + np.clip(P[..., 2] - 1.42, 0, 1) * .8, .010 + np.clip(1.06 - P[..., 2], 0, 2) * .085) - ax(P), -1.); lo = lambda P: np.where(p.aw(P) > .5, .930, .275 + (noise(P, 12, 4) - .5) * .006) - p.z(P); reg = both(torso(p, neckline(p, [(0, 1.50)], [(0, 1.53)]), lambda P: .275 - P[..., 2], sleeve=.930), op)
    garment(p, "coat", reg, .0095, bl, disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .009)(P), h_(P) + folds(p, .004, 10, .4)(P) * ss(1.0, 1.15, P[..., 2])), stain=.35, vox=.0050, tris=60000, paint=[dusty(.27, a=.35)]); t = Sdf(); wv = lambda P: .0008 * np.sign(np.sin((P[..., 0] + P[..., 1] + P[..., 2]) * 330))
    for g, w in ((op, .0135), (lo, .0140)): t.fn(lambda P, g=g, w=w: np.maximum(np.maximum(np.abs(p.B(P) - p.sur["coat"](P)) - .0062 + wv(P), np.abs(g(P) + w) - w), np.maximum(reg(P) - .001, P[..., 2] - 1.47)) * .85, p.B.lo, p.B.hi, k=.002, col=rgb(oc))
    p.add("braid_trim", t, "cloth", .0036, 26000, cloth(amount=.35)); me = Sdf()
    for z in (1.385, 1.29, 1.185):
        for sx in (-1, 1): q = p.at(sx * .024, z, off=.017); me.ell(q, (.011, .006, .009), k=.002, col=BR)
        me.chain([p.at(-.024, z, off=.019), p.at(0, z, off=.021), p.at(.024, z, off=.019)], [.0035] * 3, n=3, k=.001, col=BR)
    p.add("clasps", me, "metal", .0020, 6000, steel); p.belt(1.10, .027, rgb("#43271a"), dk, BR, off=.0155, big=.032, tilt=.04); st, m2 = Sdf(), Sdf(); p.pouch(st, m2, 52, 1.015, .050, .050, .022, rgb("#5a3524"), dk, BR, off=.014); p.add("satchel", st, "leather", .0034, 12000, HB.leather(st, rgb("#8a5a3a"))); p.add("satchel_bu", m2, "metal", .002, 1200, steel); q = p.at(-.145, 1.055, off=.046); d = V(.072, -.008, -.030); s3 = Sdf().chain([q - d, q, q + d], [.021] * 3, n=2, k=.001, col=rgb("#aa9d7f")).chain([q - d * .16, q + d * .16], [.0235] * 2, n=2, k=.001, col=rgb("#5a3524")); p.add("scroll", s3, "cloth", .003, 5000, cloth(amount=.35), uv=5)
    fc = lambda P: np.maximum.reduce([np.where(P[..., 1] > yc + .02, I(ax(P), [0, .1, .2, .26], [1.385, 1.41, 1.47, 1.5]), I(ax(P), [.03, .07, .12, .22], [1.50, 1.425, 1.415, 1.475])) - P[..., 2], np.where(P[..., 1] > p.J["neck"][1] + .01, -1., .050 - ax(P)), np.abs(p.x(P)) - .215, P[..., 2] - 1.575, np.where(P[..., 2] > 1.5, .066 - np.hypot(P[..., 0], P[..., 1] - p.J["neck"][1]), -1.)]); fur_piece(p, "fur_collar", fc, "#6e6c69", length=.036, width=.014, spacing=.50, off=.006, flow=lambda P, N: np.stack([P[:, 0] * 4, (P[:, 1] - yc) * 4, P[:, 2] * 0 - .8], 1)); p.boots(.17, rgb("#44301f")); p.skin(rgb("#b48a76"), 1.56)
    bo = "#7f6e4c"; face(p, dict(skin="#b48a76", hair=bo, brow="#6d5a40", iris="#64808a", eyes=(.0348, 1.6675, .0056), up=.0052, down=.0048, calm=.0030, mouth=1.593, clean=True, of=dict(skin=[(0, 1.71), (.045, 1.63), (0, 1.57), (0, 1.60), (.03, 1.60)], hair=[(0, 1.78), (.08, 1.72), (.088, 1.64), (0, 1.72, True), (0, 1.82)], shirt=[(.045, 1.545), (0, 1.55, True)], fur=[(.11, 1.545), (.1, 1.55, True)]), where=dict(shirt=lambda P: P[:, 2] < 1.575, fur=lambda P: P[:, 2] < 1.575)))
    hair(p, bo, .060, .012, .0068, lambda P: P[:, 2] > 1.60, lambda P, N: np.stack([-P[:, 0] * 2 * (P[:, 1] > 0), .8 + 0 * P[:, 0], np.where(P[:, 2] > 1.80, .1, (1.79 - P[:, 2]) * 5)], 1), lift=.004, curl=.04)

def joan(p):
    ye, le, dk = "#8f7443", rgb("#46301f"), rgb("#24170f"); ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; trousers(p, 1.0, .35, "#5a6054"); nk = neckline(p, [(0, 1.40), (.03, 1.455), (.07, 1.53)], [(0, 1.545)]); garment(p, "shirt", torso(p, nk, 1.0, sleeve=1.155), .0015, ye, disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .010)(P), folds(p, .003, 11)(P)), stain=.25); rolled(p, 1.15, ye, r=.013)
    co = lambda P: np.maximum.reduce([nk(P) + .004, np.where(P[..., 1] > p.J["neck"][1], 1.50, I(ax(P), [0, .05, .08, .11], [1.56, 1.45, 1.40, 1.50])) - P[..., 2], ax(P) - .105]); garment(p, "collar", co, .0125, ye, disp=folds(p, .002, 12), stain=.15, stitch=[(co, .008, None)], tcol="#5d4a28")
    fr = lambda P: P[..., 1] < yc + .02; bib = lambda P: np.where(ax(P) < .145, np.where(fr(P), np.where((ax(P) > .088), 1.6, 1.392), np.where(ax(P) > .085, 1.6, 1.42 + 4 * np.maximum(ax(P) - .05, 0) ** 1.35)), 1.6) ; tp = lambda P: P[..., 2] - bib(P); side = lambda P: ax(P) - I(P[..., 2], [.70, .95, 1.10, 1.2, 1.3, 1.40, 1.5], [.30, .30, .20, .150, .128, .124, .140]); lo = lambda P: .715 + (noise(P, 11, 3) - .5) * .008 - P[..., 2]; reg = both(tp, side, lo, body_only(p)); fold = hang(p, 1.08, .715, 8, .006)
    o = garment(p, "apron", reg, .0095, le, "leather", disp=lambda P: fold(P) - .0018 * crest(noise(P * V(1, 1, .7), 13, 9)), pale="#8a6040", paint=[patchy("#2a1c12", 5, .5)], vox=.0042, tris=52000, stitch=[(lo, .013, None), (lambda P: np.maximum(tp(P), side(P)), .010, None)])
    for i, (x, z, w, h) in enumerate(((0, 1.265, .085, .052), (-.145, .945, .055, .078), (.145, .945, .055, .078))): g = lambda P, x=x, z=z, w=w, h=h: np.maximum.reduce([np.abs(P[..., 0] - x) - w, np.abs(P[..., 2] - z) - h, P[..., 1] - yc + .03]); garment(p, "pocket%d" % i, g, .0150, le * .92, "leather", pale="#8a6040", vox=.0036, tris=7000, cover=False, stitch=[(g, .008, None)])
    me = Sdf()
    for x, z in ((-.10, 1.385), (.10, 1.385), (-.19, 1.055), (.19, 1.055), (-.09, 1.05), (.09, 1.05)): me.ell(p.at(x, z, off=.0155), (.0075, .005, .0075), k=.001, col=BR)
    p.add("rivets", me, "metal", .002, 3000, steel); p.belt(1.09, .024, rgb("#4a2f1e"), dk, BR, off=.0125, tilt=.03, big=.034); p.boots(.385, rgb("#33261b"), cuff=.03, straps=(.13, .17)); p.skin(rgb("#5f3d2c"), 1.52)
    face(p, dict(skin="#61402f", hair="#17110e", iris="#3a2415", white="#b5aa9a", eyes=(.0355, 1.6465, .0056), up=.0056, down=.0044, mouth=1.577, clean=True, teeth=True, mouth_w=.0285, lip=.0070, of=dict(skin=[(0, 1.69), (.045, 1.61), (0, 1.52), (0, 1.60), (.03, 1.63)], hair=[(0, 1.722), (.078, 1.67), (.085, 1.57)], cap=[(0, 1.76), (.10, 1.66), (0, 1.70, True), (0, 1.62, True), (.07, 1.54), (.05, 1.56, True)], shirt=[(.08, 1.505), (0, 1.52, True)], teeth=[(0, 1.577), (.01, 1.577)]), where=dict(teeth=lambda P: np.zeros(len(P), bool), shirt=lambda P: P[:, 2] < 1.545))); on_head(p, "cap", "cap", "#6b2a1e", hem="#54211a"); hair(p, "#17110e", .020, .009, .0062, lambda P: P[:, 2] > 1.54, down(.2, .4), lift=.003, curl=.15)

def mother_elm(p):
    sk, mo = rgb("#8d8f99"), rgb("#465222"); ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; nk = neckline(p, [(0, 1.49), (.05, 1.535), (.09, 1.57)], [(0, 1.60)]); h_ = hang(p, 1.10, .03, 13, .018); reg = torso(p, nk, .030, hole=.19, ragged=.02)
    bark = lambda P, N, c: mix(c, rgb("#7d8a6a"), ss(.58, .70, fbm(P, 9, 3, 7)) * .25); garment(p, "gown", reg, .0010, mo, disp=lambda P: h_(P) * ss(1.1, .9, P[..., 2]) - .0045 * fbm(P, 45, 3, 3), stain=.5, vox=.0056, tris=70000, paint=[patchy("#2c3a16", 6, .7), patchy("#56652c", 9, .4, 2), bark]); rng = np.random.default_rng(4); vi = Sdf()
    for k in range(13):
        a0, z, L = rng.uniform(-2.6, 2.6), .06, []
        for i in range(9): z_ = .05 + i * rng.uniform(.065, .105); a = a0 + math.sin(i * .9 + k) * .16 * (1 if i % 2 else .7); d = V(math.sin(a), -math.cos(a), 0); L.append(S.hit(p.base, (0, yc, z_), tuple(d), 1.) + d * .004)
        vi.chain(L, [.0085 - .0006 * i for i in range(9)], n=4, k=.002, col=rgb("#6b5a40"))
    p.add("vines", vi, "leather", .0044, 22000, HB.leather(vi, rgb("#9a8a68"))); leaf = [rgb(c) for c in ("#35441d", "#465522", "#283616", "#566430", "#3d4d23")]
    fur_piece(p, "leaves_low", lambda P: np.maximum(reg(P), np.where(P[..., 2] < .62, (fbm(P, 7, 2, 5) - .52) * .2, 1.)), mo, off=.0030, length=lambda P: I(P[:, 2], [0, .6], [.085, .055]), width=.034, spacing=.62, lift=.30, pal=leaf); sh = lambda P: np.maximum.reduce([1.47 + .03 * np.sin(p.x(P) * 40) - p.z(P), P[..., 2] - 1.60, .10 - np.abs(p.x(P)), (p.aw(P) - .75) * .1]); fur_piece(p, "leaves_shoulder", sh, mo, off=.0060, length=.090, width=.036, spacing=.50, lift=.35, pal=leaf, flow=lambda P, N: np.stack([np.sign(P[:, 0]) * 1., P[:, 0] * 0, P[:, 2] * 0 - .45], 1))
    def arms(P, N, c): z = p.z(P); m = ss(.98, 1.06, z) * ss(1.42, 1.33, z) * ss(.40, .50, fbm(P, 14, 3, 3) + .12) * (p.aw(P) > .4); return mix(mix(c, c * .75, ss(.3, .9, np.sin(P[:, 0] * 260 + fbm(P, 12, 2) * 9)) * .35), mix(rgb("#4a5a26"), rgb("#2f3d18"), fbm(P, 30, 2)), m * .9)
    p.skin(sk, 1.60, extra=arms, feet=.02); face(p, dict(skin="#8d8f99", hair="#465222", brow="#6c6e74", iris="#a8d45a", white="#8fb04e", glow=True, eyes=(.0360, 1.767, .0050), up=.0050, down=.0036, low=1.38, wide=.24, soft=.5, mouth=1.697, clean=True, of=dict(skin=[(0, 1.81), (.04, 1.72), (0, 1.60), (0, 1.69)], hair=[(0, 1.88), (.09, 1.80), (.12, 1.62), (0, 1.80, True), (0, 1.55, True), (.12, 1.55, True)]), where=dict(hair=lambda P: P[:, 2] > 1.40))); y = p.J["head"][1]
    o = p.locks("hair", p.faceob, lambda P, N: p.hw(P), lambda P, N: np.stack([P[:, 0] * (2.5 + 16 * (P[:, 1] < y) * (P[:, 2] > 1.78)), .15 + (P[:, 1] - y) * 2, -.9 + 0 * P[:, 0]], 1), .070, .019, leaf, spacing=.0105, lift=.012, seed=8, curl=.16)

def nan(p):
    br, pu, le, dk = "#332a22", rgb("#2f2540"), rgb("#4a3322"), rgb("#24170f"); ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; h_ = hang(p, 1.02, .09, 12, .012); ga = torso(p, neckline(p, [(0, 1.20), (.06, 1.38)], [(0, 1.40)]), .092, sleeve=.845)
    garment(p, "gown", ga, .0010, br, disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .008)(P), h_(P)), stain=.5, vox=.0052, tris=60000, paint=[dusty(.09)]); u = Sdf().fn(lambda P: np.maximum(np.abs(p.B(P) + h_(P) - .001) - .0065, np.maximum(.088 - P[..., 2], P[..., 2] - .125)) * .8, (-.5, -.5, .05), (.5, .5, .15), k=.002, col=rgb(br) * .6); p.add("gown_hem", u, "cloth", .0046, 9000, cloth())
    vn = neckline(p, [(0, 1.265), (.03, 1.32), (.07, 1.39)], [(0, 1.42)]); sl = lambda P: np.where(P[..., 1] > yc + .02, 1.02 + .9 * ax(P) * (p.aw(P) < .5) + .10 * (p.aw(P) >= .5), np.where(p.aw(P) > .5, 1.13, 1.06)) + (noise(P, 12, 3) - .5) * .012 - p.z(P); wrap = lambda P: np.exp(-((P[..., 0] * .75 + P[..., 2] - 1.235) / .006) ** 2) * (P[..., 1] < yc); garment(p, "shawl", both(vn, sl), .0110, pu, disp=lambda P: folds(p, .0070, 9, 1.3)(P) + .005 * wrap(P), stain=.35, edges=[(sl, .006, pu * 1.7)], stitch=[(sl, .018, None)], tcol="#6a5a80")
    side = lambda P: ax(P) - I(P[..., 2], [.44, .9, 1.03], [.205, .165, .130]); lo = lambda P: .448 + (noise(P, 14, 3) - .5) * .020 - P[..., 2]; fa = lambda P: h_(P) + .0035 * np.sin(P[..., 0] * 95 + 3 * noise(P * V(1, 0, .6), 4, 2)) * ss(1.02, .8, P[..., 2]); garment(p, "apron", both(side, lo, lambda P: P[..., 2] - 1.03, lambda P: P[..., 1] - yc + .01, body_only(p)), .0095, "#6f695e", disp=fa, stain=.55, cover=False, paint=[dusty(.45, "#3a3025", .6)], stitch=[(side, .010, None), (lo, .014, None)], tcol="#3d372e")
    p.belt(1.03, .026, rgb("#4a2f1e"), dk, IRON, off=.0125, big=.030); st, me = Sdf(), Sdf(); p.pouch(st, me, -50, .935, .050, .060, .022, le * 1.2, dk, IRON, off=.014); p.pouch(st, me, 50, .955, .030, .040, .016, le * 1.5, dk, IRON, off=.014); p.add("pouches", st, "leather", .0034, 16000, HB.leather(st, le * 2)); p.add("pouches_bu", me, "metal", .002, 1500, steel)
    gl = lambda P: np.maximum.reduce([p.z(P) - .868, .725 - p.z(P), (.5 - p.aw(P)) * .05]); garment(p, "gloves", gl, .0040, le, "leather", vox=.0034, tris=18000, edges=[(lambda P: p.z(P) - .868, .008, le * .6)], stitch=[(lambda P: p.z(P) - .868, .024, None)]); p.boots(.13, rgb("#33261b")); p.skin(rgb("#ac846a"), 1.40)
    wh = "#9fa09d"; c = p.J["head"]; face(p, dict(skin="#b08a6e", hair=wh, brow="#8a8378", iris="#5d84a0", iris_l="#a9aba4", eyes=(.0450, 1.527, .0068), half=.0170, up=.0060, down=.0060, calm=.0038, low=1.24, wide=.27, mouth=1.446, clean=True, of=dict(skin=[(0, 1.56), (.05, 1.49), (0, 1.40), (0, 1.47), (.03, 1.44), (.02, 1.54)], hair=[(.085, 1.47), (.11, 1.38), (.13, 1.32), (0, 1.34, True), (.1, 1.36, True)], hat=[(0, 1.65), (.17, 1.55), (0, 1.66, True), (.15, 1.50, True), (.06, 1.60), (0, 1.50, True)], shawl=[(.05, 1.30), (.16, 1.28), (0, 1.26, True)]), crown=("hat", 1.597), where=dict(skin=lambda P: P[:, 2] < 1.597, hair=lambda P: (P[:, 2] < 1.60) & ((np.abs(P[:, 0]) > .058) | (P[:, 2] > 1.50) | ~(P[:, 1] < p.J["head"][1])), hat=lambda P: P[:, 2] > 1.43, shawl=lambda P: P[:, 2] < 1.42)))
    on_head(p, "hat", "hat", "#3a3028", low=1.435, disp=.0045, paint=lambda P, N, q: mix(q, rgb("#1d1713"), ss(.014, .010, np.abs(P[:, 2] - 1.598)) * .7)); hair(p, wh, .090, .014, .0085, lambda P: (P[:, 2] > 1.28) & ((P[:, 2] > 1.44) | (np.abs(P[:, 0]) > .080) | (P[:, 1] > c[1])), down(.25, .05), lift=.005, curl=.08, stations=6)
    hs = Sdf(); q = V(-.095, c[1] - .09, 1.625)
    for i, a in enumerate((-.9, -.45, 0, .4, .8)): d = V(math.sin(a) * .05, -.006, math.cos(a) * .05); hs.chain([q, q + d * .6, q + d], [.0028, .0045, .002], n=3, k=.001, col=rgb(("#6a6a40", "#84795a", "#55602f", "#8a8060", "#6a6a40")[i]))
    p.add("herbs", hs, "cloth", .0022, 4000, cloth(amount=.2))

def rook(p):
    red, bk_, dk = rgb("#4a1a18"), rgb("#262422"), rgb("#1f1612"); ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; trousers(p, 1.03, .40, "#3a3a39"); mail(p, "mail", torso(p, neckline(p, [(0, 1.49)], [(0, 1.5)]), 1.0, sleeve=1.19)); lo = lambda P: .955 + (noise(P, 10, 3) - .5) * .004 - P[..., 2]; side = lambda P: armhole(p, 0.165)(P)
    top = neckline(p, [(0, 1.50)], [(0, 1.51)]); sl = slit(p, .002, 1.02, .10); reg = both(top, lo, side, sl); seams = lambda P: np.minimum.reduce([np.abs(P[..., 2] - 1.24 - .28 * np.abs(ax(P) - .06)), np.abs(P[..., 2] - 1.13), np.abs(ax(P) - .085 - .25 * np.maximum(1.24 - P[..., 2], 0)) + 9 * (P[..., 2] > 1.24), ax(P)])
    o = garment(p, "brigandine", reg, .0105, red, "leather", disp=lambda P: .0030 * ss(.006, .001, seams(P)) - .0015 * crest(noise(P, 13, 9)), pale="#7d3a30", paint=[patchy("#2a1010", 6, .45)], vox=.0040, tris=46000, edges=[(lo, .007, "#33120f"), (side, .006, "#2a1a14")])
    for g, d in ((lambda P: P[..., 2], 1.262), (lambda P: P[..., 2], 1.165), (lo, -.020), (lambda P: ax(P), .020), (lambda P: P[..., 2], 1.39), (side, -.022)): p.rivet(o, g, d, .0110, .034, .0042, IRON, lambda P: np.maximum(reg(P) + .008, P[..., 2] - 1.45))
    pauldron(p, "plates_low", 1.285, 1.40, .175, red * .9, .013, rivets=True); pauldron(p, "plates", 1.38, 1.545, .16, red, .020, rivets=True); p.belt(1.095, .018, bk_ * .8, dk * .7, IRON, off=.0155, big=.030, name="belt"); p.belt(1.045, .018, bk_ * .8, dk * .7, IRON, off=.0165, tilt=.09, big=.030, tail=False, name="belt2"); p.bracers(.955, 1.20, rgb("#2b2522"), off=.008, straps=3); p.boots(.45, rgb("#26201c"), cuff=.145, straps=(.22, .15)); p.skin(rgb("#b38672"), 1.60)
    face(p, dict(skin="#b38672", hair="#17130f", iris="#4a5a52", eyes=(.0335, 1.707, .0052), half=.0140, up=.0040, down=.0042, wide=.22, low=1.58, mouth=1.64, stache=True, of=dict(skin=[(0, 1.713), (.045, 1.68), (.01, 1.69), (.05, 1.69)], hair=[(0, 1.60), (.06, 1.64), (0, 1.775), (.03, 1.77), (.03, 1.655)], hood=[(0, 1.84), (.10, 1.75), (0, 1.75, True), (.11, 1.60), (0, 1.55, True), (.12, 1.52), (.07, 1.53), (0, 1.50), (.08, 1.80)]), where=dict(skin=lambda P: (np.abs(P[:, 0]) < .074) & (P[:, 1] < p.J["head"][1]) & (P[:, 2] < 1.765), hood=lambda P: (P[:, 2] > 1.785) | (np.abs(P[:, 0]) > .088) | (P[:, 2] < 1.585) | (P[:, 1] > p.J["head"][1] + .02), hair=lambda P: (P[:, 2] < 1.79) & (P[:, 2] > 1.58))))
    cw = lambda P: np.maximum.reduce([np.where(P[..., 1] > yc + .02, I(ax(P), [0, .1, .2], [1.48, 1.49, 1.55]), I(ax(P), [0, .06, .13, .2], [1.44, 1.45, 1.51, 1.56])) - P[..., 2], ax(P) - .19, P[..., 2] - 1.62, (p.aw(P) - .3) * .05, np.where(P[..., 1] < p.J["neck"][1], I(P[..., 2], [1.50, 1.54, 1.6], [0, .03, .065]) - ax(P), -1.)]); garment(p, "cowl", cw, .0120, "#24211f", disp=folds(p, .0080, 12, 1.6), stain=.3); on_head(p, "hood", "hood", "#292624", hem="#35302c", off=.0035, low=1.52, disp=.0045, tris=26000)
    beard(p, "#17130f", 1.68, .014, .0085, .0060, low=1.585, curl=.08); hair(p, "#17130f", .036, .010, .0062, lambda P: (P[:, 2] > 1.74) & (P[:, 1] < p.J["head"][1]), lambda P, N: np.stack([.5 + P[:, 0] * 3, -.1 + 0 * P[:, 0], -1 + 0 * P[:, 0]], 1), lift=.004)

def silas(p):
    p.weave = {"coat": 3.4}
    te, pu, ye, dk = rgb("#2f4f49"), rgb("#43203a"), rgb("#9a7636"), rgb("#24170f"); ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; trousers(p, .64, .38, "#33271f"); nk = neckline(p, [(0, 1.44), (.03, 1.50), (.06, 1.57), (.085, 1.62)], [(0, 1.60)]); un = both(neckline(p, [(0, 1.50), (.03, 1.53), (.07, 1.60)], [(0, 1.58)]), lambda P: 1.03 - P[..., 2], lambda P: ax(P) - .08, body_only(p)); garment(p, "shirt", un, -.0030, "#a08a5c", stain=.2)
    lo = lambda P: .565 + (noise(P, 12, 3) - .5) * .006 - P[..., 2]; sl = slit(p, -.004, 1.03, .17); q_ = quilt(p); fold = hang(p, 1.05, .565, 8, .008); reg = both(torso(p, nk, lo, sleeve=1.0), sl); ce = lambda P: np.maximum(lo(P), sl(P) - np.where(P[..., 2] > 1.02, 1., 0.))
    garment(p, "coat", reg, .0095, te, disp=lambda P: q_(P) + np.where(p.aw(P) > .5, 0, fold(P)), stain=.35, vox=.0042, tris=66000, paint=[dusty(.56, a=.35)], edges=[(ce, .0075, te * .55), (nk, .0065, te * .55)]); cu = lambda P: np.maximum.reduce([.935 - p.z(P), p.z(P) - 1.05, (.5 - p.aw(P)) * .05]); garment(p, "cuffs", cu, .0150, ye, stain=.25, edges=[(cu, .006, ye * .6)], stitch=[(cu, .016, None)], tcol="#5a431c", disp=folds(p, .002, 12)); me = Sdf()
    for z in (1.435, 1.33, 1.215):
        for sx in (-1, 1): q = p.at(sx * .026, z, off=.014); me.ell(q, (.014, .005, .008), k=.002, col=BR).ell(q + V(sx * .016, .001, 0), (.007, .004, .007), k=.002, col=BR)
        me.chain([p.at(-.018, z, off=.016), p.at(.018, z, off=.016)], [.0038] * 2, n=2, k=.001, col=BR)
    p.add("clasps", me, "metal", .0020, 7000, steel); sa = lambda P: np.maximum(np.abs(P[..., 2] - 1.135) - .045, (p.aw(P) - .4) * .05); garment(p, "sash", sa, .0150, pu, disp=lambda P: .0040 * np.sin(P[..., 2] * 260 + 5 * noise(P * V(1, 1, 0), 6, 3)), stain=.25, cover=False)
    t = Sdf().fn(lambda P: np.maximum.reduce([np.abs(p.B(P) + fold(P) * .6 - .0185 - .004 * np.sin(P[..., 0] * 190)) - .0055, np.abs(P[..., 0] - .165) - .046, .70 + (noise(P, 30, 2) - .5) * .02 - P[..., 2], P[..., 2] - 1.12, P[..., 1] - p.J["hips"][1]]) * .8, (.05, -.5, .65), (.3, .1, 1.14), k=.003, col=pu); p.add("sash_end", t, "cloth", .0042, 9000, cloth(amount=.3)); p.belt(1.062, .021, rgb("#4a2f1e"), dk, BR, off=.0165, big=.030, tail=False); b, c_ = Sdf(), Sdf()
    for x, z, h, c, w in ((-.195, .99, .040, "#3d6068", .022), (-.140, .985, .030, "#6b6a30", .026), (-.085, 1.0, .026, "#7a2f1e", .025), (.215, 1.0, .036, "#4a6a70", .020)): q = p.at(x, z, off=.030); b.ell(q + V(0, 0, -.006), (w, w * .8, h * .8), k=.01, col=rgb(c)).cone(q + V(0, 0, h * .6), q + V(0, 0, h + .012), .0085, .0095, k=.006, col=rgb(c)); c_.cone(q + V(0, 0, h + .014), q + V(0, 0, h + .026), .0075, .0085, k=.001, col=rgb("#a07c4c")).fn(lambda P, q=q, w=w: np.maximum(np.hypot(np.hypot(P[..., 0] - q[0], (P[..., 1] - q[1]) * 1.2) - w * .98, P[..., 2] - q[2]) - .004, -1.), q - .05, q + .05, k=.001, col=dk)
    p.add("bottles", b, "wet", .0028, 7000); p.add("corks", c_, "leather", .0026, 6000, HB.leather(c_, rgb("#c09a68"))); p.boots(.44, rgb("#44301f"), cuff=.035, straps=(.15,)); p.skin(rgb("#7a5440"), 1.58); blk = "#14100e"; y = p.J["head"][1]
    face(p, dict(skin="#80583f", hair=blk, iris="#4a3018", white="#b0a594", eyes=(.0363, 1.719, .0052), up=.0044, down=.0042, low=1.45, wide=.27, mouth=1.643, stache=True, of=dict(skin=[(0, 1.75), (.045, 1.69), (0, 1.69), (0, 1.70)], hair=[(0, 1.61), (.06, 1.66), (.09, 1.66), (0, 1.58, True), (.05, 1.50, True), (.03, 1.665)], hat=[(0, 1.84), (.18, 1.74), (.06, 1.86), (0, 1.84, True), (.18, 1.75, True), (0, 1.79), (-.18, 1.72), (0, 1.77, True)], coat=[(.10, 1.56), (.085, 1.62), (.15, 1.54), (.15, 1.53, True)]), crown=("hat", 1.77), where=dict(skin=lambda P: P[:, 2] < 1.77, hair=lambda P: P[:, 2] < 1.77, hat=lambda P: P[:, 2] > 1.655, coat=lambda P: P[:, 2] < 1.64)))
    on_head(p, "hat", "hat", "#4a2340", low=1.66, disp=.0030, paint=lambda P, N, q: mix(q, rgb("#2c4a45"), ss(.019, .016, np.abs(P[:, 2] - 1.787 - .08 * (P[:, 1] - y) - .05 * P[:, 0])) * (np.hypot(P[:, 0], P[:, 1] - y) < .135)), tris=24000); beard(p, blk, 1.685, lambda P: I(P[:, 2], [1.55, 1.62, 1.68], [.040, .034, .018]), low=1.545, curl=.08); hair(p, blk, .085, .014, .0085, lambda P: (P[:, 2] < 1.76) & (P[:, 2] > 1.50) & ((np.abs(P[:, 0]) > .062) | (P[:, 1] > y)), down(.15, .15), lift=.006, stations=6)

def tansy(p):
    bl, cr = rgb("#323f52"), "#a3967a"; ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; c = p.J["head"]; HF_ = __import__("hero_faces"); garment(p, "hose", lambda P: np.maximum.reduce([P[..., 2] - .60, .11 - P[..., 2], (p.aw(P) - .4) * .05]), 0., "#6f6b62", disp=lambda P: .0012 * np.cos(np.arctan2(np.abs(P[..., 0]) - .11, P[..., 1]) * 36) + legs(p, .003)(P), stain=.4)
    nk = neckline(p, [(0, 1.40), (.03, 1.46), (.09, 1.50)], [(0, 1.50)]); garment(p, "shirt", torso(p, lambda P: nk(P) - .012, 1.35, sleeve=.905), .0010, cr, disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .008)(P), 0), stain=.2); rolled(p, .905, cr, r=.009); roll(p, "neck", nk, cr, .0065)
    lo = lambda P: np.where(p.aw(P) > .5, 1.195, .435 + (noise(P, 12, 3) - .5) * .008) - p.z(P); h_ = hang(p, 1.09, .435, 10, .012); reg = both(torso(p, nk, lambda P: .435 - P[..., 2], sleeve=1.195)); garment(p, "dress", reg, .0085, bl, disp=lambda P: np.where(p.aw(P) > .45, folds(p, .005, 11)(P), h_(P) + folds(p, .004, 9, .5)(P) * ss(.95, 1.15, P[..., 2])), stain=.35, vox=.0048, tris=56000, paint=[dusty(.43, a=.45)], edges=[(lo, .007, bl * .65)], stitch=[(lo, .020, None)], tcol="#7f8a92")
    lacing(p, .012, 1.35, 1.42, .0085, 4, "#6b4428", .0024); rope_belt(p, 1.095, off=.0150, r=.0080, knot=-.09, ends=((-.125, .90), (-.08, .80))); patch(p, "patch_a", .065, 1.225, .032, .036, "#4a3020", .0125); patch(p, "patch_b", -.148, .63, .050, .070, "#432320", .0135); patch(p, "patch_c", .155, .755, .055, .075, "#4f5046", .0135); p.boots(.125, rgb("#3f2a1b")); p.skin(rgb("#c29680"), 1.50); bo = "#96794a"
    freck = lambda P, N, q: mix(q, q * V(.72, .52, .42), (noise(P, 330, 5) > .76) * ss(.085, .03, np.abs(P[:, 0])) * ss(.030, .012, np.abs(P[:, 2] - 1.645)) * .55); face(p, dict(skin="#c29680", hair=bo, brow="#8a6c40", iris="#5a3a22", eyes=(.0500, 1.671, .0082), half=.0185, up=.0082, down=.0068, low=1.44, calm=.0026, makeup=freck, mouth=1.587, clean=True, of=dict(skin=[(0, 1.72), (.05, 1.62), (0, 1.55), (.11, 1.66), (0, 1.50), (0, 1.62), (.03, 1.57)], hair=[(0, 1.80), (.12, 1.74), (.14, 1.66), (.13, 1.55), (0, 1.70, True), (.1, 1.60, True)], dress=[(0, 1.38), (.15, 1.45)], neck=[(.07, 1.465)]), where=dict(dress=lambda P: P[:, 2] < 1.50, neck=lambda P: P[:, 2] < 1.50)))
    hair(p, bo, .066, .014, .0085, lambda P: P[:, 2] > 1.60, parted(p, 1.69), lift=.004, curl=.04); HF_.h = V(0, 0, 0); b = Sdf()
    for sx in (-1, 1): L = [S.hit(p.H.sdf(), (sx * .05, c[1] - .02, z), (sx * .9, -.45, 0), .4) + V(sx * .008, -.006, 0) for z in (1.60, 1.555, 1.51)] + [p.at(sx * .125, 1.46, off=.018), p.at(sx * .120, 1.40, off=.022), p.at(sx * .112, 1.355, off=.022)]; HF_.plait(b, [tuple(q) for q in L], .024, rgb(bo))
    p.add("plaits", b, "fur", .0030, 20000, lambda P, N, q: q * (.72 + .55 * fbm(P * V(1, 1, .4), 90, 2))[:, None], uv=6)

def wren(p):
    gr, ol, le, dk = rgb("#33472a"), rgb("#4a4a2c"), rgb("#4a2f1e"), rgb("#24170f"); ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; nk = neckline(p, [(0, 1.30), (.03, 1.36), (.08, 1.45)], [(0, 1.45)]); garment(p, "blouse", torso(p, nk, 1.05, sleeve=1.11), .0010, "#a99f88", disp=lambda P: np.where(p.aw(P) > .45, sleeve(p, .010)(P), folds(p, .003, 12)(P)), stain=.2); rolled(p, 1.105, "#a99f88", r=.010); gown(p, "skirt", 1.06, .20, ol, n=11, a=.012)
    vl = lambda P: 1.0 + .04 * ss(.0, .08, ax(P)) * 1. - P[..., 2]; vt = neckline(p, [(0, 1.285), (.09, 1.31)], [(0, 1.30)]); op = slit(p, .012, 9., 0.); reg = both(vt, vl, op, armhole(p, .15)); garment(p, "corset", reg, .0075, le, "leather", disp=lambda P: .0022 * np.exp(-((np.abs(ax(P) - .062)) / .0024) ** 2) - .0016 * crest(noise(P, 13, 9)), pale="#8a6040", edges=[(vl, .006, le * .6), (op, .0055, le * .6), (vt, .0055, le * .6)], stitch=[(vl, .018, None)]); lacing(p, .020, 1.06, 1.28, .0075, 7, "#8a6a42"); p.belt(1.085, .020, rgb("#43291a"), dk, BR, off=.0115, big=.027)
    def cape(P): z = p.z(P); x = np.abs(p.x(P)); return np.maximum.reduce([np.where(P[..., 1] > yc + .02, I(x, [0, .15, .28], [1.195, 1.22, 1.27]), I(x, [.06, .12, .2, .28], [1.22, 1.24, 1.245, 1.265])) + .006 * np.sin(x * 60) - z, np.where(P[..., 1] > yc + .02, -1., I(z, [1.2, 1.38, 1.45], [.060, .010, .045]) - x), P[..., 2] - 1.50, np.where(P[..., 2] > 1.44, .062 - np.hypot(P[..., 0], P[..., 1] - p.J["neck"][1]), -1.)])
    garment(p, "cape", cape, .0120, gr, disp=folds(p, .0080, 9, .35), stain=.35, edges=[(cape, .006, gr * .6)], stitch=[(cape, .019, None)], tcol="#8f8a58"); hd = lambda P: np.maximum.reduce([np.where(P[..., 1] > yc + .02, I(ax(P), [0, .09, .16], [1.305, 1.34, 1.44]), I(ax(P), [.05, .1, .17], [1.44, 1.42, 1.45])) - P[..., 2], ax(P) - .165, np.where(P[..., 1] < yc, .045 - ax(P), -1.), P[..., 2] - 1.515, np.where(P[..., 2] > 1.43, .064 - np.hypot(P[..., 0], P[..., 1] - p.J["neck"][1]), -1.)]); garment(p, "hood", hd, .0210, gr * 1.1, disp=folds(p, .0080, 11, .9), stain=.3)
    cl = Sdf(); cl.chain([p.at(-.03, 1.395, off=.018), p.at(0, 1.388, off=.022), p.at(.03, 1.395, off=.018)], [.004] * 3, n=4, k=.002, col=BR).ell(p.at(-.032, 1.395, off=.018), (.011, .006, .011), k=.002, col=BR).ell(p.at(.032, 1.395, off=.018), (.011, .006, .011), k=.002, col=BR); p.add("clasp", cl, "metal", .002, 3000, steel); st = Sdf(); d = p.strip(st, [p.at(.0, 1.235), p.at(-.08, 1.11), p.at(-.145, 1.02)], .0125, .0245, rgb("#43291a")); d2 = p.strip(st, [p.at(-.05, 1.22, 1), p.at(-.13, 1.08, 1), p.at(-.17, .99, 1)], .0125, .0245, rgb("#43291a")); o = p.add("strap", st, "leather", .0036, 14000, HB.leather(st, rgb("#8a5a3a")))
    b, me = Sdf(), Sdf(); c = rgb("#553422"); bag = lambda P: np.maximum.reduce([P[..., 0] - I(P[..., 2], [.77, .80, .90, 1.02], [-.150, -.118, -.100, -.135]), .775 - P[..., 2], P[..., 2] - 1.025, (p.aw(P) - .35) * .05]); flap = lambda P: np.maximum(bag(P) + .004, .885 + .10 * np.abs(P[..., 0] + .19) - P[..., 2])
    garment(p, "satchel_body", bag, .0130, c, "leather", stitch=[(bag, .012, None)], vox=.0042, tris=14000, cover=False); garment(p, "satchel_flap", flap, .0190, c * .85, "leather", stitch=[(flap, .010, None)], vox=.0042, tris=10000, cover=False)
    for x in (-.235, -.160): q = p.at(x, .885, off=.024); b.box(q, (.009, .005, .050), round=.002, k=.001, col=dk); HB.buckle(me, q + V(0, -.007, -.020), np.eye(3), .013, .013, BR)
    p.pouch(b, me, 52, 1.0, .034, .042, .018, rgb("#5a3a26"), dk, BR, off=.014); p.add("satchel", b, "leather", .0036, 20000, HB.leather(b, c * 1.9)); p.add("satchel_bu", me, "metal", .002, 3000, steel); q = p.at(.155, 1.06, off=.026); g_ = rgb("#4a5a2c"); h2 = Sdf().ell(q + V(0, 0, -.025), (.030, .026, .038), k=.015, col=g_).cone(q, q + V(0, 0, .030), .011, .020, k=.01, col=g_); p.add("herb_bag", h2, "cloth", .0032, 5000, cloth(amount=.4)); p.boots(.18, rgb("#3d281a")); p.skin(rgb("#b58a74"), 1.47); rd = "#5a2a18"; y = p.J["head"][1]
    face(p, dict(skin="#b58a74", hair=rd, brow="#4a2a1c", iris="#4f6a42", eyes=(.0348, 1.6055, .0066), half=.0155, up=.0066, down=.0052, calm=.0026, low=1.42, mouth=1.538, clean=True, of=dict(skin=[(0, 1.65), (.045, 1.57), (0, 1.47), (0, 1.55), (.03, 1.54), (.085, 1.59)], hair=[(0, 1.71), (.08, 1.65), (0, 1.65, True), (-.08, 1.50), (0, 1.57, True)], hood=[(.11, 1.47), (.09, 1.46), (0, 1.47, True)]), where=dict(hood=lambda P: P[:, 2] < 1.52)))
    hair(p, rd, .065, .012, .0070, lambda P: P[:, 2] > 1.52, parted(p, 1.625, 12), lift=.004, curl=.05); HF_ = __import__("hero_faces"); HF_.h = V(0, 0, 0); b = Sdf(); L = [S.hit(p.H.sdf(), (-.04, y, z), (-.85, -.5, 0), .4) + V(-.006, -.008, 0) for z in (1.55, 1.50)] + [p.at(x, z, off=.030) for x, z in ((-.085, 1.44), (-.078, 1.37), (-.074, 1.30), (-.072, 1.24))]; HF_.plait(b, [tuple(q) for q in L], .021, rgb(rd)); p.add("plait", b, "fur", .0030, 16000, lambda P, N, q: q * (.72 + .55 * fbm(P * V(1, 1, .4), 90, 2))[:, None], uv=6)

def ysolde(p):
    wh, cr, gr = "#a9a392", "#9c8f74", rgb("#4f5b45"); ax = lambda P: np.abs(P[..., 0]); yc = p.J["chest"][1]; nk = neckline(p, [(0, 1.44), (.03, 1.49), (.08, 1.53)], [(0, 1.54)]); h_ = hang(p, 1.10, .14, 12, .012); ra = torso(p, nk, .142, hole=.20); fo = lambda P: h_(P) + folds(p, .004, 10, .4)(P) * ss(.95, 1.15, P[..., 2]); garment(p, "robe", ra, .0010, wh, disp=fo, stain=.22, vox=.0052, tris=56000, paint=[dusty(.14, "#6a5a42", .5)])
    u = Sdf().fn(lambda P: np.maximum(np.abs(p.B(P) + h_(P) - .001) - .0065, np.maximum(.138 - P[..., 2], P[..., 2] - .175)) * .8, (-.5, -.5, .1), (.5, .5, .2), k=.002, col=rgb(wh) * .75); p.add("robe_hem", u, "cloth", .0046, 9000, cloth(amount=.3)); sv = lambda P: np.maximum(.912 + (noise(P, 12, 3) - .5) * .01 - p.z(P), -armhole(p, .165)(P) - .012); garment(p, "sleeves", sv, .0040, cr, disp=sleeve(p, .011), stain=.25, edges=[(lambda P: .912 - p.z(P), .008, rgb(cr) * .7)])
    def stole(P): z = P[..., 2]; f_ = np.maximum(I(z, [.38, 1.1, 1.3, 1.45, 1.5], [.078, .068, .062, .068, .085]) - ax(P), ax(P) - I(z, [.38, 1.1, 1.3, 1.42, 1.50], [.172, .150, .150, .185, .215])); b_ = np.maximum(ax(P) - I(z, [1.12, 1.35, 1.45, 1.50], [.055, .115, .17, .215]), 1.115 - z); return np.maximum.reduce([np.where(P[..., 1] > yc + .02, b_, np.maximum(f_, .385 - z)), P[..., 2] - 1.52, armhole(p, .235)(P)])
    def leaves(P, N, c):  # oak twigs sewn on the ends and at the breast
        x = np.abs(P[:, 0]) - I(P[:, 2], [.38, 1.1, 1.3, 1.45], [.125, .109, .106, .126]); z = P[:, 2]; on = (P[:, 1] < yc) & (((z > .42) & (z < .72)) | ((z > 1.24) & (z < 1.44))); stem = ss(.0032, .0018, np.abs(x - .010 * np.sin(z * 38))); k = np.round(z / .052); w = (z - k * .052) ; sg = np.where(k % 2 == 0, 1., -1.); u_, v_ = (x - sg * .019) * .8 + sg * w * .6, w * .8 - sg * (x - sg * .019) * .6; lf = np.hypot(u_ / .0200, v_ / .0095) < 1; c = mix(c, rgb("#5a4a2c"), stem * on * .9); return mix(c, np.where((k % 3 == 0)[:, None], rgb("#7a4a26"), rgb("#6b7a42")), lf * on * .95)
    garment(p, "stole", stole, .0120, gr, disp=lambda P: h_(P) * .8, stain=.3, vox=.0038, tris=40000, paint=[leaves], cover=False, edges=[(stole, .0055, gr * .55)], stitch=[(stole, .017, None)], tcol="#a59a6c"); rope_belt(p, 1.115, off=.0080, r=.0075, col="#7d7258"); rope_belt.__call__ if False else None; r2 = Sdf(); q = p.at(0, 1.10, off=.020); c = rgb("#7d7258"); r2.ell(q, (.016, .012, .016), k=.004, col=c)
    for x, z1 in ((-.028, .69), (.022, .63)): L = [q] + [p.at(x, v, off=.014) for v in np.linspace(1.03, z1, 6)]; r2.chain(L, [.0075] * 7, n=5, k=.002, col=c); r2.ell(L[-1] + V(0, 0, .03), (.011, .011, .010), k=.003, col=c)
    r2.disp(lambda P: .0014 * np.cos(P[..., 2] * 420 + P[..., 0] * 260)); p.add("rope_ends", r2, "cloth", .0030, 9000, cloth("#4a3c28", .5), uv=12); me = Sdf().ell(p.at(-.072, 1.445, off=.018), (.014, .007, .012), k=.002, col=BR).ell(p.at(.072, 1.445, off=.018), (.014, .007, .012), k=.002, col=BR).chain([p.at(-.072, 1.445, off=.018), p.at(0, 1.425, off=.020), p.at(.072, 1.445, off=.018)], [.0030] * 3, n=5, k=.001, col=BR); p.add("clasp", me, "metal", .002, 3000, steel); sandals(p); p.skin(rgb("#9a6e56"), 1.54, feet=.28)
    face(p, dict(skin="#9a6e56", hair="#1f2021", iris="#4f5a50", eyes=(.0320, 1.637, .0054), up=.0046, down=.0042, low=1.49, wide=.20, calm=.0028, mouth=1.573, clean=True, of=dict(skin=[(0, 1.69), (.045, 1.61), (0, 1.53), (0, 1.58), (.03, 1.60)], hair=[(.06, 1.68), (.072, 1.60), (.08, 1.55), (.03, 1.715)], hood=[(0, 1.76), (.10, 1.66), (0, 1.66, True), (.13, 1.52), (0, 1.50, True), (.12, 1.48)]), crown=("hood", lambda P: np.minimum(1.735 - P[..., 2], np.where(P[..., 2] > 1.46, p.J["head"][1] + .045 - P[..., 1], 1.))), where=dict(skin=lambda P: (np.abs(P[:, 0]) < .070) & (P[:, 1] < p.J["head"][1]) & (P[:, 2] < 1.712), hood=lambda P: (P[:, 2] > 1.725) | (np.abs(P[:, 0]) > .082) | (P[:, 2] < 1.5) | (P[:, 1] > p.J["head"][1] + .03))))
    on_head(p, "hood", "hood", cr, hem="#8a7d63", off=.0035, low=1.42, cut=stole, disp=.0045, tris=26000); hair(p, "#1f2021", .060, .011, .0070, lambda P: P[:, 1] < p.J["head"][1] + .03, parted(p, 1.655), lift=.003, curl=.05)

MAKE = {f.__name__: f for f in (tor, maud, edric, aldous, bram, cuthbert, fenwick, gideon, grimble, hobb, ingrith, joan, mother_elm, nan, rook, silas, tansy, wren, ysolde)}
FINISH = dict(grimble=dict(tris=36000), edric=dict(share={'pelt': .5}), mother_elm=dict(share={'leaves_low': .3, 'leaves_shoulder': .4}), gideon=dict(share={'wraps': .5}), ingrith=dict(share={'fur_collar': .5}))
