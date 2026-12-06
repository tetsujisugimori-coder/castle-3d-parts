"""Independent mutation inputs for revision 5. CAD solids, nominal and bounded translations."""
from pathlib import Path
import FreeCAD as A, Part, math, sys, json
from FreeCAD import Vector as V
root=Path(sys.argv[1])
def move(s,xyz):
 v=s.copy();v.translate(V(*xyz));return v
def area(a,b,z):
 def planar(x):return [q for q in x.Faces if abs(q.BoundBox.ZMin-z)<1e-6 and abs(q.BoundBox.ZMax-z)<1e-6]
 return sum(t.common(u).Area for t in planar(a) for u in planar(b))
def coll(a,b):return a.common(b).Volume
req=['seat','plinth','lower-keeper','keeper-peg','upper-front','upper-back','guide-peg-1','guide-peg-2','upper-stop','upper-lock-pin','upper-pivot','pin-0','bearing-0']
def diagnose(g):
 miss=[x for x in req if x not in g]
 if miss:return 'missing:'+miss[0]
 if area(g['seat'],g['pin-0'],400)<1950:return 'pin-seat-lost'
 # Exactly derived nominal fully supporting seat at lower pin: up/down orientation matters.
 if area(g['seat'],g['plinth'],380)<5599:return 'seat-reversed-or-unseated'
 if coll(g['pin-0'],g['bearing-0'])>.001:return 'axis-binding'
 if sum(coll(g['upper-pivot'],g[q]) for q in ['upper-front','upper-back'])>.001:return 'upper-binding'
 if not coll(move(g['seat'],(0,-1,0)),g['lower-keeper'])>1:return 'keeper-not-capturing'
 if not coll(move(g['upper-stop'],(0,0,-1)),g['upper-lock-pin'])>1:return 'stop-pin-not-capturing'
 if any(sum(coll(move(g[k],(0,0,-1)),g[q]) for q in ['upper-front','upper-back'])<1 for k in ['guide-peg-1','guide-peg-2']):return 'guide-head-not-capturing'
 return 'ok'
res={}
for width,h in [(4200,1800),(4600,2000)]:
 d=A.openDocument(str((root/(str(width)+'-assembly.FCStd')).resolve()))
 for sd in 'LR':
  x=-h if sd=='L' else h
  g={o.Label[2:]:o.Shape.copy() for o in d.Objects if o.Label.startswith(sd+'-')}
  states={'nominal':(g,'ok')}
  for k in ['seat','lower-keeper','keeper-peg','upper-stop','upper-lock-pin','guide-peg-1']:
   states['remove-'+k]=({a:b for a,b in g.items() if a!=k},'missing:'+k)
  for label,k,xyz,e in [('floating','seat',(0,0,-1),'pin-seat-lost'),('offaxis','bearing-0',(4,0,0),'axis-binding'),('overdrop','upper-pivot',(0,0,-14.1),'upper-binding')]:
   states[label]=({**g,k:move(g[k],xyz)},e)
  seat=g['seat'].copy();seat.rotate(V(x,200,390),V(0,1,0),180)
  states['inverted']=({**g,'seat':seat},'seat-reversed-or-unseated')
  key=str(width)+sd;res[key]={k:diagnose(v) for k,(v,_) in states.items()}
  assert all(res[key][k]==e for k,(_,e) in states.items()),(key,res[key])
 A.closeDocument(d.Name)
(root/'fault-checks.json').write_text(json.dumps(res,indent=2)+'\n')
