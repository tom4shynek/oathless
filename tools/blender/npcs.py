"""The people of the Wildwood (quest givers) on the hero's skeleton (Blender, headless).

Each has a look of its own: face, hair and headwear (npc_faces.py), a figure (broad smith, narrow girl, stout monk),
clothes tailored like the hero's (npc_body.py over hero_body.py: real folds, trims, stitches), a hat and a thing in
the hand. Made light by lighten.py. Same bones as the hero, so HeroAnimator-style clips work; clips: idle, walk, talk, wave.

The game's people until 2027-01-02; those of today: archive/hero_adventurer/meshy_people (ours.py, install.py).

Run (out=/dir is a must, never into the game):
  Blender -b --factory-startup --python tools/blender/npcs.py [-- only=bram,maud] [look=/dir [rough=1.4]]
    -> assets/source_models/npcs/npc_<id>.gltf (+ npc_<id>_textures/, npc_shared/); look = pictures of the detailed person only
"""
import json
import math
import os
import sys
import time
import zlib

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import hero as H  # noqa: E402
import hero_body as HB  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import lighten as LI  # noqa: E402
import npc_body as NB  # noqa: E402
import npc_faces as faces  # noqa: E402
import sculpt as S  # noqa: E402
from creatures import mat  # noqa: E402
from sculpt import Sdf, V, fbm, noise, rgb, rot, smoothstep  # noqa: E402

OUT = next((a[4:] for a in sys.argv if a.startswith("out=")), os.path.join(C.ROOT, "assets", "source_models", "npcs"))  # out= to try things elsewhere
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

