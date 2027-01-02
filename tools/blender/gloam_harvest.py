"""The harvest of the Gloamfields: the pumpkin farm, the scarecrows and the camp of the Hexed. The scarecrows are the face of this land: each
was dressed by somebody who missed somebody (the farmer, the bride, the priest, the child ...). The Hexed build only with what a farm has:
doors, harrows, cart wheels, sacks, scythes; everything is lashed, propped and leaning, nothing is made new.
  tools/blender/blend.sh tools/blender/gloam_harvest.py [only=strawman,hexed_gate]
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md)

Tools here that others may borrow: `shell` (any round thing with real openings cut into it), `gourd` (a pumpkin with a carved, candle-lit face: FACES),
`loft` (clothes), `sleeve`, `head_sack`, `hat`, `straws`, `board`, `door`, `harrow`, `scythe`, `sickle`, `fork`, `bag`, `withy`, `cage` (wicker), `hood`, `oxskull`."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, GREEN, PUMPKIN, WIND, _bm_box, _bm_cyl  # noqa: E402,F401
from gloam_fields import leaf, vine  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import geometry  # noqa: E402

FF, I, S3 = P.FF, P.I, P.FF.S3
lathe, into = I.lathe, FF.into
V = Vector
ID = Matrix.Identity(3)
FRONT = V((0, -1, 0))
P.R.OWN["glow_tallow"] = ("detail", False, 0.0, 0.8, "#d86a1e", 0.8)  # the inside of a gourd with a candle in it
STRAW, STRAWC = "#d2cabc", "#b4aea2"  # tint of the wet straw picture / of the grey barley cards
POLE, BOARD, DARK, RUST = "#96897a", "#a09488", "#6c6259", "#6e5a4e"
RED, BLACK, NIGHT = "#5e3a35", "#4c4a4a", "#0c0a08"
ROPE = "#5e5444"

# ================================================================ at most six materials


def mean(mat, _seen={}):
    """Average colour of a material's picture (linear), so that a small part can borrow its neighbour's picture and keep its tone."""
    if mat not in _seen:
        tex = P.R.OWN[mat][0] if mat in P.R.OWN else W.MATERIALS[mat][0]
        P._load(tex)
        im = bpy.data.images[tex + ".png"]
        a = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(a)
        _seen[mat] = tuple(float(x) ** 2.2 for x in a.reshape(-1, im.channels)[::7, :3].mean(0))
    return _seen[mat]


ORDER = [("wood_end", "bark_dead"), ("wood_end", "planks"), ("metal_iron", "metal_rust"), ("hide", "homespun"), ("hide", "canvas"), ("soil", "detail"), ("gloss_wet", "detail"), ("bone", "detail"), ("sack", "canvas"), ("sack", "homespun"),
         ("wicker", "planks"), ("metal_rust", "detail"), ("canvas", "homespun"), ("sack", "straw"), ("bark_dead", "planks"), ("rind", "detail"), ("straw", "detail"), ("homespun", "canvas"), ("glow_tallow", "glow_candle")]


def settle(m, keep=6, order=()):
    """The rare materials of a model take over the picture of a common one until at most `keep` are left."""
    out = []
    for f in m.faces:  # the forest's grass lies in our own atlas too, in the same place of a finer grid
        out.append((f[0], [(u * 0.8, 1 - (1 - v) * 0.8) for u, v in f[1]], f[2], "foliage", f[4]) if f[3] == "foliage_grass" else f)
    # the linen picture is honey yellow: rain has washed it grey here; metal turned into plain paint would shine white
    m.faces = [(f[0], f[1], [tuple(min(1.0, c * q) for c, q in zip(cc[:3], (0.8, 0.93, 1.2))) for cc in f[2]], *f[3:]) if f[3] == "canvas" else f for f in out]
    for a, b in list(order) + ORDER:
        have = {f[3] for f in m.faces}
        if len(have) <= keep:
            break
        if a in have and b in have:
            k = [x / y * (0.4 if a.startswith('metal') and not b.startswith('metal') else 1) for x, y in zip(mean(a), mean(b))]
            m.faces = [(f[0], f[1], [tuple(min(1.0, c * q) for c, q in zip(cc[:3], k)) for cc in f[2]], b, f[4]) if f[3] == a else f for f in m.faces]
    return m


PAIRS = [q for q in ORDER if q not in (("sack", "straw"), ("glow_tallow", "glow_candle"))] + [("wicker", "bark_dead"), ("metal_iron", "detail"), ("wood_end", "detail"), ("foliage_grass", "foliage"), ("canvas", "sack"), ("bark_dead", "detail"), ("metal_copper", "detail"), ("wicker", "detail"), ("sack", "detail"), ("canvas", "detail"), ("homespun", "detail"), ("granite", "detail"), ("rock", "detail"), ("glow_candle", "glow_ember"), ("glow_tallow", "glow_ember"), ("glow_tallow", "glow_candle")]


def settle_small(m, keep=6):
    """As settle(), but what goes first is what covers the least: the great surfaces (thatch, rind, sacking) always keep their own picture."""
    settle(m, 99)
    while len({f[3] for f in m.faces}) > keep:
        area = {}
        for f in m.faces:
            q = [m.verts[i] for i in f[0]]
            area[f[3]] = area.get(f[3], 0) + sum((q[i] - q[0]).cross(q[i + 1] - q[0]).length for i in range(1, len(q) - 1)) / 2
        can = [(area[a] * {"straw": 30, "rind": 5, "wicker": 3, "homespun": 3, "canvas": 2, "sack": 2}.get(a, 1) + (6 if a.startswith("glow") else 0) + (0.3 if b == "detail" else 0), a, b) for a, b in PAIRS if a in area and b in area]
        if not can:
            break
        _, a, b = min(can)
        k = [x / y * (0.4 if a.startswith('metal') and not b.startswith('metal') else 1) for x, y in zip(mean(a), mean(b))] if not a.startswith("glow") else (1, 1, 1)
        m.faces = [(f[0], f[1], [tuple(min(1.0, c * q) for c, q in zip(cc[:3], k)) for cc in f[2]], b, f[4]) if f[3] == a else f for f in m.faces]
    return m


def tidy(fn, order=()):
    if not fn.__name__.startswith(("gen_patch", "gen_hexed")):
        return lambda rng, v: settle(fn(rng, v), 6, order)
    return lambda rng, v: settle_small(fn(rng, v))


# ================================================================ lines


def bez(a, c, b, n=8):
    a, c, b = V(a), V(c), V(b)
    return [a * (1 - t) ** 2 + c * 2 * t * (1 - t) + b * t * t for t in [i / n for i in range(n + 1)]]


def smooth(ctrl, k=3):
    q = [V(p) for p in ctrl]
    out = []
    for a, b, c, d in zip([q[0]] + q, q, q[1:], q[2:] + [q[-1]]):
        for t in [i / k for i in range(k)]:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [q[-1]]


def aim(d, up=UP):
    """Matrix whose Z looks along d and whose -Y looks as far as possible away from `up`."""
    z = V(d).normalized()
    y = V(up) - z * V(up).dot(z)
    y = (y if y.length > 1e-3 else z.orthogonal()).normalized()
    return Matrix((y.cross(z), y, z)).transposed()


def pole(m, rng, a, b, r=0.05, tint=POLE, cap="flat", segs=3, sides=6, sag=0.03):
    log_between(m, rng, a, b, r, "bark_dead", log_col(rng, tint, 0.2), segs=segs, sag=sag, caps=("flat", cap), sides=sides)


def withy(m, rng, pts, r=0.014, tint="#8c7a64", sides=4, mat="bark_dead"):
    c = C(tint, rng.uniform(0.75, 1.1))
    n = len(pts)
    tube(m, [V(p) for p in pts], [r * (1.1 - 0.4 * i / max(1, n - 1)) for i in range(n)], mat, sides=sides, tex_w=0.3, colfn=lambda f, th, co: mulc(c, 0.8 + 0.2 * math.sin(th)))


def cordage(m, pts, r=0.011, tint=ROPE, sides=4):
    tube(m, [V(p) for p in pts], [r] * len(pts), "detail", sides=sides, colfn=plain(C(tint)))


def hang(a, b, sag, n=6):
    a, b = V(a), V(b)
    return [a.lerp(b, i / n) - UP * sag * 4 * (i / n) * (1 - i / n) for i in range(n + 1)]


def lash(m, rng, at, axis, r, turns=3, thick=0.014, tint=ROPE):
    """Rope wound round a joint (a few flat rings, cheap)."""
    axis = V(axis).normalized()
    c = C(tint, rng.uniform(0.8, 1.1))
    for k in range(turns):
        o = axis * (k - (turns - 1) / 2) * thick * 2.1 + axis.orthogonal() * 0.0
        tube(m, [V(at) + o - axis * thick, V(at) + o, V(at) + o + axis * thick], [r, r + thick * 0.9, r], "detail", sides=7, colfn=lambda f, th, co: mulc(c, 0.65 + 0.4 * (f == 0.5)))


def board(m, rng, a, b, w, t=0.03, up=UP, tint=BOARD, segs=2, rag=0.0, bow=0.012):
    """A board from a to b: w across, t thick along `up`, grain along it; rag = ends split and uneven."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    ln = (b - a).length
    s = V(up).cross(d)
    s = (s if s.length > 1e-3 else X.cross(d) if abs(d.x) < 0.9 else Y.cross(d)).normalized()
    u = d.cross(s)
    u0, c, sd = rng.randrange(5) * 0.2 + 0.012, C(tint, rng.uniform(0.72, 1.05)), rng.uniform(0, 90)
    rows = []
    for i in range(segs + 1):
        k = i / segs
        o = a + d * ln * k + u * bow * math.sin(sd + k * 5) * ln
        e = [(rng.uniform(-1, 1) if i in (0, segs) else 0) * rag * d for _ in range(2)]
        ww = w / 2 * (1 + 0.1 * noise.noise(V((k * 3, sd, 0))))
        rows.append([o - s * ww - u * t / 2 + e[0], o + s * ww - u * t / 2 + e[1], o + s * ww + u * t / 2 + e[1], o - s * ww + u * t / 2 + e[0]])
    moss = GREEN(P.MOSS_GREEN)

    def hue(p, n):
        k = 0.85 + 0.4 * noise.noise(p * 3 + V((sd, 0, 0)))
        q = mulc(c, k * (0.6 + 0.4 * min(1, max(0, p.z / 0.6))))
        return mixc(q, moss, min(0.6, 0.45 * smooth01(n.z * 1.3 - 0.3 + noise.noise(p * 2 + V((0, sd, 0))) * 1.4)))
    span = min(0.176, w * 0.75)
    v0 = sd
    for x, y in zip(rows, rows[1:]):
        for j, n in enumerate((-u, s, u, -s)):
            q = [x[j], x[(j + 1) % 4], y[(j + 1) % 4], y[j]]
            uu = u0 + (span if j % 2 == 0 else 0.03)
            va, vb = (x[0] - a).dot(d) / 1.5 + v0, (y[0] - a).dot(d) / 1.5 + v0
            m.face([m.v(p) for p in q], [(u0, va), (uu, va), (uu, vb), (u0, vb)], [hue(p, n) for p in q], "planks", [n] * 4)
    for r_, n in ((rows[0], -d), (rows[-1], d)):
        q = r_[::-1] if n.dot(d) < 0 else r_
        m.face([m.v(p) for p in q], [(u0, 0), (u0 + 0.1, 0), (u0 + 0.1, 0.03), (u0, 0.03)], [mulc(c, 0.9)] * 4, "planks", [n] * 4)


def iron(m, pts, r, tint=RUST, sides=4, cap=None):
    tube(m, [V(p) for p in pts], r if isinstance(r, (list, tuple)) else [r] * len(pts), "metal_rust", sides=sides, colfn=lambda f, th, co: mulc(C(tint), 0.75 + 0.35 * abs(noise.noise(co * 5))), cap1=cap, cap_mat="metal_rust")


# ================================================================ round things with real openings

def ell(cx, cy, rx, ry, n=10, turn=0.0):
    return [(cx + rx * math.cos(a) * math.cos(turn) - ry * math.sin(a) * math.sin(turn), cy + rx * math.cos(a) * math.sin(turn) + ry * math.sin(a) * math.cos(turn)) for a in [k * math.tau / n for k in range(n)]]


def eye(sx, cx, cy, rx, ry, lid=0.2, droop=0.35, n=11):
    """A tired eye: the lower half of an ellipse under a heavy lid that hangs down towards the temple."""
    out = []
    for k in range(n):
        a = k * math.tau / n + 0.05
        x, y = math.cos(a), math.sin(a)
        y = y * lid if y > 0 else y
        out.append((sx * (cx + rx * x), cy + ry * y - droop * rx * (x + 0.3)))
    return out[::sx]


def mouth(cx, cy, w, h, curve=0.1, slant=0.0, teeth=(), n=7, rag=0.25, rng=None):
    """An open mouth; curve > 0 = its corners hang. teeth = places (-1..1) where a tooth was left, the sign of its second value says from above or below."""
    top, low = [], []
    rng = rng or random.Random(3)
    for k in range(n + 1):
        x = -1 + 2 * k / n
        mid = cy - curve * x * x + slant * x
        hh = h * (1 - abs(x) ** 2.6) ** 0.6 * (1 + rng.uniform(-rag, rag))
        top.append((cx + w * x, mid + hh))
        low.append((cx + w * x, mid - hh))

    def notch(line, x0, sg):
        ww, out = 0.13, []
        tx = cx + w * x0
        yy = cy - curve * x0 * x0 + slant * x0
        for p in line:
            if abs(p[0] - tx) > w * ww * 1.15:
                out.append(p)
        i = sum(p[0] < tx for p in out)
        e = yy + sg * h * 0.95
        out[i:i] = [(tx - w * ww, e), (tx - w * ww * 0.75, yy - sg * h * 0.1), (tx + w * ww * 0.75, yy - sg * h * 0.02), (tx + w * ww, e)]
        return out
    for x0, sg in teeth:
        if sg > 0:
            top = notch(top, x0, 1)
        else:
            low = notch(low, x0, -1)
    return low[:-1] + [low[-1]] + top[::-1][1:-1]


def nose(cx, cy, w, h, skew=0.0):
    return [(cx - w, cy - h), (cx + w * 0.9, cy - h * 0.9), (cx + w * 0.35 + skew, cy + h), (cx - w * 0.2 + skew, cy + h * 0.8)]


FACES = {  # x to the right, y up, both in radians from the middle of the front
    "tired": lambda r: [eye(-1, 0.4, 0.27, 0.2, 0.2, 0.12, 0.3), eye(1, 0.4, 0.25, 0.2, 0.18, 0.06, 0.36), nose(0.02, 0.0, 0.05, 0.07), mouth(0.02, -0.36, 0.32, 0.055, 0.12, 0.04, rng=r)],
    "hollow": lambda r: [ell(-0.37, 0.24, 0.16, 0.21, 10, 0.2), ell(0.36, 0.22, 0.18, 0.2, 10, -0.15), ell(0.0, -0.42, 0.13, 0.2, 10)],
    "weeping": lambda r: [eye(-1, 0.38, 0.32, 0.18, 0.15, 0.35, 0.5), eye(1, 0.38, 0.32, 0.18, 0.15, 0.35, 0.5), [(-0.47, 0.04), (-0.41, -0.32), (-0.38, 0.05)], [(0.4, 0.05), (0.44, -0.2), (0.48, 0.04)],
                          mouth(0.0, -0.4, 0.3, 0.075, 0.18, 0.0, ((-0.3, 1),), rng=r)],
    "asleep": lambda r: [mouth(-0.4, 0.16, 0.2, 0.035, -0.13, -0.02, n=6, rng=r), mouth(0.4, 0.17, 0.2, 0.035, -0.13, 0.02, n=6, rng=r), nose(0.0, -0.02, 0.045, 0.06), mouth(0.03, -0.33, 0.15, 0.045, 0.02, 0.03, n=6, rng=r)],
    "crooked": lambda r: [ell(-0.38, 0.24, 0.2, 0.17, 11, 0.35), mouth(0.4, 0.2, 0.19, 0.04, 0.05, -0.05, n=6, rng=r), nose(0.04, -0.03, 0.05, 0.09, 0.04), mouth(0.0, -0.36, 0.38, 0.09, 0.08, -0.07, ((-0.45, 1), (0.3, -1)), rng=r)],
    "small": lambda r: [ell(-0.34, 0.12, 0.13, 0.16, 9), ell(0.34, 0.15, 0.12, 0.15, 9), ell(0.02, -0.33, 0.09, 0.1, 8)],
    "old": lambda r: [eye(-1, 0.36, 0.2, 0.2, 0.12, 0.5, 0.5), eye(1, 0.4, 0.16, 0.18, 0.13, 0.2, 0.6), nose(0.0, -0.06, 0.06, 0.1), mouth(0.0, -0.42, 0.4, 0.1, 0.16, 0.02, ((-0.5, 1), (0.1, -1), (0.45, 1)), rng=r)],
}


def inside(p, poly):
    r = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > p[1]) != (by > p[1]) and p[0] < (bx - ax) * (p[1] - ay) / (by - ay) + ax:
            r = not r
    return r


