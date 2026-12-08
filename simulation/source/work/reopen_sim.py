import bpy, json, os
s=bpy.context.scene
scenes=sorted(bpy.data.scenes.keys())
native=bpy.data.scenes.get('08  NATIVE CLOTH | ear springs trial')
mesh=next(o for o in native.objects if o.type=='MESH' and any(m.type=='CLOTH' for m in o.modifiers))
c=next(m for m in mesh.modifiers if m.type=='CLOTH').settings
tex=bpy.data.images.get('A1 facial markings | net pattern UV')
data={'blender_version':bpy.app.version_string,'active_scene':s.name,'scenes':scenes,
      'native_cloth':{'pressure':c.use_pressure,'sewing':c.use_sewing_springs,'rest_shape':c.rest_shape_key.name,
                      'pin_group':c.vertex_group_mass,'native_mesh_vertices':len(mesh.data.vertices)},
      'texture_packed':bool(tex.packed_file or tex.packed_files),
      'mesh_objects':sum(o.type=='MESH' for o in bpy.data.objects)}
assert len(scenes)==9 and data['active_scene'].startswith('00') and c.use_pressure and c.use_sewing_springs and c.rest_shape_key
assert data['texture_packed']
with open(os.environ['MOCHI_SIM_QA'],'w') as f:json.dump(data,f,ensure_ascii=False,indent=2)
print(json.dumps(data,indent=2))
