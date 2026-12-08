"""Design review cards generated from the computed Blender renders and JSON."""
from PIL import Image, ImageDraw, ImageFont, ImageOps
from pathlib import Path
import os,json
P=Path(__file__).resolve().parent; O=P.parent/'outputs'; R=P/'render'
Q=json.loads((P/'results/results.json').read_text());QF=json.loads((P/'results/head_free.json').read_text())
hd={r['label']:r['metrics'] for r in Q['head']}
ed={r['label']:r['metrics'] for r in Q['ear']}
fr={r['label']:r['metrics'] for r in QF['cases']}
reg=os.environ.get('MOCHI_FONT_REG','/System/Library/Fonts/STHeiti Light.ttc');bold=os.environ.get('MOCHI_FONT_BOLD','/System/Library/Fonts/STHeiti Medium.ttc')
INK='#233237'; ACC='#175D69'; MUT='#56676D'; PALE='#DCE9E4'; RED='#AE4E3B'; WHITE='#FFFFFF'; BG='#F7F7F4'; BORDER='#CED8D4'; RBG='#CBDAD6'
def font(n,b=False):return ImageFont.truetype(bold if b else reg,n,index=0)
def card_canvas(w,h,title,sub,num):
    im=Image.new('RGB',(w,h),BG);d=ImageDraw.Draw(im)
    def tx(x,y,s,n=27,b=False,c=INK,a='lt'):
        d.text((x,y),s,font=font(n,b),fill=c,anchor=a)
    tx(47,31,'MOCHIGUMAN / V3.2    ·    PHYSICAL STUDY',24,True,ACC)
    tx(w-47,31,num,22,False,MUT,'rt')
    tx(47,71,title,43,True,INK)
    tx(49,123,sub,23,False,MUT)
    d.line((46,163,w-46,163),fill=BORDER,width=2)
    return im,d,tx
