"""Bodies and clothes of the people of the Wildwood: the build and the tailoring of hero_body.py with what only they wear
(gowns with sleeves of their own, aprons, shawls, a pack, ivy), and figures of their own. Used by npcs.py; run that one."""
import math

import bpy
import numpy as np

import creatures as C
import hero_body as HB
import hero_sculpt as HS
import sculpt as S
from creatures import band, mix
from hero_body import Sdf, arm_axis, body, bump, cloth, crest, crumple, hem, leather, on, steel, stitches, trunk
from sculpt import V, fbm, lerp, noise, nrm, rgb, rot, smoothstep

# Little things that are only painted, and on what.
PAINTED = {"arm_st": "trim", "neck_st": "trim", "front_st": "trim", "bracer_st": "bracer", "belt_st": "straps", "belt_rv": "straps", "baldric_st": "straps_b", "boot_st": "boot_trim",
           "studs": "vest", "mail_hem": "mail_under", "mail_arm1": "mail_sleeve", "mail_arm-1": "mail_sleeve", "mantle_rv": "mantle", "cuff_st": "cuff", "apron_st": "apron", "boot_buckles": "boot_trim"}
SHARE = dict(hands=2.2, gloves=1.3, sleeves=1.8, forearms=1.8, trousers=1.4, dress=2.2, petticoat=2.0, shawl=2.0, apron=1.5, flaps=1.5, soles=0.7, boots=0.9, studs=0.5)


# ------------------------------------------------------------------ figure

def figure(piece, P, f):
    """The same skeleton, another build: shoulders, waist, hips, arms, legs, a bust, a belly (all from the hero's = 1 / 0)."""
    x, y, z = P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy()
    if piece in ("Arms", "Hands"):
        k = f.get("arm", 1.0)
        if piece == "Hands":
            g = V(*HS.GRIP)
            q = smoothstep(0.92, 0.87, z)
            h = f.get("hand", 1.0)
            ax, ay = arm_axis(z)
            sx = np.sign(x)
            cx, cy = ax * (1 - q) + g[0] * q, ay * (1 - q) + g[1] * q
            r = k * (1 - q) + h * q
            return np.stack([sx * (cx + (np.abs(x) - cx) * r), cy + (y - cy) * r, z + (z - g[2]) * (h - 1) * q], 1)
        ax, ay = arm_axis(z)
        return np.stack([np.sign(x) * (ax + (np.abs(x) - ax) * k), ay + (y - ay) * k, z], 1)
    if piece in ("Legs", "Boots"):
        k = lerp(1.0, f.get("leg", 1.0), smoothstep(0.10, 0.30, z) if piece == "Boots" else 1.0)
        ax, ay = HB.leg_axis(z)
        up = smoothstep(0.80, 0.95, z)  # the hips go with the trunk
        nx, ny = np.sign(x) * (ax + (np.abs(x) - ax) * k), ay + (y - ay) * k
        w = f.get("hip", 1.0)
        return np.stack([nx * (1 - up) + x * w * up, ny * (1 - up) + y * w * up, z], 1)
    low = 1.0 if f.get("gown") else f.get("hip", 1.0)
    wx = np.interp(z, [0.60, 0.94, 1.10, 1.24, 1.38, 1.47, 1.53], [low, f.get("hip", 1), f.get("waist", 1), lerp(f.get("waist", 1), f.get("chest", 1), 0.65), f.get("chest", 1), f.get("chest", 1), 1])
    wy = np.interp(z, [0.60, 0.94, 1.10, 1.24, 1.38, 1.47, 1.53], [low, f.get("hip", 1), f.get("waist", 1), lerp(f.get("waist", 1), f.get("deep", 1), 0.65), f.get("deep", 1), f.get("deep", 1), 1])
    front = smoothstep(0.02, -0.05, y)
    bust = np.exp(-(((np.abs(x) - 0.066) / 0.046) ** 2 + ((z - 1.292) / 0.052) ** 2)) + 0.35 * np.exp(-((x / 0.05) ** 2 + ((z - 1.29) / 0.05) ** 2))
    belly = np.exp(-((z - 1.09) / 0.125) ** 2) * np.exp(-(x / 0.135) ** 2)
    ny = 0.012 + (y - 0.012) * wy - front * (f.get("bust", 0) * bust + f.get("belly", 0) * belly)
    return np.stack([x * wx, ny, z], 1).astype(np.float32)


# ------------------------------------------------------------------ sleeves