# ------------------------------------------------------------------ who looks how
# skin, hair = colours (the rest of the head: FACES in npc_faces.py); hat: None|cap|wide|scarf|hood, hatc its colour
# prop: None|stick|staff|lantern|basket|rod|book|hammer|sword|dagger|bow; bend = degrees the back leans; out = arms further from a wide skirt
# figure: against the hero's build (npc_body.figure); the rest are clothes (hero_body.BASE and npc_body):
# vest: quilt|jerkin|brigandine|hide|tunic|bodice (cloth its colour); arm: bracer|cuff|rolled|wide (shirt its colour); belt: full|girdle|rope
# gown, petticoat, braid (its border); cloak, fur, fallen (a hood on the back), pauldron; apron, bib; shawl; pack; stole; ivy. Scale is set in Godot (npc definition).
SHE = dict(chest=0.89, deep=0.92, waist=0.86, hip=0.97, arm=0.84, leg=0.88, hand=0.88, bust=0.024)
LOOKS = {
    "bram": dict(skin="#a77a62", hair="#c9c3b8", hat="cap", hatc="#6a5a44", prop="stick", bend=6, figure=dict(chest=0.96, arm=0.94, belly=0.012, waist=1.05),
                 vest="tunic", cloth="#5b4a36", shirt="#5b4a36", trousers="#3a3229", arm="cuff", cuff="#3b2f22", belt="full", skirt=0.60, shawl="#4b3f33", shawl2="#8a7452"),
    "joan": dict(skin="#7d5440", hair="#1c1512", hat="scarf", hatc="#74321f", prop="hammer", figure=dict(SHE, chest=0.98, waist=0.97, arm=0.98, bust=0.024),
                 vest="jerkin", cloth="#5c4128", shirt="#b89a5c", trousers="#3f4438", arm="rolled", belt="full", skirt=0.62, apron="#6b4a2c", apron_kind="leather", bib=True, baldric=False, gloves=False),
    "maud": dict(skin="#b98468", hair="#4a3424", hat="scarf", hatc="#8a8478", prop="basket", out=3, figure=dict(SHE, chest=0.95, waist=0.96, hip=1.03, arm=0.92, bust=0.030, belly=0.010),
                 vest="bodice", cloth="#4c5836", shirt="#b3a88f", arm="rolled", belt="girdle", gown="#5a6646", braid="#a59a72", apron="#c4b99f", gloves=False),
    "tor": dict(skin="#9a6a50", hair="#1d1712", prop="hammer", figure=dict(chest=1.06, deep=1.08, waist=1.10, arm=1.12, leg=1.05, belly=0.012),
                vest="hide", fur="#3a2d22", cloth="#46301f", shirt="#6b5a45", trousers="#2d2924", arm="bracer", sleeves="bare", belt="full", skirt=0.64, apron="#3b2a1e", apron_kind="leather", bib=True, baldric=False),
    "wren": dict(skin="#c69477", hair="#7a3b22", prop="basket", out=3, figure=SHE,
                 vest="jerkin", cloth="#5a3d26", shirt="#a89c80", arm="cuff", cuff="#5a3d26", belt="girdle", gown="#4f5c3c", petticoat="#8f8468", braid="#b09a5a", cloak="#33472d", baldric=False, gloves=False),
    "fenwick": dict(skin="#a8735a", hair="#d8d2c8", hat="wide", hatc="#4b4a36", prop="rod", bend=5, figure=dict(chest=0.92, deep=0.92, waist=0.94, arm=0.88, leg=0.92, belly=0.010),
                    vest="jerkin", cloth="#4a3a28", shirt="#596052", trousers="#3c3a33", arm="rolled", belt="full", skirt=0.62, gloves=False, boots="#2f2a22"),
    "edric": dict(skin="#a2725a", hair="#4a3021", hat="hood", hatc="#3f3a2e", prop="bow",
                  vest="jerkin", cloth="#4b3020", shirt="#4a4c33", trousers="#3a3126", arm="bracer", sleeves="wool", cloak="#2f3a28", fur="#5b5249", belt="full", skirt=0.62, leather="#54361f"),
    "tansy": dict(skin="#d09c80", hair="#c8a560", prop="sword", out=2, figure=dict(chest=0.86, deep=0.88, waist=0.93, hip=0.96, arm=0.84, leg=0.88, hand=0.90),
                  vest="bodice", cloth="#3f566e", shirt="#c3b8a0", arm="cuff", cuff="#4d6680", puff=True, deep=0.05, belt="girdle", gown="#56708a", petticoat="#b3a88f", braid="#c9b26a", gloves=False),
    "hobb": dict(skin="#c08468", hair="#6b4a2e", hat="wide", hatc="#5a4a35", prop="lantern", figure=dict(chest=1.05, deep=1.05, waist=1.20, hip=1.07, arm=1.04, belly=0.055),
                 vest="jerkin", cloth="#7a5a3a", shirt="#9a8a68", trousers="#3d3428", arm="rolled", belt="full", skirt=0.64, pack=True, baldric=False, gloves=False),
    "silas": dict(skin="#8d5f48", hair="#2b2420", hat="wide", hatc="#4a2f4d", prop="lantern", figure=dict(waist=1.03, belly=0.014),
                  vest="quilt", cloth="#2f5a54", shirt="#9d8a5e", trousers="#33302c", arm="cuff", cuff="#4a2f4d", belt="full", apron="#6b4a2a", skirt=0.66, pack=True, sack="#5a3f5c", roll="#8a5a2c", brass="#b08c3c", baldric=False),
    "aldous": dict(skin="#a47962", hair="#b8b4ac", prop="sword", figure=dict(chest=1.02),
                   vest="tunic", cloth="#6e2620", shirt="#4a4238", trousers="#2e2b27", arm="bracer", sleeves="mail", knees=True, pauldron="two", cloak="#4d1a15", belt="full", skirt=0.60, flap=0.0, emblem=NB.tower, leather="#33241b", boots="#2a1d15"),
    "ysolde": dict(skin="#b68a70", hair="#3a2a20", hat="hood", hatc="#8f8672", prop="lantern", out=4, figure=SHE,
                   vest="tunic", cloth="#a39a86", shirt="#a39a86", arm="wide", cuff="#5f6a5c", belt="rope", gown="#9a917c", petticoat=None, braid="#5f6a5c", stole="#5f6a5c", purse=False, gloves=False),
    "nan": dict(skin="#a98a72", hair="#9a958c", hat="wide", hatc="#2b2620", prop="staff", bend=8, out=2, figure=dict(SHE, chest=0.86, waist=0.86, arm=0.80, bust=0.012, belly=0.008),
                vest="bodice", cloth="#2e2a26", shirt="#3d3a34", arm="cuff", cuff="#24201d", belt="girdle", gown="#262320", petticoat="#4a3d34", braid="#6d5a3a", shawl="#2f2a33", shawl2="#7a6a4a", gloves=True),
    "ingrith": dict(skin="#c39a80", hair="#b3a27a", prop="book", out=4, figure=SHE,
                    vest="tunic", cloth="#4c4f55", shirt="#4c4f55", arm="wide", cuff="#8a7a52", belt="girdle", gown="#3e4148", petticoat="#6e6552", braid="#a08c5a", cloak="#4a3d33", fur="#6a6056", gloves=False),
    "gideon": dict(skin="#a3826e", hair="#3b3631", bend=4, figure=dict(chest=0.93, deep=0.92, waist=0.90, arm=0.88, leg=0.93),
                   vest="hide", fur="#5a5046", cloth="#3f362c", shirt="#8c8576", trousers="#2f2c28", arm="rolled", sleeves="linen", belt="full", skirt=0.66, baldric=False, boot="bound", gloves=False),
    "rook": dict(skin="#a8765c", hair="#221a14", hat="hood", hatc="#2c2a24", prop="dagger", figure=dict(waist=0.97),
                 vest="brigandine", cloth="#371f1a", shirt="#4a4236", trousers="#2b2a2a", arm="bracer", sleeves="mail", knees=True, cloak="#2a2722", belt="full", skirt=0.66, leather="#33241b", boots="#2a1d15"),
    "cuthbert": dict(skin="#c08a70", hair="#e2ddd2", prop="book", out=4, figure=dict(chest=1.06, deep=1.06, waist=1.24, hip=1.10, arm=1.02, belly=0.062),
                     vest="tunic", cloth="#5a4530", shirt="#5a4530", arm="wide", cuff="#3d2d1e", belt="rope", gown="#54402c", braid="#3d2d1e", fallen=True, loose=True, cloak=None, hoodc="#4a3826", pale="#8a7a58", gloves=False),
    "mother_elm": dict(skin="#6f6a5c", hair="#5d7038", out=3, figure=dict(SHE, waist=0.82),
                       vest="bodice", cloth="#3b4a28", shirt="#4b5a32", arm="wide", cuff="#8a9a4a", belt="girdle", gown="#3e4d2a", petticoat="#5a5a3a", braid="#94a552", cloak="#3c4c28", ivy=True, leather="#4a4a2c", pale="#5f5a3a", brass="#8a9a4a", gloves=False, purse=False),
}


