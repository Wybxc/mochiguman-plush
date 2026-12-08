
# ---- Blender scene builder (no plug-ins required) --------------------------
# Run:
#   blender --background --factory-startup --python Mochiguman_30cm_V3_2_Blender.py -- --out Mochiguman_30cm_V3_2.blend
# Optional --render-dir renders front, 3/4 and back camera views.
# In Blender's Text Editor, running the script creates a NEW scene,
# leaving existing scenes intact. Save a copy with File > Save As.
def build_in_blender(out_path=None, render_dir=None, samples=32):
    import bpy, math, pathlib
    from mathutils import Vector, Quaternion

    if bpy.app.background:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene
        scene.name='Mochiguman | 30 cm | V3.2'
    else:
        scene=bpy.data.scenes.new('Mochiguman | 30 cm | V3.2')
        bpy.context.window.scene=scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.0
    scene.unit_settings.length_unit='CENTIMETERS'
    scene['Status']='Geometry design V3.2. No material-specific simulation or physical test sewing.'
    scene['Source']='User photo; side/back/depth are interpreted for the stage adaptation.'
    scene['Pattern_scale']='Millimetres; 1 Blender unit = 1 metre; 8 mm allowance on shell patterns.'
    scene['Nominal_height_mm']=300.0
    scene['Head design']='V3 capsule geometry unchanged; V3.2 ears have C1 faces + C2 tapered wall + C3 support.'
    scene['Instruction']='Show 02 Stitch Guides / 03 Flat Patterns; 04 and 04b include closed head and closed ear shells for cavity inspection.'
    scene['Neck']='B3 is not cut open. D open rim is sewn onto the B3 marked underside ellipse.'

    def coll(name,parent=None):
        c=bpy.data.collections.new(name)
        (parent.children if parent else scene.collection.children).link(c)
        return c
    main=coll('01  ASSEMBLED MOCKUP')
    group_head=coll('01a  A1 A2 B1 B2 B3 | head gores',main)
    group_ears=coll('01b  C1 C2 | stuffed ears',main)
    group_body=coll('01c  D E F | torso and limbs',main)
    group_cape=coll('01d  G | cape',main)
    group_face=coll('01e  H | sewn felt appliques',main)
    guides=coll('02  STITCH GUIDES | show to inspect'); guides.hide_render=True; guides.hide_viewport=True
    flats=coll('03  FLAT PATTERNS | true scale | show and frame'); flats.hide_render=True; flats.hide_viewport=True
    welded=coll('04  CLOSED HEAD | welded duplicate for experiments'); welded.hide_render=True; welded.hide_viewport=True
    earclosed=coll('04b  CLOSED EARS | cavity inspection');earclosed.hide_render=True;earclosed.hide_viewport=True
    studio=coll('05  STUDIO | cameras and lights')

    def srgb(x): return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    def mat(name,hexcol,rough=.82,cloth=False):
        col=tuple(srgb(int(hexcol[i:i+2],16)/255.) for i in (0,2,4))
        m=bpy.data.materials.new(name); m.diffuse_color=(*col,1.0)
        m.use_nodes=True; nt=m.node_tree; bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*col,1)
        bs.inputs['Roughness'].default_value=rough
        if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value=.24
        if cloth:
            if 'Sheen Weight' in bs.inputs: bs.inputs['Sheen Weight'].default_value=.22
            if 'Sheen Roughness' in bs.inputs: bs.inputs['Sheen Roughness'].default_value=.84
            tex=nt.nodes.new('ShaderNodeTexNoise'); tex.label='Subtle short-pile texture, schematic'
            tex.inputs['Scale'].default_value=3500.
            tex.inputs['Detail'].default_value=2.
            coord=nt.nodes.new('ShaderNodeTexCoord')
            nt.links.new(coord.outputs['Object'],tex.inputs['Vector'])
            bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=.19
            bump.inputs['Distance'].default_value=.00022
            nt.links.new(tex.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        return m
    mats={'plush':mat('White | short pile','F5F3EE',.88,True),
          'cream':mat('White | soft felt','FFFEFA',.86,True),
          'black':mat('Black | soft felt','16171B',.92,True),
          'red':mat('Vermilion | cape fabric','D81928',.8,True)}
    m_line=mat('Guide | stitching line','176D78',.7)
    m_join=mat('Guide | insertion / neck','264477',.7)
    m_turn=mat('Guide | turning gap','D87024',.7)
    m_cut=mat('Guide | cutting outline','202224',.7)

    def mesh_obj(name,vs,fs,collection,material,center=False):
        mesh=bpy.data.meshes.new(name)
        org=tuple((min(v[i] for v in vs)+max(v[i] for v in vs))/2 for i in range(3)) if center else (0,0,0)
        mesh.from_pydata([tuple((v[i]-org[i])*.001 for i in range(3)) for v in vs],[],fs)
        mesh.update()
        obj=bpy.data.objects.new(name,mesh); collection.objects.link(obj)
        obj.location=tuple(v*.001 for v in org)
        if material: mesh.materials.append(material)
        return obj

    def set_uv(obj,flat,uv_name='Pattern_mm_1unit_per_metre'):
        uv=obj.data.uv_layers.new(name=uv_name)
        x0=min(v[0] for v in flat); y1=max(v[1] for v in flat)
        for l in obj.data.loops:
            x,y=flat[l.vertex_index]; uv.data[l.index].uv=((x-x0)*.001,(y1-y)*.001)

    def curve_obj(name,pts,collection,material,closed=False,r=.39):
        if len(pts)<2:return None
        cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.resolution_u=1
        cu.bevel_depth=r*.001; cu.bevel_resolution=1
        sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
        for p,xyz in zip(sp.points,pts): p.co=(*(v*.001 for v in xyz),1)
        sp.use_cyclic_u=closed
        obj=bpy.data.objects.new(name,cu); collection.objects.link(obj); cu.materials.append(material)
        obj.show_in_front=collection in (guides,flats)
        return obj

    def text_obj(text,loc,collection,size=6):
        d=bpy.data.curves.new(text,'FONT'); d.body=text; d.size=size*.001; d.align_x='CENTER'
        d.materials.append(m_cut); o=bpy.data.objects.new(text,d); collection.objects.link(o)
        o.location=tuple(v*.001 for v in loc); return o

    panels=assembled_panels()
    for panel in panels:
        pid=panel.pid
        collection=group_head if pid in ('A1','A2','B1','B2','B3') else group_ears if pid in ('C1','C2') else group_cape if pid=='G' else group_face if pid.startswith('H') else group_body
        obj=mesh_obj(panel.name,panel.verts,panel.faces,collection,mats[panel.material],True)
        obj['Pattern ID']=pid; obj['Quantity on cut plan']=PIECES[pid][2]
        obj['Seam allowance mm']=SA if PIECES[pid][4] else 0.0
        obj['Model role']='Per-panel stitched surface' if panel.sewn else 'Felt placement / raw edge'
        obj['Sewn edge guide']='Boundary edges marked as UV seams; exact return/insertions in 02.'
        if pid in GORE_DEG: obj['Matched edge mm']=HEAD_SEAM
        if pid=='D': obj['Neck half-rim (open) mm']=BODY_NECK
        set_uv(obj,panel.flat)
        E=set(seam_edges(panel))
        for edge in obj.data.edges:
            if panel.sewn and tuple(sorted(edge.vertices)) in E: edge.use_seam=True
        for poly in obj.data.polygons: poly.use_smooth=True

    # Five head gores share common longitudinal seams; mark each by code.
    for code,apid,fa,bpid,fb in SEAMS:
        curve_obj(f'{code} | {apid} <-> {bpid}',[gore_world(apid,s,fa) for s in GS],guides,m_line,False,.40)
    for i,(a,b) in enumerate(EAR_SPANS):
        curve_obj('C1 ear root '+('L' if i==0 else 'R')+' | 32 mm',
                  [gore_world('B1',s,0.) for s in seq(a,b,48)],guides,m_join,r=.75)
    for idx in (0,1):
        tag='L' if idx==0 else 'R';mount=ear_mount(idx)
        for fr,sgn in [('front',-1),('back',1)]:
            curve_obj('C2 '+tag+' '+fr+' seam', [ear_band_map(sgn*ear_band_w(s)/2,s,mount) for s in EAR_OUTER_LS],
                      guides,m_line,False,.40)
        C,T,N,base=mount
        curve_obj('C3 '+tag+' | flexible stay placement (inside)',[add(add(C,mul(T,x)),mul(N,v)) for x,v in EAR_STAY_OUT],guides,m_join,True,.42)
    curve_obj('HEAD RETURN | B3-A2 K3 | 90 mm',
              [gore_world('B3',s,1.) for s in seq(*TURN_HEAD,64)],guides,m_turn,r=.85)
    curve_obj('NECK RIM | D onto B3 underside | DO NOT CUT',
              [gore_map_flat('B3',u,v) for u,v in NECK_OUT],guides,m_join,True,.7)
    for side in (-1,1):
        tag='L' if side==-1 else 'R'
        curve_obj('D side '+tag,[body_side_point(s,side) for s in seq(0,BRL[-1],100)],guides,m_line)
        curve_obj('E '+tag+' root span 27 mm',[body_side_point(s,side) for s in seq(*ARM_SPAN,30)],guides,m_join,r=.7)
        curve_obj('F '+tag+' root span 25 mm',[body_map(side*x,BODY_H) for x in seq(*LEG_SPAN,30)],guides,m_join,r=.7)
    curve_obj('D bottom seam',[body_map(x,BODY_H) for x in seq(-BR[-1][0],BR[-1][0],60)],guides,m_line)
    for fr in (True,False):
        curve_obj('D open neck half '+('Nf' if fr else 'Nb'),[body_map(x,0,fr) for x in seq(-BODY_NECK/2,BODY_NECK/2,100)],guides,m_turn,r=.5)
    for panel in panels:
        if panel.pid not in ('C1','E','F','G') or not panel.name.endswith('front'): continue
        # one continuous visible per-piece outline derived from boundary edge ordering
        ed=seam_edges(panel); graph={}
        for a,b in ed: graph.setdefault(a,[]).append(b);graph.setdefault(b,[]).append(a)
        start=ed[0][0]; last=-1; k=start; path=[]
        for _ in range(len(ed)+1):
            path.append(panel.verts[k])
            opts=[q for q in graph.get(k,[]) if q!=last]
            if not opts: break
            nxt=opts[0]
            if nxt==start: break
            last,k=k,nxt
        if len(path)>2: curve_obj(panel.name+' outline (sewn)',path,guides,m_line,True,r=.33)
    curve_obj('G HEM RETURN 48 mm',[cape_map(x,v,1.) for x,v in section(CAPE_HEM,*CAPE_TURN)],guides,m_turn,r=.7)

    # Flat layouts in XY; stitching line is the actual same UV surface.
    flat_positions={'A1':(180,75),'A2':(525,75),'B1':(205,177),'B2':(600,177),'B3':(180,285),
                    'C1':(392,256),'D':(497,256),'E':(602,256),'F':(693,256),
                    'G':(140,400),'H1':(340,408),'H2':(430,408),'H3':(520,408),'H4':(603,408),
                    'J':(765,285),'C2':(690,408),'C3':(748,462)}
    flat_material={'G':mats['red'],'H1':mats['black'],'H2':mats['cream'],'H3':mats['black'],'H4':mats['black']}
    axes=(370,430)
    for pid,(cn,outline,count,material,sa) in PIECES.items():
        px,py=flat_positions[pid]
        def fpoint(p,z=0.): return (axes[0]+px+p[0],axes[1]-py-p[1],z)
        # Stitch outline and allowance curve; raw-edge pieces only have the cut line.
        if sa:
            curve_obj(pid+' | Stitch outline',[fpoint(p,.5) for p in outline],flats,m_line,True,.36)
        curve_obj(pid+' | CUT outline'+(' 8 mm' if sa else ' zero allowance'),[fpoint(p,.7) for p in cut_outline(pid)],flats,m_cut,True,.52)
        corresponding=next((p for p in panels if p.pid==pid),None)
        if corresponding and (sa or pid.startswith('H')):
            uv=corresponding.flat
            if pid in ('H1','H2','H3','H4'):
                dx=uv[0][0];dy=uv[0][1]
                uv=[(x-dx,v-dy) for x,v in uv]
            vs=[fpoint(p) for p in uv]
            fs=[]
            for a,b,c in corresponding.faces:
                if cross(sub(vs[b],vs[a]),sub(vs[c],vs[a]))[2]<0: fs.append((a,c,b))
                else: fs.append((a,b,c))
            ob=mesh_obj(pid+' | flat seam surface',vs,fs,flats,flat_material.get(pid,mats['plush']))
            ob['Cut quantity']=count;ob['Actual scale']='1:1'
            set_uv(ob,uv)
        x0,y0,x1,y1=bounds(cut_outline(pid))
        text_obj(f'{pid}  x {count}',(axes[0]+px+(x0+x1)/2,axes[1]-py-y0+4,1.0),flats,6)
        if pid=='B3':
            curve_obj('B3 | underside neck ellipse no cut',[fpoint(p,.6) for p in NECK_OUT],flats,m_join,True,.47)
    # A metrically closed head duplicate, not a cloth simulation.
    hvs=[];hfs=[];kv={}; hseam=set()
    for p in [a for a in panels if a.pid in ('A1','A2','B1','B2','B3')]:
        remap=[]
        for v in p.verts:
            key=tuple(round(w,5) for w in v)
            if key not in kv: kv[key]=len(hvs);hvs.append(v)
            remap.append(kv[key])
        hfs.extend([tuple(remap[i] for i in f) for f in p.faces])
        hseam.update(tuple(sorted((remap[i],remap[j]))) for i,j in seam_edges(p))
    wo=mesh_obj('Head shell | joined seam boundaries | optional',hvs,hfs,welded,mats['plush'])
    for e in wo.data.edges: e.use_seam=tuple(sorted(e.vertices)) in hseam
    for f in wo.data.polygons:f.use_smooth=True
    counts={}
    for face in hfs:
        for i,j in zip(face,face[1:]+face[:1]):
            key=tuple(sorted((i,j)));counts[key]=counts.get(key,0)+1
    bad=sum(1 for n in counts.values() if n!=2)
    wo['Nonmanifold edge count']=bad
    print('HEAD_WELDED_NONMANIFOLD_EDGES',bad)

    # Each ear shell is closed only in this jointed preview (after root basting).
    for tag in ('L','R'):
        vs=[];fs=[];lookup={};es=set()
        pp=[p for p in panels if p.pid in ('C1','C2') and p.name.split()[1]==tag]
        for p in pp:
            ids=[]
            for v in p.verts:
                key=tuple(round(w,5) for w in v)
                if key not in lookup:lookup[key]=len(vs);vs.append(v)
                ids.append(lookup[key])
            fs.extend([tuple(ids[i] for i in f) for f in p.faces])
        eo=mesh_obj('Ear '+tag+' | closed stuffed shell | cavity',vs,fs,earclosed,mats['plush'],True)
        ec={}
        for f in fs:
            for a,b in zip(f,f[1:]+f[:1]):
                k=tuple(sorted((a,b)));ec[k]=ec.get(k,0)+1
        non=sum(n!=2 for n in ec.values())
        around=vs[0]
        vol=abs(sum(dot(sub(vs[a],around),cross(sub(vs[b],around),sub(vs[c],around))) for a,b,c in fs)/6)/1000
        eo['Nonmanifold edges']=non;eo['Geometry cavity cm3']=vol
        eo['Status']='After root is closed; not actual tested stuffing volume or stiffness.'
        for p in eo.data.polygons:p.use_smooth=True
        print('EAR_CLOSED',tag,non,vol)

    # Studio; only assembled model visible in renders.
    floor_mat=mat('Studio | warm slate paper','D9DBD4',.94)
    floor=mesh_obj('Stage | ground (render only)',[(-2000,-2000,-1.2),(2000,-2000,-1.2),(2000,2000,-1.2),(-2000,2000,-1.2)],
                   [(0,1,2,3)],studio,floor_mat)
    # hide_set applies to the interactive view, not render.
    floor.hide_set(True);floor.hide_render=True
    world=bpy.data.worlds.new('Soft studio');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.48,.52,.58,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.23; scene.world=world
    def aim(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    def area(name,loc,power,size,color,target):
        d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
        o=bpy.data.objects.new(name,d); studio.objects.link(o);o.location=loc;aim(o,target);return o
    area('Key | large softbox',(-.43,-.50,.63),5.4,.43,(1.0,.94,.85),(0,0,.16))
    area('Fill | front right',(.42,-.28,.35),3.3,.39,(.86,.94,1.0),(0,0,.15))
    area('Rim | rear',(.25,.36,.52),7.5,.33,(1.0,.91,.83),(0,0,.16))
    area('Bounce | low front',(0,-.42,.08),1.35,.33,(.94,.97,1.0),(0,0,.115))
    def camera(name,loc,target=(0,0,.148),scale=.373):
        d=bpy.data.cameras.new(name); d.type='ORTHO';d.ortho_scale=scale;d.lens=55.;d.clip_start=.005
        o=bpy.data.objects.new(name,d);studio.objects.link(o);o.location=loc;aim(o,target);return o
    cams={'front':camera('Camera 01 | FRONT',(0,-.90,.149)),
          'quarter':camera('Camera 02 | THREE QUARTER',(.42,-.79,.27),scale=.365),
          'back':camera('Camera 03 | BACK',(-.22,.90,.19),scale=.365)}
    ep=ear_face_plane(ear_ws(EAR_H*.52)[1],EAR_H*.52,ear_mount(1))
    et=tuple(q*.001 for q in ep)
    cams['ear_side']=camera('Camera 04 | EAR SIDE DETAIL',(et[0]+.40,et[1]-.11,et[2]+.035),target=et,scale=.078)
    cams['ear_front']=camera('Camera 05 | EAR CUTAWAY DETAIL',(et[0]+.17,et[1]-.42,et[2]+.05),target=et,scale=.078)
    scene.camera=cams['quarter']
    scene.render.engine='CYCLES';scene.cycles.samples=int(samples);scene.cycles.use_denoising=True
    scene.render.resolution_x=1240;scene.render.resolution_y=1240;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=True
    try:
        scene.view_settings.view_transform='AgX'
        scene.view_settings.look='AgX - Medium High Contrast'
    except Exception: pass

    # Set a clean opening view, with material colors visible and studio helpers hidden by overlays.
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type=='VIEW_3D':
                sp=ar.spaces.active;sp.clip_start=.001
                sp.region_3d.view_distance=.38;sp.region_3d.view_location=(0,0,.151)
                sp.region_3d.view_rotation=cams['quarter'].rotation_euler.to_quaternion()
                sp.region_3d.view_perspective='ORTHO'
                sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
                sp.overlay.show_floor=False;sp.overlay.show_axis_x=False;sp.overlay.show_axis_y=False
                sp.overlay.show_extras=False
    # A readme in the Blend file, and source embedded when running from a file.
    doc=bpy.data.texts.new('README | V3.2')
    doc.write('''MOCHIGUMAN / 300 mm STAGE PROP / V3.2
Geometry design only. No material-specific cloth/PP filling simulation; no actual test sewing.
01 ASSEMBLED MOCKUP: each named object corresponds to a printed pattern.
02 STITCH GUIDES: toggle viewport in Outliner (stitch/insert/opening markers).
03 FLAT PATTERNS: sewing outline, full 8 mm cut outline and per-panel flat surfaces at true scale.
04 CLOSED HEAD: hidden welded duplicate; not a simulation or an extra cut piece.
04b CLOSED EARS: hidden welded shells showing real geometry cavity; no physical test.
UV Pattern_mm_1unit_per_metre stores same 2D panel coordinates relative to piece origin.
B3 contains a surface neck guide on the underside; DO NOT CUT a neck hole.
H felt pieces, C3 ear stay, and J reinforcement do not get the 8 mm allowance.
Refer to the A4 pattern PDF and Chinese assembly guide for exact cuts/notations.
''')
    try:
        source=pathlib.Path(__file__)
        if source.is_file():
            t=bpy.data.texts.new('SOURCE | regenerate_v3_2.py');t.write(source.read_text(encoding='utf-8'))
    except Exception: pass
    # Hide studio objects from the regular interactive view (not in renders).
    # (Cameras remain selectable in the outliner.)
    if out_path:
        out_path=pathlib.Path(out_path).expanduser().resolve();out_path.parent.mkdir(parents=True,exist_ok=True)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
        print('SAVED',out_path)
    if render_dir:
        render_dir=pathlib.Path(render_dir).expanduser().resolve();render_dir.mkdir(parents=True,exist_ok=True)
        for tag,cam in cams.items():
            scene.camera=cam
            scene.render.filepath=str(render_dir/f'{tag}.png')
            bpy.ops.render.render(write_still=True)
        # Educational cutaway is a separate image; the saved model remains unchanged.
        frontobj=bpy.data.objects.get('C1 R front')
        bandobj=bpy.data.objects.get('C2 R side wall')
        if frontobj and bandobj:
            oldmat=bandobj.data.materials[0];bandobj.data.materials[0]=m_line
            frontobj.hide_render=True;scene.camera=cams['ear_front']
            scene.render.filepath=str(render_dir/'ear_cutaway.png')
            bpy.ops.render.render(write_still=True)
            frontobj.hide_render=False;bandobj.data.materials[0]=oldmat
        scene.camera=cams['quarter']
    print('Model panels',len(panels),'max_z_mm',max(v[2] for p in panels for v in p.verts))
    return scene

if __name__=='__main__':
    import sys,argparse
    if '--' in sys.argv:
        ap=argparse.ArgumentParser(description='Build Mochiguman 30 cm sewing-pattern geometry in Blender.')
        ap.add_argument('--out');ap.add_argument('--render-dir');ap.add_argument('--samples',type=int,default=32)
        args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
        build_in_blender(args.out,args.render_dir,args.samples)
    else:
        build_in_blender()
