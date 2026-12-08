"""One geometry source to A4 vector PDF and full-size vector SVG."""
import math, os, pathlib, html, contextlib
import mochi_core as m
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=ROOT/'outputs'
FONT_LIGHT=os.environ.get('MOCHI_FONT_REG','/System/Library/Fonts/STHeiti Light.ttc')
FONT_BOLD=os.environ.get('MOCHI_FONT_BOLD','/System/Library/Fonts/STHeiti Medium.ttc')
pdfmetrics.registerFont(TTFont('CN',FONT_LIGHT,subfontIndex=int(os.environ.get('MOCHI_FONT_INDEX','0'))))
pdfmetrics.registerFont(TTFont('CNB',FONT_BOLD,subfontIndex=int(os.environ.get('MOCHI_FONT_INDEX','0'))))

W,H=297.,210.
INK='#1F2529'; MUTED='#52626B'; GRAY='#6B747A'; ACC='#176171'; RED='#A94B29'; BLUE='#29486A'; PALE='#EEF2F2'; LINE='#B8C2C3'
CUT=(INK,.47,())
SEW=(INK,.28,(2.8,1.5))
INSERT=(BLUE,.55,(1.15,.85))
TURN=(RED,.60,(3.1,1.,.60,1.))
GUIDE=(GRAY,.26,(1.0,1.35))
JOIN=(MUTED,.26,(4.,1.4,.7,1.4))
TICK=(INK,.34,())
FINE=(GRAY,.21,())
SOLID=(INK,.30,())

def shift(p,o): return p[0]+o[0],p[1]+o[1]
def pts_shift(p,o): return [shift(x,o) for x in p]

class PDF:
    def __init__(self,path,w=W,h=H):
        self.w,self.h=w,h
        self.c=canvas.Canvas(str(path),pagesize=(w*mm,h*mm),pageCompression=1)
        self.c.setTitle('Mochiguman | 30 cm 舞台道具纸样 | V3.2')
        self.c.setAuthor('Stage prop design')
    def path(self,p,style=SOLID,closed=False,fill=None):
        if len(p)<2:return
        col,width,dash=style; c=self.c
        c.setStrokeColor(HexColor(col)); c.setLineWidth(width*mm)
        c.setDash([a*mm for a in dash] if dash else [])
        c.setLineCap(0);c.setLineJoin(1)
        if fill: c.setFillColor(HexColor(fill))
        q=c.beginPath();q.moveTo(p[0][0]*mm,(self.h-p[0][1])*mm)
        for x,y in p[1:]:q.lineTo(x*mm,(self.h-y)*mm)
        if closed:q.close()
        c.drawPath(q,stroke=1,fill=1 if fill else 0)
    def rect(self,x,y,w,h,style=SOLID,fill=None):self.path([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],style,True,fill)
    def text(self,x,y,s,size=3.0,anchor='l',color=INK,bold=False):
        c=self.c;c.setFillColor(HexColor(color));c.setFont('CNB' if bold else 'CN',size*mm)
        fn={'l':c.drawString,'m':c.drawCentredString,'r':c.drawRightString}[anchor]
        fn(x*mm,(self.h-y)*mm,str(s))
    @contextlib.contextmanager
    def clip(self,x,y,w,h):
        self.c.saveState(); p=self.c.beginPath();p.rect(x*mm,(self.h-y-h)*mm,w*mm,h*mm);self.c.clipPath(p,stroke=0,fill=0)
        yield
        self.c.restoreState()
    @contextlib.contextmanager
    def group(self,_):yield
    def page(self):self.c.showPage()
    def save(self):self.c.save()

class SVG:
    def __init__(self,path,w,h):
        self.w,self.h=w,h;self.file=path
        self.lines=[f'<svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">',
                    '<title>Mochiguman 30 cm / V3.2 complete sewing patterns</title>',
                    '<desc>Real units in mm. Solid cut outline; dashed stitch outline; 8 mm allowance except C3, H and J. Not test-sewn.</desc>',
                    '<g font-family="Heiti SC, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif">']
    def path(self,p,style=SOLID,closed=False,fill=None):
        if len(p)<2:return
        col,width,dash=style
        d='M '+' L '.join(f'{x:.4f},{y:.4f}' for x,y in p)+(' Z' if closed else '')
        ds=f' stroke-dasharray="{" ".join(map(str,dash))}"' if dash else ''
        self.lines.append(f'<path d="{d}" stroke="{col}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="butt"{ds} fill="{fill or "none"}"/>')
    def rect(self,x,y,w,h,style=SOLID,fill=None):self.path([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],style,True,fill)
    def text(self,x,y,s,size=3.0,anchor='l',color=INK,bold=False):
        a={'l':'start','m':'middle','r':'end'}[anchor]
        self.lines.append(f'<text x="{x:.4f}" y="{y:.4f}" font-size="{size}" text-anchor="{a}" fill="{color}" font-weight="{"600" if bold else "400"}">{html.escape(str(s))}</text>')
    @contextlib.contextmanager
    def group(self,id):
        self.lines.append('<g id="'+html.escape(id)+'">');yield;self.lines.append('</g>')
    def save(self):
        self.lines+=['</g>','</svg>'];self.file.write_text('\n'.join(self.lines),encoding='utf-8')

