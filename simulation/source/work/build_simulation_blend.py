"""Blender visualization of computed physical equilibrium states + editable native Cloth test.
The geometry is loaded from actual solver arrays; render labels are added outside Blender.
"""
import bpy, sys, math, pathlib, json, numpy as np
from mathutils import Vector, Quaternion
P=pathlib.Path(__file__).resolve().parent; O=P.parent/'outputs'; R=P/'results'; D=P/'render'
sys.path.insert(0,str(P))
import mochi_core as m
q=json.loads((R/'results.json').read_text())
qh=json.loads((R/'head_free.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
old=bpy.context.scene
H=np.load(R/'head.npz');HF=np.load(R/'head_free.npz');E=np.load(R/'ear.npz')
SC=1e-3
D.mkdir(exist_ok=True)
def srgb(k):return k/12.92 if k<=.04045 else ((k+.055)/1.055)**2.4
def simple_mat(name,hex,rough=.88):
    ma=bpy.data.materials.new(name);col=tuple(srgb(int(hex[i:i+2],16)/255.) for i in (0,2,4))
    ma.diffuse_color=(*col,1);ma.use_nodes=True;bs=ma.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Roughness'].default_value=rough
    if 'Sheen Weight' in bs.inputs:bs.inputs['Sheen Weight'].default_value=.045
    if 'Specular IOR Level' in bs.inputs:bs.inputs['Specular IOR Level'].default_value=.08
    return ma
white=simple_mat('Cotton shell | off white','EEEAE2')
gray=simple_mat('Reference head obstacle | neutral','A5BBB7')
red=simple_mat('Root diagnostic | red','D4614E')
# Apply face markers in actual paper coordinates, not fixed rigid eyes.
W,Hpix=1280,560;xmin,xmax=-160.,160.;ymin,ymax=-70.,70.
xs=np.linspace(xmin,xmax,W);ys=np.linspace(ymin,ymax,Hpix)
xx,yy=np.meshgrid(xs,ys);pixels=np.ones((Hpix,W,4),np.float32)
pixels[...,:3]=[.93,.92,.90]
for sign in (-1,1):
    d=(xx-sign*m.EYE_X)**2+(yy-m.EYE_V)**2
    for radius,c in zip(m.EYE_RADII,([.003,.0035,.0045],[.985,.98,.965],[.003,.0035,.0045])):
        pixels[d<radius*radius,:3]=c
poly=[(x,y+m.EYE_V) for x,y in m.NOSE_OUT];inside=np.zeros((Hpix,W),bool)
for (ax,ay),(bx,by) in zip(poly,poly[1:]+poly[:1]):
    if abs(by-ay)>1e-8:
        inside^=((ay>yy)!=(by>yy)) & (xx<(bx-ax)*(yy-ay)/(by-ay)+ax)
pixels[inside,:3]=[.003,.0035,.0045]
tex=bpy.data.images.new('A1 facial markings | net pattern UV',width=W,height=Hpix,alpha=True)
tex.pixels.foreach_set(pixels.ravel());tex.pack()
face=simple_mat('A1 | simulated face with visual eye markers','EEEAE2');nodes=face.node_tree.nodes
nt=nodes.new('ShaderNodeTexImage');nt.image=tex;nt.interpolation='Linear';nodes.active=nt
face.node_tree.links.new(nt.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])
def make_scene(name):
    s=bpy.data.scenes.new(name)
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.;s.unit_settings.length_unit='CENTIMETERS'
    s['Status']='Uncalibrated net pattern membrane equilibrium; not tested fabric or PP cotton dynamics.'
    s['Source']='V3.2 exact stitch-line rest coordinates; approximate pressure, gravity, hinge bending.'
    return s

def make_mesh(s,name,X,F,materials=(white,),Rflat=None,labels=None,props=None):
    me=bpy.data.meshes.new(name);me.from_pydata((np.asarray(X)*SC).tolist(),[],np.asarray(F,int).tolist());me.update()
    ob=bpy.data.objects.new(name,me);s.collection.objects.link(ob)
    for ma in materials:me.materials.append(ma)
    for p in me.polygons:p.use_smooth=True
    if Rflat is not None:
        uv=me.uv_layers.new(name='Pattern rest coordinates')
        for fi,p in enumerate(me.polygons):
            if labels[fi]=='A1':p.material_index=1
            for j,li in enumerate(p.loop_indices):
                x,y=Rflat[fi,j];uv.data[li].uv=((float(x)-xmin)/(xmax-xmin),(float(y)-ymin)/(ymax-ymin))
    if props:
        for k,v in props.items():
            if isinstance(v,(str,float,int,bool)):ob[k]=v
    return ob

def add_light(s,name,loc,target,power,size):
    dat=bpy.data.lights.new(name,'AREA');dat.energy=power;dat.shape='DISK';dat.size=size
    o=bpy.data.objects.new(name,dat);s.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o
def studio(s,n,spacing,scale,height_px=300,cell_px=340,center_z_mm=0,camera_loc=None):
    # Front orthographic camera; consistent mm-per-pixel scale by scene family.
    cx=(n-1)*spacing*.5*SC
    cz=center_z_mm*SC
    tgt=(cx,0,cz)
    dat=bpy.data.cameras.new(s.name+' camera');dat.type='ORTHO';dat.ortho_scale=scale*SC;dat.clip_start=.001
    cam=bpy.data.objects.new(dat.name,dat);s.collection.objects.link(cam);cam.location=camera_loc or (cx,-2.,cz)
    cam.rotation_euler=(Vector(tgt)-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
    world=bpy.data.worlds.new(s.name+' studio');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(.7,.76,.75,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=.36;s.world=world
    # Broad studio lights relative to layout size. Use soft fill from behind.
    span=scale*SC
    add_light(s,'Key',(cx-.3*span,-max(.35,span*.52),cz+max(.3,span*.43)),tgt, 85*max(.23,span)**2,span*.70)
    add_light(s,'Fill',(cx+.38*span,-max(.25,span*.40),cz+.12*span),tgt,48*max(.23,span)**2,span*.62)
    add_light(s,'Rim',(cx,.35*span,cz+.35*span),tgt,55*max(.23,span)**2,span*.55)
    s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True
    s.render.resolution_x=cell_px*n;s.render.resolution_y=height_px;s.render.resolution_percentage=100
    s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.view_settings.view_transform='AgX'
    return cam
def render(s,basename):
    s.render.filepath=str(D/(basename+'.png'))
    bpy.ops.render.render(scene=s.name,write_still=True)
def head_scene(name,rows,side=False,filename=None):
    s=make_scene(name);spacing=310.;z0=m.HEAD_Z
    Rz=np.array([[0,-1,0],[1,0,0],[0,0,1]],float) if side else np.eye(3)
    for i,(src,key,desc,prop) in enumerate(rows):
        X=src[key].copy();X[:,2]-=z0;X=X@Rz.T;X[:,0]+=i*spacing
        make_mesh(s,desc,X,src['F'],(white,face),src['rest'],src['labels'],
            {'Condition':desc,'Paper rest mesh':True,**prop})
    studio(s,len(rows),spacing,spacing*len(rows),height_px=292,cell_px=342,center_z_mm=3.)
    if filename:render(s,filename)
    return s

hdict={c['label']:c['metrics'] for c in q['head']}
def prop(d):return {k:float(v) for k,v in d.items() if isinstance(v,(int,float))}
heads=[(H,'X0','V3.2 geometry | reference',prop(q['head_initial']))]
for k in ['P80','P150','P220','P300','P500']:
    heads.append((H,k,k[1:]+' Pa | neck support',prop(hdict[k])))
main=head_scene('01  HEAD | pressure front',heads,False,'head_front')
head_scene('02  HEAD | pressure side',heads,True,'head_side')
free={r['label']:r['metrics'] for r in qh['cases']}
controls=[heads[0],(HF,'P220','220 Pa | unsupported, shape-only',prop(free['free_P220'])),(H,'P220','220 Pa | neck fixed + gravity',prop(hdict['P220']))]
head_scene('03  HEAD | support sensitivity',controls,False,'head_controls')

C,T,N,_=m.ear_mount(1);C=np.array(C);T=np.array(T);N=np.array(N)
# Ear local coordinates: horizontal is front-back, vertical is along the
# intended ear direction; view looks down the ear-root tangent.
def local(X):
    d=np.asarray(X)-C
    return np.stack([d[:,1],-d@T,d@N],axis=1)
ed={r['label']:r['metrics'] for r in q['ear']}
def head_obstacle(s,i,spacing):
    # A cutaway slice of the reference crown, placed behind the displayed ear.
    # This is the same implicit crown used for the contact penalty.
    y=np.linspace(-51,51,101);xx=C[0]
    zz=m.HEAD_Z+m.END_Z*np.sqrt(np.maximum(0,m.barrel(xx)**2-(y/m.END_Y)**2))
    vv=local(np.column_stack([np.full_like(y,xx),y,zz]))
    # In the side view display the section surface behind the ear. It is a guide, not another simulated piece.
    a=vv.copy();a[:,0]+=i*spacing;a[:,1]=32.
    b=a.copy();b[:,2]=-27.;a2=np.vstack([a,b]);l=len(a)
    fs=[]
    for j in range(l-1):fs += [(j,j+l,j+1),(j+1,j+l,j+l+1)]
    o=make_mesh(s,'Crown cross-section | fixed collision guide',a2,fs,(gray,))
    return o
def ear_scene(name,keys,filename,obstacle=False,spacing=92.,center=18.,height=350):
    s=make_scene(name)
    for i,k in enumerate(keys):
        X=local(E[k]);X[:,0]+=i*spacing
        ob=make_mesh(s, k, X,E['F'],(white,),props={'Case':k,**prop(ed.get(k,q['ear_initial']))})
        if obstacle:head_obstacle(s,i,spacing)
        # root line vertex group for inspection
        vg=ob.vertex_groups.new(name='Pinned 32mm root');vg.add(E['pins'].tolist(),1,'REPLACE')
    studio(s,len(keys),spacing,spacing*len(keys),height_px=height,cell_px=375,center_z_mm=center)
    render(s,filename)
    return s
fills=['X0','V20_vertical_stay','P50_vertical','P350_vertical']
ear_scene('04  EAR | fill response (side)',fills,'ear_fill',False,spacing=77.,center=20.,height=300)
tilt=['P50_tilt_no_stay','P50_tilt_stay','P50_tilt_firm_stay']
release=['P50_released_no_stay','P50_released_stay','P50_released_firm_stay']
ear_scene('05  EAR | 30 degree tilt',tilt,'ear_tilt',True,spacing=115.,center=10.,height=350)
ear_scene('06  EAR | unloaded after light tip load',release,'ear_release',True,spacing=115.,center=10.,height=350)
# Store other solutions in a separate scene for inspection, along with actual local root geometry.
s=make_scene('07  EAR | additional cases')
for i,k in enumerate(E.files):
    if k in ['F','X0','rest','labels','pins'] or k.startswith('panel_'):continue
    if E[k].shape!=E['X0'].shape:continue
    X=local(E[k]);X[:,0]+=(i%6)*110.;X[:,2]-=(i//6)*100.
    make_mesh(s,k,X,E['F'],(white,),props={'Case':k,**prop(ed.get(k,q['ear_initial']))})
# Native Cloth demo scene (actual prepositioned net-rest spring setup). It is not
# the membrane equilibrium used in the pressure/tilt tables. The logged 75-frame
# auxiliary trial was run in a separate file. This scene recreates input for playback.
s=make_scene('08  NATIVE CLOTH | ear springs trial')
s['Status']='Blender native spring/pressure auxiliary trial, collision off, qualitative only. Play from frame 1.'
z=np.load(P/'native_input.npz');X=z['X'];F=z['F'];L=z['loose'];rest=z['rest'];pins=z['pins']
org=X.mean(axis=0)
me=bpy.data.meshes.new('C1/C2 original planar rest metrics | separated panels')
me.from_pydata(((X-org)*.001).tolist(),L.tolist(),F.tolist());me.update()
o=bpy.data.objects.new('Ear native Cloth | seam springs + pressure',me);s.collection.objects.link(o)
me.materials.append(white);key=o.shape_key_add(name='Basis');key2=o.shape_key_add(name='Net pattern rest')
for v,pt in zip(key2.data,(rest-org)*.001):v.co=pt.tolist()
key2.value=0.;g=o.vertex_groups.new(name='Root');g.add(pins.tolist(),1.,'REPLACE')
md=o.modifiers.new('Native Cloth trial','CLOTH');c=md.settings;c.rest_shape_key=key2
c.vertex_group_mass='Root';c.pin_stiffness=50;c.use_sewing_springs=True;c.sewing_force_max=3.
c.tension_stiffness=30;c.compression_stiffness=15;c.shear_stiffness=12;c.bending_stiffness=.08
c.tension_damping=5;c.compression_damping=5;c.shear_damping=5;c.bending_damping=.5
c.mass=.00008;c.quality=18;c.time_scale=.15;c.air_damping=4.;c.effector_weights.gravity=.2
c.use_pressure=True;c.uniform_pressure_force=.04;c.pressure_factor=1;c.use_pressure_volume=True;c.target_volume=20.1e-6
md.collision_settings.use_collision=False;md.collision_settings.use_self_collision=False
s.gravity=(0,0,-9.81);s.render.fps=30;s.frame_start=1;s.frame_end=75;md.point_cache.frame_start=1;md.point_cache.frame_end=75
studio(s,1,90.,90.,height_px=460,cell_px=530,camera_loc=(.11,-.4,.07))
# Overall silhouette composite: body, limbs and cape are unchanged V3.2
# geometry; separate head/ear equilibria attached by their crown positions.
# This is NOT a coupled whole-toy solve.
def normalized(x):return x/max(np.linalg.norm(x),1e-10)
def ear_on_head(head_xyz,ear_xyz,side):
    # x sampled from the same input crown seam; interpolate the deformed seam.
    x0=H['X0'];mask=(np.abs(x0[:,1])<1.e-5)&(x0[:,2]>m.HEAD_Z+1.e-4)
    ids=np.where(mask)[0];ids=ids[np.argsort(x0[ids,0])]
    xp=x0[ids,0];sp=head_xyz[ids]
    Cbase,Tbase,Nbase,_=m.ear_mount(1 if side==1 else 0)
    xref=Cbase[0]
    interp=lambda x:np.array([np.interp(x,xp,sp[:,j]) for j in range(3)])
    centre=interp(xref)
    t=normalized((interp(xref+2.)-interp(xref-2.))*side)
    back=normalized(np.array([0.,1.,0.])-t*np.dot(t,[0.,1.,0.]))
    n=normalized(np.cross(t,back)*side)
    uvw=ear_xyz-C
    a=uvw@T;b=uvw[:,1];c=uvw@N
    return centre+a[:,None]*t+b[:,None]*back+c[:,None]*n

overall=make_scene('00  OVERALL | composite silhouette only')
overall['Status']='Body/cape original V3.2 geometry. Separately simulated head and ear shells repositioned on crown; not coupled full-body simulation.'
redcloth=simple_mat('V3.2 cape | red','CA182D')
print('Construct unchanged V3.2 body proxy',flush=True)
bodypieces=[v for v in m.assembled_panels(False) if v.pid in ('D','E','F','G')]
for i,(hk,ek,label) in enumerate([('X0','X0','Reference geometry'),('P220','P50_vertical','220 Pa head + low-pressure ear'),('P300','P50_vertical','300 Pa head + low-pressure ear')]):
    X=H[hk];shift=np.array([330.*i,0.,0.])
    make_mesh(overall,label+' | head',X+shift,H['F'],(white,face),H['rest'],H['labels'],{'Condition':label})
    for side in [-1,1]:
        Epos=ear_on_head(X,E[ek],side)+shift
        f=E['F'][:,[0,2,1]] if side==-1 else E['F']
        make_mesh(overall,label+' | ear '+str(side),Epos,f,(white,))
    for v in bodypieces:
        make_mesh(overall,label+' | '+v.name,np.asarray(v.verts)+shift,np.asarray(v.faces),(redcloth if v.pid=='G' else white,))
studio(overall,3,330.,990.,height_px=435,cell_px=380,center_z_mm=151.)
render(overall,'overall')
main=overall
# Save and embed numerical results. Scene view defaults to pressure comparison.
doc=bpy.data.texts.new('README | assumptions and results')
doc.write('''V3.2 - physical pattern equilibrium experiment (UNCALIBRATED)
The result meshes retain FEM-style planar membrane rest coordinates from the exact
V3.2 sewing lines. Stitch pair vertices welded; gravity and uniform effective
pressure used; weighted normal hinges approximate bending. Separate ear test
fixes only the 32mm root and adds assumed C3 effective angular stiffness.
The reference head is a rigid ear contact obstacle. No coupled full-body solve,
material calibration, explicit PP-fiber simulation or actual sewn sample.
00 is a non-coupled composite silhouette (body unchanged). 01-07 show computed equilibria; not animated manufacturing. Scene 08 is actual
native Blender Cloth auxiliary demonstration (rest shape key + seam springs):
prepositioned panels, not used for the dimensional conclusions.
Facial markings visual only and do not stiffen the shell. See JSON QA and review.
''')
bpy.data.texts.new('RESULTS | equilibrium JSON').write((R/'results.json').read_text())
bpy.data.texts.new('QA | non-adjacent triangle contact').write((R/'intersection_check.json').read_text())
bpy.data.texts.new('QA | native 75 frame trial').write((R/'native_trial.json').read_text())
if bpy.context.window:
    bpy.context.window.scene=main
if old.name in bpy.data.scenes and old!=main:bpy.data.scenes.remove(old)
for screen in bpy.data.screens:
    for ar in screen.areas:
        if ar.type=='VIEW_3D':
            sp=ar.spaces.active;sp.clip_start=.001;sp.overlay.show_extras=False;sp.overlay.show_floor=False
            sp.region_3d.view_distance=1.1;sp.region_3d.view_location=(.33,0,.15)
            sp.region_3d.view_rotation=main.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_perspective='CAMERA';sp.shading.type='SOLID';sp.shading.color_type='TEXTURE'
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Mochiguman_30cm_V3_2_Simulation.blend'))
print('Saved simulation blend',flush=True)
