"""Meshy high model -> light mesh + unwrapped + baked maps (kept as npy), in the original pose."""
import bpy, numpy as np, sys, time
W=sys.argv[-1]; t0=time.time(); say=lambda *a: print("##",*a,"%.0fs"%(time.time()-t0),flush=True)
TRIS,SIZE=80000,4096
hi=bpy.data.objects["Mesh_0"]; sc=bpy.context.scene
for o in list(bpy.data.objects):
    if o is not hi: bpy.data.objects.remove(o)
n=len(hi.data.vertices); P=np.empty(n*3,np.float32); hi.data.vertices.foreach_get("co",P); P=P.reshape(-1,3)
def sel(obs,act):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=act
lo=hi.copy(); lo.data=hi.data.copy(); lo.name="Body"; sc.collection.objects.link(lo)
while lo.data.uv_layers: lo.data.uv_layers.remove(lo.data.uv_layers[0])
lo.data.materials.clear()
sel([lo],lo)
m=lo.modifiers.new("r","REMESH"); m.mode="VOXEL"; m.voxel_size=.0026; m.use_smooth_shade=True
bpy.ops.object.modifier_apply(modifier="r")
n=len(lo.data.vertices); P=np.empty(n*3,np.float32); lo.data.vertices.foreach_get("co",P); P=P.reshape(-1,3); say("remeshed",n)
g=lo.vertex_groups.new(name="soft"); calm=~((P[:,2]>.66)&(abs(P[:,0])<.13))&~((abs(P[:,0])>.45)&(P[:,2]<.06))
g.add(np.nonzero(calm)[0].tolist(),1.0,"REPLACE")
m=lo.modifiers.new("s","SMOOTH"); m.factor=.5; m.iterations=14; m.vertex_group="soft"; bpy.ops.object.modifier_apply(modifier="s")
P=np.empty(n*3,np.float32); lo.data.vertices.foreach_get("co",P); P=P.reshape(-1,3)
# loose crumbs inside (voxels shut off from the surface) go
import bmesh
bm=bmesh.new(); bm.from_mesh(lo.data); bm.verts.ensure_lookup_table(); seen=np.zeros(n,bool); gone=[]
for v in bm.verts:
    if seen[v.index]: continue
    st=[v]; seen[v.index]=True; c=[]
    while st:
        u=st.pop(); c.append(u)
        for e in u.link_edges:
            w=e.other_vert(u)
            if not seen[w.index]: seen[w.index]=True; st.append(w)
    if len(c)<3000: gone+=c
