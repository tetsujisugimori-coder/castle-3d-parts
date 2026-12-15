#!/usr/bin/env python3
import argparse, html, json, math
from glb_mesh import mesh_glb
from pathlib import Path
a=argparse.ArgumentParser()
a.add_argument('--prior',type=Path,required=True)
a.add_argument('--candidate',type=Path)
a.add_argument('--module',type=Path)
a.add_argument('--output',type=Path,required=True)
args=a.parse_args()
base=Path(__file__).parent; out=args.output;out.mkdir(parents=True,exist_ok=True)
def read(p): return json.loads(p.read_text())
def esc(v): return html.escape(str(v),quote=True)
def sjson(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
prior=read(args.prior/'cad/CAD-Review.json')
models=[]
def add(mid,label,kind,mesh,route=()):
    pts=[v for o in mesh for v in o['vertices']]
    if not pts:return
    bounds=[[f(p[i] for p in pts) for i in range(3)] for f in (min,max)]
    models.append(dict(id=mid,label=label,kind=kind,mesh=mesh,bounds=bounds,route=route))
def sampled_trace(p):
    if not p.exists():return []
    t=read(p); hits={row['sample']:row['parts'] for row in t['models'][1]['frameHits']}
    pts=[]
    for a,b in zip(t['routeMm'],t['routeMm'][1:]):
        n=max(1,math.ceil(math.dist(a,b)/24))
        for j in range(n+1):
            pts.append(dict(point=[round(x+(y-x)*j/n,4) for x,y in zip(a,b)],hits=hits.get(len(pts),[])))
    if len(pts)!=t['models'][1]['samples']:raise ValueError('Trace sampler mismatch '+str(p))
    return pts
old_trace=sampled_trace(args.candidate.parent/'old-route-replay.json') if args.candidate else []
if old_trace:
    old_note='青点線は1,700mm外形のサンプリング経路。赤はそのフレームに記録された建物側の干渉。'
else:
    old_trace=[dict(point=[x,y,z],hits=members) for _,x,y,z,members in prior['poses'][1]['collisions']]
    old_note='青点線は全動線ではなく、旧台帳の1,700mm模型の干渉フレームのみ。赤はそのフレームに記録された部材。'
add('old','旧D｜掘立柱Bと折返し階段','前工程固定CADの三角メッシュ。'+old_note,read(args.prior/'cad/mesh-tower.json'),old_trace)
cad={}
if args.candidate and args.candidate.exists():cad=read(args.candidate)
names=['中央大引を移す','開口まわりに荷重を受け替える','支持を左右へ分ける','階段・折返し位置を変える','床架構と階段を一体で設計']
cards=[]
def fmt(v):
    if v is None:return '未確認'
    if isinstance(v,(str,int,float,bool)):return str(v)
    return json.dumps(v,ensure_ascii=False,separators=(', ',': '))
for i,name in enumerate(names,1):
    sid='D'+str(i); rec=next((r for r in cad.get('schemes',[]) if r['id']==sid),{})
    if rec.get('meshFile'):
        meshpath=args.candidate.parent/rec['meshFile']
        if meshpath.exists():
            add(sid,sid+'｜'+name,'今回の検証CADから作ったメッシュ。寸法の現場採用・安全性を示しません。支持・使用性は原票を参照。',read(meshpath),sampled_trace(args.candidate.parent/(sid+'-trace.json')))
    if rec:
        hits='／'.join(str(r['frameHitSamples'])+' / '+str(r['samples']) for r in rec['collisionSummary'])
        support=rec.get('loadEvidence',{}).get('unsupportedModeledParts',[])
        summary='干渉フレーム：'+hits+'。静止干渉：'+str(len(rec['staticPositiveOverlaps']))+'組。支持面の一次探索で未検出：'+str(len(support))+'部材（接合・安全は別）。'
    else:summary='この配布版には新規結果未収録。'
    cards.append('<div class="card"><h3>'+sid+' '+esc(name)+'</h3><p>'+esc(fmt(summary))+'</p></div>')
revision=args.candidate.parent/'D5R-trace.json' if args.candidate else None
if revision and revision.exists() and (revision.parent/'D5R-mesh.json').exists():
    r=read(revision)
    add('D5R','D5R｜追加の修正試行','D5からの修正試行。採用版ではありません。踊り場の補助支持と上階着床を再検査。',read(revision.parent/'D5R-mesh.json'),sampled_trace(revision))
    cards.append('<div class="card"><h3>D5R 追加の修正試行</h3><p>干渉フレーム：'+esc('／'.join(str(q['frameHitSamples'])+' / '+str(q['samples']) for q in r['models']))+'。静止干渉：'+esc(len(r['staticPositiveOverlaps']))+'組。正式採用なし。</p></div>')
module_rows=[]
if args.module and args.module.exists():
    mod=read(args.module)
    for row in mod.get('m2',[])+mod.get('m3',[]):
        cid=row.get('case')
        if not cid:continue
        mp=args.module.parent/(cid+'.glb')
        if mp.exists():
            add(cid,cid+'｜一間架構','実CADから出力済みの固定GLBを切り替えています。この画面ではCADを再生成していません。',list(mesh_glb(mp)))
        res=row.get('result',{})
        module_rows.append('<div class="card"><h3>'+esc(cid)+'</h3><p>'+esc('柱芯 '+str(row.get('params',{}).get('Span','未確認'))+' mm')+'</p><p>'+esc('根太区画 '+str(res['joist_segments'])+' ｜開口 '+str(res['opening_mm'])+' mm' if 'joist_segments' in res else 'ほぞ '+str(res.get('tenon_dimensions_mm','未確認'))+' mm ｜ピン '+str(res.get('pin_diameter_mm','未確認'))+' mm')+'</p></div>')
summary='''<section><span class="tag">第1次技術完成：HOLD</span><h2>形状がそろっても、通行・支持は別判定</h2><p>旧版は195形状・198ソリッド、静止部材の正体積干渉は0。それでも、階段自身を除く建物側との干渉は旧3条件で82・100・138フレーム／各244でした。旧版は中央大引・北側開口縁が主因の一部で、大きい模型では下部支持部材も干渉しました。</p><p>柱芯2,100 mm・根入れ450 mmは参考模型の設定値です。史料で寸法が確定したわけではなく、実物の安全性・現地採用・正式供給とは別です。</p></section>'''
controls='''<section><h2>実CADを比べる</h2><p>まず「旧D」で「内部」を選び、干渉フレームを動かしてください。部材はタップまたは一覧から選べます。画面を縦にスクロールしても操作を妨げません。</p><div class="row"><label>模型 <select id="variant"></select></label><label>表示 <select id="layer"><option value="all">全体</option><option value="inside">内部</option><option value="cut">半断面（面を非表示）</option></select></label></div><small id="kind"></small><canvas id="cad" aria-label="西櫓のCAD由来三角メッシュ。数値は比較カードと試験原票を参照"></canvas><div class="row"><button id="left">左に回す</button><button id="right">右に回す</button><button id="up">俯瞰</button><button id="zoom-in">拡大</button><button id="zoom-out">縮小</button><button id="reset">初期視点</button></div><div class="row"><label>部材 <select id="member"></select></label><label>干渉フレーム <input id="pose" type="range" min="0" max="0" value="0"></label><button id="next-hit">次の干渉</button><button id="play" aria-pressed="false">再生</button></div><p id="result" class="pos"></p><noscript><p>このプレビューでは操作できません。下の比較・図面を読むか、Windows確認ZIPを展開して START-CHECK.cmd を開いてください。</p></noscript></section>'''
rest='<section><h2>設計5案</h2><p>構造支持、使用性、歴史的根拠は別々に評価します。</p><div class="cards">'+''.join(cards)+'</div></section>'
rest+='''<section><h2>完成段階</h2><dl><dt>1 形状</dt><dd>前工程の統合形状を確認。今回の改訂案は検討候補。</dd><dt>2 第1次技術</dt><dd>HOLD。通常動線と基本荷重・拘束が両方成立することが必須。</dd><dt>3 施工設計</dt><dd>HOLD。実施工の部材照合、接合寸法、組立と仮支持は未認定。</dd><dt>4 保守設計</dt><dd>HOLD。荷重下の交換は未確認。</dd><dt>5 歴史復元</dt><dd>PARTIAL。掘立柱は遺構所見と整合する候補。寸法・階段は参考設計。</dd><dt>6 正式供給</dt><dd>HOLD。正式CI・正式保全・承認・受入は別。</dd></dl></section>'''
rest+='''<section><h2>荷重経路の読み方</h2><p>床板 → 根太 → 大引または開口補強材 → 梁 → 柱 → 柱脚 → 地盤。階段は踏板から桁・踊り場の支持を経て本体へ受け替える必要があります。接触の記録は、水平・引抜き・回転の拘束や強度の証明ではありません。</p></section>'''
rest+='<section class="draw"><h2>図面｜前工程の固定CAD</h2><p>今回の部材表・試験原票および編集正本はWindows版に収録されたファイルを参照してください。下図は比較基準の旧版です。</p>'
for p in sorted((args.prior/'drawings').glob('*.svg')):
    raw=p.read_text();rest+='<details><summary>'+esc(p.stem)+'</summary>'+raw[raw.index('<svg'):]+'</details>'
rest+='</section>'
if args.candidate and args.candidate.exists():
    rest+='<section class="draw"><h2>今回の比較図｜部分表示</h2><p>照合用のCAD投影。寸法入りの実施工図ではありません。</p>'
    for tag in ('plan','section','cross'):
        for sid in ('D3','D5'):
            mp=args.candidate.parent/(sid+'-'+tag+'.svg')
            if mp.exists():
                raw=mp.read_text();rest+='<details><summary>'+esc(sid+' '+{'plan':'床の平面','section':'縦断','cross':'横断'}[tag])+'</summary>'+raw[raw.index('<svg'):]+'</details>'
    rest+='</section>'
if args.module and args.module.exists():
    mod=read(args.module)
    rest+='<section><h2>建築モジュール連動CAD</h2><p>西櫓本体とは別の実験です。模型メニューでM2/M3の固定出力を切替。編集・再生成はFreeCADで行います。</p><div class="cards">'+''.join(module_rows)+'</div><details><summary>モジュール独立試作の原票（JSON）</summary><pre style="white-space:pre-wrap;overflow-wrap:anywhere">'+esc(json.dumps(mod,ensure_ascii=False,indent=2))+'</pre></details></section>'
rest+='''<section><h2>確認範囲</h2><p>正式CI・正式長期保全・正式供給・マージ・公開の成立を、この確認HTMLから判断しないでください。物理Windows・物理iPhoneの操作試験は別記録です。寸法・人の外形は史料値ではありません。</p></section>'''
templ=(base/'viewer.html.in').read_text()
script='<script id="data" type="application/json">'+sjson(dict(models=models))+'</script><script>'+(base/'runtime.js').read_text()+'</script>'
for file,inter in [('West-Tower-DG-DT.html',controls+script),('West-Tower-DG-DT-Static.html','')]:
 (out/file).write_text(templ.replace('@@SUMMARY@@',summary).replace('@@INTERACTIVE@@',inter).replace('@@REST@@',rest))
