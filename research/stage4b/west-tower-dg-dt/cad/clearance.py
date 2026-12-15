"""CAD nearest-distance screen for D5R, not physical freedom of movement."""
import FreeCAD as A,Part
import math,json,sys
from pathlib import Path
P=Path(sys.argv[1])
r=json.loads((P/'D5R-trace.json').read_text())
d=A.openDocument(str(P/'WestTower-B-D5R.FCStd'))
V=A.Vector
def bb(s):
 b=s.BoundBox
 return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
C={o.Name:(o.Shape,bb(o.Shape)) for o in d.Objects if hasattr(o,'Shape') and o.Shape.Volume>1e-6 and not o.Name.startswith(('DG_Tread','DG_Stringer','DG_Step')) and o.Name!='DG_Landing'}
def dist(a,b):return math.sqrt(sum(max(0,a[i]-b[i+3],b[i]-a[i+3])**2 for i in range(3)))
rows=[]
path=r['routeMm']
for h,w,d in [(1500,380,260),(1700,440,300),(1850,500,330)]:
 minima={};allmin=math.inf; where=None
 for i,(p,q) in enumerate(zip(path,path[1:])):
  N=math.ceil(math.dist(p,q)/12)
  for j in range(N+1):
   x,y,z=[p[k]+(q[k]-p[k])*j/N for k in range(3)]
   e=Part.makeBox(w,d,h,V(x-w/2,y-d/2,z+1)); a=bb(e)
   best=math.inf
   for k,n in sorted((dist(a,b),n) for n,(s,b) in C.items()):
    if k>best:break
    dd=e.distToShape(C[n][0])[0]
    if dd<best:best=dd;nearest=n
   row=minima.setdefault(i,dict(segment=i,gapMm=best,part=nearest,x=x,y=y,z=z))
   if best<row['gapMm']:row.update(gapMm=best,part=nearest,x=x,y=y,z=z)
   if best<allmin:allmin=best;where=dict(segment=i,mm=[x,y,z],part=nearest)
 rows.append(dict(heightMm=h,minGapMm=allmin,at=where,perSegment=list(minima.values())))
(P/'D5R-clearances.json').write_text(json.dumps(dict(method='sampled FreeCAD OCC distToShape, rigid envelope <=12mm. Zero proximity alone cannot distinguish positive intersection from surface contact; geometries excluded from this screen are treads, stringers, and landing slab (legs included). Body cannot stand for continuous/discrete motion safety.',models=rows),indent=2))
print([(x['heightMm'],x['minGapMm'],x['at']['part']) for x in rows])

