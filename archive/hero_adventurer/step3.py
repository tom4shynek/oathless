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
say("posed")
# --- our cloth, leather, thread and a painted face
S2=S4//2; B_=lambda a,f: a  # (kept short)
def zoom(a):  # twice as big, smooth
    a=a.astype(np.float32); p=np.pad(a,[(1,1),(1,1)]+[(0,0)]*(a.ndim-2),mode="edge"); q=np.empty((a.shape[0]*2,a.shape[1]*2)+a.shape[2:],np.float32)
    for i in(0,1):
        for j in(0,1):
            di,dj=(-1 if i==0 else 1),(-1 if j==0 else 1); c0=p[1:-1,1:-1]; cy=p[1+di:p.shape[0]-1+di,1:-1]; cx=p[1:-1,1+dj:p.shape[1]-1+dj]; cc=p[1+di:p.shape[0]-1+di,1+dj:p.shape[1]-1+dj]
            q[i::2,j::2]=.5625*c0+.1875*cy+.1875*cx+.0625*cc
    return q
def box(v,r,o=(0,0)):  # mean of a (2r+1) square, its middle moved by o
    for ax_ in(0,1):
        m_=v.shape[ax_]; w=[(0,0)]*v.ndim; w[ax_]=(2*r+2,2*r+1); q=np.cumsum(np.pad(v,w,mode="edge"),axis=ax_,dtype=np.float64); k0=np.arange(m_)+2*r+2+o[ax_]
        v=((np.take(q,k0+r,ax_)-np.take(q,k0-r-1,ax_))/(2*r+1)).astype(np.float32)
    return v
def brush(c,r):  # a painter's strokes: each point takes the calmest of four squares beside it
    g=c@np.array([.3,.6,.1],np.float32); best=None
    for o in((-r,-r),(-r,r),(r,-r),(r,r)):
        m=box(g,r,o); v=box(g*g,r,o)-m*m; col=np.stack([box(c[...,i],r,o) for i in range(3)],-1)
        if best is None: best,out=v,col
        else: k=v<best; best=np.where(k,v,best); out[k]=col[k]
    return out
def around(vals,mask,cell,sig,pow_=1):  # mean of vals of the head's points near each of them
    k=np.nonzero(mask); q=np.stack([X[k],Y[k],ZZ[k]],1); lo=q.min(0)-4*cell; dim=((q.max(0)+4*cell-lo)/cell).astype(int)+2; f=(q-lo)/cell; i=f.astype(int); t=f-i; v=vals[k] if vals.ndim==3 else vals[k][:,None]
    G=np.zeros((int(np.prod(dim)),v.shape[1]+1)); flat=lambda a:(a[:,0]*dim[1]+a[:,1])*dim[2]+a[:,2]; j=flat((f+.5).astype(int))
    for c_ in range(v.shape[1]): G[:,c_]=np.bincount(j,v[:,c_],len(G))
    G[:,-1]=np.bincount(j,minlength=len(G)); G=G.reshape(*dim,-1); R_=int(3*sig+.5); w_=np.exp(-.5*(np.arange(-R_,R_+1)/sig)**2)
    for a_ in range(3): G=sum(w_[o+R_]*np.roll(G,o,a_) for o in range(-R_,R_+1))
    G=G.reshape(-1,v.shape[1]+1); out=0
    for a_ in range(8):
        b_=np.array([a_&1,(a_>>1)&1,a_>>2]); out=out+G[flat(i+b_)]*np.prod(np.where(b_,t,1-t),1)[:,None]
    res=np.zeros(vals.shape[:2]+(v.shape[1],),np.float32); res[k]=out[:,:-1]/np.maximum(out[:,-1:],1e-6); return res if vals.ndim==3 else res[...,0]
