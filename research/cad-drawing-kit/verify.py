import csv,hashlib,json,sys,xml.etree.ElementTree as E
from pathlib import Path
p=Path(sys.argv[1]); a=json.loads((p/'parts.json').read_text()); expected={q['part_id'] for q in a['parts']}
with (p/'parts.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
assert len(rows)==len(expected) and {x['part_id'] for x in rows}==expected
if len(sys.argv)>2:assert hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()==a['cad_sha256']
all_ids=set()
for fname,*_ in json.loads((p/'index.json').read_text()):
 root=E.parse(p/fname).getroot()
 ids=[x.attrib['id'] for x in root.findall('{*}g')]
 assert ids and len(ids)==len(set(ids)) and set(ids)<=expected
 assert a['cad_sha256'][:16] in (p/fname).read_text()
 all_ids.update(ids)
assert all_ids==expected
print(f'{len(expected)} parts; CSV/JSON IDs and SVG references agree')
