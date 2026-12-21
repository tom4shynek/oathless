"""The three mines near home (copper, iron, coal): everything a working mine has, in the Wildwood's weathered style.

  mine_adit       the way into the hill, timbered, rails coming out (1 copper: green-stained rock, 2 iron: rust, 3 coal: black)
  mine_collapse   an old adit fallen in and boarded up
  mine_headframe  a timber tower with its wheel over a shaft
  mine_winch      a hand windlass over a small shaft, bucket on the rope
  mine_cart       ore cart on its piece of rails (1 copper, 2 iron, 3 coal)
  mine_rails      rails, 3 m to a piece (1 straight, 2 the end with its stop, 3 bent in rubble)
  mine_crate      open crates full of ore (1 copper, 2 iron, 3 coal)
  mine_heap       heaps of ore waiting (1 copper, 2 iron, 3 coal)
  mine_vein       a rock face with a great vein in it (1 copper, 2 iron, 3 coal)
  mine_spoil      the grey spoil heap, a plank run up it (1 with a barrow, 2 low and wide)
  mine_chute      a trough on trestles pouring ore into a cart
  mine_barrow     a wheelbarrow of ore (1 standing, 2 tipped)
  mine_shed       the miners' lean-to (1 tools and crates, 2 bunks and a fire)
  mine_tools      picks, shovels and buckets (1 on a rack, 2 left in a heap)
  mine_props      stacked pit props (1 round logs, 2 sawn planks)
  mine_bloomery   the iron mine's clay furnace with its bellows and slag
  mine_charcoal   the coal mine's smoking charcoal clamp, sacks of coal
  mine_wash       the copper mine's washing sluice
  mine_sign       a board at the way in (1 copper, 2 iron, 3 coal)
  mine_lamp       a post with two lanterns

Built from the kit's granite, timber, planks and rust, the ore from resources3d's minerals. Fronts face -Y (= Godot +Z).

  Blender -b --factory-startup --python tools/blender/mines.py -- [only=mine_adit]
-> assets/source_models/wildwood/<family>_<nn>.gltf (+ catalog.json)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest_finds as F  # noqa: E402  (first: it sets the kit's folders)
import forest_finds2 as F2  # noqa: E402
import locations as L  # noqa: E402
import resources3d as R  # noqa: E402
import stations3d as S3  # noqa: E402
from forest_finds import ID, barrel, crate, disc, fern_spots, into, sack, wheel  # noqa: E402
from forest_finds2 import EARTH, ladder, turf  # noqa: E402
from goblin_camp import grass_foot, rope  # noqa: E402
from items3d import lathe  # noqa: E402
from locations import lantern, mound, rock, rot, timber  # noqa: E402
from mathutils import Vector, noise  # noqa: E402
from stations3d import beam  # noqa: E402
from wildwood import C, M, UP, mixc, mulc, smooth01, tube  # noqa: E402
from wildwood_build import _bm_box, _bm_cyl, log_between, log_col, place, weathered  # noqa: E402

V = Vector
X = V((1, 0, 0))
Y = V((0, 1, 0))
KINDS = ["copper", "iron", "coal"]
# per ore: lump material, its shades, the stain it leaves on the rock round it, the rock's tint
ORE = {
    "copper": ("metal_copper", ["#c47446", "#a85a34", "#d88c5c", "#4c8c7a"], "#4a8676", "#a8b0a8"),
    "iron": ("metal_iron", ["#5c5e64", "#4a4c52", "#6c645e", "#9a5430"], "#5a3a2c", "#b0a49c"),
    "coal": ("gloss_coal", ["#2a2b2f", "#1e1f22", "#34353a"], "#202022", "#8a8c90"),
}
RUST = "#5a4034"


def rust(co, n=None):
    return mixc(C("#4a4440"), C("#7c4628"), 0.5 + 0.5 * noise.noise(co * 7))


def lump(m, rng, kind, at, s, n=UP):
    mat, shades, _, _ = ORE[kind]
    c = mulc(C(rng.choice(shades)), rng.uniform(0.8, 1.15))
    if kind == "copper" and rng.random() < 0.25:
        mat = "granite"
    R.lump(m, rng, V(at), n, s, mat, lambda co, nn: c, cuts=8, sink=0.15, blocky=kind == "coal")


def scatter_ore(m, rng, kind, centre, rx, ry, n, s0=0.06, s1=0.13, z=0.02):
    for _ in range(n):
        lump(m, rng, kind, V(centre) + V((rng.gauss(0, rx * 0.5), rng.gauss(0, ry * 0.5), z)), rng.uniform(s0, s1))


def heap(m, rng, kind, at, r, h, n=40):
    """A heap of broken ore: a mound of the ore's grit, lumps all over it."""
    at = V(at)
    _, shades, stain, _ = ORE[kind]
    base = C({"copper": "#6a5a4c", "iron": "#54443c", "coal": "#202022"}[kind])
    sd = V((rng.uniform(0, 50), 0, 0))
    F2.blob(m, rng, at, (r, r * 0.9, h), lambda co, nn: mulc(base, 0.7 + 0.4 * noise.noise(co * 6 + sd)), wob=0.2, sub=3)
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0, 1) ** 0.7
        z = h * max(0.0, 1 - d * d) ** 0.5
        p = at + V((math.cos(a) * r * d, math.sin(a) * r * 0.9 * d, z - 0.04))
        lump(m, rng, kind, p, rng.uniform(0.07, 0.15) * (1.4 if r > 1 else 1), (UP + V((math.cos(a), math.sin(a), 0)) * d).normalized())


def vein_rock(m, rng, kind, at, k, yaw=0.0):
    """The game's own ore rock, made big: a face of the vein."""
    s = {"copper": R.gen_copper, "iron": R.gen_iron, "coal": R.gen_coal}[kind](rng, 0)
    into(m, s, at, rot(z=yaw), k)


