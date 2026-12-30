"""Package the edited CAD, exchange and distribution files with byte-level manifests."""
import hashlib
import json
from pathlib import Path
import shutil
import sys

data,pkg=map(Path,sys.argv[1:3])
pkg.mkdir(parents=True,exist_ok=False)
report=json.loads((data/'cover-native-report.json').read_text())
types={
'deck-slide':'TIMBER-DECK-SLIDE-D','deck-slide-two':'TIMBER-DECK-SLIDE-TWO-D',
'boards-slide':'TIMBER-BOARDS-SLIDE-D','boards-slide-two':'TIMBER-BOARDS-SLIDE-TWO-D',
'ridge-cap':'TIMBER-RIDGE-CAP-D','ridge-cap-two':'TIMBER-RIDGE-CAP-TWO-D','rake-trim':'TIMBER-RAKE-TRIM-D',
'cover-one':'TIMBER-COVER-BAY-D','cover-two':'TIMBER-COVER-TWO-BAY-D','cover-slope':'TIMBER-COVER-SLOPE120-D',
'study-verge-flush':'TIMBER-COVER-VERGE-FLUSH-STUDY-D','study-verge-wide':'TIMBER-COVER-VERGE-WIDE-STUDY-D',
'study-thatch':'TIMBER-COVER-THATCH-STUDY-D','study-tile':'TIMBER-COVER-TILE-STUDY-D',
'study-exploded':'TIMBER-COVER-EXPLODED-STUDY-D'}
def role(n):
    if n.startswith('Deck'):return 'roof-deck'
    if n.startswith(('CoverBoards','Thatch','Tile')):return 'roof-cover'
    if n.startswith(('RoofCap','Verge')):return 'roof-trim'
    return 'base'
for stem,id in types.items():
    recs=json.loads((data/(stem+'.mesh-transfer.json')).read_text())
    files={}
    for ext,key in [('FCStd','cad'),('step','step'),('blend','blender'),('glb','glb')]:
        f=data/(stem+'.'+ext)
        shutil.copyfile(f,pkg/f.name)
        files[key]={'path':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
    meta={'schema_version':1,'assembly_id':id,'revision':'W15-U2-T1','basis':'D','cad_eligibility':'reference_only',
      'source':{'commit':report['source_head'],'tree':report['source_tree'],'acceptance':'must_check_linked_PR'},
      'frame':{'cad':'right-handed Z-up millimetres','workshop_v2':'right-handed Z-up metres',
          'glb':'right-handed (X,Z,-Y)/1000; Y-up metres',
          'part_origin':'centerline X=0, package center Y=0, rafter crest datum Z=0. Assembly absolute Z as Wave14.'},
      'files':files,'parts':[{'glb_node':n,'bounds_m':d['bounds_m'],'unit_id':role(n)} for n,d in recs.items()],
      'comparison_only':stem.startswith('study-'),'validation': 'see cover-native-report.json and per-asset mesh reports'}
    (pkg/(stem+'.manifest.json')).write_text(json.dumps(meta,indent=2)+'\n')
    shutil.copyfile(data/(stem+'.mesh-report.json'),pkg/(stem+'.mesh-report.json'))
for stem in ['cover-native-report.json','cover-interface.json']:
    shutil.copyfile(data/stem,pkg/stem)
for extra in map(Path,sys.argv[3:]):
    if extra.name not in ('underlay-study-report.json','proxy-clash.json'):
        raise ValueError(extra.name+' not recognized as a Wave15 receipt')
    shutil.copyfile(extra,pkg/extra.name)
with (pkg/'SHA256SUMS').open('w') as f:
    for p in sorted(pkg.iterdir()):
        if p.name!='SHA256SUMS' and p.is_file():
            f.write(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n')
