"""Generate editable model-review line sheets and ledgers from a fixed FreeCAD solid model."""
import argparse,csv,hashlib,json,math,html,itertools
from pathlib import Path
import FreeCAD as A, Part
V=A.Vector
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 d=A.openDocument(str(p)); out={o.Name:o.Shape.copy() for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-4}; A.closeDocument(d.Name); return out
def bb(s):
 b=s.BoundBox;return [round(x,5) for x in (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)]
def role(n):
 for k, terms in [('foundation',('pad','stone','base')),('ladder',('ladder','cradle','keeper','cleat','bracket')),('roof',('roof','rafter','eave','ridge','verge','gable','deck','purlin')),('floor',('floor','joist','girder')),('wall',('wall','window','door')),('frame',())]:
  if not terms or any(x in n.lower() for x in terms):return k
def projected(v, axes):
 a=(v.x,v.y,v.z);return tuple(a[abs(i)-1]*(1 if i>0 else -1) for i in axes)
def clip(s,axis,z):
 p=[-100000]*3; sizes=[200000]*3;sizes[axis]=z+100000
 return s.common(Part.makeBox(*sizes,V(*p)))
def sheet(fn,title,axes,parts,src,rev,scale=25,section=None,explode=False):
 shapes=[]
 for i,(n,s) in enumerate(parts.items()):
  if section is not None:
   ax,z=section
   if bb(s)[ax]>z: continue
   if bb(s)[ax+3]>z:
    s=clip(s,ax,z)
   if s.isNull():continue
   if s.Volume<1e-5:continue
  if explode:
   s=s.copy(); ctr=s.BoundBox.Center;s.translate(V(.35*ctr.x,.35*ctr.y,.35*ctr.z))
  shapes.append((n,s))
 if not shapes:return False
 segs=[]
 for n,s in shapes:
  points=[]
  for e in s.Edges:
   vv=[u.Point for u in e.Vertexes] if len(e.Vertexes)==2 and isinstance(e.Curve,Part.Line) else e.discretize(Number=15)
   p=[projected(v,axes) for v in vv]
   if len(set(p))>1:points.append(p)
  segs.append((n,points))
 coords=[p for _,lines in segs for line in lines for p in line]; x,X=min(p[0] for p in coords),max(p[0] for p in coords); y,Y=min(p[1] for p in coords),max(p[1] for p in coords)
 scale=max(scale,math.ceil(max((X-x)/245,(Y-y)/163)/5)*5)
 def xy(p):return 21+(p[0]-x)/scale,24+(Y-p[1])/scale
 def fmt(p):return ' '.join(f'{q:.4f}' for q in xy(p))
 def tx(x,y,s,size=3):return f'<text x="{x}" y="{y}" font-size="{size}" fill="#1c2e3d">{html.escape(s)}</text>'
 colors=dict(foundation='#6b5562',ladder='#a8511e',roof='#276753',floor='#324f9e',wall='#607181',frame='#28343d')
 w=['<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">','<rect width="297" height="210" fill="white"/><rect x="7" y="7" width="283" height="196" fill="none" stroke="#b0bdc7" stroke-width=".35"/>',tx(12,15,fn.stem+'  '+title,5)]
 for n,lines in segs:
  w.append(f'<g id="{html.escape(n)}" stroke="{colors[role(n)]}" stroke-width=".20" fill="none"><title>{html.escape(n)}</title>')
  w.extend('<polyline points="'+' '.join(fmt(p).replace(' ',',',1) for p in l)+'"/>' for l in lines);w.append('</g>')
 if len(shapes)<=18:
  for i,(n,s) in enumerate(shapes):w.append(tx(193,24+i*4,n,2.8))
 w.extend([tx(12,191,f'1:{scale} / A4 at 100% / mm / FreeCAD global XYZ; X/Y/Z = 1/2/3'),tx(12,195,f'Axes {axes} | projected bounds: {X-x:.1f} × {Y-y:.1f} mm'+(f' | clip axis {section[0]+1} <= {section[1]:.1f}' if section else '')),tx(12,199,f'{rev} | CAD SHA-256 {src[:16]}… | 参考設計・施工不可 / hidden lines included'),'</svg>']);fn.write_text('\n'.join(w));return True
