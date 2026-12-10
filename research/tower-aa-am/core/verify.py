"""Separate verifier: read FCStd solids, pinned attributes and generated PDF/SVG/CSV/JSON."""
import argparse,csv,hashlib,json,math,subprocess,re
import xml.etree.ElementTree as ET
from pathlib import Path
import FreeCAD as A
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csvrows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def audit(cad,attrs,out,expected_sha,expected_attrs,rev,doc,pdf=True):
 assert sha(cad)==expected_sha,'CAD SHA'
 assert sha(attrs)==expected_attrs,'attribute map SHA'
 roles=json.loads(attrs.read_text())
 meta=json.loads((out/'parts.json').read_text())
 assert meta['cad_sha256']==expected_sha and meta['revision']==rev,'CAD version'
 mp={o.Name:o.Shape for o in doc.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>0}
 ledger=meta['parts'];assert len(ledger)==len(mp)==meta['quantity'],'CAD quantity'
 ld={r['part_id']:r for r in ledger}
 assert set(ld)==set(mp)==set(roles) and len(ld)==len(ledger),'CAD IDs'
 for k,s in mp.items():
  r=ld[k]; b=s.BoundBox
  boxes=(b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)
  assert max(abs(x-y) for x,y in zip(boxes,r['bbox_mm']))<2e-5,('bbox',k)
  assert all(abs(getattr(b,t.upper()+'Length')-r[t+'_mm'])<2e-5 for t in ['x','y','z']),('dimension',k)
  assert abs(s.Volume-r['volume_m3']*1e9)<.051,('volume',k)
  if r['weight_example_kg_at_500_kg_m3'] is not None:
   assert abs(s.Volume/2e6-r['weight_example_kg_at_500_kg_m3'])<.0000006,('weight',k)
  assert r['role']==roles[k]['role'],('role',k)
  assert r['quantity']==1 and r['revision']==rev and r['cad_sha256']==expected_sha
 cs=csvrows(out/'parts.csv');assert len(cs)==len(ld) and set(x['part_id'] for x in cs)==set(ld),'CSV IDs'
 assert all(x['role']==ld[x['part_id']]['role'] and all(float(x[d])==ld[x['part_id']][d] for d in ['x_mm','y_mm','z_mm','volume_m3']) and x['cad_sha256']==expected_sha and x['revision']==rev for x in cs),'CSV value'
 summary=csvrows(out/'quantity.csv');assert sum(int(r['quantity']) for r in summary)==len(mp)
 assert all(int(r['quantity'])==sum(x['role']==r['role'] for x in ledger) and abs(float(r['volume_m3'])-sum(mp[x['part_id']].Volume/1e9 for x in ledger if x['role']==r['role']))<1e-8 and r['cad_sha256']==expected_sha for r in summary),'quantity per role'
 sheets=json.loads((out/'sheets.json').read_text())
 for row in sheets:
  fn=out/row['sheet']; root=ET.parse(fn).getroot();assert root.get('data-cadsha')==expected_sha and row['cad_sha256']==expected_sha and root.get('data-scale')==str(row['scale']),'sheet revision/scale'
  docstr=''.join(root.itertext());assert rev in docstr
  assert root.get('width')=='420mm' and root.get('height')=='297mm' and root.get('viewBox')=='0 0 420 297','sheet A3'
  geometry=[e for e in root.iter() if e.tag.endswith('path')]
  for cls,col in [('hidden','hidden_edges'),('visible','visible_edges')]:
   assert sum(e.get('class')==cls for e in geometry)==row[col],('line layer',row['sheet'],cls)
  assert f'模型換算 {20*row["scale"]} mm' in docstr,'scale reference'
  assert set(row['part_ids'])<=set(mp),'sheet IDs'
 if pdf:
  inf=subprocess.check_output(['pdfinfo','-f','1','-l',str(len(sheets)+2),str(out/'drawings-A3.pdf')],text=True)
  assert re.search(r'Pages:\s+'+str(len(sheets)+2)+r'\b',inf)
  dims=re.findall(r'Page\s+\d+ size:\s+([0-9.]+) x ([0-9.]+) pts',inf)
  assert len(dims)==len(sheets)+2 and all(abs(float(x)-420*72/25.4)<.02 and abs(float(y)-297*72/25.4)<.02 for x,y in dims),'PDF A3'
 return {'parts':len(mp),'svg_sheets':len(sheets),'pdf_pages':len(sheets)+2 if pdf else None,'attrs_sha256':expected_attrs,'cad_sha256':expected_sha,'fixed_rev':rev,'hidden_edges':sum(s['hidden_edges'] for s in sheets),'visible_edges':sum(s['visible_edges'] for s in sheets)}
def main():
 p=argparse.ArgumentParser();p.add_argument('cad',type=Path);p.add_argument('attrs',type=Path);p.add_argument('out',type=Path);p.add_argument('sha');p.add_argument('attrsha');p.add_argument('revision');p.add_argument('--faults',action='store_true');a=p.parse_args()
 d=A.openDocument(str(a.cad));args=(a.cad,a.attrs,a.out,a.sha,a.attrsha,a.revision,d);r=audit(*args)
 if a.faults:
  qa=a.out/'parts.json'; s=qa.read_text(); faults=[]
  for kind,mutate in [
   ('role',lambda p:p['parts'][0].update(role='wall')),
   ('dimension',lambda p:p['parts'][0].update(x_mm=p['parts'][0]['x_mm']+1)),
   ('missing',lambda p:p['parts'].pop()),
   ('old revision',lambda p:p.update(revision='R3')),
   ('volume',lambda p:p['parts'][0].update(volume_m3=p['parts'][0]['volume_m3']+.01))]:
   try:
    dat=json.loads(s);mutate(dat);qa.write_text(json.dumps(dat));audit(*args)
   except AssertionError as e:faults.append([kind,'REJECTED',str(e)])
   else:raise AssertionError('Missed '+kind)
   finally:qa.write_text(s)
  r['faults']=faults
 print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
