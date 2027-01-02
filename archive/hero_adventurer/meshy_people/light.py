"""A Meshy model (over a million triangles) -> a light mesh, unwrapped, with baked pictures, still in its own pose. -- id /work"""
import bpy, bmesh, numpy as np, sys, time, os
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A); sys.dont_write_bytecode = True
import joints
id, W = sys.argv[sys.argv.index("--") + 1:][:2]; J = joints.P[id]; t0 = time.time(); say = lambda *a: print("##", id, *a, "%.0fs" % (time.time() - t0), flush=True)
TRIS, SIZE = 46000, 2048
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{A}/models/{id}.glb"); sc = bpy.context.scene
hi = next(o for o in sc.objects if o.type == "MESH"); bpy.context.view_layer.objects.active = hi
def sel(obs, act):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = act
sel([hi], hi); bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def co(o):
    a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); return a.reshape(-1, 3)
lo = hi.copy(); lo.data = hi.data.copy(); lo.name = "Body"; sc.collection.objects.link(lo); lo.data.materials.clear()
while lo.data.uv_layers: lo.data.uv_layers.remove(lo.data.uv_layers[0])
sel([lo], lo)
VOX = float(os.environ.get("VOX", "0"))  # 0 = the surface as Meshy made it, so that hair stays apart from the cheek
if VOX: m = lo.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = VOX; m.use_smooth_shade = True; bpy.ops.object.modifier_apply(modifier="r")
else: bm = bmesh.new(); bm.from_mesh(lo.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); say("open edges", sum(1 for e in bm.edges if len(e.link_faces) == 1), "knots", sum(1 for e in bm.edges if len(e.link_faces) > 2)); bm.to_mesh(lo.data); bm.free()
P = co(lo); head = lambda P: (P[:, 2] > J["chin"] - .03) & (abs(P[:, 0]) < J.get("headw", .125)); hand = lambda P: (abs(P[:, 0]) > J["wr"][0] - .03) & (P[:, 2] < J["wr"][1] + .05) & (P[:, 2] > J["kn"][1] - .2)
say("remeshed", len(P))
# crumbs shut off inside go
n = len(lo.data.vertices); E = np.empty(len(lo.data.edges) * 2, np.int32); lo.data.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); lab = np.arange(n)
while True:
    a = np.minimum(lab[E[:, 0]], lab[E[:, 1]]); new = lab.copy(); np.minimum.at(new, E[:, 0], a); np.minimum.at(new, E[:, 1], a); np.minimum.at(new, lab, new); new = new[new]
    if (new == lab).all(): break
    lab = new
c = np.bincount(lab, minlength=n); gone = c[lab] < 2500; bm = bmesh.new(); bm.from_mesh(lo.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(gone)[0]], context="VERTS"); bm.to_mesh(lo.data); bm.free(); say("crumbs", int(gone.sum()))
# evenly first, then the clothes alone: the face keeps what the first pass left it
for aim, guard in ((150000, 0), (TRIS, 1)):
    P = co(lo); lo.vertex_groups.clear(); g = lo.vertex_groups.new(name="keep"); f = head(P) & (P[:, 1] < .05); h = hand(P)
    for k, w in ((~(f | h), .2), (h, .6), (f, 1.)): g.add(np.nonzero(k)[0].tolist(), w, "REPLACE")
    lo.data.calc_loop_triangles(); m = lo.modifiers.new("d", "DECIMATE"); m.ratio = aim / len(lo.data.loop_triangles)
    if guard: m.vertex_group = "keep"; m.invert_vertex_group = True; m.vertex_group_factor = 1.0
    bpy.ops.object.modifier_apply(modifier="d")
say("parts: face %d hands %d rest %d points" % ((lambda P: (int((head(P) & (P[:, 1] < .05)).sum()), int(hand(P).sum()), len(P)))(co(lo)))); lo.vertex_groups.clear()
lo.data.calc_loop_triangles(); lo.data.polygons.foreach_set("use_smooth", np.ones(len(lo.data.polygons), bool)); lo.vertex_groups.clear(); say("light", len(lo.data.loop_triangles))
# cut into pieces as if the folds were smoothed out: few big islands instead of thousands of crumbs
P = co(lo); m = lo.modifiers.new("s", "SMOOTH"); m.factor = .5; m.iterations = 40; bpy.ops.object.modifier_apply(modifier="s")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=0, area_weight=.3); bpy.ops.object.mode_set(mode="OBJECT")
lo.data.vertices.foreach_set("co", P.ravel()); lo.data.update(); sc.tool_settings.use_uv_select_sync = False
for it in range(4):  # where a piece lies over itself, those faces get a place of their own
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="DESELECT");
    bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=False, margin_method="FRACTION", margin=1 / SIZE, shape_method="AABB"); bpy.ops.uv.select_all(action="DESELECT"); bpy.ops.uv.select_overlap()
    bm = bmesh.from_edit_mesh(lo.data); over = [f.index for f in bm.faces if all(l.uv_select_vert for l in f.loops)]; say("faces over each other", len(over))
    if not over: break
    bpy.ops.mesh.select_all(action="DESELECT"); bm = bmesh.from_edit_mesh(lo.data); bm.faces.ensure_lookup_table()
    for i in over: bm.faces[i].select_set(True)
    bmesh.update_edit_mesh(lo.data); bpy.ops.uv.smart_project(angle_limit=.9, island_margin=0, area_weight=0); bpy.ops.object.mode_set(mode="OBJECT")