def forearms():
    s = Sdf()
    for sx in (-1, 1):
        HB.arm_shape(s, sx, HB.SKIN, 0.0, 0.8)
    s.clip(lambda P: P[..., 2] - 1.16)
    return body("forearms", s, "skin", 0.0040, 12000, HB.skin_paint, uv=7)


def arms(p):
    kind = p["arm"]
    if kind == "bracer":
        return HB.arms(p)
    out, col, trim = [], rgb(p["shirt"]), rgb(p.get("cuff", p["dark"]))
    base, sl = Sdf(), Sdf()
    low = {"cuff": 0.905, "rolled": 1.092, "wide": 0.900}[kind]
    for sx in (-1, 1):
        for s in (base, sl):
            HB.arm_shape(s, sx, col, 0.0085, 1.6, wrist=False)
        if kind == "cuff":
            pts, rr = [1.17, 1.10, 1.03, 0.96, 0.89], [0.0455, 0.0480, 0.0450, 0.0420, 0.0330]
        elif kind == "rolled":
            pts, rr = [1.17, 1.125, 1.06], [0.0455, 0.0480, 0.0470]
        else:
            pts, rr = [1.17, 1.10, 1.02, 0.95, 0.87], [0.0460, 0.0510, 0.0590, 0.0680, 0.0780]
        for s in (base, sl):
            s.chain([on(arm_axis, sx, z) + V(sx * (0.012 * smoothstep(1.1, 0.9, z) if kind == "wide" else 0), 0.010 * smoothstep(1.1, 0.9, z) if kind == "wide" else 0, 0) for z in pts], rr, k=0.02, col=col)
    if p.get("puff"):  # gathered at the shoulder
        for sx in (-1, 1):
            sl.ell(on(arm_axis, sx, 1.375) + V(sx * 0.006, 0, 0), (0.066, 0.070, 0.070), k=0.03, col=col)
    end = 1.0 if kind == "wide" else 0.0
    sl.disp(lambda P: 0.0040 - crumple(P, arm_axis, 2, 1.0, 14.0, 0.03) * (0.0055 + 0.0085 * bump(P[..., 2], 1.15, 0.07) + 0.0060 * bump(P[..., 2], 1.33, 0.07) + 0.0050 * bump(P[..., 2], 0.97, 0.05)) * smoothstep(low + 0.015, low + 0.06, P[..., 2]))
    if kind == "wide":  # a hanging bell, longer behind, open below
        cut = lambda P: low + 0.10 * np.maximum(-P[..., 1] - 0.02, -0.045) * end - P[..., 2]  # noqa: E731
        shell = Sdf()
        def wall(P):
            a, _ = HB.limb(P, arm_axis)
            v = sl.eval(P) + 0.006 * np.sin(a * 5 + 1) * smoothstep(1.10, 0.92, P[..., 2])
            return np.maximum(np.maximum(v, np.where(P[..., 2] < 1.06, -v - 0.013, -9)), cut(P)) * 0.85
        shell.fn(wall, (-0.36, -0.14, 0.86), (0.36, 0.14, 1.52), k=0.002, col=col)
        soft = cloth()

        def paint(P, N, c):
            c = soft(P, N, c)
            e = -cut(P)
            return mix(c, trim, np.maximum(smoothstep(0.030, 0.027, e), smoothstep(0.004, 0.002, np.abs(e - 0.037))) * 0.85)
        out.append(body("sleeves", shell, "cloth", 0.0050, 26000, paint))
        inner, ucol = Sdf(), rgb(p.get("petticoat") or p["pale"])
        for sx in (-1, 1):
            inner.chain([on(arm_axis, sx, z) for z in (1.12, 1.0, 0.885)], [0.0400, 0.0370, 0.0310], k=0.01, col=ucol)
        inner.disp(lambda P: -0.0040 * crumple(P, arm_axis, 5, 1.0, 26.0, 0.015))
        inner.clip(lambda P: 0.900 - P[..., 2], k=0.003)
        out.append(body("undersleeve", inner, "cloth", 0.0045, 9000, cloth(amount=0.4)))
        return out
    sl.clip(lambda P: low - P[..., 2], k=0.003)
    out.append(body("sleeves", sl, "cloth", 0.0046, 26000, cloth()))
    c = Sdf()
    for sx in (-1, 1):
        lo, hi = sorted((sx * 0.15, sx * 0.34))
        L, U = V(lo, -0.13, low - 0.03), V(hi, 0.10, low + 0.09)
        if kind == "cuff":
            hem(c, base, lambda P: P[..., 2] - low - 0.018, 0.020, 0.0060, L, U, trim)
            out += stitches("cuff_st", base, lambda P: P[..., 2], low + 0.031, L, U, lift=0.0062)
        else:  # rolled up twice
            for dz, t in ((0.010, 0.0110), (0.030, 0.0085)):
                hem(c, base, lambda P, dz=dz: P[..., 2] - low - dz - 0.12 * (P[..., 1] + 0.01), 0.0120, t, L, U, col * 0.92, k=0.006)
    c.disp(lambda P: -0.0025 * crest(noise(P, 24, 5)))
    out.append(body("cuff", c, "cloth", 0.0034, 9000, cloth(amount=0.35)))
    if kind == "rolled":
        out.append(forearms())
    return out