def use_render(im,pic,n,idx,box,crop_y=None,bg=RBG):
    a=Image.open(R/(pic+'.png')).convert('RGBA');w=a.width//n
    a=a.crop((idx*w,crop_y[0] if crop_y else 0,(idx+1)*w,crop_y[1] if crop_y else a.height))
    x,y,x2,y2=box;sw,sh=x2-x,y2-y
    # Contain, not individually rescale to shape; each original cell exactly equal dimensions.
    a=ImageOps.contain(a,(sw,sh),Image.Resampling.LANCZOS)
    b=Image.new('RGBA',(sw,sh),bg);b.alpha_composite(a,((sw-a.width)//2,(sh-a.height)//2))
    im.paste(b.convert('RGB'),(x,y))
def dims(m):return ' × '.join(str(round(m[k])) for k in ['width_mm','height_mm','depth_mm'])

# Figure 1: full stage recognition preview, no body dynamics implied.
W,H=1740,890
im,d,tx=card_canvas(W,H,'仿真后整体轮廓  /  两种充胀状态','头壳与耳壳分别求解；原 V3.2 身体与披风用于拼接对照，并非整只玩偶联立仿真。','01 / 03')
keys=['X0','P220','P300'];states=[Q['head_initial'],hd['P220'],hd['P300']]
x0=47;gap=18;cw=(W-94-2*gap)//3;top=186
for i,(key,a) in enumerate(zip(keys,states)):
    x=x0+i*(cw+gap)
    d.rounded_rectangle((x,top,x+cw,top+608),radius=15,fill=WHITE,outline=ACC if i==1 else BORDER,width=3 if i==1 else 2)
    use_render(im,'overall',3,i,(x+12,top+12,x+cw-12,top+496),bg=RBG)
    title=['原 V3.2 设计形状','220 Pa 头壳 + 低压耳壳','300 Pa 头壳 + 低压耳壳'][i]
    tx(x+18,top+512,title,29,True,ACC if i==1 else INK)
    tx(x+19,top+552,f'头宽×高×厚  {dims(a)} mm',23,False,MUT)
    ear=Q['ear_initial']['max_matched_thickness_mm'] if i==0 else ed['P50_vertical']['max_matched_thickness_mm']
    tx(x+19,top+582,f'中凹 {a["front_waist_pct"]:.1f}%   /   耳厚 {ear:.1f} mm',22,False,MUT)
d.rounded_rectangle((47,810,W-47,870),radius=11,fill=PALE)
tx(65,830,'仿真提示：中档头壳轮廓仍有胶囊式收腰；耳瓣自然更鼓。压力为假设的充填代理参数，不是实际填棉量。',23,False,ACC)
im.save(O/'Mochiguman_V3_2_Simulation_Overview.png',optimize=True)

# Figure 2: head pressure sweep + support control.
W,H=1920,1120
im,d,tx=card_canvas(W,H,'头壳  /  不同等效填充压力','五张原净缝纸样；配对缝边焊合、头底固定、重力与均匀内压。同一尺度、正面及侧面。','02 / 03')
keys=['X0','P80','P150','P220','P300','P500']
labels=['原几何','80 Pa','150 Pa','220 Pa','300 Pa','500 Pa']
cw=(W-96-5*12)//6;x0=48;top=187
ms=[Q['head_initial']]+[hd[k] for k in keys[1:]]
for i,(l,a) in enumerate(zip(labels,ms)):
    x=x0+i*(cw+12);outline=ACC if i==3 else RED if i==5 else BORDER
    d.rounded_rectangle((x,top,x+cw,top+492),radius=14,fill=WHITE,outline=outline,width=2 if i not in (3,5) else 3)
    tx(x+cw//2,top+15,l,30,True,outline if i in (3,5) else INK,'mt')
    use_render(im,'head_front',6,i,(x+9,top+57,x+cw-9,top+216),(45,237))
    use_render(im,'head_side',6,i,(x+9,top+224,x+cw-9,top+378),(45,237))
    tx(x+cw//2,top+394,dims(a)+' mm',24,True,INK,'mt')
    tx(x+cw//2,top+429,f'中凹 {a["front_waist_pct"]:.1f}%',23,False,ACC if i!=5 else RED,'mt')
    tx(x+cw//2,top+459,('设计形状' if i==0 else f'拉伸 P95  {a["tension_p95_pct"]:.1f}%'),21,False,MUT if i!=5 else RED,'mt')
# controls rendered at a larger scale.
tx(48,704,'支撑条件敏感性  ·  同为 220 Pa',31,True,ACC)
ctrl_labels=['原 V3.2','自由壳（无重力/无颈部固定）','头底固定 + 重力']
ctrl_data=[Q['head_initial'],fr['free_P220'],hd['P220']]
cy=749;cw2=(W-96-2*15)//3
for i,a in enumerate(ctrl_data):
    x=48+i*(cw2+15);d.rounded_rectangle((x,cy,x+cw2,cy+277),radius=12,fill=WHITE,outline=BORDER,width=2)
    use_render(im,'head_controls',3,i,(x+10,cy+10,x+cw2-10,cy+205),(49,242))
    tx(x+cw2//2,cy+215,ctrl_labels[i],24,True,INK,'mt')
    tx(x+cw2//2,cy+250,f'中凹 {a["front_waist_pct"]:.1f}%   ·   {dims(a)} mm',21,False,MUT,'mt')
tx(50,1047,'中凹 =（两颊截面高度均值 − 中央截面高度）/ 两颊均值。 P95 = 按布片面积加权的 95% 分位最大主方向拉伸。',22,False,MUT)
tx(50,1075,'500 Pa 时约 53% 纸片面积的长度绝对偏差超过 15%；材料与压力未校准，数字仅供相对比较。',22,False,RED)
im.save(O/'Mochiguman_V3_2_Head_Simulation.png',optimize=True)

# Figure 3: thickness and anti-flop root comparison, same pressure conditions.
W,H=1760,1470
im,d,tx=card_canvas(W,H,'耳壳  /  充棉空间与立耳反应','C1 前后耳面 + C2 渐窄侧围；32 mm 根缝固定。C3 用等效根部抗弯刚度表示，固定头冠碰撞面。','03 / 03')
tx(48,183,'01   耳壳自由鼓胀（侧面；同一尺寸比例）',30,True,ACC)
fkeys=['X0','V20_vertical_stay','P50_vertical','P350_vertical']
flabs=['原几何','体积下限 20.1 cm³','低压 50 Pa','较高压 350 Pa']
cw=(W-96-3*14)//4;top=228
for i,k in enumerate(fkeys):
    a=Q['ear_initial'] if k=='X0' else ed[k]
    x=48+i*(cw+14)
    d.rounded_rectangle((x,top,x+cw,top+316),radius=12,fill=WHITE,outline=BORDER,width=2)
    use_render(im,'ear_fill',4,i,(x+9,top+10,x+cw-9,top+230),(15,281))
    tx(x+cw//2,top+235,flabs[i],24,True,INK,'mt')
    tx(x+cw//2,top+270,f'厚 {a["max_matched_thickness_mm"]:.1f} mm   ·   {a["volume_cm3"]:.1f} cm³',22,False,MUT,'mt')
tx(49,557,'体积下限只提供向外推力，不强行锁定实物体积；低压模型预示耳瓣可能比 17 mm 设计值更厚。',22,False,MUT)
tx(48,603,'02   头向前倾 30° 时（同为 50 Pa）',30,True,ACC)
cw=(W-96-2*17)//3;top=646
for i,s in enumerate(['no_stay','stay','firm_stay']):
    k='P50_tilt_'+s;a=ed[k];x=48+i*(cw+17);col=RED if i==0 else ACC
    d.rounded_rectangle((x,top,x+cw,top+340),radius=12,fill=WHITE,outline=col,width=2)
    tx(x+cw//2,top+12,['无根衬','柔性根衬（假设）','较挺根衬（假设）'][i],26,True,col,'mt')
    use_render(im,'ear_tilt',3,i,(x+10,top+48,x+cw-10,top+267),(40,310))
    tx(x+cw//2,top+280,f'耳尖前后偏角  {abs(a["tip_angle_frontback_deg"]):.1f}°',27,True,col,'mt')
    tx(x+cw//2,top+314,['等效刚度 0','等效刚度 0.6','等效刚度 1.2'][i]+' N·mm/rad',19,False,MUT,'mt')
tx(48,1011,'03   再施加 0.015 N 轻载并卸载，恢复头直立时的平衡状态',30,True,ACC)
top=1055
for i,s in enumerate(['no_stay','stay','firm_stay']):
    a=ed['P50_released_'+s];x=48+i*(cw+17);col=RED if i==0 else ACC
    d.rounded_rectangle((x,top,x+cw,top+332),radius=12,fill=WHITE,outline=col,width=2)
    use_render(im,'ear_release',3,i,(x+10,top+10,x+cw-10,top+240),(40,310))
    tx(x+cw//2,top+253,['无根衬：仍倒伏','柔性根衬：基本回位','较挺根衬：基本回位'][i],26,True,col,'mt')
    tx(x+cw//2,top+292,f'剩余偏角  {abs(a["tip_angle_frontback_deg"]):.1f}°',24,False,MUT,'mt')
tx(49,1410,'这是弹性平衡计算，不代表真实 C3 毛毡的刚度、动态回弹速度或接缝强度；未做实体材料标定与试缝。',23,False,MUT)
tx(49,1440,'渲染来自实际求解网格。灰绿色轮廓为固定头冠截面示意。',21,False,MUT)
im.save(O/'Mochiguman_V3_2_Ear_Simulation.png',optimize=True)