def line(d,a,b,style=SOLID): d.path([a,b],style)
def small(d,x,y,s,anchor='l',color=MUTED,bold=False):d.text(x,y,s,2.6,anchor,color,bold)
def label(d,x,y,s,anchor='m',color=INK,size=2.6):d.text(x,y,s,size,anchor,color,True)
def crossmark(d,p,r=2.,style=TICK):
    x,y=p;line(d,(x-r,y),(x+r,y),style);line(d,(x,y-r),(x,y+r),style)
def dotmark(d,p,r=.9,color=INK):
    d.path(m.ellipse(*p,r,r,24),(color,.24,()),True,color)
def arrow(d,a,b,style=SOLID,tip=2.3):
    line(d,a,b,style);u=m.unit(m.sub(b,a));n=(-u[1],u[0])
    d.path([m.add(m.sub(b,m.mul(u,tip)),m.mul(n,tip*.46)),b,m.sub(m.sub(b,m.mul(u,tip)),m.mul(n,tip*.46))],style)
def grain(d,o,a,b,txt='毛流',tx=None):
    A,B=shift(a,o),shift(b,o);arrow(d,A,B,(MUTED,.32,()),2.5)
    if tx is None: tx=(a[0]+5,(a[1]+b[1])/2+1)
    small(d,*shift(tx,o),txt)
def outline(d,pid,o):
    p=m.PIECES[pid][1];q=m.cut_outline(pid)
    d.path(pts_shift(q,o),CUT,True)
    if m.PIECES[pid][4]:d.path(pts_shift(p,o),SEW,True)
def tick(d,o,p,n,code=None,inside=5.,extra=(0,0),size=2.5):
    n=m.unit(n);line(d,shift(p,o),shift(m.add(p,m.mul(n,5.1)),o),TICK)
    if code:
        q=m.add(m.sub(p,m.mul(n,inside)),extra)
        label(d,*shift(q,o),code,size=size)
def seg(d,o,p,style):d.path(pts_shift(p,o),style)
def header(d,n,title,sub):
    d.text(12,11.6,'MOCHIGUMAN  /  30 CM    •    V3.2',3.1,'l',ACC,True)
    d.text(285,11.6,f'{n:02d} / 14     A4 横向',2.7,'r',MUTED)
    d.text(12,19.3,title,5.0,'l',INK,True)
    d.text(285,19.3,sub,2.7,'r',MUTED)
def footer(d,n):
    small(d,12,202.4,'V3.2 完整纸样 · 未经试缝   |   按 100% / 实际大小打印；不要缩放')
    # Exactly 50 mm horizontally, on every page.
    y=201.;x=234.
    line(d,(x,y),(x+50,y),TICK)
    for i in range(0,51,10):line(d,(x+i,y-1.4),(x+i,y+1.4),TICK)
    small(d,x+25,y-2.2,'50 mm 校准', 'm')
def multiline(d,x,y,lines,size=3.15,step=5.1,color=INK):
    for i,s in enumerate(lines):d.text(x,y+i*step,s,size,'l',color)
def gore_normal(pid,s,f):
    a=m.gore_flat(pid,max(0,s-.2),f);b=m.gore_flat(pid,min(m.HEAD_SEAM,s+.2),f)
    t=m.unit(m.sub(b,a))
    return (t[1],-t[0]) if f==0 else (-t[1],t[0])
