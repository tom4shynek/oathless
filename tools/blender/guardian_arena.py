"""The hall of the Corrupted Forest Guardian, main fight of the forest (Blender, headless). Set boss_*:

  boss_floor   round floor of the old people, 24 m across, cracked by green sap      boss_rib    roots that claw over the ring
  boss_pillar  colossal stones with signs (clean, taken, broken)                      boss_pool   pools of sap with pods
  boss_gate    gate of the Ancient Grove between two giant trees, the stag of the old wardens above it
  boss_seal    the thorn roots and the bud that close it (they go when the Guardian falls)
  boss_warden  kneeling place of stone wardens                                        boss_relic  what is left of those who came before

Built from the kit's stone, bark and leaves. Teal = the old people, green = the blight of the Guardian. Fronts face -Y.

  Blender -b --factory-startup --python tools/blender/guardian_arena.py -- look=/dir [views=hall,game,above,gate,duel] [size=1600]
    needs /dir/guardian.blend (guardian.py); saves /dir/arena.blend and /dir/arena_<view>.png
  ... -- kit [only=boss_gate]   -> the set into assets/source_models/wildwood (then bake_footprints.gd)"""
import math
import os
import random
import sys
import zlib

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import guardian as B  # noqa: E402  (greens the blight)
import creatures as K  # noqa: E402
import forest_finds2 as F2  # noqa: E402
import locations as L  # noqa: E402
import resources3d as R  # noqa: E402
import sculpt as S  # noqa: E402
import wildwood as W  # noqa: E402
from goblin_camp import skull  # noqa: E402
from wildwood import C, M, UP, mixc, mulc, rand_unit, smooth01, tube  # noqa: E402
from wildwood_build import ivy  # noqa: E402

KIT = os.path.join(K.ROOT, "assets", "source_models", "wildwood")
WOOD = "#665a48"
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))


def on(a, r, z=0.0):
    """Angle from the gate (+Y), clockwise."""
    return Vector((math.sin(a) * r, math.cos(a) * r, z))


def greened(m):
    """What the shrine set lights crimson burns green here."""
    for i, f in enumerate(m.faces):
        if f[3] == "glow_blight":
            m.faces[i] = (f[0], f[1], tuple(mixc(C("#0e4a12"), C("#58e030"), min(1, 1.6 * max(c))) for c in f[2]), f[3], f[4])
    return m


def braid(m, rng, pts, r0, r1, strands=4, turn=2.6, moss=0.6, sides=9, col=WOOD):
    """A great root twisted from several."""
    n = len(pts)
    fr = W.frames(pts)
    for j in range(strands):
        q = []
        for i, p in enumerate(pts):
            f = i / (n - 1)
            r = r0 + (r1 - r0) * f ** 0.8
            a = j * math.tau / strands + turn * f + 0.3 * math.sin(f * 9 + j)
            q.append(p + (fr[i][1] * math.cos(a) + fr[i][2] * math.sin(a)) * r * 0.52)
        L.gnarl(m, rng, q, r0 * 0.6, max(0.01, r1 * 0.55), col, sides, moss, 0.14)


def fine(pts, n=4):
    return [Vector([float(x) for x in p]) for p in S.spline([tuple(p) for p in pts], n)]


def thorns(m, rng, pts, r0, r1, count, size=1.0, lo=0.1, hi=0.95):
    n = len(pts) - 1
    for _ in range(count):
        f = rng.uniform(lo, hi)
        p, d = W.point_on(pts, f)
        r = r0 + (r1 - r0) * f
        o = rand_unit(rng)
        o = (o - d * o.dot(d)).normalized()
        a = p + o * r * 0.8
        s = size * rng.uniform(0.5, 1.2)
        tube(m, [a, a + o * 0.35 * s + d * 0.08 * s, a + o * 0.6 * s + d * 0.3 * s], [0.1 * s, 0.055 * s, 0.004], "bark_dead", sides=6, colfn=lambda f_, th, co: mixc(C("#4a4034"), C("#b09c78"), f_))


# ================================================================ the set

