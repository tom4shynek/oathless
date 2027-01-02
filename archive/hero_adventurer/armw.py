"""Light Meshy mesh -> our hero's rest pose, weights, our colours, skeleton and clips -> gltf + check pictures."""
import bpy, numpy as np, sys, os, math, time
W=sys.argv[sys.argv.index("--")+1]; OUT=W+"/out"; os.makedirs(OUT,exist_ok=True); t0=time.time(); say=lambda *a: print("##",*a,"%.0fs"%(time.time()-t0),flush=True)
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

np.save(W+"/armw.npy",Wt[:,[i for i,nm in enumerate(names) if "hand" in nm or "forearm" in nm]].sum(1)); np.save(W+"/hipw.npy",(sword|((x<-.196)&(z<-.02)&(z>-.19)&(y>-.02)&(ax<.3))).astype(float)); print("## arm",(Wt.sum(1)>0).sum())