def gore_piece(d,pid,o):
    with d.group(pid):
        outline(d,pid,o)
        # Net tips are the five-way sewing junctions.
        for s,tag in [(0.,'L'),(m.HEAD_SEAM,'R')]:
            p=m.gore_flat(pid,s,.5)
            crossmark(d,shift(p,o),1.35,TICK)
            label(d,*shift((p[0]+(9 if tag=='L' else -9),p[1]+1),o),tag,size=2.6)
        for f,code in enumerate(m.EDGE_CODE[pid]):
            for ss,no in m.HEAD_MARKS:
                if code=='K0' and no in ('2','4'):continue
                p=m.gore_flat(pid,ss,float(f));n=gore_normal(pid,ss,float(f))
                # Code in allowance; central label shifted off vertical tape line.
                t=m.unit(m.sub(m.gore_flat(pid,min(m.HEAD_SEAM,ss+.2),float(f)),m.gore_flat(pid,max(0,ss-.2),float(f))))
                ex=m.mul(t,4.7 if ss<=m.HEAD_SEAM/2 else -4.7)
                tick(d,o,p,n,code+'-'+no,inside=-3.6,extra=(ex[0],ex[1]+.75),size=2.4)
            if code=='K0':
                for k,(a,b) in enumerate(m.EAR_SPANS):
                    seg(d,o,m.gore_edge(pid,float(f),a,b),INSERT)
                    for ss,j in [(b if k==0 else a,1),(a if k==0 else b,2)]:
                        tick(d,o,m.gore_flat(pid,ss,float(f)),gore_normal(pid,ss,float(f)),('EL' if k==0 else 'ER')+str(j),
                             inside=6.,extra=(0,1.0),size=2.52)
            elif code=='K3':
                seg(d,o,m.gore_edge(pid,float(f),*m.TURN_HEAD),TURN)
                for j,ss in enumerate(m.TURN_HEAD,1):
                    tick(d,o,m.gore_flat(pid,ss,float(f)),gore_normal(pid,ss,float(f)),'O'+str(j),inside=7.3,extra=(0,.8),size=2.55)
        # piece-specific labels, body join, face, and nap.
        name=m.PIECES[pid][0]
        if pid=='A1':
            # Whole H1 circles and nose are traced on the good side of this piece.
            for side in (-1,1):
                c=shift((side*m.EYE_X,m.EYE_V),o)
                d.path(m.ellipse(*c,m.EYE_RADII[0],m.EYE_RADII[0],160),GUIDE,True)
                crossmark(d,c,2.8,FINE)
                label(d,c[0],c[1]+8.6,'H1 Ø76',color=MUTED,size=2.7)
                small(d,c[0],c[1]+13.5,'仅定位，不剪洞','m')
            d.path(pts_shift([(x,y+m.EYE_V) for x,y in m.NOSE_OUT],o),GUIDE,True)
            crossmark(d,shift((0,m.EYE_V),o),1.8,FINE)
            label(d,*shift((-14,-27),o),'A1 ×1',size=3.4)
            small(d,*shift((0,12.8),o),'H4','m')
            grain(d,o,(12,17),(12,34),'毛流',tx=(15,26))
        elif pid=='A2':
            for sign in (-1,1):
                label(d,*shift((sign*57,2),o),'A2 后片 × 1',size=3.6)
            grain(d,o,(-13,24),(-13,-13),'毛流',tx=(-10,8))
            label(d,*shift((30,-23),o),'K3 / O1-O2 留 90 mm',color=RED,size=2.75)
        elif pid in ('B1','B2'):
            for sign in (-1,1):
                label(d,*shift((sign*52,0),o),pid+(' 顶前条 ×1' if pid=='B1' else ' 顶后条 ×1'),size=3.25)
            # nap crown toward front/rear lower edge
            if pid=='B1':grain(d,o,(-12,-8),(-12,12),'毛流',tx=(-8,3))
            else:grain(d,o,(-12,12),(-12,-8),'毛流',tx=(-8,3))
            small(d,*shift((60,-8 if pid=='B1' else 12),o),'K0 夹耳','m',ACC)
        else:
            for sign in (-1,1):
                label(d,*shift((sign*76,-6),o),'B3 头底片 × 1',size=3.5)
            d.path(pts_shift(m.J_OUT,o),GUIDE,True)
            d.path(pts_shift(m.NECK_OUT,o),INSERT,True)
            for lab,p,dx,dy in [('N1',(-m.NECK_A,0),-7.,1.),('N3',(m.NECK_A,0),7.,1.),
                    ('N2',(0.,-m.NECK_B),0.,-2.8),('N4',(0.,m.NECK_B),0.,5.7)]:
                crossmark(d,shift(p,o),1.5,TICK)
                label(d,*shift((p[0]+dx,p[1]+dy),o),lab,size=2.4)
            label(d,*shift((0,-2),o),'颈部联结线',size=2.8,color=BLUE)
            label(d,*shift((0,4),o),'不 剪 洞',size=3.4,color=BLUE)
            small(d,*shift((-76,6),o),'J 贴 B3 反面','m')
            line(d,shift((-51,6),o),shift((-39,4),o),FINE)
            grain(d,o,(75,7),(75,29),'毛流 前→后',tx=(80,20))
            label(d,*shift((-24,36.5),o),'K3 / O1-O2 返口 90 mm',size=2.55,color=RED)

