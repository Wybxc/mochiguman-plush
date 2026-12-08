"""Run the V3.2 net-pattern study and preserve simulation meshes and statistics."""
from pathlib import Path
import json, time, argparse
from dataclasses import asdict
import numpy as np
from equilibrium import *
from mesh_build import ear_indices,pins_head
ROOT=Path(__file__).resolve().parents[1];W=ROOT/'work'
out=W/'results';out.mkdir(exist_ok=True)
material=Material()
summary={'status':'Uncalibrated quasi-static calculation from V3.2 2D rest metrics and exact sewn constraints; not physical sewing certification.',
         'material_assumptions':asdict(material),'head':[],'ear':[],'resolution_check':[],'solver':'L-BFGS-B total potential energy equilibrium',
         'head_QA':{},'ear_QA':{},'notes':['Gravity uses approximate material plus distributed equivalent filling weight; fill mass held constant across pressure settings.',
         'Pressure is an air-like proxy for PP cotton. It is not a measured pressure or stuffing amount.',
         'All paired stitches are merged, seam allowance omitted, ear collision with the reference head uses an analytic contact penalty; no explicit cloth self-contact forces, post-solve intersection test required.',
         'C3 is approximated by an added effective rotational stiffness around the ear root, not a digitized felt layer.']}

def save_json(): (out/'results.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf8')
def pack_model(tag,model,states):
    extras={}
    for pid,r in model.mesh['range'].items():extras['panel_'+pid]=r
    np.savez_compressed(out/(tag+'.npz'),F=model.F,X0=model.X0,rest=model.R,labels=model.mesh['labels'],
                        pins=model.pin,**extras,**states)
def one_head(model,pa,initial=None,label=None,iters=1000):
    label=label or f'P{pa}'
    params={'pressure_pa':float(pa)}
    X,r=model.solve(params,initial,maxiter=iters,label=label)
    r['metrics']=head_result(model,X)
    print(label, 'iters',r['iterations'],'conv',r['optimizer_success'],'grad',r['gradient_max_N'],
          'V,H,D,waist,stretch',*[round(r['metrics'][k],3) for k in ['volume_cm3','height_mm','depth_mm','front_waist_pct','tension_p95_pct']],flush=True)
    return X,r
def one_ear(model,label,pa,root,gravity,force=(0,0,0),initial=None,iters=1200,volume_target=None):
    params={'pressure_pa':float(pa),'root_N_mm_rad':float(root),'gravity':list(gravity),'tip_force':list(force)}
    if volume_target is not None:params.update(volume_target=float(volume_target),bulk_pa=12000.)
    X,r=model.solve(params,initial,maxiter=iters,label=label)
    r['metrics']=ear_result(model,X)
    print(label,'iters',r['iterations'],'conv',r['optimizer_success'],'grad',r['gradient_max_N'],
        'V,thick,angle,y,axial,stretch',*[round(r['metrics'][k],3) for k in ['volume_cm3','max_matched_thickness_mm','tip_angle_frontback_deg','tip_y_mm','tip_height_along_ear_axis_mm','tension_p95_pct']],flush=True)
    return X,r

def main():
    # Choose pressures enclosing the intended head volume with a nominal sweep.
    h=make_head(5.,material);summary['head_QA']=h.qa
    summary['head_gradient_check_N']=h.verify_gradient(h.X0+np.random.default_rng(42).normal(0,.01,h.X0.shape),{'pressure_pa':150.})
    summary['head_initial']=head_result(h,h.X0)
    H={}
    for pa in [80,150,220,300,500]:
        X,r=one_head(h,pa,None,iters=1500)
        H[f'P{pa}']=X;summary['head'].append(r)
        pack_model('head',h,H);save_json()
    # Fine-resolution check at the mid pressure (4 mm vs 5 mm).
    hf=make_head(4.,material)
    X,r=one_head(hf,150,None,'Fine_P150',1800)
    r['QA']=hf.qa;summary['resolution_check'].append(r);pack_model('head_fine',hf,{'P150':X});save_json()
    # Ear: pressure sensitivity plus a fill-volume proxy near the design 20.1 cm3.
    e=make_ear(2.,material)
    summary['ear_QA']=e.qa;summary['ear_initial']=ear_result(e,e.X0)
    G=(0.,0.,-9.81);GT=(0.,9.81*.5,-9.81*np.sqrt(3)/2)
    summary['ear_gradient_check_N']=e.verify_gradient(e.X0+np.random.default_rng(5).normal(0,.01,e.X0.shape),
        {'pressure_pa':150.,'root_N_mm_rad':.6,'gravity':GT,'tip_force':(0,.008,0)})
    E={}
    for pa in [50,150,350,650]:
        X,r=one_ear(e,f'P{pa}_vertical',pa,.6,G,initial=None,iters=2200);E[r['label']]=X;summary['ear'].append(r)
        pack_model('ear',e,E);save_json()
    # Equivalent fill-volume target (20.1 cm3). Stuffing pushes out, never pulls in.
    vt=20100.
    for k,suffix in [(0.,'no_stay'),(.6,'stay'),(1.2,'firm_stay')]:
        U,r=one_ear(e,f'V20_vertical_{suffix}',0.,k,G,initial=E['P50_vertical'],volume_target=vt,iters=2500)
        E[r['label']]=U;summary['ear'].append(r)
        X,r=one_ear(e,f'V20_tilt_{suffix}',0.,k,GT,initial=U,volume_target=vt,iters=4500)
        E[r['label']]=X;summary['ear'].append(r)
        Y,r=one_ear(e,f'V20_tip_{suffix}',0.,k,GT,(0,.015,0),initial=X,volume_target=vt,iters=4500)
        E[r['label']]=Y;summary['ear'].append(r)
        Z,r=one_ear(e,f'V20_released_{suffix}',0.,k,G,initial=Y,volume_target=vt,iters=5000)
        E[r['label']]=Z;summary['ear'].append(r)
        pack_model('ear',e,E);save_json()
    # Sensitivity: add a small positive preload pressure at identical C3 stiffness.
    for k,suffix,start in [(0.,'no_stay',E['P50_vertical']),(.6,'stay',E['P50_vertical']),(1.2,'firm_stay',E['P50_vertical'])]:
        X,r=one_ear(e,f'P50_tilt_{suffix}',50.,k,GT,initial=start,iters=3500)
        E[r['label']]=X;summary['ear'].append(r)
        Y,r=one_ear(e,f'P50_tip_{suffix}',50.,k,GT,(0,.015,0),initial=X,iters=3500)
        E[r['label']]=Y;summary['ear'].append(r)
        Z,r=one_ear(e,f'P50_released_{suffix}',50.,k,G,initial=Y,iters=4000)
        E[r['label']]=Z;summary['ear'].append(r)
        pack_model('ear',e,E);save_json()
    # Ear mesh-resolution test for volume-matched vertical state.
    ef=make_ear(2.4,material)
    X,r=one_ear(ef,'AlternateMesh_V20',0.,.6,G,initial=None,volume_target=vt,iters=2500)
    r['QA']=ef.qa;summary['resolution_check'].append(r);pack_model('ear_alternate',ef,{'V20':X});save_json()
    print('ALL DONE',flush=True)
if __name__=='__main__':main()
