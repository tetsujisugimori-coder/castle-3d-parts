'''FreeCAD 1.0; compare digital reference mockups only. No site construction specifications.'''
import json,sys,itertools,csv
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad/lib') if sys.platform=='linux' else None
import FreeCAD as App,Part
ROOT=Path(__file__).resolve().parent
CAD=ROOT/'cad'; CAD.mkdir(exist_ok=True)
TYPES={'A':(7600,1200,False,False),'B':(19630,1450,True,False),'C':(18130,1550,True,True)}
SCENE={}
for v,(L,W,mid,earth) in TYPES.items():
 doc=App.newDocument('Bridge_'+v); items={}; expected=[]
 def box(id,role,x,y,z,a,b,c,support=()):
  o=doc.addObject('Part::Box',id); o.Label=id+' | '+role
  o.Length=a;o.Width=b;o.Height=c;o.Placement.Base=App.Vector(x,y,z)
  o.addProperty('App::PropertyStringList','SupportIDs','Reference');o.SupportIDs=list(support)
  items[id]=(o,dict(id=id,role=role,origin=[x,y,z],size=[a,b,c],support=list(support)))
  expected.extend((id,s) for s in support)
 stations=[0]+([L/2-125] if mid else [])+[L-250]; lateral=[W*.16,W*.70]; girder=[W*.18,W*.72]; bearing=[]
 for j,x in enumerate(stations):
  transverse='X%02d'%j; pier=[]
  for k,y in enumerate(lateral):
   s='S%02d%d'%(j,k); p='P%02d%d'%(j,k); pier.append(p)
   z=-310 if j==1 and mid else -170
   if earth and j in (0,len(stations)-1):
    e='E%02d%d'%(j,k); box(e,'approach block',x-100,y-120, -380,450,440,110); base=[e]; z=-220
   else: base=[]
   box(s,'bearing foot',x,y-20,z-50,250,W*.18,50,base)
   box(p,'pier or bearing seat',x+15,y,z,220,W*.14,-110-z,[s])
  box(transverse,'crosshead',x,0,-110,250,W,40,pier); bearing.append(transverse)
 for k,y in enumerate(girder):box('G%d'%k,'girder',0,y,-70,L,W*.1,70,bearing)
 # Floor modules use gap-free nominal edge adjacency; no on-site deck specification.
 count=round(L/340); pace=L/count
 for i in range(count): box('D%02d'%i,'deck panel',i*pace,0,0,pace,W,32,['G0','G1'])
 doc.recompute()
 def validate():
  volumes=[]; supports=[]
  for (ia,(a,_)),(ib,(b,_)) in itertools.combinations(items.items(),2):
   av,bv=a.Shape.BoundBox,b.Shape.BoundBox
   if all(min(getattr(av,k+'Max'),getattr(bv,k+'Max'))-max(getattr(av,k+'Min'),getattr(bv,k+'Min'))>1e-7 for k in 'XYZ'):
    volumes.append([ia,ib,a.Shape.common(b.Shape).Volume])
  for child,up in expected:
   a=items[child][0].Shape.BoundBox;b=items[up][0].Shape.BoundBox
   area=max(0,min(a.XMax,b.XMax)-max(a.XMin,b.XMin))*max(0,min(a.YMax,b.YMax)-max(a.YMin,b.YMin)) if abs(a.ZMin-b.ZMax)<1e-6 else 0
   supports.append([child,up,round(area,4)])
  return volumes,supports
 collisions,contacts=validate(); assert not collisions and all(a>0 for _,_,a in contacts),(v,collisions,contacts)
 floor=[items['D%02d'%i][0].Shape.BoundBox for i in range(count)]
 assert abs(floor[0].XMin)<1e-6 and abs(floor[-1].XMax-L)<1e-6 and all(abs(a.XMax-b.XMin)<1e-6 and abs(a.ZMax-b.ZMax)<1e-6 for a,b in zip(floor,floor[1:]))
 o=items['D00'][0]; initial=o.Placement.Base
 o.Placement.Base=initial+App.Vector(0,0,1);doc.recompute();assert sum(c[2]==0 for c in validate()[1])==2
 o.Placement.Base=initial-App.Vector(0,0,1);doc.recompute();assert len(validate()[0])==2
 o.Placement.Base=initial;doc.recompute();assert validate()==(collisions,contacts)
 leaf=[key for key,(_,m) in items.items() if not m['support']]
 chains={}
 for i in reversed(list(items)): chains[i]=[]
 for i,(_,m) in items.items():chains[i]=[i] if i in leaf else sorted(set().union(*(set(chains[j]) for j in m['support'])))
 assert all(chains['D%02d'%i] for i in range(count))
 # Vertical-only, constant-per-bearing equal share is a load ledger illustration, not analysis of stiffness or safety.
 data=dict(length=L,width=W,parts=[m for _,m in items.values()],all_pairs=len(items)*(len(items)-1)//2,contacts=contacts,interferences=collisions,base_ids=leaf,deck_panels=count,nominal_deck_gap_mm=0,checks=['deck continuity','two lifted contacts rejected','two penetrations detected','CAD pose reset restores contacts'],illustrative_1kN_equal_share_per_base=round(1/len(leaf),4))
 SCENE[v]=data
 d=CAD/(v+'.FCStd');doc.saveAs(str(d));Part.export([o for o,_ in items.values()],str(CAD/(v+'.step')))
 App.closeDocument(doc.Name); reopened=App.openDocument(str(d)); assert len(reopened.Objects)==len(items) and all(x.Shape.isValid() for x in reopened.Objects);App.closeDocument(reopened.Name)
(ROOT/'assessment.json').write_text(json.dumps(SCENE,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'scene.js').write_text('window.BRIDGES='+json.dumps(SCENE,ensure_ascii=False)+';\n',encoding='utf-8')
with (ROOT/'parts.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['type','id','role','x_mm','y_mm','z_mm','dx_mm','dy_mm','dz_mm','supported_by']);w.writerows([v,m['id'],m['role'],*m['origin'],*m['size'],' '.join(m['support'])] for v,d in SCENE.items() for m in d['parts'])
