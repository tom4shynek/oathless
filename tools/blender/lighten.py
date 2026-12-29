"""Detailed clothes made light for the game, the way that keeps their look: faces hidden under other layers of the same piece are
cut away, small things (stitches, rivets, lights) are only painted, the rest is decimated and everything is baked at once.
Used by hero_game.py (the hero), hero_sets.py (armour), hero_suits.py (outfits of the looks) and npcs.py (people).

An item = (piece, kind, object); marks on the object: ["on"] = name of the part it is only painted on, ["plain"] = a simpler
object to make the light one of, ["outer"] = a thin cloth round this point (x, y, z; z = 0: round the upright line) that is to keep
only its outer side: decimated, its two sides would come through each other, ["stations"] = fur locks, which stay as three triangles each."""
import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

import creatures_game as G
import sculpt as S


def plain(name):
    return name.split(".")[0]


def hidden(parts, rays=40, far=0.25):
    """For each part: which of its vertices no one can see for the other layers of the same piece."""
    V, T, n = [], [], 0
    for o in parts:
        P = S.verts(o)
        o.data.calc_loop_triangles()
        t = np.empty(len(o.data.loop_triangles) * 3, np.int32)
        o.data.loop_triangles.foreach_get("vertices", t)
        V.append(P)
        T.append(t.reshape(-1, 3) + n)
        n += len(P)
    tree = BVHTree.FromPolygons(np.vstack(V).tolist(), np.vstack(T).tolist())
    i = np.arange(rays) + 0.5  # directions spread evenly over the ball
    a, z = np.pi * (1 + 5 ** 0.5) * i, 1 - 2 * i / rays
    D = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1)
    D = D[np.random.default_rng(1).permutation(rays)]
    out = []
    for o, P in zip(parts, V):
        N = np.empty(len(P) * 3, np.float32)
        o.data.vertices.foreach_get("normal", N)
        N = N.reshape(-1, 3)
        up = N @ D.T > 0.12
        start = (P + N * 0.0012).tolist()
        dirs = [tuple(d) for d in D.tolist()]
        out.append(np.array([all(tree.ray_cast(start[k], dirs[j], far)[0] is not None for j in np.nonzero(up[k])[0]) for k in range(len(P))], bool))
    return out


def outer(ob):
    """A copy with the outer side only."""
    c = ob.copy()
    c.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(c)
    at = np.array(ob["outer"])
    bm = bmesh.new()
    bm.from_mesh(c.data)
    gone = []
    for f in bm.faces:
        d = np.array(f.calc_center_median()) - at
        if at[2] == 0:
            d[2] = 0
        d /= max(np.linalg.norm(d), 1e-6)
        if d @ np.array(f.normal) < -0.12:
            gone.append(f)
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(c.data)
    bm.free()
    return c


