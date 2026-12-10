"""A3 reference-model sheets directly from FCStd. FreeCAD 1.0 / TechDraw HLR."""
import argparse,csv,hashlib,html,json,math
from pathlib import Path
import FreeCAD as A,Part,TechDraw as TD
V=A.Vector; E=html.escape
ROLES={'foundation':'基礎・支持','floor_lower':'下階床','floor_upper':'上階床・開口','superstructure':'軸組','roof':'小屋・屋根','wall':'壁・開口','ladder':'梯子・支持'}
def read(path):
 d=A.openDocument(str(path)); s={o.Name:o.Shape.copy() for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-5}; A.closeDocument(d.Name); return s
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def b(s):
 z=s.BoundBox;return [round(x,5) for x in (z.XMin,z.YMin,z.ZMin,z.XMax,z.YMax,z.ZMax)]
def fingerprint(s):return hashlib.sha256(s.exportBrepToString().encode()).hexdigest()
def clip(s,axis,z,sign):
 mins=[-30000]*3; sizes=[60000]*3
 if sign<0:sizes[axis]=z-mins[axis]
 else:mins[axis]=z;sizes[axis]=30000-z
 q=s.common(Part.makeBox(*sizes,V(*mins)));return q if not q.isNull() and q.Volume>1e-4 else None
def project(s,view):
 # Explicitly map TechDraw output to drawing u,v in millimeters.
 dir_, orient=view
 q=TD.project(s,V(*dir_)); assert len(q)==4
 to=lambda p: orient(p.x,p.y)
 ret=[]
 for layer,grp in zip(('visible','visible','hidden','hidden'),q):
  for edge in grp.Edges:
   if edge.Length<1e-5:continue
   pts=[v.Point for v in edge.Vertexes] if isinstance(edge.Curve,Part.Line) and len(edge.Vertexes)==2 else edge.discretize(Deflection=.1)
   pts=[to(p) for p in pts]
   if len(pts)>1:ret.append((layer,pts))
 return ret
PLAN=((0,0,1),lambda x,y:(x,y))
S=((0,-1,0),lambda x,y:(y,-x))
N=((0,1,0),lambda x,y:(-y,x))
EAST=((1,0,0),lambda x,y:(-y,x))
W=(( -1,0,0),lambda x,y:(y,-x))
def csvout(path,rows):
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def svg(fn,title,shapes,view,revision,cadhash,part_refs,cut=None,explode=False):
 originals=shapes; shapes={k:(clip(s,*cut) if cut else s.copy()) for k,s in originals.items()}; shapes={k:s for k,s in shapes.items() if s is not None}
 if not shapes:raise ValueError(fn)
 if explode:
  for s in shapes.values():s.translate(s.BoundBox.Center*.32)
 geom=project(Part.Compound(list(shapes.values())),view)
 xy=[p for _,line in geom for p in line];lo,hi=min(p[0] for p in xy),max(p[0] for p in xy);bt,top=min(p[1] for p in xy),max(p[1] for p in xy)
 sc=next(x for x in (5,10,15,20,25,30,40,50,75,100) if (hi-lo)/x<=335 and (top-bt)/x<=194)
 ox=210-(hi+lo)/(2*sc);oy=141+(top+bt)/(2*sc)
 def mm(p):return (ox+p[0]/sc,oy-p[1]/sc)
 def path(pts):return 'M'+' L'.join(f'{x:.3f} {y:.3f}' for x,y in map(mm,pts))
 # World-coordinate guides. Axes are separate from physical edges.
 guides=[]
 if '平面' in title:
  for x in (-1050,1050):
   xa,ya=mm((x,bt));xb,yb=mm((x,top));guides.append(f'<line x1="{xa:.3f}" x2="{xb:.3f}" y1="{ya:.3f}" y2="{yb:.3f}"/>')
  for y in (-1050,1050):
   xa,ya=mm((lo,y));xb,yb=mm((hi,y));guides.append(f'<line x1="{xa:.3f}" x2="{xb:.3f}" y1="{ya:.3f}" y2="{yb:.3f}"/>')
  for u,vv,label in ((lo,0,"A"),(hi,0,"A′"),(0,bt,"B"),(0,top,"B′")):
   gx,gy=mm((u,vv));guides.append(f'<text x="{gx:.3f}" y="{gy:.3f}" font-size="4" fill="#3246a0" stroke="none">{label}</text>')
 if any(t in title for t in ('立面','断面')):
  xa,ya=mm((lo,0));xb,yb=mm((hi,0));guides.append(f'<line x1="{xa:.3f}" x2="{xb:.3f}" y1="{ya:.3f}" y2="{yb:.3f}"/>')
 # Guide dimension from actual projected bounds (not generic floor area).
 lx,dimy=mm((lo,bt));rx,_=mm((hi,bt));dimy+=8
 dimension=f'<path d="M{lx:.3f} {dimy-5:.3f}v8 M{rx:.3f} {dimy-5:.3f}v8 M{lx:.3f} {dimy:.3f}H{rx:.3f}" fill="none" stroke="#3e5668" stroke-width=".22"/><text x="{(lx+rx)/2:.3f}" y="{dimy+4:.3f}" text-anchor="middle" font-size="2.8">投影幅 {(hi-lo):.1f} mm</text>'
 # Retained part IDs remain traceable in sheet manifest; paths HLR have no source edge ID.
 info=(f'切断：XYZ[{cut[0]}]={cut[1]} mm（{"小" if cut[2]<0 else "大"}座標側を保持）' if cut else '全体正投影')
 technical=f'{revision} | {cadhash[:16]} | A3 等倍印刷 1:{sc} | {info}'
 if '平面' in title:technical+=' | 投影: X右 / Y上・通り芯間 2,100 mm'
 if '立面' in title or '断面' in title:technical+=' | 破線青：Z=0 mm 基準'
 ordered=sorted(geom,key=lambda g:g[0]!='hidden')
 paths=''.join(f'<path class="{layer}" d="{path(pts)}"/>' for layer,pts in ordered)
 reftext='・'.join(sorted(shapes)) if len(shapes)<=6 else f'{len(shapes)}部材（掲載対象IDは台帳／枚別一覧）'
 fn.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297" data-cadsha="{cadhash}" data-scale="{sc}">
