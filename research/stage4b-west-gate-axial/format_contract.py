"""Verify actual Blender GLB AABBs against CAD mesh (CAD: mm Z-up; GLB: m Y-up)."""
from pathlib import Path
import sys,json,struct,hashlib
d=Path(sys.argv[1]); lookup=json.loads((d/'meshes.json').read_text()); result={}
for family in ('4200','4600'):
 for mode in 'ABC':
    key=family+mode;p=d/(family+'-'+mode+'.glb');f=p.read_bytes();m,v,L,J,k=struct.unpack_from('<4s4I',f)
    assert m==b'glTF' and v==2 and L==len(f) and k==0x4e4f534a
    j=json.loads(f[20:20+J]);o={**lookup[family],**lookup[key]}
    assert not j.get('images') and len(j['nodes'])==len(o)
    diffs=[]
    for n in j['nodes']:
        assert n['name'] in o and not any(x in n for x in ('translation','matrix','scale','rotation'))
        w=[[x/1000,z/1000,-y/1000] for x,y,z in o[n['name']]['p']]
        lo=[min(a) for a in zip(*w)];hi=[max(a) for a in zip(*w)]
        ac=j['accessors'][j['meshes'][n['mesh']]['primitives'][0]['attributes']['POSITION']]
        diffs.extend(abs(x-y) for x,y in zip(lo+hi,ac['min']+ac['max']))
    assert max(diffs)<5e-6,(key,max(diffs))
    result[key]={'parts':len(o),'sha256':hashlib.sha256(f).hexdigest(),'max_coordinate_bound_m':max(diffs)}
(d/'format.json').write_text(json.dumps(result,indent=2)+'\n')
