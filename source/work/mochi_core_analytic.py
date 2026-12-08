"""Mochiguman / stage prop V3. Geometry in millimetres; stdlib only.

The same sampled 2D stitching outlines drive the 3D meshes and the vector
patterns. This is a designed (not scanned or physically inflated) shape.
Pattern coordinates are (right, down/outward). World: X right, Y back, Z up.
"""
from math import sin, cos, sqrt, pi, atan2, exp, hypot, acos
from bisect import bisect_right
from dataclasses import dataclass

# ---- Editable design dimensions (mm) --------------------------------------
EAR_BASE, EAR_RX, EAR_RY = 32.0, 23.0, 25.2
BODY_NECK, BODY_H = 64.0, 88.0
ARM_BASE, ARM_LENGTH = 27.0, 60.0
LEG_BASE, LEG_LENGTH = 25.0, 46.0
NECK_RATIO = 0.58  # semiminor / semimajor, footprint on B2
EYE_X = 63.0
EYE_RADII = (38.0, 32.0, 25.0)
CAPE_RETURN = 48.0
SA = 8.0

EPS = 1e-9

def lerp(a, b, t): return a + (b-a)*t

def clamp(t, a=0.0, b=1.0): return min(b, max(a, t))

def smooth(t):
    t=clamp(t)
    return t*t*(3-2*t)

def seq(a,b,n):
    return [lerp(a,b,i/n) for i in range(n+1)]

def unique(a):
    out=[]
    for v in sorted(a):
        if not out or v-out[-1]>1e-7: out.append(v)
    return out

def dist(a,b): return sqrt(sum((x-y)**2 for x,y in zip(a,b)))

def add(a,b): return tuple(x+y for x,y in zip(a,b))

def sub(a,b): return tuple(x-y for x,y in zip(a,b))

def mul(a,c): return tuple(x*c for x in a)

def dot(a,b): return sum(x*y for x,y in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def unit(a):
    l=sqrt(dot(a,a))
    return mul(a,1/l) if l>EPS else tuple(0.0 for _ in a)

def mix(a,b,t): return tuple(lerp(x,y,t) for x,y in zip(a,b))

def polylen(p):
    return sum(dist(a,b) for a,b in zip(p,p[1:]))

def polyarea(p):
    return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))/2

def bounds(p):
    return min(x for x,y in p),min(y for x,y in p),max(x for x,y in p),max(y for x,y in p)

def curve(p0,p1,p2,p3,n=64):
    pts=[]
    for t in seq(0,1,n):
        a=1-t
        pts.append(tuple(a*a*a*x+3*a*a*t*y+3*a*t*t*z+t*t*t*w for x,y,z,w in zip(p0,p1,p2,p3)))
    return pts

def join(*paths):
    out=[]
    for p in paths:
        for xy in p:
            if not out or dist(out[-1],xy)>1e-8: out.append(tuple(xy))
    if len(out)>2 and dist(out[0],out[-1])<1e-8: out.pop()
    return out

def ellipse(cx,cy,rx,ry,n=128):
    return [(cx+rx*cos(2*pi*i/n), cy+ry*sin(2*pi*i/n)) for i in range(n)]

def arc_table(p):
    lens=[0.0]
    for a,b in zip(p,p[1:]): lens.append(lens[-1]+dist(a,b))
    return lens

def at_length(p,s,ls=None):
    ls=ls if ls is not None else arc_table(p)
    s=clamp(s,0,ls[-1])
    i=min(len(p)-2,max(0,bisect_right(ls,s)-1))
    return mix(p[i],p[i+1],(s-ls[i])/max(EPS,ls[i+1]-ls[i]))

def section(p,s0,s1):
    ls=arc_table(p)
    return [at_length(p,s0,ls)]+[pt for pt,l in zip(p,ls) if s0+EPS<l<s1-EPS]+[at_length(p,s1,ls)]

def offset(p,d=SA):
    """Mitered polygon offset, in same coordinate system as sewing line.
    Smooth sampled curves have small miter errors; miter cap on sharp joins.
    """
    orient=1 if polyarea(p)>0 else -1
    out=[]
    for i,b in enumerate(p):
        a,c=p[i-1],p[(i+1)%len(p)]
        t1,t2=unit(sub(b,a)),unit(sub(c,b))
        n1=(orient*t1[1],-orient*t1[0])
        n2=(orient*t2[1],-orient*t2[0])
        ds=1+dot(n1,n2)
        if ds<1e-6:
            out.extend([add(b,mul(n1,d)),add(b,mul(n2,d))]); continue
        m=mul(add(n1,n2),d/ds)
        if dist(m,(0,0))>3.0*d:
            a0=atan2(n1[1],n1[0]);a1=atan2(n2[1],n2[0])
            delta=(a1-a0)%(2*pi) if orient>0 else -((a0-a1)%(2*pi))
            if abs(delta)<=pi+1e-7:
                out.extend([add(b,(d*cos(a),d*sin(a))) for a in seq(a0,a0+delta,max(4,int(abs(delta)/.035)+1))])
            else:out.extend([add(b,mul(n1,d)),add(b,mul(n2,d))])
        else: out.append(add(b,m))
    return out

