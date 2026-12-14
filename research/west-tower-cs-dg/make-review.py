from pathlib import Path
import json
p=Path(__file__).parent
mesh=json.loads((p/'cad/mesh-tower.json').read_text())
for row in mesh:row['vertices']=[[round(x,2) for x in v] for v in row['vertices']]
study=json.loads((p/'cad/CAD-Review.json').read_text())
model={'mesh':mesh,'poses':[dict(h=x['bodyHeightMm'],n=x['poses'],hit=len(x['collisions'])) for x in study['poses']]}
panel=(p/'actual-cad-panel.html').read_text().replace('__CAD_MESH__',json.dumps(model,separators=(',',':')).replace('<','\\u003c'))
old=(p/'West-Tower-CS-DG.html').read_text()
assert old.count('<main>')==1
(p/'West-Tower-Integrated.html').write_text(old.replace('<main>','<main>'+panel),encoding='utf-8')
