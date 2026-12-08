"""Resample the actual V3.2 net-seam 2D patterns; weld paired stitches only.
Each face retains its own planar, unstretched coordinates after the weld.
Units: mm. No seam allowance is included in the membrane.
"""
from dataclasses import dataclass
from math import ceil
from collections import defaultdict
import numpy as np
import mochi_core as m

@dataclass
class Piece:
    pid:str
    xy:np.ndarray
    xyz:np.ndarray
    faces:np.ndarray
    rowids:list
    rows:np.ndarray
    aux:dict

def connect(a,b,fa,fb,faces):
    if len(a)==1:
        for j in range(len(b)-1):faces.append((a[0],b[j+1],b[j]))
    elif len(b)==1:
        for j in range(len(a)-1):faces.append((a[j],a[j+1],b[0]))
    else:
        i=j=0
        # zipper strip, connect nearer parametric progress across adjacent rows
        while i<len(a)-1 or j<len(b)-1:
            if j==len(b)-1 or (i<len(a)-1 and fa[i+1]<fb[j+1]-1e-10):
                faces.append((a[i],a[i+1],b[j]));i+=1
            else:
                faces.append((a[i],b[j+1],b[j]));j+=1

def strip(pid,rows,vals,flat,world,res,expected,extras={}):
    XY=[];X=[];F=[];ids=[];frs=[]
    for s in rows:
        lo,hi=vals(s)
        # Use near-uniform point spacing in the actual rest material.
        L=m.dist(flat(lo,s),flat(hi,s))
        n=max(1,int(round(L/res)))
        fs=[.5] if hi-lo<1.e-6 else list(np.linspace(0,1,n+1))
        r=[]
        for f in fs:
            u=m.lerp(lo,hi,float(f))
            r.append(len(X));XY.append(flat(u,s));X.append(world(u,s))
        if ids:connect(ids[-1],r,frs[-1],fs,F)
        ids.append(r);frs.append(fs)
    X=np.array(X,float);XY=np.array(XY,float);F=np.array(F,int)
    if callable(expected):
        want=np.array([expected(v) for v in X[F].mean(axis=1)],float)
    else:want=np.asarray(expected,float)
    normal=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]])
    if np.sum(normal*want)<0:F=F[:,[0,2,1]]
    return Piece(pid,XY,X,F,ids,np.array(rows),extras)

def build_head(res=4.5):
    # All five panels share the sampled arclength variable at their matching edges.
    rows=np.linspace(0,m.HEAD_SEAM,ceil(m.HEAD_SEAM/res)+1)
    out=[]
    for pid in ('B1','A1','B3','A2','B2'):
        # input width parameter is a fraction; collapse tips by zero extent.
        def extent(s,pid=pid):return (.5,.5) if m.gore_width(pid,s)<1e-6 else (0.,1.)
        out.append(strip(pid,rows,extent,lambda f,s,pid=pid:m.gore_flat(pid,s,f),
            lambda f,s,pid=pid:m.gore_world(pid,s,f),res,lambda p:(0.,p[1],p[2]-m.HEAD_Z)))
    return out

def ear_selection(res):
    # Select shared rows on the ORIGINAL sampled contour, not interpolated guesses.
    u=np.array(m.EAR_R_S); v=np.array(m.EAR_L_S)
    progress=(u+(v[0]-v))/2
    choices=[0]
    for i in range(1,len(progress)-1):
        if progress[i]-progress[choices[-1]]>=res:choices.append(i)
    if progress[-1]-progress[choices[-1]]<.4*res and len(choices)>1:choices.pop()
    choices.append(len(progress)-1)
    return choices

