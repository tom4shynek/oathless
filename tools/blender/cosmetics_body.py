"""Whole outfits of cosmetics.py (slot "body"): coat with sleeves, belt, gloves, trousers and boots in the style of a theme.
Cut on the hero's own body by hero_body.py, then grown over with what the theme is made of; made light by lighten.py."""
import math

import numpy as np
from mathutils.bvhtree import BVHTree

import armor3d as D
import arms3d as A
import druid_sets as DS
import hero_body as HB
import sculpt as S
from arms3d import BONE, LEAF, LEAF_D, Loc, feather, leaf
from cosmetics import GREEN, LIME, MOONB, SPIRIT, TEAL, TOXIC, VIOLET, deer_skull, flame, ghost, leaves, lines, on, orbs, piece
from cosmetics_head import INK
from creatures import mat
from hero_body import Sdf, arm_axis, leg_axis, trunk
from sculpt import V, lerp, noise, nrm, rgb, rot

HIDES = ["Torso", "Belt", "Arms", "Legs", "Boots", "Hands", "Cloak"]
AT = [(0, -0.30, 1.25), (0, -0.28, 0.55)]


def outfit(id_, theme, title, light, **kw):
    return piece(id_, "body", theme, title, kw.pop("tris", 38000), 4096, light=light, at=AT, hides=HIDES, **kw)


# ------------------------------------------------------------------ dressing

class Suit:
    """The tailored clothes, and what is laid on them."""

    def __init__(self, **p):
        self.p = {**HB.BASE, "vest": "tunic", "deep": 0.012, "baldric": False, "skirt": 0.66, "flap": 0.0, "gown": None, **p}
        self.made = {k: f(self.p) for k, f in (("Torso", HB.torso), ("Belt", HB.belt), ("Arms", HB.arms), ("Hands", HB.hands), ("Legs", HB.legs), ("Boots", HB.boots))}
        for o in [o for o in self.made["Torso"] if o.name.startswith("skirt")]:  # the shirt's tails would show as a second hem
            self.made["Torso"].remove(o)
        self.trees = {}

    def part(self, name):
        return next(o for q in self.made.values() for o in q if o.name.split(".")[0] == name)

    def add(self, where, *obs):
        self.made[where] += obs

    def cast(self, name, o, d):
        """Where a ray meets a part (and which way it looks there), or None."""
        if name not in self.trees:
            ob = self.part(name)
            self.trees[name] = BVHTree.FromPolygons(S.verts(ob).tolist(), [list(f.vertices) for f in ob.data.polygons])
        p, n, _, _ = self.trees[name].ray_cast(tuple(map(float, o)), tuple(map(float, nrm(V(*d)))), 1.0)
        return None if p is None else (V(*p), nrm(V(*n)) * (-1 if n.dot(tuple(map(float, d))) > 0 else 1))

    def chest(self, name, x, z, side=-1):
        return self.cast(name, (x, side * 0.6, z), (0, -side, 0))

    def round(self, name, a, z):
        """Round the trunk: a = 0 in front, clockwise."""
        d = V(math.sin(a), -math.cos(a), 0)
        return self.cast(name, V(0, 0.01, z) + d * 0.55, -d)

    def limb(self, name, axis, sx, a, z):
        c, d = HB.on(axis, sx, z), V(sx * math.sin(a), -math.cos(a), 0)
        return self.cast(name, c + d * 0.13, -d)

    def lay(self, where, host, paths, r, col, name="lines", tris=9000, lift=0.0015):
        """Lit lines on a part: paths of what cast(), chest(), round() or limb() gave; a point missed ends a line."""
        out = []
        for path in paths:
            run = []
            for q in list(path) + [None]:
                if q is None or run and np.linalg.norm(q[0] - run[-1]) > 0.05:
                    if len(run) > 1:
                        out.append(run)
                    run = []
                if q is not None:
                    run.append(q[0] + q[1] * lift)
        if out:
            self.add(where, on(self.part(host), lines(name, out, r, col, 0.0024, tris, 0.45, n=1)))


def drawn(points, step=0.007):
    """A line of (u, v) with a point every few mm."""
    q = np.array(points, float)
    q = S.spline(q, 5) if len(q) > 2 else q
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    u = np.linspace(0, far[-1], max(int(far[-1] / step) + 1, 3))
    return np.stack([np.interp(u, far, q[:, 0]), np.interp(u, far, q[:, 1])], 1)


def mirrored(ls):
    return [[(sx * x, z) for x, z in ln] for ln in ls for sx in ((1, -1) if any(abs(x) > 1e-4 for x, _ in ln) else (1,))]