# ------------------------------------------------------------------ belts

def belt(p):
    kind = p.get("belt", "full")
    if kind == "full":
        return HB.belt(p)
    b, dk, le = trunk(0.014), rgb(p["dark"]), rgb(p["leather"])
    s, me = Sdf(), Sdf()
    lo, hi = (-0.24, -0.22, 0.97), (0.24, 0.22, 1.15)
    if kind == "rope":  # wound twice, the ends hang with their knots
        col = rgb("#9c8560")
        twist = lambda P: 0.0022 * np.sin(np.arctan2(P[..., 0], -P[..., 1]) * 60 + P[..., 2] * 420)  # noqa: E731
        for z in (1.052, 1.072):
            band(s, b, (0, 0, 1), z, 0.0085, 0.0085, lo, hi, col, k=0.004)
        f = S.hit(b, (0.045, 0, 1.06), (0, -1, 0))
        s.ell(f + V(0, -0.012, 0), (0.017, 0.014, 0.019), k=0.006, col=col)
        for dx, L in ((-0.010, 0.36), (0.016, 0.28)):
            s.chain([f + V(dx * 0.4, -0.014, 0), f + V(dx, -0.050, -0.10), f + V(dx * 1.4, -0.075, -L)], [0.0078, 0.0078, 0.0074], k=0.003, col=col)
            for q in (0.80, 1.0):
                s.ell(f + V(dx * 1.4, -0.050 - 0.025 * q, -L * q), (0.0125, 0.0125, 0.0135), k=0.004, col=col)
        s.disp(twist)
        out = [body("straps", s, "cloth", 0.0034, 26000, cloth(amount=0.5), uv=8)]
    else:  # a girdle: narrow, a round buckle, the long end hanging
        band(s, b, (0, 0, 1), 1.060, 0.0165, 0.0046, lo, hi, le, k=0.002)
        for o in (0.0135, -0.0135):
            band(s, b, (0, 0, 1), 1.060 + o, 0.0030, 0.0062, lo, hi, dk, k=0.001)
        f = S.hit(b, (0, 0, 1.06), (0, -1, 0))
        if not p.get("apron"):
            s.chain([f + V(0.028, -0.008, 0), f + V(0.036, -0.022, -0.05), f + V(0.034, -0.050, -0.18), f + V(0.040, -0.068, -0.30)], [0.0125] * 4, k=0.002, col=le, squash=((0, 1, 0), 0.28))
        me.cone(f + V(0, -0.006, 0), f + V(0, -0.014, 0), 0.024, k=0.002, col=rgb(p["brass"])).cone(f + V(0, -0.020, 0), f + V(0, -0.008, 0), 0.0155, k=0.002, mode="-")
        me.cone(f + V(-0.020, -0.013, 0), f + V(0.022, -0.013, 0), 0.0032, k=0.002, col=rgb(p["brass"]))
        if not p.get("apron"):
            me.ell(f + V(0.040, -0.069, -0.302), (0.012, 0.005, 0.016), k=0.002, col=rgb(p["brass"]))
        out = []
    # A purse at the hip.
    if p.get("purse", not p.get("apron")):
        hf, hlo, hhi = HB.loft(HB.GOWN if p.get("gown") else HB.SKIRT, 0.020)
        hip = Sdf().fn(hf, hlo, hhi, k=0.02)
        for a, z, w in ((-52, 0.93, 0.034),) + (((58, 0.945, 0.026),) if kind == "girdle" else ()):
            d = V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)
            q, R = S.hit(hip, (0, 0.012, z), tuple(d)) + d * 0.014, rot(z=a)
            bag = Sdf()
            bag.ell(q + V(0, 0, -0.012), (w, 0.022, w * 1.1), R, k=0.01, col=rgb(p["pale"]) * 0.8)
            bag.ell(q + V(0, 0, w * 0.95), (w * 0.62, 0.015, w * 0.30), R, k=0.012, col=rgb(p["pale"]) * 0.8)
            for x in (-0.5, 0.5):
                bag.chain([q + R @ V(x * w, 0, w * 0.9), q + R @ V(x * w * 0.8, -0.002, 1.062 - z)], [0.0045, 0.0045], k=0.002, col=dk)
            bag.disp(lambda P: -0.0026 * crest(noise(P * V(1, 1, 0.5), 42, 4)))
            out.append(body("purse", bag, "leather", 0.0036, 8000, leather(bag, rgb(p["pale"])), uv=8))
    if kind == "girdle":
        out += [body("straps", s, "leather", 0.0034, 24000, leather(s, rgb(p["pale"])), uv=6), body("buckles", me, "metal", 0.0022, 5000, steel, uv=8)]
    return out