def pick(m, rng, a, b):
    a, b = V(a), V(b)
    tube(m, [a, (a + b) / 2, b], [0.026, 0.023, 0.026], "bark_dead", sides=7, colfn=lambda f, th, co: C("#a08864"), cap0="flat", cap1="flat")
    d = (b - a).normalized()
    s = d.cross(X if abs(d.x) < 0.9 else Y).normalized()
    tube(m, [b - s * 0.34 - d * 0.1, b - s * 0.16, b, b + s * 0.16, b + s * 0.34 - d * 0.1], [0.004, 0.024, 0.036, 0.024, 0.004], "metal_rust", sides=6, colfn=lambda f, th, co: rust(co))


def shovel(m, rng, a, b):
    a, b = V(a), V(b)
    tube(m, [a, (a + b) / 2, b], [0.022, 0.02, 0.022], "bark_dead", sides=6, colfn=lambda f, th, co: C("#9c8460"), cap0="flat", cap1="flat")
    d = (b - a).normalized()  # the blade along the handle: its z turned onto d
    place(m, _bm_box((0.12, 0.008, 0.15), 0.004), "metal_rust", a - d * 0.13, (0, math.acos(max(-1.0, min(1.0, d.z))), math.atan2(d.y, d.x)), rust)


def bucket(m, rng, at, full=None):
    at = V(at)
    place(m, _bm_cyl(0.15, 0.3, 12, 0.19, 0.01), "planks", at + UP * 0.15, (0.0, 0, 0), weathered(rng, "#a08c74", 0.1), uv=0.6)
    for z, r in ((0.06, 0.16), (0.24, 0.185)):
        S3.hoop(m, at + UP * z, r, 0.03, 12, C("#4c3a30"), UP, 0.006, "metal_rust")
    tube(m, [at + V((math.cos(t) * 0.19, 0, 0.3 + math.sin(t) * 0.17)) for t in [i * math.pi / 8 for i in range(9)]], [0.009] * 9, "metal_rust", sides=4, colfn=lambda f, th, co: C("#4c382c"))
    if full:
        for _ in range(6):
            lump(m, rng, full, at + V((rng.uniform(-0.09, 0.09), rng.uniform(-0.09, 0.09), 0.3)), rng.uniform(0.05, 0.08))
    else:
        place(m, _bm_cyl(0.165, 0.01, 12, bevel=0), "detail", at + UP * 0.29, col=C("#1c1814"))


def rails(m, rng, at=(0, 0, 0), yaw=0.0, length=3.0, bent=0.0):
    """Sleepers across, two iron rails along x; bent lifts the far end of one rail."""
    r = rot(z=yaw)
    at = V(at)
    n = int(length / 0.6)
    for k in range(n):
        x = -length / 2 + (k + 0.5) * length / n
        a, b = at + r @ V((x, -0.6, 0.03)), at + r @ V((x + rng.uniform(-0.05, 0.05), 0.6, 0.03))
        beam(m, rng, a, b, 0.2, 0.08, UP, "#7c6c5c", wear=1.4)
    for y in (-0.38, 0.38):
        lift = bent if y > 0 else 0.0
        pts = [at + r @ V((-length / 2 + length * t / 4, y + (lift * 0.4 * t * t / 16 if lift else 0), 0.1 + lift * (t / 4) ** 2)) for t in range(5)]
        tube(m, pts, [0.03] * 5, "metal_rust", sides=4, colfn=lambda f, th, co: rust(co))


def cart(rng, kind, tipped=False, empty=False):
    """The ore cart, its wheels on rails 0.76 apart; origin under it."""
    m = M()
    for sy in (-1, 1):
        for k in range(3):
            place(m, _bm_box((0.72 + k * 0.05, 0.028, 0.108), 0.01, jitter=0.004, rng=rng), "planks", (0, sy * (0.4 + k * 0.035), 0.5 + k * 0.22), (sy * -0.16, 0, 0), weathered(rng, "#a89480", 0.05), uv=0.9)
    for sx in (-1, 1):
        for k in range(3):
            place(m, _bm_box((0.028, 0.42 + k * 0.035, 0.108), 0.01, jitter=0.004, rng=rng), "planks", (sx * (0.72 + k * 0.05), 0, 0.5 + k * 0.22), (0, sx * 0.2, 0), weathered(rng, "#a89480", 0.05), uv=0.9)
    place(m, _bm_box((0.72, 0.42, 0.03), 0.01), "planks", (0, 0, 0.39), col=weathered(rng, "#8c7c6c", 0), uv=0.9)
    for x in (-0.5, 0.5):
        for sy in (-1, 1):
            place(m, _bm_box((0.035, 0.012, 0.36), 0.004), "metal_rust", (x, sy * 0.475, 0.72), (sy * -0.16, 0, 0), rust)
            place(m, _bm_cyl(0.2, 0.07, 14, bevel=0.012), "metal_rust", (x * 0.8, sy * 0.4, 0.2), (math.pi / 2, 0, 0), rust)
            place(m, _bm_cyl(0.06, 0.11, 8, bevel=0.01), "metal_rust", (x * 0.8, sy * 0.4, 0.2), (math.pi / 2, 0, 0), rust)
        tube(m, [V((x * 0.8, -0.42, 0.2)), V((x * 0.8, 0.42, 0.2))], [0.028] * 2, "metal_rust", sides=6, colfn=lambda f, th, co: C("#4a3c34"))
    tube(m, [V((0.95, 0, 0.45)), V((1.25, 0, 0.47))], [0.02] * 2, "metal_rust", sides=5, colfn=lambda f, th, co: rust(co))
    if not empty and not tipped:
        for _ in range(26):
            lump(m, rng, kind, (rng.uniform(-0.62, 0.62), rng.uniform(-0.36, 0.36), 0.95 + rng.uniform(0, 0.14)), rng.uniform(0.09, 0.16))
    return m