def cuirass(name, grow, kind, col, disp, paint, low=1.095, neck=1.2, deep=0.05, vox=0.0040, tris=26000):
    """A shell over the breast and the back."""
    v = trunk(grow, col)
    v.ell((0, -0.055, 1.215), (0.117 + grow, 0.067 + grow, 0.124 + grow), k=0.05, col=col)  # over the tunic's own fall
    HB.neck_hole(v, neck, deep)
    hole = HB.armhole(0.084)
    v.disp(disp)
    v.clip(lambda P: -hole(P), k=0.006).clip(lambda P: low - P[..., 2], k=0.004)
    return S.body(name, v, mat(kind), vox * HB.ROUGH, tris, paint, uv=5)


def mist(items, seed, col=TEAL, tip=SPIRIT, L=(0.07, 0.14), r=0.013, down=-0.9):
    """Tongues of spirit fire from points (p, outward)."""
    g, out = np.random.default_rng(seed), []
    for k, (p, n) in enumerate(items):
        q, rr = flame(p, n * 0.5 + V(0, 0, down), g.uniform(*L), r * g.uniform(0.8, 1.2), seed * 50 + k, 0.15 if down < 0 else 0.3)
        out.append((q, rr, col, tip))
    return ghost(S.spikes("mist", out, mat("bone"), 6, 3), lambda P: 0.9)


def rim(suit, name, z, n, off=0.0):
    return [q for q in (suit.round(name, a + off, z) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)) if q]


# ------------------------------------------------------------------ the six

@outfit("stag_suit", "Ghost Stag", "Raiment of the Pale Herd", TEAL)
def stag_suit():
    s = Suit(cloth="#24382c", shirt="#31493a", trousers="#2a2a22", leather="#453522", boots="#33271b", dark="#17150e", pale="#8d7b58", brass="#c4b48c", metal="#b5a884", sleeves="wool")
    z0, k = 1.255, 0.44
    half = [[(0.0, -0.17), (0.022, -0.155), (0.034, -0.1), (0.055, -0.03), (0.058, 0.02), (0.035, 0.05), (0.0, 0.058)], [(0.055, 0.015), (0.09, 0.03), (0.125, 0.02), (0.09, -0.005), (0.058, -0.005)],
            [(0.03, 0.05), (0.055, 0.11), (0.115, 0.17), (0.155, 0.26), (0.14, 0.36), (0.09, 0.43)], [(0.06, 0.115), (0.05, 0.17), (0.06, 0.22)], [(0.115, 0.17), (0.17, 0.19), (0.205, 0.24)],
            [(0.15, 0.25), (0.11, 0.28), (0.1, 0.33)], [(0.155, 0.28), (0.195, 0.32), (0.205, 0.38)], [(0.012, -0.145), (0.016, -0.13)]]
    s.lay("Torso", "vest", [[s.chest("vest", x * k, z0 + z * k) for x, z in drawn(ln, 0.012)] for ln in mirrored(half)], 0.0034, TEAL, "emblem")
    wave = lambda a, j: 0.735 + 0.012 * math.sin(a * 9 + j) + 0.020 * j  # noqa: E731
    s.lay("Torso", "flaps", [[s.round("flaps", a, wave(a, j)) for a in np.linspace(0, 2 * math.pi, 150)] for j in (0, 1)], 0.0026, TEAL, "hem_lines")
    for sx in (-1, 1):  # antlers climb the boots and the bracers
        tine = [[(0.55, 0.12), (0.70, 0.22), (0.45, 0.31), (0.62, 0.40)], [(0.70, 0.22), (1.10, 0.27), (1.20, 0.33)], [(0.45, 0.31), (0.10, 0.36), (0.05, 0.40)]]
        s.lay("Boots", "boots", [[s.limb("boots", leg_axis, sx, a, z) for a, z in drawn(ln)] for ln in tine], 0.0030, TEAL, "boot_lines")
        s.lay("Arms", "bracer", [[s.limb("bracer", arm_axis, sx, a, z) for a, z in drawn(ln)] for ln in ([(1.0, 0.92), (1.3, 0.98), (1.0, 1.05)], [(1.3, 0.98), (1.75, 1.02), (1.85, 1.06)])], 0.0028, TEAL, "arm_lines")
    b, greaves, it = Sdf(), Sdf(), []
    f = s.chest("straps", 0, 1.062)[0]
    deer_skull(Loc(b, f + V(0, -0.012, 0.004), rot(x=18), 0.40))  # the buckle
    eyes = [(f + V(x * 0.0235, -0.050, 0.014), 0.0052, SPIRIT) for x in (-1, 1)]
    for sx in (-1, 1):  # shins and forearms armoured with split bone
        for a, z0_, z1 in ((-0.66, 0.18, 0.43), (0.0, 0.15, 0.47), (0.66, 0.18, 0.43)):
            q = [s.limb("boots", leg_axis, sx, a, z) for z in np.linspace(z0_, z1, 6)]
            greaves.chain([p + n * 0.004 for p, n in filter(None, q)], [0.006, 0.0105, 0.0130, 0.0130, 0.0105, 0.005][:len([1 for x in q if x])], k=0.003, col=BONE)
        for a in (1.15, 1.6, 2.05):
            q = [x for x in (s.limb("bracer", arm_axis, sx, a, z) for z in np.linspace(0.93, 1.05, 5)) if x]
            it.append(([p + n * 0.003 for p, n in q] + [q[-1][0] + q[-1][1] * 0.022 + V(0, 0, 0.040)], [0.0065, 0.0085, 0.0085, 0.0075, 0.0060][:len(q)] + [0.0008], BONE * 0.8, BONE))
    s.add("Belt", S.body("skull", b, mat("bone"), 0.0026, 7000, A.bony(0.5), uv=7), orbs("skull_eyes", eyes, 8))
    s.add("Boots", S.body("greaves", greaves, mat("bone"), 0.0030, 9000, A.bony(0.7), uv=6))
    s.add("Arms", S.spikes("tines", it, mat("bone"), 7, 2))
    g = np.random.default_rng(3)
    low = [x for x in (s.round("flaps", a, 0.69 + g.uniform(0, 0.02)) for a in np.linspace(0, 2 * math.pi, 44)) if x]
    low = [(p, n * (0.0 if p[1] > 0.05 else 1.0)) for p, n in low]  # behind straight down, under the cloak
    s.add("Torso", mist(low, 3))
    s.add("Boots", mist([x for sx in (-1, 1) for a in np.linspace(0, 2 * math.pi, 9, endpoint=False) if (x := s.limb("boots", leg_axis, sx, a, 0.43))], 5, L=(0.05, 0.09), r=0.009, down=0.7))
    return s.made


