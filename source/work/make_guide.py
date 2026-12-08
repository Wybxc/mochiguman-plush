"""Concise illustrated Chinese assembly guide. Measurements use the V3.2 geometry."""
from pathlib import Path
from math import *
import json
import mochi_core as m
from draw_patterns import PDF, INK, MUTED, GRAY, ACC, RED, BLUE, PALE, LINE, CUT, SEW, INSERT, TURN, GUIDE, TICK, FINE, SOLID, label, small, line, arrow, crossmark, dotmark, multiline
from ear_section import section_profile
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'outputs'
Q=json.loads((ROOT/'work/geometry_check.json').read_text())
GW,GH=210.,297.
CLOUD='#F4F5F1'; CREAM='#F9F7F3'; CRIMSON='#D72834'; NAVY='#2C4A64'
D=PDF(OUT/'Mochiguman_30cm_V3_2_Chinese_Assembly_Guide.pdf',GW,GH)
D.c.setTitle('Mochiguman 30 cm | 中文制作手册 V3.2')

def head(n,tag,title,sub=None):
    D.text(12,11.8,'MOCHIGUMAN   /   舞台道具制作手册  ·  V3.2',3.05,'l',ACC,True)
    D.text(198,11.8,f'{n:02d} / 07    {tag}',2.8,'r',MUTED)
    D.text(12,23.5,title,6.5,'l',INK,True)
    if sub:D.text(12,30.8,sub,3.15,'l',MUTED)
def foot(n):
    line(D,(12,284),(198,284),(LINE,.23,()))
    D.text(12,290,'几何设计 V3.2 / 未执行经材料校准的物理仿真 / 未试缝',2.65,'l',MUTED)
    D.text(198,290,f'{n:02d}  ·  2026-12-08',2.65,'r',MUTED)
    D.page()
def section(y,s):
    D.text(12,y,s,4.6,'l',ACC,True)
def body(x,y,lines,step=5.2,size=3.3,color=INK):
    multiline(D,x,y,lines,size,step,color)
def step(y,num,title,lines):
    D.rect(12,y-4.0,8,8,(ACC,.20,()),ACC)
    D.text(16,y+1.5,num,3.2,'m','#FFFFFF',True)
    D.text(24,y+1.5,title,4.05,'l',INK,True)
    body(24,y+8,lines,5.2,3.25)
def box(x,y,w,h,heading,lines,fill=PALE):
    D.rect(x,y,w,h,(LINE,.22,()),fill)
    D.text(x+4,y+7.0,heading,3.65,'l',ACC,True)
    body(x+4,y+13,lines,5.1,3.05)
def pathscale(poly,ox,oy,k):
    return [(ox+x*k,oy+y*k) for x,y in poly]
def dshape(poly,ox,oy,k,style=SOLID,fill=None):
    D.path(pathscale(poly,ox,oy,k),style,True,fill)
def ds_line(poly,ox,oy,k,style):
    D.path(pathscale(poly,ox,oy,k),style)
def img(path,x,y,w,h):
    D.c.drawImage(str(path),x*mm,(GH-y-h)*mm,w*mm,h*mm,mask='auto')
def center(x,y,s,size=3.1,col=MUTED,bold=False): D.text(x,y,s,size,'m',col,bold)

# PAGE 1: quick start, materials, actual rendered views
head(1,'设计与备料','约 30 cm 的 Mochiguman','V3.2：左右端圆鼓、中央微凹的横向胶囊头，采用立体填棉耳。')
for i,(tag,desc) in enumerate([('front','正面'),('quarter','斜前方'),('back','背面')]):
    x=12+i*63.2
    img(ROOT/f'work/guide_{tag}.jpg',x,38,59.6,63.4)
    center(x+29.8,107,desc,3.05,INK,True)
D.rect(12,112,186,25,(LINE,.2,()),PALE)
for x,val,lab in [(42.5,'296.3 mm','模型总高（耳尖-脚尖）'),(105.,'250 × 125 × 121','头壳模型：宽 × 高 × 厚 mm'),(167.,'33 片','实裁数量（含贴布、加固）')]:
    center(x,122.5,val,4.2,INK,True);center(x,130.1,lab,2.55,MUTED)