# ------------------------------------------------------------------ over the clothes

def apron(p):
    """In front only: from the waist, or with a bib from the chest (p["bib"]); of cloth or of leather."""
    col, tough, bib = rgb(p["apron"]), p.get("apron_kind") == "leather", p.get("bib")
    rows = HB.GOWN if p.get("gown") else [(0.38, 0.214, -0.150, 0.150), (0.50, 0.206, -0.142, 0.150)] + HB.SKIRT
    g = 0.040 if p.get("gown") else 0.028
    f, lo, hi = HB.loft(rows, g)
    b = trunk(0.022)
    b.fn(f, lo, hi, k=0.03, col=col)
    low = p.get("apron_low", 0.34 if p.get("gown") else 0.46)
    top = 1.345 if bib else 1.052
    wide = lambda z: np.interp(z, [low, 0.9, 1.04, 1.07, 1.30, 1.36], [0.180, 0.155, 0.140, 0.125, 0.085, 0.080]).astype(np.float32)  # noqa: E731
    side = lambda P: np.abs(P[..., 0]) - wide(P[..., 2])  # noqa: E731
    fold = lambda P: (0.006 * np.sin(P[..., 0] * 52 + 3 * noise(P * V(1, 0, 0.6), 4, 2)) + (0 if tough else 0.004) * np.sin(P[..., 0] * 121)) * smoothstep(1.03, 0.75, P[..., 2]) * (0.5 if tough else 1)  # noqa: E731
    hemz = lambda P: low + (noise(P, 11, 3) - 0.5) * (0.026 if tough else 0.008) + 0.9 * np.maximum(np.abs(P[..., 0]) - 0.12, 0) ** 1.3 - P[..., 2]  # noqa: E731
    d = lambda P: np.maximum.reduce([np.abs(b.eval(P) + fold(P)) - 0.0056, side(P), P[..., 2] - top, hemz(P), P[..., 1] + 0.012]) * 0.85  # noqa: E731
    s = Sdf().fn(d, (-0.24, -0.34, low - 0.03), (0.24, 0.02, top + 0.02), k=0.002, col=col)
    if bib or tough:  # a pocket
        pb = lambda P: np.maximum.reduce([np.abs(b.eval(P) + fold(P) - 0.006) - 0.004, np.abs(P[..., 0]) - 0.080, np.abs(P[..., 2] - 0.90) - 0.050, P[..., 1]]) * 0.85  # noqa: E731
        s.fn(pb, (-0.09, -0.3, 0.84), (0.09, 0, 0.96), k=0.001, col=col * 0.88)
    soft = leather(s, rgb(p["pale"])) if tough else cloth("#5a4a36", 0.5)

    def paint(P, N, c):
        c = soft(P, N, c)
        e = np.minimum(-side(P), -hemz(P))
        c = mix(c, c * 0.62, smoothstep(0.0022, 0.0012, np.abs(e - 0.012)) * 0.8)
        spots = smoothstep(0.60, 0.72, fbm(P, 11, 3, 9)) * smoothstep(1.2, 0.8, P[:, 2])
        return mix(c, rgb("#1c1511" if tough else "#6a4a36"), spots * (0.6 if tough else 0.28))
    out = [body("apron", s, "leather" if tough else "cloth", 0.0044, 26000, paint, uv=6)]
    st, dk = Sdf(), rgb(p["dark"]) if tough else col * 0.9
    band(st, b, (0, 0, 1), 1.047, 0.0120 if tough else 0.0150, 0.0080, (-0.26, -0.3, 1.0), (0.26, 0.26, 1.09), dk, k=0.002)
    q = S.hit(b, (0, 0.02, 1.047), (0, 1, 0)) + V(0, 0.012, 0)  # the bow behind
    st.ell(q, (0.016, 0.012, 0.014), k=0.004, col=dk)
    for x in (-1, 1):
        st.chain([q, q + V(x * 0.040, 0.016, 0.022), q + V(x * 0.058, 0.014, -0.004), q + V(x * 0.010, 0.006, -0.004)], [0.008] * 4, k=0.003, col=dk, squash=((0, 1, 0), 0.45))
        st.chain([q, q + V(x * 0.022, 0.016, -0.07), q + V(x * 0.036, 0.022, -0.19)], [0.010, 0.012, 0.013], k=0.003, col=dk, squash=((0, 1, 0), 0.30))
    if bib:
        for x in (-1, 1):
            band(st, trunk(0.021), nrm(V(x, 0.0, -0.12)), 0.078 * 0.993 - 1.345 * 0.119, 0.0100, 0.0045, (min(0, x * 0.18), -0.26, 1.325), (max(0, x * 0.18), 0.24, 1.53), dk, k=0.002)
    out.append(body("apron_ties", st, "leather" if tough else "cloth", 0.0036, 12000, leather(st, rgb(p["pale"])) if tough else cloth(amount=0.4), uv=7))
    return out