al=np.clip(ALB,0,1); raw=al; pos=zoom(np.load(W+"/map_pos.npy")); ed=zoom(np.load(W+"/map_edge.npy").astype(np.float32)); mr=np.load(W+"/map_mr.npy").astype(np.float32)
X,Y,ZZ=[pos[...,i] for i in range(3)]; AX=abs(X); lum=al@np.array([.2126,.7152,.0722],np.float32)
def noise(f,seed,sz=1.,oc=3):
    r=np.random.default_rng(seed); o=0; amp=1
    for _ in range(oc):
        for _ in range(3):
            d=r.normal(size=3); d=(d/np.linalg.norm(d)).tolist(); o=o+amp*np.sin(f*(X*d[0]+Y*d[1]+ZZ*sz*d[2])+float(r.uniform(0,6.28))+1.7*np.sin(f*.53*(X*d[1]+Y*d[2]-ZZ*sz*d[0])))
        f*=2.1; amp*=.55
    return np.clip(.5+o*.14,0,1).astype(np.float32)
metal=np.clip((mr[...,2]-.35)/.3,0,1); sat=(al.max(-1)-al.min(-1))/np.maximum(al.max(-1),1e-4)
s_=lambda a,b,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1)); blur=box
HEAD=(ZZ>.60)&(AX<.13)
skin=((ZZ>.60)&(AX<.13)&(Y<.075)|(AX>.43)&(ZZ<.07))*s_(.13,.24,al[...,0])*(1-metal)*s_(1.06,1.25,al[...,0]/np.maximum(al[...,2],1e-3))
linen=s_(.28,.45,lum)*(1-metal)*((AX>.3)&(ZZ>.1)&(ZZ<.36)&(sat<.35))
area=((ZZ<.60)&(ZZ>.19)&(AX>.13)&(AX<.45)|(ZZ<.10)&(ZZ>-.23)&(AX<.235)).astype(np.float32)
R_,G_,Bb=[blur(al[...,i],10) for i in range(3)]; gr=G_/np.maximum(R_,1e-3); br=Bb/np.maximum(R_,1e-3)
u2=nr(MJ["wr"]-MJ["el"]); ft_=(AX-MJ["el"][0])*u2[0]+(Y-MJ["el"][1])*u2[1]+(ZZ-MJ["el"][2])*u2[2]
off=(AX<.235)&(ZZ>.11)&(ZZ<.36)|(AX>.30)&(ft_>.052)&(ZZ<.36); area=area*~off; linen=linen*~((AX>.30)&(ft_>.052))
mail=area*s_(.50,.61,br)*(1-linen)
grn=s_(.655,.72,gr)*((ZZ>.45)&(ZZ<.78)&((AX<.2)|(Y>.1)))*(1-skin)*(1-mail)*s_(.25,.15,lum)
br3=blur(al[...,2],3)/np.maximum(blur(al[...,0],3),1e-3); steel=(X>.15)&(ZZ<.36)&(ZZ>-.5)&(AX<.30)
brass=(~((AX>.155)&(ZZ>.30)))*s_(.58,.72,br3)*(1-mail)*(1-skin)*(1-linen)*(1-steel)*s_(.035,.08,lum)*(~((ZZ>.66)&(AX<.16)))*(AX<.52)
grn=grn*(1-s_(.5,.6,br3)); pants=((ZZ<-.10)&(ZZ>-.53)&(AX<.25))*s_(.62,.68,gr)*(1-mail)*(1-metal)
hair=((ZZ>.70)&(AX<.16))*(1-skin)*(1-grn); silver=metal*(1-brass)*(1-mail)
neck_=((ZZ>.60)&(AX<.125)&(ZZ<.74)&(np.hypot(X+.11,ZZ-.60)>.035)); grn=np.where(neck_,np.clip(1-skin-hair,0,1),grn); brass=brass*~neck_; metal=metal*~neck_
lea=np.clip(1-metal-mail-skin-linen-grn-pants-hair,0,1); shirt=np.clip(mail+linen,0,1)
# what is the vest: the trunk's leather without belt, baldric, bags, the sword and the seam's strips
front=Y<.02
bal=np.where(front,ZZ-(.475-1.18*X),ZZ-(.447-.93*X))/np.where(front,1.547,1.366); balw=np.where(front,.0225,.0215); onbal=(abs(bal)<balw)&(ZZ>.29)&(AX<.19)&(ZZ<.62)
onbelt=(ZZ>.178)&(ZZ<.252); bag=(X<-.118)&(ZZ<.20)&front|(X<-.168)&(ZZ<.20)|(X>.100)&(ZZ>.065)&(ZZ<.19)&front|(X>-.118)&(X<-.060)&(ZZ>.095)&(ZZ<.19)&front|(X>.155)&(ZZ<.35)&(Y>-.13)&(Y<.10)&(ZZ>-.4)&(lum<.0)
trunk=(AX<.235)&(ZZ>-.07)&(ZZ<.60)&~((AX>.15)&(ZZ>.30)&(lum<0))
yoke=ZZ>(.505+.30*np.clip(AX-.10,-.1,.1)*-1)
placket=front&(AX<.021)&(ZZ>.25)&(ZZ<.56)
swordm=(X>.15)&(ZZ<.345)&(ZZ>-.5)&(np.hypot(X-(.200+np.clip((.318-ZZ)/.622,0,1.3)*.070),Y-(-.075+np.clip((.318-ZZ)/.622,0,1.3)*.120))<.034)
quilt=lea*trunk*(~onbal)*(~onbelt)*(~bag)*(~yoke)*(~placket)*(~swordm); quilt=blur(quilt.astype(np.float32),2)*(lea>.3)
lea=np.clip(lea-quilt,0,1)
# heights, in metres
ang=np.arctan2(X,-(Y-.02)*1.15); aa=ang*.150; u,w=(aa+ZZ*.62)/.047,(aa-ZZ*.62)/.047
seam=np.minimum(abs(u-np.round(u)),abs(w-np.round(w)))
puff=1-(1-s_(0,.42,seam))**1.0; puff=np.sqrt(np.clip(puff,0,1))
n1,n2,n3=noise(16,1),noise(55,2),noise(110,7,oc=2)
crest=lambda v:(1-abs(2*v-1))**3
# the sleeves: folds run round the arm, deeper at the elbow
el_=MJ["el"]; U2=nr(MJ["wr"]-MJ["sh"]); al_t=(AX-el_[0])*U2[0]+(Y-el_[1])*U2[1]+(ZZ-el_[2])*U2[2]
sx,sy,sz_=AX-el_[0]-al_t*U2[0],Y-el_[1]-al_t*U2[1],ZZ-el_[2]-al_t*U2[2]; aang=np.arctan2(sy,sx*U2[2]*-1+sz_*U2[0])
wob=noise(9,21,oc=2); sl=AX>.13
fold=np.where(sl&(ZZ>.15),crest(.5+.5*np.sin(al_t*52+2.6*np.sin(aang+1)+1.5*np.sin(2*aang+al_t*25)+15*wob))*s_(.30,.72,noise(13,44,oc=2))*(.55+.45*s_(.16,.02,abs(al_t+.02))),crest(.5+.5*np.sin(ang*11+7*wob))*s_(.06,-.20,ZZ))
weave=np.sin(2*np.pi*np.where(sl&(ZZ>.15),al_t,ZZ)/.0046)*np.sin(2*np.pi*np.where(sl&(ZZ>.15),aang*.055,ang*.17)/.0046)
grain=noise(260,31,oc=2); HH=np.zeros_like(X)
HH+=quilt*(.0062*puff+.00010*weave); HH+=shirt*(.0060*fold+.0026*crest(noise(24,12,oc=2))+.00009*weave); HH+=(grn+pants)*(.00008*weave)+grn*.0016*crest(noise(40,14)); HH+=lea*(.0012*grain+.0011*n3)
# thread: dashes beside every edge
thread=np.zeros_like(X); dash=lambda q,p=.0118:abs((q/p)%1-.5)<.33
def sew(d,along,where): 
    global thread; thread=np.maximum(thread,np.where(where&dash(along),s_(.0021,.0010,abs(d)),0))