def gen_boss_floor(rng, v):
    m = M()
    rings = ((1.7, 3.3, 9), (3.35, 5.1, 14), (5.15, 7.0, 18), (7.05, 9.0, 24), (9.05, 11.2, 28))
    L.drum(m, rng, (0, 0, 0.0), 1.6, 0.22, 0.3, sides=28)
    for q, (r0, r1, n) in enumerate(rings):
        for k in range(n):
            a = (k + q * 0.37) * math.tau / n
            if rng.random() < (0.03, 0.06, 0.08, 0.1, 0.2)[q]:
                continue
            r = (r0 + r1) / 2
            L.block(m, rng, (math.cos(a) * r, math.sin(a) * r, rng.uniform(-0.06, 0.012)), ((r1 - r0) / 2, r * math.pi / n * 0.96, 0.12), 0.5, a, rng.uniform(-0.018, 0.018))
    for k in range(30):  # the rim, two steps, open to the gate and to the way in
        a = k * math.tau / 30
        if abs(math.sin(a)) > 0.93 or rng.random() < 0.12:
            continue
        for r, z in ((11.75, 0.02), (12.5, 0.1)):
            L.block(m, rng, (math.cos(a) * r, math.sin(a) * r, z), (0.4, r * math.pi / 30 * 0.95, 0.2), 0.75, a, rng.uniform(-0.03, 0.03))
    for k in range(24):
        a = k * math.tau / 24
        o = Vector((math.cos(a), math.sin(a), 0))
        L.sign(m, rng, o * 6.05 + UP * 0.12, UP, 0.5, up=o, blight=k % 4 == 1)
    for rr, w in ((1.15, 0.03), (1.42, 0.045), (5.12, 0.04), (7.03, 0.04)):
        tube(m, [Vector((math.cos(a) * rr, math.sin(a) * rr, 0.115)) for a in [k * math.tau / 64 for k in range(65)]], [w] * 65, "glow_rune" if rr > 3 else "glow_blight", sides=5, colfn=lambda f, th, co: C("#1c6c60") if rr > 3 else C("#48d028"))
    L.sign(m, rng, (0, 0, 0.115), UP, 0.85, up=Y, blight=True)
    for k in range(11):  # cracks
        a = k * math.tau / 11 + 0.2
        pts = W.path((math.cos(a) * 1.6, math.sin(a) * 1.6, 0.1), (math.cos(a), math.sin(a), 0), rng.uniform(5.5, 9.5), 16, rng, 0.28)
        for p in pts:
            p.z = 0.115
        L.creep(m, rng, pts, 0.075, [Vector()] * len(pts))
        for i in (5, 8, 11):
            d = (pts[i + 1] - pts[i]).normalized()
            b = W.path(pts[i], d + Vector((-d.y, d.x, 0)) * rng.choice((-1, 1)), rng.uniform(1.2, 2.6), 7, rng, 0.3)
            for p in b:
                p.z = 0.115
            L.creep(m, rng, b, 0.04, [Vector()] * len(b))
    L.greens(m, rng, [on(rng.uniform(0, 6.28), rng.uniform(9, 12.4), 0.1) for _ in range(16)])
    L.grass_foot(m, rng, [on(rng.uniform(0, 6.28), rng.uniform(5, 12.6), 0.04) for _ in range(40)], 130, 0.4)
    return greened(m)


def gen_boss_pillar(rng, v):
    m = M()
    h = (3.7, 3.5, 2.1)[v]
    k = len(m.faces)
    R.carved(m, rng, (1.05, 0.8, h), Vector((0, 0, -0.4)), L.rot(x=0.05, y=rng.uniform(-0.05, 0.05), z=rng.uniform(-0.08, 0.08)), 5 if v < 2 else 3, 0.6, 0.12 if v < 2 else 0.3, uv=0.9)
    if v == 1:
        L.infect(m, k)
    for r, z in ((1.75, 0.1), (1.4, 0.42)):
        for j in range(4):
            a = j * math.pi / 2
            L.block(m, rng, (math.cos(a) * r * 0.72, math.sin(a) * r * 0.62, z), (0.45, r * 0.68, 0.2), 0.7, a, rng.uniform(-0.03, 0.03))
    if v == 2:
        R.carved(m, rng, (0.95, 0.75, 1.7), Vector((2.6, -0.9, 0.35)), L.rot(x=math.pi / 2 - 0.08, z=0.9), 3, 0.8, 0.2, uv=0.9)
        L.tumbled(m, rng, 7, 1.2, -1.2, 1.5, 0.4)
    for j in range(2 + v % 2 * 2):  # roots take hold of it
        a = j * 2.3 + 0.7
        pts = []
        for i in range(13):
            t = i / 12
            aa = a + t * 3.4
            pts.append(Vector((math.cos(aa) * (1.75 - 0.62 * min(1, t * 3)), math.sin(aa) * (1.5 - 0.6 * min(1, t * 3)), -0.3 + h * 1.75 * t)))
        L.gnarl(m, rng, pts, 0.24, 0.04, WOOD, 9, 0.5, 0.14)
        if v == 1:
            L.creep(m, rng, pts, 0.045, [Vector((p.x, p.y, 0)).normalized() * 0.2 * (1 - i / 14) for i, p in enumerate(pts)])
        thorns(m, rng, pts, 0.24, 0.05, 6, 0.7)
    for j in range(6):
        a = j * 1.1
        L.rock(m, rng, (0.5, 0.42, 0.35), (math.cos(a) * 1.9, math.sin(a) * 1.7, 0), 0.75, subdiv=2)
    top = h * 2 * 0.87 - 0.4
    ivy(m, rng, (0.2, -0.75, top), 0.8, 10)
    ivy(m, rng, (-0.5, 0.6, top * 0.9), 0.6, 6)
    L.greens(m, rng, [(1.7, -0.9, 0), (-1.6, -1.1, 0), (-1.5, 1.2, 0)])
    return greened(m)