if bpy.context.mode != "EDIT_MESH": bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
# the face gets twice the detail
me = lo.data; P = co(lo); L = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", L); nl = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", nl); F = np.repeat(np.arange(len(nl)), nl)
def per_face(mask): return (np.bincount(F, mask[L]) / nl > .5)[F]
U = np.empty(len(L) * 2, np.float32); uv = me.uv_layers.active.data; uv.foreach_get("uv", U); U = U.reshape(-1, 2)
U[per_face(head(P) & (P[:, 1] < .06))] *= 2.1; U[per_face(hand(P))] *= 1.25; uv.foreach_set("uv", U.ravel())
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=2 / SIZE); bpy.ops.object.mode_set(mode="OBJECT"); say("unwrapped")
sc.render.engine = "CYCLES"; sc.cycles.use_denoising = False; sc.cycles.device = "CPU"; sc.render.bake.margin = 0
tm = bpy.data.materials.new("target"); tm.use_nodes = True; node = tm.node_tree.nodes.new("ShaderNodeTexImage"); tm.node_tree.nodes.active = node; lo.data.materials.append(tm)
nt = hi.data.materials[0].node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
em = nt.nodes.new("ShaderNodeEmission"); comb = nt.nodes.new("ShaderNodeCombineColor"); ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = .06
src = lambda s: b.inputs[s].links[0].from_socket if b.inputs[s].links else None
def wire(mode):
    for l in list(out.inputs[0].links) + list(em.inputs[0].links): nt.links.remove(l)
    if mode == "normal": nt.links.new(b.outputs[0], out.inputs[0]); return
    if mode == "albedo": s = src("Base Color")
    else:
        for k, x in (("Green", "Roughness"), ("Blue", "Metallic")):
            if src(x): nt.links.new(src(x), comb.inputs[k])
            else: comb.inputs[k].default_value = b.inputs[x].default_value
        nt.links.new(ao.outputs["AO"], comb.inputs["Red"]); s = comb.outputs[0]
    nt.links.new(s, em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
def spread(a, k):
    c, m = a[..., :3].copy(), a[..., 3] > .5
    for _ in range(k):
        acc = np.zeros_like(c); cnt = np.zeros(m.shape, np.float32)
        for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)): mm = np.roll(m, s, ax); acc += np.roll(c, s, ax) * mm[..., None]; cnt += mm
        new = ~m & (cnt > 0); c[new] = acc[new] / cnt[new][:, None]; m |= new
    return c, m
for mode, smp in (("albedo", 4), ("orm", 4), ("normal", 4)):
    wire(mode); sc.cycles.samples = smp; im = bpy.data.images.new(mode, SIZE, SIZE, alpha=True, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.zeros(SIZE * SIZE * 4, np.float32)); node.image = im; sel([hi, lo], lo)
    bpy.ops.object.bake(type="NORMAL" if mode == "normal" else "EMIT", use_selected_to_active=True, cage_extrusion=.006, max_ray_distance=.02, margin=0, use_clear=False, target="IMAGE_TEXTURES")
    a = np.empty(SIZE * SIZE * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(SIZE, SIZE, 4); 
    if mode == "albedo": hole = a[..., :3].max(-1) < .0015; say("holes", int((hole & (a[..., 3] > .5)).sum()))  # where the ray met nothing
    a[hole, 3] = 0; c, m = spread(a, 24); c[~m] = (.5, .5, 1) if mode == "normal" else c[m].mean(0)
    np.save(f"{W}/map_{mode}.npy", c.astype(np.float16)); bpy.data.images.remove(im); say("baked", mode, "%.2f" % (a[..., 3] > .5).mean())
bpy.data.objects.remove(hi); lo.data.materials.clear(); bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=W + "/light.blend"); say("saved")