bmesh.ops.delete(bm,geom=gone,context="VERTS"); bm.to_mesh(lo.data); bm.free(); say("crumbs",len(gone))
n=len(lo.data.vertices); P=np.empty(n*3,np.float32); lo.data.vertices.foreach_get("co",P); P=P.reshape(-1,3); lo.vertex_groups.clear()
g=lo.vertex_groups.new(name="keep")
face=(P[:,2]>.69)&(P[:,1]<.03)&(abs(P[:,0])<.1); hand=(abs(P[:,0])>.46)&(P[:,2]<.12)
g.add(np.nonzero(~(face|hand))[0].tolist(),.35,"REPLACE"); g.add(np.nonzero(hand)[0].tolist(),.7,"REPLACE"); g.add(np.nonzero(face)[0].tolist(),1.0,"REPLACE")
sel([lo],lo)
m=lo.modifiers.new("d","DECIMATE"); lo.data.calc_loop_triangles(); m.ratio=TRIS/len(lo.data.loop_triangles); m.vertex_group="keep"; m.invert_vertex_group=True; m.vertex_group_factor=1.0
bpy.ops.object.modifier_apply(modifier="d"); lo.data.calc_loop_triangles(); say("light",len(lo.data.loop_triangles))
lo.data.polygons.foreach_set("use_smooth",np.ones(len(lo.data.polygons),bool))
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.3,island_margin=0,area_weight=0); bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True,margin_method="FRACTION",margin=2.5/SIZE)
bpy.ops.object.mode_set(mode="OBJECT"); say("uv")
U=np.empty(len(lo.data.loops)*2,np.float32); lo.data.uv_layers.active.data.foreach_get("uv",U); U=U.reshape(-1,2)
lo.data.calc_loop_triangles(); T=np.empty(len(lo.data.loop_triangles)*3,np.int32); lo.data.loop_triangles.foreach_get("loops",T); t=U[T.reshape(-1,3)]; d1=t[:,1]-t[:,0]; d2=t[:,2]-t[:,0]
say("uv area %.2f"%(abs(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]).sum()/2))
if "probe" in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=W+"/probe.blend"); sys.exit()
sc.render.engine="CYCLES"; sc.cycles.use_denoising=False; sc.cycles.device="CPU"
sc.render.bake.margin=0
tm=bpy.data.materials.new("target"); node=tm.node_tree.nodes.new("ShaderNodeTexImage"); tm.node_tree.nodes.active=node; lo.data.materials.append(tm)
nt=hi.data.materials[0].node_tree; b=next(x for x in nt.nodes if x.type=="BSDF_PRINCIPLED"); out=next(x for x in nt.nodes if x.type=="OUTPUT_MATERIAL")
em=nt.nodes.new("ShaderNodeEmission"); comb=nt.nodes.new("ShaderNodeCombineColor"); geo=nt.nodes.new("ShaderNodeNewGeometry"); ao=nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples=8; ao.inputs["Distance"].default_value=.06
add=nt.nodes.new("ShaderNodeVectorMath"); add.operation="ADD"; add.inputs[1].default_value=(1,1,1)
def src(s): return b.inputs[s].links[0].from_socket if b.inputs[s].links else None
def wire(mode):
    for l in list(out.inputs[0].links)+list(em.inputs[0].links): nt.links.remove(l)
    if mode=="normal": nt.links.new(b.outputs[0],out.inputs[0]); return
    if mode=="albedo": s=src("Base Color")
    elif mode=="mr":
        for k,x in(("Green","Roughness"),("Blue","Metallic")):
            if src(x): nt.links.new(src(x),comb.inputs[k])
            else: comb.inputs[k].default_value=b.inputs[x].default_value
        s=comb.outputs[0]
    elif mode=="pos": nt.links.new(geo.outputs["Position"],add.inputs[0]); s=add.outputs[0]
    elif mode=="edge":
        for k,x in(("Red",ao.outputs["AO"]),("Green",geo.outputs["Pointiness"])): nt.links.new(x,comb.inputs[k])
        s=comb.outputs[0]
    nt.links.new(s,em.inputs[0]); nt.links.new(em.outputs[0],out.inputs[0])
def spread(a,k):
    c,m=a[...,:3].copy(),a[...,3]>.5
    for _ in range(k):
        acc=np.zeros_like(c); cnt=np.zeros(m.shape,np.float32)
        for s,ax in((1,0),(-1,0),(1,1),(-1,1)):
            mm=np.roll(m,s,ax); acc+=np.roll(c,s,ax)*mm[...,None]; cnt+=mm
        new=~m&(cnt>0); c[new]=acc[new]/cnt[new][:,None]; m|=new
    return c,m
for mode,size,smp in(("albedo",SIZE,2),("mr",SIZE,1),("normal",SIZE,2),("pos",SIZE//2,1),("edge",SIZE//2,4)):
    for l in list(comb.inputs): 
        for q in list(l.links): nt.links.remove(q)
    wire(mode); sc.cycles.samples=smp
    im=bpy.data.images.new(mode,size,size,alpha=True,float_buffer=True); im.colorspace_settings.name="Non-Color"; im.pixels.foreach_set(np.zeros(size*size*4,np.float32)); node.image=im
    sel([hi,lo],lo)
    bpy.ops.object.bake(type="NORMAL" if mode=="normal" else "EMIT",use_selected_to_active=True,cage_extrusion=.006,max_ray_distance=.02,margin=0,use_clear=False,target="IMAGE_TEXTURES")
    a=np.empty(size*size*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(size,size,4); cov=(a[...,3]>.5).mean()
    c,m=spread(a,8); c[~m]=(.5,.5,1) if mode=="normal" else c[m].mean(0)
    if mode=="pos": c-=1
    np.save(f"{W}/map_{mode}.npy",c.astype(np.float16 if mode!="pos" else np.float32)); bpy.data.images.remove(im); say("baked",mode,"cover %.2f"%cov)
bpy.data.objects.remove(hi)
lo.data.materials.clear()
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=W+"/light.blend"); say("saved")
