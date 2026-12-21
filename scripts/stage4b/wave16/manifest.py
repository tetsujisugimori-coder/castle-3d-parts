"""Package Wave16 original/transfer/inspection artifacts without modifying inputs."""
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

src,out=(Path(p) for p in sys.argv[1:3])
out.mkdir(parents=True,exist_ok=False)
read=lambda p:json.loads((src/p).read_text())
report=read('wall-native-report.json')
standalone=read('standalone-roles.json')
short={'wall-one':'TIMBER-WALL-BAY-D','wall-two':'TIMBER-WALL-TWO-BAY-D','wall-slope':'TIMBER-WALL-SLOPE120-D'}
def role(n):
    if n.startswith('WallGable'):return 'wall-gable'
    if n.startswith('WallSubstrate'):return 'wall-substrate'
    if n.startswith('WallOpening'):return 'wall-opening'
    if n.startswith(('WallSkin','WallEave','WallBand')):return 'wall-finish'
    if n.startswith('Study'):return 'wall-study'
    return 'base'
def model_id(stem): return short.get(stem,'TIMBER-'+stem.upper()+'-D')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for p in sorted(src.glob('*.mesh-transfer.json')):
    stem=p.name.removesuffix('.mesh-transfer.json')
    transfer=read(p.name)
    files={}
    for ext,key in [('FCStd','cad'),('step','step'),('blend','blender'),('glb','glb')]:
        f=src/(stem+'.'+ext);shutil.copyfile(f,out/f.name);files[key]={'path':f.name,'sha256':sha(f)}
    b=(src/(stem+'.glb')).read_bytes()
    size,kind=struct.unpack_from('<I4s',b,12)
    assert b[:4]==b'glTF' and kind==b'JSON'
    g=json.loads(b[20:20+size])
    colors={q['name']:q['pbrMetallicRoughness']['baseColorFactor'] for q in g['materials']}
    localrole=standalone.get(stem)
    spec={
       'wall-finish':'exterior Y=0, mating substrate nominal Y=24; closure bands use measured beams at their sides/supports',
       'wall-substrate':'board mating face local Y=24; lower and side bearing faces supplied by the frame at each placement',
       'wall-opening':'frame pocket meets board jamb and/or head; mounting plane candidate Y=72, clear profile in wall-interface.json',
       'wall-gable':'outer face Y=0, rear Y=24; sill Z=0 / global 5980, head follows 5:10 as fitted',
    }
    package={
       'display':{'color_factors_linear_rgba':colors,'roughness_nominal':.82,'no_external_texture':True},
       'support':{'reference_only':True,'description':spec.get(localrole,'see fitted contacts in wall-native-report.json'), 'points':'see placements.json and wall-interface.json'},
       'dimensions_mm': {n:[round((d['bounds_m'][i+3]-d['bounds_m'][i])*1000,6) for i in range(3)] for n,d in transfer.items()}}
    m={'schema_version':1,'assembly_id':model_id(stem),'revision':'W16-W1-B1','basis':'D',
       'cad_eligibility':'reference_only','comparison_only':stem.startswith('study-'),
       'source':{'commit':report['source_head'],'tree':report['source_tree'],'acceptance':'Wave15 integrated, user site adoption separate'},
       'frame':{'cad':'right-handed Z-up millimetres','workshop_v2':'right-handed Z-up metres',
                'glb':'right-handed (X,Z,-Y)/1000; Y-up metres',
                'part_origin':'local strip centre, exterior plane Y=0, lower datum Z=0; world coordinates for reference assemblies'},
       'files':files,
       'parts':[{'glb_node':n,'bounds_m':r['bounds_m'],'unit_id':standalone.get(stem,role(n))} for n,r in transfer.items()],
       'validation':'wall-native-report.json and per-file mesh report',
       'interface':'wall-interface.json; placements.json',**package}
    (out/(stem+'.manifest.json')).write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
    f=src/(stem+'.mesh-report.json'); shutil.copyfile(f,out/f.name)
for name in ['wall-native-report.json','wall-interface.json','placements.json','standalone-roles.json','opening-readback.json']:
    shutil.copyfile(src/name,out/name)
with (out/'SHA256SUMS').open('w') as fp:
    for p in sorted(out.iterdir()):
        if p.name!='SHA256SUMS':print(sha(p),p.name,sep='  ',file=fp)
