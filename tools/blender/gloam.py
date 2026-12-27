"""Gloamfields, the biome between the forest and the lakes: abandoned farms under a fog that never lifts, a dark fairy tale in
the forest's own green. The ground every generator of its kit stands on. Import it INSTEAD of setting up wildwood yourself; it
turns the whole forest vocabulary (tube, card, place, log_between, rock ...) to this land: greens a little deeper and greyer,
granite = mossy fieldstone, stone_block = old farm masonry, planks = dark barn boards, thatch = rotten mossy thatch.

    import gloam as P
    from gloam import *            # M, C, tube, card, place ... + tuft, limb, curve, cloud, boulder, run
    SETS = [("croft_house", gen_croft_house, 4), ...]      # family, generator(rng, variant) -> M, variants
    if __name__ == "__main__": P.run(SETS)

  tools/blender/blend.sh tools/blender/<file>.py [only=croft_,mill_wheel]
  -> assets/source_models/gloam/<family>_<nn>.gltf (+ catalog.json, one line of facts per model)
  tools/blender/blend.sh tools/blender/gloam.py textures [only=fieldstone]     repaint the textures
Pictures: tools/render/gloam_sheet.gd. Fronts face -Y (= Godot +Z), feet on z = 0, metres. A light wind blows towards +X."""
import colorsys
import fcntl
import json
import math
import os
import random
import re
import shutil
import sys
import time
import zlib

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forest_finds as FF  # noqa: E402  (brings goblin_camp, locations, resources3d, wildwood_build)
import goblin_camp as G  # noqa: E402
import items3d as I  # noqa: E402
import locations as L  # noqa: E402
import gloam_tex as PT  # noqa: E402
import resources3d as R  # noqa: E402
import treasure3d as TR  # noqa: E402
import wildwood as W  # noqa: E402
import wildwood_build as B  # noqa: E402
import wildwood_tex as T  # noqa: E402
from forest_finds import barrel, bedroll, cloth, crate, disc, fieldwall, fur, hearth, menhir, rafters, rubble, sack, wheel  # noqa: E402,F401
from goblin_camp import banner_cloth, bone_stick, hide_col, rope, sheet, skull, stake  # noqa: E402,F401
from locations import antlers, beast, block, candle, claws, column, drum, figure, lantern, mound, ribs, rock, rot, sign, timber, tumbled  # noqa: E402,F401
from resources3d import ball, blade, glyph, lump, ring, stem  # noqa: E402,F401
from wildwood import (M, UP, add_rock, add_roots, bark_col, box_uv, bush, card, crown_ao, facing, flare, foliage_normal, leafc, mixc, mulc, path,  # noqa: E402,F401
                      petal_flower, point_on, rand_unit, rock_bm, rock_colour, rotate_towards, smooth01, taper, trunk_path, tube)
from wildwood_build import _bm_box, _bm_cyl, log_between, log_col, place, stone_course_block, weathered  # noqa: E402,F401

FOREST = os.path.join(W.PROJECT, "assets", "source_models", "wildwood")
OUT = os.path.join(W.PROJECT, "assets", "source_models", "gloam")
TEX = os.path.join(OUT, "textures")
GROUND = os.path.join(W.PROJECT, "assets", "textures", "ground_gloam")
ITEMS = os.path.join(W.PROJECT, "assets", "source_models", "items")
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
WIND = Vector((1, 0.12, 0)).normalized()
W.MODE3D = True
W.OUT, W.TEX_DIR = OUT, TEX

# ================================================================ colours: the forest's greens, deeper and greyer; bone, slate and wet wood; one warm accent, candle light

GREEN = W.C  # a colour exactly as written