<title>{E(title)}</title><desc>{E(reftext)}</desc><style>.visible{{stroke:#132e46;stroke-width:.30}}.hidden{{stroke:#748698;stroke-width:.18;stroke-dasharray:1.2 1.05}}text{{font-family:"Noto Sans CJK JP",sans-serif}}</style>
<rect width="420" height="297" fill="white"/><rect x="9" y="9" width="402" height="279" stroke="#33485f" stroke-width=".3" fill="none"/>
<text x="17" y="24" font-size="7">西櫓 | {E(title)}</text><text x="17" y="34" font-size="3">{E(technical)}</text>
<g stroke="#486bad" stroke-width=".2" stroke-dasharray="2 .6 .4 .6">{''.join(guides)}</g><g fill="none">{paths}</g>{dimension}
<path d="M18 262h20m-20 -2v4m20 -4v4" stroke="#132e46" stroke-width=".3"/><text x="41" y="263" font-size="3">用紙20 mm検尺 / 模型換算 {20*sc} mm</text>
<text x="17" y="272" font-size="3">太線：可視 / 灰色破線：背後・隠れ線 / {E(reftext)}</text>
<text x="17" y="281" font-size="3">暫定参考模型。施工・安全性、史実、採用・公開を保証しない。分解表現は視認用で支持・運動判定外。</text></svg>''',encoding='utf-8')
 return {'sheet':fn.name,'title':title,'scale':sc,'part_ids':sorted(shapes),'visible_edges':sum(k=='visible' for k,v in geom),'hidden_edges':sum(k=='hidden' for k,v in geom),'projected_width_mm':round(hi-lo,5),'exploded_visual_only':explode,'cut_plane':cut,'cad_sha256':cadhash}
def main():
 a=argparse.ArgumentParser();a.add_argument('cad',type=Path);a.add_argument('attrs',type=Path);a.add_argument('out',type=Path);a.add_argument('--sha',required=True);a.add_argument('--revision',required=True);a.add_argument('--head',required=True);a.add_argument('--tree',required=True);a.add_argument('--previous',type=Path);a=a.parse_args()
 actual=sha(a.cad); assert actual==a.sha,'fixed CAD SHA mismatch'; p=read(a.cad); m=json.loads(a.attrs.read_text()); assert set(p)==set(m),'missing/extra attribute IDs'
 for n,v in m.items():
  assert v['role'] in ROLES and v['use'] and v['evidence']; assert set(v['support_ids'])<=set(p),n
 out=a.out;out.mkdir(exist_ok=True)
 rows=[];groups={r:{} for r in ROLES}
 for n,s in p.items():
  v=m[n]; role=v['role'];groups[role][n]=s;box=b(s);vol=s.Volume/1e9
  rows.append({'part_id':n,'role':role,'use':v['use'],'quantity':1,'x_mm':round(box[3]-box[0],5),'y_mm':round(box[4]-box[1],5),'z_mm':round(box[5]-box[2],5),'bbox_mm':box,'volume_m3':round(vol,10),'weight_example_kg_at_500_kg_m3':None if 'foundation'==role else round(vol*500,6),'material_candidate':v['material_candidate'],'support_ids':v['support_ids'],'connection_status':v['connection_status'],'evidence':v['evidence'],'revision':a.revision,'cad_sha256':actual,'brep_sha256':fingerprint(s)})
 raw={'head':a.head,'tree':a.tree,'cad_sha256':actual,'revision':a.revision,'attrs_sha256':sha(a.attrs),'quantity':len(rows),'model_status':'provisional / design research not for construction','freecad_version':list(A.Version()),'parts':rows}
 if a.previous:
  prev=read(a.previous);raw['revision_comparison']={'prior_cad_sha256':sha(a.previous),'added':sorted(set(p)-set(prev)),'removed':sorted(set(prev)-set(p)),'changed_bbox_or_volume':sorted(n for n in p.keys()&prev.keys() if b(p[n])!=b(prev[n]) or abs(p[n].Volume-prev[n].Volume)>1e-4)}
 (out/'parts.json').write_text(json.dumps(raw,ensure_ascii=False,indent=2),encoding='utf-8');csvout(out/'parts.csv',rows)
 quantities=[{'role':role,'quantity':sum(r['role']==role for r in rows),'volume_m3':round(sum(r['volume_m3'] for r in rows if r['role']==role),9),'estimated_mass_kg_if_500_kg_m3':None if role=='foundation' else round(sum(r['weight_example_kg_at_500_kg_m3'] for r in rows if r['role']==role),5),'note':'CADの参考算例。樹種、含水率、実材重量や耐力は未検証','revision':a.revision,'cad_sha256':actual} for role in ROLES]
 finishes=[{'role':k,'part_class':v,'substrate':'未確認','finish':'未確認','space':'未設定／部位単位','evidence_grade':'参考設計・史料比定なし','revision':a.revision,'cad_sha256':actual} for k,v in ROLES.items()]
 csvout(out/'quantity.csv',quantities);csvout(out/'finishes.csv',finishes)
 plans=[
 ('D01','下階平面図',p,PLAN,(2,1200,-1),False),('D02','上階平面図',p,PLAN,(2,3600,-1),False),
 ('D03','南立面図',p,S,None,False),('D04','北立面図',p,N,None,False),('D05','東立面図',p,EAST,None,False),('D06','西立面図',p,W,None,False),
 ('D07','X-Z断面 A–A′',p,S,(1,0,1),False),('D08','Y-Z断面 B–B′',p,EAST,(0,0,-1),False),
 ('D09','基礎伏図',groups['foundation'],PLAN,None,False),('D10','下階床伏図',groups['floor_lower'],PLAN,None,False),('D11','上階床伏図',groups['floor_upper'],PLAN,None,False),
 ('D12','軸組図',groups['superstructure'],S,None,False),('D13','小屋・屋根伏図',groups['roof'],PLAN,None,False),
 ('D14','梯子・開口部詳細',{**groups['ladder'],**{k:p[k] for k in ('OpeningTieS','OpeningFloor_05_1','Beam_N')}},EAST,None,False),
 ('D15','梯子上受け詳細',{k:p[k] for k in p if k in ('Beam_N','LadderTopBracket') or m[k]['role']=='ladder' and b(p[k])[2]>2800},S,None,False),
 ('D16','分解配置（非工程図）',p,S,None,True)]
 sheets=[]
 for name,title,subset,view,cut,ex in plans:
  sheets.append(svg(out/(name+'.svg'),title,subset,view,a.revision,actual,m,cut,ex));print(name,flush=True)
 (out/'sheets.json').write_text(json.dumps(sheets,ensure_ascii=False,indent=2),encoding='utf-8')
 data=json.dumps({'rows':rows,'sheets':sheets,'roles':ROLES},ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
 (out/'index.html').write_text((Path(__file__).with_name('viewer.html').read_text()).replace('@JSON@',data).replace('@REV@',E(a.revision)).replace('@SHA@',actual).replace('@COUNT@',str(len(rows))),encoding='utf-8')
 (out/'START-DRAWINGS.cmd').write_bytes(b'@echo off\r\nstart "" "%~dp0index.html"\r\n')
if __name__=='__main__':main()