def board_mark(m, rng, at, kind, yaw=0.0):
    """Crossed picks over the ore's colour, painted on a board facing -Y."""
    r = rot(z=yaw)
    at = V(at)
    col = {"copper": "#4c8c7a", "iron": "#9a5430", "coal": "#18181a"}[kind]
    disc_c = C(col)
    for k in range(14):
        a = k * math.tau / 14
        p = at + r @ V((math.cos(a) * 0.17, -0.004, math.sin(a) * 0.17))
    place(m, _bm_cyl(0.19, 0.008, 16, bevel=0), "detail", at + r @ V((0, -0.035, 0.02)), (math.pi / 2, 0, yaw), disc_c)
    for sgn in (-1, 1):
        place(m, _bm_box((0.018, 0.006, 0.25), 0.002), "detail", at + r @ V((0, -0.045, 0.02)), (0, sgn * 0.75, yaw), C("#d8ccb0"))
        place(m, _bm_box((0.09, 0.006, 0.02), 0.002), "detail", at + r @ V((sgn * 0.13, -0.046, 0.19)), (0, -sgn * 0.75 + math.pi / 2 * 0, yaw), C("#d8ccb0"))


# ================================================================ the ways in

def adit(m, rng, kind, deep=6.5):
    """Hill of the ore's rock with a timbered mouth at -Y."""
    mound(m, rng, 1.7, 2.5, deep + 1.0, 2.1, deep=deep, seg=28, rows=16, moss=0.2)
    tint = ORE[kind][3]
    half = (deep + 1.0) / 2
    for x, y, z, s, t in ((-3.8, -half + 0.2, 0, 1.3, 0.15), (3.9, -half + 0.4, 0, 1.5, -0.2), (-2.9, -half - 0.9, 0, 0.7, 0), (2.8, -half - 1.0, 0, 0.6, 0.2),
                          (-2.3, -half + 1.0, 2.5, 1.0, 0.3), (2.1, -half + 1.1, 2.8, 1.1, -0.25), (0.1, -half + 1.0, 3.5, 1.2, 0.05), (4.5, 0.8, 0, 1.4, 0.1), (-4.5, 0.9, 0, 1.6, 0)):
        rock(m, rng, (s * 1.3, s, s * 1.05), (x, y, z), 0.25, rot(y=t), tint=tint)
    for y in (-half + 0.35, -half + 2.0):
        for sx in (-1, 1):
            timber(m, rng, (sx * 1.38, y, -0.2), (sx * 1.18, y, 2.05), 0.12)
        timber(m, rng, (-1.55, y, 2.12), (1.55, y, 2.16), 0.13)
        for sx in (-1, 1):
            timber(m, rng, (sx * 1.22, y - 0.02, 1.55), (sx * 0.72, y - 0.02, 2.08), 0.065)
    for x in (-0.9, -0.3, 0.3, 0.9):
        timber(m, rng, (x, -half + 0.1, 2.3), (x + rng.uniform(-0.1, 0.1), -half + 2.3, 2.32), 0.08)
    disc(m, (0, -half + 2.6, 0.02), 1.2, C("#0a0a0a"), wob=0.05)
    rope(m, (0.95, -half + 0.3, 2.05), (0.95, -half + 0.3, 1.75), 0.012, 0)
    lantern(m, rng, (0.95, -half + 0.3, 1.55), 1.1)
    # the vein shows in the face round the mouth
    for x, z in ((-2.2, 1.4), (-1.9, 2.3), (-1.4, 3.1), (1.6, 2.6), (2.0, 1.7), (2.4, 0.8), (0.5, 3.4), (-0.6, 3.5), (-2.6, 0.6), (-3.0, 1.9), (2.9, 1.6), (1.2, 3.2),
                 (-1.6, 0.5), (1.7, 0.4), (-0.1, 2.9)):
        p, n = L.hit(m, (x, -half - 6, z), Y)
        for _ in range(5):
            lump(m, rng, kind, p + V((rng.uniform(-0.35, 0.35), 0, rng.uniform(-0.3, 0.3))), rng.uniform(0.12, 0.22), (n + V((0, 0, 0.2))).normalized())
    return half


def gen_adit(rng, v):
    m = M()
    kind = KINDS[v]
    half = adit(m, rng, kind)
    rails(m, rng, (0, -half + 0.6, 0), math.pi / 2, 3.0)
    rails(m, rng, (0, -half - 2.4, 0), math.pi / 2, 3.0)
    vein_rock(m, rng, kind, (-3.4, -half - 0.6, 0), 1.6, 0.4)
    scatter_ore(m, rng, kind, (1.6, -half - 1.6, 0), 1.0, 0.8, 10)
    grass_foot(m, rng, [(-3.6, -half - 1.8, 0), (3.7, -half - 1.5, 0), (4.6, -half + 0.5, 0)], 22, 0.6)
    return m


def gen_collapse(rng, v):
    m = M()
    half = adit(m, rng, "iron", 5.0)
    for _ in range(9):
        s = rng.uniform(0.3, 0.6)
        rock(m, rng, (s * 1.3, s, s), (rng.uniform(-1.0, 1.0), -half + rng.uniform(0.6, 1.8), rng.uniform(0, 1.2)), 0.2, subdiv=2)
    for a, b in (((-1.3, -half - 0.05, 0.2), (1.3, -half - 0.05, 1.9)), ((1.3, -half - 0.08, 0.2), (-1.3, -half - 0.08, 1.9))):
        beam(m, rng, a, b, 0.22, 0.05, -Y, "#8c7c6a", wear=1.5)
    beam(m, rng, (-1.4, -half - 0.1, 1.0), (1.4, -half - 0.1, 1.05), 0.22, 0.05, -Y, "#7c6c5c", wear=1.5)
    timber(m, rng, (1.4, -half - 1.0, 0.05), (0.2, -half - 1.6, 0.1), 0.11)
    log_between(m, rng, (-2.0, -half - 1.4, -0.3), (-2.0, -half - 1.4, 1.3), 0.06, col=log_col(rng, "#8c7c6a", 0.2), segs=2, sides=7)
    place(m, _bm_box((0.4, 0.03, 0.22), 0.01), "planks", (-2.0, -half - 1.46, 1.15), (0, 0.06, 0), weathered(rng, "#a09080"), uv=0.9)
    for k in range(3):  # a red cross painted on it: keep out
        pass
    for sgn in (-1, 1):
        place(m, _bm_box((0.2, 0.006, 0.025), 0.002), "detail", (-2.0, -half - 1.5, 1.15), (0, sgn * 0.5, 0), C("#8c2a20"))
    grass_foot(m, rng, [(-3.4, -half - 1.5, 0), (3.2, -half - 1.2, 0), (0.4, -half - 2.2, 0)], 26, 0.7)
    return m


