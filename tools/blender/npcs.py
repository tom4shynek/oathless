"""The people of the Wildwood (quest givers), sculpted like the hero and on his skeleton (Blender, headless).

Each NPC is the hero's body with its own look: face (beard, hair, age, a woman's features), build, clothes
(gambeson or tunic, long dress or robe, apron, cloak, hood, shawl, fur), a hat and a thing in the hand.
Same bones as the hero, so HeroAnimator-style clips work; clips: idle, walk, talk, wave.

Run:
  Blender -b --factory-startup --python tools/blender/npcs.py [-- only=bram,maud] [look=/dir]
    -> assets/source_models/npcs/npc_<id>.gltf (+ npc_<id>_textures/)
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import hero as H  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import sculpt as S  # noqa: E402
from creatures import eye_mask, grime, mat, mix, rag  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, rgb, rot, smoothstep  # noqa: E402

OUT = os.path.join(C.ROOT, "assets", "source_models", "npcs")
h = HS.h
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

# ------------------------------------------------------------------ who looks how
# skin, hair (colour), hair: short|long|braid|bun|bald|tonsure|none ; beard: none|stubble|short|full|long ; woman ; age 0..1
# body: gambeson|tunic ; cloth, cloth2 (sleeves/trousers) ; dress: None|colour (long skirt) ; apron: None|colour
# cloak: None|cloak|fur|shawl ; wool (cloak colour) ; hat: None|cap|wide|scarf|hood ; hatc ; prop: None|stick|staff|lantern|basket|rod|book|hammer|sword|bow
# grow: wider body (m) ; game scale is set in Godot (npc definition), not here.
LOOKS = {
    "bram": dict(skin="#a77a62", hair="#c9c3b8", style="short", beard="long", age=1.0, body="tunic", cloth="#5b4a36", cloth2="#3a3229",
                 cloak="shawl", wool="#4b3f33", hat="cap", hatc="#6a5a44", prop="stick", grow=0.01),
    "maud": dict(skin="#b98468", hair="#4a3424", style="bun", beard="none", woman=True, age=0.4, body="tunic", cloth="#6f7a55", cloth2="#6f7a55",
                 dress="#5a6646", apron="#cfc4ad", hat="scarf", hatc="#8a8478", prop="basket", grow=0.012),
    "tor": dict(skin="#9a6a50", hair="#1d1712", style="bald", beard="short", age=0.3, body="tunic", cloth="#4a4136", cloth2="#2d2924",
                apron="#3b2a1e", prop="hammer", grow=0.03),
    "wren": dict(skin="#c69477", hair="#7a3b22", style="braid", beard="none", woman=True, age=0.0, body="tunic", cloth="#6b6146", cloth2="#3f4a35",
                 dress="#4f5c3c", cloak="cloak", wool="#3d5236", prop="basket"),
    "fenwick": dict(skin="#a8735a", hair="#d8d2c8", style="short", beard="stubble", age=0.8, body="tunic", cloth="#596052", cloth2="#3c3a33",
                    hat="wide", hatc="#4b4a36", prop="rod", grow=-0.01),
    "edric": dict(skin="#a2725a", hair="#4a3021", style="short", beard="short", age=0.3, body="gambeson", cloth="#5a4f3e", cloth2="#2f2a24",
                  cloak="fur", wool="#3b3328", hat="hood", hatc="#3f3a2e", prop="bow"),
    "tansy": dict(skin="#d09c80", hair="#c8a560", style="braid", beard="none", woman=True, age=0.0, body="tunic", cloth="#56708a", cloth2="#56708a",
                  dress="#4d6680", prop="sword"),
    "hobb": dict(skin="#c08468", hair="#6b4a2e", style="short", beard="stubble", age=0.5, body="tunic", cloth="#7a5a3a", cloth2="#3d3428",
                 cloak="pack", hat="wide", hatc="#5a4a35", prop="lantern", grow=0.04),
    "silas": dict(skin="#8d5f48", hair="#2b2420", style="long", beard="full", age=0.45, body="gambeson", cloth="#2f5a54", cloth2="#33302c",
                  cloak="pack", hat="wide", hatc="#4a2f4d", prop="lantern", grow=0.012, apron="#6b4a2a"),
    "aldous": dict(skin="#a47962", hair="#b8b4ac", style="short", beard="stubble", age=0.85, body="gambeson", cloth="#7a2a22", cloth2="#2e2b27",
                   cloak="cloak", wool="#5a1e18", prop="sword", tabard="#7a2a22"),
    "ysolde": dict(skin="#b68a70", hair="#3a2a20", style="none", beard="none", woman=True, age=0.5, body="tunic", cloth="#a39a86", cloth2="#a39a86",
                   dress="#9a917c", hat="hood", hatc="#8f8672", prop="lantern"),
    "nan": dict(skin="#a98a72", hair="#9a958c", style="long", beard="none", woman=True, age=1.0, body="tunic", cloth="#2e2a26", cloth2="#2a2622",
                dress="#262320", cloak="shawl", wool="#1e1c1a", hat="wide", hatc="#2b2620", prop="staff", grow=-0.015),
    "ingrith": dict(skin="#c39a80", hair="#b3a27a", style="bun", beard="none", woman=True, age=0.6, body="tunic", cloth="#4c4f55", cloth2="#2e3036",
                    dress="#3e4148", cloak="cloak", wool="#4a3d33", prop="book"),
    "gideon": dict(skin="#a3826e", hair="#3b3631", style="short", beard="stubble", age=0.45, body="tunic", cloth="#8c8576", cloth2="#2f2c28",
                   grow=-0.02),
    "rook": dict(skin="#a8765c", hair="#221a14", style="short", beard="stubble", age=0.1, body="gambeson", cloth="#3a3024", cloth2="#25211c",
                 cloak="cloak", wool="#2a2722", hat="hood", hatc="#2c2a24", prop="dagger"),
    "cuthbert": dict(skin="#c08a70", hair="#e2ddd2", style="tonsure", beard="long", age=0.9, body="tunic", cloth="#5a4530", cloth2="#5a4530",
                     dress="#54402c", prop="book", grow=0.035),
    "mother_elm": dict(skin="#6f6a5c", hair="#5d7038", style="long", beard="none", woman=True, age=0.0, body="tunic", cloth="#4b5a32", cloth2="#4b5a32",
                       dress="#3e4d2a", cloak="ivy", wool="#3c4c28", bark=True),
}


class L:  # the look being built
    pass


def look_of(name):
    d = LOOKS[name]
    L.name = name
    L.skin, L.hair = rgb(d["skin"]), rgb(d["hair"])
    L.style, L.beard, L.woman, L.age = d.get("style", "short"), d.get("beard", "none"), d.get("woman", False), d.get("age", 0.3)
    L.body, L.cloth, L.cloth2 = d.get("body", "tunic"), rgb(d["cloth"]), rgb(d["cloth2"])
    L.dress = rgb(d["dress"]) if d.get("dress") else None
    L.apron = rgb(d["apron"]) if d.get("apron") else None
    L.cloak, L.wool = d.get("cloak"), rgb(d.get("wool", "#4a3a2c"))
    L.hat, L.hatc = d.get("hat"), rgb(d.get("hatc", "#4a3a2c"))
    L.prop, L.grow = d.get("prop"), d.get("grow", 0.0) - (0.016 if d.get("woman") else 0.0)  # women narrower
    L.tabard = rgb(d["tabard"]) if d.get("tabard") else None
    L.bark = d.get("bark", False)
    L.rng = np.random.default_rng(abs(hash(name)) % 2 ** 31)
    # The hero's pieces read these.
    HS.SKIN, HS.HAIR, HS.LINEN, HS.WOOL, HS.TROUSERS = L.skin, L.hair, L.cloth, L.wool, L.cloth2


_trunk = HS.trunk


def trunk(grow=0.0):
    return _trunk(grow + L.grow)


HS.trunk = trunk
_quilt = HS.quilt


def quilt(P):
    return _quilt(P) if L.body == "gambeson" else np.sin(P[..., 2] * 60 + noise(P, 7, 2) * 6) * 0.0015


HS.quilt = quilt


def dirt(P, N, col):
    return grime(P, col, 0.35, 3)


# ------------------------------------------------------------------ head

def head():
    rng = L.rng
    w = L.woman
    jaw = 0.9 if w else 1.0
    nose = 0.82 if w else 1.0
    skin = L.skin
    f = Sdf()
    f.ell(h + V(0, 0.022, 0.045), (0.072 if w else 0.074, 0.092, 0.083), k=0.03, col=skin)
    f.ell(h + V(0, -0.035, 0.055), (0.058, 0.046, 0.05), k=0.04, col=skin)
    f.ell(h + V(0, -0.028, -0.035), (0.057 * jaw, 0.056, 0.074 * jaw), k=0.04, col=skin)
    f.cone(h + V(0.054 * jaw, 0.005, -0.045), h + V(0.018, -0.066, -0.098 * jaw), 0.02 * jaw, 0.016 * jaw, k=0.035, col=skin, sym=True)
    f.ell(h + V(0, -0.076, -0.1 * jaw), (0.021 * jaw, 0.015, 0.016), k=0.025, col=skin)
    f.ell(h + V(0.045, -0.058, -0.016), (0.017, 0.015, 0.011) if w else (0.021, 0.019, 0.014), k=0.028, col=skin, sym=True)
    f.cone(h + V(0.012, -0.086, 0.027), h + V(0.052, -0.066, 0.03), 0.0125 if not w else 0.0072, 0.0105 if not w else 0.006, k=0.016, col=skin, sym=True)
    f.ell(h + V(0.032, -0.1, 0.006), (0.021, 0.0185, 0.0135), k=0.012, mode="-", sym=True)
    f.chain([tuple(h + V(0, -0.084, 0.022)), tuple(h + V(0, -0.1 * nose - 0.0, -0.002)), tuple(h + V(0, -0.084 - 0.029 * nose, -0.026))],
            [0.0058 * nose, 0.0068 * nose, 0.0088 * nose], k=0.011, col=skin)
    f.ell(h + V(0.0105 * nose, -0.084 - 0.015 * nose, -0.03), (0.0065 * nose, 0.01 * nose, 0.0068 * nose), k=0.007, col=skin, sym=True)
    for z0, z1, r in (((0.0148, 0.0145, 0.003), (-0.0046, -0.001, 0.0022)) if w else ((0.0148, 0.0145, 0.0042), (-0.0046, -0.001, 0.0028))):
        for sx in (1, -1):
            f.chain([tuple(h + V(sx * 0.0165, -0.079, 0.005)), tuple(h + V(sx * 0.03, -0.0862, z0)), tuple(h + V(sx * 0.047, -0.073, z1 * 0.5 + 0.003))], [0.003, r, 0.003], k=0.006, col=skin * 0.86)
    lip = rgb("#8a4a42") if w else rgb("#7a4a3a")
    f.ell(h + V(0, -0.084, -0.06), (0.025, 0.016, 0.02), k=0.02, col=skin)
    f.cone(h + V(0, -0.0985, -0.0595), h + V(0.019, -0.088, -0.063), 0.0055 if w else 0.0052, 0.003, k=0.006, col=lip, sym=True)
    f.cone(h + V(0, -0.0965, -0.0705), h + V(0.016, -0.087, -0.0675), 0.0066 if w else 0.006, 0.0035, k=0.006, col=lip, sym=True)
    f.cone(h + V(0, -0.104, -0.065), h + V(0.023, -0.091, -0.0655), 0.0016, 0.0012, k=0.003, mode="-", sym=True)
    f.ell(h + V(0.077, 0.014, 0.0), (0.0075, 0.018, 0.03), rot(x=-12, z=-18), k=0.01, col=skin, sym=True)
    f.chain([tuple(h + V(0, 0.03, -0.05)), (0, 0.02, 1.53), (0, 0.016, 1.42)], [0.05 if w else 0.056, 0.053 if w else 0.058, 0.066 if w else 0.07], k=0.03, col=skin)
    if L.bark:  # Mother Elm: her face is bark
        f.disp(lambda P: (1 - np.abs(np.sin(P[..., 0] * 160 + noise(P, 18, 4) * 7))) ** 2 * 0.0035)

    def beardy(q):
        x = np.abs(q[:, 0])
        line = -0.032 - 0.034 * smoothstep(0.06, 0.018, x) + 0.04 * smoothstep(-0.03, -0.006, q[:, 1])
        g = smoothstep(line + 0.006, line - 0.008, q[:, 2]) * smoothstep(0.03, 0.005, q[:, 1]) * smoothstep(-0.122, -0.108, q[:, 2])
        lips = (x < 0.026) & (np.abs(q[:, 2] + 0.065) < 0.0115)
        tache = (x < 0.034) & (q[:, 2] < -0.043) & (q[:, 2] > -0.07) & (q[:, 1] < -0.07)
        return np.where(lips, 0, np.maximum(g, tache * 1.0))

    def facep(P, N, col):
        q = P - h
        n = fbm(P, 30, 4, 4)
        col = mix(col, rgb("#b5634a"), eye_mask(q, (0.046, -0.066, -0.022), 0.008, 0.034) * (0.45 if w else 0.35))
        col = mix(col, rgb("#b5634a"), eye_mask(q, (0.0, -0.114, -0.028), 0.006, 0.02) * 0.35)
        col = mix(col, rgb("#5b3529"), eye_mask(q, (0.032, -0.084, 0.004), 0.013, 0.027) * (0.2 + 0.25 * L.age))
        if L.age > 0.4:  # lines of age: brow, eye corners, cheeks
            lines = np.abs(np.sin(q[:, 2] * 520 + noise(P, 40, 2) * 3)) < 0.18
            wr = (q[:, 2] > 0.03) * (q[:, 1] < -0.06) + eye_mask(q, (0.06, -0.06, 0.0), 0.006, 0.02) + eye_mask(q, (0.03, -0.075, -0.05), 0.01, 0.03)
            col = mix(col, col * 0.62, np.clip(wr, 0, 1) * lines * L.age * 0.7)
        if L.bark:
            col = mix(col, rgb("#3a3a30"), smoothstep(0.4, 0.75, fbm(P * V(4, 4, 1), 25, 4, 3)) * 0.7)
            col = mix(col, rgb("#6e7e3a"), smoothstep(0.6, 0.8, fbm(P, 30, 3, 5)) * 0.5)
        if L.woman:
            col = mix(col, rgb("#c0705a"), eye_mask(q, (0.045, -0.07, -0.03), 0.012, 0.03) * 0.25)
        if L.beard in ("stubble", "short", "full", "long"):
            col = mix(col, L.hair * 0.9, beardy(q) * (0.55 if L.beard == "stubble" else 0.75))
        return col * (0.8 + 0.4 * n)[:, None]
    face = S.body("face", f, mat("skin"), 0.0034, 12000, facep, uv=7, width=0.006, ao=0.5)
    out = [face]
    eyec = rgb("#6f8a52") if L.bark else rgb(["#3f4d46", "#4b3a2a", "#3d4f5e", "#5a4a30"][int(L.rng.integers(4))])
    out += [S.eyes("ew", [(h + V(s * 0.0315, -0.0718, 0.0058), 0.0146, rgb("#887c6c")) for s in (-1, 1)], mat("wet"), 16),
            S.eyes("ei", [(h + V(s * 0.0312, -0.0808, 0.0054), 0.0072, eyec) for s in (-1, 1)], mat("wet"), 12),
            S.eyes("ep", [(h + V(s * 0.0311, -0.0856, 0.0055), 0.0034, rgb("#0b0908")) for s in (-1, 1)], mat("wet"), 8)]
    tone = [L.hair, L.hair * 1.25, L.hair * 0.8, L.hair * 1.1, L.hair * 0.65]
    covered = L.hat in ("scarf", "hood")
    hatted = L.hat in ("cap", "wide")
    if L.style not in ("bald", "none") and not covered:
        sk = Sdf()
        sk.ell(h + V(0, 0.024, 0.047), (0.079, 0.098, 0.087), k=0.03, col=L.hair)
        sk.ell(h + V(0, -0.033, 0.056), (0.064, 0.053, 0.055), k=0.04, col=L.hair)
        sk.ell(h + V(0, 0.055, -0.02), (0.068, 0.062, 0.075), k=0.05, col=L.hair)
        low = 0.0 if L.style != "tonsure" else 1.0

        def hairline(P):
            y = P[..., 1] - h[1]
            z = 0.079 - 0.05 * smoothstep(-0.052, -0.022, y) - 0.055 * smoothstep(-0.018, 0.004, y) - 0.07 * smoothstep(0.012, 0.04, y)
            return z + (noise(P, 70, 3) - 0.5) * 0.008 - (P[..., 2] - h[2])
        sk.clip(hairline, k=0.004)
        if low:  # a monk's ring: the crown is bare
            sk.clip(lambda P: (P[..., 2] - h[2]) - 0.05, k=0.006)
        if hatted:  # only what shows under the hat
            sk.clip(lambda P: (P[..., 2] - h[2]) - 0.035, k=0.006)
        cap = S.body("cap", sk, mat("fur"), 0.0055, 3000, lambda P, N, c: c * (0.7 + 0.6 * fbm(P * V(3, 1, 1), 40, 3))[:, None], uv=6)
        out.append(cap)
        longh = {"long": 0.32, "braid": 0.12, "bun": 0.12}.get(L.style, 0.088)

        def hflow(P, N):
            q = P - h
            side = np.sign(q[:, 0]) * smoothstep(0.0, 0.05, np.abs(q[:, 0] - 0.012))
            down = -0.25 - 1.3 * smoothstep(-0.02, 0.1, q[:, 1]) - 0.5 * smoothstep(0.06, 0.0, q[:, 2])
            if L.style in ("long", "braid", "bun"):  # combed back
                return np.stack([side * 0.2, 1.1 + q[:, 1] * 0, down - 0.6], 1)
            return np.stack([side * 0.35, 0.95 - 0.5 * smoothstep(0.02, 0.1, q[:, 1]), down], 1)
        out.append(S.fur("hair", cap, sk, mat("fur"), hflow, lambda P, N: (longh, 0.017), rng, tries=14000, split=3, stations=5 if L.style != "long" else 7,
                         lift=0.1, spacing=0.3, tip=1.35, root=0.65, curl=0.16 if not L.bark else 0.5, pal=tone))
        if L.style in ("braid", "bun"):
            b = Sdf()
            if L.style == "braid":
                pts = [h + V(0, 0.09, -0.02), V(0.0, 0.1 + h[1], 1.55), V(0.02, 0.12 + h[1], 1.42), V(0.03, 0.12 + h[1], 1.3)]
                b.chain([tuple(p) for p in pts], [0.026, 0.024, 0.02, 0.015], k=0.01, col=L.hair)
                b.disp(lambda P: np.abs(np.sin(P[..., 2] * 140 + np.sign(P[..., 0] - 0.01) * 1.5)) * 0.005)
                b.ell(V(0.03, 0.12 + h[1], 1.28), (0.018, 0.018, 0.012), k=0.004, col=rgb("#5a4030"))
            else:
                b.ell(h + V(0, 0.095, 0.02), (0.042, 0.035, 0.04), k=0.01, col=L.hair)
                b.disp(lambda P: np.abs(np.sin(np.arctan2(P[..., 0], P[..., 2] - h[2]) * 9 + noise(P, 40, 3) * 3)) * 0.004)
            out.append(S.body("braid", b, mat("fur"), 0.004, 2500, lambda P, N, c: c * (0.7 + 0.6 * fbm(P, 50, 3))[:, None], uv=6))
    if L.beard in ("short", "full", "long"):
        blen = {"short": 0.6, "full": 1.0, "long": 2.6}[L.beard]

        def bregion(P, N):
            q = P - h
            g = beardy(q)
            ln = 0.026 + 0.026 * smoothstep(-0.05, -0.1, q[:, 2]) * smoothstep(0.06, 0.02, np.abs(q[:, 0]))
            ln = np.where(q[:, 2] > -0.06, 0.018, ln * blen)
            return np.where(g > 0.5, ln * (1 if L.beard != "short" else 0.7), 0), np.where(g > 0.5, 0.0062, 0)

        def bflow(P, N):
            q = P - h
            t = (q[:, 2] > -0.06) & (q[:, 1] < -0.06) & (np.abs(q[:, 0]) < 0.036)
            return np.where(t[:, None], np.stack([np.sign(q[:, 0]) * 0.9, q[:, 1] * 0, -0.7 + q[:, 2] * 0], 1), np.stack([-q[:, 0] * 4, q[:, 1] * 0 - 0.25, q[:, 2] * 0 - 1], 1))
        out.append(S.fur("beard", face, f, mat("fur"), bflow, bregion, rng, tries=50000, split=1, stations=4 if L.beard != "long" else 6, lift=0.16, spacing=0.42, tip=1.4, root=0.7,
                         curl=0.2, pal=tone))

    def brow(P, N):
        q = P - h
        x = np.abs(q[:, 0])
        z = 0.0235 + 0.2 * (x - 0.012) * (x < 0.04) + (0.0056 - 0.3 * (x - 0.04)) * (x >= 0.04)
        g = (x > 0.011) & (x < 0.054) & (np.abs(q[:, 2] - z) < (0.0024 if w else 0.0034)) & (q[:, 1] < -0.05)
        return np.where(g, 0.011 if w else 0.013 + 0.006 * L.age, 0), np.where(g, 0.003, 0)
    out.append(S.fur("brows", face, f, mat("fur"), lambda P, N: np.stack([np.sign(P[:, 0]), P[:, 1] * 0 + 0.3, P[:, 2] * 0 + 0.25], 1), brow, rng, tries=60000, split=1, stations=4,
                     lift=0.06, spacing=0.34, tip=1.2, root=0.8, curl=0.12 + 0.2 * L.age, pal=[L.hair * 0.8, L.hair]))
    out += headwear()
    return out


def headwear():
    """Hat, cap, headscarf or a hood up: all part of the head."""
    out = []
    col = L.hatc
    paint = lambda P, N, c: dirt(P, N, c * (0.75 + 0.5 * fbm(P, 20, 3))[:, None])  # noqa: E731
    if L.hat == "cap":  # a knitted wool cap
        s = Sdf()
        s.ell(h + V(0, 0.02, 0.06), (0.084, 0.1, 0.075), k=0.02, col=col)
        s.ell(h + V(0, 0.01, 0.035), (0.076, 0.092, 0.07), k=0.01, mode="-")
        s.clip(lambda P: (h[2] + 0.025 - 0.03 * smoothstep(-0.06, 0.06, P[..., 1] - h[1])) - P[..., 2], k=0.004)
        s.disp(lambda P: np.abs(np.sin(np.arctan2(P[..., 0], P[..., 1] - h[1]) * 18)) * 0.003)
        out.append(S.body("hat", s, mat("cloth"), 0.004, 3500, paint, uv=6))
    elif L.hat == "wide":  # wide slouched felt hat
        s = Sdf()
        s.ell(h + V(0, 0.015, 0.085), (0.09, 0.1, 0.07), k=0.03, col=col)
        s.ell(h + V(0, 0.015, 0.04), (0.172, 0.18, 0.013), k=0.02, col=col)
        s.ell(h + V(0, 0.01, 0.025), (0.082, 0.098, 0.07), k=0.01, mode="-")
        s.disp(lambda P: -0.03 * smoothstep(0.1, 0.17, np.sqrt(P[..., 0] ** 2 + (P[..., 1] - h[1]) ** 2)) * (0.5 + 0.5 * np.sin(np.arctan2(P[..., 0], P[..., 1]) * 2 + 1)))
        s.ell(h + V(0, 0.015, 0.06), (0.093, 0.103, 0.012), k=0.004, col=rgb("#3a2c20"))
        if L.name in ("nan", "hobb"):  # herbs or a feather in the band
            s.cone(h + V(0.07, 0.04, 0.07), h + V(0.11, 0.1, 0.16), 0.006, 0.002, k=0.004, col=rgb("#6d7a46") if L.name == "nan" else rgb("#8a3a2a"))
        out.append(S.body("hat", s, mat("cloth"), 0.0045, 5000, paint, uv=6))
    elif L.hat == "scarf":  # headscarf tied at the nape
        b = Sdf()
        b.ell(h + V(0, 0.022, 0.047), (0.085, 0.104, 0.094), k=0.03)
        b.ell(h + V(0, 0.06, -0.02), (0.074, 0.066, 0.08), k=0.05)
        s = Sdf()

        def shell(P):
            y, z = P[..., 1] - h[1], P[..., 2] - h[2]
            front = -0.085 - y + 0.0 * z  # < 0 behind the hairline
            low = -0.03 - 0.035 * smoothstep(-0.02, 0.06, y) - z  # < 0 above the ears, lower at the back
            return np.maximum.reduce([np.abs(b.eval(P)) - 0.006, front, low])
        s.fn(shell, h + V(-0.12, -0.14, -0.12), h + V(0.12, 0.16, 0.16), k=0.002, col=col)
        s.ell(h + V(0, 0.1, -0.03), (0.03, 0.025, 0.028), k=0.01, col=col)
        s.chain([tuple(h + V(0.01, 0.11, -0.04)), tuple(h + V(0.02, 0.12, -0.1))], [0.016, 0.01], k=0.008, col=col)
        s.disp(lambda P: np.sin((P[..., 1] + P[..., 2]) * 120 + noise(P, 10, 2) * 6) * 0.0018)
        out.append(S.body("hat", s, mat("cloth"), 0.004, 4500, paint, uv=6))
    elif L.hat == "hood":  # a hood up, over the shoulders
        o = V(0, 0.038, 0.015)
        s = Sdf()
        s.ell(h + o + V(0, 0.03, 0.04), (0.118, 0.135, 0.128), k=0.03, col=col)
        s.cone(h + o + V(0, 0.08, 0.1), h + o + V(0, 0.17, 0.05), 0.065, 0.02, k=0.06, col=col)
        s.chain([tuple(h + o + V(0, 0.06, -0.06)), (0, 0.05, 1.46)], [0.112, 0.16], k=0.05, col=col)
        s.ell(h + o + V(0, 0.005, 0.015), (0.098, 0.12, 0.11), k=0.015, mode="-")
        s.ell(h + o + V(0, -0.13, -0.005), (0.088, 0.118, 0.105), k=0.02, mode="-")
        s.ell((0, 0.03, 1.42), (0.15, 0.13, 0.1), k=0.02, mode="-")  # room for the shoulders
        s.clip(lambda P: 1.36 - P[..., 2], k=0.004)
        s.disp(lambda P: np.sin((P[..., 1] - P[..., 2] * 0.6) * 95 + noise(P, 9, 2) * 7) * 0.0026)
        out.append(S.body("hat", s, mat("cloth"), 0.0055, 6000, paint, uv=5))
    return out


# ------------------------------------------------------------------ clothes beyond the hero's

def skirt():
    """A long dress or robe from the waist to the ankles (moves with the thighs)."""
    col = L.dress
    b = Sdf()
    b.chain([(0, 0.012, 1.08), (0, 0.016, 0.82), (0, 0.03, 0.45), (0, 0.04, 0.0)], [0.165 + L.grow, 0.2 + L.grow, 0.25 + L.grow, 0.295 + L.grow], k=0.05, squash=((0, 1, 0), 0.82))
    fold = C.folds(9, 0.016, 0.95, 0.1, 5)
    d = Sdf()
    d.fn(lambda P: np.maximum(np.abs(b.eval(P) + fold(P)) - 0.008, P[..., 2] - 1.06), (-0.4, -0.4, 0.0), (0.4, 0.4, 1.1), k=0.002, col=col)
    d.clip(rag(0.075, 0.012, 6, 3))

    def paint(P, N, c):
        c = mix(c, c * 0.6, smoothstep(0.3, 0.05, P[:, 2]) * 0.7)
        return dirt(P, N, mix(c, c * 0.8, smoothstep(0.45, 0.75, fbm(P, 6, 4, 8)) * 0.5))
    out = [S.body("dress", d, mat("cloth"), 0.007, 14000, paint, uv=4)]
    if L.name == "cuthbert":  # a rope belt with a hanging end
        r = Sdf()
        HSb = trunk(0.01)
        from creatures import band
        band(r, HSb, (0, 0, 1), 1.0, 0.012, 0.012, (-0.3, -0.3, 0.92), (0.3, 0.3, 1.08), rgb("#a08a64"))
        r.chain([(0.06, -0.17, 1.0), (0.07, -0.19, 0.8), (0.065, -0.2, 0.6)], [0.011, 0.011, 0.009], k=0.004, col=rgb("#a08a64"))
        r.disp(lambda P: np.abs(np.sin(P[..., 2] * 300 + P[..., 0] * 200)) * 0.002)
        out.append(S.body("rope", r, mat("cloth"), 0.004, 2500, None, uv=6))
    return out


def apron():
    """A cloth or leather apron down the front, from the chest (smith) or the waist."""
    base = Sdf()  # a smooth front to lay it on
    base.chain([(0, 0.0, 1.42), (0, -0.01, 1.2), (0, 0.012, 1.02), (0, 0.016, 0.75), (0, 0.03, 0.45), (0, 0.04, 0.1)],
               [0.175 + L.grow, 0.175 + L.grow, 0.175 + L.grow, 0.215 + L.grow, 0.265 + L.grow, 0.31 + L.grow], k=0.04, squash=((0, 1, 0), 0.8))
    top = 1.36 if L.name == "tor" else 1.04
    bot = 0.5 if L.dress is None else 0.32
    s = Sdf()
    zs, rs = [0.1, 0.45, 0.75, 1.02, 1.2, 1.42], [0.31, 0.265, 0.215, 0.175, 0.178, 0.17]

    def sheet(P):  # a sheet hanging in front of the body, curved round it
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        front = -0.82 * (np.interp(z, zs, rs) + L.grow) - (0.045 if L.dress is not None else 0.03) + 2.2 * x * x
        wave = 0.006 * np.sin(x * 38.0 + 1.3) * smoothstep(0.95, 0.5, z)  # soft folds, inside the sheet's own thickness
        return np.maximum.reduce([np.abs(y - front - wave) - 0.008, np.abs(x) - 0.16 - 0.02 * smoothstep(1.0, 0.6, z), z - top, bot - z])
    s.fn(sheet, (-0.3, -0.4, bot - 0.02), (0.3, 0.05, top + 0.02), k=0.004, col=L.apron)

    def paint(P, N, c):
        c = mix(c, c * 0.55, smoothstep(0.55, 0.8, fbm(P, 9, 4, 3)) * 0.6)
        return dirt(P, N, c)
    return [S.body("apron", s, mat("leather" if L.name == "tor" else "cloth"), 0.005, 5000, paint, uv=5)]


def tabard():
    """A soldier's tabard over the gambeson."""
    base = trunk(0.012)
    base.chain([(0, 0.012, 0.99), (0, 0.016, 0.75)], [0.175, 0.21], k=0.04, squash=((0, 1, 0), 0.82))
    s = Sdf()

    def sheet(P):
        x, z = P[..., 0], P[..., 2]
        return np.maximum.reduce([np.abs(base.eval(P)) - 0.006, np.abs(x) - 0.14 - 0.05 * smoothstep(1.3, 1.42, z), z - 1.48, 0.62 - z]) * 0.8
    s.fn(sheet, (-0.32, -0.3, 0.6), (0.32, 0.3, 1.5), k=0.004, col=L.tabard)
    s.ell((0, -0.04, 1.5), (0.085, 0.1, 0.09), k=0.01, mode="-")
    s.disp(C.folds(6, 0.006, 1.0, 0.65, 1))
    s.clip(rag(0.64, 0.012, 7, 3))

    def paint(P, N, c):  # a pale tower on it
        x, z = P[:, 0], P[:, 2]
        tower = (np.abs(x) < 0.032) & (z > 1.06) & (z < 1.28) | (np.abs(x) < 0.05) & (z > 1.24) & (z < 1.29) & (np.abs(np.sin(x * 120)) > 0.3)
        c = mix(c, rgb("#c8bea8"), tower * 0.85)
        return dirt(P, N, mix(c, c * 0.6, smoothstep(0.5, 0.8, fbm(P, 7, 4, 1)) * 0.6))
    return [S.body("tabard", s, mat("cloth"), 0.005, 6000, paint, uv=5)]


