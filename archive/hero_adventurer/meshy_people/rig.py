"""The light model -> arms down, a skeleton of its own size, weights, the thing in the left hand, clips -> out/npc_<id>.gltf + check pictures. -- id /work [/out]"""
import bpy, numpy as np, sys, os, math, time
from mathutils import Vector, Matrix
A = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(A + "/../../.."); sys.path[:0] = [A, R + "/tools/blender"]; sys.dont_write_bytecode = True
arg = sys.argv[sys.argv.index("--") + 1:]; id, W = arg[:2]; OUT = arg[2] if len(arg) > 2 else W + "/out"; os.makedirs(OUT, exist_ok=True)
import joints, hero as H, hero_body as HB, hero_sculpt as HS, npcs as N
J = joints.P[id]; t0 = time.time(); say = lambda *a: print("##", id, *a, "%.0fs" % (time.time() - t0), flush=True)
V = lambda *a: np.array(a, float); nr = lambda v: v / np.linalg.norm(v); ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
bpy.ops.wm.open_mainfile(filepath=W + "/light.blend"); sc = bpy.context.scene; sc.render.fps = H.FPS
ob = bpy.data.objects["Body"]; me = ob.data; n = len(me.vertices); P = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype(float); x, y, z = P.T; ax = abs(x)
E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); deg = np.bincount(E.ravel(), minlength=n)
def soft(w, k):
    for _ in range(k): w = .5 * w + .5 * (np.bincount(E[:, 0], w[E[:, 1]], n) + np.bincount(E[:, 1], w[E[:, 0]], n)) / np.maximum(deg, 1)
    return w
gown = J.get("gown")
# --- joints in space: the depth is the middle of the limb there
def depth(q, r=.035, side=True):
    k = (np.hypot((ax if side else x) - q[0], z - q[1]) < r); return float((np.percentile(y[k], 3) + np.percentile(y[k], 97)) / 2) if k.sum() > 5 else 0.
M = {k: V(J[k][0], depth(J[k]), J[k][1]) for k in ("sh", "el", "wr", "kn")}
k = (z < -.90) & (ax > .02); y0, y1 = np.percentile(y[k], 1), np.percentile(y[k], 99); ay = y1 - .27 * (y1 - y0)
hy = depth((0, J["hip"][1]), .06, False) * .5; M["hip"] = V(J["hip"][0], hy, J["hip"][1]); M["ank"] = V(J["ank"][0], ay, J["ank"][1]); M["knee"] = V(J["knee"][0], (hy + ay) / 2 - .012, J["knee"][1])
M["sh"][1] = .5 * M["sh"][1] + .5 * depth((0, J["sh"][1]), .06, False)
hz, nb, ch = J["hip"][1], J["nb"], J["chin"]; neck = V(0, depth((0, nb), .05, False), nb); pivot = V(0, neck[1] + .005, ch + .03)
Zt = [hz, hz + .216 * (nb - hz), hz + .588 * (nb - hz), nb]
# --- weights: arms and legs by heat through the body, the trunk by height
def rig(Q, bones):
    d = bpy.data.armatures.new("r"); o = bpy.data.objects.new("r", d); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT")
    for nm, h, t in bones: b = d.edit_bones.new(nm); b.head, b.tail = Vector(h) * 10, Vector(t) * 10
    bpy.ops.object.mode_set(mode="OBJECT"); return o
mir = lambda v, s: V(v[0] * s, v[1], v[2]); toe = V(M["ank"][0] * 1.05, y0 + .05, -.92); tipv = M["kn"] + (M["kn"] - M["wr"]) * .5
bones = [("trunk", (0, hy, Zt[0]), (0, hy, Zt[2])), ("top", (0, hy, Zt[2]), tuple(neck)), ("head", tuple(neck), (0, neck[1], ch + .2))]
for s, c in ((1, "L"), (-1, "R")):
    bones += [(f"upper_arm.{c}", mir(M["sh"], s), mir(M["el"], s)), (f"forearm.{c}", mir(M["el"], s), mir(M["wr"], s)), (f"hand.{c}", mir(M["wr"], s), mir(tipv, s)), (f"shoulder.{c}", (s * .04, M["sh"][1], M["sh"][2] + .02), tuple(mir(M["sh"], s) * V(.93, 1, 1) + V(0, 0, .01)))]
    bones += [(f"thigh.{c}", mir(M["hip"], s), mir(M["knee"], s)), (f"shin.{c}", mir(M["knee"], s), mir(M["ank"], s)), (f"foot.{c}", mir(M["ank"], s), mir(toe, s))]