def gen_boss_rib(rng, v):
    """Comes out of the bank behind the ring (local +Y) and claws over it (-Y)."""
    m = M()
    k = (1.0, 1.18, 0.82)[v]
    sway = (0.5, -0.7, 0.3)[v]
    pts = fine([Vector((0, 1.6, -1.0)) * k, Vector((0.1, 1.9, 1.2)) * k, Vector((sway * 0.6, 1.5, 3.8)) * k, Vector((sway, 0.2, 6.4)) * k, Vector((sway * 0.8, -2.0, 8.3)) * k, Vector((sway * 0.2, -4.4, 8.9)) * k, Vector((-sway * 0.3, -6.4, 8.2)) * k, Vector((-sway * 0.4, -7.3, 7.0)) * k])
    braid(m, rng, pts, 0.95 * k, 0.05, 5, 3.4)
    thorns(m, rng, pts, 1.0 * k, 0.1, 26, 1.5, 0.08)
    L.creep(m, rng, pts[3:-5], 0.08, [(-UP if i > 8 else -Y) * (0.95 * k * (1 - i / 24) * 0.95) + X * 0.2 * math.sin(i) for i in range(len(pts[3:-5]))])
    for j in range(8):  # its own roots
        a = j * math.tau / 8 + 0.2
        d = Vector((math.cos(a), math.sin(a), 0))
        l = rng.uniform(2.0, 3.6)
        q = [Vector((0, 1.7, 0)) * k + d * (0.5 + l * t) + Vector((-d.y, d.x, 0)) * math.sin(t * 4 + j) * 0.4 + UP * (0.9 * (1 - t) ** 2 - 0.1 - 0.3 * t) for t in [i / 7 for i in range(8)]]
        L.gnarl(m, rng, q, 0.42, 0.06, WOOD, 8, 0.6, 0.14)
    for j in range(14):
        p, _ = W.point_on(pts, rng.uniform(0.3, 0.9))
        l = rng.uniform(1.0, 2.6)
        W.card(m, p, (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), -1), rand_unit(rng), l, l * 0.5, "ivy", W.leafc("deep", rng), normal=(UP * 0.4 + rand_unit(rng)).normalized(), segs=2, face=W.facing(UP, rng))
    return greened(m)


def stag(m, rng, at, k):
    """The wardens' stag in stone: the Guardian's own face before the blight."""
    s = S.Sdf()
    h = B.head(s, (0, 0, 0))
    s.ell((0, 0.2, -0.05), (0.42, 0.2, 0.5), k=0.08)
    for sx in (-1, 1):
        b = h["antlers"][0 if sx < 0 else 1]
        q = [b + S.V(0, 0, -0.1), b + S.V(sx * 0.16, 0.02, 0.2), b + S.V(sx * 0.55, 0.06, 0.4), b + S.V(sx * 0.95, 0.04, 0.72), b + S.V(sx * 1.05, 0.0, 1.15)]
        s.chain(q, [0.1, 0.09, 0.08, 0.065, 0.03], k=0.03)
        for i, d in ((1, (sx * -0.05, -0.2, 0.5)), (2, (sx * 0.05, 0, 0.55)), (3, (sx * 0.4, 0, 0.1)), (2, (sx * 0.2, -0.1, -0.3))):
            s.cone(q[i], q[i] + S.V(*d) * 0.85, 0.06, 0.02, k=0.03)
    s.disp(lambda P: (S.fbm(P, 7, 3, 4) - 0.5) * 0.05 + 0.03 * S.smoothstep(0.62, 0.75, S.noise(P, 5, 8)))
    P, q = s.mesh(0.026)
    ob = S.to_object("stag", P, q, None)
    mod = ob.modifiers.new("d", "DECIMATE")
    mod.ratio = min(1.0, 9000 / (2 * len(q)))
    bm = bmesh.new()
    bm.from_mesh(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())
    bpy.data.objects.remove(ob)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(at)) @ Matrix.Scale(k, 4), verts=bm.verts)
    bm.normal_update()
    rc = W.rock_colour(rng, 0.6, "#c0c2ba")
    m.add_bm(bm, "granite", W.box_uv(1.4), lambda co, n: mulc(rc(co, n), 0.85 + 0.5 * noise.noise(co * 0.9)), sharp=math.radians(45))
    bm.free()
    for e in h["eyes"]:
        R.ball(m, Vector(at) + Vector([float(x) for x in e]) * k + Y * 0.05, 0.05 * k, C("#1c6c60"), "glow_rune", 1, 2)


