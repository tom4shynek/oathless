"""Light Meshy mesh -> our hero's rest pose, weights, our colours, skeleton and clips -> gltf + check pictures."""
import bpy, numpy as np, sys, os, math, time
W=sys.argv[-1]; OUT=W+"/out"; os.makedirs(OUT,exist_ok=True); t0=time.time(); say=lambda *a: print("##",*a,"%.0fs"%(time.time()-t0),flush=True)
sys.path.insert(0,"/Users/tomashynek/Claude/oathless/tools/blender"); sys.dont_write_bytecode=True
import hero as H, hero_body as HB, hero_sculpt as HS
bpy.ops.wm.open_mainfile(filepath=W+"/light.blend"); sc=bpy.context.scene; sc.render.fps=H.FPS
ob=bpy.data.objects["Body"]; me=ob.data; n=len(me.vertices)
P=np.empty(n*3,np.float32); me.vertices.foreach_get("co",P); P=P.reshape(-1,3).astype(float); x,y,z=P.T; ax=abs(x); sd=np.where(x>0,1.,-1.)
ss=lambda a,b,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1))
V=lambda *a:np.array(a,float); nr=lambda v:v/np.linalg.norm(v)
K=.967
# --- joints: Meshy's (left side), ours
MJ=dict(sh=V(.210,.040,.535),el=V(.366,.020,.288),wr=V(.493,-.075,.093),kn=V(.527,-.120,.010),hip=V(.105,-.003,.030),knee=V(.158,.008,-.405),ank=V(.235,.036,-.872))
OJ=dict(sh=V(.2,.01,1.43),el=V(.235,0,1.15),wr=V(.255,-.035,.89),kn=V(.2585,-.046,.806),hip=V(.095,0,.95),knee=V(.105,-.008,.53),ank=V(.108,.01,.07))
ALB=np.load(W+"/map_albedo.npy").astype(np.float32); S4=ALB.shape[0]
L=np.empty(len(me.loops),np.int32); me.loops.foreach_get("vertex_index",L); U=np.empty(len(L)*2,np.float32); me.uv_layers.active.data.foreach_get("uv",U); U=U.reshape(-1,2)
px=np.clip((U*S4).astype(int),0,S4-1); vc=np.zeros((n,3)); ct=np.zeros(n); np.add.at(vc,L,ALB[px[:,1],px[:,0]]); np.add.at(ct,L,1); vc/=np.maximum(ct,1)[:,None]
E=np.empty(len(me.edges)*2,np.int32); me.edges.foreach_get("vertices",E); E=E.reshape(-1,2); deg=np.bincount(E.ravel(),minlength=n)
def soft(w,k):
    for _ in range(k):
        a=np.zeros(n); np.add.at(a,E[:,0],w[E[:,1]]); np.add.at(a,E[:,1],w[E[:,0]]); w=.5*w+.5*a/np.maximum(deg,1)
    return w