# ---- V3: five longitudinal gores forming a gently waisted capsule ----------
HEAD_HALF=125.0
SHOULDER=66.0
CAP_LEN=HEAD_HALF-SHOULDER
END_Y, END_Z=60.5,62.5
WAIST=.08
Z_BOTTOM=134.
HEAD_Z=Z_BOTTOM+END_Z*(1-WAIST)
HEAD_RETURN=90.
# x/r profile is C1 at the shoulder; elliptical round ends taper continuously
# to a point. Centre circumference is 8% shorter than at the two cheeks.
def barrel(x):
    x=abs(x)
    if x<=SHOULDER:return 1-WAIST*cos(pi*x/(2*SHOULDER))**2
    q=clamp((x-SHOULDER)/CAP_LEN)
    return sqrt(max(0,1-q*q))
# End-section arc length lookup for the ellipse (used by all gores).
ELL_TH=seq(0,2*pi,4096)
ELL_P=[(-END_Y*sin(a),-END_Z*cos(a)) for a in ELL_TH]
ELL_L=arc_table(ELL_P)
CIRC=ELL_L[-1]
def arc_at(a):
    a=clamp(a,0,2*pi)
    j=min(len(ELL_TH)-2,max(0,bisect_right(ELL_TH,a)-1))
    return lerp(ELL_L[j],ELL_L[j+1],(a-ELL_TH[j])/(ELL_TH[j+1]-ELL_TH[j]))
def theta_at(s):
    s=clamp(s,0,CIRC)
    j=min(len(ELL_L)-2,max(0,bisect_right(ELL_L,s)-1))
    return lerp(ELL_TH[j],ELL_TH[j+1],(s-ELL_L[j])/max(EPS,ELL_L[j+1]-ELL_L[j]))
# Crown seam between B1 and B2, front panel has a continuous 90-degree face,
# B3 provides a continuous underside big enough to reinforce the open neck.
GORE_DEG={'B1':(0.,45.),'A1':(45.,135.),'B3':(135.,225.),'A2':(225.,315.),'B2':(315.,360.)}
GORE_ARC={pid:(arc_at(a*pi/180),arc_at(b*pi/180)) for pid,(a,b) in GORE_DEG.items()}
GORE_W={pid:b-a for pid,(a,b) in GORE_ARC.items()}
# Reference meridian, parametrized densely by arclength rather than axial x
# to handle the vertical tangents at the capsule's tips.
_profile=join([(-SHOULDER-CAP_LEN*cos(a),sin(a)) for a in seq(0,pi/2,512)],
              [(x,barrel(x)) for x in seq(-SHOULDER,SHOULDER,640)],
              [(SHOULDER+CAP_LEN*cos(a),sin(a)) for a in seq(pi/2,0,512)])
PX=[x for x,k in _profile]; PK=[k for x,k in _profile]
REF_R=sqrt((END_Y**2+END_Z**2)/2)
PT=arc_table([(x,k*REF_R) for x,k in _profile])
# The ends flatten as fan-shaped polar rows near the tips and as straight
# circumferential rows in the middle. This avoids forcing a spherical tip
# into a straight cross-row (high shear) while maintaining matched edges.
FLAT_EASE=.12
GORE_ALPHA={pid:W/(2*REF_R) for pid,W in GORE_W.items()}
def cap_blend(x,k):
    return max(0.,1-k*k) if abs(x)>SHOULDER else 0.
def row_h(pid,x,k):
    a=GORE_ALPHA[pid]; b=cap_blend(x,k)
    return REF_R*k*((1-b)*a+b*sin(a))
HROWS={pid:[row_h(pid,x,k) for x,k in _profile] for pid in GORE_DEG}
PS=[0.]
for i in range(len(PT)-1):
    dt=PT[i+1]-PT[i]
    dh=max(abs(hh[i+1]-hh[i]) for hh in HROWS.values())
    PS.append(PS[-1]+sqrt(dt*dt+FLAT_EASE*dh*dh))
HEAD_SEAM=PS[-1]
GORE_U={};GORE_H=HROWS
for pid,hh in HROWS.items():
    uu=[0.]
    for i in range(len(PS)-1):
        ds=PS[i+1]-PS[i]; dh=hh[i+1]-hh[i]
        uu.append(uu[-1]+sqrt(max(EPS*EPS,ds*ds-dh*dh)))
    mid=uu[-1]/2; GORE_U[pid]=[a-mid for a in uu]

