# distance field of the Meshy face (symmetric, from its clean side) round our head's middle
import bpy,sys,numpy as np,time
from mathutils.bvhtree import BVHTree
from mathutils import Vector
W=sys.argv[-1]; t0=time.time(); o=bpy.data.objects["Mesh_0"]; m=o.data; n=len(m.vertices)
P=np.load(W+"/P.npy"); tr=np.empty(len(m.loop_triangles)*3 or 1,np.int32); m.calc_loop_triangles(); tr=np.empty(len(m.loop_triangles)*3,np.int32); m.loop_triangles.foreach_get("vertices",tr); tr=tr.reshape(-1,3)
K=.967; Q=(P-np.array([0,.012,0]))*K+np.array([0,.014,.952*K]); print("## top",Q[:,2].max())
k=(Q[tr,2]>1.50).all(1)&(Q[tr,0]>-.012).all(1)&(np.abs(Q[tr,0])<.14).all(1); tr=tr[k]; u,i=np.unique(tr,return_inverse=True); v=Q[u]; tr=i.reshape(-1,3); print("## tris",len(tr))
h=np.array([0,-.012,1.675]); ray=BVHTree.FromPolygons(v.tolist(),tr.tolist())
f=lambda x,z:(ray.ray_cast(Vector((x,-1,z)),Vector((0,1,0)))[0] or [9,9,9])[1]
print("## front y rel h (z: x=0, .03, .045)"); 
for z in np.arange(1.56,1.81,.01): print("##  %.3f"%(z-h[2]),*["%.4f"%(f(x,z)-h[1]) for x in(.0005,.0305,.045,.055)])
SH=np.array([0,0,-.0305]); cell=.0015; lo=np.array([-.003,-.135,-.135]); dim=np.array([62,92,150]); g=np.stack(np.meshgrid(*[np.arange(d) for d in dim],indexing="ij"),-1).reshape(-1,3)*cell+lo
out=np.full(len(g),.02,np.float32); pts=g+h-SH
for a in range(len(pts)):
    c,nn,_,d=ray.find_nearest(pts[a],.03)
    if c is not None: out[a]=d if (pts[a]-np.array(c))@np.array(nn)>0 else -d
    else: out[a]=.03 if pts[a][1]-h[1]<-.06 else -.03
np.savez(W+"/face.npz",d=out.reshape(dim),lo=lo,cell=cell); print("## grid %.0fs"%(time.time()-t0))
