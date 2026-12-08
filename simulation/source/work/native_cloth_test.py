"""Native Blender Cloth trial: unmerged net-pattern panels, sewn with loose springs.
Auxiliary check only; open topology, spring parameters not calibrated.
"""
import bpy, numpy as np, json, os, math, time
from pathlib import Path
P=Path(__file__).resolve().parent
z=np.load(P/'native_input.npz')
F=z['F'];L=z['loose'];X=z['X'];rest=z['rest'];pin=z['pins']
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name='Native Blender Cloth | C1/C2 trial'
s.unit_settings.system='METRIC';s.unit_settings.scale_length=1;s.gravity=(0,0,-9.81)
s.render.fps=30;s.frame_start=1;s.frame_end=75
# Simulate at actual geometric scale.
org=X.mean(axis=0);mesh=bpy.data.meshes.new('Separated panels with net-pattern rest')
mesh.from_pydata(((X-org)*.001).tolist(),L.tolist(),F.tolist());mesh.update()
o=bpy.data.objects.new('Ear | native cloth / sewn springs',mesh);s.collection.objects.link(o)
bpy.context.view_layer.objects.active=o;o.select_set(True)
key=o.shape_key_add(name='Basis')
key2=o.shape_key_add(name='Pattern Rest (mm)')
for v,q in zip(key2.data,(rest-org)*.001):v.co=q.tolist()
key2.value=0.
g=o.vertex_groups.new(name='Root');g.add(pin.tolist(),1.,'REPLACE')
mod=o.modifiers.new('Cloth: native trial','CLOTH');c=mod.settings
c.rest_shape_key=key2;c.vertex_group_mass='Root';c.pin_stiffness=50
c.use_sewing_springs=True;c.sewing_force_max=3.
c.tension_stiffness=30;c.compression_stiffness=15;c.shear_stiffness=12;c.bending_stiffness=.08
c.tension_damping=5;c.compression_damping=5;c.shear_damping=5;c.bending_damping=.5
c.mass=.00008;c.quality=18;c.time_scale=.15;c.air_damping=4.
c.effector_weights.gravity=.2
c.use_pressure=True;c.uniform_pressure_force=.04;c.pressure_factor=1
c.use_pressure_volume=True;c.target_volume=20.1e-6
mod.collision_settings.use_collision=False;mod.collision_settings.use_self_collision=False
mod.point_cache.frame_start=1;mod.point_cache.frame_end=75

def capture():
    ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ob.to_mesh()
    a=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',a);ob.to_mesh_clear();return a.reshape(-1,3).astype(float)*1000+org
def stat(x):
    gaps=np.linalg.norm(x[L[:,0]]-x[L[:,1]],axis=1)
    a=x[F]-org;V=np.einsum('ij,ij->i',a[:,0],np.cross(a[:,1],a[:,2])).sum()/6000
    return {'bbox_mm':np.ptp(x,axis=0).tolist(),'seam_gap_p95_mm':float(np.quantile(gaps,.95)),'seam_gap_max_mm':float(gaps.max()),'signed_volume_cm3':float(V)}
r=[];t=time.time()
for frame in range(1,76):
    s.frame_set(frame)
    if frame in [1,2,5,10,20,35,50,75]:
        x=capture();st={'frame':frame,**stat(x)}
        r.append(st);print('FRAME',st,flush=True)
        if (not np.isfinite(x).all()) or np.max(np.ptp(x,axis=0))>500.:
            print('DIVERGED',flush=True);break
end=capture()
np.savez(P/'results/native_trial.npz',X0=X,X=end,F=F,L=L)
(P/'results/native_trial.json').write_text(json.dumps({'blender':bpy.app.version_string,'frames':r,'seconds':time.time()-t,'disclaimer':'Approximate separated panels, no collision. Not used to certify dimensions.'},indent=2))
print('Native finished',flush=True)