def gen_boss_gate(rng, v, part="gate"):
    m, seal = M(), M()
    for sx in (-1, 1):  # the two giants, leaning together
        pts = fine([(sx * 7.6, 1.2, -0.8), (sx * 7.0, 1.0, 2.2), (sx * 6.5, 1.1, 5.0), (sx * 5.6, 1.3, 8.0), (sx * 4.0, 1.4, 10.8), (sx * 1.7, 1.5, 12.8), (sx * -0.9, 1.4 + sx * 0.5, 14.2)], 4)
        prof = [max(0.5, 3.0 * (1 - i / len(pts)) ** 0.9 + 0.35 * math.exp(-i * 0.5)) for i in range(len(pts))]
        ph = rng.uniform(0, 6)
        tube(m, pts, prof, "bark_dead", sides=34, colfn=W.bark_col(rng, WOOD, moss=0.9, base_dark=0.6, height=26), rfn=lambda i, th: 1 + 0.13 * math.sin(th * 7 + i * 0.3 + ph) + 0.07 * math.sin(th * 13 - i * 0.4), tex_w=1.3)
        for j in range(6):  # roots that wind up the trunk
            q = []
            for i in range(0, len(pts) - 4):
                a = j * math.tau / 6 + i * 0.16
                t, n, b = W.frames(pts)[i]
                q.append(pts[i] + (n * math.cos(a) + b * math.sin(a)) * prof[i] * 0.98)
            L.gnarl(m, rng, q, 0.5, 0.1, WOOD, 9, 0.7, 0.16)
            if j % 2 == 0:
                L.creep(m, rng, q[1:15], 0.07, [(p - c).normalized() * 0.45 for p, c in zip(q[1:15], pts[1:15])])
        for j in range(10):
            a = j * math.tau / 10
            d = Vector((math.cos(a), math.sin(a), 0))
            l = rng.uniform(2.5, 5.0) * (0.6 if d.x * sx < -0.3 else 1)
            q = [Vector((sx * 7.4, 1.1, 0)) + d * (2.0 + l * t) + Vector((-d.y, d.x, 0)) * math.sin(t * 4 + j) * 0.5 + UP * (1.8 * (1 - t) ** 2.2 - 0.1 - 0.3 * t) for t in [i / 8 for i in range(9)]]
            L.gnarl(m, rng, q, 0.75, 0.08, WOOD, 10, 0.7, 0.14)
    leafy = []

    def bough(start, d, length, r, depth):
        bp = W.path(start, d, length, 6, rng, 0.2, up=0.06)
        L.gnarl(m, rng, bp, r, r * 0.5, WOOD, max(6, 4 + depth * 2), 0.7, 0.1)
        if depth == 0:
            leafy.extend([bp[-1], bp[3]])
            return
        for _ in range(3):
            p, dd = W.point_on(bp, rng.uniform(0.5, 0.97))
            bough(p, (W.rotate_towards(dd, None, rng.uniform(0.4, 0.9), rng) + UP * 0.15).normalized(), length * rng.uniform(0.55, 0.72), r * 0.55, depth - 1)
    for p, d, l, r, dp in (((-5.4, 1.4, 8.6), (-1, 0.2, 0.8), 5, 0.8, 2), ((5.4, 1.4, 8.6), (1, 0.3, 0.8), 5, 0.8, 2), ((-3.0, 1.5, 12), (-0.6, 0.3, 1), 5, 0.75, 2), ((3.0, 1.5, 12), (0.7, 0.2, 1), 5, 0.75, 2), ((0, 1.5, 13.6), (0.1, 0.4, 1), 4.5, 0.7, 2), ((0.5, 1.5, 13.4), (0.2, -0.8, 0.7), 3.8, 0.5, 2)):
        bough(p, d, l, r, dp)
    cc = sum(leafy, Vector()) / len(leafy)
    for c in leafy:
        for _ in range(10):
            p = c + rand_unit(rng) * rng.uniform(0.2, 1.6)
            out = W.foliage_normal(p, cc, squash=0.8)
            dd = (out * 0.6 + UP * 0.3 + rand_unit(rng) * 0.6).normalized()
            z = rng.uniform(1.6, 2.5)
            W.card(m, p - dd * z * 0.45, dd, rand_unit(rng), z, z, "broadleaf", mulc(W.leafc(rng.choice(["green", "deep", "deep", "yellow"]), rng), W.crown_ao(p, cc, 8, 0.55) * 1.1), normal=out, segs=1, face=W.facing(out, rng))
    # Stone frame of the old people.
    for sx in (-1, 1):
        z = -0.2
        for k, hh in enumerate((0.95, 0.85, 0.9, 0.8, 0.75)):
            w = 1.1 - 0.05 * k
            L.block(m, rng, (sx * 3.75, -0.2 + rng.uniform(-0.05, 0.05), z + hh), (w, w, hh), 0.6, rng.uniform(-0.03, 0.03))
            L.sign(m, rng, (sx * 3.75, -0.2 - w - 0.03, z + hh), (0, -1, 0), 0.5)
            z += hh * 2
        L.block(m, rng, (sx * 3.75, -0.2, z + 0.2), (1.4, 1.25, 0.25), 0.75)
    z += 0.45
    for x0, w, dz in ((-3.0, 1.75, 0.0), (0.0, 1.2, 0.12), (3.0, 1.75, 0.03)):
        L.block(m, rng, (x0, -0.2, z + 0.65 + dz), (w, 1.05, 0.65), 0.75, rng.uniform(-0.02, 0.02))
    for x in (-3.8, -2.6, 2.5, 3.7):
        L.sign(m, rng, (x, -1.3, z + 0.65), (0, -1, 0), 0.42)
    stag(m, rng, (0, -1.25, z + 1.5), 2.3)
    for k in range(6):  # the steps
        for i in range(6):
            L.block(m, rng, (-3.35 + i * 1.34, -2.0 - k * 0.62, 0.95 - k * 0.2), (0.65, 0.4, 0.22), 0.6, 0, rng.uniform(-0.03, 0.03))
    for i in range(5):
        L.block(m, rng, (-2.5 + i * 1.25, -0.4, 0.95), (0.61, 1.3, 0.2), 0.6)
    # The seal: thorn roots woven across the gate.
    for k in range(17):
        side = -1 if k % 2 else 1
        z0, z1 = rng.uniform(0.6, 8.0), rng.uniform(0.6, 8.0)
        bow = rng.uniform(-0.9, 0.1)
        q = fine([(side * 4.0, 0.2, z0), (side * 1.9, -0.2 + bow * 0.6, z0 * 0.7 + z1 * 0.3 + rng.uniform(-0.8, 0.8)), (0, -0.4 + bow * 0.5, (z0 + z1) / 2 + rng.uniform(-0.8, 0.8)), (-side * 1.9, -0.2 + bow * 0.4, z0 * 0.3 + z1 * 0.7), (-side * 4.0, 0.2, z1)], 4)
        r = rng.uniform(0.16, 0.36)
        L.gnarl(seal, rng, q, r, r * 0.7, "#5a4e3e", 9, 0.4, 0.16)
        thorns(seal, rng, q, r, r * 0.7, 9, 1.1)
        if k % 3 == 0:
            L.creep(seal, rng, q[1:-1], 0.06, [-Y * r * 0.9 + UP * 0.1 * math.sin(i) for i in range(len(q) - 2)])
    R.ball(seal, (0, -1.0, 4.0), 0.62, C("#2f9a1c"), "glow_blight", 1.25, 3, C("#8cff50"))  # the bud that holds it
    for k in range(9):
        a = k * math.tau / 9
        d = Vector((math.cos(a), 0, math.sin(a)))
        tube(seal, [Vector((0, -0.4, 4.0)) + d * 1.5, Vector((0, -1.1, 4.0)) + d * 0.85, Vector((0, -1.6, 4.0)) + d * 0.6, Vector((0, -2.0, 4.0)) + d * 0.15], [0.2, 0.17, 0.1, 0.006], "bark_dead", sides=7, colfn=lambda f, th, co: mixc(C("#4a4034"), C("#a8946c"), f))
    for x in (-3.9, -2.2, 2.0, 3.6, -1.1, 1.2):
        ivy(m, rng, (x, -1.25, z + 1.2), 0.7, 8)
    L.greens(m, rng, [(-4.6, -1.6, 0.1), (4.7, -1.8, 0.1), (-3.9, -0.6, z + 1.2), (3.6, -0.6, z + 1.2), (-4.3, -3.6, 0), (4.4, -4.2, 0)])
    return greened(seal if part == "seal" else m)


