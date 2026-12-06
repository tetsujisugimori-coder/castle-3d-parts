"""Additional finite FreeCAD checks: geometric release, not rigging or a work procedure."""
from pathlib import Path
from FreeCAD import Vector as V
import FreeCAD as A, Part, sys, math, json, itertools
P=Path(sys.argv[1])
def load(w):
 d=A.openDocument(str((P/(str(w)+'-assembly.FCStd')).resolve()))
 s={o.Label:o.Shape.copy() for o in d.Objects};A.closeDocument(d.Name);return s
def bb(s):
 b=s.BoundBox;return (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)
def hit(a,b):
 x,y=bb(a),bb(b)
 return a.common(b).Volume if all(min(x[i+3],y[i+3])-max(x[i],y[i])>1e-6 for i in range(3)) else 0.
def move(s,y=0,z=0):
 t=s.copy();t.translate(V(0,y,z));return t
def motion(k,s):return k.startswith(s+'-') and (k.split('-')[1][:1] in ('B','R') or k.endswith(('pin-0','upper-pivot','upper-stop','upper-lock-pin')))
def test(a,b):
 return [[k,j,round(v,6)] for k,p in a.items() for j,q in b.items() if (v:=hit(p,q))>.001]
result={}
for w,h in [(4200,1800),(4600,2000)]:
 S=load(w); rec={}
 for side in ['L','R']:
  removed=set(); phases={}
  for n,y,z in [('guide-peg-1',0,56),('guide-peg-2',0,56),('upper-front',-105,0),('upper-lock-pin',-80,0),('upper-stop',0,-20)]:
   k=side+'-'+n; failures=[]
   for j in range(21):
    t=move(S[k],y*j/20,z*j/20)
    failures.extend([[j,*f] for f in test({k:t},{q:v for q,v in S.items() if q!=k and q not in removed})])
   phases[n]={'samples':21,'intersections':failures[:30],'count':len(failures)}
   removed.add(k)
  fs={k:v for k,v in S.items() if k not in removed and not motion(k,side)}
  door={k:v for k,v in S.items() if k not in removed and motion(k,side)}
  remove=[]
  states=[(0,z) for z in range(0,56)]+[(y,55) for y in range(-5,-311,-5)]
  for y,z in states:
   remove.extend([[y,z,*f] for f in test({k:move(v,y,z) for k,v in door.items()},fs)])
  phases['rigid_leaf_only']={'samples':len(states),'count':len(remove),'intersections':remove[:30],'temporary_handling_device_modeled':False}
  rec[side]=phases
 samples=[];faults=[]
 for aa,ab in [(0,0),(0,90),(90,0),(90,90),(20,65),(64,25),(44,70),(80,40)]:
  ma={};mb={}
  for k,s in S.items():
   for side,axis,a,ds,f in [('L',-h,aa,1,ma),('R',h,ab,-1,mb)]:
    if motion(k,side):
     sh=s.copy();sh.rotate(V(axis,200,0),V(0,0,1),a*ds);f[k]=sh
  fs={k:v for k,v in S.items() if k not in ma and k not in mb}
  raw=test(ma,mb)+test(ma,fs)+test(mb,fs);faults.extend([[aa,ab,*f] for f in raw]);samples.append([aa,ab,len(raw)])
 result[str(w)]={'release':rec,'selected_nominal_both_leaf_angles':samples,'collisions':faults}
(P/'service-checks.json').write_text(json.dumps(result,indent=2)+'\n')