@outfit("wolf_suit", "Moon Wolf", "Garb of the Night Hunt", MOONB)
def wolf_suit():
    s = Suit(cloth="#1f2a44", shirt="#36425c", trousers="#23283a", leather="#2c2e38", boots="#23242c", dark="#101219", pale="#707887", brass="#a9b4c4", metal="#a9b4c4", sleeves="wool", fur="#59616f", boot="bound", skirt=0.64)
    z0, R = 1.290, 0.062
    moon = []
    for i in range(9):  # a crescent, drawn stroke by stroke
        k = i / 8
        a = np.linspace(-2.15, 2.15, 40) * (1 - 0.06 * k)
        r = lerp(R, R * 0.86, k * (np.cos(a / 2.15 * math.pi / 2) ** 0.8))
        x = -np.cos(a) * r + 0.030 * k * np.cos(a / 2.15 * math.pi / 2)
        moon.append([s.chest("vest", float(u) + 0.008, z0 + float(v)) for u, v in zip(x, np.sin(a) * r)])
    s.lay("Torso", "vest", moon, 0.0034, lerp(MOONB, SPIRIT, 0.5), "emblem", 14000)
    stars = [(q[0] + q[1] * 0.001, r, rgb("#e8f4ff")) for x, z, r in ((0.045, 1.315, 0.0050), (0.028, 1.275, 0.0036), (0.075, 1.255, 0.0042), (-0.080, 1.235, 0.0042), (0.088, 1.340, 0.0034), (-0.045, 1.205, 0.0034), (0.020, 1.205, 0.0044), (-0.092, 1.325, 0.0036))
             if (q := s.chest("vest", x, z))]
    s.add("Torso", on(s.part("vest"), orbs("stars", stars, 8)))
    pine = []
    for i, a in enumerate(np.linspace(0.25, 2 * math.pi - 0.25, 15)):  # a wood along the hem
        h, w = 0.085 + 0.030 * math.sin(i * 2.4), 0.10
        for ln in [[(a, 0.790), (a, 0.790 + h)]] + [[(a, 0.795 + h * u), (a + x * w * (1.05 - u), 0.780 + h * u)] for u in (0.35, 0.6, 0.85) for x in (-1, 1)]:
            pine.append([s.round("flaps", u, v) for u, v in drawn(ln)])
    s.lay("Torso", "flaps", pine, 0.0024, MOONB, "pines", 12000)
    rng, grey = np.random.default_rng(6), rgb(s.p["fur"])
    pal = [grey, grey * 0.65, grey * 1.35, rgb("#8fa6c8"), rgb("#2c313c")]
    down = lambda P, N: np.stack([P[:, 0] * 1.5, P[:, 1] * 1.5, P[:, 0] * 0 - 1], 1)  # noqa: E731
    f, lo, hi = HB.loft(HB.SKIRT, 0.018)
    s.add("Torso", S.fur("hem_fur", s.part("flaps"), Sdf().fn(f, lo, hi), mat("fur"), down, lambda P, N: (0.058 * (P[:, 2] < 0.722), 0.0125), rng, tries=26000, split=3, stations=5, lift=0.22, spacing=0.38, tip=1.5, root=0.45, curl=0.2, pal=pal))
    neck = lambda P, N: (0.050 * ((np.hypot(P[:, 0] / 0.115, (P[:, 1] - 0.01) / 0.125) < 1) & (P[:, 2] > 1.405)), 0.0115)  # noqa: E731
    s.add("Torso", S.fur("collar_fur", s.part("vest"), trunk(0.011), mat("fur"), down, neck, rng, tries=60000, split=3, stations=5, lift=0.30, spacing=0.36, tip=1.5, root=0.45, curl=0.2, pal=pal))
    arm = Sdf()
    for sx in (-1, 1):
        arm.chain([HB.on(arm_axis, sx, 1.10), HB.on(arm_axis, sx, 0.90)], [0.053, 0.036], k=0.01)
        s.lay("Arms", "bracer", [[s.limb("bracer", arm_axis, sx, a, z) for a, z in drawn([(0.85 + j * 0.42, 1.035), (1.05 + j * 0.42, 0.985), (1.05 + j * 0.42, 0.925)])] for j in range(3)], 0.0036, MOONB, "claws")
    s.add("Arms", S.fur("arm_fur", s.part("bracer"), arm, mat("fur"), lambda P, N: down(P, N) * V(0, 0, 1), lambda P, N: (0.040 * (P[:, 2] > 1.052), 0.010), rng, tries=22000, split=3, stations=5, lift=0.30, spacing=0.36, tip=1.5, root=0.45, curl=0.2, pal=pal))
    f = s.chest("straps", 0, 1.062)[0]
    b = Sdf()
    a = np.linspace(-2.2, 2.2, 13)
    b.chain([f + V(-math.cos(t) * 0.030 + 0.006, -0.010, math.sin(t) * 0.030) for t in a], [0.0105 * max(math.cos(t / 2.2 * math.pi / 2), 0.12) for t in a], k=0.003, col=rgb("#c7d4e6"))
    s.add("Belt", S.body("moon_buckle", b, mat("metal"), 0.0022, 2500, None, uv=8), orbs("moon_pearl", [(f + V(0.012, -0.010, 0), 0.0075, SPIRIT)], 10))
    tufts = [x for sx in (-1, 1) for a in np.linspace(0.6, 2 * math.pi - 0.6, 8) if (x := s.limb("gaiter", leg_axis, sx, a, 0.44))]
    s.add("Boots", mist(tufts, 8, MOONB, SPIRIT, (0.06, 0.11), 0.010, 0.75))
    return s.made