def gen_headframe(rng, v):
    """Four raking legs to a head with the great wheel, the rope down into the planked shaft."""
    m = M()
    h = 6.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            timber(m, rng, (sx * 1.7, sy * 1.7, -0.2), (sx * 0.65, sy * 0.65, h), 0.13)
    for z in (1.6, 3.4, 5.0):
        k = 1.7 - (1.05 * z / h)
        for sx, sy, tx, ty in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
            timber(m, rng, (sx * k, sy * k, z), (tx * k, ty * k, z), 0.075)
    for sx in (-1, 1):  # crosses in two faces
        k0, k1 = 1.7 - 1.05 * 0.2 / h, 1.7 - 1.05 * 3.2 / h
        timber(m, rng, (sx * k0, -k0, 0.2), (sx * k1, k1, 3.2), 0.06)
    for y in (-0.75, 0.75):
        beam(m, rng, (-0.9, y, h + 0.1), (0.9, y, h + 0.1), 0.22, 0.18, UP, "#7c6c5c", wear=1.2)
    for k in range(6):
        y = -0.7 + k * 0.28
        beam(m, rng, (-0.85, y, h + 0.22), (0.85, y, h + 0.22), 0.24, 0.04, UP, "#8c7c6a", wear=1.4)
    wheel(m, rng, (0, 0, h + 1.05), rot(z=math.pi / 2), 0.9)
    tube(m, [V((0.0, -0.9, h + 1.05)), V((0.0, -0.95, h + 0.4)), V((0.0, -0.95, 0.9))], [0.018] * 3, "bark_dead", sides=4, colfn=lambda f, th, co: C("#5a4a38"))
    bucket(m, rng, (0.0, -0.95, 0.55), "iron")
    for sx in (-1, 1):  # the shaft's collar
        beam(m, rng, (sx * 1.2, -1.3, 0.1), (sx * 1.2, 1.3, 0.1), 0.26, 0.2, UP, "#6c5c4c", wear=1.5)
        beam(m, rng, (-1.3, sx * 1.2, 0.12), (1.3, sx * 1.2, 0.12), 0.26, 0.2, UP, "#6c5c4c", wear=1.5)
    place(m, _bm_box((1.05, 1.05, 0.02), 0), "detail", (0, 0, 0.05), col=C("#050505"))
    ladder(m, rng, (1.25, -2.3, 0), (0.85, -0.9, h + 0.2), 0.5, 14)
    rock(m, rng, (0.6, 0.5, 0.4), (2.2, 1.6, 0), 0.4, tint="#a8a8a8")
    grass_foot(m, rng, fern_spots(rng, 8, 1.9, 2.6), 24, 0.4)
    return m


def gen_winch(rng, v):
    m = M()
    for sx in (-1, 1):
        timber(m, rng, (sx * 0.95, 0, -0.2), (sx * 0.9, 0, 1.25), 0.09)
        timber(m, rng, (sx * 0.95, -0.5, -0.1), (sx * 0.92, 0, 0.9), 0.05)
    log_between(m, rng, (-1.05, 0, 1.15), (1.05, 0, 1.15), 0.11, col=log_col(rng, "#9c8c78", 0.1), segs=2, sides=9)
    for k in range(5):  # rope wound on the roller
        place(m, _bm_cyl(0.125, 0.05, 10, bevel=0.01), "bark_dead", (-0.3 + k * 0.1, 0, 1.15), (0, math.pi / 2, 0), C("#6a5a44"))
    tube(m, [V((1.05, 0, 1.15)), V((1.18, 0, 1.15)), V((1.2, 0, 0.85)), V((1.45, 0, 0.85))], [0.02] * 4, "metal_rust", sides=5, colfn=lambda f, th, co: rust(co))
    tube(m, [V((0.0, -0.11, 1.15)), V((0.0, -0.12, 0.55))], [0.015] * 2, "bark_dead", sides=4, colfn=lambda f, th, co: C("#5a4a38"))
    bucket(m, rng, (0.0, -0.12, 0.2), "copper")
    for sx in (-1, 1):
        beam(m, rng, (sx * 0.7, -0.75, 0.06), (sx * 0.7, 0.75, 0.06), 0.22, 0.12, UP, "#6c5c4c", wear=1.5)
        beam(m, rng, (-0.75, sx * 0.7, 0.08), (0.75, sx * 0.7, 0.08), 0.22, 0.12, UP, "#6c5c4c", wear=1.5)
    place(m, _bm_box((0.58, 0.58, 0.02), 0), "detail", (0, 0, 0.03), col=C("#050505"))
    scatter_ore(m, rng, "copper", (0.3, -1.3, 0), 0.8, 0.5, 8)
    grass_foot(m, rng, fern_spots(rng, 6, 1.2, 1.7), 14, 0.3)
    return m


# ================================================================ carts, rails, ore

def gen_cart(rng, v):
    m = M()
    rails(m, rng, (0, 0, 0), 0.0, 3.0)
    into(m, cart(rng, KINDS[v]), (rng.uniform(-0.4, 0.4), 0, 0.08))
    scatter_ore(m, rng, KINDS[v], (0.5, -0.9, 0), 0.8, 0.3, 4)
    return m