def cloak():
    """The hero's cloak (with or without the wolf fur), a short shawl, a peddler's pack or a gown of ivy."""
    if L.cloak in ("cloak", "fur"):
        out = HS.cloak()
        if L.cloak == "cloak":  # no fur on the shoulders
            gone = [o for o in out if o.name in ("mantle", "mantle_fur")]
            out = [o for o in out if o.name not in ("mantle", "mantle_fur")]
            for o in gone:
                bpy.data.objects.remove(o)
        return out
    if L.cloak == "shawl":
        d = Sdf()
        d.ell((0, 0.02, 1.42), (0.27, 0.15, 0.11), k=0.06, col=L.wool)
        d.chain([(0, 0.035, 1.36), (0, 0.04, 1.2)], [0.215, 0.235], k=0.06, col=L.wool, squash=((0, 1, 0), 0.72))
        s = Sdf()
        s.fn(lambda P: np.abs(d.eval(P) + C.folds(9, 0.012, 1.4, 1.15, 2)(P)) - 0.008, (-0.36, -0.25, 1.05), (0.36, 0.3, 1.56), k=0.002, col=L.wool)
        s.clip(lambda P: -(np.sqrt((P[..., 0] / 1.05) ** 2 + P[..., 1] ** 2) - 0.1) * -1 + 0 * P[..., 2], k=0.01)
        s.clip(rag(1.14, 0.03, 8, 2), k=0.004)
        s.ell((0, -0.13, 1.42), (0.03, 0.025, 0.03), k=0.01, col=L.wool * 0.8)  # knot
        paint = lambda P, N, c: dirt(P, N, c * (0.7 + 0.6 * fbm(P, 14, 3))[:, None])  # noqa: E731
        return [S.body("cloak", s, mat("cloth"), 0.006, 8000, paint, uv=5)]
    if L.cloak == "pack":  # Hobb's pack frame of pots, rope and a lantern
        s, me = Sdf(), Sdf()
        wood = rgb("#6b5238")
        for x in (-0.15, 0.15):
            s.cone((x, 0.2, 0.75), (x, 0.24, 1.85), 0.018, k=0.004, col=wood)
        for z in (0.85, 1.2, 1.55, 1.8):
            s.cone((-0.17, 0.21 + (z - 0.75) * 0.035, z), (0.17, 0.21 + (z - 0.75) * 0.035, z), 0.015, k=0.004, col=wood)
        s.box((0, 0.3, 1.2), (0.17, 0.1, 0.3), round=0.05, k=0.02, col=rgb("#7a6a4c"))
        s.cone((-0.19, 0.28, 1.6), (0.19, 0.28, 1.6), 0.06, k=0.02, col=rgb("#5a6a4a"))  # bedroll
        for o in (-0.07, 0.07):  # straps
            s.chain([(o + np.sign(o) * 0.06, 0.08, 1.42), (o + np.sign(o) * 0.1, -0.1, 1.38), (o + np.sign(o) * 0.12, -0.1, 1.15), (o + np.sign(o) * 0.14, 0.1, 1.0)],
                    [0.012] * 4, k=0.004, col=rgb("#3a2a1c"), squash=((0, 1, 0), 0.3))
        for c, r in (((-0.2, 0.33, 1.0), 0.07), ((0.21, 0.33, 0.95), 0.06), ((0.0, 0.42, 1.35), 0.075)):
            me.ell(c, (r, r, r * 0.8), k=0.01, col=rgb("#5a504a"))
            me.ell(V(*c) + V(0, 0, r * 0.7), (r * 0.8, r * 0.8, r * 0.2), k=0.005, mode="-")
        for k in range(5):
            me.cone((0.2, 0.25 + k * 0.025, 1.3 + k * 0.03), (0.2, 0.25 + k * 0.025, 1.12 + k * 0.03), 0.004, k=0.002, col=rgb("#8a7a5a"))
        paint = lambda P, N, c: dirt(P, N, c * (0.7 + 0.6 * fbm(P, 14, 3))[:, None])  # noqa: E731
        return [S.body("pack", s, mat("cloth"), 0.006, 9000, paint, uv=5), S.body("pots", me, mat("metal"), 0.006, 4000, None, uv=6)]
    if L.cloak == "ivy":  # Mother Elm: ivy and lichen over the shoulders, hanging down the back
        rng = L.rng
        d = Sdf()
        d.ell((0, 0.03, 1.42), (0.26, 0.15, 0.1), k=0.06, col=L.wool)
        d.chain([(0, 0.06, 1.3), (0, 0.08, 0.8), (0, 0.1, 0.2)], [0.2, 0.23, 0.27], k=0.06, col=L.wool, squash=((0, 1, 0), 0.6))
        s = Sdf()
        s.fn(lambda P: np.abs(d.eval(P)) - 0.009, (-0.36, -0.2, 0.15), (0.36, 0.34, 1.56), k=0.002, col=L.wool)
        s.clip(lambda P: 0.04 - P[..., 1] + 0.03 * np.sin(P[..., 2] * 9), k=0.004)
        s.clip(rag(0.2, 0.08, 5, 4), k=0.004)
        mo = S.body("cloak", s, mat("cloth"), 0.008, 9000, lambda P, N, c: c * (0.6 + 0.7 * fbm(P, 10, 4))[:, None], uv=4)
        leaves = S.fur("cloak_leaves", mo, s, mat("fur"), lambda P, N: np.stack([P[:, 0] * 2, P[:, 1] * 0 + 0.5, P[:, 2] * 0 - 1], 1), lambda P, N: (0.05, 0.03), rng,
                       tries=9000, split=2, stations=3, lift=0.3, spacing=0.6, tip=1.8, root=0.6, curl=0.6, pal=[rgb("#4a5e2a"), rgb("#5f7034"), rgb("#3a4a22"), rgb("#76803e")])
        return [mo, leaves]
    return []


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
        s.cone(g + V(0, 0, -0.12), g + V(0, 0, 0.32), 0.016, k=0.004, col=wood)
        me.box(g + V(0, 0, 0.32), (0.05, 0.028, 0.028), round=0.006, k=0.004, col=rgb("#5a5652"))
    elif p == "sword":
        me.cone(g + V(0, 0, -0.06), g + V(0, -0.05, -0.92 + (0.35 if L.name == "tansy" else 0)), 0.02 if L.name != "tansy" else 0.018, 0.006, k=0.003,
                col=rgb("#8a8680") if L.name != "tansy" else wood)
        me.box(g + V(0, 0, -0.07), (0.075, 0.012, 0.012), round=0.004, k=0.003, col=rgb("#6a5a40") if L.name != "tansy" else wood)
        s.cone(g + V(0, 0, -0.06), g + V(0, 0, 0.06), 0.014, k=0.003, col=dark)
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