line(D,(74,115),(74,134),(LINE,.2,()));line(D,(136,115),(136,134),(LINE,.2,()))
section(148,'材料清单  /  优先好缝、耐拉扯')
rows=[
 ('主体白短毛绒','50 × 100 cm','1-2 mm 针织短毛绒，纵横小弹性即可；高弹布易丢失收腰形，另备试缝布。'),
 ('红色披风布','30 × 45 cm','中薄、略垂坠、低反光的布；两片红布双层制作。'),
 ('黑 / 白软毛毡','黑 20 × 30；白 15 × 20 cm','约 0.8-1 mm 软毡或柔软针织贴布；两组同心圆、一个小鼻。'),
 ('C3 耳根衬','至少 7 × 7 cm','1.5-2 mm 柔软但较挺的毡或缝入衬，每耳一片。'),
 ('J 加固布','至少 10 × 8 cm','薄而结实的棉织物或不易散边的毡；放在 B3 头底反面。'),
 ('PP 填充棉','备 300-500 g','这是采购余量，不是成品必需重量；边填边调整。'),
 ('手缝 / 缝纫用品','各色涤纶线、针、夹子','剪布剪、可消记号笔、直尺、软尺、A4 纸和透明胶。'),
]
y=155
D.rect(12,y,186,8,(LINE,.20,()),PALE)
D.text(15,y+5.7,'材料',3.0,'l',INK,True);D.text(53,y+5.7,'预计采购规格',3.0,'l',INK,True);D.text(115,y+5.7,'选材要点',3.0,'l',INK,True)
y+=8
# manual 2-line wrapping by measured width, not character count
from reportlab.pdfbase import pdfmetrics
def wrap(s,width,size=2.86):
    out=[];buf=''
    for ch in s:
        if buf and pdfmetrics.stringWidth(buf+ch,'CN',size*mm)>width*mm:
            out.append(buf);buf=ch
        else:buf+=ch
    if buf:out.append(buf)
    return out
for i,(a,b,c) in enumerate(rows):
    h=13.4
    if i%2==0:D.rect(12,y,186,h,('#FFFFFF',0,()),'#F8F9F7')
    D.text(15,y+5.2,a,3.0,'l',INK,True)
    body(53,y+5.2,wrap(b,58,2.82),4.3,2.82)
    body(115,y+5.2,wrap(c,80,2.72),4.15,2.72)
    line(D,(12,y+h),(198,y+h),(LINE,.18,()))
    y+=h
box(12,261,186,18,'舞台优先级',['黑白眼睛与红披风要醒目；不使用硬塑料五官、挂绳或容易脱落的胶粘件。'])
foot(1)

# PAGE 2: print, cut, techniques
head(2,'裁剪准备','先校准，再裁布','纸样 PDF 共 14 页，所有模板均为 A4 横向 1:1。')
section(41,'01  打印 / 制版')
body(12,49,['① 打印纸样第 01 页：A4 横向、100% / 实际大小，禁止自动适应页面。',
            '② 直尺量校准方格横纵均为 50 mm（偏差超过 0.5 mm 就重印）。',
            '③ 02/03、04/05、06/07、08/09 各组先按十字拼纸，再裁头片。',
            '④ 其他页直接沿粗实线剪纸样，先不要剪任何内部定位线。'],5.6,3.28)
D.rect(12,77,186,25,(LINE,.23,()),PALE)
D.text(16,84,'缝份 / 标记',3.7,'l',ACC,True)
body(16,91,['结构件 A、B、C1、C2、D-G 已含约 8 mm 缝份；C3、H、J 为净裁剪尺寸。',
            '在布反面描剪线、缝线及对位短线。A1 五官、B3 头底颈线另转印到正面。'],5.1,3.14)