def ear_face(g,o):
    with g.group('C1'):
        outline(g,'C1',o)
        seg(g,o,m.EAR_BASE_PATH,TURN)
        for pt,code in [(m.EAR_BASE_PATH[0],'c1'),(m.EAR_BASE_PATH[-1],'c2')]:
            tick(g,o,pt,(0,-1),code,inside=-11.0,extra=(0,-1),size=2.8)
        for s,lab in m.EAR_BAND_MARKS:
            p=m.ear_outer_at(s)
            a,b=m.ear_outer_at(s-.1),m.ear_outer_at(s+.1);t=m.unit(m.sub(b,a));n=(t[1],-t[0])
            tick(g,o,p,n,lab,inside=5.5,extra=(0,.6),size=2.8)
        # Optional support patch positioning (inside, not a cut line).
        g.path(pts_shift(m.EAR_STAY_OUT,o),GUIDE,True)
        label(g,*shift((0,9),o),'C3 内衬',color=BLUE,size=2.65)
        small(g,*shift((0,15),o),'只贴每耳一片反面','m')
        label(g,*shift((0,27),o),'C1 耳面 × 4',size=3.6)
        grain(g,o,(-7,30),(-5,38),'毛流',tx=(-3,35))
def ear_band(g,o):
    with g.group('C2'):
        outline(g,'C2',o)
        U=m.EAR_BAND_U[-1]
        for x,lab in [(0,'c2'),(U,'c1')]:
            crossmark(g,shift((x,0),o),1.35,TICK)
            label(g,*shift((x,(-18 if lab=='c2' else -18)),o),lab,size=2.8)
        for s,lab in m.EAR_BAND_MARKS:
            u=m.ear_band_u(s);h=m.ear_band_w(s)/2
            # M masks on both exposed long edges; label off perpendicular tick.
            for sg in (-1,1):
                tick(g,o,(u,sg*h),(0,sg),lab,inside=-3.8,extra=(-4.8 if lab=='M1' else 4.8,0.6),size=2.6)
        label(g,*shift((U/2,1.5),o),'C2 侧围 × 2',size=3.3)
        grain(g,o,(U/2-19,20),(U/2+19,20),'毛流沿带长',tx=(U/2+24,21))
        small(g,*shift((U/2,-20),o),'两条净长边均 120.10 mm · 中间净宽 14 mm · 两端收为尖点','m')
def ear_stay(g,o):
    with g.group('C3'):
        outline(g,'C3',o)
        label(g,*shift((0,5),o),'C3 × 2',size=3.3)
        small(g,*shift((0,10),o),'26 × 28 mm','m')
        small(g,*shift((0,15),o),'不加缝份','m')
        # root fold reference only
        seg(g,o,[(-12,0),(12,0)],GUIDE)
        small(g,*shift((0,-1.8),o),'根线参考','m')

def ear_page(g):
    header(g,10,'C1 / C2 / C3  立体填棉耳','C1 ×4  ·  C2 ×2  ·  C3 ×2')
    g.text(18,34,'C1  耳前、后面片',4.1,'l',ACC,True)
    ear_face(g,(57.,66.))
    label(g,57,126,'根部 c1-c2 留开 32 mm',color=RED,size=3.0)
    small(g,57,132,'每耳两片互为镜像；外弧接 C2','m')
    g.text(104,34,'C2  渐窄侧围',4.1,'l',ACC,True)
    ear_band(g,(146.,64.))
    g.text(105,106,'C3  柔性根衬（立耳用）',3.85,'l',ACC,True)
    ear_stay(g,(121.,129.))
    multiline(g,144,120,['1.5-2 mm 柔软但较挺的毡，','或缝入型薄衬布；每只一片。','按 C1 虚线定位，跨根线约 7 mm。','不使用塑料硬板和金属丝。'],3.0,6.0)
    cal_square(g,228,124)
    g.rect(12,153,202,36,(LINE,.22,()),PALE)
    g.text(16,161,'裁剪 / 配对',3.7,'l',ACC,True)
    multiline(g,16,169,['C1 共 4 片：每耳一前一后，纸样正放、反放各两片；C2 共 2 片，C3 共 2 片。',
                           '沿 c2 → M1 → M2 → M3 → c1 把 C2 的两长边分别与两 C1 外弧缝合。',
                           'C1 根线留开用于翻面和填棉；毛流箭头、根线及全部 M 码转印。'],2.94,6.0)
    footer(g,10)