def grown(s, where, host, spots, g, L, w, tint=1.0, lit=2):
    """Leaves of the verdant king laid like scales; every second one has shining veins."""
    ls, ve = [], []
    for k, (p, n, down) in enumerate(spots):
        size = g.uniform(*L)
        it = leaf(p + n * 0.006, down + n * 0.30 + V(g.normal(0, 0.12), g.normal(0, 0.12), 0), n + V(0, 0, 0.25), size, g.uniform(*w), LEAF_D * g.uniform(0.7, 1.1) * tint, lerp(LEAF, lerp(rgb("#a8b83c"), LEAF_D, g.random()), g.random() * 0.8) * tint, n * 0.018)
        ls.append(it)
        if k % lit == 0:
            q = [V(*x) + n * 0.0022 for x in it[0]]
            sd = nrm(np.cross(q[3] - q[0], n))
            ve.append([q[0], q[3], q[5]])
            ve += [[q[i], q[i] + sd * m * w[0] * 0.62 + (q[i + 1] - q[i]) * 0.8] for i in (1, 2, 3) for m in (-1, 1)]
    ob = leaves(host, ls)
    s.add(where, ob, on(ob, lines("veins", ve, 0.0021, GREEN, 0.0020, 12000)))


@outfit("verdant_suit", "Verdant King", "Vestment of the Green King", GREEN, tris=46000)
def verdant_suit():
    s = Suit(cloth="#2c3718", shirt="#3f4a22", trousers="#33301f", leather="#46351f", boots="#3a2c1b", dark="#1c1a0e", pale="#857544", brass="#93a04a", metal="#7d7a4a", sleeves="wool", skirt=0.68)
    g, down = np.random.default_rng(12), V(0, 0, -1)
    chest = []
    for j, z in enumerate((1.135, 1.195, 1.255, 1.315, 1.370, 1.420, 1.455)):
        for a in np.linspace(0, 2 * math.pi, 18, endpoint=False) + (0.175 if j % 2 else 0):
            q = s.round("vest", a, z)
            if q and HB.armhole(0.080)(q[0][None])[0] > 0:
                chest.append((*q, down))
    grown(s, "Torso", "scales", chest, g, (0.090, 0.112), (0.026, 0.032))
    rows = [(*q, down) for j, z in enumerate((0.735, 0.815, 0.895, 0.965)) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False) + (0.157 if j % 2 else 0) if (q := s.round("flaps", a, z))]
    grown(s, "Torso", "tails", rows, g, (0.115, 0.150), (0.030, 0.038))
    arm = [(*q, V(0, 0, 1)) for sx in (-1, 1) for j, z in enumerate((0.945, 0.995, 1.040)) for a in np.linspace(0.3, 2 * math.pi + 0.3, 6, endpoint=False) + (0.5 if j % 2 else 0) if (q := s.limb("bracer", arm_axis, sx, a, z)) and abs(q[0][0]) > 0.19]
    grown(s, "Arms", "arm", arm, g, (0.070, 0.090), (0.019, 0.024))
    leg = [(*q, V(0, 0, 1)) for sx in (-1, 1) for j, z in enumerate((0.335, 0.405)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False) + (0.4 if j % 2 else 0) if (q := s.limb("boots", leg_axis, sx, a, z))]
    grown(s, "Boots", "leg", leg, g, (0.085, 0.110), (0.024, 0.030))
    f = s.chest("straps", 0, 1.062)[0]
    face = [(leaf(f + V(0, -0.010, 0) + V(math.cos(a), 0, math.sin(a)) * 0.010, V(math.cos(a), -0.25, math.sin(a)), V(0, -1, 0), 0.050, 0.013, LEAF_D, LIME * 0.8)) for a in np.linspace(0, 2 * math.pi, 9, endpoint=False)]
    s.add("Belt", leaves("buckle", face), orbs("bud", [(f + V(0, -0.018, 0), 0.0130, LIME)], 10))
    for sx in (-1, 1):  # a tendril winds up each leg and each arm
        s.lay("Legs", "trousers", [[s.limb("trousers", leg_axis, sx, a, z) for a, z in zip(np.linspace(0, 7.5, 90), np.linspace(0.47, 0.74, 90))]], 0.0030, GREEN, "tendril")
        s.lay("Arms", "sleeves", [[s.limb("sleeves", arm_axis, sx, a, z) for a, z in zip(np.linspace(0, 8.5, 90), np.linspace(1.09, 1.33, 90))]], 0.0028, GREEN, "tendril_arm")
    return s.made