section(114,'02  裁片数量一览')
# two compact groups with silhouette icon and quantities
D.text(14,122,'白短毛绒 · 21 片',3.6,'l',ACC,True);D.text(111,122,'红布 / 贴布 / 加固 · 12 片',3.6,'l',ACC,True)
group1=[('A1 前脸','1'),('A2 后片','1'),('B1 顶前条','1'),('B2 顶后条','1'),('B3 头底','1'),('C1 前后耳面','4'),('C2 耳侧围','2'),('D 躯干','2'),('E 手','4'),('F 腿','4')]
group2=[('C3 耳根衬','2'),('G 红披风','2'),('H1 外黑圆 Ø76','2'),('H2 白圆 Ø64','2'),('H3 内黑圆 Ø50','2'),('H4 黑鼻','1'),('J 内加固','1')]
for x,items in [(14,group1),(111,group2)]:
    for i,(s,n) in enumerate(items):
        yy=129+i*5.35
        D.text(x,yy,s,3.12);D.text(x+76,yy,'× '+n,3.12,'r',INK,True)
        line(D,(x,yy+1.7),(x+80,yy+1.7),(LINE,.15,()))
D.text(111,171,'C1、E、F 各正放两片、反放两片，',2.9,'l',MUTED)
D.text(111,176,'每只耳另加一片 C2 和一片 C3。',2.95,'l',MUTED)
D.text(111,181,'L/R 仅为配对字码，以纸样匹配为准。',2.75,'l',MUTED)
section(188,'03  只需两种主要针法')
# backstitch / ladder schematic
for x,title in [(12,'回针缝：主体、夹缝和承力点'),(109,'藏针缝：返口与头身联结')]:
    D.rect(x,194,89,42,(LINE,.22,()),CLOUD)
    D.text(x+4,201,title,3.1,'l',INK,True)
# backstitch drawn as line with return arrows
x=18;y=215
line(D,(x,y),(x+72,y),(GRAY,.2,(1.8,1.)))
for k in range(7):dotmark(D,(x+5+k*10,y),.85,INK)
for k in range(6):
    arrow(D,(x+15+k*10,y),(x+5+k*10,y),(ACC,.48,()),1.7)
D.path([(x+5,y),(x+5,y+5),(x+15,y+5),(x+15,y)],(RED,.3,(1.4,1.)))
D.text(16,231,'由上一针终点回扎，针脚约 2-3 mm。',2.95)
# ladder stitch fold edge and zigzag
x=115;y=212
line(D,(x,y),(x+75,y),(INK,.46,()));line(D,(x,y+9),(x+75,y+9),(INK,.46,()))
p=[]
for i in range(5):
    zz=x+5+i*14
    p += [(zz,y),(zz+5,y),(zz+5,y+9),(zz+10,y+9)]
D.path(p,(ACC,.52,()))
D.text(113,231,'两侧各挑小段折边，收紧后线藏入缝中。',2.95)
box(12,243,186,33,'裁布与缝制习惯',['按各纸样的箭头对准毛流；短毛绒两片毛面相对，沿长虚线缝，不是沿外裁线缝。',
    '普通曲边：每隔约 10-20 mm 修薄缝份或剪小缺口，离缝线至少留 2 mm。',
    '夹耳、四肢、颈部等受力区不要剪过缝线；线头来回回针锁牢。'])
foot(2)

# PAGE 3: independent three-panel stuffed ears plus flexible root support.
head(3,'组装 00','立体填棉耳：先单独做好','每只耳使用 2 张 C1、1 张 C2、1 张 C3；纸样第 10 页。')
img(ROOT/'work/ear_cutaway_card.jpg',12,38,78,78)
center(51,121,'切开示意：隐藏 C1 前片',3.05,INK,True)
center(51,126,'蓝色 C2 仅供识别，实际为白绒',2.65,MUTED)
center(145,39,'纵剖示意 · 非等比',3.4,ACC,True)
section_profile(D,145,111.,1.44)
D.rect(12,134,186,19,(LINE,.22,()),PALE)
for x,val,l in [(43,'17 mm','模型最大厚度'),(105,'20.1 cm³','每耳模型空腔'),(167,'32 mm','耳根净开口')]:
    center(x,142,val,4.0,INK,True);center(x,148.5,l,2.6,MUTED)
