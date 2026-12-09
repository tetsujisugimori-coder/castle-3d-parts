"""FreeCAD model-only reference; no strength or field-design claim."""
import json, math,itertools,sys
from pathlib import Path
import FreeCAD as A,Part
V=A.Vector
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
E=1e-5
def box(x,y,z,l,w,h):return Part.makeBox(l,w,h,V(x,y,z))
def read(p):
 d=A.openDocument(str(p)); m={o.Name:o.Shape.copy() for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>E};A.closeDocument(d.Name);return m
def bb(q):
 b=q.BoundBox;return (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)
def moved(s,x=0,y=0,z=0):t=s.copy();t.translate(V(x,y,z));return t
def near(a,b,eps=E):return all(max(a[i],b[i])<=min(a[i+3],b[i+3])+eps for i in range(3))
def vol(a,b):return a.common(b).Volume if near(bb(a),bb(b),-E) else 0.
def contacts(a,b,zdir=None):
 if not near(bb(a),bb(b)):return 0.
 u=0.
 for f,g in itertools.product(a.Faces,b.Faces):
  if not near(bb(f),bb(g)):continue
  p,q=f.normalAt(0,0),g.normalAt(0,0)
  if p.dot(q)<-.9999 and (zdir is None or p.z*zdir>1e-4):u+=f.common(g).Area
 return u
def sig(q):
 c=tuple(sum(getattr(s.CenterOfMass,k)*s.Volume for s in q.Solids)/q.Volume for k in ("x","y","z"));return bb(q)+(q.Volume,)+c
def outcad(stem,items):
 d=A.newDocument('TowerReference'); features=[]
 for name,q in items.items():
  o=d.addObject('Part::Feature',name);o.Label=name;o.Shape=q;features.append(o)
 d.recompute(); d.saveAs(str(out/(stem+'.FCStd'))); Part.export(features,str(out/(stem+'.step')))
 A.closeDocument(d.Name)
 copy=read(out/(stem+'.FCStd')); assert list(copy)==list(items);
 for n,q in items.items():
  a,b=sig(q),sig(copy[n]); assert all(abs(x-y)<max(.005,abs(y)*1e-8) for x,y in zip(a,b)),(n,a,b)
 q=Part.read(str(out/(stem+'.step'))); wanted=sorted((sig(s) for t in items.values() for s in t.Solids), key=lambda x:tuple(round(i,4) for i in x));got=sorted((sig(s) for s in q.Solids),key=lambda x:tuple(round(i,4) for i in x))
 assert len(wanted)==len(got)
 assert all(all(abs(a-b)<max(.005,abs(b)*1e-8) for a,b in zip(i,j)) for i,j in zip(wanted,got))
def role(n):
 if n.startswith('W23'): return 'new-stone' if 'Stone' in n else 'new-wood'
 return ('new-stone' if n.startswith('W21Pad') or 'Stone' in n or 'Base' in n else 'new-wood' if n.startswith('W21') or 'Cradle' in n else 'ladder' if n.startswith('Ladder') else 'wall' if n.startswith('Wall') else 'sill' if 'Sill' in n or n in ('SeatE','SeatW') else 'roof' if any(x in n for x in ['Roof','Rafter','Deck','Verge','Cover','Eave','Ridge','Gable']) else 'floor' if 'Floor' in n else 'frame')
def mesh(stem,items):
 data=[]
 for n,q in items.items():
  v,t=q.tessellate(.12);data.append(dict(name=n,role=role(n),vertices=[[w.x/1000,w.y/1000,w.z/1000] for w in v],faces=t,bounds_mm=bb(q)))
 (out/(stem+'.mesh.json')).write_text(json.dumps(data))
