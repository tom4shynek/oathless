"""The second set of things to come across in the woods (the first: forest_finds.py). Pieces of the small
sites of scripts/world/wild_site_layouts_2.gd:

  lore_*   the old people, again      holed stone, dolmens, barrow, springs, stone hand, sword, serpent, beasts, bell ...
  folk_*   what people built          mill, cellar, oven, chapel, bridges, wagons, stall, tree house, pillory, pots ...
  war_*    an army passed here        standards, shield wall, catapult, ram, pavilion, beacon, spears in the ground ...
  hex_*    witches                    hut on roots, cauldron, charms, effigies, bottle tree, masks, candle ring ...
  dell_*   the forest's own wonders   great nest, anthill, fairy ring, root arch, beaver lodge, balanced rock, wild bees ...

Same materials and rules as the first set. Fronts face -Y (= Godot +Z).

  Blender -b --factory-startup --python tools/blender/forest_finds2.py -- [only=lore_,war_ram]
-> assets/source_models/wildwood/<family>_<nn>.gltf (+ catalog.json)"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest_finds as F  # noqa: E402  (first: it sets the kit's folders)
import goblin_camp as G  # noqa: E402
import locations as L  # noqa: E402
import resources3d as R  # noqa: E402
import sculpt as S  # noqa: E402
import stations3d as S3  # noqa: E402
import wildwood as W  # noqa: E402
from forest_finds import GREYWOOD, ID, LINEN, MOSS, barrel, bedroll, billet, charred, cloth, crate, disc, fade, fern_spots, fieldwall, fur, into, menhir, mushroom, ragged, rubble, sack, shelf, wheel  # noqa: E402
from goblin_camp import bone_stick, grass_foot, rope, sheet, skull, stake  # noqa: E402
from items3d import lathe  # noqa: E402
from locations import OLD, beast, block, candle, greens, lantern, rock, rot, sign  # noqa: E402
from stations3d import beam  # noqa: E402
from wildwood import C, M, UP, card, facing, leafc, mixc, mulc, path, rand_unit, smooth01, taper, tube  # noqa: E402
from wildwood_build import _bm_box, _bm_cyl, ivy, log_between, log_col, place, weathered  # noqa: E402

V = Vector
IRONC, RUST, STEEL = C("#3c3430"), C("#6c4430"), C("#74777e")
EARTH = C("#4a3a2a")


# ================================================================ building blocks

def on(a, r, z=0.0):
    return V((math.cos(a) * r, math.sin(a) * r, z))


def carve(m, rng, s, tris, at=(0, 0, 0), r3=ID, k=1.0, vox=0.03, moss=0.55, tint="#b2b5ae", rough=0.03, paint=None):
    """A stone figure out of one field of sculpt.Sdf, weathered, thinned to `tris`; paint(co) darkens 0..1 in its own space."""
    s.disp(lambda P: (S.fbm(P, 7, 3, 4) - 0.5) * rough)
    P, q = s.mesh(vox)
    ob = S.to_object("carved", P, q, None)
    mod = ob.modifiers.new("d", "DECIMATE")
    mod.ratio = min(1.0, tris / sum(len(f.vertices) - 2 for f in ob.data.polygons))
    bm = bmesh.new()
    bm.from_mesh(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())
    bpy.data.objects.remove(ob)
    bpy.context.view_layer.update()
    dark = [paint(v.co) if paint else 0.0 for v in bm.verts]
    bm.verts.index_update()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(at)) @ (r3 * k).to_4x4(), verts=bm.verts)
    bm.normal_update()
    rc = W.rock_colour(rng, moss, tint)
    n0, f0 = len(m.verts), len(m.faces)
    near = {}
    for v in bm.verts:
        near[tuple(round(x, 4) for x in v.co)] = dark[v.index]
    m.add_bm(bm, "granite", W.box_uv(1.8), lambda co, n: mulc(rc(co, n), (0.85 + 0.45 * noise.noise(co * 1.3)) * (1 - 0.75 * near.get(tuple(round(x, 4) for x in co), 0.0))), sharp=math.radians(42))
    bm.free()


def blob(m, rng, at, size, colfn, mat="detail", wob=0.12, sub=4, power=1.0, floor=-0.1, freq=2.0, uv=0.5, sharp=50, door=None):
    """A mound of earth, turf or twigs: half an ellipsoid with a lumpy skin; door(co) cuts an entrance."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    sd = V((rng.uniform(0, 50), rng.uniform(0, 50), 0))
    for v in bm.verts:
        k = 1 + wob * noise.noise(v.co * freq + sd) + wob * 0.4 * noise.noise(v.co * freq * 3.2 + sd)
        z = max(v.co.z, floor)
        v.co = V((v.co.x * size[0] * k, v.co.y * size[1] * k, (abs(z) ** power * (1 if z > 0 else -1)) * size[2] * k))
    if door:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if door(v.co + V(at))], context="VERTS")
    place(m, bm, mat, at, (0, 0, 0), colfn, uv, math.radians(sharp))


def strike(m, p, d):
    """Where a ray meets what is built, or None (L.hit gives back the ray's own start then)."""
    at, n = L.hit(m, p, d)
    return None if (at - V(p)).length < 1e-4 else (at, n)


def mark(m, rng, x, zs, size, n=None):
    """A sign on the front at x, on the first of the heights where there is stone."""
    for z in zs:
        h = strike(m, (x, -6, z), (0, 1, 0))
        if h:
            sign(m, rng, h[0] + h[1] * 0.015, n or (h[1] + V((0, -0.6, 0))).normalized(), size)
            return


def turf(rng, green=0.8, earth=EARTH):
    sd = V((rng.uniform(0, 50), 0, 0))
    return lambda co, n: mixc(mulc(earth, 0.75 + 0.5 * noise.noise(co * 6 + sd)), mulc(C("#52642e"), 0.85 + 0.3 * noise.noise(co * 4)), green * smooth01(noise.noise(co * 1.4 + sd) * 1.6 + 0.3 + 0.5 * n.z))


def tufts(m, rng, spots, size=0.4, col=None):
    for p in spots:
        card(m, V(p) - UP * 0.04, (UP + rand_unit(rng) * 0.35).normalized(), rand_unit(rng), rng.uniform(0.7, 1.2) * size, 0.42, "grass_tall", col or leafc("grass", rng, 0.14), normal=UP, segs=1, face=facing(UP, rng))


def water(m, at, r, col="#22383a", n=20, squash=1.0):
    c = V(at)
    mid = m.v(c)
    P = [c + V((math.cos(k * math.tau / n) * r, math.sin(k * math.tau / n) * r * squash, 0)) for k in range(n)]
    ids = [m.v(p) for p in P]
    for k in range(n):
        j = (k + 1) % n
        m.face((mid, ids[k], ids[j]), ((0, 0), (1, 0), (1, 1)), (mulc(C(col), 1.25), C(col), C(col)), "gloss_water", [UP] * 3)


def twig(m, rng, a, b, r=0.02, col="#8c7c68", sides=5):
    a, b = V(a), V(b)
    mid = a.lerp(b, 0.5) + rand_unit(rng) * (b - a).length * 0.06
    c = C(col)
    tube(m, [a, mid, b], [r, r * 0.9, r * 0.55], "bark_dead", sides=sides, colfn=lambda f, th, co: mulc(c, 0.8 + 0.3 * f))


def steel(co, n):
    return mixc(mulc(STEEL, 0.42 + 0.3 * max(0, n.z)), RUST, 0.8 * smooth01(noise.noise(co * 7) * 1.8 + 0.2))


def plate(m, outline, n, thick, mat, colfn):
    """Flat convex piece with both faces (blades, axe heads)."""
    n = V(n).normalized()
    for sg in (1, -1):
        P = [V(p) + n * sg * thick for p in outline]
        if (P[1] - P[0]).cross(P[2] - P[0]).dot(n) * sg < 0:
            P = P[::-1]
        m.face([m.v(p) for p in P], [(p.x, p.z) for p in P], [colfn(p, n * sg) for p in P], mat, [n * sg] * len(P))


def sword(m, rng, at, d, up=(0, -1, 0), ln=1.15, w=0.032, hilt=True):
    """Old iron sword, `at` = the cross, d = towards the point."""
    at, d = V(at), V(d).normalized()
    s = d.cross(V(up)).normalized()
    n = s.cross(d).normalized()
    ridge = lambda t: at + d * ln * t  # noqa: E731
    for sg in (1, -1):
        for sx in (1, -1):
            P = [ridge(0) + n * sg * 0.008, ridge(0.93) + n * sg * 0.006, ridge(1), ridge(0.9) + s * sx * w * 0.8, ridge(0) + s * sx * w]
            nn = (n * sg + s * sx * 0.25).normalized()
            if (P[1] - P[0]).cross(P[3] - P[0]).dot(nn) < 0:
                P = P[::-1]
            m.face([m.v(p) for p in P], [(p.x, p.z) for p in P], [steel(p, nn) for p in P], "metal_rust", [nn] * 5)
    if hilt:
        tube(m, [at - s * 0.14, at, at + s * 0.14], [0.014, 0.019, 0.014], "metal_rust", sides=6, colfn=lambda f, th, co: mulc(IRONC, 1.3), cap0="flat", cap1="flat", cap_mat="metal_rust")
        tube(m, [at, at - d * 0.2], [0.017, 0.015], "bark_dead", sides=6, colfn=lambda f, th, co: C("#4c3626"))
        R.ball(m, at - d * 0.225, 0.028, mulc(IRONC, 1.4), "metal_rust", 1.0, 1)


def spear(m, rng, foot, tip, r=0.016, head=True, stub=False):
    foot, tip = V(foot), V(tip)
    d = (tip - foot).normalized()
    tube(m, [foot, foot.lerp(tip, 0.5), tip], [r, r, r * 0.85], "bark_dead", sides=6, colfn=lambda f, th, co: mulc(C("#a08868"), 0.75 + 0.25 * f), cap1="broken" if stub else None, rng=rng)
    if head and not stub:
        lathe(m, tip - d * 0.04, [(r * 1.1, 0), (0.042, 0.1), (0.026, 0.2), (0, 0.33)], steel, "metal_rust", n=4, axis=d)