tb=np.where(front,X*1.547,X*1.366)
for e_ in(-1,1):
    sew(bal-e_*(balw-.0062),tb,onbal&(abs(ang)<9)); sew(abs(ZZ-.215)*1.-.0268,ang*.165,onbelt&(AX<.19)&~swordm)
    sew(X-e_*.0165,ZZ,placket)
ua=(AX-el_[0]); u2=nr(MJ["wr"]-MJ["el"]); ft_=(AX-el_[0])*u2[0]+(Y-el_[1])*u2[1]+(ZZ-el_[2])*u2[2]; fx=np.arctan2(Y-el_[1]-ft_*u2[1],(AX-el_[0]-ft_*u2[0])*-u2[2]+(ZZ-el_[2]-ft_*u2[2])*u2[0])
arm_=(AX>.30)&(ZZ<.33)
for q_ in(.062,.196): sew(ft_-q_,fx*.046,arm_)
thread=thread*lea*(1-brass); HH+=thread*.0011
# the slopes of it, in the picture's own directions
def slope(ax_):
    d=(np.roll(HH,-1,ax_)-np.roll(HH,1,ax_)); l=np.sqrt(sum((np.roll(q,-1,ax_)-np.roll(q,1,ax_))**2 for q in(X,Y,ZZ))); g=d/np.maximum(l,2e-4); g[(l>.006)|(l<1e-4)]=0; return np.clip(g,-1.1,1.1)