# --- weights (in Meshy's pose)
bx=.205+.05*ss(.43,.55,z)*0+np.clip(.43-z,0,None)*.45
wide=.018+.030*ss(.40,.50,z)
arm=ss(-1,1,(ax-bx)/wide)*ss(-.14,-.10,z+ (ax>.40)*.3)
arm=np.where((z<-.02)&(ax<.40),0,arm); arm=np.where((z>.62),0,arm)
sword=(x>.15)&(z<.345)&(z>-.36)
t=np.clip((.318-z)/(.318+.304),0,1); axs=np.stack([.200+t*.070,-.075+t*.120,z],1)
sword&=(np.hypot(x-axs[:,0],y-axs[:,1])<.034)|((abs(z-.155)<.03)&(np.hypot(x-axs[:,0],y-axs[:,1])<.07)&(x>.2))
arm[sword]=0
u1=nr(MJ["el"]-MJ["sh"]); u2=nr(MJ["wr"]-MJ["el"]); Q=np.stack([ax,y,z],1)
e=ss(-.045,.03,(Q-MJ["el"])@nr(u1+u2)); h=ss(-.022,.022,(Q-MJ["wr"])@nr(u2+V(0,0,-1)))
Z=(z+.952)*K
a,b=ss(1.0,1.12,Z),ss(1.18,1.32,Z)
green=(vc[:,1]>vc[:,0]*.97)&(vc.max(1)<.16); green=soft(green.astype(float),3)>.5
cloth=green&(z>.5)&(z<.78)
hd=ss(.660,.715,z-.25*np.clip(-y-.05,0,.1)*0)*(~cloth); hd=np.where((z<.735)&(np.hypot(x,y)>.115),0,hd); hd=soft(hd,4)
nk=ss(.60,.66,z)*(1-hd)*(~cloth)*(np.hypot(x,y-.0)<.085)
k=ss(.02,-.17,z)*.85+ss(-.17,-.24,z)*.15
lf=np.where(z<-.20,(x>0)*1.,ss(-.13,.13,x))
kn=ss(-.345,-.465,z); ft=ss(-.845,-.895,z-np.clip(-y-.02,0,.2)*.55)
G={}
def put(nm,w): G[nm]=G.get(nm,0)+w
body=1-arm; low=body*(1-hd-nk)
put("hips",low*(1-a)*(1-k)); put("spine",low*a*(1-b)); put("chest",low*a*b+0); put("head",body*hd); put("neck",body*nk)
for s,q,side in(("L",lf,x>0),("R",1-lf,x<0)):
    th=low*(1-a)*k*q; put("thigh."+s,th*(1-kn)); put("shin."+s,th*kn*(1-ft)); put("foot."+s,th*kn*ft)
    A=arm*side; put("upper_arm."+s,A*(1-e)); put("forearm."+s,A*e*(1-h)); put("hand."+s,A*e*h)
names=list(G); Wt=np.stack([G[q] for q in names],1)
Wt=np.stack([soft(Wt[:,i],3) for i in range(len(names))],1)
# the sword and the dagger hang stiff
for m,s in((sword,"L"),((x<-.196)&(z<-.02)&(z>-.19)&(y>-.02)&(ax<.3),"R")):
    Wt[m]=0; Wt[m,names.index("hips")]=.5; Wt[m,names.index("thigh."+s)]=.5
Wt/=Wt.sum(1,keepdims=True)
# --- curl the fingers round a handle that runs forward
def turn(Q,c,axis,ang):  # ang per point
    d=Q-c; u=nr(axis); co,si=np.cos(ang)[:,None],np.sin(ang)[:,None]
    return c+d*co+np.cross(u,d)*si+u*(d@u)[:,None]*(1-co)
M=np.stack([ax,y,z],1); hand=(ax>.44)&(z<.075)
fin=hand&(ax>.495)&(z<.055); yy=V(0,1,0.)
for c,w0,deg_ in((V(.536,0,-.050),.007,42),(V(.540,0,-.018),.008,78),(V(.540,0,.018),.014,66)):
    w=ss(w0,-w0,z-c[2])*fin; M=turn(M,c,yy,np.radians(deg_)*w)  # tips first
th=hand&(ax<.497)&(z<.062)
M=turn(M,V(.478,-.13,.055),nr(V(-.3,1,0)),-np.radians(34)*ss(.060,.035,z)*th)
# --- our pose
def rot(a,b):
    a,b=nr(a),nr(b); v=np.cross(a,b); c=a@b; X=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+X+X@X/(1+c)
def limb(p,q,keep=False):
    d,o=MJ[q]-MJ[p],OJ[q]-OJ[p]; R=np.eye(3) if keep else rot(d,o); st=np.linalg.norm(o)/np.linalg.norm(d); u=nr(d)
    return R@(K*np.eye(3)+(st-K)*np.outer(u,u)),MJ[p],OJ[p]
T={"trunk":(K*np.eye(3),V(0,.012,0),V(0,.014,.952*K))}
T.update(upper_arm=limb("sh","el"),forearm=limb("el","wr"),hand=limb("wr","kn"),thigh=limb("hip","knee"),shin=limb("knee","ank"),foot=(K*np.eye(3),MJ["ank"],OJ["ank"]))
# brought together, the legs leave the skirt as it was: pressed between them it would fold
pv=((vc[:,1]/np.maximum(vc[:,0],1e-3)>.645)&(vc[:,2]/np.maximum(vc[:,0],1e-3)<.60)&(vc.max(1)<.2)).astype(float)
sk=(1-soft(pv,2)>.5)&(z>-.200)&(z<.1)&(arm<.1); sk=soft(sk.astype(float),2)*(z>-.205)
Wr=Wt.copy()
for s_i in("L","R"):
    i=names.index("thigh."+s_i); j=names.index("hips"); mv=Wr[:,i]*sk; Wr[:,i]-=mv; Wr[:,j]+=mv
