"""Geometric check of the closed-after-basting ear shell, not a cloth test."""
import sys, json, pathlib, importlib.util
import numpy as np
import mochi_core as m
from check_geometry import metric,summarize,crossed,seam_allowance

def ear_stats(panels,tag):
    pp=[p for p in panels if p.pid in ('C','C1','C2') and p.name.split()[1]==tag]
    f=next(p for p in pp if p.name.endswith('front'))
    b=next(p for p in pp if p.name.endswith('back'))
    th=float(np.max(np.linalg.norm(np.asarray(f.verts)-np.asarray(b.verts),axis=1)))
    # Weld only coincident seam vertices at 1e-5 mm.
    vs=[];fs=[]; table={}
    for panel in pp:
        remap=[]
        for xyz in panel.verts:
            key=tuple(round(float(q),5) for q in xyz)
            if key not in table:table[key]=len(vs);vs.append(xyz)
            remap.append(table[key])
        fs.extend(tuple(remap[i] for i in tri) for tri in panel.faces)
    edges={}
    for tri in fs:
        for a,b in zip(tri,tri[1:]+tri[:1]):
            k=tuple(sorted((a,b)));edges[k]=edges.get(k,0)+1
    nonman=sum(x!=2 for x in edges.values())
    xyz=np.asarray(vs);xyz-=xyz.mean(axis=0);tri=xyz[np.asarray(fs,int)]
    volume=np.sum(np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])))/6
    return {'side':tag,'panel_count':len(pp),'depth_mm':th,'closed_shell_volume_cm3':abs(float(volume))/1000,
            'signed_volume_mm3':float(volume),'nonmanifold_edges':nonman}

def run(previous=None):
    current=m.assembled_panels(False)
    out={'new':[ear_stats(current,x) for x in ('L','R')],
         'head_insert_root_mm':m.EAR_BASE,'gusset_max_net_width_mm':m.EAR_BAND_W,
         'ear_face_outer_net_mm':m.EAR_OUTER_LEN,
         'ear_pair_lengths_mm':[{'a':a,'b':b,'len_a':l,'len_b':r,'abs_diff':abs(l-r)} for a,b,l,r,n in m.matching_lengths() if a.startswith('C1')],
         'offset':{},'ear_mesh_distortion':{},'status':'Geometric closed shell after basting; interior capacity is approximate, not PP cotton required amount or verified upright stiffness.'}
    for pid in ('C1','C2','C3'):
        p=m.PIECES[pid][1];q=m.cut_outline(pid)
        out['offset'][pid]={'stitch_self_crossings':len(crossed(p)),'cut_self_crossings':len(crossed(q))}
        if m.PIECES[pid][4]:
            out['offset'][pid]['seam_allowance_range_mm']=seam_allowance(pid)
    for pid in ('C1','C2'):
        out['ear_mesh_distortion'][pid]=summarize([metric(p) for p in current if p.pid==pid])
    if previous:
        spec=importlib.util.spec_from_file_location('v3_old_core',str(previous));old=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=old;spec.loader.exec_module(old)
        out['previous']=[ear_stats(old.assembled_panels(False),x) for x in ('L','R')]
        # Non-ear assembled model vertices/faces/UVs must not change.
        oldmap={p.name:p for p in old.assembled_panels(False) if p.pid!='C'}
        newmap={p.name:p for p in current if p.pid not in ('C1','C2')}
        out['other_panels_exactly_equal']=set(oldmap)==set(newmap) and all(oldmap[k].verts==newmap[k].verts and oldmap[k].flat==newmap[k].flat and oldmap[k].faces==newmap[k].faces for k in oldmap)
        out['other_paper_geometry_equal']=all(old.PIECES[k][1]==m.PIECES[k][1] and old.cut_outline(k)==m.cut_outline(k) for k in old.PIECES if k!='C')
    print(json.dumps(out,ensure_ascii=False,indent=2))
    pathlib.Path('work/ear_check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
    run(pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else None)
