"""Prepare separated ear panels and per-panel planar rest shape for Blender Cloth test."""
import numpy as np
from mesh_build import build_ear,weld
p=build_ear(1,2.6);g=weld(p)
xx=[];rr=[];ff=[];pin=[];seam=[];groups={}
base=0
for i,part in enumerate(p):
    xyz=part.xyz.copy()
    # 0.15 mm small gap on exposed panels, but the actual root is pinned.
    if i<2:
        s=-1 if i==0 else 1
        xyz[:,1]+=s*.12
        root=np.array(part.rowids[0]);xyz[root]=part.xyz[root];pin.extend(list(root+base))
    rest=np.column_stack([part.xy[:,0]+i*180.,np.zeros(len(part.xy)),part.xy[:,1]])
    xx.extend(xyz.tolist());rr.extend(rest.tolist());ff.extend((part.faces+base).tolist())
    for j,k in enumerate(g['loc'][i]):groups.setdefault(int(k),[]).append(base+j)
    base+=len(part.xy)
for ids in groups.values():
    if len(ids)>1:
        for v in ids[1:]:seam.append([ids[0],v])
np.savez('work/native_input.npz',X=np.array(xx),rest=np.array(rr),F=np.array(ff),loose=np.array(seam),pins=np.array(pin))
print(len(xx),len(ff),len(seam))
