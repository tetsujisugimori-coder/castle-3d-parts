"""Package new models without changing any previous shipment."""
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[3]
HEAD="878d1fe81cd2ddcbc668fe84e808a04a1f6d1b04"
TREE="bb055e600261fa767dc55ab5d05602bd201c9359"
IDS={"rafter":"RAFTER", "eave-seat":"EAVE-SEAT", "eave-seat-two":"EAVE-SEAT-TWO",
     "rafter-one":"RAFTER-BAY", "rafter-two":"RAFTER-TWO-BAY", "rafter-slope":"RAFTER-SLOPE120",
     "eave-short":"RAFTER-SHORT-EAVE", "eave-long":"RAFTER-LONG-EAVE"}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_text())
def main(src,dst):
    dst.mkdir(parents=True,exist_ok=False)
    report=read(src/'rafter-native-report.json')
    for stem, ident in IDS.items():
        prev={'rafter-two':'roof-two','rafter-slope':'roof-slope'}.get(stem,'roof-one')
        origin=ROOT/f'cad/stage4b/timber-roof-frame/{prev}.FCStd'
        form={'cad':'right-handed Z-up millimetres','workshop_v2':'Z-up metres',
              'glb':'(X,Z,-Y)/1000; Y-up metres',
              'part_origin':{'rafter':'ridge X=0, Y centre, eave underside Z=0',
               'eave-seat':'seat centre XY, girder bearing Z=0',
               'eave-seat-two':'seat centre XY, girder bearing Z=0'}.get(stem,'Wave13 unchanged')}
        paths={'cad':'.FCStd','step':'.step','blender':'.blend','glb':'.glb'}
        files={}
        for k,ext in paths.items():
            fn=stem+ext
            shutil.copyfile(src/fn,dst/fn)
            files[k]={'path':fn,'sha256':sha(dst/fn)}
        vals=read(src/(stem+'.mesh-transfer.json'))
        m=read(src/(stem+'.mesh-report.json'))
        if not len(vals)==m['blend_members']==m['glb_members']: raise ValueError(stem)
        data=dict(schema_version=1,assembly_id='TIMBER-'+ident+'-D',revision='R2',basis='D',
                  cad_eligibility='reference_only',
                  source=dict(path=origin.relative_to(ROOT).as_posix(),sha256=sha(origin),commit=HEAD,tree=TREE),
                  frame=form,files=files,parts=[dict(glb_node=n,bounds_m=e['bounds_m'],
                    unit_id='rafter' if n.startswith(('Rafter_','EaveSeat_')) else 'base')
                    for n,e in vals.items()])
        v=report['accepted'].get(stem) or report['comparison'].get(stem)
        if v:
            data['roof_geometry']={k:w for k,w in v.items() if k!='analysis'}
            data['future_handoff']={'roof_skin':'REFERENCE ONLY; not supplied',
                'roof_skin_base_z_mm':'6720 - 0.5*abs(X)',
                'roof_extent_x_mm':[-v['side_tip_x_mm'],v['side_tip_x_mm']],
                'rafter_extent_y_mm':[v['pitch_centres_mm'][0]-37.5,v['pitch_centres_mm'][-1]+37.5],
                'gable_overhang':'undecided', 'formal_workshop_ports':False}
        (dst/(stem+'.manifest.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        shutil.copyfile(src/(stem+'.mesh-report.json'), dst/(stem+'.mesh-report.json'))
    shutil.copyfile(src/'rafter-native-report.json',dst/'rafter-native-report.json')

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
