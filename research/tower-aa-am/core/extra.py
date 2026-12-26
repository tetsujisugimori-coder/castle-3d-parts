"""Derive supplementary sheets from generated ledgers, not from unqualified design assertions."""
from pathlib import Path
import argparse,json,csv,html
E=html.escape
p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('audit',type=Path)
a=p.parse_args();m=json.loads((a.out/'parts.json').read_text());n=json.loads(a.audit.read_text());cand='connections' in n
rev=m['revision']; sh=m['cad_sha256'];li=m['parts']
overall=[min(x['bbox_mm'][i] for x in li) if i<3 else max(x['bbox_mm'][i] for x in li) for i in range(6)]
opening=[x for x in li if x['part_id'] in ['LadderTopBracket','Beam_N','Floor_08']]
change=m.get('revision_comparison')
tips=['模型CADの外接値であり、床面積や実在寸法ではありません。','西櫓の柱芯間を2,100 mmに維持した参考設計。実測値ではありません。','A/B断面は切断位置X/Y=0の片側投影。断面ハッチ未対応。','重量は密度500 kg/m³の木材算例。石類・束等の材料は未確定。','施工、安全性、歴史的存在、現地採用・正式供給を保証しません。']
summary=[rev, 'CAD SHA-256 '+sh, '登録部材 '+str(len(li)), 'X範囲 %.2f ～ %.2f mm'%(overall[0],overall[3]),'Y範囲 %.2f ～ %.2f mm'%(overall[1],overall[4]),'Z範囲 %.2f ～ %.2f mm'%(overall[2],overall[5]),*tips]
if change:summary+=['比較元CAD SHA-256 '+change['prior_cad_sha256'],'追加 '+', '.join(change['added']),'除外 '+', '.join(change['removed']),'同一IDで包絡または体積が変化 '+', '.join(change['changed_bbox_or_volume'])]
def sheet(name,title,body):
 txt=''.join(f'<text x="18" y="{52+i*10}" font-size="3.8">{E(s)}</text>' for i,s in enumerate(body))
 (a.out/name).write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297" data-cadsha="{sh}"><title>{E(title)}</title><style>text{{font-family:"Noto Sans CJK JP",sans-serif}}</style><rect width="420" height="297" fill="white"/><rect x="9" y="9" width="402" height="279" fill="none" stroke="#263d54" stroke-width=".3"/><text x="18" y="29" font-size="7">{E(title)}</text>{txt}</svg>''',encoding='utf-8')
sheet('D00.svg','西櫓・建築概要／史料区分／改訂差分',summary)
top=['LadderTopBracket → BReceiver_L/R → Beam_N','Beam_N → Post_NW/NE → W20Base_Post_NW/NE → W21Pad_Base_Post_NW/NE','BKeeper_L/R → Floor_08（CAD上端止め、床板を外すと常用荷重を保持しない）'] if cand else ['LadderTopBracket → W23UpperSeat_L/R → Beam_N','Beam_N → Post_NW/NE → W20Base_Post_NW/NE → W21Pad_Base_Post_NW/NE','172版受け材では支持境界に余裕なし。CAD接触から力学成立は推定しない。']
sheet('D17.svg','西櫓・名目荷重経路図（未検証の実物設計ではない）',[rev,*top,'梯子下端 → LadderFoot → W20FootCradle → W20FootStone → W21Pad_FootStone','下階床板 → W23LowerJoist_* → W23LowerGirder_W/E → W23LowerStone_*','本図の矢印は名目接触・支持候補。安全や耐力を立証しない。','参考模型。基礎より先の地盤は対象外。','採用・現地施工・正式供給・公開：未承認。'])
f=a.out/'index.html';s=f.read_text();anchor='<p><a href="parts.csv">';assert s.count(anchor)==1;s=s.replace(anchor,'<p><a href="D00.svg">建築概要・史料区分・改訂差分</a> · <a href="D17.svg">名目支持経路図（参考）</a></p>'+anchor);f.write_text(s)