def opened(ob, hide, rings=1):
    """A copy without the faces that lie well inside the hidden part."""
    c = ob.copy()
    c.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(c)
    bm = bmesh.new()
    bm.from_mesh(c.data)
    bm.verts.ensure_lookup_table()
    seen = {i for i in np.nonzero(~hide)[0]}
    for _ in range(rings):
        seen |= {e.other_vert(bm.verts[i]).index for i in seen for e in bm.verts[i].link_edges}
    gone = [f for f in bm.faces if not any(v.index in seen for v in f.verts)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(c.data)
    bm.free()
    return c


def bake(name, lows, highs, size, reach):
    """All at once (a pass a part takes minutes at this size): copies of the parts stand metres apart, so none paints another."""
    def apart(o, k):
        c = o.copy()
        c.data = o.data.copy()
        bpy.context.scene.collection.objects.link(c)
        P = S.verts(o) + np.array([(k % 6) * 3.0, (k // 6) * 3.0, 0], np.float32)
        c.data.vertices.foreach_set("co", P.ravel())
        c.data.update()
        return c
    lo = S.join("bake_lo", [apart(o, k) for k, o in enumerate(lows)])
    hi = S.join("bake_hi", [apart(o, k) for k, q in enumerate(highs) for o in q])
    im = G.bake(name, [(lo, [hi])], size, reach)
    bpy.data.objects.remove(lo)
    bpy.data.objects.remove(hi)
    return im


def thinner(ob, most):
    """Of too many fur locks an even part, each a little wider."""
    if len(ob.data.polygons) <= most:
        return ob
    n = len(ob.data.polygons) // 3
    if len(ob.data.vertices) != n * 5:
        return ob
    keep = np.random.default_rng(1).random(n) < most / (n * 3)
    wide = min((n * 3 / most) ** 0.5, 1.6)
    P = S.verts(ob).reshape(n, 5, 3).copy()
    for a, b in ((0, 1), (2, 3)):
        m = (P[:, a] + P[:, b]) / 2
        P[:, a], P[:, b] = m + (P[:, a] - m) * wide, m + (P[:, b] - m) * wide
    ob.data.vertices.foreach_set("co", P.ravel())
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(~np.repeat(keep, 5))[0]], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def lighten(items, name, total, size, reach, share=None, cut_away=True, fur=10 ** 9):
    """-> ({piece: [(kind, light part)]}, triangles before); the detailed parts are gone afterwards. `share` = more or fewer triangles for a part, or for a whole piece by its name."""
    share, solid, owner, locks, extra = share or {}, [], [], [], {}
    for piece, kind, o in items:
        if "on" in o:
            extra.setdefault(o["on"], []).append(o)
        elif "stations" in o:
            locks.append((piece, kind, o))
        elif len(o.data.polygons):
            solid.append(o)
            owner.append((piece, kind))
        else:
            print("  ! %s is empty" % o.name)
    lost = set(extra) - {o.name for o in solid}
    if lost:
        print("  ! nothing to paint these on:", lost)
    heavy = sum(G.tris(o) for _, _, o in items)
    base = [bpy.data.objects[o["plain"]] if "plain" in o else o for o in solid]
    base = [outer(o) if "outer" in o else o for o in base]
    cut = list(base)
    if cut_away:
        for piece in dict.fromkeys(p for p, _ in owner):
            mine = [i for i, w in enumerate(owner) if w[0] == piece]
            for i, x in zip(mine, hidden([base[i] for i in mine])):
                cut[i] = opened(base[i], x, 6 if "outer" in base[i] else 1)
    print("  seen: %d of %d tris" % (sum(map(G.tris, cut)), sum(map(G.tris, base))))
    whole = [i for i, c in enumerate(cut) if G.tris(c)]
    lows = [G.decimated(cut[i], t) for i, t in zip(whole, G.budget([cut[i] for i in whole], total) * np.array([share.get(plain(solid[i].name), 1.0) * share.get(owner[i][0], 1.0) for i in whole]))]
    for i, lo in zip(whole, lows):
        if G.tris(lo) > 9000:
            print("  %s is still %d tris" % (solid[i].name, G.tris(lo)))
    lows = G.unwrap(lows, size)
    glows = any(o.data.materials[0].name.startswith("glow") for o in solid + [q for e in extra.values() for q in e])
    was, G.PASSES = G.PASSES, [m for m in G.PASSES if m != "glow" or glows]
    im = bake(name, lows, [[solid[i]] + extra.get(solid[i].name, []) for i in whole], size, reach)
    G.PASSES = was
    m = G.baked_material(name, im)
    pieces = {}
    for i, lo in zip(whole, lows):
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
        pieces.setdefault(owner[i][0], []).append((owner[i][1], lo))
    for piece, kind, o in locks:
        pieces.setdefault(piece, []).append((kind, thinner(G.light_locks(o), fur)))
    for o in {o.name: o for o in solid + cut + base + [q for e in extra.values() for q in e] + [o for _, _, o in locks]}.values():
        bpy.data.objects.remove(o)
    return pieces, heavy
