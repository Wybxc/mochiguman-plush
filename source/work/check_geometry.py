import mochi_core as m
import numpy as np, json
from collections import defaultdict
from math import pi

def weighted_q(a,w,q):
    order=np.argsort(a); a=a[order]; w=w[order]
    c=np.cumsum(w)
    return float(np.interp(q*c[-1],c,a))

def metric(panel):
    UV=np.array(panel.flat,float); V=np.array(panel.verts,float); F=np.array(panel.faces,int)
    U=UV[F]; X=V[F]
    A=np.stack((U[:,1]-U[:,0],U[:,2]-U[:,0]),axis=2)
    B=np.stack((X[:,1]-X[:,0],X[:,2]-X[:,0]),axis=2)
    W=np.abs(np.linalg.det(A))*0.5
    good=W>1e-8
    D=B[good]@np.linalg.inv(A[good]); W=W[good]
    sv=np.linalg.svd(D,compute_uv=False)
    err=np.max(np.abs(sv-1),axis=-1)*100
    area=np.prod(sv,axis=-1)
    return dict(weights=W, error=err, area=area, low=sv[:,1], high=sv[:,0], degenerate=np.sum(~good))

def summarize(stats):
    cat=lambda k:np.concatenate([p[k] for p in stats])
    w=cat('weights'); err=cat('error'); area=cat('area')
    return {'area_2d_mm2':round(float(w.sum()),3),'mean_area_change_pct':round(float((np.average(area,weights=w)-1)*100),3),
            'area_ratio_p05':round(weighted_q(area,w,.05),4),'area_ratio_p95':round(weighted_q(area,w,.95),4),
            'length_dev_p95_pct':round(weighted_q(err,w,.95),3),
            'length_dev_p99_pct':round(weighted_q(err,w,.99),3),
            'length_dev_max_pct':round(float(np.max(err)),3),'pct_area_over10':round(float(w[err>10].sum()/w.sum()*100),3),
            'pct_area_over15':round(float(w[err>15].sum()/w.sum()*100),3),
            'degenerate':int(sum(p['degenerate'] for p in stats))}

def crossed(p):
    # Proper self intersections (adjacent edges omitted); no duplicate vertices.
    def orient(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    found=[]
    for i,a in enumerate(p):
        b=p[(i+1)%len(p)]
        for j in range(i+2,len(p)):
            if i==0 and j==len(p)-1: continue
            c=p[j];d=p[(j+1)%len(p)]
            if max(a[0],b[0])+1e-9 < min(c[0],d[0]) or max(c[0],d[0])+1e-9 < min(a[0],b[0]) or max(a[1],b[1])+1e-9 < min(c[1],d[1]) or max(c[1],d[1])+1e-9 < min(a[1],b[1]): continue
            if orient(a,b,c)*orient(a,b,d)<-1e-11 and orient(c,d,a)*orient(c,d,b)<-1e-11: found.append((i,j))
    return found

def point_segment(p,a,b):
    t=m.clamp(m.dot(m.sub(p,a),m.sub(b,a))/max(m.EPS,m.dot(m.sub(b,a),m.sub(b,a))))
    return m.dist(p,m.mix(a,b,t))

def seam_allowance(pid):
    p=m.PIECES[pid][1]; q=m.cut_outline(pid)
    # distance from stitch segment midpoints to nearest cut edge; midpoints avoid miter corners.
    d=[]
    for i,a in enumerate(p):
        b=p[(i+1)%len(p)]
        c=m.mix(a,b,.5)
        d.append(min(point_segment(c,u,q[(j+1)%len(q)]) for j,u in enumerate(q)))
    return min(d),max(d)

def compute():
    panels=m.assembled_panels()
    xyz=np.concatenate([np.array(p.verts) for p in panels])
    P=defaultdict(list)
    for p in panels:
        P[p.pid].append(metric(p))
    summary={k:summarize(v) for k,v in P.items()}
    print('3D bbox',xyz.min(axis=0),xyz.max(axis=0),xyz.ptp(axis=0) if hasattr(xyz,'ptp') and np.__version__.startswith('1.') else np.ptp(xyz,axis=0))
    print('per pattern distortion')
    for k,s in summary.items(): print(k,s)
    print('self intersections and SA:')
    offset_summary={}
    for k in m.PIECES:
        p=m.PIECES[k][1]; q=m.cut_outline(k)
        o={'seam_cross':len(crossed(p)),'cut_cross':len(crossed(q))}
        if m.PIECES[k][4]: o.update({'SA_min_max':list(map(lambda x:round(x,4),seam_allowance(k)))})
        print(k,o); offset_summary[k]=o
    # Minimum distance to face seam of appliqué outer paths.
    eye_clear={}
    for side in (-1,1):
        E=m.ellipse(side*m.EYE_X,m.EYE_V,m.EYE_RADII[0],m.EYE_RADII[0],180)
        d=min(point_segment(pt,a,m.A1_OUT[(i+1)%len(m.A1_OUT)]) for pt in E for i,a in enumerate(m.A1_OUT))
        eye_clear[str(side)]=round(d,2)
    print('eye min clearance',eye_clear)
    result={'version':'V3.2 geometry; no physical simulation or sewing test',
        'world_bbox_mm':[xyz.min(axis=0).tolist(),xyz.max(axis=0).tolist()],
        'head_bbox_mm':[np.min(np.concatenate([np.array(p.verts) for p in panels if p.pid in ('A1','A2','B1','B2','B3')]),axis=0).tolist(),
                        np.max(np.concatenate([np.array(p.verts) for p in panels if p.pid in ('A1','A2','B1','B2','B3')]),axis=0).tolist()],
        'pair_lengths_mm':[dict(a=a,b=b,length_a=round(l,5),length_b=round(r,5),absdiff=round(abs(l-r),5),note=n) for a,b,l,r,n in m.matching_lengths()],
        'distortion':summary,'offset_outline_check':offset_summary,
        'eye_clearance_mm':eye_clear,
        'mesh_counts':{'panels':len(panels),'vertices':sum(len(p.verts) for p in panels),'triangles':sum(len(p.faces) for p in panels)}}
    print(result['mesh_counts']);return result

if __name__=='__main__':
    import pathlib
    result=compute()
    pathlib.Path('work/geometry_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
