"""Broad-phase plus Blender triangle contact checks on the resulting closed shells."""
import numpy as np, math, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
p=Path(__file__).resolve().parent/'results'
records={}
for model in ('head','head_fine','head_free','ear','ear_alternate'):
    z=np.load(p/(model+'.npz'))
    F=z['F'];fsets=[set(i.tolist()) for i in F]
    rec={}
    for k in z.files:
        X=z[k]
        if k=='F' or X.dtype.kind not in 'fc' or X.shape!=z['X0'].shape:continue
        vec=(X-X.mean(axis=0))*.001
        tree=BVHTree.FromPolygons(vec.tolist(),F.tolist(),all_triangles=True,epsilon=1e-8)
        overlap=tree.overlap(tree)
        pairs=[(int(i),int(j)) for i,j in overlap if i<j and not fsets[i].intersection(fsets[j])]
        tri=X[F];area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
        rec[k]={'nonadjacent_triangle_intersections':len(pairs),'example_pairs':pairs[:8],
                'min_3d_triangle_mm2':float(area.min()),'nonfinite':int(not np.isfinite(X).all())}
        print(model,k,len(pairs),float(area.min()),flush=True)
    records[model]=rec
(p/'intersection_check.json').write_text(json.dumps(records,indent=2))
