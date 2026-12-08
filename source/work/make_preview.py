from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path
import os
W,H=1950,1050
BG=(242,243,238); INK=(34,43,45); ACC=(33,91,98); MUTED=(81,97,97)
im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
reg=os.environ.get('MOCHI_FONT_REG','/System/Library/Fonts/STHeiti Light.ttc');bold=os.environ.get('MOCHI_FONT_BOLD','/System/Library/Fonts/STHeiti Medium.ttc')
def font(size,b=False): return ImageFont.truetype(bold if b else reg,size,index=int(os.environ.get('MOCHI_FONT_INDEX','0')))
def text(x,y,s,size=24,b=False,fill=INK,anchor='lt'):
 d.text((x,y),s,font=font(size,b),fill=fill,anchor=anchor)
text(72,55,'MOCHIGUMAN   /   《四叠半》舞台道具',52,True)
text(75,122,'30 CM  ·  V3.2 完整版  /  实际 Blender 几何模型渲染',26,False,MUTED)
text(1875,67,'未 经 试 缝',25,True,ACC,'rt')
text(1875,108,'2026-12-08',22,False,MUTED,'rt')
d.line((74,169,1875,169),fill=(169,185,181),width=2)
labels=[('front','正面','总高约 296.3 mm / 头宽 250 mm'),
        ('quarter','斜前方','胶囊两端 / 中段微凹'),
        ('back','背面','双层红披风 / 后背三点固定')]
for i,(tag,title,sub) in enumerate(labels):
 x=72+i*608;y=194;cw=592;ch=720
 d.rounded_rectangle((x,y,x+cw,y+ch),radius=18,fill=(221,229,225))
 # Background gradient and actual alpha-render. Avoid artistic generation.
 tile=Image.new('RGB',(cw-16,612),(207,218,215))
 td=ImageDraw.Draw(tile)
 for yy in range(612):
  t=yy/611
  col=tuple(round(a+(b-a)*t) for a,b in zip((187,203,201),(229,234,230)))
  td.line((0,yy,cw-16,yy),fill=col)
 obj=Image.open(f'work/render/{tag}.png').convert('RGBA')
 bbox=obj.getbbox(); obj=obj.crop(bbox)
 # same object height across views; little soft graphic shadow, not simulated ground
 k=min((cw-35)/obj.width,550/obj.height)
 obj=obj.resize((round(obj.width*k),round(obj.height*k)),Image.Resampling.LANCZOS)
 shadow=Image.new('RGBA',tile.size,(0,0,0,0));sd=ImageDraw.Draw(shadow)
 sy=589;sd.ellipse((tile.width//2-91,sy-6,tile.width//2+91,sy+18),fill=(39,56,55,80))
 shadow=shadow.filter(ImageFilter.GaussianBlur(17))
 base=tile.convert('RGBA');base.alpha_composite(shadow)
 px=(tile.width-obj.width)//2; py=26+(550-obj.height)//2
 base.alpha_composite(obj,(px,py))
 tile=base.convert('RGB');im.paste(tile,(x+8,y+8))
 text(x+23,y+641,title,32,True,INK)
 text(x+23,y+685,sub,22,False,MUTED)
 # individual art for guide page
 tile.resize((506,538),Image.Resampling.LANCZOS).save(f'work/guide_{tag}.jpg',quality=94)
d=ImageDraw.Draw(im)
d.line((75,946,1874,946),fill=(169,185,181),width=2)
text(74,970,'高反差五官 · 微凹胶囊大头 · 立体填棉耳 · 夹缝四肢 · 8 mm 结构缝份',25,True,ACC)
text(1875,982,'三维几何示意，不是实物照片或填充仿真结果',22,False,MUTED,'rt')
im.save('outputs/Mochiguman_30cm_V3_2_Design_Preview.png',optimize=True)

# Rendered schematic ear shell (one face hidden by the builder for this camera only).
ear=Image.open('work/render/ear_cutaway.png').convert('RGBA')
ear_bg=Image.new('RGBA',ear.size,'#C3D2CF');ear_bg.alpha_composite(ear)
ear_bg.convert('RGB').resize((800,800),Image.Resampling.LANCZOS).save('work/ear_cutaway_card.jpg',quality=91)
