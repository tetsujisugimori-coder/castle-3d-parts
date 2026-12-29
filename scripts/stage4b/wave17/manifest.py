import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1])
def read(x):return json.loads((p/x).read_text())
def save(name,data):(p/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
report=read('cad-report.json')
for f in p.glob('*.mesh-transfer.json'):
    stem=f.name.removesuffix('.mesh-transfer.json')
    transfer=read(f.name)
    def role(n):
        if n.startswith('OpeningFloor'):return 'opening-floor'
        if n.startswith(('Ladder','OpeningTie')):return 'ladder'
        if n.startswith('Human'):return 'study'
        return 'base'
    identifier={'ladder-one':'TIMBER-LADDER-BAY-D','ladder-two':'TIMBER-LADDER-TWO-BAY-D','ladder-slope':'TIMBER-LADDER-SLOPE120-D'}
    stand=read('standalone-roles.json')
    save(stem+'.manifest.json',{
        'schema_version':1,'assembly_id':identifier.get(stem,'TIMBER-'+stem.upper()+'-D'),
        'revision':'W17-A83','basis':'D','cad_eligibility':'reference_only','comparison_only':stem.startswith('study-'),
        'source':{'commit':report['source_head'],'tree':report['source_tree'],'acceptance':'Wave16 is Draft reference-only; separate approval required'},
        'frame':{'cad':'right-handed Z-up mm','workshop_v2':'right-handed Z-up m','glb':'(X,Z,-Y)/1000; Y-up m'},
        'files':{key:{'path':n.name,'sha256':sha(n),'distribution':'git_and_owner_cad_archive' if key=='glb' or (stem in stand and key in ('cad','step')) else 'owner_cad_archive'} for x,key in (('FCStd','cad'),('step','step'),('blend','blender'),('glb','glb')) for n in [p/(stem+'.'+x)]},
        'parts':[{'glb_node':n,'bounds_m':v['bounds_m'],'unit_id':role(n)} for n,v in transfer.items()],
        'placement_reference':read('standalone-placements.json').get(stem),
        'interface':'ladder-interface.json','validation':'cad-report.json / per-asset Blender and GLB readback'
    })
items=sorted(f for f in p.iterdir() if f.is_file() and f.name!='SHA256SUMS' and not f.name.endswith('.mesh-transfer.json'))
(p/'SHA256SUMS').write_text(''.join(f'{sha(f)}  {f.name}\n' for f in items))
