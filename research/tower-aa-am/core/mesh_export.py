"""Turn the fixed CAD solid faces into non-manufacturing review meshes."""
import json,sys,hashlib,collections
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad/lib')
import FreeCAD as A, Part
def extract(file,what):
 p=Path(file); d=A.openDocument(str(p)); rows=[]
 for o in d.Objects:
  s=getattr(o,'Shape',None)
  if s is None or s.isNull() or s.Volume<1e-7:continue
  raw=str(o.Label)
  n=raw.split(' | ')[0]
  if what=='detail' and not any(k in n.lower() for k in ('w24','receiver','laddertop','seat','beam_n','joist_c','lock','stop','keeper')):continue
  if what=='section' and ((n.startswith('Wall') and ('_S' in n or '_E' in n)) or n in ['Deck_E','CoverBoards_E','RoofCap']):continue
  v,f=s.tessellate(1.1)
  b=s.BoundBox
  rows.append(dict(n=n,bb=[b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax],v=[[round(q.x,3),round(q.y,3),round(q.z,3)] for q in v],f=f))
 A.closeDocument(d.Name)
 return dict(file=p.name,mode=what,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),rows=rows)
captures={}
for spec in sys.argv[2:]:
 key,mode,path=spec.split('=',2);captures[key]=extract(path,mode)
Path(sys.argv[1]).write_text(json.dumps(captures,ensure_ascii=False,separators=(',',':')),encoding='utf8')
