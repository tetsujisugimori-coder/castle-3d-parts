"""Copy fixed accepted assets and bind their hashes to FreeCAD transfer geometry.

Usage: python3 manifest.py /path/to/native-output NEW-destination
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys

IDS = {
 'edge-one':('TIMBER-EDGE-BAY-D','c2'), 'edge-two':('TIMBER-EDGE-TWO-BAY-D','two'),
 'edge-slope':('TIMBER-EDGE-STEP-D','slope'), 'outer-seat-beam':('TIMBER-OUTER-SEAT-BEAM-D','c2'),
 'shared-seat-beam':('TIMBER-SHARED-SEAT-BEAM-D','two'),
}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(src, dest):
    root=Path(__file__).resolve().parents[3]
    dest.mkdir(parents=True,exist_ok=True)
    baseline='cad/stage4b/timber-joist-restraint'
    report=json.loads((src/'native-report.json').read_text())
    for stem, (ID, wave10) in IDS.items():
        p=dest/(stem+'.manifest.json')
        paths={key:(stem+ext) for key,ext in [('cad','.FCStd'),('step','.step'),
                                            ('blender','.blend'),('glb','.glb')]}
        if any(f.exists() for f in [p]+[dest/name for name in paths.values()]):
            raise FileExistsError('Refusing to overwrite fixed asset: '+stem)
        files={}
        for key,name in paths.items():
            shutil.copyfile(src/name,dest/name)
            files[key]={'path':name,'sha256':digest(dest/name)}
        mesh=json.loads((src/(stem+'.mesh-transfer.json')).read_text())
        original=root/(baseline+f'/joist-{wave10}.FCStd')
        source={'path':str(original.relative_to(root)),'sha256':digest(original),
                'commit':report['baseline_commit'],'tree':report['baseline_tree']}
        parts=[{'glb_node':k,'bounds_m':v['bounds_m']} for k,v in mesh.items()]
        rows=dict(schema_version=1,assembly_id=ID,revision='D0',basis='D',
                  cad_eligibility='reference_only',source=source,files=files,parts=parts)
        with p.open('x') as f: f.write(json.dumps(rows,indent=2)+'\n')

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
