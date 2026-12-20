"""Freeze generated Wave12 assets; refuses to overwrite any fixed file.

python3 upper-manifest.py NATIVE_DIRECTORY NEW_FIXED_DIRECTORY
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'cad/stage4b/timber-edge-support'
FIXED='56cc298aa228458c2fdb74bc6763eba816d84d2a'
TREE='591239927be7f5f63acff489b4838bb2f883f344'
MODEL={
 'upper-one':('TIMBER-UPPER-BAY-D','edge-one'),
 'upper-two':('TIMBER-UPPER-TWO-BAY-D','edge-two'),
 'upper-slope':('TIMBER-UPPER-STEP-D','edge-slope'),
 'upper-post':('TIMBER-UPPER-POST-D','edge-one'),
 'upper-cross-beam':('TIMBER-UPPER-CROSS-BEAM-D','edge-one'),
 'upper-eave-girder':('TIMBER-UPPER-EAVE-GIRDER-D','edge-one'),
 'upper-eave-girder-two':('TIMBER-UPPER-EAVE-GIRDER-TWO-D','edge-two'),
 'upper-notched-floor':('TIMBER-UPPER-NOTCHED-FLOOR-D','edge-one'),
}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(src,dst):
    dst.mkdir(parents=True,exist_ok=False)
    for stem,(identifier,original) in MODEL.items():
        readback=json.loads((src/(stem+'.mesh-report.json')).read_text())
        mesh=json.loads((src/(stem+'.mesh-transfer.json')).read_text())
        if readback['blend_members']!=len(mesh) or readback['glb_members']!=len(mesh):
            raise RuntimeError('cross-format member mismatch')
        paths={key:stem+extension for key,extension in
               [('cad','.FCStd'),('step','.step'),('blender','.blend'),('glb','.glb')]}
        files={}
        for key,name in paths.items():
            shutil.copyfile(src/name,dst/name)
            files[key]={'path':name,'sha256':digest(dst/name)}
        old=SOURCE/(original+'.FCStd')
        source={'path':str(old.relative_to(ROOT)),'sha256':digest(old),'commit':FIXED,'tree':TREE}
        members=[{'glb_node':n,'bounds_m':s['bounds_m']} for n,s in mesh.items()]
        manifest=dict(schema_version=1,assembly_id=identifier,revision='D0',basis='D',
                      cad_eligibility='reference_only',source=source,files=files,parts=members)
        with (dst/(stem+'.manifest.json')).open('x') as f:
            f.write(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
