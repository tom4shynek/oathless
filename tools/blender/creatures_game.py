"""Game-ready versions of the creatures (Blender, headless): the designs of creatures.py with a
fraction of the triangles and the same look.

  bodies, clothes, gear   decimated; colour, normals, roughness/metal and glow of the detailed
                          model are baked into one texture set per creature (one draw call)
  fur, leaves, moss       every lock stays where it was, as 3 triangles; they keep their vertex
                          colours and share one tiling texture
  slime jelly             its own surface, so that Godot can give it a see-through shader

Run (all take about 25 minutes, the treant alone 7):
  Blender -b --factory-startup --python tools/blender/creatures_game.py -- [only=wolf,bear] [compare=/dir]
    -> assets/source_models/creatures/<id>.gltf + textures/
    compare: also renders the light model framed like docs/creatures/<name>.png
"""
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import sculpt as S  # noqa: E402

# name: (file id, triangles for the baked parts, texture size, bake ray reach in metres)
GAME = {"deer": ("deer", 6500, 2048, 0.012), "boar": ("wild_boar", 5500, 2048, 0.014), "wolf": ("wolf", 6000, 2048, 0.012), "rabbit": ("rabbit", 3000, 1024, 0.005),
        "bear": ("bear", 6500, 2048, 0.02), "goblin": ("forest_goblin", 11000, 2048, 0.009), "goblin_mage": ("goblin_mage", 12000, 2048, 0.009), "skeleton": ("forest_skeleton", 15000, 2048, 0.007),
        "spider": ("giant_spider", 7500, 2048, 0.014), "treant": ("corrupted_treant", 15000, 2048, 0.024), "slime": ("forest_slime", 5500, 1024, 0.009),
        "bandit": ("forest_bandit", 15000, 2048, 0.009)}
SLIME_TRIS = 5000
ROOT = 0.3  # brightness of fur at the root
PASSES = ("albedo", "orm", "glow", "normal")