def gen_boss_pool(rng, v):
    m = M()
    n = 26
    ph = rng.uniform(0, 6)
    rad = lambda a: (1.7 + 0.4 * v) * (1 + 0.2 * math.sin(a * 2 + ph) + 0.12 * math.sin(a * 5 + ph * 2))  # noqa: E731
    rim = [Vector((math.cos(k * math.tau / n), math.sin(k * math.tau / n), 0)) * rad(k * math.tau / n) for k in range(n)]
    c = m.v((0, 0, 0.05))
    inner = [m.v(p * 0.72 + UP * 0.05) for p in rim]
    outer = [m.v(p + UP * 0.04) for p in rim]
    for k in range(n):
        j = (k + 1) % n
        m.face([c, inner[k], inner[j]], [(0, 0)] * 3, [C("#3fbf24"), C("#2a9a1a"), C("#2a9a1a")], "glow_pool", [UP] * 3)
        m.face([inner[k], outer[k], outer[j], inner[j]], [(0, 0)] * 4, [C("#2a9a1a"), C("#0a3a0c"), C("#0a3a0c"), C("#2a9a1a")], "glow_pool", [UP] * 4)
    for k in range(17):
        a = k * math.tau / 17
        p = Vector((math.cos(a), math.sin(a), 0)) * rad(a) * 1.08
        z = rng.uniform(0.28, 0.6)
        L.rock(m, rng, (z, z * 0.85, z * 0.7), p, 0.6, subdiv=2)
    for k in range(7):
        a = rng.uniform(0, 6.28)
        R.ball(m, Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.2, 1.2) + UP * 0.05, rng.uniform(0.07, 0.2), C("#48d028"), "glow_sap", 0.7, 2, C("#a0ff60"))
    pods = L.gen_shrine_pods(rng, v)
    base = len(m.verts)
    at = Vector((rad(0.6) * 1.35 * math.cos(0.6), rad(0.6) * 1.35 * math.sin(0.6), 0))
    m.verts += [p * 1.5 + at for p in pods.verts]
    m.faces += [(tuple(i + base for i in f[0]), *f[1:]) for f in pods.faces]
    L.greens(m, rng, [(-rad(2.5) * 1.3, 0.8, 0), (0.4, -rad(4.6) * 1.35, 0)])
    return greened(m)


def gen_boss_warden(rng, v):
    m = M()
    for hw, z in ((1.5, 0.2), (1.2, 0.6)):
        L.block(m, rng, (0, 0, z), (hw, hw, 0.22), 0.6)
    L.figure(m, rng, (0, 0, 0.8), 2.7, cut=1.35 if v else None, head=not v)
    if v:
        L.figure(m, rng, (1.9, -1.7, 0.45), 2.7, lie=L.rot(x=1.9, z=0.7), only_head=True)
        L.tumbled(m, rng, 4, 1.6, -1.2, 0.8, 0.3)
    ivy(m, rng, (0.5, -0.5, 4.2 if not v else 3.6), 0.6, 8)
    pts = [Vector((math.cos(i * 0.5 + 1) * (1.7 - 0.07 * i), math.sin(i * 0.5 + 1) * (1.6 - 0.07 * i), -0.2 + i * 0.3)) for i in range(12)]
    L.gnarl(m, rng, pts, 0.2, 0.03, WOOD, 8, 0.6, 0.14)
    L.greens(m, rng, [(1.4, -1.3, 0), (-1.5, -1.2, 0)])
    return greened(m)


def gen_boss_relic(rng, v):
    m = M()
    if v == 0:
        F2.sword(m, rng, (0, 0, 1.0), (0.12, 0.1, -1))
        skull(m, rng, (0.6, -0.3, 0.14), 1.0, Vector((0.3, -1, 0)))
        L.ribs(m, rng, (0.9, 0.3, 0.0), 0.6, 0.8)
        F2.shield(m, rng, (-0.5, -0.35, 0.1), (0.2, -0.2, 1), broken=True)
    elif v == 1:
        for k in range(4):
            a = k * 1.4
            F2.spear(m, rng, (math.cos(a) * 0.5, math.sin(a) * 0.5, -0.2), (math.cos(a) * 0.9 + 0.3, math.sin(a) * 0.9, 2.0), stub=k == 2)
        F2.shield(m, rng, (0.4, -0.5, 0.35), (0.3, -1, 0.5), tint="#2c5a4c")
        skull(m, rng, (-0.5, -0.5, 0.14), 1.0, Vector((-0.4, -1, 0)))
    else:
        L.ribs(m, rng, (0, 0, 0), 0.3, 2.2, 8)
        L.beast(m, rng, (0.4, -1.9, 0.45), 2.4, Vector((0.3, -1, 0)), 0.3)
        L.antlers(m, rng, (0.4, -1.9, 0.5), 0.2, 2.0)
    L.grass_foot(m, rng, [(0, 0, 0)], 8, 0.8)
    return m