step(161,'A','先装入柔性耳根内衬',['C3 放在每耳一片 C1 的反面，按细虚线定位，缝住上与左右边。',
    'C3 下端跨过净根线约 7 mm，之后随耳根夹入 K0。'])
step(185,'B','合 C1 耳面与 C2 侧围',['毛面相对：沿 c2 / M1 / M2 / M3 / c1，把 C2 两长边分别缝到两个 C1 的外弧。',
    '在尖点处准确收针。根弧全部留开；修薄圆弧缝份，离缝线至少 2 mm。'])
step(209,'C','翻正、填棉、暂缝耳根',['从根部开口少量加入 PP 棉至耳瓣饱满，紧邻根线约 7-10 mm 不填。',
    'C1 两层连同 C3 尾端对齐，离裁边 3-4 mm 暂缝，准备夹入头顶。'])
step(233,'D','夹入头顶并辅助固定',['按第 04 页的 K0 / EL / ER 夹缝装耳；耳根需复缝。',
    '头填好后耳根前、后各藏针固定约 10-15 mm，降低前后倒伏。'])
box(12,259,186,20,'制作前先试一只耳',['耳朵立起依赖面料、内衬和填棉密度；未做物理仿真或实物试缝，勿用硬板、金属丝。'])
foot(3)

# PAGE 4: five-piece capsule head
head(4,'组装 01','头部：微凹胶囊形','五张纵向头片沿左右端尖点会合；两颊高约 125 mm，中段约 115 mm。')
# Cross-section with sewn seam names, and small 1:4 flat face/underside.
cx,cy=48.,68.;rx,rz=24.6,25.3
col={'B1':'#B6D0D0','A1':'#EDF0E9','B3':'#D6E7DF','A2':'#EBE2D4','B2':'#D5DFE7'}
for pid,(a,b) in m.GORE_DEG.items():
    pp=[(cx,cy)]+[(cx-rx*sin(t*pi/180),cy-rz*cos(t*pi/180)) for t in m.seq(a,b,50)]
    D.path(pp,(INK,.23,()),True,col[pid])
    t=(a+b)/2*pi/180;center(cx-rx*.62*sin(t),cy-rz*.62*cos(t)+1,pid,2.85,INK,True)
for a,k in [(0,'K0'),(45,'K1'),(135,'K2'),(225,'K3'),(315,'K4')]:
    t=a*pi/180;p=(cx-rx*sin(t),cy-rz*cos(t));q=(cx-(rx+5.8)*sin(t),cy-(rz+5.8)*cos(t))
    dotmark(D,p,.75,ACC);center(q[0],q[1]+1,k,2.75,ACC,True)
center(cx,104,'截面：K0 顶部，K3 后下部',2.65,MUTED)
k=.31; ox=139.
for pid,oy in [('A1',53.),('B3',90.)]:
    dshape(m.GORE_OUT[pid],ox,oy,k,(INK,.28,()),CREAM)
    if pid=='A1':
        for side in (-1,1):
            x=ox+side*m.EYE_X*k; v=oy+m.EYE_V*k
            for r,c in zip(m.EYE_RADII,['#242526','#FFFFFF','#242526']):
                D.path(m.ellipse(x,v,r*k,r*k,70),(INK,.1,()),True,c)
        dshape([(x,y+m.EYE_V) for x,y in m.NOSE_OUT],ox,oy,k,(INK,.13,()),INK)
        center(ox,36.8,'A1 前脸 / 五官贴布',2.85,INK,True)
    else:
        dshape(m.J_OUT,ox,oy,k,GUIDE)
        ds_line(m.NECK_OUT+[m.NECK_OUT[0]],ox,oy,k,(BLUE,.38,(.9,.6)))
        ds_line(m.gore_edge(pid,1.,*m.TURN_HEAD),ox,oy,k,TURN)
        center(ox,72.5,'B3 头底 / 颈线与返口',2.85,INK,True)