def arrow(m, rng, tip, d, ln=0.62):
    tip, d = V(tip), V(d).normalized()
    b = tip - d * ln
    tube(m, [tip, b], [0.008] * 2, "bark_dead", sides=4, colfn=lambda f, th, co: C("#b8a07c"))
    s = d.orthogonal().normalized()
    for k in range(3):
        o = (Matrix.Rotation(k * 2.09, 3, d) @ s) * 0.036
        for q in ((b + d * 0.16, b + d * 0.12 + o, b + o, b),):
            for f in (q, q[::-1]):
                nn = (f[1] - f[0]).cross(f[2] - f[0]).normalized()
                m.face([m.v(p) for p in f], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#948c80")] * 4, "detail", [nn] * 4)


def shield(m, rng, at, n, r=0.42, tint="#7c3a2c", up=UP, broken=False):
    """Round painted shield: boards, iron rim and boss."""
    at, n = V(at), V(n).normalized()
    q = n.to_track_quat("Z", "Y").to_matrix()
    s = M()
    c = C(tint)
    pale = C("#a8997c")

    def paint(co, nn):
        a = math.atan2(co.y, co.x)
        field = c if math.sin(a * 2) > 0 else pale
        return mulc(mixc(field, C("#6c5c4a"), 0.75 * smooth01(noise.noise(co * 6) * 2 + 0.1)), 0.75 + 0.3 * (abs((co.x * 9) % 1 - 0.5) < 0.42))
    prof = [(0, -0.02), (r, -0.035), (r, 0.0), (r * 0.94, 0.005), (r * 0.5, 0.03), (0, 0.04)]
    lathe(s, (0, 0, 0), prof, paint, "planks", n=22)
    S3.hoop(s, V((0, 0, -0.015)), r * 0.985, 0.045, 22, mulc(IRONC, 1.2), UP, 0.014, "metal_rust")
    lathe(s, (0, 0, 0.03), [(0.12, 0), (0.1, 0.03), (0.06, 0.075), (0, 0.09)], steel, "metal_rust", n=12)
    if broken:
        s.faces = [f for f in s.faces if not (sum(s.verts[i].x for i in f[0]) / len(f[0]) > r * 0.35 and sum(s.verts[i].y for i in f[0]) / len(f[0]) > -r * 0.2)]
    into(m, s, at, q @ rot(z=rng.uniform(-0.4, 0.4)))


def helmet(m, rng, at, look=0.0, tilt=0.0, s=1.0):
    h = M()
    lathe(h, (0, 0, 0), [(0.128, 0), (0.142, 0.012), (0.138, 0.1), (0.115, 0.19), (0.06, 0.255), (0, 0.285)], steel, "metal_rust", n=14)
    lathe(h, (0, 0, 0), [(0.0, 0.2), (0.1, 0.16), (0.128, 0)], lambda co, n: C("#15110f"), "detail", n=14)
    S3.hoop(h, V((0, 0, 0.035)), 0.143, 0.05, 14, mulc(IRONC, 1.1), UP, 0.012, "metal_rust")
    for a in (0, math.pi / 2):
        o = V((math.cos(a), math.sin(a), 0))
        tube(h, [o * q * 1.04 + UP * (z + 0.004) for q, z in ((0.139, 0.08), (0.115, 0.19), (0.06, 0.255), (0, 0.285), (-0.06, 0.255), (-0.115, 0.19), (-0.139, 0.08))], [0.012] * 7, "metal_rust", sides=4, colfn=lambda f, th, co: mulc(IRONC, 1.2))
    plate(h, [(-0.018, -0.145, 0.06), (0.018, -0.145, 0.06), (0.014, -0.15, -0.07), (-0.014, -0.15, -0.07)], (0, -1, 0), 0.006, "metal_rust", steel)
    into(m, h, at, rot(z=look) @ rot(x=tilt), s)


def standard(m, rng, top, w, ln, tint, pale="#b4a27c", torn=0.4, sway=0.12, device=True, side=(1, 0, 0)):
    """Torn field banner hanging from `top` (left corner): a sun over a bar."""
    tl, side = V(top), V(side).normalized()
    nn = V((side.y, -side.x, 0))
    cut = [rng.uniform(1 - torn, 1.0) for _ in range(6)]
    nu, nv = (18, 24) if device else (6, 8)
    grid = [[tl + side * w * i / nu - UP * ln * j / nv + nn * (math.sin(i * 6.6 / nu + j * 4 / nv) * sway * j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
    c, p = C(tint), C(pale)
    sd = V((rng.uniform(0, 50), 0, 0))

    def col(co, t):
        rel = co - tl
        u, v = rel.dot(side) / w - 0.5, -rel.z / ln
        k = 0.0
        if device:
            d = math.hypot(u * w, (v - 0.3) * ln)
            k = 1.0 if d < 0.2 * w or (0.66 < v < 0.74) else 0.0
        return mulc(mixc(mixc(c, p, k * 0.8), C("#4c4436"), 0.6 * smooth01(noise.noise(co * 2.4 + sd) * 1.6 + 0.4 * v)), 0.85 + 0.25 * noise.noise(co * 5))
    sheet(m, grid, "canvas", col, 1.0, outward=lambda q: nn, back=mulc(c, 0.4), skip=lambda i, j: (j + 1) / nv > cut[i * 6 // nu] - 0.02 * ((i * 7) % 4))


def thatched(m, rng, a, b, w, thick=0.14, tint="#b4a894", mossy=0.6):
    """One thatched roof slope from the ridge a to the eave b (middles), w wide, frayed at the eave."""
    a, b = V(a), V(b)
    d = (b - a)
    ln = d.length
    d.normalize()
    side = V((d.y, -d.x, 0))
    side = (side if side.length > 1e-3 else V((1, 0, 0))).normalized()
    n = side.cross(d).normalized()
    if n.z < 0:
        n = -n
    r3 = Matrix((side, d, n)).transposed()
    if r3.determinant() < 0:
        r3 = Matrix((-side, d, n)).transposed()
    seed = V((rng.uniform(0, 90), 0, 0))
    bm = _bm_box((w / 2, ln / 2, thick / 2), 0.05, 1)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.6], cuts=3, use_grid_fill=True)
    for q in bm.verts:
        q.co.z += noise.noise(q.co * 1.5 + seed) * 0.08
        if q.co.y > ln * 0.42:
            q.co.y += noise.noise(q.co * 4 + seed) * 0.16
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ r3.to_4x4(), verts=bm.verts)
    place(m, bm, "thatch", (0, 0, 0), (0, 0, 0), lambda co, nn: mixc(mulc(C(tint), 0.75 + 0.35 * noise.noise(co * 1.4 + seed)), C("#5c6e34"), mossy * smooth01(noise.noise(co * 0.9 + seed) * 1.6 + 0.35)), 1.2, None)
    for k in range(int(w * 9)):
        p = b + side * (rng.uniform(-0.5, 0.5) * w) - d * 0.1
        card(m, p, (d + rand_unit(rng) * 0.2).normalized(), side, rng.uniform(0.25, 0.45), 0.35, "grass_tall", mulc(C("#8c7a50"), rng.uniform(0.6, 1)), normal=n, segs=1, face=facing(n, rng))


def ladder(m, rng, a, b, w=0.5, n=8):
    a, b = V(a), V(b)
    s = (b - a).cross(UP).normalized() * w / 2
    for k in (-1, 1):
        log_between(m, rng, a + s * k, b + s * k, 0.038, sides=6)
    for k in range(n):
        p = a.lerp(b, (k + 0.6) / (n + 0.3))
        log_between(m, rng, p - s * 1.15, p + s * 1.15, 0.024, segs=1, sides=5)


# ================================================================ lore_*  the old people

def gen_lore_eye(rng, v):
    """Holed stone: a worked slab with a round window in it, the rim written over."""
    m = M()
    s = S.Sdf()
    s.box((0, 0, 1.0), (0.75, 0.14, 1.15), k=0.0, round=0.12)
    s.ell((0, 0, 1.75), (0.95, 0.24, 0.85), k=0.12)
    s.ell((0, 0, 1.75), (0.42, 1.0, 0.42), k=0.05, mode="-")
    carve(m, rng, s, 3200, rough=0.09, r3=rot(x=-0.05, y=0.04), vox=0.04)
    for k in range(7):
        a = math.pi * (k + 0.5) / 7
        p = V((math.cos(a) * 0.63, -3, 1.75 + math.sin(a) * 0.6))
        at, n = L.hit(m, p, (0, 1, 0))
        sign(m, rng, at + n * 0.01, (0, -1, 0), 0.22)
    for k, a in enumerate((0.3, 2.4, 3.5, 5.6)):
        rock(m, rng, (0.34, 0.28, 0.22), on(a, 0.95), 0.7, subdiv=2)
    for x in (-0.35, 0.0, 0.3):
        R.ball(m, V((x, -0.62, 0.05)), 0.07, C(rng.choice(["#8c3424", "#7c8434", "#a8946c"])), "detail", 0.8, 1)
    greens(m, rng, fern_spots(rng, 3, 0.9, 1.2))
    grass_foot(m, rng, fern_spots(rng, 6, 0.5, 1.0), 14, 0.2)
    return m


def gen_lore_dolmen(rng, v):
    """Stone table of the dead: three legs and a capstone; v2 has slipped off one of them."""
    m = M()
    legs = ((-0.8, -0.3, 1.45, 0.08), (0.85, -0.25, 1.5, -0.06), (0.0, 0.8, 1.4, 0.0))
    for k, (x, y, h, b) in enumerate(legs):
        if v and k == 1:
            rock(m, rng, (0.55, 0.36, 0.3), (1.35, -0.5, 0.05), 0.7)
            continue
        rock(m, rng, (0.42, 0.3, h * 0.62), (x, y, h * 0.42), 0.6, rot(y=b), cuts=7)
    tilt = rot(x=-0.04, y=0.03) if v == 0 else rot(x=-0.12, y=0.46)
    rock(m, rng, (2.3, 1.7, 0.42), (0.05, 0.1, 1.72) if v == 0 else (0.35, 0.05, 1.12), 0.8, tilt, 4, cuts=8)
    if v == 0:
        block(m, rng, (0, 0.1, 0.08), (0.62, 0.5, 0.14), 0.6)
        skull(m, rng, (-0.15, -0.05, 0.3), 0.95, V((0.1, -1, 0)).normalized())
        for x, y in ((0.3, -0.1), (0.42, 0.12)):
            candle(m, rng, (x, y, 0.21), 0.14)
        lathe(m, (-0.42, 0.22, 0.21), [(0, 0), (0.07, 0), (0.1, 0.09), (0.05, 0.17), (0.07, 0.2), (0, 0.17)], weathered(rng, "#8a5c40", 0), "detail", n=10)
    for x in (-0.75, 0.0, 0.75):
        z = 1.74 if v == 0 else 1.28 - x * 0.5
        mark(m, rng, x, [z, z + 0.08, z - 0.08, z + 0.16, z - 0.16, z - 0.3], 0.26)
    h = strike(m, (-0.6, 0.2, 5), (0, 0, -1))
    ivy(m, rng, h[0] + V((-0.35, -0.35, 0)), 0.35, 8)
    rubble(m, rng, 6, 0, -1.0, 1.6, 0.4, 0.18)
    greens(m, rng, [(-1.6, 0.3, 0), (1.7, 0.4, 0), (0.7, 1.4, 0)])
    grass_foot(m, rng, fern_spots(rng, 10, 1.2, 1.9), 22, 0.25)
    return m


def gen_lore_barrow(rng, v):
    """Burial mound with a stone doorway; the slab that closed it has been pushed aside."""
    m = M()
    blob(m, rng, (0, 1.6, 0), (3.0, 2.7, 1.75), turf(rng, 1.0), wob=0.1, power=0.8, door=lambda p: abs(p.x) < 0.72 and p.z < 1.0 and p.y < 0.2)
    for sx in (-1, 1):
        for j, y in enumerate((-1.15, -0.45)):
            rock(m, rng, (0.3, 0.42, 0.85), (sx * (0.72 + 0.12 * (1 - j)), y, 0.62), 0.5, rot(y=sx * -0.06))
        rock(m, rng, (0.5, 0.34, 0.45), (sx * 1.45, -1.0, 0.2), 0.7)
        rock(m, rng, (0.42, 0.3, 0.34), (sx * 2.1, -0.6, 0.12), 0.75)
    block(m, rng, (0, -1.05, 1.58), (1.3, 0.42, 0.25), 0.8)
    block(m, rng, (0, -0.3, 1.55), (1.1, 0.4, 0.22), 0.9)
    for x in (-0.7, 0, 0.7):
        sign(m, rng, (x, -1.485, 1.58), (0, -1, 0), 0.24)
    place(m, _bm_box((1.0, 0.04, 0.65), 0), "detail", (0, 0.1, 0.6), (0, 0, 0), C("#050505"))
    menhir(m, rng, (-1.15, -1.75, 0), 0.5, 0.14, 1.35, rot(x=0.2, y=-0.28, z=0.35), 0.6, 1, 0.34, 0.2)
    block(m, rng, (0, -1.5, 0.02), (0.75, 0.5, 0.09), 0.6)
    skull(m, rng, (0.45, -1.75, 0.18), 0.9, V((0.2, -1, 0)).normalized())
    candle(m, rng, (0.75, -1.55, 0.1), 0.16, 0.04)
    top = [h[0] for h in (strike(m, (rng.uniform(-2, 2), rng.uniform(0.2, 3.4), 6), (0, 0, -1)) for _ in range(34)) if h]
    tufts(m, rng, top, 0.42)
    greens(m, rng, [top[0] - UP * 0.05, top[1] - UP * 0.05, (-2.6, -0.3, 0), (2.7, 0.0, 0)])
    at = L.hit(m, (0.4, 1.9, 6), (0, 0, -1))[0]
    menhir(m, rng, at - UP * 0.1, 0.22, 0.16, 0.8, rot(y=0.12), 0.7, 1, 0.24)
    ivy(m, rng, (0.8, -1.3, 1.85), 0.5, 9)
    grass_foot(m, rng, fern_spots(rng, 10, 2.2, 3.0), 16, 0.3)
    return m


def gen_lore_spring(rng, v):
    """Springs of the old people: a wall with a stone beast's mouth over a basin (v1), a round font that overflows (v2)."""
    m = M()
    if v == 0:
        fieldwall(m, rng, (-1.5, 0.35, 0), (1.5, 0.35, 0), lambda x: 1.75 - 0.35 * abs(x - 1.5) ** 1.5, 0.3, 0.3, moss=0.7)
        s = S.Sdf()
        s.ell((0, 0, 0), (0.3, 0.26, 0.3))
        s.ell((0, -0.2, -0.08), (0.17, 0.22, 0.14), k=0.08)
        s.ell((0, -0.4, -0.12), (0.09, 0.14, 0.05), k=0.02, mode="-")
        s.ell((0.14, -0.22, 0.1), (0.07, 0.09, 0.05), k=0.03, mode="-", sym=True)
        s.cone((0.2, 0.0, 0.22), (0.3, 0.05, 0.42), 0.09, 0.03, k=0.05, sym=True)
        carve(m, rng, s, 1500, (0, -0.02, 1.05), k=1.15, vox=0.025, rough=0.02, paint=lambda co: max(math.exp(-((abs(co.x) - 0.14) / 0.06) ** 2 - ((co.z - 0.1) / 0.05) ** 2) * (co.y < -0.12), (co.y < -0.3) * math.exp(-((co.z + 0.12) / 0.05) ** 2)))
        for x in (-0.16, 0.16):
            R.ball(m, V((x, -0.23, 1.16)), 0.028, C("#9cf0e0"), "glow_cap", 1, 1)
        jet = [V((0, -0.4, 0.9)), V((0, -0.52, 0.82)), V((0, -0.58, 0.62)), V((0, -0.6, 0.42))]
        tube(m, jet, [0.035, 0.032, 0.028, 0.04], "gloss_water", sides=7, colfn=lambda f, th, co: C("#86b0b0"))
        for sx in (-1, 1):
            block(m, rng, (sx * 0.85, -0.62, 0.24), (0.14, 0.5, 0.26), 0.7)
        block(m, rng, (0, -1.1, 0.22), (0.99, 0.14, 0.24), 0.75)
        place(m, _bm_box((0.8, 0.45, 0.1), 0), "stone_block", (0, -0.58, 0.08), (0, 0, 0), C("#5c6660"))
        m.face([m.v(p) for p in ((-0.75, -1.0, 0.4), (0.75, -1.0, 0.4), (0.75, 0.1, 0.4), (-0.75, 0.1, 0.4))], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#24403f")] * 4, "gloss_water", [UP] * 4)
        for x in (-0.95, 0.95):
            sign(m, rng, (x, 0.02, 1.05), (0, -1, 0), 0.26)
        ivy(m, rng, (-0.8, 0.2, 1.7), 0.5, 9)
        ivy(m, rng, (1.1, 0.2, 1.45), 0.3, 6)
        S3.bucket(m, rng, (1.35, -0.85, 0), 0.15, 0.27)
    else:
        L.drum(m, rng, (0, 0, 0.1), 1.25, 0.24, 0.7)
        L.drum(m, rng, (0, 0, 0.42), 0.34, 0.5, 0.5, 0.28)
        lathe(m, (0, 0, 0.62), [(0.25, 0), (0.55, 0.1), (0.82, 0.3), (0.86, 0.4), (0.76, 0.41), (0.7, 0.33), (0, 0.22)], W.rock_colour(rng, 0.5, OLD), "stone_block", n=20, bump=0.03)
        water(m, (0, 0, 0.985), 0.74, "#2c5450")
        for k in range(6):
            a = k * math.tau / 6 + 0.26
            at, n = L.hit(m, on(a, 3, 0.84), -on(a, 1))
            sign(m, rng, at + n * 0.01, n, 0.2)
        a = -1.2
        tube(m, [on(a, 0.8, 1.0), on(a, 0.9, 0.96), on(a, 0.95, 0.7), on(a, 0.98, 0.24)], [0.05, 0.045, 0.035, 0.06], "gloss_water", sides=7, colfn=lambda f, th, co: C("#7ca6a4"))
        for k in range(9):
            b = k * math.tau / 9
            rock(m, rng, (0.24, 0.2, 0.15), on(b, 1.42), 0.8, subdiv=2)
        water(m, on(a, 1.15, 0.23), 0.3, "#24403f", 12, 0.7)
    greens(m, rng, [(-1.75, 0.0, 0), (1.8, 0.1, 0), (-1.5, -1.0, 0)])
    grass_foot(m, rng, fern_spots(rng, 10, 1.4, 1.8), 22, 0.2)
    return m


def gen_lore_stair(rng, v):
    """Stair to nowhere: a doorway at its head and nothing behind."""
    m = M()
    n = 8
    for k in range(n):
        y = -2.2 + k * 0.42
        z = 0.26 * (k + 1)
        for x, w in ((-0.5, 0.52), (0.52, 0.48)):
            if k == 5 and x > 0:
                continue
            block(m, rng, (x + rng.uniform(-0.03, 0.03), y, z - 0.14), (w, 0.28, 0.14), 0.5 + 0.2 * (k < 3))
        if k > 0:
            for x in (-0.62, 0.62):
                S3.stone(m, rng, (x, y + 0.06, (z - 0.28) / 2), (0.36, 0.2, (z - 0.28) / 2 + 0.02), 0, None, 0.5)
    top = 0.26 * n
    for sx in (-1, 1):
        for j in range(4):
            block(m, rng, (sx * 0.78, 1.2, top + 0.26 + j * 0.52), (0.24, 0.26, 0.255), 0.4)
        for j in range(7):
            S3.stone(m, rng, (sx * rng.uniform(0.35, 0.8), 1.22, 0.16 + j * 0.28), (0.42, 0.34, 0.135), 0, None, 0.5)
    block(m, rng, (0, 1.2, top + 2.25), (1.2, 0.3, 0.2), 0.7)
    for x in (-0.6, 0, 0.6):
        sign(m, rng, (x, 0.885, top + 2.25), (0, -1, 0), 0.22)
    place(m, _bm_box((1.0, 0.4, 0.06), 0.02), "stone_block", (0, 1.2, top - 0.02), (0, 0, 0), W.rock_colour(rng, 0.6, OLD))
    ivy(m, rng, (0.8, 1.0, top + 2.4), 0.4, 9)
    ivy(m, rng, (-0.9, 1.1, top), 0.3, 8)
    rubble(m, rng, 8, 1.5, 0.4, 0.4, 1.4, 0.24)
    rubble(m, rng, 5, -1.5, 0.2, 0.3, 1.2, 0.2)
    greens(m, rng, [(-1.4, -1.4, 0), (1.5, -1.2, 0), (0.3, -0.1, 1.28), (1.3, 1.9, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-1.2, 1.2) for y in (-2, -1, 0, 1)], 24, 0.25)
    return m


def gen_lore_hand(rng, v):
    """A hand of stone as tall as a man reaches out of the ground; a light lies in the palm."""
    m = M()
    s = S.Sdf()
    s.chain([(0, 0.1, -0.5), (0, 0.05, 0.2), (0, 0, 0.7)], [0.42, 0.36, 0.44], k=0.1)
    s.box((0, 0, 1.15), (0.46, 0.16, 0.42), k=0.16, round=0.14)
    tips = ((-0.46, 0.02, 1.5, -0.6, -0.1, 2.0, -0.6, -0.42, 2.25), (-0.17, 0.03, 1.6, -0.2, -0.06, 2.25, -0.2, -0.42, 2.58), (0.13, 0.03, 1.6, 0.16, -0.08, 2.2, 0.17, -0.45, 2.5), (0.42, 0.02, 1.48, 0.52, -0.1, 1.95, 0.54, -0.4, 2.14))
    for q in tips:
        s.chain([q[0:3], q[3:6], q[6:9]], [0.15, 0.135, 0.1], k=0.07)
    s.chain([(0.42, -0.02, 0.85), (0.8, -0.25, 1.15), (0.82, -0.5, 1.45)], [0.2, 0.16, 0.11], k=0.1)
    s.ell((0, -0.3, 1.2), (0.3, 0.2, 0.34), k=0.12, mode="-")
    carve(m, rng, s, 4200, (0, 0, 0.1), rot(x=0.12, z=0.1), 1.0, 0.035, 0.6, rough=0.07, paint=lambda co: 0.6 * math.exp(-((co.x / 0.3) ** 2 + ((co.z - 1.2) / 0.3) ** 2)) * (co.y < 0))
    R.ball(m, V((0.02, -0.44, 1.32)), 0.15, C("#9cf0e0"), "glow_cap", 1.0, 2)
    for k, a in enumerate((0.2, 1.3, 2.3, 3.4, 4.2, 5.2)):
        rock(m, rng, (0.36, 0.3, 0.25), on(a, 0.72, 0.0), 0.7, subdiv=2)
    ivy(m, rng, (-0.2, 0.2, 1.0), 0.3, 8)
    greens(m, rng, fern_spots(rng, 4, 1.1, 1.5))
    grass_foot(m, rng, fern_spots(rng, 8, 0.9, 1.4), 18, 0.2)
    return m


def gen_lore_sword(rng, v):
    """Sword of a giant, stone, driven into the ground."""
    m = M()
    s = M()
    n = 9
    for sg in (-1, 1):
        for sx in (-1, 1):
            grid = []
            for k in range(n + 1):
                z = k * 3.0 / n
                w = 0.36 * (1 + 0.03 * noise.noise(V((z * 2.2, sx * 3, 0)))) - (0.06 if (k, sx) in ((4, 1), (6, -1)) else 0)
                grid.append([V((0, sg * 0.15, z)), V((sx * w * 0.55, sg * 0.1, z)), V((sx * w, 0, z))])
            rc = W.rock_colour(rng, 0.45, "#a4aaac")
            sheet(s, grid, "granite", lambda co, t: rc(co, V((0, sg, 0.1))), 1.6, outward=lambda c, sg=sg: V((0, sg, 0)))
    block(s, rng, (0, 0, 3.12), (0.95, 0.22, 0.17), 0.6)
    for sx in (-1, 1):
        block(s, rng, (sx * 0.98, 0, 3.02), (0.15, 0.2, 0.22), 0.6)
    L.drum(s, rng, (0, 0, 3.65), 0.15, 0.9, 0.5, 0.13)
    R.lump(s, rng, V((0, 0, 4.2)), UP, 0.27, "granite", W.rock_colour(rng, 0.8, OLD), cuts=7)
    for k in range(4):
        sign(s, rng, (0, -0.16, 0.75 + k * 0.55), (0, -1, 0), 0.34)
    into(m, s, (0, 0, -0.25), rot(x=-0.1, y=0.16))
    for k in range(7):
        a = k * math.tau / 7
        rock(m, rng, (0.45, 0.34, 0.3), on(a, 0.75, 0.0), 0.65, rot(x=0.3 * math.sin(a), y=-0.3 * math.cos(a)))
    ivy(m, rng, (0.5, 0, 2.95), 0.5, 9)
    ivy(m, rng, (0.25, -0.05, 1.3), 0.2, 4)
    greens(m, rng, fern_spots(rng, 4, 1.1, 1.5))
    grass_foot(m, rng, fern_spots(rng, 8, 0.8, 1.4), 18, 0.25)
    return m


def gen_lore_serpent(rng, v):
    """A stone serpent swims through the ground: head raised, two arches of its back, the tip of the tail."""
    m = M()
    rc = W.rock_colour(rng, 0.55, "#a2aaa4")

    def scales(f, th, co):
        c = rc(co, (V((co.x - round(co.x), 0, 0.5))).normalized())
        return mulc(c, 0.72 + 0.4 * abs(math.sin(th * 6 + co.x * 9)) * abs(math.sin(co.x * 9 - th * 2)))

    def arch(x0, x1, h, r0, r1):
        n = 14
        pts = [V((x0 + (x1 - x0) * k / n, 0.25 * math.sin(k * 0.5 + x0), -0.35 + (h + 0.35) * math.sin(math.pi * k / n) ** 0.75)) for k in range(n + 1)]
        tube(m, pts, taper(n + 1, r0, r1), "granite", sides=14, colfn=scales, rfn=lambda i, th: 1 + 0.07 * math.sin(th * 8 + i * 1.9))
        for k in range(2, n - 1):
            p = pts[k]
            up = (pts[k + 1] - pts[k - 1]).cross(V((0, 1, 0))).normalized()
            up = up if up.z > 0 else -up
            r = r0 + (r1 - r0) * k / n
            lathe(m, p + up * r * 0.85, [(r * 0.28, 0), (r * 0.16, r * 0.3), (0, r * 0.62)], rc, "granite", n=5, axis=(up + V((0.4, 0, 0))).normalized())
    arch(-1.15, 1.1, 1.35, 0.4, 0.36)
    arch(1.75, 3.2, 0.8, 0.31, 0.24)
    tube(m, [V((3.65, 0.2, -0.3)), V((3.8, 0.2, 0.2)), V((4.0, 0.15, 0.6)), V((3.95, 0.1, 0.95))], [0.2, 0.16, 0.1, 0.02], "granite", sides=10, colfn=scales)
    neck = [V((-1.75, 0, -0.35)), V((-1.95, 0, 0.5)), V((-2.15, -0.05, 1.15)), V((-2.2, -0.1, 1.7)), V((-2.1, -0.3, 2.05))]
    tube(m, neck, [0.44, 0.4, 0.36, 0.33, 0.32], "granite", sides=14, colfn=scales, rfn=lambda i, th: 1 + 0.06 * math.sin(th * 8 + i * 1.9))
    s = S.Sdf()
    s.ell((0, 0, 0), (0.36, 0.42, 0.28))
    s.ell((0, -0.45, -0.03), (0.23, 0.42, 0.15), k=0.12)
    s.ell((0, -0.5, -0.2), (0.2, 0.36, 0.07), k=0.04)
    s.ell((0, -0.62, -0.115), (0.3, 0.42, 0.03), k=0.03, mode="-")
    s.cone((0.2, 0.05, 0.2), (0.3, 0.45, 0.42), 0.11, 0.02, k=0.05, sym=True)
    s.ell((0.23, -0.22, 0.1), (0.08, 0.09, 0.06), k=0.03, mode="-", sym=True)
    carve(m, rng, s, 2200, (-2.06, -0.5, 2.15), rot(x=0.22, z=0.15), 1.1, 0.03, 0.4, "#a2aaa4", 0.03)
    for sx in (-1, 1):
        R.ball(m, V((-2.06, -0.5, 2.15)) + rot(x=0.22, z=0.15) @ V((sx * 0.245, -0.25, 0.12)), 0.06, C("#9cf0e0"), "glow_cap", 1, 1)
    for x in (-1.85, -1.0, 1.0, 1.8, 3.1, 3.8):
        for k in range(2):
            rock(m, rng, (0.3, 0.24, 0.18), (x + rng.uniform(-0.2, 0.2), (-1) ** k * 0.45, 0), 0.7, subdiv=2)
    at, n = L.hit(m, (0, -3, 1.0), (0, 1, 0))
    sign(m, rng, at, n, 0.34)
    ivy(m, rng, (0.2, 0, 1.65), 0.4, 8)
    greens(m, rng, [(-1.4, 0.6, 0), (1.4, 0.5, 0), (2.5, -0.5, 0), (-2.5, 0.5, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-2, -1, 1, 2, 3, 4) for y in (-0.4, 0.4)], 24, 0.25)
    return m


def gen_lore_moon(rng, v):
    """A disc of stone stood on edge in a cradle, a crescent of light cut in its face."""
    m = M()
    s = M()
    lathe(s, (0, 0, 0), [(0, -0.2), (1.2, -0.2), (1.27, -0.12), (1.27, 0.12), (1.2, 0.2), (1.06, 0.2), (1.03, 0.14), (0, 0.14)], W.rock_colour(rng, 0.45, OLD), "stone_block", n=34, axis=V((0, -1, 0)), bump=0.02)
    n = 18
    k0 = []
    for k in range(n + 1):
        a = -0.9 + (math.pi + 1.8) * k / n
        w = 0.24 * math.sin(math.pi * k / n)
        o = V((math.cos(a), 0, math.sin(a)))
        k0.append((o * 0.78 - V((0, 0.165, 0)), o * (0.78 - w) - V((0, 0.165, 0)) + V((0, 0, 0.0))))
    for (a0, b0), (a1, b1) in zip(k0, k0[1:]):
        q = [a0, a1, b1, b0]
        if (q[1] - q[0]).cross(q[2] - q[0]).dot(V((0, -1, 0))) < 0:
            q = q[::-1]
        s.face([s.v(p) for p in q], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#58d8c4")] * 4, "glow_rune", [V((0, -1, 0))] * 4)
    for k in range(5):
        a = -1.9 + k * 0.16 + (0.2 if k > 1 else 0)
        sign(s, rng, V((-0.28 + k * 0.14, -0.175, -0.42 - 0.08 * math.sin(k * 0.8))), (0, -1, 0), 0.15)
    into(m, s, (0, 0, 1.45), rot(y=0.22))
    for sx in (-1, 1):
        rock(m, rng, (0.5, 0.48, 0.42), (sx * 0.85, 0, 0.12), 0.6)
        rock(m, rng, (0.3, 0.3, 0.24), (sx * 1.25, -0.4, 0), 0.7)
    block(m, rng, (0, -0.75, 0.06), (0.7, 0.36, 0.12), 0.6)
    for x in (-0.4, 0.42):
        candle(m, rng, (x, -0.8, 0.17), 0.16, 0.04)
    ivy(m, rng, (0.6, 0, 2.5), 0.3, 7)
    greens(m, rng, [(-1.6, 0.2, 0), (1.6, 0.3, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 1.0, 1.5), 18, 0.2)
    return m


def gen_lore_bowl(rng, v):
    """Offering boulder: hollows worn into its top hold rain, and something glows in them."""
    m = M()
    rock(m, rng, (1.5, 1.1, 0.75), (0, 0, 0.16), 0.7, ID, 4, cuts=7)
    for x, y, r in ((-0.35, -0.12, 0.32), (0.42, 0.12, 0.24), (0.3, -0.42, 0.14), (-0.75, 0.25, 0.13)):
        at, n = L.hit(m, (x, y, 4), (0, 0, -1))
        rc = W.rock_colour(rng, 0.3, "#a4aaac")
        lathe(m, at - UP * 0.04, [(r * 1.3, -0.05), (r * 1.2, 0.05), (r * 1.0, 0.07), (r * 0.85, 0.02)], rc, "granite", n=16, bump=0.1, seed=x)
        lathe(m, at - UP * 0.04, [(r * 0.86, 0.03), (0, 0.032)], lambda co, nn: C("#48a89c"), "glow_ancient", n=16)
    for x in (-0.5, 0.05, 0.55):
        mark(m, rng, x, (0.36, 0.3, 0.42), 0.26)
    for k in range(6):
        a = k * 1.05
        rock(m, rng, (0.22, 0.18, 0.14), on(a, 1.45), 0.8, subdiv=2)
    S3.herb_bundle(m, rng, (0.95, -0.35, 0.65), 0.26)
    greens(m, rng, fern_spots(rng, 4, 1.4, 1.7))
    grass_foot(m, rng, fern_spots(rng, 8, 1.2, 1.6), 18, 0.2)
    return m


def gen_lore_beast(rng, v):
    """Stone beasts on plinths that watch the paths: an owl (v1), a sitting bear (v2)."""
    m = M()
    block(m, rng, (0, 0, 0.2), (0.75, 0.65, 0.3), 0.6)
    block(m, rng, (0, 0, 0.58), (0.58, 0.5, 0.12), 0.5)
    s = S.Sdf()
    if v == 0:
        s.chain([(0, 0.05, 0.1), (0, 0.02, 0.6), (0, 0, 1.05)], [0.4, 0.44, 0.36], k=0.12)
        s.ell((0, -0.04, 1.35), (0.4, 0.34, 0.32), k=0.1)
        s.cone((0.26, 0.0, 1.55), (0.34, 0.02, 1.85), 0.12, 0.02, k=0.06, sym=True)
        s.ell((0.17, -0.36, 1.38), (0.16, 0.07, 0.16), k=0.03, sym=True)
        s.ell((0.17, -0.44, 1.38), (0.085, 0.06, 0.085), k=0.02, mode="-", sym=True)
        s.cone((0, -0.36, 1.33), (0, -0.48, 1.16), 0.07, 0.015, k=0.03)
        s.chain([(0.4, 0.02, 1.0), (0.46, 0.04, 0.6), (0.3, 0.2, 0.08)], [0.1, 0.16, 0.08], k=0.04, sym=True)
        for x in (0.12, 0.24):
            s.ell((x, -0.4, 0.06), (0.055, 0.14, 0.07), k=0.02, sym=True)
        s.disp(lambda P: 0.018 * S.np.sin(P[..., 2] * 34 + 3 * S.np.abs(S.np.sin(S.np.arctan2(P[..., 0], -P[..., 1]) * 7))) * (P[..., 2] < 1.05))
        eyes = (0.17, -0.46, 1.38, 0.05)
    else:
        s.chain([(0, 0.15, 0.25), (0, 0.1, 0.7), (0, 0.0, 1.1)], [0.5, 0.47, 0.36], k=0.15)
        s.ell((0, -0.14, 1.5), (0.31, 0.32, 0.28), k=0.1)
        s.ell((0, -0.44, 1.42), (0.14, 0.2, 0.12), k=0.06)
        s.ell((0, -0.63, 1.47), (0.06, 0.04, 0.04), k=0.015)
        s.ell((0.24, -0.06, 1.74), (0.1, 0.06, 0.1), k=0.03, sym=True)
        s.chain([(0.36, -0.05, 1.05), (0.42, -0.26, 0.65), (0.36, -0.42, 0.14)], [0.17, 0.15, 0.13], k=0.07, sym=True)
        s.chain([(0.36, 0.1, 0.3), (0.52, -0.2, 0.24), (0.5, -0.42, 0.1)], [0.26, 0.2, 0.12], k=0.08, sym=True)
        s.ell((0.14, -0.4, 1.56), (0.05, 0.05, 0.04), k=0.02, mode="-", sym=True)
        s.ell((0, -0.6, 1.36), (0.1, 0.12, 0.012), k=0.01, mode="-")
        eyes = (0.14, -0.4, 1.565, 0.03)
    carve(m, rng, s, 4200, (0, 0, 0.68), ID, 1.0, 0.028, 0.6, rough=0.04, paint=lambda co: 0.9 * math.exp(-((abs(co.x) - eyes[0]) ** 2 + (co.z - eyes[2]) ** 2) / 0.006) * (co.y < -0.2))
    for sx in (-1, 1):
        R.ball(m, V((sx * eyes[0], eyes[1], 0.68 + eyes[2])), eyes[3], C("#9cf0e0"), "glow_cap", 1, 1)
    for x in (-0.36, 0, 0.36):
        sign(m, rng, (x, -0.665, 0.24), (0, -1, 0), 0.24)
    rubble(m, rng, 5, 0.5, -0.9, 0.7, 0.2, 0.15)
    ivy(m, rng, (-0.4, 0.1, 1.5), 0.2, 7)
    greens(m, rng, fern_spots(rng, 3, 0.95, 1.2))
    grass_foot(m, rng, fern_spots(rng, 7, 0.8, 1.1), 16, 0.2)
    return m


def gen_lore_bell(rng, v):
    """Great bell in a timber frame; nobody is left to ring it."""
    m = M()
    for sx in (-1, 1):
        for y in (-0.75, 0.75):
            beam(m, rng, (sx * 1.35, y, -0.1), (sx * 1.15, y * 0.15, 2.9), 0.2, 0.2, V((sx, 0, 0)), GREYWOOD)
        beam(m, rng, (sx * 1.34, -0.95, 0.1), (sx * 1.34, 0.95, 0.1), 0.24, 0.2, UP, GREYWOOD)
        beam(m, rng, (sx * 1.25, -0.5, 1.15), (sx * 1.25, 0.5, 1.15), 0.14, 0.14, UP, GREYWOOD)
        beam(m, rng, (sx * 1.18, 0, 2.3), (sx * 0.55, 0, 2.85), 0.12, 0.12, V((0, 1, 0)), GREYWOOD)
    beam(m, rng, (-1.55, 0, 2.95), (1.55, 0, 2.95), 0.24, 0.24, UP, "#8c8070")
    for sy in (-1, 1):
        for i in range(8):
            x = -1.6 + (i + 0.5) * 0.4
            if i == 5 and sy < 0:
                continue
            place(m, _bm_box((0.19, 0.46, 0.022), 0.006, 1, 0.01, rng), "planks", (x, sy * 0.36, 3.2), (-sy * 0.72, 0, 0), weathered(rng, "#8e8476", 0.8), 0.9)
    bronze = lambda co, n: mixc(mulc(C("#8c6c3a"), 0.7 + 0.4 * max(0, n.z)), C("#4c7c68"), 0.8 * smooth01(noise.noise(co * 2.6) * 1.8 + 0.35))  # noqa: E731
    prof = [(0.72, 0.0), (0.76, 0.03), (0.7, 0.16), (0.58, 0.4), (0.5, 0.72), (0.46, 0.95), (0.36, 1.08), (0.12, 1.14), (0, 1.15)]
    lathe(m, (0, 0, 1.42), prof, bronze, "metal_copper", n=26)
    lathe(m, (0, 0, 1.42), [(0, 1.0), (0.42, 0.85), (0.6, 0.3), (0.72, 0.0)], lambda co, n: C("#14120e"), "detail", n=26)
    for z, r in ((0.2, 0.69), (0.86, 0.49)):
        S3.hoop(m, V((0, 0, 1.42 + z)), r, 0.05, 26, C("#6c5430"), UP, 0.014, "metal_copper")
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * 0.35
        o = on(a, 1)
        at, n = L.hit(m, o * 3 + UP * 1.95, -o)
        if abs(a + math.pi / 2) < 1.2:
            sign(m, rng, at + n * 0.005, n, 0.2)
    tube(m, [V((0, 0, 2.3)), V((0.04, 0, 1.5)), V((0.05, 0, 1.28))], [0.02, 0.03, 0.075], "metal_rust", sides=7, colfn=lambda f, th, co: IRONC, cap1="flat", cap_mat="metal_rust")
    rope(m, (0.05, 0, 1.3), (0.2, -0.1, 0.35), 0.016, 0.0)
    rope(m, (-0.12, 0, 2.55), (-0.12, 0, 2.86), 0.05, 0)
    rope(m, (0.12, 0, 2.55), (0.12, 0, 2.86), 0.05, 0)
    log_between(m, rng, (-1.1, -1.15, 0.12), (0.7, -1.3, 0.12), 0.11, sides=8)
    ivy(m, rng, (-1.2, 0, 3.0), 0.3, 9)
    greens(m, rng, [(-1.6, 0.6, 0), (1.7, -0.4, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-1.35, 1.35) for y in (-0.8, 0, 0.8)], 18, 0.25)
    return m


def gen_lore_lantern(rng, v):
    """Stone lamp of the old people, teal light in its cage."""
    m = M()
    L.drum(m, rng, (0, 0, 0.08), 0.44, 0.2, 0.7, sides=8)
    L.drum(m, rng, (0, 0, 0.62), 0.16, 0.95, 0.5, 0.13, sides=8)
    L.drum(m, rng, (0, 0, 1.14), 0.3, 0.14, 0.4, 0.36, sides=8)
    for k in range(4):
        a = k * math.tau / 4 + math.pi / 4
        block(m, rng, on(a, 0.27, 1.43), (0.055, 0.055, 0.24), 0.2, a)
    R.ball(m, V((0, 0, 1.42)), 0.14, C("#9cf0e0"), "glow_cap", 1.2, 2)
    lathe(m, (0, 0, 1.64), [(0, 0), (0.5, 0.0), (0.54, 0.05), (0.34, 0.19), (0.12, 0.3), (0.09, 0.36), (0.13, 0.43), (0, 0.5)], W.rock_colour(rng, 0.85, OLD), "stone_block", n=8, bump=0.05)
    for k in range(3):
        sign(m, rng, (0, -0.155, 0.38 + k * 0.23), (0, -1, 0), 0.15)
    for k in range(5):
        rock(m, rng, (0.18, 0.15, 0.12), on(k * 1.25, 0.52), 0.7, subdiv=2)
    greens(m, rng, [(0.5, 0.35, 0)])
    grass_foot(m, rng, fern_spots(rng, 5, 0.4, 0.6), 10, 0.15)
    return m


def gen_lore_crystal(rng, v):
    """Crystals as tall as a man broke out of the rock."""
    m = M()
    rock(m, rng, (1.25, 0.95, 0.5), (0, 0.15, 0.12), 0.45, ID, 4)
    for x, y, dx, dy, ln, r in ((0, 0.1, 0.05, -0.05, 2.5, 0.3), (0.5, 0.0, 0.5, -0.15, 1.7, 0.21), (-0.5, 0.1, -0.45, 0.0, 1.9, 0.23), (0.2, -0.45, 0.15, -0.55, 1.1, 0.15), (-0.3, -0.4, -0.35, -0.6, 0.85, 0.13), (0.15, 0.55, 0.2, 0.6, 1.4, 0.18), (0.95, -0.3, 0.8, -0.5, 0.7, 0.1), (-0.95, -0.2, -0.8, -0.3, 0.75, 0.11)):
        L.shard(m, rng, (x, y, 0.2), (dx, dy, 1), ln, r, rng.choice(["#1a8674", "#22717c", "#1c7c5c"]))
    for k in range(9):
        a = rng.uniform(0, math.tau)
        p = on(a, rng.uniform(1.1, 1.8), 0.02)
        L.shard(m, rng, p, (math.cos(a), math.sin(a), rng.uniform(0.4, 1.5)), rng.uniform(0.2, 0.45), rng.uniform(0.04, 0.07))
    for k in range(5):
        rock(m, rng, (0.35, 0.28, 0.24), on(k * 1.3 + 0.4, 1.25), 0.6, subdiv=2)
    greens(m, rng, fern_spots(rng, 3, 1.5, 1.8))
    grass_foot(m, rng, fern_spots(rng, 8, 1.2, 1.8), 16, 0.2)
    return m


# ================================================================ folk_*  what people built

def gen_folk_mill(rng, v):
    """The wheel and the broken wall of a water mill whose stream ran dry."""
    m = M()
    fieldwall(m, rng, (-2.6, 0.75, 0), (2.6, 0.75, 0), ragged(rng, 1.6, 3.0), 0.28, 0.32, lambda x, z: 4.0 < x < 4.75 and 1.1 < z < 1.9)
    fieldwall(m, rng, (-2.5, 0.8, 0), (-2.5, 2.6, 0), ragged(rng, 0.6, 1.9), 0.25, 0.32)
    fieldwall(m, rng, (2.5, 0.8, 0), (2.5, 2.2, 0), ragged(rng, 0.4, 1.4), 0.25, 0.32)
    c = V((-0.5, -0.15, 1.5))
    r0, r1, hw = 1.2, 1.62, 0.34
    n = 16
    for sy in (-1, 1):
        for k in range(n):
            a, b = k * math.tau / n, (k + 1.02) * math.tau / n
            if sy < 0 and k in (2, 3):
                continue
            P = lambda t, r: c + V((math.cos(t) * r, sy * hw, math.sin(t) * r))  # noqa: E731
            beam(m, rng, P(a, r1 - 0.1), P(b, r1 - 0.1), 0.2, 0.05, V((0, sy, 0)), GREYWOOD, ends=False, bevel=0.005)
        for k in range(4):
            a = k * math.pi / 4 + 0.2
            o = V((math.cos(a), 0, math.sin(a)))
            beam(m, rng, c - o * (r1 - 0.08) + V((0, sy * (hw - 0.02), 0)), c + o * (r1 - 0.08) + V((0, sy * (hw - 0.02), 0)), 0.1, 0.07, V((0, sy, 0)), "#8c8070")
    for k in range(n):
        if k in (2, 9):
            continue
        a = (k + 0.5) * math.tau / n
        o, t = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        p = c + o * (r0 + r1) / 2
        beam(m, rng, p - V((0, hw, 0)), p + V((0, hw, 0)), r1 - r0, 0.035, t, "#8a7e6c", ends=False, bevel=0.005)
    log_between(m, rng, c - V((0, 0.8, 0)), c + V((0, 1.0, 0)), 0.14, "bark_dead", log_col(rng, GREYWOOD, 0.2), 2, 0, sides=10)
    for j in range(5):
        S3.stone(m, rng, (c.x, -0.95, 0.14 + j * 0.27), (0.42 - 0.03 * j, 0.26, 0.135), 0, None, 0.6)
    for a, b in (((0.6, 0.9, 2.5), (2.9, -0.6, 0.1)), ((1.4, 1.4, 1.8), (2.1, -1.1, 0.1))):
        log_between(m, rng, a, b, 0.1, "bark_dead", log_col(rng, GREYWOOD, 0.5), 4, 0.04, ("flat", "broken"), 7)
    s = M()
    lathe(s, (0, 0, 0), [(0.1, 0), (0.55, 0), (0.58, 0.04), (0.58, 0.16), (0.55, 0.2), (0.1, 0.2), (0.1, 0)], W.rock_colour(rng, 0.4, OLD), "stone_block", n=22)
    into(m, s, (1.5, -0.7, 0.5), rot(x=1.2, z=0.5))
    rubble(m, rng, 10, 1.6, -0.4, 1.0, 0.8, 0.22)
    rubble(m, rng, 6, -2.2, -0.5, 0.5, 0.8, 0.2)
    ivy(m, rng, (1.2, 0.6, 2.2), 0.5, 9)
    ivy(m, rng, (-2.2, 0.6, 2.4), 0.3, 7)
    greens(m, rng, [(-2.2, -1.0, 0), (0.7, -1.2, 0), (2.8, 0.5, 0), (0.2, 1.8, 0), (-1.3, 2.2, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-2.6, -1, 0.5, 2.6) for y in (-1, 0.4, 1.4)], 30, 0.4)
    return m


def gen_folk_cellar(rng, v):
    """Root cellar dug into a bank: turf above, a plank door left open on the dark."""
    m = M()
    blob(m, rng, (0, 1.2, 0), (2.5, 2.2, 1.85), turf(rng, 1.0), wob=0.08, power=0.75, door=lambda p: abs(p.x) < 0.7 and p.z < 1.1 and p.y < 0.1)
    for sx in (-1, 1):
        fieldwall(m, rng, (sx * 0.62, -0.95, 0), (sx * 2.1, -0.7, 0), lambda x: 1.65 - x * 0.75, 0.22, 0.26, moss=0.6)
        beam(m, rng, (sx * 0.56, -1.02, 0), (sx * 0.56, -1.02, 1.55), 0.18, 0.26, V((0, -1, 0)), GREYWOOD)
    beam(m, rng, (-0.9, -1.04, 1.64), (0.9, -1.04, 1.64), 0.28, 0.2, UP, GREYWOOD)
    place(m, _bm_box((1.0, 0.03, 0.68), 0), "detail", (0, 0.1, 0.65), (0, 0, 0), C("#070605"))
    for k in range(3):
        block(m, rng, (0, -1.0 + k * 0.0 - 0.28 * k, 0.1 - 0.05 * k), (0.5, 0.18, 0.08), 0.5)
    s = M()
    for k in range(4):
        beam(s, rng, (0.13 + k * 0.25, 0, 0.04), (0.13 + k * 0.25, 0, 1.5), 0.24, 0.045, V((0, -1, 0)), "#93877a")
    for z in (0.35, 1.2):
        beam(s, rng, (0.02, -0.04, z), (1.0, -0.04, z), 0.11, 0.035, V((0, -1, 0)), "#7c7064")
        tube(s, [V((0.0, -0.07, z)), V((0.6, -0.07, z))], [0.018] * 2, "metal_rust", sides=4, colfn=lambda f, th, co: RUST)
    into(m, s, (0.48, -1.16, 0), rot(z=-0.9))
    barrel(m, rng, (-1.15, -1.5, 0), 0.28, 0.75)
    crate(m, rng, (-1.75, -1.25, 0), 0.26, 0.3, False)
    for k in range(9):
        R.ball(m, V((-1.75 + rng.uniform(-0.16, 0.16), -1.25 + rng.uniform(-0.16, 0.16), 0.46)), 0.065, C(rng.choice(["#8c3424", "#8c6c3c", "#7c8434"])), "detail", 0.9, 1)
    lantern(m, rng, (-0.56, -1.3, 1.38), 0.8)
    rope(m, (-0.56, -1.14, 1.62), (-0.56, -1.3, 1.55), 0.008, 0)
    tube(m, [V((0.5, 1.6, 1.7)), V((0.5, 1.6, 2.4))], [0.13, 0.11], "stone_block", sides=9, colfn=lambda f, th, co: C("#8c8c88"), cap1="flat", cap_mat="detail")
    top = [h[0] for h in (strike(m, (rng.uniform(-1.8, 1.8), rng.uniform(-0.3, 2.8), 6), (0, 0, -1)) for _ in range(34)) if h]
    tufts(m, rng, top, 0.42)
    greens(m, rng, [top[0] - UP * 0.05, (-2.3, -0.4, 0), (2.3, -0.5, 0)])
    ivy(m, rng, (0.9, -0.9, 1.55), 0.4, 7)
    grass_foot(m, rng, fern_spots(rng, 10, 1.9, 2.6), 16, 0.3)
    return m


def gen_folk_oven(rng, v):
    """Domed bread oven of clay and stone under a little roof."""
    m = M()
    fieldwall(m, rng, (-0.85, -0.6, 0), (0.85, -0.6, 0), lambda x: 0.8, 0.2, 0.26, lambda x, z: abs(x - 0.85) < 0.4 and z < 0.55)
    for a, b in (((0.85, -0.6, 0), (0.85, 0.75, 0)), ((0.85, 0.75, 0), (-0.85, 0.75, 0)), ((-0.85, 0.75, 0), (-0.85, -0.6, 0))):
        fieldwall(m, rng, a, b, lambda x: 0.8, 0.2, 0.26)
    place(m, _bm_box((1.0, 0.85, 0.06), 0.02), "stone_block", (0, 0.05, 0.82), (0, 0, 0), W.rock_colour(rng, 0.3, OLD))
    soot = lambda co: math.exp(-((co.x / 0.34) ** 2 + ((co.z - 1.2) / 0.36) ** 2)) * (co.y < -0.3)  # noqa: E731
    blob(m, rng, (0, 0.1, 0.86), (0.82, 0.78, 0.78), lambda co, n: mulc(mixc(C("#74604c"), C("#1a1512"), 0.9 * soot(co)), 0.8 + 0.4 * noise.noise(co * 5)), wob=0.06, power=0.85, floor=0.0)
    for k in range(7):
        a = math.pi * (k + 0.5) / 7
        S3.stone(m, rng, (math.cos(a) * 0.36, -0.68, 0.9 + math.sin(a) * 0.4), (0.09, 0.13, 0.08), 0, C("#8c7c70"), 0.0)
    place(m, _bm_box((0.28, 0.02, 0.2), 0.0), "detail", (0, -0.71, 1.06), (0, 0, 0), C("#0c0806"))
    S3.coals(m, rng, (0, -0.72, 0.9), (0.2, 0.08, 0.07), 12, 0.045, 0.8)
    for x in (-1.15, 1.15):
        stake(m, rng, (x, -0.75, -0.2), (x, -0.75, 2.35), 0.065, 0.2, False)
        stake(m, rng, (x, 0.95, -0.2), (x, 0.95, 1.95), 0.065, 0.2, False)
    log_between(m, rng, (-1.35, -0.75, 2.35), (1.35, -0.75, 2.35), 0.06, sides=7)
    log_between(m, rng, (-1.35, 0.95, 1.95), (1.35, 0.95, 1.95), 0.06, sides=7)
    thatched(m, rng, (0, 1.3, 1.95), (0, -1.15, 2.62), 2.9)
    beam(m, rng, (1.45, -0.9, 0.03), (1.15, -0.65, 1.9), 0.06, 0.03, V((0, -1, 0)), "#a89878")
    beam(m, rng, (1.17, -0.67, 1.75), (1.1, -0.62, 2.1), 0.28, 0.025, V((0, -1, 0)), "#a89878")
    for k in range(8):
        billet(m, rng, (-0.15 + (k % 3) * 0.16, -0.5, 0.0 + 0.14 * (k // 3)), rng.uniform(-0.1, 0.1), 0.09, 0.4)
    beam(m, rng, (-1.9, -0.9, 0.5), (-1.9, 0.4, 0.5), 0.42, 0.05, UP, "#a89a86")
    for y in (-0.75, 0.25):
        tube(m, [V((-1.9, y, -0.05)), V((-1.9, y, 0.48))], [0.14, 0.13], "bark_oak", sides=9, colfn=lambda f, th, co: C("#a89c8c"))
    for y in (-0.6, -0.25, 0.1):
        R.ball(m, V((-1.9, y, 0.56)), 0.13, C("#a8703a"), "detail", 0.6, 2, C("#c89858"))
    greens(m, rng, [(1.6, 0.6, 0), (-1.5, 1.0, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 1.2, 1.7), 16, 0.25)
    return m


def gen_folk_smoker(rng, v):
    """Smokehouse: a tall narrow hut of boards, fish and hams inside the open door."""
    m = M()
    w, h = 0.85, 2.3
    for a in range(4):
        q = rot(z=a * math.pi / 2)
        log_between(m, rng, q @ V((-w, -w, -0.15)), q @ V((-w, -w, h)), 0.075, sides=7)
        if a == 0:
            continue
        for i in range(6):
            x = -w + (i + 0.5) * 2 * w / 6
            beam(m, rng, q @ V((x, -w, 0.05)), q @ V((x, -w, h - rng.uniform(0, 0.06))), 2 * w / 6 * 0.96, 0.035, q @ V((0, -1, 0)), "#746658", bevel=0.005)
    for i in (0, 5):
        x = -w + (i + 0.5) * 2 * w / 6
        beam(m, rng, (x, -w, 0.05), (x, -w, h), 0.27, 0.035, V((0, -1, 0)), "#746658", bevel=0.005)
    beam(m, rng, (-w, -w, 2.05), (w, -w, 2.05), 0.42, 0.035, V((0, -1, 0)), "#746658")
    place(m, _bm_box((w * 0.95, 0.01, h / 2), 0), "detail", (0, w * 0.9, h / 2), (0, 0, 0), C("#15100d"))
    for sx in (-1, 1):
        for k in range(7):
            y = -1.15 + k * 0.385
            a, b = V((0, y, 3.15)), V((sx * 1.2, y, 2.2))
            beam(m, rng, a, b, 0.37, 0.03, V((sx * 0.6, 0, 0.8)), "#7c7264", bevel=0.005, ends=False)
    s = M()
    for k in range(4):
        beam(s, rng, (0.13 + k * 0.26, 0, 0.1), (0.13 + k * 0.26, 0, 1.8), 0.25, 0.04, V((0, -1, 0)), "#8a7c6c")
    for z in (0.4, 1.5):
        beam(s, rng, (0.02, -0.04, z), (1.04, -0.04, z), 0.1, 0.03, V((0, -1, 0)), "#6c6054")
    into(m, s, (0.55, -0.9, 0), rot(z=-1.0))
    for z, y in ((1.75, -0.35), (1.75, 0.15)):
        log_between(m, rng, (-w, y, z), (w, y, z), 0.025, segs=1, sides=5)
        for k in range(5):
            x = -0.5 + k * 0.24
            lathe(m, (x, y, z), [(0, 0), (0.05, 0.02), (0.02, 0.07), (0.07, 0.18), (0.075, 0.3), (0.03, 0.42), (0, 0.45)], lambda co, n: mulc(C("#8c5428"), 0.6 + 0.4 * noise.noise(co * 16)), "detail", n=8, axis=V((0, 0, -1)))
    S3.coals(m, rng, (0, 0, 0.02), (0.45, 0.4, 0.12), 22, 0.07, 0.4)
    for k in range(9):
        billet(m, rng, (-1.5 + (k % 3) * 0.02, -0.5 + (k % 3) * 0.28, 0.14 * (k // 3)), math.pi / 2, 0.12, 0.45)
    barrel(m, rng, (1.35, 0.4, 0), 0.26, 0.7)
    greens(m, rng, [(-1.3, 0.9, 0), (1.3, 1.1, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 1.1, 1.5), 16, 0.25)
    return m


def gen_folk_chapel(rng, v):
    """Forest chapel without a roof: a gable with a pointed window, an altar, two benches."""
    m = M()
    w, d = 3.8, 4.6

    def pointed(x, z, cx, hw, z0, z1):
        dx = abs(x - cx)
        return dx < hw and z0 < z < z1 + (1 - (dx / hw) ** 1.5) * hw * 1.7
    gable = lambda x: 2.4 + 1.9 * (1 - abs(x - w / 2) / (w / 2)) - 0.5 * (x > w * 0.72)  # noqa: E731
    fieldwall(m, rng, (-w / 2, d / 2, 0), (w / 2, d / 2, 0), gable, 0.26, 0.28, lambda x, z: pointed(x, z, w / 2, 0.5, 1.35, 2.3))
    fieldwall(m, rng, (-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), lambda x: 1.7 + 0.5 * math.sin(x * 1.7) if x < 2.6 else 0.9, 0.26, 0.28, lambda x, z: pointed(x, z, w / 2, 0.62, -1, 1.7))
    fieldwall(m, rng, (-w / 2, d / 2, 0), (-w / 2, -d / 2, 0), ragged(rng, 1.3, 2.4), 0.24, 0.28, lambda x, z: pointed(x, z, 2.3, 0.3, 1.0, 1.4))
    fieldwall(m, rng, (w / 2, -d / 2, 0), (w / 2, d / 2, 0), ragged(rng, 0.5, 1.7), 0.24, 0.28)
    for k in range(9):  # arch stones of the window
        t = k / 8 * 2 - 1
        x = t * 0.56
        z = 2.35 + (1 - abs(t) ** 1.5) * 0.9
        S3.stone(m, rng, (x, d / 2 - 0.28, z), (0.12, 0.1, 0.11), 0, W.rock_colour(rng, 0.2, "#d0d0c8"), 0.1)
    tube(m, [V((0, d / 2, 1.3)), V((0, d / 2, 3.1))], [0.05, 0.05], "stone_block", sides=6, colfn=lambda f, th, co: C("#9ca09c"))
    block(m, rng, (0, 1.35, 0.42), (0.75, 0.36, 0.42), 0.4)
    block(m, rng, (0, 1.35, 0.9), (0.9, 0.46, 0.08), 0.3)
    S3.book(m, rng, (0, 1.2, 0.98), math.pi, 1.4)
    for x in (-0.6, -0.48, 0.6):
        candle(m, rng, (x, 1.35, 0.98), rng.uniform(0.1, 0.22), 0.035)
    for y, b in ((-0.1, 0.0), (-1.0, 0.22)):
        for sx in (-1, 1):
            beam(m, rng, (sx * 0.95 - 0.45, y, 0.42), (sx * 0.95 + 0.45, y + b * sx, 0.42 - b), 0.28, 0.05, UP, "#988a78")
            for x in (-0.35, 0.35):
                beam(m, rng, (sx * 0.95 + x, y, 0), (sx * 0.95 + x, y, 0.38 - b), 0.24, 0.05, V((1, 0, 0)), "#857866")
    log_between(m, rng, (-1.7, 0.6, 2.0), (1.2, -0.6, 0.1), 0.11, "bark_dead", log_col(rng, GREYWOOD, 0.5), 4, 0.03, ("flat", "broken"), 7)
    for k in range(10):
        block(m, rng, (rng.uniform(-1.3, 1.3), rng.uniform(-2.0, 1.0), 0.0), (0.3, 0.26, 0.045), 0.6, rng.uniform(0, 1))
    rubble(m, rng, 10, 2.5, -0.8, 0.5, 1.4, 0.22)
    rubble(m, rng, 6, 0.9, -2.8, 0.9, 0.3, 0.2)
    ivy(m, rng, (-1.2, 2.1, 2.9), 0.5, 10)
    ivy(m, rng, (-1.8, -1.4, 1.9), 0.4, 8)
    ivy(m, rng, (1.5, 2.1, 2.3), 0.3, 6)
    greens(m, rng, [(-2.3, -2.3, 0), (2.4, 1.2, 0), (1.3, 1.6, 0), (-1.4, -1.6, 0), (0.9, 2.9, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-2.2, 2.2) for y in (-2, -0.7, 0.8, 2)] + [(-1, -2.6, 0), (1, -2.6, 0)], 30, 0.35)
    return m


def gen_folk_bridge(rng, v):
    """Bridges: what is left of a stone arch (v1), a great trunk with a rope rail (v2)."""
    m = M()
    if v == 0:
        n = 13
        for k in range(n):
            a = math.pi * (k + 0.5) / n
            for y in (-0.72, 0.0, 0.72):
                if 5 < k < 9 and y < 0.5:
                    continue
                if k == 7:
                    continue
                o = V((math.cos(a), 0, math.sin(a)))
                place(m, _bm_box((0.2, 0.35, 0.23), 0.03, 1, 0.012, rng), "stone_block", V((0, y, -0.15)) + V((o.x * 1.75, 0, o.z * 1.45)), (0, math.pi / 2 - a, 0), W.rock_colour(rng, 0.5, "#c4c6c8"), 1.1)
        for sx in (-1, 1):
            for j in range(5):
                for i in range(2):
                    for y in (-0.72, 0.0, 0.72):
                        if (j > 3 and i == 1) or (j == 4 and rng.random() < 0.4):
                            continue
                        S3.stone(m, rng, (sx * (2.3 + i * 0.6 - 0.05 * j), y, 0.13 + j * 0.3), (0.3, 0.36, 0.148), 0, None, 0.5)
            for i in range(4):
                S3.stone(m, rng, (sx * (1.1 + i * 0.52), 0.98, 1.55 - i * 0.02), (0.26, 0.13, 0.2), 0, None, 0.8)
            for i in range(2):
                block(m, rng, (sx * (3.1 + i * 0.45), 0, 0.6 - i * 0.3), (0.3, 0.95, 0.28), 0.7)
        rubble(m, rng, 12, 0, -0.5, 1.1, 0.8, 0.3)
        ivy(m, rng, (-1.5, -0.95, 1.5), 0.6, 9)
        ivy(m, rng, (2.2, -0.95, 1.4), 0.4, 7)
        greens(m, rng, [(-2.0, -1.3, 0), (2.4, -1.3, 0), (0.4, 1.3, 0), (-2.6, 0.3, 1.5), (1.9, 0.1, 1.6)])
    else:
        log_between(m, rng, (-3.0, 0, 0.35), (3.0, 0.05, 0.45), 0.42, "bark_oak", W.bark_col(rng, "#b0a494", moss=0.6, height=2), 6, 0.04, ("flat", "broken"), 13)
        for i in range(15):
            x = -2.6 + i * 0.36
            if i in (6, 11):
                continue
            place(m, _bm_box((0.15, 0.52, 0.025), 0.006, 1, 0.008, rng), "planks", (x, 0.02, 0.84 + 0.015 * (x + 3)), (0, -0.017, rng.uniform(-0.06, 0.06)), weathered(rng, "#95897a", 0.5), 0.9)
        for x in (-2.5, -0.9, 0.8, 2.4):
            stake(m, rng, (x, 0.5, 0.5), (x + 0.04, 0.6, 1.75), 0.045, 0.2, False)
        for a, b in ((-2.5, -0.9), (-0.9, 0.8)):
            rope(m, (a, 0.6, 1.65), (b, 0.6, 1.65), 0.016, 0.14)
        rope(m, (2.4, 0.6, 1.65), (1.8, 0.5, 0.75), 0.016, 0.1)
        for sx in (-1, 1):
            for k in range(3):
                rock(m, rng, (0.42, 0.34, 0.3), (sx * 2.8 + rng.uniform(-0.3, 0.3), (k - 1) * 0.6, 0), 0.7)
        for x in (-1.5, 0.4, 1.7):
            at, nn = L.hit(m, (x, -3, 0.45), (0, 1, 0))
            shelf(m, rng, at, (0, -1, 0), 0.18)
        greens(m, rng, [(-2.2, -0.8, 0), (1.0, 0.8, 0), (2.6, -0.9, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-3, -1.5, 1.5, 3) for y in (-0.9, 0.9)], 28, 0.35)
    return m


def gen_folk_wagon(rng, v):
    """Travellers' wagon with its canvas hood (v1), one that burnt with arrows still in it (v2)."""
    m = M()
    s = M()
    col = "#8e8272" if v == 0 else "#3c342e"
    wood = GREYWOOD if v == 0 else "#4c433b"
    for i in range(5):
        beam(s, rng, (-1.5, -0.6 + i * 0.3, 0.85), (1.5, -0.6 + i * 0.3, 0.85), 0.28, 0.045, UP, wood, bevel=0.006)
    for sy in (-1, 1):
        for z in (1.0, 1.25):
            if v and sy < 0 and z > 1.1:
                beam(s, rng, (-1.5, sy * 0.78, z), (0.1, sy * 0.8, z), 0.23, 0.035, V((0, sy, 0)), wood, bevel=0.005)
                continue
            beam(s, rng, (-1.5, sy * 0.78, z), (1.5, sy * 0.8, z), 0.23, 0.035, V((0, sy, 0)), wood, bevel=0.005)
        beam(s, rng, (-1.45, sy * 0.45, 0.75), (1.45, sy * 0.45, 0.75), 0.12, 0.14, UP, col)
    for x in (-0.95, 0.95):
        log_between(s, rng, (x, -1.05, 0.55), (x, 1.05, 0.55), 0.055, sides=7)
        for sy in (-1, 1):
            if v and x > 0 and sy < 0:
                continue
            wheel(s, rng, (x, sy * 0.98, 0.55), ID, 0.52 if x < 0 else 0.46, v == 1 and sy < 0)
    hoops = [-1.35, -0.67, 0.0, 0.67, 1.35]
    arc = lambda x, t, r=0.0: V((x, -math.cos(math.pi * t) * (0.86 + r), 1.3 + math.sin(math.pi * t) ** 0.8 * (1.15 + r)))  # noqa: E731
    for k, x in enumerate(hoops):
        if v and k in (1, 3):
            continue
        tube(s, [arc(x, t / 10) for t in range(11)][: 11 if not v or k != 4 else 6], [0.022] * (11 if not v or k != 4 else 6), "bark_dead", sides=5, colfn=lambda f, th, co: C("#8c7a60" if v == 0 else "#2c2622"))
    if v == 0:
        grid = [[arc(-1.5 + 3.0 * i / 12, t / 12, 0.03 - 0.07 * abs(math.sin(i * math.pi / 3 + 0.1)) * math.sin(math.pi * t / 12)) for i in range(13)] for t in range(13)]
        cloth(s, rng, grid, LINEN, out=lambda c: V((0, c.y, c.z - 1.3)), skip=lambda i, j: (i, j) in ((8, 9), (9, 9), (8, 10)))
        bedroll(s, rng, (-0.4, 0.2, 0.88), math.pi / 2)
        crate(s, rng, (0.9, 0.3, 0.88), 0.22, 0.2)
        sack(s, rng, (0.9, -0.3, 0.88), 0.9)
        lantern(s, rng, (1.5, -0.3, 1.95), 1.0)
        beam(s, rng, (1.4, 0, 0.6), (3.1, 0.1, 0.12), 0.1, 0.1, UP, "#8c8070")
        into(m, s, (0, 0, 0), ID)
        barrel(m, rng, (-1.2, -1.45, 0), 0.26, 0.7)
        S3.bucket(m, rng, (-0.6, -1.4, 0), 0.14, 0.24)
        greens(m, rng, [(-1.7, 0.9, 0), (1.6, 1.0, 0)])
    else:
        grid = [[arc(-1.5 + 1.5 * i / 6, t / 12, -0.02) - UP * 0.06 * math.sin(i * 2 + t) for i in range(7)] for t in range(8)]
        cloth(s, rng, grid, "#4c443a", out=lambda c: V((0, c.y, c.z - 1.3)), skip=lambda i, j: noise.noise(V((i * 0.45, j * 0.4, 7.3))) > 0.02 or i > 4 + (j * 5) % 3)
        into(m, s, (0, 0, -0.12), rot(x=0.13, y=0.11))
        disc(m, (0, 0, 0.005), 1.9, C("#1c1815"), 24, 0.15)
        S3.coals(m, rng, (0.6, -0.9, 0.0), (0.7, 0.4, 0.12), 24, 0.08, 0.0)
        for p, d in (((-0.9, -0.82, 1.15), (0.2, 1, -0.3)), ((-0.3, -0.82, 1.0), (-0.1, 1, -0.4)), ((-1.2, -0.82, 0.95), (0.1, 1, -0.2)), ((1.6, -1.4, 0.0), (0.3, 0.5, -1)), ((0.9, -1.7, 0.0), (-0.2, 0.6, -1)), ((-1.8, -1.3, 0.0), (0.4, 0.4, -1))):
            arrow(m, rng, p, d)
        skull(m, rng, (1.4, -1.0, 0.08), 0.9, V((0.3, -1, 0)).normalized(), tilt=0.2)
        shield(m, rng, (-1.5, -1.25, 0.1), (0.1, -0.2, 1), 0.36)
        wheel(m, rng, (1.7, -0.4, 0.06), rot(x=math.pi / 2 - 0.06), 0.46, True)
    grass_foot(m, rng, fern_spots(rng, 10, 1.6, 2.1), 18, 0.3)
    return m


def gen_folk_stall(rng, v):
    """Merchant's stall at the roadside: striped awning, shelves of wares, a scale."""
    m = M()
    w = 1.35
    for sx in (-1, 1):
        beam(m, rng, (sx * w, -0.6, -0.15), (sx * w, -0.6, 2.1), 0.1, 0.1, V((0, -1, 0)), GREYWOOD)
        beam(m, rng, (sx * w, 0.75, -0.15), (sx * w, 0.75, 2.5), 0.1, 0.1, V((0, -1, 0)), GREYWOOD)
        beam(m, rng, (sx * w, -0.6, 2.05), (sx * w, 0.75, 2.45), 0.08, 0.08, UP, "#8c8070")
    grid = [[V((-w - 0.15 + (2 * w + 0.3) * i / 12, -1.15 + 2.0 * t, 1.88 + 0.65 * t - 0.07 * math.sin(math.pi * t) * (1 + 0.4 * math.sin(i * 1.3)))) for i in range(13)] for t in (0, 0.2, 0.4, 0.6, 0.8, 1)]
    red, pale = C("#84402f"), C("#b4a888")
    sd = V((rng.uniform(0, 50), 0, 0))
    sheet(m, grid, "canvas", lambda co, t: mulc(red if int((co.x + w + 0.15) / ((2 * w + 0.3) / 6)) % 2 else pale, 0.8 + 0.3 * noise.noise(co * 1.7 + sd)), 1.1, outward=lambda c: UP, back=C("#4c382c"))
    for i in range(12):
        a, b = grid[0][i], grid[0][i + 1]
        q = [a, b, b - UP * 0.02 + V((0, 0.01, 0)), (a + b) / 2 - UP * 0.2, a - UP * 0.02]
        c = mulc(red if (i // 2) % 2 else pale, 0.8)
        for f in (q, q[::-1]):
            nn = (f[1] - f[0]).cross(f[3] - f[0]).normalized()
            m.face([m.v(p) for p in f], [(p.x, p.z) for p in f], [c] * 5, "canvas", [nn] * 5)
    for k in range(3):
        beam(m, rng, (-w, -0.72 + k * 0.22, 0.9), (w, -0.72 + k * 0.22, 0.9), 0.21, 0.04, UP, "#a89a86")
    for k in range(9):
        x = -w + 0.15 + k * (2 * w - 0.3) / 8
        beam(m, rng, (x, -0.78, 0.05), (x, -0.78, 0.86), 0.28, 0.03, V((0, -1, 0)), "#93877a", bevel=0.005)
    for z in (0.75, 1.3, 1.8):
        beam(m, rng, (-w, 0.68, z), (w, 0.68, z), 0.28, 0.035, UP, "#988a78")
    k = 0
    for z in (0.77, 1.32, 1.82):
        for i in range(6):
            x = -1.1 + i * 0.44 + rng.uniform(-0.05, 0.05)
            k += 1
            if k % 5 == 0:
                S3.flask(m, (x, 0.66, z), 0.075, rng.choice(["green", "red", "amber", "violet"]), 0.6)
            elif k % 3 == 0:
                sack(m, rng, (x, 0.66, z), 0.45)
            else:
                lathe(m, (x, 0.66, z), [(0, 0), (0.07, 0), (0.1, 0.09), (0.085, 0.19), (0.055, 0.22), (0.07, 0.25), (0, 0.22)], weathered(rng, rng.choice(["#8a5c40", "#5c6c64", "#9c8c70"]), 0), "detail", n=9)
    crate(m, rng, (-0.95, -0.5, 0.92), 0.16, 0.1, False)
    for i in range(10):
        R.ball(m, V((-0.95 + rng.uniform(-0.1, 0.1), -0.5 + rng.uniform(-0.1, 0.1), 1.21)), 0.05, C(rng.choice(["#8c3424", "#a07c34", "#7c8434"])), "detail", 0.95, 1)
    brass = lambda f, th, co: C("#a07c3c")  # noqa: E731
    tube(m, [V((0.2, -0.5, 0.92)), V((0.2, -0.5, 1.35))], [0.02, 0.012], "metal_copper", sides=6, colfn=brass)
    tube(m, [V((-0.05, -0.5, 1.3)), V((0.2, -0.5, 1.35)), V((0.45, -0.5, 1.4))], [0.009] * 3, "metal_copper", sides=5, colfn=brass)
    for x, z in ((-0.05, 1.3), (0.45, 1.4)):
        lathe(m, (x, -0.5, z - 0.24), [(0, 0), (0.07, 0.015), (0.09, 0.045)], lambda co, n: C("#8c6c34"), "metal_copper", n=10)
        lathe(m, (x, -0.5, z - 0.24), [(0.09, 0.046), (0.07, 0.02), (0, 0.006)][::-1], lambda co, n: C("#6c5428"), "metal_copper", n=10)
        rope(m, (x, -0.5, z), (x, -0.5, z - 0.2), 0.004, 0)
    fur(m, rng, (0.95, -0.5, 0.92), 0.2, 0.24, 0.2, "#7c6c58", 0.04)
    lantern(m, rng, (-1.2, -0.75, 1.65), 1.0)
    rope(m, (-1.3, -0.62, 2.0), (-1.2, -0.75, 1.85), 0.008, 0)
    S3.herb_bundle(m, rng, (0.6, -0.7, 1.95), 0.3)
    S3.herb_bundle(m, rng, (0.85, -0.7, 1.97), 0.26)
    barrel(m, rng, (1.8, -0.4, 0), 0.28, 0.75)
    sack(m, rng, (-1.75, -0.5, 0), 1.1)
    sack(m, rng, (-1.7, 0.05, 0), 1.0, True)
    grass_foot(m, rng, [(-1.5, 0.8, 0), (1.5, 0.8, 0), (0, 1.0, 0)], 12, 0.3)
    return m


def gen_folk_grind(rng, v):
    """Smith's grindstone in its trough frame with a crank, a blade left beside it."""
    m = M()
    for sy in (-1, 1):
        for sx in (-1, 1):
            beam(m, rng, (sx * 0.62, sy * 0.24, -0.05), (sx * 0.34, sy * 0.2, 0.88), 0.09, 0.08, V((0, sy, 0)), GREYWOOD)
        beam(m, rng, (-0.6, sy * 0.2, 0.86), (0.6, sy * 0.2, 0.86), 0.1, 0.09, UP, "#988a78")
    s = M()
    lathe(s, (0, 0, -0.07), [(0.03, 0), (0.42, 0), (0.44, 0.02), (0.44, 0.12), (0.42, 0.14), (0.03, 0.14)], W.rock_colour(rng, 0.1, "#c4bcac"), "granite", n=26)
    into(m, s, (0, 0, 0.9), rot(x=math.pi / 2))
    iron = lambda f, th, co: IRONC  # noqa: E731
    tube(m, [V((0, -0.42, 0.9)), V((0, 0.34, 0.9))], [0.022] * 2, "metal_rust", sides=6, colfn=iron)
    tube(m, [V((0, -0.42, 0.9)), V((0.2, -0.43, 0.75)), V((0.2, -0.6, 0.75))], [0.018] * 3, "metal_rust", sides=6, colfn=iron, cap1="flat")
    for k in range(3):
        beam(m, rng, (-0.5, -0.12 + k * 0.12, 0.4), (0.5, -0.12 + k * 0.12, 0.4), 0.12, 0.03, UP, "#7c7064")
    S3.bucket(m, rng, (-0.85, -0.25, 0), 0.15, 0.26)
    sword(m, rng, (0.75, -0.35, 0.8), (0.12, 0.35, -1), ln=0.78)
    tube(m, [V((1.0, 0.2, 0)), V((1.0, 0.2, 0.44))], [0.2, 0.19], "bark_oak", sides=11, colfn=lambda f, th, co: C("#a89c8c"), cap1="flat")
    grass_foot(m, rng, fern_spots(rng, 5, 0.7, 1.0), 10, 0.2)
    return m


def gen_folk_treehouse(rng, v):
    """A hut on a broken oak, three metres up, with a ladder and a lamp in its window."""
    m = M()
    h = 5.6
    pts = W.trunk_path(rng, h, lean=0.02, segs=10, sink=0.3)
    tube(m, pts, taper(len(pts), 0.6, 0.34), "bark_oak", sides=15, colfn=W.bark_col(rng, "#a89c8e", moss=0.6, base_dark=0.5, height=h), rfn=W.flare(6, 1.1, rng, 3), cap1="broken", rng=rng)
    W.add_roots(m, rng, V((0, 0, 0.1)), 0.6, 7, 2.0, "bark_oak")
    z, hw = 2.75, 1.3
    for a in range(4):
        o = on(a * math.pi / 2 + math.pi / 4, 1)
        log_between(m, rng, o * 0.5 + UP * 1.6, o * 1.65 + UP * (z - 0.1), 0.07, sides=6)
    for sy in (-0.7, 0.7):
        log_between(m, rng, (-1.5, sy, z - 0.08), (1.5, sy, z - 0.08), 0.08, sides=7)
    for i in range(11):
        x = -1.45 + i * 0.29
        place(m, _bm_box((0.138, 1.45, 0.025), 0.006, 1, 0.006, rng), "planks", (x, 0, z), (0, 0, rng.uniform(-0.02, 0.02)), weathered(rng, "#95897a", 0.3), 0.9)
    wh = 1.35
    for a in range(4):
        q = rot(z=a * math.pi / 2)
        stake(m, rng, q @ V((-1.0, -0.75 if a % 2 == 0 else -1.0, z)), q @ V((-1.0, -0.75 if a % 2 == 0 else -1.0, z + wh)), 0.05, 0.1, False)
    for side, n in (((0, 1), 8), ((-1, 0), 6), ((1, 0), 6), ((0, -1), 8)):
        for i in range(n):
            t = -1 + (i + 0.5) * 2 / n
            if side == (0, -1) and i in (4, 5):
                continue
            if side[0]:
                a = V((side[0] * 1.05, t * 0.85, z + 0.03))
            else:
                a = V((t * 1.05, side[1] * 0.85, z + 0.03))
            b = a + UP * wh
            if side == (0, -1) and i in (1, 2):  # window
                beam(m, rng, a, a + UP * 0.5, 0.255, 0.035, V((*side, 0)), GREYWOOD, bevel=0.005)
                beam(m, rng, b - UP * 0.3, b, 0.255, 0.035, V((*side, 0)), GREYWOOD, bevel=0.005)
                continue
            beam(m, rng, a, b, (0.255 if side[1] else 0.275), 0.035, V((*side, 0)), GREYWOOD, bevel=0.005)
    R.ball(m, V((-0.4, -0.6, z + 0.8)), 0.12, C("#ffcf80"), "glow_flame", 1.0, 1)
    ridge = z + wh + 0.75
    for sy in (-1, 1):
        thatched(m, rng, (0, -sy * 0.06, ridge), (0, sy * 1.35, z + wh - 0.1), 2.7, 0.13)
    for sx in (-1, 1):
        for q in range(3):
            zz = z + wh + 0.1 + q * 0.2
            beam(m, rng, (sx * 1.05, -0.75 + q * 0.24, zz), (sx * 1.05, 0.75 - q * 0.24, zz), 0.2, 0.03, V((sx, 0, 0)), GREYWOOD, bevel=0.005)
    for a, b in (((-1.4, -1.4), (0.1, -1.4)), ((-1.4, -1.4), (-1.4, 1.35)), ((1.4, -1.4), (1.4, 1.35))):
        log_between(m, rng, (*a, z + 0.75), (*b, z + 0.75), 0.035, sides=5)
        for q in (a, b):
            log_between(m, rng, (*q, z), (*q, z + 0.8), 0.04, segs=1, sides=5)
    ladder(m, rng, (0.75, -2.3, -0.05), (0.75, -1.4, z + 0.7), 0.5, 9)
    lantern(m, rng, (-1.4, -1.5, z + 0.4), 1.0)
    rope(m, (1.45, 0.9, z), (1.5, 0.9, 0.6), 0.014, 0)
    S3.bucket(m, rng, (1.5, 0.9, 0.35), 0.14, 0.24)
    for a, f, ln in ((2.6, 0.96, 1.6), (0.6, 0.9, 1.4)):
        p, _ = W.point_on(pts, f)
        tube(m, path(p, (math.cos(a), math.sin(a), 0.6), ln, 5, rng, 0.14), taper(6, 0.15, 0.04), "bark_dead", sides=7, colfn=lambda f_, th, co: C("#9a8e80"), cap1="broken", rng=rng)
    ivy(m, rng, (-0.3, -0.4, 2.5), 0.3, 8)
    greens(m, rng, fern_spots(rng, 4, 1.0, 1.6))
    grass_foot(m, rng, fern_spots(rng, 8, 0.8, 1.6), 18, 0.25)
    return m


def gen_folk_dovecote(rng, v):
    """Bird house of a lost manor on a tall post."""
    m = M()
    stake(m, rng, (0, 0, -0.3), (0.06, 0, 2.2), 0.1, 0.3, False)
    s = M()
    n = 6
    for j in range(2):
        for k in range(n):
            a = (k + 0.5) * math.tau / n - math.pi / 2
            o = on(a, 1)
            t = V((-o.y, o.x, 0))
            z0 = j * 0.46
            for q in (-1, 1):
                beam(s, rng, o * 0.36 + t * 0.135 * q + UP * z0, o * 0.36 + t * 0.135 * q + UP * (z0 + 0.44), 0.14, 0.03, o, "#b0a692", bevel=0.004)
            beam(s, rng, o * 0.362 - t * 0.07 + UP * (z0 + 0.37), o * 0.362 + t * 0.07 + UP * (z0 + 0.37), 0.14, 0.028, o, "#b0a692", bevel=0.004)
            beam(s, rng, o * 0.362 - t * 0.07 + UP * (z0 + 0.06), o * 0.362 + t * 0.07 + UP * (z0 + 0.06), 0.12, 0.028, o, "#b0a692", bevel=0.004)
        lathe(s, (0, 0, j * 0.46), [(0.3, 0), (0.3, 0.45)], lambda co, nn: C("#0e0b09"), "detail", n=6)
        lathe(s, (0, 0, j * 0.46 - 0.04), [(0, 0), (0.54, 0), (0.54, 0.04), (0, 0.04)], weathered(rng, "#8c8070", 0.3), "planks", n=6)
    lathe(s, (0, 0, 0.9), [(0, 0), (0.6, -0.02), (0.6, 0.03), (0.3, 0.32), (0.06, 0.62), (0.05, 0.75), (0, 0.8)], weathered(rng, "#7c7264", 0.8), "planks", n=6)
    into(m, s, (0.06, 0, 2.2), rot(x=0.03, y=0.06), 1.15)
    for a in range(4):
        o = on(a * math.pi / 2 + 0.4, 1)
        log_between(m, rng, o * 0.08 + UP * 1.75, o * 0.5 + UP * 2.18, 0.03, segs=1, sides=5)
    for p, y in (((0.45, -0.4, 2.3), 0.3), ((-0.1, -0.5, 2.83), -0.5)):
        c = C(rng.choice(["#8c8c94", "#b4aca0"]))
        lathe(m, p, [(0, 0), (0.05, 0.03), (0.065, 0.1), (0.035, 0.16), (0.035, 0.2), (0, 0.235)], lambda co, nn: mulc(c, 0.75 + 0.3 * nn.z), "detail", n=9, axis=V((0.3 * y, -0.4, 1)))
    rubble(m, rng, 5, 0, 0, 0.4, 0.4, 0.16)
    greens(m, rng, [(0.5, 0.3, 0)])
    grass_foot(m, rng, fern_spots(rng, 5, 0.2, 0.6), 12, 0.2)
    return m


def gen_folk_canoe(rng, v):
    """Dugout canoe on trestles, half hewn, the adze left in the chips."""
    m = M()
    n, k = 14, 8
    ln = 4.2
    wood = weathered(rng, "#a8927a", 0.1)

    def shell(r0, deep):
        g = []
        for i in range(n + 1):
            t = i / n * 2 - 1
            w = r0 * (1 - abs(t) ** 3.2) ** 0.7 + 0.015
            row = []
            for j in range(k * 2 + 1):
                a = (j / (2 * k) * 2 - 1) * math.pi / 2
                row.append(V((t * ln / 2, math.sin(a) * w, 0.46 + 0.16 * abs(t) ** 3 - math.cos(a) * deep * (1 - abs(t) ** 4) ** 0.6)))
            g.append(row)
        return g
    s = M()
    o, i_ = shell(0.42, 0.44), shell(0.35, 0.33)
    sheet(s, o, "bark_dead", lambda co, t: mulc(wood(co, V()), 0.75), 0.8, outward=lambda c: V((c.x * 0.1, c.y, c.z - 0.6)))
    sheet(s, i_, "planks", lambda co, t: mulc(C("#b89a74"), 0.65 + 0.4 * smooth01((co.z - 0.1) * 3) + 0.1 * noise.noise(co * 9)), 0.8, outward=lambda c: V((0, -c.y, 1)))
    for e in (0, 2 * k):
        for q in range(n):
            f = [o[q][e], o[q + 1][e], i_[q + 1][e], i_[q][e]]
            if (f[1] - f[0]).cross(f[2] - f[0]).z < 0:
                f = f[::-1]
            s.face([s.v(p) for p in f], [(0, 0), (0.4, 0), (0.4, 0.1), (0, 0.1)], [C("#c0a47c")] * 4, "planks", [UP] * 4)
    into(m, s, (0, 0, 0.5), rot(x=0.05))
    for x in (-1.1, 1.1):
        for sy in (-1, 1):
            stake(m, rng, (x, sy * 0.55, -0.1), (x, -sy * 0.45, 1.0), 0.05, 0.2, False)
    for sy in (-1, 1):
        a = V((-0.5, sy * 0.1 - 0.9, 0.03))
        tube(m, [a, a + V((1.5, 0.15 * sy, 0.02))], [0.02, 0.022], "bark_dead", sides=6, colfn=lambda f, th, co: C("#b09a78"))
        beam(m, rng, a, a - V((0.5, 0.05 * sy, 0)), 0.15, 0.02, UP, "#b09a78")
    for _ in range(30):
        p = V((rng.gauss(0, 0.9), rng.gauss(-0.3, 0.45), 0.012))
        a = rng.uniform(0, 3)
        d, e = V((math.cos(a), math.sin(a), 0)) * 0.06, V((-math.sin(a), math.cos(a), 0)) * 0.03
        m.face([m.v(q) for q in (p - d - e, p + d - e, p + d + e, p - d + e)], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#c8ac80")] * 4, "detail", [UP] * 4)
    F.axe(m, rng, (1.75, -0.75, 0.75), (-0.55, 0.15, -0.8), (0.3, 0, -1))
    tube(m, [V((1.3, -0.65, -0.05)), V((1.3, -0.65, 0.3))], [0.24, 0.22], "bark_oak", sides=11, colfn=lambda f, th, co: C("#a89c8c"), cap1="flat")
    grass_foot(m, rng, fern_spots(rng, 8, 1.2, 2.0), 16, 0.25)
    return m


def gen_folk_nets(rng, v):
    """Fishermen's drying rack with a net over it, wicker traps at its foot."""
    m = M()
    for x in (-1.3, 1.3):
        for sy in (-1, 1):
            stake(m, rng, (x, sy * 0.45, -0.15), (x, -sy * 0.06, 1.9), 0.045, 0.2, False)
    log_between(m, rng, (-1.6, 0, 1.78), (1.6, 0, 1.8), 0.045, sides=6)
    net = [[V((-1.2 + 2.4 * i / 12, -0.07 - 0.35 * t - 0.06 * math.sin(i * 1.4), 1.85 - 1.55 * t - 0.1 * math.sin(math.pi * i / 12) * t)) for i in range(13)] for t in [j / 7 for j in range(8)]]
    cordc = lambda f, th, co: C("#9c8c6c")  # noqa: E731
    for j in range(7):
        for i in range(12):
            a, b, c_, d = net[j][i], net[j][i + 1], net[j + 1][i + 1], net[j + 1][i]
            if (i, j) in ((8, 4), (9, 4), (8, 5)):
                continue
            tube(m, [a, c_] if (i + j) % 2 else [b, d], [0.007] * 2, "detail", sides=3, colfn=cordc)
            tube(m, [d, c_], [0.006] * 2, "detail", sides=3, colfn=cordc)
    for i in range(0, 13, 2):
        R.ball(m, net[7][i], 0.045, C("#a08458"), "detail", 1.2, 1)
    for p, ax, s in (((-1.0, -0.95, 0.2), (1, 0.3, 0), 1.0), ((0.4, -1.1, 0.18), (1, -0.4, 0), 0.9), ((0.95, -0.75, 0.0), (0, 0.1, 1), 0.9)):
        ax = V(ax).normalized()
        q = ax.to_track_quat("Z", "Y").to_matrix()
        prof = [(0.2, 0), (0.21, 0.2), (0.17, 0.42), (0.1, 0.6), (0.05, 0.7)]
        for k in range(12):
            a = k * math.tau / 12
            tube(m, [V(p) + q @ (on(a, r * s, z * s)) for r, z in prof], [0.009] * 5, "bark_dead", sides=4, colfn=lambda f, th, co: C("#9c8460"))
        for r, z in prof:
            S3.hoop(m, V(p) + ax * z * s, r * s, 0.02, 12, C("#8c7450"), ax, 0.01, "detail")
    S3.bucket(m, rng, (-0.2, -0.75, 0), 0.15, 0.26)
    greens(m, rng, [(1.6, 0.4, 0)])
    grass_foot(m, rng, [(-1.3, 0, 0), (1.3, 0, 0), (0, 0.4, 0)], 14, 0.3)
    return m


def gen_folk_trough(rng, v):
    """Hollow log full of water under a wooden spout."""
    m = M()
    log_between(m, rng, (-1.2, -0.3, 0.3), (1.2, -0.3, 0.3), 0.32, "bark_oak", W.bark_col(rng, "#b0a494", moss=0.6, height=2), 4, 0.01, sides=14)
    place(m, _bm_box((1.0, 0.21, 0.05), 0.01), "planks", (0, -0.3, 0.585), (0, 0, 0), C("#5c5040"))
    m.face([m.v(p) for p in ((-0.95, -0.48, 0.642), (0.95, -0.48, 0.642), (0.95, -0.12, 0.642), (-0.95, -0.12, 0.642))], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#2c4644")] * 4, "gloss_water", [UP] * 4)
    for sy in (-0.51, -0.09):
        beam(m, rng, (-1.0, sy, 0.63), (1.0, sy, 0.63), 0.06, 0.07, UP, "#8c7c68")
    stake(m, rng, (0.35, 0.35, -0.2), (0.35, 0.35, 1.35), 0.11, 0.6, False)
    log_between(m, rng, (0.35, 0.5, 1.08), (0.32, -0.22, 0.98), 0.055, segs=2, sides=8)
    tube(m, [V((0.32, -0.22, 0.97)), V((0.32, -0.28, 0.9)), V((0.32, -0.3, 0.64))], [0.025, 0.022, 0.03], "gloss_water", sides=6, colfn=lambda f, th, co: C("#86b0b0"))
    for x in (-0.95, 0.95):
        rock(m, rng, (0.25, 0.4, 0.2), (x, -0.3, 0), 0.7)
    for k in range(6):
        rock(m, rng, (0.22, 0.18, 0.12), (-1.0 + k * 0.4, -0.85 + rng.uniform(-0.1, 0.1), 0), 0.7, subdiv=2)
    water(m, (0.1, -0.95, 0.02), 0.5, "#24302c", 14, 0.4)
    lathe(m, (0.75, 0.35, 0.0), [(0, 0), (0.11, 0), (0.15, 0.16), (0.1, 0.3), (0.12, 0.34), (0, 0.3)], weathered(rng, "#8a5c40", 0.2), "detail", n=11)
    greens(m, rng, [(-0.9, 0.35, 0), (1.5, 0.2, 0), (-1.5, -0.5, 0)])
    grass_foot(m, rng, [(-1.2, 0, 0), (1.2, 0, 0), (0, 0.2, 0)], 16, 0.25)
    return m


def gen_folk_pillory(rng, v):
    """Pillory on a platform of planks; a hood and rotten apples are all that is left of the show."""
    m = M()
    for i in range(7):
        beam(m, rng, (-0.95 + i * 0.31, -0.75, 0.32), (-0.95 + i * 0.31, 0.75, 0.32), 0.29, 0.05, UP, GREYWOOD)
    for x in (-0.9, 0.9):
        for y in (-0.6, 0.6):
            tube(m, [V((x, y, -0.1)), V((x, y, 0.3))], [0.1, 0.1], "bark_dead", sides=8, colfn=lambda f, th, co: C("#8c8070"))
    block(m, rng, (0, -1.0, 0.08), (0.5, 0.2, 0.1), 0.5)
    for x in (-0.82, 0.82):
        beam(m, rng, (x, 0.1, 0.3), (x, 0.1, 2.0), 0.14, 0.14, V((0, -1, 0)), "#8c8070")
        beam(m, rng, (x, -0.35, 0.36), (x, 0.05, 0.95), 0.09, 0.09, V((1, 0, 0)), "#8c8070")
    for z, t in ((1.36, 0.0), (1.57, 0.05)):
        s = M()
        holes = (-0.45, 0.0, 0.45)
        x = -0.75
        up = z < 1.5
        for h, r in zip(holes, (0.06, 0.1, 0.06)):
            beam(s, rng, (x, 0, 0), (h - r, 0, 0), 0.28, 0.07, V((0, -1, 0)), "#93877a", ends=False)
            zz = -0.045 if up else 0.045
            beam(s, rng, (h - r, 0, zz), (h + r, 0, zz), 0.19, 0.07, V((0, -1, 0)), "#93877a", ends=False)
            x = h + r
        beam(s, rng, (x, 0, 0), (0.75, 0, 0), 0.28, 0.07, V((0, -1, 0)), "#93877a", ends=False)
        into(m, s, (0, 0.02, z if up else z + 0.08), rot(y=0.0 if up else -0.05))
    tube(m, [V((0.78, -0.05, 1.5)), V((0.88, -0.1, 1.2)), V((0.84, -0.1, 0.8))], [0.012] * 3, "metal_rust", sides=5, colfn=lambda f, th, co: IRONC)
    for _ in range(9):
        R.ball(m, V((rng.uniform(-0.9, 0.9), rng.uniform(-1.7, -1.25), 0.04)), 0.05, C(rng.choice(["#5c3424", "#6c5424", "#4c4c24"])), "detail", 0.85, 1)
    cloth(m, rng, [[V((0.3 + 0.35 * u, -0.45 + 0.35 * t, 0.36 + 0.05 * abs(math.sin(u * 5 + t * 4)))) for u in (0, 0.33, 0.66, 1)] for t in (0, 0.5, 1)], "#54483c", out=lambda c: UP)
    beam(m, rng, (-0.3, -0.03, 2.05), (0.3, -0.03, 2.07), 0.3, 0.03, V((0, -1, 0)), "#a09482")
    for k in range(2):
        tube(m, [V((-0.2, -0.055, 2.1 - k * 0.09)), V((0.2 - 0.06 * k, -0.055, 2.11 - k * 0.09))], [0.009] * 2, "detail", sides=3, colfn=lambda f, th, co: C("#2a1a14"))
    greens(m, rng, [(-1.3, 0.4, 0), (1.3, 0.6, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-1.1, 1.1) for y in (-0.7, 0.2, 0.8)], 18, 0.2)
    return m


def gen_folk_millstones(rng, v):
    """Millstones hewn in the woods and never fetched: one leans, one lies, one is still in the rock."""
    m = M()

    def stone_(at, r, h, tilt):
        s = M()
        lathe(s, (0, 0, 0), [(r * 0.16, 0), (r * 0.96, 0), (r, h * 0.2), (r, h * 0.8), (r * 0.96, h), (r * 0.16, h), (r * 0.16, 0)], W.rock_colour(rng, 0.6, OLD), "stone_block", n=24, bump=0.02, seed=rng.uniform(0, 9))
        for k in range(10):
            a = k * math.tau / 10
            q = [on(a - 0.03, r * 0.25, h + 0.004), on(a - 0.015, r * 0.9, h + 0.004), on(a + 0.015, r * 0.9, h + 0.004), on(a + 0.03, r * 0.25, h + 0.004)]
            s.face([s.v(p) for p in q], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#2c302c")] * 4, "detail", [UP] * 4)
        into(m, s, at, tilt)
    stone_((-0.55, 0.45, 0.62), 0.75, 0.24, rot(x=1.25, z=0.25))
    stone_((0.75, -0.35, 0.04), 0.7, 0.24, rot(x=0.05, y=0.07))
    stone_((0.9, -0.3, 0.3), 0.62, 0.2, rot(x=-0.08, y=0.1))
    rock(m, rng, (1.1, 0.7, 0.7), (-0.6, 1.1, 0.2), 0.7)
    rubble(m, rng, 9, -0.6, -0.5, 0.8, 0.5, 0.15, 0.3)
    S3.hammer(m, rng, (0.2, -1.0, 0.04), (1, 0.3, 0))
    greens(m, rng, [(1.5, 0.5, 0), (-1.6, 0.4, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 1.0, 1.6), 20, 0.25)
    return m


def gen_folk_pottery(rng, v):
    """Potter's bottle kiln, cracked, with rows of pots and a heap of shards."""
    m = M()
    sd = V((rng.uniform(0, 50), 0, 0))
    clay = lambda co, n: mixc(mulc(C("#a08064"), 0.75 + 0.4 * noise.noise(co * 3 + sd) + 0.12 * (abs((co.z * 5.5) % 1 - 0.5) < 0.42)), C("#1c1613"), 0.95 * max(math.exp(-((co.x / 0.4) ** 2 + ((co.z - 0.5) / 0.55) ** 2)) * (co.y < -0.5), smooth01((co.z - 1.9) * 1.8)))  # noqa: E731
    lathe(m, (0, 0.1, 0), [(1.0, -0.05), (1.02, 0.5), (0.95, 0.95), (0.72, 1.4), (0.45, 1.85), (0.36, 2.3), (0.4, 2.36), (0.3, 2.36), (0.26, 2.0), (0, 1.95)], clay, "stone_block", n=22, bump=0.07, seed=sd.x)
    for k in range(8):
        a = math.pi * (k + 0.5) / 8
        S3.stone(m, rng, (math.cos(a) * 0.42, -0.95, 0.35 + math.sin(a) * 0.45), (0.1, 0.16, 0.09), 0, C("#a08874"), 0)
    for sx in (-1, 1):
        S3.stone(m, rng, (sx * 0.43, -0.95, 0.17), (0.1, 0.16, 0.18), 0, C("#a08874"), 0.1)
    place(m, _bm_box((0.34, 0.02, 0.36), 0), "detail", (0, -0.94, 0.36), (0, 0, 0), C("#0c0806"))
    S3.coals(m, rng, (0, -1.0, 0.0), (0.26, 0.12, 0.1), 14, 0.06, 0.5)
    shapes = ([(0, 0), (0.12, 0), (0.2, 0.18), (0.16, 0.36), (0.09, 0.42), (0.12, 0.48), (0.08, 0.46), (0, 0.3)], [(0, 0), (0.1, 0), (0.14, 0.14), (0.1, 0.24), (0.12, 0.28), (0.08, 0.27), (0, 0.15)], [(0, 0), (0.08, 0), (0.2, 0.1), (0.22, 0.16), (0.18, 0.15), (0, 0.06)])
    beam(m, rng, (1.35, -0.75, 0.42), (1.35, 0.85, 0.42), 0.36, 0.045, UP, "#a89a86")
    beam(m, rng, (1.45, -0.75, 0.95), (1.45, 0.85, 0.95), 0.3, 0.045, UP, "#a89a86")
    for y in (-0.7, 0.8):
        beam(m, rng, (1.45, y, 0), (1.45, y, 1.0), 0.32, 0.05, V((0, 1, 0)), "#8c8070")
    for z in (0.45, 0.98):
        for k in range(5):
            lathe(m, (1.4, -0.55 + k * 0.31, z), [(r * 0.8, h * 0.8) for r, h in shapes[rng.randrange(3)]], weathered(rng, rng.choice(["#9c6444", "#7c5840", "#8c8068", "#5c6c64"]), 0), "detail", n=11)
    for x, y, t in ((-1.35, -0.55, 0), (-1.1, -1.0, 1), (-1.6, -0.15, 1), (0.75, -1.25, 1)):
        lathe(m, (x, y, 0), shapes[t], weathered(rng, "#9c6444", 0.2), "detail", n=12)
    for k in range(16):
        p = V((rng.gauss(-1.5, 0.3), rng.gauss(0.6, 0.25), 0.04 + 0.05 * rng.random()))
        plate(m, [p + rand_unit(rng) * 0.11 for _ in range(3)], rand_unit(rng), 0.006, "detail", lambda q, n: C(rng.choice(["#9c6444", "#7c5840"])))
    rubble(m, rng, 4, 0.3, 1.3, 0.6, 0.2, 0.16)
    greens(m, rng, [(-1.0, 1.2, 0), (1.0, 1.3, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 1.2, 1.7), 16, 0.25)
    return m


# ================================================================ war_*  an army passed here

def gen_war_banner(rng, v):
    """Torn standards: one planted in a ring of stones (v1), three leaning together with arms at their feet (v2)."""
    m = M()

    def pole(x, y, lean, h, tint, w=0.85, ln=1.5):
        s = M()
        log_between(s, rng, (0, 0, -0.3), (0, 0, h), 0.045, "bark_dead", log_col(rng, "#a89a86", 0.2), 4, 0.02, ("flat", "flat"), 8)
        log_between(s, rng, (-w * 0.62, -0.06, h - 0.25), (w * 0.62, -0.06, h - 0.22), 0.028, segs=2, sides=6)
        lathe(s, (0, 0, h), [(0.03, 0), (0.07, 0.05), (0.03, 0.1), (0.06, 0.18), (0, 0.42)], steel, "metal_rust", n=8)
        standard(s, rng, (-w / 2, -0.1, h - 0.27), w, ln, tint)
        for q in (-1, 1):
            rope(s, (q * w * 0.5, -0.06, h - 0.24), (0, 0, h - 0.02), 0.008, 0)
        into(m, s, (x, y, 0), lean)
    if v == 0:
        pole(0, 0, rot(x=0.05, y=0.07), 3.3, "#74342a")
        for k in range(8):
            rock(m, rng, (0.2, 0.17, 0.14), on(k * 0.8, 0.38), 0.4, subdiv=2)
        helmet(m, rng, (0.42, -0.42, 0.02), 0.5, 0.2)
        sword(m, rng, (-0.45, -0.35, 0.78), (0.1, 0.12, -1), ln=0.9)
    else:
        pole(-0.35, 0.1, rot(x=0.04, y=-0.2, z=0.15), 3.2, "#74342a")
        pole(0.4, 0.2, rot(x=-0.06, y=0.22, z=-0.1), 2.9, "#4c5c64", 0.75, 1.3)
        pole(0.05, 0.45, rot(x=-0.16, y=0.03), 3.7, "#8c7440", 0.8, 1.6)
        shield(m, rng, (-0.65, -0.35, 0.38), (-0.25, -1, 0.35), 0.4)
        shield(m, rng, (0.5, -0.4, 0.36), (0.2, -1, 0.45), 0.38, "#4c5c64")
        spear(m, rng, (1.0, -0.2, 0.05), (0.25, 0.2, 1.8))
        helmet(m, rng, (-0.05, -0.65, 0.02), -0.3, -0.15)
        for k in range(6):
            rock(m, rng, (0.22, 0.18, 0.16), on(k * 1.05, 0.6), 0.5, subdiv=2)
    grass_foot(m, rng, fern_spots(rng, 6, 0.4, 0.9), 12, 0.2)
    return m


def gen_war_graves(rng, v):
    """Soldiers' graves: earth, a sword or spear at the head, helmet and shield on it."""
    m = M()
    for k, (x, y) in enumerate(((-1.6, 0.1), (0.0, -0.1), (1.6, 0.15))):
        blob(m, rng, (x, y, 0), (0.48, 1.0, 0.3), turf(rng, 0.55), wob=0.12, sub=3)
        for i in range(9):
            a = i * math.tau / 9
            rock(m, rng, (0.14, 0.12, 0.1), (x + math.cos(a) * 0.56, y + math.sin(a) * 1.08, 0), 0.5, subdiv=1)
        if k == 1:
            spear(m, rng, (x + 0.1, y + 0.95, -0.2), (x, y + 1.05, 2.0))
            helmet(m, rng, (x + 0.02, y + 0.5, 0.2), 0.1, 0.12)
            shield(m, rng, (x, y - 0.25, 0.33), (0.05, -0.15, 1), 0.4, "#4c5c64")
        else:
            sword(m, rng, (x, y + 1.0, 0.95), (0.08 * (k - 1), 0.04, -1), ln=1.05)
            helmet(m, rng, (x, y + 0.98, 0.97) if k == 0 else (x + 0.1, y + 0.55, 0.2), 0.2, -0.1)
            if k == 2:
                shield(m, rng, (x - 0.05, y - 0.1, 0.33), (0.1, -0.1, 1), 0.38, broken=True)
    candle(m, rng, (0.35, -1.3, 0), 0.14)
    greens(m, rng, [(-2.3, 0.8, 0), (2.4, 0.6, 0), (0.8, 1.2, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-2.2, -0.8, 0.8, 2.2) for y in (-0.9, 0, 0.9)], 24, 0.25)
    return m


def gen_war_catapult(rng, v):
    """Siege catapult, one wheel gone and its arm broken."""
    m = M()
    s = M()
    for sy in (-1, 1):
        beam(s, rng, (-1.6, sy * 0.6, 0.6), (1.7, sy * 0.6, 0.6), 0.2, 0.24, UP, GREYWOOD)
        beam(s, rng, (0.25, sy * 0.6, 0.7), (0.25, sy * 0.6, 2.0), 0.18, 0.2, V((0, sy, 0)), GREYWOOD)
        beam(s, rng, (1.25, sy * 0.6, 0.72), (0.35, sy * 0.6, 1.75), 0.13, 0.13, V((0, sy, 0)), "#8c8070")
        beam(s, rng, (-0.75, sy * 0.6, 0.72), (0.15, sy * 0.6, 1.75), 0.13, 0.13, V((0, sy, 0)), "#8c8070")
        wheel(s, rng, (-1.1, sy * 0.88, 0.5), ID, 0.46)
    wheel(s, rng, (1.2, 0.88, 0.5), ID, 0.46)
    for x in (-1.45, 0.25, 1.5):
        beam(s, rng, (x, -0.7, 0.6), (x, 0.7, 0.6), 0.18, 0.2, UP, "#8c8070")
    beam(s, rng, (0.25, -0.78, 1.95), (0.25, 0.78, 1.95), 0.24, 0.2, V((1, 0, 0)), GREYWOOD)
    for y in (-0.3, -0.1, 0.1, 0.3):
        tube(s, [V((0.25, y, 0.98 + 0.17 * math.cos(a))) + V((0.17 * math.sin(a), 0, 0)) for a in [k * math.tau / 8 for k in range(9)]], [0.045] * 9, "bark_dead", sides=5, colfn=lambda f, th, co: C("#7c6444"))
    log_between(s, rng, (0.25, -0.75, 0.98), (0.25, 0.75, 0.98), 0.1, sides=8)
    log_between(s, rng, (0.25, 0, 0.95), (-0.85, 0.02, 1.95), 0.085, "bark_dead", log_col(rng, GREYWOOD, 0.1), 3, 0.02, ("flat", "broken"), 8)
    log_between(s, rng, (-1.3, -0.5, 0.8), (-1.3, 0.5, 0.8), 0.075, sides=8)
    rope(s, (-1.3, 0.1, 0.85), (-0.7, 0.02, 1.8), 0.018, 0.1)
    into(m, s, (0, 0.2, -0.08), rot(x=0.11, y=0.1))
    log_between(m, rng, (-2.3, -0.9, 0.12), (-1.1, -1.35, 0.1), 0.08, "bark_dead", log_col(rng, GREYWOOD, 0.4), 3, 0.02, ("broken", "flat"), 8)
    lathe(m, (-2.45, -0.85, 0.02), [(0, 0.0), (0.2, 0.04), (0.28, 0.16), (0.25, 0.17), (0, 0.07)], weathered(rng, "#8c7c68", 0.2), "planks", n=12)
    wheel(m, rng, (1.5, -1.05, 0.06), rot(x=math.pi / 2 - 0.1), 0.46, True)
    for k, p in enumerate(((2.0, 0.4, 0.2), (2.35, 0.1, 0.2), (2.35, 0.65, 0.2), (2.2, 0.38, 0.5))):
        R.lump(m, rng, V(p), UP, 0.24, "granite", W.rock_colour(rng, 0.4, OLD), cuts=6, sink=0.0)
    greens(m, rng, [(-1.6, 1.2, 0), (1.0, 1.4, 0), (0.3, -0.9, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-1.7, -0.5, 0.8, 1.9) for y in (-0.8, 1.1)], 22, 0.3)
    return m


def gen_war_ram(rng, v):
    """Battering ram on its wheels under a roof of hides, the iron head of a boar in front."""
    m = M()
    for x in (-1.15, 1.15):
        for sy in (-1, 1):
            wheel(m, rng, (x, sy * 0.95, 0.42), ID, 0.39)
            beam(m, rng, (x, sy * 0.78, 0.5), (x, sy * 0.08, 2.15), 0.14, 0.14, V((1, 0, 0)), GREYWOOD)
        log_between(m, rng, (x, -1.02, 0.42), (x, 1.02, 0.42), 0.05, sides=7)
    for sy in (-1, 1):
        beam(m, rng, (-1.6, sy * 0.75, 0.55), (1.6, sy * 0.75, 0.55), 0.16, 0.18, UP, GREYWOOD)
    beam(m, rng, (-1.8, 0, 2.15), (1.8, 0, 2.15), 0.16, 0.16, UP, "#8c8070")
    log_between(m, rng, (-2.0, 0, 1.02), (2.05, 0, 1.02), 0.2, "bark_pine", W.bark_col(rng, "#b8ac9c", moss=0.15, height=3), 4, 0.01, sides=12)
    for x in (-0.85, 0.85):
        for sy in (-1, 1):
            rope(m, (x, sy * 0.19, 1.0), (x, sy * 0.03, 2.1), 0.022, 0)
        S3.hoop(m, V((x, 0, 1.02)), 0.205, 0.09, 14, mulc(IRONC, 1.2), V((1, 0, 0)), 0.016, "metal_rust")
    s = S.Sdf()
    s.ell((0, 0.1, 0), (0.28, 0.32, 0.28))
    s.cone((0, -0.15, -0.02), (0, -0.52, -0.06), 0.18, 0.12, k=0.08)
    s.ell((0.06, -0.63, -0.05), (0.028, 0.04, 0.034), k=0.015, mode="-", sym=True)
    s.cone((0.15, 0.1, 0.2), (0.24, 0.16, 0.42), 0.07, 0.015, k=0.04, sym=True)
    s.cone((0.1, -0.4, -0.13), (0.2, -0.5, 0.09), 0.035, 0.008, k=0.02, sym=True)
    s.ell((0.13, -0.14, 0.12), (0.04, 0.05, 0.03), k=0.02, mode="-", sym=True)
    n0 = len(m.faces)
    carve(m, rng, s, 1500, (-2.15, 0, 1.02), rot(z=-math.pi / 2), 1.05, 0.025, 0.0, "#8c8480", 0.01)
    for i in range(n0, len(m.faces)):
        f = m.faces[i]
        m.faces[i] = (f[0], f[1], tuple(mixc(mulc(IRONC, 1.5), RUST, 0.5 * smooth01(noise.noise(m.verts[q] * 6) * 1.6 + 0.3)) for q in f[0]), "metal_rust", f[4])
    for sy in (-1, 1):
        grid = [[V((-1.75 + 3.5 * i / 10, sy * (0.04 + 1.0 * t), 2.28 - 1.15 * t - 0.07 * math.sin(math.pi * t) + 0.04 * math.sin(i * 1.9 + t * 3))) for i in range(11)] for t in (0, 0.25, 0.5, 0.75, 1)]
        hc = G.hide_col(rng, "#a08c74")
        sheet(m, grid, "hide", lambda co, t: mulc(hc(co, t), 0.85 + 0.2 * (abs((co.x * 1.1) % 1 - 0.5) < 0.45)), 1.1, outward=lambda c, sy=sy: V((0, sy, 1)), back=C("#3c3026"), skip=(lambda i, j: (i, j) in ((6, 2), (7, 2), (6, 3), (7, 3), (2, 3))) if sy < 0 else None)
    for p, d in (((0.3, -0.65, 1.55), (0.1, 0.8, -0.6)), ((-0.9, -0.5, 1.75), (-0.1, 0.8, -0.7)), ((-0.5, -0.75, 1.4), (0.2, 0.9, -0.5))):
        arrow(m, rng, p, d)
    greens(m, rng, [(-1.0, 1.3, 0), (1.4, -1.3, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-1.6, 0, 1.6) for y in (-1, 1)], 22, 0.3)
    return m


def gen_war_shields(rng, v):
    """Where the shield wall stood: shields propped on stakes and spears, some split, arrows in them."""
    m = M()
    tints = ("#7c3a2c", "#4c5c64", "#8c7440", "#7c3a2c", "#4c5c64")
    for k in range(5):
        x = -1.5 + k * 0.74
        y = 0.12 * math.sin(k * 2)
        if k == 3:
            shield(m, rng, (x, -0.85, 0.06), (0.05, 0.02, 1), 0.42, tints[k], broken=True)
            continue
        lean = V((0.08 * math.sin(k * 3), -1, 0.35))
        shield(m, rng, (x, y, 0.5), lean, 0.43, tints[k], broken=k == 1)
        stake(m, rng, (x, y + 0.5, -0.1), (x, y + 0.02, 0.85), 0.03, 0.2, False)
        for _ in range(2 if k % 2 == 0 else 1):
            arrow(m, rng, (x + rng.uniform(-0.22, 0.22), y + 0.02, 0.5 + rng.uniform(-0.2, 0.2)), (rng.uniform(-0.2, 0.2), 1, rng.uniform(-0.6, -0.2)))
    for a, b in (((-1.1, 0.7, -0.1), (-1.0, -0.45, 1.7)), ((0.35, 0.8, -0.1), (0.45, -0.5, 1.75)), ((1.2, 0.7, -0.1), (1.35, -0.4, 1.6))):
        spear(m, rng, a, b)
    spear(m, rng, (-0.6, -1.2, 0.03), (0.9, -1.35, 0.05))
    helmet(m, rng, (0.2, -0.9, 0.03), 0.6, 0.5)
    skull(m, rng, (-1.2, -0.95, 0.08), 0.95, V((0.3, -1, 0)).normalized(), tilt=0.2)
    bone_stick(m, rng, (-0.9, -1.2, 0.03), (-0.55, -1.05, 0.03), 0.02)
    sword(m, rng, (1.3, -1.0, 0.05), (0.8, -0.4, 0.0), (0, 0, 1), 0.8)
    grass_foot(m, rng, [(x, y, 0) for x in (-1.6, -0.6, 0.5, 1.5) for y in (-0.6, 0.5)], 24, 0.3)
    return m


def gen_war_spears(rng, v):
    """Spears, arrows and a sword standing in the ground where the charge broke."""
    m = M()
    for k in range(9):
        a, r = k * 2.4, 0.35 + 0.16 * k
        p = on(a, r, -0.15)
        d = V((rng.uniform(-0.35, 0.35), rng.uniform(-0.1, 0.45), 1)).normalized()
        if k % 3 == 2:
            spear(m, rng, p + d * rng.uniform(0.7, 1.2), p, stub=True)
        else:
            spear(m, rng, p, p + d * rng.uniform(1.7, 2.2), head=k % 2 == 0)
    for k in range(13):
        p = on(rng.uniform(0, 6.28), rng.uniform(0.3, 1.7), -0.06)
        arrow(m, rng, p, (rng.uniform(-0.3, 0.1), rng.uniform(0.2, 0.6), -1), 0.66)
    sword(m, rng, (0.2, -0.75, 0.75), (0.15, 0.1, -1), ln=0.95)
    shield(m, rng, (-0.9, -0.85, 0.07), (0.1, -0.1, 1), 0.4, broken=True)
    helmet(m, rng, (0.85, -0.95, 0.02), 0.4, 0.6)
    s = M()
    L.ribs(s, rng, (0, 0, 0), 0.5, 0.75, 6, 0.0)
    into(m, s, (0.6, 0.5, -0.05), ID)
    skull(m, rng, (0.35, 0.05, 0.08), 1.0, V((-0.2, -1, 0)).normalized())
    grass_foot(m, rng, fern_spots(rng, 12, 0.3, 1.8), 34, 0.25)
    return m


def gen_war_pavilion(rng, v):
    """Commander's round pavilion, faded stripes, the entrance tied back."""
    m = M()
    r, h, top = 1.9, 1.75, 3.1
    n = 24
    red, pale = C("#7c3c30"), C("#b0a488")
    sd = V((rng.uniform(0, 50), 0, 0))

    def stripes(co, t):
        k = int((math.atan2(co.y, co.x) / math.tau + 0.5) * 12 + 0.001) % 2
        return mulc(mixc(red if k else pale, C("#5c563c"), 0.6 * smooth01(0.6 - co.z * 1.2 + noise.noise(co * 1.7 + sd))), 0.8 + 0.3 * noise.noise(co * 1.5 + sd))
    out = lambda c: V((c.x, c.y, 0.3))  # noqa: E731
    wall_ = [[on(i * math.tau / n, r * (1 + 0.025 * math.sin(i * math.pi)) * (1.03 - 0.05 * t), h * t) for i in range(n + 1)] for t in (0, 0.33, 0.66, 1)]
    door = lambda i, j: i in (17, 18)  # noqa: E731
    sheet(m, wall_, "canvas", stripes, 1.1, outward=out, back=C("#3c3028"), skip=door)
    roof = [[on(i * math.tau / n, r * 1.06 * (1 - t) ** 1.15 + 0.06, h - 0.04 + (top - h) * t ** 0.85 - (0.05 * abs(math.sin(i * math.pi / 2)) if t == 0 else 0)) for i in range(n + 1)] for t in (0, 0.2, 0.45, 0.7, 0.9, 1)]
    sheet(m, roof, "canvas", stripes, 1.1, outward=lambda c: V((c.x, c.y, 1)), back=C("#3c3028"))
    for i in range(n):  # the scalloped edge
        a, b = roof[0][i], roof[0][i + 1]
        c = mulc(pale if (i // 2) % 2 else red, 0.75)
        q = [a, b, (a + b) / 2 * 1.01 - UP * 0.22]
        for f in (q, q[::-1]):
            nn = (f[1] - f[0]).cross(f[2] - f[0]).normalized()
            m.face([m.v(p) for p in f], [(0, 0), (1, 0), (0.5, 1)], [c] * 3, "canvas", [nn] * 3)
    for sx, i in ((-1, 17), (1, 19)):
        e = on(i * math.tau / n, r)
        flap = [[e + UP * z, e * 1.08 + V((sx * -0.12, -0.12, z)), e * 1.1 + V((sx * (0.06 + 0.12 * abs(z - 0.8)), -0.2, z))] for z in (0.02, 0.5, 0.8, 1.2, h - 0.05)]
        cloth(m, rng, flap, "#8c7c64", out=lambda c: V((0, -1, 0)), dark=0.7)
    tube(m, [V((0, 0, top - 0.1)), V((0, 0, top + 0.55))], [0.035, 0.025], "bark_dead", sides=6, colfn=lambda f, th, co: C("#8c7c64"))
    standard(m, rng, (0, 0, top + 0.52), 0.7, 0.3, "#74342a", device=False, torn=0.3, sway=0.06)
    for k in range(8):
        a = (k + 0.5) * math.tau / 8
        p = on(a, r + 0.85)
        stake(m, rng, p - UP * 0.15, p * 1.02 + UP * 0.2, 0.03, 0.1, False)
        rope(m, p + UP * 0.15, on(a, r * 1.05, h), 0.009, 0.02)
    fur(m, rng, (0, -1.15, 0), 0, 0.5, 0.75, "#6c5846", 0.04)
    R.ball(m, V((0.1, 0.6, 0.95)), 0.1, C("#ffcf80"), "glow_flame", 1, 1)
    beam(m, rng, (-0.5, 0.5, 0.7), (0.6, 0.5, 0.7), 0.6, 0.05, UP, "#a08c74")
    for x in (-0.4, 0.5):
        beam(m, rng, (x, 0.5, 0), (x, 0.5, 0.68), 0.5, 0.06, V((1, 0, 0)), "#8c7c68")
    grass_foot(m, rng, fern_spots(rng, 14, 1.9, 2.2), 24, 0.25)
    return m


def gen_war_rack(rng, v):
    """Weapon rack: spears, axes, a sword, shields hung on its end."""
    m = M()
    for x in (-1.1, 1.1):
        for sy in (-1, 1):
            beam(m, rng, (x, sy * 0.42, -0.05), (x, 0, 1.35), 0.09, 0.08, V((1, 0, 0)), GREYWOOD)
    beam(m, rng, (-1.25, 0, 1.28), (1.25, 0, 1.28), 0.13, 0.1, UP, "#988a78")
    beam(m, rng, (-1.2, -0.3, 0.32), (1.2, -0.3, 0.32), 0.12, 0.09, UP, "#988a78")
    for k, x in enumerate((-0.9, -0.62, -0.2, 0.15, 0.5)):
        if k in (2, 4):
            h = 1.7
            tube(m, [V((x, -0.5, 0.02)), V((x, -0.08, h))], [0.02, 0.019], "bark_dead", sides=6, colfn=lambda f, th, co: C("#947c5c"), cap1="flat")
            p = V((x, -0.1, h - 0.14))
            plate(m, [p + V(q) for q in ((0.0, 0, 0.06), (0.1, 0, 0.08), (0.24, 0, 0.19), (0.27, 0, 0.0), (0.2, 0, -0.17), (0.08, 0, -0.05), (0, 0, -0.06))], (0, -1, 0.25), 0.01, "metal_rust", steel)
        else:
            spear(m, rng, (x, -0.5, 0.02), (x + 0.03, 0.02, 2.0))
    sword(m, rng, (0.85, -0.22, 1.02), (0.0, -0.22, -1), ln=0.85)
    shield(m, rng, (1.28, -0.2, 0.72), (0.9, -0.6, 0.1), 0.36, "#7c3a2c")
    shield(m, rng, (-0.35, -0.75, 0.33), (0.05, -1, 0.55), 0.38, "#4c5c64")
    helmet(m, rng, (-0.45, 0.0, 1.33), 0.2)
    helmet(m, rng, (0.3, 0.0, 1.33), -0.3)
    grass_foot(m, rng, [(-1.1, 0.2, 0), (1.1, 0.2, 0), (0, 0.2, 0)], 10, 0.25)
    return m


def gen_war_table(rng, v):
    """Field table with a map, held down by a dagger and a candle."""
    m = M()
    for k in range(4):
        beam(m, rng, (-0.95, -0.45 + k * 0.29, 0.86), (0.95, -0.45 + k * 0.29, 0.86), 0.28, 0.05, UP, "#a08e78")
    for x in (-0.7, 0.7):
        for sg in (-1, 1):
            beam(m, rng, (x, sg * 0.5, -0.02), (x, -sg * 0.4, 0.84), 0.08, 0.07, V((1, 0, 0)), "#8c7c68")
    grid = [[V((-0.55 + 1.1 * i / 6, -0.42 + 0.72 * j / 4, 0.892 + 0.02 * abs(math.sin(i * 0.9 + j)) + (0.05 if i in (0, 6) else 0))) for i in range(7)] for j in range(5)]

    def ink(co, t):
        k = abs(noise.noise(V((co.x * 3.1, co.y * 3.1, 4.0)))) < 0.05
        return mulc(C("#c4b088"), 0.55 if k else 0.9 + 0.2 * noise.noise(co * 7))
    sheet(m, grid, "canvas", ink, 0.8, outward=lambda c: UP, back=C("#8c7c5c"))
    for q in (((-0.4, -0.2), (-0.1, 0.05), (0.15, -0.05), (0.42, 0.18)), ((0.1, -0.35), (0.15, -0.05), (0.0, 0.22))):
        S3.strip(m, [V((x, y, 0.918)) for x, y in q], 0.008, "detail", lambda p, n: C("#5c2c1c"), 0.001, side=V((0.3, 1, 0)).normalized())
    S3.knife(m, (0.2, -0.1, 1.12), (0.1, 0.05, -1), 0.24)
    candle(m, rng, (-0.68, 0.25, 0.89), 0.16, 0.03)
    for p in ((-0.2, 0.1), (0.35, -0.2), (0.0, -0.25), (-0.35, -0.1)):
        lathe(m, (*p, 0.915), [(0, 0), (0.026, 0), (0.016, 0.03), (0.024, 0.05), (0, 0.08)], lambda co, n: C(rng.choice(["#8c3424", "#4c5c64"])), "detail", n=8)
    lathe(m, (0.72, 0.2, 0.89), [(0, 0), (0.05, 0), (0.02, 0.04), (0.02, 0.1), (0.055, 0.15), (0.06, 0.22), (0.045, 0.22), (0, 0.14)], lambda co, n: mulc(C("#8c7444"), 0.7 + 0.4 * max(0, n.z)), "metal_copper", n=12)
    tube(m, [V((-1.3, -0.5, -0.02)), V((-1.3, -0.5, 0.45))], [0.2, 0.19], "bark_oak", sides=11, colfn=lambda f, th, co: C("#a89c8c"), cap1="flat")
    beam(m, rng, (0.9, -1.0, 0.45), (1.55, -0.6, 0.45), 0.4, 0.04, UP, "#8c7c68")
    for p in ((0.95, -0.95), (1.45, -0.65)):
        beam(m, rng, (*p, 0), (*p, 0.43), 0.3, 0.05, V((0.8, 0.5, 0)), "#7c6e5c")
    crate(m, rng, (1.2, 0.5, 0), 0.25, 0.3)
    for k in range(3):
        lathe(m, (1.05 + k * 0.13, 0.4, 0.56), [(0, 0), (0.035, 0), (0.035, 0.45), (0, 0.45)], weathered(rng, "#c0ac84", 0), "canvas", n=8, axis=V((0.2 - k * 0.1, 0.9, 0.1 * k)))
    grass_foot(m, rng, fern_spots(rng, 5, 0.7, 1.2), 8, 0.2)
    return m


def gen_war_mantlet(rng, v):
    """Wheeled wall of planks with an arrow slit, stuck full of arrows."""
    m = M()
    s = M()
    for k in range(8):
        x = -1.05 + k * 0.3
        h = 1.95 + rng.uniform(-0.12, 0.1)
        if k in (3, 4):
            beam(s, rng, (x, 0, 0.12), (x, 0, 1.2), 0.285, 0.07, V((0, -1, 0)), GREYWOOD)
            beam(s, rng, (x, 0, 1.5), (x, 0, h), 0.285, 0.07, V((0, -1, 0)), GREYWOOD)
        else:
            beam(s, rng, (x, 0, 0.12), (x, 0, h), 0.285, 0.07, V((0, -1, 0)), GREYWOOD)
    for z in (0.45, 1.65):
        beam(s, rng, (-1.2, -0.06, z), (1.2, -0.06, z), 0.15, 0.05, V((0, -1, 0)), "#7c7064")
        for k in range(8):
            R.ball(s, V((-1.05 + k * 0.3, -0.09, z)), 0.025, C("#54443a"), "metal_rust", 0.7, 1)
    into(m, s, (0, 0, 0.05), rot(x=-0.22))
    for sx in (-0.85, 0.85):
        log_between(m, rng, (sx, 0.38, 1.5), (sx, 1.15, 0.05), 0.055, sides=7)
        log_between(m, rng, (sx, 0.05, 0.35), (sx, 0.95, 0.35), 0.05, sides=7)
        wheel(m, rng, (sx * 1.5, 0.15, 0.4), rot(z=math.pi / 2), 0.37)
    log_between(m, rng, (-1.4, 0.15, 0.4), (1.4, 0.15, 0.4), 0.045, sides=6)
    for k in range(8):
        x, z = rng.uniform(-1.0, 1.0), rng.uniform(0.5, 1.8)
        arrow(m, rng, (x, z * 0.22 + 0.0, z), (rng.uniform(-0.2, 0.2), 1, rng.uniform(-0.5, -0.1)))
    barrel(m, rng, (0.2, 0.95, 0), 0.22, 0.55, lid=False)
    for k in range(6):
        arrow(m, rng, (0.2 + rng.uniform(-0.1, 0.1), 0.95 + rng.uniform(-0.1, 0.1), 0.25), (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), -1), 0.65)
    grass_foot(m, rng, [(x, 0.0, 0) for x in (-1, 0, 1)], 14, 0.25)
    return m


def gen_war_drum(rng, v):
    """War drum on a frame, two sticks across it."""
    m = M()
    s = M()
    lathe(s, (0, 0, -0.38), [(0.5, 0), (0.6, 0.12), (0.63, 0.38), (0.6, 0.64), (0.5, 0.76)], lambda co, n: mulc(C("#7c3a2c"), 0.7 + 0.35 * noise.noise(co * 4) + 0.15 * (math.sin(math.atan2(co.y, co.x) * 16) > 0)), "planks", n=22)
    for z, sg in ((0.38, 1), (-0.38, -1)):
        lathe(s, (0, 0, z), [(0.53, -0.05 * sg), (0.525, 0.012 * sg), (0.3, 0.02 * sg), (0, 0.015 * sg)][::sg], lambda co, n: mixc(C("#bca888"), C("#7c6448"), smooth01(noise.noise(co * 5) * 1.5 + 0.3 * math.exp(-(co.x ** 2 + co.y ** 2) * 12))), "suede", n=22)
        S3.hoop(s, V((0, 0, z * 0.9)), 0.525, 0.05, 22, mulc(IRONC, 1.2), UP, 0.014, "metal_rust")
    for k in range(12):
        a, b = k * math.tau / 12, (k + 0.5) * math.tau / 12
        rope(s, on(a, 0.54, 0.33), on(b, 0.645, 0), 0.009, 0)
        rope(s, on(b, 0.645, 0), on(a, 0.54, -0.33), 0.009, 0)
    into(m, s, (0, 0, 1.0), rot(x=1.15))
    for sx in (-1, 1):
        beam(m, rng, (sx * 0.75, -0.55, -0.05), (sx * 0.7, 0.2, 1.45), 0.1, 0.1, V((sx, 0, 0)), GREYWOOD)
        beam(m, rng, (sx * 0.75, 0.6, -0.05), (sx * 0.7, -0.1, 1.2), 0.1, 0.1, V((sx, 0, 0)), "#8c8070")
    beam(m, rng, (-0.85, -0.3, 0.38), (0.85, -0.3, 0.38), 0.1, 0.1, UP, "#8c8070")
    beam(m, rng, (-0.85, 0.35, 0.4), (0.85, 0.35, 0.4), 0.1, 0.1, UP, "#8c8070")
    for x in (-0.16, 0.14):
        a, b = V((x, -0.95, 0.03)), V((x + 0.5, -0.85 - x, 0.05))
        tube(m, [a, b], [0.016, 0.014], "bark_dead", sides=6, colfn=lambda f, th, co: C("#a08868"))
        R.ball(m, b, 0.055, C("#8c7454"), "hide", 1.0, 1)
    skull(m, rng, (-0.71, 0.14, 1.52), 0.8, V((-0.1, -1, 0)).normalized(), horns=0.4)
    grass_foot(m, rng, [(-0.7, 0, 0), (0.7, 0, 0)], 8, 0.25)
    return m


def gen_war_dummy(rng, v):
    """Straw men for sword drill, one with a helmet, one in two pieces."""
    m = M()
    straw = lambda co, n: mulc(C("#7c683c"), 0.5 + 0.3 * abs(math.sin(co.z * 34)) + 0.25 * noise.noise(co * 12))  # noqa: E731

    def man(at, r3, whole):
        s = M()
        stake(s, rng, (0, 0, -0.3), (0, 0, 1.95 if whole else 1.15), 0.055, 0.2, False)
        lathe(s, (0, 0, 0.72), [(0, 0), (0.19, 0.02), (0.23, 0.14), (0.2, 0.3), (0.26, 0.52), (0.2, 0.68), (0, 0.72)] if whole else [(0, 0), (0.19, 0.02), (0.23, 0.14), (0.18, 0.3), (0, 0.4)], straw, "detail", n=14, bump=0.06)
        for z, r in ((0.86, 0.232), (1.02, 0.21)) + (((1.24, 0.262),) if whole else ()):
            S3.cord(s, (0, 0, z), UP, r, 2, 0.014, "#5c4830")
        if whole:
            log_between(s, rng, (-0.72, 0, 1.28), (0.72, 0, 1.3), 0.04, sides=6)
            for sx in (-1, 1):
                lathe(s, (sx * 0.2, 0, 1.29), [(0.06, 0), (0.1, 0.06), (0.085, 0.36), (0.05, 0.42), (0, 0.42)], straw, "detail", n=10, axis=V((sx, 0, 0)))
            lathe(s, (0, 0, 1.5), [(0, 0), (0.1, 0.02), (0.14, 0.14), (0.11, 0.26), (0, 0.3)], weathered(rng, "#806e4e", 0), "canvas", n=12, bump=0.08)
        for _ in range(16):
            o = on(rng.uniform(0, 6.28), 0.18, rng.uniform(0.75, 1.1 if not whole else 1.4))
            card(s, o, (V((o.x, o.y, rng.uniform(-0.2, 0.2)))).normalized(), UP, 0.22, 0.14, "grass_tall", C("#b09a5c"), normal=UP, segs=1)
        into(m, s, at, r3)
    man((-0.85, 0, 0), rot(x=0.05, y=-0.08, z=0.2), True)
    man((0.95, 0.25, 0), rot(x=-0.1, y=0.12), False)
    helmet(m, rng, (-0.85 - 0.14, -0.08, 1.68), 0.2, 0.05)
    shield(m, rng, (-0.2, -0.22, 1.2), (0.15, -1, 0.1), 0.3, "#7c3a2c")
    lathe(m, (0.75, -0.75, 0.16), [(0, 0), (0.2, 0.02), (0.24, 0.2), (0.2, 0.45), (0, 0.5)], straw, "detail", n=12, axis=V((1, 0.4, 0)), bump=0.08)
    for k in range(34):
        p = on(rng.uniform(0, 6.28), rng.uniform(0.2, 1.5), 0.02)
        card(m, p, V((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.1)).normalized(), UP, 0.3, 0.2, "grass_tall", C("#a08c58"), normal=UP, segs=1, face=UP)
    sword(m, rng, (0.1, -0.95, 0.7), (0.1, 0.1, -1), ln=0.8)
    return m


def gen_war_beacon(rng, v):
    """Signal fire: an iron basket of wood on a tripod of logs, with a ladder."""
    m = M()
    h = 3.0
    for k in range(3):
        a = k * math.tau / 3 + math.pi / 2
        log_between(m, rng, on(a, 1.15, -0.2), on(a, 0.3, h), 0.1, "bark_dead", log_col(rng, GREYWOOD, 0.3), 4, 0.02, ("flat", "flat"), 8)
        b = a + math.tau / 3
        for t in (0.35, 0.7):
            r = 1.15 + (0.3 - 1.15) * t
            log_between(m, rng, on(a, r, h * t), on(b, r, h * t), 0.055, sides=6)
    lathe(m, (0, 0, h - 0.06), [(0, 0), (0.5, 0.0), (0.5, 0.07), (0, 0.07)], weathered(rng, "#8c7c68", 0.2), "planks", n=14)
    iron = lambda f, th, co: mixc(IRONC, RUST, 0.4 + 0.5 * noise.noise(co * 8))  # noqa: E731
    for k in range(10):
        a = k * math.tau / 10
        tube(m, [on(a, 0.3, h), on(a, 0.44, h + 0.28), on(a, 0.56, h + 0.68)], [0.02, 0.018, 0.012], "metal_rust", sides=5, colfn=iron)
    for z, r in ((0.16, 0.39), (0.5, 0.52)):
        S3.hoop(m, V((0, 0, h + z)), r, 0.05, 18, RUST, UP, 0.012, "metal_rust")
    S3.coals(m, rng, (0, 0, h + 0.05), (0.33, 0.33, 0.28), 26, 0.09, 0.7)
    for k in range(7):
        a = k * math.tau / 7
        S3.char_log(m, rng, on(a, 0.36, h + 0.15), on(a + 2.4, 0.12, h + 0.95), 0.05)
    ladder(m, rng, (0.25, -1.75, -0.05), (0.05, -0.5, h), 0.46, 9)
    for k in range(12):
        billet(m, rng, (1.5, -0.2 + (k % 4) * 0.28, 0.14 * (k // 4)), math.pi / 2, 0.13, 0.5)
    greens(m, rng, [(-1.3, 0.2, 0)])
    grass_foot(m, rng, fern_spots(rng, 7, 0.8, 1.4), 16, 0.25)
    return m


# ================================================================ hex_*  witches

def gen_hex_hut(rng, v):
    """Witch's hut: a crooked cabin held up by the roots of the stump it grew on, a light in its round window."""
    m = M()
    z = 1.25
    for k in range(9):
        a = k * math.tau / 9 + 0.15
        r = rng.uniform(1.9, 2.4)
        pts = [on(a, 0.5, z + 0.1), on(a + 0.1, 1.15, z - 0.05), on(a + 0.16, r * 0.8, z * 0.45), on(a + 0.1, r, -0.15)]
        L.gnarl(m, rng, pts, 0.26, 0.09, "#7c7062", 8, 0.5, 0.14)
    L.gnarl(m, rng, [V((0, 0, -0.2)), V((0, 0, 0.6)), V((0, 0, z))], 0.75, 0.95, "#7c7062", 12, 0.6, 0.1)
    s = M()
    w, h = 1.25, 1.75
    n = 7
    for a in range(4):
        q = rot(z=a * math.pi / 2)
        log_between(s, rng, q @ V((-w, -w, -0.1)), q @ V((-w * 1.1, -w * 1.1, h)), 0.09, sides=7)
        for i in range(n):
            t = -w + (i + 0.5) * 2 * w / n
            if a == 0 and i in (4, 5):
                beam(s, rng, (t, -w, 1.5), (t * 1.08, -w * 1.08, h), 0.36, 0.04, V((0, -1, 0)), "#746858")
                continue
            lo, hi = q @ V((t, -w, 0)), q @ V((t * 1.08, -w * 1.08, h))
            if a == 0 and i in (1, 2):
                beam(s, rng, lo, lo.lerp(hi, 0.36), 0.35, 0.04, q @ V((0, -1, 0)), "#746858")
                beam(s, rng, lo.lerp(hi, 0.84), hi, 0.35, 0.04, q @ V((0, -1, 0)), "#746858")
                continue
            beam(s, rng, lo, hi, 0.35, 0.04, q @ V((0, -1, 0)), rng.choice(["#746858", "#80725f", "#695e50"]), bevel=0.005)
    for i in range(8):
        beam(s, rng, (-w + (i + 0.5) * 2 * w / 8, -w - 0.5, 0.0), (-w + (i + 0.5) * 2 * w / 8, w, 0.0), 0.3, 0.05, UP, "#8c7e6c")
    win = V((-0.53, -1.32, 1.06))
    R.ball(s, win + V((0, 0.16, 0)), 0.2, C("#ffb860"), "glow_flame", 1.0, 2)
    for q in (rot(y=0), rot(y=math.pi / 2)):
        tube(s, [win + q @ V((-0.36, 0, 0)), win + q @ V((0.36, 0, 0))], [0.022] * 2, "bark_dead", sides=5, colfn=lambda f, th, co: C("#4c4238"))
    ds = M()
    for k in range(3):
        beam(ds, rng, (0.12 + k * 0.22, 0, 0.04), (0.12 + k * 0.22, 0, 1.46), 0.21, 0.04, V((0, -1, 0)), "#8c7a64")
    for zz in (0.35, 1.15):
        beam(ds, rng, (0.02, -0.04, zz), (0.66, -0.04, zz), 0.09, 0.03, V((0, -1, 0)), "#5c5246")
    into(s, ds, (0.36, -1.27, 0.03), rot(z=-0.75))
    place(s, _bm_box((0.34, 0.01, 0.72), 0), "detail", (0.71, -1.1, 0.75), (0, 0, 0), C("#1c120c"))
    tip = V((0.35, 0.15, 3.9))
    rows = []
    for t in (0, 0.18, 0.4, 0.62, 0.82, 1):
        r = 1.78 * (1 - t) ** 1.15 + 0.05
        c = V((0, 0, h - 0.18)).lerp(tip, t) + V((0.25 * math.sin(t * 3), 0, 0))
        rows.append([c + V((math.cos(a) * r * (1 + 0.14 * abs(math.sin(2 * a))), math.sin(a) * r * (1 + 0.14 * abs(math.sin(2 * a))), 0.05 * math.sin(a * 5))) for a in [k * math.tau / 20 for k in range(21)]])
    sd = V((rng.uniform(0, 50), 0, 0))
    sheet(s, rows, "thatch", lambda co, t: mixc(mulc(C("#9c8c74"), 0.7 + 0.4 * noise.noise(co * 1.6 + sd)), C("#54642e"), 0.8 * smooth01(noise.noise(co * 1.1 + sd) * 1.7 + 0.35)), 1.2, outward=lambda c: V((c.x, c.y, 0.8)), back=C("#2c231b"))
    for k in range(34):
        p = rows[0][k % 20].lerp(rows[0][k % 20 + 1], rng.random())
        d = V((p.x, p.y, -0.9)).normalized()
        card(s, p - d * 0.12, d, rand_unit(rng), rng.uniform(0.3, 0.5), 0.4, "grass_tall", mulc(C("#7c6c48"), rng.uniform(0.6, 1)), normal=UP, segs=1, face=facing(UP, rng))
    for j in range(6):
        S3.stone(s, rng, (-0.85 - 0.02 * j, 0.45, 1.8 + j * 0.24), (0.19, 0.17, 0.12), 0.1 * j, None, 0.5, 0.03, 0.06)
    into(m, s, (0, 0, z), rot(x=0.03, y=-0.08))
    for k in range(5):
        beam(m, rng, (0.4, -1.75 - k * 0.2, z - 0.1 - k * 0.25), (1.05, -1.72 - k * 0.2, z - 0.1 - k * 0.25), 0.22, 0.05, UP, "#8c7e6c")
    for x in (0.38, 1.07):
        log_between(m, rng, (x, -1.6, z), (x, -2.8, -0.05), 0.045, sides=6)
    for x, ln in ((-1.0, 0.5), (-0.15, 0.7), (1.35, 0.6)):
        p = V((x, -1.75, z + 1.7))
        rope(m, p, p - UP * ln, 0.008, 0)
        (S3.herb_bundle(m, rng, p - UP * ln, 0.3) if x < -0.5 else beast(m, rng, p - UP * (ln + 0.08), 0.7, V((0, -1, 0)), 0.2) if x > 0 else lantern(m, rng, p - UP * (ln + 0.15), 0.9))
    ivy(m, rng, (-1.2, -1.1, 2.6), 0.3, 7)
    for p, q in (((-1.9, -1.3), 0.2), ((1.9, -0.9), 0.16), ((-2.1, -0.9), 0.12)):
        mushroom(m, rng, (*p, 0), q * 2, q, "#6c2c22", 0.15, spots="#a89c84")
    greens(m, rng, fern_spots(rng, 5, 2.1, 2.6))
    grass_foot(m, rng, fern_spots(rng, 10, 1.7, 2.5), 22, 0.3)
    return m


def gen_hex_cauldron(rng, v):
    """Great cauldron over embers, its brew glowing green."""
    m = M()
    S3.coals(m, rng, (0, 0, 0.02), (0.6, 0.6, 0.12), 34, 0.08, 0.6)
    for k in range(8):
        a = k * math.tau / 8
        rock(m, rng, (0.24, 0.19, 0.17), on(a, 0.85), 0.2, rot(z=a), 2, "#8c9094", 4)
    for k in range(4):
        a = k * math.tau / 4 + 0.5
        S3.char_log(m, rng, on(a, 0.95, 0.1), on(a, 0.1, 0.15), 0.07)
    S3.pot(m, (0, 0, 0.36), 0.62, C("#3c8c2c"), "detail")
    water(m, (0, 0, 0.36 + 0.62 * 1.2), 0.5, "#28641c", 18)
    for i in range(len(m.faces)):
        f = m.faces[i]
        if f[3] == "gloss_water":
            m.faces[i] = (f[0], f[1], f[2], "glow_brew2", f[4])
    for _ in range(9):
        a, r = rng.uniform(0, 6.28), rng.uniform(0, 0.4)
        R.ball(m, on(a, r, 1.1), rng.uniform(0.03, 0.08), C("#4c9430"), "glow_brew2", 0.7, 1)
    for k in range(3):
        a = k * math.tau / 3 + 0.5
        stake(m, rng, on(a, 1.15, -0.1), on(a + math.pi, 0.07, 2.35), 0.045, 0.1, False)
    for sx in (-1, 1):
        tube(m, [V((sx * 0.56, 0, 1.2)), V((sx * 0.3, 0, 1.7)), V((0, 0, 2.1))], [0.014] * 3, "metal_rust", sides=5, colfn=lambda f, th, co: IRONC)
    tube(m, [V((0.2, -0.1, 0.9)), V((0.65, -0.35, 1.75))], [0.025, 0.022], "bark_dead", sides=6, colfn=lambda f, th, co: C("#a08868"), cap1="flat")
    beast(m, rng, (0, -0.1, 2.15), 1.0, V((0, -1, 0)), 0.15)
    for x, y, c in ((-1.15, -0.65, "green"), (-1.35, -0.45, "violet"), (-1.0, -0.8, "red")):
        S3.flask(m, (x, y, 0.0), 0.1, c, 0.6)
    skull(m, rng, (1.05, -0.75, 0.08), 0.95, V((-0.2, -1, 0)).normalized())
    bone_stick(m, rng, (1.2, -0.45, 0.03), (1.5, -0.6, 0.03), 0.02)
    S3.herb_bundle(m, rng, (0.45, -0.3, 1.45), 0.24)
    return m


def gen_hex_charms(rng, v):
    """Gate of bent boughs hung with charms: rings of twigs, bones, feathers, bits of glowing stone."""
    m = M()
    for sx in (-1, 1):
        pts = [V((sx * 1.15, 0, -0.2)), V((sx * 1.2, 0.03, 0.8)), V((sx * 1.05, -0.03, 1.6)), V((sx * 0.65, 0, 2.25)), V((sx * -0.1, 0.04 * sx, 2.5))]
        L.gnarl(m, rng, pts, 0.085, 0.035, "#8c7e6c", 8, 0.4, 0.1)
        for p, d in ((pts[2], (sx, 0.1, 0.8)), (pts[3], (sx * 0.5, -0.2, 1))):
            twig(m, rng, p, p + V(d).normalized() * 0.5, 0.025)
    spots = [(-0.85, 1.95, 0.5), (-0.5, 2.3, 0.75), (-0.12, 2.48, 0.45), (0.28, 2.42, 0.85), (0.62, 2.2, 0.5), (0.92, 1.85, 0.6)]
    for k, (x, z, ln) in enumerate(spots):
        p = V((x, 0, z))
        q = p - UP * ln
        rope(m, p, q, 0.006, 0)
        if k % 3 == 0:  # hoop with a web of string
            r = 0.17
            c = q - UP * r
            S3.hoop(m, c, r, 0.02, 14, C("#8c7454"), V((0, 1, 0)), 0.014, "detail")
            for i in range(5):
                a = i * math.pi / 5
                o = V((math.cos(a), 0, math.sin(a))) * r
                rope(m, c - o, c + o, 0.003, 0)
            R.ball(m, c, 0.035, C("#9cf0e0"), "glow_cap", 1, 1)
            for i in (-1, 0, 1):
                f0 = c + V((i * 0.09, 0, -r))
                rope(m, f0, f0 - UP * 0.1, 0.004, 0)
                R.blade(m, f0 - UP * 0.1, V((i * 0.1, 0, -1)).normalized(), V((0, -1, 0)), 0.24, 0.06, "feather", C("#6c6458"), C("#b0a48c"))
        elif k % 3 == 1:
            bone_stick(m, rng, q + V((-0.15, 0, 0)), q + V((0.15, 0, 0.03)), 0.017)
            bone_stick(m, rng, q + V((-0.1, 0, -0.14)), q + V((0.12, 0, -0.12)), 0.014)
            rope(m, q, q - UP * 0.3, 0.005, 0)
            L.shard(m, rng, q - UP * 0.28, (0, 0, -1), 0.16, 0.03)
        else:
            beast(m, rng, q - UP * 0.08, 0.6, V((0.15, -1, 0)).normalized(), 0.2)
    for x in (-1.2, 1.25):
        for k in range(4):
            rock(m, rng, (0.17, 0.14, 0.12), (x + rng.uniform(-0.2, 0.2), rng.uniform(-0.25, 0.25), 0), 0.6, subdiv=2)
        candle(m, rng, (x * 0.85, -0.25, 0), 0.15, 0.035)
    ivy(m, rng, (-0.9, 0, 1.9), 0.2, 5)
    greens(m, rng, [(-1.5, 0.2, 0), (1.5, 0.3, 0)])
    grass_foot(m, rng, [(-1.2, 0, 0), (1.2, 0, 0)], 12, 0.3)
    return m


def gen_hex_ring(rng, v):
    """Ring of candles about a sign drawn in ash, a horned skull on a stone in the middle."""
    m = M()
    r = 1.35
    ash = C("#a8a498")
    z = UP * 0.034
    ring_ = [on(k * math.tau / 40, r) + z for k in range(41)]
    S3.strip(m, ring_, 0.035, "detail", lambda p, n: mulc(ash, 0.8 + 0.5 * noise.noise(p * 8)), 0.001)
    S3.strip(m, [p * 0.82 for p in ring_], 0.02, "detail", lambda p, n: mulc(ash, 0.8 + 0.5 * noise.noise(p * 8)), 0.001)
    pts = [on(k * math.tau * 3 / 7 + math.pi / 2, r * 0.82) + z * 1.1 for k in range(8)]
    S3.strip(m, pts, 0.022, "detail", lambda p, n: ash, 0.001)
    for k in range(7):
        a = k * math.tau / 7 + math.pi / 2
        for q in range(rng.randint(1, 3)):
            p = on(a + rng.uniform(-0.07, 0.07), r + rng.uniform(-0.08, 0.14), 0.01)
            candle(m, rng, p, rng.uniform(0.08, 0.24), rng.uniform(0.03, 0.045))
    block(m, rng, (0, 0, 0.14), (0.36, 0.3, 0.17), 0.3, 0.2)
    skull(m, rng, (0, -0.05, 0.44), 1.35, V((0, -1, 0)), horns=1.0)
    for a in (0.8, 2.3, 4.0, 5.4):
        bone_stick(m, rng, on(a, 0.55, 0.04), on(a + 0.4, 0.75, 0.04), 0.018)
    lathe(m, (0.42, -0.45, 0.02), [(0, 0), (0.07, 0), (0.13, 0.07), (0.12, 0.085), (0, 0.04)], lambda co, n: mulc(C("#8c7444"), 0.6 + 0.4 * max(0, n.z)), "metal_copper", n=12)
    S3.knife(m, (-0.5, -0.5, 0.03), (0.6, -0.3, 0))
    grass_foot(m, rng, fern_spots(rng, 12, 1.75, 2.0), 22, 0.15)
    return m


def gen_hex_effigy(rng, v):
    """Figures bound of twigs: a tall one with antlers (v1), a wheel with three small ones hanging (v2)."""
    m = M()
    if v == 0:
        J = {"hip": V((0, 0, 1.15)), "neck": V((0, -0.06, 2.1)), "l": V((-0.45, 0, 0)), "r": V((0.42, 0.05, 0)), "hl": V((-1.0, -0.3, 1.75)), "hr": V((0.95, -0.35, 2.3)), "el": V((-0.62, 0, 1.75)), "er": V((0.6, -0.05, 1.8)), "sl": V((-0.3, 0, 2.0)), "sr": V((0.3, 0, 2.0))}

        def limb(a, b, r, n):
            a, b = J[a] if isinstance(a, str) else V(a), J[b] if isinstance(b, str) else V(b)
            for _ in range(n):
                o, p = rand_unit(rng) * r, rand_unit(rng) * r * 0.7
                d = (b - a).normalized()
                twig(m, rng, a + o - d * rng.uniform(0, 0.12), b + p + d * rng.uniform(0, 0.18), rng.uniform(0.014, 0.028), rng.choice(["#8c7c68", "#786a58", "#9c8c74"]))
            for t in (0.25, 0.7):
                S3.cord(m, a.lerp(b, t), b - a, r * 1.05, 2, 0.011, "#5c4830")
        limb("hip", "l", 0.1, 9)
        limb("hip", "r", 0.1, 9)
        limb("hip", "neck", 0.17, 16)
        for a, b in (("sl", "el"), ("el", "hl"), ("sr", "er"), ("er", "hr"), ("sl", "sr")):
            limb(a, b, 0.07, 6)
        for h in ("hl", "hr"):
            for _ in range(5):
                twig(m, rng, J[h], J[h] + (rand_unit(rng) * 0.7 + UP * 0.4).normalized() * 0.28, 0.012)
        beast(m, rng, (0, -0.15, 2.4), 1.5, V((0, -1, 0)), 0.15)
        L.antlers(m, rng, (0, -0.02, 2.45), 0, 1.25)
        for sx in (-1, 1):
            R.ball(m, V((sx * 0.125, -0.24, 2.45)), 0.03, C("#9cf0e0"), "glow_cap", 1, 1)
        for k in range(7):
            tufts(m, rng, [V((rng.uniform(-0.35, 0.35), 0.06, rng.uniform(1.7, 2.1)))], 0.4, C("#6c6a3c"))
    else:
        stake(m, rng, (0, 0.1, -0.3), (0.04, 0.1, 2.6), 0.075, 0.3, False)
        c = V((0.04, 0, 2.45))
        r = 0.85
        for q in range(3):
            tube(m, [c + V((math.cos(a) * r, rng.uniform(-0.04, 0.04), math.sin(a) * r)) * rng.uniform(0.97, 1.04) for a in [k * math.tau / 14 for k in range(14)]] + [c + V((r, 0, 0))], [0.02] * 15, "bark_dead", sides=5, colfn=lambda f, th, co: C("#8c7c64"))
        for k in range(4):
            a = k * math.pi / 4
            o = V((math.cos(a), 0, math.sin(a))) * r
            twig(m, rng, c - o * 1.08, c + o * 1.08, 0.024)
        beast(m, rng, c + V((0, -0.1, 0)), 1.0, V((0, -1, 0)), 0.1)
        for x, ln in ((-0.6, 0.5), (0.04, 0.65), (0.68, 0.45)):
            p = V((c.x + x * 0.95, 0, c.z - math.sqrt(max(0, r * r - x * x)) + 0.02))
            q = p - UP * ln * 0.6
            rope(m, p, q, 0.006, 0)
            for a, b in (((0, 0, 0), (0, 0, -0.3)), ((-0.15, 0, -0.1), (0.15, 0, -0.1)), ((0, 0, -0.28), (-0.12, 0, -0.5)), ((0, 0, -0.28), (0.12, 0, -0.5))):
                for _ in range(3):
                    twig(m, rng, q + V(a) + rand_unit(rng) * 0.015, q + V(b) + rand_unit(rng) * 0.015, 0.012)
            S3.cord(m, q - UP * 0.1, UP, 0.03, 3, 0.007)
            S3.cord(m, q - UP * 0.27, UP, 0.03, 3, 0.007)
            R.ball(m, q + UP * 0.02, 0.055, C("#a8946c"), "canvas", 1.1, 1)
    for k in range(6):
        rock(m, rng, (0.2, 0.17, 0.14), on(k * 1.05, 0.6 if v == 0 else 0.35), 0.6, subdiv=2)
    skull(m, rng, (0.35, -0.75, 0.08), 0.9, V((0.1, -1, 0)).normalized())
    grass_foot(m, rng, fern_spots(rng, 6, 0.4, 0.9), 14, 0.2)
    return m


def gen_hex_drying(rng, v):
    """Herbs, roots and mushrooms hung to dry under a strip of thatch, a mortar on the stump."""
    m = M()
    for x in (-1.25, 1.25):
        stake(m, rng, (x, 0.0, -0.2), (x * 0.98, 0.0, 2.2), 0.06, 0.3, False)
        twig(m, rng, (x, 0, 1.5), (x * 0.65, 0, 2.1), 0.035)
    log_between(m, rng, (-1.5, 0, 2.15), (1.5, 0, 2.18), 0.05, sides=6)
    for z in (1.35, 1.85):
        log_between(m, rng, (-1.3, -0.04, z), (1.3, -0.04, z), 0.025, sides=5)
    for sy in (-1, 1):
        thatched(m, rng, (0, -sy * 0.05, 2.5), (0, sy * 0.6, 2.12), 3.0, 0.1)
    cells = ("lance", "heart", "jagged", "feather", "broad")
    for k in range(9):
        x = -1.08 + k * 0.27
        if k % 4 == 2:
            for q in range(5):
                at = V((x, -0.06, 1.78 - q * 0.08))
                lathe(m, at, [(0.06, -0.012), (0.045, 0.02), (0, 0.032)], lambda co, n: C("#8c6c48"), "detail", n=8, axis=V((0.1, -0.5, 0.8)))
            rope(m, (x, -0.04, 1.85), (x, -0.06, 1.42), 0.004, 0)
        else:
            S3.herb_bundle(m, rng, (x, -0.06, 1.84), rng.uniform(0.3, 0.42), cells[k % 5], rng.choice([("#6f8a46", "#58743c"), ("#8a7c46", "#a08c54"), ("#7c5c6c", "#6c7c4c")]))
    for k in range(8):
        S3.herb_bundle(m, rng, (-1.05 + k * 0.3, -0.06, 1.34), rng.uniform(0.2, 0.3), cells[(k + 2) % 5], ("#8a7c46", "#6f7a46"), 10)
    tube(m, [V((0.75, -0.75, -0.05)), V((0.75, -0.75, 0.5))], [0.27, 0.25], "bark_oak", sides=12, colfn=W.bark_col(rng, "#b0a494", moss=0.4, height=2), cap1="flat")
    lathe(m, (0.75, -0.75, 0.51), [(0, 0), (0.07, 0), (0.06, 0.03), (0.12, 0.13), (0.1, 0.13), (0, 0.06)], W.rock_colour(rng, 0, "#a4a8a8"), "granite", n=12)
    tube(m, [V((0.75, -0.75, 0.57)), V((0.86, -0.82, 0.78))], [0.028, 0.02], "granite", sides=7, colfn=lambda f, th, co: C("#9ca0a0"), cap1="flat", cap_mat="detail")
    s2 = weathered(rng, "#8c7450", 0)
    for x, y in ((-0.7, -0.7), (-0.2, -0.85)):
        lathe(m, (x, y, 0), [(0, 0.02), (0.18, 0.0), (0.24, 0.2), (0.21, 0.2), (0.16, 0.07), (0, 0.07)], s2, "thatch", n=14)
        for _ in range(10):
            card(m, V((x, y, 0.12)) + rand_unit(rng) * 0.08, (UP + rand_unit(rng)).normalized(), rand_unit(rng), 0.2, 0.16, "clover", leafc("fern", rng), normal=UP, segs=1)
    greens(m, rng, [(1.5, 0.3, 0)])
    grass_foot(m, rng, [(-1.2, 0, 0), (1.2, 0, 0), (0, 0.2, 0)], 12, 0.25)
    return m


def gen_hex_bottles(rng, v):
    """Dead tree with bottles on its twigs; what is caught in them glows."""
    m = M()
    pts = [V((0, 0, -0.25)), V((0.03, 0, 0.5)), V((-0.06, 0.03, 1.1)), V((0.05, 0, 1.7)), V((0.0, 0.05, 2.3)), V((0.1, 0.0, 2.8))]
    L.gnarl(m, rng, pts, 0.24, 0.07, "#7c7062", 11, 0.4, 0.12, "broken")
    W.add_roots(m, rng, V((0, 0, 0.08)), 0.24, 6, 0.9, "bark_dead")
    cols = (("#1c5c2c", "glow_brew2"), ("#1c4c5c", "gloss_berry"), ("#6c4414", "gloss_berry"), ("#1c6c5c", "glow_ancient"), ("#4c2440", "gloss_berry"))
    k = 0
    for i, a, ln in ((2, 0.3, 1.0), (2, 3.3, 1.1), (3, 1.9, 1.0), (3, 5.0, 1.05), (4, 0.9, 0.8), (4, 3.9, 0.85), (3, 2.8, 0.9), (4, 5.9, 0.7)):
        d = V((math.cos(a), math.sin(a), 0.75))
        b = path(pts[i], d, ln, 4, rng, 0.2, up=0.4)
        tube(m, b, taper(5, 0.06, 0.016), "bark_dead", sides=6, colfn=lambda f, th, co: C("#8c8070"))
        for q, w in ((b[4], (b[4] - b[3]).normalized()), (b[2], (V((-d.y, d.x, 0.7))).normalized())):
            e = q + w * 0.22
            twig(m, rng, q, e, 0.014)
            hue, mat = cols[k % 5]
            k += 1
            ax = (-w if rng.random() < 0.3 else w)
            at = e + w * 0.14
            lathe(m, at, [(0, -0.15), (0.055, -0.145), (0.062, -0.1), (0.06, 0.03), (0.024, 0.09), (0.02, 0.15), (0.028, 0.16), (0, 0.16)], lambda co, n, hue=hue: mulc(C(hue), 0.55 + 0.5 * max(0, n.z)), mat, n=10, axis=-ax)
    for x, y in ((0.45, -0.4), (-0.4, -0.5), (0.1, -0.65)):
        S3.flask(m, (x, y, 0.0), 0.09, rng.choice(["green", "amber", "violet"]), 0.5)
    candle(m, rng, (-0.15, -0.5, 0), 0.12)
    greens(m, rng, [(0.7, 0.3, 0), (-0.7, 0.2, 0)])
    grass_foot(m, rng, fern_spots(rng, 6, 0.3, 0.8), 14, 0.2)
    return m


def gen_hex_masks(rng, v):
    """Posts with carved masks; they look towards whoever comes."""
    m = M()

    def mask(at, tilt, s, kind, tint):
        q = M()
        n, k = 20, 26
        seed = V((rng.uniform(0, 50), 0, 0))
        grid = []
        for j in range(k + 1):
            zz = j / k * 2 - 1
            w = (0.34 if kind != 1 else 0.28) * max(0.0, 1 - abs(zz) ** 2.6) ** 0.5 + 0.015
            row = []
            for i in range(n + 1):
                x = i / n * 2 - 1
                y = -0.2 * math.cos(x * 1.45)
                g = lambda cx, cz, sx, sz: math.exp(-((abs(x) - cx) / sx) ** 2 - ((zz - cz) / sz) ** 2)  # noqa: E731
                y -= 0.12 * math.exp(-(x / 0.16) ** 2 - ((zz + 0.02) / 0.3) ** 2) + 0.05 * g(0.45, 0.38, 0.35, 0.08)
                y += 0.13 * g(0.42, 0.2, 0.2, 0.11) + 0.12 * math.exp(-(x / (0.4 if kind else 0.22)) ** 2 - ((zz + 0.52) / (0.08 if kind else 0.16)) ** 2)
                row.append(V((x * w, y, zz * 0.52)))
            grid.append(row)
        c = C(tint)

        def col(co, t):
            x, zz = co.x / 0.34, co.z / 0.52
            hole = max(math.exp(-((abs(x) - 0.38) / 0.2) ** 2 - ((zz - 0.2) / 0.11) ** 2), math.exp(-(x / (0.36 if kind else 0.2)) ** 2 - ((zz + 0.52) / (0.07 if kind else 0.14)) ** 2))
            band = 0.6 * (abs(math.sin(zz * 9 + abs(x) * 4)) > 0.9)
            return mixc(mixc(mulc(c, 0.8 + 0.3 * noise.noise(co * 8 + seed)), C("#6c2c20") if kind == 1 else C("#b8ac90"), band), C("#0e0a08"), min(1, hole * 1.9))
        sheet(q, grid, "timber", col, 0.9, outward=lambda c_: V((0, -1, 0)), back=mulc(c, 0.4))
        if kind == 0:
            L.antlers(q, rng, (0, 0.0, 0.38), 0, 0.8)
        elif kind == 1:
            for sx in (-1, 1):
                tube(q, [V((sx * 0.14, -0.05, 0.42)), V((sx * 0.34, -0.08, 0.6)), V((sx * 0.36, -0.14, 0.88))], [0.05, 0.04, 0.006], "bone", sides=7, colfn=lambda f, th, co: mixc(C("#8c7c64"), C("#3c3026"), f))
        else:
            for i in range(9):
                a = math.pi * (i + 0.5) / 9
                R.blade(q, V((math.cos(a) * 0.28, 0.02, 0.2 + math.sin(a) * 0.3)), V((math.cos(a), 0, math.sin(a) + 0.2)).normalized(), V((0, -1, 0)), 0.42, 0.1, "feather", C("#5c4c3c"), C("#a88c5c"))
        for sx in (-1, 1):
            R.ball(q, V((sx * 0.125, -0.12, 0.105)), 0.022, C("#ffcf80"), "glow_flame", 1, 1)
        for i in range(9):
            p = V((-0.2 + i * 0.05, -0.02, -0.42))
            card(q, p, V((0, -0.05, -1)), V((1, 0, 0)), 0.4, 0.16, "grass_tall", C("#7c6c44"), normal=V((0, -1, 0.4)), segs=1)
        into(m, q, at, tilt, s)
    for (x, y, h, t), kind, tint in zip(((0, 0.15, 2.0, 0.0), (-0.95, 0.0, 1.35, -0.2), (0.9, -0.05, 1.5, 0.22)), (0, 1, 2), ("#b4a084", "#9c8870", "#a88c60")):
        stake(m, rng, (x * 0.9, y + 0.08, -0.25), (x, y + 0.08, h + 0.25), 0.07, 0.3, False)
        mask((x, y - 0.06, h), rot(x=-0.06, z=t), 1.15 if kind == 0 else 0.95, kind, tint)
        S3.cord(m, (x, y + 0.08, h - 0.35), UP, 0.085, 3, 0.014, "#5c4830")
    for k in range(5):
        rock(m, rng, (0.2, 0.16, 0.14), (-1.1 + k * 0.52, 0.1, 0), 0.6, subdiv=2)
    candle(m, rng, (0.35, -0.4, 0), 0.14)
    candle(m, rng, (-0.4, -0.45, 0), 0.2)
    greens(m, rng, [(-1.4, 0.3, 0), (1.4, 0.3, 0)])
    grass_foot(m, rng, [(x, 0, 0) for x in (-1, 0, 1)], 14, 0.25)
    return m


def gen_hex_altar(rng, v):
    """Witch's stump: an open book, a crystal, bottles, wax over everything."""
    m = M()
    tube(m, [V((0, 0, -0.1)), V((0, 0, 0.12)), V((0, 0, 0.5)), V((0.02, 0, 0.85))], [0.72, 0.58, 0.5, 0.52], "bark_oak", sides=18, colfn=W.bark_col(rng, "#a89c8e", moss=0.6, base_dark=0.5, height=1.5), rfn=lambda i, th: 1 + 0.07 * math.sin(th * 7), cap1="flat")
    W.add_roots(m, rng, V((0, 0, 0.1)), 0.55, 7, 1.2, "bark_oak")
    S3.book(m, rng, (0.0, -0.18, 0.865), math.pi, 1.5)
    L.shard(m, rng, (0.02, 0.22, 0.83), (0.05, 0, 1), 0.42, 0.075)
    L.shard(m, rng, (0.12, 0.25, 0.83), (0.35, 0.1, 1), 0.24, 0.05)
    for x, y, h in ((-0.34, 0.12, 0.18), (-0.26, 0.24, 0.1), (0.38, 0.02, 0.14), (0.3, -0.28, 0.08)):
        candle(m, rng, (x, y, 0.86), h, 0.035)
        a = math.atan2(y, x)
        tube(m, [V((x, y, 0.875)), on(a, 0.5, 0.86), on(a, 0.535, 0.75 - h)], [0.035, 0.025, 0.008], "detail", sides=5, colfn=lambda f, th, co: C("#b8a884"))
    S3.flask(m, (-0.38, -0.2, 0.86), 0.08, "violet", 0.6)
    skull(m, rng, (0.75, -0.55, 0.08), 1.0, V((-0.1, -1, 0)).normalized())
    S3.flask(m, (-0.75, -0.6, 0), 0.11, "green", 0.5)
    S3.flask(m, (-0.95, -0.45, 0), 0.09, "red", 0.6)
    for a, zz in ((-0.5, 0.3), (-0.8, 0.5), (3.6, 0.35), (3.9, 0.6)):
        at, n = L.hit(m, on(a, 3, zz), -on(a, 1))
        shelf(m, rng, at, on(a, 1), 0.16)
    for x, y, q in ((0.9, 0.2, 0.12), (0.75, 0.45, 0.08), (-0.85, 0.3, 0.1)):
        mushroom(m, rng, (x, y, 0), q * 2.2, q, "#4c3a5c", 0.15, spots="#a89cac")
    greens(m, rng, [(-1.0, 0.6, 0), (1.1, 0.7, 0)])
    grass_foot(m, rng, fern_spots(rng, 7, 0.7, 1.1), 14, 0.2)
    return m


# ================================================================ dell_*  the forest's own wonders

def gen_dell_nest(rng, v):
    """Nest of something with a wingspan: boughs woven round speckled eggs."""
    m = M()
    blob(m, rng, (0, 0, 0), (1.35, 1.35, 0.35), lambda co, n: mulc(C("#54442f"), 0.7 + 0.6 * noise.noise(co * 6)), wob=0.15, sub=3)
    for k in range(130):
        a = rng.uniform(0, math.tau)
        t = rng.random()
        r = 1.1 + 0.55 * t + rng.uniform(-0.08, 0.08)
        z = 0.1 + 0.62 * t ** 0.8 * rng.uniform(0.75, 1.1)
        d = rng.uniform(0.3, 0.6)
        twig(m, rng, on(a - d, r * 1.02, z + rng.uniform(-0.12, 0.12)), on(a + d, r * 1.02, z + rng.uniform(-0.1, 0.16)), rng.uniform(0.018, 0.045), rng.choice(["#8c7c68", "#74685a", "#a09078", "#685c4e"]), 4)
    for k in range(60):
        p = on(rng.uniform(0, 6.28), rng.uniform(0.1, 1.15), 0.3)
        card(m, p, V((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.25)).normalized(), UP, 0.45, 0.3, "grass_tall", mulc(C("#a08c58"), rng.uniform(0.7, 1)), normal=UP, segs=1, face=UP)
    for p, ax in (((-0.35, -0.1, 0.4), (0.2, -0.2, 1)), ((0.35, 0.1, 0.4), (-0.4, 0.1, 1)), ((0.0, -0.5, 0.36), (0.9, 0.3, 0.4))):
        sd = V((rng.uniform(0, 40), 0, 0))
        lathe(m, p, [(0, -0.3), (0.08, -0.29), (0.14, -0.26), (0.2, -0.19), (0.23, -0.12), (0.245, -0.05), (0.245, 0.02), (0.23, 0.11), (0.2, 0.2), (0.155, 0.28), (0.1, 0.34), (0, 0.38)], lambda co, n: mixc(C("#8c9480"), C("#3c342a"), smooth01(noise.noise(co * 11 + sd) * 4 - 0.4)), "detail", n=22, axis=V(ax))
    for k in range(6):
        plate(m, [V((0.35, 0.75, 0.42)) + rand_unit(rng) * 0.13 for _ in range(3)], rand_unit(rng), 0.006, "detail", lambda q, n: C("#8c9480"))
    for a, r in ((0.5, 1.5), (2.4, 1.75), (4.4, 1.6), (5.3, 1.9)):
        R.blade(m, on(a, r, 0.06), V((math.cos(a + 1), math.sin(a + 1), 0.1)).normalized(), UP, 0.75, 0.17, "feather", C("#4c4034"), C("#a08c6c"), bend=0.2)
    bone_stick(m, rng, (0.7, -1.75, 0.04), (1.15, -1.6, 0.04), 0.03)
    L.ribs(m, rng, (-1.3, -1.55, -0.05), 0.8, 0.6, 5, 0.3)
    grass_foot(m, rng, fern_spots(rng, 8, 1.5, 1.9), 14, 0.2)
    return m


def gen_dell_anthill(rng, v):
    """Anthill taller than a man, heaped of needles round an old stump."""
    m = M()
    sd = V((rng.uniform(0, 50), 0, 0))
    blob(m, rng, (0, 0, 0), (1.5, 1.4, 1.75), lambda co, n: mixc(mulc(C("#4c3a28"), 0.6 + 0.6 * noise.noise(co * 14 + sd) + 0.2 * noise.noise(co * 3)), C("#2c2018"), smooth01(noise.noise(co * 3.2 + sd) * 4 - 1.6)), wob=0.14, sub=5, power=1.15, uv=0.35)
    for _ in range(70):
        a = rng.uniform(0, 6.28)
        at, n = L.hit(m, on(a, 4, rng.uniform(0.1, 1.5)), -on(a, 1))
        twig(m, rng, at + rand_unit(rng) * 0.03, at + (rand_unit(rng) + n * 0.4).normalized() * rng.uniform(0.15, 0.35), 0.009, "#8c6c48", 3)
    for a, z in ((-1.2, 0.55), (-1.9, 0.9), (-0.6, 1.05), (0.4, 0.7)):
        at, n = L.hit(m, on(a, 4, z), -on(a, 1))
        place(m, _bm_cyl(0.07, 0.02, 10, None, 0), "detail", at, tuple(n.to_track_quat("Z", "Y").to_euler()), C("#0c0806"))
    log_between(m, rng, (0.3, 0.6, 0.4), (0.75, 0.95, 2.1), 0.2, "bark_dead", log_col(rng, GREYWOOD, 0.5), 4, 0.05, ("flat", "broken"), 9)
    ants = [on(-1.5 + 0.02 * k, 1.25 + k * 0.05, 0.02) + V((0.06 * math.sin(k * 0.7), 0, 0)) for k in range(16)]
    for p in ants:
        lathe(m, p, [(0, 0), (0.012, 0.012), (0.006, 0.024), (0.016, 0.045), (0, 0.06)], lambda co, n: C("#1c120e"), "detail", n=5, axis=V((0.1, 1, 0.05)))
    greens(m, rng, [(-1.5, 0.6, 0), (1.6, 0.2, 0), (0.1, 1.6, 0)])
    grass_foot(m, rng, fern_spots(rng, 9, 1.4, 1.8), 20, 0.2)
    return m


def gen_dell_ring(rng, v):
    """Fairy ring: pale and red mushrooms in a circle, lights in the grass inside it."""
    m = M()
    n = 17
    for k in range(n):
        a = k * math.tau / n + rng.uniform(-0.08, 0.08)
        r = 1.7 + rng.uniform(-0.12, 0.12)
        s = rng.uniform(0.09, 0.2)
        if k % 4 == 1:
            R.glowcap(m, rng, on(a, r, -0.03), s * 2.6, s * 1.1, UP + rand_unit(rng) * 0.2)
        else:
            mushroom(m, rng, on(a, r), s * 2.1, s, "#6c2820" if k % 3 else "#a08c6c", 0.15, spots="#b0a48c" if k % 3 else None)
    for _ in range(40):
        a, r = rng.uniform(0, 6.28), math.sqrt(rng.random()) * 1.4
        card(m, on(a, r, -0.03), (UP + rand_unit(rng) * 0.5).normalized(), rand_unit(rng), rng.uniform(0.2, 0.35), 0.35, "clover" if rng.random() < 0.6 else "grass_tall", leafc("fern", rng, 0.12), normal=UP, segs=1, face=facing(UP, rng))
    for _ in range(12):
        a, r = rng.uniform(0, 6.28), rng.uniform(0.1, 1.3)
        z = rng.uniform(0.15, 0.35)
        twig(m, rng, on(a, r), on(a, r, z), 0.005, "#6c8c54", 3)
        R.ball(m, on(a, r, z + 0.02), 0.026, C("#9cf0e0"), "glow_cap", 1.2, 1)
    tube(m, [V((0, 0, -0.1)), V((0, 0, 0.26))], [0.3, 0.26], "bark_oak", sides=12, colfn=W.bark_col(rng, "#a89c8e", moss=0.8, height=1), cap1="flat")
    for p in ((-0.08, 0.05), (0.1, -0.06)):
        R.ball(m, V((*p, 0.31)), 0.05, C("#8c3424"), "detail", 0.9, 1)
    greens(m, rng, fern_spots(rng, 3, 1.9, 2.1))
    return m


def gen_dell_arch(rng, v):
    """Living gate: two old trees leant together long ago and grew into one arch, hung with moss."""
    m = M()
    top = V((0.1, 0, 3.15))
    for sx in (-1, 1):
        pts = [V((sx * 1.9, 0.05 * sx, -0.3)), V((sx * 1.85, 0, 0.5)), V((sx * 1.6, 0.1, 1.4)), V((sx * 1.15, 0.05, 2.25)), V((sx * 0.55, -0.05, 2.9)), top + V((-sx * 0.35, 0.12 * sx, 0.12)), top + V((-sx * 0.95, 0.2 * sx, 0.5)), top + V((-sx * 1.3, 0.25 * sx, 1.1))]
        L.gnarl(m, rng, pts, 0.5, 0.15, "#94897a", 13, 0.65, 0.1, "broken")
        W.add_roots(m, rng, V((sx * 1.9, 0, 0.1)), 0.5, 6, 1.4, "bark_oak")
        for i, a in ((3, 0.6), (4, 2.2), (5, -0.8)):
            d = V((sx * math.cos(a) * 0.8, math.sin(a), 0.7)).normalized()
            tube(m, path(pts[i], d, 1.0, 4, rng, 0.2, up=0.3), taper(5, 0.1, 0.02), "bark_dead", sides=6, colfn=lambda f, th, co: C("#8c8070"))
    for t in range(17):
        a = math.pi * (t + 0.5) / 17
        p = V((math.cos(a) * 1.6, rng.uniform(-0.2, 0.2), 0.9 + math.sin(a) * 1.95))
        for _ in range(2):
            card(m, p + rand_unit(rng) * 0.15, V((0.05, 0, -1)), rand_unit(rng), rng.uniform(0.5, 1.0), 0.4, "ivy", leafc("deep", rng, 0.15), normal=(UP + V((0, -0.6, 0))).normalized(), segs=2, face=V((0, -1, 0.3)))
    for x, z in ((-1.5, 1.35), (1.55, 1.2), (-1.75, 0.8), (1.75, 1.6)):
        at, n = L.hit(m, (x, -3, z), (0, 1, 0))
        shelf(m, rng, at, (0, -1, 0), 0.22)
    for p in ((-1.3, -0.6), (1.25, -0.65), (2.4, -0.3)):
        mushroom(m, rng, (*p, 0), 0.3, 0.14, "#8c5c34", 0.2)
    greens(m, rng, [(-2.4, 0.4, 0), (2.4, 0.5, 0), (-1.6, -0.8, 0), (1.7, 0.8, 0), (0.2, 0, 3.3)])
    grass_foot(m, rng, [(x, y, 0) for x in (-2.1, 2.1) for y in (-0.6, 0.6)], 18, 0.3)
    return m


def gen_dell_lodge(rng, v):
    """Beavers' lodge of peeled sticks and mud, gnawed stumps beside it."""
    m = M()
    blob(m, rng, (0, 0.2, 0), (1.7, 1.5, 1.0), lambda co, n: mulc(C("#4c3c2c"), 0.7 + 0.6 * noise.noise(co * 5)), wob=0.14, sub=3)
    for k in range(120):
        a = rng.uniform(0, 6.28)
        r = math.sqrt(rng.random())
        at, n = L.hit(m, (math.cos(a) * r * 1.75, 0.2 + math.sin(a) * r * 1.55, 5), (0, 0, -1))
        if at.z > 2:
            continue
        out = V((math.cos(a), math.sin(a), 0))
        d = (UP * 0.6 - out * 0.8 + rand_unit(rng) * 0.9).normalized()
        ln = rng.uniform(0.5, 1.2)
        p = at + rand_unit(rng) * 0.05
        twig(m, rng, p - d * ln * 0.5, p + d * ln * 0.5, rng.uniform(0.025, 0.06), rng.choice(["#b0a088", "#8c7c68", "#a09078", "#74685a"]), 5)
    place(m, _bm_cyl(0.32, 0.06, 14, None, 0), "detail", (0.1, -1.3, 0.22), (math.pi / 2 - 0.5, 0, 0), C("#0c0907"))
    for x, y, h in ((-1.9, -0.9, 0.5), (1.95, -0.6, 0.42)):
        tube(m, [V((x, y, -0.1)), V((x, y, h * 0.5)), V((x, y, h * 0.8)), V((x, y, h + 0.12))], [0.19, 0.16, 0.12, 0.02], "bark_birch", sides=11, colfn=lambda f, th, co: C("#c8b48c") if f > 0.5 else C("#c8c4bc"))
        for _ in range(12):
            p = V((x, y, 0.015)) + on(rng.uniform(0, 6.28), rng.uniform(0.2, 0.5))
            d, e = rand_unit(rng) * 0.05, rand_unit(rng) * 0.03
            d.z = e.z = 0
            q = [p - d - e, p + d - e, p + d + e, p - d + e]
            if (q[1] - q[0]).cross(q[2] - q[0]).z < 0:
                q = q[::-1]
            m.face([m.v(b) for b in q], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#ccb48c")] * 4, "detail", [UP] * 4)
    log_between(m, rng, (-2.2, -1.5, 0.12), (-0.5, -1.75, 0.12), 0.12, "bark_birch", lambda f, th, co: C("#c8c4bc"), 4, 0.03, ("point", "flat"), 10)
    greens(m, rng, [(1.6, 1.2, 0), (-1.7, 1.0, 0)])
    grass_foot(m, rng, fern_spots(rng, 10, 1.7, 2.1), 20, 0.25)
    return m


def gen_dell_balance(rng, v):
    """Rocking stone: a boulder the ice left standing on the tip of another."""
    m = M()
    rock(m, rng, (1.6, 1.3, 0.95), (0, 0, 0.22), 0.75, ID, 4, cuts=7)
    z = strike(m, (0.05, 0.05, 6), (0, 0, -1))[0].z
    rock(m, rng, (0.5, 0.45, 0.36), (0.05, 0.05, z + 0.1), 0.4, ID, 3)
    s = M()
    rock(s, rng, (1.6, 1.2, 0.85), (0, 0, 0), 0.75, rot(x=0.05, y=0.12), 4, cuts=8)
    z = strike(m, (0.05, 0.05, 6), (0, 0, -1))[0].z
    low = strike(s, (0, 0, -6), (0, 0, 1))[0].z
    into(m, s, (0.05, 0.05, z - low - 0.07), ID)
    for k in range(6):
        rock(m, rng, (0.4, 0.32, 0.25), on(k * 1.05 + 0.3, 1.6), 0.8, subdiv=2)
    tops = [L.hit(m, (rng.uniform(-0.9, 1.1), rng.uniform(-0.6, 0.6), 6), (0, 0, -1))[0] for _ in range(16)]
    tufts(m, rng, tops, 0.35)
    greens(m, rng, [tops[0] - UP * 0.04, (-1.6, 0.5, 0), (1.7, 0.3, 0)])
    W.add_roots(m, rng, tops[1], 0.04, 3, 0.4, "bark_dead")
    ivy(m, rng, tops[2], 0.4, 7)
    grass_foot(m, rng, fern_spots(rng, 10, 1.4, 1.9), 22, 0.25)
    return m


def gen_dell_antlers(rng, v):
    """Where the old stags go: a heap of shed antlers and skulls about a mossy stone."""
    m = M()
    rock(m, rng, (0.6, 0.5, 0.55), (0, 0.3, 0.15), 0.8)
    blob(m, rng, (0, 0, 0), (1.2, 1.0, 0.35), turf(rng, 0.7), wob=0.15, sub=3)
    for k in range(13):
        a = k * 2.4
        r = 0.15 + 0.07 * k
        s = M()
        L.antlers(s, rng, (0, 0, 0), 0, rng.uniform(1.1, 1.7))
        into(m, s, on(a, r, 0.28 - 0.015 * k), rot(z=rng.uniform(0, 6.28)) @ rot(x=rng.uniform(-1.4, 1.0), y=rng.uniform(-0.8, 0.8)))
    s = M()
    beast(s, rng, (0, 0, 0), 1.9, V((0, -1, 0)), 0.0, False)
    L.antlers(s, rng, (0, 0.1, 0.05), 0, 1.9)
    into(m, s, (0, 0.0, 0.95), rot(x=-0.1, z=0.15))
    beast(m, rng, (0.75, -0.75, 0.12), 1.2, V((0.4, -1, 0)).normalized(), 0.0, False)
    beast(m, rng, (-0.85, -0.6, 0.12), 1.1, V((-0.6, -1, 0)).normalized(), 0.0, False)
    greens(m, rng, [(-1.2, 0.5, 0), (1.2, 0.5, 0)])
    grass_foot(m, rng, fern_spots(rng, 10, 0.6, 1.3), 22, 0.2)
    return m


def gen_dell_bees(rng, v):
    """Lightning-split trunk full of wild honeycomb."""
    m = M()
    n, k = 14, 18
    h, r = 3.0, 0.62
    seed = V((rng.uniform(0, 50), 0, 0))
    bark = W.bark_col(rng, "#a89c8e", moss=0.6, base_dark=0.5, height=h)
    out, ins = [], []
    for i in range(n + 1):
        t = i / n
        a_, b_ = [], []
        for j in range(k + 1):
            a = -math.pi / 2 + j * math.tau / k
            fl = 1 + 0.6 * max(0, 1 - t * h / 0.7) ** 2 * (0.4 + abs(math.cos(a * 3 + 1)))
            z = -0.15 + (h + 0.15 + 0.9 * noise.noise(V((math.cos(a) * 1.6, math.sin(a) * 1.6, 3)) + seed)) * t
            q = r * fl * (1 - 0.2 * t) * (1 + 0.08 * noise.noise(V((math.cos(a), math.sin(a), z)) * 2 + seed))
            a_.append(on(a, q, z))
            b_.append(on(a, r * (0.74 - 0.1 * t), z))
        out.append(a_)
        ins.append(b_)
    split = lambda i, j: 3 <= j <= 10 and (i in (0, k - 1) or (5 <= j <= 8 and i in (1, k - 2)))  # noqa: E731
    sheet(m, out, "bark_oak", lambda co, t: bark(t, 0, co), 1.2, outward=lambda c: V((c.x, c.y, 0)), skip=split)
    sheet(m, ins, "bark_dead", lambda co, t: mulc(C("#7c6044"), 0.35 + 0.3 * t), 1.2, outward=lambda c: V((-c.x, -c.y, 0)), skip=split)
    for j in range(k):
        q = [out[-1][j], out[-1][j + 1], ins[-1][j + 1], ins[-1][j]]
        m.face([m.v(p) for p in q], [(0, 0), (0.3, 0), (0.3, 0.2), (0, 0.2)], [C("#a89070")] * 4, "bark_dead", [UP] * 4)
    W.add_roots(m, rng, V((0, 0, 0.1)), 0.6, 7, 1.6, "bark_oak")
    for x in (-0.24, -0.08, 0.08, 0.24):  # the combs
        top = 1.95 + rng.uniform(-0.1, 0.05)
        ln = rng.uniform(0.7, 1.1)
        grid = [[V((x + 0.03 * math.sin(t * 5 + x * 9), -0.42 + 0.5 * u, top - ln * t * (1 - 0.5 * (u - 0.45) ** 2))) for u in (0, 0.25, 0.5, 0.75, 1)] for t in (0, 0.25, 0.5, 0.75, 1)]
        sheet(m, grid, "glow_gold2", lambda co, t: mulc(C("#d89c34"), 0.5 + 0.4 * (math.sin(co.z * 70) * math.sin(co.y * 70) > 0)), 0.4, outward=lambda c: V((1, -0.3, 0)), back=C("#8c5c1c"))
        e = grid[-1][0]
        tube(m, [e + V((0, -0.01, 0.2)), e + V((0, -0.015, 0.05)), e + V((0, -0.015, -0.12 - rng.uniform(0, 0.15)))], [0.03, 0.02, 0.012], "gloss_resin2", sides=6, colfn=lambda f, th, co: C("#d89024"), cap1="flat", cap_mat="gloss_resin2")
    for _ in range(24):
        R.ball(m, V((rng.uniform(-0.6, 0.6), -0.75 + rng.uniform(-0.3, 0.1), rng.uniform(0.7, 2.2))), 0.014, C("#c08c20"), "detail", 1.2, 1)
    p, ln = V((0.4, 0.1, 2.3)), 1.3
    tube(m, path(p, (0.9, 0.2, 0.6), ln, 5, rng, 0.15), taper(6, 0.15, 0.04), "bark_dead", sides=7, colfn=lambda f, th, co: C("#9a8e80"), cap1="broken", rng=rng)
    greens(m, rng, fern_spots(rng, 4, 0.9, 1.4))
    grass_foot(m, rng, fern_spots(rng, 8, 0.8, 1.3), 18, 0.2)
    return m


def gen_dell_burrow(rng, v):
    """Badgers' sett under the roots of a leaning stump: three dark holes, thrown-out earth."""
    m = M()
    blob(m, rng, (0, 0.5, 0), (2.0, 1.5, 1.05), turf(rng, 0.95), wob=0.16, power=0.85)
    for x, r in ((-0.75, 0.34), (0.35, 0.42), (1.3, 0.26)):
        at, n = L.hit(m, (x, -4, 0.38), (0, 1, 0))
        n = (n + V((0, -1, 0.1))).normalized()
        q = n.to_track_quat("Z", "Y").to_matrix()
        s = M()
        lathe(s, (0, 0, 0), [(r * 1.35, -0.1), (r * 1.2, 0.1), (r * 0.97, 0.11), (r * 0.85, 0.04)], lambda co, nn: mulc(EARTH, 0.55 + 0.4 * noise.noise(co * 7)), "detail", n=14, bump=0.12, seed=x)
        lathe(s, (0, 0, 0), [(r * 0.95, 0.05), (0, 0.051)], lambda co, nn: C("#070504"), "detail", n=14)
        into(m, s, at, q)
        blob(m, rng, (x * 1.05, at.y - 0.6, -0.03), (r * 1.5, r * 1.2, 0.16), lambda co, nn: mulc(C("#5c4834"), 0.7 + 0.5 * noise.noise(co * 8)), wob=0.2, sub=3)
    c = V((0.2, 0.7, 0.95))
    tube(m, [c - UP * 0.3, c + V((0.05, 0, 0.3)), c + V((0.16, 0.05, 1.0))], [0.5, 0.38, 0.32], "bark_oak", sides=14, colfn=W.bark_col(rng, "#a89c8e", moss=0.7, height=2.5), cap1="broken", rng=rng)
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * 0.42
        pts = [c + on(a, 0.3, 0.1)]
        for q in (0.8, 1.3, 1.75, 2.2):
            hh, _ = L.hit(m, (c.x + math.cos(a) * q, c.y + math.sin(a) * q * 0.9, 5), (0, 0, -1))
            pts.append(hh + UP * 0.04 if hh.z < 3 else V((c.x + math.cos(a) * q, c.y + math.sin(a) * q * 0.9, 0.02)))
        tube(m, pts, taper(5, 0.13, 0.025), "bark_oak", sides=7, colfn=lambda f, th, co: mulc(C("#a08e7a"), 0.7 + 0.3 * f))
    bone_stick(m, rng, (-0.4, -1.75, 0.04), (-0.1, -1.65, 0.04), 0.018)
    beast(m, rng, (0.95, -1.7, 0.1), 0.7, V((0.2, -1, 0)).normalized())
    top = [h[0] for h in (strike(m, (rng.uniform(-1.6, 1.6), rng.uniform(0.0, 1.6), 6), (0, 0, -1)) for _ in range(22)) if h]
    tufts(m, rng, [p for p in top if p.z < 1.2], 0.4)
    greens(m, rng, [(-1.9, -0.2, 0), (2.0, 0.0, 0), (0.2, 2.0, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 1.8, 2.2), 16, 0.25)
    return m


def gen_dell_shell(rng, v):
    """Fossil of a coiled shell as wide as a cart wheel, half out of its rock."""
    m = M()
    rock(m, rng, (1.5, 0.75, 1.0), (0, 0.65, 0.55), 0.65, rot(x=-0.2), 4, cuts=7)
    s = M()
    n = 110
    pts, rad = [], []
    for k in range(n + 1):
        a = k / n * math.tau * 2.6
        r = 0.09 * math.exp(0.145 * a)
        pts.append(V((math.cos(a) * r, 0, math.sin(a) * r)))
        rad.append(0.035 + r * 0.33)
    rc = W.rock_colour(rng, 0.25, "#c8b89c")
    i_ = lambda f: f * n * 0.95  # noqa: E731  the ribs
    tube(s, pts, rad, "granite", sides=12, colfn=lambda f, th, co: mulc(rc(co, V((0, -1, 0.1))), (0.4 + 0.6 * abs(math.sin(i_(f))))  * (0.8 + 0.25 * math.cos(th))), rfn=lambda i, th: 0.9 + 0.16 * abs(math.sin(i * 0.95)), cap1="flat", cap_mat="detail")
    into(m, s, (0.0, -0.08, 0.98), rot(x=-0.22, y=0.5), 0.92)
    for x, z, k in ((1.1, 0.3, 0.2), (-1.15, 0.35, 0.16), (-0.95, 1.25, 0.12)):
        h = strike(m, (x * 0.8, -4, z), (0, 1, 0))
        if h:
            into(m, s, h[0], rot(x=-0.2, y=rng.uniform(0, 6), z=-0.3 * x), k)
    rubble(m, rng, 7, 0, -0.7, 1.2, 0.3, 0.17)
    ivy(m, rng, (0.6, 0.4, 1.6), 0.4, 8)
    greens(m, rng, [(-1.6, 0.0, 0), (1.6, 0.1, 0), (0.3, 1.6, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 1.2, 1.7), 18, 0.2)
    return m


def gen_dell_twins(rng, v):
    """Two dead trunks wound round each other like dancers."""
    m = M()
    h = 4.2
    for q in (0, 1):
        pts = []
        for k in range(17):
            t = k / 16
            a = q * math.pi + t * 5.2
            r = 0.42 * (1 - 0.45 * math.sin(math.pi * min(1, t * 1.1))) + 0.9 * max(0, t - 0.72) ** 1.3 * 3
            pts.append(on(a, r, -0.3 + (h + 0.3) * t))
        L.gnarl(m, rng, pts, 0.4, 0.13, "#948878" if q else "#a09484", 12, 0.6, 0.12, "broken")
        for i, ln in ((11, 0.9), (13, 1.2), (14, 0.8)):
            d = V((pts[i].x, pts[i].y, 0.25)).normalized()
            b = path(pts[i], d, ln, 4, rng, 0.2, up=0.4)
            tube(m, b, taper(5, 0.1, 0.02), "bark_dead", sides=6, colfn=lambda f, th, co: C("#94887a"), cap1="broken", rng=rng)
    W.add_roots(m, rng, V((0, 0, 0.1)), 0.65, 9, 2.0, "bark_dead")
    for k in range(6):
        a = -1.6 + rng.uniform(-1, 1)
        at, n = L.hit(m, on(a, 4, 0.6 + k * 0.35), -on(a, 1))
        if at.length < 3.5:
            shelf(m, rng, at, on(a, 1), rng.uniform(0.14, 0.24))
    ivy(m, rng, (0.2, -0.4, 2.6), 0.3, 8)
    greens(m, rng, fern_spots(rng, 5, 0.9, 1.5))
    grass_foot(m, rng, fern_spots(rng, 8, 0.8, 1.5), 18, 0.25)
    return m


R.OWN.update({
    "glow_brew2": ("detail", False, 0.0, 0.3, "#2c9018", 0.3),
    "glow_gold2": ("detail", False, 0.0, 0.4, "#d08018", 0.25),
    "gloss_resin2": ("detail", False, 0.0, 0.12, "#a05808", 0.25),
})

F.SETS = [
    ("lore_eye", gen_lore_eye, 1), ("lore_dolmen", gen_lore_dolmen, 2), ("lore_barrow", gen_lore_barrow, 1), ("lore_spring", gen_lore_spring, 2), ("lore_stair", gen_lore_stair, 1),
    ("lore_hand", gen_lore_hand, 1), ("lore_sword", gen_lore_sword, 1), ("lore_serpent", gen_lore_serpent, 1), ("lore_moon", gen_lore_moon, 1), ("lore_bowl", gen_lore_bowl, 1),
    ("lore_beast", gen_lore_beast, 2), ("lore_bell", gen_lore_bell, 1), ("lore_lantern", gen_lore_lantern, 1), ("lore_crystal", gen_lore_crystal, 1),
    ("folk_mill", gen_folk_mill, 1), ("folk_cellar", gen_folk_cellar, 1), ("folk_oven", gen_folk_oven, 1), ("folk_smoker", gen_folk_smoker, 1), ("folk_chapel", gen_folk_chapel, 1),
    ("folk_bridge", gen_folk_bridge, 2), ("folk_wagon", gen_folk_wagon, 2), ("folk_stall", gen_folk_stall, 1), ("folk_grind", gen_folk_grind, 1), ("folk_treehouse", gen_folk_treehouse, 1),
    ("folk_dovecote", gen_folk_dovecote, 1), ("folk_canoe", gen_folk_canoe, 1), ("folk_nets", gen_folk_nets, 1), ("folk_trough", gen_folk_trough, 1), ("folk_pillory", gen_folk_pillory, 1),
    ("folk_millstones", gen_folk_millstones, 1), ("folk_pottery", gen_folk_pottery, 1),
    ("war_banner", gen_war_banner, 2), ("war_graves", gen_war_graves, 1), ("war_catapult", gen_war_catapult, 1), ("war_ram", gen_war_ram, 1), ("war_shields", gen_war_shields, 1),
    ("war_spears", gen_war_spears, 1), ("war_pavilion", gen_war_pavilion, 1), ("war_rack", gen_war_rack, 1), ("war_table", gen_war_table, 1), ("war_mantlet", gen_war_mantlet, 1),
    ("war_drum", gen_war_drum, 1), ("war_dummy", gen_war_dummy, 1), ("war_beacon", gen_war_beacon, 1),
    ("hex_hut", gen_hex_hut, 1), ("hex_cauldron", gen_hex_cauldron, 1), ("hex_charms", gen_hex_charms, 1), ("hex_ring", gen_hex_ring, 1), ("hex_effigy", gen_hex_effigy, 2),
    ("hex_drying", gen_hex_drying, 1), ("hex_bottles", gen_hex_bottles, 1), ("hex_masks", gen_hex_masks, 1), ("hex_altar", gen_hex_altar, 1),
    ("dell_nest", gen_dell_nest, 1), ("dell_anthill", gen_dell_anthill, 1), ("dell_ring", gen_dell_ring, 1), ("dell_arch", gen_dell_arch, 1), ("dell_lodge", gen_dell_lodge, 1),
    ("dell_balance", gen_dell_balance, 1), ("dell_antlers", gen_dell_antlers, 1), ("dell_bees", gen_dell_bees, 1), ("dell_burrow", gen_dell_burrow, 1), ("dell_shell", gen_dell_shell, 1),
    ("dell_twins", gen_dell_twins, 1),
]

if __name__ == "__main__":
    F.main()