print("skirt points",int((sk>.5).sum()),"trousers",int(pv.sum()))
N=np.zeros((n,3))
for i,nm in enumerate(names):
    A,c,o=T.get(nm.split(".")[0],T["trunk"]); tr=nm.split(".")[0] not in T
    N+=Wr[:,i:i+1]*((M-c)@A.T+o)
N[:,0]*=sd
# centre parts that cross the middle keep their sign
print("bounds",N.min(0).round(3),N.max(0).round(3))
f=hand&(ax>.495)&(z<.02)&(x>0); print("fist",N[f].mean(0).round(3),"want",HS.GRIP)
me.vertices.foreach_set("co",N.astype(np.float32).ravel()); me.update()
# --- soles on the floor
fl=N[:,2].min(); print("floor",fl)
ob.vertex_groups.clear()
for i,nm in enumerate(names):
    g=ob.vertex_groups.new(name=nm); w=Wt[:,i]
    for j in np.nonzero(w>.01)[0]: g.add([int(j)],float(w[j]),"REPLACE")
say("posed")
# --- colours of our forest
al=ALB; S2=S4//2
up=lambda a:np.repeat(np.repeat(a,2,0),2,1)
pos=up(np.load(W+"/map_pos.npy")); ed=up(np.load(W+"/map_edge.npy").astype(np.float32)); mr=np.load(W+"/map_mr.npy").astype(np.float32)
al=np.clip(al,0,1); lum=al@V(.2126,.7152,.0722).astype(np.float32); X,Y,ZZ=[pos[...,i] for i in range(3)]; AX=abs(X)
rng=np.random.default_rng(3)
def noise(f,seed):  # cheap smooth noise from space
    r=np.random.default_rng(seed); o=0; amp=1
    for _ in range(3):
        for _ in range(3):
            d=r.normal(size=3); d=(d/np.linalg.norm(d)).tolist(); o=o+amp*np.sin(f*(X*d[0]+Y*d[1]+ZZ*d[2])+float(r.uniform(0,6.28))+1.7*np.sin(f*.53*(X*d[1]+Y*d[2]-ZZ*d[0])))
        f*=2.1; amp*=.55
    return np.clip(.5+o*.14,0,1).astype(np.float32)
metal=np.clip((mr[...,2]-.35)/.3,0,1)
sat=(al.max(-1)-al.min(-1))/np.maximum(al.max(-1),1e-4)
s_=lambda a,b,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1))
skin=((ZZ>.60)&(AX<.13)&(Y<.075)|(AX>.43)&(ZZ<.07))*s_(.13,.24,al[...,0])*(1-metal)*s_(1.06,1.25,al[...,0]/np.maximum(al[...,2],1e-3))
linen=s_(.28,.45,lum)*(1-metal)*((AX>.3)&(ZZ>.1)&(ZZ<.36)&(sat<.35))
def blur(v,r):
    for ax_ in(0,1):
        q=np.cumsum(np.pad(v,[(r+1,r) if i==ax_ else (0,0) for i in(0,1)],mode="edge"),axis=ax_,dtype=np.float64); m_=v.shape[ax_]
        v=((np.take(q,range(2*r+1,2*r+1+m_),ax_)-np.take(q,range(0,m_),ax_))/(2*r+1)).astype(np.float32)
    return v
