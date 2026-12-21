"""Fresh native-object reopen: vertical removal sweep and inverse nominal reassembly.
Nominal axial box solids and geometry only, not construction or access validation.
"""
import json,sys
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad/lib') if sys.platform=='linux' else None
import FreeCAD as App,Part
root=Path(__file__).resolve().parent
result={}
data=json.loads((root/'assessment.json').read_text())
for k,r in data.items():
 d=App.openDocument(str(root/'cad'/(k+'.FCStd')))
 objs={obj.Name:obj for obj in d.Objects}; live=set(objs); parts=r['parts']; checks=0
 def body(o):
  b=o.Shape.BoundBox
  return [b.XMin,b.YMin,b.ZMin,b.XLength,b.YLength,b.ZLength]
 nominal={n:body(o) for n,o in objs.items()}
 def overlaps(a,b):
  return all(min(a[c]+a[c+3],b[c]+b[c+3])-max(a[c],b[c])>1e-7 for c in range(3))
 travel=3000
 order=[s['id'] for s in reversed(parts)]
 for n in order:
  swept=nominal[n].copy();swept[5]+=travel;live.remove(n)
  assert not any(overlaps(swept,nominal[p]) for p in live),(k,n)
  checks+=len(live)
 for n in reversed(order):
  swept=nominal[n].copy();swept[5]+=travel
  assert not any(overlaps(swept,nominal[p]) for p in live),(k,n)
  checks+=len(live);live.add(n)
 assert live==set(nominal) and {n:body(o) for n,o in objs.items()}==nominal
 # Separate bad order: Attempt to move seated girder up before removing decking.
 obstruction=nominal['G0'].copy();obstruction[5]+=travel
 assert overlaps(obstruction,nominal['D00'])
 result[k]=dict(order=order,sweptPairComparisons=checks,negativeUnderDeckGirder='detected',scope='Digital swept-envelope for open, unfastened boxes only; not worker access or field construction sequence')
 App.closeDocument(d.Name)
(root/'reassembly.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print({k:v['sweptPairComparisons'] for k,v in result.items()})