ob.vertex_groups.clear(); me.vertices.foreach_set("co", (P * 10).astype(np.float32).ravel()); me.update(); tmp = rig(P, [(a, tuple(b), tuple(c)) for a, b, c in bones])
bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); tmp.select_set(True); bpy.context.view_layer.objects.active = tmp; bpy.ops.object.parent_set(type="ARMATURE_AUTO")
gi = {g.index: g.name for g in ob.vertex_groups}; raw = {b[0]: np.zeros(n) for b in bones}
for v in me.vertices:
    for g in v.groups: raw[gi[g.group]][v.index] = g.weight
ob.parent = None; ob.matrix_world = Matrix(); ob.modifiers.clear(); bpy.data.objects.remove(tmp); tot = sum(raw.values()); bad = tot < 1e-4; say("heat; without weight:", int(bad.sum()), "of", n)
for k in raw: raw[k] = np.where(bad, 0, raw[k] / np.maximum(tot, 1e-6))
if bad.sum() > n * .5:  # no heat for this mesh: by distance
    d = []; seg = [(V(*b[1]), V(*b[2])) for b in bones]
    for a, b in seg: t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None]; d.append(1 / (np.linalg.norm(P - a - t * (b - a), axis=1) ** 4 + 1e-9))
    for b, w in zip(bones, d): raw[b[0]] = w / sum(d)
for it in range(40):  # islands the heat missed take it from beside them
    if not bad.any(): break
    c = np.bincount(E[:, 0], ~bad[E[:, 1]], n) + np.bincount(E[:, 1], ~bad[E[:, 0]], n); new = bad & (c > 0)
    for k in raw: a = np.where(bad, 0, raw[k]); q = np.bincount(E[:, 0], a[E[:, 1]], n) + np.bincount(E[:, 1], a[E[:, 0]], n); raw[k][new] = q[new] / c[new]
    bad &= ~new
legs_ = [f"{b}.{s}" for s in "LR" for b in ("thigh", "shin", "foot")]; arms_ = [f"{b}.{s}" for s in "LR" for b in ("upper_arm", "forearm", "hand")]
G = {k: raw[k].copy() for k in arms_}; arm = sum(G.values()); cut = ss(.06, .30, arm); cut = np.where(ax < J["sh"][0] * .55, 0, cut); cut = cut * np.where(z < J["el"][1] + .17, ss(J["sheet"] - .01, J["sheet"] + .01, ax), 1) if "sheet" in J else cut; G = {k: np.where(arm > 1e-4, v / np.maximum(arm, 1e-4), 0) * cut for k, v in G.items()}; arm = cut; body = 1 - arm
hd = ss(nb, ch + .015, z); front = y < neck[1] - .03
if "beard" in J: hd = np.maximum(hd, ss(J["beard"] - .03, J["beard"] + .03, z) * front * (ax < .11))
hd = soft(hd, 3); low = body * (1 - hd)
shoebox = (ax > .005) & (ax < M['ank'][0] + .13) & (y > y0 - .04) & (y < y1 + .01)
if gown:
    left = ss(-.05, .05, x); k = ss(hz, J["knee"][1] - .1, z) * .55; shoe = ss(gown - .002, gown - .016, z) * shoebox if id != "mother_elm" else 0 * z
    lw = {"thigh.L": k * left * (1 - shoe), "thigh.R": k * (1 - left) * (1 - shoe)}; kn = ss(J["knee"][1] + .04, J["knee"][1] - .04, z); ft = ss(J["ank"][1] + .02, J["ank"][1] - .03, z)
    for s, q in (("L", x > 0), ("R", x < 0)): lw["shin." + s] = shoe * q * kn * (1 - ft); lw["foot." + s] = shoe * q * ft
else: lw = {k: raw[k] * ss(hz + .05, hz - .06, z) for k in legs_}
ls = sum(lw.values()); ls = np.clip(ls, 0, 1); a, b = ss(Zt[1] - .06, Zt[1] + .06, z), ss(Zt[2] - .07, Zt[2] + .07, z)
for k, v in lw.items(): G[k] = low * v
r = low * (1 - ls); G["hips"] = r * (1 - a); G["spine"] = r * a * (1 - b); G["chest"] = r * a * b; nk = ss(0, .5, hd) * (1 - ss(.5, 1, hd)) * .6; G["neck"] = body * hd * nk; G["head"] = body * hd * (1 - nk)
names = list(G); Wt = np.stack([soft(G[q], 3) for q in names], 1)
if gown:  # the hem never follows a shoe
    off = (z > gown - .002) | ~shoebox
    for i, q in enumerate(names):
        if q[:4] in ("shin", "foot"): Wt[off, i] = 0
    lost = Wt.sum(1) < .05; Wt[lost, names.index("hips")] = 1