def C(h, k=1.0):
    r, g, b = (int(h.lstrip("#")[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    hue, sat, val = colorsys.rgb_to_hsv(r, g, b)
    if 40 / 360 < hue < 78 / 360 and sat > 0.3 and val < 0.8:  # yellowed olive -> green (no autumn here)
        r, g, b = colorsys.hsv_to_rgb((70 + (hue * 360 - 40) * 0.5) / 360, sat * 0.85, val * 0.95)
        return GREEN("#%02x%02x%02x" % tuple(round(v * 255) for v in (r, g, b)), k)
    return GREEN(h, k)


W.LEAF.update({
    "grass": "#84a05e", "grass_dry": "#94986c", "straw": "#a8a07c", "reed": "#66784a", "plant": "#6e9254", "fern": "#6f9458",
    "green": "#7c9c5c", "deep": "#587a4c", "yellow": "#94a466", "olive": "#7e8c58", "bush": "#66865a", "birch": "#90a868", "autumn": "#7e8c58", "rust": "#6c7250",
    "spruce": "#5c7e6e", "pine": "#789468", "fir": "#648672", "spruce_dark": "#4a6a60", "twig": "#8c8278",
    # this land's own
    "gloom": "#4c6a4a", "sage": "#8c9c80", "thorn": "#5a7450", "hedge": "#64844e", "nettle": "#55804a", "ivy": "#4a6e44", "yew": "#3c5c44", "willow": "#86a070",
    "barley": "#93a868", "barley_pale": "#aab484", "cabbage": "#86a88c", "cabbage_blue": "#7898a0", "pumpkinleaf": "#64874e", "turnip": "#74985a", "hop": "#8ca85e",
    "dead": "#8a8272", "dead_dark": "#5e574c", "ghost": "#c4ccb8", "white": "#dfe4d8", "mauve": "#8c7488", "violet": "#6a5a80", "blood": "#6e3a34", "blue": "#6c88a0"})
PUMPKIN = ("#54693c", "#6d7f58", "#8c9c94", "#c6c2a8", "#94623e")  # dusky green, sage, grey-blue, bone, and the rare dull orange
WOOD, SACK, ROPE, IRON, BONE = "#8a8076", "#a0927a", "#7c7058", "#5c5a58", "#cfc6ae"
for _mod in list(sys.modules.values()):  # every generator module speaks the fields' colours from now on
    if getattr(_mod, "__file__", None) and os.path.dirname(os.path.abspath(_mod.__file__)) == HERE and getattr(_mod, "C", None) is GREEN and _mod is not sys.modules[__name__]:
        _mod.C = C

# ================================================================ materials: GL_<name>, own textures or the forest's

W.MATERIALS.update({
    "granite": ("fieldstone", False), "stone_block": ("farm_masonry", False), "planks": ("barn_planks", False), "thatch": ("rotten_thatch", False),
    "foliage": ("foliage_gloam", True), "sack": ("sackcloth", False), "homespun": ("homespun", False), "plaster": ("daub", False), "slates": ("slates", False),
    "bark_thorn": ("bark_thorn", False), "wicker": ("wicker", False), "rind": ("pumpkin_rind", False), "soil": ("soil", False), "straw": ("wet_straw", False),
    "foliage_grass": ("foliage", True), "greystone": ("granite", False)})
T.ATLAS_CELLS = PT.GRID
T.ATLAS.update(PT.EXTRA)
R.OWN.update({
    "glow_candle": ("detail", False, 0.0, 0.5, "#ffb04a", 1.3), "glow_witch": ("detail", False, 0.0, 0.4, "#9cd860", 0.9), "glow_wisp": ("detail", False, 0.0, 0.3, "#cfe8c4", 0.9),
    "glow_ember": ("detail", False, 0.0, 0.7, "#ff6a1c", 1.6), "glow_rune": ("detail", False, 0.0, 0.6, "#9cd860", 0.8),
    "gloss_water": ("detail", False, 0.0, 0.06, None, 0), "gloss_glass": ("detail", False, 0.0, 0.1, None, 0), "gloss_wet": ("detail", False, 0.0, 0.28, None, 0), "gloss_horn": ("detail", False, 0.0, 0.34, None, 0),
    "metal_iron": ("detail", False, 0.7, 0.45, None, 0), "metal_rust": ("detail", False, 0.45, 0.72, None, 0), "metal_brass": ("detail", False, 0.8, 0.45, None, 0),
    "metal_pewter": ("detail", False, 0.75, 0.5, None, 0), "metal_silver": ("detail", False, 0.9, 0.36, None, 0), "metal_copper": ("detail", False, 0.8, 0.42, None, 0)})
_forest_material = W.material


def _load(tex):
    if bpy.data.images.get(tex + ".png") is None:
        for folder in (TEX, os.path.join(FOREST, "textures"), os.path.join(ITEMS, "textures"), os.path.join(W.PROJECT, "assets", "source_models", "creatures", "textures")):
            f = os.path.join(folder, tex + ".png")
            if os.path.exists(f):
                bpy.data.images.load(f)
                return


def material(name):
    if name in W._mats:
        return W._mats[name]
    _load(R.OWN[name][0] if name in R.OWN else W.MATERIALS[name][0])
    m = _forest_material(name)
    m.name = "GL_" + name
    return m


W.material = material

# ================================================================ small helpers of the fields


def blade_card(m, *a, **k):
    """card() with the forest's own grass picture (deep green, the same meadow as next door)."""
    n, keep, cells = len(m.faces), T.ATLAS_CELLS, T.ATLAS
    T.ATLAS_CELLS = 4
    try:
        card(m, *a, **k)
    finally:
        T.ATLAS_CELLS = keep
    m.faces[n:] = [(*f[:3], "foliage_grass", *f[4:]) for f in m.faces[n:]]


def tuft(m, rng, at, h=0.8, n=4, cell="grass_tall", tone="grass", wide=1.0, lean=0.22, spread=0.12):
    """A tuft of blades leaning with the wind."""
    for _ in range(n):
        d = (UP + WIND * rng.uniform(lean * 0.4, lean * 1.5) + rand_unit(rng) * 0.14).normalized()
        a = rng.uniform(0, math.pi)
        s = h * rng.uniform(0.75, 1.1)
        (blade_card if cell.startswith("grass") else card)(m, Vector(at) + Vector((rng.gauss(0, spread), rng.gauss(0, spread), -0.03)), d, (math.cos(a), math.sin(a), 0), s, s * wide * 0.9, cell,
             mulc(leafc(tone, rng), rng.uniform(0.85, 1.05)), normal=(UP * 0.8 + d * 0.2), segs=2, ao_tip=0.55, sag=WIND * rng.uniform(0.1, 0.3) * lean / 0.22)


def grass_foot(m, rng, pts, n=10, spread=0.3, h=(0.35, 0.7)):
    """Grass at the foot of built things."""
    for _ in range(n):
        p = Vector(rng.choice(pts)) + Vector((rng.uniform(-spread, spread), rng.uniform(-spread, spread), 0))
        p.z = 0
        tuft(m, rng, p, rng.uniform(*h), 2)


for _mod in (G, L, FF):
    _mod.grass_foot = lambda m, rng, pts, n=10, spread=0.3: grass_foot(m, rng, pts, n, spread)


def sway(rng, at, length, width, drop=0.35, rows=7, cols=4, side=None, taper_to=1.0, ripple=0.12):
    """Grid of points of a cloth held on its windward edge and blown out along the wind (for sheet() / cloth()): rows run
    along the wind, columns down the held edge. side = direction of the held edge (default: down)."""
    side = Vector(side or (0, 0, -1))
    out = side.cross(WIND).normalized()
    ph = rng.uniform(0, 6)
    grid = []
    for i in range(rows + 1):
        t = i / rows
        w = width * (1 + (taper_to - 1) * t)
        grid.append([Vector(at) + WIND * length * t * (1 - 0.12 * t) - UP * drop * length * t * t + side * (width - w) / 2 + side * w * j / cols
                     + out * math.sin(ph + t * 7 + j * 0.5) * ripple * length * t for j in range(cols + 1)])
    return grid


def ribbon(m, rng, at, length, width=0.09, col="#6e3a34", drop=0.6, mat="detail"):
    """A thin strip of cloth hanging and stirring in the wind (two sided)."""
    c = C(col, rng.uniform(0.85, 1.1))
    g = sway(rng, at, length, width, drop, rows=6, cols=1, taper_to=0.6, ripple=0.16)
    for i in range(6):
        q = [g[i][0], g[i + 1][0], g[i + 1][1], g[i][1]]
        n = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
        uv = [(0, i / 6), (0, (i + 1) / 6), (0.1, (i + 1) / 6), (0.1, i / 6)]
        cc = [mulc(c, 0.8 + 0.3 * k) for k in (i / 6, (i + 1) / 6, (i + 1) / 6, i / 6)]
        m.face([m.v(p) for p in q], uv, cc, mat, [n] * 4)
        m.face([m.v(p) for p in q[::-1]], uv[::-1], cc[::-1], mat, [-n] * 4)



MOSS_GREEN = "#557040"
# ================================================================ ready parts: limbs, crowns, stones


def tones(rng, *names):
    return lambda k=0.1: leafc(rng.choice(names), rng, k)


def flat(a, z=0.0):
    return Vector((math.cos(a), math.sin(a), z))


def plain(col):
    c = C(col) if isinstance(col, str) else col
    return lambda f, th, co: c


def grade(lo, hi):
    a, b = C(lo) if isinstance(lo, str) else lo, C(hi) if isinstance(hi, str) else hi
    return lambda f, th, co: mixc(a, b, f)


def curve(rng, a, b, lift=0.5, segs=6, wob=0.05, start=None):
    """Points of a limb from a to b that first follows `start` (default: up) and then reaches out."""
    a, b = Vector(a), Vector(b)
    ln = (b - a).length
    c = a + (Vector(start) if start else UP).normalized() * ln * lift
    return [a * (1 - t) ** 2 + c * 2 * t * (1 - t) + b * t * t + rand_unit(rng) * ln * wob * math.sin(math.pi * t) for t in [i / segs for i in range(segs + 1)]]


def crook(rng, a, b, segs=6, bend=0.16, start=None):
    """Like curve(), but gnarled: it changes its mind at every joint (hawthorn, old apple trees, witches' staves)."""
    pts = curve(rng, a, b, 0.35, segs, 0.0, start)
    ln = (Vector(b) - Vector(a)).length
    return [p + rand_unit(rng) * ln * bend * (0.45 + 0.55 * (i % 2)) * (0 < i < segs) for i, p in enumerate(pts)]


def limb(m, rng, pts, r0, r1, bark="bark_thorn", tint="#8a8078", sides=7):
    c = C(tint) if isinstance(tint, str) else tint
    tube(m, pts, taper(len(pts), r0, r1), bark, sides=sides, colfn=lambda f, th, co: mulc(c, 0.8 + 0.2 * f))
    return pts


def cloud(m, rng, c, r, height, n, cell, tone, size, hollow=0.5, under=0.6, light=1.05):
    """One tier of a crown: a flat dome of leaf cards, brighter on top, in shade below."""
    c = Vector(c)
    for _ in range(n):
        q = rand_unit(rng)
        k = rng.uniform(hollow, 1.0) ** 0.5
        p = c + Vector((q.x * r, q.y * r, (q.z if q.z > 0 else q.z * 0.35) * height)) * k
        out = (Vector(((p.x - c.x) / r, (p.y - c.y) / r, (p.z - c.z) / height + 0.35)).normalized() * 0.85 + UP * 0.25).normalized()
        s = rng.uniform(*size)
        t = max(0.0, min(1.0, 0.45 + 0.55 * (p.z - c.z) / height)) * 0.65 + 0.35 * k
        d = (Vector((q.x, q.y, 0.3)) + WIND * 0.05 + rand_unit(rng) * 0.4).normalized()
        card(m, p - d * s * 0.4, d, rand_unit(rng), s, s, cell, mulc(tone(), (under + (1 - under) * t) * light), normal=out, segs=1, face=facing(out, rng))


def curtain(m, rng, p, out, ln, cell, col, width=0.5):
    """Hanging leaves, moss, ivy."""
    card(m, p, (Vector(out) * 0.3 - UP * 0.9).normalized(), rand_unit(rng), ln, ln * width, cell, col, normal=(Vector(out) + UP * 0.6), segs=3, sag=Vector((0.04, 0, -0.3)), face=(Vector(out) + rand_unit(rng) * 0.5))


def boulder(m, rng, size, at=(0, 0, 0), moss=0.5, sub=3, mat="granite", tint="#ffffff", cuts=6, uv=2.4, sharp=30, rough=0.08, stain=None, sink=0.18, turn=True, moss_col=MOSS_GREEN):
    """Fieldstone: big planes worn round, moss lying on everything that looks up. -> [(centre, normal, area)]"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    sd = Vector([rng.uniform(0, 99) for _ in range(3)])
    planes = [(Vector((rng.gauss(0, 0.14), rng.gauss(0, 0.14), 1)).normalized(), rng.uniform(0.6, 0.78))]
    for k in range(cuts):
        planes.append((flat(k * math.tau / cuts + rng.uniform(-0.35, 0.35), rng.uniform(-0.1, 0.55)).normalized(), rng.uniform(0.6, 0.85)))
    sx, sy, sz = size
    for q in bm.verts:
        co = q.co.copy()
        for n, d in planes:
            e = co.dot(n) - d
            if e > 0:
                co -= n * e * 0.92
        k = 1 + rough * 2 * noise.noise(co * 1.6 + sd) + rough * noise.noise(co * 4.1 - sd)
        led = 0.03 * math.sin((co.z * 7 + noise.noise(co + sd) * 3))
        q.co = Vector((co.x * sx * (k + led), co.y * sy * (k + led), co.z * sz * k))
    lo = min(q.co.z for q in bm.verts)
    for q in bm.verts:
        q.co.z -= lo + sz * sink
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(at)) @ Matrix.Rotation(rng.uniform(0, math.tau) if turn else 0, 4, "Z"), verts=bm.verts)
    bm.normal_update()
    base, mc = C(tint, rng.uniform(0.92, 1.0)), GREEN(moss_col, rng.uniform(1.15, 1.35))

    def col(co, n):
        c = mulc(base, 0.62 + 0.38 * min(1, max(0, (co.z - at[2] + 0.1) / 0.6)))
        c = mixc(c, mc, moss * smooth01((n.z - 0.45) * 2.6 + noise.noise(co * 1.4 + sd) * 1.1))
        if stain:
            s, k = stain(co, n)
            c = mixc(c, s, min(0.95, max(0, k)))
        return c
    m.add_bm(bm, mat, box_uv(uv), col, sharp=math.radians(sharp))
    faces = [(f.calc_center_median(), f.normal.copy(), f.calc_area()) for f in bm.faces]
    bm.free()
    return faces




# ================================================================ build


def bake_look(m):
    """The mood of the land, done on the finished vertex colours so that no generator can fall out of the palette: leaves keep the
    forest's green, a little greyer and deeper; what is yellow among them turns green. Metals, glass, lights and rinds keep theirs."""
    seen = {}

    def one(c, leaf):
        k = (*c, leaf)
        if k not in seen:
            h, sat, v = colorsys.rgb_to_hsv(*[max(0.0, x) for x in c[:3]])
            t = smooth01((h - (0.09 if leaf else 0.16)) / 0.04) * (1 - smooth01((h - 0.48) / 0.05)) * smooth01((sat - 0.08) / 0.12)
            lift = max(0.0, 0.235 - h) * (0.75 if leaf else 0.4) * t
            seen[k] = (*colorsys.hsv_to_rgb(h + lift, sat * (1 - 0.12 * t), v * (1 - 0.1 * t)), *c[3:])
        return seen[k]
    m.faces = [(f[0], f[1], [one(tuple(c), f[3].startswith("foliage")) for c in f[2]], *f[3:]) if not f[3].startswith(("metal", "gloss", "glow", "rind")) else f for f in m.faces]


def _export(ob):
    """Exports the model alone: the pictures already lie in textures/, several generators may run at once."""
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    tmp = os.path.join(OUT, ".tmp_%d" % os.getpid())
    os.makedirs(tmp, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(tmp, ob.name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", use_selection=True, export_apply=True,
                              export_vertex_color="MATERIAL", export_normals=True, export_yup=True, export_extras=False, export_cameras=False, export_lights=False)
    os.makedirs(TEX, exist_ok=True)
    for f in os.listdir(os.path.join(tmp, "textures")) if os.path.isdir(os.path.join(tmp, "textures")) else []:
        have, forest = os.path.join(TEX, f), os.path.join(FOREST, "textures", f)
        if not os.path.exists(have) and not os.path.exists(forest):
            os.replace(os.path.join(tmp, "textures", f), have)
    for ext in (".bin", ".gltf"):
        os.replace(os.path.join(tmp, ob.name + ext), os.path.join(OUT, ob.name + ext))
    shutil.rmtree(tmp)


def slim(path):
    """Pictures the forest already has are read from its folder, not kept twice."""
    g = json.load(open(path))
    for im in g.get("images", []):
        f = os.path.basename(im["uri"])
        for folder in (FOREST,):
            if os.path.exists(os.path.join(folder, "textures", f)):
                im["uri"] = "../wildwood/textures/" + f
    for mt in g["materials"]:
        if mt["name"] == "GL_glow_ember":  # a strong orange burns out to pink in the game's tone mapping
            mt["emissiveFactor"] = [1, 0.13, 0.0]
            mt["extensions"]["KHR_materials_emissive_strength"]["emissiveStrength"] = 0.5
            mt["pbrMetallicRoughness"]["baseColorFactor"] = [0.3, 0.07, 0.01, 1]
    json.dump(g, open(path, "w"), separators=(",", ":"))


def family(name):
    return re.sub(r"_\d+$", "", name)


def catalog(entries):
    """Adds lines to catalog.json (locked: several generators may run at once)."""
    p = os.path.join(OUT, "catalog.json")
    with open(os.path.join(OUT, ".catalog.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        cat = json.load(open(p)) if os.path.exists(p) else {}
        cat.update(entries)
        cat = {k: v for k, v in cat.items() if os.path.exists(os.path.join(OUT, k + ".gltf"))}
        json.dump(dict(sorted(cat.items())), open(p, "w"), indent=1)


def run(sets, category="structure"):
    """sets: (family, generator, variants[, category])."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    forest = {**json.load(open(os.path.join(FOREST, "catalog.json"))), **json.load(open(os.path.join(os.path.dirname(OUT), "plains", "catalog.json")))}
    scene, made, t0, bad = bpy.context.scene.collection, {}, time.time(), []
    for name, fn, count, *cat in sets:
        assert not any(family(k) == name for k in forest), "the forest or the lakes have a family called " + name
        for v in range(count):
            full = "%s_%02d" % (name, v + 1)
            if only and not any(full.startswith(o) for o in only):
                continue
            try:
                m = fn(random.Random(zlib.crc32(("gloam-" + full).encode())), v)
                bake_look(m)
                ob = m.object(full, scene)
                _export(ob)
                slim(os.path.join(OUT, full + ".gltf"))
            except Exception as e:  # one broken model must not stop the others
                import traceback
                traceback.print_exc()
                bad.append(full)
                continue
            made[full] = cat[0] if cat else category
            zs = [p.z for p in m.verts]
            print("  %-24s %6d tris  %d mats  %5.1f x %5.1f x %5.1f m  z %.2f" % (full, sum(len(f[0]) - 2 for f in m.faces), len(ob.data.materials), *ob.dimensions, min(zs)), flush=True)
            bpy.data.objects.remove(ob)
            bpy.context.view_layer.update()
            R.refresh(full)
    catalog(made)
    print("GLOAM: %d models, %.0f s%s" % (len(made), time.time() - t0, "  FAILED: " + ", ".join(bad) if bad else ""))


if __name__ == "__main__":
    a_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "textures" in a_:
        PT.generate(W.save_png, TEX, GROUND, next((a[5:].split(",") for a in a_ if a.startswith("only=")), None))