class L:  # the look being built
    pass


def look_of(name):
    d = LOOKS[name]
    L.name, L.d = name, d
    L.p = {**HB.BASE, "sleeves": "linen", **d}
    L.skin, L.hair, L.hat, L.prop = rgb(d["skin"]), rgb(d["hair"]), d.get("hat"), d.get("prop")
    L.rough = 1.0  # > 1: coarser hair, for a quick look
    L.rng = np.random.default_rng(zlib.crc32(name.encode()))
    HB.SKIN, HS.SKIN, HS.HAIR = L.skin, L.skin, L.hair


def head():
    """Face, hair, beard, hat: npc_faces.py."""
    HB.F.Local.REACH = 0.035
    out = faces.head(L.name, L.d, L.rough)
    HB.F.Local.REACH = 0.06
    return out


# ------------------------------------------------------------------ in the hand

def prop():
    """What the NPC holds: in the right hand (stick, staff, rod, hammer, sword, dagger, bow, book) or the left (lantern, basket)."""
    s, me = Sdf(), Sdf()
    g = V(-HS.GRIP[0], HS.GRIP[1], HS.GRIP[2])  # right fist
    gl = V(HS.GRIP[0], HS.GRIP[1], HS.GRIP[2])
    wood, dark = rgb("#6b4d33"), rgb("#3c2b1e")
    p = L.prop
    if p in ("stick", "staff"):
        top = 1.55 if p == "stick" else 1.85
        s.chain([tuple(g + V(0.0, -0.02, -0.78)), tuple(g + V(-0.01, 0, 0)), tuple(g + V(0.0, 0.01, top - g[2]))], [0.017, 0.02, 0.024], k=0.01, col=wood)
        s.disp(lambda P: (noise(P, 25, 3) - 0.5) * 0.01)
        if p == "staff":
            s.ell(g + V(0, 0.01, top - g[2] + 0.04), (0.045, 0.04, 0.05), k=0.03, col=dark)
            me.cone(g + V(0.02, 0.0, top - g[2] - 0.05), g + V(0.06, -0.02, top - g[2] - 0.25), 0.006, k=0.003, col=rgb("#7a7a46"))
    elif p == "rod":
        s.chain([tuple(g + V(0.0, 0.08, -0.25)), tuple(g), tuple(g + V(0.05, -0.7, 1.3))], [0.018, 0.016, 0.006], k=0.005, col=wood)
        me.cone(g + V(0.05, -0.7, 1.3), g + V(0.06, -0.72, 0.4), 0.0015, k=0.001, col=rgb("#c8c0b0"))
    elif p == "hammer":
        s.cone(g + V(0, 0.02, 0.09), g + V(0, -0.07, -0.30), 0.016, k=0.004, col=wood)  # head down
        me.box(g + V(0, -0.072, -0.305), (0.030, 0.062, 0.032), rot(x=-13), round=0.006, k=0.004, col=rgb("#5a5652"))
    elif p == "sword":
        end = g + V(0, -0.05, -0.92 + (0.35 if L.name == "tansy" else 0))
        me.chain([g + V(0, 0, -0.06), g * 0.15 + end * 0.85, end], [0.024, 0.019, 0.003], k=0.003, n=8, col=rgb("#8a8680") if L.name != "tansy" else wood, squash=((1, 0, 0), 0.24))
        me.box(g + V(0, 0, -0.07), (0.075, 0.012, 0.012), round=0.004, k=0.003, col=rgb("#6a5a40") if L.name != "tansy" else wood)
        s.cone(g + V(0, 0, -0.06), g + V(0, 0, 0.06), 0.014, k=0.003, col=dark)
        me.ell(g + V(0, 0, 0.074), (0.021, 0.014, 0.021), k=0.003, col=rgb("#6a5a40") if L.name != "tansy" else wood)
    elif p == "dagger":
        me.cone(g + V(0, 0, -0.04), g + V(0, -0.02, -0.28), 0.014, 0.003, k=0.003, col=rgb("#8a8680"))
        s.cone(g + V(0, 0, -0.04), g + V(0, 0, 0.06), 0.012, k=0.003, col=dark)
    elif p == "bow":
        pts = [g + V(0.02, 0.03, 0.75), g + V(0.0, 0.05, 0.35), g, g + V(0.0, 0.05, -0.35), g + V(0.02, 0.03, -0.72)]
        s.chain([tuple(q) for q in pts], [0.008, 0.013, 0.017, 0.013, 0.008], k=0.006, col=dark)
        me.cone(pts[0] + V(0, -0.0, 0), pts[-1], 0.0018, k=0.001, col=rgb("#b8b0a0"))
    elif p == "book":
        s.box(g + V(0.04, -0.05, 0.1), (0.022, 0.09, 0.12), rot(z=20, x=10), round=0.006, k=0.004, col=rgb("#5a2a20"))
        me.box(g + V(0.045, -0.052, 0.1), (0.018, 0.085, 0.112), rot(z=20, x=10), round=0.002, k=0.003, col=rgb("#d8cdb0"))
    if p in ("lantern",):
        c = gl + V(0, 0, -0.22)
        me.cone(gl + V(0, 0, -0.02), c + V(0, 0, 0.09), 0.004, k=0.002, col=rgb("#3a3630"))
        me.box(c, (0.05, 0.05, 0.07), round=0.01, k=0.004, col=rgb("#3a3630"))
        me.box(c, (0.04, 0.06, 0.055), round=0.008, k=0.004, mode="-")
        me.box(c, (0.06, 0.04, 0.055), round=0.008, k=0.004, mode="-")
        me.ell(c + V(0, 0, 0.08), (0.04, 0.04, 0.02), k=0.01, col=rgb("#3a3630"))
        me.ell(c, (0.02, 0.02, 0.03), k=0.01, col=rgb("#f0c060"))
    if p in ("basket",):
        c = gl + V(0, -0.02, -0.12)
        s.ell(c, (0.13, 0.09, 0.08), k=0.02, col=rgb("#8a6a40"))
        s.ell(c + V(0, 0, 0.03), (0.115, 0.075, 0.08), k=0.01, mode="-")
        s.clip(lambda P: P[..., 2] - c[2] - 0.035, k=0.004)
        s.disp(lambda P: np.abs(np.sin(np.arctan2(P[..., 0] - c[0], P[..., 1] - c[1]) * 18)) * 0.004 + np.abs(np.sin(P[..., 2] * 160)) * 0.002)
        for a in (-1, 1):
            s.chain([tuple(c + V(a * 0.1, 0, 0.03)), tuple(c + V(a * 0.05, 0, 0.13)), tuple(gl + V(0, 0, 0.0))], [0.007] * 3, k=0.003, col=rgb("#8a6a40"))
        for k in range(6):
            s.ell(c + V(L.rng.uniform(-0.07, 0.07), L.rng.uniform(-0.04, 0.04), 0.04), (0.025, 0.025, 0.02), k=0.01, col=rgb(["#7a8a46", "#8a2a2a", "#c8a040"][k % 3]))
    out = []
    if s.ops:
        out.append(S.body("prop_r" if p not in ("basket",) else "prop_l", s, mat("leather"), 0.004, 5000, lambda P, N, c: c * (0.7 + 0.6 * fbm(P, 30, 3))[:, None], uv=6))
    if me.ops:
        out.append(S.body("propm_r" if p not in ("lantern",) else "propm_l", me, mat("metal"), 0.003, 3000, None, uv=6))
    return out


