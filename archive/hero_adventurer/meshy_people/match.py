"""The people brought closer to the look of the world: calmer and darker clothes, dirt from the ground up and in the hollows, less fine detail, no shine.
Shape, faces, skeleton and movements stay; only the colour and the shine pictures are written, beside the first ones. -- id /game /out"""
import bpy, numpy as np, sys
id, G, OUT = sys.argv[sys.argv.index("--") + 1:][:3]; T = f"{G}/npc_{id}_textures/cr_npc_{id}_"
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{G}/npc_{id}.gltf")
ob = next(o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.startswith("Body")); me = ob.data; n = len(me.vertices)
P = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", P); M = np.array(ob.matrix_world, np.float32); P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
me.calc_loop_triangles(); k = len(me.loop_triangles); L = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get("loops", L); V = np.empty(k * 3, np.int32); me.loop_triangles.foreach_get("vertices", V); L, V = L.reshape(-1, 3), V.reshape(-1, 3)
U = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", U); U = U.reshape(-1, 2)
names = {g.index: g.name for g in ob.vertex_groups}; W = np.zeros((n, 2), np.float32)
for v in me.vertices:
    for g in v.groups:
        if names[g.group] == "head": W[v.index, 0] += g.weight
        elif names[g.group].startswith("hand"): W[v.index, 1] += g.weight
if P[:, 2].max() < .5: raise SystemExit("not upright")
# where on the body each pixel lies: place (x, y, z), head, hand
N = 1024; D = np.concatenate([P, W], 1); m = np.zeros((N, N, 5), np.float32); c = np.zeros((N, N), np.float32); rng = np.random.default_rng(1)
for _ in range(160):
    r = rng.random((k, 2), np.float32); f = r.sum(1) > 1; r[f] = 1 - r[f]; b = np.stack([1 - r.sum(1), r[:, 0], r[:, 1]], 1); q = np.clip(((U[L] * b[..., None]).sum(1) * N).astype(int), 0, N - 1); m[q[:, 1], q[:, 0]] = (D[V] * b[..., None]).sum(1); c[q[:, 1], q[:, 0]] = 1
for _ in range(8):
    s = sum(np.roll(m * c[..., None], d, a) for d, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))); w = sum(np.roll(c, d, a) for d, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))); new = (c == 0) & (w > 0); m[new] = s[new] / w[new][:, None]; c[new] = 1
def load(p):
    im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[..., :3]
al, orm = load(T + "albedo.jpg"), load(T + "orm.jpg"); Z = al.shape[0]; up = lambda a, s: np.kron(a, np.ones((s // a.shape[0],) * 2, np.float32)) if a.ndim == 2 else np.repeat(np.repeat(a, s // a.shape[0], 0), s // a.shape[0], 1)
m, c = up(m, Z), up(c, Z); ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
R = rng.random((32, 32, 32), np.float32)
def noise(f):
    q = m[..., :3] * f + 50; i = np.floor(q).astype(np.int32); t = q - i; t = t * t * (3 - 2 * t); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for e in (0, 1): o = o + R[(i[..., 0] + a) % 32, (i[..., 1] + b) % 32, (i[..., 2] + e) % 32] * (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if e else 1 - t[..., 2])
    return o
big, mid, fine = noise(5), noise(19), noise(70); grain = .5 * big + .32 * mid + .18 * fine
def blur(a, k_):
    w = c.copy(); a = a * w[..., None]
    for ax in (0, 1):
        a = sum(np.roll(a, d, ax) for d in range(-k_, k_ + 1)); w = sum(np.roll(w, d, ax) for d in range(-k_, k_ + 1))
    return a / np.maximum(w, 1e-4)[..., None]
head, hand, z = m[..., 3], m[..., 4], m[..., 2]; top = P[:, 2].max(); lum = lambda a: a @ np.array([.21, .72, .07], np.float32)
# bare skin anywhere (neck, arms, feet) = the colour of the own face
d = np.abs(m[..., 0]) < .05; hz = P[W[:, 0] > .95, 2]; lo_, hi_ = np.percentile(hz, 20), np.percentile(hz, 55); y_ = m[..., 1]; face = (head > .95) & d & (m[..., 2] > lo_) & (m[..., 2] < hi_) & (y_ < np.percentile(P[W[:, 0] > .95, 1], 35))
q = al[face]; q = q[lum(q) > np.percentile(lum(q), 50)]; f0 = np.median(q, 0); ch = lambda a: np.stack([a[..., 0], a[..., 2]], -1) / np.maximum(a[..., 1:2], .02); dist = np.linalg.norm(ch(al) - ch(f0), axis=-1); like = ss(.20, .09, dist) * ss(.38, .58, lum(al) / lum(f0)); print("## face", id, f0.round(2))
w_ = blur(like[..., None], 4)[..., 0]; like = ss(.35, .65, w_); skin = np.clip(np.maximum(head + hand * .9, like), 0, 1); cloth = 1 - skin
a = al + (blur(al, 2) - al) * (.14 * cloth + .05 * skin)[..., None]                                         # less of the finest grain
l = lum(a); knee = .30; l2 = np.where(l > knee, knee + (l - knee) * (.50 * cloth + .74 * skin), l); a = a * (l2 / np.maximum(l, 1e-3))[..., None]   # no clean whites
a = a * (.84 * cloth + .93 * skin)[..., None]
g_ = lum(a)[..., None]; a = g_ + (a - g_) * (.90 * cloth + .93 * skin)[..., None]; a = a * (np.array([1., .965, .885], np.float32) * cloth[..., None] + np.array([1., .98, .95], np.float32) * skin[..., None])
a *= (1 + (grain - .5) * (.34 * cloth + .07 * skin))[..., None]                                            # worn unevenly
ao = up(orm[..., 0], Z) if orm.shape[0] != Z else orm[..., 0]
mud = ss(.34, .0, z / top + (grain - .5) * .42) * .60 * (cloth + .55 * skin * (1 - head)); hollow = ss(.93, .55, ao) * .40 * (cloth + .25 * skin); stain = ss(.60, .74, big * .6 + mid * .4) * .22 * cloth + ss(.5, .75, grain) * .16 * hand
if id == "mother_elm": mud *= .35; stain *= .3
for w, col in ((stain, (.215, .17, .12)), (hollow, (.12, .095, .07)), (mud, (.20, .155, .105))): a = a * (1 - w[..., None]) + np.array(col, np.float32) * (.75 + .5 * fine)[..., None] * w[..., None]
o = orm.copy(); s_ = Z // orm.shape[0]; sm = lambda q: q[::s_, ::s_]; o[..., 1] = np.clip(np.maximum(orm[..., 1], .66 * sm(cloth) + .52 * sm(skin)) + .25 * sm(mud), 0, .96); o[..., 2] = orm[..., 2] * (1 - .35 * sm(cloth))
a = np.where(c[..., None] > 0, a, al * .7)
for nm, q in (("albedo", a), ("orm", o)):
    h = q.shape[0]; im = bpy.data.images.new(nm, h, h, alpha=False); im.pixels.foreach_set(np.concatenate([np.clip(q, 0, 1), np.ones((h, h, 1), np.float32)], -1).astype(np.float32).ravel()); im.filepath_raw = f"{OUT}/cr_npc_{id}_{nm}.jpg"; im.file_format = "JPEG"; im.save(quality=93)
print("## matched", id)
