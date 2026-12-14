from pathlib import Path
import csv,html,json
root=Path(__file__).parent
with (root/'cad/Part-Schedule.csv').open(encoding='utf-8-sig') as f:
 parts={r['research_part_id']:[float(r[k+'_mm']) for k in ['x0','y0','z0','x1','y1','z1']] for r in csv.DictReader(f)}
report=json.loads((root/'cad/CAD-Review.json').read_text())
def svg(name,title,desc,rows,axes,ratios,offset):
 out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 700" role="img" aria-label="'+html.escape(title)+'">','<rect width="900" height="700" fill="#faf5e8"/>',f'<text x="37" y="46" font-family="sans-serif" font-size="26">{html.escape(title)}</text>',f'<text x="37" y="76" font-size="16">{html.escape(desc)}</text>']
 ix,iy=axes;sx,sy=ratios;X,Y=offset
 for id in rows:
  b=parts[id];xs=sorted([X+sx*b[ix],X+sx*b[ix+3]]);ys=sorted([Y+sy*b[iy],Y+sy*b[iy+3]])
  col='#b78961' if id.startswith('CS_') else '#a9b8b8'
  out.append(f'<rect x="{xs[0]:.2f}" y="{ys[0]:.2f}" width="{max(.7,xs[1]-xs[0]):.2f}" height="{max(.7,ys[1]-ys[0]):.2f}" fill="{col}" fill-opacity=".72" stroke="#283e46"><title>{html.escape(id)}</title></rect>')
 out.append('<text x="37" y="672" font-size="15">資料区分：CAD包絡方向投影のみ。実地施工・構造安全性の根拠にしない。</text></svg>')
 (root/'drawings'/name).write_text('\n'.join(out),encoding='utf-8')
svg('Floor-section.svg','上階開口・床伏図（CAD包絡）','開口 1230×1590 mm（参考模型）。着色は新規検討部材。', [n for n in parts if n.startswith(('Post_','Joist_','CS_Header','CS_Trimmer','CS_Tread','CS_HalfLanding'))],(0,1),(.21,-.21),(450,385))
svg('Longitudinal.svg','据付昇降設備・側面（CAD包絡）','床高3300 mm・候補D。折返し点と開口縁での人体外形干渉あり。',[n for n in parts if n.startswith(('CS_','Floor_','OpeningFloor_','Beam_','Girder_'))],(1,2),(.21,-.13),(450,605))
svg('Foundation.svg','B基礎・鉛直断面（CAD包絡）','4柱の根入れ模型450 mm。地盤は別FCStdの境界模型。',[n for n in parts if n.endswith(('_SW','_SE')) and n.startswith(('Post_','UpperPost_'))],(0,2),(.2,-.08),(450,604))
svg('Whole-elevation.svg','全景立面（CAD包絡）','兵糧庫・元西櫓と区別。地盤耐力・歴史的寸法の認定なし。',list(parts),(0,2),(.15,-.072),(450,600))
