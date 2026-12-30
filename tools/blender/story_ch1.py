"""Things of the main story's Chapter I, Ashes and Iron (Content Bible ch. 19):

  story_banner    the Company's old standard the goblin chief keeps: three proposals of its mark
                  (1 oak and sword, 2 broken ring and tower, 3 antlers and blade)
  story_wartotem  the shamans' war totems to bring down (1 hide drum and fire bowl, 2 skull cairn, 3 antler frame)
  story_burnt     what the goblins left of Hollow Farm (1 burnt haystack, 2 burnt fence on scorched ground, 3 burnt cart)
  story_blade     the sword the story begins with, standing in the ground
  story_frame     Joan's half-built house: posts, a loft of boards one can stand on (2.6 m up), rafters, saw horses
  story_ladder    her ladder: 1 lying where the boars left it, 2 leaning on the loft
  story_trail     a blood trail: drops on trodden earth, a torn strip of cloth

Same materials and rules as the finds in the woods. Fronts face -Y (= Godot +Z).

  Blender -b --factory-startup --python tools/blender/story_ch1.py -- [only=story_banner]
-> assets/source_models/wildwood/<family>_<nn>.gltf (+ catalog.json)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest_finds as F  # noqa: E402  (first: it sets the kit's folders)
import forest_finds2 as F2  # noqa: E402
import stations3d as S3  # noqa: E402
from forest_finds import charred, fern_spots, into, sack, wheel  # noqa: E402
from forest_finds2 import EARTH, on, shield, spear, turf  # noqa: E402
from goblin_camp import banner_cloth, bone_stick, grass_foot, rope, sheet, skull, stake  # noqa: E402
from items3d import lathe  # noqa: E402
from locations import rock, rot  # noqa: E402
from mathutils import Vector, noise  # noqa: E402
from stations3d import beam  # noqa: E402
from wildwood import C, M, UP, mixc, mulc, smooth01, tube  # noqa: E402
from wildwood_build import log_between, log_col  # noqa: E402

V = Vector


# ================================================================ the Company's marks
# Each mark: (field colour, device colour, f(x, y) -> 1 on the device), x across the cloth from its middle, y down from its top (m).

def _bar(x, y, x0, x1, y0, y1):
    return x0 <= x <= x1 and y0 <= y <= y1


def _ring(x, y, cx, cy, r, w):
    return abs(math.hypot(x - cx, y - cy) - r) < w


def mark_oak(x, y, w, ln):
    """An oak's round crown over a sword: the Company's oath to the wood."""
    cy = ln * 0.3
    crown = math.hypot(x, (y - cy) * 1.15) < w * 0.2 + 0.012 * math.sin(math.atan2(y - cy, x) * 9)
    leaf_gap = math.hypot(x, (y - cy) * 1.15) < w * 0.13 and not abs(x) < 0.022
    blade = _bar(x, y, -0.02, 0.02, ln * 0.1, ln * 0.72) or _bar(x, y, -w * 0.14, w * 0.14, ln * 0.52, ln * 0.55)
    tip = y > ln * 0.72 and y < ln * 0.78 and abs(x) < 0.02 * (ln * 0.78 - y) / (ln * 0.06)
    return (crown and not leaf_gap) or blade or tip


def mark_ring(x, y, w, ln):
    """A ring broken at its top, a tower standing in it: the oath that was broken."""
    cx, cy, r = 0.0, ln * 0.36, w * 0.24
    a = math.atan2(-(y - cy), x)
    ring = _ring(x, y, cx, cy, r, 0.03) and not (1.15 < a < 1.75)
    tower = _bar(x, y, -0.05, 0.05, cy - 0.1, cy + 0.12) or (_bar(x, y, -0.07, 0.07, cy - 0.15, cy - 0.1) and int((x + 0.07) / 0.035) % 2 == 0)
    door = _bar(x, y, -0.018, 0.018, cy + 0.05, cy + 0.12)
    rule = _bar(x, y, -w * 0.38, w * 0.38, ln * 0.66, ln * 0.69)
    return (ring or tower or rule) and not door


def mark_antler(x, y, w, ln):
    """A stag's antlers round an upright blade."""
    cy = ln * 0.4
    blade = _bar(x, y, -0.018, 0.018, ln * 0.12, ln * 0.7) or _bar(x, y, -w * 0.1, w * 0.1, ln * 0.55, ln * 0.58)
    ax = abs(x)
    beam_ = abs(ax - (w * 0.1 + (cy - y) * 0.55 + 0.02 * math.sin((cy - y) * 18))) < 0.022 and ln * 0.12 < y < cy + 0.06
    tines = any(abs((cy - y) - t) < 0.02 and w * 0.13 + t * 0.55 < ax < w * 0.13 + t * 0.55 + 0.11 for t in (0.04, 0.14, 0.24))
    return blade or beam_ or tines


