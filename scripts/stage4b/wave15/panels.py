"""Arrange CAD-derived renders with neutral, consistent comparison captions."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import sys
src,out=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
path='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def font(n):return ImageFont.truetype(path,n,index=0)
def sheet(slug,title,subtitle,cells):
    w=635
    canvas=Image.new('RGB',(w*3+64,796),'#f2eee6')
    draw=ImageDraw.Draw(canvas)
    draw.text((30,20),title,fill='#1c3134',font=font(40))
    draw.text((32,82),subtitle,fill='#475b5b',font=font(22))
    for i,(fname,header,label) in enumerate(cells):
        x=22+i*(w+10)
        tile=Image.open(src/(fname+'.png')).convert('RGB')
        tile.thumbnail((w,579),Image.Resampling.LANCZOS)
        blank=Image.new('RGB',(w,579),'#e3e5e6')
        blank.paste(tile,((w-tile.width)//2,(579-tile.height)//2))
        canvas.paste(blank,(x,128))
        draw.text((x+7,722),header,fill='#14383a',font=font(29))
        draw.text((x+7,765),label,fill='#526460',font=font(17))
    canvas.save(out/(slug+'.jpg'),quality=94,subsampling=0)
sheet('Roof15-overall','西櫓の屋根｜一間の参考組立','固定CAD形状からの三方向。450 mmは軒の出、150 mmは妻側の垂木外縁からの張り出し。',
      [('one-front','妻側から','屋根の左右は5寸勾配'),('one-side','軒側から','軒先の横位置は左右±1,590 mm'),('verge-150','斜め上から','壁・窓・建具は未制作')])
sheet('Roof15-materials','葺材候補｜視点・縮尺・照明固定','板葺きは参考採用。茅葺きは架構変更が必要な包絡比較、瓦葺きは荷重・下地未検証。',
      [('material-board','T1 板葺き系｜採用','5寸・下地＋凹溝付き交換皮'),('material-thatch','T2 茅葺き系｜比較','8寸の外形。現行垂木・軒受けを非表示'),('material-tile','T3 瓦葺き系｜比較','5寸の外装包絡。瓦・留め方の再現ではない')])
sheet('Roof15-verge','けらば比較｜軒は450 mmのまま','横方向Xの軒先は固定し、棟に沿うY方向の妻側だけを変えた比較。',
      [('verge-0','0 mm｜垂木外縁','比較境界・妻側見切り無し'),('verge-150','150 mm｜採用','妻側見切りは屋根端の内側28 mm'),('verge-432_5','432.5 mm｜旧仮屋根外形','外形対照。支持詳細・耐力は未評価')])
sheet('Roof15-details','棟・軒先・けらば｜接続面の観察','見た目と面接触の参考。実際の留め付け・雨仕舞い・耐力は未検証。',
      [('ridge','棟｜左右の葺き皮と棟見切り','棟見切り幅200 mm・棟頂Z6,808 mm'),('eave','軒先｜垂木と野地の上に葺き皮','上面端Z5,969 mm・鼻隠しは見送り'),('verge','けらば｜妻側の見切り','出150 mm・見切り厚28 mm')])
sheet('Roof15-variants','二間・120 mm段差・分解','二間の棟方向中心はY=1,050 mm。段差は柱脚側だけで、屋根部品は一間と共通。',
      [('two-full','二間｜97配置','屋根のY境界 −1,237.5〜+3,337.5 mm'),('slope-full','段差｜62配置','支持面120 mm段差'),('roof-exploded','分解｜下地と外装は別部品','上から棟見切り・葺き皮・野地・垂木')])