line(D,(12,109),(198,109),(LINE,.25,()))
step(116,'1','平铺 A1，贴五官并备好立体耳',['A1 正面按定位缝 H1 黑 Ø76 → H2 白 Ø64 → H3 黑 Ø50，H4 鼻尖向下。',
    '选薄而柔软略弹的贴布，不剪洞。按第 03 页提前做好 C1/C2 填棉耳与 C3 柔性根衬。',
    '确认两耳的 c1/c2 方向与根部 32 mm 缝线；根部留空并暂缝。'])
step(142,'2','先合头顶 B1 与 B2 的 K0（夹耳）',['从 L 净尖点到 R，K0 对 K0：按字码和中点 3 夹牢，EL/ER 段夹入两只立体耳的根部。',
    'c1 朝内（头中心）、c2 朝外，耳瓣向内暂折。缝穿头片两层、耳根两层和 C3 尾端，复缝。',
    '两端缝线只到 L/R 净尖点，不要一直缝到外裁尖。'])
step(169,'3','把前脸、后片接到头顶',['A1 K1 ↔ B1 K1；A2 K4 ↔ B2 K4。毛面相对，从左右尖点及中点逐段配码。',
    '各配边长度相同，形状有曲线；不要把收腰弧拉直。此时头底仍开放。'])
step(191,'4','装 B3 头底，留后下返口',['先将 J 加固布缝在 B3 反面虚线框内，正面转印 N1-N4 颈线（不剪洞）。',
    'B3 K2 对 A1 K2；B3 K3 对 A2 K3，K3 的 O1-O2（90 mm）留开，其他缝完。',
    'L/R 为五条缝的共同尖点。检查五条都封牢；多余尖角缝份小心修薄，离针脚 ≥2 mm。'])
step(218,'5','翻面、填棉、保持胶囊形',['由 K3 返口翻正。先把 PP 棉分散到两侧圆颊，再少量填中部，不要填得硬实。',
    '正面保持两端圆鼓、中间微凹，目标头壳外廓 250 × 125 × 121 mm。',
    '左右形状对称后藏针缝封头部返口；耳根前、后各藏针固定 10-15 mm。',
    '确认耳位对称及根缝稳定，再连接躯干。'])
box(12,249,186,29,'V3.2 结构提示',['五张头片替代旧版端封片。所有 K 配边约 325.29 mm，以同名码配对，不与 V1/V2 混用。',
    '中段截面周长约比两颊少 8%；实物鼓胀取决于面料和填棉。先用相近弹性布试一个头。'])
foot(4)

# PAGE 5: body, neck, cape
head(5,'组装 02','四肢、头身与披风','四肢通过夹缝承担拉力；头身采用 B3 头底表面加固联结，不切开头底。')
# body front seam map, limb attachment root segments
ox,oy,k=49,40,.61
dshape(m.BODY_OUT,ox,oy,k,(INK,.38,()),CREAM)
ds_line([(-m.BODY_NECK/2,0),(m.BODY_NECK/2,0)],ox,oy,k,TURN)
for side,tag in [(-1,'AL'),(1,'AR')]:
    ds_line([(side*x,v) for x,v in m.section(m.BR,*m.ARM_SPAN)],ox,oy,k,(ACC,1.0,()))
    v0=m.at_length(m.BR,m.ARM_CENTER,m.BRL)[1]
    center(ox+side*33,oy+v0*k,tag,2.6,ACC,True)
    a,b=m.LEG_SPAN;ds_line([(side*a,m.BODY_H),(side*b,m.BODY_H)],ox,oy,k,(ACC,1.,()))
    center(ox+side*10,oy+m.BODY_H*k-2.4,'FL' if side<0 else 'FR',2.45,ACC,True)
