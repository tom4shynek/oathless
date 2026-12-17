"""The hero's movements: walk, run, run_back, roll, slash, slash_back, zap, pick. Works on the finished
assets/source_models/hero/wanderer.gltf: model, skeleton and the other clips stay, these go into wanderer_moves.bin
beside it and replace clips of the same name (running it again replaces them; run it after hero_sculpt.py). Needs only
Blender's Python:
  $(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1) tools/blender/hero_moves.py

x = his left, -y = forward, z = up. A pose says how far each bone is turned against its parent, in the axes of the
standing body; legs are placed by their feet (inverse kinematics), so a foot on the ground stays there. Walk, run and
run_back share one phase (0 = the left foot lands, 0.5 = the right one) – HeroAnimator mixes them by it and moves it on
by the distance covered: STRIDE metres a cycle."""
import hashlib
import json
import math
import os

import numpy as np

from creatures_rig import A, I3, Pose, Rig, key, quat, rot

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "assets", "source_models", "hero")
FPS = 30
TAU = math.tau
Y = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # to glTF: y up, +z forward
STRIDE = {"walk": 1.5, "run": 3.3, "run_back": 2.1}  # as in hero_animator.gd


def loop(t, *keys):
    """Round curve through (time, value) pairs that repeats after 1 (cubic, no corners)."""
    ts = [k[0] for k in keys]
    vs = [np.asarray(k[1], float) for k in keys]
    n = len(keys)
    t = (t - ts[0]) % 1.0 + ts[0]
    i = max(j for j in range(n) if ts[j] <= t + 1e-9)
    T = lambda j: ts[j % n] + (j // n)  # noqa: E731
    V = lambda j: vs[j % n]  # noqa: E731
    slope = lambda j: (V(j + 1) - V(j - 1)) / (T(j + 1) - T(j - 1))  # noqa: E731
    h = T(i + 1) - T(i)
    u = (t - T(i)) / h
    return (2 * u**3 - 3 * u**2 + 1) * V(i) + (u**3 - 2 * u**2 + u) * h * slope(i) + (3 * u**2 - 2 * u**3) * V(i + 1) + (u**3 - u**2) * h * slope(i + 1)


def cos(t, at=0.0):
    """A wave a cycle, highest at `at`."""
    return math.cos(TAU * (t - at))


# ---------------------------------------------------------------- feet

ANKLE, BALL, HEEL = 0.07, 0.13, 0.06


def ankle_height(pitch):
    """How high the ankle is when the toes (pitch > 0) or the heel (< 0) touch the ground."""
    a = math.radians(abs(pitch))
    return ANKLE * math.cos(a) + (BALL if pitch > 0 else HEEL) * math.sin(a)


def feet(p, off=None, out=0.0):
    """off: side -> ((x, y, height of the ankle or None = standing), pitch). Where the ankles are, in metres from the rest."""
    for s, sx in (("L", 1), ("R", -1)):
        o, pitch = (off or {}).get(s, ((0, 0, None), 0.0))
        rest = p.rig.head["foot." + s]
        z = ankle_height(pitch) if o[2] is None else o[2]
        p.reach("thigh." + s, "shin." + s, "foot." + s, A(rest[0] + o[0] + sx * out, rest[1] + o[1], z), rot(x=pitch, z=sx * 6))


def stride(p, t, length, duty, front, swing, roll_off, narrow):
    """A cycle of both feet: on the ground (a share `duty` of it) they go back as fast as he goes forward."""
    travel = length * duty
    off = {}
    for s, ph, sx in (("L", 0.0, 1), ("R", 0.5, -1)):
        u = (t + ph) % 1.0
        keys = []
        for q in (0.0, 0.25, 0.5, 0.75, 1.0):  # the stance
            pitch = float(key(q, *roll_off))
            keys.append((q * duty, (-front + travel * q, ankle_height(pitch), pitch)))
        keys += [(duty + (1 - duty) * v, (y, z, pitch)) for v, y, z, pitch in swing]
        y, z, pitch = loop(u, *keys)
        off[s] = ((-sx * narrow, y, max(z, ankle_height(pitch))), float(pitch))
    feet(p, off)


# ---------------------------------------------------------------- going

def arms(p, t, swing, elbow, bend, out, cross, carry=0.8):
    """Each arm against its own leg; the right one carries something and swings less."""
    for s, sx, ph, k in (("L", 1, 0.0, 1.0), ("R", -1, 0.5, carry)):
        a = cos(t, 0.95 + ph) * k  # 1 = all the way back (its leg lands in front)
        p.R["upper_arm." + s] = rot(z=-sx * cross * max(0.0, -a)) @ rot(y=-sx * out) @ rot(x=swing * a - 4)
        p.R["forearm." + s] = rot(x=-elbow + bend * a, z=-sx * 8)
        p.turn("shoulder." + s, z=sx * 5 * a)
        p.turn("hand." + s, x=-6 * a)


def walk(p, t):
    p.shift("hips", (0.012 * cos(t, 0.3), 0, -0.028 - 0.016 * cos(2 * t, 0.16)))
    p.turn("hips", x=1.5, y=2.5 * cos(t, 0.28), z=-6 * cos(t))
    p.turn("spine", x=2.5, y=-1.5 * cos(t, 0.28), z=5 * cos(t))
    p.turn("chest", x=1.5, z=6 * cos(t, 0.02))
    p.turn("neck", z=-2 * cos(t))
    p.turn("head", x=-4 + 1.0 * cos(2 * t, 0.2), z=-3 * cos(t))
    arms(p, t, 22, 22, 9, 9, 6)
    stride(p, t, STRIDE["walk"], 0.62, 0.44, [(0.3, 0.36, 0.2, 38), (0.6, 0.0, 0.155, 8), (0.86, -0.42, 0.13, -20)],
           [(0, -16), (0.2, 0), (0.6, 0), (1, 30)], 0.025)


def run(p, t):
    p.shift("hips", (0.012 * cos(t, 0.14), -0.02, -0.062 - 0.036 * cos(2 * t, 0.125)))
    p.turn("hips", x=8, y=3.5 * cos(t, 0.14), z=-10 * cos(t, 0.97))
    p.turn("spine", x=6 + 1.5 * cos(2 * t, 0.16), y=-2.5 * cos(t, 0.14), z=10 * cos(t, 0.97))
    p.turn("chest", x=5 + 1.5 * cos(2 * t, 0.2), z=12 * cos(t, 0.98))
    p.turn("neck", x=-5, z=-5 * cos(t, 0.98))
    p.turn("head", x=-9 + 2 * cos(2 * t, 0.22), z=-6 * cos(t, 0.98))
    arms(p, t, 42, 84, 12, 13, 20)
    stride(p, t, STRIDE["run"], 0.28, 0.34, [(0.2, 0.66, 0.42, 72), (0.42, 0.3, 0.52, 62), (0.64, -0.16, 0.36, 22), (0.86, -0.46, 0.2, -10)],
           [(0, -10), (0.22, 0), (0.5, 4), (1, 46)], 0.05)


def run_back(p, t):
    """Backwards on his toes, eyes ahead: the cycle of the feet goes the other way round."""
    p.shift("hips", (0.012 * cos(t, 0.2), 0.03, -0.085 - 0.022 * cos(2 * t, 0.18)))
    p.turn("hips", x=4, y=3 * cos(t, 0.2), z=8 * cos(t))
    p.turn("spine", x=6, z=-7 * cos(t))
    p.turn("chest", x=3, z=-7 * cos(t))
    p.turn("head", x=-9, z=5 * cos(t))
    for s, sx, ph in (("L", 1, 0.0), ("R", -1, 0.5)):
        a = cos(t, ph)
        p.R["upper_arm." + s] = rot(y=-sx * 17) @ rot(x=-20 * a - 6)
        p.R["forearm." + s] = rot(x=-62 - 8 * a, z=-sx * 8)
    travel, duty = STRIDE["run_back"] * 0.42, 0.42
    off = {}
    for s, ph, sx in (("L", 0.0, 1), ("R", 0.5, -1)):
        keys = []
        for q in (0.0, 0.33, 0.66, 1.0):
            pitch = float(key(q, (0, 30), (0.5, 6), (1, 4)))
            keys.append((q * duty, (0.5 - travel * q, ankle_height(pitch), pitch)))
        keys += [(duty + (1 - duty) * v, k) for v, k in ((0.35, (-0.2, 0.24, 14)), (0.65, (0.18, 0.26, 30)), (0.88, (0.5, 0.19, 38)))]
        y, z, pitch = loop((t + ph) % 1.0, *keys)
        off[s] = ((sx * 0.015, y, max(z, ankle_height(pitch))), float(pitch))
    feet(p, off)


# ---------------------------------------------------------------- the dodge roll

# What can touch the ground: bone, where on the standing body, how thick.
BODY = [("head", (0, 0.0, 1.74), 0.1), ("head", (0, 0.06, 1.66), 0.07), ("neck", (0, 0.06, 1.53), 0.05), ("chest", (0, 0.1, 1.38), 0.05), ("chest", (0, 0.11, 1.27), 0.04),
        ("spine", (0, 0.1, 1.12), 0.04), ("hips", (0, 0.11, 0.95), 0.05)]
for _s, _x in (("L", 1), ("R", -1)):
    BODY += [("upper_arm." + _s, (_x * 0.2, 0.03, 1.43), 0.07), ("forearm." + _s, (_x * 0.235, 0, 1.15), 0.05), ("hand." + _s, (_x * 0.26, -0.05, 0.78), 0.03),
             ("shin." + _s, (_x * 0.105, -0.03, 0.53), 0.055), ("foot." + _s, (_x * 0.112, -0.17, 0.03), 0.025), ("foot." + _s, (_x * 0.108, 0.07, 0.03), 0.03)]


def lowest(p):
    G = p.globals()
    return min((G[b][1] + G[b][0] @ (A(*q) - p.rig.head[b]))[2] - r for b, q, r in BODY)


def roll(p, t):
    """Dives, goes straight over his back in a ball and comes up running; the trunk stays in the line of the roll."""
    turn = float(key(t, (0, 4), (0.16, 42))) if t < 0.16 else 42 + float(np.interp(t, (0.16, 0.34, 0.52, 0.68, 0.82, 1), (0, 103, 193, 268, 307, 322)))
    ball = float(key(t, (0, 0.12), (0.22, 0.9), (0.34, 1), (0.6, 1), (0.86, 0.42), (1, 0.1)))
    dive = float(key(t, (0, 0.1), (0.15, 1), (0.36, 0)))
    p.R["root"] = rot(x=turn)
    p.turn("spine", x=8 + 28 * ball)
    p.turn("chest", x=6 + 30 * ball)
    p.turn("neck", x=24 * ball)
    p.turn("head", x=-4 + 30 * ball)
    rise = float(key(t, (0.66, 0), (0.88, 1)))
    for s, sx in (("L", 1), ("R", -1)):
        first = 1 if s == "R" else 0  # the right leg lands first and pushes
        p.R["upper_arm." + s] = rot(y=-sx * (10 + 10 * dive)) @ rot(x=-10 - 46 * ball - 78 * dive + 22 * rise * sx)
        p.R["forearm." + s] = rot(x=-40 - 58 * ball + 66 * dive, z=-sx * 16 * ball)
        p.turn("thigh." + s, x=-14 - (112 - 8 * first) * ball - (0 if first else 16 * rise) + 22 * dive, y=-sx * 9 * ball)
        p.turn("shin." + s, x=22 + (104 - 14 * first) * ball + (0 if first else 10) * rise - 14 * dive)
        p.turn("foot." + s, x=26 * ball * (1 - rise) + 20 * dive)
    G = p.globals()
    mid = 0.6 * G["hips"][1] + 0.4 * G["chest"][1]
    p.T["root"] = A(-mid[0], -mid[1] * 0.9 - 0.05, 0)
    p.T["root"] = p.T["root"] + A(0, 0, -lowest(p))


# ---------------------------------------------------------------- hands at work

def keyed(t, marks, names):
    """Poses by name at times, the way between them smooth: marks = [(t, {name: value})]; missing = 0."""
    return {n: float(key(t, *[(m[0], m[1].get(n, 0.0)) for m in marks])) for n in names}


def blow(p, t, v, hand=True):
    """The common part of attacks: hips and back wind up and unwind, the legs give with it."""
    p.shift("hips", (0, -0.13 * v["step"], -0.02 - 0.07 * abs(v["step"])))
    p.turn("hips", x=4 * v["step"], z=v["twist"] * 0.35)
    p.turn("spine", x=v["bend"] * 0.5, z=v["twist"] * 0.35)
    p.turn("chest", x=v["bend"] * 0.5, z=v["twist"] * 0.5)
    p.turn("neck", z=-v["twist"] * 0.4)
    p.turn("head", x=-v["bend"] * 0.7, z=-v["twist"] * 0.55)
    p.R["upper_arm.L"] = rot(y=-12 - v["out_l"]) @ rot(x=v["arm_l"] - 4)
    p.R["forearm.L"] = rot(x=-34 - v["elbow_l"])
    f = v["step"]
    feet(p, {"L": ((0.02, -0.12 - 0.2 * max(f, 0), None), 0.0), "R": ((-0.02, 0.1 + 0.12 * max(f, 0), None), 4 + 22 * max(f, 0))}, 0.02)


NAMES = ("ax", "ay", "elbow", "wrist", "twist", "bend", "step", "arm_l", "out_l", "elbow_l")


def slash(p, t):
    """Forehand: drawn back over the right shoulder, across and down to the left."""
    v = keyed(t, [(0, dict(ax=-20, ay=14, elbow=-40, elbow_l=6)), (0.34, dict(ax=-104, ay=62, elbow=-84, wrist=-24, twist=-40, bend=-7, step=-0.25, arm_l=-34, out_l=8, elbow_l=20)),
                  (0.5, dict(ax=-76, ay=-18, elbow=-8, wrist=64, twist=36, bend=15, step=1, arm_l=24, out_l=10)),
                  (0.64, dict(ax=-58, ay=-46, elbow=-26, wrist=74, twist=48, bend=15, step=1, arm_l=30, out_l=12, elbow_l=14)), (1, dict(ax=-20, ay=14, elbow=-40, elbow_l=6))], NAMES)
    blow(p, t, v)
    p.R["upper_arm.R"] = rot(x=v["ax"]) @ rot(y=v["ay"])
    p.R["forearm.R"] = rot(x=v["elbow"])
    p.R["hand.R"] = rot(x=v["wrist"])


def slash_back(p, t):
    """Backhand, from where the forehand ended: across and up to the right."""
    v = keyed(t, [(0, dict(ax=-52, ay=-34, elbow=-34, twist=26, bend=8, step=0.3, elbow_l=8)), (0.32, dict(ax=-66, ay=-62, elbow=-74, wrist=-18, twist=52, bend=6, step=0.1, arm_l=18, out_l=6, elbow_l=34)),
                  (0.5, dict(ax=-84, ay=26, elbow=-10, wrist=62, twist=-22, bend=10, step=1, arm_l=-18, out_l=20)),
                  (0.64, dict(ax=-78, ay=66, elbow=-16, wrist=58, twist=-40, bend=4, step=0.9, arm_l=-30, out_l=26, elbow_l=10)), (1, dict(ax=-20, ay=14, elbow=-40, elbow_l=6))], NAMES)
    blow(p, t, v)
    p.R["upper_arm.R"] = rot(x=v["ax"]) @ rot(y=v["ay"])
    p.R["forearm.R"] = rot(x=v["elbow"])
    p.R["hand.R"] = rot(x=v["wrist"])


def zap(p, t):
    """The wand is drawn back beside the head, gathers, and is thrust at the target; the arm kicks up as the bolt leaves (0.45)."""
    v = keyed(t, [(0, dict(ax=-46, ay=10, elbow=-62, wrist=30, elbow_l=20)), (0.28, dict(ax=-72, ay=34, elbow=-112, wrist=12, twist=-26, bend=-5, step=-0.3, arm_l=-58, out_l=4, elbow_l=2)),
                  (0.45, dict(ax=-90, ay=-4, elbow=-3, wrist=82, twist=18, bend=11, step=0.9, arm_l=26, out_l=16, elbow_l=30)),
                  (0.56, dict(ax=-104, ay=0, elbow=-22, wrist=66, twist=10, bend=3, step=0.7, arm_l=20, out_l=14, elbow_l=26)),
                  (0.74, dict(ax=-84, ay=2, elbow=-22, wrist=70, twist=8, bend=4, step=0.4, arm_l=8, out_l=10, elbow_l=24)), (1, dict(ax=-46, ay=10, elbow=-62, wrist=30, elbow_l=20))], NAMES)
    blow(p, t, v)
    p.R["upper_arm.R"] = rot(x=v["ax"]) @ rot(y=v["ay"])
    p.R["forearm.R"] = rot(x=v["elbow"])
    p.R["hand.R"] = rot(x=v["wrist"])


def shoot(p, t):
    """Side on to the target: the left arm goes out with the bow, the right hand draws to the cheek and lets go (0.6)."""
    v = keyed(t, [(0, dict(twist=-6, al=-26, zl=8, el=-30, ax=-30, ay=6, elbow=-60)),
                  (0.2, dict(twist=-24, bend=2, step=0.25, al=-80, zl=26, el=-10, ax=-76, ay=-30, elbow=-58)),
                  (0.5, dict(twist=-40, bend=-3, step=0.35, al=-92, zl=46, el=-3, ax=-80, ay=36, elbow=-136, wrist=-8)),
                  (0.6, dict(twist=-42, bend=-4, step=0.35, al=-92, zl=48, el=-2, ax=-80, ay=40, elbow=-140, wrist=-8)),
                  (0.66, dict(twist=-44, bend=-5, step=0.3, al=-89, zl=48, el=-4, ax=-84, ay=58, elbow=-120, wrist=14)),
                  (0.8, dict(twist=-36, bend=-2, step=0.2, al=-74, zl=38, el=-14, ax=-66, ay=40, elbow=-96, wrist=10)),
                  (1, dict(twist=-6, al=-26, zl=8, el=-30, ax=-30, ay=6, elbow=-60))], ("twist", "bend", "step", "al", "zl", "el", "ax", "ay", "elbow", "wrist"))
    blow(p, t, dict(v, arm_l=0, out_l=0, elbow_l=0))
    p.R["upper_arm.L"] = rot(z=v["zl"]) @ rot(x=v["al"])
    p.R["forearm.L"] = rot(x=v["el"])
    p.R["upper_arm.R"] = rot(x=v["ax"]) @ rot(y=v["ay"])
    p.R["forearm.R"] = rot(x=v["elbow"])
    p.R["hand.R"] = rot(x=v["wrist"])


def pick(p, t):
    """Down on one knee almost, the left hand to the ground and back."""
    d = float(key(t, (0, 0), (0.42, 1), (0.58, 1), (1, 0)))
    p.shift("hips", (0, 0.1 * d, -0.4 * d))
    p.turn("hips", x=26 * d, z=-12 * d)
    p.turn("spine", x=18 * d)
    p.turn("chest", x=16 * d, z=-8 * d)
    p.turn("neck", x=-4 * d)
    p.turn("head", x=-10 * d, z=8 * d)
    p.R["upper_arm.L"] = rot(y=-8) @ rot(x=-58 * d)
    p.R["forearm.L"] = rot(x=-12 - 8 * d)
    p.R["upper_arm.R"] = rot(y=12 + 12 * d) @ rot(x=14 * d)
    p.R["forearm.R"] = rot(x=-16 - 46 * d)
    feet(p, {"L": ((0.02, -0.16 * d - 0.03, None), 0.0), "R": ((-0.03, 0.22 * d + 0.03, None), 44 * d)})


CLIPS = {"walk": (1.0, walk), "run": (0.66, run), "run_back": (0.6, run_back), "roll": (0.64, roll), "slash": (0.5, slash), "slash_back": (0.5, slash_back), "zap": (0.6, zap), "shoot": (0.8, shoot), "pick": (0.55, pick)}


# ---------------------------------------------------------------- into the file

def turned(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def main():
    path = os.path.join(OUT, "wanderer.gltf")
    g = json.load(open(path))
    was = g["asset"].get("extras", {}).get("moves")
    if was:  # take the last run's clips out again
        g["accessors"], g["bufferViews"], g["buffers"] = g["accessors"][:was["accessors"]], g["bufferViews"][:was["views"]], g["buffers"][:1]
    g["animations"] = [a for a in g["animations"] if a["name"] not in CLIPS]
    marks = {"accessors": len(g["accessors"]), "views": len(g["bufferViews"])}
    node = {n["name"]: i for i, n in enumerate(g["nodes"])}
    joints = g["skins"][0]["joints"]
    parent = {c: i for i in joints for c in g["nodes"][i].get("children", ())}
    rest = {}

    def place(i):
        if i not in rest:
            R, o = place(parent[i]) if i in parent else (I3, np.zeros(3))
            n = g["nodes"][i]
            rest[i] = (R @ turned(n.get("rotation", (0, 0, 0, 1))), o + R @ np.array(n.get("translation", (0, 0, 0)), float))
        return rest[i]
    r = Rig()
    todo = list(joints)
    while todo:  # parents first
        i = todo.pop(0)
        if i in parent and g["nodes"][parent[i]]["name"] not in r.names:
            todo.append(i)
            continue
        h = Y.T @ place(i)[1]
        r.bone(g["nodes"][i]["name"], g["nodes"][parent[i]]["name"] if i in parent else "root", h, h + A(0, 0, 0.01), 0.0)
    blob = bytearray()

    def add(a, kind, bounds=False):
        v = {"buffer": 1, "byteOffset": len(blob), "byteLength": a.nbytes}
        g["bufferViews"].append(v)
        x = {"bufferView": len(g["bufferViews"]) - 1, "componentType": 5126, "count": len(a), "type": kind}
        if bounds:
            x["min"], x["max"] = [float(a.min())], [float(a.max())]
        g["accessors"].append(x)
        blob.extend(a.tobytes())
        return len(g["accessors"]) - 1
    for name, (length, fn) in CLIPS.items():
        count = round(length * FPS * (2 if name in ("roll", "slash", "slash_back", "zap", "shoot") else 1.5)) + 1
        Q, T = {n: [] for n in r.names[1:]}, []
        for f in range(count):
            p = Pose(r)
            fn(p, f / (count - 1))
            G = p.globals()
            for n in r.names[1:]:
                q = r.parent[n]
                turn = G[n][0] if q == "root" else G[q][0].T @ G[n][0]
                up = I3 if q == "root" else rest[node[q]][0]
                k = quat(up.T @ Y @ turn @ Y.T @ rest[node[n]][0])
                Q[n].append(-k if Q[n] and k @ Q[n][-1] < 0 else k)
            T.append(Y @ G["hips"][1])
        tt = add(np.linspace(0, length, count, dtype=np.float32), "SCALAR", True)
        an = {"name": name, "samplers": [], "channels": []}
        for n, what, vals, kind in [(n, "rotation", Q[n], "VEC4") for n in Q] + [("hips", "translation", T, "VEC3")]:
            an["samplers"].append({"input": tt, "output": add(np.array(vals, np.float32), kind), "interpolation": "LINEAR"})
            an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": node[n], "path": what}})
        g["animations"].append(an)
    g["buffers"].append({"uri": "wanderer_moves.bin", "byteLength": len(blob)})
    open(os.path.join(OUT, "wanderer_moves.bin"), "wb").write(bytes(blob))
    marks["hash"] = hashlib.md5(bytes(blob)).hexdigest()  # Godot looks only at this file to see a change
    g["asset"].setdefault("extras", {})["moves"] = marks
    json.dump(g, open(path, "w"), separators=(",", ":"))
    print("HERO MOVES: %s, %d kB" % (", ".join(CLIPS), len(blob) // 1024))


if __name__ == "__main__":
    main()
