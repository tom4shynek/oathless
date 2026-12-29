"""Bonus cosmetics that shine: masks, crowns, hoods, shoulders, cloaks, wings and weapons in eleven themes (Blender, headless).

Light and baked like the rest of the gear. What each is called in the game and how it is earned: tools/cosmetics/cosmetics_plan.py.

  parts of the material "ghost"   their own see-through surface: vertex colour = tint, UV v = how solid (fx/spirit.gdshader)
  parts of the material "glow"    baked into the emission texture (or, marked with on(host, ..), painted on the part they lie on)

Run:
  Blender -b --factory-startup --python tools/blender/cosmetics.py -- [only=stag_mask,stag_staff | only=stag_] [out=/dir]
    -> assets/source_models/cosmetics/<id>.gltf + textures/ + <id>.json (then re-import and tools/render/cosmetic_icons.gd)
Photographs: tools/render/cosmetics_photos.gd
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.modules.setdefault("cosmetics", sys.modules[__name__])
import arms3d as A  # noqa: E402
import armor3d as D  # noqa: E402
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import druid_sets as DS  # noqa: E402
import gear_magic as M  # noqa: E402
import hero as HR  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import sculpt as S  # noqa: E402
from arms3d import Loc, frame  # noqa: E402
from creatures import mat, mix  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, nrm, rgb, smoothstep as ss  # noqa: E402

OUT = os.path.join(C.ROOT, "assets", "source_models", "cosmetics")
C.MATS["ghost"] = ("none", 0.4, 0.0, 1.0, True)
C.MATS["glow"] = ("none", 0.4, 0.0, 2.6, False)  # these are meant to shine
C.MATS["horn"] = ("bone", 0.28, 0.0, 0.0, False)
h = HS.h
joints = HS.joints

TEAL, SPIRIT = rgb("#1fd6a8"), rgb("#8ff5dc")
GREEN, LIME = rgb("#3fe05a"), rgb("#b4ee4c")
GOLD, AMBER = rgb("#ffbe3c"), rgb("#ff7a1e")
VIOLET, MOONB = rgb("#8d4dff"), rgb("#6fb0ff")
TOXIC, ROSE = rgb("#8ae600"), rgb("#ff5fa8")

PIECES = {}
# Taken out of the game (2026-12-22, too many looks): made only when asked for by name; the models lie in archive/cosmetics.
SHELVED = ("Glowcap", "Nightbloom", "Luna Moth", "Foxfire")


def piece(id_, slot, theme, title, tris=7000, size=1024, light=TEAL, at=None, power=1.0, hides=(), motes=True):
    """slot: head, shoulders, back, body (a whole outfit), weapon, bow, shield. at = where its light sits (hero space, or the weapon's own)."""
    def put(f):
        PIECES[id_] = dict(fn=f, id=id_, slot=slot, theme=theme, title=title, tris=tris, size=size, light=[float(x) for x in light],
                           at=[[float(x) for x in p] for p in (at or [])], power=power, hides=list(hides), motes=motes)
        return f
    return put


# ------------------------------------------------------------------ parts

def H(x, y, z):
    return h + V(x, y, z)


def on(host, light):
    light["on"] = host.name
    return light


def glow(name, s, vox=0.0024, tris=3000):
    return S.body(name, s, mat("glow"), vox, tris, None, uv=5, ao=0)


def set_uv(ob, uv):
    me = ob.data
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    la = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    la.data.foreach_set("uv", np.asarray(uv, np.float32)[li].ravel())


def ghost(ob, fade=None):
    """Turns a part into spirit stuff; fade(P) 0..1 (thin things up to 2.5) = how solid it is."""
    ob.data.materials.clear()
    ob.data.materials.append(mat("ghost"))
    P = S.verts(ob)
    f = np.ones(len(P)) if fade is None else np.clip(np.broadcast_to(fade(P), len(P)), 0, 2.5)
    set_uv(ob, np.stack([P[:, 2] * 2 + P[:, 0], f], 1))
    ob.data.polygons.foreach_set("use_smooth", np.ones(len(ob.data.polygons), bool))
    return ob


def spirit(name, s, col, vox=0.006, tris=1500, fade=None):
    return ghost(S.body(name, s, mat("glow"), vox, tris, lambda P, N, c: np.broadcast_to(col, c.shape).copy(), uv=3, ao=0), fade)


def sheet(name, pos, col, nt=60, ns=24, kind="cloth", thick=0.0016, keep=None, lift=0.0, fade=None, uv=5):
    """A thin membrane, both sides: pos(t, s) -> points, t 0..1 along it, s -1..1 across; col(t, s) -> colours."""
    T, Q = np.meshgrid(np.linspace(0, 1, nt), np.linspace(-1, 1, ns), indexing="ij")
    P = np.asarray(pos(T, Q), np.float32)
    N = nrm(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    e = thick + lift
    Vt = np.concatenate([(P + N * e).reshape(-1, 3), (P - N * e).reshape(-1, 3)])
    c = np.broadcast_to(np.asarray(col(T, Q), np.float32), P.shape).reshape(-1, 3)
    i = np.arange(nt * ns).reshape(nt, ns)
    a, b, c_, d = i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]
    F_ = np.stack([a, b, c_, d], -1)
    if keep is not None:
        m = keep(T, Q)
        F_ = F_[(m[:-1, :-1] + m[1:, 1:] + m[1:, :-1] + m[:-1, 1:]) > 0]
    F_ = F_.reshape(-1, 4)
    Fc = np.concatenate([F_, F_[:, ::-1] + nt * ns])
    fd = np.ones(T.shape) if fade is None else np.clip(fade(T, Q), 0, 1)
    U = np.stack([T * 2, fd], -1).reshape(-1, 2) if kind == "ghost" else P.reshape(-1, 3)[:, [0, 2]] * uv
    ob = S.to_object(name, Vt, Fc, mat(kind), np.clip(np.concatenate([c, c]), 0, 1), np.concatenate([U, U]))
    if keep is not None:
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
    return ob


def lines(name, paths, r, col, vox=0.0022, tris=3000, taper=0.7, host=None, n=3):
    """Lit cords along the paths, thinner to the end."""
    s = Sdf()
    for p in paths:
        m = max(len(p) - 1, 1)
        s.chain([tuple(q) for q in p], [r * (1.1 - taper * i / m) for i in range(m + 1)], n=n, k=0.002, col=col)
    ob = glow(name, s, vox, tris)
    return on(host, ob) if host is not None else ob


def orbs(name, items, seg=10):
    return S.eyes(name, items, mat("glow"), seg)


def bark(name, s, vox=0.0036, tris=14000, moss=0.6, col2=None, uv=6):
    return S.body(name, DS.rough(s, 60, 0.004), mat("bark"), vox, tris, DS.mossed(moss, 20) if col2 is None else D.dyed(col2, 14, moss), uv=uv)


def bone(name, s, vox=0.0034, tris=16000, dirt=0.6):
    return S.body(name, s, mat("bone"), vox, tris, A.bony(dirt), uv=6)


def hollow(s, grow=0.014, back=0.015, slope=0.35):
    """Makes a mask of a solid: room for the face, open behind."""
    i = D.skull(grow, None)
    i.ell(H(0, -0.045, -0.055), (0.078, 0.078, 0.1), k=0.04)
    s.fn(i.eval, h - 0.28, h + 0.28, mode="-", k=0.003)
    return s.clip(lambda P: P[..., 1] - h[1] - back + (P[..., 2] - h[2]) * -slope * (P[..., 2] > h[2]), k=0.004)


def brow(grow=0.018, z=0.075, n=17, a0=-180, a1=180):
    """Points round the head."""
    f = D.skull(grow, None)
    return [S.hit(f, H(0, 0.02, z), (math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)) for a in np.linspace(a0, a1, n)]


def strap(z=0.02, col=A.LE):
    s = Sdf().chain([tuple(p) for p in brow(0.004, z, 17, 60, 300)], [0.0062] * 17, k=0.003, col=col)
    return S.body("strap", s, mat("leather"), 0.0036, 2500, A.wear(0.5, 28), uv=7)


def deer_skull(L, col=A.BONE):
    L.ell((0, 0.0, 0.05), (0.078, 0.1, 0.066), k=0.04, col=col)
    L.ell((0.052, -0.07, 0.03), (0.036, 0.045, 0.038), k=0.03, col=col, sym=True)
    L.cone((0, -0.07, 0.015), (0, -0.25, -0.075), 0.058, 0.029, k=0.04, col=col)
    L.ell((0, -0.262, -0.083), (0.029, 0.026, 0.017), k=0.02, col=col)
    L.cone((0.045, -0.06, -0.03), (0.024, -0.2, -0.082), 0.02, 0.011, k=0.02, col=col, sym=True)
    L.ell((0.064, -0.095, 0.026), (0.024, 0.031, 0.022), k=0.008, col=A.BONE_D, sym=True, mode="-")
    L.ell((0.0095, -0.245, -0.048), (0.0085, 0.036, 0.013), k=0.004, sym=True, mode="-")
    L.ell((0.047, -0.165, -0.03), (0.011, 0.038, 0.013), k=0.006, sym=True, mode="-")
    return L


def antler(root, sx, k=1.0, wide=1.0):
    """The great antler of the epic hood, scaled about its root."""
    items, beam, rr = DS.crown(V(*root), sx)
    f = lambda p: tuple(V(*root) + (V(*p) - V(*root)) * V(k * wide, k, k))  # noqa: E731
    return [([f(p) for p in it[0]], [r * k ** 0.8 for r in it[1]], it[2], it[3]) for it in items], [V(*f(p)) for p in beam], [r * k ** 0.8 for r in rr]


def leaves(name, items, kind="leaf"):
    return A.lenses("leaves_" + name, items, kind)


def cape_lines(ob, paths, r, col, name="emblem", tris=9000, taper=0.45, n=3):
    """Lit lines of (x, z) laid on the back of a cloak and baked into it."""
    P = S.verts(ob)

    def at(x, z):
        near = P[np.argsort((P[:, 0] - x) ** 2 + (P[:, 2] - z) ** 2)[:24]]
        return V(x, float(near[:, 1].max()) + 0.002, z)
    s = Sdf()
    for ln in paths:
        w = r
        if len(ln[0]) == 3:
            w = ln[0][2]
        q = S.spline([[p[0], p[1]] for p in ln], n) if len(ln) > 2 else np.array([ln[0][:2], ln[-1][:2]])
        far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])  # a point every 6 mm, so that no fold of the cloth covers it
        u = np.linspace(0, far[-1], max(int(far[-1] / 0.006) + 1, 3))
        q = np.stack([np.interp(u, far, q[:, 0]), np.interp(u, far, q[:, 1])], 1)
        s.chain([tuple(at(x, z)) for x, z in q], [w * (1.1 - taper * i / (len(q) - 1)) for i in range(len(q))], n=1, k=0.003, col=col)
    return on(ob, glow(name, s, 0.0036, tris))


