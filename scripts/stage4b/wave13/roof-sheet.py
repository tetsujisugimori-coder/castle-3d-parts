"""Label actual CAD-derived renders without modifying source models."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import sys

src,out=map(Path,sys.argv[1:3])
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
im=Image.new('RGB',(1740,1780),'#132131')
d=ImageDraw.Draw(im)
bold=ImageFont.truetype(font,45,index=0)
mid=ImageFont.truetype(font,29,index=0)
small=ImageFont.truetype(font,22,index=0)
d.text((30,19),'西櫓 第13便｜小屋組の参考模型',font=bold,fill='#f3e9d8')
d.text((32,77),'第12便固定版の床下から棟木まで。FreeCAD実形状をBlenderで描画。史実・実物耐力の認定ではありません。',
       font=small,fill='#aebdd0')
panels=[
 ('01-one-complete','01  一間｜39配置',(25,125,555,430)),
 ('02-two-complete','02  二間｜62配置・中間列支持',(595,125,555,430)),
 ('03-slope120-complete','03  120 mm段差｜39配置',(1165,125,550,430)),
 ('04-roof-exploded','04  分解｜母屋・棟木、束、小屋梁、桁',(25,560,837,575)),
 ('05-roof-seat-detail','05  接続部｜小屋梁は既存桁の上に載る',(878,560,837,575)),
 ('06-R2-inboard-purlins','06  R2｜母屋を150 mm内寄りに置く案',(25,1140,837,570)),
 ('07-R3-bracing-comparator','07  R3｜棟下に斜材を加えた比較案',(878,1140,837,570)),
]
for key,label,(x,y,w,h) in panels:
    d.rounded_rectangle((x,y,x+w,y+h),radius=10,fill='#23354a')
    raw=Image.open(src/(key+'.png')).convert('RGB')
    scaled=ImageOps.contain(raw,(w-16,h-53))
    im.paste(scaled,(x+(w-scaled.width)//2,y+8))
    d.text((x+13,y+h-40),label,font=mid,fill='#f4e6d2')
d.text((30,1729),'暫定R1  桁上面 5,780 mm / 棟 6,620 mm / 参考垂木勾配 5:10。垂木・軒・屋根面は次便。',
       font=small,fill='#cfdae6')
im.save(out,quality=92,optimize=True)
