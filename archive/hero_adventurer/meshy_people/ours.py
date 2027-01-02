"""The people once more, cut by our own tools: the build and proportions of the Meshy model (its volume, smoothed), everything worn made anew
of clean pieces in the materials of our sets, a calmer face, hair and beard of our locks. -- id /out   (reads game/npc_<id>.gltf, never changes it)"""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
A = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(A + "/../../.."); sys.path[:0] = [A, ROOT + "/tools/blender"]; sys.dont_write_bytecode = True
import openvdb as vdb
import creatures as C, creatures_game as G, hero as H, hero_body as HB, hero_faces as HF, lighten as LI, sculpt as S
from creatures import mat, mix
from sculpt import V, fbm, noise, nrm, rgb, rot, smoothstep as ss
from hero_body import Sdf, cloth, crest, steel
Sdf.REACH = .05
T0 = time.time(); say = lambda *a: print("##", *a, "%.0fs" % (time.time() - T0), flush=True)
S.occlusion = lambda sdf, P, N, hs=(.008, .018, .036): sum(np.clip(sdf.eval(P + N * q) / q, 0, 1) for q in hs) / 3
F32 = np.float32

def blur(D, s):
    r = int(math.ceil(s * 2.5)); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k = (k / k.sum()).astype(F32); D = D.astype(F32)
    for ax in range(3):
        pad = [(0, 0)] * 3; pad[ax] = (r, r); Q = np.pad(D, pad, mode="edge"); out = np.zeros_like(D)
        for i, w in enumerate(k): out += w * np.take(Q, range(i, i + D.shape[ax]), ax)
        D = out
    return D

class Vol:
    """A field in a box of cells, read smoothly between them."""
    def __init__(s, D, lo, vox): s.D, s.lo, s.v = D, np.array(lo, F32), vox; s.hi = s.lo + (np.array(D.shape[:3]) - 1) * vox
    def __call__(s, P):
        q = (np.asarray(P, F32) - s.lo) / s.v; n = np.array(s.D.shape[:3]); q = np.clip(q, 0, n - 1.001); i = q.astype(np.int32); f = q - i; x, y, z = i[..., 0], i[..., 1], i[..., 2]
        fx, fy, fz = (f[..., k] if s.D.ndim == 3 else f[..., k][..., None] for k in range(3)); o = 0
        for a, wa in ((0, 1 - fx), (1, fx)):
            for b, wb in ((0, 1 - fy), (1, fy)):
                for c, wc in ((0, 1 - fz), (1, fz)): o = o + s.D[x + a, y + b, z + c] * (wa * wb * wc)
        return o
    def sdf(s, off=0., col=(.5, .5, .5)): return Sdf().fn(lambda P: s(P) - off, s.lo, s.hi, k=.002, col=col)

def volume(P, T, vox, sigma, lo=None, hi=None, band=.05):
    lo = (P.min(0) - band if lo is None else np.array(lo)); hi = (P.max(0) + band if hi is None else np.array(hi))
    g = vdb.FloatGrid.createLevelSetFromPolygons(((P - lo) / vox).astype(np.float64), triangles=T.astype(np.uint32), transform=vdb.createLinearTransform(1.0), halfWidth=band / vox)
    D = np.zeros(tuple(np.ceil((hi - lo) / vox).astype(int) + 1), F32); g.copyToArray(D); return Vol(blur(D * vox, sigma / vox) if sigma else D * vox, lo, vox)

def grid(s, vox):
    """Asks the field only near its surface: first every fourth cell, then closely where the sign changes."""
    los = [o[2] for o in s.ops if o[0] == "+"]; his = [o[3] for o in s.ops if o[0] == "+"]; lo, hi = np.min(los, 0) - 5 * vox - .01, np.max(his, 0) + 5 * vox + .01; k = 4
    m = np.ceil((hi - lo) / (vox * k)).astype(int) + 1; X = lambda ix, st: (lo + ix.astype(F32) * st).astype(F32); D = s.eval(X(np.stack(np.meshgrid(*map(np.arange, m), indexing="ij"), -1).reshape(-1, 3), vox * k)).reshape(m)
    near = np.abs(D) < vox * k * 1.6; pos = D > 0
    for ax in range(3): d = np.diff(pos, axis=ax); a = [slice(None)] * 3; b = list(a); a[ax], b[ax] = slice(0, -1), slice(1, None); near[tuple(a)] |= d; near[tuple(b)] |= d
    c = near[:-1, :-1, :-1].copy()
    for i in (0, 1):
        for j in (0, 1):
            for l in (0, 1): c |= near[i:m[0] - 1 + i, j:m[1] - 1 + j, l:m[2] - 1 + l]
    n = (m - 1) * k; f = np.where(D > 0, F32(9), F32(-9))[:-1, :-1, :-1].repeat(k, 0).repeat(k, 1).repeat(k, 2); q = np.argwhere(c) * k; off = np.stack(np.meshgrid(*[np.arange(k)] * 3, indexing="ij"), -1).reshape(-1, 3)
    for i in range(0, len(q), 20000): ix = (q[i:i + 20000, None] + off[None]).reshape(-1, 3); f[ix[:, 0], ix[:, 1], ix[:, 2]] = s.eval(X(ix, vox))
    return f, lo.astype(F32)