def cape_dots(ob, items, col, name="stars"):
    P = S.verts(ob)
    out = []
    for x, z, r in items:
        near = P[np.argsort((P[:, 0] - x) ** 2 + (P[:, 2] - z) ** 2)[:8]]
        out.append((V(x, float(near[:, 1].max()), z), r, col))
    return on(ob, orbs(name, out, 8))


def flame(p, d, L, r, seed=0, bend=0.35, n=7):
    """Points and radii of a tongue of spirit fire from p along d."""
    g = np.random.default_rng(seed)
    p, d = V(*p), nrm(V(*d))
    sd = nrm(np.cross(d, V(0.3, 1, 0.2)))
    ph = g.uniform(0, 6)
    t = np.linspace(0, 1, n)
    pts = [tuple(p + d * L * x + sd * L * 0.12 * math.sin(x * 5 + ph) * x + V(0, 0, 1) * L * bend * x * x) for x in t]
    return pts, [max(r * (0.55 + 1.5 * x) * (1 - x) ** 0.9 * 1.3, 0.0012) for x in t]


def shoulder(sx):
    """Middle of a shoulder pad and its outward direction."""
    a = joints(sx)[3]
    return a + V(sx * 0.008, 0.002, 0.006), nrm(V(sx * 0.6, 0, 0.75))