def gen_rails(rng, v):
    m = M()
    if v == 2:
        rails(m, rng, (0, 0, 0), 0.0, 3.0, bent=0.5)
        for _ in range(7):
            s = rng.uniform(0.2, 0.45)
            rock(m, rng, (s * 1.2, s, s * 0.8), (rng.uniform(0.6, 1.8), rng.uniform(-0.7, 0.7), 0), 0.2, subdiv=2)
        return m
    rails(m, rng, (0, 0, 0), 0.0, 3.0)
    if v == 1:  # the end: a stop of two posts and a beam, a sand heap behind it
        for y in (-0.38, 0.38):
            timber(m, rng, (1.4, y, -0.3), (1.42, y, 0.6), 0.09)
        beam(m, rng, (1.33, -0.6, 0.45), (1.33, 0.6, 0.45), 0.22, 0.14, -X, "#6c5c4c", wear=1.5)
        F2.blob(m, rng, (1.9, 0, 0), (0.6, 0.8, 0.4), turf(rng, 0.2, EARTH), wob=0.2, sub=3)
    return m


def gen_crate(rng, v):
    m = M()
    kind = KINDS[v]
    for at, s, yaw in (((-0.45, 0, 0), 0.36, 0.1), ((0.42, 0.1, 0), 0.32, -0.2), ((0.0, 0.55, 0), 0.3, 0.4)):
        crate(m, rng, at, s, yaw, lid=False)
        for _ in range(9):
            lump(m, rng, kind, V(at) + V((rng.uniform(-s * 0.7, s * 0.7), rng.uniform(-s * 0.7, s * 0.7), s * 1.75)), rng.uniform(0.07, 0.11))
    crate(m, rng, (-0.4, 0.05, 0.75), 0.27, 0.5, lid=True)
    scatter_ore(m, rng, kind, (0.1, -0.6, 0), 0.6, 0.3, 5)
    return m


def gen_heap(rng, v):
    m = M()
    kind = KINDS[v]
    heap(m, rng, kind, (0, 0, 0), 1.4, 0.8, 70)
    heap(m, rng, kind, (1.3, -0.7, 0), 0.6, 0.35, 16)
    shovel(m, rng, (0.4, -0.4, 0.55), (-0.1, -1.1, 1.2))
    return m


def gen_vein(rng, v):
    m = M()
    kind = KINDS[v]
    tint = ORE[kind][3]
    rock(m, rng, (2.4, 1.6, 2.2), (0, 0.8, 0), 0.15, tint=tint)
    rock(m, rng, (1.4, 1.2, 1.5), (-2.4, 0.4, 0), 0.2, rot(y=0.2), tint=tint)
    rock(m, rng, (1.2, 1.0, 1.1), (2.4, 0.5, 0), 0.2, rot(y=-0.15), tint=tint)
    vein_rock(m, rng, kind, (-0.6, -0.6, 0), 2.0, 0.3)
    vein_rock(m, rng, kind, (1.3, -0.8, 0), 1.4, -0.4)
    for x, z in ((-1.2, 1.8), (-0.4, 2.4), (0.5, 2.0), (1.4, 1.4), (-2.3, 1.3), (2.3, 1.0)):
        p, n = L.hit(m, (x, -6, z), Y)
        if p is not None:
            for _ in range(7):
                lump(m, rng, kind, p + V((rng.uniform(-0.4, 0.4), 0, rng.uniform(-0.3, 0.3))), rng.uniform(0.12, 0.24), n)
    scatter_ore(m, rng, kind, (0.2, -1.9, 0), 2.0, 0.6, 12)
    grass_foot(m, rng, [(-3.2, -0.8, 0), (3.3, -0.6, 0)], 16, 0.5)
    return m


def gen_spoil(rng, v):
    m = M()
    sd = V((rng.uniform(0, 50), 0, 0))
    grey = lambda co, n: mulc(mixc(C("#6c6862"), C("#4c463e"), 0.5 + 0.5 * noise.noise(co * 0.8 + sd)), 0.8 + 0.3 * noise.noise(co * 5 + sd))  # noqa: E731
    if v == 0:
        F2.blob(m, rng, (0, 0.6, 0), (3.6, 3.0, 2.3), grey, wob=0.25, sub=4)
        for _ in range(26):
            s = rng.uniform(0.15, 0.4)
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0.5, 1.0)
            rock(m, rng, (s * 1.2, s, s * 0.8), (math.cos(a) * 3.4 * d, 0.6 + math.sin(a) * 2.8 * d, 2.3 * max(0.0, 1 - d * d) ** 0.5 - 0.1), 0.15, subdiv=2, tint="#a8a49c")
        for k in range(2):  # the plank run, on trestles, up to the top
            y0 = -0.12 + k * 0.26
            beam(m, rng, (0.2, -4.6 + y0 * 0, 0.45 + 0), (0.2 + y0, -1.2, 2.2), 0.24, 0.05, UP, "#8c7c6a", wear=1.3)
        for k, z in enumerate((0.25, 0.75, 1.3)):
            y = -4.2 + k * 1.1
            for sx in (-1, 1):
                timber(m, rng, (0.33 + sx * 0.3, y, -0.2), (0.33 + sx * 0.3, y, 0.45 + (k + 1) * 0.5), 0.05)
        barrow = M()
        barrow_body(barrow, rng, "iron")
        into(m, barrow, (0.4, -1.0, 2.05), rot(x=-0.35, z=math.pi / 2))
    else:
        F2.blob(m, rng, (0, 0, 0), (4.2, 2.6, 1.1), grey, wob=0.3, sub=4)
        for _ in range(20):
            s = rng.uniform(0.15, 0.35)
            rock(m, rng, (s * 1.2, s, s * 0.8), (rng.uniform(-3.8, 3.8), rng.uniform(-2.3, 2.3), 0.4), 0.15, subdiv=2, tint="#a8a49c")
    grass_foot(m, rng, fern_spots(rng, 8, 3.4, 4.4), 24, 0.6)
    return m