_weights = HS.weights


def weights(piece, name, P):
    one = np.ones(len(P))
    if piece == "Prop":
        return {"hand.L" if name.endswith("_l") else "hand.R": one}
    if piece == "Head" and name == "hat" and L.hat == "hood":  # the hood's lower edge follows the chest
        hd = smoothstep(1.5, 1.6, P[:, 2])
        return {"head": hd, "chest": 1 - hd}
    if L.d.get("gown") and (piece == "Belt" or piece == "Torso" and name in ("dress", "petticoat", "apron", "apron_ties")):  # a long skirt: hips, and the thighs a little
        x, z = P[:, 0], P[:, 2]
        k = smoothstep(0.98, 0.4, z) * 0.55
        left = smoothstep(-0.05, 0.05, x)
        w = _weights("Torso", "vest", np.stack([x, P[:, 1], np.maximum(z, 1.0)], 1))
        w["hips"] = w["hips"] - k
        w["thigh.L"], w["thigh.R"] = k * left, k * (1 - left)
        return w
    if piece == "Cloak" and name.startswith(("pack", "pots")):
        return {"chest": one}
    if piece == "Cloak" and name.startswith("shawl"):
        return _weights(piece, "mantle", P)
    if piece == "Cloak":
        name = HB.bone_name(piece, name)
    return _weights(piece, name, P)


