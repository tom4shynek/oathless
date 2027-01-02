"""The Hollow Reeve, boss of the Gloamfields: 5 m to the crown. Once the steward who sold the last sheaf; his own people nailed him to a mill
sail, and it is still on his back like a crooked cross. A robe of rotten sacks and ledger pages with a train, roots and straw under it, long
arms of twisted wood, an empty hood under a crown of sickles, a chain of office of tally sticks and keys, a scythe forged from a plough.
Where the sheaf should be, a breath of candle light. Shape, bones and movements: gloam_boss_rig.py. The cloth is draped by Blender's own
cloth simulation over a rough body and kept in the temp folder (again: argument `drape`).

  tools/blender/blend.sh tools/blender/gloam_boss.py                          the game version -> assets/source_models/creatures/hollow_reeve.gltf
  tools/blender/blend.sh tools/blender/gloam_boss.py rig                      bones and clips again
  tools/blender/blend.sh tools/blender/gloam_boss.py look=/dir [views=a,h]    the detailed original
  tools/blender/blend.sh tools/blender/gloam_boss.py shots=/dir [views=..]    the finished file
  tools/blender/blend.sh tools/blender/gloam_boss.py poses=/dir [clips=..] [n=6] [yaw= pitch=]   frames of the clips
  tools/blender/blend.sh tools/blender/gloam_boss.py check[=clip,..]          what goes under the ground, whether the scythe stays rigid"""
import math
import os
import sys
import tempfile
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gloam_boss_rig as B  # noqa: E402
import plains_folk as PF  # noqa: E402  (locks of straw, blades, ropes)
from gloam_boss_rig import PART  # noqa: E402
from plains_folk import C, G, S, locks, ropes, rusted, wrap  # noqa: E402
from arms3d import frame  # noqa: E402
from creatures import hand, mix  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

FID, SIZE, REACH = B.CID, 4096, 0.022
CACHE = os.path.join(tempfile.gettempdir(), "oathless_reeve_%s.npz")
Vf = lambda a: np.asarray(a, np.float32)  # noqa: E731
UP = V(0, 0, 1)
WOOD, WOOD_D, WOOD_L = rgb("#6b6256"), rgb("#2b2620"), rgb("#8d8475")
TWIG, TWIG_D, TWIG_L = rgb("#574d40"), rgb("#231e18"), rgb("#85796a")
IRON, EDGE, RUST = rgb("#4a4a49"), rgb("#8b8f8c"), rgb("#5f3f2f")
MUD, MOSS = rgb("#24211b"), rgb("#3c4a33")
ROPE = rgb("#8a7f68")
STRAW = [rgb(x) for x in ("#7f7c66", "#696a52", "#928d78", "#56593f", "#635e4c")]
CANDLE, EYE = rgb("#ffa850"), rgb("#ffd08c")
C.MATS.update({"sacks": ("own", 0.95, 0.0, 0.0, True), "canvas": ("own", 0.95, 0.0, 0.0, True), "ledger": ("own", 0.9, 0.0, 0.0, True), "dark": ("cloth", 1.0, 0.0, 0.0, True),
               "root": ("bark", 0.93, 0.0, 0.0, False), "old_iron": ("metal", 0.66, 0.5, 0.0, False), "glow_soft": ("none", 0.95, 0.0, 0.8, True)})


# ------------------------------------------------------------------ pictures of its own: sacks sewn together, sail cloth, pages of a ledger

def strokes(a, pts, r, v):
    """A soft line drawn into the picture a (a torus): v is taken where it is stronger."""
    n = a.shape[0]
    for p, q in zip(pts, pts[1:]):
        p, q = np.array(p, float), np.array(q, float)
        lo, hi = np.floor(np.minimum(p, q) - r - 2).astype(int), np.ceil(np.maximum(p, q) + r + 2).astype(int)
        x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        d = q - p
        t = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / max(d @ d, 1e-6), 0, 1)
        k = np.clip(r + 0.5 - np.hypot(x - p[0] - t * d[0], y - p[1] - t * d[1]), 0, 1) * v
        i = np.ix_(np.arange(lo[1], hi[1]) % n, np.arange(lo[0], hi[0]) % n)
        a[i] = np.maximum(a[i], k)


def tile_noise(n, cells, seed, octaves=5, gain=0.55):
    H = C.H
    H.RNG = np.random.default_rng(seed)
    return H.fbm(n=n, base=cells, octaves=octaves, gain=gain).astype(np.float32)


def patchwork(seed, rows, pal, lo=0.4, hi=0.8, threads=5, marks=0.45, patches=26, n=2048):
    """4 x 4 m of old sacks sewn together: colour and height."""
    g = np.random.default_rng(seed)
    warp = tile_noise(n, 5, seed) - 0.5
    warp2 = tile_noise(n, 5, seed + 1) - 0.5
    blot, fine = tile_noise(n, 6, seed + 2, 6), tile_noise(n, 40, seed + 3, 4)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    X, Y = x + warp * 60, y + warp2 * 60
    col = np.zeros((n, n, 3), np.float32)
    seam = np.full((n, n), 99.0, np.float32)
    weft = np.zeros((n, n), np.float32)
    ink = np.zeros((n, n), np.float32)
    cuts = np.cumsum(g.uniform(0.8, 1.2, rows))
    cuts = np.r_[0, cuts / cuts[-1] * n]
    for r in range(rows):
        w = []
        while sum(w) < 4.0 - lo:
            w.append(g.uniform(lo, hi))
        ex = np.cumsum(w)
        ex = np.r_[0, ex / ex[-1] * n]
        off = g.uniform(0, n)
        Yr, Xr = np.mod(Y, n), np.mod(X + off, n)
        inr = (Yr >= cuts[r]) & (Yr < cuts[r + 1])
        for k in range(len(w)):
            m = inr & (Xr >= ex[k]) & (Xr < ex[k + 1])
            c = pal[g.integers(len(pal))] * g.uniform(0.78, 1.2)
            col[m] = c
            weft[m] = g.integers(2)
            d = np.minimum(np.minimum(Xr - ex[k], ex[k + 1] - Xr), np.minimum(Yr - cuts[r], cuts[r + 1] - Yr))
            seam[m] = d[m]
            if g.random() < marks:  # the miller's marks, almost washed out
                cx, cy, s = (ex[k] + ex[k + 1]) / 2 - off, (cuts[r] + cuts[r + 1]) / 2, g.uniform(45, 75)
                kind, tilt = g.integers(4), g.uniform(-0.25, 0.25)
                P = lambda u, v: (cx + (u * math.cos(tilt) - v * math.sin(tilt)) * s, cy + (u * math.sin(tilt) + v * math.cos(tilt)) * s)  # noqa: E731
                if kind == 0:  # an ear of barley
                    strokes(ink, [P(0, 1.2), P(0, -1)], 4, 1)
                    for i in range(5):
                        for sx in (-1, 1):
                            strokes(ink, [P(0, -0.7 + i * 0.32), P(sx * 0.4, -1.05 + i * 0.32)], 6, 1)
                elif kind == 1:  # a mill
                    strokes(ink, [P(1.1 * math.cos(a), 1.1 * math.sin(a)) for a in np.linspace(0, math.tau, 25)], 5, 1)
                    strokes(ink, [P(-0.8, -0.8), P(0.8, 0.8)], 6, 1)
                    strokes(ink, [P(0.8, -0.8), P(-0.8, 0.8)], 6, 1)
                elif kind == 2:  # counted
                    for i in range(4):
                        strokes(ink, [P(-0.6 + i * 0.4, -0.8), P(-0.6 + i * 0.4, 0.8)], 6, 1)
                    strokes(ink, [P(-0.95, 0.6), P(0.95, -0.6)], 6, 1)
                else:
                    for i in range(2):
                        strokes(ink, [P(-1.1, -0.5 + i), P(1.1, -0.5 + i)], 7, 1)
    thread = np.zeros((n, n), np.float32)
    for i in range(patches):  # and mended again and again
        cx, cy, hw, hh, a = g.uniform(0, n), g.uniform(0, n), g.uniform(35, 95), g.uniform(40, 110), g.uniform(-0.5, 0.5)
        dx, dy = np.mod(X - cx + n / 2, n) - n / 2, np.mod(Y - cy + n / 2, n) - n / 2
        u, v = dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a)
        d = np.minimum(hw - np.abs(u), hh - np.abs(v))
        m = d > 0
        col[m] = pal[g.integers(len(pal))] * g.uniform(0.8, 1.25)
        weft[m], ink[m] = g.integers(2), 0
        seam = np.where(d > -8, np.abs(d), seam)
        t = np.where(np.abs(np.abs(u) - hw) < np.abs(np.abs(v) - hh), v, u)
        thread = np.maximum(thread, (np.abs(d - 1) < 8) * (np.mod(t, 17) < 5.5) * 1.0)
    long = np.maximum(np.mod(x + 0.7 * y, 23) < 5, 0) * (np.abs(seam - 6) < 5) * (thread == 0)
    thread = np.maximum(thread, long * 0.8)
    p = n // (2 * threads)
    sx, sy = np.sin(x * math.pi * 2 * p / n), np.sin(y * math.pi * 2 * p / n)
    w = np.where(sx * sy > 0, np.abs(sx), np.abs(sy)) ** 0.7
    H = C.H
    H.RNG = np.random.default_rng(seed + 9)
    s1 = C.aniso(420, 60, n).astype(np.float32)
    s2 = np.ascontiguousarray(s1.T)
    slub = np.where(weft > 0, s1, s2)
    gap = np.exp(-(seam / 5.0) ** 2)
    ridge = np.exp(-((seam - 11) / 7.0) ** 2)
    h = 0.6 * w + 0.4 * slub + 1.3 * ridge - 1.5 * gap + 1.2 * thread + 2.2 * tile_noise(n, 12, seed + 5, 5)
    c = col * (0.42 + 0.55 * w + 0.3 * slub + 0.35 * fine)[..., None] * (0.55 + 0.95 * blot)[..., None]
    c = c * (1 - 0.62 * gap - 0.2 * np.exp(-seam / 26.0))[..., None] * (1 + 0.25 * ridge)[..., None]
    c = lerp(c, c * 0.3 + rgb("#1d1a16") * 0.3, (ink * np.clip(fine * 2.6 - 0.75, 0, 1) * 0.75)[..., None])
    c = lerp(c, rgb("#a29a85") * (0.6 + 0.4 * fine)[..., None], (thread * 0.7)[..., None])
    rot_ = ss(0.55, 0.72, tile_noise(n, 4, seed + 7, 6))
    c = lerp(c, c * np.array([0.42, 0.5, 0.4], np.float32), (rot_ * 0.8)[..., None])
    return c, h