def body_piece(d,o):
    with d.group('D'):
        outline(d,'D',o)
        a,b=(-m.BODY_NECK/2,0),(m.BODY_NECK/2,0)
        seg(d,o,[a,b],TURN)
        for x,code in [(a[0],'N1'),(b[0],'N3')]:
            tick(d,o,(x,0),(0,-1),code,inside=5)
        crossmark(d,shift((0,0),o),2.,TICK)
        label(d,*shift((0,-11),o),'N2(前) / N4(后)',size=2.5)
        for side,tag in [(-1,'AL'),(1,'AR')]:
            sec=m.section(m.BR,*m.ARM_SPAN)
            seg(d,o,[(side*x,y) for x,y in sec],INSERT)
            for j,s in enumerate(m.ARM_SPAN,1):
                x,y=m.at_length(m.BR,s,m.BRL)
                a,b=m.at_length(m.BR,s-.1,m.BRL),m.at_length(m.BR,s+.1,m.BRL)
                T=m.unit(m.sub(b,a));n=(side*T[1],-T[0])
                tick(d,o,(side*x,y),n,tag+str(j),inside=7.3,extra=(0,.8))
        for side,tag in [(-1,'FL'),(1,'FR')]:
            a,b=m.LEG_SPAN; seg(d,o,[(side*a,m.BODY_H),(side*b,m.BODY_H)],INSERT)
            for j,x in enumerate((a,b),1):
                tick(d,o,(side*x,m.BODY_H),(0,1),tag+str(j),inside=5.7+(3.5 if j==1 and side==1 else 0),extra=(0,0),size=2.38)
        for i,p in enumerate(m.cape_body_tacks(),1):
            dotmark(d,shift(p,o),.72,BLUE)
            label(d,*shift((p[0],p[1]+5.3),o),f'g{i}',color=BLUE,size=2.3)
        label(d,*shift((0,23),o),'D  躯干 × 2',size=3.8)
        small(d,*shift((0,29),o),'前、后各一片','m')
        grain(d,o,(0,36),(0,60),'毛流',tx=(4,50))
        small(d,*shift((0,69),o),'g1 / g2 / g3 只标后片','m')
def reinforcement(d,o):
    with d.group('J'):
        outline(d,'J',o)
        label(d,*shift((0,-5),o),'J  内加固 × 1',size=3.8)
        small(d,*shift((0,2),o),'78 × 54 mm / 薄棉布或毡','m')
        small(d,*shift((0,8),o),'此片已是裁剪尺寸','m')
        crossmark(d,shift((0,16),o),1.8,FINE)
def limb_piece(d,pid,o):
    arm=pid=='E'; B=m.ARM_BASE if arm else m.LEG_BASE; L=m.ARM_LENGTH if arm else m.LEG_LENGTH
    with d.group(pid):
        outline(d,pid,o);seg(d,o,[(-B/2,0),(B/2,0)],TURN)
        for j,x in enumerate((-B/2,B/2),1):
            tick(d,o,(x,0),(0,-1),(pid.lower()+str(j)),inside=-9.,size=2.7)
        label(d,*shift((0,11),o),pid+(' 手片 × 4' if arm else ' 腿片 × 4'),size=3.0)
        center=m.limb_width_shift(L*.62,arm)[1]
        grain(d,o,(m.limb_width_shift(16,arm)[1],16),(m.limb_width_shift(L-9,arm)[1],L-9),'',tx=(0,0))
        small(d,*shift((center+4,L*.55),o),'毛流','l')
def cape_piece(d,o):
    with d.group('G'):
        outline(d,'G',o)
        for i,x in enumerate(m.CAPE_ATTACH_X,1):
            p=(x,m.cape_top_v(x));dotmark(d,shift(p,o),.85,BLUE)
            label(d,*shift((p[0],p[1]+6.3),o),f'g{i}',color=BLUE,size=2.65)
        seg(d,o,m.section(m.CAPE_HEM,*m.CAPE_TURN),TURN)
        for j,s in enumerate(reversed(m.CAPE_TURN),1):
            p=m.at_length(m.CAPE_HEM,s,m.HEM_L)
            tick(d,o,p,(0,1),'O'+str(j),inside=6.7,size=2.7)
        label(d,*shift((0,30),o),'G  披风 × 2',size=4.1)
        small(d,*shift((0,38),o),'红布 / 双层翻面','m')
        grain(d,o,(0,45),(0,69),'直纹/毛流',tx=(5,57))
        label(d,*shift((0,80),o),'O1 - O2 留 48 mm 返口',color=RED,size=3.)