HS.weights = weights


def stand(t):
    """At ease, each with their own back."""
    r, up = HB.ease(t)
    b, o = L.d.get("bend", 0), L.d.get("out", 0)
    for bone, a in {"spine": [(X, b * 0.6)], "chest": [(X, b)], "head": [(X, -b * 1.2)], "upper_arm.L": [(Y, -o), (X, -b)], "upper_arm.R": [(Y, o), (X, -b)]}.items():
        r[bone] = r.get(bone, []) + a
    return r, up


# ------------------------------------------------------------------ moves

def talk_pose(t):
    """Standing and talking: the right hand turns over and back, the head nods a little."""
    r, up = stand(t)
    w = 2 * math.pi * t
    g = math.sin(w * 2)
    r["upper_arm.R"] = r.get("upper_arm.R", []) + [(X, -28 - 8 * g), (Y, 10)]
    r["forearm.R"] = r.get("forearm.R", []) + [(X, -55 - 12 * math.sin(w * 2 + 0.6)), (Y, 20 * math.sin(w * 2))]
    r["head"] = r.get("head", []) + [(X, 4 * math.sin(w * 3)), (Z, -6)]
    r["chest"] = r.get("chest", []) + [(Z, -3)]
    return r, up


def wave_pose(t):
    """Calling the player over: the right arm up, the hand waving."""
    r, up = stand(t)
    w = 2 * math.pi * t
    lift = min(1.0, math.sin(math.pi * t) * 1.6)
    r["upper_arm.R"] = r.get("upper_arm.R", []) + [(Y, 95 * lift), (X, -20 * lift)]
    r["forearm.R"] = r.get("forearm.R", []) + [(X, (-50 + 20 * math.sin(w * 4)) * lift)]
    r["head"] = r.get("head", []) + [(Z, -8 * lift)]
    return r, up