def shawl(p):
    """A woven shawl: over the shoulders, a point down the back, the ends knotted on the breast, fringed."""
    col, line = rgb(p["shawl"]), rgb(p.get("shawl2", p["dark"]))
    b = trunk(0.024)
    b.ell((0, 0.020, 1.425), (0.262, 0.112, 0.082), k=0.05, col=col)
    b.chain([(0, 0.020, 1.36), (0, 0.030, 1.22), (0, 0.045, 1.05)], [0.225, 0.226, 0.222], k=0.05, col=col, squash=((0, 1, 0), 0.62))
    fold = lambda P: -0.0110 * crest(noise(np.stack([P[..., 0] * 0.9, P[..., 1], P[..., 2] * 1.6 - np.abs(P[..., 0]) * 1.5], -1).astype(np.float32), 13, 4)) - 0.004 * crest(noise(P, 19, 2)) + 0.006  # noqa: E731

    def low(P):
        x, y = np.abs(P[..., 0]), P[..., 1]
        behind = 1.02 + 1.05 * np.clip(x - 0.02, 0, 0.18)
        front = 1.215 - 0.25 * np.clip(0.12 - x, 0, 0.12)
        return lerp(front, behind, smoothstep(-0.02, 0.06, y)) + (noise(P, 12, 3) - 0.5) * 0.010 - P[..., 2]
    s = Sdf()
    vee = lambda P: np.maximum(0.10 * np.clip((P[..., 2] - 1.27) / 0.25, 0, 1.2) - np.abs(P[..., 0]) - np.maximum(P[..., 1] + 0.02, 0) * 6, 0.080 - np.sqrt(P[..., 0] ** 2 + (P[..., 1] - 0.015) ** 2))  # noqa: E731
    wall = lambda P: np.maximum.reduce([np.abs(b.eval(P) + fold(P)) - 0.0062, low(P), vee(P)]) * 0.8  # noqa: E731
    s.fn(wall, (-0.34, -0.24, 0.98), (0.34, 0.26, 1.56), k=0.002, col=col)
    k = S.hit(b, (0, 0, 1.262), (0, -1, 0)) + V(0, -0.010, 0)
    s.ell(k, (0.030, 0.020, 0.024), rot(y=20), k=0.012, col=col)
    for x, L in ((-1, 0.13), (1, 0.16)):
        s.chain([k, k + V(x * 0.030, -0.006, -0.055), k + V(x * 0.042, 0.000, -L)], [0.018, 0.026, 0.034], k=0.008, col=col, squash=((0, 1, 0), 0.34))

    def paint(P, N, c):
        c = c * (0.72 + 0.55 * fbm(P, 16, 3))[:, None]
        e = -low(P)
        c = mix(c, line, np.maximum(smoothstep(0.008, 0.006, np.abs(e - 0.030)), smoothstep(0.004, 0.002, np.abs(e - 0.050))) * 0.7)
        return C.grime(P, c, 0.4, 3)
    ob = body("shawl", s, "cloth", 0.0052, 30000, paint, uv=6)
    P, M = HB.curve(b, low, 0.0, (-0.32, -0.22, 0.98), (0.32, 0.24, 1.30), 0.0125, seed=5, lift=0.0)
    M = np.repeat(np.array([[[1, 0, 0], [0, 1, 0], [0, 0, 1]]], np.float32), len(P), 0)
    out = [ob]
    if len(P):
        out.append(HB.stamp("shawl_fringe", "cloth", HB.ball(4, 3), P + V(0, 0, -0.018), M, (0.0036, 0.0036, 0.024), line * 1.15, 0.2))
    return out