Wt[Wt < .008] = 0; Wt /= Wt.sum(1, keepdims=True)
# --- arms down beside the body, legs a little closer
K = J["tall"] * .875 / (ch + .952 + (J.get("legs", 1) - 1) * (hz - J["ank"][1])) if id != "tansy" else J["tall"] * .83 / (ch + .952)
def rot(a, b):
    a, b = nr(a), nr(b); v = np.cross(a, b); c = a @ b; X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + X + X @ X / (1 + c)
def chain(pts, dirs, st):  # joints and matrices of a limb laid along other directions
    o = [K * pts[0]]; T = []
    for i, d in enumerate(dirs):
        v = pts[i + 1] - pts[i]; u = nr(v); T.append((rot(v, d) @ (K * (np.eye(3) + (st - 1) * np.outer(u, u))), pts[i], o[-1])); o.append(o[-1] + nr(d) * np.linalg.norm(v) * K * st)
    return T, o
B3 = ("upper_arm", "forearm", "hand")
def arms_at(deg):
    q = math.radians(deg); up = V(math.sin(q), .03, -math.cos(q)); f = V(math.sin(q * .75), -.13, -math.cos(q * .75)); h = V(math.sin(q * .45), -.13, -math.cos(q * .45)); return chain([M["sh"], M["el"], M["wr"], M["kn"]], [up, f, h], 1)
Wd = {q: Wt[:, i] for i, q in enumerate(names)}; Pm = P.copy(); Pm[:, 0] = ax
def laid(T, bs): return sum((Wd[b + ".L"] + Wd[b + ".R"])[:, None] * ((Pm - c) @ Am.T + o) for b, (Am, c, o) in zip(bs, T))
aw = arm > .97; lowarm = aw & ((Wd["hand.L"] + Wd["hand.R"]) > .3); trunk = (arm < .03) & (z < J["el"][1] + .1)
cell = lambda q: (np.round(q[:, 1] / .03).astype(int) + 40) * 200 + np.round(q[:, 2] / .03).astype(int) + 60
bq = K * Pm[trunk]; lim = np.zeros(20000); np.maximum.at(lim, cell(bq), bq[:, 0])
for deg_ in range(4, 40):
    T, o = arms_at(deg_); q = laid(T, B3)[lowarm]; gap = (q[:, 0] - lim[cell(q)]); gap = np.percentile(gap, 4)
    if gap > .004: break
say("arms %d degrees off, gap %.3f" % (deg_, gap)); TA, oa = T, o
st = J.get("legs", 1.); q = 1. if gown else .62; d1, d2 = M["knee"] - M["hip"], M["ank"] - M["knee"]; TL, ol = chain([M["hip"], M["knee"], M["ank"]], [d1 * V(q, 1, 1), d2 * V(q, 1, 1)], st); TL.append((K * J.get("foot", 1.) * np.eye(3), M["ank"], ol[-1]))
TT = dict(zip(B3, TA)); TT.update(zip(("thigh", "shin", "foot"), TL)); tr = (K * np.eye(3), V(0, 0, 0), V(0, 0, 0)); TT["head"] = (K * J.get("skull", 1.) * np.eye(3), pivot, K * pivot)
if gown: TT["thigh"] = tr
Q = np.zeros((n, 3))
for i, nm in enumerate(names):
    Am, c, o = TT.get(nm.split(".")[0], tr); Q += Wt[:, i:i + 1] * ((Pm - c) @ Am.T + o)