def pages(n=2048):
    """Eight pages of the Reeve's ledger, 4 x 2: columns, sums, tallies; wet, browned, ink run."""
    g = np.random.default_rng(31)
    base, fine, big = tile_noise(n, 8, 41, 6), tile_noise(n, 60, 42, 3), tile_noise(n, 3, 43, 5)
    ink = np.zeros((n, n), np.float32)
    red = np.zeros((n, n), np.float32)
    w, h = n // 4, n // 2
    edge = np.zeros((n, n), np.float32)
    for i in range(8):
        x0, y0 = (i % 4) * w, (i // 4) * h
        yy, xx = np.mgrid[0:h, 0:w]
        edge[y0:y0 + h, x0:x0 + w] = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        strokes(red, [(x0 + w * 0.74, y0 + 60), (x0 + w * 0.74, y0 + h - 50)], 1.2, 0.8)
        strokes(red, [(x0 + 40, y0 + 120), (x0 + w - 40, y0 + 120)], 1.2, 0.8)
        strokes(ink, [(x0 + 90 + k * 13, y0 + 85 + 16 * math.sin(k * 1.9 + i)) for k in range(22)], 3.0, 1)  # the heading
        tally = i % 3 == 2
        for k in range(20 if not tally else 11):
            y = y0 + 158 + k * (39 if not tally else 72)
            if tally:
                x = x0 + 55
                while x < x0 + w * 0.68:
                    for j in range(4):
                        strokes(ink, [(x + j * 13, y - 18 + g.uniform(-3, 3)), (x + j * 13 + 2, y + 18)], 2.6, 1)
                    strokes(ink, [(x - 9, y + 13), (x + 50, y - 13)], 2.6, 1)
                    x += 78
            else:
                x = x0 + 45
                while x < x0 + w * 0.66:
                    L = g.uniform(25, 90)
                    m = int(L / 6) + 2
                    strokes(ink, [(x + q * 6, y + g.uniform(-8, 6)) for q in range(m)], 1.7, 0.95)
                    x += L + 22
            for j in range(g.integers(1, 4)):
                strokes(ink, [(x0 + w * 0.78 + j * 24 + g.uniform(-3, 3), y - 9), (x0 + w * 0.78 + j * 24 + g.uniform(4, 12), y), (x0 + w * 0.78 + j * 24, y + 9)], 2.0, 1)
        if i in (1, 4, 6):  # struck out
            strokes(red, [(x0 + 40, y0 + h * 0.3), (x0 + w - 60, y0 + h * 0.82)], 5, 1)
    c = lerp(rgb("#8f8469"), rgb("#c3b896"), base[..., None]) * (0.72 + 0.5 * fine)[..., None]
    stain = np.exp(-((big - 0.5) / 0.012) ** 2) * 0.5 + ss(0.52, 0.75, big) * 0.45
    c = lerp(c, rgb("#5a4a35"), stain[..., None])
    c = lerp(c, rgb("#2c251b"), (np.exp(-edge / 16.0) * 0.8 * (0.4 + base))[..., None])
    c = lerp(c, rgb("#241f1c"), (ink * np.clip(1.5 * base + 0.1, 0.3, 0.9))[..., None])
    c = lerp(c, rgb("#6a3228"), (red * 0.6)[..., None])
    return c, base * 6 + fine


def own_mat(name):
    """A material of the kind creatures.mat() makes, with a picture of our own."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    if name == "sacks":
        c, h = patchwork(3, 6, [rgb(x) * 1.0 for x in ("#3f4138", "#4b4a40", "#343a32", "#5a574b", "#2c332d", "#45443a", "#68655a", "#383a33")])
        st = 1.0
    elif name == "canvas":
        c, h = patchwork(17, 5, [rgb(x) for x in ("#77776a", "#696a5e", "#84826f", "#5f6257")], 0.7, 1.1, 4, 0.0, 14)
        st = 0.8
    else:
        c, h = pages()
        st = 0.5
    c = np.clip(c, 0, 1)
    c = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - 0.055)
    gy, gx = np.gradient(h)
    nn = np.stack([-gx * st, gy * st, np.ones_like(h)], -1)
    nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    C.H.OUT_DIR = C.TMP
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = C.MATS[name][1]
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    img, ni = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeTexImage")
    img.image, ni.image = C.H.save_image("hr_" + name, c), C.H.save_image("hr_" + name + "_n", nn * 0.5 + 0.5, "Non-Color")
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs[0].default_value = 1.0
    nm = nt.nodes.new("ShaderNodeNormalMap")
    for a, z in ((img.outputs[0], mx.inputs[6]), (vc.outputs[0], mx.inputs[7]), (mx.outputs[2], b.inputs["Base Color"]), (ni.outputs[0], nm.inputs["Color"]), (nm.outputs[0], b.inputs["Normal"])):
        nt.links.new(a, z)
    return m


def mat(name):
    return own_mat(name) if name in ("sacks", "canvas", "ledger") else C.mat(name)


# ------------------------------------------------------------------ parts: what belongs to which bones, and how light it gets

def tag(ob, name, want=None, low=None):
    """want = triangles in the game; low = its own light version; neither = stays as it is."""
    ob["part"] = PART[name]
    if low is not None:
        LOW[ob.name] = low
    elif want:
        ob["want"] = want
    OUT.append(ob)
    return ob


OUT, LOW = [], {}


# ------------------------------------------------------------------ cloth

def collider(field, vox=0.045):
    P, q = field.mesh(vox)
    ob = S.to_object("collider", P, q, bpy.data.materials.new("c"))
    m = ob.modifiers.new("hit", "COLLISION")
    ob.collision.thickness_outer = 0.018
    ob.collision.cloth_friction = 12
    return ob


def drape(name, P, F, pins, field, frames=70, stiff=1.2, heavy=0.5, ground=True, again=False, selfhit=True, push=None):
    """Lets a sheet fall over a body. pins = share 0..1 each point is held. -> the points when it has come to rest."""
    path = CACHE % name
    if os.path.exists(path) and not AGAIN and not again:
        d = np.load(path)
        if len(d["P"]) == len(P) and abs(float(d["key"]) - float(np.abs(P).sum() + pins.sum() + frames + stiff)) < 0.5:
            return d["P"]
    t0 = time.time()
    sc = bpy.context.scene
    hit = [collider(field)]
    if ground:
        g = S.to_object("floor", np.array([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], np.float32), np.array([(0, 1, 2, 3)]), hit[0].data.materials[0])
        g.modifiers.new("hit", "COLLISION")
        g.collision.thickness_outer = 0.02
        g.collision.cloth_friction = 25
        hit.append(g)
    ob = S.to_object(name + "_sim", P, F, hit[0].data.materials[0])
    vg = ob.vertex_groups.new(name="pin")
    for i in np.nonzero(pins > 0)[0]:
        vg.add([int(i)], float(pins[i]), "REPLACE")
    m = ob.modifiers.new("cloth", "CLOTH")
    s = m.settings
    s.quality, s.mass, s.air_damping = 5, heavy, 1.5
    s.tension_stiffness = s.compression_stiffness = 18
    s.shear_stiffness, s.bending_stiffness = 6, stiff
    s.tension_damping = s.compression_damping = 8
    s.vertex_group_mass = "pin"
    c = m.collision_settings
    c.collision_quality, c.distance_min = 2, 0.012
    c.use_self_collision, c.self_distance_min, c.self_friction = selfhit, 0.012, 8
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    if push is not None:
        bpy.ops.object.effector_add(type="WIND", location=(0, 0, 0), rotation=push[1])
        w = bpy.context.object
        w.field.strength, w.field.noise = push[0], 1.0
        hit.append(w)
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
        if f in (3, 20):
            print("  drape %s: frame %d after %.0f s" % (name, f, time.time() - t0), flush=True)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    Q = np.empty(len(P) * 3, np.float32)
    e.data.vertices.foreach_get("co", Q)
    Q = Q.reshape(-1, 3)
    for o in hit + [ob]:
        bpy.data.objects.remove(o)
    sc.frame_set(1)
    np.savez(path, P=Q, key=np.abs(P).sum() + pins.sum() + frames + stiff)
    print("DRAPE %s: %d points, %.0f s, %s .. %s" % (name, len(P), time.time() - t0, Q.min(0).round(2), Q.max(0).round(2)), flush=True)
    return Q


AGAIN = False


def grid_quads(nr, nc, ring):
    k = np.arange(nr * nc).reshape(nr, nc)
    if ring:
        n = np.roll(k, -1, 1)
        return np.stack([k[:-1], k[1:], n[1:], n[:-1]], -1).reshape(-1, 4), np.array([(i, j) for i in range(nr - 1) for j in range(nc)])
    return np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4), np.array([(i, j) for i in range(nr - 1) for j in range(nc - 1)])


def compact(P, F, *more):
    """Leaves out points no face uses, and shreds that hang on nothing."""
    e = np.sort(F, 1)
    lab = np.arange(len(P))
    while True:
        m = lab[F].min(1)
        new = lab.copy()
        for k in range(F.shape[1]):
            np.minimum.at(new, F[:, k], m)
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    used = np.zeros(len(P), bool)
    used[F] = True
    cnt = np.bincount(lab[used], minlength=len(P))
    big = lab == cnt.argmax()
    F = F[big[F].all(1)]
    used[:] = False
    used[F] = True
    idx = np.cumsum(used) - 1
    return (P[used], idx[F]) + tuple(m[used] for m in more)


def average(P, F, n):
    """Points smoothed over their neighbours."""
    e = np.concatenate([F[:, [i, (i + 1) % F.shape[1]]] for i in range(F.shape[1])])
    e = np.unique(np.sort(e, 1), axis=0)
    c = np.bincount(e.ravel(), minlength=len(P))[:, None] + 1.0
    Q = P.astype(np.float64)
    for _ in range(n):
        s = Q.copy()
        for k in range(3):
            s[:, k] += np.bincount(e[:, 0], Q[e[:, 1], k], len(P)) + np.bincount(e[:, 1], Q[e[:, 0], k], len(P))
        Q = s / c
    return Q


def cloth_object(name, P, F, uv, material, tint, sub=1):
    """The fallen sheet, finer, with shade in its folds. tint(P, N, depth) -> colours; depth > 0 on ridges."""
    ob = S.to_object(name, P, F, mat(material), np.ones((len(P), 3)), uv)
    if sub:
        m = ob.modifiers.new("sub", "SUBSURF")
        m.levels = m.render_levels = sub
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier="sub")
    Q = S.verts(ob)
    me = ob.data
    N = np.empty(len(Q) * 3, np.float32)
    me.vertices.foreach_get("normal", N)
    N = N.reshape(-1, 3)
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    q = li.reshape(-1, 4)
    d1 = ((Q - average(Q, q, 6 * 2 ** sub)) * N).sum(1)
    d2 = ((Q - average(Q, q, 26 * 2 ** sub)) * N).sum(1)
    depth = np.clip(d1 / 0.012, -1, 1) * 0.5 + np.clip(d2 / 0.04, -1, 1) * 0.5
    S.set_colour(me, np.clip(tint(Q, N, depth), 0, 1))
    return ob


def weather(z0=0.9, light=1.0, seed=0, green=0.6, lo=0.34):
    """Shade in the folds, worn ridges, wet earth from below, moss on what looks up."""
    def f(P, N, d):
        n = fbm(P, 2.2, 4, seed)
        s = lerp(lo, 1.12, ss(-0.75, 0.5, d)) + 0.25 * ss(0.4, 1.0, d)
        c = np.repeat((s * light * (0.72 + 0.56 * n))[:, None], 3, 1)
        wet = ss(z0, 0.02, P[:, 2] + (n - 0.5) * 0.9)
        c = c * lerp(np.ones(3), np.array([0.5, 0.47, 0.4]), wet[:, None])
        m = ss(0.5, 0.64, fbm(P, 3.4, 4, seed + 3)) * ss(0.1, 0.7, np.abs(N[:, 2])) * green
        return mix(c, c * np.array([0.72, 1.0, 0.62]) * 1.05, m)
    return f


def body_form():
    """The rough body under the cloth."""
    s = Sdf()
    s.chain([(0, 0.02, 2.1), (0, 0.07, 2.5), (0, 0.07, 3.0), (0, 0.02, 3.5), (0, 0.0, 3.85)], [0.3, 0.26, 0.3, 0.36, 0.26], k=0.1)
    s.cone((0, 0.0, 3.85), B.HEAD, 0.22, 0.17, k=0.08)
    s.cone(B.HIPS, (0, 0.1, 1.2), 0.3, 0.34, k=0.1)
    s.cone((0, 0.1, 1.2), (0, 0.16, 0.0), 0.34, 0.42, k=0.1)
    for sd, sx in (("L", 1), ("R", -1)):
        q = B.ARMS[sd]
        s.cone((0, 0, 3.8), q[0], 0.2, 0.17, k=0.08)
        s.cone(q[0], q[1], 0.16, 0.12, k=0.05)
        s.cone(q[1], q[2], 0.12, 0.095, k=0.04)
    return s


FRONTGAP = 0.17  # half of the slit in front, in turns of the hem's points


def robe():
    """The great robe: from the belt to the ground and out behind him."""
    nr, nc = 72, 256
    v = np.linspace(0, 1, nr)
    th = np.linspace(-math.pi, math.pi, nc, endpoint=False)  # 0 = front
    g = np.random.default_rng(5)
    dr = np.stack([np.sin(th), -np.cos(th)], 1)
    back = ss(0.5, 1.0, np.abs(th) / math.pi)
    flat = ss(0.72, 1.0, np.abs(th) / math.pi)
    P = np.zeros((nr, nc, 3), np.float32)
    top = np.stack([dr[:, 0] * 0.4, 0.07 + dr[:, 1] * 0.33, 0 * th + 2.62], 1)
    end = np.stack([dr[:, 0] * (1.38 + 0.1 * back), 0.1 + dr[:, 1] * (1.05 + 0.25 * back) + flat * 2.75, 0 * th + 0.07 + 0.05 * back], 1)
    midp = np.stack([dr[:, 0] * 0.74, 0.1 + dr[:, 1] * (0.6 + 0.25 * back) + flat * 0.35, 0 * th + 0.95 - 0.5 * flat], 1)
    ph = 2.4 * noise(np.stack([dr[:, 0], dr[:, 1], 0 * th], 1).astype(np.float32), 2.2, 4)
    for i, t in enumerate(v):
        c = (1 - t) ** 2 * top + 2 * t * (1 - t) * midp + t * t * end
        out = c[:, :2] - np.array([0, 0.07 + 0.6 * t * 0])
        out = nrm(out)
        amp = 0.022 + 0.165 * t ** 0.8
        w = amp * np.sin(th * 21 + ph * 3) + 0.35 * amp * np.sin(th * 34 + ph * 7)
        P[i] = c
        P[i, :, :2] += out * w[:, None]
        P[i, :, 2] += 0.35 * w * flat * t + 0.02
    F, ij = grid_quads(nr, nc, True)
    # torn hem, slits, the gap in front
    cv, ct = (ij[:, 0] + 0.5) / (nr - 1), th[ij[:, 1]] + math.pi / nc
    hem = noise(np.stack([ct * 5, 0 * ct, 0 * ct], 1).astype(np.float32), 1.6, 3) * 0.13 + noise(np.stack([ct * 5, 0 * ct + 3, 0 * ct], 1).astype(np.float32), 6.0, 3) * 0.1 - 0.02
    keep = cv < 1 - hem
    keep &= ~((np.abs(ct + 0.05 * np.sin(cv * 9)) < 0.01 + 0.24 * ss(0.3, 1.0, cv)) & (cv > 0.3))
    for a, d, w in ((-1.25, 0.28, 0.05), (0.95, 0.36, 0.055), (1.9, 0.25, 0.05), (-2.3, 0.42, 0.06), (2.65, 0.3, 0.05), (-0.62, 0.17, 0.04)):
        keep &= ~(np.abs(ct - a - 0.03 * np.sin(cv * 14)) < w * ss(1 - d, 1.0, cv))
    for _ in range(16):  # holes
        a, z, r = g.uniform(-math.pi, math.pi), g.uniform(0.45, 0.9), g.uniform(0.012, 0.03)
        keep &= ((ct - a) * 0.25) ** 2 + ((cv - z) * 1.0) ** 2 + 0.0004 * (noise(np.stack([ct * 20, cv * 60, 0 * cv], 1).astype(np.float32), 1.0, 2) - 0.5) > r * r
    F = F[keep]
    # length of the cloth: for the picture
    seg = np.linalg.norm(np.diff(P, axis=0), axis=2)
    L = np.vstack([np.zeros(nc), np.cumsum(seg, 0)])
    U = np.broadcast_to(np.arange(nc) / nc * 8.0 / 4.0 * 1.0, (nr, nc))
    uv = np.stack([U, -L / 4.0], -1).reshape(-1, 2)
    pins = np.zeros((nr, nc))
    pins[:2] = 1
    Q = drape("robe", P.reshape(-1, 3), F, pins.ravel(), body_form(), 90, 1.4, 0.5)
    Q[:, 2] = np.maximum(Q[:, 2], 0.012)
    Q, F, uv = compact(Q, F, uv)
    return Q, F, uv


def ring_uv(ob):
    """The seam of a tube: loops over it are brought back together."""
    me = ob.data
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers["UVMap"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 4, 2)
    d = uv[:, :, 0] - uv[:, :1, 0]
    span = 2.0
    uv[:, :, 0] -= np.round(d / span) * span
    me.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel())


def mantle():
    """Sacks thrown over the shoulders: open in front, long behind."""
    nr, nc = 44, 230
    gap = 0.36
    th = np.linspace(gap, math.tau - gap, nc)
    dr = np.stack([np.sin(th), -np.cos(th)], 1)
    back = ss(0.35, 1.0, 1 - np.abs(th / math.pi - 1))
    P = np.zeros((nr, nc, 3), np.float32)
    for i in range(nr):
        t = i / (nr - 1)
        rx, ry = lerp(0.24, 1.5 - 0.1 * back, t), lerp(0.2, 1.12 + 0.45 * back, t)
        P[i, :, 0], P[i, :, 1] = dr[:, 0] * rx, -0.02 + dr[:, 1] * ry
        P[i, :, 2] = 4.16 - 0.1 * t + 0.05 * t * np.sin(th * 13 + 2 * np.sin(th * 3))
    F, ij = grid_quads(nr, nc, False)
    cv, ct = (ij[:, 0] + 0.5) / (nr - 1), th[ij[:, 1]]
    q = np.stack([ct * 5, 0 * ct + 9, 0 * ct], 1).astype(np.float32)
    keep = cv < 1 - (noise(q, 1.5, 3) * 0.22 + noise(q, 6, 5) * 0.16 - 0.03)
    for a, d in ((1.3, 0.4), (2.4, 0.3), (3.5, 0.45), (4.6, 0.35), (5.3, 0.3)):
        keep &= ~(np.abs(ct - a) < 0.05 * ss(1 - d, 1.0, cv))
    F = F[keep]
    uv = np.stack([np.broadcast_to(th / math.tau * 1.55, (nr, nc)), np.broadcast_to(np.linspace(0, -0.34, nr)[:, None] + 0.31, (nr, nc))], -1).reshape(-1, 2)
    pins = np.zeros((nr, nc))
    pins[:2] = 1
    f = body_form()
    f.ell((0, 0.04, 3.93), (0.66, 0.33, 0.2), k=0.1)
    Q = drape("mantle", P.reshape(-1, 3), F, pins.ravel(), f, 70, 1.6, 0.45, False)
    return compact(Q, F, uv)


def sleeve(sd):
    """A wide sleeve that hangs from the forearm."""
    a, b, c, _ = B.ARMS[sd]
    c = lerp(b, c, 0.86)
    nr, nc = 58, 100
    line = S.spline([a + (a - b) * 0.12, lerp(a, b, 0.5), b, lerp(b, c, 0.5), c], 12)
    at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    s = np.linspace(0, at[-1], nr)
    M = np.stack([np.interp(s, at, line[:, i]) for i in range(3)], 1)
    T = nrm(np.gradient(M, axis=0))
    t = s / at[-1]
    r = 0.2 + 0.07 * ss(0.2, 0.5, t) + 0.2 * ss(0.5, 1.0, t)
    th = np.linspace(0, math.tau, nc, endpoint=False)
    P = np.zeros((nr, nc, 3), np.float32)
    for i in range(nr):
        u = nrm(np.cross(T[i], V(1, 0, 0)))
        u = u if u[2] > 0 else -u
        w = np.cross(T[i], u)
        rr = r[i] * (1 + 0.1 * np.sin(th * 9 + i * 0.02) * ss(0.1, 0.6, t[i]))
        long = 0.42 * ss(0.62, 1.0, t[i]) * (0.5 - 0.5 * np.cos(th))  # the lower side is cut longer
        P[i] = M[i] + (u * np.cos(th)[:, None] + w * np.sin(th)[:, None]) * rr[:, None] - u * (long * 0.8)[:, None]
    F, ij = grid_quads(nr, nc, True)
    cv, ct = (ij[:, 0] + 0.5) / (nr - 1), th[ij[:, 1]]
    q = np.stack([np.cos(ct) * 2, np.sin(ct) * 2, 0 * ct + (3 if sd == "L" else 8)], 1).astype(np.float32)
    F = F[cv < 1 - (noise(q, 2.2, 3) * 0.17 + noise(q, 7, 5) * 0.09 - 0.03)]
    uv = np.stack([np.broadcast_to(np.arange(nc) / nc * 2.0, (nr, nc)), np.broadcast_to(-s[:, None] / 4.0 + (0.5 if sd == "L" else 0.0), (nr, nc))], -1).reshape(-1, 2)
    pins = np.zeros((nr, nc))
    pins[:4] = 1
    top = np.abs(np.arctan2(np.sin(th), np.cos(th))) < 0.25
    pins[:, top] = np.maximum(pins[:, top], 0.35 * ss(1.0, 0.5, t)[:, None])
    f = Sdf()
    q = B.ARMS[sd]
    f.cone(q[0], q[1], 0.15, 0.115, k=0.05).cone(q[1], q[2], 0.115, 0.09, k=0.05).cone(q[2], q[3], 0.08, 0.06, k=0.03)
    Q = drape("sleeve" + sd, P.reshape(-1, 3), F, pins.ravel(), f, 60, 1.4, 0.4, False)
    return compact(Q, F, uv)


# ------------------------------------------------------------------ timber and iron

def beam(name, pts, wide, thick, face, part, col=WOOD, seed=0, split=(0, 0), low_rings=3, m="wood", rough=1.0, along=0.05):
    """A squared timber along pts with adze marks, clefts and worn edges; split = how far each end is splintered (metres).
    wide, thick = half sizes at both ends. -> the detailed one; its light version is kept beside it."""
    def build(ring, rings, fine):
        sp = S.spline([tuple(p) for p in pts], 8) if len(pts) > 2 else np.array([lerp(V(*pts[0]), V(*pts[1]), t) for t in np.linspace(0, 1, 9)])
        at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sp, axis=0), axis=1))]
        L = at[-1]
        s = np.linspace(0, L, rings)
        M = np.stack([np.interp(s, at, sp[:, i]) for i in range(3)], 1)
        T = nrm(np.gradient(M, axis=0))
        X = nrm(np.cross(T, V(*face)))
        Z = np.cross(X, T)
        if fine:
            a = (np.arange(ring) + 0.5) / ring * math.tau
            c, z = np.cos(a), np.sin(a)
            k = (np.abs(c) ** 7 + np.abs(z) ** 7) ** (-1 / 7)
            u, w = c * k, z * k
        elif ring == 8:
            e = 0.72
            u, w = np.array([1, e, -e, -1, -1, -e, e, 1.0]), np.array([e, 1, 1, e, -e, -1, -1, -e])
        else:
            u, w = np.array([0.95, -0.95, -0.95, 0.95]), np.array([0.95, 0.95, -0.95, -0.95])
        t = s / L
        W, H_ = lerp(wide[0], wide[1], t), lerp(thick[0], thick[1], t)
        P = M[:, None] + X[:, None] * (u[None] * W[:, None])[..., None] + Z[:, None] * (w[None] * H_[:, None])[..., None]
        for e, d in ((0, split[0]), (-1, split[1])):
            if d:
                j = noise(np.stack([u * 2.3, w * 2.3, 0 * u + seed], 1).astype(np.float32), 1.7, seed) - 0.35
                near = np.clip(1 - np.abs(s - (0 if e == 0 else L)) / max(d * 1.2, 1e-3), 0, 1)
                P = P + (T[:, None] * (near[:, None] * j[None] * d * (-1 if e == 0 else 1))[..., None])
        P = P.astype(np.float32)
        g = np.stack([u[None] * W[:, None] * 26 + 0 * s[:, None], w[None] * H_[:, None] * 26 + 0 * s[:, None], np.broadcast_to(s[:, None] * 0.8, P.shape[:2])], -1).astype(np.float32) + seed * 3.1
        if fine:
            n1 = fbm(g, 1.5, 3, seed)
            cleft = ss(0.05, 0.0, np.abs(fbm(g * V(1, 1, 0.7), 0.8, 3, seed + 4) - 0.5)) * ss(0.45, 0.6, noise(g, 0.5, seed + 8))
            edge = (np.minimum(np.abs(u), np.abs(w)) > 0.7)[None] * noise(P, 9, seed)
            d = (n1 - 0.5) * 0.012 - cleft * 0.012 - edge * 0.02 * ss(0.45, 0.7, noise(P, 5, seed + 2))
            d = d * min(1.0, wide[0] / 0.05) * rough
            out = nrm(P - M[:, None])
            P = P + out * d[..., None]
            tone = (0.55 + 0.75 * n1) * (1 - 0.7 * cleft) * (1 + 0.35 * edge)
            cc = np.array(col)[None, None] * tone[..., None]
            for e, dd in ((0, split[0]), (-1, split[1])):
                if dd:
                    near = np.clip(1 - np.abs(s - (0 if e == 0 else L)) / (dd + 0.03), 0, 1)
                    cc = lerp(cc, WOOD_L * (0.6 + 0.6 * n1)[..., None], (near[:, None] * 0.6)[..., None])
            mo = ss(0.52, 0.66, fbm(P, 3.0, 4, seed + 11)) * 0.6
            cc = lerp(cc, MOSS * (0.5 + 0.6 * n1)[..., None], mo[..., None])
        else:
            cc = np.ones(P.shape)
        nr, nc = P.shape[:2]
        F, _ = grid_quads(nr, nc, True)
        F = F[:, ::-1]
        V_ = np.concatenate([P.reshape(-1, 3), P[0].mean(0)[None], P[-1].mean(0)[None]])
        k0, k1 = np.arange(nc), np.arange(nc) + (nr - 1) * nc
        caps = [np.stack([k0, np.roll(k0, -1), 0 * k0 + nr * nc, 0 * k0 + nr * nc], 1), np.stack([np.roll(k1, -1), k1, 0 * k1 + nr * nc + 1, 0 * k1 + nr * nc + 1], 1)]
        tri = np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]], caps[0][:, :3], caps[1][:, :3]])
        C_ = np.concatenate([cc.reshape(-1, 3), cc[0].mean(0)[None] * 0.8, cc[-1].mean(0)[None] * 0.8])
        uv = np.concatenate([np.stack([np.broadcast_to(np.arange(nc) / nc * (wide[0] + thick[0]) * 9, (nr, nc)), np.broadcast_to(s[:, None] * 0.9 + seed * 0.37, (nr, nc))], -1).reshape(-1, 2), np.zeros((2, 2))])
        return V_, tri, C_, uv, L
    probe = np.linalg.norm(np.diff(np.array([V(*p) for p in pts]), axis=0), axis=1).sum()
    big = wide[0] > 0.045
    hv, hf, hc, hu, L = build(28 if big else 12, max(6, int(probe / along)), True)
    lv, lf, lc, lu, _ = build(8 if big else 4, low_rings, False)
    fix(hv, hf), fix(lv, lf)
    hi = S.to_object(name, hv, hf, mat(m), hc, hu)
    lo = S.to_object(name + "_low", lv, lf, mat(m), lc, lu)
    return hi, lo


def fix(P, F):
    """Faces outwards."""
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    o = P.mean(0)
    if (np.cross(b - a, c - a) * (a - o)).sum() < 0:
        F[:] = F[:, ::-1]


def bundle(name, part, beams):
    """Many timbers in one part."""
    tag(S.join(name, [b[0] for b in beams]), part, low=S.join(name + "_low", [b[1] for b in beams]))


def iron(P, N, c):
    n = fbm(P, 9, 5, 2)
    c = c * (0.5 + 0.95 * n)[:, None]
    c = mix(c, RUST * (0.6 + 0.8 * n)[:, None], ss(0.42, 0.62, fbm(P, 5, 5, 8)) * 0.85)
    return mix(c, rgb("#17130f"), ss(0.55, 0.7, fbm(P, 14, 3, 12)) * 0.4)


def plate_blade(name, back, edge, n, thick, seed, part, want, span=14, chips=0.05, bright=1.0, m="old_iron", across=9):
    """A forged blade between two curves: hammer marks, a rusty belly, a whetted edge with nicks."""
    a, b, n = S.spline([tuple(p) for p in back], span), S.spline([tuple(p) for p in edge], span), nrm(V(*n))
    g = np.random.default_rng(seed)
    nr = len(a)
    nick = (g.random(nr) ** 6) * chips
    nick = np.convolve(nick, [0.25, 0.5, 0.25], "same")
    b = b - (b - a) * nick[:, None]
    f = np.linspace(0, 1, across)
    P = a[:, None] + (b - a)[:, None] * f[None, :, None]
    w = np.linalg.norm(b - a, axis=1)
    th = thick * np.minimum(1, w / (3 * thick) + 0.03)[:, None] * np.interp(f, [0, 0.12, 0.7, 1], [1.0, 0.75, 0.55, 0.02])[None]
    bow = np.sin(np.linspace(0, math.pi, nr))[:, None] * (0.25 - (f - 0.5) ** 2)[None] * w[:, None] * 0.12
    P = P + n * bow[..., None]
    dent = (fbm(P.reshape(-1, 3).astype(np.float32), 7, 3, seed).reshape(nr, across) - 0.5) * thick * 0.9 * np.interp(f, [0, 0.1, 0.8, 1], [0.4, 1, 0.6, 0])[None]
    up, dn = P + n * (th + dent)[..., None], P - n * (th - dent)[..., None]
    q = P.reshape(-1, 3).astype(np.float32)
    c = iron(q, None, np.tile(IRON, (len(q), 1)))
    e = np.broadcast_to(f[None], (nr, across)).ravel()
    c = mix(c, EDGE * bright * (0.7 + 0.5 * noise(q, 30, seed))[:, None], ss(0.8, 0.97, e + 0.08 * (noise(q, 12, 3) - 0.5)) * 0.85)
    k = np.arange(nr * across).reshape(nr, across)
    Q = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
    m2 = nr * across
    rim = np.r_[k[:, 0], k[-1, 1:], k[::-1, -1][1:], k[0, ::-1][1:-1]]
    r2 = np.roll(rim, -1)
    F = np.vstack([Q, Q[:, ::-1] + m2, np.stack([rim, r2, r2 + m2, rim + m2], 1)])
    Vt = np.concatenate([up.reshape(-1, 3), dn.reshape(-1, 3)]).astype(np.float32)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]
    uv = np.stack([np.broadcast_to(f[None] * w[:, None], (nr, across)), np.broadcast_to(s[:, None], (nr, across))], -1).reshape(-1, 2) * 2.2
    ob = S.to_object(name, Vt, F, mat(m), np.concatenate([c, c]), np.concatenate([uv, uv]))
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return tag(ob, part, want) if part else ob


# ------------------------------------------------------------------ twisted wood: arms, hands, roots

def strand(s, pts, radii, n, turn, g, cols, core=0.62, k=0.006):
    """A limb of n withies twisted round each other."""
    sp = S.spline([tuple(p) + (r,) for p, r in zip(pts, radii)], 7)
    P, R = sp[:, :3], np.maximum(sp[:, 3], 0.003)
    T = nrm(np.gradient(P, axis=0))
    u = nrm(np.cross(T, V(0.31, 0.2, 0.93)))
    w = np.cross(T, u)
    m = len(P)
    for i in range(m - 1):
        s.cone(P[i], P[i + 1], float(R[i]) * core, float(R[i + 1]) * core, k=k, col=cols[0] * 0.5)
    for j in range(n):
        a0, tw, fat = j * math.tau / n + g.uniform(-0.35, 0.35), turn * g.uniform(0.7, 1.25), g.uniform(0.75, 1.2)
        c = cols[g.integers(len(cols))] * g.uniform(0.75, 1.2)
        a = a0 + tw * np.arange(m) / m
        q = P + (u * np.cos(a)[:, None] + w * np.sin(a)[:, None]) * (R * (0.66 + 0.1 * np.sin(np.arange(m) * 0.9 + j * 2)))[:, None]
        for i in range(m - 1):
            s.cone(q[i], q[i + 1], float(R[i]) * 0.4 * fat, float(R[i + 1]) * 0.4 * fat, k=0.004, col=c)
    return P


def twiggy(wet=0.0, seed=0):
    def f(P, N, c):
        n = fbm(P, 14, 4, seed)
        g = noise(P * V(1, 1, 0.35), 70, seed + 2)
        c = c * (0.5 + 0.6 * n + 0.4 * g)[:, None]
        c = mix(c, TWIG_L * 0.9, ss(0.6, 0.75, fbm(P, 7, 3, seed + 4)) * 0.35)
        c = mix(c, MOSS * 0.8, ss(0.54, 0.68, fbm(P, 5, 3, seed + 6)) * ss(-0.2, 0.7, N[:, 2]) * 0.6)
        return c * (1 - wet * ss(0.5, 0.0, P[:, 2]))[:, None]
    return f


def limbs():
    g = np.random.default_rng(12)
    for sd in "LR":
        q = B.ARMS[sd]
        s = Sdf()
        cols = [TWIG, TWIG_D * 1.5, TWIG_L * 0.8, WOOD * 0.8]
        strand(s, [q[0], lerp(q[0], q[1], 0.5) + V(0, -0.03, 0), q[1]], [0.11, 0.1, 0.085], 5, 2.2, g, cols)
        strand(s, [q[1] + V(0, 0.03, 0.02), lerp(q[1], q[2], 0.35) + V(0, 0, -0.02), lerp(q[1], q[2], 0.8), q[2]], [0.095, 0.092, 0.066, 0.06], 7, 3.2, g, cols)
        s.ell(q[1] + V(0, 0.04, 0), (0.1, 0.11, 0.1), k=0.03, col=TWIG_D * 1.6)
        if sd == "L":
            strand(s, [q[2] - nrm(q[3] - q[2]) * 0.1, lerp(q[2], B.PALM, 0.6), B.PALM + V(0, -0.02, 0)], [0.058, 0.06, 0.045], 5, 1.4, g, cols)
        else:
            strand(s, [q[2] - nrm(q[3] - q[2]) * 0.1, lerp(q[2], B.GRIP, 0.3), lerp(q[2], B.GRIP, 0.62)], [0.058, 0.062, 0.05], 5, 1.4, g, cols)
        s.disp(lambda P: (fbm(P, 24, 3) - 0.5) * 0.012)
        tag(S.body("arm" + sd, s, mat("root"), 0.0125, 60000, twiggy(0, 3), uv=3.5, width=0.012), "arm" + sd, 850)
        nails = []
        c = lerp(q[1], q[2], 0.93)
        d = nrm(V(-0.25 if sd == "L" else 0.3, -0.1, 1))
        nails.append(([c - d * 0.16, c + d * 0.13], [0.012, 0.019], RUST * 0.8, IRON))
        nails.append(([c + d * 0.125, c + d * 0.15], [0.042, 0.034], RUST, IRON))
        tag(S.spikes("nail" + sd, nails, mat("old_iron"), 6, 1), "arm" + sd)
    # the left hand: open, he counts on it
    s = Sdf()
    cols = [TWIG, TWIG_D * 1.7, TWIG_L * 0.85]
    s.ell(B.PALM + V(0, 0.0, 0), (0.105, 0.115, 0.045), rot(x=-6, y=-8), k=0.03, col=TWIG)
    nails = []
    for i in range(5):
        q = B.FINGERS["L%d" % i]
        r = 0.031 if i else 0.034
        strand(s, [lerp(B.PALM, q[0], 0.25), q[0], lerp(q[0], q[1], 0.5) + V(0, 0, 0.012), q[1]], [0.036, r, r * 0.78, r * 0.9], 3, 1.6, g, cols, 0.7, 0.012)
        d = nrm(q[2] - q[1])
        strand(s, [q[1], lerp(q[1], q[2], 0.5) + V(0, 0, 0.008), q[2]], [r * 0.86, r * 0.68, r * 0.5], 3, 1.2, g, cols, 0.7, 0.01)
        s.ell(q[0], r * 1.18, k=0.012, col=TWIG_L * 0.8)
        s.ell(q[1], r * 1.15, k=0.012, col=TWIG_L * 0.8)
        nails.append(([q[2] - d * 0.03, q[2] + d * 0.05 + V(0, 0, 0.004), q[2] + d * 0.12 - V(0, 0, 0.02)], [r * 0.55, r * 0.36, 0.002], TWIG_D, rgb("#0f0c0a")))
    s.disp(lambda P: (fbm(P, 40, 3) - 0.5) * 0.008)
    tag(S.body("handL", s, mat("root"), 0.0068, 60000, twiggy(0, 5), uv=5, width=0.008), "handL", 1600)
    tag(S.spikes("clawsL", nails, mat("root"), 4, 1), "handL")
    # the right one, closed round the shaft
    s, cl = Sdf(), []
    hand(s, B.GRIP, B.AXIS, (0.05, 1, 0), 0.052, 0.03, TWIG, side=-1, arc=(20, 190), claws=cl, claw=0.12)
    s.disp(lambda P: (fbm(P, 30, 4) - 0.5) * 0.018 + 0.004 * np.sin(P[..., 2] * 160 + 6 * noise(P, 12, 3)))
    tag(S.body("handR", s, mat("root"), 0.0075, 40000, twiggy(0, 6), uv=5, width=0.01), "handR", 950)
    tag(S.spikes("clawsR", [(a, r, TWIG_D, rgb("#0f0c0a")) for a, r, _, _ in cl], mat("root"), 4, 1), "handR")


# ------------------------------------------------------------------ the scythe

def scythe():
    ax, bl = B.AXIS, B.BLADE
    side = np.cross(ax, bl)
    q = lambda u, x=0.0, y=0.0: B.GRIP + ax * u + bl * x + side * y  # noqa: E731
    # a plough beam, still with its bend, and a stump of one stilt as the upper grip
    beams = [beam("shaft", [q(B.BUTT + 0.28), q(-1.7, -0.03), q(-0.8, 0.0), q(0), q(0.8, 0.02), q(1.5, 0.0), q(B.TOP)], (0.043, 0.062), (0.04, 0.058), bl, "scythe", WOOD * 0.85, 3, low_rings=8)]
    d = nrm(-bl * 0.75 + ax * 0.45 - side * 0.3)
    beams.append(beam("peg", [q(-0.95), q(-0.95) + d * 0.2, q(-0.95) + d * 0.36 + ax * 0.03], (0.03, 0.024), (0.03, 0.024), side, "scythe", WOOD_L * 0.7, 6, low_rings=3))
    d = nrm(-bl * 0.9 + ax * 0.55)
    beams.append(beam("brace", [q(1.32), q(1.32) + bl * 0.24 + ax * 0.24, q(1.32) + bl * 0.42 + ax * 0.52], (0.026, 0.022), (0.026, 0.022), side, "scythe", WOOD * 0.7, 8, low_rings=3))
    bundle("shaft", "scythe", beams)
    # the mouldboard of the plough hammered out into a blade
    p = lambda x, z, y=0.0: q(B.TOP - 0.1 + z, x, y)  # noqa: E731
    back = [p(-0.06, 0.12), p(0.3, 0.32), p(0.75, 0.38), p(1.2, 0.25), p(1.62, -0.06), p(1.9, -0.44), p(2.02, -0.8)]
    edge = [p(-0.02, -0.17), p(0.32, -0.06), p(0.74, -0.0), p(1.12, -0.1), p(1.48, -0.33), p(1.78, -0.62), p(2.0, -0.82)]
    plate_blade("blade", back, edge, side, 0.026, 5, "scythe", 420, chips=0.16)
    plate_blade("rib", [p(-0.05, 0.13, 0.02), p(0.3, 0.34, 0.02), p(0.75, 0.4, 0.02), p(1.15, 0.29, 0.02)], [p(-0.05, 0.06, 0.02), p(0.3, 0.27, 0.02), p(0.75, 0.345, 0.02), p(1.15, 0.26, 0.02)], side, 0.034, 6, "scythe", 90, chips=0, bright=0.5, across=4)
    # behind: the coulter, the plough's knife; at the foot the share
    plate_blade("coulter", [p(-0.02, 0.1), p(-0.28, 0.17), p(-0.55, 0.34), p(-0.7, 0.58)], [p(-0.02, -0.06), p(-0.26, 0.05), p(-0.5, 0.24), p(-0.695, 0.575)], side, 0.02, 7, "scythe", 90, chips=0.08)
    plate_blade("share", [q(B.BUTT + 0.5, 0.075), q(B.BUTT + 0.3, 0.085), q(B.BUTT + 0.02, 0.0)], [q(B.BUTT + 0.5, -0.075), q(B.BUTT + 0.3, -0.1), q(B.BUTT, -0.005)], side, 0.035, 8, "scythe", 70, chips=0.05)
    s = Sdf()
    M = np.stack([side, bl, ax], 1)
    for u, r, h in ((B.BUTT + 0.46, 0.066, 0.05), (B.BUTT + 0.62, 0.062, 0.022), (-1.75, 0.054, 0.02), (0.75, 0.062, 0.02), (1.28, 0.068, 0.03), (1.62, 0.072, 0.03), (B.TOP - 0.13, 0.085, 0.075), (B.TOP + 0.06, 0.08, 0.05)):
        s.box(q(u), (r, r * 1.05, h), M, round=0.015, k=0.004, col=IRON)
    s.cone(p(-0.05, 0.02), p(0.35, 0.13), 0.052, 0.03, k=0.02, col=IRON, squash=(side, 0.8))
    for x, z in ((0.06, 0.04), (0.2, 0.09), (0.33, 0.13)):
        for y in (-1, 1):
            s.ell(p(x, z, y * 0.045), (0.022,) * 3, k=0.004, col=IRON * 1.3)
    tag(S.body("fittings", s, mat("old_iron"), 0.0115, 30000, iron, uv=3), "scythe", 760)
    s = Sdf()
    wrap(s, q(-0.42), q(-0.17), 0.053, ROPE * 0.7, 8, 0.35)
    wrap(s, q(0.2), q(0.52), 0.056, ROPE * 0.6, 9, 0.35)
    wrap(s, q(1.4), q(1.52), 0.066, ROPE * 0.8, 4, 0.35)
    tag(S.body("binding", s, mat("cloth"), 0.0095, 20000, lambda P, N, c: c * (0.5 + 0.9 * fbm(P, 12, 4))[:, None], uv=5), "scythe", 460)
    for k, (u, a, L) in enumerate(((0.21, 0.6, 0.55), (1.5, 2.4, 0.7), (1.45, 1.2, 0.42))):
        rag_strip("tie%d" % k, q(u) + bl * 0.03, bl * math.cos(a) + side * math.sin(a), L, 0.09, 20 + k, "scythe", "sacks")


def rag_strip(name, p, out, L, w, seed, part, m, want=None, down=UP * -1):
    """A torn strip that hangs from p."""
    g = np.random.default_rng(seed)
    nr, nc = 14, 5
    out = nrm(V(*out))
    sd = nrm(np.cross(out, UP))
    P = np.zeros((nr, nc, 3), np.float32)
    ph = g.uniform(0, 6)
    for i in range(nr):
        t = i / (nr - 1)
        c = p + V(*down) * L * t + out * (0.05 * math.sin(min(t * 3, math.pi / 2)) + 0.03 * math.sin(t * 7 + ph)) + sd * 0.04 * math.sin(t * 5 + ph)
        ww = w * (0.55 + 0.5 * math.sin(math.pi * min(t * 1.4, 1)) ) * (1 - 0.75 * t ** 3)
        for j in range(nc):
            f = (j / (nc - 1) - 0.5) * 2
            P[i, j] = c + sd * f * ww * 0.5 + out * 0.02 * math.cos(f * 2.5 + t * 4 + ph) + V(*down) * 0.06 * L * t * g.uniform(-1, 1) * (i == nr - 1)
    F, _ = grid_quads(nr, nc, False)
    uv = np.stack([np.broadcast_to(np.linspace(0, w, nc), (nr, nc)), np.broadcast_to(-np.linspace(0, L, nr)[:, None], (nr, nc))], -1).reshape(-1, 2) / 4 + g.random(2)
    ob = cloth_object(name, P.reshape(-1, 3), F, uv, m, lambda P_, N, d: np.repeat((0.75 + 0.5 * noise(P_, 8, seed))[:, None], 3, 1), 1)
    return tag(ob, part, want or 44)


# ------------------------------------------------------------------ the sail

def sail():
    g = np.random.default_rng(44)
    tim = rgb("#6d675d")
    Pt = B.sail_point
    face = nrm(np.cross(Pt(0, 1) - Pt(0, 0), Pt(90, 1) - Pt(90, 0)))
    for k, (turn, L) in B.SAILS.items():
        p = lambda a, s=0.0, o=0.0: Pt(turn, a, s, o)  # noqa: E731
        side = p(0, 1) - p(0, 0)
        broken = k in "RB"
        seed = ord(k)
        bow = {"T": 0.05, "L": -0.07, "B": 0.03, "R": 0.0}[k]
        beams = [beam("stock" + k, [p(-0.12), p(L * 0.5, bow), p(L, 0.0)], (0.085, 0.05), (0.075, 0.042), side, None, tim * 0.95, seed, (0, 0.38 if broken else 0.05), 5)]
        n = {"T": 9, "L": 9, "B": 5, "R": 4}[k]
        wide = {"T": 0.78, "L": 0.8, "B": 0.44, "R": 0.6}[k]
        ends = []
        for i in range(n):
            a = 0.52 + (L - 0.6) * i / max(n - 1, 1)
            w = wide * (1 - 0.12 * i / n)
            lost = (k, i) in (("T", 6), ("L", 4), ("B", 3), ("R", 2))
            snapped = (k, i) in (("T", 3), ("L", 7), ("L", 1), ("R", 1), ("B", 1), ("T", 8))
            if lost:
                ends.append(None)
                continue
            e = w * (g.uniform(0.35, 0.65) if snapped else 1.0)
            sag = g.uniform(-0.05, 0.05)
            beams.append(beam("bar%s%d" % (k, i), [p(a, -0.2, 0.02), p(a + sag * 0.5, w * 0.4, 0.02), p(a + sag, e, 0.02 + 0.05 * snapped)], (0.024, 0.02), (0.017, 0.015), face, None, tim * g.uniform(0.75, 1.15), seed + i, (0.0, 0.14 if snapped else 0.02), 2 if not snapped else 3))
            ends.append((a + sag, None if snapped else e))
        for s, a0, a1, sp in ((wide * 0.96, 0.4, L * {"T": 0.99, "L": 0.62, "B": 0.62, "R": 0.7}[k], 0.18), (wide * 0.5, 0.42, L * {"T": 0.7, "L": 0.99, "B": 0.75, "R": 0.55}[k], 0.12), (-0.17, 0.45, L * {"T": 0.9, "L": 0.95, "B": 0.5, "R": 0.62}[k], 0.1)):
            beams.append(beam("lath%s%.1f" % (k, s), [p(a0, s, 0.045), p((a0 + a1) / 2, s + g.uniform(-0.02, 0.02), 0.045), p(a1, s * 0.93, 0.045)], (0.022, 0.018), (0.013, 0.012), face, None, tim * g.uniform(0.8, 1.2), seed + 20 + int(s * 10), (0.0, sp), 3))
        bundle("sail" + k, "sail" + k, beams)
    # what still hangs on it
    canvas_top(Pt, face)
    canvas_side(Pt, face)
    canvas_right(Pt, face)
    # the middle: iron cross, axle, a poll end of oak, and the ropes that hold it to him
    s = Sdf()
    M = np.stack([nrm(Pt(101, 1) - Pt(101, 0)), face, nrm(Pt(11, 1) - Pt(11, 0))], 1)
    c = B.AXLE
    s.box(c + face * 0.0, (0.2, 0.14, 0.2), M, round=0.03, k=0.01, col=tim * 0.7)
    tag(S.body("poll", s, mat("wood"), 0.018, 9000, lambda P, N, cc: cc * (0.4 + 1.0 * noise(P * V(1, 1, 0.2), 45, 3))[:, None], uv=3), "sail", 130)
    s = Sdf()
    for t in (11, 101):
        d = nrm(Pt(t, 1) - Pt(t, 0))
        for o in (-0.16, 0.16):
            s.cone(c - d * 0.46 + face * o, c + d * 0.46 + face * o, 0.034, 0.034, k=0.01, col=IRON, squash=(face, 0.55))
            for e in (-0.42, -0.27, 0.27, 0.42):
                s.ell(c + d * e + face * o * 1.12, 0.034, k=0.004, col=IRON * 1.2)
    out = face if face[1] > 0 else -face
    s.cone(c, c + out * 0.36, 0.075, 0.06, k=0.02, col=IRON)
    s.ell(c + out * 0.36, (0.085, 0.05, 0.085), k=0.01, col=IRON * 1.2)
    s.cone(c, c - out * 0.42, 0.06, 0.06, k=0.02, col=IRON)
    tag(S.body("cross", s, mat("old_iron"), 0.0125, 30000, iron, uv=3), "sail", 420)


def sheet(name, G_, keep, uv_at, part, want, seed, light=1.0):
    nr, nc = G_.shape[:2]
    F, ij = grid_quads(nr, nc, False)
    F = F[keep((ij[:, 0] + 0.5) / (nr - 1), (ij[:, 1] + 0.5) / (nc - 1))]
    v, u = np.meshgrid(np.arange(nr), np.arange(nc), indexing="ij")
    uv = np.stack([u / nc * uv_at[0], -v / nr * uv_at[1]], -1).reshape(-1, 2) / 4 + np.array(uv_at[2:])
    P, F, uv = compact(G_.reshape(-1, 3).astype(np.float32), F, uv)

    def tint(P_, N, d):
        n = fbm(P_, 2.6, 5, seed)
        c = np.repeat((light * (0.5 + 0.85 * n) * lerp(0.6, 1.1, ss(-0.6, 0.5, d)))[:, None], 3, 1)
        c = mix(c, c * np.array([0.5, 0.42, 0.33]), ss(0.5, 0.68, fbm(P_, 4, 4, seed + 3)) * 0.8)
        return mix(c, c * np.array([0.55, 0.72, 0.5]), ss(0.5, 0.65, fbm(P_, 1.7, 4, seed + 7)) * 0.7)
    return tag(cloth_object(name, P, F, uv, "canvas", tint, 1), part, want)


def nz(u, v, f, seed):
    return noise(np.stack([u, v, 0 * u], -1).astype(np.float32), f, seed)


def canvas_top(Pt, face):
    """Still stretched over the lattice of the upright arm, torn in the middle, a corner hanging over."""
    nr, nc = 60, 24
    G_ = np.zeros((nr, nc, 3))
    for i in range(nr):
        a = lerp(2.5, 0.62, i / (nr - 1))
        for j in range(nc):
            s = lerp(0.02, 0.76, j / (nc - 1))
            G_[i, j] = Pt(11, a, s, -0.02 + 0.075 * math.sin(a * 9.4) * math.sin(math.pi * j / (nc - 1)) + 0.05 * math.sin(math.pi * j / (nc - 1)))
    up = lambda v, u: (v < 0.36 + 0.16 * nz(u * 3, 0 * u, 1.7, 2) - 0.2 * u + 0.08 * nz(u * 9, 0 * u, 1, 4)) & ((v - 0.17) ** 2 * 3 + (u - 0.55) ** 2 * 0.35 > 0.012 + 0.02 * (nz(u * 6, v * 18, 1, 5) - 0.4))  # noqa: E731
    lo = lambda v, u: (v > 0.55 + 0.2 * nz(u * 4, 0 * u, 1.5, 9) + 0.1 * nz(u * 11, 0 * u, 1, 3)) & (u < 0.98 - 0.35 * nz(v * 14, 0 * v, 1, 7))  # noqa: E731
    sheet("canvasT", G_, up, (0.78, 2.0, 0.1, 0.3), "sailT", 420, 61)
    sheet("canvasT2", G_, lo, (0.78, 2.0, 0.6, 0.8), "sailT", 380, 62)
    # the corner that has come loose
    nr, nc = 30, 16
    G_ = np.zeros((nr, nc, 3))
    for i in range(nr):
        t = i / (nr - 1)
        for j in range(nc):
            f = j / (nc - 1)
            top = Pt(11, lerp(2.35, 1.72, f), 0.74 - 0.06 * f, 0.08)
            G_[i, j] = top + V(0.12 * t + 0.2 * t * f, 0.1 * t + 0.05 * math.sin(f * 7 + t * 3) * t, -0.95 * t + 0.18 * t * f * math.sin(t * 2))
            G_[i, j] = lerp(G_[i, j], G_[i, j] * V(1, 1, 1) + V(0.10, 0.03, 0) * math.sin(t * 6), 0.8)
    sheet("canvasT3", G_, lambda v, u: v < 1 - 0.45 * nz(u * 5, 0 * u, 1.3, 11) - 0.3 * np.abs(u - 0.4), (0.65, 0.95, 0.3, 0.1), "ragT", 220, 63)


def canvas_side(Pt, face):
    """From the arm over his left shoulder the canvas hangs down like a shroud."""
    nr, nc = 64, 60
    th = np.linspace(0, 1, nc)
    P = np.zeros((nr, nc, 3), np.float32)
    out = face if face[1] > 0 else -face
    for i in range(nr):
        t = i / (nr - 1)
        for j in range(nc):
            top = Pt(99, lerp(0.62, 2.42, th[j]), -0.02, 0)
            P[i, j] = top + V(0, 0, 0.05) + out * (0.105 + 0.03 * t) + V(0.02 * math.sin(j * 1.05) * t, 0, -1.55 * t) + out * 0.075 * t * math.sin(j * 0.75 + 1.2 * math.sin(j * 0.2))
    keep = lambda v, u: (v < 0.98 - 0.42 * nz(u * 6, 0 * u, 1.2, 21) - 0.22 * nz(u * 17, 0 * u, 1, 22) - 0.25 * ss(0.65, 1.0, u)) & ~((np.abs(u - 0.42 - 0.03 * np.sin(v * 11)) < 0.035 * ss(0.15, 1, v)) & (v > 0.15)) & ((u - 0.72) ** 2 * 1.3 + (v - 0.34) ** 2 > 0.006 + 0.012 * (nz(u * 14, v * 14, 1, 23) - 0.4))  # noqa: E731
    sheet("canvasL", P, keep, (1.8, 1.55, 0.05, 0.55), "ragL", 900, 64)


def canvas_right(Pt, face):
    out = face if face[1] > 0 else -face
    nr, nc = 36, 22
    P = np.zeros((nr, nc, 3), np.float32)
    for i in range(nr):
        t = i / (nr - 1)
        for j in range(nc):
            f = j / (nc - 1)
            P[i, j] = Pt(283, lerp(0.5, 1.12, f), 0.02, 0) + V(0, 0, 0.04) + out * (0.1 + 0.05 * t * math.sin(j * 0.9)) + V(0.03 * math.sin(j * 1.3) * t, 0, -1.05 * t)
    sheet("canvasR", P, lambda v, u: v < 1 - 0.5 * nz(u * 5, 0 * u, 1.3, 31) - 0.4 * np.abs(u - 0.6), (0.6, 1.0, 0.7, 0.2), "ragR", 260, 65)


# ------------------------------------------------------------------ breast, hood, crown

def trunk_field():
    s = Sdf()
    s.chain([(0, 0.06, 2.42), (0, 0.07, 2.7), (0, 0.06, 3.1), (0, 0.03, 3.5), (0, 0.0, 3.86)], [0.31, 0.27, 0.32, 0.37, 0.27], k=0.1, squash=((0, 1, 0), 0.9))
    s.cone((-0.55, 0.05, 3.83), (0.55, 0.05, 3.83), 0.17, 0.17, k=0.12)
    return s


def bodice():
    """Sacking drawn tight over the ribs, torn open over the breast; behind the staves of the breast there is nothing but a little light."""
    base = trunk_field()
    s = Sdf()
    wr = lambda P: 0.012 * np.sin(C.angle(P) * 17 + 5 * noise(P, 3, 2)) * ss(3.5, 2.6, P[..., 2]) + 0.014 * (np.abs(noise(P * V(1, 1, 0.5), 9, 4) - 0.5) * 2 - 0.4)  # noqa: E731
    s.fn(lambda P: np.maximum(base.eval(P) + wr(P), -(base.eval(P) + wr(P) + 0.035)), (-0.75, -0.42, 2.3), (0.75, 0.45, 4.02), k=0.004)

    def mouth(P):
        x, z = P[..., 0] - 0.02 * np.sin(P[..., 2] * 9), P[..., 2]
        w = 0.145 * np.sqrt(np.clip(1 - ((z - 3.33) / 0.27) ** 2, 0, 1)) + 0.05 * (noise(P * V(1, 1, 0.5), 15, 7) - 0.5) - 0.02
        return np.where(P[..., 1] < 0, w - np.abs(x), -0.2)
    s.clip(mouth, 0.012)

    def paint(P, N, c):
        f = weather(0, 1.3, 4, 0.4)(P, N, np.clip(-wr(P) / 0.012, -1, 1))
        inside = base.eval(P) < -0.026
        warm = np.exp(-np.linalg.norm(P - B.HEART, axis=1) / 0.2)
        f = mix(f, np.array([0.12, 0.09, 0.07]), inside * 0.9)
        return f + warm[:, None] * inside[:, None] * np.array([0.5, 0.25, 0.08])
    P, q = s.mesh(0.0165)
    ob = S.to_object("bodice", P, q, mat("sacks"))
    S.set_colour(ob.data, np.clip(paint(P, s.normal(P), None), 0, 1))
    round_uv(ob, V(0, 0.05, 0), 0.4)
    tag(ob, "bodice", 1700)
    # the hollow: dark, warm where the light is
    s = Sdf()
    s.ell((0, 0.06, 3.3), (0.27, 0.27, 0.46), k=0.02)

    def hollow(P, N, c):
        d = np.linalg.norm((P - B.HEART) * V(1, 0.8, 0.8), axis=1)
        k = np.exp(-(d / 0.075) ** 1.3) * (0.5 + 0.8 * noise(P * V(1, 1, 0.3), 26, 3))
        return rgb("#040302") + (CANDLE * V(1, 0.6, 0.3))[None] * k[:, None] * 0.11
    P, q = s.mesh(0.03)
    ob = S.to_object("hollow", P, q[:, ::-1], mat("glow_soft"), np.clip(hollow(P, None, None), 0, 1), P[:, :2])
    tag(ob, "chest", 260)
    # the staves of his breast: ribs of ash, some broken; a spine of straw rope
    g = np.random.default_rng(3)
    it = []
    for i in range(7):
        z = 3.0 + i * 0.105
        for sx in (-1, 1):
            r = 0.3 + 0.035 * math.sin(math.pi * (i + 1) / 8)
            stop = (0.02, 0.03, 0.1, 0.04, 0.02, 0.07, 0.03)[i] + (0.09 if (i, sx) in ((2, 1), (4, -1)) else 0)
            pts = []
            for a in np.linspace(1.35, 0, 6):
                pts.append(V(sx * max(math.sin(a) * r * 0.9, 0) + sx * stop * (1 - a / 1.35), 0.02 - math.cos(a) * (r - 0.02), z - 0.07 * math.cos(a) + g.normal(0, 0.004)))
            it.append((pts, [0.016, 0.02, 0.02, 0.018, 0.014, 0.006], WOOD_D * 1.6, rgb("#8d8068") * 0.8))
    tag(S.spikes("ribs", it, mat("root"), 5, 1), "chest", 560)
    core = [V(0, -0.30, 2.93), V(0.012, -0.315, 3.2), V(-0.008, -0.31, 3.5), V(0, -0.29, 3.74)]
    tag(S.spikes("breastbone", [(core, [0.024, 0.02, 0.019, 0.024], WOOD_D * 1.4, WOOD * 0.8)], mat("root"), 5, 2), "chest")
    # where the last sheaf should be: the band that held it, a few ears, a breath of light
    s = S.eyes("heart", [(B.HEART, 0.034, CANDLE * V(1, 0.8, 0.6)), (B.HEART + V(0.0, -0.004, 0.042), 0.02, CANDLE)], mat("glow"), 10)
    tag(s, "glow")
    it = []
    for i in range(16):
        a = g.uniform(0, math.tau)
        o = V(math.cos(a), math.sin(a), 0)
        c = lerp(rgb("#7d6840"), rgb("#4b3d27"), g.random())
        it.append(([B.HEART + o * 0.03 - V(0, 0, 0.17), B.HEART + o * 0.05, B.HEART + o * g.uniform(0.07, 0.13) + V(0, 0, g.uniform(0.12, 0.24))], 0.014, o, c * 0.6, c))
    tag(locks("wisps", it, m="leaf"), "chest")


HM = rot(x=3, y=5)  # he bows his head a little, and to one side
HC = V(0, -0.33, 4.47)


def Hp(x, y, z):
    return HC + HM @ V(x, y, z)


def hoodfolds(q):
    """Folds that fall from the crown and pile up on the shoulders."""
    a = np.arctan2(q[..., 0], -q[..., 1])
    d = 0.5 + 0.5 * np.sin(a * 8 + 2.5 * np.sin(a * 3) + 2.2 * q[..., 2])
    e = 0.5 + 0.5 * np.sin(q[..., 2] * 27 + 5 * np.abs(np.sin(a * 0.5 + 0.4)) + 2 * np.sin(a * 2))
    return (0.05 * (d ** 2 - 0.4)) * ss(0.28, 0.0, q[..., 2]) * ss(-0.42, -0.2, q[..., 2]) * ss(0.8, 1.5, np.abs(a)) + 0.034 * (e ** 2 - 0.4) * ss(-0.2, -0.36, q[..., 2]) * ss(0.35, 1.0, np.abs(a))


def round_uv(ob, c, r):
    """The picture wrapped round an upright axis; the seam behind."""
    me = ob.data
    P = S.verts(ob) - c
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    a = np.arctan2(P[:, 0], -P[:, 1])[li].reshape(-1, 4)
    a = a - np.round((a - a[:, :1]) / math.tau) * math.tau
    uv = np.stack([a.ravel() * r / 4, P[li, 2] / 4], 1).astype(np.float32)
    lay = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    lay.data.foreach_set("uv", uv.ravel())


def hood():
    f = Sdf()  # what the cloth lies on
    f.ell(Hp(0, 0.03, 0.05), (0.33, 0.37, 0.4), HM, k=0.05)
    f.cone(Hp(0, 0.12, 0.2), Hp(0.03, 0.4, 0.18), 0.27, 0.12, k=0.12)
    f.cone(Hp(0.03, 0.4, 0.18), Hp(0.06, 0.56, -0.02), 0.12, 0.045, k=0.1)
    f.cone(Hp(0, 0.06, -0.2), (0, -0.03, 3.98), 0.3, 0.36, k=0.12)
    f.cone((-0.3, -0.03, 3.95), (0.3, -0.03, 3.95), 0.2, 0.2, k=0.15)
    wr = lambda P: hoodfolds((P - HC) @ HM) + 0.022 * np.sin(((P - HC) @ HM)[..., 2] * 24 + 9 * np.abs(((P - HC) @ HM)[..., 0]) + 5 * noise(P, 3, 6)) * ss(0.25, -0.25, ((P - HC) @ HM)[..., 2]) + 0.018 * (np.abs(noise(P * V(1, 0.5, 1), 7, 4) - 0.5) * 2 - 0.4)  # noqa: E731
    s = Sdf()
    s.fn(lambda P: np.maximum(f.eval(P) + wr(P), -(f.eval(P) + wr(P) + 0.034)), (-0.65, -0.85, 3.66), (0.65, 0.5, 5.02), k=0.004)

    def face(P):
        """The opening: high and pointed, its lower lip loose."""
        q = (P - HC) @ HM
        x, z = q[..., 0], q[..., 2]
        t = np.clip((z + 0.36) / 0.68, 0, 1)
        w = 0.245 * np.sqrt(np.clip(np.sin(math.pi * t ** 0.85), 0, 1)) * (1 - 0.25 * t) + 0.018 * (noise(P, 11, 3) - 0.5)
        w = np.where((z < -0.36) | (z > 0.32), -0.1, w)
        return np.where(q[..., 1] < 0.02, w - np.abs(x), -0.3)
    s.clip(face, 0.02)
    # the hem of the opening, rolled
    rim = []
    for a in np.linspace(0, 1, 15):
        z = -0.36 + 0.68 * a
        w = 0.245 * math.sqrt(max(math.sin(math.pi * a ** 0.85), 0)) * (1 - 0.25 * a)
        rim.append((w, z))
    ring = [(w, z) for w, z in rim] + [(-w, z) for w, z in rim[::-1]]
    pts = [S.hit(f, Hp(x * 1.05, 0.05, z), HM @ V(0, -1, 0), 0.7) for x, z in ring]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s.cone(a, b, 0.027, 0.027, k=0.02)
    s.clip(lambda P: 3.74 + 0.1 * noise(P * V(1, 1, 0), 7, 3) + 0.05 * noise(P * V(1, 1, 0), 21, 3) - P[..., 2])
    P, q = s.mesh(0.0155)
    N = s.normal(P)
    c = weather(0, 1.3, 8, 0.5)(P, N, np.clip(-wr(P) / 0.016, -1, 1))
    inside = f.eval(P) < -0.026 + 0 * P[:, 0]
    loc = (P - HC) @ HM
    c = mix(c, np.array([0.05, 0.045, 0.04]), inside * ss(-0.36, -0.22, loc[:, 1] * 1.0))
    c = mix(c, c * 0.35, inside * 0.8)
    ob = S.to_object("hood", P, q, mat("sacks"), np.clip(c, 0, 1))
    round_uv(ob, HC, 0.4)
    tag(ob, "hood", 1900)
    # inside: dark, and what may once have been a face, or only the way the dark lies
    d = Sdf()
    d.ell(Hp(0, 0.05, 0.02), (0.27, 0.27, 0.34), HM, k=0.03, col=rgb("#070605"))
    d.ell(Hp(0, -0.12, 0.0), (0.155, 0.13, 0.225), HM, k=0.05, col=rgb("#16130f"))
    d.cone(Hp(-0.13, -0.215, 0.09), Hp(0.0, -0.245, 0.07), 0.032, 0.03, k=0.04, col=rgb("#1b1712"))  # brows, drawn together in grief
    d.cone(Hp(0.13, -0.215, 0.09), Hp(0.0, -0.245, 0.07), 0.032, 0.03, k=0.04, col=rgb("#1b1712"))
    d.cone(Hp(0, -0.245, 0.05), Hp(0.004, -0.272, -0.055), 0.013, 0.017, k=0.03, col=rgb("#1b1712"))
    d.ell(Hp(0.095, -0.2, -0.045), (0.042, 0.04, 0.03), HM, k=0.04, col=rgb("#1b1712"), sym=False)
    d.ell(Hp(-0.095, -0.2, -0.045), (0.042, 0.04, 0.03), HM, k=0.04, col=rgb("#1b1712"))
    for sx in (-1, 1):
        d.ell(Hp(sx * 0.075, -0.25, 0.022), (0.047, 0.045, 0.032), HM @ rot(y=sx * 14), k=0.02, mode="-")
        d.cone(Hp(sx * 0.12, -0.2, -0.09), Hp(sx * 0.075, -0.2, -0.17), 0.028, 0.03, k=0.03, mode="-")
    d.cone(Hp(-0.06, -0.245, -0.13), Hp(0.065, -0.245, -0.137), 0.012, 0.012, k=0.015, mode="-")

    def dark(P, N, c):
        q = (P - HC) @ HM
        c = c * (0.55 + 0.7 * fbm(P, 16, 4))[:, None]
        stitch = np.maximum((np.abs(np.mod(q[:, 0] / 0.027, 1) - 0.5) < 0.16) * (np.abs(q[:, 2] + 0.134) < 0.026) * (np.abs(q[:, 0]) < 0.075) * (q[:, 1] < -0.1), 0)
        c = mix(c, rgb("#0a0806"), stitch * 0.8)
        e = np.minimum(np.linalg.norm(P - EYES[0], axis=1), np.linalg.norm(P - EYES[1], axis=1))
        return c + (CANDLE * 0.1)[None] * np.exp(-e / 0.05)[:, None]
    tag(S.body("face", d, mat("dark"), 0.0105, 30000, dark, uv=6, ao=0.8), "head", 620)
    eyes = tag(S.eyes("eyes", [(EYES[0], 0.024, EYE), (EYES[1], 0.0225, EYE * 0.9)], mat("glow"), 12), "eyes")
    P = S.verts(eyes)  # narrow, their outer corners sinking
    for k, c in enumerate(EYES):
        m = np.linalg.norm(P - c, axis=1) < 0.05
        M = HM @ rot(y=(24, -24)[k])
        P[m] = c + ((P[m] - c) @ M * V(1.12, 0.8, 0.62)) @ M.T
    eyes.data.vertices.foreach_set("co", P.astype(np.float32).ravel())


EYES = [Hp(0.076, -0.236, 0.024), Hp(-0.076, -0.236, 0.02)]


def coil(out, at, r, n, thick, col, squash=1.0):
    """Twine wound n times round something; at(f) = (centre, one side, other side) along it."""
    m = n * 9
    pts = []
    for i in range(m + 1):
        c, a, b = at(i / m)
        w = math.tau * i / 9
        pts.append(c + (a * math.cos(w) + b * math.sin(w) * squash) * r)
    out.append((pts, [thick] * (m + 1), col * 0.8, col * 1.15))


def rope(name, runs, part, sides=5, ring=0.12):
    """Laid rope of three strands (detailed) over a plain tube (light)."""
    hi, lo = [], []
    for pts, r, col in runs:
        q = S.spline([tuple(p) for p in pts], 6)
        at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        L = at[-1]
        n = max(8, int(L / (r * 0.8)))
        s = np.linspace(0, L, n)
        M = np.stack([np.interp(s, at, q[:, k]) for k in range(3)], 1)
        T = nrm(np.gradient(M, axis=0))
        u = nrm(np.cross(T, V(0.3, 0.25, 0.92)))
        w = np.cross(T, u)
        for j in range(3):
            a = s / (r * 6.5) * math.tau + j * math.tau / 3
            hi.append(([M[i] + (u[i] * math.cos(a[i]) + w[i] * math.sin(a[i])) * r * 0.5 for i in range(n)], [r * 0.58] * n, col * 0.75, col * 1.1))
        m = max(3, int(L / ring) + 1)
        s = np.linspace(0, L, m)
        lo.append(([V(*(np.interp(x, at, q[:, k]) for k in range(3))) for x in s], [r * 1.02] * m, col, col))
    h = S.spikes(name, hi, mat("cloth"), 7, 1)
    tag(h, part, low=S.spikes(name + "_low", lo, mat("cloth"), sides, 1))


def crown():
    """Nine sickles in a ring of iron and straw rope, all bent the same way."""
    g = np.random.default_rng(9)
    M = HM @ rot(x=-10, y=4)
    c = Hp(0, 0.03, 0.27)
    q = lambda a, r, z: c + M @ V(math.sin(a) * r, -math.cos(a) * r * 1.08, z)  # noqa: E731
    s = Sdf()
    for z, r in ((0.0, 0.028), (0.05, 0.024)):
        for i in range(36):
            s.cone(q(i * math.tau / 36, 0.335, z + 0.01 * math.sin(i)), q((i + 1) * math.tau / 36, 0.335, z + 0.01 * math.sin(i + 1)), r, r, k=0.01, col=IRON)
    tag(S.body("band", s, mat("old_iron"), 0.012, 16000, iron, uv=3), "crown", 420)
    grips, twine = [], []
    for i in range(9):
        a = (i + 0.0) * math.tau / 9 + g.normal(0, 0.05)
        L = (0.66, 0.5, 0.6, 0.44, 0.62, 0.7, 0.5, 0.58, 0.56)[i]
        if i == 3:
            L = 0.36
        t = M @ V(math.cos(a), math.sin(a) * 1.08, 0)
        o = nrm(M @ V(math.sin(a), -math.cos(a), 0.0))
        u = M @ V(0, 0, 1)
        b = q(a, 0.36, 0.02)
        lean = g.uniform(0.1, 0.24)
        p = lambda x, z: b + (t * x + u * z + o * (lean * z + 0.18 * z * z)) * L  # noqa: E731,B023
        if i == 3:  # broken off
            back, edge = [p(0.05, 0), p(0.3, 0.25), p(0.46, 0.6), p(0.44, 0.78)], [p(-0.06, 0.03), p(0.13, 0.27), p(0.28, 0.56), p(0.3, 0.72)]
        else:
            back, edge = [p(0.04, 0), p(0.27, 0.22), p(0.38, 0.58), p(0.27, 0.95), p(-0.06, 1.2)], [p(-0.05, 0.03), p(0.13, 0.26), p(0.235, 0.57), p(0.165, 0.86), p(-0.07, 1.195)]
        plate_blade("sickle%d" % i, back, edge, o, 0.0125, 40 + i, "crown", 84, span=7, chips=0.1, across=6, bright=1.05)
        hd = b - u * g.uniform(0.09, 0.15) - t * 0.03
        grips.append(([hd - u * 0.012, hd, lerp(hd, b, 0.45), b + u * 0.05], [0.014, 0.024, 0.018, 0.024], WOOD_L * 0.55, WOOD * 0.6))
        coil(twine, (lambda o_, t_, u_, b_: lambda f: (b_ + u_ * (0.035 - 0.07 * f), o_, t_))(o, t, u, b), 0.036, 4, 0.0085, ROPE * 0.55)
    tag(S.spikes("handles", grips, mat("wood"), 7, 2), "crown", 420)
    tag(S.spikes("twine", twine, mat("cloth"), 5, 1), "crown", 420)


# ------------------------------------------------------------------ the chain of office, belt, ropes

def key_(s, p, d, n, L, col):
    """A big iron key hanging from p along d, flat side n."""
    d, n = nrm(V(*d)), nrm(V(*n))
    x = np.cross(d, n)
    r = L * 0.17
    c = p + d * r
    for i in range(12):
        a, b = i * math.tau / 12, (i + 1) * math.tau / 12
        s.cone(c + (x * math.cos(a) + d * math.sin(a)) * r, c + (x * math.cos(b) + d * math.sin(b)) * r, L * 0.042, k=0.004, col=col)
    s.cone(p + d * r * 2, p + d * L, L * 0.045, L * 0.04, k=0.006, col=col)
    s.ell(p + d * r * 2.2, L * 0.075, k=0.006, col=col)
    for u, w in ((0.98, 0.21), (0.84, 0.15)):
        s.cone(p + d * L * u, p + d * L * u + x * L * w, L * 0.04, k=0.004, col=col)
    s.cone(p + d * L * 0.98 + x * L * 0.21, p + d * L * 0.88 + x * L * 0.21, L * 0.035, k=0.004, col=col)


def office(cloth):
    """Tally sticks and links from shoulder to shoulder, keys and the seal at the lowest point."""
    g = np.random.default_rng(6)
    ln = S.spline([(0.56, 0.02, 4.06), (0.5, -0.24, 3.86), (0.38, -0.4, 3.5), (0.22, -0.42, 3.12), (0.0, -0.42, 2.96), (-0.22, -0.42, 3.12), (-0.38, -0.4, 3.5), (-0.5, -0.24, 3.86), (-0.56, 0.02, 4.06)], 16)
    ln = np.array([_out(cloth, p) for p in ln])
    for _ in range(3):
        ln[1:-1] = (ln[:-2] + 2 * ln[1:-1] + ln[2:]) / 4
    at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ln, axis=0), axis=1))]
    pt = lambda s: V(*(np.interp(s, at, ln[:, k]) for k in range(3)))  # noqa: E731
    s, ir = Sdf(), Sdf()
    n = 19
    for i in range(n):
        u = (i + 0.5) / n * at[-1]
        p, d = pt(u), nrm(pt(u + 0.03) - pt(u - 0.03))
        o = nrm(V(p[0] * 0.5, -1, 0.2))
        o = nrm(o - d * (o @ d))
        if i % 2 == 1:  # a tally stick, split and notched, strung lengthwise
            x = np.cross(d, o)
            L, w = at[-1] / n * g.uniform(0.62, 0.7), g.uniform(0.024, 0.031)
            M = np.stack([d, x, o], 1) @ rot(z=g.uniform(-7, 7))
            c = lerp(rgb("#857a62"), rgb("#574e3e"), g.random())
            s.box(p + o * 0.032, (L, w, 0.015), M, round=0.006, k=0.003, col=c)
            for k in range(int(g.integers(3, 7))):
                s.box(p + o * 0.045 + M @ V(-L * 0.62 + k * 0.034, w, 0), (0.007, 0.013, 0.03), M @ rot(z=45), round=0.001, k=0.002, mode="-")
        else:
            for dd in (-0.052, 0.0, 0.052):
                c = p + d * dd + o * 0.03
                a = np.cross(d, o) if abs(dd) > 0.01 else o
                for k in range(8):
                    f0, f1 = k * math.tau / 8, (k + 1) * math.tau / 8
                    ir.cone(c + d * math.cos(f0) * 0.04 + a * math.sin(f0) * 0.026, c + d * math.cos(f1) * 0.04 + a * math.sin(f1) * 0.026, 0.0115, k=0.003, col=IRON)

    def tally(P, N, c):
        n_ = noise(P * V(0.3, 1, 1), 60, 4)
        return c * (0.5 + 0.8 * n_)[:, None] * (0.7 + 0.5 * fbm(P, 8, 4))[:, None]
    tag(S.body("tallies", s, mat("bone"), 0.0085, 30000, tally, uv=4, width=0.004), "chest", 600)
    tag(S.body("links", ir, mat("old_iron"), 0.0085, 30000, iron, uv=4), "chest", 640)
    # what hangs from it
    s = Sdf()
    a = pt(at[-1] / 2) + V(0, -0.035, -0.03)
    M = rot(x=4)
    s.ell(a - V(0, 0, 0.1), (0.105, 0.022, 0.105), M, k=0.004, col=IRON * 1.1)  # the seal: a sheaf with a band
    s.ell(a + V(0, -0.02, -0.1), (0.084, 0.012, 0.084), M, k=0.004, mode="-")
    for x in (-0.045, -0.022, 0, 0.022, 0.045):
        s.cone(a + V(x * 0.4, -0.017, -0.155), a + V(x * 1.15, -0.017, -0.045), 0.008, 0.011, k=0.004, col=IRON * 1.6)
    s.cone(a + V(-0.032, -0.024, -0.112), a + V(0.032, -0.024, -0.112), 0.009, k=0.003, col=IRON * 1.7)
    for x, L, t in ((-0.1, 0.34, -0.1), (-0.035, 0.46, -0.03), (0.04, 0.38, 0.06), (0.105, 0.3, 0.14)):
        s.cone(a + V(x * 0.6, -0.0, -0.17), a + V(x, 0.0, -0.24), 0.007, k=0.002, col=IRON)
        key_(s, a + V(x, 0.0, -0.225), (t, -0.02, -1), (0.35 * (1 if x > 0 else -1), -1, 0), L, IRON * (0.9 + x))
    tag(S.body("keys", s, mat("old_iron"), 0.0072, 40000, iron, uv=4), "office", 850)


def _out(skin, p):
    """In front of whatever cloth lies there."""
    c = V(0, 0.05, p[2] - 0.04)
    d = nrm(V(p[0], p[1] - 0.05, 0.08))
    a, _, _, _ = skin.t.ray_cast(Vector(c + d * 1.3), Vector(-d))
    far = np.linalg.norm(p - c)
    if a is None:
        return p
    f = float((V(*a) - c) @ d)
    return c + d * max(far, f + 0.035) if f < far + 0.25 else p


def girdle(cloth, chest):
    """Straw rope round the waist, and the ropes by which the sail is tied to him, crossed over the breast."""
    runs = []
    for z, t, r in ((2.69, 0.035, 0.03), (2.615, -0.03, 0.033), (2.55, 0.025, 0.028)):
        pts = []
        for a in np.linspace(0, math.tau, 25):
            d = V(math.sin(a), -math.cos(a), 0)
            h, _ = cloth.hit(V(0, 0.07, z + t * math.sin(a + z * 9)) + d * 1.4, -d)
            pts.append(h + d * r * 0.6)
        pts[-1] = pts[0]
        runs.append((pts, r, ROPE * 0.5))
    k = pts[1] + V(0.03, -0.035, 0.05)
    knot = [k + V(math.cos(w) * 0.05, -0.02 - 0.03 * math.sin(2 * w), math.sin(w) * 0.055) for w in np.linspace(0, math.tau, 13)]
    runs.append((knot, 0.028, ROPE * 0.5))
    ends = []
    for dx, L in ((-0.07, 0.95), (0.06, 0.7)):
        q = [k]
        for t in (0.3, 0.65, 1.0):
            q.append(k + V(dx * (1 + t), -0.05 - 0.3 * t * L, -L * t))
        runs.append((q, 0.024, ROPE * 0.5))
        for i in range(9):  # unravelled
            a = i * 2.4
            ends.append(([q[-1] + V(0, 0, 0.03), q[-1] + V(math.cos(a) * 0.03, math.sin(a) * 0.03, -0.05), q[-1] + V(math.cos(a) * 0.05, math.sin(a) * 0.045, -0.15)], [0.008, 0.007, 0.002], ROPE * 0.4, ROPE * 0.6))
    rope("girdle", runs, "belt")
    tag(S.spikes("fray", ends, mat("cloth"), 3, 1), "belt")
    runs = []
    for sx in (-1, 1):  # over the shoulders and under the arms
        pts = [V(*p) for p in ((sx * 0.12, 0.62, 3.95), (sx * 0.3, 0.3, 4.12), (sx * 0.34, -0.1, 4.05), (sx * 0.31, -0.4, 3.75), (sx * 0.33, -0.42, 3.45), (sx * 0.4, -0.2, 3.2), (sx * 0.4, 0.15, 3.15), (sx * 0.14, 0.6, 3.5))]
        fine = S.spline(pts, 5)
        out = []
        for i, p in enumerate(fine):
            if 3 < i < len(fine) - 4:
                c = V(p[0] * 0.3, 0.05, min(p[2], 3.75))
                d = nrm(p - c)
                hits = [sk.t.ray_cast(Vector(c + d * 1.2), Vector(-d))[0] for sk in chest]
                f = max([float((V(*h) - c) @ d) for h in hits if h is not None and np.linalg.norm(V(*h) - c) < 0.85] + [0.0])
                p = c + d * (f + 0.02) if f > 0 else p
            out.append(p)
        out = np.array(out)
        for _ in range(4):
            out[1:-1] = (out[:-2] + 2 * out[1:-1] + out[2:]) / 4
        runs.append((list(out[::3]), 0.027, ROPE * 0.45))
    rope("bonds", runs, "mantle")


# ------------------------------------------------------------------ pages, roots, straw

def leaves(cloth, part, spots, seed, name, size=(0.2, 0.29)):
    """Pages of the ledger sewn on by their upper edge, curling."""
    g = np.random.default_rng(seed)
    Vt, Fc, Uv, base = [], [], [], 0
    nr, nc = 6, 4
    for c, d in spots:
        p, n = cloth.hit(c, d)
        n = n if n @ V(*d) < 0 else -n
        if np.linalg.norm(p - c) > 2.2:
            continue
        up = UP - n * (UP @ n)
        up = nrm(up) if np.linalg.norm(up) > 0.15 else nrm(V(0, -1, 0.2) - n * (V(0, -1, 0.2) @ n))
        sd = np.cross(up, n)
        a = g.normal(0, 0.24)
        up, sd = up * math.cos(a) + sd * math.sin(a), sd * math.cos(a) - up * math.sin(a)
        k = g.uniform(0.75, 1.2)
        W, L = size[0] * k, size[1] * k * g.uniform(0.75, 1.1)
        curl, lift, twist = g.uniform(0.15, 1.25), g.uniform(0.03, 0.1), g.normal(0, 0.4)
        q = int(g.integers(8))
        torn = g.uniform(0, 0.35)
        P = np.zeros((nr, nc, 3))
        for i in range(nr):
            t = i / (nr - 1)
            for j in range(nc):
                f = j / (nc - 1) - 0.5
                s = t * (1 - torn * max(0, f * 2) * (1 if q % 2 else -1) * (1 if t == 1 else 0))
                bend = curl * s * s
                P[i, j] = p + n * (0.012 + lift * s + 0.32 * L * math.sin(bend) * s + twist * f * s * 0.09 + 0.012 * math.cos(f * 6)) + sd * f * W - up * L * s * (1 - 0.3 * bend * bend * 0.6)
        u, v = np.meshgrid(np.linspace(0.02, 0.98, nc), np.linspace(0.98, 0.02, nr))
        Uv.append(np.stack([(q % 4 + u) / 4, 1 - (q // 4 + 1 - v) / 2], -1).reshape(-1, 2))
        Vt.append(P.reshape(-1, 3))
        F, _ = grid_quads(nr, nc, False)
        Fc.append(F + base)
        base += nr * nc
    P, F, uv = np.concatenate(Vt).astype(np.float32), np.concatenate(Fc), np.concatenate(Uv)
    tone = np.repeat(g.uniform(0.45, 0.82, len(Vt)), nr * nc) * (0.8 + 0.4 * noise(P, 7, seed))
    dirt = ss(0.7, 0.05, P[:, 2]) * 0.6
    ob = S.to_object(name, P, F, mat("ledger"), np.clip(tone[:, None] * (1 - dirt[:, None] * np.array([0.8, 0.9, 1.0])), 0, 1), uv)
    ob["thin"] = 1
    return tag(ob, part, len(F) * 2)


def low_pages(ob):
    """Every page as 3 x 2 quads."""
    P = S.verts(ob).reshape(-1, 6, 4, 3)[:, [0, 2, 3, 5]][:, :, [0, 1, 3]] if False else S.verts(ob).reshape(-1, 6, 4, 3)[:, [0, 2, 4, 5]][:, :, [0, 3]]
    n = len(P)
    F, _ = grid_quads(4, 2, False)
    F = (F[None] + (np.arange(n) * 8)[:, None, None]).reshape(-1, 4)
    return S.to_object(ob.name + "_lo", P.reshape(-1, 3), F, ob.data.materials[0])


def undergrowth(robe_, cloth):
    """What holds him up: two bundles of roots like legs, and roots that creep out from under the hem."""
    g = np.random.default_rng(21)
    cols = [TWIG_D * 1.4, TWIG * 0.75, WOOD_D * 1.6, TWIG_L * 0.55]
    for sd, sx in (("L", 1), ("R", -1)):
        q = B.LEGS[sd]
        s = Sdf()
        strand(s, [q[0], lerp(q[0], q[1], 0.5), q[1]], [0.15, 0.145, 0.12], 6, 1.8, g, cols, 0.7)
        strand(s, [q[1], lerp(q[1], q[2], 0.5), q[2]], [0.125, 0.11, 0.115], 7, 2.6, g, cols, 0.7)
        s.ell(q[2] - V(0, 0, 0.05), (0.13, 0.15, 0.12), k=0.05, col=cols[0])
        for i, a in enumerate((-58, -24, 8, 40, 82, 165, -140)):  # toes
            a = math.radians(a * sx + 6)
            d = V(math.sin(a), -math.cos(a), 0)
            L = (0.42, 0.6, 0.66, 0.55, 0.4, 0.3, 0.3)[i] * g.uniform(0.85, 1.15)
            c = q[2] * V(1, 1, 0)
            w = np.cross(d, UP) * g.uniform(-0.08, 0.08)
            s.chain([c + V(0, 0, 0.2), c + d * L * 0.4 + V(0, 0, 0.125), c + d * L * 0.75 + w + V(0, 0, 0.045), c + d * L + w * 2.2 + V(0, 0, 0.012)], [0.07, 0.058, 0.04, 0.012], n=4, k=0.03, col=cols[i % 4])
        s.disp(lambda P: (fbm(P, 18, 4) - 0.5) * 0.022)
        s.clip(lambda P: -0.02 - P[..., 2])
        tag(S.body("leg" + sd, s, mat("root"), 0.0155, 40000, twiggy(0.35, 7), uv=3, width=0.012), "leg" + sd, 850)
    it = []
    th = [g.uniform(-math.pi, math.pi) for _ in range(46)]
    for i, a in enumerate(th):
        d = V(math.sin(a), -math.cos(a), 0)
        near = robe_[(robe_[:, 2] < 0.3) & (np.abs(np.arctan2(robe_[:, 0], -(robe_[:, 1] - 0.1)) - a) < 0.1)]
        r = np.percentile(np.linalg.norm(near[:, :2] - np.array([0, 0.1]), axis=1), 90) if len(near) else 1.0
        o = V(0, 0.1, 0)
        big = i % 4 == 0
        L = g.uniform(0.45, 0.85) if big else g.uniform(0.15, 0.45)
        r0 = g.uniform(0.035, 0.055) if big else g.uniform(0.014, 0.028)
        side = np.cross(d, UP)
        b1, b2 = g.uniform(-0.3, 0.3, 2)
        pts = [o + d * (r - 0.5) + V(0, 0, 0.25), o + d * (r - 0.18) + V(0, 0, 0.1), o + d * (r + L * 0.35) + side * b1 * L + V(0, 0, 0.045 + r0 * 0.6), o + d * (r + L * 0.75) + side * (b1 + b2) * L + V(0, 0, r0 * 0.7), o + d * (r + L) + side * (b1 + b2 * 2.0) * L + V(0, 0, 0.0)]
        c = cols[i % 4]
        it.append((pts, [r0, r0 * 1.05, r0 * 0.85, r0 * 0.5, 0.003], c, c * 1.25))
        if big:
            f = pts[2]
            e = nrm(d + side * (0.8 if b1 < 0 else -0.8))
            it.append(([f, f + e * L * 0.3 + V(0, 0, 0.02), f + e * L * 0.55 - V(0, 0, 0.05)], [r0 * 0.6, r0 * 0.4, 0.002], c, c * 1.2))
    ob = S.spikes("roots", it, mat("root"), 5, 2)
    tag(ob, "roots", 2300)


def straws(robe_, cloth, skins):
    """Wet straw: under the hem, in the slit, from the cuffs and the collar, in the girdle."""
    g = np.random.default_rng(8)
    pal = lambda: STRAW[g.integers(len(STRAW))] * g.uniform(0.4, 0.85)  # noqa: E731
    it = []
    th = np.arctan2(robe_[:, 0], -(robe_[:, 1] - 0.1))
    for i in range(200):
        a = g.uniform(-math.pi, math.pi)
        near = robe_[(robe_[:, 2] < 0.35) & (np.abs(th - a) < 0.07)]
        if not len(near):
            continue
        d = V(math.sin(a), -math.cos(a), 0)
        r = np.percentile(np.linalg.norm(near[:, :2] - np.array([0, 0.1]), axis=1), 80) + g.uniform(-0.16, 0.02)
        L = g.uniform(0.16, 0.4)
        p = V(0, 0.1, 0) + d * r
        side = np.cross(d, UP) * g.normal(0, 0.14)
        c = pal()
        it.append(([p + V(0, 0, g.uniform(0.1, 0.22)), p + d * L * 0.5 + side + V(0, 0, 0.07), p + d * L + side * 2 + V(0, 0, 0.012)], g.uniform(0.012, 0.021), V(d[0], d[1], 1.0), c * 0.45, c))
    tag(locks("straw_hem", it, m="leaf"), "roots")
    it = []
    for i in range(125):  # an underskirt of straw in the slit
        x = g.uniform(-0.34, 0.34)
        z = g.uniform(0.5, 1.85)
        y = -0.12 - 0.2 * (1 - (x / 0.4) ** 2) - 0.09 * (1.9 - z)
        L = g.uniform(0.4, 0.75)
        c = pal() * 0.8
        it.append(([V(x, y, z), V(x * 1.12 + g.normal(0, 0.03), y - 0.05, z - L * 0.5), V(x * 1.25 + g.normal(0, 0.06), y - 0.1 + g.normal(0, 0.03), max(z - L, 0.03))], g.uniform(0.018, 0.032), V(x, -1, 0.1), c * 0.45, c))
    tag(locks("straw_slit", it, m="leaf"), "robe")
    for sd in "LR":
        it = []
        q = B.ARMS[sd]
        e = lerp(q[1], q[2], 0.72)
        d = nrm(q[2] - q[1])
        M = frame(d)
        for i in range(56):
            a = g.uniform(0, math.tau)
            o = M @ V(math.cos(a), math.sin(a), 0)
            L = g.uniform(0.16, 0.42)
            c = pal()
            it.append(([e + o * 0.07 + d * g.uniform(-0.05, 0.1), e + o * 0.12 + d * L * 0.6 - V(0, 0, 0.02), e + o * 0.16 + d * L - V(0, 0, g.uniform(0.05, 0.22))], g.uniform(0.014, 0.024), o, c * 0.5, c))
        tag(locks("straw_cuff" + sd, it, m="leaf"), "arm" + sd)
    it = []
    for i in range(84):  # out of the collar and the breast
        a = g.uniform(-2.4, 2.4)
        d = V(math.sin(a), -math.cos(a), 0)
        L = g.uniform(0.12, 0.34)
        p = V(d[0] * 0.3, -0.05 + d[1] * 0.28, 3.88)
        c = pal()
        it.append(([p, p + d * 0.16 + V(0, 0, 0.03), p + d * (0.18 + L * 0.5) - V(0, 0, L * 0.8) + V(g.normal(0, 0.05), 0, 0)], g.uniform(0.008, 0.015), V(d[0], d[1], 0.8), c * 0.5, c))
    for i in range(46):  # stuck in the girdle
        a = g.uniform(-math.pi, math.pi)
        d = V(math.sin(a), -math.cos(a), 0)
        p = V(d[0] * 0.38, 0.07 + d[1] * 0.33, 2.6)
        L = g.uniform(0.15, 0.36)
        c = pal()
        it.append(([p, p + d * 0.12 - V(0, 0, L * 0.4), p + d * 0.2 - V(0, 0, L)], g.uniform(0.014, 0.024), d, c * 0.5, c))
    tag(locks("straw_breast", it, m="leaf"), "mantle")


# ------------------------------------------------------------------ all together

def reeve():
    OUT.clear(), LOW.clear()
    g = np.random.default_rng(2)
    Q, F, uv = robe()
    ob = cloth_object("robe", Q, F, uv, "sacks", weather(1.0, 1.5, 1), 1)
    ring_uv(ob)
    tag(ob, "robe", 7700)
    skin = PF.Skin(ob)
    M, MF, muv = mantle()
    mo = tag(cloth_object("mantle", M, MF, muv, "sacks", weather(0, 1.3, 5, 0.9), 1), "mantle", 3000)
    shoulder = PF.Skin(mo)
    for sd in "LR":
        P, SF, suv = sleeve(sd)
        o = cloth_object("sleeve" + sd, P, SF, suv, "sacks", weather(0, 1.4, 9, 0.4), 1)
        ring_uv(o)
        tag(o, "sleeve" + sd, 1450)
        sl = PF.Skin(o)
        c = lerp(B.ARMS[sd][1], B.ARMS[sd][2], 0.55)
        sx = 1 if sd == "L" else -1
        leaves(sl, "sleeve" + sd, [(c + V(sx * 1.0, y, z), (-sx, 0, 0.0)) for y, z in ((-0.1, -0.12), (0.25, -0.02), (0.1, -0.35))], 50 + sx, "pages_sleeve" + sd)
    bodice()
    hood()
    crown()
    limbs()
    scythe()
    sail()
    office(shoulder)
    girdle(skin, (shoulder, PF.Skin(next(o for o in OUT if o.name == "bodice"))))
    undergrowth(Q, skin)
    straws(Q, skin, None)
    # the ledger: thick on the back and one hip, thin elsewhere, single ones trodden into the train
    spots = []
    for i in range(90):
        a = g.uniform(-2.9, -0.35) if i % 3 else g.uniform(0.4, 3.1)
        z = g.uniform(0.35, 2.35)
        d = V(math.sin(a), -math.cos(a), 0)
        spots.append((V(0, 0.1 + 0.25 * max(-math.cos(a) * -1, 0), z) + d * 3.0, -d))
    for i in range(12):
        spots.append((V(g.uniform(-0.7, 0.7), g.uniform(1.5, 2.6), 1.5), V(0, 0, -1)))
    leaves(skin, "robe", spots, 4, "pages")
    spots = []
    for i in range(20):
        a = g.uniform(0.7, math.tau - 0.7)
        d = V(math.sin(a), -math.cos(a), 0)
        spots.append((V(0, 0.0, 3.95) + d * g.uniform(0.35, 0.75) + V(0, 0, 1.0), nrm(V(*(-d * 0.25)) - UP)) if i % 2 else (V(0, 0, g.uniform(3.3, 3.75)) + d * 2.0, -d))
    leaves(shoulder, "mantle", spots, 5, "pages_mantle")
    return list(OUT)


# ------------------------------------------------------------------ the game version

def mark(ob, pid):
    a = ob.data.attributes.new("_PART", "FLOAT", "POINT")
    a.data.foreach_set("value", np.full(len(ob.data.vertices), pid, np.float32))


def bare(ob):
    me = ob.data
    for u in list(me.uv_layers)[::-1]:
        me.uv_layers.remove(u)
    for a in [a.name for a in me.color_attributes]:
        me.color_attributes.remove(me.color_attributes[a])
    me.uv_layers.new(name="UVMap")


# Baked together: only what does not touch (each group costs one walk over the whole picture)
BAKES = ({"robe", "hood", "sailT", "sailL", "sailB", "sailR", "shaft", "blade", "coulter", "share"},
         {"mantle", "canvasT", "canvasT2", "canvasL", "canvasR", "poll", "handL", "handR", "legL", "legR", "rib"},
         {"sleeveL", "sleeveR", "roots", "cross", "canvasT3", "keys"} | {"sickle%d" % i for i in range(9)},
         {"bodice", "fittings", "binding", "face", "band", "fray"},
         {"armL", "armR", "girdle", "tallies", "handles", "tie0", "tie1", "tie2"},
         {"links", "twine", "hollow", "pages", "pages_mantle", "pages_sleeveL", "pages_sleeveR", "eyes"},
         {"ribs", "bonds", "clawsL", "clawsR", "nailL", "nailR", "heart"}, {"breastbone"})


def make(size=SIZE):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = reeve()
    soft_ = [p for p in parts if "stations" in p]
    solid = [p for p in parts if p not in soft_]
    groups, note = {}, []
    for p in solid:
        n = p.name.split(".")[0]
        if p.name in LOW:
            o = LOW[p.name]
        elif "thin" in p:
            o = low_pages(p)
        else:
            o = PF._decimated(p, p.get("want", 10 ** 9))
        o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
        bare(o)
        mark(o, p["part"])
        note.append((n, G.tris(o)))
        k = "bake%d" % next(i for i, b in enumerate(BAKES) if n in b)
        groups.setdefault(k, ([], []))
        groups[k][0].append(p)
        groups[k][1].append(o)
    print("LOWS", note, sum(x for _, x in note), "locks", [(p.name, len(p.data.polygons) // 6) for p in soft_], "%.0f s" % (time.time() - t0), flush=True)
    lows = G.unwrap([S.join(k + "_lo", v[1]) for k, v in groups.items()], size)
    im = G.bake(FID, list(zip(lows, [v[0] for v in groups.values()])), size, REACH)
    m = G.baked_material(FID, im)
    m.use_backface_culling = False  # cloth is seen from both sides
    for lo in lows:
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
    soft = []
    for p in soft_:
        o = G.light_locks(p)
        mark(o, p["part"])
        soft.append(o)
    for p in solid + soft_:
        bpy.data.objects.remove(p)
    ob = S.join(FID, lows + soft)
    ob.data.validate(verbose=False)
    print("GAME %s: %d tris, %d surfaces, %.0f s" % (FID, G.tris(ob), len(ob.data.materials), time.time() - t0), np.ptp(S.verts(ob), 0).round(2), flush=True)
    G.select([ob], ob)
    bpy.ops.export_scene.gltf(filepath=os.path.join(C.OUT, FID + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", use_selection=True, export_apply=True, export_attributes=True,
                              export_vertex_color="MATERIAL", export_normals=True, export_yup=True, export_extras=False, export_cameras=False, export_lights=False)
    if hasattr(B, "rig"):
        B.rig(C.OUT)


# ------------------------------------------------------------------ pictures

VIEWS = {"a": (-32, 10), "a2": (35, 10), "f": (0, 5), "s": (90, 5), "r": (-90, 5), "b": (180, 12), "b2": (145, 22), "g": (-25, 50), "gb": (160, 50), "h": (-22, 3), "h2": (30, 12), "hg": (-15, 45), "c": (-12, 4), "hl": (28, 18), "hr": (-60, 8), "t": (-150, 25), "e": (15, 12), "bl": (-60, 6), "bs": (180, 8)}
CLOSE = {"h": ((0, -0.3, 4.6), 0.62), "h2": ((0, -0.3, 4.6), 0.62), "hg": ((0, -0.2, 4.5), 0.8), "c": ((0, -0.3, 3.35), 0.75), "hl": ((0.85, -1.0, 2.6), 0.5), "hr": ((-1.05, -0.9, 2.7), 0.6), "t": ((0, 1.6, 0.5), 1.4), "e": ((0, -0.7, 0.4), 1.0), "bl": ((-1.9, -1.6, 4.5), 1.1), "bs": ((0.3, 0.7, 4.2), 1.7)}


def render(P, folder, tag_, views, size, samples=20):
    lo, hi = P.min(0), P.max(0)
    sc, cam = C.studio(size, samples, extent=3.6, centre=(0, 0, 2.6))
    sc.view_settings.exposure = 0.9
    for v in views:
        yaw, pitch = VIEWS[v]
        path = os.path.join(folder, "%s_%s.png" % (tag_, v))
        if v in ("g", "gb"):  # the game's camera
            C.shoot(sc, cam, path, (0, 0.2, 1.8), yaw, pitch, 19, 60)
            continue
        Q = P
        if v in CLOSE:
            c, r = CLOSE[v]
            Q = V(*c) + np.array([(x, y, z) for x in (-r, r) for y in (-r, r) for z in (-r, r)], np.float32) * 0.8
        C.fit(sc, cam, np.asarray(Q, np.float32), yaw, pitch, margin=1.05 if v in CLOSE else 1.32)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)


def look(folder, views, size, again):
    os.makedirs(folder, exist_ok=True)
    if again:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(folder, "look.blend"))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        t0 = time.time()
        parts = reeve()
        for o in list(LOW.values()):
            bpy.data.objects.remove(o)
        print("LOOK", [(p.name, G.tris(p)) for p in parts], "%.0f s" % (time.time() - t0), flush=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "look.blend"), compress=False)
    P = np.concatenate([S.verts(p) for p in bpy.data.objects if p.type == "MESH"])
    print("  size", np.ptp(P, 0).round(2), "from", P.min(0).round(2), flush=True)
    render(P, folder, "look", views, size)


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(C.OUT, FID + ".gltf"))
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    mesh = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o is not mesh:
            bpy.data.objects.remove(o)
    return arm, mesh


def pose(arm, clip, t):
    act = next(a for a in bpy.data.actions if a.name.split(".")[0] in (clip, clip + "_" + arm.name) or a.name == clip)
    arm.animation_data_create()
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True
    arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    a, b = act.frame_range
    f = a + (b - a) * t
    bpy.context.scene.frame_set(int(f), subframe=f - int(f))


def posed(mesh):
    e = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3) @ np.array(mesh.matrix_world.to_3x3(), np.float32).T
    e.to_mesh_clear()
    return P


def poses(folder, clips, n, size, yaw, pitch, at=None):
    os.makedirs(folder, exist_ok=True)
    arm, mesh = load()
    sc, cam = C.studio(size, 6, extent=4.4, centre=(0, 0, 2.4))
    sc.view_settings.exposure = 0.9
    for c in clips:
        for i in range(n):
            t = i / (n - 1) if c not in ("idle", "walk", "run") else i / n
            if at:
                t = at[i]
            pose(arm, c, t)
            P = posed(mesh)
            C.shoot(sc, cam, os.path.join(folder, "pose_%s_%02d.png" % (c, i)), Vector((0, 0, 2.5)), yaw, pitch, 26, 85)
            print("  %-10s %.2f  low %.2f" % (c, t, P[:, 2].min()), flush=True)


def tiles(folder, names, cols, path):
    """Finished pictures into one sheet (no other tool on this machine)."""
    ims = []
    for n in names:
        im = bpy.data.images.load(os.path.join(folder, n))
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        ims.append(a.reshape(h, w, 4))
        bpy.data.images.remove(im)
    h, w = ims[0].shape[:2]
    rows = -(-len(ims) // cols)
    out = np.zeros((rows * h, cols * w, 4), np.float32)
    out[..., 3] = 1
    for i, a in enumerate(ims):
        r, c = rows - 1 - i // cols, i % cols
        out[r * h:r * h + a.shape[0], c * w:c * w + a.shape[1]] = a[:h, :w]
    im = bpy.data.images.new("sheet", cols * w, rows * h)
    im.pixels.foreach_set(out.ravel())
    im.filepath_raw, im.file_format = path, "JPEG"
    im.save(quality=88)
    print("SHEET", path, flush=True)


def main():
    global AGAIN
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a.split("=", 1) for a in argv if "=" in a)
    size = tuple(int(v) for v in opt.get("size", "760x900").split("x"))
    AGAIN = "drape" in argv
    if "look" in opt:
        look(opt["look"], opt.get("views", "a").split(","), size, "again" in argv)
        if "sheet" in opt:
            tiles(opt["look"], ["look_%s.png" % v for v in opt["views"].split(",")], int(opt.get("cols", 3)), opt["sheet"])
    elif "shots" in opt:
        os.makedirs(opt["shots"], exist_ok=True)
        arm, mesh = load()
        pose(arm, "idle", 0.0)
        render(posed(mesh), opt["shots"], "game", opt.get("views", "a").split(","), size)
        if "sheet" in opt:
            tiles(opt["shots"], ["game_%s.png" % v for v in opt["views"].split(",")], int(opt.get("cols", 3)), opt["sheet"])
    elif "poses" in opt:
        n = int(opt.get("n", "6"))
        at = [float(x) for x in opt["at"].split(",")] if "at" in opt else None
        n = len(at) if at else n
        clips = opt["clips"].split(",")
        poses(opt["poses"], clips, n, tuple(int(v) for v in opt.get("size", "300x330").split("x")), float(opt.get("yaw", -35)), float(opt.get("pitch", 14)), at)
        tiles(opt["poses"], ["pose_%s_%02d.png" % (c, i) for c in clips for i in range(n)], int(opt.get("cols", n)), opt.get("sheet", os.path.join(opt["poses"], "sheet.jpg")))
    elif "check" in argv or "check" in opt:
        B.check(C.OUT, opt["check"].split(",") if "check" in opt else None)
    elif "rig" in argv:
        B.rig(C.OUT)
    else:
        make(int(opt.get("tex", SIZE)))


if __name__ == "__main__":
    main()
