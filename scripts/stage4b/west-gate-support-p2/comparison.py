"""Add fixed comparison CAD variants to the same assembly mesh map for the exhibit."""
from pathlib import Path
import json, sys, FreeCAD as A
base=Path(sys.argv[1]); models=json.loads((base/'meshes.json').read_text())
for name in ('lower-captured','lower-open-rails','lower-pocket','upper-solid'):
    d=A.openDocument(str((base/(name+'.FCStd')).resolve()))
    model={}
    for o in d.Objects:
        if not hasattr(o,'Shape'):continue
        v,f=o.Shape.tessellate(.75)
        model[o.Label]={'p':[[round(q.x,4),round(q.y,4),round(q.z,4)] for q in v],'f':f}
    assert model
    models[name]=model
    A.closeDocument(d.Name)
Path(sys.argv[2]).write_text(json.dumps(models,separators=(',',':')))