def improve_ear_piece(piece,res):
    # Preserve the exact sampled seam polygon, but remove clustered internal
    # row points near the round tip and recompute a Delaunay triangulation.
    # The initial row triangulation can produce nearly-flat acute triangles.
    from scipy.spatial import Delaunay
    rows=piece.rowids
    bids=rows[0]+[q[-1] for q in rows[1:]]+[q[0] for q in rows[-2:0:-1]]
    assert len(set(bids))==len(bids)
    xy=piece.xy;bd=xy[bids];chosen=bids[:];bs=set(bids)
    a=bd;b=np.roll(bd,-1,axis=0);edge=b-a;d2=np.maximum(np.sum(edge*edge,axis=1),1e-12)
    candidates=[i for i in range(len(xy)) if i not in bs]
    # Prefer actual interior vertices near the centre of the panel first.
    def dist_to_border(point):
        t=np.clip(np.sum((point-a)*edge,axis=1)/d2,0,1)
        return float(np.min(np.linalg.norm(point-a-t[:,None]*edge,axis=1)))
    border_dist={i:dist_to_border(xy[i]) for i in candidates}
    for i in sorted(candidates,key=lambda i:-border_dist[i]):
        if border_dist[i]<.47*res:continue
        if np.min(np.linalg.norm(xy[chosen]-xy[i],axis=1))<.66*res:continue
        chosen.append(i)
    newxy=xy[chosen]; newxyz=piece.xyz[chosen]
    tris=Delaunay(newxy).simplices
    cents=newxy[tris].mean(axis=1);inside=np.zeros(len(cents),bool)
    for (x0,y0),(x1,y1) in zip(a,b):
        if abs(y1-y0)<1e-12:continue
        val=((y0>cents[:,1])!=(y1>cents[:,1])) & (cents[:,0] < (x1-x0)*(cents[:,1]-y0)/(y1-y0)+x0)
        inside^=val
    F=tris[inside]
    old=xy[piece.faces];ou=old[:,1]-old[:,0];ov=old[:,2]-old[:,0]
    sign=np.sign(np.sum(ou[:,0]*ov[:,1]-ou[:,1]*ov[:,0]))
    X=newxy[F];u=X[:,1]-X[:,0];v=X[:,2]-X[:,0]
    fsign=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    bad=fsign*sign<0;F[bad]=F[bad][:,[0,2,1]]
    # Constrained boundary check: discard only triangles outside the polygon.
    ec=defaultdict(int)
    for tri in F:
        for j in range(3):ec[tuple(sorted((int(tri[j]),int(tri[(j+1)%3]))))]+=1
    actual={e for e,n in ec.items() if n==1}
    expected={tuple(sorted((j,(j+1)%len(bids)))) for j in range(len(bids))}
    if actual!=expected:raise ValueError(f"{piece.pid}: boundary triangulation failed, missing {len(expected-actual)}")
    remap={q:i for i,q in enumerate(chosen)}
    rids=[[remap[q] for q in row if q in remap] for row in rows]
    return Piece(piece.pid,newxy,newxyz,F,rids,piece.rows,piece.aux)

def build_ear(index=1,res=1.9):
    mount=m.ear_mount(index);C,T,N,base=mount
    ix=ear_selection(res); rows=[m.EAR_ROWS[i] for i in ix]
    def extent(v):w,x=m.ear_ws(v);return x-w,x+w
    out=[]
    for front in (True,False):
        out.append(strip('C1-front' if front else 'C1-back',rows,extent,
            m.ear_flat,lambda x,v,fr=front:m.ear_face_map(x,v,mount,fr),res,(0,-1 if front else 1,0)))
    ss=[m.EAR_R_S[i] for i in ix]+[m.EAR_L_S[i] for i in ix[-2::-1]]
    centre=m.ear_face_plane(m.ear_ws(m.EAR_H/2)[1],m.EAR_H/2,mount)
    out.append(strip('C2',ss,lambda s:(-m.ear_band_w(s)/2,m.ear_band_w(s)/2),
        lambda y,s:m.ear_band_flat(s,y),lambda y,s:m.ear_band_map(y,s,mount),res,
        lambda p:(p[0]-centre[0],0.,p[2]-centre[2])))
    return [improve_ear_piece(p,res) for p in out]