fl = np.percentile(Q[:, 2], .02); up = V(0, 0, -fl); Q += up; oa = [v + up for v in oa]; ol = [v + up for v in ol]
# --- the left hand closes round what it holds
hold = J.get("hold"); kn3, wr3 = oa[3], oa[2]; u = nr(kn3 - wr3); mine = (x > 0) & ((Wd['hand.L'] + Wd['forearm.L']) > .9); reach = np.percentile(((Q - wr3) @ u)[mine], 99.7); kn3 = wr3 + u * .50 * reach; isL = (x > 0) & (arm > .5); d = (Q - kn3) @ u; far = isL & ((Q - wr3) @ u > .01) & (np.linalg.norm(Q - kn3, axis=1) < .2)
palm = nr(np.cross(u, V(0, 1, 0))); palm = palm * np.sign(-palm[0]); fwd = nr(np.cross(palm, u)); fwd = fwd * np.sign(-fwd[1])
side_ = (Q - kn3) @ fwd; flen = np.percentile(d[far], 99.5); thumb = far & (side_ > np.percentile(side_[far & (d > .012)], 60) + .022) & (d < flen * .45)
ax_ = np.cross(u, palm)  # turning round it brings the fingers to the palm
def turn(Q, c, axis, ang):
    d = Q - c; co, si = np.cos(ang)[:, None], np.sin(ang)[:, None]; return c + d * co + np.cross(axis, d) * si + axis * (d @ axis)[:, None] * (1 - co)
if hold:
    fin = far & ~thumb; base = kn3 - palm * .0; wf = soft(fin.astype(float), 1)
    for f_, dg in ((.68, 46), (.38, 84), (.02, 66)):
        w = ss(f_ * flen - .010, f_ * flen + .010, d) * wf; Q = turn(Q, kn3 + u * f_ * flen + palm * .002, ax_, np.radians(dg) * w)
    w = soft(thumb.astype(float), 2); Q = turn(Q, wr3 + (kn3 - wr3) * .5 + fwd * .02, nr(ax_ * .8 - u * .5), np.radians(24) * w)
    tips = far & ~thumb & (d > flen * .5); grip = .34 * Q[tips].mean(0) + .66 * (kn3 + u * .012 + palm * .020) - palm * J.get("shift", 0); say("grip", grip.round(3), "finger %.3f" % flen, "thumb", int(thumb.sum()))
Qs = Q.copy(); Qs[:, 0] *= np.where(x > 0, 1, -1) if True else 1
me.vertices.foreach_set("co", Qs.astype(np.float32).ravel()); me.update(); ob.vertex_groups.clear()
for i, nm in enumerate(names):
    g = ob.vertex_groups.new(name=nm); w = Wt[:, i]
    for v in np.nonzero(w > 0)[0]: g.add([int(v)], float(w[v]), "REPLACE")