R.OWN["glow_pool"] = ("detail", False, 0.0, 0.1, "#2fc81c", 0.35)
SET = [("boss_floor", gen_boss_floor, 1), ("boss_pillar", gen_boss_pillar, 3), ("boss_rib", gen_boss_rib, 3), ("boss_gate", gen_boss_gate, 1), ("boss_seal", lambda r, v: gen_boss_gate(random.Random(zlib.crc32(b"boss_gate_01")), v, "seal"), 1), ("boss_pool", gen_boss_pool, 2), ("boss_warden", gen_boss_warden, 2), ("boss_relic", gen_boss_relic, 3),
       ("boss_pods", lambda r, v: greened(L.gen_shrine_pods(r, v)), 2), ("boss_roots", lambda r, v: greened(L.gen_shrine_roots(r, v)), 3)]


# ================================================================ the place put together

def land(x, y):
    """A bowl: flat ring, wooded banks; low towards the way in and the gate."""
    r = math.hypot(x, y)
    a = abs(math.atan2(x, -y))
    way = smooth01((a - 0.22) * 4) * (0.35 + 0.65 * smooth01((math.pi - a - 0.25) * 4))
    return (smooth01((r - 13.5) / 11) * 5.0 * (0.12 + 0.88 * way) + noise.noise(Vector((x * 0.11, y * 0.11, 3))) * 1.6 * smooth01((r - 14) / 9) + noise.noise(Vector((x * 0.6, y * 0.6, 1))) * 0.10 * smooth01((r - 10) / 3) - 0.06)


def ground():
    n, half = 170, 60
    me = bpy.data.meshes.new("land")
    P = [((i / n * 2 - 1) * half, (j / n * 2 - 1) * half) for j in range(n + 1) for i in range(n + 1)]
    me.from_pydata([(x, y, land(x, y)) for x, y in P], [], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)])
    me.shade_smooth()
    ob = bpy.data.objects.new("land", me)
    bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new("land")
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.95
    co = nt.nodes.new("ShaderNodeNewGeometry")
    last = None
    for name, scale in (("forest_floor", 0.4), ("moss", 0.35), ("dirt", 0.4)):
        mp = nt.nodes.new("ShaderNodeVectorMath")
        mp.operation = "SCALE"
        mp.inputs["Scale"].default_value = scale
        nt.links.new(co.outputs["Position"], mp.inputs[0])
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(K.ROOT, "assets/textures/ground", name + ".png"))
        nt.links.new(mp.outputs[0], t.inputs[0])
        if last is None:
            last = t.outputs[0]
            continue
        no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 0.22 if name == "moss" else 0.35
        nt.links.new(co.outputs["Position"], no.inputs["Vector"])
        ra = nt.nodes.new("ShaderNodeMapRange")
        ra.inputs["From Min"].default_value, ra.inputs["From Max"].default_value = 0.47, 0.6
        nt.links.new(no.outputs[0], ra.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        nt.links.new(ra.outputs[0], mx.inputs[0])
        nt.links.new(last, mx.inputs[6])
        nt.links.new(t.outputs[0], mx.inputs[7])
        last = mx.outputs[2]
    hs = nt.nodes.new("ShaderNodeHueSaturation")
    hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.8, 0.55
    nt.links.new(last, hs.inputs["Color"])
    nt.links.new(hs.outputs[0], b.inputs["Base Color"])
    me.materials.append(m)


_kit = {}


def put(name, x, y, yaw=0.0, k=1.0, z=None, tilt=0.0):
    """A copy of a kit model (or of one from SET, built once)."""
    if name not in _kit:
        base, _, v = name.rpartition("_")
        gen = next((g for n, g, c in SET if n == base), None)
        if gen:
            m = gen(random.Random(zlib.crc32(name.encode())), int(v) - 1)
            _kit[name] = [m.object(name, bpy.context.scene.collection)]
            print("ARENA", name, sum(len(f[0]) - 2 for f in m.faces), flush=True)
        else:
            old = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=os.path.join(KIT, name + ".gltf"))
            _kit[name] = [o for o in bpy.data.objects if o not in old and o.type == "MESH"]
            for o in _kit[name]:
                o.parent = None
                o.rotation_mode = "XYZ"
                o.data.transform(o.matrix_world)
                o.matrix_world = Matrix()
        for o in _kit[name]:
            o.hide_render = o.hide_viewport = True
    for o in _kit[name]:
        c = o.copy()
        c.hide_render = c.hide_viewport = False
        bpy.context.scene.collection.objects.link(c)
        c.location = (x, y, land(x, y) if z is None else z)
        c.rotation_euler = (tilt, 0, math.radians(yaw))
        c.scale = (k, k, k)


