"""Apply candidate catalog to a separate copy of the prior Rev5 workshop dist."""
import json, shutil, sys
from pathlib import Path
src,dst=[Path(x).resolve() for x in sys.argv[1:]]
assert not dst.exists() and src!=dst
gen=Path('out')
shutil.copytree(src,dst)
sub='assembly/stage4b-west-gate-cassette-r0/'
out=dst/sub;out.mkdir(parents=True)
c=json.loads((gen/'preview-catalog.json').read_text())
for d in c['definitions']:
 for k in ('glb','manifest'):
  shutil.copy2(gen/d[k],out/d[k]);d[k]=sub+d[k]
(out/'catalog.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
f=dst/'stage4a/workshop/workshop.mjs';s=f.read_text()
def replace(a,b):
 global s
 if s.count(a)!=1:raise ValueError('Rev5 workshop anchor not unique: '+a)
 s=s.replace(a,b)
replace('coverCatalogText,supportP2CatalogText]=','coverCatalogText,supportP2CatalogText,cassetteR0Text]=')
replace("fetchText('assembly/stage4b-west-gate-support-p2/workshop-catalog.json')","fetchText('assembly/stage4b-west-gate-support-p2/workshop-catalog.json'),fetchText('"+sub+"catalog.json')")
replace("parseUniqueJson(supportP2CatalogText));","parseUniqueJson(supportP2CatalogText),parseUniqueJson(cassetteR0Text));")
f.write_text(s)
print('candidate catalog only; no old ID or historical save normalized outside workshop rebind')