def torso():
    out = HS.torso()
    if L.body != "gambeson":  # a tunic: no toggles down the front
        gone = [o for o in out if o.name == "placket"]
        out = [o for o in out if o.name != "placket"]
        for o in gone:
            bpy.data.objects.remove(o)
    if L.dress is not None:
        out += skirt()
    if L.apron is not None:
        out += apron()
    if L.tabard is not None:
        out += tabard()
    return out


def legs():
    return HS.legs() if L.dress is None else []


PIECES = {"Head": head, "Torso": torso, "Belt": HS.belt, "Arms": HS.arms, "Hands": HS.hands, "Legs": legs, "Boots": HS.boots, "Cloak": cloak, "Prop": prop}

_weights = HS.weights


def weights(piece, name, P):
    one = np.ones(len(P))
    if piece == "Prop":
        return {"hand.L" if name.endswith("_l") else "hand.R": one}
    if piece == "Head" and name == "hat" and L.hat == "hood":  # the hood's lower edge follows the chest
        z = P[:, 2]
        hd = smoothstep(1.5, 1.6, z)
        return {"head": hd, "chest": 1 - hd}
    if piece == "Torso" and name in ("dress",):  # a long skirt: hips, and the thighs a little
        x, z = P[:, 0], P[:, 2]
        k = smoothstep(0.98, 0.4, z) * 0.55
        left = smoothstep(-0.05, 0.05, x)
        return {"hips": 1 - k, "thigh.L": k * left, "thigh.R": k * (1 - left)}
    if piece == "Cloak" and name in ("pack", "pots"):
        return {"chest": one}
    return _weights(piece, name, P)