def interp(xs,ys,x):
    x=clamp(x,xs[0],xs[-1]); i=min(len(xs)-2,max(0,bisect_right(xs,x)-1))
    return lerp(ys[i],ys[i+1],(x-xs[i])/max(EPS,xs[i+1]-xs[i]))
def seam_at_x(x):return interp(PX,PS,x)
def profile_at_s(s):return interp(PS,PX,s),interp(PS,PK,s)
def gore_width(pid,s):return interp(PS,GORE_H[pid],s)
def gore_u(pid,s):return interp(PS,GORE_U[pid],s)
def gore_flat(pid,s,f):
    x,k=profile_at_s(s);a=GORE_ALPHA[pid];b=cap_blend(x,k)
    lam=(2*f-1)*a
    v=REF_R*k*((1-b)*lam+b*sin(lam))
    if f==0.: v=-gore_width(pid,s)
    if f==1.: v=gore_width(pid,s)
    u=gore_u(pid,s)+(1 if x<0 else -1)*b*REF_R*k*(cos(lam)-cos(a))
    return u,v
def gore_world(pid,s,f,extra=0.):
    x,k=profile_at_s(s); aa,bb=GORE_ARC[pid]; a=theta_at(lerp(aa,bb,clamp(f)))
    y=-END_Y*k*sin(a); z=HEAD_Z+END_Z*k*cos(a)
    if extra:
        ny,nz=unit((-sin(a)/END_Y,cos(a)/END_Z));y+=ny*extra;z+=nz*extra
    return x,y,z
def _row_fraction_at_v(pid,s,v):
    x,k=profile_at_s(s);a=GORE_ALPHA[pid];b=cap_blend(x,k)
    if k<1e-9:return .5
    z=v/(REF_R*k); lam=clamp(z,-a,a)
    for _ in range(7):
        lam=clamp(lam-((1-b)*lam+b*sin(lam)-z)/max(.15,1-b+b*cos(lam)),-a,a)
    return (lam/a+1)/2
def gore_map_flat(pid,u,v,extra=0.):
    lo,hi=0.,HEAD_SEAM
    for _ in range(28):
        s=(lo+hi)/2; f=_row_fraction_at_v(pid,s,v)
        q=gore_flat(pid,s,f)[0]
        if q<u:lo=s
        else:hi=s
    s=(lo+hi)/2;f=_row_fraction_at_v(pid,s,v)
    return gore_world(pid,s,f,extra)
# Sewing marks on each edge use common flat arclength, from left tip to right.
SEAMS=[('K0','B2',1,'B1',0),('K1','B1',1,'A1',0),('K2','A1',1,'B3',0),
       ('K3','B3',1,'A2',0),('K4','A2',1,'B2',0)]
EDGE_CODE={'B1':('K0','K1'),'A1':('K1','K2'),'B3':('K2','K3'),'A2':('K3','K4'),'B2':('K4','K0')}
# 5 intermediate marks; avoid overlap with ear endpoints by selecting
# ordinary marks on either side of the ear spans and turning opening.
HEAD_MARKS=[(HEAD_SEAM*f,str(i)) for i,f in enumerate((.12,.33,.50,.67,.88),1)]
EAR_CENTERS=[seam_at_x(-71.),seam_at_x(71.)]
EAR_SPANS=[(s-EAR_BASE/2,s+EAR_BASE/2) for s in EAR_CENTERS]
TURN_HEAD=(HEAD_SEAM/2-HEAD_RETURN/2,HEAD_SEAM/2+HEAD_RETURN/2)
GS=unique(seq(0,HEAD_SEAM,384)+[s for s,_ in HEAD_MARKS]+[s for a,b in EAR_SPANS for s in seq(a,b,32)]+list(TURN_HEAD))
def gore_edge(pid,f,s0=None,s1=None):
    ss=GS if s0 is None else seq(s0,s1,120)
    return [gore_flat(pid,s,f) for s in ss]
GORE_OUT={pid:join(gore_edge(pid,0),list(reversed(gore_edge(pid,1)))) for pid in GORE_DEG}
A1_OUT=GORE_OUT['A1'];A2_OUT=GORE_OUT['A2']
# Face placement on the actual flattened A1 (circle templates remain circles).
EYE_X=gore_flat('A1',seam_at_x(64.0),.5)[0]
EYE_V=-1.