def arrange(rng):
    ground()
    put("boss_floor_01", 0, 0, 0, z=0)
    put("boss_gate_01", 0, 17.5, 0, z=0)
    put("boss_seal_01", 0, 17.5, 0, z=0)
    for i, (a, v, k) in enumerate(((46, 1, 1.0), (-46, 2, 1.0), (84, 3, 1.0), (-84, 1, 0.95), (118, 2, 0.92), (-118, 3, 0.95), (151, 1, 0.85), (-151, 2, 0.85))):
        p = on(math.radians(a), 13.6)
        put("boss_pillar_%02d" % v, p.x, p.y, -a, k, z=0)
    for a, v, k in ((30, 2, 1.1), (-29, 1, 1.15), (65, 1, 1.0), (-65, 2, 1.0), (101, 3, 1.1), (-101, 1, 0.9), (134, 2, 0.75), (-135, 3, 0.95)):
        p = on(math.radians(a), 15.8)
        put("boss_rib_%02d" % v, p.x, p.y, -a, k, z=land(p.x, p.y) - 0.3)
    for x, y, v, yaw, k in ((-8.2, 6.6, 1, 20, 0.9), (8.6, 3.2, 2, 200, 0.85), (-9.0, -4.8, 2, 100, 0.7), (7.4, -7.6, 1, 60, 0.75)):
        put("boss_pool_%02d" % v, x, y, yaw, k, z=0.08)
    put("boss_warden_01", -6.6, 12.1, 18, 1.0, z=0)
    put("boss_warden_02", 6.6, 12.1, -18, 1.0, z=0)
    for x, y, v, yaw in ((3.4, -7.4, 1, 20), (-4.6, -8.2, 2, 0), (5.6, 8.0, 3, 150), (-10.5, 1.4, 3, 70), (-2.2, -10.6, 1, 120)):
        put("boss_relic_%02d" % v, x, y, yaw, z=0.1)
    for x, y, v, yaw, k in ((11.6, -2.4, 1, 0, 1.4), (-11.5, 8.4, 2, 50, 1.5), (4.2, 12.3, 1, 90, 1.2), (-4.4, 13.2, 2, 10, 1.1), (10.0, 9.0, 2, 10, 1.3)):
        put("boss_pods_%02d" % v, x, y, yaw, k, z=0)
    for x, y, v, yaw, k in ((-12.2, -1.6, 1, 10, 1.4), (12.6, 5.6, 2, 190, 1.5), (9.6, -9.8, 3, 40, 1.2), (-8.6, -10.4, 2, 210, 1.2), (-13, 5.4, 3, 0, 1.3)):
        put("boss_roots_%02d" % v, x, y, yaw, k, z=0)
    for x in (-3.4, 3.4):  # the way in
        put("shrine_lantern_01", x, -14.0, 0 if x < 0 else 180, 1.2, z=land(x, -14))
    put("shrine_offering_01", -4.3, -15.6, 20)
    put("shrine_offering_02", 4.6, -15.8, -25)
    put("anc_colonnade_02", -10.5, -17.5, 40)
    put("anc_rubble_01", 8.0, -16.5, 10)
    big = ["fir_%02d" % i for i in range(1, 6)] + ["spruce_%02d" % i for i in range(1, 8)]
    n = 0
    while n < 190:
        a, r = rng.uniform(-math.pi, math.pi), math.sqrt(rng.uniform(19.5 ** 2, 56 ** 2))
        p = on(a, r)
        if abs(a) > 2.75 or (abs(p.x) < 14 and 12 < p.y < 24) or (p.y < -15 and abs(p.x) < 8):
            continue
        n += 1
        what = rng.choice(big) if rng.random() < 0.72 else "twisted_%02d" % rng.randint(1, 5) if rng.random() < 0.6 else "snag_%02d" % rng.randint(1, 6)
        put(what, p.x, p.y, rng.uniform(0, 360), rng.uniform(1.0, 1.7))
    small = ["fern_%02d" % i for i in range(1, 8)] + ["grass_tall_%02d" % i for i in range(1, 6)] + ["bush_%02d" % i for i in range(1, 8)] + ["boulder_%02d" % i for i in range(1, 9)] + ["glowcap_%02d" % i for i in range(1, 4)] + ["mossy_stone_%02d" % i for i in range(1, 5)]
    for _ in range(330):
        p = on(rng.uniform(-math.pi, math.pi), 13.2 + abs(rng.gauss(0, 6)))
        if abs(p.x) < 3 and p.y < 0 or (abs(p.x) < 5 and p.y > 0):
            continue
        put(rng.choice(small), p.x, p.y, rng.uniform(0, 360), rng.uniform(0.8, 1.4))
    for a, r, k in ((20, 23, 1.5), (-21, 23, 1.6), (48, 21, 1.4), (-50, 21.5, 1.5), (78, 21, 1.2), (-80, 21, 1.3), (112, 20.5, 1.2), (-114, 21, 1.2), (140, 20, 1.0), (-141, 20, 1.0)):
        p = on(math.radians(a), r)
        put("boulder_large_%02d" % rng.randint(1, 5), p.x, p.y, rng.uniform(0, 360), k)