area=((ZZ<.60)&(ZZ>.19)&(AX>.13)&(AX<.45)|(ZZ<.10)&(ZZ>-.23)&(AX<.235)).astype(np.float32)
R_,G_,B_=[blur(al[...,i],10) for i in range(3)]; gr=G_/np.maximum(R_,1e-3); br=B_/np.maximum(R_,1e-3)
mail=area*s_(.50,.61,br)*(1-linen)
grn=s_(.655,.72,gr)*((ZZ>.45)&(ZZ<.78)&((AX<.2)|(Y>.1)))*(1-skin)*(1-mail)*s_(.25,.15,lum)
br3=blur(al[...,2],3)/np.maximum(blur(al[...,0],3),1e-3); steel=(X>.17)&(ZZ<.345)&(ZZ>-.36)&(ZZ<.345)&(AX<.30)
brass=(~((AX>.155)&(ZZ>.30)))*s_(.58,.72,br3)*(1-mail)*(1-skin)*(1-linen)*(1-steel)*s_(.035,.08,lum)*(~((ZZ>.66)&(AX<.16)))*(AX<.52)*(~((AX>.3)&(ZZ>.24)))
grn=grn*(1-s_(.5,.6,br3))
pants=((ZZ<-.10)&(ZZ>-.53)&(AX<.25))*s_(.62,.68,gr)*(1-mail)*(1-metal)
hair=((ZZ>.70)&(AX<.16))*(1-skin)*(1-grn)
lea=np.clip(1-metal-mail-skin-linen-grn-pants-hair,0,1)
def tint(c,m,col,amt,gain=1.):
    g=lum[...,None]/max(float((lum*m).sum()/max(m.sum(),1)),1e-3); t=np.array(col,np.float32)*g*gain
    return c*(1-(m*amt)[...,None])+t*(m*amt)[...,None]