# ---- Body D, open neck ----------------------------------------------------
# Right-hand sewing outline from neck end to bottom-right (v down).
BR=join(curve((BODY_NECK/2,0),(35,8),(41,24),(41,42),72),
        curve((41,42),(41,55),(41.5,66),(38,76),64),
        curve((38,76),(35.5,84),(32.5,BODY_H),(28.5,BODY_H),72))
BRL=arc_table(BR)
ARM_CENTER=38.0
ARM_SPAN=(ARM_CENTER-ARM_BASE/2,ARM_CENTER+ARM_BASE/2)
BODY_LEG_X=15.0
LEG_SPAN=(BODY_LEG_X-LEG_BASE/2,BODY_LEG_X+LEG_BASE/2)
BODY_OUT=join([(-BODY_NECK/2,0)],BR,[(-BR[-1][0],BODY_H)],
        [(-x,v) for x,v in reversed(BR)])
BR_V=[v for x,v in BR]

def body_w(v):
    v=clamp(v,0,BODY_H)
    i=min(len(BR)-2,max(0,bisect_right(BR_V,v)-1))
    x0,v0=BR[i]; x1,v1=BR[i+1]
    return lerp(x0,x1,(v-v0)/max(EPS,v1-v0))

# Body top half-rim length = BODY_NECK, ellipse on B2 sized by arclength, not by diameter.
_rim0=[(-cos(t), NECK_RATIO*sin(t)) for t in seq(0,pi,2048)]
NECK_A=BODY_NECK/polylen(_rim0)
NECK_B=NECK_A*NECK_RATIO
RIM_HALF=[mul(p,NECK_A) for p in _rim0]
RIM_L=arc_table(RIM_HALF)
NECK_OUT=ellipse(0.,0.,NECK_A,NECK_B,180)

def rim_point(f):
    return at_length(RIM_HALF,clamp(f)*RIM_L[-1],RIM_L)

def cross_arc(w,u,theta):
    if w<=EPS: return 0.,0.
    if abs(theta)<1e-6: return w*u,0.
    radius=w/theta
    return radius*sin(theta*u), radius*(cos(theta*u)-cos(theta))

def body_map(x,v,front=True):
    w=body_w(v); u=clamp(x/max(w,EPS),-1,1)
    theta=.78*smooth((BODY_H-v)/48)
    xx,depth=cross_arc(w,u,theta)
    taper=1-smooth(v/28)
    rx,ry=rim_point((u+1)/2)
    nx,ny,nz=gore_map_flat("B3",rx,-ry if front else ry)
    xx=lerp(xx,nx,taper)
    yy=lerp(depth*(-1 if front else 1),ny,taper)
    z=Z_BOTTOM-v+taper*(nz-Z_BOTTOM)
    return xx,yy,z

def body_side_point(s,side):
    x,v=at_length(BR,s,BRL)
    return body_map(side*x,v)

# Cape top (attachment marks copied to D back) and outer boundary.
CAPE_TOP=curve((-33,0),(-20,6),(20,6),(33,0),100)
CAPE_RIGHT=curve((33,0),(43,28),(69,64),(84,83),96)
CAPE_HEM=curve((84,83),(52,101),(-52,101),(-84,83),140)
CAPE_LEFT=[(-x,v) for x,v in reversed(CAPE_RIGHT)]
CAPE_OUT=join(CAPE_TOP,CAPE_RIGHT,CAPE_HEM,CAPE_LEFT)
HEM_L=arc_table(CAPE_HEM)
CAPE_TURN=(HEM_L[-1]/2-CAPE_RETURN/2,HEM_L[-1]/2+CAPE_RETURN/2)
CAPE_ATTACH_X=(-23.0,0.0,23.0)
CAPE_TX=[x for x,y in CAPE_TOP]
def cape_top_v(x):
    x=clamp(x,-33,33)
    i=min(len(CAPE_TOP)-2,max(0,bisect_right(CAPE_TX,x)-1))
    x0,v0=CAPE_TOP[i]; x1,v1=CAPE_TOP[i+1]
    return lerp(v0,v1,(x-x0)/(x1-x0))

CAPE_ANGLE=.32
CAPE_RADIUS=57.
_CTOP=body_map(0,6+cape_top_v(0),False)
CAP_Y0=_CTOP[1]+1.15-sin(CAPE_ANGLE)*cape_top_v(0)
CAP_Z0=_CTOP[2]+cos(CAPE_ANGLE)*cape_top_v(0)

def cape_x_curve(x):
    sign=1 if x>=0 else -1; ax=abs(x); xx=min(ax,33.)
    th=xx/CAPE_RADIUS
    sx,sy=CAPE_RADIUS*sin(th),CAP_Y0+CAPE_RADIUS*(cos(th)-1)
    ext=ax-xx
    if ext>0:
        theta=-th; L=18.; delta=min(ext,L)
        angle=theta*(1-delta/L)
        sx+=(sin(theta)-sin(angle))/(theta/L)
        sy+=(cos(angle)-cos(theta))/(theta/L)
        if ext>L: sx+=ext-L
    return sx*sign,sy