say("posed; tall %.2f" % Qs[:, 2].max(), "chin %.2f" % (K * ch - fl))
# --- colours: calmer shine, hollows darker, skin a little warmer
al = np.clip(np.load(W + "/map_albedo.npy").astype(np.float32), 0, 1); orm = np.load(W + "/map_orm.npy").astype(np.float32); nm_ = np.load(W + "/map_normal.npy").astype(np.float32); S4 = al.shape[0]
L = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", L); U = np.empty(len(L) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", U); U = U.reshape(-1, 2)
nl = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", nl); F = np.repeat(np.arange(len(nl)), nl); bare = ((z > nb - .08) & (ax < J.get("headw", .13))) | (arm > .8)
if id != "mother_elm":
    lum = al @ np.array([.21, .72, .07], np.float32); rb = al[..., 0] / np.maximum(al[..., 2], 1e-3); gb = al[..., 1] / np.maximum(al[..., 2], 1e-3); sk = ss(1.10, 1.35, rb) * ss(.16, .28, lum) * ss(2.9, 2.2, rb) * ss(1.5, 1.25, al[..., 0] / np.maximum(al[..., 1], 1e-3) * .7)
    reg = np.zeros((256, 256), np.float32); q = np.clip((U[bare[L]] * 256).astype(int), 0, 255); reg[q[:, 1], q[:, 0]] = 1
    for s, a_ in ((1, 0), (-1, 0), (1, 1), (-1, 1)): reg = np.maximum(reg, np.roll(reg, s, a_))
    sk = (sk * np.kron(reg, np.ones((S4 // 256, S4 // 256), np.float32)))[..., None].astype(np.float32); al = al * (1 - sk) + al * np.array(J.get("skin", (.97, .86, .74)), np.float32) * sk
if "grey" in J:  # a beard the colour of the skin
    k = (z > J["grey"][0]) & (z < J["grey"][1]) & (y < neck[1] + .02) & (ax < .10); reg = np.zeros((512, 512), np.float32); q = np.clip((U[k[L]] * 512).astype(int), 0, 511); reg[q[:, 1], q[:, 0]] = 1
    for s, a_ in ((1, 0), (-1, 0), (1, 1), (-1, 1)): reg = np.maximum(reg, np.roll(reg, s, a_))
    for _ in range(3): reg = (reg + np.roll(reg, 1, 0) + np.roll(reg, -1, 0) + np.roll(reg, 1, 1) + np.roll(reg, -1, 1)) / 5
    reg = np.kron(reg, np.ones((S4 // 512, S4 // 512), np.float32))[..., None] * .85; al = al * (1 - reg) + (al @ np.array([.3, .5, .2], np.float32))[..., None] * np.array([1.02, 1., .95], np.float32) * reg
ao = np.clip(orm[..., 0], 0, 1); al *= (1 - .45 * ss(.85, .35, ao))[..., None]; ro = np.clip(orm[..., 1] * .8 + .24, .42, 1); mt = np.clip(orm[..., 2], 0, 1); mt = np.where(mt > .4, mt * .8, 0)
srgb = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.clip(v, 1e-6, 1) ** (1 / 2.4) - .055)
def save(name, a, space):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=False); im.pixels.foreach_set(np.concatenate([np.clip(a, 0, 1), np.ones((h, w, 1), np.float32)], -1).astype(np.float32).ravel()); p = f"{W}/{name}.jpg"; im.filepath_raw = p; im.file_format = "JPEG"; im.save(quality=93); bpy.data.images.remove(im); im = bpy.data.images.load(p); im.name = name; im.colorspace_settings.name = space; return im
o2 = np.stack([.35 + .65 * ao, ro, mt], -1).reshape(S4 // 2, 2, S4 // 2, 2, 3).mean((1, 3)); I = (save(f"cr_npc_{id}_albedo", srgb(al), "sRGB"), save(f"cr_npc_{id}_orm", o2, "Non-Color"), save(f"cr_npc_{id}_normal", nm_, "Non-Color"))
m = bpy.data.materials.new("cr_npc_" + id); m.use_nodes = True; m.use_backface_culling = False; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; tx = []
for i in I: q = nt.nodes.new("ShaderNodeTexImage"); q.image = i; tx.append(q)
nt.links.new(tx[0].outputs[0], b.inputs["Base Color"]); sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tx[1].outputs[0], sp.inputs[0]); nt.links.new(sp.outputs["Green"], b.inputs["Roughness"]); nt.links.new(sp.outputs["Blue"], b.inputs["Metallic"]); nq = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tx[2].outputs[0], nq.inputs["Color"]); nt.links.new(nq.outputs[0], b.inputs["Normal"]); me.materials.clear(); me.materials.append(m)
# --- the skeleton, of their own size
zz = [K * v - fl for v in Zt]; hh = K * hy; Bn = [("hips", (0, hh, zz[0]), (0, hh, zz[1]), None), ("spine", (0, hh, zz[1]), (0, hh, zz[2]), "hips"), ("chest", (0, hh, zz[2]), tuple(K * neck + up), "spine"), ("neck", tuple(K * neck + up), tuple(K * pivot + up), "chest"), ("head", tuple(K * pivot + up), tuple(K * pivot + up + V(0, 0, .25)), "neck")]
for s, c in ((1, "L"), (-1, "R")):
    a_, l_ = [tuple(mir(v, s)) for v in oa], [tuple(mir(v, s)) for v in ol]; e_ = tuple(mir(oa[3] + (oa[3] - oa[2]) * .6, s)); t_ = (l_[2][0] * 1.03, l_[2][1] - .16, .03)
    Bn += [("shoulder." + c, (s * .03, a_[0][1], a_[0][2]), (a_[0][0] * .93, a_[0][1], a_[0][2]), "chest"), ("upper_arm." + c, a_[0], a_[1], "shoulder." + c), ("forearm." + c, a_[1], a_[2], "upper_arm." + c), ("hand." + c, a_[2], e_, "forearm." + c), ("thigh." + c, l_[0], l_[1], "hips"), ("shin." + c, l_[1], l_[2], "thigh." + c), ("foot." + c, l_[2], t_, "shin." + c)]
H.BONES = Bn; rigo = H.make_armature(); ob.parent = rigo; ob.modifiers.new("rig", "ARMATURE").object = rigo; ob.name = "Body"
# --- clips
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); N.L.d = dict(bend=J.get("bend", 0), out=0); raised = hold in ("staff", "stick", "rod", "lamp")
def held(fn, calm=1., legs=1.):
    def f(t):
        r, u_ = fn(t)
        if raised: r["upper_arm.L"] = [(c, v * .25) for c, v in r.get("upper_arm.L", [])] + [(X, -16), (Y, -5)]; r["forearm.L"] = [(X, -62)]
        elif hold: r["forearm.L"] = [(c, v * .7) for c, v in r.get("forearm.L", [])]; r["upper_arm.L"] = [(c, v * (.5 if calm < 1 else 1)) for c, v in r.get("upper_arm.L", [])]
        if legs < 1:
            for s in "LR":
                for q in ("thigh.", "shin.", "foot."): r[q + s] = [(c, v * legs) for c, v in r.get(q + s, [])]
        return r, u_
    return f
acts = {}
for nm, fn, fr, loop in (("idle", held(N.stand), 75, True), ("walk", held(HS.stance(H.walk_pose, False), .5, .58 if gown else .88), 18, True), ("talk", held(N.talk_pose), 50, True), ("wave", held(N.wave_pose), 40, False)):
    act = acts[nm] = H.make_action(rigo, nm, fn, fr, loop); rigo.animation_data.action = act
    for t_ in rigo.animation_data.nla_tracks: t_.mute = True
    HS.ground(rigo, .95 if nm == "walk" else 1.)
    if nm == "walk":  # by their own soles, not by the hero's: the lowest point of the body stands on the floor in every frame
        ob.parent = rigo; fix = []; hips = rigo.pose.bones["hips"]
        for f in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
            sc.frame_set(f); e_ = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); c = np.empty(len(e_.vertices) * 3, np.float32); e_.vertices.foreach_get("co", c); fix.append((f, hips.location.y - float(c[2::3].min())))
        for f, up_ in fix: hips.location = Vector((0, up_, 0)); hips.keyframe_insert("location", frame=f)
    rigo.animation_data.action = None
# --- the thing in the hand, as it should stand while they stand
def fetch(path, keep=None):
    b0 = set(bpy.data.objects); a0 = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=R + "/assets/source_models/" + path); new = set(bpy.data.objects) - b0; o = next(q for q in new if q.type == "MESH"); mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = Matrix()
    for q in new - {o}: bpy.data.objects.remove(q)
    if keep:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5) if False else None; bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context="VERTS"); bm.to_mesh(o.data); bm.free()
    return o