def face_piece(d,pid,o):
    with d.group(pid):
        outline(d,pid,o)
        if pid=='H4':
            crossmark(d,o,1.6,FINE)
            return
        r=m.EYE_RADII[int(pid[-1])-1]
        crossmark(d,o,2.6,FINE)
        label(d,o[0],o[1]-8,pid+' × 2',size=4.)
        label(d,o[0],o[1]+10,f'Ø {r*2:.0f} mm',size=3.5)
        small(d,o[0],o[1]+15,'白毡' if pid=='H2' else '黑毡','m')
        small(d,o[0],o[1]+20,'不加缝份','m')

def cal_square(d,x,y):
    d.rect(x,y,50,50,CUT)
    for i in range(0,51,10):
        line(d,(x+i,y),(x+i,y+2.5),TICK)
        line(d,(x,y+i),(x+2.5,y+i),TICK)
    label(d,x+25,y+24,'50 × 50 mm',size=4)
    small(d,x+25,y+30,'横、纵都用直尺核对','m')
def legend_row(d,x,y,style,s):
    line(d,(x,y-1),(x+23,y-1),style); d.text(x+27,y,s,3.05,'l')
def cover(d):
    header(d,1,'打印前 · 先做比例校准','V3.2 完整制作版 / 不混用旧版裁片')
    d.text(13,34,'01   打印与拼页',4.5,'l',ACC,True)
    multiline(d,13,43,['纸张选 A4，方向横向；缩放必须为 100%（实际大小）。',
                       '关闭适应页面、缩小过大页面、无边距扩展等选项。',
                       '先只打印本页：校准方格横纵都必须为 50 mm。',
                       '每页底部另有 50 mm 尺；误差超过 0.5 mm 请调整后重印。',
                       '头部各组页先拼接（02/03、04/05、06/07、08/09）。'],3.25,5.9)
    cal_square(d,228,35)
    d.text(13,82,'02   读线（色彩仅作辅助，黑白打印也可）',4.5,'l',ACC,True)
    legend_row(d,14,92,CUT,'粗实线 = 裁剪线')
    legend_row(d,14,102,SEW,'长虚线 = 缝合线')
    legend_row(d,14,112,INSERT,'短粗虚线 = 夹缝 / 联结位置')
    legend_row(d,14,122,TURN,'点划粗线 = 返口或暂不缝的根部')
    legend_row(d,14,132,GUIDE,'细虚线 = 五官、加固等定位线，不剪')
    line(d,(14,140),(37,140),TICK);line(d,(25,137),(25,143),TICK)
    d.text(41,141,'对位短线 = 用笔转印，别剪进缝线',3.05)
    arrow(d,(14,150),(37,150),(MUTED,.32,()));d.text(41,151,'箭头 = 毛流 / 直纹方向',3.05)
    d.text(161,91,'03   页码 / 裁片索引',4.5,'l',ACC,True)
    for i,(pg,name,qty) in enumerate([
        ('02-03','A1 前脸片','1'),('04-05','A2 后片','1'),('06-07','B1/B2 头顶前/后条','各 1'),('08-09','B3 头底片','1'),
        ('10','C1/C2/C3 立体耳','4 / 2 / 2'),('11','D 身 / J 加固','2 / 1'),('12','E 手 / F 腿','4 / 4'),
        ('13','G 披风','2'),('14','H1-H3 眼 / H4 鼻','各 2 / 1')]):
        yy=101+i*7
        line(d,(161,yy+2),(284,yy+2),(LINE,.17,()))
        label(d,161,yy,pg,'l',MUTED,3.0);d.text(181,yy,name,3.05);d.text(284,yy,qty,2.9,'r',INK,True)
    d.rect(12,164,273,27,(LINE,.24,()),PALE)
    d.text(16,173,'缝份规则',3.8,'l',INK,True)
    multiline(d,16,180,['A1-A2、B1-B3、C1-C2、D-G 裁剪线含约 8 mm 缝份，不要再加。',
                         'C3 根衬、H1-H4 贴布、J 加固均不加缝份；B3 头底颈部椭圆是联结线，不剪洞。'],3.1,6.)
    footer(d,1)