def cape_map(x,v,t=0.,back=False):
    # Near-isometric curved sheet, not a simulated fabric drape.
    x3,y0=cape_x_curve(x)
    y3=y0+sin(CAPE_ANGLE)*v+1.15*sin(x/19.)*smooth(v/75)
    z3=CAP_Z0-cos(CAPE_ANGLE)*v
    y3+=(0.45 if back else -0.45)*(1-t*t)
    return x3,y3,z3

def cape_body_tacks():
    # Place the back panel's three tacks at the cape's corresponding projected x,z.
    result=[]
    for x in CAPE_ATTACH_X:
        v=cape_top_v(x); tx,ty,tz=cape_map(x,v,1.)
        bv=clamp(Z_BOTTOM-tz,0,BODY_H)
        # account for the small neck z offset in D
        ux=0.
        for _ in range(3):
            lo,hi=-body_w(bv),body_w(bv)
            for _ in range(28):
                ux=(lo+hi)/2
                if body_map(ux,bv,False)[0]<tx: lo=ux
                else: hi=ux
            bv+=body_map(ux,bv,False)[2]-tz
        result.append((ux,bv))
    return result

# ---- Ear and limb 2D strip panel outlines and 3D seam mounts ---------------
EAR_CY=EAR_RY*sqrt(1-(EAR_BASE/(2*EAR_RX))**2)
EAR_H=EAR_CY+EAR_RY
def ear_w(v):
    return EAR_RX*sqrt(max(0,1-((v-EAR_CY)/EAR_RY)**2))
def ear_ws(v):
    return ear_w(v), .20*(v-6*(1-exp(-v/6)))
_ea0=acos(-EAR_CY/EAR_RY)
EAR_ROWS=unique([EAR_CY+EAR_RY*cos(a) for a in seq(_ea0,0,96)]+seq(0,EAR_H,28))
EAR_ROWS[0]=0.; EAR_ROWS[-1]=EAR_H

def limb_dims(arm):
    if arm: return ARM_BASE, ARM_LENGTH, 15.1, 15.0, 0.41
    return LEG_BASE, LEG_LENGTH, 14.3, 13.0, 0.10

def limb_width_shift(v,arm):
    base,length,wmax,tip,skew=limb_dims(arm)
    v=clamp(v,0,length); cyl=length-tip
    if v<=cyl:
        if v<12: w=lerp(base/2,wmax,smooth(v/12))
        else: w=lerp(wmax,wmax-1.0,smooth((v-12)/max(1,cyl-12)))
    else:
        w=(wmax-1.0)*sqrt(max(0,1-((v-cyl)/tip)**2))
    shift=skew*(v-8*(1-exp(-v/8)))
    return w,shift

def limb_rows(arm):
    base,length,wm,tip,skew=limb_dims(arm)
    cyl=length-tip
    return unique(seq(0,cyl,84)+[cyl+tip*sin(a) for a in seq(0,pi/2,60)])

def strip_outline(rows,ws):
    right=[]; left=[]
    for v in rows:
        w,shift=ws(v)
        right.append((shift+w,v)); left.append((shift-w,v))
    return join(left[:1],right,list(reversed(left)))

EAR_OUT=strip_outline(EAR_ROWS,ear_ws)
EAR_BASE_PATH=[(-EAR_BASE/2,0.),(EAR_BASE/2,0.)]
ARM_ROWS=limb_rows(True); LEG_ROWS=limb_rows(False)
ARM_OUT=strip_outline(ARM_ROWS,lambda v:limb_width_shift(v,True))
LEG_OUT=strip_outline(LEG_ROWS,lambda v:limb_width_shift(v,False))

def ear_mount(index):
    c=EAR_CENTERS[index]; side=-1 if index==0 else 1
    C=gore_world('B1',c,0.)
    base=lambda u:gore_world('B1',c+side*u,0.)
    T=unit(sub(base(.2),base(-.2)))
    N=(-side*T[2],0.,side*T[0])
    return C,T,N,base

def arm_mount(side):
    C=body_side_point(ARM_CENTER,side)
    T=unit(sub(body_side_point(ARM_CENTER+.1,side),body_side_point(ARM_CENTER-.1,side)))
    N=(-T[2]*side,0,T[0]*side)
    return C,T,N,lambda u:body_side_point(ARM_CENTER+u,side)

def leg_mount(side):
    C=body_map(side*BODY_LEG_X,BODY_H)
    return C,(side,0,0),(0.,0.,-1.),lambda u:body_map(side*(BODY_LEG_X+u),BODY_H)

