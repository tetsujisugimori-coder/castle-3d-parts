"""Bridge ABC v2, actual editable FreeCAD solids. Digital envelopes only, no building/loads capacity."""
import argparse,csv,itertools,json,math,sys
from pathlib import Path
if sys.platform.startswith('linux'): sys.path.insert(0,'/usr/lib/freecad/lib')
import FreeCAD as App, Part
CASES={'A':(7600,1200,[0,1],False),'B':(19630,1450,[0,.5,1],False),'C':(18130,1550,[0,.5,1],True)}
EPS=1e-6
def make(k, out):
 L,W,axis,approach=CASES[k]; doc=App.newDocument('Bridge_'+k)
 sheet=doc.addObject("Spreadsheet::Sheet","Parameters"); sheet.Label='編集表 | mm'
 defaults={'Span':L,'DeckWidth':W,'DeckThk':32,'GirderDepth':80,'GirderWidth':W*.10,'CrossWidth':250,'CrossThk':40,'SideGap':3,'StopHeight':42,'StopWidth':38,'FootThk':50,'PanelCount':round(L/340)}
 for j,r in enumerate(axis):
  foot=180 if j in (0,len(axis)-1) else 330
  for t in range(2):defaults[f'Leg_{j}_{t}']=foot
 for i,(tag,val) in enumerate(defaults.items(),1):
  sheet.set('A'+str(i),tag); sheet.set('B'+str(i),str(val)+' mm' if tag!='PanelCount' else str(val))
  sheet.setAlias('B'+str(i),tag)
 sheet.set('A30','Reference model; no site construction or capacity.')
 ob={}; outrows={}
 def val(x):return x.replace('@','Parameters.') if isinstance(x,str) else x
 def box(id,role,xyz,sz,support=()):
  o=doc.addObject('Part::Box',id); o.Label=id+' | '+role
  for key,x in zip(('Placement.Base.x','Placement.Base.y','Placement.Base.z','Length','Width','Height'),[*xyz,*sz]):
   if isinstance(x,str): o.setExpression(key,val(x))
   elif key.startswith('Placement'): setattr_dummy(o,key,x)
   else: setattr(o,key,x)
  o.addProperty('App::PropertyString','Role','Research');o.Role=role
  o.addProperty('App::PropertyStringList','SupportIDs','Research');o.SupportIDs=list(support)
  ob[id]=o
 def setattr_dummy(o,key,x):
  p=o.Placement; v=p.Base;setattr(v,key[-1],x); p.Base=v;o.Placement=p
 foot_ids=[]; heads=[]
 ZG='-@DeckThk-@GirderDepth'; ZC=ZG+'-@CrossThk'
 for j,r in enumerate(axis):
  x='0 mm' if r==0 else '@Span-@CrossWidth' if r==1 else str(r)+'*@Span-@CrossWidth/2'
  h=f'X{j}'; heads.append(h); legs=[]
  for t,dy in enumerate((-.28,.28)):
   y=f'{dy}*@DeckWidth'; le=f'Leg_{j}_{t}'; z=ZC+'-@'+le; F=f'F{j}{t}';foot_z=z+'-@FootThk'
   pad=[]
   if approach and r in (0,1):
    base=f'E{j}{t}'; pad=[base];foot_ids.append(base)
    box(base,'approach bearing block',(f'({x})-100 mm',f'({y})-170 mm',foot_z+'-110 mm'),('@CrossWidth+200 mm',340,110))
   else:foot_ids.append(F)
   box(F,'foot',(x,f'({y})-120 mm',foot_z),('@CrossWidth',240,'@FootThk'),pad)
   p=f'P{j}{t}';legs.append(p)
   box(p,'post',(f'({x})+15 mm',f'({y})-70 mm',z),('@CrossWidth-30 mm',140,'@'+le),[F])
  box(h,'crosshead',(x,'-@DeckWidth/2',ZC),('@CrossWidth','@DeckWidth','@CrossThk'),legs)
  # paired simple guards at end bearings; nominally separated by SideGap; not real connections.
  if r in (0,1):
   for t,dy in enumerate((-.28,.28)):
    y=f'{dy}*@DeckWidth'
    for side in (-1,1):
     edge=f'({y})-@GirderWidth/2-@SideGap-@StopWidth' if side==-1 else f'({y})+@GirderWidth/2+@SideGap'
     box(f'K{j}{t}{"L" if side==-1 else "R"}','lateral stop',(x,edge,ZG),('@CrossWidth','@StopWidth','@StopHeight'),[h])
 for t,dy in enumerate((-.28,.28)):
  box(f'G{t}','girder',(0,f'{dy}*@DeckWidth-@GirderWidth/2',ZG),('@Span','@GirderWidth','@GirderDepth'),heads)
 n=defaults['PanelCount']; sheet.set('A31','PanelCount is generated from the type and topology-fixed; do not change.')
 nc=str(n)
 for i in range(n):
  box(f'D{i:02d}','deck plank',(f'{i}*@Span/{nc}','-@DeckWidth/2','-@DeckThk'),(f'@Span/{nc}','@DeckWidth','@DeckThk'),['G0','G1'])
 def assess():
  doc.recompute()
  assert all(not o.Shape.isNull() and o.Shape.isValid() for o in ob.values())
  def b(o):return o.Shape.BoundBox
  def overlap(a,c,key):return min(getattr(a,key+'Max'),getattr(c,key+'Max'))-max(getattr(a,key+'Min'),getattr(c,key+'Min'))
  hits=[]; contact=[]
  for a,c in itertools.combinations(ob.values(),2):
   u,v=b(a),b(c)
   if all(overlap(u,v,k)>EPS for k in 'XYZ'):
    volume=a.Shape.common(c.Shape).Volume
    if volume>1e-4:hits.append([a.Name,c.Name,round(volume,6)])
  for a in ob.values():
   u=b(a)
   for i in a.SupportIDs:
    v=b(ob[i])
    contact.append([a.Name,i,max(0,overlap(u,v,'X'))*max(0,overlap(u,v,'Y')) if abs(u.ZMin-v.ZMax)<EPS else 0])
  return hits,contact
 def side_trial(displacement,stops=True):
  g=ob['G0']; s=g.Shape.copy(); s.translate(App.Vector(0,displacement,0))
  return sum(s.common(o.Shape).Volume for o in ob.values() if stops and o.Role=='lateral stop' and o.Name[2]=='0')
 hits,cs=assess();assert not hits and all(r[2]>0 for r in cs),(hits,cs)
 delta=defaults['SideGap']
 assert side_trial(delta-.1)<EPS and side_trial(delta+.1)>0 and side_trial(-delta+.1)<EPS and side_trial(-delta-.1)>0 and side_trial(delta+.1,False)<EPS
 def pose(id,z):
  o=ob[id]; saved=val('-@DeckThk')
  o.setExpression('Placement.Base.z',val('-@DeckThk')+f'{z:+} mm')
  rr=assess();o.setExpression('Placement.Base.z',saved);assess()
  return rr
 assert sum(c[2]==0 for c in pose('D00',1)[1])==2
 assert len(pose('D00',-1)[0])==2
 assert assess()==(hits,cs)
 # Re-read parameter alias positions via sample edits, then restore exact published values.
 for tag,delta in [('Span',400),('DeckWidth',100),('Leg_0_0',30),('SideGap',1)]:
  row=list(defaults).index(tag)+1; prop='B'+str(row)
  sheet.set(prop,str(defaults[tag]+delta)+' mm')
  hh,cc=assess();assert not hh and all(a>0 for _,_,a in cc),tag
  if tag=='Span':assert abs(ob['G0'].Shape.BoundBox.XMax-L-delta)<EPS
  if tag=='DeckWidth':assert abs(ob['D00'].Shape.BoundBox.YLength-W-delta)<EPS
  if tag=='Leg_0_0':assert abs(ob['P00'].Shape.BoundBox.ZLength-defaults[tag]-delta)<EPS
  if tag=='SideGap':assert side_trial(defaults[tag]+.1)<EPS and side_trial(defaults[tag]+delta+.1)>0
  sheet.set(prop,str(defaults[tag])+' mm');assess()
 for id,o in ob.items():
  b=o.Shape.BoundBox
  outrows[id]={'id':id,'role':o.Role,'low_mm':[b.XMin,b.YMin,b.ZMin],'high_mm':[b.XMax,b.YMax,b.ZMax],'supports':list(o.SupportIDs),'volume_mm3':o.Shape.Volume}
 decks=[outrows[f'D{i:02d}'] for i in range(n)]
 assert abs(decks[0]['low_mm'][0])<EPS and abs(decks[-1]['high_mm'][0]-L)<EPS
 assert all(abs(a['high_mm'][0]-b['low_mm'][0])<EPS and abs(a['high_mm'][2]-b['high_mm'][2])<EPS for a,b in zip(decks,decks[1:]))
 fout=out/f'Bridge-{k}.FCStd';doc.recompute();doc.saveAs(str(fout));Part.export(list(ob.values()),str(out/f'Bridge-{k}.step'))
 nobj=len(ob); App.closeDocument(doc.Name)
 d2=App.openDocument(str(fout)); assert sum(x.TypeId=='Part::Box' for x in d2.Objects)==nobj and all(x.Shape.isValid() for x in d2.Objects if x.TypeId=='Part::Box');App.closeDocument(d2.Name)
 step=Part.read(str(out/f'Bridge-{k}.step'))
 assert len(step.Solids)==nobj and abs(step.Volume-sum(r['volume_mm3'] for r in outrows.values()))<10
 ledger=statically_determinate(L,W,axis)
 return dict(length_mm=L,width_mm=W,parts=list(outrows.values()),contact_areas_mm2=cs,base_ids=foot_ids,
             pairs=nobj*(nobj-1)//2,interferences=hits,screen_only=ledger,
             checks=['positive designed normal contacts','plank lift vs penetration','spreadsheet span/width/post/stop offsets','opposed stop collision both senses and removal','FCStd and STEP readback'])
