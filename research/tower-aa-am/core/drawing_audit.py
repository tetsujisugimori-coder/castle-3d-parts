import csv,collections,hashlib,sys,json,subprocess,os
from pathlib import Path
from xml.etree import ElementTree as ET
sys.path.insert(0,'/usr/lib/freecad/lib')
import FreeCAD as A
base=Path('/tmp/tower-next')
CAND=[(base/'drawings/baseline/CAD/tower-full.FCStd',base/'drawings/out'),(base/'core/out/tower-full.FCStd',base/'drawings/candidate')]
res=[]
for fc,dr in CAND:
 d=A.openDocument(str(fc));sha=hashlib.sha256(fc.read_bytes()).hexdigest()
 cad={o.Name:o.Shape for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-5}
 rows=list(csv.DictReader((dr/'parts.csv').open(encoding='utf-8-sig')))
 assert len(rows)==len(cad)==len({r['part_id'] for r in rows})
 vol=collections.defaultdict(float);qty=collections.Counter()
 for r in rows:
  id=r['part_id'];t=cad[id];b=t.BoundBox;role=r['role']
  assert r['cad_sha256']==sha and abs(float(r['volume_m3'])-t.Volume/1e9)<6e-10
  assert all(abs(float(r[k.lower()+'_mm'])-getattr(b,k+'Length'))<1e-4 for k in 'XYZ')
  assert all(abs(s-f)<1e-4 for s,f in zip(json.loads(r['bbox_mm']),[getattr(b,j+k) for k in ('Min','Max') for j in 'XYZ']))
  qty[role]+=1;vol[role]+=t.Volume/1e9
 q=list(csv.DictReader((dr/'quantity.csv').open(encoding='utf-8-sig')))
 assert all((r['cad_sha256']==sha and int(r['quantity'])==qty[r['role']] and abs(float(r['volume_m3'])-vol[r['role']])<1e-8) for r in q)
 s=sorted(dr.glob('D*.svg'));assert len(s)==18
 for p in s:
  ET.parse(p)
 r={'cad_sha256':sha,'parts':len(rows),'sheets_xml_valid':len(s),'quantity_groups':len(q),'pdfs':[]}
 for p in dr.glob('*.pdf'):
  info=subprocess.check_output(['pdfinfo',str(p)],text=True)
  r['pdfs'].append([p.name,next(x for x in info.splitlines() if x.startswith('Pages:')),next(x for x in info.splitlines() if x.startswith('Page size:'))])
 res.append(r);A.closeDocument(d.Name)
print(json.dumps(res,indent=2))