center(ox,38,'N 开口',3.,RED,True)
center(ox,100,'D 正面 / 缝线示意',2.75,MUTED)
# Cross-section stitch sandwich and neck ellipse (not actual size)
D.text(91,41,'夹根：截面示意',3.4,'l',INK,True)
line(D,(95,46),(133,46),(GRAY,.7,()));line(D,(95,58),(133,58),(GRAY,.7,()))
D.path([(103,50),(126,50),(136,53),(126,56),(103,56)],(ACC,.55,()),False)
line(D,(105,43),(105,61),(RED,.5,(1.4,1.)))
D.text(108,65,'缝线穿过 4 层',2.6,'l',RED,True)
D.text(143,41,'N1-N4 颈线',3.4,'l',INK,True)
cx,cy=168,56
D.path(m.ellipse(cx,cy,22.5,13.2,120),(BLUE,.58,(1.2,.7)),True)
for tx,ty,code in [(cx-24,cy+1,'N1'),(cx+24,cy+1,'N3'),(cx,cy-15,'N2 前'),(cx,cy+17,'N4 后')]:
    center(tx,ty,code,2.7,BLUE,True)
center(cx,cy+1,'不剪洞',3,BLUE,True)
D.text(91,78,'D 每个上边 64 mm，合计 128 mm。',3.05,'l')
D.text(91,84,'按 N1/N3（左右侧缝）、N2/N4（前/后中点）',2.95,'l')
D.text(91,90,'四分之一分段固定到 B3 头底椭圆。',2.95,'l')
D.text(196,100,'图示缩小，非打印纸样',2.45,'r',MUTED)
line(D,(12,104),(198,104),(LINE,.25,()))
step(113,'6','做 2 手、2 腿',['E/F 每肢两片镜像，毛面相对缝曲边，平根部开放。翻正后轻填，根部 10-12 mm 不填。',
    '根部双层对齐、离裁边约 3-4 mm 暂缝。E 手臂 e1 朝头、e2 朝脚；F 腿 f1 内、f2 外。'])
step(135,'7','缝 D 躯干，夹住四肢',['D 前、后两片毛面相对，四肢朝主体内部折放。根部与 D 缝线重合，不能只抓住缝份。',
    '从上往下将手根配 AL1/2 与 AR1/2（各 27 mm），腿根配 FL1/2 与 FR1/2（各 25 mm）。',
    '夹根段采用细回针并复缝一遍；只缝两侧和底边，N 上边整条开放。',
    '从 N 翻正，拉出手脚；在躯干内填棉至轮廓饱满，别把上方颈口塞得过紧。'])
step(166,'8','把头部固定在躯干上（重点）',['D 上边布料沿虚线向内折 8 mm，可先疏缝固定折边。侧缝对 N1/N3，中点对 N2/N4。',
    '让折边沿 B3 头底正面的椭圆分四段贴合，头朝正面；先四点临时固定，再缝整圈。',
    '用结实的涤纶线藏针 / 小回针，浅挑 B3 与内侧 J 加固布及 D 折边；针距约 2-3 mm。',
    '第一圈完成后检查头身方向，再补缝加强一圈，分段打结。B3 不剪洞。'])
step(198,'9','制作红披风',['G 两片正面相对缝一圈，底边 O1-O2 留 48 mm。薄修缝份、翻面、藏针封口；',
    '距边 2-3 mm 压一圈线防翻卷。披风上端 g1/g2/g3 对 D 后片同码，中心先固定，',
    '左右点再多针加固（披风允许自然褶落）。不使用领绳或别针，不让披风承担头部重量。'])
box(12,229,186,49,'演出前快速耐用性检查',['① 让角色反复做手递手动作，托住身体和头底，检查颈圈没有开线或漏棉。',
    '② 轻拉耳、手脚、披风的根部，出现松动就拆开补缝；不要依靠胶水或临时别针。',
    '③ 从实际观众席远端查看五官和披风是否清楚；亮面红布反光严重就换哑光。',
    '④ 正式使用前再确认全部针和夹子已取下，返口封牢。此道具不等于儿童玩具认证。'])
foot(5)