def pack(p):
    """The peddler's frame: a stuffed sack, a bedroll, pots, rope, bottles, and straps over his chest."""
    wood = rgb("#6b5238")
    f, s, me, st = Sdf(), Sdf(), Sdf(), Sdf()
    for x in (-0.15, 0.15):
        f.cone((x, 0.175, 0.78), (x, 0.215, 1.80), 0.014, k=0.004, col=wood)
    for z in (0.86, 1.20, 1.52, 1.76):
        f.cone((-0.17, 0.178 + (z - 0.78) * 0.039, z), (0.17, 0.178 + (z - 0.78) * 0.039, z), 0.0115, k=0.004, col=wood)
    f.disp(lambda P: (noise(P, 26, 2) - 0.5) * 0.005)
    sack = rgb(p.get("sack", "#7a6a4c"))
    s.box((0, 0.290, 1.14), (0.155, 0.090, 0.250), round=0.075, k=0.02, col=sack)
    s.ell((0, 0.295, 1.41), (0.085, 0.060, 0.045), k=0.03, col=sack * 0.9)
    s.box((0.0, 0.375, 1.06), (0.082, 0.026, 0.085), round=0.03, k=0.006, col=sack * 0.8)  # a pocket behind
    s.disp(lambda P: -0.012 * crest(noise(P * V(1, 1, 0.8), 9, 4)) - 0.003 * crest(noise(P, 24, 2)))
    roll = rgb(p.get("roll", "#5a6a4a"))
    r = Sdf().cone((-0.200, 0.262, 1.575), (0.200, 0.262, 1.575), 0.060, k=0.02, col=roll)
    r.disp(lambda P: 0.0032 * np.sin(np.arctan2(P[..., 1] - 0.262, P[..., 2] - 1.575) * 2 + np.hypot(P[..., 1] - 0.262, P[..., 2] - 1.575) * 260) * smoothstep(0.19, 0.20, np.abs(P[..., 0])) - 0.003 * crest(noise(P, 20, 3)))
    dk = rgb(p["dark"])
    for x in (-0.115, 0.115):
        band(st, r, (1, 0, 0), x, 0.0090, 0.0050, (x - 0.02, 0.18, 1.49), (x + 0.02, 0.34, 1.66), dk, k=0.002)
        band(st, s, (1, 0, 0), x * 0.72, 0.0085, 0.0050, (x * 0.72 - 0.02, 0.17, 0.86), (x * 0.72 + 0.02, 0.42, 1.44), dk, k=0.002)
    b = trunk(0.020)
    for x in (-1, 1):  # over the shoulders and under the arms
        band(st, b, nrm(V(x, 0.0, -0.06)), 0.112 - 0.072, 0.0170, 0.0060, (min(0, x * 0.24), -0.26, 1.13), (max(0, x * 0.24), 0.24, 1.53), dk * 1.3, k=0.002)
    for c, q in (((-0.205, 0.300, 0.985), 0.058), ((0.205, 0.300, 0.96), 0.052)):  # pots by their handles
        me.ell(c, (q, q, q * 0.85), k=0.01, col=rgb("#5a504a")).ell(V(*c) + V(0, 0, q * 0.75), (q * 0.82, q * 0.82, q * 0.25), k=0.004, mode="-")
        me.chain([V(*c) + V(-q * 0.8, 0, q * 0.5), V(*c) + V(0, 0, q * 1.7), V(*c) + V(q * 0.8, 0, q * 0.5)], [0.004] * 3, k=0.002, col=rgb("#3a3430"))
    me.cone((0.0, 0.372, 1.300), (0.0, 0.384, 1.300), 0.072, k=0.004, col=rgb("#6a5f55")).cone((0.0, 0.392, 1.300), (0.0, 0.378, 1.300), 0.062, k=0.003, mode="-")  # a pan
    me.cone((0.0, 0.378, 1.235), (0.0, 0.378, 1.120), 0.0065, k=0.003, col=rgb("#5a504a"))
    rope = Sdf()
    for k in range(3):
        rope.chain([(-0.185 + 0.014 * k, 0.240 + 0.040 * math.cos(a), 1.330 + 0.075 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 15)], [0.0075] * 15, n=1, k=0.002, col=rgb("#9c8560"))
    for i, (x, c) in enumerate(((0.176, "#3f6a5a"), (0.196, "#7a4a2a"))):  # bottles
        rope.cone((x, 0.215 + i * 0.05, 1.33), (x, 0.215 + i * 0.05, 1.42), 0.021, k=0.006, col=rgb(c)).cone((x, 0.215 + i * 0.05, 1.42), (x, 0.215 + i * 0.05, 1.462), 0.009, k=0.010, col=rgb(c))
    return [body("pack_frame", f, "leather", 0.0050, 7000, None, uv=6), body("pack", s, "cloth", 0.0060, 16000, cloth(amount=0.6), uv=6), body("pack_roll", r, "cloth", 0.0050, 9000, cloth(amount=0.5), uv=6),
            body("pack_straps", st, "leather", 0.0040, 14000, leather(st, rgb(p["pale"])), uv=6), body("pots", me, "metal", 0.0040, 9000, steel, uv=6), body("pack_things", rope, "cloth", 0.0036, 9000, None, uv=8)]


