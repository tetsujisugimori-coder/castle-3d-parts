"""Derive orthographic CAD views and single HTML from actual tessellated solids."""
import sys, math, json, html
from pathlib import Path
src=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=False)
DOT=lambda a,b:sum(x*y for x,y in zip(a,b))
SUB=lambda a,b:[x-y for x,y in zip(a,b)]
CROSS=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def unit(v):
    d=math.sqrt(DOT(v,v));return [x/d for x in v]
def color(n):
    if n.startswith("Study"):return (104,151,173)
    if n.startswith(("Ladder","OpeningTie")):return (165,99,45)
    if n.startswith(("Floor","OpeningFloor")):return (183,145,99)
    if n.startswith(("Deck","Roof","Eave","Cover","Rafter","Verge")):return (102,81,65)
    if n.startswith(("Wall","Gable","Frame","Window")):return (195,178,145)
    if n.startswith(("Pier","Stone")):return (140,136,128)
    return (124,89,62)
def svg(stem,eye,title):
    n=unit(eye);r=unit(CROSS([0,0,1],n));u=CROSS(n,r)
    srcs=json.loads((src/(stem+".mesh-transfer.json")).read_text())
    polys=[];allxy=[]
    for obj,d in srcs.items():
        points=d["points_m"]; c=color(obj)
        for tri in d["triangles"]:
            a,b,h=(points[i] for i in tri)
            norm=CROSS(SUB(b,a),SUB(h,a))
            if DOT(norm,n)<=0 or DOT(norm,norm)<1e-20:continue
            xyz=[(DOT(q,r),DOT(q,u),DOT(q,n)) for q in (a,b,h)]
            allxy+=xyz
            shade=.72+.28*max(0,DOT(unit(norm),unit([.4,-.65,1])))
            rgb=tuple(round(v*shade) for v in c)
            polys.append((sum(q[2] for q in xyz),xyz,"#%02x%02x%02x"%rgb))
    x0,y0,x1,y1=min(q[0] for q in allxy),min(q[1] for q in allxy),max(q[0] for q in allxy),max(q[1] for q in allxy)
    sc=min(740/max(x1-x0,.1),472/max(y1-y0,.1))
    def line(row):
        _,pts,fill=row
        coords=" ".join(f"{410+(x-(x0+x1)/2)*sc:.1f},{295-(y-(y0+y1)/2)*sc:.1f}" for x,y,z in pts)
        return f'<polygon points="{coords}" fill="{fill}" stroke="{fill}" stroke-width=".28"/>'
    return ('<svg viewBox="0 0 820 580" role="img" aria-label="'+html.escape(title)+'" xmlns="http://www.w3.org/2000/svg">'
            '<rect width="820" height="580" fill="#f3f0e8"/>'
            '<path d="M20 530H800" stroke="#cfc9b9"/>'
            f'<text x="26" y="555" font-family="sans-serif" font-size="17" fill="#2e352c">{html.escape(title)} · CAD投影</text>'
            +''.join(line(v) for v in sorted(polys,key=lambda p:p[0]))+'</svg>')
views=[
 ("one","一間・全体","A-open-one",(7,-10,7)),("two","二間・全体","A-open-two",(7,-10,7)),("slope","120 mm段差・全体","A-open-slope",(7,-10,7)),
 ("south","一間・南","A-open-one",(0,-10,0)),("north","一間・北","A-open-one",(0,10,0)),("east","一間・東","A-open-one",(10,0,0)),("west","一間・西","A-open-one",(-10,0,0)),
 ("a","A：常時開口（比較基準）","A-opening-detail",(5,-6,8)),("ab","A：開口断面 x=490 mm","A-section-x490",(7,-8,5)),
 ("b","B：両側の囲い（固定未検証）","B-guard-detail",(5,-6,8)),("bx","B：比較用の分解図","B-guard-exploded",(5,-6,8)),
 ("c","C：上載せ木蓋（静止のみ）","C-stationary-cover-detail",(5,-6,8)),
 ("d","D：面一の回転蓋（閉位置で干渉）","D-hypothetical-flush-detail",(5,-6,8)),
 ("e","E：梯子75 mm南移動（上支持喪失）","E-shifted-ladder-detail",(5,-6,8))]
out={k:svg(stem,eye,label) for k,label,stem,eye in views}
for k in ("one","two","slope","a","ab","b","bx","c","d","e"):
    (dest/(k+".svg")).write_text(out[k])
parts=[]
for k,s in out.items():
    parts.append(f'<template id="view-{k}">{s}</template>')
options="".join(f'<option value="{k}">{label}</option>' for k,label,_,_ in views)
page="""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>西櫓｜床開口の比較 CAD</title><style>body{margin:auto;max-width:960px;padding:1rem;background:#fcfbf7;color:#242b25;font:1rem/1.52 system-ui,sans-serif} h1{font-size:clamp(1.5rem,5vw,2.5rem);margin:.2rem 0} p{margin:.55rem 0 1rem} select{display:block;max-width:100%;width:min(100%,36rem);padding:.7rem;background:white;color:#202720;border:1px solid #777e71;border-radius:.35rem;font-size:16px} select:focus-visible{outline:3px solid #156388;outline-offset:2px} svg{display:block;width:100%;height:auto;border-radius:.5rem} #art{margin-top:1rem} small{display:block}</style>
<h1>山中城西櫓｜床開口</h1><p>同じ梯子と床開口から比較。<strong>A：常時開口</strong>を暫定参照とし、B〜Eは比較のみ。史実・現地採用・安全性は未確認です。</p>
<label for="view">模型・視点</label><select id="view">OPTIONS</select><div id="art" aria-live="polite"></div>
<small>FreeCAD実形状の固定投影。分解は部材識別用の移動です。回転・歩行・荷重の試験ではありません。</small>
TEMPLATES<script>const view=document.querySelector('#view'),art=document.querySelector('#art');function show(){art.replaceChildren(document.querySelector('#view-'+view.value).content.cloneNode(true));}view.addEventListener('change',show);show();</script></html>"""
(dest/"West-Tower-Floor-Opening.html").write_text(page.replace("OPTIONS",options).replace("TEMPLATES","".join(parts)))