def strip_map(x,v,ws,mount,front,kind):
    w,shift=ws(v); u=clamp((x-shift)/max(EPS,w),-1,1)
    if kind=='ear':
        # Almost flat ears; no thick stuffing.
        theta=.19*smooth(v/14)*smooth((EAR_H-v)/12)
    elif kind=='arm':
        theta=.69*smooth(v/22)*smooth((ARM_LENGTH-v)/16)
    else:
        theta=.69*smooth(v/19)*smooth((LEG_LENGTH-v)/14)
    xx,depth=cross_arc(w,u,theta)
    C,T,N,base_arc=mount
    # Preserve the base on the host stitching line; fade mount curvature above it.
    root_w,root_shift=ws(0.)
    base_u=root_w*u
    correction=sub(base_arc(base_u),add(C,mul(T,base_u)))
    p=add(add(C,mul(T,shift+xx)),mul(N,v))
    p=add(p,mul(correction,1-smooth(v/22)))
    return (p[0],p[1]+depth*(-1 if front else 1),p[2])

# ---- Face applique H and reinforcement J ----------------------------------
NOSE_OUT=join(curve((-10.5,-2.0),(-11,-6),(-5,-8),(0,-8),32),
              curve((0,-8),(5,-8),(11,-6),(10.5,-2),32),
              curve((10.5,-2),(10.2,3),(4.8,8),(0,8),32),
              curve((0,8),(-4.8,8),(-10.2,3),(-10.5,-2),32))
J_W,J_H,J_R=78.,54.,6.
def rounded_rect(w,h,r):
    out=[]
    for cx,cy,a in [(w/2-r,h/2-r,0),(-w/2+r,h/2-r,pi/2),
                    (-w/2+r,-h/2+r,pi),(w/2-r,-h/2+r,3*pi/2)]:
        out.extend([(cx+r*cos(t),cy+r*sin(t)) for t in seq(a,a+pi/2,24)])
    return out
J_OUT=rounded_rect(J_W,J_H,J_R)

# Pattern definitions. Seam outlines only; structural pieces get 8 mm offset.
PIECES={
    'A1':('头部前脸片',GORE_OUT['A1'],1,'白短毛绒',True),
    'A2':('头部后片',GORE_OUT['A2'],1,'白短毛绒',True),
    'B1':('头顶前条',GORE_OUT['B1'],1,'白短毛绒',True),
    'B2':('头顶后条',GORE_OUT['B2'],1,'白短毛绒',True),
    'B3':('头底片',GORE_OUT['B3'],1,'白短毛绒',True),
    'C':('耳片',EAR_OUT,4,'白短毛绒',True),
    'D':('躯干前/后片',BODY_OUT,2,'白短毛绒',True),
    'E':('手臂片',ARM_OUT,4,'白短毛绒',True),
    'F':('腿片',LEG_OUT,4,'白短毛绒',True),
    'G':('披风',CAPE_OUT,2,'红布',True),
    'H1':('眼睛外黑圆',ellipse(0,0,EYE_RADII[0],EYE_RADII[0],160),2,'黑毛毡',False),
    'H2':('眼睛白圆',ellipse(0,0,EYE_RADII[1],EYE_RADII[1],160),2,'白毛毡',False),
    'H3':('眼睛内黑圆',ellipse(0,0,EYE_RADII[2],EYE_RADII[2],160),2,'黑毛毡',False),
    'H4':('鼻子',NOSE_OUT,1,'黑毛毡',False),
    'J':('头底内加固片',J_OUT,1,'薄棉布/毡',False),
}
def cut_outline(pid):
    return offset(PIECES[pid][1]) if PIECES[pid][4] else PIECES[pid][1]

# ---- Mesh construction ----------------------------------------------------
@dataclass
class Panel:
    name: str
    pid: str
    material: str
    flat: list    # 2D stitch-line coordinates, mm
    verts: list   # 3D design coordinates, mm
    faces: list   # triangles
    sewn: bool=True

    def orient(self,want):
        # want = expected mean outward normal vector or function of polygon centre
        score=0.
        for i,j,k in self.faces:
            a,b,c=self.verts[i],self.verts[j],self.verts[k]
            normal=cross(sub(b,a),sub(c,a))
            expected=want(mul(add(add(a,b),c),1/3)) if callable(want) else want
            score+=dot(normal,expected)
        if score<0: self.faces=[(a,c,b) for a,b,c in self.faces]
        return self