gu,gv=slope(1),slope(0)
# paint
def fab(h,amt=.45,sd=8,stain="#2a2219"):
    c0=lin(h)[None,None]*(1+.0*X[...,None]); k=(s_(.46,.76,noise(11,sd))*amt)[...,None]; c0=c0*(1-k)+lin(stain)*k; return c0*(.84+.32*n2[...,None])
lin=lambda h:np.array([((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in(1,3,5)],np.float32)
soft_=brush(al,5); sl_=soft_@np.array([.2126,.7152,.0722],np.float32)
def rel(m,lo=.45,hi=1.7):  # light and dark of the original, calmed
    return np.clip(sl_/max(float((sl_*m).sum()/max(m.sum(),1)),1e-3),lo,hi)[...,None]
c=np.zeros_like(al)
qc=fab("#675b45",.40); k=(s_(.10,.0,seam)*.72)[...,None]; qc=qc*(1-k)+lin("#17120c")*k; qc*=(.72+.42*puff)[...,None]
c+=qc*quilt[...,None]
sh=fab("#a3957a",.42,9)*(.80+.30*fold[...,None]+.05*weave[...,None]); hemz=(mail>.5)*(ZZ<-.10)*s_(-.15,-.19,ZZ); sh*=(1-.45*hemz)[...,None]; c+=sh*shirt[...,None]
lc=lin("#523421")*(.60+.50*n1+.34*grain)[...,None]*(.45+.55*rel(lea)); dark=(onbelt*.25+arm_*.10+(ZZ<-.45)*.22)[...,None]; lc=lc*(1-dark)+lin("#271a12")*dark*1.4
c+=lc*lea[...,None]; c+=fab("#5c1d16",.45,5,"#1f0c09")*(.35+.65*rel(grn))*(.82+.30*n1[...,None])*grn[...,None]
c+=fab("#3b362d",.45,4)*(.5+.5*rel(pants))*pants[...,None]
c+=lin("#77726b")*rel(silver,.3,1.8)*silver[...,None]
# the face: his own, painted in calmer planes, with our ruddy skin, strong brows and beard, clear eyes
hm=HEAD; rl=lum; sm_=around(al*(skin>.5)[...,None],hm&(skin>.5),.0016,1.9); tone=sm_@np.array([.2126,.7152,.0722],np.float32); fine=around(lum,hm&(skin>.5),.0009,1.0)
k=s_(.011,.019,np.hypot(AX-.0315,(ZZ-.8145)*1.35))*s_(.0235,.0300,np.hypot(AX*.92,(ZZ-.7475)*3)); k=np.where(HEAD,k*.85,0)[...,None]; f2=al*(1-k)+np.where(tone[...,None]>1e-4,sm_,al)*k
sk=f2*np.array([.80,.66,.56],np.float32); sk0=sk
rud=np.clip(np.exp(-((AX-.045)/.020)**2-((ZZ-.787)/.016)**2)*.55+np.exp(-(AX/.013)**2-((ZZ-.783)/.016)**2)*.6+(ZZ<.1)*.15,0,1)*(Y<.1); blot=s_(.45,.72,noise(30,6))*.20
k=np.clip(rud*.42+blot,0,.6)[...,None]; sk=sk*(1-k)+sk*np.array([1.06,.70,.60],np.float32)*k
face=HEAD&(Y<.03); ref=float(np.median(tone[face&(ZZ>.785)&(ZZ<.80)&(skin>.9)])); print("## skin",ref)
wb=(noise(60,77,oc=2)-.5)*.012; top=np.interp(AX,[0,.012,.026,.045,.060,.072],[.7665,.7680,.7620,.7600,.775,.800])+wb*.6; low_=np.interp(Y,[-.10,-.05,.0,.03],[.694,.690,.700,.735])-wb*.5
lips=np.hypot(X/.0235,(ZZ-.7480)/.0062); beard=s_(.0025,-.0030,ZZ-top)*s_(-.004,.005,ZZ-low_)*s_(.95,1.25,lips)*HEAD*s_(.055,.030,Y)
beard*=.55+.45*s_(1.0,.55,np.where(tone>0,tone,ref)/ref)*1.0; beard*=np.where((abs(X)<.006)&(ZZ>.757),.75,1)
strand=.75+.5*(.5+.5*np.sin(X*1500+6*np.sin(ZZ*150)+5*n2))
k=np.clip(beard*.95,0,.93)[...,None]; sk=sk*(1-k)+lin("#33231a")*strand[...,None]*k
sk*=1; c+=sk*skin[...,None]
brow=face*(AX>.012)*(AX<.062)*s_(.8195,.8225,ZZ)*(ZZ<.840)*s_(.80,.45,fine/ref)
hl=np.clip((.5*sl_+.5*lum)/max(float((sl_*hair).sum()/max(hair.sum(),1)),1e-3),.15,2.2); hc=lin("#3a281c")*(hl**1.5)[...,None]*1.05; c+=hc*hair[...,None]
c=c*(1-.62*brow[...,None])+lin("#2a1c13")*.62*brow[...,None]
iris=face&(Y<0); ir=s_(.0072,.0055,np.hypot(AX-.0315,ZZ-.8142))*iris*s_(.02,.06,lum)*s_(.45,.30,lum); c=c*(1-.55*ir[...,None])+np.array([.20,.40,.42],np.float32)*(lum[...,None]*2.0+.05)*.7*ir[...,None]
bm=(brass*(1-ir)*(ZZ<.66))[...,None]; c=c*(1-bm)+lin("#94773f")*rel(brass,.3,1.8)*bm
# worn edges, dirt in the hollows, mud from below
ao,pt=ed[...,0],ed[...,1]
edge=s_(.515,.56,pt)*lea; c=c*(1-.55*edge[...,None])+lin("#8a6038")*.55*edge[...,None]
c=c*(1-thread[...,None])+lin("#b39a6c")*thread[...,None]
c*=(1-.55*s_(.85,.35,ao)*(1-.6*skin))[...,None]
mud=(1-skin)*np.clip(s_(-.55,-.95,ZZ)*.75*(.35+.9*n1),0,.8); c=c*(1-mud[...,None])+lin("#4a3b29")*(.55+.5*n2[...,None])*mud[...,None]
c*=(1-.16*s_(.4,.85,n1)*(1-skin))[...,None]
say("colours")
srgb=lambda v:np.where(v<=.0031308,v*12.92,1.055*np.clip(v,1e-6,1)**(1/2.4)-.055)
ro=mr[...,1]*(metal>.3)+(metal<=.3)*.8; ro=ro*(1-lea)+np.clip(.62+.2*n2,.55,.85)*lea; ro=ro*(1-shirt)+.92*shirt; ro=ro*(1-quilt)+.90*quilt; ro=ro*(1-grn)+.92*grn; ro=ro*(1-skin)+.60*skin; ro=ro*(1-hair)+.80*hair; ro=np.clip(ro+.2*mud,.35,1)
mt=np.clip(mr[...,2]*silver+brass*.85,0,1)*(1-mud)*(1-skin)*(1-hair)
nm=np.load(W+"/map_normal.npy").astype(np.float32); d=nm*2-1
calm=lambda r:np.stack([box(d[...,i],r) for i in range(3)],-1)
k=np.clip(shirt+quilt,0,1)[...,None]; d14=calm(14); d[...]=d*(1-k)+np.stack([d14[...,0]*.6,d14[...,1]*.6,d14[...,2]],-1)*k; del d14
k=(np.clip(skin+.5*lea+.6*grn+.5*pants,0,1)*(1-ir))[...,None]; d4=calm(4); d=d*(1-k)+d4*k; del d4
d/=np.maximum(np.linalg.norm(d,axis=-1,keepdims=True),1e-4); h_=(.35*hair)[...]; d[...,0]*=1+h_; d[...,1]*=1+h_
z_=np.maximum(d[...,2],.25); d[...,0]=d[...,0]/z_-gu; d[...,1]=d[...,1]/z_-gv; d[...,2]=1; d/=np.linalg.norm(d,axis=-1,keepdims=True); nm=d*.5+.5
# the quilts and folds also stand out of the body a little
dh=np.zeros(n); np.add.at(dh,L,box(HH,3)[px[:,1],px[:,0]]); dh/=np.maximum(ct,1); vn=np.empty(n*3,np.float32); me.vertices.foreach_get("normal",vn); vn=vn.reshape(-1,3); yk=ss(.475,.53,z)*(ax>.075)*ss(.66,.62,z)*(1-green)*((vc[:,2]/np.maximum(vc[:,0],1e-3))<.52)*ss(.42,.36,ax); yk=soft(yk,4); N=N+vn*(dh*.6-.017*yk)[:,None]; me.vertices.foreach_set("co",N.astype(np.float32).ravel()); me.update()
def save(name,a,space):
    h,w=a.shape[:2]; im=bpy.data.images.new(name,w,h,alpha=False); im.pixels.foreach_set(np.concatenate([np.clip(a,0,1),np.ones((h,w,1),np.float32)],-1).astype(np.float32).ravel())
    p=f"{W}/{name}.jpg"; im.filepath_raw=p; im.file_format="JPEG"; im.save(quality=94); bpy.data.images.remove(im); im=bpy.data.images.load(p); im.name=name; im.colorspace_settings.name=space; return im
orm=np.stack([np.clip(.35+.65*ao,0,1)*(1-.45*quilt*s_(.12,0,seam)),ro,mt],-1); orm=orm.reshape(S2,2,S2,2,3).mean((1,3))
I=(save("cr_adventurer_albedo",srgb(np.clip(c,0,1)),"sRGB"),save("cr_adventurer_orm",orm,"Non-Color"),save("cr_adventurer_normal",nm,"Non-Color"))
m=bpy.data.materials.new("cr_adventurer"); m.use_backface_culling=False; nt=m.node_tree; b=nt.nodes["Principled BSDF"]
tx=[]
for i in I: q=nt.nodes.new("ShaderNodeTexImage"); q.image=i; tx.append(q)
nt.links.new(tx[0].outputs[0],b.inputs["Base Color"]); sp=nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tx[1].outputs[0],sp.inputs[0]); nt.links.new(sp.outputs["Green"],b.inputs["Roughness"]); nt.links.new(sp.outputs["Blue"],b.inputs["Metallic"])
nq=nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tx[2].outputs[0],nq.inputs["Color"]); nt.links.new(nq.outputs[0],b.inputs["Normal"])
me.materials.clear(); me.materials.append(m); ob.name="Body"; say("textures")
if "kit" in sys.argv:  # hands, trousers and boots for the people
    me.calc_loop_triangles(); k_=np.clip(np.stack([pants,lea,skin,brass],-1),0,1); nt_=len(me.loop_triangles); Fc=np.empty(nt_*3,np.int32); Lp=np.empty(nt_*3,np.int32)
    me.loop_triangles.foreach_get("vertices",Fc); me.loop_triangles.foreach_get("loops",Lp); al_=srgb(np.clip(c,0,1)); np.savez(W+"/kit.npz",v=N.astype(np.float32),f=Fc.reshape(-1,3),uv=U[Lp].reshape(-1,3,2),mask=k_[::2,::2].astype(np.float16),col=np.clip(c[::2,::2],0,1).astype(np.float16),shade=rel(pants)[::2,::2,0].astype(np.float16),lum=np.clip(lum[::2,::2],0,1).astype(np.float16))
    Z_=N[:,2]
    for q_ in np.arange(.95,1.55,.04):
        t_=(abs(Z_-q_)<.012)&(Wt[:,[i for i,nm in enumerate(names) if "arm" in nm or "hand" in nm]].sum(1)<.3); print("## trunk %.2f half %.3f front %.3f back %.3f"%(q_,np.percentile(abs(N[t_,0]),98),N[t_,1].min(),N[t_,1].max()))
    for q_ in(1.35,1.25,1.15,1.0,.92):
        t_=(abs(Z_-q_)<.01)&(Wt[:,[i for i,nm in enumerate(names) if "arm" in nm or "hand" in nm]].sum(1)>.8)&(N[:,0]>0); print("## arm %.2f x %.3f..%.3f y %.3f..%.3f"%(q_,N[t_,0].min(),N[t_,0].max(),N[t_,1].min(),N[t_,1].max()))
    sys.exit()
