"""Optimise symmetric flat gore meshes against intrinsic 3D edge lengths.
Seam lengths receive a shared per-row target. Each final edge is then normalized
and resampled by exact 2D arclength so the paired marks match.
Requires NumPy + SciPy. No cloth simulation.
"""
import math,json,sys,time
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
import mochi_core_analytic as m

N=72; M=11
S=np.linspace(0,m.HEAD_SEAM/2,N+1)
F=np.linspace(.5,1,M+1)
# A single vertex at the tip.
def gid(i,j):return 0 if i==0 else 1+(i-1)*(M+1)+j
NV=1+N*(M+1)
def arrays(pid,side):
    V=np.zeros((NV,3));Q=np.zeros((NV,2))
    for i,s in enumerate(S):
        for j,f in enumerate(F):
            if i==0 and j>0:continue
            ix=gid(i,j);fu=f if side>0 else 1-f
            V[ix]=m.gore_world(pid,float(s),float(fu))
            Q[ix]=m.gore_flat(pid,float(s),float(f))
    Q[:,0]-=Q[0,0]
    return V,Q
edges={}
def edge(a,b,kind='regular',r=None):
    if a==b:return
    k=(min(a,b),max(a,b))
    if k not in edges or kind=='boundary':edges[k]=(kind,r)
tris=[]
for i in range(1,N+1):
    for j in range(M+1):
        kind='boundary' if j==M else 'regular'
        edge(gid(i-1,j),gid(i,j),kind,float(S[i]-S[i-1]))
    for j in range(M):edge(gid(i,j),gid(i,j+1))
    if i==1:
        for j in range(M):tris.append((0,gid(i,j),gid(i,j+1)))
    else:
        for j in range(M):
            a,b,c,d=gid(i-1,j),gid(i,j),gid(i,j+1),gid(i-1,j+1)
            edge(a,c,'diag');edge(b,d,'diag')
            tris.extend([(a,b,c),(a,c,d)])
edges_list=list(edges)
E=np.array(edges_list,int);idxA,idxB=E.T
TR=np.array(tris,int)
ix=np.full((NV,2),-1,int)
var=0; mid_ix=None
for i in range(1,N+1):
    for j in range(M+1):
        k=gid(i,j)
        if i==N:
            if mid_ix is None:mid_ix=var;var+=1
            ix[k,0]=mid_ix
        else:ix[k,0]=var;var+=1
        if j>0:ix[k,1]=var;var+=1
mask=ix>=0; vi=ix[mask]

def signed_area(P):
    a,b,c=P[TR[:,0]],P[TR[:,1]],P[TR[:,2]]
    return (b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])

def opt(pid):
    X,Q=arrays(pid,1);Y,_=arrays(pid,-1)
    l1=np.linalg.norm(X[idxB]-X[idxA],axis=1)
    l2=np.linalg.norm(Y[idxB]-Y[idxA],axis=1)
    rest=(l1+l2)/2
    weight=1/np.maximum(rest,.05)**2
    for i,k in enumerate(edges_list):
        typ,r=edges[k]
        if typ=='boundary':
            rest[i]=r
            weight[i]=80/(r*r)
        elif typ=='diag':weight[i]*=.60
    a0=signed_area(Q); orient=np.sign(a0); aref=np.maximum(1e-4,np.abs(a0))
    # Must be positive in this quadrant, use the initial winding.
    xx=np.zeros(var); counts=np.bincount(vi,minlength=var)
    xx=np.bincount(vi,weights=Q[mask],minlength=var)/counts
    def decode(q):
        p=np.zeros((NV,2));p[mask]=q[vi];return p
    def evaluate(q):
        p=decode(q);d=p[idxB]-p[idxA];ln=np.maximum(1e-10,np.linalg.norm(d,axis=1))
        rr=ln-rest
        val=np.dot(weight,rr*rr)
        dv=(2*weight*(1-rest/ln))[:,None]*d
        grad=np.zeros((NV,2));np.add.at(grad,idxB,dv);np.add.at(grad,idxA,-dv)
        # barrier for inverted or nearly collapsed triangles.
        a=signed_area(p)*orient; negative=np.minimum(0.,a-.12*aref)
        beta=5.
        val+=beta*np.sum((negative/aref)**2)
        da=2*beta*negative/(aref*aref)*orient
        t0,t1,t2=TR.T;v0,v1,v2=p[t0],p[t1],p[t2]
        g0=np.stack((v1[:,1]-v2[:,1],v2[:,0]-v1[:,0]),axis=1)*da[:,None]
        g1=np.stack((v2[:,1]-v0[:,1],v0[:,0]-v2[:,0]),axis=1)*da[:,None]
        g2=np.stack((v0[:,1]-v1[:,1],v1[:,0]-v0[:,0]),axis=1)*da[:,None]
        np.add.at(grad,t0,g0);np.add.at(grad,t1,g1);np.add.at(grad,t2,g2)
        return val,np.bincount(vi,weights=grad[mask],minlength=var)
    tick=time.time()
    print(pid,'start',evaluate(xx)[0],flush=True)
    sol=minimize(evaluate,xx,jac=True,method='L-BFGS-B',bounds=[(0.,None)]*var,
                options={'maxiter':8000,'ftol':1e-10,'gtol':2e-5,'maxcor':15,'maxls':40})
    P=decode(sol.x);print(pid,'end',sol.fun,sol.nit,sol.message,'time',time.time()-tick,flush=True)
    A=signed_area(P)*orient
    assert min(A)>0,('negative area',pid,min(A))
    arr=np.array([[P[gid(i,j)] for j in range(M+1)] for i in range(N+1)])
    assert np.all(np.diff(arr[1:,:,1],axis=1)>0),('non-monotonic v',pid)
    edge=arr[:,-1,:];lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(edge,axis=0),axis=1))]
    print(pid,'edge half before',lengths[-1],'target',m.HEAD_SEAM/2,'widthmax',arr[:,-1,1].max(),flush=True)
    scale=(m.HEAD_SEAM/2)/lengths[-1]
    arr*=scale;lengths*=scale
    arr[:,:,0]-=arr[-1,-1,0]
    return {'arc':lengths.tolist(),'xy':arr.tolist()}

if __name__=='__main__':
    result={}
    for pid in ('A1','B3'):result[pid]=opt(pid)
    Path('work/gore_optimized.json').write_text(json.dumps(result,separators=(',',':')),encoding='utf-8')
    print('saved')