HS.weights = weights


# ------------------------------------------------------------------ moves

def talk_pose(t):
    """Standing and talking: the right hand turns over and back, the head nods a little."""
    r, up = HS.stance(H.idle_pose, True)(t)
    w = 2 * math.pi * t
    g = math.sin(w * 2)
    r["upper_arm.R"] = r.get("upper_arm.R", []) + [(X, -28 - 8 * g), (Y, 10)]
    r["forearm.R"] = r.get("forearm.R", []) + [(X, -55 - 12 * math.sin(w * 2 + 0.6)), (Y, 20 * math.sin(w * 2))]
    r["head"] = r.get("head", []) + [(X, 4 * math.sin(w * 3)), (Z, -6)]
    r["chest"] = r.get("chest", []) + [(Z, -3)]
    return r, up


def wave_pose(t):
    """Calling the player over: the right arm up, the hand waving."""
    r, up = HS.stance(H.idle_pose, True)(t)
    w = 2 * math.pi * t
    lift = min(1.0, math.sin(math.pi * t) * 1.6)
    r["upper_arm.R"] = r.get("upper_arm.R", []) + [(Y, 95 * lift), (X, -20 * lift)]
    r["forearm.R"] = r.get("forearm.R", []) + [(X, (-50 + 20 * math.sin(w * 4)) * lift)]
    r["head"] = r.get("head", []) + [(Z, -8 * lift)]
    return r, up