# --- buckled straps down the front; our own fur and red cloak
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bv=BVHTree.FromObject(ob,bpy.context.evaluated_depsgraph_get())
def simple(nm_,col,ro_,mt_):
    m_=bpy.data.materials.new(nm_); q=m_.node_tree.nodes["Principled BSDF"]; q.inputs["Base Color"].default_value=(*[float(v) for v in lin(col)],1); q.inputs["Roughness"].default_value=ro_; q.inputs["Metallic"].default_value=mt_; return m_
MS,MB=simple("cr_adv_strap","#33211a",.72,0),simple("cr_adv_brass","#9a7a3e",.42,.85)
VV,FF,FM=[],[],[]
def touch(x_,z_,o=0): 
    h_=bv.ray_cast(Vector((x_,-1,z_)),Vector((0,1,0)))[0]; return np.array(h_)+V(0,-o,0)
def tube(pts,hw,th_,mat_,closed=False,k_=8):
    b0=len(VV); m_=len(pts)
    for i,p_ in enumerate(pts):
        t_=nr(pts[(i+1)%m_]-pts[i-1] if closed else pts[min(i+1,m_-1)]-pts[max(i-1,0)]); o_=V(0,-1,0); o_=nr(o_-t_*(o_@t_)); s0=np.cross(t_,o_); e0=.55 if (not closed and i in(0,m_-1)) else 1
        for j in range(k_): a_=2*math.pi*(j+.5)/k_; ca,sa=math.cos(a_),math.sin(a_); VV.append(p_+s0*hw*e0*np.sign(ca)*abs(ca)**.45+o_*th_*np.sign(sa)*abs(sa)**.6)
    for i in range(m_ if closed else m_-1):
        for j in range(k_): FF.append((b0+i*k_+j,b0+i*k_+(j+1)%k_,b0+((i+1)%m_)*k_+(j+1)%k_,b0+((i+1)%m_)*k_+j)); FM.append(mat_)
    if not closed: FF.extend([tuple(range(b0,b0+k_))[::-1],tuple(range(b0+(m_-1)*k_,b0+m_*k_))]); FM.extend([mat_]*2)
