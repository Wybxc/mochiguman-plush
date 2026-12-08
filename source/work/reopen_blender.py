import bpy,bmesh,json,os
from mathutils import Vector
s=bpy.context.scene
col=next(c for c in bpy.data.collections if c.name.startswith('01  '))
objects=[o for o in col.all_objects if o.type=='MESH']
ps=[o.matrix_world @ v.co for o in objects for v in o.data.vertices]
lo=[min(v[i] for v in ps)*1000 for i in range(3)]; hi=[max(v[i] for v in ps)*1000 for i in range(3)]
w_obj=next(o for o in bpy.data.objects if o.name.startswith('Head shell | joined'))
bm=bmesh.new();bm.from_mesh(w_obj.data)
non_manifold=sum(not e.is_manifold for e in bm.edges)
vol=bm.calc_volume(signed=True);bm.free()
props={'blender_version':bpy.app.version_string,'scene':s.name,
       'unit_system':s.unit_settings.system,'scale_length':s.unit_settings.scale_length,
       'assembled_mesh_count':len(objects),'assembled_vertices':sum(len(o.data.vertices) for o in objects),
       'assembled_triangles':sum(len(o.data.polygons) for o in objects),
       'assembled_bbox_mm':[[round(v,4) for v in lo],[round(v,4) for v in hi]],
       'shell_panels_with_seam_flags':sum(any(e.use_seam for e in o.data.edges) for o in objects),
       'objects_with_pattern_UV':sum('Pattern_mm_1unit_per_metre' in o.data.uv_layers for o in objects),
       'closed_head_nonmanifold_edges':non_manifold,'closed_head_signed_volume_m3':vol,
       'collections':{c.name:{'hidden_viewport':c.hide_viewport,'hidden_render':c.hide_render} for c in s.collection.children},
       'camera':s.camera.name if s.camera else None}
assert len(objects)==30 and props['shell_panels_with_seam_flags']==23
assert props['objects_with_pattern_UV']==30 and non_manifold==0
assert abs(hi[2]-lo[2]-296.3196)<.05
assert abs(hi[0]-lo[0]-250.0)<.05
assert vol>0
ear_checks=[]
for tag in ('L','R'):
    eo=next(o for o in bpy.data.objects if o.name.startswith('Ear '+tag+' | closed stuffed shell'))
    bme=bmesh.new();bme.from_mesh(eo.data)
    non=sum(not e.is_manifold for e in bme.edges)
    v=abs(bme.calc_volume(signed=True))*1000000
    bme.free()
    assert non==0 and 19.8<v<20.4
    ear_checks.append({'ear':tag,'nonmanifold_edges':non,'closed_cavity_cm3':v})
props['ears']=ear_checks
with open(os.environ['MOCHI_QA'],'w',encoding='utf-8') as f:json.dump(props,f,ensure_ascii=False,indent=2)
print(json.dumps(props,indent=2))