# PAGE 6: actual numerical checks
head(6,'几何报告','配缝、纸样和畸变检查','由同一组二维缝线与三维网格计算；所有长度均指净缝线，不含 8 mm 缝份。')
section(40,'01  配对边长度  /  mm')
pair_data=[
 ('K0-K4：五条头壳配边（每条）','325.286 / 325.286','<0.001'),
 ('K3 除 90 mm 返口后先缝','235.286 / 235.286','<0.001'),
 ('C1 外弧 ↔ C2 长边；耳根 ↔ K0','120.098 / 同；32.000 / 同','<0.001'),
 ('D 前后：侧边＋底边（N 除外）','244.623 / 244.623','0'),
 ('E 两片曲边；手根 ↔ D 夹缝段','142.860 / 同；27.000 / 同','0'),
 ('F 两片曲边；腿根 ↔ D 夹缝段','107.974 / 同；25.000 / 同','0'),
 ('D 上口两段 ↔ B3 头底椭圆','128.000 / 127.994','0.006'),
 ('G 披风前后片周长（各）','434.056 / 434.056','0'),
]
y=45;D.rect(12,y,186,8,(LINE,.2,()),PALE)
for x,s in [(15,'配对边（左右重复时已合并）'),(109,'A / B 缝线长'),(196,'差值')]:
    D.text(x,y+5.7,s,2.95,'r' if x==196 else 'l',INK,True)
y+=8
for i,(a,b,c) in enumerate(pair_data):
    if i%2==0:D.rect(12,y,186,8.9,('#FFFFFF',0,()),'#F8F9F7')
    D.text(15,y+5.8,a,2.85);D.text(109,y+5.8,b,2.82);D.text(196,y+5.8,c,2.9,'r')
    line(D,(12,y+8.9),(198,y+8.9),(LINE,.16,()));y+=8.9
D.text(12,130,f"{len(Q['pair_lengths_mm'])} 组具体配对；最大采样差约 {max(q['absdiff'] for q in Q['pair_lengths_mm']):.4f} mm。G 去掉 48 mm 返口后，缝 386.056 mm。",2.95,'l',ACC,True)
section(141,'02  展开畸变（平片 → 模型三角形的变形）')
y=146;D.rect(12,y,186,8.4,(LINE,.2,()),PALE)
for x,s in [(15,'裁片'),(87,'平均面积变化'),(125,'长度偏差 P95'),(161,'局部最大'),(196,'>15% 面积')]:
    D.text(x,y+6,s,2.75,'l' if x==15 else 'r',INK,True)
y+=8.4
# Area-weighted, per typed parts. H maximum row.
for i,(pid,name) in enumerate([('A1','A1/A2 脸/后片'),('B1','B1/B2 顶条'),('B3','B3 头底片'),('C1','C1 耳面'),('C2','C2 耳侧围'),('D','D 躯干'),('E','E 手臂'),('F','F 腿'),('G','G 披风'),('H*','H1-H4 贴布（上界*）')]):
    keys=['mean_area_change_pct','length_dev_p95_pct','length_dev_max_pct','pct_area_over15']
    nums=[max(Q['distortion']['H'+str(i)][key] for i in range(1,5)) for key in keys] if pid=='H*' else [Q['distortion'][pid][key] for key in keys]
    if i%2==0:D.rect(12,y,186,7.25,('#FFFFFF',0,()),'#F8F9F7')
    D.text(15,y+5.7,name,2.95)
    D.text(87,y+5.7,f'{nums[0]:+.1f}%',2.9,'r')
    D.text(125,y+5.7,f'{nums[1]:.1f}%',2.9,'r')
    D.text(161,y+5.7,f'{nums[2]:.1f}%',2.9,'r',RED if nums[2]>15 else INK)
    D.text(196,y+5.7,f'{nums[3]:.1f}%',2.9,'r',RED if nums[3]>0 else INK)
    line(D,(12,y+7.25),(198,y+7.25),(LINE,.16,()));y+=7.25
body(12,231,['P95：按二维三角形面积加权，第 95 百分位的最大主方向长度绝对偏离。',
    '它是 2D 到预设鼓胀 3D 形状的几何差，不是测得的面料拉伸量；*贴布取各项最大值。',
    '宽头片做了三角网格边长优化；各头片采样无 >15% 区域。五官需柔软贴布，勿过度填棉。'],4.7,2.86)