def lights(rng):
    def lamp(kind, at, power, col, size, aim=None):
        l = bpy.data.lights.new("l", kind)
        l.energy, l.color = power, col
        if kind == "SUN":
            l.angle = size
        elif kind == "POINT":
            l.shadow_soft_size = size
        else:
            l.size = size
        o = bpy.data.objects.new("l", l)
        o.location = at
        if aim is not None:
            o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(o)
    green, old = (0.32, 1.0, 0.18), (0.75, 1.0, 0.45)
    lamp("SUN", (-20, 25, 40), 2.4, (0.62, 0.78, 1.0), 0.02, (0, 0, 0))
    lamp("SUN", (14, -24, 26), 1.1, (1.0, 0.88, 0.7), 0.1, (0, 0, 0))
    lamp("AREA", (0, 23, 7), 5200, old, 6, (0, 0, 2))  # light of the grove behind the gate
    lamp("POINT", (0, 15.2, 4.2), 500, green, 0.5)
    for x, y, p in ((-8.2, 6.6, 210), (8.6, 3.2, 210), (-9, -4.8, 150), (7.4, -7.6, 150), (11.6, -2.4, 160), (-11.5, 8.4, 200), (4.2, 12.3, 120)):
        lamp("POINT", (x, y, 1.1), p, green, 0.5)
    lamp("AREA", (-7, -9, 11), 2600, (1.0, 0.9, 0.72), 3, (0, 3, 5))  # on the boss
    lamp("AREA", (8, 11, 12), 2200, (0.6, 0.85, 1.0), 3, (0, 3, 6))
    lamp("POINT", (0, 0, 0.7), 110, green, 0.6)
    for x in (-3.4, 3.4):
        lamp("POINT", (x * 0.75, -14.2, 1.8), 130, (1, 0.62, 0.28), 0.15)
    m = M()  # spores in the air
    for _ in range(260):
        a, r = rng.uniform(0, 6.28), rng.uniform(2, 15)
        R.ball(m, (math.cos(a) * r, math.sin(a) * r, rng.uniform(0.4, 8) ** 1.0), rng.uniform(0.015, 0.04), C("#9cff60"), "glow_sap", 1, 1)
    m.object("spores", bpy.context.scene.collection)


def mist(density):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 9))
    o = bpy.context.object
    o.name = "mist"
    o.scale = (118, 118, 24)
    m = bpy.data.materials.new("mist")
    nt = m.node_tree
    nt.nodes.clear()
    v, out = nt.nodes.new("ShaderNodeVolumeScatter"), nt.nodes.new("ShaderNodeOutputMaterial")
    v.inputs["Color"].default_value = (0.75, 0.9, 0.85, 1)
    v.inputs["Density"].default_value = density
    v.inputs["Anisotropy"].default_value = 0.35
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    o.data.materials.append(m)
    return o


#        camera, target, lens, mist
VIEWS = {"hall": ((-1.2, -14.6, 2.3), (0.3, 4, 5.6), 23, 0.0028), "game": ((0, -19.5, 15.5), (0, 2.6, 2.4), 30, 0.0016), "above": ((-25, -29, 27), (0, 3, 2.2), 32, 0.0008),
         "gate": ((5.5, -6.5, 2.4), (-0.4, 17, 6.6), 26, 0.003), "duel": ((6.6, -8.6, 1.7), (-0.6, 3.4, 4.6), 28, 0.0025)}


def kit(only):
    """The set for the game, each model the very one of the pictures."""
    same = lambda n, f, v: lambda _r, _v: f(random.Random(zlib.crc32(("%s_%02d" % (n, v + 1)).encode())), v)  # noqa: E731
    sets = [s for s in SET if only is None or s[0] in only]
    W.catalogue = lambda: [("%s_%02d" % (n, v + 1), "structure", same(n, f, v), v) for n, f, c in sets for v in range(c)]
    W.build([s[0] for s in sets])
    for n, _, c in sets:
        for v in range(c):
            R.refresh("%s_%02d" % (n, v + 1))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    if "kit" in argv:
        return kit(next((a[5:].split(",") for a in argv if a.startswith("only=")), None))
    args = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if "=" in a)
    out, size = args["look"], int(args.get("size", 1600))
    blend = os.path.join(out, "arena.blend")
    if args.get("reuse"):
        bpy.ops.wm.open_mainfile(filepath=blend)
    else:
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        rng = random.Random(12)
        arrange(rng)
        lights(rng)
        with bpy.data.libraries.load(os.path.join(out, "guardian.blend")) as (src, dst):
            dst.objects = [n for n in src.objects if n.startswith(("guardian", "sap"))]
        boss = bpy.data.objects.new("boss", None)
        bpy.context.scene.collection.objects.link(boss)
        for o in dst.objects:
            bpy.context.scene.collection.objects.link(o)
            o.parent = boss
        boss.location = (0, 3.4, 0.1)
        B.hero((1.3, -8.0, 0.1), 180 + 8)
        bpy.ops.wm.save_as_mainfile(filepath=blend)
    sc = bpy.context.scene
    K.gpu(sc, int(args.get("samples", 96)))
    sc.cycles.volume_step_rate = 4 if hasattr(sc.cycles, "volume_step_rate") else 1
    sc.render.resolution_x, sc.render.resolution_y = size, int(size * 9 / 16)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = float(args.get("exposure", 0.9))
    w = bpy.data.worlds.new("night")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.16, 0.24, 0.30, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    sc.world = w
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for v in args.get("views", ",".join(VIEWS)).split(","):
        at, aim, lens, d = VIEWS[v]
        fog = mist(d)
        boss = bpy.data.objects["boss"]
        for o in boss.children:
            o.hide_render = v == "gate"
        cam.data.lens = lens
        cam.location = at
        cam.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, "arena_%s.png" % v)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(fog)


if __name__ == "__main__":
    main()