Sdf.grid = grid

class Person:
    def __init__(s, id, lift=40):
        s.id = id; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = H.FPS; bpy.ops.import_scene.gltf(filepath=f"{A}/game/npc_{id}.gltf")
        s.arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); s.arm.data.pose_position = "REST"; bpy.context.view_layer.update()
        ob = s.old = next(o for o in bpy.data.objects if o.name.startswith("Body")); s.prop = next((o for o in bpy.data.objects if o.name.startswith("Prop")), None)
        me = ob.data; n = len(me.vertices); P = np.empty(n * 3, F32); me.vertices.foreach_get("co", P); M = np.array(ob.matrix_world); P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        s.names = [g.name for g in ob.vertex_groups]; W = np.zeros((n, len(s.names)), F32)
        for v in me.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        W /= np.maximum(W.sum(1, keepdims=True), 1e-6); s.W, s.P0 = W, P
        Mw = s.arm.matrix_world; s.J = {b.name: np.array(Mw @ b.head_local) for b in s.arm.data.bones}; B = np.tile(np.eye(4), (len(s.names), 1, 1))
        for sx, k in ((1, "L"), (-1, "R")):
            c = Vector(s.J["upper_arm." + k]); R = np.array(Matrix.Translation(c) @ Matrix.Rotation(math.radians(-lift * sx), 4, "Y") @ Matrix.Translation(-c))
            for b in ("upper_arm.", "forearm.", "hand."): B[s.names.index(b + k)] = R
        s.M = np.einsum("nb,bij->nij", W, B); s.P = (np.einsum("nij,nj->ni", s.M[:, :3, :3], P) + s.M[:, :3, 3]).astype(F32)
        me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); s.T = T.reshape(-1, 3)
        uv = np.empty(len(me.loops) * 2, F32); me.uv_layers[0].data.foreach_get("uv", uv); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); vu = np.zeros((n, 2)); vu[li] = uv.reshape(-1, 2)
        im = next(i for i in bpy.data.images if "cr_npc_" in i.name and "albedo" in i.name); w, h = im.size; a = np.empty(w * h * 4, F32); im.pixels.foreach_get(a); s.alb = a.reshape(h, w, 4)[..., :3]
        s.vc = s.alb[np.clip((vu[:, 1] * h).astype(int), 0, h - 1), np.clip((vu[:, 0] * w).astype(int), 0, w - 1)]
        s.kd = KDTree(n)
        for i, p in enumerate(s.P.tolist()): s.kd.insert(p, i)
        s.kd.balance()
        s.B = volume(s.P, s.T, .004, .0075); s.S = volume(s.P, s.T, .0035, .0035); say("volume", s.B.D.shape)
        # where each place lies when the arms hang, and whose it is
        vox = .012; lo = s.P.min(0) - .05; sh = np.ceil((s.P.max(0) + .05 - lo) / vox).astype(int) + 1; X = np.stack(np.meshgrid(*[lo[i] + np.arange(sh[i]) * vox for i in range(3)], indexing="ij"), -1).astype(F32)
        near = np.abs(s.B(X)) < .045; idx = np.nonzero(near.ravel())[0]; q = X.reshape(-1, 3)[idx]; at = np.array([s.kd.find(p)[1] for p in q.tolist()]); rest = X.reshape(-1, 3).copy(); rest[idx] = s.P0[at] + (q - s.P[at]); arms = np.zeros(len(rest), F32); hands = arms.copy()
        ai = [i for i, b in enumerate(s.names) if b.startswith(("upper_arm", "forearm", "hand"))]; hi = [i for i, b in enumerate(s.names) if b.startswith("hand")]
        arms[idx] = W[at][:, ai].sum(1); hands[idx] = W[at][:, hi].sum(1); s.R = Vol(rest.reshape(X.shape), lo, vox); s.aw = Vol(arms.reshape(X.shape[:3]), lo, vox); s.hw = Vol(hands.reshape(X.shape[:3]), lo, vox)
        rng = np.random.default_rng(5); a, b, c = (s.P[s.T[:, i]] for i in range(3)); ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); i = rng.choice(len(s.T), 260000, p=ar / ar.sum()); r1, r2 = np.sqrt(rng.random(len(i)))[:, None], rng.random(len(i))[:, None]
        s.pts = (a[i] * (1 - r1) + b[i] * r1 * (1 - r2) + c[i] * r1 * r2).astype(F32); s.base = s.B.sdf(); s.items = []; s.extra = []; s.cover = []; s.store = f"{OUT}/made_{id}"; os.makedirs(s.store, exist_ok=True); say("ready")
    # --- measures in the hanging pose
    def x(s, P): return s.R(P)[..., 0]
    def z(s, P): return s.R(P)[..., 2]
    def axis(s, a, b, c):  # a limb's middle by height
        k = np.array([s.J[q + ".L"] for q in (c, b, a)]); return lambda z: (np.interp(z, k[:, 2], k[:, 0]).astype(F32), np.interp(z, k[:, 2], k[:, 1]).astype(F32))
    def armx(s, P):  # how far down the arm (rest height, along the arm)
        return s.z(P)
    def at(s, x, z, y=-1, off=0., base=None):  # a point on the front (y -1) or the back
        return S.hit(base or s.base, (x, s.J["chest"][1], z), (0, y, 0)) + V(0, y * off, 0)
    def add(s, name, sdf, kind, vox, tris, paint=None, **kw):
        kept = s.kept(name, kind)
        if kept is not None: s.items.append(("Body", name, kept)); return kept
        if ROUGH > 1: vox *= ROUGH
        if kw.pop("calm", kind == "cloth" and tris >= 15000):  # the raw net has slivers and crossed quads where the cloth creases: it is evened out before it is made light, or it folds over into splinters
            def net(vox):
                D, lo = sdf.grid(vox); sg = getattr(s, "sigma", {}).get(name, 1.6); r = math.ceil(sg * 2.5); D = np.clip(D, -r * vox, r * vox); g = np.exp(-.5 * (np.arange(-r, r + 1) / sg) ** 2); g /= g.sum()
                for ax in range(3):  # jumps in the folds' field make bubbles: softened away
                    D = np.moveaxis(D, ax, 0); E = np.pad(D, [(r, r)] + [(0, 0)] * 2, mode="edge"); D = np.moveaxis(sum(w * E[i:i + len(D)] for i, w in enumerate(g)).astype(F32), 0, ax)
                v, q = S.surface_nets(D); P = (lo + v * vox).astype(np.float64); e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]); k = np.maximum(np.bincount(e[:, 0], minlength=len(P)) + np.bincount(e[:, 1], minlength=len(P)), 1)[:, None]
                def even(P, w): return P * (1 - w) + w * np.stack([np.bincount(e[:, 0], P[e[:, 1], i], len(P)) + np.bincount(e[:, 1], P[e[:, 0], i], len(P)) for i in range(3)], 1) / k
                for w in (.6, .6, -.35, .6, -.35, .6): P = even(P, w)
                return P.astype(F32), q
            sdf.mesh = net
        o = S.body(name, sdf, mat(kind), vox, None if ROUGH > 1 else tris, paint, **{"width": .006, "uv": getattr(s, "weave", {}).get(name, 8) if kind == "cloth" else 5, "ao": .6, **kw})
        if len(o.data.polygons): s.keep(name, o); s.items.append(("Body", name, o)); say(name, len(o.data.polygons))
        else: say("! empty", name)
        return o
    # --- finished pieces are kept, so that a change of one (redo=name,name) does not make all again
    def keep(s, key, o):
        me = o.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); c = np.empty(len(me.vertices) * 4, F32); me.color_attributes["Color"].data.foreach_get("color", c); np.savez(f"{s.store}/{key}.npz", P=S.verts(o), T=T.reshape(-1, 3), C=c.reshape(-1, 4)[:, :3])
    def kept(s, key, kind):
        f = f"{s.store}/{key}.npz"
        if REDO == ["all"] or key.split(".")[0] in REDO or not os.path.exists(f): return None
        d = np.load(f); o = S.to_object(key, d["P"], d["T"], mat(kind), d["C"]); S.box_uv(o, 9 if kind == "metal" else getattr(s, "weave", {}).get(key, 8) if kind == "cloth" else 7 if kind == "skin" else 5); return o
    def small(s, on, kind, make):
        key = f"{on.name.split('.')[0]}.{kind}{sum(i[1] == kind for i in s.items)}"; o = s.kept(key, "cloth" if kind == "st" else "metal")
        if o is None:
            o = make()
            if o is None: return
            s.keep(key, o)
        o["on"] = on.name; s.items.append(("Body", kind, o))
    # --- little things along a line g = off on the base
    def curve(s, g, off, gap, lift=0., where=None, base=None):
        base = base or s.base; P = s.pts; f2 = lambda Q: g(Q) - off; k = np.abs(f2(P)) < .02
        if where is not None: k &= where(P) < 0
        P = P[k]
        if len(P) > 7000: P = P[np.random.default_rng(1).permutation(len(P))[:7000]]
        if not len(P): return P, np.zeros((0, 3, 3), F32)
        grad = lambda f, Q: np.stack([f(Q + e) - f(Q - e) for e in np.eye(3, dtype=F32) * .002], -1) / .004
        for _ in range(6):
            for f in (lambda Q: base.eval(Q) - lift, f2): g_ = grad(f, P); P = P - (g_ * (f(P) / np.maximum((g_ * g_).sum(-1), .05))[:, None]).clip(-.02, .02)
        ok = (np.abs(base.eval(P) - lift) < .0014) & (np.abs(f2(P)) < .0014)
        if where is not None: ok &= where(P) < 0
        P = P[ok]; keep, cells = [], {}
        for i in np.argsort(np.arctan2(P[:, 0], P[:, 1])):
            c = tuple((P[i] // gap).astype(int))
            if all(((P[i] - P[j]) ** 2).sum() >= gap * gap for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1) for j in cells.get((c[0] + dx, c[1] + dy, c[2] + dz), ())): cells.setdefault(c, []).append(i); keep.append(i)
        P = P[keep]
        if not len(P): return P, np.zeros((0, 3, 3), F32)
        N = base.normal(P); T = nrm(np.cross(N, nrm(grad(f2, P)))); return P, np.stack([T, np.cross(N, T), N], -1)
    def stitch(s, on, g, off, lift, where=None, col=HB.THREAD, gap=.0125):
        """Painted on the piece they lie on."""
        def make(): P, M = s.curve(g, off, gap, lift, where); return HB.stamp("st", "cloth", HB.ball(6, 4), P, M, (.0042, .0015, .0015), col) if len(P) else None
        s.small(on, "st", make)
    def rivet(s, on, g, off, lift, gap, r, col, where=None):
        def make(): P, M = s.curve(g, off, gap, lift, where); return HB.stamp("rv", "metal", HB.ball(8, 5), P, M, (r, r, r * .55), col) if len(P) else None
        s.small(on, "rv", make)
    # --- garments
    def layer(s, off, *clips, k=.004, col=(.5, .5, .5), base=None):
        """The body grown by off, kept where every clip < 0."""
        d = Sdf().fn(lambda P: (base or s.B)(P) - off, s.B.lo, s.B.hi, k=.002, col=rgb(col) if isinstance(col, str) else col)
        for c in clips: d.clip(c, k=k)
        return d
    def strip(s, sdf, pts, w, t, col, n=10, base=None):
        """A strap laid on the body along pts; returns the distance from its middle."""
        L = S.spline([tuple(p) for p in pts], n) if len(pts) > 2 else np.array(pts, F32); base = base or s.base
        def d(P):
            o = np.full(P.shape[:-1], 9., F32)
            for a, b in zip(L[:-1], L[1:]): ab = b - a; q = P - a; u = np.clip((q @ ab) / max(float(ab @ ab), 1e-9), 0, 1); o = np.minimum(o, ((q - u[..., None] * ab) ** 2).sum(-1))
            return np.sqrt(o)
        sdf.fn(lambda P: np.maximum(np.abs(base.eval(P)) - t, d(P) - w) * .85, L.min(0) - .04, L.max(0) + .04, k=.002, col=col); return d
    def hem(s, sdf, g, w, t, col, lo=None, hi=None, base=None): HB.hem(sdf, base or s.base, g, w, t, s.B.lo if lo is None else lo, s.B.hi if hi is None else hi, col)
    def belt(s, z, w, le, dk, br, off=.004, tilt=0., tail=True, big=.030, name="belt"):
        b, me = Sdf(), Sdf(); n = nrm(V(tilt, 0, 1)); L = s.layer(off); lo, hi = s.B.lo.copy(), s.B.hi.copy(); lo[2], hi[2] = z - .09, z + .09; body = lambda P: s.aw(P) - .5
        band = lambda o, hw, t, c: b.fn(lambda P: np.maximum.reduce([np.abs(L.eval(P)) - t, np.abs(P @ n - o) - hw, body(P) * .05]) * .8, lo, hi, k=.002, col=c)
        o = z * n[2]; band(o, w, .0052, le)
        for q in (w - .004, -w + .004): band(o + q, .0038, .0074, dk)
        f = s.at(0, z, base=L)
        if tail: b.chain([f + V(big + .008, -.008, 0), f + V(big + .022, -.013, -.028), f + V(big + .020, -.026, -.085), f + V(big + .026, -.032, -.160)], [.0135, .0135, .013, .012], k=.002, col=dk, squash=((0, 1, 0), .28))
        HB.buckle(me, f + V(0, -.010, 0), rot(), big, w * .9, br, .0045); ob = s.add(name, b, "leather", .0034, 30000, HB.leather(b, le * 1.7)); s.add(name + "_bu", me, "metal", .0022, 5000, steel, uv=8)
        for q in (w - .0115, -w + .0115): s.stitch(ob, lambda P: P @ n, o + q, off + .0052, lambda P: s.aw(P) - .5)
        return L
    def pouch(s, sdf, me, a, z, w, h, d, c, dk, br, off=.014):
        q = S.hit(s.base, (0, s.J["hips"][1], z), (math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)) + V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0) * (off + d * .6); R = rot(z=a)
        sdf.box(q, (w, d, h), R, round=min(w, d, h) * .75, k=.004, col=c).ell(q + R @ V(0, -d * .35, -h * .35), (w * .95, d * .85, h * .62), R, k=.012, col=c).box(q + R @ V(0, -d * .12, h * .48), (w * 1.07, d * 1.08, h * .50), R, round=d * .5, k=.002, col=c * .75)
        sdf.box(q + R @ V(0, -d * 1.18, h * .10), (.0065, .0030, h * .52), R, round=.002, k=.001, col=dk); me.ell(q + R @ V(0, -d * 1.32, -h * .18), (.0062, .0035, .0062), R, k=.001, col=br)
    def boots(s, top, col, cuff=None, straps=(), br=rgb("#94773f"), off=.002):
        """Our boots on the person's own legs: a seamed upper, toe cap and counter, a turned cuff, a welted sole."""
        ax = s.axis("thigh", "shin", "foot"); leg = lambda P: s.aw(P) - .3; b = s.layer(off, lambda P: P[..., 2] - top, leg, col=col); dk, foot = col * .55, s.J["foot.L"]
        b.disp(lambda P: -HB.crumple(P, ax, 7, .9, 21., .018) * (.0012 + .0075 * HB.bump(P[..., 2], foot[2] + .07, .045) + .0024 * HB.bump(P[..., 2], .32, .06)) * ss(.06, .10, P[..., 2])); b.clip(lambda P: .012 - P[..., 2], k=.002)
        q = s.P[(s.P[:, 2] < .05)]; y0, y1 = q[:, 1].min(), q[:, 1].max(); cap = lambda P: P[..., 1] - (y0 + .075) + 9 * np.maximum(P[..., 2] - .095, 0); heel = lambda P: P[..., 2] - .10 + .9 * np.maximum(y1 - .075 - P[..., 1], 0)
        ob = s.add("boots", b, "leather", .0042, 34000, lambda P, N, c: mix(HB.leather(b, col * 1.9)(P, N, c), rgb("#3b3022"), ss(.11, 0., P[:, 2] + (fbm(P, 14, 3) - .5) * .14) * .6)); t, me = Sdf(), Sdf()
        for g, lo, hi in ((cap, (-.5, y0 - .03, .015), (.5, y0 + .1, .11)), (heel, (-.5, y1 - .2, .015), (.5, y1 + .03, .12))): t.fn(lambda P, g=g: np.maximum(np.maximum(np.abs(s.B(P) - off) - .0034, g(P)), .018 - P[..., 2]) * .8, lo, hi, k=.002, col=col * .72)
        s.sole(dk * 2); L = V(-.5, -.5, top - .15), V(.5, .5, top + .05)
        if cuff:
            t.fn(lambda P: np.maximum(np.abs(s.B(P) - off - .004) - .0055, np.maximum(P[..., 2] - top, top - cuff - P[..., 2] + .008 * np.cos(P[..., 0] * 40)) + np.maximum(leg(P), 0) * .1) * .85, *L, k=.003, col=col * 1.35)
        for z in straps:
            t.fn(lambda P, z=z: np.maximum(np.abs(s.B(P) - off) - .0055, np.abs(P[..., 2] + .12 * P[..., 1] - z) - .0095) * .85, (-.5, -.5, z - .08), (.5, .5, z + .08), k=.002, col=dk)
            for sx in (-1, 1): x, y = ax(z); d = nrm(V(sx * .75, -.65, 0)); q = S.hit(s.base, (sx * float(x), float(y), z), tuple(d)) + d * (off + .007); HB.buckle(me, q, rot(z=sx * 49), .0125, .0135, br)
        o = s.add("boot_trim", t, "leather", .0034, 20000, HB.leather(t, col * 1.9)); low = lambda P: P[..., 2] - .14
        s.stitch(o, cap, -.007, off + .0034, low); s.stitch(o, heel, -.008, off + .0034, low)
        if cuff: s.stitch(o, lambda P: P[..., 2], top - .010, off + .0095); s.stitch(o, lambda P: P[..., 2] + .008 * np.cos(P[..., 0] * 40) * -1, top - cuff + .010, off + .0095)
        if me.ops: s.add("boot_bu", me, "metal", .002, 4000, steel, uv=8)
    def sole(s, col):
        q = s.P[(s.P[:, 2] < .05)]; sole = Sdf().fn(lambda P: np.maximum(s.B(P * V(1, 1, 0) + V(0, 0, .034)) - .006, np.abs(P[..., 2] - .012) - .010), (s.B.lo[0], q[:, 1].min() - .03, -.002), (s.B.hi[0], q[:, 1].max() + .03, .03), k=.002, col=col * .4); s.add("soles", sole, "leather", .0038, 9000, HB.leather(sole, col))
    def bracers(s, z0, z1, col, off=.004, straps=0):
        """From height z0 (wrist) to z1 (elbow), arms hanging."""
        g = lambda P: np.maximum.reduce([s.z(P) - z1, z0 - s.z(P), (.5 - s.aw(P)) * .05]); b = s.layer(off, g, k=.003, col=col); ob = s.add("bracers", b, "leather", .0036, 18000, HB.leather(b, col * 1.9)); t = Sdf(); far = lambda P: .5 - s.aw(P)
        for z in (z0 + .008, z1 - .008): t.fn(lambda P, z=z: np.maximum.reduce([np.abs(s.B(P) - off) - .0045, np.abs(s.z(P) - z) - .008, (.5 - s.aw(P)) * .05]) * .85, s.B.lo, s.B.hi, k=.002, col=col * .6)
        for i in range(straps): z = z0 + (z1 - z0) * (i + 1) / (straps + 1); t.fn(lambda P, z=z: np.maximum.reduce([np.abs(s.B(P) - off) - .0055, np.abs(s.z(P) - z) - .0085, (.5 - s.aw(P)) * .05]) * .85, s.B.lo, s.B.hi, k=.002, col=col * .5)
        s.add("bracer_trim", t, "leather", .0034, 14000, HB.leather(t, col * 1.6))
        for z in (z0 + .022, z1 - .022): s.stitch(ob, s.z, z, off, far)
    def skin(s, col, top, feet=-1., extra=None):
        """Neck, arms and hands from the body itself."""
        regs = s.cover; cover = lambda P: np.minimum.reduce([g(P) for g in regs]) if regs else np.full(P.shape[:-1], 1., F32)
        def paint(P, N, c):
            c = mix(c, c * V(1.04, .86, .80), ss(.45, .75, fbm(P, 9, 3, 2)) * .25); c = extra(P, N, c) if extra else c; k = ss(.5, .9, s.hw(P)); return mix(c, rgb("#a3573f"), k * .18)
        d = Sdf().fn(lambda P: s.S(P) + .0008 + .0065 * ss(.004, -.012, cover(P)), s.B.lo, s.B.hi, k=.002, col=col)  # sunk where something is worn, gone deeper under it
        d.clip(lambda P: P[..., 2] - top).clip(lambda P: -cover(P) - .035).clip(lambda P: np.minimum(np.minimum(.25 - s.aw(P), s.J["chest"][2] - .30 - P[..., 2]), P[..., 2] - feet), k=.002); return s.add("skin", d, "skin", .0034, 34000, paint, uv=7)
    # --- the head
    def head(s, f):
        """f: skin, hair, iris, eyes (x, z, half width), hairy(P, c) -> where hair grows ... """
        z0 = min(s.J["neck"][2] - .01, f.get("low", 9)); w = f.get("wide", .16); lo = V(-w, s.J["head"][1] - max(.21, w), z0 - .03); hi = V(w, s.J["head"][1] + max(.20, w), s.P[:, 2].max() + .03)
        q = s.P[(s.P[:, 2] > s.J["head"][2]) & (np.abs(s.P[:, 0]) < .40)]  # a wide brim must fit in whole, or it stays cut open
        lo[:2] = np.minimum(lo[:2], q.min(0)[:2] - .02); hi[:2] = np.maximum(hi[:2], q.max(0)[:2] + .02); say("head box", lo.round(3), hi.round(3))
        s.H = volume(s.P, s.T, .0016, f.get("calm", .0028), lo, hi, .03); s.hbase = s.H.sdf(); idx = np.nonzero(s.P[:, 2] > z0 - .05)[0]; say("head", s.H.D.shape)
        im = s.face_picture(lo, hi); sk = rgb(f["skin"])
        def hue(P, N=None):  # the picture's colour, freed of its fine drawing
            return im(P, N)
        return lo, hi, hue, sk
    def face_picture(s, lo, hi, px=.0006):
        """What is painted on the front of the head, as broad strokes: every spot takes the calmest of four neighbourhoods."""
        sc = bpy.context.scene; o = s.old.copy(); o.data = s.old.data.copy(); o.modifiers.clear(); o.parent = None; o.matrix_world = s.old.matrix_world; sc.collection.objects.link(o); m = bpy.data.materials.new("flat"); nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new("ShaderNodeEmission"); u = nt.nodes.new("ShaderNodeOutputMaterial"); t = nt.nodes.new("ShaderNodeTexImage")
        t.image = next(i for i in bpy.data.images if "cr_npc_" in i.name and "albedo" in i.name); nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], u.inputs[0]); o.data.materials.clear(); o.data.materials.append(m)
        for q in bpy.data.objects: q.hide_render = q is not o
        w = hi[0] - lo[0]; hgt = hi[2] - lo[2]; c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = max(w, hgt); co = bpy.data.objects.new("c", c); sc.collection.objects.link(co); sc.camera = co; co.location = ((lo[0] + hi[0]) / 2, -3, (lo[2] + hi[2]) / 2); co.rotation_euler = (math.pi / 2, 0, 0)
        sc.render.engine = "BLENDER_EEVEE"; sc.view_settings.view_transform = "Standard"; sc.render.resolution_x, sc.render.resolution_y = int(w / px), int(hgt / px); sc.render.filepath = f"{OUT}/{s.id}_face.png"; bpy.ops.render.render(write_still=True)
        i = bpy.data.images.load(sc.render.filepath); a = np.empty(i.size[0] * i.size[1] * 4, F32); i.pixels.foreach_get(a); a = a.reshape(i.size[1], i.size[0], 4)[..., :3]; a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); s.pic = a; r = 4
        I = np.pad(np.cumsum(np.cumsum(np.pad(a, ((r, r), (r, r), (0, 0)), mode="edge"), 0), 1), ((1, 0), (1, 0), (0, 0))); g2 = np.pad(a, ((r, r), (r, r), (0, 0)), mode="edge") ** 2; I2 = np.pad(np.cumsum(np.cumsum(g2, 0), 1), ((1, 0), (1, 0), (0, 0))); hh, ww = a.shape[:2]; k = r + 1
        def box(J, dy, dx): y, x = np.arange(hh)[:, None] + dy, np.arange(ww)[None] + dx; return (J[y + k, x + k] - J[y, x + k] - J[y + k, x] + J[y, x]) / k ** 2
        M = np.stack([box(I, dy, dx) for dy in (0, r) for dx in (0, r)]); Q = np.stack([box(I2, dy, dx) for dy in (0, r) for dx in (0, r)]); var = (Q - M ** 2).sum(-1); b = np.take_along_axis(M, var.argmin(0)[None, ..., None], 0)[0].astype(F32); s.calm = b
        for q in bpy.data.objects: q.hide_render = False
        bpy.data.objects.remove(o)
        def read(P, N=None, img=b):
            x = np.clip((P[..., 0] - lo[0]) / w * ww - .5, 0, ww - 1.001); y = np.clip((P[..., 2] - lo[2]) / hgt * hh - .5, 0, hh - 1.001); i, j = x.astype(int), y.astype(int); fx, fy = (x - i)[..., None], (y - j)[..., None]
            return img[j, i] * (1 - fx) * (1 - fy) + img[j, i + 1] * fx * (1 - fy) + img[j + 1, i] * (1 - fx) * fy + img[j + 1, i + 1] * fx * fy
        return read
    def locks(s, name, ob, root, flow, length, width, pal, spacing=.0042, lift=.004, seed=3, field=None, stations=5, **kw):
        one = lambda v: (v if callable(v) else (lambda P: np.full(len(P), v))); HF.h = V(0, 0, 0)
        o = HF.locks(name, field or s.hbase, (ob, root), flow, one(length), one(width), np.random.default_rng(seed), spacing, lambda t: lift * (.3 + math.sin(math.pi * min(.25 + t * .6, 1))), [rgb(c) if isinstance(c, str) else c for c in pal], stations=stations, **kw)
        s.extra.append(o); say(name, G.tris(o)); return o
    # --- together
    def finish(s, out, tris=42000, size=2048, share=None, dense=None, pack=None):
        for o in (s.old,): o.hide_render = True
        was = G.unwrap
        def unwrap(lows, size):
            print("   before unwrap", sum(map(G.tris, lows)))  # the face gets more of the picture
            k = [2.6 if o.name.startswith("face") else 1.35 if o.name.startswith(("skin", "buckle")) else 1. for o in lows]
            for o, q in zip(lows, k): o.data.vertices.foreach_set("co", (S.verts(o) * q).ravel())
            r = was(lows, size); print('   after', sum(map(G.tris, r)))
            for o, q in zip(r, k): o.data.vertices.foreach_set("co", (S.verts(o) / q).ravel()); o.data.update()
            return r
        dec = G.decimated
        def decimated(o, t):
            if o.data.materials[0].name.startswith("cloth"): eased(o, getattr(s, "soft", {}).get(o.name.split(".")[0], 4))
            r = dec(o, t); print("   low %-14s %6d -> %5d (asked %5d)" % (o.name, G.tris(o), G.tris(r), t)); return r
        def eased(o, n):  # creases are baked, the light shape stays calm (rims keep their place)
            me = o.data; P = S.verts(o).astype(np.float64); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
            me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3); q = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); u, c = np.unique(q, axis=0, return_counts=True)
            rim = np.zeros(len(P), bool); rim[u[c == 1].ravel()] = True; k = np.maximum(np.bincount(e.ravel(), minlength=len(P)), 1)[:, None]
            for _ in range(n):
                m = np.stack([np.bincount(e[:, 0], P[e[:, 1], i], len(P)) + np.bincount(e[:, 1], P[e[:, 0], i], len(P)) for i in range(3)], 1) / k; P = np.where(rim[:, None], P, P * .4 + m * .6)
            me.vertices.foreach_set("co", P.astype(F32).ravel()); me.update()
        if not hasattr(LI, "hidden0"): LI.hidden0, LI.opened0 = LI.hidden, LI.opened
        def hidden(ps, *a, **k):  # what only the arm by the side hides will be seen once he moves: the arms step aside
            was_ = [S.verts(o).copy() for o in ps]
            for o, P in zip(ps, was_): Q = P.copy(); Q[:, 0] += np.sign(P[:, 0]) * (s.aw(P) > .5); o.data.vertices.foreach_set("co", Q.astype(F32).ravel()); o.data.update()
            r = LI.hidden0(ps, *a, **k)
            for o, P in zip(ps, was_): o.data.vertices.foreach_set("co", P.astype(F32).ravel()); o.data.update()
            for o, h in zip(ps, r):  # a hidden spot in a crease is no reason for a hole: only wide hidden ground goes
                n = len(h); e = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
                l = np.arange(n); k = e[h[e[:, 0]] & h[e[:, 1]]]
                while len(k):
                    m = np.minimum(l[k[:, 0]], l[k[:, 1]]); w = l.copy(); np.minimum.at(w, k[:, 0], m); np.minimum.at(w, k[:, 1], m); w = w[w]
                    if (w == l).all(): break
                    l = w
                h &= np.bincount(l[h], minlength=n)[l] > max(150, .03 * n) if h.any() else h
                l = np.arange(n); k = e[~h[e[:, 0]] & ~h[e[:, 1]]]  # and no lonely crumbs stay either
                while len(k):
                    m = np.minimum(l[k[:, 0]], l[k[:, 1]]); w = l.copy(); np.minimum.at(w, k[:, 0], m); np.minimum.at(w, k[:, 1], m); w = w[w]
                    if (w == l).all(): break
                    l = w
                c = np.bincount(l[~h], minlength=n); big = c[l] > min(60, .2 * max(c.max(), 1)); h |= ~big & ~h & (h.sum() > 0)
            return r
        LI.hidden = hidden; LI.opened = lambda o, h, rings=1: LI.opened0(o, h, max(rings, 3))
        G.decimated = decimated; G.unwrap = unwrap; C.TMP = H.OUT_DIR = f"{OUT}/tmp_{s.id}"; os.makedirs(C.TMP, exist_ok=True)
        pieces, heavy = LI.lighten(s.items, "npc_" + s.id, tris, size, .011, {"face": .80, "skin": .9, **(share or {})}, fur=13000); parts = [o for _, o in pieces["Body"]] + s.extra; G.unwrap = was; say("light", heavy, "->", sum(map(G.tris, parts)))
        ob = S.join("Body", parts); P = S.verts(ob).astype(float); n = len(P); near = [s.kd.find_n(p, 5) for p in P.tolist()]; ix = np.array([[q[1] for q in r] for r in near]); ds = np.array([[q[2] for q in r] for r in near]); w = 1 / (ds + .002) ** 2; w /= w.sum(1, keepdims=True)
        W = np.einsum("nk,nkb->nb", w, s.W[ix]); M = np.einsum("nk,nkij->nij", w, s.M[ix]); me = ob.data
        e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); l = np.arange(n)  # a strand of fur or hair, a stitch, goes whole with one place of the body, or two legs would pull it apart
        while True:
            m = np.minimum(l[e[:, 0]], l[e[:, 1]]); q = l.copy(); np.minimum.at(q, e[:, 0], m); np.minimum.at(q, e[:, 1], m); q = q[q]
            if (q == l).all(): break
            l = q
        c = np.bincount(l, minlength=n); few = c[l] <= 60; W1, M1 = np.zeros_like(W), np.zeros_like(M); np.add.at(W1, l, W); np.add.at(M1, l, M); W = np.where(few[:, None], W1[l] / c[l][:, None], W); M = np.where(few[:, None, None], M1[l] / c[l][:, None, None], M)
        inv = np.linalg.inv(M); N = np.empty(len(me.loops) * 3, F32); me.corner_normals.foreach_get("vector", N); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
        N = nrm(np.einsum("nij,nj->ni", inv[li][:, :3, :3], N.reshape(-1, 3))); me.vertices.foreach_set("co", (np.einsum("nij,nj->ni", inv[:, :3, :3], P) + inv[:, :3, 3]).astype(F32).ravel()); me.update(); me.normals_split_custom_set(N.tolist())
        ai = [i for i, b in enumerate(s.names) if b.startswith(("upper_arm", "forearm", "hand"))]; low = (s.aw(P) < .5) & (P[:, 2] < s.J["hips"][2]) & (W[:, ai].sum(1) < .9); w0 = W[low]; w0[:, ai] = 0; W[low] = w0 / np.maximum(w0.sum(1, keepdims=True), 1e-6)  # a hem by the hand does not go with the hand
        top = np.argsort(-W, 1)[:, :4]; keep = np.zeros_like(W); np.put_along_axis(keep, top, np.take_along_axis(W, top, 1), 1); keep[keep < .01] = 0; keep /= keep.sum(1, keepdims=True)
        for b, nm in enumerate(s.names):
            g = ob.vertex_groups.new(name=nm); lv = np.round(keep[:, b] * 100).astype(int)
            for v in np.unique(lv):
                if v: g.add(np.nonzero(lv == v)[0].tolist(), v / 100, "REPLACE")
        ob.parent = s.arm; ob.matrix_world = Matrix(); ob.modifiers.new("rig", "ARMATURE").object = s.arm; s.arm.data.pose_position = "POSE"; bpy.data.objects.remove(s.old)
        for o in list(bpy.data.objects):
            if o.name.startswith("Icosphere") or o.type == "CAMERA": bpy.data.objects.remove(o)
        bpy.ops.object.select_all(action="SELECT"); os.makedirs(out, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=f"{out}/npc_{s.id}.gltf", export_format="GLTF_SEPARATE", export_texture_dir=f"npc_{s.id}_textures", export_apply=False, export_yup=True, export_vertex_color="MATERIAL", export_animations=True, export_animation_mode="ACTIONS", export_skins=True, export_cameras=False, export_lights=False, export_extras=False)
        say("DONE", s.id, G.tris(ob), "tris")
ROUGH = 1.; OUT = "/tmp"; REDO = []

if __name__ == "__main__":
    arg = sys.argv[sys.argv.index("--") + 1:]; OUT = arg[1]; REDO = arg[2].split(',') if len(arg) > 2 else []; os.makedirs(OUT, exist_ok=True); C.TMP = H.OUT_DIR = f"{OUT}/tmp_{arg[0]}"; os.makedirs(C.TMP, exist_ok=True)
    import wardrobe; sys.modules["ours"] = sys.modules["__main__"]; p = Person(arg[0]); wardrobe.MAKE[arg[0]](p); p.finish(OUT, **wardrobe.FINISH.get(arg[0], {}))