def ivy(p, rng):
    """Mother Elm: a gown of ivy and lichen from the shoulders down the back; it hangs like a cloak."""
    col = rgb(p["cloak"])
    b = trunk(0.020)
    b.ell((0, 0.026, 1.425), (0.250, 0.122, 0.085), k=0.06, col=col)
    d = Sdf().chain([(0, 0.050, 1.34), (0, 0.058, 1.10), (0, 0.075, 0.80), (0, 0.095, 0.36)], [0.205, 0.215, 0.242, 0.280], k=0.06, col=col, squash=((0, 1, 0), 0.64))
    d.ops += b.ops[-1:]
    s = Sdf()
    s.fn(lambda P: np.abs(d.eval(P) + 0.010 * np.sin(np.arctan2(P[..., 0], P[..., 1]) * 9 + noise(P, 5, 2) * 5) * smoothstep(1.4, 0.8, P[..., 2])) - 0.0080, (-0.36, -0.2, 0.40), (0.36, 0.34, 1.56), k=0.002, col=col)
    s.clip(lambda P: 0.055 * smoothstep(1.46, 1.30, P[..., 2]) - 0.035 - P[..., 1] + 0.02 * np.sin(P[..., 2] * 11), k=0.004)
    s.clip(lambda P: 0.088 - np.sqrt(P[..., 0] ** 2 + (P[..., 1] - 0.01) ** 2), k=0.008)
    s.clip(C.rag(0.47, 0.05, 5, 4), k=0.004)
    mo = body("cloak", s, "cloth", 0.0070, 16000, lambda P, N, c: c * (0.55 + 0.8 * fbm(P, 10, 4))[:, None], uv=5)
    pal = [rgb("#4a5e2a"), rgb("#5f7034"), rgb("#3a4a22"), rgb("#76803e")]
    leaves = S.fur("cloak_leaves", mo, s, C.mat("fur"), lambda P, N: np.stack([P[:, 0] * 2, P[:, 1] * 0 + 0.5, P[:, 2] * 0 - 1], 1), lambda P, N: (0.050, 0.030), rng,
                   tries=9000, split=2, stations=3, lift=0.3, spacing=0.62, tip=1.8, root=0.6, curl=0.6, pal=pal)
    return [mo, leaves]