def gen_chute(rng, v):
    m = M()
    a, b = V((-3.2, 0, 2.8)), V((0.3, 0, 1.25))
    d = (b - a).normalized()
    for y in (-0.32, 0.32):  # sides
        beam(m, rng, a + V((0, y, 0.12)), b + V((0, y, 0.12)), 0.3, 0.05, V((0, y, 0)).normalized(), "#8c7c6a", wear=1.3)
    beam(m, rng, a, b, 0.66, 0.05, UP, "#7c6c5c", wear=1.3)
    for t in (0.1, 0.55, 0.92):
        p = a.lerp(b, t)
        for sy in (-1, 1):
            timber(m, rng, (p.x, sy * 0.45, -0.2), (p.x, sy * 0.38, p.z - 0.05), 0.07)
        timber(m, rng, (p.x, -0.5, p.z - 0.08), (p.x, 0.5, p.z - 0.08), 0.06)
    for k in range(18):
        p = a.lerp(b, rng.uniform(0.05, 0.98))
        lump(m, rng, "copper" if k % 3 else "iron", p + V((0, rng.uniform(-0.2, 0.2), 0.12)), rng.uniform(0.07, 0.12))
    F2.blob(m, rng, (-3.6, 0, 0), (1.2, 1.1, 2.6), lambda co, n: mulc(C("#6a6058"), 0.8 + 0.3 * noise.noise(co * 4)), wob=0.25, sub=3)
    rails(m, rng, (1.4, 0, 0), 0.0, 3.0)
    into(m, cart(rng, "copper"), (1.4, 0, 0.08))
    return m


def barrow_body(m, rng, kind, tipped=False):
    for sy in (-1, 1):  # handles and the frame
        log_between(m, rng, (-0.95, sy * 0.28, 0.55), (0.55, sy * 0.2, 0.32), 0.03, col=log_col(rng, "#9c8460", 0.05), segs=2, sides=6)
        timber(m, rng, (-0.45, sy * 0.26, 0.0), (-0.4, sy * 0.26, 0.45), 0.03)
    for sy in (-1, 1):
        place(m, _bm_box((0.42, 0.02, 0.13), 0.008), "planks", (-0.1, sy * 0.34, 0.6), (sy * -0.3, 0, 0), weathered(rng, "#a08c74", 0.05), uv=0.8)
    place(m, _bm_box((0.42, 0.3, 0.02), 0.008), "planks", (-0.1, 0, 0.47), col=weathered(rng, "#8c7c6c", 0.05), uv=0.8)
    place(m, _bm_box((0.02, 0.34, 0.13), 0.008), "planks", (0.33, 0, 0.6), (0, 0.4, 0), weathered(rng, "#a08c74", 0.05), uv=0.8)
    wheel(m, rng, (0.52, 0, 0.24), ID, 0.24)
    if not tipped:
        for _ in range(10):
            lump(m, rng, kind, (rng.uniform(-0.4, 0.2), rng.uniform(-0.2, 0.2), 0.68), rng.uniform(0.07, 0.11))


def gen_barrow(rng, v):
    m = M()
    if v == 0:
        barrow_body(m, rng, "copper")
    else:
        s = M()
        barrow_body(s, rng, "coal", True)
        into(m, s, (0, 0.4, 0.38), rot(x=1.3))
        scatter_ore(m, rng, "coal", (0.0, -0.4, 0), 0.6, 0.4, 14)
    grass_foot(m, rng, fern_spots(rng, 4, 0.8, 1.2), 8, 0.2)
    return m


# ================================================================ the miners' things

def gen_shed(rng, v):
    """Four posts, a plank back, a roof of planks sloping back."""
    m = M()
    w, d = 2.2, 1.4
    for sx in (-1, 1):
        timber(m, rng, (sx * w, -d, -0.2), (sx * w, -d, 2.5), 0.1)
        timber(m, rng, (sx * w, d, -0.2), (sx * w, d, 1.8), 0.1)
        timber(m, rng, (sx * w, -d - 0.2, 2.55), (sx * w, d + 0.3, 1.82), 0.08)
    for k in range(9):
        x = -w - 0.1 + k * (2 * w + 0.2) / 8
        beam(m, rng, (x, -d - 0.35, 2.66), (x, d + 0.4, 1.9), (2 * w + 0.2) / 8.4, 0.04, UP, "#7c6c5c", wear=1.5)
    for k in range(6):
        z = 0.15 + k * 0.29
        beam(m, rng, (-w, d + 0.05, z), (w, d + 0.05, z), 0.28, 0.04, Y, "#8c7c6a", wear=1.4)
    if v == 0:
        for k in range(4):
            pick(m, rng, (-1.6 + k * 0.45, d - 0.05, 0.25), (-1.5 + k * 0.45, d - 0.08, 1.2)) if k % 2 == 0 else shovel(m, rng, (-1.6 + k * 0.45, d - 0.1, 0.3), (-1.55 + k * 0.45, d - 0.08, 1.35))
        crate(m, rng, (1.1, 0.6, 0), 0.34, 0.1)
        crate(m, rng, (1.5, -0.2, 0), 0.3, -0.3, lid=False)
        for _ in range(7):
            lump(m, rng, "iron", (1.5 + rng.uniform(-0.2, 0.2), -0.2 + rng.uniform(-0.2, 0.2), 0.52), 0.08)
        barrel(m, rng, (0.4, 0.8, 0), 0.3, 0.8)
        bucket(m, rng, (-0.4, -0.5, 0))
        for k in range(3):
            sack(m, rng, (-1.6 + k * 0.4, 0.4, 0), 0.9)
    else:
        for sx in (-1, 1):  # two bunks of planks with furs
            place(m, _bm_box((0.45, 1.05, 0.04), 0.01), "planks", (sx * 1.4, 0.2, 0.45), col=weathered(rng, "#8c7c6c", 0.05), uv=0.9)
            for x, y in ((-0.38, -0.9), (0.38, -0.9), (-0.38, 1.2), (0.38, 1.2)):
                timber(m, rng, (sx * 1.4 + x, 0.2 + y * 0.9, 0), (sx * 1.4 + x, 0.2 + y * 0.9, 0.45), 0.04)
            F.fur(m, rng, (sx * 1.4, 0.2, 0.5), 0.0, 0.8, 1.8)
        S3.coals(m, rng, (0, -2.4, 0.05), (0.35, 0.35, 0.1), 18, 0.06, 0.8)
        for k in range(8):
            a = k * math.tau / 8
            rock(m, rng, (0.17, 0.14, 0.12), (math.cos(a) * 0.5, -2.4 + math.sin(a) * 0.5, 0), 0.4, subdiv=2)
        lantern(m, rng, (0, -d - 0.1, 2.2), 1.0)
    grass_foot(m, rng, [(-w - 0.4, -d - 0.4, 0), (w + 0.4, d + 0.4, 0), (w + 0.5, -d, 0)], 18, 0.4)
    return m