def draw_pdf(path):
    d=PDF(path)
    cover(d);d.page()
    def tile_set(ids,start,title):
        # Every gore is tiled through its symmetric centre; registration crosses
        # are outside the actual cut shapes. Right page overlays the left page.
        for tile in (1,2):
            n=start+tile-1
            header(d,n,title+f'  拼页 {tile}/2','V3.2 · 中线拼纸，不是裁线')
            xr=[m.bounds(m.cut_outline(pid)) for pid in ids]
            a,b=(min(v[0] for v in xr)-1.,10.) if tile==1 else (-10.,max(v[2] for v in xr)+1.)
            ox=14.-a
            ys=[104.] if len(ids)==1 else [65.,145.]
            with d.clip(14.,22.,b-a,171.5):
                for pid,oy in zip(ids,ys):gore_piece(d,pid,(ox,oy))
            reg=ox
            line(d,(reg,24.),(reg,186.),(ACC,.24,(3.,1.2,.65,1.2)))
            cys=[31.,174.,185.] if len(ids)==1 else [25.,105.,185.]
            for yy in cys:crossmark(d,(reg,yy),2.5,(ACC,.43,()))
            # place template instructions away from the clipped artwork
            xx=214.; w=73.
            d.text(xx,38,'先拼纸，再裁布',3.9,'l',ACC,True)
            lines=(['保留本页完整。','打印同组下一页，','沿其蓝色点划中线','裁掉左侧重复纸。'] if tile==1 else
                   ['沿蓝色点划中线','裁掉本页左边。','与前一页三个十字','完全对齐后粘牢。'])
            multiline(d,xx,47,lines,2.9,6.4)
            multiline(d,xx,82,['点划拼纸线不是','布料裁剪线。','粗实线才是裁线。'],2.95,6.)
            d.rect(xx,108,w,41,(LINE,.22,()),PALE)
            small(d,xx+4,116,'每条头壳配边 (mm)')
            d.text(xx+4,126,f'{m.HEAD_SEAM:.2f}',5.0,'l',INK,True)
            small(d,xx+4,133,'对位字码 K0-K4')
            small(d,xx+4,139,'同名边配对。')
            if ids==['A1']:
                multiline(d,xx,160,['五官定位不剪洞。','A1 上 K1 / 下 K2。'],2.9,6.)
            elif ids==['A2']:
                multiline(d,xx,160,['A2 上 K3（返口）','下 K4，毛流朝上。'],2.9,6.)
            elif ids==['B1','B2']:
                multiline(d,xx,160,['上下两条同拼。','K0 夹两只耳根。'],2.9,6.)
            else:
                multiline(d,xx,160,['B3 上 K2 / 下 K3。','颈部椭圆不剪洞。'],2.9,6.)
            footer(d,n);d.page()
    tile_set(['A1'],2,'A1 / 前脸片')
    tile_set(['A2'],4,'A2 / 后片')
    tile_set(['B1','B2'],6,'B1 / B2   头顶前后条')
    tile_set(['B3'],8,'B3 / 头底片')
    ear_page(d);d.page()
    header(d,11,'D / J  躯干与头底内加固','D ×2  ·  J ×1')
    d.text(24,35,'D  躯干前后片',4.1,'l',ACC,True)
    body_piece(d,(72,58))
    d.text(142,35,'J  加固片',4.1,'l',ACC,True)
    reinforcement(d,(206,76))
    multiline(d,140,115,['J 放在 B3 头底反面的虚线框内，周边缝牢。',
                          'B3 正面的颈线仅用于 D 的联结，不剪洞。',
                          'D 裁前、后各一片；g1-g3 只转印到后片。'],3.12,6.4)
    d.rect(12,165,273,27,(LINE,.23,()),PALE)
    multiline(d,17,174,['D 上边 N 整条不缝：翻面、填充并用藏针缝绕 B3 头底颈线一圈。',
                         '左右 AL/AR 夹手根（27 mm）；底部 FL/FR 夹腿根（25 mm）。g1-g3 只转印到 D 后片。'],3.2,7.)
    footer(d,11);d.page()
    header(d,12,'E / F  四肢','白短毛绒  |  每种 4 片 / 两片为一肢')
    limb_piece(d,'E',(59,72));limb_piece(d,'F',(143,72))
    d.text(20,35,'E 手臂  /  根部 27 mm',4.1,'l',ACC,True)
    d.text(120,35,'F 腿部  /  根部 25 mm',4.1,'l',ACC,True)
    d.text(194,44,'镜像裁剪',4.1,'l',ACC,True)
    multiline(d,194,53,['模板正放描 2 片，','翻面描 2 片；','每肢正、反片配成一对。','缝曲边，根部不要缝。'],3.25,6.4)
    d.text(194,88,'装入躯干',4.1,'l',ACC,True)
    multiline(d,194,97,['E：e1 朝头，e2 朝脚；','分别对准 AL1/2、AR1/2。','F：f1 内侧，f2 外侧；','分别对准 FL1/2、FR1/2。','根部最后 10-12 mm 不填棉。'],3.05,6.3)
    d.rect(12,161,273,30,(LINE,.23,()),PALE)
    multiline(d,18,171,['先缝好并翻面每对手、腿，轻填 PP 棉；根部双层对齐，离裁边约 3-4 mm 暂固定。',
                         '主体前后片正面相对，把肢体朝主体内部夹入，根部缝线重合后缝牢；翻面时拉出四肢。'],3.1,6.5)
    footer(d,12);d.page()
    header(d,13,'G  /  红色披风','红色布料 × 2  |  双层，8 mm 缝份')
    cape_piece(d,(112,45))
    d.text(219,43,'制作提示',4.0,'l',ACC,True)
    multiline(d,219,52,['正面相对缝合，','O1-O2 保留返口。','翻面后封口并压线。','','g1/g2/g3 三点与','D 后片同名点加固缝。','不使用颈绳或别针。'],3.0,6.1)
    d.rect(12,165,273,25,(LINE,.23,()),PALE)
    multiline(d,17,174,['披风为独立双层裁片，不参与头身承力；上边只在 D 后片三点缝牢，其余自然下垂。',
                         '如果演出需要更大飘摆效果，可在试缝确认不妨碍行动后再调整长度。'],3.1,6.3)
    footer(d,13);d.page()
    header(d,14,'H  /  黑白同心圆与小鼻','毛毡生边贴布，所有 H 片不加缝份')
    for pid,o in [('H1',(56,77)),('H2',(150,77)),('H3',(236,77)),('H4',(56,151))]:face_piece(d,pid,o)
    label(d,56,137,'H4 鼻子 ×1 / 黑毡',size=3.35)
    small(d,56,168,'宽约 21 mm × 高 16 mm','m')
    d.text(104,126,'五官顺序',4.0,'l',ACC,True)
    multiline(d,104,136,['H1 黑圆（76）→ H2 白圆（64）→ H3 黑圆（50）。',
                         '两组同心，分别与 A1 的左、右中心十字重合。',
                         'H4 鼻尖朝下。各层圆周用小针脚贴布缝牢；不要剪 A1。'],3.15,6.)
    # tiny non-scale layer diagram, away from true size pieces
    cx,cy=255,155
    for r,c in [(12,INK),(10.1,'#FFFFFF'),(7.9,INK)]:
        d.path(m.ellipse(cx,cy,r,r,80),(INK,.18,()),True,c)
    small(d,cx,171,'叠放示意（缩小）','m')
    d.rect(12,180,273,10,(LINE,.23,()),PALE)
    small(d,17,186.5,'优先 0.8-1 mm 软毛毡 / 薄不织布，避免硬塑料眼和胶粘承力；先贴五官再组头。')
    footer(d,14);d.page()
    d.save()