def weld(pieces):
    X=[]; F=[];rest=[]; labels=[];keys={};loc=[]
    ranges={}
    for p in pieces:
        remap=[]
        for v in p.xyz:
            key=tuple(round(float(q),5) for q in v)
            if key not in keys:keys[key]=len(X);X.append(v.tolist())
            remap.append(keys[key])
        remap=np.array(remap,int)
        F.append(remap[p.faces]);rest.append(p.xy[p.faces])
        labels.extend([p.pid]*len(p.faces));loc.append(remap)
        ranges[p.pid]=remap
    X=np.array(X,float);F=np.vstack(F);R=np.vstack(rest);L=np.array(labels)
    edges=defaultdict(list)
    for i,tri in enumerate(F):
        for j in range(3):
            a,b=int(tri[j]),int(tri[(j+1)%3]);edges[tuple(sorted([a,b]))].append((i,a,b))
    bad=[(e,v) for e,v in edges.items() if len(v)!=2 or v[0][1:]==v[1][1:]]
    if bad:raise ValueError(f'nonmanifold or inconsistent {len(bad)} / {len(edges)} e.g. {bad[:4]}')
    u=R[:,1]-R[:,0];v=R[:,2]-R[:,0]
    ar=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])*.5
    if min(ar)<1e-7:raise ValueError(f'degenerate rest triangle {min(ar)}')
    volume=vol(X,F)
    if volume<0:F=F[:,[0,2,1]];R=R[:,[0,2,1]];volume=-volume
    if len(X)-len(edges)+len(F)!=2:raise ValueError('not a closed genus-zero shell')
    return {'X':X,'F':F,'rest':R,'labels':L,'pieces':pieces,'loc':loc,'range':ranges,
            'volume_mm3':volume,'area_mm2':float(ar.sum()),'edges':edges}

def vol(x,f):
    z=x[f];return np.einsum('ij,ij->i',z[:,0],np.cross(z[:,1],z[:,2])).sum()/6.

def pins_head(mesh):
    p=next(p for p in mesh['pieces'] if p.pid=='B3'); r=mesh['range']['B3']
    x,y=p.xy.T
    radius=(x/m.NECK_A)**2+(y/m.NECK_B)**2
    # Approximate support from neck joint: contact footprint, not whole head.
    ids=np.unique(r[radius<1.0])
    return ids

def ear_indices(mesh,index=1):
    p,q=mesh['pieces'][:2]
    f,b=mesh['loc'][:2]
    pins=np.unique(np.r_[f[p.rowids[0]],b[q.rowids[0]]])
    # Average matched C1 vertices at the lower 15-21 mm band, at the center.
    x=p.xy[:,0];v=p.xy[:,1];skew=np.array([m.ear_ws(float(a))[1] for a in v])
    ids=np.where((v>=15)&(v<=21)&(np.abs(x-skew)<6.5))[0]
    if len(ids)<2:
        dis=(v-18.)**2+(x-skew)**2
        ids=np.argsort(dis)[:6]
    mid_fr=mid_br=ids
    mount=m.ear_mount(index)
    support=np.r_[f[mid_fr],b[mid_br]]
    tip=np.array([f[p.rowids[-1][0]],b[q.rowids[-1][0]]])
    return pins,support,tip,mount

if __name__=='__main__':
    for label,builder,res in [('head',build_head,4.5),('ear',build_ear,1.9)]:
        pieces=builder(res=res);g=weld(pieces)
        print(label,len(g['X']),len(g['F']),g['volume_mm3']/1000,g['area_mm2'])
        for p in pieces:
            print('  ',p.pid,len(p.xy),len(p.faces))
        if label=='head':print('pins',len(pins_head(g)))
        else:print('pins',len(ear_indices(g)[0]))