MARKS = [("#3a4630", "#c8b276", mark_oak), ("#38404e", "#cac2aa", mark_ring), ("#6a2c22", "#c89a52", mark_antler)]


def company_standard(m, rng, top, w, ln, mark, torn=0.28, sway=0.1):
    """The old standard hanging from `top` (its left corner), faded and torn at the foot, the mark on both faces."""
    field, pale, device = mark
    tl, side = V(top), V((1, 0, 0))
    nn = V((0, -1, 0))
    cut = [rng.uniform(1 - torn, 1.0) for _ in range(8)]
    nu, nv = 42, 58
    grid = [[tl + side * w * i / nu - UP * ln * j / nv + nn * (math.sin(i * 6.6 / nu + j * 4 / nv) * sway * j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
    c, p = C(field), C(pale)
    sd = V((rng.uniform(0, 50), 0, 0))

    def col(co, t):
        rel = co - tl
        x, y = rel.dot(side) - w / 2, -rel.z
        k = 1.0 if device(x, y, w, ln) else 0.0
        hem = 1.0 if y < 0.05 or abs(x) > w / 2 - 0.035 else 0.0
        base = mixc(mixc(c, p, k * 0.85), C("#8c7444"), hem * 0.6)
        return mulc(mixc(base, C("#4c4436"), 0.5 * smooth01(noise.noise(co * 2.4 + sd) * 1.6 + 0.5 * y / ln)), 0.85 + 0.25 * noise.noise(co * 5))
    sheet(m, grid, "canvas", col, 1.0, outward=lambda q: nn, back=mulc(c, 0.45), skip=lambda i, j: (j + 1) / nv > cut[i * 8 // (nu + 1)] - 0.02 * ((i * 7) % 4))


def gen_banner(rng, v):
    """The standard on its old pole, a crossbar and an iron finial, planted in stones as the goblins keep it."""
    m = M()
    h, w, ln = 3.4, 1.0, 1.55
    s = M()
    log_between(s, rng, (0, 0, -0.3), (0, 0, h), 0.05, "bark_dead", log_col(rng, "#8c7c66", 0.2), 4, 0.02, ("flat", "flat"), 8)
    log_between(s, rng, (-w * 0.6, -0.07, h - 0.25), (w * 0.6, -0.07, h - 0.22), 0.03, segs=2, sides=6)
    lathe(s, (0, 0, h), [(0.03, 0), (0.07, 0.05), (0.03, 0.1), (0.06, 0.18), (0, 0.42)], lambda co, n: mulc(C("#6c5a48"), 0.8 + 0.3 * noise.noise(co * 9)), "metal_rust", n=8)
    company_standard(s, rng, (-w / 2, -0.11, h - 0.27), w, ln, MARKS[v])
    for q in (-1, 1):
        rope(s, (q * w * 0.5, -0.07, h - 0.24), (0, 0, h - 0.02), 0.008, 0)
    into(m, s, (0, 0, 0), rot(x=0.04, y=0.05))
    for k in range(8):
        rock(m, rng, (0.2, 0.17, 0.14), on(k * 0.8, 0.4), 0.4, subdiv=2)
    skull(m, rng, (0.5, -0.4, 0.06), 0.9, V((0.3, -1, 0)).normalized(), tilt=0.2)
    bone_stick(m, rng, (-0.6, -0.5, 0.03), (-0.2, -0.8, 0.04), 0.02)
    grass_foot(m, rng, fern_spots(rng, 6, 0.5, 1.0), 12, 0.2)
    return m


# ================================================================ war totems

def _fire_bowl(m, rng, at, r=0.32):
    at = V(at)
    lathe(m, at, [(0, 0), (r * 0.6, 0), (r, r * 0.5), (r * 1.05, r * 0.7), (r * 0.9, r * 0.72), (0, r * 0.35)], lambda co, n: mulc(C("#4c4038"), 0.7 + 0.4 * noise.noise(co * 7)), "metal_rust", n=14)
    S3.coals(m, rng, at + UP * r * 0.55, (r * 0.75, r * 0.75, r * 0.3), 26, r * 0.16, 0.7)


def gen_wartotem(rng, v):
    m = M()
    red, ochre = "#7c2a1e", "#b08844"
    if v == 0:  # a painted hide drum lashed to a pole, a horned skull over it, a fire bowl at its foot
        stake(m, rng, (0, 0, -0.2), (0, 0.05, 3.0), 0.09, 0.2, True, log_col(rng, "#5c4c3e", 0.2))
        shield(m, rng, (0, -0.12, 1.75), V((0, -1, 0.05)).normalized(), 0.52, red)
        for z in (1.4, 2.1):
            rope(m, (-0.1, -0.05, z), (0.1, -0.05, z), 0.02, 0)
        skull(m, rng, (0, -0.06, 2.95), 2.0, V((0, -1, 0)), horns=0.45, tilt=-0.05)
        for k in range(3):
            a = math.tau * k / 3 + 0.5
            banner_cloth(m, rng, V((math.cos(a) * 0.1, math.sin(a) * 0.1, 2.6)), 0.12, rng.uniform(0.6, 0.9), side=V((-math.sin(a), math.cos(a), 0)), torn=0.3, sway=0.04)
        _fire_bowl(m, rng, (0.55, -0.55, 0))
    elif v == 1:  # a cairn of stones with skulls on stakes round a glowing pit
        for k in range(14):
            a, q = rng.uniform(0, math.tau), rng.uniform(0.4, 1.0)
            rock(m, rng, (0.28, 0.24, 0.2), on(a, q, 0.0), 0.3, subdiv=2, tint="#9c9890")
        for k in range(6):
            rock(m, rng, (0.24, 0.2, 0.18), on(k * 1.05 + 0.3, 0.45, 0.32), 0.2, subdiv=2, tint="#8c8880")
        for k in range(4):
            a = math.tau * k / 4 + 0.4
            hgt = rng.uniform(1.5, 2.3)
            stake(m, rng, on(a, 0.95, -0.1), on(a, 1.05, hgt), 0.05, 0.2, True, log_col(rng, "#5c4c3e", 0.2))
            skull(m, rng, on(a, 1.05, hgt + 0.02), 1.1, V((math.cos(a), math.sin(a), 0)), horns=0.0)
            banner_cloth(m, rng, on(a, 1.0, hgt - 0.25), 0.1, 0.5, side=V((-math.sin(a), math.cos(a), 0)), torn=0.3, sway=0.03)
        S3.coals(m, rng, (0, 0, 0.45), (0.35, 0.35, 0.2), 30, 0.06, 0.8)
        stake(m, rng, (0, 0, 0.2), (0.05, 0, 2.9), 0.07, 0.2, True, log_col(rng, "#4c3c30", 0.1))
        skull(m, rng, (0.05, -0.04, 2.9), 1.8, V((0, -1, 0)), horns=0.5)
    else:  # two poles crossed, a great horned skull where they meet, bones hanging, embers at the foot
        stake(m, rng, (-0.7, 0, -0.2), (0.55, 0.0, 3.0), 0.08, 0.2, True, log_col(rng, "#5c4c3e", 0.2))
        stake(m, rng, (0.7, 0, -0.2), (-0.55, 0.0, 3.0), 0.08, 0.2, True, log_col(rng, "#5c4c3e", 0.2))
        skull(m, rng, (0, -0.12, 2.25), 2.2, V((0, -1, 0)), horns=0.6, tilt=-0.1)
        for k in range(5):
            x = -0.5 + k * 0.25
            z = 2.0 - abs(x) * 0.3
            rope(m, (x, -0.06, z + 0.4), (x, -0.06, z - 0.1), 0.008, 0)
            bone_stick(m, rng, (x, -0.06, z - 0.1), (x + 0.02, -0.07, z - 0.4), 0.018)
        for x in (-0.35, 0.35):
            banner_cloth(m, rng, V((x - 0.08, -0.1, 2.75)), 0.16, 0.9, torn=0.35, sway=0.05)
        for k in range(7):
            rock(m, rng, (0.2, 0.17, 0.14), on(k * 0.9, 0.5), 0.3, subdiv=2)
        S3.coals(m, rng, (0, -0.1, 0.05), (0.35, 0.3, 0.12), 24, 0.06, 0.7)
    grass_foot(m, rng, fern_spots(rng, 6, 0.8, 1.4), 12, 0.2)
    # the war paint: a red hand on a flat stone before it
    S3.stone(m, rng, (0.0, -1.05, 0.05), (0.32, 0.22, 0.05), 0.2, mixc(C("#8c8478"), C(red), 0.35), 0.1, 0.03)
    return m


# ================================================================ Hollow Farm burnt

def _scorch(rng, green=0.25):
    sd = V((rng.uniform(0, 50), 0, 0))
    ground = turf(rng, green, EARTH)
    return lambda co, n: mixc(ground(co, n), C("#1c1814"), smooth01(0.9 - co.xy.length / 2.2 + 0.5 * noise.noise(co * 1.8 + sd)))


def gen_burnt(rng, v):
    m = M()
    if v == 0:  # a haystack burnt down to a black heap, straw left only round its foot, still smouldering
        F2.blob(m, rng, (0, 0, 0), (1.9, 1.9, 0.08), _scorch(rng), wob=0.2, sub=3)
        sd = V((rng.uniform(0, 50), 0, 0))
        F2.blob(m, rng, (0, 0, 0), (1.2, 1.1, 1.0), lambda co, n: mixc(C("#8c7a50"), mixc(C("#0c0a08"), C("#2c2620"), smooth01(noise.noise(co * 3 + sd) + 0.2)), smooth01((co.z - 0.08) / 0.08 + 0.4 * noise.noise(co * 4 + sd))),
                "detail", wob=0.25, sub=4, power=0.8)
        stake(m, rng, (0.1, 0.05, 0.3), (0.0, 0.1, 2.1), 0.05, 0.0, False, charred(rng))
        S3.coals(m, rng, (0.2, -0.3, 0.75), (0.5, 0.4, 0.15), 22, 0.05, 0.6)
        for k in range(5):
            log_between(m, rng, on(k * 1.3, 1.2, 0.05), on(k * 1.3 + 0.3, 1.7, 0.03), 0.04, "bark_dead", charred(rng), 2, 0.02, ("broken", "broken"), 6)
    elif v == 1:  # a run of fence burnt and broken on scorched ground, a goblin spear left in it
        F2.blob(m, rng, (0, 0, 0), (2.6, 1.6, 0.06), _scorch(rng), wob=0.25, sub=3)
        xs = [-2.0, -0.7, 0.6, 1.9]
        for i, x in enumerate(xs):
            hgt = rng.uniform(0.7, 1.3)
            log_between(m, rng, (x, 0, -0.2), (x + rng.uniform(-0.06, 0.06), 0, hgt), 0.07, "bark_dead", charred(rng), 3, 0.02, ("flat", "broken"), 7)
            if i < 3 and i != 1:
                for z in (0.45, 0.85):
                    if z < hgt:
                        log_between(m, rng, (x, -0.05, z), (xs[i + 1], -0.05, z - rng.uniform(0, 0.15)), 0.045, "bark_dead", charred(rng), 3, 0.02, ("broken", "broken"), 6)
        log_between(m, rng, (-0.7, -0.4, 0.05), (0.5, -0.8, 0.05), 0.045, "bark_dead", charred(rng), 3, 0.02, ("broken", "broken"), 6)
        spear(m, rng, (1.1, -0.6, -0.2), (1.35, -0.75, 1.3))
        S3.coals(m, rng, (-1.3, 0.2, 0.03), (0.4, 0.3, 0.06), 14, 0.05, 0.5)
        for k in range(6):  # goblin feet in the ash
            S3.stone(m, rng, (-1.8 + k * 0.6, -1.0 + 0.15 * (k % 2), 0.005), (0.07, 0.04, 0.006), 0.4, C("#100c0a"), 0.0, 0.004, 0.0)
    else:  # the farm cart turned over and burnt, sacks of grain split beside it
        F2.blob(m, rng, (0, 0, 0), (2.4, 1.8, 0.06), _scorch(rng), wob=0.25, sub=3)
        r = rot(x=1.35, z=0.2)
        for k in range(5):
            y = -0.7 + k * 0.35
            beam(m, rng, r @ V((-1.3, y, 0.6)) + V((0, 0, 0.55)), r @ V((1.3, y, 0.6)) + V((0, 0, 0.55)), 0.3, 0.05, r @ UP, "#24201c", wear=1.5)
        for x in (-0.9, 0.9):  # the sides of the box, one on the ground, one up in the air
            beam(m, rng, V((x, -0.75, 0.04)), V((x, 0.95, 0.04)), 0.35, 0.05, UP, "#2a241f", wear=1.5)
        for y in (-0.2, 0.4):  # the shafts, broken, sticking out
            log_between(m, rng, (1.25, y, 0.1), (2.6, y + 0.3, 0.55), 0.05, "bark_dead", charred(rng), 3, 0.02, ("flat", "broken"), 6)
        wheel(m, rng, (-0.9, -0.75, 0.52), rot(z=0.2), broken=True)
        wheel(m, rng, (0.9, 1.1, 0.06), rot(x=math.pi / 2), broken=False)
        for k in range(3):
            sack(m, rng, (1.4 + 0.3 * k, -0.9 + 0.4 * k, 0), 0.9, lie=True)
        F2.blob(m, rng, (1.7, -0.4, 0), (0.5, 0.35, 0.06), lambda co, n: mulc(C("#c8b070"), 0.8 + 0.3 * noise.noise(co * 20)), wob=0.3, sub=3)
        S3.coals(m, rng, (-0.3, 0.2, 0.05), (0.6, 0.4, 0.08), 18, 0.05, 0.5)
    grass_foot(m, rng, fern_spots(rng, 5, 2.0, 2.8), 10, 0.3)
    return m


# ================================================================ the quest rework: how it begins, and Edric's trail

def gen_blade(rng, v):
    """An old short sword somebody left standing in the ground, moss round its foot."""
    m = M()
    F2.sword(m, rng, (0.05, 0.0, 0.62), (-0.12, 0.04, -1), ln=0.8, w=0.04)
    for k in range(6):
        rock(m, rng, (0.13, 0.11, 0.09), on(k * 1.05, 0.17 + 0.05 * (k % 2)), 0.4, subdiv=2)
    grass_foot(m, rng, fern_spots(rng, 5, 0.25, 0.5), 9, 0.16)
    return m


def gen_trail(rng, v):
    """Trodden earth with dark drops on it, and a torn strip of cloth caught on a broken branch."""
    m = M()
    F2.blob(m, rng, (0, 0, 0), (0.95, 0.6, 0.035), turf(rng, 0.2, EARTH), wob=0.3, sub=3)
    for k in range(13):
        a, d = k * 2.4, 0.1 + 0.055 * k
        s = rng.uniform(0.03, 0.085)
        F2.blob(m, rng, (math.cos(a) * d * 1.1, math.sin(a) * d * 0.6, 0.03), (s, s * 0.8, 0.012), lambda co, n: mulc(C("#6c1210"), 0.8 + 0.5 * noise.noise(co * 14)), wob=0.3, sub=2)
    log_between(m, rng, (-0.7, 0.35, 0.02), (0.15, 0.42, 0.42), 0.03, "bark_dead", log_col(rng, "#6c5a46", 0.2), 3, 0.03, ("broken", "broken"), 6)
    tl = V((-0.2, 0.36, 0.3))
    grid = [[tl + V((0.03 * i, -0.05 - 0.01 * j, -0.045 * j + 0.012 * math.sin(i * 1.3 + j))) for i in range(8)] for j in range(7)]
    sheet(m, grid, "canvas", lambda co, t: mixc(C("#a89a7c"), C("#6c1210"), smooth01(1.2 * noise.noise(co * 9) + 0.25)), 1.0, outward=lambda q: V((0, -1, 0)), back=C("#5c5040"), skip=lambda i, j: j > 3 + (i * 5) % 3)
    grass_foot(m, rng, fern_spots(rng, 4, 0.7, 1.0), 8, 0.18)
    return m


def gen_frame(rng, v):
    """A timber frame somebody has been putting up for two years: sawn posts on stones, loft boards in front, four rafters."""
    m = M()
    pale, old = "#9a7c54", "#75603f"
    X, Y, H = 2.1, 1.7, 2.5
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            p = V((sx * X, sy * Y, 0))
            S3.stone(m, rng, p + V((0, 0, 0.04)), (0.26, 0.24, 0.14), 0.3, C("#6d6b64"))
            beam(m, rng, p + V((0, 0, 0.1)), p + V((0, 0, H + (0.0 if sy < 0 else 0.0))), 0.2, 0.2, V((0, 1, 0)), old if sx else pale, wear=1.4)
    for sy in (-1, 1):  # plates along, braces in the corners
        beam(m, rng, (-X - 0.2, sy * Y, H + 0.0), (X + 0.2, sy * Y, H + 0.0), 0.2, 0.2, UP, pale, wear=1.2)
        for sx in (-1, 1):
            beam(m, rng, (sx * X, sy * Y, H - 0.85), (sx * (X - 0.8), sy * Y, H - 0.08), 0.12, 0.12, V((0, 1, 0)), pale, wear=1.2)
    for x in (-X, -0.7, 0.7, X):
        beam(m, rng, (x, -Y - 0.15, H + 0.02), (x, Y + 0.15, H + 0.02), 0.16, 0.18, UP, old, wear=1.2)
    for k in range(7):  # the loft: boards in the front half, the last ones not quite in place
        y = -Y - 0.05 + k * 0.31
        beam(m, rng, (-X - rng.uniform(0.05, 0.2), y, H + 0.14), (X + rng.uniform(0.0, 0.25) - (1.4 if k == 6 else 0), y + (0.06 if k == 5 else 0), H + 0.14), 0.28, 0.045, UP, pale if k % 3 else old, wear=1.6)
    for x in (-X, -0.7):  # the rafters she put in while she waited, two pairs
        for sy in (-1, 1):
            beam(m, rng, (x, sy * (Y + 0.35), H - 0.12), (x, 0, H + 1.75), 0.13, 0.14, V((0, -sy, 1)), pale, wear=1.1)
    beam(m, rng, (-X - 0.15, 0, H + 1.72), (-0.45, 0, H + 1.72), 0.12, 0.16, UP, pale)
    for z in (0.45, 0.95, 1.45):  # some boarding on the back wall
        beam(m, rng, (-X, Y + 0.12, z), (X - 1.3 * (z > 1) - 0.6 * (z > 0.5), Y + 0.12, z), 0.05, 0.42, UP, old if z > 1 else pale, wear=1.8)
    # saw horses with a beam half cut, planks, shavings, her bitten lunch bag
    for x in (3.2, 4.4):
        for s in (-1, 1):
            log_between(m, rng, (x - 0.05, 0.2 + s * 0.36, 0), (x + 0.05, 0.2 - s * 0.1, 0.78), 0.045, sides=6)
        log_between(m, rng, (x, -0.2, 0.7), (x, 0.6, 0.7), 0.05, sides=6)
    beam(m, rng, (2.7, 0.2, 0.84), (5.0, 0.24, 0.84), 0.2, 0.18, UP, pale, wear=1.1)
    for k in range(6):
        beam(m, rng, (2.9 + 0.05 * k, 1.7 + 0.12 * (k % 3), 0.05 + 0.055 * (k // 2)), (5.1 - 0.08 * k, 1.8 + 0.14 * (k % 3), 0.05 + 0.055 * (k // 2)), 0.24, 0.045, UP, pale if k % 2 else old, wear=1.8)
    for k in range(26):
        a = rng.uniform(0, 6.28); d = rng.uniform(0.1, 0.9)
        beam(m, rng, (3.8 + math.cos(a) * d, 0.2 + math.sin(a) * d * 0.7, 0.02), (3.86 + math.cos(a) * d, 0.24 + math.sin(a) * d * 0.7, 0.03), 0.05, 0.01, UP, "#c8a66e")
    sack(m, rng, (-2.6, -2.5, 0), 0.6, lie=True)
    grass_foot(m, rng, fern_spots(rng, 9, 1.8, 3.4), 22, 0.32)
    return m


def gen_ladder(rng, v):
    """Eight rungs, two of them chewed. Its foot is at the origin; leaning it reaches back and up to the loft."""
    m = M()
    if v == 0:
        F2.ladder(m, rng, (0.4, -0.2, 0.06), (3.1, 0.7, 0.1), 0.5, 8)
        for k in range(5):  # splinters
            log_between(m, rng, (0.9 + 0.3 * k, 0.55 - 0.12 * k, 0.02), (1.05 + 0.3 * k, 0.6 - 0.1 * k, 0.04), 0.018, segs=1, sides=5)
    else:
        F2.ladder(m, rng, (0, 0, -0.05), (0, 1.02, 3.05), 0.5, 9)
    grass_foot(m, rng, fern_spots(rng, 3, 0.4, 0.9), 8, 0.2)
    return m


F.SETS = [("story_frame", gen_frame, 1), ("story_ladder", gen_ladder, 2), ("story_banner", gen_banner, 3), ("story_wartotem", gen_wartotem, 3), ("story_burnt", gen_burnt, 3), ("story_blade", gen_blade, 1), ("story_trail", gen_trail, 1)]

if __name__ == "__main__":
    F.main()
