"""Vertical section of the V3.2 ear envelope (illustration, not physics)."""
import mochi_core as m
import draw_patterns as d
ACC=d.ACC; INK=d.INK; MUTED=d.MUTED; BLUE=d.BLUE
STAY="#B17A47"; FILL="#F1E5C9"
def section_profile(g,cx,base,k=1.5):
    # Centerline vertical section from actual 3D ear envelope. Local dimensions (mm).
    vv=m.seq(0,m.EAR_H,100)
    ds=[m.ear_face_depth(m.ear_ws(v)[1],v) for v in vv]
    a=[(cx-x*k,base-v*k) for x,v in zip(ds,vv)]
    b=[(cx+x*k,base-v*k) for x,v in zip(ds,vv)]
    g.path(a+list(reversed(b)),(INK,.4,()),True,FILL)
    g.path(a,(INK,.72,()));g.path(b,(INK,.72,()))
    d.line(g,a[-1],b[-1],(ACC,1.8,()))
    # C3 shown along inside front wall through root seam, idealized.
    pv=m.seq(0.,20.,32)
    p=[(cx-(m.ear_face_depth(m.ear_ws(v)[1],v)*k)*.78,base-v*k) for v in pv]
    p=[(cx,base+6.5*k)]+p
    g.path(p,(STAY,1.55,()))
    d.line(g,(cx-23,base),(cx+23,base),(BLUE,.75,()))
    # Dimension bar across 17 mm around maximal depth.
    i=max(range(len(ds)),key=lambda i:ds[i])
    yy=base-vv[i]*k;aa,bb=a[i],b[i]
    d.arrow(g,(bb[0],yy),(aa[0],yy),(ACC,.34,()),1.8)
    d.arrow(g,(aa[0],yy),(bb[0],yy),(ACC,.34,()),1.8)
    g.text(cx,yy-2.2,'约 17 mm',2.8,'m',ACC,True)
    d.small(g,cx,base-34,'PP 棉','m',INK)
    d.small(g,cx,base-12,'根部少填','m',MUTED)
    g.text(cx-25,base+6,'C3 根衬',2.7,'r',STAY,True)
    d.line(g,(cx-24,base+5),(cx-1.1,base+2),(STAY,.25,()))
    d.small(g,cx+3,base+9,'K0 夹缝（根弧 32 mm）','l',BLUE)