def tris(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def light_locks(ob):
    """Each lock (stations x 3 vertices) -> root edge, widest edge, tip: 3 triangles."""
    st = ob["stations"]
    me = ob.data
    P = S.verts(ob).reshape(-1, st, 3, 3)
    n = len(P)
    col = np.empty(n * st * 3 * 4, np.float32)
    me.color_attributes["Color"].data.foreach_get("color", col)
    col = col.reshape(n, st, 3, 4)[..., :3]
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    uv = np.empty(len(li) * 2, np.float32)
    me.uv_layers["UVMap"].data.foreach_get("uv", uv)
    nr = np.empty(len(li) * 3, np.float32)
    me.corner_normals.foreach_get("vector", nr)
    U, N = np.zeros((n * st * 3, 2), np.float32), np.zeros((n * st * 3, 3), np.float32)
    U[li], N[li] = uv.reshape(-1, 2), nr.reshape(-1, 3)
    U, N = U.reshape(n, st, 3, 2), N.reshape(n, st, 3, 3)
    m = (st - 1) / 2
    a, b = int(np.floor(m)), int(np.ceil(m))

    def mid(X):
        return (X[:, a] + X[:, b]) / 2
    Pm = mid(P)
    c = (Pm[:, 0] + Pm[:, 2]) / 2
    wide = 1.12 if a == b else 1.18  # straight edges cut the bulge off: give the area back
    lift = (Pm[:, 1] - c) * 0.6
    r = (P[:, 0, 1] - (P[:, 0, 0] + P[:, 0, 2]) / 2) * 0.3
    V = np.stack([P[:, 0, 0] + r, P[:, 0, 2] + r, c + (Pm[:, 0] - c) * wide + lift, c + (Pm[:, 2] - c) * wide + lift, P[:, -1, 1]], 1)
    pick = lambda X, t: np.stack([X[:, 0, 0], X[:, 0, 2], mid(X)[:, 0] * t + mid(X)[:, 1] * (1 - t), mid(X)[:, 2] * t + mid(X)[:, 1] * (1 - t), X[:, -1, 1]], 1)  # noqa: E731
    F = np.array([(0, 2, 3), (0, 3, 1), (2, 4, 3)])
    F = (F[None] + (np.arange(n) * 5)[:, None, None]).reshape(-1, 3)
    hue = pick(col, 0.5)
    if me.materials[0].name == "fur":  # a game has no soft shadows between the locks: paint them on
        hue = hue * np.array([ROOT, ROOT, 0.92, 0.92, 1.12])[None, :, None]
    return S.to_object(ob.name + "_lo", V.reshape(-1, 3), F, me.materials[0], hue.reshape(-1, 3), pick(U, 1.0).reshape(-1, 2),
                       normals=S.nrm(pick(N, 0.8)).reshape(-1, 3))


def decimated(ob, target):
    lo = ob.copy()
    lo.data = ob.data.copy()
    lo.name = ob.name + "_lo"
    bpy.context.scene.collection.objects.link(lo)
    t = tris(ob)
    if t > target:
        m = lo.modifiers.new("dec", "DECIMATE")
        m.ratio = target / t
        bpy.context.view_layer.objects.active = lo
        bpy.ops.object.modifier_apply(modifier="dec")
    lo.data.polygons.foreach_set("use_smooth", np.ones(len(lo.data.polygons), bool))
    return lo


def budget(parts, total):
    """Shares the triangles out, small parts give up relatively less."""
    t = np.array([tris(p) for p in parts], float)
    least = np.array([x if p.data.materials[0].name in ("glow", "wet") and x < 1300 else 60 for p, x in zip(parts, t)])  # eyes stay round
    lo, hi = 0.0, 100.0
    for _ in range(50):
        k = (lo + hi) / 2
        want = np.minimum(t, np.maximum(k * t ** 0.8, least))
        lo, hi = (k, hi) if want.sum() < total else (lo, k)
    return want


def select(obs, active):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active


def unwrap(lows, size):
    """One shared layout for all parts; returns them in the same order."""
    tmp = []
    for i, o in enumerate(lows):
        m = bpy.data.materials.new("part%d" % i)
        o.data.materials.clear()
        o.data.materials.append(m)
        tmp.append(m.name)
    ob = S.join("lows", lows)
    select([ob], ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.2, island_margin=0.0, area_weight=0.0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=3.0 / size)
    if len(tmp) > 1:
        bpy.ops.mesh.separate(type="MATERIAL")
    bpy.ops.object.mode_set(mode="OBJECT")
    out = {}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.polygons and o.data.materials:
            m = o.data.materials[o.data.polygons[0].material_index]
            if m and m.name in tmp:
                out[m.name] = o
                o.data.materials.clear()
                o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
    return [out[n] for n in tmp]


def source_mode(mode):
    """Makes the detailed materials emit the channel to bake."""
    for m in bpy.data.materials:
        if m.name not in C.MATS:
            continue
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        out = nt.nodes["Material Output"]
        if mode == "normal":
            nt.links.new(b.outputs[0], out.inputs[0])
            continue
        e = nt.nodes.get("bake") or nt.nodes.new("ShaderNodeEmission")
        e.name = "bake"
        for l in list(e.inputs[0].links):
            nt.links.remove(l)
        glow = C.MATS[m.name][3] > 0
        e.inputs[1].default_value = C.MATS[m.name][3] / C.MATS["glow"][3] if mode == "glow" and m.name == "glow_soft" else 1.0
        if mode == "albedo" or (mode == "glow" and glow):
            nt.links.new(b.inputs["Base Color"].links[0].from_socket, e.inputs[0])
        elif mode == "orm":
            e.inputs[0].default_value = (1, C.MATS[m.name][1], C.MATS[m.name][2], 1)
        else:
            e.inputs[0].default_value = (0, 0, 0, 1)
        nt.links.new(e.outputs[0], out.inputs[0])


def spread(a, n):
    """Grows the baked pixels outwards over the empty ones, so mipmaps do not bleed."""
    c, m = a[..., :3].copy(), a[..., 3] > 0.5
    for _ in range(n):
        acc, cnt = np.zeros_like(c), np.zeros(m.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            mm = np.roll(m, (dy, dx), (0, 1))
            acc += np.roll(c, (dy, dx), (0, 1)) * mm[..., None]
            cnt += mm
        new = ~m & (cnt > 0)
        c[new] = acc[new] / cnt[new][:, None]
        m = m | new
    return c, m


def bake(fid, pairs, size, reach):
    """pairs: (light part, [detailed parts]) -> the images."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False
    target = bpy.data.materials.new("target")
    node = target.node_tree.nodes.new("ShaderNodeTexImage")
    target.node_tree.nodes.active = node
    for lo, _ in pairs:
        lo.data.materials.append(target)
    res = {}
    for mode in PASSES:
        source_mode(mode)
        sc.cycles.samples = 4
        img = bpy.data.images.new("%s_%s" % (fid, mode), size, size, alpha=True, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        img.pixels.foreach_set(np.zeros(size * size * 4, np.float32))
        node.image = img
        for lo, his in pairs:
            select(his + [lo], lo)
            bpy.ops.object.bake(type="NORMAL" if mode == "normal" else "EMIT", use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 3,
                                margin=0, use_clear=False, target="IMAGE_TEXTURES")
        a = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(a)
        c, m = spread(a.reshape(size, size, 4), 10)
        c[~m] = (0.5, 0.5, 1) if mode == "normal" else (0, 0, 0) if mode == "glow" else c[m].mean(0)
        if mode in ("albedo", "glow"):  # linear -> sRGB
            c = np.clip(c, 0, 1)
            c = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
        if mode in ("orm", "glow") and size > 1024:
            c = c.reshape(size // 2, 2, size // 2, 2, 3).mean((1, 3))
        res[mode] = save(("cr_%s_%s" % (fid, mode)), c, "sRGB" if mode in ("albedo", "glow") else "Non-Color")
        bpy.data.images.remove(img)
    source_mode("normal")
    return res


def save(name, c, space):
    n = c.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=False)
    img.pixels.foreach_set(np.concatenate([np.clip(c, 0, 1), np.ones((n, n, 1), np.float32)], -1).astype(np.float32).ravel())
    path = os.path.join(C.TMP, name + ".jpg")
    img.filepath_raw, img.file_format = path, "JPEG"
    img.save(quality=95)
    bpy.data.images.remove(img)
    img = bpy.data.images.load(path)
    img.name = name
    img.colorspace_settings.name = space
    return img


def baked_material(fid, im):
    m = bpy.data.materials.new("cr_" + fid)
    m.use_backface_culling = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = {}
    for k, i in im.items():
        tex[k] = nt.nodes.new("ShaderNodeTexImage")
        tex[k].image = i
    nt.links.new(tex["albedo"].outputs[0], b.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex["orm"].outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], b.inputs["Roughness"])
    nt.links.new(sep.outputs[2], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex["normal"].outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if "glow" in im:
        nt.links.new(tex["glow"].outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = C.MATS["glow"][3]
    return m


def make(name):
    fid, total, size, reach = GAME[name]
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = C.CREATURES[name][0]()
    heavy = sum(tris(p) for p in parts)
    locks = [p for p in parts if "stations" in p]
    jelly = [p for p in parts if p.data.materials[0].name == "slime"]
    veins = [p for p in parts if "treant" in name and p.name.startswith("veins")]  # painted on the bark
    solid = [p for p in parts if p not in locks and p not in jelly and p not in veins]
    lows = [decimated(p, tris(p) if "keep" in p else t) for p, t in zip(solid, budget(solid, total))]
    lows = unwrap(lows, size)
    pairs = [(lo, [hi] + (veins if i == 0 else [])) for i, (lo, hi) in enumerate(zip(lows, solid))]
    im = bake(fid, pairs, size, reach)
    glows = any(p.data.materials[0].name == "glow" for p in solid + veins)
    if not glows:
        im.pop("glow")
    m = baked_material(fid, im)
    for lo in lows:
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
    soft = [light_locks(p) for p in locks] + [decimated(p, SLIME_TRIS) for p in jelly]
    for p in parts:
        bpy.data.objects.remove(p)
    ob = S.join(fid, lows + soft)
    S_ = S.verts(ob)
    print("GAME %s: %d -> %d tris, %d surfaces, %.0f s" % (fid, heavy, tris(ob), len(ob.data.materials), time.time() - t0), np.ptp(S_, 0).round(2))
    os.makedirs(C.OUT, exist_ok=True)
    select([ob], ob)
    bpy.ops.export_scene.gltf(filepath=os.path.join(C.OUT, fid + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", use_selection=True,
                              export_apply=True, export_vertex_color="MATERIAL", export_normals=True, export_yup=True, export_extras=False, export_cameras=False, export_lights=False)
    import creatures_rig
    creatures_rig.rig(fid, C.OUT)
    return ob


def compare(name, ob, folder):
    P = S.verts(ob)
    lo, hi = P.min(0), P.max(0)
    sc, cam = C.studio((960, 900), 32, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
    C.fit(sc, cam, P, *C.VIEWS.get(name, (-40, 12)), margin=1.2)
    sc.render.filepath = os.path.join(folder, name + "_lo.png")
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = next((a[5:].split(",") for a in argv if a.startswith("only=")), list(GAME))
    folder = next((a[8:] for a in argv if a.startswith("compare=")), None)
    for n in names:
        ob = make(n)
        if folder:
            compare(n, ob, folder)


if __name__ == "__main__":
    main()