@outfit("blight_suit", "Blight Thorn", "Carapace of the Thornheart", TOXIC, tris=44000)
def blight_suit():
    s = Suit(cloth="#23271a", shirt="#2e2f20", trousers="#26251b", leather="#2f2a1c", boots="#29241a", dark="#13130c", pale="#6b6a3c", brass="#7d8238", metal="#6d7040", sleeves="wool", knees=True)
    g = np.random.default_rng(9)
    ridge = lambda P: -0.0085 * (np.abs(np.sin((np.arctan2(P[..., 0], -P[..., 1]) * 0.15 + noise(P * V(1, 1, 0.45), 11, 2) * 0.045) * 95)) ** 0.5 - 0.62)  # noqa: E731
    cu = cuirass("barkplate", 0.022, "bark", rgb("#4b4733"), ridge, DS.mossed(0.25, 17), tris=30000)
    s.add("Torso", cu)
    heart = s.chest("barkplate", 0.012, 1.285)[0]
    s.add("Torso", orbs("core", [(heart + V(0, 0.006, 0), 0.026, TOXIC)], 14))
    cr = []
    for i in range(11):  # it broke the bark open
        a, z, x = i / 11 * 2 * math.pi + g.uniform(-0.15, 0.15), heart[2], heart[0]
        pts = [(x, z)]
        for _ in range(9):
            a += g.normal(0, 0.24)
            x, z = x + math.cos(a) * 0.0125, z + math.sin(a) * 0.0135
            pts.append((x, z))
        cr.append([s.chest("barkplate", u, v) for u, v in drawn(pts[1:])])
    s.lay("Torso", "barkplate", cr, 0.0042, TOXIC, "cracks", 12000, 0.003)
    back = [[s.chest("barkplate", x + 0.012 * math.sin(z * 55 + x * 90), z, 1) for z in np.linspace(z0, z1, 40)] for x, z0, z1 in ((-0.075, 1.20, 1.36), (-0.028, 1.14, 1.40), (0.030, 1.18, 1.42), (0.080, 1.13, 1.31))]
    s.lay("Torso", "barkplate", back, 0.0038, TOXIC, "back_sap", 7000, 0.002)
    # slabs of bark hang from the belt, parted where he walks
    f, lo, hi = HB.loft(HB.SKIRT, 0.022)
    under = HB.loft(HB.SKIRT, 0.006)[0]
    ang = lambda P: np.arctan2(P[..., 0], -P[..., 1])  # noqa: E731
    slot = lambda P: (np.abs(np.sin(ang(P) * 4.5 + noise(P * V(0, 0, 1), 8, 4) * 0.10)) - 0.10) * 0.045  # noqa: E731
    hem = lambda P: 0.755 + 0.030 * np.sin(np.floor((ang(P) + math.pi) * 4.5 / math.pi) * 2.3) + 0.016 * noise(P * V(1, 1, 0.2), 60, 5)  # noqa: E731
    sl = Sdf().fn(f, lo, hi, col=rgb("#4b4733")).disp(ridge)
    sl.clip(lambda P: -under(P), k=0.003).clip(lambda P: hem(P) - P[..., 2], k=0.004).clip(lambda P: -slot(P), k=0.004).clip(lambda P: P[..., 2] - 1.035, k=0.004)
    s.add("Torso", S.body("slabs", sl, mat("bark"), 0.0040 * HB.ROUGH, 22000, DS.mossed(0.25, 18), uv=5))
    glow = []
    for i in range(9):
        a = (i + 0.5) * math.pi / 4.5 + g.uniform(-0.1, 0.1)
        z1 = g.uniform(0.80, 0.86)
        glow.append([s.round("slabs", a + 0.07 * math.sin(z * 70 + i), z) for z in np.linspace(z1 + 0.13, z1, 24)])
    s.lay("Torso", "slabs", glow, 0.0034, TOXIC, "slab_sap", 6000, 0.002)
    vines, th = Sdf(), []

    def creeper(where, host, path, r, every=4, up=0.0):
        q = [(p + n * up, n) for p, n in filter(None, path)]
        vines.chain([p + n * r * 0.55 for p, n in q], [r * (1.1 - 0.5 * i / len(q)) for i in range(len(q))], n=1, k=0.004, col=rgb("#3d4429"))
        for i in range(2, len(q), every):
            p, n = q[i]
            d = nrm(n + V(*g.normal(0, 0.35, 3)))
            L = g.uniform(0.020, 0.042)
            th.append((where, ([p, p + d * L * 0.55, p + d * L + V(0, 0, L * 0.25)], [0.0062, 0.0040, 0.0005], rgb("#2a3320"), rgb("#a9c44a"))))
    T = lambda n: np.linspace(0, 1, n)  # noqa: E731
    for a0, turn, z0, z1 in ((0.6, 4.6, 1.11, 1.42), (3.5, -4.2, 1.11, 1.40), (2.0, 3.0, 1.12, 1.36)):
        creeper("Torso", "barkplate", [s.round("barkplate", a0 + turn * t, lerp(z0, z1, t)) for t in T(46)], 0.0092)
    for a0, turn in ((0.3, 3.6), (3.4, 3.4), (5.0, -3.4)):
        creeper("Torso", "flaps", [s.round("flaps", a0 + turn * t, lerp(0.98, 0.78, t)) for t in T(44)], 0.0085, 5, 0.018)
    tv, vines = vines, Sdf()
    s.add("Torso", S.body("vines", tv, mat("bark"), 0.0034, 16000, DS.mossed(0.4, 20), uv=7))
    for where, host, axis, z0, z1 in (("Arms", "bracer", arm_axis, 0.92, 1.05), ("Boots", "boots", leg_axis, 0.14, 0.44)):
        vines = Sdf()
        for sx in (-1, 1):
            for a0 in (0.2, 3.3):
                creeper(where, host, [s.limb(host, axis, sx, a0 + 4.2 * t, lerp(z0, z1, t)) for t in T(34)], 0.0070, 4)
        s.add(where, S.body("vines_" + host, vines, mat("bark"), 0.0032, 9000, DS.mossed(0.4, 20), uv=7))
    for where in ("Torso", "Arms", "Boots"):
        s.add(where, S.spikes("thorns", [t for w, t in th if w == where], mat("horn"), 6, 2))
    for sx in (-1, 1):  # great thorns at the elbows and knees
        k = [([p - n * 0.004, p + n * 0.045, p + n * 0.080 + V(0, 0, 0.045)], [0.0140, 0.0085, 0.0006], rgb("#20271a"), TOXIC) for a, z in ((3.14, 1.055), (2.6, 1.02)) if (q := s.limb("bracer", arm_axis, sx, a, z)) for p, n in [q]]
        s.add("Arms", S.spikes("spines", k, mat("horn"), 7, 3))
        s.lay("Boots", "boots", [[s.limb("boots", leg_axis, sx, a + 0.25 * math.sin(z * 60), z) for z in np.linspace(0.13, 0.40, 40)] for a in (0.5, 1.4)], 0.0034, TOXIC, "sap")
    return s.made