def draw_svg(path):
    d=SVG(path,850,600)
    d.text(18,15,'MOCHIGUMAN / 30 CM   ·   V3.2 完整制作版 · 全尺寸矢量母版',7.,'l',INK,True)
    d.text(18,26,'单位 mm · 1:1 · 粗实线裁剪 / 长虚线缝合 / 短粗虚线夹缝与联结 / 点划线返口 · 未经试缝',4.,'l',MUTED)
    for pid,o in [('A1',(185,94)),('A2',(538,94)),('B1',(205,195)),('B2',(610,195)),('B3',(185,300))]:gore_piece(d,pid,o)
    ear_face(d,(395,261));body_piece(d,(500,255));limb_piece(d,'E',(600,255));limb_piece(d,'F',(694,255));reinforcement(d,(775,286))
    cape_piece(d,(160,406))
    for pid,o in [('H1',(345,426)),('H2',(437,426)),('H3',(522,426)),('H4',(610,425))]:face_piece(d,pid,o)
    label(d,610,409,'H4 ×1 / 黑毡',size=3.6)
    ear_band(d,(680,425));ear_stay(d,(762,506))
    cal_square(d,26,540)
    multiline(d,95,550,['V3.2 含立体填棉耳及五片头壳；C3、H 与 J 不加缝份；其余结构裁片已含约 8 mm。',
                         'K0-K4 各配边 325.29 mm；K3 留 90 mm 返口。B3 头底椭圆不剪洞。',
                         '这是未分页母版，打印请用同期 V3.2 A4 PDF（02/03、04/05、06/07、08/09 各组成一组）。'],3.3,6.)
    d.text(835,589,'V3.2 · 纸样与 Blender 源共用几何     /     不代表布料模拟',3,'r',MUTED)
    d.save()

if __name__=='__main__':
    draw_pdf(OUT/'Mochiguman_30cm_V3_2_A4_Cutting_Pattern.pdf')
    draw_svg(OUT/'Mochiguman_30cm_V3_2_Pattern_Master.svg')
    print('Generated A4 PDF and SVG.')