for z_ in(1.300,1.252,1.204):
    tube([touch(q,z_,.0035) for q in np.linspace(-.050,.054,9)],.0092,.0036,0)
    q=touch(-.020,z_,.0080); tube([q+V(a_*.0115,0,b_*.0140) for a_,b_ in((-1,-.8),(-.8,-1),(.8,-1),(1,-.8),(1,.8),(.8,1),(-.8,1),(-1,.8))],.0026,.0026,1,True,6)
    tube([q+V(-.010,-.0008,0),q+V(.0125,-.0014,0)],.0016,.0016,1,False,6)
sm=bpy.data.meshes.new("Straps"); sm.from_pydata([tuple(map(float,q)) for q in VV],[],FF); sm.materials.append(MS); sm.materials.append(MB); sm.polygons.foreach_set("material_index",FM); sm.polygons.foreach_set("use_smooth",[True]*len(FF)); so=bpy.data.objects.new("Straps",sm); sc.collection.objects.link(so)
gi={g.index:g.name for g in ob.vertex_groups}
for v_ in sm.vertices:
    _,_,fi,_=bv.find_nearest(v_.co); 
    for g in me.vertices[me.polygons[fi].vertices[0]].groups: (so.vertex_groups.get(gi[g.group]) or so.vertex_groups.new(name=gi[g.group])).add([v_.index],g.weight,"REPLACE")