def pads(col, n=3, r0=0.097, kind="bark", moss=0.6, name="pad", step=0.04, t=0.0075, tris=10000):
    """A plain pair of plates to build on: [(kind, object)], fields by side."""
    out, es = [], {}
    for sx in (-1, 1):
        ba, e, d = DS.lames(sx, n, r0, step, 0.0065, col, t, 0.011, 0.006, 0.03)
        if kind == "bark":
            ba.disp(lambda P: -0.0065 * (np.abs(np.sin((P[..., 1] + S.noise(P, 12, 2) * 0.05) * 80)) ** 0.5 - 0.5))
        es[sx] = (ba, e, d)
        out.append(("pauldron", S.body(name, ba, mat(kind), 0.0046, tris, DS.mossed(moss, 17) if kind == "bark" else D.dyed(col * 0.5, 12, 0.6), uv=5)))
    return out, es


# ------------------------------------------------------------------ into game models

def weights(kind, P):
    if kind == "back":
        return {"chest": np.ones(len(P))}
    return D.weights(kind, P)


def make_outfit(p, out):
    """A whole outfit (cosmetics_body.py): a mesh for each of the hero's own pieces, one picture for all."""
    import hero_body as HB
    import lighten as LI
    t0, name = time.time(), p["id"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    made = p["fn"]()
    host = {o.name.split(".")[0]: o.name for q in made.values() for o in q}
    small = {"arm_st": "trim", "neck_st": "trim", "front_st": "trim", "bracer_st": "bracer", "belt_st": "straps", "boot_st": "boot_trim", "boot_buckles": "boot_trim"}
    items, ghosts = [], []
    for piece_, parts in made.items():
        for o in parts:
            n = o.name.split(".")[0]
            if n in small:
                o["on"] = host[small[n]]
            (ghosts if o.data.materials[0].name == "ghost" else items).append((piece_, HB.bone_name(piece_, n), o))
    light = [o for _, _, o in items if "on" not in o and any(w in o.name for w in ("leaves", "bloom"))]
    pieces, heavy = LI.lighten(items, name, max(p["tris"], sum(G.tris(o) for o in light) + 22000), p["size"], 0.008, dict(hands=2.0, gloves=1.4, sleeves=1.7, trousers=1.5, barkplate=1.4, chitin=1.4, soles=0.7), fur=10000)
    for piece_, kind, o in ghosts:
        pieces.setdefault(piece_, []).append((kind, o))
    arm, total = HR.make_armature(), 0
    for piece_, q in pieces.items():
        counts = [(k, len(o.data.vertices)) for k, o in q]
        ob = S.join("%s_%s" % (name, piece_.lower()), [o for _, o in q])
        HS.bind(ob, piece_, counts)
        ob.parent = arm
        ob.modifiers.new("rig", "ARMATURE").object = arm
        ob.data.validate()
        total += G.tris(ob)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", export_apply=False, export_yup=True,
                              export_vertex_color="MATERIAL", export_animations=False, export_skins=True, export_cameras=False, export_lights=False, export_extras=False)
    print("COSMETIC %-20s %7d -> %6d tris  %.0f s" % (name, heavy, total, time.time() - t0), flush=True)
    return total