box(12,247,186,31,'其余数字检查 / 边界',['裁线与缝线无检测到的自交；头片缝份约 7.96-8.04 mm；眼外圆最少距缝线 8.7 mm。',
    'Blender 闭合头壳及两只耳壳非流形边均为 0；模型内腔每耳约 20.1 cm³。',
    '未做实物试缝或经面料校准的布料/PP 棉物理仿真；因此这不是量产验收。'])
foot(6)

# PAGE 7: first prototype + Blender workflows.
head(7,'试缝与编辑','先试缝立体耳，再做头壳','以下是试制验收表，不是已经取得的实物试缝结果。')
section(40,'01  一次低成本试制')
# checkbox and lines
for y,ttl,lines in [
    (47,'校准纸样 / 先做一只耳',['校准横纵 50 mm，打印 100%；用和成品弹性相近的布试缝 C1/C2/C3。','让耳根夹入两块试布，轻晃观察回位及根缝；调整衬布挺度、藏针与填棉量。']),
    (73,'先缝一个头',['笔标双眼，暂不裁毛毡；少量多次填棉，观察颊部、中段及左右立耳是否对称。','测量：头宽 ______ mm   头高 ______ mm   头厚 ______ mm（外廓模型 250 / 125 / 121）。']),
    (99,'检查头+身+舞台可见性',['确认 B3 颈线没有拉扯、左右手脚位置合理；目测远端黑白眼圈与红披风对比。','总高实测 ______ mm；记录持握、填棉、返口是否顺手。'])]:
    D.rect(12,y-1,4,4,(INK,.34,()))
    D.text(20,y+2.2,ttl,3.72,'l',INK,True)
    body(20,y+9,lines,5.0,3.1)
box(12,125,186,26,'如何修订 V3.2',['若收腰不明显：先减少中部棉量；改 WAIST（现 0.08）须重新展开与计算配边。',
    '改变头部宽高、肩位或圆端，需重新优化五张头片，不能单独缩放单片。'])
section(163,'02  Blender 工程使用')
body(12,171,['Mochiguman_30cm_V3_2.blend 已用 Blender 5.3 打开保存并渲染，单位为米，尺寸显示 cm。',
    '场景是可编辑的缝制形状示意，每个部件有独立名称、材质、边界 Seam 和纸样 UV。'],5.4,3.18)
y=185
for i,(a,b) in enumerate([
    ('01  ASSEMBLED MOCKUP','已组装模型；头片、C1/C2 立体耳、躯干四肢、披风及五官分组。'),
    ('02  STITCH GUIDES','默认隐藏。Outliner 漏斗中启用显示器限制开关，打开此组查看。'),
    ('03  FLAT PATTERNS','默认隐藏。开显示器图标，选任一片并 Frame Selected 查看平面。'),
    ('04  CLOSED HEAD','默认隐藏；头壳边界焊合的副本，不是仿真结果。'),
    ('04b  CLOSED EARS','默认隐藏；两耳闭合几何壳的副本，便于检查空腔。'),
    ('05  STUDIO','灯光、正面/斜前/背面相机；可直接切换渲染视角。')]):
    D.text(12,y,a,2.9,'l',ACC,True)
    D.text(69,y,b,2.8)
    line(D,(12,y+2.1),(198,y+2.1),(LINE,.16,()))
    y+=7.0
box(12,231,186,46,'可复现与编辑源',['SVG 母版保留真实 mm 坐标、独立裁片组及标记；若改曲线，重新计算配边和缝份。',
    '独立 Blender.py 在 Blender 的 Scripting 中 Run Script 会新建场景；再另存 .blend。',
    '也可用命令行重建（先切到源文件目录）：',
    'blender --background --factory-startup --python Mochiguman_30cm_V3_2_Blender.py',
    '-- --out Mochiguman_30cm_V3_2.blend  （上一行与本行在终端输入成一条命令）',
    '源码含几何、制版及检查；若改头型须重新优化，不要以普通 UV 代替纸样。'])
foot(7)
D.save()
print('Guide PDF generated.')