lin=lambda h:np.array([((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in(1,3,5)],np.float32)
c=al.copy()
c=tint(c,lea,lin("#5a3d27"),.55); c=tint(c,grn,lin("#3d4229"),.95); c=tint(c,pants,lin("#3b3c31"),.88); c=tint(c,linen,lin("#8d7a5b"),.9)
c=c*(1-mail[...,None]*.9)+lum[...,None]*np.array([.80,.84,.86],np.float32)*mail[...,None]*.9; c=tint(c,hair,lin("#4a3120"),.45)
n1,n2=noise(16,1),noise(55,2)
sk=c*np.array([.93,.80,.70],np.float32); blotch=(s_(.45,.8,n2)*.20)[...,None]; sk=sk*(1-blotch)+sk*np.array([1.05,.72,.62],np.float32)*blotch
c=c*(1-skin[...,None])+sk*skin[...,None]
c=tint(c,brass,lin('#8f6c34'),.85)
# wear on edges, dirt in hollows, mud from below, a little rust in the mail
ao,pt=ed[...,0],ed[...,1]; 
edge=s_(.515,.56,pt)*lea; c=c*(1-.45*edge[...,None])+lin("#9a7348")*.45*edge[...,None]
dirt=(s_(.85,.35,ao)*(1-.6*skin)); c*= (1-.45*dirt)[...,None]
rust=mail*s_(.55,.8,n1)*.45; c=c*(1-rust[...,None])+lin("#5a3a22")*(.4+lum[...,None]*1.5)*rust[...,None]
mud=(1-skin)*np.clip(s_(-.55,-.95,ZZ)*.75*(.35+.9*n1),0,.8); c=c*(1-mud[...,None])+lin("#4a3b29")*(.55+.5*n2[...,None])*mud[...,None]
c*=(1-.16*s_(.4,.85,n1)*(1-skin))[...,None]
say("colours")
srgb=lambda v:np.where(v<=.0031308,v*12.92,1.055*np.clip(v,1e-6,1)**(1/2.4)-.055)
ro=mr[...,1].copy(); ro=ro*(1-lea)+np.clip(ro+.10,.55,.9)*lea; ro=np.where(mail>.5,np.clip(ro+.12,.42,.8),ro); ro=ro*(1-skin)+np.clip(.56+.12*(n2-.5),.45,.7)*skin; ro=np.clip(ro+.25*mud,0,1); ro=np.maximum(ro,.35)
mt=(mr[...,2]*(1-mail)+.72*s_(.02,.10,lum)*mail)*(1-.55*rust)*(1-brass)+brass*.85*(1-mud*(1-brass))*.95
nm=np.load(W+"/map_normal.npy").astype(np.float32); d=nm*2-1; d[...,:2]*=1.12; d/=np.maximum(np.linalg.norm(d,axis=-1,keepdims=True),1e-4); nm=d*.5+.5
def save(name,a,space):
    h,w=a.shape[:2]; im=bpy.data.images.new(name,w,h,alpha=False); im.pixels.foreach_set(np.concatenate([np.clip(a,0,1),np.ones((h,w,1),np.float32)],-1).astype(np.float32).ravel())
    p=f"{W}/{name}.jpg"; im.filepath_raw=p; im.file_format="JPEG"; im.save(quality=94); bpy.data.images.remove(im); im=bpy.data.images.load(p); im.name=name; im.colorspace_settings.name=space; return im
orm=np.stack([np.clip(.35+.65*ao,0,1),ro,mt],-1); orm=orm.reshape(S2,2,S2,2,3).mean((1,3))
I=(save("cr_adventurer_albedo",srgb(np.clip(c,0,1)),"sRGB"),save("cr_adventurer_orm",orm,"Non-Color"),save("cr_adventurer_normal",nm,"Non-Color"))
m=bpy.data.materials.new("cr_adventurer"); m.use_backface_culling=False; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
tx=[]
for i in I: q=nt.nodes.new("ShaderNodeTexImage"); q.image=i; tx.append(q)
nt.links.new(tx[0].outputs[0],b.inputs["Base Color"]); sp=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tx[1].outputs[0],sp.inputs[0]); nt.links.new(sp.outputs["Green"],b.inputs["Roughness"]); nt.links.new(sp.outputs["Blue"],b.inputs["Metallic"])
nq=nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tx[2].outputs[0],nq.inputs["Color"]); nt.links.new(nq.outputs[0],b.inputs["Normal"])
me.materials.clear(); me.materials.append(m); ob.name="Body"; say("textures")
# --- skeleton, clips, file
arm=H.make_armature(); ob.parent=arm; ob.modifiers.new("rig","ARMATURE").object=arm
for name,fn,frames,loop in(("idle",HB.ease,75,True),("walk",HS.stance(H.walk_pose,False),18,True),("chop",H.chop_pose,20,False),("slash",H.slash_pose,15,False),("zap",H.zap_pose,15,False),("hurt",H.hurt_pose,9,False),("die",H.die_pose,35,False)):
    act=H.make_action(arm,name,fn,frames,loop)
    if name!="die":
        arm.animation_data.action=act
        for tr in arm.animation_data.nla_tracks: tr.mute=True
        HS.ground(arm,.95 if name=="walk" else 1.); arm.animation_data.action=None
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=OUT+"/wanderer.gltf",export_format="GLTF_SEPARATE",export_texture_dir="wanderer_textures",export_apply=False,export_yup=True,export_animations=True,export_animation_mode="ACTIONS",export_skins=True,export_cameras=False,export_lights=False,export_extras=False)
say("exported")
for tr in arm.animation_data.nla_tracks: tr.mute=True
arm.animation_data.action=bpy.data.actions["idle"]; sc.frame_set(10)
# --- quick pictures
from mathutils import Vector
w=bpy.data.worlds.new("w"); sc.world=w; w.node_tree.nodes["Background"].inputs[0].default_value=(.34,.38,.40,1); w.node_tree.nodes["Background"].inputs[1].default_value=.8
for r1,r2,e_,col in((.9,-.6,3.4,(1,.93,.8)),(1.1,2.6,1.5,(.7,.85,1))):
    l=bpy.data.lights.new("s","SUN"); l.energy=e_; l.color=col; o=bpy.data.objects.new("s",l); o.rotation_euler=(r1,0,r2); sc.collection.objects.link(o)
cam=bpy.data.cameras.new("c"); cam.type="ORTHO"; co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co; sc.render.engine="BLENDER_EEVEE"; sc.render.resolution_x=700; sc.render.resolution_y=1000
for nm_,yaw,zc,sl in(("front",-24,.93,1.98),("side",62,.93,1.98),("back",158,.93,1.98),("rest",0,.93,1.98),("close",-20,1.5,.85),("fist",25,.85,.5)):
    if nm_=="rest": arm.data.pose_position="REST"
    else: arm.data.pose_position="POSE"
    a_=math.radians(yaw); d=Vector((math.sin(a_),-math.cos(a_),.08)).normalized(); tt=Vector((-.24 if nm_=="fist" else 0,0,zc)); co.location=tt+d*6; co.rotation_euler=(-d).to_track_quat("-Z","Y").to_euler(); cam.ortho_scale=sl; sc.render.filepath=f"{W}/p_{nm_}.png"; bpy.ops.render.render(write_still=True)
say("pictures")