@outfit("raven_suit", "Raven Omen", "Dress of the Raven Court", VIOLET, tris=48000)
def raven_suit():
    s = Suit(vest="quilt", deep=0.010, cloth="#1d1a26", shirt="#262231", trousers="#1c1a22", leather="#211c26", boots="#18151c", dark="#0c0a10", pale="#5b5268", brass="#8e87a0", metal="#8e87a0", sleeves="wool", skirt=0.70)
    g = np.random.default_rng(14)

    def plumes(where, name, spots, L, w, lit=0.62):
        fe, qu = [], []
        for p, n, d in spots:
            shine = g.random()
            f = feather(p + n * 0.006, d + n * 0.24, n + V(0, 0, 0.2), g.uniform(*L), w, INK, lerp(rgb("#1f1c2a"), rgb("#55438a"), shine), n * 0.016, int(g.integers(99)))
            fe.append(f)
            if shine > lit:
                qu.append([f[0][2] + n * 0.0025, f[0][7] + n * 0.0025, f[0][11] + n * 0.002])
        ob = leaves(name, fe, "skin")
        s.add(where, ob, on(ob, lines("quills", qu, 0.0026, VIOLET, 0.0022, 6000)))
    down = V(0, 0, -1)
    plumes("Torso", "tail", [(*q, down) for j, z in enumerate((0.80, 0.90, 0.985)) for a in np.linspace(0, 2 * math.pi, 19, endpoint=False) + (0.165 if j % 2 else 0) if (q := s.round("flaps", a, z)) and not (j == 0 and abs(math.sin(a / 2)) < 0.12)], (0.20, 0.27), 0.025)
    plumes("Torso", "breast", [(*q, down + V(-q[0][0] * 2.5, 0, 0)) for j, z in enumerate((1.285, 1.330, 1.375, 1.415, 1.450)) for a in np.linspace(0, 2 * math.pi, 23, endpoint=False) + (0.137 if j % 2 else 0) if (q := s.round("vest", a, z)) and HB.armhole(0.076)(q[0][None])[0] > 0 and abs(math.sin(a / 2)) > 0.07], (0.095, 0.130), 0.017)
    plumes("Arms", "cuffs", [(*q, V(0, 0, 1)) for sx in (-1, 1) for j, z in enumerate((1.00, 1.045)) for a in np.linspace(0.5, 2 * math.pi + 0.5, 8, endpoint=False) + (0.4 if j else 0) if (q := s.limb("bracer", arm_axis, sx, a, z)) and abs(q[0][0]) > 0.185], (0.085, 0.125), 0.014)
    plumes("Boots", "boot_tops", [(*q, V(0, 0, 1)) for sx in (-1, 1) for a in np.linspace(0, 2 * math.pi, 9, endpoint=False) if (q := s.limb("boots", leg_axis, sx, a, 0.415))], (0.090, 0.120), 0.017)
    b, f = Sdf(), s.chest("straps", 0, 1.062)[0]
    L = Loc(b, f + V(0, -0.016, 0.006), rot(x=62), 0.42)  # a raven's skull for a buckle
    L.ell((0, 0, 0), (0.055, 0.07, 0.052), k=0.02, col=BONE)
    L.chain([(0, -0.05, -0.005), (0, -0.13, -0.012), (0, -0.2, -0.05)], [0.034, 0.022, 0.003], k=0.02, col=BONE)
    L.ell((0.042, -0.03, 0.008), (0.022, 0.024, 0.022), k=0.005, sym=True, mode="-")
    s.add("Belt", S.body("skull", b, mat("bone"), 0.0022, 4000, A.bony(0.6), uv=8), orbs("skull_eyes", [(L.p((k * 0.036, -0.030, 0.010)), 0.0050, VIOLET) for k in (-1, 1)], 8))
    for sx in (-1, 1):
        claw = [[(0.2, 0.14), (0.5, 0.20), (0.2, 0.27), (0.5, 0.35)], [(1.3, 0.14), (1.0, 0.20), (1.3, 0.27), (1.0, 0.35)]]
        s.lay("Boots", "boots", [[s.limb("boots", leg_axis, sx, a, z) for a, z in drawn(ln)] for ln in claw], 0.0026, VIOLET, "boot_lines")
        s.lay("Arms", "bracer", [[s.limb("bracer", arm_axis, sx, a, z) for a, z in drawn(ln)] for ln in ([(0.9, 0.92), (1.2, 0.95), (0.9, 0.99)], [(1.7, 0.92), (1.4, 0.95), (1.7, 0.99)])], 0.0026, VIOLET, "arm_lines")
    return s.made


