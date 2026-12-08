"""Control study: head alone, no neck pinning and gravity disabled (shape-only)."""
import numpy as np, json
from equilibrium import *
msh=weld(build_head(res=5.))
h=Model(msh,Material(),pins=[],origin=(0,0,m.HEAD_Z))
out=Path('work/results')
result=[];states={}
for p in [150,220,300]:
    arg={'pressure_pa':float(p),'gravity':[0.,0.,0.]}
    X,rep=h.solve(arg,maxiter=2000,label=f'free_P{p}')
    met=head_result(h,X);rep['metrics']=met;result.append(rep);states[f'P{p}']=X
    print(rep['label'],rep['iterations'],rep['optimizer_success'],rep['gradient_max_N'],met,flush=True)
np.savez_compressed(out/'head_free.npz',F=h.F,X0=h.X0,rest=h.R,labels=msh['labels'],pins=h.pin,**states)
(out/'head_free.json').write_text(json.dumps({'QA':h.qa,'cases':result},indent=2),encoding='utf-8')