def stole(p):
    """Sister Ysolde's scapular: a narrow cloth before and behind, with a sign of the old faith."""
    col, line = rgb(p["stole"]), rgb(p["braid"])
    f, lo, hi = HB.loft(HB.GOWN, 0.018)
    b = trunk(0.017)
    b.fn(f, lo, hi, k=0.03, col=col)
    fold = lambda P: 0.004 * np.sin(P[..., 0] * 46 + 1) * smoothstep(1.05, 0.7, P[..., 2])  # noqa: E731
    w = lambda P: np.abs(P[..., 0]) - np.interp(P[..., 2], [0.3, 1.0, 1.10, 1.40, 1.47], [0.112, 0.092, 0.086, 0.112, 0.130]).astype(np.float32)  # noqa: E731
    low = lambda P: 0.300 - P[..., 2]  # noqa: E731
    neck = lambda P: 0.096 - np.sqrt(P[..., 0] ** 2 + (P[..., 1] + 0.010) ** 2) - np.maximum(1.40 - P[..., 2], 0) * 3  # noqa: E731
    s = Sdf().fn(lambda P: np.maximum.reduce([np.abs(b.eval(P) + fold(P)) - 0.0050, w(P), low(P), neck(P)]) * 0.85, (-0.16, -0.32, 0.27), (0.16, 0.34, 1.53), k=0.002, col=col)
    soft = cloth(amount=0.5)

    def paint(P, N, c):
        c = soft(P, N, c)
        e = np.minimum(-w(P), -low(P))
        c = mix(c, line, smoothstep(0.004, 0.0025, np.abs(e - 0.012)) * 0.8)
        q = np.hypot(P[:, 0], (P[:, 2] - 1.255)) if len(P) else 0
        a = np.arctan2(P[:, 0], P[:, 2] - 1.255)
        sign = np.maximum(smoothstep(0.0045, 0.003, np.abs(q - 0.036)), smoothstep(0.0040, 0.0025, np.abs(np.sin(a * 2.5)) * q) * (q < 0.036)) * (P[:, 1] < 0)
        return mix(c, line, sign * 0.85)
    return [body("apron", s, "cloth", 0.0046, 26000, paint, uv=6)]


def tower(P, N, c):
    """The Beacon on Captain Grey's coat."""
    x, z = np.abs(P[:, 0]), P[:, 2]
    t = ((x < 0.030 + 0.10 * np.clip(1.27 - z, 0, 1)) & (z > 1.14) & (z < 1.27)) | ((x < 0.044) & (z >= 1.27) & (z < 1.288)) | ((x < 0.044) & (z >= 1.288) & (z < 1.306) & (np.abs(np.sin(x * 107 + 1.6)) > 0.45))
    t &= ~((x < 0.008) & (z > 1.20) & (z < 1.235))
    ray = (np.abs(np.arctan2(P[:, 0], z - 1.300) * 2.2 % 1.0 - 0.5) < 0.17) & (z > 1.315) & (np.hypot(P[:, 0], z - 1.300) < 0.062)
    return mix(c, rgb("#c9bc9c"), ((t | ray) & (P[:, 1] < 0)) * 0.82 * (0.75 + 0.4 * fbm(P, 40, 3)))


def cloak(p, rng):
    out = []
    if p.get("ivy"):
        return ivy(p, rng)
    if p.get("cloak"):
        out += HB.cloak({**p, "hood": p.get("fallen", False)})
        if not p.get("fur") and not p.get("fallen") and p.get("pauldron") != "two":
            out += HB.clasp(p)
    elif p.get("fallen"):  # only the hood of a habit, on the back
        out += HB.hood({**p, "cloak": p["hoodc"]})
    elif p.get("fur") and p["vest"] != "hide":
        out += HB.mantle(p)
    elif p.get("pauldron"):
        out += HB.pauldrons(p)
    if p.get("shawl"):
        out += shawl(p)
    if p.get("pack"):
        out += pack(p)
    return out


def torso(p):
    out = HB.torso(p)
    if p.get("apron"):
        out += apron(p)
    if p.get("stole"):
        out += stole(p)
    return out


def dress(p, rng):
    """-> {piece: [part]} in the figure p["figure"], little painted things marked."""
    f = {**p.get("figure", {}), "gown": bool(p.get("gown"))}
    made = {"Torso": torso(p), "Belt": belt(p), "Arms": arms(p), "Hands": HB.hands(p), "Boots": HB.boots(p), "Cloak": cloak(p, rng)}
    if not p.get("gown"):
        made["Legs"] = HB.legs(p)
    made = {k: v for k, v in made.items() if v}
    for o in (o for parts in made.values() for o in parts):
        kind = o.name.split(".")[0]
        if kind in ("dress", "petticoat"):
            o["outer"] = (0.0, 0.012, 0.0)
        elif kind == "shawl":
            o["outer"] = (0.0, 0.020, 1.20)
    for piece, parts in made.items():
        for o in parts:
            o.data.vertices.foreach_set("co", figure(piece, S.verts(o), f).astype(np.float32).ravel())
            o.data.update()
    for parts in made.values():
        for o in parts:
            host = PAINTED.get(o.name.split(".")[0])
            if host:
                q = [h for h in parts if h.name.split(".")[0] == host]
                mid = S.verts(o).mean(0)
                if q:
                    o["on"] = min(q, key=lambda h: float(((S.verts(h).mean(0) - mid) ** 2).sum())).name
    return made