def statically_determinate(L,W,station_frac):
 """Local 1kN digital tests on two adjacent nominal bearings, pinned-span ledger; no stiffness."""
 stations=[125 if f==0 else L-125 if f==1 else L*f for f in station_frac]
 def carry(x,y):
  j=next((j for j in range(len(stations)-1) if stations[j]-EPS<=x<=stations[j+1]+EPS),None)
  if j is None or abs(y)>.28*W:return None
  a,b=stations[j:j+2]; tx=(x-a)/(b-a);ty=(y+.28*W)/(.56*W)
  r=[(p,q,rx*ry) for p,rx in [(a,1-tx),(b,tx)] for q,ry in [(-.28*W,1-ty),(.28*W,ty)]]
  assert min(k[2] for k in r)>=-EPS
  assert abs(sum(z for _,_,z in r)-1)<EPS and abs(sum(p*z for p,_,z in r)-x)<EPS and abs(sum(q*z for _,q,z in r)-y)<EPS
  return r
 out=[{'point_mm':[x,y], 'reaction_x_y_mm_force_kN':carry(x,y)} for x in [L*.3,L*.55,L*.7] for y in [-W*.2,0,W*.2]]
 assert all(o['reaction_x_y_mm_force_kN'] for o in out) and carry(-5,0) is None and carry(L/2,.30*W) is None
 return {'scope':'nonnegative vertical reactions; two neighboring assumed pinned bearing lines; not member strength, sliding, pullout, dynamic behavior, longitudinal restraint or site approval.', 'cases':out,'out_of_support_controls_rejected':2}
def cli():
 a=argparse.ArgumentParser();a.add_argument('output',type=Path);p=a.parse_args();p.output.mkdir(parents=True,exist_ok=True)
 data={k:make(k,p.output) for k in CASES}
 (p.output/'bridge-cad.json').write_text(json.dumps(data,indent=2),encoding='utf8')
 with (p.output/'parts.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['type','id','role','xmin_mm','ymin_mm','zmin_mm','xmax_mm','ymax_mm','zmax_mm','supports'])
  for typ,dat in data.items():
   for d in dat['parts']:w.writerow([typ,d['id'],d['role'],*d['low_mm'],*d['high_mm'],' '.join(d['supports'])])
if __name__=='__main__':cli()