def radial_panel(name,pid,material,outline,center,mapper,nr=20,front=True,sewn=True):
    # Mapper (x,v,t) t = fractional distance from centre to boundary.
    flat=[center]; verts=[mapper(*center,0.)]; faces=[]; n=len(outline)
    prev=None
    for ri in range(1,nr+1):
        t=ri/nr
        ids=[]
        for p in outline:
            xy=mix(center,p,t); ids.append(len(flat));flat.append(xy);verts.append(mapper(*xy,t))
        if prev is None:
            for i in range(n): faces.append((0,ids[i],ids[(i+1)%n]))
        else:
            for i in range(n):
                j=(i+1)%n
                faces.extend([(prev[i],ids[i],ids[j]),(prev[i],ids[j],prev[j])])
        prev=ids
    return Panel(name,pid,material,flat,verts,faces,sewn).orient((0,-1 if front else 1,0))

def grid_panel(name,pid,material,rows,extent,mapper,columns,front=True,sewn=True,expected=None,flat_mapper=None):
    flat=[];verts=[];faces=[]; prev=None
    for r in rows:
        lo,hi=extent(r)
        fs=columns if hi-lo>1e-6 else [.5]
        ids=[]
        for f in fs:
            xy=(lerp(lo,hi,f),r); ids.append(len(flat));flat.append(flat_mapper(*xy) if flat_mapper else xy);verts.append(mapper(*xy))
        if prev is not None:
            if len(prev)==1:
                for i in range(len(ids)-1): faces.append((prev[0],ids[i],ids[i+1]))
            elif len(ids)==1:
                for i in range(len(prev)-1): faces.append((prev[i],ids[0],prev[i+1]))
            else:
                for i in range(len(ids)-1):
                    faces.extend([(prev[i],prev[i+1],ids[i+1]),(prev[i],ids[i+1],ids[i])])
        prev=ids
    return Panel(name,pid,material,flat,verts,faces,sewn).orient(expected or (0,-1 if front else 1,0))

def head_gore(pid):
    names={'A1':' Face gore','A2':' Rear gore','B1':' Crown front gore','B2':' Crown rear gore','B3':' Bottom gore'}
    flat=[];verts=[];faces=[];prev=None
    for s in GS:
        fs=[.5] if gore_width(pid,s)<1e-6 else seq(0,1,38)
        ids=[]
        for f in fs:
            ids.append(len(flat));flat.append(gore_flat(pid,s,f));verts.append(gore_world(pid,s,f))
        if prev is not None:
            if len(prev)==1:
                for i in range(len(ids)-1):faces.append((prev[0],ids[i],ids[i+1]))
            elif len(ids)==1:
                for i in range(len(prev)-1):faces.append((prev[i],ids[0],prev[i+1]))
            else:
                for i in range(len(ids)-1):
                    faces.extend([(prev[i],prev[i+1],ids[i+1]),(prev[i],ids[i+1],ids[i])])
        prev=ids
    return Panel(pid+names[pid],pid,'plush',flat,verts,faces,True).orient(lambda p:(0.,p[1],p[2]-HEAD_Z))

def body_panel(front):
    rows=unique(seq(0,BODY_H,70)+BR_V+[at_length(BR,s,BRL)[1] for s in seq(*ARM_SPAN,32)])
    cols=unique(seq(0,1,40)+[(x/BR[-1][0]+1)/2 for s in (-1,1) for x in [s*LEG_SPAN[0],s*BODY_LEG_X,s*LEG_SPAN[1]]])
    return grid_panel('D '+('Front' if front else 'Back'),'D','plush',rows,
                 lambda v:(-body_w(v),body_w(v)),lambda x,v:body_map(x,v,front),cols,front)