def game(name, made, tris=15000, size=1024):
    bpy.context.scene.render.fps = H.FPS
    solid, owner, locks = [], [], []
    for piece, parts in made.items():
        for p in parts:
            if "stations" in p:
                locks.append((piece, p.name, p))
            else:
                solid.append(p)
                owner.append((piece, p.name))
    heavy = sum(G.tris(p) for p in solid) + sum(G.tris(p) for _, _, p in locks)
    lows = [G.decimated(p, t) for p, t in zip(solid, G.budget(solid, tris))]
    fine = [n in HS.PARTS_OF_FACE for _, n in owner]

    def scale(obs, k):
        for o, f in zip(obs, fine):
            if f:
                o.data.vertices.foreach_set("co", (S.verts(o) * k).ravel())
                o.data.update()
    scale(lows, HS.FACE_DETAIL)
    lows = G.unwrap(lows, size)
    scale(lows, 1 / HS.FACE_DETAIL)
    im = G.bake("npc_" + name, [(lo, [hi]) for lo, hi in zip(lows, solid)], size, HS.REACH)
    im.pop("glow")
    m = G.baked_material("npc_" + name, im)
    pieces = {}
    for (piece, pname), lo in zip(owner, lows):
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
        pieces.setdefault(piece, []).append((pname, lo))
    for piece, pname, p in locks:
        pieces.setdefault(piece, []).append((pname, G.light_locks(p)))
    for p in solid + [p for _, _, p in locks]:
        bpy.data.objects.remove(p)
    arm = H.make_armature()
    total = 0
    for piece, parts in pieces.items():
        counts = [(n, len(o.data.vertices)) for n, o in parts]
        ob = S.join(piece, [o for _, o in parts])
        HS.bind(ob, piece, counts)
        ob.parent = arm
        ob.modifiers.new("rig", "ARMATURE").object = arm
        total += G.tris(ob)
    for act_name, fn, frames, loop in (("idle", HS.stance(H.idle_pose, True), 75, True), ("walk", HS.stance(H.walk_pose, False), 18, True),
                                       ("talk", talk_pose, 50, True), ("wave", wave_pose, 40, False)):
        act = H.make_action(arm, act_name, fn, frames, loop)
        arm.animation_data.action = act
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
        HS.ground(arm, 0.95 if act_name == "walk" else 1.0)
        arm.animation_data.action = None
    print("NPC %s: %d -> %d tris" % (name, heavy, total))
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "npc_%s.gltf" % name), export_format="GLTF_SEPARATE", export_texture_dir="npc_%s_textures" % name,
                              export_apply=False, export_yup=True, export_vertex_color="MATERIAL", export_animations=True, export_animation_mode="ACTIONS",
                              export_skins=True, export_cameras=False, export_lights=False, export_extras=False)
    return arm


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), list(LOOKS))
    folder = next((a[5:] for a in argv if a.startswith("look=")), None)
    for name in only:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        look_of(name)
        made = {}
        for piece, fn in PIECES.items():
            parts = fn()
            if parts:
                made[piece] = parts
        if folder:
            HS.look([o for p in made.values() for o in p], folder, [("%s_front" % name, -22, 6, None, (900, 1100)), ("%s_face" % name, -24, 3, (1.45, 0.16), (700, 700))])
        else:
            game(name, made)