def gen_tools(rng, v):
    m = M()
    if v == 0:
        for sx in (-1, 1):
            timber(m, rng, (sx * 0.9, 0, -0.2), (sx * 0.9, 0, 1.4), 0.06)
        for z in (0.35, 1.25):
            beam(m, rng, (-1.0, 0, z), (1.0, 0, z), 0.12, 0.05, -Y, "#7c6c5c", wear=1.2)
        for k in range(6):
            x = -0.7 + k * 0.28
            (pick if k % 2 == 0 else shovel)(m, rng, (x, -0.1, 0.05 if k % 2 else 0.1), (x + 0.05, -0.08, 1.3))
        bucket(m, rng, (1.3, -0.3, 0), "copper")
        bucket(m, rng, (-1.3, -0.3, 0))
    else:
        pick(m, rng, (-0.6, -0.3, 0.05), (0.3, 0.1, 0.1))
        pick(m, rng, (0.5, -0.5, 0.05), (-0.2, 0.3, 0.3))
        shovel(m, rng, (0.7, 0.2, 0.05), (-0.5, 0.6, 0.12))
        bucket(m, rng, (-0.7, 0.5, 0), "coal")
        place(m, _bm_cyl(0.15, 0.3, 12, 0.19, 0.01), "planks", (0.9, -0.6, 0.19), (math.pi / 2 - 0.2, 0, 0.5), weathered(rng, "#a08c74", 0.1), uv=0.6)
        rope(m, (-0.2, -0.8, 0.02), (0.4, -0.9, 0.02), 0.015, 0)
        lantern(m, rng, (-0.3, -0.7, 0.18), 1.0)
    return m


def gen_props(rng, v):
    m = M()
    if v == 0:
        n = 0
        for row in range(4):
            for k in range(5 - row):
                y = (k - (4 - row) / 2) * 0.27
                log_between(m, rng, (-1.4, y, 0.12 + row * 0.23), (1.4, y + rng.uniform(-0.05, 0.05), 0.12 + row * 0.23), 0.12, col=log_col(rng, "#b0a08c", 0.1), segs=2, caps=("flat", "flat"), sides=8)
                n += 1
        for sy in (-1, 1):
            timber(m, rng, (0, sy * 0.85, -0.2), (0, sy * 0.85, 0.9), 0.06)
    else:
        for row in range(5):
            for k in range(4):
                y = (k - 1.5) * 0.23
                beam(m, rng, (-1.2, y, 0.06 + row * 0.07), (1.2, y, 0.06 + row * 0.07), 0.22, 0.06, UP, "#9c8c78", wear=1.0)
        for x in (-0.8, 0.0, 0.8):
            beam(m, rng, (x, -0.5, 0.02), (x, 0.5, 0.02), 0.1, 0.05, UP, "#6c5c4c")
    return m


def gen_bloomery(rng, v):
    """A clay shaft furnace for the iron: glowing at its mouth, bellows of hide, slag thrown out beside it."""
    m = M()
    sd = V((rng.uniform(0, 50), 0, 0))
    clay = lambda co, n: mixc(mulc(C("#8a6448"), 0.8 + 0.3 * noise.noise(co * 4 + sd)), C("#2c2420"), smooth01((co.z - 1.6) / 0.4))  # noqa: E731
    lathe(m, V((0, 0, 0)), [(0, 0), (0.85, 0), (0.82, 0.4), (0.62, 1.2), (0.42, 1.8), (0.38, 1.95), (0.25, 1.95), (0.25, 1.8), (0, 1.8)], clay, "detail", n=16, bump=0.05, seed=rng.uniform(0, 50))
    S3.coals(m, rng, (0, -0.72, 0.18), (0.22, 0.12, 0.12), 12, 0.05, 0.95)
    place(m, _bm_box((0.22, 0.05, 0.2), 0.03), "detail", (0, -0.79, 0.25), col=C("#140c08"))
    for sx in (-1, 1):  # two bellows
        place(m, _bm_box((0.32, 0.22, 0.08), 0.04), "detail", (sx * 1.35, -0.2, 0.35), (0, 0, sx * 0.4), C("#6a4c38"))
        place(m, _bm_box((0.34, 0.24, 0.025), 0.01), "planks", (sx * 1.35, -0.2, 0.46), (0, 0, sx * 0.4), weathered(rng, "#8c7c6a"))
        tube(m, [V((sx * 1.05, -0.3, 0.33)), V((sx * 0.75, -0.25, 0.3))], [0.045, 0.04], "detail", sides=6, colfn=lambda f, th, co: C("#6c5a48"))
    for k in range(18):  # slag
        R.lump(m, rng, V((rng.gauss(1.3, 0.35), rng.gauss(-1.1, 0.3), 0.03)), UP, rng.uniform(0.06, 0.14), "gloss_coal", lambda co, n: mulc(C("#3a302c"), 0.8 + 0.4 * noise.noise(co * 9)), cuts=8, sink=0.2)
    heap(m, rng, "iron", (-1.5, -1.0, 0), 0.55, 0.35, 14)
    heap(m, rng, "coal", (-1.6, 0.4, 0), 0.5, 0.3, 12)
    disc(m, (0, -0.4, 0.01), 1.6, C("#2a2420"))
    return m