@outfit("widow_suit", "Curiosities", "Shell of the Widow", VIOLET, tris=40000)
def widow_suit():
    s = Suit(cloth="#1a1522", shirt="#251d30", trousers="#1c1824", leather="#241b2c", boots="#1a141f", dark="#0d0a11", pale="#6a5586", brass="#7a5da6", metal="#7a5da6", sleeves="wool", knees=True)
    seg = lambda P: 0.0100 * (1 - np.abs(((P[..., 2] - 1.095 - 0.10 * np.maximum(0.10 - np.abs(P[..., 0]), 0) * (P[..., 1] < 0)) / 0.052) % 1.0) ** 1.5) - 0.004  # noqa: E731
    s.add("Torso", cuirass("chitin", 0.018, "chitin", rgb("#2d2438"), seg, D.dyed(rgb("#4a3860"), 18, 0.5), tris=30000))
    eyes, socket = [], Sdf()
    for x, z, r in ((0.026, 1.345, 0.0150), (0.058, 1.362, 0.0110), (0.022, 1.385, 0.0085), (0.050, 1.395, 0.0070)):  # eight of them on the breast
        for sx in (-1, 1):
            q = s.chest("chitin", sx * x, z)
            if q:
                eyes.append((q[0] + q[1] * r * 0.35, r, lerp(VIOLET, rgb("#ff5fa8"), 0.2)))
                socket.ell(q[0], (r * 1.40, r * 0.9, r * 1.40), k=0.004, col=rgb("#3a2c44"))
    s.add("Torso", orbs("eyes", eyes, 12), S.body("sockets", socket, mat("chitin"), 0.0024, 4000, D.dyed(rgb("#4a3860"), 18, 0.5), uv=6))
    legs = []
    for sx in (-1, 1):  # she holds him from behind: four pairs of legs round the ribs
        for z0, z1, end in ((1.330, 1.290, 0.42), (1.270, 1.225, 0.34), (1.210, 1.165, 0.30), (1.155, 1.115, 0.36)):
            q = []
            for t in np.linspace(0, 1, 9):
                hit = s.round("chitin", sx * lerp(math.pi - 0.10, end, t), lerp(z0, z1, t) + 0.030 * math.sin(math.pi * t))
                if hit:
                    q.append(hit[0] + hit[1] * (0.010 + 0.022 * math.sin(math.pi * t) ** 0.7 if t < 1 else 0.004))
            legs.append((q, [0.0135, 0.0125, 0.0115, 0.0110, 0.0100, 0.0090, 0.0075, 0.0055, 0.0010][-len(q):], rgb("#1c1722"), rgb("#6a4c94")))
    s.add("Torso", S.spikes("legs", legs, mat("chitin"), 8, 3))

    def web(cast, cu, cv, ru, rv, spokes=11, rings=6, a0=0.0, a1=2 * math.pi):
        out, way = [], np.linspace(a0, a1, spokes, endpoint=a1 - a0 < 6)
        for a in way:
            out.append([cast(cu + math.cos(a) * ru * t, cv + math.sin(a) * rv * t) for t in np.linspace(0.04, 1, 26)])
        for j in range(1, rings + 1):
            k = j / rings * 0.95
            for a, b in zip(way, np.roll(way, -1)):
                b = b + (2 * math.pi if b < a else 0)
                if b - a > 1.2:
                    continue
                sag = [1 - 0.55 * math.sin(math.pi * t) * (b - a) * 0.5 for t in np.linspace(0, 1, 9)]
                out.append([cast(cu + math.cos(lerp(a, b, t)) * ru * k * m, cv + math.sin(lerp(a, b, t)) * rv * k * m) for t, m in zip(np.linspace(0, 1, 9), sag)])
        return out
    s.lay("Torso", "chitin", web(lambda u, v: s.chest("chitin", u, v, 1), 0.0, 1.28, 0.125, 0.15), 0.0026, VIOLET, "web_back", 14000, 0.002)
    s.lay("Torso", "flaps", web(lambda a, z: s.round("flaps", a, z), 0.95, 0.965, 0.75, 0.26, 7, 5, math.pi, 2 * math.pi) + web(lambda a, z: s.round("flaps", a, z), -0.95, 0.965, 0.75, 0.26, 7, 5, math.pi, 2 * math.pi)
          + web(lambda a, z: s.round("flaps", a, z), math.pi, 0.965, 1.0, 0.26, 9, 5, math.pi, 2 * math.pi), 0.0022, VIOLET, "web_hem", 14000)
    spines = []
    for sx in (-1, 1):
        s.lay("Boots", "boots", web(lambda a, z, sx=sx: s.limb("boots", leg_axis, sx, a, z), 0.55, 0.43, 1.5, 0.24, 7, 4, math.pi, 2 * math.pi), 0.0024, VIOLET, "web_boot")
        s.lay("Arms", "bracer", web(lambda a, z, sx=sx: s.limb("bracer", arm_axis, sx, a, z), 1.45, 0.985, 0.9, 0.055, 8, 3), 0.0020, VIOLET, "web_arm")
        for a, z in ((3.0, 0.95), (3.0, 1.00), (3.0, 1.05)):
            if q := s.limb("bracer", arm_axis, sx, a, z):
                p, n = q
                spines.append(([p - n * 0.003, p + n * 0.022, p + n * 0.040 + V(0, 0, 0.022)], [0.0085, 0.0055, 0.0006], rgb("#1c1722"), VIOLET))
    s.add("Arms", S.spikes("spines", spines, mat("chitin"), 7, 3))
    f = s.chest("straps", 0, 1.062)[0]
    glass = [([f + V(0, -0.012, sz * 0.002), f + V(0, -0.012, sz * 0.030)], [0.0020, 0.0200], VIOLET, VIOLET) for sz in (-1, 1)]
    s.add("Belt", S.spikes("hourglass", glass, mat("glow"), 8, 3))
    return s.made