def make(p, out):
    if p["slot"] == "body":
        return make_outfit(p, out)
    t0 = time.time()
    name, wear = p["id"], p["slot"] in ("head", "shoulders", "back")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = [x if isinstance(x, tuple) else ("weapon", x) for x in p["fn"]()]
    solid = [(k, o) for k, o in parts if "on" not in o and "stations" not in o and o.data.materials[0].name != "ghost"]
    guests = [o for _, o in parts if "on" in o]
    ghosts = [(k, o) for k, o in parts if o.data.materials[0].name == "ghost"]
    locks = [(k, o) for k, o in parts if "stations" in o]
    done = []
    if solid:
        obs = [o for _, o in solid]
        lows = G.unwrap([G.decimated(o, t) for o, t in zip(obs, G.budget(obs, p["tris"]))], p["size"])
        im = G.bake(name, [(lo, [hi] + [g for g in guests if g["on"] == hi.name]) for lo, hi in zip(lows, obs)], p["size"], 0.022 if any("emblem" in g.name for g in guests) else 0.008 if wear else p.get("reach", 0.005))  # emblems stand above the light cloth
        if not any(o.data.materials[0].name == "glow" for o in obs + guests):
            im.pop("glow")
        m = G.baked_material(name, im)
        for (k, _), lo in zip(solid, lows):
            lo.data.materials.clear()
            lo.data.materials.append(m)
            S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
            done.append((k, lo))
    done += [(k, G.light_locks(o)) for k, o in locks] + ghosts
    for o in [o for _, o in solid] + guests + [o for _, o in locks]:
        bpy.data.objects.remove(o)
    counts = [(k, len(o.data.vertices)) for k, o in done]
    ob = S.join(name, [o for _, o in done])
    if wear:
        arm = HR.make_armature()
        P, at, W = S.verts(ob), 0, {}
        for kind, n in counts:
            for b, w in weights(kind, P[at:at + n]).items():
                W.setdefault(b, np.zeros(len(P)))[at:at + n] = w
            at += n
        for b, w in W.items():
            g = ob.vertex_groups.new(name=b)
            for i in np.nonzero(w > 0.01)[0]:
                g.add([int(i)], float(w[i]), "REPLACE")
        ob.parent = arm
        ob.modifiers.new("rig", "ARMATURE").object = arm
    ob.data.validate()
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", export_apply=not wear, export_yup=True,
                              export_vertex_color="MATERIAL", export_animations=False, export_skins=wear, export_cameras=False, export_lights=False, export_extras=False)
    print("COSMETIC %-20s %6d tris  %.0f s" % (name, G.tris(ob), time.time() - t0), flush=True)
    return G.tris(ob)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    out = next((a[4:] for a in argv if a.startswith("out=")), OUT)
    import cosmetics_arms, cosmetics_back, cosmetics_body, cosmetics_head, cosmetics_shoulders  # noqa: E401, F401
    M.keep_leaves()
    os.makedirs(os.path.join(out, "textures"), exist_ok=True)
    look = next((a[5:] for a in argv if a.startswith("look=")), None)
    failed = []
    for id_, p in PIECES.items():
        if only and not any(id_ == o or (o.endswith("_") and id_.startswith(o)) for o in only):
            continue
        if not only and p["theme"] in SHELVED:
            continue
        if look and p["slot"] == "body":  # check pictures of the detailed outfit only
            import hero_body as HB
            bpy.ops.wm.read_factory_settings(use_empty=True)
            HB.ROUGH = 1.4
            made, arm = p["fn"](), HR.make_armature()
            HB.posed(made, arm)
            HB.shoot(look, id_, ["front", "back"], arm, 24)
            print("LOOK", id_, flush=True)
            continue
        try:
            n = make(p, out)
        except Exception as e:  # one bad piece must not stop the rest
            import traceback
            traceback.print_exc()
            failed.append(id_)
            continue
        rec = {k: v for k, v in p.items() if k not in ("fn", "tris", "size")} | {"triangles": n, "order": list(PIECES).index(id_)}
        json.dump(rec, open(os.path.join(out, id_ + ".json"), "w"), indent=1)  # its own file: several runs may work side by side
    print("COSMETICS done, failed:", failed, flush=True)


if __name__ == "__main__":
    main()