def assembled_panels(include_details=True):
    result=[]
    result.extend([head_gore(pid) for pid in ('A1','A2','B1','B2','B3')])
    for i in (0,1):
        for front in (True,False):
            mount=ear_mount(i)
            def extent(v):
                w,c=ear_ws(v);return c-w,c+w
            result.append(grid_panel('C '+('L' if i==0 else 'R')+' '+('front' if front else 'back'),'C','plush',
                EAR_ROWS,extent,lambda x,v,fr=front,mount=mount:strip_map(x,v,ear_ws,mount,fr,'ear'),
                seq(0,1,32),front))
    result.extend([body_panel(True),body_panel(False)])
    for arm in (True,False):
        pid='E' if arm else 'F'; rows=ARM_ROWS if arm else LEG_ROWS
        for side in (-1,1):
            m=arm_mount(side) if arm else leg_mount(side)
            ws=lambda v,arm=arm:limb_width_shift(v,arm)
            def extent(v):
                w,x=ws(v); return x-w,x+w
            for front in (True,False):
                result.append(grid_panel(pid+' '+('L' if side==-1 else 'R')+' '+('front' if front else 'back'),pid,'plush',
                    rows,extent,lambda x,v,fr=front,mount=m,ws=ws,kind='arm' if arm else 'leg':strip_map(x,v,ws,mount,fr,kind),
                    seq(0,1,32),front))
    for back in (False,True):
        result.append(radial_panel('G Cape '+('back' if back else 'front'),'G','red',
                       CAPE_OUT,(0.,50.),lambda x,v,t,b=back:cape_map(x,v,t,b),nr=22,front=not back))
    if include_details:
        for side in (-1,1):
            cx=side*EYE_X; cy=EYE_V
            for k,r in enumerate(EYE_RADII):
                pid='H'+str(k+1); outline=ellipse(cx,cy,r,r,120)
                result.append(radial_panel(pid+' '+('L' if side==-1 else 'R'),pid,'cream' if k==1 else 'black',
                      outline,(cx,cy),lambda x,v,t,k=k:gore_map_flat("A1",x,v,extra=0.75*(k+1)),nr=15,front=True,sewn=False))
        npts=[(x,y+EYE_V) for x,y in NOSE_OUT]
        result.append(radial_panel('H4 Nose','H4','black',npts,(0.,EYE_V),
                      lambda x,v,t:gore_map_flat('A1',x,v,extra=.85),nr=14,front=True,sewn=False))
    return result

def seam_edges(panel):
    e={}
    for face in panel.faces:
        for i,j in zip(face,face[1:]+face[:1]):
            k=tuple(sorted((i,j)));e[k]=e.get(k,0)+1
    return [k for k,v in e.items() if v==1]

def panel_normals(panel):
    ns=[(0.,0.,0.) for _ in panel.verts]
    for i,j,k in panel.faces:
        a,b,c=panel.verts[i],panel.verts[j],panel.verts[k]
        n=cross(sub(b,a),sub(c,a))
        for q in (i,j,k): ns[q]=add(ns[q],n)
    return [unit(n) for n in ns]

# Print/export checking data, independent from Blender:
def matching_lengths():
    pairs=[]
    for code,a,fa,b,fb in SEAMS:
        pairs.append((a+' '+code,b+' '+code,polylen(gore_edge(a,fa)),polylen(gore_edge(b,fb)),
                      '返口' if code=='K3' else '夹耳根' if code=='K0' else ''))
    def panel_circ(p):return polylen(p+[p[0]])
    pairs.append(('C front (each)','C back (each)',panel_circ(EAR_OUT)-EAR_BASE,panel_circ(EAR_OUT)-EAR_BASE,'根部不缝'))
    for i,(a,b) in enumerate(EAR_SPANS):
        for pid,f in [('B1',0.),('B2',1.)]:
            pairs.append(('C '+('L' if i==0 else 'R')+' root',pid+' crown span',EAR_BASE,polylen(gore_edge(pid,f,a,b)),'夹缝，双层根部'))
    body_s=2*BRL[-1]+2*BR[-1][0]
    pairs.append(('D front','D back',body_s,body_s,'除上边 N'))
    pairs.append(('E front (each)','E back (each)',panel_circ(ARM_OUT)-ARM_BASE,panel_circ(ARM_OUT)-ARM_BASE,'根部不缝'))
    pairs.append(('F front (each)','F back (each)',panel_circ(LEG_OUT)-LEG_BASE,panel_circ(LEG_OUT)-LEG_BASE,'根部不缝'))
    for side in ('L','R'):
        pairs.append(('E '+side+' root','D '+side+' arm span',ARM_BASE,polylen(section(BR,*ARM_SPAN)),'夹缝，双层根部'))
        pairs.append(('F '+side+' root','D '+side+' leg span',LEG_BASE,LEG_SPAN[1]-LEG_SPAN[0],'夹缝，双层根部'))
    pairs.append(('D neck rim (2 x N)','B3 neck ellipse',2*BODY_NECK,polylen(NECK_OUT+[NECK_OUT[0]]),'表面联结，不在 B3 剪洞'))
    cp=panel_circ(CAPE_OUT)
    pairs.append(('G front','G back',cp,cp,'总周长（含返口）'))
    pairs.append(('G front stitched','G back stitched',cp-CAPE_RETURN,cp-CAPE_RETURN,'留返口'))
    return pairs

if __name__=='__main__':
    print('Gore common seam',HEAD_SEAM,'CIRC',CIRC,'NECK',2*NECK_A,2*NECK_B,'EYE_X',EYE_X)
    pp=assembled_panels();xyz=[v for p in pp for v in p.verts]
    print('bounds',[min(v[i] for v in xyz) for i in range(3)],[max(v[i] for v in xyz) for i in range(3)])
    for a,b,l,r,n in matching_lengths():print(a,b,round(l,4),round(r,4),round(abs(l-r),4))