def main():
 ap=argparse.ArgumentParser();ap.add_argument('cad',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--revision',required=True);ap.add_argument('--previous',type=Path);ap.add_argument('--meta',type=Path);args=ap.parse_args()
 out=args.out;out.mkdir(parents=True,exist_ok=True);sh=sha(args.cad);m=read(args.cad); assert m
 meta=json.loads(args.meta.read_text()) if args.meta else {}
 if meta and meta.get('cad_sha256')!=sh:raise ValueError('Engineering metadata must match native CAD SHA-256')
 rows=[dict(part_id=n,role=role(n),quantity=1,bounds_mm=bb(s),volume_mm3=round(s.Volume,5),material_status='未確定',candidate_material='石' if role(n)=='foundation' else '木',assumed_density_kg_m3=2400 if role(n)=='foundation' else 500,connection_status=('CAD接触確認（名目）' if n in meta.get('connections',{}) else '未確認'),connected_to=meta.get('connections',{}).get(n,[]),maintenance='手順・仮支持条件未確定') for n,s in m.items()]
 for a in rows:a['illustrative_mass_kg']=round(a['volume_mm3']*a['assumed_density_kg_m3']/1e9,5)
 cols=list(rows[0]);(out/'parts.json').write_text(json.dumps(dict(cad_sha256=sh,revision=args.revision,unit='mm',parts=rows),ensure_ascii=False,indent=2))
 with (out/'parts.csv').open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=cols);wr.writeheader();wr.writerows(rows)
 groups={r:{n:s for n,s in m.items() if role(n)==r} for r in set(map(role,m))}
 bounds=[(min if i<3 else max)(r["bounds_mm"][i] for r in rows) for i in range(6)]
 zcuts=meta.get('floor_cuts_mm',[1200,3600]); plans=[
 ('01','下階平面図（指定高で下側を投影）',(1,2),m,(2,zcuts[0]),False),
 ('02','上階平面図（指定高で下側を投影）',(1,2),m,(2,zcuts[1]),False),
 ('03','南立面図',(1,3),m,None,False),('04','北立面図',(-1,3),m,None,False),
 ('05','東立面図',(2,3),m,None,False),('06','西立面図',(-2,3),m,None,False),
 ('07','X軸方向切断投影',(1,3),m,(1,0),False),('08','Y軸方向切断投影',(2,3),m,(0,0),False),
 ('09','基礎伏図',(1,2),groups.get('foundation',{}),None,False),
 ('10','床伏図',(1,2),groups.get('floor',{}),None,False),
 ('11','軸組図',(1,3),groups.get('frame',{}),None,False),
 ('12','小屋・屋根伏図',(1,2),groups.get('roof',{}),None,False),
 ('13','梯子・開口周辺の部材投影',(2,3),groups.get('ladder',{}),None,False),
 ('15','上部梯子受け・接合部詳細',(2,3),{n:q for n,q in m.items() if 'Upper' in n and ('Seat' in n or 'Support' in n or 'Bracket' in n) or n=='Beam_N'},None,False),
 ('14','分解配置図（視認用・順序未判定）',(1,3),m,None,True)]
 index=[]
 for id,title,axes,sub,section,explode in plans:
  fn=out/f'D-{id}.svg'
  if sheet(fn,title,axes,sub,sh,args.revision,25,section,explode):index.append([fn.name,title,len(sub)])
 finish=[dict(role=r,substrate='未確認',finish='未確認',material_examples=('石系候補' if r=='foundation' else '木質系候補'),color_texture='図面色は部材分類用',source='史料比定なし',status='参考設計、現地史実未確定') for r in sorted(groups)]
 with (out/'finishes.csv').open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(finish[0]));wr.writeheader();wr.writerows(finish)
 overview=dict(global_bounds_mm=bounds,part_count=len(m),floor_cut_assumptions_mm=zcuts,publication='not approved',envelope_is_not_floor_area=True)
 if args.previous:
  q=read(args.previous)
  def sig(s):return [bb(s),round(s.Volume,5),sha_brep(s)]
  overview['diff']=dict(previous_cad_sha256=sha(args.previous),added=sorted(m.keys()-q.keys()),removed=sorted(q.keys()-m.keys()),changed=sorted(n for n in m.keys()&q.keys() if sig(m[n])!=sig(q[n])),algorithm='bounds + volume + BREP digest; serialization differences can flag changes')
 (out/'overview.json').write_text(json.dumps(overview,ensure_ascii=False,indent=2))
 (out/'index.html').write_text('<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>西櫓 CAD図面票</title><style>body{font:18px system-ui;max-width:44em;margin:2em auto;padding:0 1em}li{margin:.7em}code{overflow-wrap:anywhere}</style><h1>西櫓 CAD図面票</h1><p>参考模型・非施工図。非表示線処理なし。分解図は部材の視認用で組立手順ではありません。</p><p>CAD SHA-256 <code>'+sh+'</code></p><ol>'+''.join(f'<li><a href="{n}">{html.escape(t)}</a></li>' for n,t,_ in index)+'</ol><p><a href="parts.csv">部材台帳</a> · <a href="finishes.csv">仕上表</a> · <a href="overview.json">建築概要と差分</a></p>')
 if meta.get('connections'):
  contacts=meta['connections']
  (out/'load-path.html').write_text('<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>名目支持経路</title><h1>名目支持経路</h1><p>上位部材 → 接触先。正の鉛直接触面の検査結果のみ。力学・地盤実証ではありません。</p><ul>'+''.join('<li>'+html.escape(n)+' → '+html.escape('、'.join(ss))+'</li>' for n,ss in contacts.items())+'</ul><a href="index.html">図面へ戻る</a>')
  f=out/'index.html'; f.write_text(f.read_text()+'<p><a href="load-path.html">荷重経路（CAD上の名目支持）</a></p>')
 (out/'index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2))
def sha_brep(s):return hashlib.sha256(s.exportBrepToString().encode()).hexdigest()
if __name__=='__main__':
 main()