def plain(nm, col, ro_, mt_=0):
    m_ = bpy.data.materials.new(nm); m_.use_nodes = True; q = m_.node_tree.nodes["Principled BSDF"]; c_ = [((int(col[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)]; q.inputs["Base Color"].default_value = (*c_, 1); q.inputs["Roughness"].default_value = ro_; q.inputs["Metallic"].default_value = mt_; return m_
def tubes(lines, mats, k=6):  # [(points, radius or radii, material, closed)]
    VV, FF, FM = [], [], []
    for pts, rad, mi, closed in lines:
        pts = np.asarray(pts, float); m_ = len(pts); b0 = len(VV); rr = np.broadcast_to(rad, m_)
        for i in range(m_):
            t_ = nr(pts[(i + 1) % m_] - pts[i - 1] if closed else pts[min(i + 1, m_ - 1)] - pts[max(i - 1, 0)]); a_ = nr(np.cross(t_, V(.31, .17, .93) if abs(t_[2]) < .8 else V(1, .1, 0))); b_ = np.cross(t_, a_)
            for j in range(k): w_ = 2 * math.pi * j / k; VV.append(pts[i] + rr[i] * (a_ * math.cos(w_) + b_ * math.sin(w_)))
        for i in range(m_ if closed else m_ - 1):
            for j in range(k): p_, q_ = b0 + i * k, b0 + ((i + 1) % m_) * k; FF.append((p_ + j, p_ + (j + 1) % k, q_ + (j + 1) % k, q_ + j)); FM.append(mi)
        if not closed: FF += [tuple(range(b0, b0 + k))[::-1], tuple(range(b0 + (m_ - 1) * k, b0 + m_ * k))]; FM += [mi] * 2
    d_ = bpy.data.meshes.new("Prop"); d_.from_pydata([tuple(map(float, v)) for v in VV], [], FF); [d_.materials.append(q) for q in mats]; d_.polygons.foreach_set("material_index", FM); d_.polygons.foreach_set("use_smooth", [True] * len(FF)); d_.update(); o = bpy.data.objects.new("Prop", d_); sc.collection.objects.link(o); return o
def basket():  # wicker: rows woven in and out of upright rods, a rim, a bow to hold; herbs in it. The bow's top is at the origin
    L_ = []; h0, a0, b0 = -.30, .155, .11; rng = np.random.default_rng(4); nr_ = 16
    wide = lambda t: .74 + .26 * math.sin(t * 1.5)
    for r_ in range(10):
        t = r_ / 9; c_ = []
        for i in range(nr_ * 2): w_ = 2 * math.pi * i / (nr_ * 2); o_ = .0035 * math.cos(w_ * nr_ / 1 + math.pi * r_); c_.append((math.cos(w_) * (b0 * wide(t) + o_), math.sin(w_) * (a0 * wide(t) + o_), h0 + .135 * t))
        L_.append((c_, .0078, r_ % 2, True))
    for i in range(nr_): w_ = 2 * math.pi * (i + .5) / nr_; L_.append(([(math.cos(w_) * b0 * wide(t), math.sin(w_) * a0 * wide(t), h0 + .135 * t) for t in np.linspace(0, 1, 6)], .0035, 2, False))
    rim = [(math.cos(w_) * (b0 + .003 * (i % 2)), math.sin(w_) * (a0 + .003 * (i % 2)), h0 + .142) for i, w_ in enumerate(np.linspace(0, 2 * math.pi, 48, endpoint=False))]; L_.append((rim, .0105, 2, True)); L_.append(([(0, 0, h0 + .004 * (i % 2)) for i in range(2)], .01, 2, False))
    for s_ in (-.006, .006): L_.append(([(s_ + .002 * math.sin(q * 30), math.cos(q) * a0 * .98, h0 + .13 + math.sin(q) * .17) for q in np.linspace(0, math.pi, 22)], .0062, 1, False))
    for i in range(70):  # bundles of herbs
        q, r_ = rng.uniform(0, 6.28), math.sqrt(rng.uniform(0, .8)); p_ = V(math.cos(q) * b0 * r_, math.sin(q) * a0 * r_, h0 + .09); e_ = p_ + V(*rng.normal(0, .035, 2), rng.uniform(.06, .11)); m_ = (p_ + e_) / 2 + V(*rng.normal(0, .01, 3)); L_.append(([p_, m_, e_], [.006, .010, .0015], 3 + i % 3, False))
    return tubes(L_, [plain("bk_a", "#7d6240", .85), plain("bk_b", "#68502f", .85), plain("bk_c", "#5d4224", .88), plain("bk_d", "#4a5630", .9), plain("bk_e", "#5a6636", .9), plain("bk_f", "#75637a", .9)], 5)
def rod():
    t = np.linspace(0, 1, 16); pole = [(.012 * math.sin(q * 9) * (1 - q), -.30 * q ** 2.2, 2.35 * q) for q in t]; tip = V(*pole[-1]); ln = [tip, tip + V(0, -.06, -.5), V(0, -.09, 1.0), V(.012, -.03, .75)]
    wrap = [(.017 * math.cos(q), .017 * math.sin(q), .62 + q * .0022) for q in np.linspace(0, 75, 300)]
    return tubes([(pole, .016 - .0125 * t, 0, False), (wrap, .0022, 1, False), (ln, .0012, 2, False), ([ln[-1], ln[-1] + V(0, -.004, -.03), ln[-1] + V(0, -.018, -.034), ln[-1] + V(0, -.02, -.02)], .0016, 3, False)], [plain("rod_a", "#6a4d30", .8), plain("rod_b", "#9a8a64", .9), plain("rod_c", "#b9b09a", .9), plain("rod_d", "#77736b", .5, .8)], 7)
if hold:
    rigo.animation_data.action = acts["idle"]; sc.frame_set(0); bpy.context.view_layer.update(); D = rigo.pose.bones["hand.L"].matrix @ rigo.data.bones["hand.L"].matrix_local.inverted(); g = D @ Vector(grip); fall = lambda a_: Matrix.Rotation(math.radians(90 + a_), 4, "X"); S_ = Matrix.Scale; T_ = Matrix.Translation
    if hold == "hammer": o = fetch("tools/building_hammer.gltf"); w = fall(32) @ T_((0, 0, -.20))
    elif hold == "sword": o = fetch("weapons/iron_sword.gltf"); w = fall(48)
    elif hold == "wooden_sword": o = fetch("weapons/wooden_sword.gltf"); w = fall(42) @ S_(.90, 4)
    elif hold == "dagger": o = fetch("weapons/iron_dagger.gltf"); w = fall(40)
    elif hold == "bow": o = fetch("weapons/hunter_bow.gltf"); w = fall(-28)
    elif hold == "staff": o = fetch("weapons/wooden_staff.gltf"); w = T_((0, 0, .875 * .96 - g.z)) @ S_(.96, 4)
    elif hold == "stick": o = fetch("weapons/wooden_staff.gltf"); w = T_((0, 0, .875 * .78 - g.z)) @ S_(.78, 4)
    elif hold == "rod": o = rod(); w = T_((0, 0, .01 - g.z))
    elif hold == "basket": o = basket(); w = T_((0, 0, .008))
    elif hold in ("lantern", "lamp"): o = fetch("wildwood/camp_lamp_01.gltf", lambda c: c.x > .56 and c.z > 1.2); q = np.array([v.co[:] for v in o.data.vertices]); print("## lamp", q.min(0).round(3), q.max(0).round(3)); top = V(*(q.min(0) + q.max(0))[:2] / 2, q[:, 2].max()); k_ = .36 / np.ptp(q[:, 2]); w = T_((0, 0, .006)) @ S_(k_, 4) @ T_(-Vector(top))
    elif hold == "book": o = fetch("items/quest_journal.gltf"); w = T_(Vector((-.012, 0, -.095))) @ Matrix.Rotation(math.radians(90), 4, "Z") @ S_(.78, 4)
    o.data.transform(D.inverted() @ T_(g) @ w); o.data.update(); o.name = "Prop"; gp = o.vertex_groups.new(name="hand.L"); gp.add(range(len(o.data.vertices)), 1., "REPLACE"); o.parent = rigo; o.modifiers.new("rig", "ARMATURE").object = rigo; rigo.animation_data.action = None
for o in sc.objects:
    if o.type == "MESH": o.data.calc_loop_triangles(); print("##", id, o.name, len(o.data.loop_triangles))
bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=f"{OUT}/npc_{id}.gltf", export_format="GLTF_SEPARATE", export_texture_dir=f"npc_{id}_textures", export_apply=False, export_yup=True, export_animations=True, export_animation_mode="ACTIONS", export_skins=True, export_cameras=False, export_lights=False, export_extras=False); say("exported")
# --- quick pictures in one row
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.34, .38, .40, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
for r1, r2, e_, col in ((.9, -.6, 3.4, (1, .93, .8)), (1.1, 2.6, 1.5, (.7, .85, 1))): l = bpy.data.lights.new("s", "SUN"); l.energy = e_; l.color = col; o = bpy.data.objects.new("s", l); o.rotation_euler = (r1, 0, r2); sc.collection.objects.link(o)
cam = bpy.data.cameras.new("c"); cam.type = "ORTHO"; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x = 420; sc.render.resolution_y = 720; row = []
hc = K * (ch + .09) - fl; hz_ = float(D_z) if (D_z := (g.z if hold else 0)) else .8
for nm, act, fr, yaw, tgt, sl in (("front", "idle", 10, -24, (0, 0, .93), 2.05), ("back", "idle", 10, 150, (0, 0, .93), 2.05), ("walk", "walk", 4, -60, (0, 0, .93), 2.05), ("talk", "talk", 12, 20, (0, 0, .93), 2.05), ("hand", "idle", 10, 40, (tuple(g) if hold else (.28, -.05, .8)), .62), ("face", "idle", 10, -18, (0, 0, hc), .52)):
    rigo.animation_data.action = acts[act]; sc.frame_set(fr); a_ = math.radians(yaw); d = Vector((math.sin(a_), -math.cos(a_), .08)).normalized(); co.location = Vector(tgt) + d * 6; co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.ortho_scale = sl; sc.render.filepath = f"{W}/p_{nm}.png"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f"{W}/p_{nm}.png"); q = np.empty(420 * 720 * 4, np.float32); im.pixels.foreach_get(q); row.append(q.reshape(720, 420, 4))
q = np.concatenate(row, 1); im = bpy.data.images.new("row", q.shape[1], 720); im.pixels.foreach_set(q.ravel()); im.filepath_raw = f"{W}/row.png"; im.file_format = "PNG"; im.save(); say("pictures")
