"""Preview card, composed from actual Blender renders and the assembly section drawing."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
P=Path(__file__).resolve().parent
O=P.parent/'outputs'
W,H=1560,870
bg='#F7F7F4';ink='#222A2E';accent='#155B68';muted='#53636C';line='#D1DBD7'
out=Image.new('RGB',(W,H),bg);d=ImageDraw.Draw(out)
def ft(size,bold=False):
    return ImageFont.truetype('/System/Library/Fonts/STHeiti '+('Medium' if bold else 'Light')+'.ttc',size,index=0)
def txt(x,y,s,size=24,fill=ink,bold=False,anchor=None):
    d.text((x,y),s,font=ft(size,bold),fill=fill,anchor=anchor)
def place(pic,box,fit=True,bgc='white'):
    x0,y0,x1,y1=box; sz=(x1-x0,y1-y0)
    if 'A' in pic.getbands():
        rgba=pic.convert('RGBA'); base=Image.new('RGBA',rgba.size,bgc);base.alpha_composite(rgba);pic=base.convert('RGB')
    else:pic=pic.convert('RGB')
    if fit:pic=ImageOps.contain(pic,sz,Image.Resampling.LANCZOS)
    else:pic=ImageOps.fit(pic,sz,Image.Resampling.LANCZOS)
    d.rectangle(box,fill=bgc)
    out.paste(pic,(x0+(sz[0]-pic.width)//2,y0+(sz[1]-pic.height)//2))
txt(48,35,'MOCHIGUMAN / V3.2',22,accent,True)
txt(48,76,'立体填棉耳 · 结构与支撑',43,ink,True)
txt(W-48,103,'Blender 实际渲染 + 原理剖面',21,muted,False,'ra')
X=[48,546,1044];Y=148;ww=468;hh=553
renders=P/'render'
for x in X:
    d.rounded_rectangle((x,Y,x+ww,Y+hh),radius=14,fill='white',outline=line,width=2)
imgbox=lambda x:(x+13,Y+13,x+ww-13,Y+455)
place(Image.open(renders/'ear_side.png'),imgbox(X[0]),fit=False,bgc='#C6D4D0')
place(Image.open(renders/'ear_cutaway.png'),imgbox(X[1]),fit=False,bgc='#C6D4D0')
p=Image.open(P/'guide-review/detail-3.png')
s=p.width/993
section=p.crop(tuple(round(a*s) for a in (510,160,838,580)))
place(section,imgbox(X[2]))
for x,heading,sub in zip(X,['01  侧面：有厚度','02  拆开耳面：独立侧围','03  填棉和耳根支撑'],['模型最大厚度约 17 mm','蓝色仅用于表示 C2，实物仍为白色','耳瓣填棉，根部有 C3 柔性衬']):
    txt(x+18,Y+476,heading,24,ink,True)
    txt(x+18,Y+511,sub,19,muted)
d.rounded_rectangle((48,724,1512,817),radius=12,fill='#E5EEEB')
for cx,val,label in [(291,'4.4 → 17 mm','厚度变化'),(780,'20.1 cm³','每耳模型空腔'),(1269,'32 mm','根弧及返口长度')]:
    txt(cx,743,val,31,accent,True,'ma');txt(cx,786,label,19,muted,False,'ma')
txt(W//2,834,'几何设计，尚未做材料物理仿真或实际试缝；能否稳定立起待试制确认。',17,muted,False,'ma')
out.save(O/'Mochiguman_30cm_V3_2_Ear_Detail.png',optimize=True)