# --- skeleton, clips, file
before=set(bpy.data.objects); acts=set(bpy.data.actions)
bpy.ops.import_scene.gltf(filepath="/Users/tomashynek/Claude/oathless/assets/source_models/hero/wanderer.gltf")
new_=set(bpy.data.objects)-before; ck=next(o for o in new_ if o.type=="MESH" and o.name.startswith("Cloak")); M_=ck.matrix_world.copy(); ck.parent=None; ck.matrix_world=M_; ck.modifiers.clear()
for o in new_-{ck}: bpy.data.objects.remove(o)
for a_ in set(bpy.data.actions)-acts: bpy.data.actions.remove(a_)
bpy.context.view_layer.objects.active=ck; ck.select_set(True); bpy.ops.object.transform_apply(); ck.name="Cloak"
for v_ in ck.data.vertices:
    p_=np.array(v_.co[:]); w_=float(ss(1.31,1.41,p_[2])); q_=V(0,.02,1.40); p_=p_+w_*((p_-q_)*V(.105,.10,.16)+V(0,0,.020)); p_[1]+=.016*float(ss(.02,.09,p_[1]))*(1-.5*w_)-.006*float(ss(-.02,-.09,p_[1])); v_.co=p_
CO=np.array([v.co[:] for v in ck.data.vertices]); print("## cloak",CO.min(0).round(3),CO.max(0).round(3),len(ck.vertex_groups))
arm=H.make_armature(); print("## bones missing",[g.name for g in ck.vertex_groups if g.name not in arm.data.bones])
for o in(ob,so,ck): o.parent=arm; o.modifiers.new("rig","ARMATURE").object=arm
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
for nm_,yaw,zc,sl in(("front",-24,.93,1.98),("side",62,.93,1.98),("back",158,.93,1.98),("rest",0,.93,1.98),("close",-20,1.5,.85),("face",-18,1.69,.40)):
    if nm_=="rest": arm.data.pose_position="REST"
    else: arm.data.pose_position="POSE"
    a_=math.radians(yaw); d=Vector((math.sin(a_),-math.cos(a_),.08)).normalized(); tt=Vector((0,0,zc)); co.location=tt+d*6; co.rotation_euler=(-d).to_track_quat("-Z","Y").to_euler(); cam.ortho_scale=sl; sc.render.filepath=f"{W}/p_{nm_}.png"; bpy.ops.render.render(write_still=True)
say("pictures")