def shell(m, S, mat, col, cuts=(), at=(0, 0, 0), r=ID, sides=26, rings=10, thick=0.08, flesh="#b89a68", lit=False, dark=NIGHT, uv=(2.0, 1.0), centre=(0, 0, 0), t1=math.pi, skipwall=False):
    """A round body S(a, t) (a = angle about Z with the front at -pi/2, t = 0 at the top .. pi) with openings cut through its wall.
    cuts = polygons in (x, y), radians right and up from the middle of the front; col(p, a, t) -> colour. lit = a candle burns inside. -> on(x, y, out) a point on the front."""
    at, mid = V(at), V(centre)
    H = math.pi / 2
    e = 1e-3

    def nrm(a, t):
        t = min(math.pi - 0.02, max(0.02, t))
        n = (S(a + e, t) - S(a - e, t)).cross(S(a, t - e) - S(a, t + e))
        return n.normalized() if n.length > 1e-12 else UP

    def corner(a, t):
        p = S(a, t)
        return m.v(at + r @ p), ((a + H) / math.tau * uv[0], t / math.pi * uv[1]), col(p, a, t), r @ nrm(a, t)

    da, dt = math.tau / sides, t1 / rings
    J = I0 = I1 = 0
    if cuts:
        J = min(sides // 2 - 1, math.ceil(max(abs(x) for c in cuts for x, _ in c) / da + 0.15))
        I0 = max(1, math.floor((H - max(y for c in cuts for _, y in c)) / dt - 0.1))
        I1 = min(rings - 1, math.ceil((H - min(y for c in cuts for _, y in c)) / dt + 0.1))
    ids = {}

    def at_(i, j):
        k = (i, j)
        if k not in ids:
            ids[k] = corner(-H + j * da, i * dt)
        return ids[k]
    for i in range(rings):
        for j in range(-(sides // 2), sides - sides // 2):
            if cuts and -J <= j < J and I0 <= i < I1:
                continue
            q = [at_(i, j), at_(i + 1, j), at_(i + 1, j + 1), at_(i, j + 1)]
            if i == 0 and (m.verts[q[0][0]] - m.verts[q[3][0]]).length < 1e-5:
                q = q[:3]
            elif (m.verts[q[1][0]] - m.verts[q[2][0]]).length < 1e-5:
                q = [q[0], q[1], q[3]]
            m.face(*[[c[k] for c in q] for k in (0, 1, 2)], mat, [c[3] for c in q])
    if cuts:
        pts, edges, taken = [], [], []
        for c in cuts:
            b = len(pts)
            pts += [V((x, y)) for x, y in c]
            taken += [V((x, y)) for x, y in c]
            edges += [(b + k, b + (k + 1) % len(c)) for k in range(len(c))]
        border = [(I0, j) for j in range(-J, J)] + [(i, J) for i in range(I0, I1)] + [(I1, j) for j in range(J, -J, -1)] + [(i, -J) for i in range(I1, I0, -1)]
        b = len(pts)
        pts += [V((j * da, H - i * dt)) for i, j in border]
        edges += [(b + k, b + (k + 1) % len(border)) for k in range(len(border))]
        for i in range(I0 + 1, I1):
            for j in range(-J + 1, J):
                p = V((j * da, H - i * dt))
                if all((p - q).length > min(da, dt) * 0.35 for q in taken) and not any(inside(p, c) for c in cuts):
                    pts.append(p)
        vs, _, fs, *_ = geometry.delaunay_2d_cdt(pts, edges, [], 0, 1e-5)
        cache = {}
        for f in fs:
            g = sum((vs[k] for k in f), V((0, 0))) / len(f)
            if any(inside(g, c) for c in cuts) or abs(g.x) > J * da or not (H - I1 * dt < g.y < H - I0 * dt):
                continue
            q = []
            for k in f:
                if k not in cache:
                    cache[k] = corner(-H + vs[k].x, H - vs[k].y)
                q.append(cache[k])
            a, b, c = (m.verts[k[0]] for k in q)
            if (b - a).cross(c - a).dot(q[0][3]) < 0:
                q = q[::-1]
            m.face(*[[c[k] for c in q] for k in (0, 1, 2)], mat, [c[3] for c in q])
        fl = C(flesh)
        warm = C("#e8a050") if lit else mulc(fl, 0.35)
        for c in cuts:
            g = sum((V(p) for p in c), V((0, 0))) / len(c)
            for p, q in zip(c, c[1:] + c[:1]):
                (o0, i0), (o1, i1) = [(S(-H + x, H - y), S(-H + x, H - y) - nrm(-H + x, H - y) * thick) for x, y in (p, q)]
                n = (o1 - o0).cross(i0 - o0)
                n = n.normalized() if n.length > 1e-12 else UP
                gp = S(-H + g.x, H - g.y)
                f = [o0, o1, i1, i0]
                if n.dot(gp - (o0 + o1) / 2) < 0:
                    n, f = -n, [o1, o0, i0, i1]
                m.face([m.v(at + r @ k) for k in f], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [fl, fl, warm, warm] if not lit else [C("#c08a48")] * 2 + [warm] * 2, "glow_tallow" if lit else "detail", [r @ n] * 4)
        # what is seen through them: the far wall, dark or warm
        back = lambda a, t: mid + (S(a, t) - mid) * 0.86  # noqa: E731
        c0 = C("#c07838") if lit else C(dark)
        n, k = 10, 5
        for i in range(k):
            for j in range(n):
                q = [(j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1)]
                p = [back(-H + math.tau * x / n, 0.15 + (min(t1, 3.1) - 0.15) * y / k) for x, y in q]
                p = p if (p[1] - p[0]).cross(p[2] - p[0]).dot(mid - p[0]) > 0 else p[::-1]
                nn = (mid - p[0]).normalized()
                m.face([m.v(at + r @ v) for v in p], [(0, 0)] * 4, [c0] * 4, "glow_tallow" if lit else "detail", [r @ nn] * 4)
        if lit:
            lo, wide = S(0, 2.7).z, abs(S(0, H).x)
            hgt = S(0, 0.5).z - lo
            base = V((mid.x, mid.y, lo + hgt * 0.1))
            tube(m, [at + r @ base, at + r @ (base + UP * hgt * 0.3)], [wide * 0.15, wide * 0.13], "glow_tallow", sides=6, colfn=plain("#e8c890"), cap1="flat", cap_mat="glow_tallow")
            fl0 = base + UP * hgt * 0.32
            tube(m, [at + r @ (fl0 + UP * hgt * z) for z in (0, 0.13, 0.3, 0.48)], [wide * k_ for k_ in (0.08, 0.26, 0.18, 0.01)], "glow_candle", sides=6, colfn=plain("#ffdca0"))
    return lambda x, y, out=0.0: at + r @ (S(-H + x, H - y) + nrm(-H + x, H - y) * out)


def gourd(m, rng, at, rad, col, face=None, squash=0.75, ribs=9, r=ID, sides=26, rings=10, lit=True, stem_=True, pear=0.0, deep=0.14, wart=0.0, lid=False, seat=True, rotten=0.0, thick=None):
    """A pumpkin of radius rad standing at `at`, with a face from FACES cut into it (or a list of polygons). pear > 0 = narrow above. lid = cut open on top, the lid put back askew. -> on(x, y, out)."""
    at, c = V(at), C(col) if isinstance(col, str) else col
    ph = rng.uniform(0, 1)
    lumps = [rng.uniform(0.94, 1.06) for _ in range(ribs)]
    sd = V((rng.uniform(0, 60), 0, 0))

    def S(a, t):
        f = (a / math.tau * ribs + ph) % ribs
        i, w = int(f), f - int(f)
        rib = abs(math.sin(f * math.pi)) ** 0.6
        k = (1 - deep + deep * rib) * (lumps[i % ribs] * (0.5 + 0.5 * math.cos((w - 0.5) * math.tau * 0.5) ** 2) + 0.5 * math.sin((w - 0.5) * math.pi) ** 2)
        s = max(0.0, math.sin(t)) ** 0.85
        dip = 0.2 * math.exp(-((t / 0.45) ** 2)) - 0.12 * math.exp(-(((math.pi - t) / 0.45) ** 2))
        z = math.cos(t) - dip
        k *= 1 - pear * smooth01(z * 0.9 + 0.35)
        q = V((math.cos(a) * s * k, math.sin(a) * s * k, z * squash * (1 + pear * 0.5)))
        if wart or rotten:
            q *= 1 + (wart + 0.25 * rotten) * noise.noise(q * 4 + sd)
            q.z -= rotten * 0.5 * squash * max(0, q.z) * (0.6 + noise.noise(q * 1.5 + sd))
        return q * rad

    def tint(p, a, t):
        f = a / math.tau * ribs + ph
        rb = abs(math.sin(f * math.pi)) ** 0.6
        q = mulc(mixc(mulc(c, 0.55), c, rb), 0.6 + 0.45 * max(0, min(1, 0.5 + p.z / (2 * squash * rad))))
        q = mulc(q, 0.9 + 0.3 * noise.noise(p * (3 / rad) + sd))
        return mixc(q, C("#3a3128"), min(0.8, rotten * (0.6 + 1.2 * noise.noise(p * (1.6 / rad) + sd))))
    if seat:
        lo = min((r @ S(a, t)).z for a in (0, 1.05, 2.1, 3.14, 4.2, 5.2) for t in (1.9, 2.3, 2.7, 3.1))
        at = at - UP * (lo + rad * 0.05)
    cuts = (FACES[face](rng) if isinstance(face, str) else face) if face else ()
    on = shell(m, S, "rind", tint, cuts, at, r, sides, rings, (thick or 0.13) * rad, "#c0a468", lit and bool(face))
    if stem_:
        s0 = S(0, 0.0)
        d = flat(rng.uniform(0, 6))
        tube(m, [at + r @ q for q in (s0 - UP * rad * 0.05, s0 + UP * rad * 0.15, s0 + UP * rad * 0.24 + d * rad * 0.16)], [rad * 0.13, rad * 0.075, rad * 0.06], "bark_dead", sides=6, colfn=plain("#7c7c5c"), cap1="flat")
    return on


# ================================================================ straw and cloth

def straws(m, rng, at, d, n=8, ln=0.35, spread=0.35, r=0.02, cards=1, thick=0.011, droop=0.25):
    """Straw that bursts out of something: stiff stalks and behind them a tuft."""
    d = V(d).normalized()
    s = d.orthogonal().normalized()
    for k in range(n):
        o = Matrix.Rotation(k * 2.4 + rng.uniform(-0.3, 0.3), 3, d) @ s
        l_ = ln * rng.uniform(0.6, 1.15)
        a = V(at) + o * r * rng.uniform(0.2, 1) - d * ln * 0.12
        e = (d + o * spread * rng.uniform(0.4, 1.4)).normalized()
        c = C(STRAW, rng.uniform(0.75, 1.2))
        tube(m, [a, a + e * l_ * 0.55, a + e * l_ - UP * droop * l_ * rng.uniform(0.3, 1)], [thick, thick * 0.9, thick * 0.4], "straw", sides=3, tex_w=0.2, tex_h=0.6, colfn=plain(c))
    for k in range(cards):
        o = Matrix.Rotation(k * 2.1 + rng.uniform(-0.4, 0.4), 3, d) @ s
        card(m, V(at) - d * ln * 0.25, (d + o * spread * 0.3).normalized(), d.cross(o), ln * 1.35, ln * 0.95, "barley", C(STRAWC, rng.uniform(0.7, 1.0)), normal=(o + UP).normalized(), segs=1, sag=-UP * droop * 0.5, ao_tip=0.7)


def clothc(rng, tint, dirt=0.6, foot=0.45):
    c = C(tint, rng.uniform(0.92, 1.05)) if isinstance(tint, str) else tint
    s = V((rng.uniform(0, 60), 0, 0))
    mud = C("#4a4438")

    def f(p, v=0.0):
        k = 0.84 + 0.42 * noise.noise(p * 2.1 + s) + 0.12 * noise.noise(p * 9 + s)
        return mixc(mulc(c, k), mud, min(0.85, dirt * smooth01((foot + 0.25 * noise.noise(p * 3 + s) - p.z) / 0.4)))
    return f


def loft(m, rng, rings, mat="homespun", tint="#9a9488", n=14, fold=0.0, folds=6, tear=0.0, inner=0.35, uv=0.55, col=None, hangs=None, ph=None, power=1.4, gap=None):
    """Cloth round a body. rings = [(centre, half axis u, half axis w)]; folds grow towards the last ring, whose edge is torn. inner = brightness of its
    inside (None = none). hangs = how far the lower side of each ring sags. gap(i, j) leaves a quad out. -> S(u, v, out) a point on it, u in turns."""
    col = col or clothc(rng, tint)
    ph = rng.uniform(0, 6) if ph is None else ph
    sd = V((rng.uniform(0, 60), 0, 0))
    N = len(rings) - 1
    grid, shade = [], []
    drops = [rng.uniform(-1, 0.45) for _ in range(n)]
    for i, (c, u, w) in enumerate(rings):
        c, u, w = V(c), V(u), V(w)
        f = (i / N) ** power
        row, sh = [], []
        ax = (V(rings[min(N, i + 1)][0]) - V(rings[max(0, i - 1)][0]))
        ax = ax.normalized() if ax.length > 1e-6 else -UP
        for j in range(n):
            a = j * math.tau / n
            wav = math.cos(folds * a + ph + 0.35 * i)
            k = 1 + fold * f * wav
            q = u * math.cos(a) * k + w * math.sin(a) * k
            q *= 1 + 0.1 * noise.noise((c + q) * 3.1 + sd)
            p = c + q
            if hangs and hangs[i]:
                p -= UP * hangs[i] * max(0.0, -q.z / max(q.length, 1e-6)) ** 1.5
            if i == N and tear:
                p += ax * tear * drops[j]
            row.append(p)
            sh.append(1.0 - 0.3 * (0.5 - 0.5 * wav) * min(1, f + 0.2) * (fold > 0))
        grid.append(row)
        shade.append(sh)
    at_ = lambda i, j: grid[i][j % n]  # noqa: E731
    nr = {}
    for i in range(N + 1):
        for j in range(n):
            q = (at_(i, j + 1) - at_(i, j - 1)).cross(at_(min(N, i + 1), j) - at_(max(0, i - 1), j))
            q = q.normalized() if q.length > 1e-9 else UP
            nr[i, j] = q
    ref = sum(((at_(N // 2, j) - V(rings[N // 2][0])).dot(nr[N // 2, j]) for j in range(n)))
    sg = 1 if ref > 0 else -1
    vs = [0.0]
    for i in range(N):
        vs.append(vs[-1] + max((grid[i + 1][j] - grid[i][j]).length for j in (0, n // 2)))
    big = max(max(V(u).length, V(w).length) for _, u, w in rings) * math.tau
    u0 = rng.random()
    ids = [[m.v(p) for p in row] for row in grid]
    ids2 = [[m.v(p) for p in row] for row in grid] if inner is not None else None
    for i in range(N):
        for j in range(n):
            if gap and gap(i, j):
                continue
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            pp = [at_(a, b) for a, b in q]
            nn = [nr[a, b % n] * sg for a, b in q]
            g = (pp[1] - pp[0]).cross(pp[2] - pp[0]) + (pp[2] - pp[0]).cross(pp[3] - pp[0])
            uvs = [(u0 + b / n * big / uv, vs[a] / uv) for a, b in q]
            cc = [mulc(col(at_(a, b), a / N), shade[a][b % n]) for a, b in q]
            o = [0, 1, 2, 3] if g.dot(sum(nn, V((0, 0, 0)))) > 0 else [3, 2, 1, 0]
            m.face([ids[q[k][0]][q[k][1] % n] for k in o], [uvs[k] for k in o], [cc[k] for k in o], mat, [nn[k] for k in o])
            if inner is not None:
                m.face([ids2[q[k][0]][q[k][1] % n] for k in o[::-1]], [uvs[k] for k in o[::-1]], [mulc(cc[k], inner) for k in o[::-1]], mat, [-nn[k] for k in o[::-1]])

    def S(u, v, out=0.0):
        x, y = (u % 1.0) * n, min(N - 1e-4, max(0.0, v * N))
        j, i = int(x), int(y)
        fx, fy = x - j, y - i
        p = (at_(i, j) * (1 - fx) + at_(i, j + 1) * fx) * (1 - fy) + (at_(i + 1, j) * (1 - fx) + at_(i + 1, j + 1) * fx) * fy
        return p + nr[i, j % n] * sg * out
    return S


def body(rows, at=(0, 0, 0), lean=(0, 0)):
    """[(z, half width, half depth)] -> rings of loft(), bent by lean (metres per metre of height above 0)."""
    return [(V(at) + V((lean[0] * z, lean[1] * z, z)), V((w, 0, 0)), V((0, d, 0))) for z, w, d in rows]


def sleeve(m, rng, pts, r0, r1, tint="#9a9488", mat="homespun", droop=0.16, n=9, tear=0.08, col=None, straw=8, k=2, ln=0.3):
    """A stretched sleeve along pts, its cloth hanging under the arm, straw bursting out at the cuff."""
    q = smooth(pts, k)
    N = len(q) - 1
    rings, hangs = [], []
    for i, p in enumerate(q):
        d = (q[min(N, i + 1)] - q[max(0, i - 1)]).normalized()
        s = d.cross(UP)
        s = (s if s.length > 0.05 else d.orthogonal()).normalized()
        t = i / N
        rr = (r0 + (r1 - r0) * t) * (1 + 0.12 * math.sin(t * 9))
        rings.append((p, s * rr, s.cross(d) * rr))
        hangs.append(droop * math.sin(min(1, t * 1.15) * math.pi * 0.75) ** 1.2 * abs(s.cross(d).z))
    S = loft(m, rng, rings, mat, tint, n, 0.1, 3, tear, 0.3, hangs=hangs, col=col)
    if straw:
        straws(m, rng, q[-1], q[-1] - q[-2], straw, ln, 0.4, r1 * 0.8, 1)
    return S


def twigs(m, rng, at, d, s=0.3, n=4, spread=0.6, tint="#6e6254", curl=0.0):
    """A hand of twigs."""
    d = V(d).normalized()
    sd = d.cross(UP)
    sd = (sd if sd.length > 0.1 else d.orthogonal()).normalized()
    for k in range(n):
        o = (d + sd * spread * ((k / max(1, n - 1)) * 2 - 1) + rand_unit(rng) * 0.15).normalized()
        a = V(at) - d * s * 0.25
        mid = a + o * s * 0.6 + rand_unit(rng) * s * 0.08
        withy(m, rng, [a, mid, mid + (o + d * 0.4 - UP * curl).normalized() * s * rng.uniform(0.4, 0.65)], 0.017 * s / 0.3, tint)


def stitched(m, rng, S, u, v, du, dv, tint, mat="homespun", thread="#3a342c"):
    """A patch sewn on a loft() surface."""
    g = [[S(u + (i / 2 - 0.5) * du, v + (j / 2 - 0.5) * dv, 0.012) for i in range(3)] for j in range(3)]
    mid = S(u, v, -0.2)
    c = C(tint)
    sheet(m, g, mat, lambda co, t: mulc(c, rng.uniform(0.9, 1.05)), 0.4, outward=lambda q: q - mid)
    for a, b in (((0, 0), (0, 2)), ((0, 2), (2, 2)), ((2, 2), (2, 0)), ((2, 0), (0, 0))):
        p, q = g[a[0]][a[1]], g[b[0]][b[1]]
        for k in (0.2, 0.5, 0.8):
            c0 = p.lerp(q, k)
            o = (c0 - g[1][1]).normalized() * 0.022
            nn = (c0 - mid).normalized() * 0.008
            tube(m, [c0 - o * 0.7 + nn, c0 + o + nn], [0.005, 0.005], "detail", sides=3, colfn=plain(thread))


def buttons(m, S, u, vs, col="#2c2824", r=0.022):
    for v in vs:
        ball(m, S(u, v, 0.012), r, C(col), "detail", 0.6, 0)


def head_sack(m, rng, at, s=1.0, face="tired", r=ID, tint="#b4a88e", ears=0.16, sag=0.12, stitch=True, neck=True, mat="canvas", rope_="#6a5c48"):
    """A sack stuffed with straw, tied at the neck (at = the knot): burnt eye holes, a sewn mouth, its two corners standing up."""
    sd = V((rng.uniform(0, 60), 0, 0))
    col = clothc(rng, tint, 0)

    def S(a, t):
        z = math.cos(t)
        w = max(0, math.sin(t)) ** 0.7
        q = V((math.cos(a) * w * 0.95, math.sin(a) * w * 0.92, z * 1.12))
        q *= 1 + 0.16 * noise.noise(q * 1.7 + sd) + 0.04 * math.sin(a * 9) * smooth01(-z * 1.5)
        q *= 1 + ears * 2.2 * math.exp(-((t - 0.75) / 0.3) ** 2) * max(0, abs(math.cos(a)) - 0.35) ** 2
        k = smooth01((-z - 0.45) / 0.5)
        q.x *= 1 - 0.62 * k
        q.y *= 1 - 0.62 * k
        q.y -= sag * max(0, -z)
        return (q + V((0, 0, 1.12))) * 0.165 * s
    eyes = {"tired": [eye(-1, 0.42, 0.16, 0.2, 0.17, 0.25, 0.3, 8), eye(1, 0.42, 0.13, 0.17, 0.19, 0.2, 0.4, 8)], "wide": [ell(-0.4, 0.14, 0.17, 0.2, 8), ell(0.42, 0.1, 0.2, 0.18, 8)],
            "one": [ell(-0.4, 0.12, 0.2, 0.2, 8)], "none": []}[face]
    on = shell(m, S, mat, lambda p, a, t: mulc(col(p * 4), 0.7 + 0.35 * smooth01(p.z / (0.3 * s))), eyes, at, r, 18, 9, 0.012 * s, "#4a3a2a", uv=(1.6, 1.0), centre=(0, 0, 0.185 * s))
    if face == "one":
        for sg in (-1, 1):
            tube(m, [on(0.42 - 0.12, 0.12 + 0.12 * sg, 0.006), on(0.42 + 0.12, 0.12 - 0.12 * sg, 0.006)], [0.008 * s] * 2, "detail", sides=3, colfn=plain("#2c241c"))
    if stitch:
        n = 6
        pts = [on(-0.42 + 0.84 * k / n, -0.38 - 0.13 * ((k - n / 2) / (n / 2)) ** 2 + 0.03 * math.sin(k * 2.7), 0.004) for k in range(n + 1)]
        tube(m, pts, [0.006 * s] * (n + 1), "detail", sides=3, colfn=plain("#2c241c"))
        for k in range(n):
            x = -0.42 + 0.84 * (k + 0.5) / n
            y = -0.38 - 0.13 * ((k + 0.5 - n / 2) / (n / 2)) ** 2
            tube(m, [on(x - 0.02, y + 0.09, 0.004), on(x + 0.02, y - 0.09, 0.004)], [0.006 * s] * 2, "detail", sides=3, colfn=plain("#2c241c"))
    if neck:
        lash(m, rng, V(at) + r @ V((0, -0.02 * s, 0.025 * s)), r @ UP, 0.068 * s, 2, 0.013, rope_)
        straws(m, rng, V(at) + r @ V((0, 0, 0.0)), r @ -UP, 7, 0.2 * s, 1.1, 0.05 * s, 0)
    return on


def head_turnip(m, rng, at, s=1.0, face="small", r=ID, lit=False, top=True):
    """A turnip as large as a head, white below and mauve above, withered, its root like a thin beard."""
    sd = V((rng.uniform(0, 60), 0, 0))

    def S(a, t):
        z = math.cos(t)
        w = max(0, math.sin(t)) ** 0.8
        k = 1 - 0.45 * smooth01(-z * 1.2 - 0.1)
        q = V((math.cos(a) * w * k, math.sin(a) * w * k, (z if z > 0 else z * 1.35) * 0.95 - 0.12 * math.exp(-(t / 0.4) ** 2)))
        q *= 1 + 0.1 * noise.noise(q * 2.3 + sd) + 0.02 * math.sin(z * 26 + a)
        return (q + V((0, 0, 1.1))) * 0.16 * s
    lo, hi, dirt = C("#c8c0a8"), C("#74606c"), C("#5c5242")

    def col(p, a, t):
        q = mixc(lo, hi, smooth01((p.z / (0.16 * s) - 1.15 + 0.5 * noise.noise(p * 9 + sd)) * 1.8))
        return mulc(mixc(q, dirt, 0.6 * smooth01(noise.noise(p * 14 + sd) * 2 + 0.05)), 0.8 + 0.2 * math.sin(p.z * 150 / s))
    on = shell(m, S, "rind", col, FACES[face](rng) if face else (), at, r, 20, 9, 0.022 * s, "#a89c7c", lit, centre=(0, 0, 0.17 * s))
    if top:
        for k in range(5):
            d = (UP + flat(k * 1.3) * 0.45).normalized()
            tube(m, [V(at) + r @ V((0, 0, 0.3 * s)), V(at) + r @ (V((0, 0, 0.3 * s)) + d * 0.1 * s), V(at) + r @ (V((0, 0, 0.3 * s)) + d * 0.15 * s + flat(k * 1.3) * 0.05)], [0.013 * s, 0.01 * s, 0.005 * s], "detail", sides=4, colfn=plain("#6c7458"))
    return on


def head_bucket(m, rng, at, s=1.0, r=ID, tint="#8a807a"):
    """An old iron bucket turned over a bundle of straw; two holes knocked in with a nail, one larger than the other."""
    H = 0.38 * s

    def S(a, t):
        k = t / math.pi
        prof = [(0, 1.0), (0.105, 1.0), (0.125, 0.96), (0.14, 0.7), (0.158, 0.35), (0.172, 0.04), (0.185, 0.0)]
        x = min(len(prof) - 1.001, k * (len(prof) - 1))
        i = int(x)
        rr = prof[i][0] + (prof[i + 1][0] - prof[i][0]) * (x - i)
        z = prof[i][1] + (prof[i + 1][1] - prof[i][1]) * (x - i)
        dent = 1 - 0.16 * math.exp(-((a + 0.5) / 0.5) ** 2 - ((z - 0.55) / 0.25) ** 2)
        return V((math.cos(a) * rr * s * dent, math.sin(a) * rr * s * dent, z * H))
    c, ru = C(tint), C("#6c4432")
    sd = V((rng.uniform(0, 60), 0, 0))
    col = lambda p, a, t: mulc(mixc(c, ru, smooth01(noise.noise(p * 7 + sd) * 2.4 + 0.25 - p.z)), 0.85 + 0.3 * noise.noise(p * 12))  # noqa: E731
    on = shell(m, S, "metal_iron", col, [ell(-0.38, -0.02, 0.17, 0.13, 8, 0.2), ell(0.4, -0.05, 0.12, 0.15, 7)], at, r, 18, 12, 0.012, "#5a3a2c", centre=(0, 0, H * 0.45))
    a = V(at)
    iron(m, [a + r @ q for q in bez((-0.182 * s, 0, 0.05), (0, -0.42 * s, -0.12), (0.182 * s, 0, 0.05), 6)], 0.007)
    straws(m, rng, a + r @ V((0, 0, 0.05)), r @ -UP, 12, 0.24 * s, 0.9, 0.11 * s, 1)
    return on


def head_birdskull(m, rng, at, s=1.0, r=ID, tint="#c4baa2"):
    """The skull of a bird no one has seen alive: round brain-case, deep sockets, a beak as long as a forearm."""
    sd = V((rng.uniform(0, 60), 0, 0))
    c = C(tint)

    def S(a, t):
        q = V((math.cos(a) * math.sin(t) * 0.8, math.sin(a) * math.sin(t) * 1.05, math.cos(t) * 0.82))
        q.x *= 1 - 0.35 * smooth01(-q.y - 0.2)
        q.y -= 0.45 * max(0, -q.y - 0.55)
        return q * (1 + 0.05 * noise.noise(q * 3 + sd)) * 0.17 * s

    def hue(p, a=0, t=0):
        return mulc(mixc(c, C("#5e5444"), smooth01(noise.noise(p * 13 + sd) * 1.8 + 0.1 - p.z * 2)), 0.9)
    at = V(at) + UP * 0.17 * s
    shell(m, S, "bone", hue, [ell(-0.72, 0.12, 0.27, 0.3, 9), ell(0.72, 0.12, 0.27, 0.3, 9)], at, r, 20, 9, 0.03 * s, "#6e6450")
    for low, pts, rad in ((0, ((0, -0.12, 0.03), (0, -0.27, 0.045), (0, -0.42, 0.015), (0, -0.56, -0.05), (0, -0.62, -0.115)), (0.085, 0.07, 0.05, 0.026, 0.004)),
                          (1, ((0, -0.08, -0.07), (0, -0.25, -0.085), (0, -0.4, -0.1), (0, -0.52, -0.125)), (0.05, 0.04, 0.028, 0.006))):
        q = smooth([V(p) * s for p in pts], 2)
        rr = [rad[i // 2] if i % 2 == 0 else (rad[i // 2] + rad[min(len(rad) - 1, i // 2 + 1)]) / 2 for i in range(len(q))]
        tube(m, [at + r @ p for p in q], [k * s for k in rr], "bone", sides=8, tex_w=0.3, tex_h=0.5, colfn=lambda f, th, co: mixc(hue((co - at) * 1.0), C("#4a4238"), smooth01(f * 1.6 - 0.7)), rfn=lambda i, th: 1 - 0.25 * abs(math.sin(th)) ** 2)
    for sx in (-1, 1):  # nostrils
        ball(m, at + r @ (V((sx * 0.047, -0.27, 0.075)) * s), 0.022 * s, C(NIGHT), "detail", 0.6, 1)
    return at


def hat(m, rng, at, rad=0.36, h=0.2, crown=0.15, r=ID, mat="straw", tint="#d8d0c0", band=None, flop=0.09, bite=0.0, point=0.0, bent=0.0, n=18, up=0.0):
    """A hat that stood many years in the rain: wavy brim (bite = a piece torn out), dented crown; point > 0 = pointed."""
    ph, sd = rng.uniform(0, 6), V((rng.uniform(0, 60), 0, 0))
    at = V(at)
    rows = [(crown * (0.12 if point else 0.55), h * 1.0), (crown * (0.45 if point else 0.93), h * (0.62 if point else 0.93)), (crown, h * 0.45 * (1 if not point else 0.7)), (crown * 1.04, 0.0), (rad * 0.72, 0.0), (rad, 0.0)]
    grid = []
    for i, (q, z) in enumerate(rows):
        row = []
        for j in range(n):
            a = j * math.tau / n
            f = max(0, (q - crown) / (rad - crown)) if i >= 4 else 0
            zz = z - flop * f * f * (1 + 1.1 * math.sin(2 * a + ph) + 0.4 * math.sin(5 * a + ph)) + up * f
            qq = q * (1 + 0.1 * noise.noise(V((math.cos(a), math.sin(a), i)) * 1.3 + sd)) * (1 - bite * f * math.exp(-((a - 2.0 - ph * 0.2) / 0.35) ** 2))
            row.append(V((math.cos(a) * qq + bent * (z / h) ** 2 * h * (i < 3), math.sin(a) * qq, zz)))
        grid.append(row)
    apex = V((bent * h * 1.15, 0, h * (1 + point) if point else h * 0.94))
    c = C(tint)
    col = lambda p, k=1.0: mulc(c, k * (0.8 + 0.5 * noise.noise(p * 5 + sd)) * (0.8 + 0.2 * smooth01((p.length - crown) * 4 + 0.6)))  # noqa: E731
    T_ = lambda p: at + r @ p  # noqa: E731

    def put(ps, us, k=1.0, flip=False):
        nn = (ps[1] - ps[0]).cross(ps[2] - ps[0])
        nn = nn.normalized() if nn.length > 1e-12 else UP
        o = V((ps[0].x, ps[0].y, 0)).normalized() * 0.6 + UP
        want = -o if flip else o
        if nn.dot(want) < 0:
            ps, us, nn = ps[::-1], us[::-1], -nn
        ns = [r @ ((nn * 0.7 + (V((p.x, p.y, 0)).normalized() * 0.4 * (-1 if flip else 1) if p.xy.length > 0.01 else V((0, 0, 0)))).normalized()) for p in ps]
        m.face([m.v(T_(p)) for p in ps], us, [col(p, k) for p in ps], mat, ns)
    ln = [0, 0.1, 0.2, 0.32, 0.45, 0.6]
    for j in range(n):
        k = (j + 1) % n
        put([apex, grid[0][j], grid[0][k]], [(0, 0), (j / n, 0.06), ((j + 1) / n, 0.06)])
        for i in range(5):
            us = [(j / n * 2, ln[i]), (j / n * 2, ln[i + 1]), ((j + 1) / n * 2, ln[i + 1]), ((j + 1) / n * 2, ln[i])]
            put([grid[i][j], grid[i + 1][j], grid[i + 1][k], grid[i][k]], us)
            if i >= 3:
                put([p - UP * 0.012 for p in (grid[i][j], grid[i + 1][j], grid[i + 1][k], grid[i][k])], us, 0.45, True)
    if band:
        tube(m, [T_(V((0, 0, z * h))) for z in (0.02, 0.12, 0.24)], [crown * 1.07, crown * 1.09, crown * 1.05], "detail", sides=n, colfn=plain(band))


def footing(m, rng, rad=0.45, n=6, h=0.09, vines=0, tint="#8a8078"):
    """Earth heaped round the foot of a pole, grass round it."""
    sd = V((rng.uniform(0, 60), 0, 0))
    lathe(m, (0, 0, 0), [(rad, -0.06), (rad * 0.8, h * 0.35), (rad * 0.4, h * 0.9), (0, h)], lambda co, nn: mulc(C(tint), 0.7 + 0.5 * noise.noise(co * 4 + sd)), "soil", n=12, bump=0.25, seed=sd.x)
    for k in range(n):
        tuft(m, rng, flat(k * math.tau / n + rng.uniform(-0.3, 0.3)) * rad * rng.uniform(0.7, 1.1), rng.uniform(0.25, 0.5), 2, "grass_tall" if k % 2 else "grass_short")
    for k in range(vines):
        a = rng.uniform(0, 6)
        vine(m, rng, flat(a) * rad * 0.5, flat(a + 0.3) * (rad + rng.uniform(0.6, 0.9)), 4, 0.36)


# ================================================================ tools of the farm

def blade_strip(m, pts, wide, up, tint="#7c7874", mat="metal_iron", t=0.006):
    """A curved blade: pts = its back, wide = how far the edge stands off at each point, up = its flat normal."""
    up = V(up).normalized()
    pts = [V(p) for p in pts]
    N = len(pts) - 1
    ed = []
    for i, p in enumerate(pts):
        d = (pts[min(N, i + 1)] - pts[max(0, i - 1)]).normalized()
        ed.append(p + up.cross(d).normalized() * wide[i])
    c, e = C(tint), C("#a8a49c")
    for i in range(N):
        for sg in (1, -1):
            o = up * t * sg
            q = [pts[i] + o, pts[i + 1] + o, ed[i + 1], ed[i]]
            nn = (q[1] - q[0]).cross(q[3] - q[0])
            nn = nn.normalized() if nn.length > 1e-12 else up
            cc = [mulc(c, 0.8 + 0.4 * noise.noise(p * 4)) for p in q[:2]] + [e, e]
            if nn.dot(up * sg) < 0:
                q, cc = q[::-1], cc[::-1]
            m.face([m.v(p) for p in q], [(p.x, p.y + p.z) for p in q], cc, mat, [up * sg] * 4)


def scythe(m, rng, at, r=ID, s=1.0, handles=True):
    """Scythe standing on its snath: at = its foot, 1.75 m high, the blade at the top reaching to +X (in r)."""
    q = M()
    pts = smooth([(0.05, 0, 0), (-0.05, 0, 0.5), (0.04, 0, 1.1), (0.0, 0, 1.75)], 2)
    withy(q, rng, pts, 0.024, "#9a8a74", 6)
    if handles:
        for z, sx in ((0.62, 1), (1.12, 1)):
            withy(q, rng, [(0, 0, z), (0.03, -0.17 * sx, z), (0.03, -0.19 * sx, z + 0.1)], 0.018, "#8a7a66", 5)
    b = bez((0.0, 0, 1.72), (0.5, 0, 1.86), (0.88, 0, 1.5), 7)
    blade_strip(q, b, [0.05, 0.09, 0.095, 0.09, 0.08, 0.06, 0.035, 0.0], (0, 1, 0))
    iron(q, [(0.0, 0, 1.62), (0.0, 0, 1.78)], 0.032, sides=6)
    into(m, q, at, r, s)


def sickle(m, rng, at, r=ID, s=1.0):
    """Sickle, 0.45 m: handle down along -Z from `at`, the hook above it."""
    q = M()
    tube(q, [V((0, 0, -0.14)), V((0, 0, 0.0))], [0.02, 0.016], "bark_dead", sides=6, colfn=plain("#8a7862"), cap0="flat")
    b = [V((0.15 - 0.17 * math.cos(a), 0, 0.12 + 0.17 * math.sin(a))) for a in [-0.75 + 3.6 * i / 9 for i in range(10)]]
    blade_strip(q, [V((0, 0, 0))] + b, [0.015, 0.03, 0.038, 0.04, 0.04, 0.036, 0.03, 0.024, 0.016, 0.008, 0.0], (0, 1, 0))
    into(m, q, at, r, s)


def fork(m, rng, a, d, ln=1.7, s=1.0, tines=3, wood=False):
    """Hay fork: a = the end of its handle, d = where its tines point."""
    R_ = aim(d, Y if abs(V(d).normalized().y) < 0.9 else UP)
    q = M()
    withy(q, rng, [(0, 0, 0), (0.015, 0, ln * 0.5), (0, 0, ln)], 0.021, "#94846e", 6)
    for k in range(tines):
        x = (k / (tines - 1) - 0.5) * 0.24
        p = [(0, 0, ln - 0.02), (x * 0.9, 0.0, ln + 0.04), (x * 1.05, 0.03, ln + 0.18), (x, 0.01, ln + 0.36)]
        if wood:
            withy(q, rng, p, 0.013, "#94846e")
        else:
            iron(q, p, [0.012, 0.011, 0.009, 0.002])
    into(m, q, a, R_, s)


def rake(m, rng, a, d, ln=1.6, up=UP):
    R_ = aim(d, up)
    q = M()
    withy(q, rng, [(0, 0, 0), (0.01, 0, ln)], 0.02, "#94846e", 6)
    withy(q, rng, [(-0.32, 0, ln), (0.32, 0, ln)], 0.022, "#8a7a66", 5)
    for k in range(7):
        withy(q, rng, [(-0.29 + k * 0.097, 0, ln), (-0.29 + k * 0.097, -0.1, ln + 0.01)], 0.01, "#a08e76", 3)
    into(m, q, a, R_)


def bag(m, rng, at, s=1.0, lean=(0, 0), tint="#b8ac94", full=1.0, lie=False, ears=True):
    """A corn sack, full and slumped, or lying."""
    sd = V((rng.uniform(0, 60), 0, 0))
    col = clothc(rng, tint, 0.5, 0.25)
    n = 14
    rows = [(0.0, 0.0), (0.2, 0.0), (0.25, 0.07), (0.255, 0.22), (0.235, 0.38 * full), (0.17, 0.5 * full), (0.075, 0.57 * full), (0.12, 0.63 * full), (0.17, 0.67 * full)]
    R_ = rot(x=math.pi / 2 * 0.96, z=rng.uniform(0, 6)) if lie else rot(x=lean[1], y=lean[0], z=rng.uniform(0, 6))
    at = V(at) + (UP * 0.2 * s if lie else V((0, 0, -0.02)))
    grid = []
    for q, z in rows:
        row = []
        for j in range(n):
            a = j * math.tau / n
            p = V((math.cos(a) * q, math.sin(a) * q * 0.82, z))
            p *= 1 + 0.3 * noise.noise(p * 4 + sd)
            tuck = smooth01((z - 0.36 * full) / (0.14 * full))  # the cloth is gathered into folds under the string and flares above it
            p.x *= 1 + 0.24 * tuck * math.cos(j * math.pi)
            p.y *= 1 + 0.24 * tuck * math.cos(j * math.pi)
            p += V((0.05, 0.02, 0)) * smooth01(z / 0.5) + V((0, 0, 0.05)) * (z > 0.6 * full) * math.sin(j * 1.9)
            p = R_ @ (p * s)
            if lie:
                p.z = max(-0.2 * s, p.z)
            row.append(at + p)
        grid.append(row)
    g = [[row[j % n] for j in range(n + 1)] for row in grid]
    mids = [sum(row, V((0, 0, 0))) / n for row in grid]
    ctr = mids[3]
    for part in (g[1:], [g[1], g[0]]):  # the picture is measured along the first row: never begin at a point
        sheet(m, part, "canvas", lambda co, t: mulc(col(co), 0.75 + 0.3 * smooth01((co.z - at.z) / (0.5 * s) + 0.4)), 0.8, outward=lambda c: c - ctr if (c - ctr).length > 0.0 else UP)
    lash(m, rng, mids[6], mids[7] - mids[6], 0.078 * s, 2, 0.011 * s)


def basket(m, rng, at, rad=0.26, h=0.26, fill=None, handle=True, r=ID, tint="#c8bca8"):
    """Willow basket; fill = colours of small things in it."""
    at = V(at)
    q = M()
    sd = V((rng.uniform(0, 60), 0, 0))
    out = lambda co, n: mulc(C(tint), (0.7 + 0.35 * noise.noise(co * 5 + sd)) * (0.7 + 0.3 * co.z / h))  # noqa: E731
    prof = [(0, 0.0), (rad * 0.72, 0.0), (rad * 0.86, h * 0.4), (rad, h), (rad * 0.93, h), (rad * 0.8, h * 0.35), (0, h * 0.3)]
    lathe(q, (0, 0, 0), prof, out, "wicker", n=14, bump=0.03, seed=sd.x)
    withy(q, rng, [flat(k * math.tau / 14) * rad * 0.98 + UP * (h + 0.005 * (-1) ** k) for k in range(15)], 0.02, "#9a8870", 5)
    if handle:
        withy(q, rng, [V((-rad, 0, h * 0.9)), V((-rad * 0.85, 0, h * 1.7)), V((0, 0, h * 2.15)), V((rad * 0.85, 0, h * 1.7)), V((rad, 0, h * 0.9))], 0.016, "#9a8870", 5)
    if fill:
        for k in range(9):
            p = flat(k * 2.4) * rad * 0.8 * math.sqrt((k + 0.4) / 9)
            ball(q, p + UP * (h * 0.95 + 0.05 * (1 - (p.length / rad) ** 2)), rad * rng.uniform(0.22, 0.3), C(rng.choice(fill), rng.uniform(0.85, 1.05)), "rind", 0.85, 1)
    into(m, q, at, r)


def person(m, rng, spec, at=(0, 0, 0), yaw=0.0, s=1.0):
    q = M()
    spec(q, rng)
    into(m, q, at, rot(z=yaw), s)


# ================================================================ the scarecrows

def cross(m, rng, h=2.0, z=1.68, a=(-1.05, 0.0), b=(1.05, 0.0), lean=(0, 0), y=0.05, r=0.045):
    """Pole and crossbar; a, b = (x, rise) of the bar's ends."""
    L_ = lambda x, zz: V((x + lean[0] * zz, y + lean[1] * zz, zz))  # noqa: E731
    pole(m, rng, L_(0, -0.3), L_(0.0, h), r)
    pole(m, rng, L_(a[0], z + a[1]), L_(b[0], z + b[1]), r * 0.72)
    lash(m, rng, L_(0, z), V((0.5, 0, 1)), r * 1.35, 3)


def rope_belt(m, rng, S, v, col=ROPE, n=14, thick=0.013, ends=True):
    pts = [S(k / n, v, 0.012) for k in range(n)]
    tube(m, pts + [pts[0]], [thick] * (n + 1), "detail", sides=4, colfn=plain(col))
    if ends:
        a = S(0.77, v, 0.02)
        for dx in (-0.03, 0.05):
            cordage(m, [a, a + V((dx, -0.03, -0.12)), a + V((dx * 1.6, -0.01, -0.27))], thick * 0.8, col)


def man_farmer(m, rng):
    """The farmer: the widest hat of the parish, a smock mended by somebody who is no longer there, arms resting on the bar."""
    ln = (0.03, 0.0)
    cross(m, rng, 2.02, 1.66, (-1.12, -0.04), (1.12, 0.05), ln)
    straws(m, rng, (0.02, 0, 0.72), (0, 0, -1), 14, 0.5, 0.35, 0.12, 2)
    S = loft(m, rng, body([(1.8, 0.075, 0.07), (1.74, 0.2, 0.12), (1.62, 0.29, 0.16), (1.35, 0.25, 0.17), (1.12, 0.2, 0.145), (1.0, 0.25, 0.18), (0.8, 0.3, 0.22), (0.58, 0.33, 0.25)], lean=ln), "homespun", "#8a8c80", 16, 0.12, 7, 0.16)
    rope_belt(m, rng, S, 0.575)
    stitched(m, rng, S, 0.68, 0.76, 0.11, 0.14, "#6c6a72")
    stitched(m, rng, S, 0.83, 0.4, 0.1, 0.12, "#a48e78", "sack")
    stitched(m, rng, S, 0.2, 0.42, 0.12, 0.16, "#6c5a54")
    for sx in (-1, 1):
        z = 0.045 * sx
        sleeve(m, rng, [(sx * 0.2 + 0.05, 0.02, 1.68), (sx * 0.62 + 0.05, 0.03, 1.66 + z * 0.5), (sx * 1.02 + 0.05, 0.05, 1.67 + z)], 0.125, 0.12, "#8a8c80", droop=0.2, straw=10)
    straws(m, rng, (0.05, -0.02, 1.8), (0, -0.5, 0.6), 8, 0.2, 0.9, 0.07, 0)
    cloth_ = clothc(rng, RED, 0)
    loft(m, rng, [(V((0.055, 0, 1.86)), V((0.085, 0, 0)), V((0, 0.08, 0))), (V((0.055, -0.01, 1.8)), V((0.15, 0, 0)), V((0, 0.13, 0))), (V((0.055, -0.02, 1.7)), V((0.2, 0, 0.0)), V((0, 0.16, -0.05)))], "homespun", RED, 12, 0.12, 5, 0.09, col=cloth_)
    head_sack(m, rng, (0.055, -0.03, 1.83), 1.05, "tired", rot(x=0.22, y=-0.1))
    hat(m, rng, (0.035, -0.005, 2.165), 0.46, 0.2, 0.185, rot(x=-0.16, y=-0.12), "straw", "#d8d0c2", "#4c3a36", 0.1, 0.35, n=20)
    # a sickle still in the cuff
    sickle(m, rng, (1.2, 0.02, 1.74), rot(y=1.7), 1.0)


def man_bride(m, rng):
    """The bride: she waited until the veil went grey. No face was ever drawn on her; arms a little open, dead flowers in one cuff."""
    cross(m, rng, 2.0, 1.6, (-0.8, -0.1), (0.8, -0.1))
    c = "#b0a898"
    S = loft(m, rng, body([(1.74, 0.06, 0.06), (1.67, 0.15, 0.1), (1.55, 0.21, 0.13), (1.36, 0.17, 0.12), (1.22, 0.14, 0.11), (1.08, 0.23, 0.2), (0.75, 0.38, 0.34), (0.4, 0.52, 0.48), (0.03, 0.66, 0.66)]), "canvas", c, 22, 0.13, 9, 0.12, col=clothc(rng, c, 0.75, 0.55), uv=0.8)
    rope_belt(m, rng, S, 0.5, "#7a6a70", 14, 0.016)
    for sx in (-1, 1):
        sleeve(m, rng, [(sx * 0.14, 0.02, 1.61), (sx * 0.5, -0.02, 1.5), (sx * 0.86, -0.12, 1.36)], 0.085, 0.15, c, "canvas", droop=0.22, straw=4, tear=0.14, col=clothc(rng, c, 0))
        twigs(m, rng, (sx * 0.9, -0.13, 1.34), (sx, -0.5, -0.5), 0.26, 4, 0.5)
    for k in range(6):  # the bouquet
        d = (V((0.3 + 0.12 * (k - 3), -0.5, 0.5 + 0.1 * (k % 2)))).normalized()
        withy(m, rng, [(0.88, -0.16, 1.3), V((0.88, -0.16, 1.3)) + d * 0.22, V((0.88, -0.16, 1.3)) + d * 0.34 - UP * 0.04], 0.007, "#5c5a48")
        ball(m, V((0.88, -0.16, 1.3)) + d * 0.35 - UP * 0.05, 0.032, C(["#4c3234", "#4c444a", "#5e5a50"][k % 3]), "detail", 0.8, 0)
    ribbon(m, rng, (0.9, -0.16, 1.27), 0.5, 0.05, RED, 0.9)
    head_sack(m, rng, (0, -0.02, 1.74), 0.95, "none", rot(x=0.3, z=0.12), "#c8c0ac", 0.0, 0.1, stitch=False)
    # the veil: over the crown, down the back, taken by the wind
    grid = []
    for i in range(9):
        t = i / 8
        row = []
        for j in range(8):
            u = j / 7 * 2 - 1
            if t < 0.3:
                k = t / 0.3
                p = V((u * 0.2, -0.17 + 0.2 * k, 2.08 + 0.05 * math.sin(k * math.pi)))
                p.z -= 0.2 * abs(u) ** 2.5 + 0.1 * (1 - k) ** 2
                p.x *= 1 + 0.05 * k
            else:
                k = (t - 0.3) / 0.7
                p = V((u * (0.2 + 0.3 * k), 0.05 + 0.16 * math.sin(min(1, k * 2.5) * math.pi / 2) + 0.3 * k, 2.08 - 0.15 * abs(u) ** 2 * (1 - k) - 1.35 * k ** 1.1))
                p += V((0.75 * k * k, 0.09 * math.sin(u * 5 + k * 3) * k, 0.3 * k * k))
                p.z += (rng.uniform(-0.12, 0.05) if i == 8 else 0)
            row.append(p)
        grid.append(row)
    vc = clothc(rng, "#c0bcb0", 0)
    sheet(m, grid, "canvas", lambda co, t: vc(co), 0.8, outward=lambda q: V((0, q.y + 0.02, 0.4)), back=C("#807c72"), skip=lambda i, j: (i, j) in ((2, 6), (5, 7), (5, 6)))
    n = 13
    for lay in range(2):  # wreath of thorn
        withy(m, rng, [V((math.cos(a) * 0.175, math.sin(a) * 0.18 - 0.05, 2.05 + 0.02 * math.sin(a * 3 + lay * 2) - 0.05 * math.sin(a))) for a in [k * math.tau / n for k in range(n + 1)]], 0.013, "#5c4c40")
    for k in range(9):
        a = k * math.tau / 9
        p = V((math.cos(a) * 0.175, math.sin(a) * 0.18 - 0.05, 2.05))
        withy(m, rng, [p, p + flat(a) * 0.07 + UP * rng.uniform(0.03, 0.1)], 0.008, "#5c4c40", 3)
        if k % 3 == 0:
            ball(m, p + flat(a) * 0.03 + UP * 0.02, 0.03, C("#5e5054"), "detail", 0.7, 0)


def man_priest(m, rng):
    """The priest: black cassock, the skull of a great bird, both arms lifted in a blessing nobody asked for."""
    cross(m, rng, 2.15, 1.72, (-0.45, 0.05), (0.45, 0.05))
    c = "#403e42"
    S = loft(m, rng, body([(1.93, 0.075, 0.075), (1.88, 0.09, 0.09), (1.83, 0.19, 0.12), (1.7, 0.24, 0.15), (1.4, 0.2, 0.15), (1.15, 0.19, 0.15), (0.8, 0.27, 0.23), (0.4, 0.36, 0.33), (0.06, 0.43, 0.42)]), "canvas", c, 18, 0.13, 8, 0.13)
    buttons(m, S, 0.75, [0.25 + 0.06 * k for k in range(8)], "#6a6052", 0.017)
    for sx in (-1, 1):
        a, b, e = V((sx * 0.17, 0.02, 1.78)), V((sx * 0.55, -0.02, 2.02)), V((sx * 0.86, -0.12, 2.52))
        pole(m, rng, a, e + (e - b) * 0.1, 0.028, segs=2, sides=5)
        sleeve(m, rng, [a, b, e], 0.115, 0.17, c, "canvas", droop=0.34, straw=3, tear=0.14, n=11, col=clothc(rng, c, 0))
        twigs(m, rng, e, (sx * 0.35, -0.15, 1), 0.42, 5, 0.95)
    # the stole
    for sx in (-1, 1):
        g = []
        for i in range(8):
            t = i / 7
            z = 1.86 - t * 1.12
            row = []
            for j in range(3):
                x = sx * (0.055 + 0.045 * j + 0.02 * t)
                v_ = [q for q in (1.93, 1.88, 1.83, 1.7, 1.4, 1.15, 0.8, 0.4)]
                dep = [0.075, 0.09, 0.12, 0.15, 0.15, 0.15, 0.23, 0.33]
                k = max(i_ for i_ in range(8) if v_[i_] >= z - 1e-6)
                y = dep[k] + (dep[min(7, k + 1)] - dep[k]) * ((v_[k] - z) / max(0.01, v_[k] - v_[min(7, k + 1)]))
                row.append(V((x, -y * 1.1 - 0.035, z - (rng.uniform(0, 0.06) if i == 7 else 0))))
            g.append(row)
        cc = clothc(rng, "#643a35", 0)
        sheet(m, g, "homespun", lambda co, t: mulc(cc(co), 1.35 if 0.8 < t < 0.9 else 1), 0.5, outward=lambda q: FRONT, back=C("#3c2824"))
    # wide collar and flat hat
    loft(m, rng, body([(1.95, 0.09, 0.09), (1.9, 0.2, 0.17), (1.83, 0.31, 0.24)]), "canvas", "#5c5a5c", 14, 0.08, 5, 0.06, col=clothc(rng, "#5a585c", 0))
    top = head_birdskull(m, rng, (0, -0.04, 1.93), 1.12, rot(x=0.38))
    hat(m, rng, (0, 0.02, top.z + 0.155), 0.36, 0.13, 0.14, rot(x=0.12), "canvas", "#38363a", "#4e2c28", 0.05, up=0.02, n=18)
    cordage(m, hang((-0.1, -0.17, 1.62), (0.1, -0.17, 1.62), 0.2, 6), 0.007)
    withy(m, rng, [(0, -0.2, 1.46), (0, -0.21, 1.26)], 0.014, "#a89c84")
    withy(m, rng, [(-0.06, -0.21, 1.4), (0.06, -0.21, 1.4)], 0.013, "#a89c84")


def man_child(m, rng):
    """The child: a grown man's coat, sleeves far too long, a pumpkin far too big, a doll tied to the cuff so that it is not lost."""
    cross(m, rng, 1.15, 0.98, (-0.62, 0.0), (0.62, 0.05), (-0.04, 0))
    c = "#6e6a66"
    S = loft(m, rng, body([(1.1, 0.06, 0.06), (1.05, 0.15, 0.1), (0.95, 0.21, 0.14), (0.75, 0.21, 0.16), (0.5, 0.25, 0.2), (0.16, 0.31, 0.25)], lean=(-0.04, 0)), "homespun", c, 14, 0.12, 6, 0.1)
    buttons(m, S, 0.76, (0.35, 0.52, 0.7), "#6c6250", 0.028)
    stitched(m, rng, S, 0.63, 0.66, 0.12, 0.17, "#7c5650")
    for sx in (-1, 1):
        sleeve(m, rng, [(sx * 0.13 - 0.03, 0.02, 1.0), (sx * 0.45 - 0.03, 0.02, 1.0 + 0.03 * sx), (sx * 0.66 - 0.03, -0.01, 0.94 + 0.05 * sx), (sx * 0.72 - 0.03, -0.03, 0.62 + 0.05 * sx)], 0.095, 0.11, c, droop=0.1, straw=0, tear=0.1, n=10)
    # legs of straw, little boots
    for sx in (-1, 1):
        straws(m, rng, (sx * 0.1, 0, 0.3), (0, 0, -1), 5, 0.3, 0.2, 0.05, 0)
    q = M()
    gourd(q, rng, (0, 0, 0), 0.28, "#b8b49c", "small", 0.82, 8, sides=24, rings=10, lit=False, deep=0.12)
    into(m, q, (-0.045, 0.0, 1.07), rot(x=-0.3, y=0.2, z=0.1))
    # a knitted scarf
    loft(m, rng, [(V((-0.045, 0, 1.13)), V((0.11, 0, 0)), V((0, 0.1, 0))), (V((-0.045, -0.01, 1.09)), V((0.15, 0, 0.02)), V((0, 0.14, 0))), (V((-0.045, 0, 1.04)), V((0.12, 0, 0)), V((0, 0.12, 0)))], "homespun", "#623e3a", 12, 0.05, 4, 0, None, col=clothc(rng, "#623e3a", 0))
    ribbon(m, rng, (0.05, -0.12, 1.08), 0.5, 0.09, "#623e3a", 0.7, "homespun")
    # the doll
    w = V((0.7, -0.03, 0.66))
    cordage(m, [w, w + V((0.02, -0.01, -0.12)), w + V((0.0, 0, -0.22))], 0.006)
    d = w - UP * 0.36
    straws(m, rng, d, (0, 0, -1), 6, 0.2, 0.5, 0.03, 0, 0.012)
    tube(m, [d + UP * 0.08, d, d - UP * 0.03], [0.022, 0.045, 0.03], "sack", sides=6, colfn=plain("#a89880"))
    for sx in (-1, 1):
        withy(m, rng, [d + UP * 0.05, d + V((sx * 0.11, 0, 0.07))], 0.012, "#b0a488")
    ball(m, d + UP * 0.12, 0.05, C("#c0b498"), "sack", 1, 1)


def man_soldier(m, rng):
    """The soldier who came home: a bucket for a helmet, a barrel lid for a shield, on parade still, though his pole is giving way."""
    ln = (0.13, 0.02)
    cross(m, rng, 1.95, 1.6, (-0.72, -0.1), (0.72, 0.1), ln, r=0.05)
    c, cc = "#7c7468", clothc(rng, "#7c7468", 0.5)
    straws(m, rng, (0.1, 0, 0.8), (0, 0, -1), 14, 0.55, 0.3, 0.13, 2)
    S = loft(m, rng, body([(1.75, 0.09, 0.09), (1.68, 0.24, 0.15), (1.52, 0.31, 0.2), (1.25, 0.28, 0.2), (1.08, 0.23, 0.17), (0.98, 0.29, 0.21), (0.7, 0.33, 0.25)], lean=ln), "sack", c, 16, 0.07, 8, 0.08, col=cc)
    # quilting lines, belt, torn tabard
    rope_belt(m, rng, S, 0.66, "#4c3c32", 14, 0.022, False)
    for sg, ln_ in ((-1, 0), (1, 1)):
        g = []
        for i in range(8):
            t = i / 7
            row = []
            for j in range(5):
                u = (0.75 if sg < 0 else 0.25) + (j / 4 - 0.5) * 0.23
                p = S(u, 0.12 + 0.85 * min(1, t * 1.0), 0.03)
                if i == 7:
                    p.z -= rng.uniform(0, 0.3)
                row.append(p)
            g.append(row)
        tc = clothc(rng, "#5e3c37", 0.3)
        sheet(m, g, "homespun", lambda co, t: tc(co), 0.6, outward=lambda q, sg=sg: V((0, sg, 0)), back=C("#3a2622"))
    for sx in (-1, 1):  # a sheaf sewn on the breast, pale
        p = S(0.75 + sx * 0.02, 0.35, 0.045)
        tube(m, [S(0.75, 0.55, 0.045), p, S(0.75 + sx * 0.05, 0.24, 0.045)], [0.009, 0.011, 0.005], "detail", sides=3, colfn=plain("#8c8268"))
    a = V((0.24, 0, 1.62))
    sleeve(m, rng, [V((-0.0, 0.0, 1.62)), (-0.32, -0.02, 1.5), (-0.42, -0.16, 1.2)], 0.12, 0.09, c, "sack", 0.05, straw=6)
    sleeve(m, rng, [V((0.42, 0.0, 1.66)), (0.76, -0.04, 1.66), (0.86, -0.22, 1.42)], 0.12, 0.09, c, "sack", 0.05, straw=6)
    # shoulder pieces of leather
    for x, z in ((0.0, 1.69), (0.42, 1.72)):
        lathe(m, (x, 0.0, z - 0.06), [(0.17, 0), (0.15, 0.07), (0.08, 0.12), (0, 0.13)], lambda co, n: mulc(C("#5e5046"), 0.7 + 0.4 * noise.noise(co * 9)), "hide", n=10, axis=(-0.4 if x < 0.2 else 0.4, 0, 1), bump=0.05)
    fork(m, rng, (0.93, -0.3, -0.05), (0.02, 0.05, 1), 1.75)
    # shield
    q = M()
    for k in range(6):
        x = -0.32 + 0.128 * k
        h = math.sqrt(max(0.02, 0.4 ** 2 - x * x))
        board(q, rng, (x, 0, -h), (x, 0, h * (0.55 if k == 4 else 1)), 0.122, 0.03, FRONT, "#8c8074", segs=1, rag=0.02)
    iron(q, [V((math.cos(a_) * 0.4, -0.005, math.sin(a_) * 0.4)) for a_ in [2.2 + k * 5.4 / 14 for k in range(15)]], 0.018)
    ball(q, (0, -0.03, 0), 0.075, C(RUST), "metal_rust", 1, 1)
    into(m, q, (-0.42, -0.33, 1.12), rot(x=-0.12, y=0.1, z=-0.25))
    straws(m, rng, (0.22, -0.02, 1.76), (0, -0.3, 1), 8, 0.16, 1.2, 0.08, 0)
    head_bucket(m, rng, (0.235, -0.02, 1.76), 1.05, rot(x=0.16, y=0.2, z=0.2))


def man_mother(m, rng):
    """The mother: a shawl, a headscarf, bent over the bundle in her arms. There is a turnip in the bundle, with a face."""
    pole(m, rng, (0.02, 0.12, -0.3), (0.0, 0.08, 1.55), 0.045)
    S = loft(m, rng, body([(1.42, 0.12, 0.12), (1.3, 0.24, 0.2), (1.1, 0.24, 0.2), (0.95, 0.22, 0.2), (0.7, 0.34, 0.33), (0.35, 0.44, 0.43), (0.02, 0.5, 0.5)]), "homespun", "#67646e", 18, 0.12, 9, 0.1)
    g = []  # apron
    for i in range(6):
        g.append([S(0.75 + (j / 4 - 0.5) * 0.26, 0.42 + 0.54 * i / 5, 0.025) - (UP * rng.uniform(0, 0.05) if i == 5 else V((0, 0, 0))) for j in range(5)])
    ac = clothc(rng, "#aaa290", 0.7)
    sheet(m, g, "homespun", lambda co, t: ac(co), 0.6, outward=lambda q: FRONT, back=C("#5c564c"))
    # arms round the bundle
    for sx in (-1, 1):
        sleeve(m, rng, [(sx * 0.22, 0.0, 1.33), (sx * 0.37, -0.12, 1.12), (sx * 0.2, -0.36, 1.03), (-sx * 0.06, -0.42, 1.08 + 0.05 * sx)], 0.11, 0.075, "#67646e", droop=0.07, straw=5, ln=0.18, col=clothc(rng, "#67646e", 0))
    # the bundle
    q = M()
    loft(q, rng, [(V((0.0, 0, -0.32)), V((0.03, 0, 0)), V((0, 0.03, 0))), (V((0, 0, -0.24)), V((0.09, 0, 0)), V((0, 0.08, 0))), (V((0, 0, -0.05)), V((0.13, 0, 0)), V((0, 0.12, 0))), (V((0, 0, 0.1)), V((0.12, 0, 0)), V((0, 0.12, 0))), (V((0, 0.02, 0.2)), V((0.125, 0, 0)), V((0, 0.115, 0.03))), (V((0, 0.08, 0.3)), V((0.1, 0, 0)), V((0, 0.05, 0.05)))], "homespun", "#bcb4a0", 12, 0.06, 4, 0.03, col=clothc(rng, "#bcb4a0", 0))
    head_turnip(q, rng, (0, -0.05, 0.1), 0.62, "small", rot(x=-0.35), top=False)
    for z in (-0.1, 0.03):
        lash(q, rng, (0, 0, z), UP, 0.125, 1, 0.012, RED)
    into(m, q, (0.03, -0.36, 1.2), rot(x=-0.75) @ rot(y=0.95))
    # shawl over the shoulders, points hanging
    sc = clothc(rng, "#7a5a56", 0)
    loft(m, rng, [(V((0, -0.05, 1.56)), V((0.12, 0, 0)), V((0, 0.12, 0.02))), (V((0, 0.0, 1.45)), V((0.23, 0, 0)), V((0, 0.2, 0.04))), (V((0, 0.03, 1.28)), V((0.35, 0, 0)), V((0, 0.29, 0.07))), (V((0, 0.05, 1.08)), V((0.4, 0, 0)), V((0, 0.32, 0.16)))], "homespun", RED, 18, 0.07, 7, 0.16, col=sc)
    hd = V((0, -0.14, 1.5))
    head_sack(m, rng, hd, 0.95, "tired", rot(x=0.62), "#c0b49c", 0.0)
    q = M()  # headscarf: over the crown, open at the face, tied under the chin
    n = 9
    grid = []
    for i in range(6):
        f = i / 5
        row = []
        for j in range(n):
            a = -0.5 + (math.pi + 1.0) * j / (n - 1)
            rr = 0.19 + 0.012 * math.sin(j * 2.3 + i) + 0.02 * (i == 0)
            yy = -0.13 + 0.3 * f
            k = math.sqrt(max(0.05, 1 - (max(0, f - 0.45) / 0.62) ** 2))
            row.append(V((math.cos(a) * rr * k, yy, 0.19 + math.sin(a) * rr * 1.06 * k)))
        grid.append(row)
    hc = clothc(rng, "#5c5a64", 0)
    sheet(q, grid, "homespun", lambda co, t: hc(co), 0.5, outward=lambda c_: c_ - V((0, -0.05, 0.16)), back=C("#2c2a2e"))
    ribbon(q, rng, (0.02, -0.12, 0.03), 0.2, 0.06, "#5c5a64", 1.2, "homespun")
    g = [[V(((j / 4 - 0.5) * (0.36 - 0.3 * i / 4), 0.13 + 0.05 * math.sin(i), 0.2 - 0.09 * i)) for j in range(5)] for i in range(5)]
    sheet(q, g, "homespun", lambda co, t: hc(co), 0.5, outward=lambda c_: Y, back=C("#2c2a2e"))
    into(m, q, hd, rot(x=0.62))


def man_gentleman(m, rng):
    """The gentleman, once the landlord: tall hat, tail coat. He stands with his back to you, and his face does as well not."""
    lean = (-0.05, 0.0)
    cross(m, rng, 2.05, 1.72, (-0.95, -0.12), (0.95, -0.02), lean, y=-0.03)
    c = "#434149"
    for sx in (-1, 1):  # trousers of sacking, empty
        sleeve(m, rng, [(sx * 0.1 - 0.05, 0, 1.0), (sx * 0.13 - 0.04, 0, 0.6), (sx * 0.15 - 0.02, -0.02, 0.2)], 0.12, 0.1, "#8e887a", droop=0, straw=6, ln=0.26, tear=0.12)
    S = loft(m, rng, body([(1.86, 0.08, 0.08), (1.8, 0.21, 0.13), (1.66, 0.28, 0.17), (1.35, 0.23, 0.16), (1.15, 0.2, 0.15), (1.0, 0.25, 0.18), (0.88, 0.27, 0.2)], lean=lean), "canvas", c, 16, 0.05, 6, 0.04)
    buttons(m, S, 0.71, (0.72, 0.9), "#6e6046", 0.024)
    buttons(m, S, 0.79, (0.72, 0.9), "#6e6046", 0.024)
    for sx in (-1, 1):  # tails towards us
        g = []
        for i in range(8):
            t = i / 7
            row = []
            for j in range(4):
                w = (0.24 - 0.1 * t)
                x = sx * (0.012 + w * j / 3 + 0.05 * t) - 0.06 + (0.2 if sx > 0 else 0.03) * t * t
                y = -0.17 * math.sqrt(max(0.02, 1 - (min(0.29, abs(x + 0.05)) / 0.3) ** 2)) - 0.05 - (0.3 if sx > 0 else 0.16) * t - 0.03 * math.sin(t * 6 + j + sx)
                row.append(V((x, y, 1.12 - 0.86 * t - 0.05 * j * (1 - t) + 0.14 * (j / 3) * t - (rng.uniform(0, 0.09) if i == 7 else 0))))
            g.append(row)
        tc = clothc(rng, c, 0.3)
        sheet(m, g, "canvas", lambda co, t: tc(co), 0.6, outward=lambda q: FRONT, back=C("#5a3834"))
    for sx in (-1, 1):
        z = -0.07 + 0.05 * sx
        sleeve(m, rng, [(sx * 0.18 - 0.085, 0, 1.73), (sx * 0.58 - 0.085, -0.02, 1.7 + z * 0.4), (sx * 0.88 - 0.085, -0.03, 1.72 + z)], 0.105, 0.085, c, "canvas", droop=0.12, straw=7, col=clothc(rng, c, 0))
        e = V((sx * 0.9 - 0.085, -0.03, 1.72 + z))
        loft(m, rng, [(e - V((sx * 0.1, 0, 0)), V((0, 0.1, 0)), V((0, 0, 0.1))), (e, V((0, 0.115, 0)), V((0, 0, 0.115)))], "homespun", "#8a7a62", 9, 0, 3, 0.02, col=clothc(rng, "#7c6c5a", 0))
    # high collar, neck wound in linen
    loft(m, rng, [(V((-0.09, 0, 1.8)), V((0.14, 0, 0)), V((0, 0.12, 0))), (V((-0.09, -0.015, 1.95)), V((0.165, 0, 0)), V((0, 0.14, 0.03)))], "canvas", c, 12, 0.03, 4, 0.02, col=clothc(rng, "#46444c", 0), gap=lambda i, j: j in (2, 3))
    q = M()
    gourd(q, rng, (0, 0, 0), 0.215, "#7c8c74", "tired", 1.05, 8, sides=24, rings=10, lit=True, deep=0.1, pear=0.18, stem_=False)
    into(m, q, (-0.09, 0, 1.86), rot(x=0.06, y=-0.17, z=0.22))
    q = M()  # stovepipe hat, its lid sprung
    hc = clothc(rng, "#3a383e", 0)
    k = lambda co, n: mulc(hc(co * 3), 0.85 + 0.2 * n.z)  # noqa: E731
    lathe(q, (0, 0, 0), [(0.15, 0.0), (0.145, 0.12), (0.152, 0.24), (0.17, 0.4), (0.0, 0.415)], k, "canvas", n=14, bump=0.05, seed=3)
    hat(q, rng, (0, 0, 0), 0.27, 0.05, 0.145, ID, "canvas", "#3a383e", None, 0.03, n=16)
    tube(q, [V((0, 0, z)) for z in (0.02, 0.05, 0.08)], [0.155, 0.158, 0.153], "detail", sides=14, colfn=plain("#4e2c28"))
    into(m, q, (-0.155, 0.0, 2.255), rot(x=0.03, y=-0.27))
    q = M()
    withy(q, rng, [(0, 0, -0.95), (0.01, 0, 0.0), (0.03, 0, 0.05), (0.08, 0, 0.06), (0.1, 0, 0.02)], 0.016, "#5c4c40", 5)
    into(m, q, (0.72, -0.05, 1.62), rot(y=0.06))


def man_carrier(m, rng):
    """The water carrier: a yoke is all the crossbar he needs. One pail has lost its bottom; he has not noticed."""
    pole(m, rng, (0, 0.05, -0.3), (0, 0.05, 1.72), 0.05)
    c = "#8c7c6c"
    cc = clothc(rng, c, 0.6)
    straws(m, rng, (0, 0, 0.62), (0, 0, -1), 12, 0.45, 0.4, 0.14, 2)
    S = loft(m, rng, body([(1.62, 0.09, 0.09), (1.55, 0.2, 0.14), (1.4, 0.27, 0.18), (1.12, 0.25, 0.19), (0.95, 0.23, 0.18), (0.72, 0.29, 0.23), (0.48, 0.32, 0.27)]), "sack", c, 16, 0.12, 7, 0.15, col=cc)
    rope_belt(m, rng, S, 0.62)
    stitched(m, rng, S, 0.79, 0.8, 0.13, 0.17, "#6a6c74")
    # the yoke, hollowed for a neck
    y = [(-1.12, 0.02, 1.52), (-0.7, 0.02, 1.62), (-0.28, 0.04, 1.6), (0, 0.06, 1.55), (0.28, 0.04, 1.6), (0.7, 0.02, 1.62), (1.12, 0.02, 1.52)]
    q = smooth(y, 2)
    tube(m, q, [0.03 + 0.035 * math.exp(-(p.x / 0.5) ** 2) for p in q], "bark_dead", sides=7, colfn=log_col(rng, "#a09078", 0.2), cap0="flat", cap1="flat")
    for sx in (-1, 1):
        sleeve(m, rng, [(sx * 0.2, 0.0, 1.46), (sx * 0.5, -0.03, 1.38), (sx * 0.74, -0.04, 1.56), (sx * 0.8, -0.05, 1.7)], 0.115, 0.085, c, "sack", 0.12, straw=6, ln=0.2, col=clothc(rng, c, 0))
        e = V((sx * 1.08, 0.02, 1.5))
        zb = 0.52 if sx < 0 else 0.62
        cordage(m, [e, e + V((0.01, 0, -0.3)), V((e.x + 0.02, 0.02, zb + 0.3 + 0.12))], 0.011)
        b = V((e.x + 0.02, 0.02, zb))
        for k in (-1, 1):
            cordage(m, [b + UP * 0.42, b + V((k * 0.17, 0, 0.27))], 0.008)
        prof = [(0.0, 0.01), (0.13, 0.0), (0.17, 0.28), (0.158, 0.28), (0.12, 0.05), (0, 0.05)] if sx < 0 else [(0.118, 0.02), (0.13, 0.0), (0.17, 0.28), (0.158, 0.28), (0.12, 0.02)]
        wd = weathered(rng, "#8c7e70", 0.2)
        lathe(m, b, prof, lambda co, n, b=b: mulc(wd(co, n), 0.8 + 0.3 * (math.sin(math.atan2(co.y - b.y, co.x - b.x) * 9) > -0.7)), "planks", n=12, axis=(0.05 * sx, 0.03, 1))
        for z, rr in ((0.06, 0.143), (0.22, 0.165)):
            tube(m, [b + UP * (z - 0.015), b + UP * (z + 0.015)], [rr + 0.004, rr + 0.007], "metal_rust", sides=12, colfn=plain(RUST))
        if sx < 0:
            lathe(m, b, [(0.15, 0.2), (0, 0.2)], lambda co, n: C("#39473f"), "gloss_wet", n=10)
        else:
            straws(m, rng, b, (0, 0, -1), 4, 0.22, 0.5, 0.06, 0)
    hd = V((0, -0.05, 1.6))
    head_turnip(m, rng, hd, 1.12, "weeping", rot(x=0.3, z=-0.12), top=False)
    # hood
    hc = clothc(rng, "#5e6660", 0)
    q = M()
    n = 11
    grid = []
    for i in range(7):
        f = i / 6
        row = []
        for j in range(n):
            a = -0.75 + (math.pi + 1.5) * j / (n - 1)
            k = [1.08, 1.05, 1.0, 0.86, 0.62, 0.36, 0.1][i]
            p = V((math.cos(a) * 0.205 * k, -0.14 + [0, 0.08, 0.17, 0.25, 0.33, 0.42, 0.52][i], 0.2 + math.sin(a) * 0.215 * k + [0.0, 0.01, 0.0, -0.02, -0.06, -0.13, -0.22][i]))
            row.append(p + rand_unit(rng) * 0.007)
        grid.append(row)
    sheet(q, grid, "homespun", lambda co, t: hc(co), 0.5, outward=lambda c_: c_ - V((0, c_.y - 0.05, 0.18)), back=C("#2a2e2c"))
    into(m, q, hd, rot(x=0.3, z=-0.12))
    loft(m, rng, body([(1.7, 0.13, 0.14), (1.6, 0.24, 0.2), (1.44, 0.33, 0.25)]), "homespun", "#5e6660", 14, 0.08, 6, 0.1, col=hc)


MEN = [man_farmer, man_bride, man_priest, man_child, man_soldier, man_mother, man_gentleman, man_carrier]


def gen_strawman(rng, v):
    """Eight people made by those who missed them: farmer, bride, priest, child, soldier, mother, gentleman, water carrier."""
    m = M()
    person(m, rng, MEN[v], (0, 0, 0), [0.0, 0.1, 0, 0.15, 0, -0.1, 0, 0][v], [1.06, 1.05, 1.05, 1.05, 1.06, 1.05, 1.06, 1.08][v])
    footing(m, rng, 0.42 if v != 1 else 0.6, 6, 0.09, 1 if v in (0, 3, 7) else 0)
    return m


def plainman(m, rng, k, left, right, head, tint, lean=(0, 0), hatted=None, z=1.62, long=0.6, mat="homespun"):
    """A simple scarecrow for groups (about 1.1k triangles): left, right = where the cuffs end; head = sack / gourd / turnip / bucket / none."""
    L_ = lambda x, zz, y=0.0: V((x + lean[0] * zz, y + lean[1] * zz, zz))  # noqa: E731
    pole(m, rng, L_(0, -0.3, 0.05), L_(0, z + 0.3, 0.05), 0.04, sides=5, segs=2)
    S = loft(m, rng, body([(z + 0.12, 0.07, 0.07), (z + 0.05, 0.19, 0.12), (z - 0.15, 0.25, 0.16), (z - 0.5, 0.2, 0.15), (z - 0.75, 0.27, 0.22), (long, 0.33, 0.28)], lean=lean), mat, tint, 12, 0.13, 5, 0.16)
    rope_belt(m, rng, S, 0.6, n=10)
    if long > 0.4:
        straws(m, rng, L_(0, long + 0.1), (0, 0, -1), 7, 0.45, 0.35, 0.12, 1)
    for sx, e in ((-1, V(left)), (1, V(right))):
        a = L_(sx * 0.16, z)
        sleeve(m, rng, [a, a.lerp(e, 0.55) + V((0, 0, 0.03)), e], 0.115, 0.1, tint, mat, 0.15, n=8, straw=5, k=1, col=clothc(rng, tint, 0.0))
    hd = L_(0, z + 0.15, -0.03)
    hr = rot(x=0.25, y=lean[0] * 2 + k * 0.05)
    if head == "sack":
        head_sack(m, rng, hd, 1.0, ["tired", "wide", "one"][k % 3], hr)
    elif head == "gourd":
        q = M()
        gourd(q, rng, (0, 0, 0), 0.22, ["#8c9c94", "#6d7f58", "#b8b49c"][k % 3], ["tired", "hollow", "weeping"][k % 3], 0.85, 8, sides=20, rings=8, lit=False)
        into(m, q, hd, hr)
    elif head == "turnip":
        head_turnip(m, rng, hd, 1.05, "hollow", hr)
    elif head == "bucket":
        head_bucket(m, rng, hd, 0.95, hr)
    if hatted and head in ("sack", "turnip"):
        hat(m, rng, hd + hr @ V((0, 0, 0.285)), 0.38, 0.17, 0.165, hr @ rot(x=-0.25), hatted, "#d0c8ba" if hatted == "straw" else "#4a484c", "#4c3a36", 0.1, 0.3 * (k % 2), n=16)
    return S


def gen_strawman_broken(rng, v):
    """Fallen on his back among the leaves, one arm still up; the one without a head, which lies at his feet and looks at him; the one that has sat down against his own pole."""
    m = M()
    if v == 0:
        q = M()
        S = loft(q, rng, body([(1.72, 0.08, 0.07), (1.66, 0.2, 0.1), (1.5, 0.28, 0.13), (1.15, 0.24, 0.12), (0.9, 0.3, 0.14), (0.55, 0.36, 0.15)]), "homespun", "#84807a", 14, 0.12, 6, 0.18, col=clothc(rng, "#84807a", 0))
        rope_belt(q, rng, S, 0.6)
        stitched(q, rng, S, 0.7, 0.42, 0.1, 0.13, RED)
        for sx, e in ((-1, (-0.95, -0.02, 1.35)), (1, (0.62, -0.55, 1.95))):
            sleeve(q, rng, [(sx * 0.17, 0, 1.6), V((sx * 0.5, -0.05 - 0.15 * (sx > 0), 1.55 + 0.12 * (sx > 0))), e], 0.11, 0.1, "#84807a", droop=0.02, straw=8, col=clothc(rng, "#84807a", 0))
        twigs(q, rng, (0.63, -0.57, 1.97), (0.1, -0.5, 0.6), 0.3, 5, 0.7)
        straws(q, rng, (0, 0, 0.6), (0, 0, -1), 16, 0.6, 0.5, 0.2, 3)
        straws(q, rng, (0.05, -0.1, 1.3), (0.2, -1, 0), 10, 0.25, 0.8, 0.06, 1)
        pole(q, rng, (0.02, 0.12, 0.42), (0, 0.12, 1.75), 0.045, cap="flat")
        head_sack(q, rng, (0.03, -0.02, 1.74), 1.08, "wide", rot(x=0.25, y=0.45))
        into(m, q, (0.1, -1.0, 0.16), rot(x=-math.pi / 2 + 0.04, z=0.0))
        tube(m, [V((0.1, -1.1, -0.3)), V((0.1, -1.1, 0.25)), V((0.13, -1.08, 0.42))], [0.055, 0.052, 0.045], "bark_dead", sides=7, colfn=log_col(rng, POLE, 0.3), cap1="broken", rng=rng)
        hat(m, rng, (-0.75, 0.75, 0.03), 0.42, 0.18, 0.17, rot(x=0.1, y=0.1), "straw", "#c4bcae", "#4c3a36", 0.05, 0.4)
        for a, b in (((-0.9, -0.7, 0), (0.3, -0.35, 0.33)), ((1.0, 0.2, 0), (-0.1, 0.35, 0.33))):
            vine(m, rng, a, V(b) * V((1, 1, 0)).length * 0 + V((b[0], b[1], 0.0)), 5, 0.38)
        for k in range(7):
            tuft(m, rng, (rng.uniform(-0.9, 0.9), rng.uniform(-1.1, 1.0), 0), rng.uniform(0.25, 0.5), 2, "grass_tall")
    elif v == 1:
        plainman(m, rng, 0, (-1.0, 0, 1.5), (0.55, -0.2, 0.85), "none", "#6e7470", (0.05, 0), long=0.55)
        pole(m, rng, (-1.02, 0.05, 1.6), (0.2, 0.05, 1.68), 0.035)
        straws(m, rng, (0.09, 0, 1.74), (0, 0, 1), 16, 0.32, 0.6, 0.06, 2)
        q = M()
        gourd(q, rng, (0, 0, 0), 0.25, "#8c9c94", "weeping", 0.85, 9, sides=26, rings=10, lit=False, seat=False)
        into(m, q, (0.55, -0.72, 0.2), rot(x=-0.75, y=0.15, z=2.5))
        straws(m, rng, (0.5, -0.62, 0.06), (-0.2, 0.6, 0.1), 7, 0.25, 0.6, 0.05, 0)
        footing(m, rng, 0.45, 6)
        vine(m, rng, (0.2, -0.3, 0), (0.95, -0.9, 0), 5, 0.34)
    else:
        pole(m, rng, (0, 0.28, -0.3), (0.06, 0.34, 2.0), 0.05)
        pole(m, rng, (-0.7, 0.3, 1.5), (0.75, 0.32, 1.72), 0.035)
        lash(m, rng, (0.05, 0.33, 1.62), (0.6, 0, 1), 0.066, 3)
        for x in (-0.55, 0.6):  # what is left of the sleeves up there
            ribbon(m, rng, (x, 0.3, 1.6 + x * 0.1), 0.4, 0.09, "#6c6a72", 1.3, "homespun")
        c = "#77706a"
        S = loft(m, rng, [(V((0, -0.06, 1.0)), V((0.08, 0, 0)), V((0, 0.08, 0))), (V((0, -0.0, 0.93)), V((0.2, 0, 0)), V((0, 0.12, 0.05))), (V((0, 0.08, 0.78)), V((0.27, 0, 0)), V((0, 0.16, 0.04))), (V((0, 0.12, 0.45)), V((0.26, 0, 0)), V((0, 0.18, 0))),
                          (V((0, 0.1, 0.18)), V((0.32, 0, 0)), V((0, 0.26, 0))), (V((0, 0.05, 0.02)), V((0.4, 0, 0)), V((0, 0.36, 0)))], "homespun", c, 14, 0.08, 6, 0.0)
        for sx in (-1, 1):  # knees drawn up, arms about them
            sleeve(m, rng, [(sx * 0.13, 0.0, 0.16), (sx * 0.17, -0.34, 0.5), (sx * 0.15, -0.5, 0.26), (sx * 0.15, -0.58, 0.05)], 0.135, 0.09, "#8c8474", droop=0.0, straw=9, ln=0.25, tear=0.05)
            sleeve(m, rng, [(sx * 0.2, 0.02, 0.86), (sx * 0.36, -0.2, 0.6), (sx * 0.2, -0.5, 0.44), (-sx * 0.05, -0.56, 0.4 + sx * 0.03)], 0.1, 0.075, c, droop=0.04, straw=6, ln=0.2, col=clothc(rng, c, 0))
        head_sack(m, rng, (0, -0.1, 0.97), 1.05, "tired", rot(x=0.8, z=0.2), sag=0.05)
        hat(m, rng, (0.03, -0.32, 1.19), 0.37, 0.18, 0.165, rot(x=0.75, z=0.2), "homespun", "#4c4a4e", "#4c3a36", 0.08, 0.3)
        straws(m, rng, (0, 0.05, 0.05), (0, 1, 0.1), 10, 0.5, 1.2, 0.2, 2)
        footing(m, rng, 0.6, 7, 0.06)
    return m


def gen_strawman_row(rng, v):
    """A family on one long rail, cuffs sewn together, from the tallest to the smallest; three on a cart shaft, all looking the same way, away from the road."""
    m = M()
    if v == 0:
        xs, zs = [-2.0, -0.75, 0.42, 1.35], [1.66, 1.5, 1.22, 0.92]
        tints = ["#7c7a70", "#6c6a76", "#8c8070", "#70786e"]
        heads = ["sack", "turnip", "gourd", "sack"]
        for i, (x, z) in enumerate(zip(xs, zs)):
            q = M()
            sc = z / 1.62
            l_ = (-0.62, -0.03, 1.6 - 0.12 * (i > 0)) if i else (-0.95, -0.02, 1.2)
            r_ = (0.62, -0.03, 1.5) if i < 3 else (0.9, -0.1, 1.95)
            plainman(q, rng, i, l_, r_, heads[i], tints[i], (0.03 * (-1) ** i, 0), [None, None, None, None][i] if i else "straw", long=0.55)
            into(m, q, (x, rng.uniform(-0.04, 0.04), 0), rot(z=rng.uniform(-0.12, 0.12)), sc)
            for k in range(3):
                tuft(m, rng, (x + rng.uniform(-0.35, 0.35), rng.uniform(-0.3, 0.3), 0), rng.uniform(0.25, 0.45), 2, "grass_tall")
        pole(m, rng, (-2.7, 0.09, 1.66), (0.0, 0.09, 1.44), 0.035)
        pole(m, rng, (-0.3, 0.09, 1.42), (1.95, 0.09, 0.98), 0.032)
        for x, z in ((-1.36, 1.55), (-0.13, 1.36), (0.9, 1.06)):
            lash(m, rng, (x, -0.02, z), X, 0.11, 3, 0.012, RED)
    else:
        pole(m, rng, (-2.1, 0.08, 1.52), (2.05, 0.08, 1.74), 0.055, "#8c8072", segs=5)
        for i, x in enumerate((-1.42, 0.05, 1.45)):
            q = M()
            plainman(q, rng, i + 1, (-0.6, -0.02, [1.05, 1.5, 1.1][i]), (0.6, -0.02, [1.45, 1.05, 1.5][i]), ["bucket", "sack", "sack"][i], ["#7a6e60", "#5c5a64", "#80786c"][i], (0.05 * (i - 1), 0.0), [None, "homespun", "straw"][i], long=[0.5, 0.35, 0.6][i], mat="canvas" if i == 1 else "homespun")
            into(m, q, (x, 0, 0), rot(z=0.75))
            for k in range(3):
                tuft(m, rng, (x + rng.uniform(-0.35, 0.35), rng.uniform(-0.3, 0.3), 0), rng.uniform(0.25, 0.45), 2, "grass_tall")
        for x in (-2.0, 1.95):
            pole(m, rng, (x, 0.1, -0.3), (x, 0.1, 1.85), 0.05)
    return m


def gen_strawman_circle(rng, v):
    """Seven of them holding hands about an empty chair. There is an eighth pole, with nobody on it."""
    m = M()
    n, R_ = 8, 1.95
    tints = ["#7c7a70", "#5e5c66", "#8c8070", "#70786e", "#6a5452", "#86827a", "#5a6058"]
    heads = ["sack", "gourd", "turnip", "sack", "bucket", "gourd", "sack"]
    sizes = [1.02, 0.94, 0.86, 1.05, 0.98, 0.66, 0.96]
    gap = 7  # towards the front, where the road comes
    for i in range(n):
        a = -math.pi / 2 + (i - gap) * math.tau / n
        p = flat(a) * R_
        yaw = a - math.pi / 2  # front looks to the middle
        if i == gap:
            pole(m, rng, p - UP * 0.3, p + V((0.05, 0.05, 1.95)), 0.05)
            pole(m, rng, p + V((-0.55, 0, 1.55)), p + V((0.6, 0, 1.63)), 0.035)
            ribbon(m, rng, p + V((0.4, 0, 1.6)), 0.55, 0.08, RED, 1.0, "homespun")
            continue
        q = M()
        z = 1.42 / sizes[i]
        plainman(q, rng, i, (-0.72 / sizes[i], -0.26 / sizes[i], z if i != 0 else 1.0), (0.72 / sizes[i], -0.26 / sizes[i], z if i != 6 else 1.0), heads[i], tints[i], (rng.uniform(-0.04, 0.04), -0.03), ["straw", None, None, "homespun", None, None, "straw"][i], long=[0.55, 0.2, 0.5, 0.6, 0.5, 0.4, 0.6][i])
        into(m, q, p, rot(z=yaw), sizes[i])
        tuft(m, rng, p + flat(a) * 0.3, rng.uniform(0.3, 0.5), 3, "grass_tall")
    # the chair, a shawl over its back
    cr = rot(z=0.12)
    c = lambda x, y, z: cr @ V((x, y, z))  # noqa: E731
    for sx in (-1, 1):
        withy(m, rng, [c(sx * 0.21, -0.2, -0.04), c(sx * 0.2, -0.2, 0.46)], 0.024, "#8a7a66", 6)
        withy(m, rng, [c(sx * 0.2, 0.2, -0.04), c(sx * 0.2, 0.2, 0.5), c(sx * 0.19, 0.27, 1.02)], 0.024, "#8a7a66", 6)
        withy(m, rng, [c(sx * 0.2, -0.2, 0.2), c(sx * 0.2, 0.2, 0.22)], 0.013, "#8a7a66")
    for k in range(4):
        board(m, rng, c(-0.23, -0.17 + 0.115 * k, 0.47), c(0.23, -0.17 + 0.115 * k, 0.47), 0.11, 0.022)
    for z in (0.68, 0.8, 0.92):
        board(m, rng, c(-0.2, 0.2 + (z - 0.5) * 0.13, z), c(0.2, 0.2 + (z - 0.5) * 0.13, z), 0.07, 0.018, Y)
    g = [[c(-0.17 + 0.09 * i, 0.27 - 0.09 * math.cos(math.pi * min(1, j / 3)) * (1 if j else 1) + 0.01 * math.sin(i * 2), 1.05 - 0.13 * abs(j - 1.5) ** 1.1 - (0.05 * (i % 2) if j in (0, 5) else 0)) for i in range(5)] for j in range(6)]
    sheet(m, g, "homespun", lambda co, t: C("#6a4a46"), 0.5, outward=lambda q: q - c(0, 0.26, 0.7), back=C("#38302c"))
    ball(m, c(0.0, -0.02, 0.55), 0.075, C("#8c9c94"), "rind", 0.8, 1)
    disc(m, (0, 0, 0.0), 1.15, C("#4a4238"), wob=0.2, seed=2.0)
    return m


# ================================================================ the pumpkin farm

PK = ("#4e5e40", "#84928c", "#66745a", "#aaa690", "#74827c")  # dusky green, slate, sage, bone
ORANGE = "#6c4c3a"


def gen_patch_lantern(rng, v):
    """Carved pumpkins with a candle inside: on the bare ground, on a stump, on a post, two on top of each other, one hung from a crook, one fallen in with age."""
    m = M()
    if v == 0:
        gourd(m, rng, (0, 0, 0), 0.36, PK[0], "tired", 0.78, 10, sides=30, rings=12, lid=True)
        vine(m, rng, (0.25, 0.1, 0), (0.95, 0.3, 0), 4, 0.36)
        for k in range(3):
            tuft(m, rng, flat(k * 2.1 + 0.6) * 0.4, 0.3, 2, "grass_short")
    elif v == 1:
        c = log_col(rng, "#8c8072", 0.5)
        tube(m, [V((0, 0, -0.1)), V((0, 0, 0.1)), V((0.01, 0, 0.42))], [0.36, 0.28, 0.25], "bark_dead", sides=10, colfn=c, cap1="flat", rfn=lambda i, t: 1 + 0.1 * math.sin(t * 4))
        gourd(m, rng, (0.01, -0.02, 0.43), 0.29, PK[3], "hollow", 0.85, 8, sides=30, rings=12)
        tube(m, [V((-0.17, -0.12, 0.43)), V((-0.17, -0.12, 0.5))], [0.035, 0.028], "detail", sides=6, colfn=plain("#b8a888"), cap1="flat", cap_mat="detail")
        for k in range(5):
            tuft(m, rng, flat(k * 1.3 + 0.2) * 0.38, 0.35, 2, "grass_tall")
    elif v == 2:
        pole(m, rng, (0, 0, -0.3), (0.05, 0.02, 1.35), 0.065, sides=8)
        for k in range(3):
            a = k * 2.1 + 0.5
            withy(m, rng, [(0.045, 0.02, 1.2), V((0.05, 0.02, 1.27)) + flat(a) * 0.14, V((0.05, 0.02, 1.4)) + flat(a) * 0.22], 0.016)
        lash(m, rng, (0.045, 0.02, 1.2), UP, 0.08, 3)
        gourd(m, rng, (0.05, 0.0, 1.36), 0.27, PK[1], "weeping", 0.82, 9, sides=30, rings=12)
        ribbon(m, rng, (0.1, -0.05, 1.18), 0.4, 0.06, RED, 0.8)
        for k in range(4):
            tuft(m, rng, flat(k * 1.6) * 0.15, 0.4, 2, "grass_tall")
    elif v == 3:
        gourd(m, rng, (0, 0, 0), 0.42, PK[2], "old", 0.7, 10, sides=30, rings=12, stem_=False)
        q = M()
        gourd(q, rng, (0, 0, 0), 0.27, ORANGE, "small", 0.8, 8, sides=26, rings=10)
        into(m, q, (0.03, -0.01, 0.53), rot(y=0.1, z=0.4))
        for k in range(4):
            leaf(m, rng, flat(k * 1.6 + 0.8) * 0.4, 0.34)
    elif v == 4:
        q = smooth([(0.42, 0.05, -0.3), (0.4, 0.05, 0.9), (0.33, 0.03, 1.7), (0.05, 0.0, 2.05), (-0.22, 0, 1.86)], 2)
        tube(m, q, taper(len(q), 0.055, 0.025), "bark_dead", sides=7, colfn=log_col(rng, "#847868", 0.3), cap1="flat")
        for k in range(3):
            a = k * math.tau / 3 + 0.5
            cordage(m, [(-0.2, 0, 1.88), V((-0.2, 0, 1.6)) + flat(a) * 0.12, V((-0.2, 0, 1.4)) + flat(a) * 0.235, V((-0.2, 0, 1.2)) + flat(a) * 0.16, (-0.2, 0, 1.13)], 0.009)
        gourd(m, rng, (-0.2, 0, 1.14), 0.22, PK[4], "tired", 0.95, 8, sides=28, rings=11, pear=0.15)
        straws(m, rng, (-0.2, 0, 1.13), (0, 0, -1), 6, 0.22, 0.4, 0.02, 0)
        for k in range(4):
            tuft(m, rng, (0.42 + rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0), 0.4, 2, "grass_tall")
    else:
        gourd(m, rng, (0, 0, 0), 0.44, PK[1], "crooked", 0.6, 11, sides=30, rings=12, rotten=0.55, stem_=False)
        for k in range(3):
            x, y = [(0.55, -0.15), (0.45, 0.25), (-0.5, 0.2)][k]
            h = [0.12, 0.2, 0.09][k]
            tube(m, [V((x, y, 0)), V((x, y, h))], [0.045, 0.036], "detail", sides=6, colfn=plain("#b8a888"), cap1="flat", cap_mat="detail")
            if k < 2:
                tube(m, [V((x, y, h + 0.01)), V((x, y, h + 0.03)), V((x + 0.01, y, h + 0.08))], [0.006, 0.014, 0.002], "glow_candle", sides=5, colfn=plain("#ffdca0"))
        for k in range(4):
            tuft(m, rng, flat(k * 1.5 + 0.3) * 0.5, 0.3, 2, "grass_short")
    return m


def pile(m, rng, n, rad, r0=(0.2, 0.32), at=(0, 0, 0), layers=3, faces=(), lite=True):
    """Pumpkins heaped up; faces = {index: face}."""
    k = 0
    at = V(at)
    for lay in range(layers):
        cnt = max(1, round(n * (1 - lay / layers) ** 1.3 * 0.56))
        rr = rad * (1 - lay / layers) * (0.86 if lay else 1)
        for i in range(cnt):
            if k >= n:
                return
            q = flat(i * math.tau / cnt + lay * 0.7 + rng.uniform(-0.15, 0.15)) * rr * (rng.uniform(0.75, 1.0) if cnt > 3 else 0.5 if cnt > 1 else 0)
            r = rng.uniform(*r0) * (1 - 0.1 * lay)
            c = ORANGE if k % 9 == 4 else rng.choice(PK)
            g = M()
            f = dict(faces).get(k)
            gourd(g, rng, (0, 0, 0), r, c, f, rng.uniform(0.65, 0.9), rng.randint(7, 10), sides=24 if f else 16, rings=9 if f else 6, seat=False, stem_=k % 2 == 0)
            t = 0.35
            into(m, g, at + q + UP * (r * 0.68 + lay * (r0[0] + r0[1]) * 0.58), rot(x=rng.uniform(-t, t), y=rng.uniform(-t, t), z=0 if f else rng.uniform(0, 6)))
            k += 1
        if cnt > 4 and k < n and lay == 0:  # the hidden core
            ball(m, at + UP * r0[0] * 0.35, rr * 0.55, C("#4a5038"), "rind", 0.6, 1)


def gen_patch_heap(rng, v):
    """Heaps of the harvest nobody fetched: a proud one, one on a bed of straw with a face in it, one rotting into the ground, the last few with a fork."""
    m = M()
    if v == 0:
        pile(m, rng, 17, 1.0, (0.24, 0.36), layers=3)
    elif v == 1:
        sd = V((rng.uniform(0, 50), 0, 0))
        lathe(m, (0, 0, 0), [(1.25, -0.04), (1.1, 0.06), (0.7, 0.16), (0, 0.2)], lambda co, n: mulc(C(STRAW), 0.75 + 0.6 * noise.noise(co * 3 + sd)), "straw", n=16, bump=0.2, seed=1)
        pile(m, rng, 11, 0.8, (0.22, 0.33), (0, 0, 0.12), 2, [(0, "tired"), (4, "hollow")])
        for k in range(10):
            a = k * math.tau / 10
            straws(m, rng, flat(a) * 1.0 + UP * 0.03, flat(a) + UP * 0.15, 4, 0.4, 0.6, 0.1, 1)
    elif v == 2:
        for k in range(7):
            q = flat(k * 2.4) * 0.3 * math.sqrt(k + 0.5)
            g = M()
            gourd(g, rng, (0, 0, 0), rng.uniform(0.26, 0.4), rng.choice(PK), None, 0.62, 9, sides=18, rings=8, rotten=[0.9, 0.2, 0.7, 0.4, 0.9, 0.0, 0.6][k], stem_=k % 3 == 0)
            into(m, g, q, rot(z=k))
        disc(m, (0, 0, 0), 1.05, C("#3a3428"), seed=4)
        for k in range(12):
            q = flat(k * 2.4 + 1) * rng.uniform(0.35, 1.0)
            h = rng.uniform(0.08, 0.16)
            tube(m, [q, q + UP * h], [0.012, 0.009], "detail", sides=4, colfn=plain("#a8a28c"))
            lathe(m, q + UP * h, [(0.045, -0.02), (0.035, 0.015), (0, 0.03)], lambda co, n: C("#8c8674"), "detail", n=6)
        for k in range(7):
            tuft(m, rng, flat(k * 0.9) * rng.uniform(0.9, 1.15), 0.4, 2, "grass_tall")
    else:
        pile(m, rng, 5, 0.42, (0.22, 0.34), (-0.2, 0, 0), 2)
        gourd(m, rng, (0.75, -0.35, 0), 0.24, PK[1], None, 0.8, 8, sides=16, rings=7)
        fork(m, rng, (0.35, 0.5, 1.3), (0.1, -0.12, -1), 1.05)
        basket(m, rng, (0.62, 0.35, 0), 0.27, 0.26, None, True, rot(x=-1.2, z=0.8) if False else rot(z=0.6))
        q = M()
        hat(q, rng, (0, 0, 0), 0.36, 0.17, 0.16, ID, "straw", "#c4bcae", "#4c3a36", 0.08, 0.3)
        into(m, q, (0.36, 0.5, 1.2), rot(x=0.3, y=0.35))
        for k in range(5):
            tuft(m, rng, flat(k * 1.3) * 0.7, 0.35, 2, "grass_tall")
    return m


def cartwheel(m, rng, c, r=ID, rad=0.5, n=8, tint="#8e8274", broken=0):
    """A heavy farm wheel in the XZ plane of r: felloes, spokes, nave (about 330 triangles)."""
    c = V(c)
    at = lambda a, q, y=0.0: c + r @ V((math.cos(a) * q, y, math.sin(a) * q))  # noqa: E731
    seg = 16
    co_ = C(tint, rng.uniform(0.85, 1.05))
    sd = V((rng.uniform(0, 50), 0, 0))
    hue = lambda p: mulc(co_, (0.8 + 0.45 * noise.noise(p * 5 + sd)) * (0.7 + 0.3 * min(1, max(0, p.z) / 0.5)))  # noqa: E731
    w, t = 0.05, rad * 0.16
    for k in range(seg - broken):
        a, b = k * math.tau / seg, (k + 1) * math.tau / seg
        for (r0, y0), (r1, y1), nn in (((rad - t, -w), (rad, -w), (0, -1, 0)), ((rad, w), (rad - t, w), (0, 1, 0)), ((rad, -w), (rad, w), None), ((rad - t, w), (rad - t, -w), -1)):
            q = [at(a, r0, y0), at(b, r0, y0), at(b, r1, y1), at(a, r1, y1)]
            mid = (a + b) / 2
            n_ = r @ V(nn) if isinstance(nn, tuple) else r @ V((math.cos(mid), 0, math.sin(mid))) * (nn or 1)
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(n_) < 0:
                q = q[::-1]
            m.face([m.v(p) for p in q], [(0.02 + 0.1 * (i in (1, 2)), k * 0.35 + 0.3 * (i > 1)) for i in range(4)], [hue(p) for p in q], "metal_rust" if nn is None else "planks", [n_] * 4)
    for k in range(n):
        a = (k + 0.35) * math.tau / n
        end = rad - t * 0.7
        if broken and a > math.tau * (seg - broken) / seg:
            end *= rng.uniform(0.4, 0.75)
        tube(m, [at(a, 0.05), at(a, end)], [0.03 * rad / 0.5, 0.023 * rad / 0.5], "planks", sides=4, tex_w=0.4, colfn=lambda f, th, p: hue(p))
    ax = r @ V((0, 1, 0))
    tube(m, [c - ax * 0.12, c - ax * 0.05, c + ax * 0.05, c + ax * 0.12], [0.055, 0.095, 0.095, 0.055], "planks", sides=8, tex_w=0.4, colfn=lambda f, th, p: hue(p), cap0="flat", cap1="flat", cap_mat="planks")


def gen_patch_cart(rng, v):
    """The harvest cart heaped to the rails; the same cart a year later, one wheel gone, its load rolled out into the grass."""
    m = M()
    q = M()
    L_, w = 1.05, 0.62
    for k in range(6):
        y = -w + 0.21 * (k + 0.5)
        board(q, rng, (-L_, y, 0), (L_, y, 0), 0.2, 0.035, UP, rag=0.03)
    for y in (-w, w):  # rails and stakes
        for z in (0.16, 0.4):
            board(q, rng, (-L_, y, z), (L_, y, z - 0.02), 0.15, 0.028, Y)
        for x in (-0.95, 0, 0.95):
            board(q, rng, (x, y * 1.05, -0.08), (x * 1.06, y * 1.16, 0.58), 0.07, 0.05, Y)
    for x in (L_,):
        for z in (0.16, 0.38):
            board(q, rng, (x, -w, z), (x, w, z), 0.17, 0.028, X)
    for y in (-0.42, 0.42):  # shafts
        withy(q, rng, [(1.0, y, -0.07), (-1.0, y, -0.07), (-1.9, y * 0.9, 0.02), (-2.6, y * 0.72, 0.0)], 0.045, "#8c8072", 6)
    withy(q, rng, [(0.1, -0.86, -0.17), (0.1, 0.86, -0.17)], 0.045, "#7c7064", 6)
    ld = M()
    pile(ld, rng, 13 if v == 0 else 4, 0.68, (0.21, 0.31), (0, 0, 0), 2, [(1, "tired")] if v == 0 else [])
    if v == 0:
        ld2 = M()
        into(ld2, ld, (0, 0, 0), Matrix(((1.15, 0, 0), (0, 0.7, 0), (0, 0, 1))))
        into(q, ld2, (0.05, 0, 0.02))
        for x in (-0.8, 0.5):
            straws(q, rng, (x, -0.5, 0.08), (0.2 * x, -0.8, -0.3), 6, 0.35, 0.9, 0.1, 1)
        into(m, q, (0, 0, 0.85), rot(y=0.05))
        for sy in (-1, 1):
            cartwheel(m, rng, (0.1, sy * 0.78, 0.62), rot(z=0.03 * sy, y=0.4), 0.63)
        pole(m, rng, (-2.4, 0.0, -0.05), (-2.42, 0, 0.92), 0.04)
        bag(m, rng, (1.45, -0.35, 0), 0.9)
    else:
        into(q, ld, (0.45, 0.2, 0.02), ID, 0.9)
        into(m, q, (0, 0, 0.62), rot(x=0.3, y=0.12, z=0.05))
        cartwheel(m, rng, (0.1, 0.82, 0.55), rot(x=0.12, z=0.05), 0.63)
        cartwheel(m, rng, (0.5, -1.25, 0.1), rot(x=math.pi / 2 - 0.1, z=0.4), 0.63, broken=4)
        for x, y, r_, f in ((-0.5, -1.2, 0.3, "weeping"), (-0.95, -0.75, 0.22, None), (1.2, -0.85, 0.26, None), (-0.15, -1.75, 0.2, None), (1.3, -1.6, 0.3, None)):
            gourd(m, rng, (x, y, 0), r_, rng.choice(PK), f, 0.75, 8, sides=26 if f else 16, rings=10 if f else 7, lit=False, stem_=x < 0)
        for a, b in (((-1.3, -0.6, 0), (-0.2, -0.9, 0)), ((1.4, 0.4, 0), (0.6, -0.8, 0))):
            vine(m, rng, a, b, 5, 0.36)
    for k in range(8):
        tuft(m, rng, (rng.uniform(-1.4, 1.4), rng.choice([-1, 1]) * rng.uniform(0.6, 1.0), 0), 0.4, 2, "grass_tall")
    return m


def fence_rail(m, rng, a, b, z, r=0.04):
    pole(m, rng, V(a) + UP * z, V(b) + UP * (z + rng.uniform(-0.05, 0.05)), r, sides=6)


def gen_patch_fence(rng, v):
    """Three metres of the patch's fence: split rails with a pumpkin on a post; one the vines have climbed; one that gave way, a scythe left on it."""
    m = M()
    L_ = 3.0
    xs = (-L_ / 2, 0, L_ / 2)
    for i, x in enumerate(xs):
        if v == 2 and i == 1:
            pole(m, rng, (x, 0.0, -0.2), (x - 0.35, -0.45, 0.62), 0.06, sides=7)
            continue
        pole(m, rng, (x, 0, -0.35), (x + rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 1.12 + 0.1 * (i % 2)), 0.062, sides=7)
    if v < 2:
        for z in (0.45, 0.88):
            for i in (0, 1):
                fence_rail(m, rng, (xs[i] - 0.12, 0.07 * (-1) ** i, 0), (xs[i + 1] + 0.12, 0.07 * (-1) ** i, 0), z)
                lash(m, rng, (xs[i + 1] if i else 0, 0.0, z), (0.6, 0, 1), 0.085, 2)
    else:
        fence_rail(m, rng, (-1.6, 0.07, 0), (0.05, 0.0, 0), 0.9)
        pole(m, rng, (-1.62, -0.07, 0.45), (-0.2, -0.4, 0.05), 0.04)
        pole(m, rng, (0.0, -0.25, 0.06), (1.6, 0.05, 0.86), 0.04)
        pole(m, rng, (0.2, -0.75, 0.05), (1.55, -0.55, 0.05), 0.04)
    if v == 0:
        g = M()
        gourd(g, rng, (0, 0, 0), 0.24, PK[1], "tired", 0.8, 9, sides=28, rings=11)
        into(m, g, (0.02, 0, 1.2), rot(y=0.08, z=0.05))
        gourd(m, rng, (-0.85, -0.3, 0), 0.26, PK[0], None, 0.75, 9, sides=18, rings=8)
        gourd(m, rng, (0.95, -0.25, 0), 0.2, PK[3], None, 0.75, 8, sides=16, rings=7)
        vine(m, rng, (-0.9, -0.2, 0), (0.3, -0.45, 0), 5, 0.36)
    elif v == 1:
        for k in range(4):  # climbing vines
            x = -1.3 + k * 0.8
            pts = smooth([(x, -0.1, 0), (x + 0.15, -0.09, 0.4), (x + 0.1, -0.02, 0.9), (x + 0.45, -0.1, 0.98), (x + 0.75, -0.08, 0.75)], 2)
            tube(m, pts, [0.013] * len(pts), "detail", sides=4, colfn=plain("#5e6c44"))
            for j in range(9):
                p, _ = point_on(pts, 0.12 + j * 0.105)
                leaf(m, rng, p + V((0, -0.05 * (-1) ** j, 0)), rng.uniform(0.3, 0.44))
        for x, z, c in ((-0.55, 0.52, PK[2]), (0.75, 0.4, PK[3]), (1.2, 0.62, PK[0])):
            cordage(m, [(x, -0.09, z + 0.42), (x, -0.1, z + 0.2)], 0.012, "#5e6c44")
            gourd(m, rng, (x, -0.13, z), 0.13, c, None, 1.0, 7, sides=14, rings=7, pear=0.35, stem_=False)
    else:
        scythe(m, rng, (0.75, -0.42, -0.02), rot(x=-0.32, z=0.15) @ rot(y=0.05), 1.0)
        gourd(m, rng, (-0.5, -0.65, 0), 0.25, ORANGE, None, 0.7, 9, sides=18, rings=8, rotten=0.4)
        q = M()  # one glove on the post
        into(m, q, (0, 0, 0))
        ribbon(m, rng, (-1.45, -0.05, 1.05), 0.45, 0.09, "#6c6a72", 0.8, "homespun")
    for k in range(9):
        tuft(m, rng, (rng.uniform(-1.5, 1.5), rng.uniform(-0.2, 0.2), 0), rng.uniform(0.35, 0.6), 2, "grass_tall")
    return m


def gen_patch_arch(rng, v):
    """The way into the patch: withies bent over the path, vines and hanging gourds, two of them lit."""
    m = M()
    for y in (-0.55, 0.0, 0.55):
        for off in (-0.05, 0.05):
            q = [V((1.3 * math.cos(a) * (1 + 0.04 * math.sin(a * 5 + y)), y + off + 0.05 * math.sin(a * 3), -0.2 + 2.75 * math.sin(a) ** 0.75 if 0 < a < math.pi else -0.2)) for a in [math.pi * i / 14 for i in range(15)]]
            q[0].z = q[-1].z = -0.25
            withy(m, rng, q, 0.028, "#7c6e5c", 5)
    for i, a in enumerate((0.35, 0.8, 1.25, 1.75, 2.3, 2.8)):
        p = V((1.3 * math.cos(a), 0, -0.2 + 2.75 * math.sin(a) ** 0.75))
        withy(m, rng, [p + V((0, -0.72, 0.02)), p + V((0.02, 0, 0)), p + V((0, 0.7, 0.03))], 0.02, "#7c6e5c", 5)
    for sx in (-1, 1):  # vines up both sides
        for k in range(3):
            y = -0.5 + 0.5 * k
            pts = [V((sx * 1.3 * math.cos(a) * 1.03, y + 0.18 * math.sin(a * 6 + k), -0.2 + 2.8 * math.sin(a) ** 0.75)) for a in [0.08 + (1.35 - 0.2 * k) * i / 9 for i in range(10)]]
            tube(m, pts, taper(10, 0.02, 0.009), "detail", sides=4, colfn=plain("#5e6c44"))
            for j in range(9):
                p, _ = point_on(pts, 0.12 + j * 0.098)
                o = V((p.x * 0.8, (y or 0.4) * 0.6, 0.5)).normalized()
                card(m, p, (o + rand_unit(rng) * 0.5 - UP * 0.5).normalized(), rand_unit(rng), 0.42, 0.42, "pumpkinleaf", leafc("pumpkinleaf", rng), normal=(o + UP * 0.6), segs=1, face=facing(o, rng))
    for x, y, ln, r_, c, f in ((-0.62, -0.5, 0.42, 0.17, PK[1], "tired"), (0.5, -0.55, 0.62, 0.15, PK[3], "hollow"), (0.05, 0.05, 0.5, 0.12, PK[0], None), (0.8, 0.4, 0.4, 0.12, PK[2], None), (-0.3, 0.5, 0.6, 0.11, PK[4], None)):
        a = math.acos(max(-1, min(1, x / 1.3)))
        top = -0.2 + 2.75 * math.sin(a) ** 0.75
        cordage(m, [(x, y, top), (x + 0.02, y, top - ln)], 0.011, "#5e6c44")
        gourd(m, rng, (x + 0.02, y, top - ln - r_ * 2.0), r_, c, f, 1.0, 7, sides=22 if f else 14, rings=9 if f else 7, pear=0.3, stem_=False)
    for x in (-1.35, 1.35):
        gourd(m, rng, (x * 1.12, -0.75, 0), 0.24, PK[0] if x < 0 else ORANGE, None, 0.72, 9, sides=16, rings=7)
        for k in range(4):
            tuft(m, rng, (x + rng.uniform(-0.2, 0.2), rng.uniform(-0.6, 0.6), 0), 0.45, 2, "grass_tall")
    return m


def gen_patch_scale(rng, v):
    """The great steelyard where the harvest was weighed. In one pan a pumpkin; in the other, to balance it, a pair of boots and a hat."""
    m = M()
    for a in (0.5, 2.6, 4.7):
        pole(m, rng, flat(a) * 0.85 - UP * 0.1, V((0, 0, 2.3)) - flat(a) * 0.12, 0.05, sides=7)
    lash(m, rng, (0, 0, 2.17), UP, 0.13, 5, 0.018)
    tilt = 0.09
    bm_ = rot(y=tilt)
    c = V((0, 0, 1.86))
    iron(m, [(0, 0, 2.15), (0, 0, 1.9)], 0.014)
    board(m, rng, c + bm_ @ V((-1.02, 0, 0)), c + bm_ @ V((1.02, 0, 0)), 0.09, 0.07, Y, "#8c8072", 3)
    for sx in (-1, 1):
        e = c + bm_ @ V((sx * 0.98, 0, -0.03))
        z = e.z - 1.05
        for k in range(3):
            a = k * math.tau / 3 + 0.5
            cordage(m, [e, V((e.x, e.y, z)) + flat(a) * 0.36], 0.009)
        lathe(m, (e.x, e.y, z), [(0, -0.05), (0.25, -0.03), (0.38, 0.03), (0.37, 0.045), (0.24, -0.01), (0, -0.02)], lambda co, n: mulc(C("#8a7c70"), 0.8 + 0.4 * noise.noise(co * 6)), "metal_rust", n=14)
        if sx > 0:
            gourd(m, rng, (e.x, e.y, z - 0.01), 0.3, PK[1], None, 0.78, 10, sides=24, rings=10)
        else:
            for k in (0, 1):
                b = V((e.x - 0.11 + 0.22 * k, e.y + 0.1, z))
                tube(m, [b + UP * 0.5, b + UP * 0.3, b + UP * 0.1, b + V((0.0, -0.07, 0.06)), b + V((0.02 * (2 * k - 1), -0.2, 0.05)), b + V((0.03 * (2 * k - 1), -0.31, 0.035))], [0.088, 0.066, 0.07, 0.072, 0.062, 0.03], "hide", sides=8, colfn=plain("#5c5046" if k else "#665a4e"), cap1="flat", cap_mat="hide")
                lathe(m, b + UP * 0.49, [(0.082, 0), (0, -0.02)], lambda co, n: C(NIGHT), "detail", n=7)
            pass
    hat(m, rng, (0.0, -0.02, 2.4), 0.36, 0.17, 0.155, rot(x=0.12, y=0.2), "straw", "#c4bcae", "#4c3a36", 0.05, n=14)
    for k, s in enumerate((0.1, 0.075, 0.055)):  # weights on the ground
        b = V((0.35 + 0.22 * k, -0.45 - 0.05 * k, 0))
        tube(m, [b - UP * 0.02, b + UP * s * 1.6, b + UP * s * 1.9], [s, s * 0.95, s * 0.5], "metal_rust", sides=8, colfn=plain("#5c5652"), cap1="flat", cap_mat="metal_rust")
    board(m, rng, (-0.55, -0.5, 0.02), (-0.15, -0.62, 0.02), 0.28, 0.02, UP)  # the tally board
    for k in range(6):
        withy(m, rng, [(-0.48 + 0.05 * k, -0.6, 0.036), (-0.47 + 0.05 * k, -0.52, 0.036)], 0.005, "#c0b8a4", 3, "detail")
    for k in range(6):
        tuft(m, rng, flat(k * 1.05) * 0.85, 0.4, 2, "grass_tall")
    return m


def gen_patch_press(rng, v):
    """Cider press turned to pumpkins: a wooden screw, a slatted tub, pulp in the trough, the pulling bar polished by hands."""
    m = M()
    for sx in (-1, 1):
        board(m, rng, (sx * 0.72, 0, -0.2), (sx * 0.72, 0, 2.05), 0.2, 0.15, X, "#8a7e70", 3)
        board(m, rng, (sx * 0.72, -0.62, 0.06), (sx * 0.72, 0.62, 0.06), 0.18, 0.14, UP, "#8a7e70")
        for sy in (-1, 1):
            board(m, rng, (sx * 0.72, sy * 0.52, 0.12), (sx * 0.72, sy * 0.06, 0.75), 0.09, 0.09, X, "#8a7e70")
    board(m, rng, (-0.98, 0, 1.86), (0.98, 0, 1.9), 0.26, 0.24, Y, "#94887a", 3)
    board(m, rng, (-0.92, 0, 0.5), (0.92, 0, 0.5), 0.8, 0.1, UP, "#8a7e70", 3)
    n = 28
    tube(m, [V((0, 0, 1.18 + 1.15 * i / n)) for i in range(n + 1)], [0.062 if i % 2 else 0.08 for i in range(n + 1)], "bark_dead", sides=8, colfn=plain("#a09078"), cap1="flat")
    withy(m, rng, [(-0.75, -0.42, 1.5), (0, 0, 1.52), (0.8, 0.45, 1.5)], 0.034, "#a89880", 6)
    lathe(m, (0, 0, 1.08), [(0, 0), (0.33, 0), (0.33, 0.09), (0.1, 0.13), (0, 0.13)], weathered(rng, "#8a7e70", 0.1), "planks", n=14)
    for k in range(16):  # slatted tub
        a = k * math.tau / 16
        o = flat(a)
        board(m, rng, o * 0.38 + UP * 0.55, o * 0.4 + UP * 1.12, 0.11, 0.024, o, "#9c9080", 1)
    for z in (0.68, 0.98):
        tube(m, [V((0, 0, z - 0.02)), V((0, 0, z + 0.02))], [0.418, 0.424], "metal_rust", sides=16, colfn=plain(RUST))
    lathe(m, (0, 0, 0.55), [(0.36, 0), (0.355, 0.5), (0, 0.52)], lambda co, n: mulc(C("#7c7048"), 0.7 + 0.6 * noise.noise(co * 9)), "detail", n=14)
    # lip and a pail under it
    board(m, rng, (0, -0.38, 0.55), (0, -0.62, 0.5), 0.2, 0.03, UP)
    wd = weathered(rng, "#8c7e70", 0.2)
    lathe(m, (0, -0.72, 0.0), [(0, 0.02), (0.17, 0.0), (0.21, 0.3), (0.195, 0.3), (0.185, 0.2), (0, 0.2)], lambda co, n: C("#6c6440") if n.z > 0.8 and co.z < 0.25 else wd(co, n), "planks", n=12)
    gourd(m, rng, (0.55, -0.72, 0), 0.24, PK[1], None, 0.75, 9, sides=18, rings=8)
    q = M()
    gourd(q, rng, (0, 0, 0), 0.23, PK[3], [ell(0, 0.0, 0.62, 0.62, 12)], 0.8, 9, sides=20, rings=9, lit=False, thick=0.16)
    into(m, q, (-0.5, -0.78, 0.0), rot(x=-0.35, z=0.5))
    bag(m, rng, (1.12, 0.15, 0), 0.95, (0.12, 0))
    for k in range(6):
        tuft(m, rng, (rng.uniform(-1, 1), rng.choice([-0.65, 0.65]), 0), 0.4, 2, "grass_tall")
    return m


def awning(m, rng, a, b, c, d, tint, sag=0.18, nx=8, ny=5, mat="sack", tear=0.12, holes=()):
    """Cloth between four points a-b (high edge) and d-c (low edge), sagging, its low edge in rags."""
    a, b, c, d = V(a), V(b), V(c), V(d)
    col = clothc(rng, tint, 0)
    g = []
    for j in range(ny + 1):
        v = j / ny
        row = []
        for i in range(nx + 1):
            u = i / nx
            p = (a.lerp(b, u)).lerp(d.lerp(c, u), v)
            p.z -= sag * 4 * v * (1 - v) * (0.5 + 2 * u * (1 - u)) + 0.03 * math.sin(u * 14 + v * 3)
            row.append(p)
        g.append(row)
    if tear:
        g.append([p + V((0, 0, -0.03 - rng.uniform(0, tear) - 0.06 * (i % 2))) + (d - a).normalized() * 0.02 for i, p in enumerate(g[-1])])
    sheet(m, g, mat, lambda co, t: col(co), 0.8, outward=lambda q: UP, back=mulc(C(tint), 0.35), skip=(lambda i, j: (i, j) in holes) if holes else None)


def gen_patch_stand(rng, v):
    """The stand by the road, still set out for buyers; the stepped shelf, a face on every step."""
    m = M()
    if v == 0:
        for sx in (-1, 1):
            pole(m, rng, (sx * 1.15, 0.5, -0.3), (sx * 1.18, 0.5, 2.13 + 0.05 * sx), 0.05, sides=7)
            pole(m, rng, (sx * 1.15, -0.65, -0.3), (sx * 1.2, -0.72, 1.7 + 0.05 * sx), 0.05, sides=7)
            pole(m, rng, (sx * 1.17, 0.62, 2.08 + 0.06 * sx), (sx * 1.2, -0.9, 1.63 + 0.05 * sx), 0.035)
        awning(m, rng, (-1.35, 0.6, 2.2), (1.35, 0.6, 2.33), (1.42, -0.95, 1.84), (-1.42, -0.95, 1.74), "#a89c88", 0.16, holes=((5, 2),))
        g = M()
        for k in range(4):
            board(m, rng, (-1.15, -0.4 + 0.2 * k, 0.82), (1.15, -0.4 + 0.2 * k, 0.83), 0.19, 0.035, UP, segs=3, rag=0.03)
        for x in (-0.95, 0.95):
            wd = weathered(rng, "#84786a", 0.3)
            lathe(m, (x, -0.1, -0.02), [(0, 0.0), (0.25, 0), (0.3, 0.4), (0.25, 0.82), (0, 0.82)], lambda co, n, x=x: mulc(wd(co, n), 0.8 + 0.3 * (math.sin(math.atan2(co.y + 0.1, co.x - x) * 11) > -0.7)), "planks", n=12)
            for z in (0.18, 0.62):
                tube(m, [V((x, -0.1, z - 0.02)), V((x, -0.1, z + 0.02))], [0.294, 0.298], "metal_rust", sides=12, colfn=plain(RUST))
        for i, (x, y, r_, c, f) in enumerate(((-0.85, -0.2, 0.2, PK[1], None), (-0.42, -0.25, 0.23, PK[3], "tired"), (0.02, -0.2, 0.17, ORANGE, None), (0.4, -0.22, 0.2, PK[0], None), (-0.2, 0.12, 0.2, PK[2], None))):
            gourd(m, rng, (x, y, 0.84), r_, c, f, 0.78, 8, sides=24 if f else 16, rings=10 if f else 7)
        basket(m, rng, (0.86, -0.18, 0.85), 0.22, 0.17, ("#74606c", "#a89c88"), False)
        pile(m, rng, 5, 0.38, (0.17, 0.26), (0.15, -0.95, 0), 2)
        # honesty box: a bowl with three coins
        lathe(m, (0.62, -0.42, 0.85), [(0, 0.0), (0.05, 0), (0.1, 0.05), (0.09, 0.05), (0.04, 0.015), (0, 0.015)], lambda co, n: C("#7c7468"), "detail", n=9)
        ribbon(m, rng, (1.42, -0.92, 1.78), 0.5, 0.08, RED, 0.7)
    else:
        for i in range(3):
            y, z = -0.42 + 0.4 * i, 0.36 + 0.42 * i
            for dy in (-0.09, 0.09):
                board(m, rng, (-1.0, y + dy, z), (1.02, y + dy, z + 0.02), 0.175, 0.035, UP, segs=3, rag=0.03)
        for x in (-0.85, 0.85):
            board(m, rng, (x, -0.62, 0.12), (x, 0.55, 1.28), 0.1, 0.05, V((0, -1, 1)), "#84786a")
            board(m, rng, (x, 0.52, -0.1), (x, 0.5, 1.25), 0.09, 0.05, Y, "#84786a")
            board(m, rng, (x, -0.42, -0.1), (x, -0.42, 0.35), 0.09, 0.05, Y, "#84786a")
        fs = ["tired", "hollow", "asleep", "weeping", "old", None, "crooked"]
        k = 0
        for i, xs in enumerate(((-0.68, 0.0, 0.7), (-0.4, 0.42), (-0.62, 0.3))):
            for x in xs:
                y, z = -0.42 + 0.4 * i, 0.38 + 0.42 * i
                g = M()
                gourd(g, rng, (0, 0, 0), rng.uniform(0.17, 0.215), [PK[1], PK[3], PK[0], ORANGE, PK[2], PK[4], PK[3]][k], fs[k], rng.uniform(0.75, 0.95), 8, sides=24, rings=9, lit=k in (1, 3, 6), stem_=k % 2 == 0)
                into(m, g, (x, y, z), rot(z=rng.uniform(-0.25, 0.25)))
                k += 1
    for k in range(7):
        tuft(m, rng, (rng.uniform(-1.2, 1.2), rng.uniform(-0.6, 0.6), 0), 0.4, 2, "grass_tall")
    return m


def gen_patch_totem(rng, v):
    """Pumpkins threaded on a pole, one face above the other, the topmost crowned with twigs; the second wears a sleeve on its one arm and holds a scythe."""
    m = M()
    pole(m, rng, (0, 0, -0.3), (0.06, 0.0, 2.05 if v == 0 else 2.0), 0.06, sides=7)
    spec = [(0.0, 0.46, PK[0], "old"), (0.6, 0.37, PK[1], "hollow"), (1.12, 0.3, PK[3], "weeping"), (1.56, 0.24, ORANGE, "tired")] if v == 0 else [(0.02, 0.4, PK[4], "asleep"), (0.52, 0.33, PK[2], "crooked"), (1.62, 0.29, PK[3], "hollow")]
    for i, (z, r_, c, f) in enumerate(spec):
        g = M()
        gourd(g, rng, (0, 0, 0), r_, c, f, 0.75, 9, sides=26, rings=10, stem_=False)
        into(m, g, (0.02 * z, 0, z), rot(x=0.03 * (-1) ** i, y=0.07 * (-1) ** i, z=[0.1, -0.3, 0.25, -0.1][i]))
    if v == 0:
        for k in range(9):
            a = k * math.tau / 9
            pts = smooth([V((0.05, 0, 1.9)) + flat(a) * 0.08, V((0.05, 0, 2.15)) + flat(a) * 0.22, V((0.05, 0, 2.5)) + flat(a + 0.3) * rng.uniform(0.25, 0.5)], 2)
            withy(m, rng, pts, 0.018, "#665a4c")
            if k % 2:
                withy(m, rng, [pts[2], pts[2] + flat(a - 0.8) * 0.2 + UP * 0.12], 0.011, "#665a4c")
        lash(m, rng, (0.05, 0, 1.94), UP, 0.1, 3)
        ribbon(m, rng, (0.1, 0, 2.05), 0.75, 0.09, RED, 0.6)
        ribbon(m, rng, (0.05, 0.05, 2.0), 0.55, 0.07, "#6c6a72", 0.8)
    else:
        pole(m, rng, (-0.55, 0.04, 1.3), (0.8, 0.04, 1.42), 0.035)
        S = loft(m, rng, body([(1.6, 0.08, 0.08), (1.52, 0.2, 0.14), (1.35, 0.28, 0.2), (1.05, 0.33, 0.28), (0.85, 0.42, 0.38)]), "homespun", "#6c6a66", 14, 0.12, 6, 0.16, col=clothc(rng, "#6c6a66", 0))
        for sx, e in ((-1, (-0.62, -0.05, 0.95)), (1, (0.85, 0.0, 1.45))):
            sleeve(m, rng, [(sx * 0.15, 0, 1.42), (sx * 0.5, 0, 1.38), e], 0.11, 0.1, "#6c6a66", straw=8, col=clothc(rng, "#6c6a66", 0))
        scythe(m, rng, (0.95, -0.05, -0.02), rot(y=-0.02), 1.15)
        hat(m, rng, (0.04, -0.01, 2.0), 0.38, 0.17, 0.165, rot(x=0.05, y=0.12), "straw", "#c8c0b2", "#4c3a36", 0.09, 0.3)
    for k in range(6):
        tuft(m, rng, flat(k * 1.05) * 0.45, 0.4, 2, "grass_tall")
    vine(m, rng, (0.3, -0.1, 0), (1.1, -0.5, 0), 5, 0.38)
    return m


def wallboards(m, rng, a, b, z0, top, out, w=0.19, gap=0.012, tint=BOARD, skip=None, rag=0.05):
    """Upright boards from a to b; top(x) = height of the wall, skip(x) = no board there / where it starts and ends (z0, z1)."""
    a, b = V(a), V(b)
    ln = (b - a).length
    d = (b - a).normalized()
    n = max(1, round(ln / w))
    for k in range(n):
        x = (k + 0.5) * ln / n
        lo, hi = z0, top(x)
        if skip:
            s = skip(x)
            if s is True:
                continue
            if s:
                lo, hi = s
        p = a + d * x + V(out) * rng.uniform(-0.008, 0.008)
        board(m, rng, p + UP * (lo + rng.uniform(-rag, 0)), p + UP * (hi + rng.uniform(-rag, rag * 0.3)) + d * rng.uniform(-0.02, 0.02), ln / n - gap, 0.026, out, tint, 1)


def thatch_slope(m, rng, a, b, c, d, t=0.16, nx=7, ny=4, sag=0.08, mat="straw", tint="#b8b0a0", moss=0.5, skip=None):
    """A slope of old straw: a-b the ridge, d-c the eaves (a over d), with thickness and a ragged fringe."""
    a, b, c, d = V(a), V(b), V(c), V(d)
    n0 = (b - a).cross(d - a).normalized()
    n0 = n0 if n0.z > 0 else -n0
    sd = V((rng.uniform(0, 60), 0, 0))
    base, green = C(tint), GREEN("#56683e")

    def P_(i, j):
        u, v_ = i / nx, j / ny
        p = a.lerp(b, u).lerp(d.lerp(c, u), v_)
        return p - n0 * sag * math.sin(math.pi * u) * math.sin(math.pi * min(1, v_ * 0.9)) + n0 * 0.09 * noise.noise(p * 1.7 + sd)
    top = [[P_(i, j) + n0 * t * (0.75 if i in (0, nx) else 1) for i in range(nx + 1)] for j in range(ny + 1)]
    dn = (d - a).normalized()
    top.append([p + dn * rng.uniform(0.02, 0.14) - n0 * t * 0.9 for p in top[-1]])

    def col(co, t_=0):
        k = 0.8 + 0.5 * noise.noise(co * 1.9 + sd)
        return mixc(mulc(base, k), green, moss * smooth01(noise.noise(co * 0.9 - sd) * 2.4 + 0.25))
    sheet(m, top, mat, col, 1.1, outward=lambda q: n0, skip=skip)
    low = [[P_(i, j) for i in range(nx + 1)] for j in (0, ny)]
    sheet(m, low, mat, lambda co, t_: C("#3c3830"), 1.1, outward=lambda q: -n0)
    for i in (0, nx):  # the ends
        g = [[top[j][i], P_(i, j)] for j in range(ny + 1)]
        o = (a - b) if i == 0 else (b - a)
        sheet(m, g, mat, lambda co, t_: mulc(base, 0.65), 1.1, outward=lambda q, o=o: o)
    k = max(4, int((c - d).length / 0.3))
    for i in range(k):
        p = d.lerp(c, (i + rng.uniform(0.1, 0.9)) / k) + n0 * t * 0.4
        straws(m, rng, p, dn - UP * 0.25, 2, 0.28, 0.45, 0.05, 1 if i % 2 else 0)


def gen_patch_shed(rng, v):
    """The farmer's shed, open in front: crooked posts, boards with daylight between them, half a roof of straw, pumpkins on every shelf and on the roof."""
    m = M()
    W2, D2 = 1.55, 1.1
    zf, zb = 2.35, 1.85
    for sx in (-1, 1):
        pole(m, rng, (sx * W2, -D2, -0.3), (sx * W2 + 0.1, -D2 - 0.04, zf), 0.075, sides=7)
        pole(m, rng, (sx * W2, D2, -0.3), (sx * W2 + 0.08, D2, zb), 0.075, sides=7)
        wallboards(m, rng, (sx * W2, -D2 + 0.08, 0), (sx * W2, D2, 0), 0, lambda x: zf - 0.12 - (zf - zb) * x / 2.2, (sx, 0, 0), 0.2, 0.02, skip=(lambda x: x > 1.3 and x < 1.5) if sx > 0 else None)
        pole(m, rng, (sx * W2 + 0.09, -D2 - 0.35, zf + 0.1), (sx * W2 + 0.09, D2 + 0.3, zb - 0.02), 0.055)
    wallboards(m, rng, (-W2, D2, 0), (W2, D2, 0), 0, lambda x: zb - 0.1, (0, 1, 0), 0.2, 0.018, skip=lambda x: 1.95 < x < 2.12)
    pole(m, rng, (-W2 - 0.25, -D2 - 0.03, zf + 0.03), (W2 + 0.4, -D2 - 0.03, zf + 0.06), 0.06)
    pole(m, rng, (-W2 - 0.2, D2, zb), (W2 + 0.3, D2, zb), 0.055)
    # roof: straw on the left, boards laid bare on the right
    ry = lambda y: zf + 0.12 - (y + D2) * (zf - zb) / (2 * D2)  # noqa: E731
    y0, y1 = -D2 - 0.4, D2 + 0.35
    n = 9
    for k in range(n):
        x = -W2 - 0.05 + (2 * W2 + 0.35) * k / (n - 1)
        if k == 7:
            continue
        yy = y0 + (0.5 if k == 8 else 0)
        board(m, rng, (x, yy, ry(yy)), (x + rng.uniform(-0.04, 0.04), y1, ry(y1) - 0.02), 0.3 if k < 6 else 0.26, 0.03, UP, segs=2, rag=0.06)
    for j in range(3):  # three courses, each over the end of the one before it, falling to the back
        ya, yb = y0 - 0.05 + (y1 - y0) * j / 3, y0 + (y1 - y0) * min(1.04, (j + 1.3) / 3)
        thatch_slope(m, rng, (-W2 - 0.3, ya, ry(ya) + 0.05), (0.75 - 0.12 * j, ya, ry(ya) + 0.05), (0.65 - 0.12 * j, yb, ry(yb) + 0.12), (-W2 - 0.3, yb, ry(yb) + 0.12), 0.24 - 0.02 * j, 6, 2, 0.05)
    for k in range(9):
        p = V((-W2 - 0.25 + 0.26 * k, y0 - 0.02, ry(y0) + 0.08))
        straws(m, rng, p, (0, -1, -0.5), 3, 0.3, 0.5, 0.06, 1)
    for x, y, r_, c, f in ((-0.75, -0.5, 0.34, PK[1], "tired"), (-0.15, 0.1, 0.22, PK[3], None), (-1.2, 0.35, 0.2, PK[0], None)):
        gourd(m, rng, (x, y, ry(y) + 0.25), r_, c, f, 0.75, 9, sides=26 if f else 16, rings=10 if f else 7)
    vine(m, rng, (-1.6, -0.9, ry(-0.9) + 0.32), (0.3, -0.2, ry(-0.2) + 0.32), 7, 0.36)
    # shelves
    for z in (0.62, 1.2):
        board(m, rng, (-W2 + 0.05, D2 - 0.25, z), (0.75, D2 - 0.25, z + 0.02), 0.34, 0.03, UP, segs=2)
        for x in (-1.2, -0.3, 0.55):
            withy(m, rng, [(x, D2 - 0.05, z - 0.28), (x, D2 - 0.38, z - 0.03)], 0.02, "#8a7e70")
    for x, z, c in ((-1.25, 0.64, PK[0]), (-0.75, 0.64, PK[3]), (-0.25, 0.64, PK[1]), (0.3, 0.64, PK[2]), (-1.1, 1.22, PK[4]), (-0.55, 1.22, ORANGE), (0.1, 1.22, PK[1])):
        gourd(m, rng, (x, D2 - 0.27, z), rng.uniform(0.15, 0.2), c, None, 0.8, 8, sides=14, rings=6, stem_=False)
    # work bench of a door, knife, a face half finished
    board(m, rng, (0.95, -0.7, 0.72), (0.95, 0.75, 0.72), 0.55, 0.05, UP, segs=2)
    for y in (-0.55, 0.6):
        for x in (0.78, 1.12):
            withy(m, rng, [(x, y, -0.05), (x, y, 0.7)], 0.032, "#8a7e70", 5)
    g = M()
    gourd(g, rng, (0, 0, 0), 0.22, PK[3], [ell(-0.37, 0.24, 0.16, 0.2, 10, 0.2)], 0.82, 9, sides=24, rings=10, lit=False)
    into(m, g, (0.95, -0.35, 0.745), rot(z=-0.5))
    blade_strip(m, [V((0.8, -0.05, 0.765)), V((0.9, 0.05, 0.765)), V((0.98, 0.14, 0.765))], [0.03, 0.03, 0.0], UP)
    L.candle(m, rng, (1.1, 0.4, 0.745), 0.1, 0.03) if False else None
    tube(m, [V((1.08, 0.35, 0.74)), V((1.08, 0.35, 0.86))], [0.035, 0.028], "detail", sides=6, colfn=plain("#b8a888"), cap1="flat", cap_mat="detail")
    tube(m, [V((1.08, 0.35, 0.87)), V((1.08, 0.35, 0.89)), V((1.09, 0.35, 0.94))], [0.006, 0.014, 0.002], "glow_candle", sides=5, colfn=plain("#ffdca0"))
    pile(m, rng, 5, 0.42, (0.2, 0.3), (-0.95, -0.55, 0), 2)
    bag(m, rng, (0.3, 0.65, 0), 0.95)
    fork(m, rng, (W2 + 0.34, -0.75, -0.03), (-0.13, 0.08, 1), 1.55)
    basket(m, rng, (0.25, -1.35, 0), 0.28, 0.26, (PK[1], PK[3], PK[0]))
    for k in range(12):
        x, y = rng.choice([(-W2 - 0.05, rng.uniform(-1, 1)), (W2 + 0.08, rng.uniform(-1, 1)), (rng.uniform(-1.4, 1.4), D2 + 0.08)])
        tuft(m, rng, (x, y, 0), rng.uniform(0.35, 0.6), 2, "grass_tall")
    return m


def gen_patch_house(rng, v):
    """A pumpkin as big as a hut, hollowed out while it was still growing. A door made of a barrel's staves, two windows, a stove pipe; somebody has a candle on. Its flank has begun to sink in."""
    m = M()
    R_ = 2.35
    ribs, sq = 13, 0.72
    ph = 0.5 - 0.5  # a groove runs down the middle of the door
    lumps = [rng.uniform(0.95, 1.05) for _ in range(ribs)]
    sd = V((11.3, 0, 0))

    def S(a, t):
        f = ((a + math.pi / 2) / math.tau * ribs + 0.5 + ph) % ribs
        i, w = int(f), f - int(f)
        rib = abs(math.sin(f * math.pi)) ** 0.6
        k = (0.87 + 0.13 * rib) * (lumps[i % ribs] * math.sin(w * math.pi) ** 2 + 1 - math.sin(w * math.pi) ** 2)
        s = max(0.0, math.sin(t)) ** 0.8
        dip = 0.22 * math.exp(-((t / 0.5) ** 2))
        q = V((math.cos(a) * s * k, math.sin(a) * s * k, (math.cos(t) - dip) * sq))
        sink = 0.2 * math.exp(-((math.remainder(a - 0.35, math.tau) / 0.45) ** 2) - ((t - 1.0) / 0.4) ** 2)
        q *= 1 - sink + 0.03 * noise.noise(q * 2.2 + sd)
        q.z = max(q.z, -0.6)
        return q * R_ + UP * R_ * 0.56
    c = C("#73845f")

    def col(p, a, t):
        f = (a + math.pi / 2) / math.tau * ribs + 0.5
        rb = abs(math.sin(f * math.pi)) ** 0.6
        q = mulc(mixc(mulc(c, 0.5), c, rb), 0.55 + 0.5 * smooth01(p.z / 2.6))
        q = mixc(q, C("#a8a68c"), 0.5 * smooth01(noise.noise(p * 0.9 + sd) * 2.2))
        q = mixc(q, C("#3a352a"), 0.75 * math.exp(-((math.remainder(a - 0.35, math.tau) / 0.38) ** 2) - ((t - 1.0) / 0.32) ** 2))
        return mixc(q, GREEN("#4c5e36"), 0.6 * smooth01(1 - p.z / 0.7 + noise.noise(p * 2 + sd)))
    H = math.pi / 2
    # openings given in metres are turned into angles by hand: door 0.95 wide, 1.75 high
    door_ = [(-0.2, -0.62), (0.2, -0.62), (0.215, -0.2), (0.2, 0.1), (0.13, 0.2), (0.0, 0.235), (-0.13, 0.2), (-0.2, 0.1), (-0.215, -0.2)]
    on = shell(m, S, "rind", col, [door_, ell(-0.66, 0.07, 0.14, 0.15, 10), ell(0.66, 0.04, 0.12, 0.13, 10)], (0, 0, 0), ID, 52, 18, 0.24, "#a89460", True, uv=(5, 3), centre=(0, 0.3, 1.1), t1=math.pi)
    m.faces = [f for f in m.faces if f[3] != "glow_candle"]
    # the inside is a room: dim floor and wall instead of a lamp
    m.faces = [(f[0], f[1], [mixc(C("#140e08"), C("#7a5228"), 0.9 * math.exp(-((m.verts[i] - V((-0.55, 0.9, 0.9))).length / 0.85) ** 2)) for i in f[0]], "detail", f[4]) if f[3] == "glow_tallow" else f for f in m.faces]
    lathe(m, (0, 0.1, 0.02), [(1.85, 0.0), (0, 0.03)], lambda co, n: mulc(C("#3a3024"), 0.7 + 0.5 * noise.noise(co * 3)), "detail", n=18)
    # a table with a candle, a chair pushed back
    board(m, rng, (-0.75, 0.55, 0.72), (0.35, 0.55, 0.72), 0.55, 0.05, UP, "#94846e", 1)
    for x in (-0.65, 0.25):
        withy(m, rng, [(x, 0.35, 0), (x, 0.4, 0.7)], 0.035, "#84765f", 5)
    tube(m, [V((-0.12, 0.4, 0.74)), V((-0.12, 0.4, 0.92))], [0.04, 0.03], "detail", sides=6, colfn=plain("#c0a070"), cap1="flat", cap_mat="detail")
    tube(m, [V((-0.12, 0.4, 0.93)), V((-0.12, 0.4, 0.98)), V((-0.12, 0.4, 1.1))], [0.012, 0.03, 0.003], "glow_candle", sides=6, colfn=plain("#ffdca0"))
    # windows: crossed twigs, warm oiled cloth behind
    for x, y, rx, ry in ((-0.66, 0.07, 0.14, 0.15), (0.66, 0.04, 0.12, 0.13)):
        pts = ell(x, y, rx, ry, 10)
        withy(m, rng, [on(a, b, 0.03) for a, b in pts + pts[:1]], 0.05, "#7c6e5c", 5)
        withy(m, rng, [on(x - rx, y, 0.0), on(x + rx, y, 0.0)], 0.024, "#6c6050")
        withy(m, rng, [on(x, y - ry, 0.0), on(x, y + ry, 0.0)], 0.024, "#6c6050")
        ring_ = [on(a, b, -0.14) for a, b in pts]
        mid = sum(ring_, V((0, 0, 0))) / len(ring_)
        nn = (on(x, y, 0.2) - on(x, y, 0)).normalized()
        for i in range(10):
            p, q = ring_[i], ring_[(i + 1) % 10]
            f = [mid, p, q] if (p - mid).cross(q - mid).dot(nn) > 0 else [mid, q, p]
            m.face([m.v(k) for k in f], [(0, 0)] * 3, [C("#d09048"), C("#704018"), C("#704018")], "glow_tallow", [nn] * 3)
        fl = mid + nn * 0.03 - UP * 0.1
        tube(m, [fl, fl + UP * 0.05, fl + UP * 0.2], [0.02, 0.045, 0.004], "glow_candle", sides=6, colfn=plain("#ffdca0"))
    # the door of staves, ajar
    pts = [on(x, y, 0.03) for x, y in door_[1:] + door_[:1]]
    withy(m, rng, smooth(pts, 2), 0.075, "#7a6c5a", 6)
    q = M()
    for k in range(5):
        x = 0.09 + 0.17 * k
        top = 1.62 + 0.14 * math.sin(math.pi * (k + 0.5) / 5)
        board(q, rng, (x, -0.05 * math.sin(math.pi * (k + 0.5) / 5), 0.05), (x, -0.05 * math.sin(math.pi * (k + 0.5) / 5), top), 0.165, 0.035, FRONT, "#94887a", 1, 0.02)
    for z in (0.4, 1.3):
        board(q, rng, (0.02, -0.09, z), (0.86, -0.09, z), 0.09, 0.03, FRONT, "#7c7064", 1)
    iron(q, [(0.72, -0.12, 0.9), (0.72, -0.17, 0.86), (0.72, -0.12, 0.8)], 0.012)
    hinge = on(-0.2, -0.3, 0.0)
    into(m, q, (hinge.x, hinge.y - 0.02, 0.08), rot(z=-2.25))
    boulder(m, rng, (0.55, 0.35, 0.14), (0.0, on(0, -0.5).y - 0.45, 0), 0.4, 2, sink=0.3)
    # stove pipe through the lid, stem beside it
    top = S(1.0, 0.35)
    iron(m, [top - UP * 0.2, top + UP * 0.55, top + V((0.05, 0, 0.9))], [0.11, 0.105, 0.105], "#5c5450", 9)
    lathe(m, top + V((0.05, 0, 1.0)), [(0.2, -0.02), (0.1, 0.09), (0, 0.12)], lambda co, n: C("#5c5450"), "metal_rust", n=9)
    for k in range(3):
        a = k * 2.1
        iron(m, [top + V((0.05, 0, 0.88)) + flat(a) * 0.09, top + V((0.05, 0, 1.0)) + flat(a) * 0.14], 0.01)
    s0 = S(0, 0.0)
    q_ = smooth([s0 - UP * 0.15, s0 + UP * 0.35, s0 + V((-0.25, 0.1, 0.7)), s0 + V((-0.75, 0.15, 0.85))], 2)
    tube(m, q_, taper(len(q_), 0.34, 0.14), "bark_dead", sides=9, colfn=plain("#6f7058"), rfn=lambda i, t: 1 + 0.14 * math.cos(t * 5), cap1="flat")
    # a patch sewn over the sunken flank: boards
    c0, n0 = S(0.35, 1.0), V((math.cos(0.35), math.sin(0.35), 0.5)).normalized()
    s_ = UP.cross(n0).normalized()
    u_ = n0.cross(s_)
    for k in range(4):
        p = c0 + n0 * 0.12 + u_ * (0.24 * (k - 1.5))
        board(m, rng, p - s_ * (0.62 + 0.1 * (k % 2)), p + s_ * (0.6 + 0.08 * (k % 3)), 0.21, 0.035, n0, rag=0.04)
    # vines over it, garden about it
    for a, b in ((2.4, 0.5), (3.6, 0.3), (4.05, 0.7), (0.9, 0.5), (5.35, 0.4), (5.9, 0.4)):
        pts = [S(a + 0.12 * math.sin(i * 1.3), 0.25 + 1.75 * i / 9) + V((math.cos(a), math.sin(a), 0.2)) * 0.05 for i in range(10)]
        tube(m, pts, taper(10, 0.05, 0.022), "detail", sides=5, colfn=plain("#5e6c44"))
        for j in range(7):
            p, _ = point_on(pts, 0.08 + 0.14 * j)
            o = V((math.cos(a), math.sin(a), 0.7)).normalized()
            card(m, p + o * 0.05, (o * 0.6 + rand_unit(rng)).normalized(), rand_unit(rng), 0.75, 0.75, "pumpkinleaf", leafc("pumpkinleaf", rng), normal=o, segs=2, face=o + rand_unit(rng) * 0.4, sag=-UP * 0.2)
    gourd(m, rng, (1.35, -2.25, 0), 0.3, PK[3], "small", 0.8, 9, sides=26, rings=10)
    gourd(m, rng, (-1.75, -1.9, 0), 0.24, PK[1], None, 0.75, 9, sides=16, rings=7)
    pole(m, rng, (-1.25, -2.35, 0.03), (-1.0, -1.85, 1.35), 0.02, segs=2, sides=5)
    straws(m, rng, (-1.24, -2.33, 0.08), (-0.1, -0.2, -1) if False else (0.1, 0.2, -0.0), 0, 0.1, 0.1, 0.1, 0)
    for k in range(18):
        a = k * math.tau / 18 + rng.uniform(-0.1, 0.1)
        if abs(math.remainder(a + math.pi / 2, math.tau)) > 0.3:
            tuft(m, rng, flat(a) * R_ * rng.uniform(0.88, 1.02), rng.uniform(0.4, 0.75), 2, "grass_tall")
    return m


# ================================================================ the Hexed: a farm taken apart and stood on end

DOORS = ("#6c7680", "#7a625a", "#707868", "#94887a", "#7c7466")  # paint of house doors, long washed out
LIME = "#b4b0a4"


def door(m, rng, at, r=ID, w=0.95, h=1.95, tint=None, tally=0, hole=None, hinges=True, brace=True):
    """A door: at = its lower left corner, X across, Z up, front to -Y. tally = strokes of lime on it (the Hexed still count)."""
    q = M()
    tint = tint or rng.choice(DOORS)
    n = max(3, round(w / 0.19))
    for k in range(n):
        x = (k + 0.5) * w / n
        if k == hole:
            board(q, rng, (x, 0, 0), (x, 0, h * 0.38), w / n - 0.012, 0.035, FRONT, tint, 1, 0.06)
            continue
        board(q, rng, (x, 0, rng.uniform(0, 0.05)), (x, 0, h - rng.uniform(0, 0.05)), w / n - 0.012, 0.035, FRONT, tint, 1, 0.02)
    zs = (0.16 * h, 0.82 * h)
    if brace:
        for z in zs:
            board(q, rng, (0.03, 0.035, z), (w - 0.03, 0.035, z), 0.13, 0.03, Y, "#84786c", 1)
        board(q, rng, (0.08, 0.036, zs[0]), (w - 0.08, 0.036, zs[1]), 0.12, 0.028, Y, "#84786c", 1)
    if hinges:
        for z in zs:
            board_iron(q, (0.0, -0.024, z), (w * 0.62, -0.024, z), 0.05)
        iron(q, [V((w * 0.86 + 0.045 * math.cos(a), -0.045, h * 0.48 + 0.045 * math.sin(a))) for a in [k * math.tau / 7 for k in range(8)]], 0.008)
    if tally:
        for k in range(tally):
            row, i = divmod(k, 5)
            x, z = w * 0.24 + i * 0.075, h * (0.68 - 0.13 * row)
            p = [(x, z), (x + rng.uniform(-0.01, 0.01), z - 0.15)] if i < 4 else [(x + 0.02, z - 0.02), (x - 0.3, z - 0.12)]
            a_, b_ = V((p[0][0], -0.026, p[0][1])), V((p[1][0], -0.026, p[1][1]))
            o = V((0.011, 0, 0)) if i < 4 else V((0, 0, 0.011))
            f = [a_ - o, b_ - o * 0.6, b_ + o * 0.6, a_ + o]
            if (f[1] - f[0]).cross(f[2] - f[0]).y > 0:
                f = f[::-1]
            q.face([q.v(c) for c in f], [(0, 0)] * 4, [C(LIME)] * 4, "detail", [FRONT] * 4)
    into(m, q, at, r)


def board_iron(m, a, b, w):
    """Strap of a hinge, pointed."""
    a, b = V(a), V(b)
    s = (b - a).normalized().cross(Y) * w / 2
    f = [a - s, b - s * 0.5, b + s * 0.5, a + s]
    if (f[1] - f[0]).cross(f[2] - f[0]).y > 0:
        f = f[::-1]
    m.face([m.v(c) for c in f], [(0, 0)] * 4, [C("#4c4440")] * 4, "metal_rust", [FRONT] * 4)


def harrow(m, rng, at, r=ID, w=1.35, h=1.15, bars=4):
    """Spike harrow in the XZ plane, its iron teeth to -Y; at = the middle of its lower edge."""
    q = M()
    for k in range(bars):
        x = -w / 2 + w * k / (bars - 1)
        board(q, rng, (x, 0, 0), (x, 0, h), 0.085, 0.075, FRONT, "#867a6c", 2)
        for i in range(4):
            z = h * (0.1 + 0.27 * i) + (0.05 if k % 2 else 0)
            tube(q, [V((x, 0.02, z)), V((x + 0.01, -0.12, z - 0.005)), V((x + 0.015, -0.25, z - 0.03))], [0.017, 0.014, 0.001], "metal_rust", sides=4, colfn=grade(RUST, "#8c8078"))
    for z in (0.14 * h, 0.5 * h, 0.86 * h):
        board(q, rng, (-w / 2 - 0.06, 0.055, z), (w / 2 + 0.06, 0.055, z + rng.uniform(-0.03, 0.03)), 0.08, 0.05, Y, "#7c7064", 2)
    into(m, q, at, r)


def hood(m, rng, at, s=1.0, r=ID, k=0, tint="#a89c84", rags=True):
    """A hood of the Hexed (at = its neck): a long sack pulled over a stake or a head, the slack crown tied and fallen to one side, two holes burnt high up. No mouth."""
    sd = V((rng.uniform(0, 60), 0, 0))
    tint = tint if k % 2 == 0 else "#8e8672"
    col = clothc(rng, tint, 0)
    fall = [0.5, -0.55, 0.35, -0.4][k % 4]
    holes = [[(-0.36, 0.13, 0.17, 0.3), (0.4, 0.08, 0.15, 0.26)], [(-0.4, 0.06, 0.15, 0.27), (0.35, 0.13, 0.18, 0.31)], [(-0.38, 0.1, 0.14, 0.31), (0.38, 0.12, 0.17, 0.25)]][k % 3]
    prof = [(0.0, 1.62, 0.0), (0.1, 1.56, 0.16), (0.2, 1.42, 0.24), (0.32, 1.2, 0.5), (0.45, 0.98, 0.66), (0.6, 0.62, 0.72), (0.75, 0.3, 0.62), (0.9, 0.08, 0.42), (1.0, 0.0, 0.36)]

    def S(a, t):
        f = min(1, max(0, t / math.pi))
        for (f0, z0, w0), (f1, z1, w1) in zip(prof, prof[1:]):
            if f <= f1:
                break
        e = (f - f0) / (f1 - f0)
        z, w = z0 + (z1 - z0) * e, w0 + (w1 - w0) * e
        w *= 1 + 0.1 * math.sin(a * 6 + sd.x) * smooth01(abs(z - 0.55) * 2.2) + 0.14 * noise.noise(V((math.cos(a), math.sin(a), z)) * 1.6 + sd)
        up = max(0, z - 0.95)
        return V((math.cos(a) * w * 0.88 + fall * up ** 1.3 * 1.1, math.sin(a) * w - 0.1 * w - 0.25 * up, z - 0.62 * up ** 1.5)) * 0.265 * s
    on = shell(m, S, "canvas", lambda p, a, t: mulc(col(p * 4), (0.62 + 0.4 * smooth01(p.z / (0.25 * s))) * (1 - 0.6 * math.exp(-((abs(math.remainder(a + math.pi / 2, math.tau)) - 0.38) / 0.24) ** 2 - ((t - 1.46) / 0.34) ** 2))),
               [[(x + math.cos(q) * w * (1 + 0.12 * math.sin(q * 3 + x * 9)), y + math.sin(q) * h * (1 + 0.1 * math.cos(q * 4))) for q in [i * math.tau / 9 for i in range(9)]] for x, y, w, h in holes], at, r, 18, 11, 0.012 * s, "#2c241c", uv=(1.6, 1.4), centre=(0, 0, 0.16 * s))
    c0 = S(0, 0.22 * math.pi) / 2 + S(math.pi, 0.22 * math.pi) / 2
    lash(m, rng, V(at) + r @ c0, r @ V((fall * 0.7, -0.2, 0.8)), 0.066 * s, 2, 0.012 * s)
    lash(m, rng, V(at) + r @ V((0, -0.01, 0.02)) * s, r @ UP, 0.1 * s, 2, 0.013 * s)
    if rags:
        n = 14
        lo = [rng.uniform(0.16, 0.36) for _ in range(n)]
        g = [[V(at) + r @ (V((math.cos(i * math.tau / n) * w, math.sin(i * math.tau / n) * w, -z * lo[i % n] / 0.3)) * s) for i in range(n + 1)] for w, z in ((0.1, -0.02), (0.15, 0.1), (0.2, 0.3))]
        sheet(m, g, "canvas", lambda co, t: mulc(col(co), 0.75), 0.7, outward=lambda q: q - V(at), back=C("#2c261e"))
    return on


def oxskull(m, rng, at, s=1.0, r=ID, horns=1.0, tint="#aca28c"):
    """The skull of an ox, face to local -Y, the muzzle down; at = between the horns. Half a metre long at s = 1."""
    q = M()
    sd = V((rng.uniform(0, 50), 0, 0))
    n = 14
    rows = [(0.05, 0.06, 0.03), (0.035, 0.115, 0.07), (-0.03, 0.125, 0.085), (-0.1, 0.135, 0.09), (-0.16, 0.13, 0.09), (-0.22, 0.09, 0.08), (-0.32, 0.065, 0.06), (-0.42, 0.06, 0.045), (-0.48, 0.068, 0.04), (-0.52, 0.04, 0.02)]
    g = [[V((math.cos(a) * w, math.sin(a) * d * (1 if math.sin(a) < 0 else 0.6) - 0.02, z)) for a in [i * math.tau / n for i in range(n + 1)]] for z, w, d in rows]
    c = C(tint)
    sheet(q, g, "bone", lambda co, t: mulc(mixc(c, C("#5c523e"), 0.8 * smooth01(noise.noise(co * 7 + sd) * 2 + 0.05)), 0.75 + 0.25 * smooth01(-co.z * -4 + 1)), 0.5, outward=lambda p: V((p.x, p.y + 0.01, 0)))
    for sx in (-1, 1):
        for k, (x, y, z, w, h) in enumerate(((0.1, -0.055, -0.13, 0.036, 0.042), (0.024, -0.058, -0.425, 0.012, 0.055))):
            o = V((sx * (0.75 if k == 0 else 0.15), -1, 0)).normalized()
            t_ = UP.cross(o).normalized()
            p0 = V((sx * x, y, z)) + o * 0.022
            ring_ = [p0 + t_ * math.cos(a) * w + UP * math.sin(a) * h for a in [i * math.tau / 8 for i in range(8)]]
            if (ring_[1] - ring_[0]).cross(ring_[2] - ring_[1]).dot(o) < 0:
                ring_ = ring_[::-1]
            q.face([q.v(p) for p in ring_], [(0, 0)] * 8, [C(NIGHT)] * 8, "detail", [o] * 8)
            if k == 0:
                tube(q, [p + o * 0.0 for p in ring_ + ring_[:1]], [0.012] * 9, "bone", sides=4, colfn=plain(tint))
        if horns:
            pts = smooth([V((sx * 0.09, 0, 0.0)), V((sx * 0.2, 0.0, 0.0)), V((sx * 0.33, -0.03, 0.05)), V((sx * 0.4, -0.07, 0.17 * horns)), V((sx * 0.37, -0.09, 0.29 * horns))], 2)
            k = len(pts)
            tube(q, pts, [0.042 * (1 - i / (k - 1)) ** 0.7 + 0.003 for i in range(k)], "bone", sides=7, colfn=lambda f, th, co: mixc(C("#7c705c"), C("#1c1814"), smooth01(f * 1.4)))
    into(m, q, at, r, s)


def stakes(m, rng, pts, h=(1.6, 2.2), r=0.05, lean=(0, 0)):
    for p in pts:
        p = V(p)
        hh = rng.uniform(*h)
        pole(m, rng, p - UP * 0.35, p + V((lean[0] + rng.uniform(-0.06, 0.06), lean[1], hh)), r, cap="point", sides=6)


def weeds(m, rng, pts, h=(0.35, 0.6)):
    for p in pts:
        tuft(m, rng, p, rng.uniform(*h), 2, "grass_tall" if rng.random() < 0.7 else "grass_short")


def along(rng, a, b, n, spread=0.12):
    a, b = V(a), V(b)
    return [a.lerp(b, (k + rng.random()) / n) + V((0, rng.uniform(-spread, spread), 0)) for k in range(n)]


def gen_hexed_palisade(rng, v):
    """Four metres of rampart, outside to the front: house doors with their numbers still on; harrows, teeth outward; cart wheels between posts; a hay cart tipped on its side."""
    m = M()
    if v == 0:
        x = -2.05
        for k in range(4):
            w = [0.95, 0.85, 1.05, 0.9][k]
            r = rot(x=[-0.05, 0.03, -0.08, 0.02][k], y=[0.05, -0.04, 0.02, -0.07][k])
            door(m, rng, (x, 0.0, [-0.08, 0.08, -0.05, 0.0][k]), r, w, [2.05, 1.9, 2.15, 1.95][k], DOORS[[0, 3, 1, 2][k]], [0, 14, 0, 7][k], [None, None, 2, None][k])
            x += w + 0.05
        for z in (0.55, 1.45):
            pole(m, rng, (-2.15, 0.13, z), (2.1, 0.13, z + rng.uniform(-0.08, 0.08)), 0.05, segs=4)
        stakes(m, rng, [(-2.0, 0.22, 0), (-0.95, 0.22, 0), (0.05, 0.22, 0), (1.05, 0.22, 0), (2.0, 0.22, 0)], (2.2, 2.7), 0.06)
        for x in (-1.5, 1.45):
            pole(m, rng, (x, 1.1, -0.1), (x, 0.2, 1.5), 0.05)
        hood(m, rng, (0.08, 0.2, 2.5), 1.1, rot(x=0.2, y=0.1), 0)
        fork(m, rng, (1.5, 0.28, 0), (0.05, -0.02, 1), 2.0)
    elif v == 1:
        for x in (-1.42, 0.02, 1.45):
            harrow(m, rng, (x, 0.02, 0.62 + 0.06 * math.sin(x * 5)), rot(x=0.12, y=0.04 * math.sin(x * 3)), 1.36, 1.25)
        stakes(m, rng, [(-2.12, 0.12, 0), (-0.7, 0.14, 0), (0.74, 0.14, 0), (2.14, 0.12, 0)], (2.1, 2.5), 0.07)
        for z in (0.95, 1.6):
            pole(m, rng, (-2.2, 0.2, z), (2.2, 0.2, z + 0.03), 0.045, segs=4)
        for k in range(8):  # sacks of earth at the foot
            bag(m, rng, (-1.85 + 0.53 * k, -0.02 + 0.1 * (k % 2), 0.0), 0.95, tint=["#a49880", "#8c8474", "#b0a48c"][k % 3], lie=True)
        for k in range(5):
            bag(m, rng, (-1.5 + 0.7 * k, 0.03, 0.27), 0.85, tint=["#8c8474", "#a49880"][k % 2], lie=True)
        hood(m, rng, (0.78, 0.12, 2.18), 1.1, rot(x=0.25, z=-0.2), 1)
        for x, z in ((-0.7, 1.6), (0.74, 1.62)):
            lash(m, rng, (x, 0.17, z), (0.5, 0, 1), 0.1, 3)
    elif v == 2:
        for x, r_, z, y in ((-1.35, 0.78, 0.74, 0.0), (0.12, 0.66, 0.6, 0.02), (1.42, 0.74, 0.7, 0.0), (0.7, 0.5, 1.62, 0.03)):
            cartwheel(m, rng, (x, y, z), rot(x=-0.06, y=rng.uniform(0, 1)), r_, broken=3 if r_ == 0.66 else 0)
        cartwheel(m, rng, (-0.55, 0.02, 1.66), rot(x=-0.04, y=0.3), 0.48)
        stakes(m, rng, [(-2.15, 0.12, 0), (-0.6, 0.18, 0), (0.75, 0.18, 0), (2.18, 0.12, 0)], (2.2, 2.6), 0.065)
        stakes(m, rng, [(-1.62, -0.12, 0), (-1.05, -0.14, 0), (1.12, -0.12, 0), (1.75, -0.12, 0)], (1.5, 1.95), 0.04, (0, -0.2))
        for z in (0.35, 1.2):
            pole(m, rng, (-2.25, 0.16, z), (2.25, 0.16, z), 0.045, segs=4)
        scythe(m, rng, (-2.05, -0.05, 0.4), rot(x=0.05, z=math.pi, y=0.08), 1.15, False)
        scythe(m, rng, (2.05, -0.05, 0.4), rot(x=-0.05, y=-0.06), 1.15, False)
        for x, z in ((-0.6, 1.2), (0.75, 1.2)):
            lash(m, rng, (x, 0.17, z), (0.5, 0, 1), 0.1, 3)
        ribbon(m, rng, (0.78, 0.1, 2.15), 0.6, 0.1, RED, 0.6, "homespun")
    else:
        q = M()  # the bed of a cart seen from below
        for k in range(6):
            board(q, rng, (-1.5, 0, 0.12 + 0.24 * k), (1.5, 0, 0.12 + 0.24 * k), 0.225, 0.04, FRONT, "#8c8074", 2, 0.03)
        for x in (-1.1, 0.0, 1.1):
            board(q, rng, (x, -0.06, 0), (x, -0.06, 1.5), 0.12, 0.09, FRONT, "#7c7064", 1)
        withy(q, rng, [(-0.1, -0.13, -0.2), (-0.1, -0.13, 1.7)], 0.055, "#7c7064", 6)
        for z in (0.35, 1.15):
            withy(q, rng, [(-1.4, -0.04, z), (-2.2, -0.05, z + 0.1), (-2.75, 0.0, z + 0.45)], 0.05, "#8c8072", 6)
        cartwheel(q, rng, (-0.1, -0.16, 1.72), rot(x=math.pi / 2), 0.62)
        into(m, q, (0.35, 0.05, 0.05), rot(x=0.1, y=-0.03))
        stakes(m, rng, [(-1.35, 0.25, 0), (-0.35, 0.3, 0), (0.7, 0.3, 0), (1.9, 0.25, 0)], (1.9, 2.4), 0.06)
        door(m, rng, (-2.35, 0.12, -0.05), rot(y=0.1, x=-0.06), 0.9, 1.9, DOORS[2], 9)
        for x in (-0.6, 1.4):
            pole(m, rng, (x, 1.1, -0.1), (x, 0.25, 1.3), 0.05)
        for k in range(4):
            bag(m, rng, (0.0 + 0.55 * k, -0.35, 0), 0.95, tint="#a49880", lie=True)
        for a, d in (((-1.9, 0.32, 0), (0.1, 0, 1)), ((1.75, 0.35, 0), (-0.06, 0, 1))):
            fork(m, rng, a, d, 2.1, tines=3)
        hood(m, rng, (0.72, 0.3, 2.12), 1.1, rot(x=0.2, z=0.3), 2)
    weeds(m, rng, along(rng, (-2.1, -0.2, 0), (2.1, -0.2, 0), 9))
    return m


def gen_hexed_gate(rng, v):
    """The gate: two leaning elms, a wagon axle with its wheels for a lintel, scythes hung in a row over the way, barn doors standing open, hoods that watch both roads."""
    m = M()
    g = 2.0
    for sx in (-1, 1):
        pole(m, rng, (sx * g, 0, -0.5), (sx * (g + 0.12), 0.05, 4.1), 0.17, "#8c8072", segs=4, sides=9)
        pole(m, rng, (sx * (g + 0.75), 0.05, -0.4), (sx * (g + 0.35), 0.05, 2.9), 0.1, "#8c8072", sides=7)
        pole(m, rng, (sx * (g + 0.2), 1.4, -0.1), (sx * (g + 0.05), 0.12, 2.6), 0.08, sides=7)
        for z in (3.45, 2.75):
            lash(m, rng, (sx * (g + 0.11), 0.03, z), UP, 0.19, 4, 0.02)
        # barn door leaves
        door(m, rng, (sx * (g - 0.14), -0.12, 0.08) if sx < 0 else (sx * (g - 0.14), -0.12, 0.08), rot(z=-1.95 if sx < 0 else -math.pi + 1.95 + 0.25), 1.55, 2.35, "#7c7268", 0, 3 if sx > 0 else None, True, True)
        # rampart ends
        door(m, rng, (sx * g + (0.2 if sx > 0 else -1.15), 0.12, 0.0), rot(y=0.04 * sx, x=-0.04), 0.95, 2.0, DOORS[0 if sx > 0 else 1], 10 if sx < 0 else 0)
        stakes(m, rng, [(sx * (g + 1.2), 0.18, 0)], (2.3, 2.5), 0.07)
        hood(m, rng, (sx * (g + 0.13), 0.02, 4.1), 1.45, rot(x=0.35, z=0.25 * sx), 0 if sx < 0 else 1)
        straws(m, rng, (sx * (g + 0.13), 0.02, 4.12), (0, 0, -1), 10, 0.45, 0.8, 0.1, 1)
        g_ = M()
        gourd(g_, rng, (0, 0, 0), 0.27, PK[1] if sx < 0 else PK[3], "hollow" if sx < 0 else "tired", 0.85, 9, sides=26, rings=10)
        into(m, g_, (sx * (g - 0.05), -0.62, 0), rot(z=0.2 * sx))
    beam_z = 3.45
    pole(m, rng, (-2.75, -0.02, beam_z + 0.08), (2.8, -0.02, beam_z - 0.04), 0.12, "#847868", segs=5, sides=8)
    pole(m, rng, (-2.45, 0.05, 2.82), (2.5, 0.05, 2.76), 0.07, segs=4)
    for sx in (-1, 1):
        cartwheel(m, rng, (sx * 2.78, -0.05, beam_z), rot(z=math.pi / 2, x=0.0) @ rot(y=0.3), 0.6)
    cartwheel(m, rng, (0, -0.12, beam_z + 0.62), rot(x=-0.1, y=0.2), 0.66, 10)
    # an ox skull before the nave
    oxskull(m, rng, (0, -0.3, beam_z + 0.86), 1.5, rot(x=0.12))
    for k in range(7):  # scythe blades over the way, points down
        x = -1.5 + 0.5 * k
        a = V((x, -0.02, 2.7))
        s_ = 1 if k % 2 else -1
        ln = [0.75, 0.95, 0.85, 1.05, 0.9, 0.95, 0.7][k]
        cordage(m, [(x, 0.0, 2.82), a], 0.012)
        blade_strip(m, bez(a, a + V((0.16 * s_, 0, -ln * 0.5)), a + V((0.02 * s_, 0, -ln)), 6), [0.05 * s_, 0.09 * s_, 0.09 * s_, 0.08 * s_, 0.06 * s_, 0.035 * s_, 0], Y)
    for x, ln in ((-1.75, 1.0), (1.7, 0.8)):
        ribbon(m, rng, (x, -0.05, 3.4), ln, 0.16, RED, 0.75, "homespun")
    weeds(m, rng, along(rng, (-3.1, -0.15, 0), (-1.9, -0.15, 0), 4) + along(rng, (1.9, -0.15, 0), (3.1, -0.15, 0), 4))
    return m


def gen_hexed_tent(rng, v):
    """Corn sacks sewn together over hay forks; a cart turned over, its open side hung with sacking; a hollowed rick with a hood of straw."""
    m = M()
    if v == 0:
        L_, w, h = 1.45, 1.35, 1.95
        for y in (-L_, L_):
            for sx in (-1, 1):
                fork(m, rng, (sx * (w + 0.12), y, -0.15), (-sx * (w + 0.02), 0.0, h + 0.2), 2.35, tines=3, wood=True)
            lash(m, rng, (0, y, h), Y, 0.06, 3)
        pole(m, rng, (0, -L_ - 0.3, h + 0.03), (0, L_ + 0.25, h - 0.02), 0.045)
        tints = ["#a89c86", "#8c8474", "#b4aa94", "#7c7668"]
        for sx in (-1, 1):
            ny, nx = 6, 10
            grid = []
            for j in range(ny + 1):
                t = j / ny
                row = []
                for i in range(nx + 1):
                    u = i / nx * 2 - 1
                    p = V((sx * (0.03 + (w + 0.28) * t), u * (L_ + 0.12 + 0.12 * t), h + 0.08 - (h + 0.05) * t))
                    n_ = V((sx * h, 0, w)).normalized()
                    p -= n_ * (0.16 * math.sin(math.pi * t) * (1 - (u * u) ** 2 * 0.7) - 0.025 * math.sin(i * 3.1 + j * 2))
                    if j == ny:
                        p += V((sx * rng.uniform(0, 0.12), 0, rng.uniform(0, 0.06)))
                    row.append(p)
                grid.append(row)
            sd = rng.uniform(0, 9)
            cc = [clothc(rng, t_, 0.6, 0.35) for t_ in tints]
            for j in range(0, ny, 2):  # sewn of whole sacks: each its own tone
                for i in range(0, nx, 2):
                    if (i, j, sx) == (6, 2, 1):
                        continue
                    k = int(noise.noise(V((i * 1.7, j * 2.3, sd + sx))) * 10) % 4
                    sub = [r_[i:i + 3] for r_ in grid[j:j + 3]]
                    sheet(m, sub, "sack", lambda co, t_, k=k: cc[k](co), 0.7, outward=lambda q, sx=sx: V((sx, 0, 0.7)), back=C("#38342c"))
            for j in (2, 4):  # seams
                tube(m, [p + V((sx * 0.012, 0, 0.012)) for p in grid[j]], [0.011] * (nx + 1), "detail", sides=3, colfn=plain("#4c4438"))
            for y in (-1.2, -0.1, 1.1):
                pole(m, rng, (sx * (w + 0.62), y, -0.1), (sx * (w + 0.74), y, 0.25), 0.025, segs=1, sides=5)
                cordage(m, [(sx * (w + 0.27), y, 0.08), (sx * (w + 0.7), y, 0.16)], 0.01)
        cb = clothc(rng, "#8c8474", 0.6)
        n = 6
        g = [[V((x_, L_ + 0.1, z_)) for x_, z_ in ((-(w + 0.2) * (1 - j / n) + 2 * (w + 0.2) * (1 - j / n) * i / 6, (h + 0.05) * j / n) for i in range(7))] for j in range(n + 1)]
        sheet(m, g, "sack", lambda co, t: cb(co), 0.7, outward=lambda q: Y, back=C("#38342c"))
        for sx in (-1, 1):  # flaps, tied back
            g = [[V((sx * ((w + 0.15) * (1 - j / n) * (1 - 0.62 * i / 3) + 0.02), -L_ - 0.12 - 0.12 * math.sin(i * 1.4) - 0.1 * i / 3, 0.04 + (h) * j / n)) for i in range(4)] for j in range(n + 1)]
            fc = clothc(rng, "#a89c86", 0.6)
            sheet(m, g, "sack", lambda co, t: fc(co), 0.7, outward=lambda q: FRONT, back=C("#38342c"))
        disc(m, (0, 0, 0), 1.35, C("#4a4238"), seed=1)
        FF.bedroll(m, rng, (-0.55, 0.25, 0.02), 0.1, "#8a7e6c", "#5c5a64")
        bag(m, rng, (0.75, 0.6, 0), 0.9)
        hood(m, rng, (0, -L_ - 0.35, h + 0.05), 1.0, rot(x=0.5), 0)
        g_ = M()
        gourd(g_, rng, (0, 0, 0), 0.2, PK[1], "tired", 0.85, 8, sides=24, rings=9)
        into(m, g_, (0.95, -L_ - 0.45, 0), rot(z=0.2))
    elif v == 1:
        q = M()  # the overturned cart, its bed the roof
        for k in range(7):
            y = -0.9 + 0.3 * k
            board(q, rng, (-1.5, y, 0), (1.5, y, 0), 0.285, 0.045, UP, "#8c8074", 2, 0.04)
        for y in (-1.05, 1.05):
            for z in (-0.2, -0.45):
                board(q, rng, (-1.5, y, z), (1.5, y, z), 0.2, 0.03, Y, "#8c8074", 2)
            for x in (-1.3, 0, 1.3):
                board(q, rng, (x, y * 1.03, 0.03), (x, y * 1.05, -0.65), 0.08, 0.06, Y, "#7c7064", 1)
        for x in (-0.7, 0.7):
            board(q, rng, (x, -1.0, 0.07), (x, 1.0, 0.07), 0.12, 0.1, UP, "#7c7064", 1)
        withy(q, rng, [(0, -1.35, 0.17), (0, 1.35, 0.17)], 0.06, "#7c7064", 6)
        for sy in (-1, 1):
            cartwheel(q, rng, (0, sy * 1.22, 0.2), rot(z=0.06 * sy, y=0.3), 0.66, broken=0 if sy < 0 else 3)
        for y in (-0.5, 0.5):
            withy(q, rng, [(1.3, y, 0.1), (2.2, y * 0.9, 0.05), (3.0, y * 0.75, -0.25)], 0.05, "#8c8072", 6)
        into(m, q, (0, 0.1, 1.5), rot(x=0.09, y=0.09))
        stakes(m, rng, [(-1.35, -0.95, 0), (-1.35, 1.1, 0)], (1.6, 1.62), 0.06)
        for x, y in ((1.3, -0.95), (1.3, 1.1)):
            pole(m, rng, (x, y, -0.3), (x, y, 1.35), 0.06)
        awning(m, rng, (-1.55, 1.1, 1.55), (1.5, 1.1, 1.3), (1.75, 1.75, 0.05), (-1.8, 1.75, 0.05), "#948a78", 0.05, 8, 4)
        awning(m, rng, (-1.55, 1.1, 1.62), (-1.55, -0.95, 1.8), (-1.85, -0.95, 0.05), (-1.85, 1.3, 0.05), "#a89c86", 0.04, 6, 4)
        g = [[V((1.5 - 0.17 * i, -1.02 - 0.06 * math.sin(i * 2.0), 1.35 - 1.15 * j / 5 + (rng.uniform(0, 0.1) if j == 5 else 0))) for i in range(6)] for j in range(6)]
        fc = clothc(rng, "#8c8474", 0.6)
        sheet(m, g, "sack", lambda co, t: fc(co), 0.7, outward=lambda q_: FRONT, back=C("#38342c"))
        for k in range(4):
            straws(m, rng, (-0.7 + 0.5 * k, 0.4, 0.04), (0.6 * (-1) ** k, -0.6, 0.12), 7, 0.6, 1.2, 0.25, 2)
        FF.bedroll(m, rng, (-0.3, 0.3, 0.05), 1.35, "#8a7e6c", "#6a4a46")
        basket(m, rng, (-1.0, -1.3, 0), 0.25, 0.24, ("#74606c", "#a89c88"))
        hood(m, rng, (-1.42, -1.05, 1.95), 1.05, rot(x=0.3), 3)
        pole(m, rng, (-1.42, -1.0, 1.4), (-1.42, -1.03, 2.0), 0.03, segs=1)
    else:
        n, R_ = 20, 1.55
        sd = V((rng.uniform(0, 50), 0, 0))
        prof = [(0.0, 1.0), (0.45, 1.06), (0.95, 1.08), (1.4, 1.02), (1.62, 1.18), (1.95, 0.86), (2.35, 0.55), (2.75, 0.27), (3.05, 0.09)]
        base, green = C("#a8a090"), GREEN("#56683e")

        def hue(co, t):
            k = 0.78 + 0.55 * noise.noise(co * 2 + sd)
            return mixc(mulc(base, k), green, 0.65 * smooth01(noise.noise(co * 0.9 + sd) * 2 + 0.05 + 0.25 * (co.z > 1.6)))
        half = 0.36
        grid = []
        for z, k in prof:
            row = []
            for i in range(n + 1):
                a = -math.pi / 2 + i * math.tau / n
                p = flat(a) * R_ * k * (1 + 0.09 * noise.noise(flat(a) * 1.6 + V((0, 0, z)) + sd))
                row.append(p + V((0.06 * z, 0, z)))
            grid.append(row)
        open_ = lambda i, j: j < 3 and i in (0, n - 1)  # noqa: E731
        sheet(m, grid, "straw", hue, 1.1, outward=lambda q: V((q.x, q.y, 0.3)), skip=open_, back=C("#4a4438"))
        for i in range(n):  # shaggy eaves
            a = -math.pi / 2 + (i + 0.5) * math.tau / n
            straws(m, rng, flat(a) * R_ * 1.12 + V((0.1, 0, 1.62)), flat(a) * 0.6 - UP * 0.8, 3, 0.34, 0.5, 0.07, 1)
        straws(m, rng, (0.2, 0, 3.0), (0.05, 0, 1), 12, 0.5, 0.35, 0.08, 2)
        for z, k in ((1.0, 1.1), (2.2, 0.68)):
            cordage(m, [flat(-math.pi / 2 + (0.32 if z < 1.5 else 0) + (math.tau - (0.64 if z < 1.5 else 0)) * i / 18) * R_ * k + V((0.06 * z, 0, z + 0.03 * math.sin(i * 2))) for i in range(19)], 0.022)
        lash(m, rng, (0.18, 0, 2.95), UP, 0.17, 4, 0.02)
        # door frame of two scythe snaths, a sack for a curtain
        for sx in (-1, 1):
            withy(m, rng, [(sx * 0.56, -R_ * 1.02, -0.1), (sx * 0.55, -R_ * 1.08, 0.7), (sx * 0.38, -R_ * 1.13, 1.42)], 0.045, "#8c7e6c", 6)
        pole(m, rng, (-0.65, -R_ * 1.13, 1.4), (0.65, -R_ * 1.13, 1.45), 0.045)
        g = [[V((-0.5 + 0.16 * i + 0.015 * j * j, -R_ * 1.14 - 0.03 * math.sin(i * 2.2) - 0.02 * j, 1.42 - 1.2 * j / 5 + (rng.uniform(0, 0.12) if j == 5 else 0))) for i in range(5)] for j in range(6)]
        fc = clothc(rng, "#a89c86", 0.6)
        sheet(m, g, "sack", lambda co, t: fc(co), 0.6, outward=lambda q_: FRONT, back=C("#38342c"))
        disc(m, (0, 0, 0.01), 1.45, C("#38322a"), seed=6)
        hood(m, rng, (0.0, -R_ * 1.13 - 0.05, 1.62), 1.0, rot(x=0.15), 0)
        fork(m, rng, (1.2, -1.75, -0.03), (-0.12, 0.25, 1), 1.7)
        g_ = M()
        gourd(g_, rng, (0, 0, 0), 0.21, PK[3], "hollow", 0.85, 8, sides=24, rings=9)
        into(m, g_, (-0.85, -1.85, 0), rot(z=-0.2))
    weeds(m, rng, [flat(k * math.tau / 9) * 2.0 * V((1, 0.9, 0)).length / 1.35 for k in range(9)])
    return m


def gen_hexed_hall(rng, v):
    """Their hall: bent elm crucks like a ship upside down, roofed with everything that was flat: doors, thatch, sacking, a harrow; in the smoke hole hangs the last bell-less yoke. Hoods along the ridge."""
    m = M()
    L_, w, h = 4.2, 2.65, 3.7
    ys = [-L_ + 2 * L_ * i / 4 for i in range(5)]

    def side(sx, t, y, out=0.0):
        """Point on the cruck line: t 0 foot .. 1 ridge."""
        a = t * math.pi / 2
        p = V((sx * w * max(0.0, math.cos(a)) ** 0.72, y, h * math.sin(min(a, math.pi / 2)) ** 0.92 + max(0.0, t - 1) * h))
        n_ = V((sx * math.cos(a) * 1.1, 0, math.sin(a) + 0.15)).normalized()
        return p + n_ * out
    for i, y in enumerate(ys):
        for sx in (-1, 1):
            pts = [side(sx, t, y + 0.03 * math.sin(t * 9 + i)) for t in (0.0, 0.2, 0.42, 0.65, 0.85, 1.06)]
            pts[0].z = -0.35
            tube(m, pts, taper(6, 0.15, 0.085), "bark_dead", sides=7, colfn=log_col(rng, "#8c8072", 0.25), cap1="flat")
        if i in (0, 4):
            pole(m, rng, (-w * 0.72, y, 2.35), (w * 0.72, y, 2.4), 0.08)
    pole(m, rng, (0, -L_ - 0.75, h + 0.1), (0, L_ + 0.5, h - 0.02), 0.1, segs=5, sides=8)
    for sx in (-1, 1):
        for t in (0.27, 0.55, 0.8):
            pole(m, rng, side(sx, t, -L_ - 0.2, 0.1), side(sx, t, L_ + 0.2, 0.1), 0.05, segs=4)
    # the skin: panels between crucks, each of something else
    kinds = {(-1, 0): "doors", (-1, 1): "sack", (-1, 2): "straw", (-1, 3): "doors", (1, 0): "straw", (1, 1): "doors", (1, 2): "sack", (1, 3): "straw"}
    for (sx, i), kind in kinds.items():
        y0, y1 = ys[i] - 0.1, ys[i + 1] + 0.1
        if kind == "doors":
            for row, (ta, tb) in enumerate(((0.02, 0.36), (0.34, 0.66), (0.64, 0.97))):
                n = 2
                for k in range(n):
                    if (sx, i, row, k) == (1, 1, 2, 0):
                        continue  # smoke hole
                    ya = y0 + (y1 - y0) * k / n
                    a, b = side(sx, ta, ya, 0.17 + 0.03 * row), side(sx, tb, ya, 0.2)
                    z = (b - a).normalized()
                    r = Matrix((Y * -sx * -1, z.cross(Y * sx) * 1.0, z)).transposed()
                    # columns: X along the hall, Y inwards, Z up the slope
                    xx = Y if sx > 0 else -Y
                    yy = z.cross(xx)
                    r = Matrix((xx, yy, z)).transposed()
                    o = a if sx > 0 else side(sx, ta, ya + (y1 - y0) / n, 0.17 + 0.03 * row)
                    door(m, rng, o + xx * 0.02, r @ rot(y=rng.uniform(-0.05, 0.05)), (y1 - y0) / n - 0.03, (b - a).length * 1.12, DOORS[(row * 2 + k + i) % 5], [0, 12, 0][row] if k == 0 else 0, None, True, False)
        elif kind == "sack":
            cc = [clothc(rng, t_, 0.6, 0.4) for t_ in ("#a89c86", "#8c8474", "#b0a690")]
            nx, nt = 6, 8
            g = [[side(sx, 0.01 + 0.97 * j / nt, y0 + (y1 - y0) * k / nx, 0.17 - 0.09 * math.sin(math.pi * k / nx) + 0.02 * math.sin(k * 3 + j * 2)) for k in range(nx + 1)] for j in range(nt + 1)]
            for j in range(0, nt, 2):
                for k in range(0, nx, 2):
                    if (j, k) == (2, 2) and sx > 0:
                        continue
                    c_ = cc[(j // 2 * 2 + k // 2 + i) % 3]
                    sheet(m, [r_[k:k + 3] for r_ in g[j:j + 3]], "sack", lambda co, t_, c_=c_: c_(co), 0.7, outward=lambda q, sx=sx: V((sx, 0, 0.6)), back=C("#38342c"))
            for j in (2, 4, 6):
                tube(m, [p + V((sx * 0.012, 0, 0.012)) for p in g[j]], [0.012] * (nx + 1), "detail", sides=3, colfn=plain("#4c4438"))
        else:
            sd = V((rng.uniform(0, 50), 0, 0))
            nt = 4
            for j in range(nt):  # courses of straw, each over the one below
                ta, tb = j / nt * 0.97, min(1.0, (j + 1.35) / nt)
                g = [[side(sx, ta + (tb - ta) * f, y0 + (y1 - y0) * k / 6, 0.13 + 0.16 * (1 - f) + 0.05 * noise.noise(V((k, j, i)) + sd)) - (UP * rng.uniform(0, 0.1) if f == 0 else V((0, 0, 0))) for k in range(7)] for f in (0, 0.5, 1)]
                sheet(m, g, "straw", lambda co, t_, j=j: mixc(mulc(C("#aca494"), 0.7 + 0.35 * t_ + 0.5 * noise.noise(co * 1.7 + sd)), GREEN("#56683e"), 0.6 * smooth01(noise.noise(co * 0.8 - sd) * 2.2 + 0.2)), 1.1, outward=lambda q, sx=sx: V((sx, 0, 0.6)), back=C("#3c3830"))
                for k in range(5):
                    p = g[0][k].lerp(g[0][k + 1], rng.random())
                    straws(m, rng, p + V((sx * 0.02, 0, 0.05)), V((sx * 0.5, rng.uniform(-0.3, 0.3), -1)), 1, 0.3, 0.4, 0.04, 1)
    harrow(m, rng, side(1, 0.5, 1.05, 0.3), Matrix((Y, V((-0.75, 0, -0.65)).normalized() , V((-0.65, 0, 0.75)).normalized())).transposed(), 1.3, 1.1)
    # ridge: a comb of straw held by yokes
    for k in range(9):
        y = -L_ - 0.2 + (2 * L_ + 0.4) * k / 8
        straws(m, rng, (0.0, y, h + 0.12), (0.5 * (-1) ** k, 0, 0.35), 4, 0.5, 0.9, 0.12, 2)
        if k % 2 == 0:
            for sx in (-1, 1):
                withy(m, rng, [(-sx * 0.22, y, h + 0.55), (0, y, h + 0.2), (sx * 0.75, y, h - 0.28)], 0.035, "#847868", 5)
    # the front: a gable of boards, a wide door, over it a ram's-horned ox skull on crossed scythes
    f = -L_
    for sx in (-1, 1):
        for k in range(4):
            x = sx * (1.05 + 0.37 * k)
            top = h * math.sqrt(max(0.05, 1 - (abs(x) / w) ** 2.3)) * 0.97
            board(m, rng, (x, f - 0.02, -0.05), (x + 0.02 * sx, f - 0.02, top), 0.35, 0.04, FRONT, DOORS[k % 5], 2, 0.05)
    for k in range(5):
        x = -0.72 + 0.36 * k
        board(m, rng, (x, f - 0.02, 2.42), (x, f - 0.02, 3.35 + 0.2 * (1 - abs(x))), 0.34, 0.04, FRONT, BOARD, 1, 0.05)
    pole(m, rng, (-1.5, f - 0.1, 2.35), (1.5, f - 0.1, 2.42), 0.1, sides=8)
    for sx in (-1, 1):
        pole(m, rng, (sx * 0.88, f - 0.08, -0.4), (sx * 0.86, f - 0.08, 2.4), 0.1, sides=8)
        scythe(m, rng, (sx * 0.95, f - 0.2, 1.75), rot(y=-sx * 0.62) @ (rot(z=math.pi) if sx < 0 else ID), 1.2, False)
        g_ = M()
        gourd(g_, rng, (0, 0, 0), 0.26, [PK[1], PK[3]][sx > 0], ["tired", "weeping"][sx > 0], 0.85, 9, sides=26, rings=10)
        into(m, g_, (sx * 1.25, f - 0.5, 0), rot(z=0.2 * sx))
    oxskull(m, rng, (0, f - 0.26, 3.1), 1.45, rot(x=0.1))
    g = [[V((-0.8 + 0.2 * i, f - 0.12 - 0.05 * math.sin(i * 2.1), 2.33 - 1.1 * j / 5 - 0.55 * (i / 4) * j / 5 + (rng.uniform(0, 0.18) if j == 5 else 0))) for i in range(5)] for j in range(6)]
    fc = clothc(rng, "#7a5a54", 0)
    sheet(m, g, "homespun", lambda co, t: fc(co), 0.7, outward=lambda q: FRONT, back=C("#30282a"))
    # the back is closed with upright boards
    for k in range(13):
        x = -2.35 + 0.39 * k
        top = h * math.sqrt(max(0.05, 1 - (abs(x) / w) ** 2.3)) * 0.97
        board(m, rng, (x, L_ + 0.03, -0.05), (x, L_ + 0.03, top), 0.37, 0.04, Y, DOORS[k % 5], 1, 0.05)
    for x, y, k in ((0, -L_ - 0.68, 0), (0.02, L_ + 0.4, 1)):
        hood(m, rng, (x, y, h + 0.15), 1.5, rot(x=0.35 if k == 0 else -0.1, z=0 if k == 0 else math.pi), k)
    disc(m, (0, 0, 0), 2.6, C("#38322a"), seed=3)
    # embers seen through the door
    for k in range(6):
        a = k * math.tau / 6
        boulder(m, rng, (0.17, 0.14, 0.13), flat(a) * 0.5 + V((0, -2.0, 0)), 0.1, 1)
    embers(m, rng, (0, -2.0, 0.05), 0.35, 7, 0.07)
    weeds(m, rng, [V((sx * (w + 0.15), y, 0)) for sx in (-1, 1) for y in (-3.6, -2.2, -0.9, 0.6, 2.0, 3.4)], (0.45, 0.8))
    return m


def embers(m, rng, at, reach, n, size=0.07):
    at = V(at)
    for k in range(n):
        p = at + flat(k * 2.4) * reach * math.sqrt((k + 0.3) / n) + UP * rng.uniform(0, size * 0.6)
        hot = k % 3 != 2
        ball(m, p, size * rng.uniform(0.7, 1.15), mulc(C("#ff7a30"), rng.uniform(0.5, 1)) if hot else C("#1c1816"), "glow_ember" if hot else "detail", 0.7, 0)


def flames(m, rng, at, h, r, n=4):
    at = V(at)
    for k in range(n):
        o = flat(k * 2.4 + 0.5) * r * (0.0 if k == 0 else 0.7)
        hh = h * (1.0 if k == 0 else rng.uniform(0.45, 0.75))
        tube(m, [at + o, at + o + UP * hh * 0.25, at + o + V((0.05 * h, 0, hh * 0.62)), at + o + V((0.16 * h, 0, hh))], [r * 0.4, r * 0.52, r * 0.26, 0.003], "glow_ember", sides=6, colfn=grade("#ffb050", "#ff5a18"))


def charlog(m, rng, a, b, r=0.055):
    c0 = FF.charred(rng)
    tube(m, [V(a), (V(a) + V(b)) / 2 + rand_unit(rng) * 0.02, V(b)], [r, r * 0.95, r * 0.8], "bark_dead", sides=6, colfn=c0, cap0="flat", cap1="flat")


def gen_hexed_fire(rng, v):
    """The hearth: a cart tyre laid on stones, turnips on a hay fork, three pumpkins to sit on; and the fire basket, a harrow over a milk churn's fire, a kettle on it."""
    m = M()
    if v == 0:
        disc(m, (0, 0, 0), 1.25, C("#3a3530"), seed=2)
        disc(m, (0, 0, 0.012), 0.62, C("#1c1917"), seed=5)
        for k in range(9):
            a = k * math.tau / 9
            boulder(m, rng, (0.17, 0.13, 0.13), flat(a) * 0.62, 0.2, 1)
        iron(m, [flat(k * math.tau / 18) * 0.62 + UP * (0.19 + 0.02 * math.sin(k * 0.7)) for k in range(19)], 0.022, "#4c4440")
        for k in range(5):
            a = k * math.tau / 5 + 0.3
            charlog(m, rng, flat(a) * 0.55 + UP * 0.05, flat(a + 0.3) * 0.08 + UP * 0.38)
        embers(m, rng, (0, 0, 0.05), 0.36, 9)
        flames(m, rng, (0, 0, 0.12), 0.65, 0.2)
        pole(m, rng, (-0.95, 0.12, -0.2), (-0.9, 0.12, 0.75), 0.035)
        fork(m, rng, (-1.5, 0.15, 0.42), (1, -0.03, 0.17), 1.25)
        for k in range(3):
            ball(m, V((0.02 + 0.09 * (k % 2), 0.02 + 0.11 * (k - 1), 0.75 + 0.02 * k)), 0.062, C("#a89880"), "rind", 0.9, 1)
        for a, r_, c in ((-0.4, 0.3, PK[0]), (1.1, 0.33, PK[1]), (4.0, 0.3, PK[3])):
            gourd(m, rng, flat(a) * 1.4, r_, c, None, 0.62, 10, sides=18, rings=8, stem_=False)
        q = M()
        cartwheel(q, rng, (0, 0, 0), rot(x=math.pi / 2), 0.55, broken=3)
        into(m, q, (-0.85, -1.25, 0.12), rot(x=0.08))
        bag(m, rng, (0.2, 1.55, 0), 0.95, lie=True)
        lathe(m, (0.95, -0.95, 0), [(0, 0.02), (0.08, 0), (0.14, 0.09), (0.125, 0.09), (0.07, 0.03), (0, 0.03)], lambda co, n: C("#7c7064"), "planks", n=9)
        weeds(m, rng, [flat(k * 1.1) * 1.5 for k in range(6)], (0.25, 0.4))
    else:
        disc(m, (0, 0, 0), 0.95, C("#3a3530"), seed=2)
        cols = [flat(a) * 0.6 for a in (0.8, 2.35, 3.95, 5.5)]
        for k, p in enumerate(cols):  # bricks of peat and stones carry the harrow
            for j in range(3):
                boulder(m, rng, (0.17, 0.14, 0.15), p + UP * 0.21 * j, 0.15, 1)
        harrow(m, rng, (0, -0.55, 0.7), rot(x=-math.pi / 2), 1.3, 1.1)
        for k in range(4):
            charlog(m, rng, flat(k * 1.57 + 0.2) * 0.42 + UP * 0.05, flat(k * 1.57 + 0.6) * 0.06 + UP * 0.3)
        embers(m, rng, (0, 0, 0.05), 0.34, 9)
        flames(m, rng, (0, 0, 0.1), 0.5, 0.2)
        c = lambda co, n: mulc(C("#4a4644"), 0.75 + 0.5 * noise.noise(co * 6))  # noqa: E731
        lathe(m, (0.08, 0.0, 0.78), [(0, 0), (0.2, 0.02), (0.3, 0.16), (0.3, 0.3), (0.25, 0.4), (0.28, 0.44), (0.25, 0.44), (0.22, 0.38), (0, 0.36)], c, "metal_rust", n=14)
        for k in range(5):
            ball(m, V((0.08, 0, 1.14)) + flat(k * 2.4) * 0.12, 0.06, C(["#a89880", "#8c7a80", "#7c8468"][k % 3]), "rind", 0.7, 1)
        iron(m, bez((-0.2, 0, 1.18), (0.08, 0, 1.75), (0.36, 0, 1.18), 8), 0.012)
        withy(m, rng, [(0.15, 0.05, 1.12), (0.45, 0.2, 1.75)], 0.018, "#8c7e6c")
        for x, y, z in ((-0.4, -0.2, 0.75), (-0.42, 0.15, 0.75)):
            ball(m, V((x, y, z + 0.04)), 0.07, C("#a89880"), "rind", 0.85, 1)
        door(m, rng, (-0.55, -1.35, 0.22), rot(x=-math.pi / 2), 1.1, 0.42, DOORS[2], 0, None, False, False)
        for x in (-0.42, 0.42):
            boulder(m, rng, (0.16, 0.2, 0.16), (x, -1.15, 0), 0.3, 1)
        bag(m, rng, (1.15, 0.3, 0), 0.95)
        weeds(m, rng, [flat(k * 1.1) * 1.15 for k in range(6)], (0.25, 0.4))
    return m


def cage(m, rng, S, nu, us, vs, r=0.016, tint="#94846c", weave_=(), tex="bark_dead"):
    """Wicker: ribs along v at the given u, hoops along u at the given v; S(u, v) -> point (u in turns)."""
    for u in us:
        withy(m, rng, [S(u, v) for v in [vs[0] + (vs[-1] - vs[0]) * i / 7 for i in range(8)]], r * 1.15, tint, 4, tex)
    for j, v in enumerate(vs):
        withy(m, rng, [S(k / nu, v, 0.6 * r * (-1) ** (k + j)) for k in range(nu + 1)], r, tint, 3 if len(vs) > 6 else 4, tex)


def limbcage(m, rng, a, b, r0, r1, hoops=4, ribs=6, r=0.016, tint="#94846c", bend=(0, 0, 0)):
    """A wicker limb: rods bound by hoops, straw showing between them."""
    pts = bez(a, (V(a) + V(b)) / 2 + V(bend), b, 4)
    N = 4
    col = C(STRAW)
    sd = V((rng.uniform(0, 50), 0, 0))
    rad = [r0 + (r1 - r0) * i / N for i in range(N + 1)]
    tube(m, pts, [q * 0.8 for q in rad], "straw", sides=7, tex_w=0.6, tex_h=0.6, colfn=lambda f, th, co: mulc(col, 0.65 + 0.5 * noise.noise(co * 5 + sd)), cap0="flat", cap1="flat", cap_mat="straw")
    fr = W.frames(pts)
    for k in range(ribs):
        a_ = k * math.tau / ribs + 0.2
        withy(m, rng, [p + (n * math.cos(a_) + b_ * math.sin(a_)) * q * 0.98 for p, (t, n, b_), q in zip(pts, fr, rad)], r, tint, 4)
    for k in range(hoops):
        f = (k + 0.5) / hoops * N
        i = min(N - 1, int(f))
        p, q = pts[i].lerp(pts[i + 1], f - i), rad[i] + (rad[i + 1] - rad[i]) * (f - i)
        lash(m, rng, p, pts[i + 1] - pts[i], q, 2 if k % 2 else 1, 0.018 if r > 0.014 else 0.012, "#7c6c56")


def gen_hexed_effigy(rng, v):
    """Wicker for the burning that never comes: the one who bows, four metres, a ladder still leaning on his shoulder; and the hare, upright, listening."""
    m = M()
    if v == 0:
        for sx in (-1, 1):
            limbcage(m, rng, (sx * 0.42, 0.05, -0.05), (sx * 0.34, 0.05, 1.6), 0.24, 0.27, 4, 6, 0.022, bend=(sx * 0.1, -0.12, 0))
            boulder(m, rng, (0.3, 0.26, 0.2), (sx * 0.75, -0.2, 0), 0.4, 1)

        def S(u, v_, o=0.0):
            a = u * math.tau - math.pi / 2
            z = 1.5 + 1.75 * v_
            k = [0.5, 0.56, 0.5, 0.6, 0.74, 0.7, 0.35]
            f = v_ * 6
            i = min(5, int(f))
            q = k[i] + (k[i + 1] - k[i]) * (f - i)
            lean = -0.5 * v_ ** 2
            return V((math.cos(a) * (q + o), math.sin(a) * (q * 0.72 + o) + lean, z))
        cage(m, rng, S, 16, [k / 14 for k in range(14) if k not in (0,)], [0, 0.07, 0.2, 0.34, 0.47, 0.6, 0.74, 0.88, 1.0], 0.021)
        # what is in the cage: sheaves, and a small light
        for k in range(5):
            p = flat(k * 1.25) * 0.24 + V((0, -0.05, 1.62))
            straws(m, rng, p, (flat(k * 1.25) * 0.15 + UP), 9, 1.0, 0.25, 0.1, 2, 0.016)
        gourd(m, rng, (0.0, -0.3, 2.42), 0.2, PK[3], "hollow", 0.9, 8, sides=22, rings=9, seat=False)
        cordage(m, [(0, -0.3, 2.6), (0, -0.42, 3.15)], 0.012)
        # arms hang down, too long
        for sx in (-1, 1):
            sh = V((sx * 0.72, -0.35, 3.0))
            el = V((sx * 1.12, -0.55, 2.0))
            ha = V((sx * 0.98, -0.85, 1.05))
            limbcage(m, rng, sh, el, 0.21, 0.17, 3, 5, 0.02)
            limbcage(m, rng, el, ha, 0.17, 0.12, 3, 5, 0.018)
            twigs(m, rng, ha, (sx * 0.05, -0.15, -1), 0.5, 5, 0.6, "#6c5e4c")
            for k in range(3):  # sheaves for shoulders
                straws(m, rng, sh + V((-sx * 0.1, 0.05 + 0.12 * (k - 1), 0.1)), (sx * 0.8, 0.5 * (k - 1), 0.15), 7, 0.55, 0.35, 0.08, 2)
        # the head: woven, bowed, no face but a gap
        hd = V((0, -0.72, 3.25))

        def H_(u, v_, o=0.0):
            a = u * math.tau - math.pi / 2
            t = 0.35 + 2.45 * v_
            q = V((math.cos(a) * (math.sin(t) * 0.36 + o), math.sin(a) * (math.sin(t) * 0.36 + o), -math.cos(t) * 0.44))
            return hd + rot(x=0.45) @ q
        cage(m, rng, H_, 14, [k / 12 for k in range(12) if k not in (0, 1, 11)], [0.0, 0.2, 0.4, 0.75, 0.9, 1.0], 0.018)
        ball(m, hd, 0.26, C("#2a251f"), "detail", 1.1, 1)
        for k in range(9):
            a = k * math.tau / 9
            straws(m, rng, hd + V((0, 0.12, 0.35)), flat(a) * 0.55 + UP, 2, 0.6, 0.3, 0.06, 1)
        q = M()  # ladder
        for x in (-0.2, 0.2):
            withy(q, rng, [(x, 0, 0), (x * 0.9, 0, 3.4)], 0.032, "#94846e", 5)
        for k in range(9):
            withy(q, rng, [(-0.2, 0, 0.3 + 0.36 * k), (0.2, 0, 0.3 + 0.36 * k)], 0.018, "#94846e")
        into(m, q, (1.55, 0.55, -0.05), rot(y=-0.27, x=0.1, z=0.5))
        for k in range(8):
            straws(m, rng, flat(k * 0.8) * 0.95 + UP * 0.02, flat(k * 0.8 + 1) + UP * 0.2, 4, 0.5, 0.9, 0.12, 1)
        ribbon(m, rng, (0.55, -0.6, 2.7), 0.9, 0.12, RED, 0.8, "homespun")
    else:
        def S(u, v_, o=0.0):  # sitting body
            a = u * math.tau - math.pi / 2
            f = v_ * 6
            k = [0.55, 0.78, 0.8, 0.68, 0.52, 0.42, 0.26]
            i = min(5, int(f))
            q = k[i] + (k[i + 1] - k[i]) * (f - i)
            return V((math.cos(a) * (q * 0.8 + o), math.sin(a) * (q + o) + 0.35 - 0.62 * v_, 0.1 + 1.75 * v_))
        cage(m, rng, S, 16, [k / 13 for k in range(13)], [0, 0.12, 0.26, 0.4, 0.54, 0.68, 0.82, 1.0], 0.021)
        for k in range(6):
            p = V((0, 0.3, 0.12)) + flat(k * 1.05) * 0.35
            straws(m, rng, p, flat(k * 1.05) * 0.1 + V((0, -0.25, 1)), 8, 0.95, 0.3, 0.12, 2, 0.016)
        for sx in (-1, 1):  # haunches, long feet, forelegs
            limbcage(m, rng, (sx * 0.52, 0.42, 0.85), (sx * 0.62, -0.35, 0.28), 0.3, 0.2, 3, 5, 0.019, bend=(sx * 0.12, 0, 0.1))
            limbcage(m, rng, (sx * 0.62, 0.05, 0.1), (sx * 0.62, -0.95, 0.09), 0.13, 0.09, 3, 5, 0.016)
            limbcage(m, rng, (sx * 0.3, -0.42, 1.45), (sx * 0.24, -0.85, 0.95), 0.12, 0.08, 2, 5, 0.015, bend=(0, -0.02, -0.12))
            twigs(m, rng, (sx * 0.24, -0.86, 0.92), (0, -0.4, -1), 0.24, 4, 0.5)
        hd = V((0, -0.5, 2.1))

        def H_(u, v_, o=0.0):
            a = u * math.tau
            t = 0.3 + 2.55 * v_
            q = V((math.cos(a) * (math.sin(t) * 0.27 + o), -math.cos(t) * 0.45, math.sin(a) * (math.sin(t) * 0.31 + o)))
            return hd + rot(x=-0.18) @ q
        cage(m, rng, H_, 12, [k / 10 for k in range(10)], [0.0, 0.17, 0.34, 0.52, 0.7, 0.86, 1.0], 0.017)
        ball(m, hd, 0.23, C("#2a251f"), "detail", 1.0, 1)
        for sx in (-1, 1):
            tube(m, [hd + V((sx * 0.24, -0.1, 0.09)), hd + V((sx * 0.285, -0.11, 0.09))], [0.075, 0.05], "bone", sides=8, colfn=plain("#b8ae98"), cap1="flat", cap_mat="bone")
            ball(m, hd + V((sx * 0.288, -0.115, 0.09)), 0.028, C(NIGHT), "detail", 1, 0)
            # ears
            for o in (-1, 1):
                withy(m, rng, smooth([hd + V((sx * 0.1, 0.12, 0.25)), hd + V((sx * 0.17 + o * 0.1, 0.22, 0.7)), hd + V((sx * 0.24 + o * 0.07, 0.34 + 0.12 * (sx > 0), 1.15)), hd + V((sx * 0.3 + (0.12 if sx > 0 else 0), 0.42 + 0.25 * (sx > 0), 1.5 - 0.14 * (sx > 0)))], 2), 0.022, "#94846c")
            for k in range(6):
                t = 0.15 + 0.13 * k
                c0 = hd + V((sx * (0.1 + 0.2 * t), 0.12 + 0.3 * t, 0.25 + 1.25 * t))
                ww = 0.1 * math.sin(math.pi * (0.15 + 0.85 * t) * 0.95)
                withy(m, rng, [c0 - X * ww, c0 + V((0, 0.015, 0)), c0 + X * ww], 0.013, "#94846c", 3)
            straws(m, rng, hd + V((sx * 0.13, 0.18, 0.4)), (sx * 0.15, 0.25, 1), 5, 0.7, 0.12, 0.04, 1)
            for k in range(3):
                withy(m, rng, [hd + V((sx * 0.1, -0.42, -0.02)), hd + V((sx * 0.4, -0.5 - 0.05 * k, 0.05 * (k - 1)))], 0.006, "#94846c", 3)
        lash(m, rng, (0, -0.33, 1.8), (0, -0.35, 1), 0.27, 3, 0.022, RED)
        ribbon(m, rng, (0.2, -0.45, 1.78), 0.7, 0.1, RED, 0.8, "homespun")
        for sx in (-1, 1):  # it stands on a sledge
            board(m, rng, (sx * 0.62, 1.1, 0.02), (sx * 0.62, -1.15, 0.02), 0.12, 0.09, UP, "#847868", 2)
        for k in range(4):
            board(m, rng, (-0.72, -0.8 + 0.5 * k, 0.08), (0.72, -0.8 + 0.5 * k, 0.08), 0.16, 0.035, UP)
    weeds(m, rng, [flat(k * 0.9) * 1.25 for k in range(7)])
    return m


def tatters(m, rng, at, w, h, tint, mat="sack", nx=6, ny=8, side=X, tear=0.3, belly=0.1, face=None, taper_=0.0):
    """A cloth hanging from a bar at `at` (its upper left corner), moved by the wind, its foot in rags. face(x, z) in 0..1 paints it dark where true."""
    side = V(side)
    out = side.cross(UP) * -1
    col = clothc(rng, tint, 0)
    cut = [rng.uniform(0, tear) for _ in range(nx + 1)]
    ph = rng.uniform(0, 6)
    g = []
    for j in range(ny + 1):
        t = j / ny
        row = []
        for i in range(nx + 1):
            u = i / nx
            ww = w * (1 - taper_ * t)
            p = V(at) + side * (w * 0.5 + (u - 0.5) * ww) - UP * h * t * (1 - cut[i] * t * t)
            p += out * math.sin(u * 5 + t * 3 + ph) * 0.05 * (0.3 + t) - out * belly * math.sin(math.pi * t) + WIND * 0.18 * t * t * h
            row.append(p)
        g.append(row)
    sheet(m, g, mat, lambda co, t: col(co), 0.7, outward=lambda q: FRONT, back=mulc(C(tint), 0.4))
    return lambda u, v_, o=0.02: (lambda i, j, fx, fy: (g[j][i].lerp(g[j][i + 1], fx)).lerp(g[j + 1][i].lerp(g[j + 1][i + 1], fx), fy) + FRONT * o)(min(nx - 1, int(u * nx)), min(ny - 1, int(v_ * ny)), u * nx - min(nx - 1, int(u * nx)), v_ * ny - min(ny - 1, int(v_ * ny)))


def painted(m, S, poly, col=NIGHT):
    """A flat shape on a hanging cloth, polygon in its (u, v)."""
    mid = (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    c0 = S(*mid)
    for a, b in zip(poly, poly[1:] + poly[:1]):
        f = [c0, S(*a), S(*b)]
        n = (f[1] - f[0]).cross(f[2] - f[0])
        if n.y > 0:
            f, n = [f[0], f[2], f[1]], -n
        n = n.normalized() if n.length > 1e-12 else FRONT
        m.face([m.v(p) for p in f], [(0, 0)] * 3, [C(col)] * 3, "detail", [n] * 3)


def gen_hexed_banner(rng, v):
    """The sack with two burnt holes, sickles for a fringe; a smock nailed up by its sleeves under crossed scythes; three hoods on one bent pole."""
    m = M()
    if v == 0:
        pole(m, rng, (0, 0.06, -0.4), (0.06, 0.06, 4.0), 0.07, sides=7, segs=4)
        pole(m, rng, (-0.85, 0, 3.55), (0.95, 0, 3.66), 0.045)
        lash(m, rng, (0.05, 0.03, 3.6), (0.5, 0, 1), 0.1, 4, 0.018)
        S = tatters(m, rng, (-0.68, -0.05, 3.56), 1.42, 2.0, "#a89c84", nx=8, ny=8)
        for u, w_ in ((0.3, 0.11), (0.7, 0.12)):
            painted(m, S, [(u + math.cos(a) * w_ * (1 + 0.15 * math.sin(a * 3)), 0.36 + math.sin(a) * (0.1 if math.sin(a) > 0 else 0.05) + 0.05 * abs(u - 0.5) * (1 if u > 0 else 0)) for a in [k * math.tau / 10 for k in range(10)]])
        for k, x in enumerate((-0.78, 0.9)):
            cordage(m, [(x, 0, 3.56 + 0.06 * k), (x, 0, 3.2)], 0.012)
            sickle(m, rng, (x, 0, 3.05), rot(y=math.pi if k else math.pi, z=0.3 + math.pi * k), 1.25)
        straws(m, rng, (0.06, 0.05, 3.95), (0, 0, 1), 16, 0.6, 0.35, 0.05, 3)
        lash(m, rng, (0.06, 0.06, 3.98), UP, 0.09, 3)
    elif v == 1:
        pole(m, rng, (0, 0.06, -0.4), (-0.05, 0.06, 3.7), 0.07, sides=7, segs=4)
        for sx in (-1, 1):
            scythe(m, rng, (sx * -0.62, -0.02 * sx, 2.2), rot(y=sx * 0.42) @ (rot(z=math.pi) if sx < 0 else ID), 1.15, False)
        pole(m, rng, (-0.95, 0, 2.78), (0.95, 0, 2.84), 0.04)
        c = "#7a5a54"
        cc = clothc(rng, c, 0)
        S = loft(m, rng, body([(2.93, 0.1, 0.06), (2.84, 0.24, 0.1), (2.6, 0.34, 0.12), (2.1, 0.36, 0.13), (1.5, 0.42, 0.16), (1.0, 0.5, 0.2)]), "homespun", c, 16, 0.14, 7, 0.4, col=cc)
        for sx in (-1, 1):
            sleeve(m, rng, [(sx * 0.2, 0, 2.8), (sx * 0.6, 0, 2.78), (sx * 0.92, 0, 2.82)], 0.13, 0.13, c, droop=0.3, straw=0, tear=0.16, col=cc)
        for k in range(12):  # they have counted on it, too
            row, i = divmod(k, 4)
            u, z = 0.68 + 0.035 * i, 0.4 + 0.13 * row
            tube(m, [S(u, z, 0.015), S(u, z + 0.08, 0.015)], [0.011, 0.009], "detail", sides=3, colfn=plain(LIME))
        hood(m, rng, (-0.03, -0.02, 2.95), 1.15, rot(x=0.4, y=0.12), 1)
        lash(m, rng, (0, 0.03, 2.6 + 0.35), UP, 0.09, 2)
        ribbon(m, rng, (0.85, 0, 3.55), 0.8, 0.09, RED, 0.5)
    else:
        q = smooth([(-0.55, 0, -0.4), (-0.5, 0, 1.2), (-0.35, 0, 2.6), (0.15, 0, 3.6), (0.85, 0, 3.75), (1.2, 0, 3.4)], 3)
        tube(m, q, taper(len(q), 0.08, 0.028), "bark_dead", sides=8, colfn=log_col(rng, "#8c8072", 0.3), cap1="flat")
        for k, (x, zt, ln) in enumerate(((0.22, 3.62, 0.75), (0.72, 3.76, 1.35), (1.18, 3.42, 0.45))):
            cordage(m, [(x, 0, zt), (x, 0, zt - ln)], 0.014)
            # a hood hung by its crown, the shoulder cloth in rags below it
            y = zt - ln - 0.4
            loft(m, rng, body([(y + 0.07, 0.07, 0.07), (y - 0.02, 0.15, 0.13), (y - 0.25, 0.24, 0.2), (y - 0.5, 0.29, 0.24)], at=(x, 0, 0)), "canvas", ["#8c8474", "#a89c84", "#746e64"][k], 11, 0.12, 5, 0.22, col=clothc(rng, ["#8c8474", "#a89c84", "#746e64"][k], 0))
            hood(m, rng, (x, -0.0, y + 0.03), 1.1, rot(x=0.3, z=[0.3, -0.2, 0.5][k]), k, rags=False)
        sickle(m, rng, (-0.42, -0.1, 2.2), rot(z=0.2, y=0.2), 1.3)
        lash(m, rng, (-0.42, 0, 2.05), (0.1, 0, 1), 0.075, 4)
        for sx in (-1, 1):
            pole(m, rng, (-0.55 + sx * 0.55, 0.1, -0.1), (-0.5, 0.0, 0.9), 0.045)
        straws(m, rng, (-0.35, 0, 2.6), (-0.3, 0, 1), 8, 0.4, 0.8, 0.06, 1)
    weeds(m, rng, [flat(k * 1.3) * 0.35 + V((-0.3 if v == 2 else 0, 0, 0)) for k in range(5)])
    return m


def gen_hexed_spikes(rng, v):
    """Forks, rakes and sharpened stakes lashed to a log; a harrow thrown on its back, scythe blades set into the bank behind it."""
    m = M()
    if v == 0:
        pole(m, rng, (-1.75, 0, 0.42), (1.75, 0.03, 0.46), 0.1, "#8c8072", segs=4, sides=8)
        for sx in (-1, 1):
            for d in (-1, 1):
                pole(m, rng, (sx * 1.25, d * 0.5, -0.12), (sx * 1.25, -d * 0.16, 0.78), 0.055)
            lash(m, rng, (sx * 1.25, 0.0, 0.52), X, 0.14, 4, 0.018)
        for k in range(9):
            x = -1.55 + 0.39 * k
            d = V((rng.uniform(-0.12, 0.12), -1, 0.95 + rng.uniform(-0.12, 0.2)))
            a = V((x, 0.42, 0.0))
            if k % 3 == 1:
                fork(m, rng, a, d, 1.25)
            else:
                pole(m, rng, a, a + d.normalized() * rng.uniform(1.35, 1.65), 0.042, cap="point")
        ribbon(m, rng, (0.4, 0, 0.5), 0.4, 0.09, RED, 1.1, "homespun")
    else:
        q = [V((-1.8, 0.25, 0)), V((-0.9, 0.35, 0)), V((0.1, 0.3, 0)), V((1.0, 0.36, 0)), V((1.8, 0.25, 0))]
        sd = V((rng.uniform(0, 50), 0, 0))
        g = []
        for i in range(15):
            p, _ = point_on(q, min(0.999, i / 14))
            k = (0.45 + 0.55 * math.sin(math.pi * i / 14) ** 0.5) * (1 + 0.5 * noise.noise(V((i * 0.9, 0, 0)) + sd))
            g.append([p + V((0, (j / 6 - 0.5) * 1.2 * k, 0.4 * k * (1 - (j / 3 - 1) ** 2) ** 0.8 * (1 + 0.4 * noise.noise(p * 2 + sd)) - 0.05)) for j in range(7)])
        sheet(m, g, "soil", lambda co, t: mulc(C("#8a8078"), 0.75 + 0.6 * noise.noise(co * 3 + sd)), 0.9, outward=lambda c: UP)
        harrow(m, rng, (-0.55, -0.25, 0.03), rot(x=0.95, z=0.05, y=0.03), 1.5, 1.1)
        for k in range(6):
            x = -1.45 + 0.6 * k
            a = V((x, 0.3, 0.2))
            s_ = 1 if k % 2 else -1
            blade_strip(m, bez(a, a + V((0.05 * s_, -0.25, 0.5)), a + V((0.12 * s_, -0.75, 0.75)), 6), [0.05, 0.09, 0.09, 0.08, 0.06, 0.035, 0], X)
        for k in range(4):
            a = V((0.75 + 0.3 * k, 0.45, 0.05))
            pole(m, rng, a, a + V((rng.uniform(-0.1, 0.1), -1.0, 0.7)), 0.042, cap="point")
    weeds(m, rng, along(rng, (-1.7, 0.3, 0), (1.7, 0.3, 0), 7, 0.35))
    return m


def gen_hexed_rack(rng, v):
    """Tools of a harvest, whetted again; and the washing line: five hoods pegged up to dry, all looking at you."""
    m = M()
    if v == 0:
        for sx in (-1, 1):
            pole(m, rng, (sx * 1.25, 0.0, -0.3), (sx * 1.3, 0.05, 1.75), 0.065, sides=7)
            pole(m, rng, (sx * 1.25, 0.75, -0.05), (sx * 1.27, 0.08, 1.2), 0.045)
        for z in (0.7, 1.45):
            pole(m, rng, (-1.5, 0.0, z), (1.5, 0.0, z + 0.04), 0.045)
            for sx in (-1, 1):
                lash(m, rng, (sx * 1.27, 0.02, z), (0.5, 0, 1), 0.095, 3)
        for k, x in enumerate((-0.95, -0.4)):
            scythe(m, rng, (x, -0.3, -0.02), rot(x=-0.16, y=0.03 * k), 1.12)
        fork(m, rng, (0.32, -0.32, -0.02), (0, 0.17, 1), 1.6)
        rake(m, rng, (0.7, -0.32, -0.02), (0.02, 0.17, 1), 1.6)
        # flail
        withy(m, rng, [(1.02, -0.3, 0), (1.02, -0.06, 1.5)], 0.022, "#94846e", 5)
        cordage(m, [(1.02, -0.06, 1.5), (1.05, -0.1, 1.56), (1.08, -0.12, 1.48)], 0.012)
        withy(m, rng, [(1.08, -0.12, 1.48), (1.1, -0.14, 0.95)], 0.034, "#847660", 6)
        for x in (-1.1, -0.68, 0.0):
            sickle(m, rng, (x, -0.06, 1.34), rot(y=math.pi, z=0.2), 1.0)
        q = M()  # the grindstone leans by
        lathe(q, (0, 0, 0), [(0, 0.115), (0.05, 0.115), (0.055, 0.13), (0.27, 0.13), (0.3, 0.1), (0.3, 0.0), (0, 0.0)], lambda co, n: mulc(C("#5c5a54"), (0.3 if co.xy.length < 0.052 else 0.75) + 0.4 * noise.noise(co * 6)), "detail", n=16)
        into(m, q, (-1.42, -0.32, 0.3), rot(x=1.25, z=-0.15))
        bag(m, rng, (1.6, -0.35, 0), 0.9)
    else:
        for sx in (-1, 1):
            pole(m, rng, (sx * 1.55, 0, -0.3), (sx * 1.65, 0.02, 2.05), 0.06, sides=7)
            pole(m, rng, (sx * 1.45, 0, 1.55), (sx * 1.8, 0.02, 2.2), 0.035)
        line = hang((-1.62, 0, 1.95), (1.62, 0, 1.95), 0.16, 12)
        cordage(m, line, 0.013)
        tints = ["#a89c84", "#8c8474", "#b0a690", "#7c7668", "#a08c7c"]
        for k in range(5):
            p, _ = point_on(line, 0.12 + 0.19 * k)
            col = tints[k]
            w, h = 0.36 + 0.03 * (k % 2), 0.55 + 0.06 * (k % 3)
            S = tatters(m, rng, p + V((-w / 2, -0.02, 0.02)), w, h, col, "canvas", 4, 5, tear=0.14, belly=0.07)
            e = 0.12 if k != 3 else 0.09
            for u in (0.28, 0.72):
                painted(m, S, [(u + math.cos(a) * e, 0.4 + math.sin(a) * e * 0.75 * w / h) for a in [i * math.tau / 7 for i in range(7)]])
            for dx in (-0.36, 0.36):
                withy(m, rng, [p + V((dx * w, -0.03, -0.05)), p + V((dx * w, -0.03, 0.07))], 0.011, "#a08e76", 4)
        # a smock at the end, one basket
        basket(m, rng, (0.5, -0.45, 0), 0.28, 0.24, ("#8c8474", "#a89c84"))
        bench = 0.42
        board(m, rng, (-1.2, -0.35, bench), (-0.35, -0.35, bench), 0.3, 0.04, UP)
        for x in (-1.1, -0.45):
            withy(m, rng, [(x, -0.25, 0), (x, -0.32, bench)], 0.03, "#847868", 5)
            withy(m, rng, [(x, -0.47, 0), (x, -0.4, bench)], 0.03, "#847868", 5)
        hood(m, rng, (-0.78, -0.35, bench + 0.02), 0.95, rot(z=0.3), 0, rags=False)
    weeds(m, rng, along(rng, (-1.5, 0, 0), (1.5, 0, 0), 7, 0.3))
    return m


def gen_hexed_cage(rng, v):
    """A cage of hurdles and a harrow for a lid, bread inside it out of reach; a great hen basket hung from a wagon pole."""
    m = M()
    if v == 0:
        w, d, h = 0.95, 0.8, 1.45
        for sx in (-1, 1):
            for sy in (-1, 1):
                pole(m, rng, (sx * w, sy * d, -0.35), (sx * w, sy * d, h + 0.25), 0.065, sides=7)
        for z in (0.12, h):
            for sy in (-1, 1):
                pole(m, rng, (-w - 0.15, sy * d, z), (w + 0.15, sy * d, z + 0.02), 0.045)
            for sx in (-1, 1):
                pole(m, rng, (sx * w, -d - 0.12, z + 0.04), (sx * w, d + 0.12, z + 0.04), 0.045)
        for sy in (-1, 1):
            for k in range(7):
                x = -w + 2 * w * (k + 0.5) / 7
                if sy < 0 and k in (2, 3, 4):
                    continue
                withy(m, rng, [(x, sy * d, -0.05), (x + 0.02, sy * (d + 0.02), h * 0.5), (x, sy * d, h + 0.08)], 0.026, "#8c7e6c", 5)
        for sx in (-1, 1):
            for k in range(5):
                y = -d + 2 * d * (k + 0.5) / 5
                withy(m, rng, [(sx * w, y, -0.05), (sx * (w + 0.02), y, h * 0.5), (sx * w, y, h + 0.08)], 0.026, "#8c7e6c", 5)
        q = M()  # the door: a garden gate
        for k in range(4):
            board(q, rng, (0.06 + 0.17 * k, 0, 0.0), (0.06 + 0.17 * k, 0, 1.22), 0.07, 0.03, FRONT, DOORS[0], 1)
        for z in (0.22, 0.95):
            board(q, rng, (0, 0.03, z), (0.64, 0.03, z), 0.09, 0.03, FRONT, DOORS[0], 1)
        into(m, q, (-0.33, -d - 0.05, 0.16), rot(z=0.12))
        iron(m, [V((0.33 + 0.05 * math.cos(a), -d - 0.08, 0.8 + 0.07 * math.sin(a))) for a in [i * math.tau / 8 for i in range(9)]], 0.012)
        harrow(m, rng, (0, d - 0.05, h + 0.14), rot(x=math.pi / 2, z=0.04), 1.9, 1.55, 5)
        for k in range(5):
            straws(m, rng, (rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4), 0.03), flat(k) + UP * 0.15, 5, 0.45, 1.2, 0.15, 1)
        for sx in (-1, 1):
            for p, qv in (((sx * 0.35, 0.3, 0.05), (sx * 0.1, 0.45, 0.05)),):
                bone_stick(m, rng, p, qv, 0.018) if sx > 0 else None
        ribbon(m, rng, (w, -d - 0.05, 0.9), 0.35, 0.08, RED, 1.0, "homespun")
        lathe(m, (0.35, -1.25, 0), [(0, 0.02), (0.08, 0), (0.15, 0.08), (0.135, 0.08), (0.07, 0.03), (0, 0.03)], lambda co, n: C("#7c7064"), "planks", n=9)
        ball(m, V((0.35, -1.25, 0.09)), 0.085, C("#8a745c"), "detail", 0.65, 1)
    else:
        q = smooth([(1.1, 0, -0.4), (1.05, 0, 1.6), (0.85, 0, 2.9), (0.2, 0, 3.5), (-0.5, 0, 3.45)], 3)
        tube(m, q, taper(len(q), 0.12, 0.06), "bark_dead", sides=8, colfn=log_col(rng, "#8c8072", 0.3), cap1="flat")
        pole(m, rng, (0.1, 0.0, -0.05), (0.98, 0, 1.4), 0.06)
        pole(m, rng, (1.75, 0.35, -0.05), (1.02, 0.03, 1.6), 0.06)
        c0 = V((-0.35, 0, 1.75))
        cordage(m, [(-0.35, 0, 3.45), c0 + UP * 0.85], 0.024)
        lash(m, rng, (-0.35, 0, 3.46), X, 0.09, 4, 0.02)

        def S(u, v_, o=0.0):
            a = u * math.tau - math.pi / 2
            k = [0.5, 0.6, 0.62, 0.58, 0.44, 0.24, 0.06]
            f = v_ * 6
            i = min(5, int(f))
            r_ = k[i] + (k[i + 1] - k[i]) * (f - i) + o
            return c0 + V((math.cos(a) * r_, math.sin(a) * r_, -0.65 + 1.5 * v_))
        cage(m, rng, S, 18, [k / 15 for k in range(15)], [0.0, 0.05, 0.1, 0.3, 0.52, 0.72, 0.9], 0.02)
        for k in range(4):  # woven foot
            withy(m, rng, [S(i / 18, 0.12 + 0.035 * k, 0.012 * (-1) ** (i + k)) for i in range(19)], 0.017, "#8c7a62", 3)
        lathe(m, c0 - UP * 0.65, [(0.5, 0.0), (0, 0.02)], lambda co, n: C("#7c6c58"), "wicker", n=14)
        lathe(m, c0 - UP * 0.65, [(0, -0.01), (0.5, -0.01)], lambda co, n: C("#5c5044"), "wicker", n=14)
        for k in range(4):
            straws(m, rng, c0 + flat(k * 1.6) * 0.25 - UP * 0.6, flat(k * 1.6) + UP * 0.1, 5, 0.4, 0.9, 0.08, 1)
        # one shoe hangs out of it
        a = c0 + V((-0.42, -0.42, -0.6))
        tube(m, [a + UP * 0.08, a, a - UP * 0.05 + V((-0.03, -0.06, 0)), a - UP * 0.07 + V((-0.08, -0.17, 0))], [0.05, 0.05, 0.05, 0.03], "hide", sides=7, colfn=plain("#5c5046"), cap1="flat", cap_mat="hide")
        for k in range(3):
            withy(m, rng, [c0 + V((0.2 - 0.25 * k, -0.1, -0.66)), c0 + V((0.2 - 0.25 * k, -0.12, -0.9 - 0.08 * k))], 0.005, "#5c5044", 3)
            ball(m, c0 + V((0.2 - 0.25 * k, -0.12, -0.93 - 0.08 * k)), 0.035, C("#a89c84"), "bone", 1, 0)
    weeds(m, rng, [flat(k * 1.05) * 1.15 for k in range(7)])
    return m


def sheafman(m, rng, at, s=1.0, r=ID):
    """The last sheaf: a corn doll as high as a child, bound with red, no face."""
    q = M()
    lathe(q, (0, 0, 0), [(0.02, 0), (0.24, 0.0), (0.18, 0.22), (0.09, 0.42), (0.14, 0.56), (0.11, 0.68), (0.05, 0.74), (0.09, 0.84), (0.07, 0.95), (0, 0.98)], lambda co, n: mulc(C("#e0d4bc"), 0.75 + 0.25 * math.sin(math.atan2(co.y, co.x) * 9)), "straw", n=14, bump=0.04)
    for z, rr in ((0.42, 0.095), (0.74, 0.056)):
        lash(q, rng, (0, 0, z), UP, rr, 3, 0.012, RED)
    for sx in (-1, 1):
        tube(q, [V((sx * 0.08, 0, 0.62)), V((sx * 0.24, -0.02, 0.56)), V((sx * 0.3, -0.08, 0.42))], [0.045, 0.035, 0.03], "straw", sides=6, colfn=plain("#d4c8b0"))
        straws(q, rng, (sx * 0.3, -0.08, 0.42), (sx * 0.2, -0.3, -1), 4, 0.16, 0.5, 0.02, 0)
    straws(q, rng, (0, 0, 0.95), (0, 0, 1), 10, 0.36, 0.5, 0.04, 3)
    straws(q, rng, (0, 0, 0.1), (0, 0, -1), 10, 0.2, 1.4, 0.18, 0)
    into(m, q, at, r, s)


def candles(m, rng, pts, h=(0.06, 0.2)):
    for p in pts:
        p, hh = V(p), rng.uniform(*h)
        tube(m, [p, p + UP * hh * 0.3, p + UP * hh], [0.042, 0.032, 0.027], "detail", sides=6, colfn=grade("#6c6250", "#a89c84"), cap1="flat", cap_mat="detail")
        tube(m, [p + UP * (hh + 0.005), p + UP * (hh + 0.025), p + UP * (hh + 0.075)], [0.005, 0.014, 0.002], "glow_candle", sides=5, colfn=plain("#ffdca0"))


def gen_hexed_altar(rng, v):
    """The last sheaf enthroned on a plough, scythes behind it like the rays of a sun that does not warm; what little ripened is laid before it."""
    m = M()
    sd = V((rng.uniform(0, 50), 0, 0))
    lathe(m, (0, 0, 0), [(1.75, -0.06), (1.5, 0.08), (0.9, 0.2), (0, 0.24)], lambda co, n: mulc(C("#8a8078"), 0.7 + 0.6 * noise.noise(co * 2.4 + sd)), "soil", n=20, bump=0.1, seed=3)
    # fan of scythes
    for k in range(7):
        a = -1.15 + 2.3 * k / 6
        s_ = 1 if a >= 0 else -1
        scythe(m, rng, (0.12 * (k - 3), 0.55, 0.15), rot(x=-0.02 * abs(k - 3), y=a) @ (rot(z=math.pi) if s_ < 0 else ID), 1.32 - 0.05 * abs(k - 3), False)
    # table: a millstone on two barrels? no: a cart bed on straw bales, bound
    for sx in (-1, 1):
        for y in (-0.05, 0.42):
            bag(m, rng, (sx * 0.62, y, 0.15), 1.05, tint="#8c8474", ears=False)
    for k in range(4):
        board(m, rng, (-1.15, -0.32 + 0.24 * k, 0.88), (1.15, -0.32 + 0.24 * k, 0.88 + 0.02 * (k % 2)), 0.23, 0.05, UP, "#8c8074", 3, 0.04)
    g = [[V((-0.5 + 0.2 * i, -0.46 if j > 1 else 0.45 - 0.9 * j, 0.915 if j < 2 else 0.9 - 0.13 * (j - 1) - (rng.uniform(0, 0.1) if j == 5 else 0))) for i in range(6)] for j in range(6)]
    cc = clothc(rng, "#6e4c46", 0)
    sheet(m, g, "homespun", lambda co, t: cc(co), 0.6, outward=lambda q: V((0, -0.5, 0.5)), back=C("#30282a"))
    sheafman(m, rng, (0, 0.16, 0.92), 1.35, rot(x=-0.05))
    # crown of ears and thorn on it, sickles at its feet
    for sx in (-1, 1):
        sickle(m, rng, (sx * 0.62, -0.05, 0.935), rot(x=math.pi / 2, z=0.5 * sx), 1.1)
    for k, (x, y) in enumerate(((-0.95, -0.2), (-0.8, 0.12), (0.92, -0.15), (0.98, 0.2), (-0.35, -0.3), (0.38, -0.28), (-1.05, 0.28))):
        candles(m, rng, [(x, y, 0.905)])
    for x, y, r_, c in ((-0.75, -0.75, 0.17, PK[1]), (-0.4, -0.9, 0.14, PK[3]), (0.8, -0.8, 0.18, PK[0])):
        gourd(m, rng, (x, y, 0.12), r_, c, "hollow" if x < -0.6 else None, 0.8, 8, sides=20, rings=8)
    basket(m, rng, (0.35, -0.95, 0.1), 0.22, 0.2, ("#7c8468", "#6c7458", "#8c7a80"), True)
    for k in range(4):
        head_turnip(m, rng, (-0.1 + 0.13 * (k % 2), -0.85 - 0.12 * (k // 2), 0.13), 0.42, None, rot(x=1.3, z=k * 1.5), top=k % 2 == 0)
    oxskull(m, rng, (0, -0.56, 0.78), 0.9, rot(x=0.1))
    weeds(m, rng, [flat(k * 0.7) * 1.6 for k in range(9)])
    return m


def gen_hexed_loot(rng, v):
    """What they carried out of the houses: sacks and seed corn; a hand cart with a clock, a chair, a cradle; a heap of boots, kettles and lamps, sorted, as if somebody would come and count."""
    m = M()
    if v == 0:
        for x, y, z, t, l_ in ((-0.7, 0.2, 0, 0, False), (-0.2, 0.35, 0, 1, False), (0.35, 0.25, 0, 2, False), (-0.45, -0.25, 0, 1, True), (0.1, -0.2, 0, 0, True), (-0.45, 0.25, 0.52, 2, True), (0.1, 0.3, 0.55, 1, True)):
            bag(m, rng, (x, y, z), 1.05, tint=["#a89c84", "#8c8474", "#b0a48c"][t], lie=l_)
        q = M()
        crate_(q, rng, 0.38, 0.55, 0.42)
        into(m, q, (0.95, 0.15, 0), rot(z=0.2))
        gourd(m, rng, (0.95, 0.12, 0.43), 0.2, PK[1], "asleep", 0.8, 8, sides=22, rings=9, lit=False)
        basket(m, rng, (0.7, -0.6, 0), 0.27, 0.25, ("#8c7a80", "#a89c88"))
        sickle(m, rng, (-0.45, -0.45, 0.42), rot(x=-0.9, y=0.4), 1.1)
        rake(m, rng, (-1.25, 0.1, 0), (0.15, 0.25, 1), 1.6)
        spill = M()
        lathe(m, (-0.05, -0.62, 0), [(0.34, -0.03), (0.2, 0.05), (0, 0.11)], lambda co, n: mulc(C("#6c6450"), 0.7 + 0.9 * noise.noise(co * 17)), "straw", n=13, bump=0.35, seed=4)
        into(m, spill, (0, 0, 0))
    elif v == 1:
        for k in range(4):
            board(m, rng, (-0.8, -0.36 + 0.24 * k, 0.55), (0.8, -0.36 + 0.24 * k, 0.5), 0.23, 0.035, UP)
        for y in (-0.5, 0.5):
            board(m, rng, (-0.82, y, 0.66), (0.82, y, 0.61), 0.2, 0.03, Y)
            withy(m, rng, [(-0.7, y * 0.8, 0.5), (-1.5, y * 0.7, 0.62), (-1.95, y * 0.7, 0.66)], 0.035, "#8c8072", 5)
        for sy in (-1, 1):
            cartwheel(m, rng, (0.2, sy * 0.64, 0.42), rot(z=0.04 * sy, y=0.2), 0.42)
        pole(m, rng, (-0.65, 0, 0.5), (-0.67, 0, -0.02), 0.035)
        # tall clock, leaning
        q = M()
        for a in range(4):
            r_ = rot(z=a * math.pi / 2)
            board(q, rng, r_ @ V((0, -0.17, 0)), r_ @ V((0, -0.17, 1.35)), 0.34, 0.03, r_ @ FRONT, "#7c6458", 1)
        place(q, _bm_box((0.24, 0.23, 0.2), 0.02), "planks", (0, 0, 1.52), col=C("#7c6458"))
        for sx in (-1, 1):
            board(q, rng, (sx * 0.28, -0.05, 1.7), (0, -0.05, 1.92), 0.44, 0.04, V((sx * 0.5, 0, 0.7)), "#6c564c", 1)
        lathe(q, (0, -0.235, 1.52), [(0.155, 0), (0.15, 0.012), (0, 0.012)], lambda co, n: C("#b0a890"), "detail", n=14, axis=FRONT)
        for a, ln in ((0.6, 0.1), (2.0, 0.13)):
            withy(q, rng, [(0, -0.255, 1.52), (ln * math.sin(a), -0.255, 1.52 + ln * math.cos(a))], 0.007, "#2c241c", 3, "detail")
        into(m, q, (0.3, 0.12, 0.58), rot(y=1.05, z=0.25, x=-0.1))
        # chair upside down, cradle, bundle
        cr = rot(x=2.7, z=0.6, y=0.2)
        o = V((-0.35, -0.05, 1.35))
        for sx in (-1, 1):
            withy(m, rng, [o + cr @ V((sx * 0.2, -0.19, -0.45)), o + cr @ V((sx * 0.2, -0.19, 0))], 0.02, "#8a7a66", 5)
            withy(m, rng, [o + cr @ V((sx * 0.2, 0.19, -0.45)), o + cr @ V((sx * 0.2, 0.19, 0)), o + cr @ V((sx * 0.19, 0.26, 0.5))], 0.02, "#8a7a66", 5)
        for k in range(3):
            board(m, rng, o + cr @ V((-0.22, -0.14 + 0.14 * k, 0)), o + cr @ V((0.22, -0.14 + 0.14 * k, 0)), 0.13, 0.02, cr @ UP)
        board(m, rng, o + cr @ V((-0.2, 0.25, 0.4)), o + cr @ V((0.2, 0.25, 0.4)), 0.1, 0.018, cr @ Y)
        bag(m, rng, (-0.45, 0.2, 0.55), 0.95, tint="#6c6a72")
        cordage(m, [(-0.3, -0.52, 0.7), (-0.2, -0.3, 1.25), (0.1, 0.1, 1.42), (0.1, 0.5, 0.7)], 0.014)
        q = M()  # cradle on the ground
        for sy in (-1, 1):
            board(q, rng, (-0.38, sy * 0.2, 0.2), (0.38, sy * 0.2, 0.2), 0.24, 0.025, V((0, sy, 0.35)), "#8c7c6c", 1)
            withy(q, rng, bez((sy * 0.32, -0.28, 0.1), (sy * 0.32, 0, -0.06), (sy * 0.32, 0.28, 0.1), 5), 0.022, "#7c6c5c", 5)
        for sx in (-1, 1):
            board(q, rng, (sx * 0.38, -0.02, 0.06), (sx * 0.4, -0.02, 0.38 + 0.12 * (sx < 0)), 0.4, 0.025, X * sx, "#8c7c6c", 1)
        board(q, rng, (-0.36, 0, 0.09), (0.36, 0, 0.09), 0.36, 0.02, UP)
        into(m, q, (0.55, -1.15, 0.02), rot(z=0.35))
        g = [[V((0.55, -1.15, 0.24)) + rot(z=0.35) @ V((-0.3 + 0.15 * i, -0.17 + 0.085 * j, 0.03 * math.sin(i * 2 + j) + 0.05 * (1 - (j / 2 - 1) ** 2))) for i in range(5)] for j in range(5)]
        sheet(m, g, "homespun", lambda co, t: C("#6e4c46"), 0.5, outward=lambda q_: UP)
    else:
        # boots in a row, sorted by size
        for k in range(6):
            s = 1.15 - 0.13 * k
            for d in (0, 1):
                b = V((-0.95 + 0.33 * k + 0.13 * d * s, -0.62 + 0.03 * (k % 2), 0))
                c = ["#5c5046", "#665a4e", "#544a44"][k % 3]
                lean = rng.uniform(-0.03, 0.03)
                tube(m, [b + V((lean, 0.03, 0.32)) * s, b + V((0, 0.02, 0.18)) * s, b + V((0, 0.01, 0.07)) * s, b + V((0, -0.06, 0.05)) * s, b + V((0, -0.19, 0.035)) * s], [0.062 * s, 0.05 * s, 0.055 * s, 0.055 * s, 0.03 * s], "hide", sides=7, colfn=plain(c), cap1="flat", cap_mat="hide")
                lathe(m, b + V((lean, 0.03, 0.315)) * s, [(0.058 * s, 0), (0, -0.02)], lambda co, n: C(NIGHT), "detail", n=6)
        # a chest of drawers lying on its back serves as counter
        q = M()
        crate_(q, rng, 0.62, 1.05, 0.5)
        into(m, q, (0, 0.25, 0), rot(z=0.04))
        c = lambda co, n: mulc(C("#5c5652"), 0.75 + 0.5 * noise.noise(co * 6))  # noqa: E731
        lathe(m, (-0.3, 0.25, 0.51), [(0, 0), (0.15, 0.01), (0.19, 0.12), (0.17, 0.22), (0.19, 0.24), (0.165, 0.24), (0.14, 0.15), (0, 0.13)], c, "metal_rust", n=12)
        lathe(m, (0.08, 0.35, 0.51), [(0, 0), (0.1, 0.0), (0.11, 0.2), (0.06, 0.26), (0.065, 0.32), (0, 0.3)], c, "metal_rust", n=10)
        candles(m, rng, [(0.35, 0.12, 0.52), (0.42, 0.25, 0.52)])
        for k in range(3):
            lathe(m, (-0.02, 0.05, 0.51 + 0.025 * k), [(0, 0.0), (0.08, 0.0), (0.12, 0.025), (0.11, 0.027), (0, 0.01)], lambda co, n: C("#8c8678"), "detail", n=10)
        L.lantern(m, rng, (-0.85, 0.3, 0.19), 1.2, "glow_candle", "#ffdca0")
        bag(m, rng, (1.0, 0.35, 0), 1.0)
        bag(m, rng, (0.95, -0.15, 0), 0.9, tint="#8c8474", lie=True)
        board(m, rng, (0.25, 0.62, 0.0), (0.3, 0.75, 0.95), 0.4, 0.025, V((0, -1, 0.1)), "#7c7268", 1)
        for k in range(10):
            row, i = divmod(k, 5)
            x, z = 0.15 + 0.055 * i, 0.82 - 0.2 * row
            withy(m, rng, [(x, 0.7 + (z - 0.82) * 0.13, z), (x, 0.68 + (z - 0.82) * 0.13, z - 0.13)], 0.007, LIME, 3, "detail")
        hat(m, rng, (0.95, 0.35, 0.72), 0.3, 0.15, 0.14, rot(x=0.1, y=0.2), "straw", "#c4bcae", "#4c3a36", 0.07, n=16)
    weeds(m, rng, [flat(k * 1.05) * 1.35 for k in range(6)], (0.3, 0.45))
    return m


def crate_(m, rng, d, w, h, tint="#8c8074"):
    """Open wooden chest w x d x h, standing on z = 0."""
    for sy in (-1, 1):
        for k in range(2):
            board(m, rng, (-w / 2, sy * d / 2, h * (0.25 + 0.5 * k)), (w / 2, sy * d / 2, h * (0.25 + 0.5 * k)), h / 2 - 0.01, 0.03, V((0, sy, 0)), tint, 1)
    for sx in (-1, 1):
        for k in range(2):
            board(m, rng, (sx * w / 2, -d / 2, h * (0.25 + 0.5 * k)), (sx * w / 2, d / 2, h * (0.25 + 0.5 * k)), h / 2 - 0.01, 0.03, V((sx, 0, 0)), tint, 1)
        for sy in (-1, 1):
            board(m, rng, (sx * (w / 2 + 0.01), sy * (d / 2 + 0.01), -0.02), (sx * (w / 2 + 0.01), sy * (d / 2 + 0.01), h + 0.02), 0.06, 0.05, V((0, sy, 0)), "#7c7064", 1)
    n = max(2, round(d / 0.22))
    for k in range(n):
        y = -d / 2 + d * (k + 0.5) / n
        board(m, rng, (-w / 2, y, h * 0.985), (w / 2, y, h * 0.985), d / n - 0.008, 0.025, UP, tint, 1)


def gen_hexed_watch(rng, v):
    """The lookout: a cart wheel nailed on three crooked elms, a roof of sacking on hay forks, and up there a figure that may be stuffed."""
    m = M()
    H = 3.6
    feet = [flat(a) * 1.35 for a in (-0.55, 1.55, 3.65)]
    tops = [flat(a) * 0.62 + UP * H for a in (-0.4, 1.7, 3.8)]
    for a, b in zip(feet, tops):
        pole(m, rng, a - UP * 0.35, b + (b - a) * 0.05, 0.115, "#8c8072", segs=5, sides=8, sag=0.09)
    for k in range(3):
        for t0, t1 in ((0.25, 0.3), (0.62, 0.58)):
            a, b = feet[k].lerp(tops[k], t0), feet[(k + 1) % 3].lerp(tops[(k + 1) % 3], t1)
            pole(m, rng, a, b, 0.05)
            lash(m, rng, a, UP, 0.14, 3, 0.018)
    q = M()
    cartwheel(q, rng, (0, 0, 0), rot(x=math.pi / 2), 1.05, 10)
    into(m, q, (0, 0, H + 0.08))
    for k in range(6):
        y = -0.75 + 0.3 * k
        w = math.sqrt(1.0 - y * y * 0.9)
        board(m, rng, (-w, y, H + 0.18), (w, y, H + 0.18), 0.28, 0.04, UP, DOORS[k % 5], 1, 0.08)
    for k in range(4):  # fork roof
        a = k * math.pi / 2 + math.pi / 4
        p = flat(a) * 0.85 + UP * (H + 0.15)
        fork(m, rng, p, flat(a) * 0.05 + UP, 1.75, wood=True)
    n = 8
    g = []
    for j in range(6):
        t = j / 5
        g.append([V((0.05, 0, H + 2.75 - 0.95 * t ** 0.85)) + flat(i * math.tau / 16 + 0.0) * (1.32 * t + 0.02) * (1 + 0.1 * math.cos((i * math.tau / 16 - math.pi / 4) * 4) * t) + UP * (0.12 * math.cos((i * math.tau / 16 - math.pi / 4) * 4) * t - (rng.uniform(0, 0.16) if j == 5 else 0)) for i in range(17)])
    cc = [clothc(rng, t_, 0) for t_ in ("#a89c86", "#8c8474", "#b0a690", "#7c7668")]
    for i in range(0, 16, 2):
        sheet(m, [r_[i:i + 3] for r_ in g[::-1]], "sack", lambda co, t, i=i: cc[(i // 2 * 3) % 4](co), 0.7, outward=lambda c: V((c.x, c.y, 1.5)), back=C("#38342c"))
        tube(m, [r_[i] + UP * 0.012 for r_ in g], [0.011] * 6, "detail", sides=3, colfn=plain("#4c4438"))
    straws(m, rng, (0.05, 0, H + 2.7), (0, 0, 1), 10, 0.45, 0.4, 0.05, 2)
    ribbon(m, rng, (0.05, 0, H + 2.95), 0.8, 0.1, RED, 0.4, "homespun")
    # half a wall of doors
    for a in (-1.95, -1.25, 0.9):
        p = flat(a) * 0.98
        s_ = V((-math.sin(a), math.cos(a), 0))
        door(m, rng, p - s_ * 0.36 + UP * (H + 0.2), Matrix((s_, -flat(a), UP)).transposed(), 0.72, 0.85, DOORS[int(abs(a) * 3) % 5], 5 if a == -1.25 else 0, None, False, False)
    # the watcher
    q = M()
    loft(q, rng, body([(1.12, 0.07, 0.07), (1.06, 0.18, 0.12), (0.9, 0.24, 0.16), (0.6, 0.22, 0.16), (0.1, 0.3, 0.26)]), "homespun", "#6e5c50", 11, 0.08, 5, 0.03, col=clothc(rng, "#6e5c50", 0))
    for sx in (-1, 1):
        sleeve(q, rng, [(sx * 0.16, 0, 1.0), (sx * 0.34, -0.12, 0.8), (sx * 0.26, -0.42, 0.72)], 0.09, 0.075, "#6e5c50", droop=0.05, n=7, straw=5, ln=0.18, k=1, col=clothc(rng, "#6e5c50", 0))
    hood(q, rng, (0, -0.03, 1.1), 1.05, rot(x=0.25), 1)
    into(m, q, (0.1, -0.25, H + 0.2), rot(z=0.25))
    # ladder
    q = M()
    for x in (-0.2, 0.2):
        withy(q, rng, [(x, 0, 0), (x * 0.95, 0, 4.0)], 0.035, "#94846e", 5)
    for k in range(10):
        if k != 6:
            withy(q, rng, [(-0.2, 0, 0.3 + 0.37 * k), (0.2, 0, 0.3 + 0.37 * k)], 0.02, "#94846e")
    into(m, q, (0.35, -1.75, -0.05), rot(x=-0.2, z=0.05))
    # an iron tyre to beat the alarm on
    cordage(m, [(-0.95, 0.1, H + 0.05), (-0.98, 0.1, H - 0.35)], 0.014)
    iron(m, [V((-0.98 + 0.22 * math.cos(a), 0.1, H - 0.57 + 0.22 * math.sin(a))) for a in [0.4 + i * 5.5 / 12 for i in range(13)]], 0.02)
    weeds(m, rng, [f + flat(k) * 0.2 for f in feet for k in range(3)])
    return m


def gen_hexed_table(rng, v):
    """A house door on two barrels, laid for supper; on every place a turnip, a sickle for a knife; one hood sits there and waits for the others."""
    m = M()
    for x in (-0.8, 0.8):
        wd = weathered(rng, "#84786a", 0.3)
        lathe(m, (x, 0, -0.02), [(0, 0.0), (0.24, 0), (0.29, 0.36), (0.24, 0.74), (0, 0.74)], lambda co, n, x=x: mulc(wd(co, n), 0.8 + 0.3 * (math.sin(math.atan2(co.y, co.x - x) * 11) > -0.7)), "planks", n=12)
        for z in (0.16, 0.56):
            tube(m, [V((x, 0, z - 0.02)), V((x, 0, z + 0.02))], [0.282, 0.286], "metal_rust", sides=12, colfn=plain(RUST))
    door(m, rng, (-1.25, 0.48, 0.76), Matrix((-Y, -UP, X)).transposed(), 0.96, 2.5, DOORS[0], 0, None, True, False)
    z = 0.785
    places = [(-0.75, -0.3), (0.05, -0.32), (0.75, -0.28), (-0.5, 0.3), (0.45, 0.3)]
    for k, (x, y) in enumerate(places):
        lathe(m, (x, y, z), [(0, 0.004), (0.07, 0.0), (0.12, 0.03), (0.108, 0.032), (0.06, 0.012), (0, 0.012)], lambda co, n: C("#847868"), "planks", n=9)
        if k != 2:
            head_turnip(m, rng, (x, y, z + 0.01), 0.42, None, rot(x=0.5, z=k), top=k % 2 == 0)
        sickle(m, rng, (x + 0.17, y - 0.05, z + 0.012), rot(x=math.pi / 2, z=0.2 + 0.3 * k + (math.pi if y > 0 else 0)), 0.6)
    gourd(m, rng, (0.0, 0.02, z), 0.17, PK[1], "tired", 0.85, 8, sides=24, rings=9)
    candles(m, rng, [(-0.95, 0.12, z), (1.0, 0.1, z)])
    lathe(m, (0.35, -0.02, z), [(0, 0), (0.07, 0), (0.09, 0.09), (0.05, 0.17), (0.06, 0.21), (0, 0.2)], lambda co, n: C("#746c62"), "detail", n=9)
    # seats: a bench of a ladder, sacks, a pumpkin
    board(m, rng, (-1.1, 0.95, 0.42), (1.1, 0.98, 0.42), 0.28, 0.045, UP, DOORS[1], 2)
    for x in (-0.85, 0.85):
        boulder(m, rng, (0.2, 0.22, 0.24), (x, 0.96, 0), 0.3, 1)
    gourd(m, rng, (0.72, -0.98, 0), 0.32, PK[0], None, 0.62, 10, sides=18, rings=8, stem_=False)
    bag(m, rng, (-0.72, -1.0, 0), 0.9, tint="#8c8474", lie=True)
    # the one who waits
    q = M()
    c = "#6c6a60"
    loft(q, rng, [(V((0, -0.03, 0.72)), V((0.07, 0, 0)), V((0, 0.07, 0))), (V((0, 0, 0.66)), V((0.19, 0, 0)), V((0, 0.12, 0.03))), (V((0, 0.05, 0.48)), V((0.24, 0, 0)), V((0, 0.16, 0))), (V((0, 0.07, 0.2)), V((0.23, 0, 0)), V((0, 0.17, 0))), (V((0, 0.02, 0.0)), V((0.3, 0, 0)), V((0, 0.28, 0)))], "homespun", c, 12, 0.08, 5, 0.03, col=clothc(rng, c, 0))
    for sx in (-1, 1):
        sleeve(q, rng, [(sx * 0.17, 0, 0.6), (sx * 0.34, -0.2, 0.4), (sx * 0.2, -0.46, 0.4)], 0.095, 0.075, c, droop=0.04, straw=6, ln=0.2, n=8, k=1, col=clothc(rng, c, 0))
        sleeve(q, rng, [(sx * 0.12, -0.1, 0.08), (sx * 0.15, -0.42, 0.06), (sx * 0.15, -0.46, -0.35)], 0.11, 0.085, "#847c6e", droop=0.0, straw=6, ln=0.16, n=8, k=1)
    hood(q, rng, (0, -0.07, 0.72), 1.05, rot(x=0.35, y=0.1), 0)
    into(m, q, (0.45, 0.98, 0.45), rot(z=0.0))
    weeds(m, rng, [flat(k * 1.05) * 1.35 for k in range(6)], (0.25, 0.4))
    return m


def ribcage(m, rng, a, b, up, rad, n=7, tint="#b4aa94", r=0.02, close=0.75):
    """Spine from a to b with ribs hanging from it."""
    a, b, up = V(a), V(b), V(up).normalized()
    d = (b - a).normalized()
    s = d.cross(up).normalized()
    c = C(tint)
    sd = V((rng.uniform(0, 50), 0, 0))
    col = lambda f, th, co: mulc(mixc(c, C("#6a6048"), smooth01(noise.noise(co * 4 + sd) * 1.8 + 0.1)), 0.9)  # noqa: E731
    pts = [a.lerp(b, i / 10) + up * 0.08 * math.sin(math.pi * i / 10) for i in range(11)]
    tube(m, pts, [r * (2.0 if i % 2 else 1.4) for i in range(11)], "bone", sides=6, colfn=col, cap0="flat", cap1="flat", cap_mat="bone")
    for k in range(n):
        t = 0.1 + 0.75 * k / (n - 1)
        p = a.lerp(b, t)
        q = rad * (0.7 + 0.3 * math.sin(math.pi * (0.15 + 0.8 * t)))
        for sx in (-1, 1):
            e = close * rng.uniform(0.75, 1.0)
            tube(m, [p + s * sx * q * math.sin(x) * 0.85 - up * (q * (1 - math.cos(x))) + d * 0.12 * x * q for x in [math.pi * e * i / 6 for i in range(7)]], taper(7, r * 1.1, r * 0.5), "bone", sides=4, colfn=col)


def gen_hexed_bones(rng, v):
    """The ox team fell in its yoke, and was left standing before the plough; and the furrow where they put what the field gave up: horse skull, ribs, a spade."""
    m = M()
    if v == 0:
        # skeleton lying in the furrow, still yoked
        ribcage(m, rng, (0.75, 0.0, 0.75), (-0.55, 0.0, 0.62), (0.05, 0, 1), 0.42, 8, r=0.024)
        tube(m, bez((0.75, 0, 0.75), (1.1, 0, 0.75), (1.35, 0, 0.35), 6), taper(7, 0.045, 0.03), "bone", sides=6, colfn=plain("#a89e88"))
        oxskull(m, rng, (1.33, -0.02, 0.42), 1.25, rot(z=math.pi / 2 - 0.2) @ rot(x=-0.95))
        for x, sx in ((0.62, -1), (0.62, 1), (-0.5, -1), (-0.5, 1)):
            bone_stick(m, rng, (x, sx * 0.2, 0.55), (x - 0.12, sx * 0.48, 0.2), 0.028)
            bone_stick(m, rng, (x - 0.12, sx * 0.48, 0.2), (x + 0.25, sx * 0.55, 0.05), 0.022)
        # the yoke across its neck
        q = smooth([(1.02, -0.75, 0.78), (1.02, -0.35, 0.9), (1.02, 0, 0.84), (1.02, 0.35, 0.9), (1.02, 0.95, 0.72)], 2)
        tube(m, q, [0.06 + 0.03 * math.sin(i * 1.5) ** 2 for i in range(len(q))], "bark_dead", sides=7, colfn=log_col(rng, "#9c8c76", 0.1), cap0="flat", cap1="flat")
        withy(m, rng, bez((1.02, -0.16, 0.86), (1.05, 0, 0.1), (1.02, 0.16, 0.86), 8), 0.02, "#7c6c58", 5)
        iron(m, [(1.0, 0.0, 0.84), (0.0, 0.62, 0.42), (-1.15, 0.12, 0.5)], 0.014)
        # plough
        board(m, rng, (-0.95, 0.05, 0.52), (-2.35, 0.0, 0.42), 0.13, 0.11, UP, "#8c8072", 3)
        for sy in (-1, 1):
            withy(m, rng, [(-2.0, sy * 0.08, 0.3), (-2.5, sy * 0.24, 0.72), (-2.9, sy * 0.3, 0.95)], 0.03, "#94846e", 6)
        withy(m, rng, [(-2.55, -0.24, 0.72), (-2.55, 0.24, 0.72)], 0.018, "#94846e")
        blade_strip(m, [V((-1.35, -0.02, 0.0)), V((-1.6, -0.05, 0.2)), V((-1.95, -0.12, 0.32)), V((-2.15, -0.22, 0.32))], [0.02, 0.2, 0.28, 0.26], (0.2, 1, 0.1), t=0.012)
        board(m, rng, (-1.7, 0, 0.45), (-1.75, 0, 0.02), 0.09, 0.07, Y, "#847868", 1)
        iron(m, [(-1.3, 0, 0.5), (-1.28, 0, 0.06)], [0.022, 0.012])
        sd = V((rng.uniform(0, 50), 0, 0))
        for sy in (-1, 1):  # soil thrown up both sides of the furrow
            g = []
            for i in range(16):
                x = -2.5 + 3.6 * i / 15
                k = (0.4 + 0.6 * math.sin(math.pi * i / 15) ** 0.6) * (1 + 0.7 * noise.noise(V((i * 0.9, sy * 3, 0)) + sd))
                g.append([V((x, sy * (0.72 if x > -1.2 else 0.5) + (j / 4 - 0.5) * 0.55 * k, 0.17 * k * (1 - (j / 2 - 1) ** 2) * (1 + 0.7 * noise.noise(V((x * 2, j, sy)) + sd)) - 0.04)) for j in range(5)])
            sheet(m, g, "soil", lambda co, t: mulc(C("#8a8078"), 0.75 + 0.6 * noise.noise(co * 3 + sd)), 0.9, outward=lambda c: UP)
        ribbon(m, rng, (1.02, -0.6, 0.86), 0.4, 0.07, RED, 1.0)
        weeds(m, rng, [(rng.uniform(-2.3, 1.2), rng.choice([-1, 1]) * rng.uniform(0.6, 0.95), 0) for _ in range(9)] + [(0.1, 0, 0), (0.4, 0.05, 0)])
    else:
        sd = V((rng.uniform(0, 50), 0, 0))
        lathe(m, (0, 0, 0), [(1.25, -0.05), (1.05, 0.12), (0.6, 0.34), (0, 0.42)], lambda co, n: mulc(C("#8a8078"), 0.7 + 0.6 * noise.noise(co * 2.4 + sd)), "soil", n=16, bump=0.2, seed=8)
        ribcage(m, rng, (-0.5, 0.05, 0.85), (0.1, 0.62, 0.62), (0.1, -0.1, 1), 0.38, 7, r=0.021, close=0.9)
        oxskull(m, rng, (0.05, -0.28, 0.66), 1.25, rot(x=-0.75, z=0.1))
        oxskull(m, rng, (0.66, -0.3, 0.44), 0.85, rot(z=0.8) @ rot(x=-0.9), 0.5)
        oxskull(m, rng, (-0.6, -0.36, 0.44), 1.0, rot(z=-0.6) @ rot(x=-1.0), 0)
        for k in range(11):
            a = k * 2.4
            p = flat(a) * rng.uniform(0.45, 0.95)
            p.z = 0.42 - 0.3 * p.length
            d = flat(rng.uniform(0, 6)) * rng.uniform(0.14, 0.24) + UP * rng.uniform(-0.05, 0.1)
            bone_stick(m, rng, p - d, p + d, rng.uniform(0.018, 0.027))
        # spade in the heap, a hood on its handle
        withy(m, rng, [(0.42, 0.5, 0.3), (0.55, 0.62, 1.5)], 0.024, "#94846e", 6)
        withy(m, rng, [(0.45, 0.63, 1.5), (0.65, 0.61, 1.5)], 0.02, "#94846e")
        S = tatters(m, rng, (0.38, 0.57, 1.56), 0.36, 0.55, "#a89c84", "canvas", 4, 5, tear=0.15, belly=0.05)
        for u in (0.28, 0.72):
            painted(m, S, [(u + math.cos(a) * 0.12, 0.4 + math.sin(a) * 0.065) for a in [i * math.tau / 7 for i in range(7)]])
        candles(m, rng, [(-0.3, -0.85, 0.16), (0.32, -0.9, 0.13), (0.45, -0.72, 0.2)])
        weeds(m, rng, [flat(k * 0.8) * 1.12 for k in range(8)])
    return m


def gen_hexed_bell(rng, v):
    """The kirk's bell, carried off and hung between four wagon shafts. The clapper is gone; a sledge hammer stands by, wound with sacking, so that it only thuds."""
    m = M()
    top = V((0, 0, 3.0))
    for sx in (-1, 1):
        for sy in (-1, 1):
            pole(m, rng, (sx * 1.25, sy * 0.85, -0.3), (sx * 0.12 - sx * 0.3, sy * 0.05, 3.35), 0.085, "#8c8072", segs=4, sides=8, sag=0.06)
        pole(m, rng, (sx * 0.92, -0.72, 0.85), (sx * 0.92, 0.72, 0.9), 0.05)
    lash(m, rng, top - UP * 0.02, UP, 0.24, 6, 0.024)
    pole(m, rng, (-0.95, 0, 2.55), (0.95, 0, 2.6), 0.085, sides=8)
    for sx in (-1, 1):
        lash(m, rng, (sx * 0.5, 0, 2.58), X, 0.11, 3, 0.02)
    c0 = V((0, 0, 1.3))
    prof = [(0.0, 1.0), (0.15, 0.99), (0.24, 0.93), (0.285, 0.75), (0.31, 0.5), (0.36, 0.27), (0.45, 0.1), (0.52, 0.0), (0.49, -0.01), (0.42, 0.08), (0.33, 0.27), (0.27, 0.6), (0.18, 0.88), (0, 0.92)]
    sd = V((rng.uniform(0, 50), 0, 0))
    bz = lambda co, n: mulc(mixc(C("#6c6450"), C("#5a7468"), 0.75 * smooth01(noise.noise(V((co.x * 3, co.y * 3, co.z * 0.9)) + sd) * 2 + 0.1)), (0.85 + 0.2 * (0.52 < (co.z - c0.z) < 0.6)) * (0.35 if n.z < -0.3 or (co.xy.length < 0.42 and co.z < c0.z + 0.06) else 1))  # noqa: E731
    lathe(m, c0, prof, bz, "metal_copper", n=22)
    for z, rr in ((0.18, 0.41), (0.72, 0.295), (0.8, 0.28)):
        tube(m, [c0 + UP * (z - 0.012), c0 + UP * z, c0 + UP * (z + 0.012)], [rr, rr + 0.018, rr - 0.005], "metal_copper", sides=22, colfn=plain("#6c6c5a"))
    for a in (0, math.pi / 2):  # crown and ropes
        o = flat(a)
        tube(m, [c0 + o * 0.11 + UP * 0.97, c0 + o * 0.1 + UP * 1.13, c0 - o * 0.1 + UP * 1.13, c0 - o * 0.11 + UP * 0.97], [0.03] * 4, "metal_copper", sides=6, colfn=plain("#6c6450"))
    for x in (-0.05, 0.05):
        cordage(m, [(x, -0.12, 2.58), (x, -0.05, 2.35), (x, 0.0, 2.3), (x, 0.1, 2.45), (x, 0.12, 2.58)], 0.022)
    # a crack, and tally strokes of lime under the band
    zig = [(0.5, 0.0), (0.44, 0.13), (0.4, 0.2), (0.33, 0.36), (0.315, 0.46)]
    tube(m, [c0 + flat(-1.2 + 0.05 * (-1) ** i) * (r_ + 0.004) + UP * z for i, (r_, z) in enumerate(zig)], [0.014, 0.012, 0.01, 0.007, 0.002], "detail", sides=3, colfn=plain(NIGHT))
    for k in range(8):
        a = -1.95 + 0.075 * k + 0.05 * (k > 3)
        tube(m, [c0 + flat(a) * 0.318 + UP * 0.66, c0 + flat(a) * 0.338 + UP * 0.53], [0.009, 0.008], "detail", sides=3, colfn=plain(LIME))
    # the muffled hammer
    withy(m, rng, [(0.98, -1.0, 0.0), (0.72, -0.82, 1.15)], 0.026, "#94846e", 6)
    loft(m, rng, [(V((0.66, -0.98, 1.17)), V((0.0, 0, 0.09)), V((0.09, 0, 0))), (V((0.7, -0.88, 1.18)), V((0, 0, 0.13)), V((0.12, 0, 0))), (V((0.74, -0.76, 1.18)), V((0, 0, 0.13)), V((0.12, 0, 0))), (V((0.78, -0.65, 1.17)), V((0, 0, 0.08)), V((0.08, 0, 0)))], "canvas", "#a89c84", 9, 0.05, 4, 0.02, col=clothc(rng, "#a89c84", 0))
    lash(m, rng, (0.72, -0.82, 1.18), (0.12, 0.33, 0), 0.128, 3, 0.012)
    pole(m, rng, (0.55, -0.9, -0.2), (0.85, -0.78, 0.95), 0.035)
    hood(m, rng, (-0.18, -0.02, 3.38), 1.15, rot(x=0.35, z=0.15), 0)
    straws(m, rng, (-0.18, 0, 3.4), (0, 0, -1), 7, 0.35, 0.9, 0.08, 1)
    ribbon(m, rng, (0.9, 0, 2.55), 0.6, 0.1, RED, 0.7, "homespun")
    disc(m, (0, 0, 0), 1.0, C("#4a4238"), seed=2)
    weeds(m, rng, [V((sx * 1.25, sy * 0.85, 0)) + flat(k * 2) * 0.12 for sx in (-1, 1) for sy in (-1, 1) for k in range(2)])
    return m


SETS = [("strawman", gen_strawman, 8, "prop"), ("strawman_broken", gen_strawman_broken, 3, "prop"), ("strawman_row", gen_strawman_row, 2, "prop"), ("strawman_circle", gen_strawman_circle, 1, "landmark"),
        ("patch_lantern", gen_patch_lantern, 6, "prop"), ("patch_heap", gen_patch_heap, 4, "prop"), ("patch_cart", gen_patch_cart, 2, "prop"), ("patch_fence", gen_patch_fence, 3, "structure"), ("patch_arch", gen_patch_arch, 1, "structure"),
        ("patch_scale", gen_patch_scale, 1, "prop"), ("patch_press", gen_patch_press, 1, "prop"), ("patch_stand", gen_patch_stand, 2, "prop"), ("patch_totem", gen_patch_totem, 2, "prop"), ("patch_shed", gen_patch_shed, 1, "structure"),
        ("patch_house", gen_patch_house, 1, "landmark"),
        ("hexed_palisade", gen_hexed_palisade, 4, "structure"), ("hexed_gate", gen_hexed_gate, 1, "structure"), ("hexed_tent", gen_hexed_tent, 3, "structure"), ("hexed_hall", gen_hexed_hall, 1, "landmark"), ("hexed_fire", gen_hexed_fire, 2, "prop"),
        ("hexed_effigy", gen_hexed_effigy, 2, "landmark"), ("hexed_banner", gen_hexed_banner, 3, "prop"), ("hexed_spikes", gen_hexed_spikes, 2, "structure"), ("hexed_rack", gen_hexed_rack, 2, "prop"), ("hexed_cage", gen_hexed_cage, 2, "prop"),
        ("hexed_altar", gen_hexed_altar, 1, "prop"), ("hexed_loot", gen_hexed_loot, 3, "prop"), ("hexed_watch", gen_hexed_watch, 1, "structure"), ("hexed_table", gen_hexed_table, 1, "prop"), ("hexed_bones", gen_hexed_bones, 2, "prop"),
        ("hexed_bell", gen_hexed_bell, 1, "prop")]
if __name__ == "__main__":
    P.run([(n, tidy(f), v, c) for n, f, v, c in SETS])