def shared_textures(name):
    """Skin and fur are the same picture for everybody: kept once, in npc_shared, not in every person's folder. The rest is compressed for the graphics card (there are many people)."""
    path = os.path.join(OUT, "npc_%s.gltf" % name)
    own, common = os.path.join(OUT, "npc_%s_textures" % name), os.path.join(OUT, "npc_shared")
    os.makedirs(common, exist_ok=True)
    with open(path) as f:
        d = json.load(f)
    for im in d["images"]:
        folder, file = os.path.split(im["uri"])
        if file.startswith(("cr_fur", "cr_skin")):
            os.replace(os.path.join(own, file), os.path.join(common, file))
            im["uri"] = "npc_shared/" + file
            import_as(os.path.join(common, file), 0)
            old = os.path.join(own, file + ".import")
            if os.path.exists(old):
                os.remove(old)
        elif file.startswith(("cr_head_", "cr_npc_")):
            import_as(os.path.join(own, file), 2)
    with open(path, "w") as f:
        json.dump(d, f, separators=(",", ":"))


def import_as(path, mode):
    """How Godot takes a picture in (0 = as it is, 2 = compressed on the card), with smaller copies for a distance."""
    if os.path.exists(path + ".import") and ("compress/mode=%d" % mode) in open(path + ".import").read():
        return
    with open(path + ".import", "w") as f:
        f.write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://%s"\n\n[params]\n\ncompress/mode=%d\ncompress/high_quality=%s\ncompress/normal_map=%d\nmipmaps/generate=true\n'
                % (os.path.relpath(path, C.ROOT), mode, "true" if mode == 2 and "cr_head_" in path else "false", 1 if "normal" in path or path.endswith("_n.png") else 0))