def gen_charcoal(rng, v):
    """A clamp of wood under turf, smoking; its cut side shows the charcoal; sacks of it ready."""
    m = M()
    sd = V((rng.uniform(0, 50), 0, 0))
    F2.blob(m, rng, (0, 0, 0), (1.9, 1.9, 1.4), lambda co, n: mixc(C("#3a3024"), C("#1c1814"), smooth01(noise.noise(co * 2 + sd) + 0.3)), wob=0.15, sub=4)
    for k in range(10):
        a = -math.pi / 2 + (k - 4.5) * 0.18
        log_between(m, rng, (math.cos(a) * 1.75, math.sin(a) * 1.75, 0.3 + (k % 3) * 0.25), (math.cos(a) * 1.1, math.sin(a) * 1.1, 0.5 + (k % 3) * 0.25), 0.07, col=log_col(rng, "#2a2622", 0.0), segs=1, sides=6)
    S3.coals(m, rng, (0, -1.6, 0.1), (0.5, 0.2, 0.1), 16, 0.06, 0.5)
    S3.coals(m, rng, (0.1, 0.1, 1.35), (0.15, 0.15, 0.05), 6, 0.05, 0.9)
    for k in range(4):
        sack(m, rng, (1.9 + (k % 2) * 0.45, -1.3 + k * 0.35, 0), 1.0, k == 3, tint="#4a443c")
    for x in (-2.6, -2.2):
        for row in range(3):
            log_between(m, rng, (x - 0.1 * row, -0.9 + row * 0.25, 0.1 + row * 0.2), (x - 0.1 * row, 0.9 + row * 0.25, 0.1 + row * 0.2), 0.1, col=log_col(rng, "#b0a08c", 0.1), segs=2, sides=7)
    shovel(m, rng, (0.9, -1.9, 0.05), (1.6, -2.1, 1.0))
    disc(m, (0, 0, 0.01), 2.6, C("#1c1a16"))
    return m


def gen_wash(rng, v):
    """A long trough on trestles, water running through it over riffles; the copper washed out at its end."""
    m = M()
    a, b = V((-2.6, 0, 1.05)), V((2.4, 0, 0.75))
    for y in (-0.3, 0.3):
        beam(m, rng, a + V((0, y, 0.12)), b + V((0, y, 0.12)), 0.26, 0.05, Y, "#7c6c5c", wear=1.3)
    beam(m, rng, a, b, 0.62, 0.05, UP, "#6c5c4c", wear=1.3)
    water = lambda co, n: mulc(C("#3c5a60"), 0.85 + 0.25 * noise.noise(co * 6))  # noqa: E731
    d = b - a
    place(m, _bm_box((d.length / 2, 0.27, 0.01), 0), "detail", (a + b) / 2 + V((0, 0, 0.1)), (0, math.atan2(-d.z, d.x), 0), water)
    for t in (0.2, 0.4, 0.6, 0.8):
        p = a.lerp(b, t)
        beam(m, rng, p + V((0, -0.27, 0.07)), p + V((0, 0.27, 0.07)), 0.04, 0.06, UP, "#5c4c3c")
    for t in (0.1, 0.5, 0.9):
        p = a.lerp(b, t)
        for sy in (-1, 1):
            timber(m, rng, (p.x - 0.25, sy * 0.4, -0.2), (p.x, sy * 0.3, p.z - 0.05), 0.06)
            timber(m, rng, (p.x + 0.25, sy * 0.4, -0.2), (p.x, sy * 0.3, p.z - 0.05), 0.06)
    barrel(m, rng, (-3.1, 0, 0), 0.38, 1.1)
    bucket(m, rng, (2.9, -0.3, 0), "copper")
    heap(m, rng, "copper", (3.0, 0.6, 0), 0.5, 0.3, 14)
    F2.blob(m, rng, (2.7, 0, 0), (0.7, 0.5, 0.05), water, wob=0.3, sub=3)
    return m


def gen_sign(rng, v):
    m = M()
    timber(m, rng, (0, 0, -0.3), (0.03, 0, 1.9), 0.07)
    place(m, _bm_box((0.42, 0.03, 0.3), 0.012, jitter=0.004, rng=rng), "planks", (0, -0.1, 1.45), (0, rng.uniform(-0.05, 0.05), 0), weathered(rng, "#a09080"), uv=0.9)
    board_mark(m, rng, V((0, -0.1, 1.45)), KINDS[v])
    lump(m, rng, KINDS[v], (0.25, -0.35, 0.02), 0.12)
    lump(m, rng, KINDS[v], (-0.2, -0.3, 0.02), 0.09)
    grass_foot(m, rng, [(0, 0, 0)], 8, 0.3)
    return m


def gen_lamp(rng, v):
    m = M()
    timber(m, rng, (0, 0, -0.3), (0.02, 0, 2.6), 0.09)
    timber(m, rng, (-0.8, 0, 2.45), (0.8, 0, 2.48), 0.06)
    for sx in (-1, 1):
        timber(m, rng, (0.0, 0, 1.9), (sx * 0.55, 0, 2.45), 0.04)
        rope(m, (sx * 0.72, 0, 2.44), (sx * 0.72, 0, 2.2), 0.01, 0)
        lantern(m, rng, (sx * 0.72, 0, 2.0), 1.1)
    for k in range(5):
        a = k * math.tau / 5
        rock(m, rng, (0.17, 0.14, 0.12), (math.cos(a) * 0.22, math.sin(a) * 0.22, 0), 0.5, subdiv=2)
    grass_foot(m, rng, [(0, 0, 0)], 6, 0.3)
    return m


F.SETS = [("mine_adit", gen_adit, 3), ("mine_collapse", gen_collapse, 1), ("mine_headframe", gen_headframe, 1), ("mine_winch", gen_winch, 1),
          ("mine_cart", gen_cart, 3), ("mine_rails", gen_rails, 3), ("mine_crate", gen_crate, 3), ("mine_heap", gen_heap, 3), ("mine_vein", gen_vein, 3),
          ("mine_spoil", gen_spoil, 2), ("mine_chute", gen_chute, 1), ("mine_barrow", gen_barrow, 2), ("mine_shed", gen_shed, 2), ("mine_tools", gen_tools, 2),
          ("mine_props", gen_props, 2), ("mine_bloomery", gen_bloomery, 1), ("mine_charcoal", gen_charcoal, 1), ("mine_wash", gen_wash, 1),
          ("mine_sign", gen_sign, 3), ("mine_lamp", gen_lamp, 1)]

if __name__ == "__main__":
    F.main()