def grown(ob, k):
    """A child's head: bigger for its body, growing out of the neck."""
    P = S.verts(ob)
    base = V(0, 0.020, 1.545)
    w = smoothstep(1.50, 1.60, P[:, 2] + np.clip(np.hypot(P[:, 0], P[:, 1] - 0.02) - 0.05, 0, 0.1))[:, None]
    ob.data.vertices.foreach_set("co", (base + (P - base) * (1 + (k - 1) * w)).astype(np.float32).ravel())
    ob.data.update()


TRIS, SIZE, REACH = 19000, 2048, 0.008  # clothes only, without fur


def game(name, made):
    t0 = time.time()
    bpy.context.scene.render.fps = H.FPS
    head_parts = made.pop("Head")
    pieces, heavy = LI.lighten([(piece, o.name.split(".")[0], o) for piece, parts in made.items() for o in parts], "npc_" + name, TRIS, SIZE, REACH, NB.SHARE, fur=9000)
    HB.F.Local.REACH = 0.035
    pieces["Head"] = faces.F.light(head_parts, name, 1024)
    arm = H.make_armature()
    total = 0
    for piece, parts in pieces.items():
        counts = [(n, len(o.data.vertices)) for n, o in parts]
        ob = S.join(piece, [o for _, o in parts])
        HS.bind(ob, piece, counts)
        if piece == "Head" and faces.FACES[name].get("child"):
            grown(ob, faces.FACES[name]["child"])
        ob.parent = arm
        ob.modifiers.new("rig", "ARMATURE").object = arm
        total += G.tris(ob)
    for act_name, fn, frames, loop in (("idle", stand, 75, True), ("walk", HS.stance(H.walk_pose, False), 18, True), ("talk", talk_pose, 50, True), ("wave", wave_pose, 40, False)):
        act = H.make_action(arm, act_name, fn, frames, loop)
        arm.animation_data.action = act
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
        HS.ground(arm, 0.95 if act_name == "walk" else 1.0)
        arm.animation_data.action = None
    print("NPC %s: %d -> %d tris, %.0f s" % (name, heavy, total, time.time() - t0), flush=True)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "npc_%s.gltf" % name), export_format="GLTF_SEPARATE", export_texture_dir="npc_%s_textures" % name,
                              export_apply=False, export_yup=True, export_vertex_color="MATERIAL", export_animations=True, export_animation_mode="ACTIONS",
                              export_skins=True, export_cameras=False, export_lights=False, export_extras=False)
    shared_textures(name)


def picture(name, made, folder, views):
    """The detailed person, standing."""
    arm = H.make_armature()
    for piece, parts in made.items():
        for o in parts:
            HS.bind(o, piece, [(o.name.split(".")[0], len(o.data.vertices))])
            if piece == "Head" and faces.FACES[name].get("child"):
                grown(o, faces.FACES[name]["child"])
            o.parent = arm
            o.modifiers.new("rig", "ARMATURE").object = arm
    arm.animation_data.action = H.make_action(arm, "idle", stand, 75, True)
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True
    HS.ground(arm, 1.0)
    bpy.context.scene.frame_set(10)
    HB.shoot(folder, name, views, arm, 24)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a.split("=", 1) for a in argv if "=" in a)
    if "out" not in opt and "look" not in opt:
        sys.exit("The people in the game are made by archive/hero_adventurer/meshy_people since 2027-01-02; the old ones only go elsewhere: out=/dir")
    for name in opt.get("only", ",".join(LOOKS)).split(","):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        look_of(name)
        if "look" in opt:
            HB.ROUGH = L.rough = float(opt.get("rough", 1.4))
            os.makedirs(opt["look"], exist_ok=True)
        t = time.time()
        made = {"Head": head(), **NB.dress(L.p, L.rng)}
        thing = prop()
        if thing:
            made["Prop"] = thing
        print("MADE %s in %.0f s" % (name, time.time() - t), flush=True)
        if "look" in opt:
            picture(name, made, opt["look"], opt.get("views", "front,back").split(","))
        else:
            game(name, made)
