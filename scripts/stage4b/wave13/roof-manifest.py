"""Create production-reference and comparison manifests in a new output path."""
from pathlib import Path
import hashlib
import json
import shutil
import sys

ROOT=Path(__file__).resolve().parents[3]
IDS={'roof-one':'TIMBER-ROOF-BAY-D','roof-two':'TIMBER-ROOF-TWO-BAY-D','roof-slope':'TIMBER-ROOF-SLOPE120-D',
     'roof-post':'TIMBER-ROOF-POST-D','roof-ridge-post':'TIMBER-ROOF-RIDGE-POST-D','roof-purlin':'TIMBER-ROOF-PURLIN-D',
     'roof-purlin-two':'TIMBER-ROOF-PURLIN-TWO-D','roof-ridge':'TIMBER-ROOF-RIDGE-D','roof-ridge-two':'TIMBER-ROOF-RIDGE-TWO-D'}
SOURCE={'roof-one':'upper-one','roof-two':'upper-two','roof-slope':'upper-slope'}
W12='55bafd31420ccf3c20b266a43a3e92e8706705a0'
TREE='d1f991e5c8a6dd8f6e9c391414d2977f168d51b0'

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(src,dst):
    dst.mkdir(parents=True,exist_ok=False)
    for stem,id in IDS.items():
        expected=json.loads((src/(stem+'.mesh-transfer.json')).read_text())
        mr=json.loads((src/(stem+'.mesh-report.json')).read_text())
        if len(expected)!=mr['blend_members'] or len(expected)!=mr['glb_members']:
            raise ValueError('CAD/Blender/GLB count mismatch')
        old=ROOT/'cad/stage4b/timber-upper-frame'/(SOURCE.get(stem,'upper-one')+'.FCStd')
        paths={'cad':'.FCStd','step':'.step','blender':'.blend','glb':'.glb'}
        f={}
        for k,ext in paths.items():
            fn=stem+ext
            shutil.copyfile(src/fn,dst/fn)
            f[k]={'path':fn,'sha256':digest(dst/fn)}
        manifest=dict(schema_version=1,assembly_id=id,revision='R1',basis='D',cad_eligibility='reference_only',
            source=dict(path=old.relative_to(ROOT).as_posix(),sha256=digest(old),commit=W12,tree=TREE),
            frame={'cad':'right-handed Z-up millimetres','glb':'(X,Z,-Y)/1000; Y-up metres',
                   'part_origin':'XY centre, Z bottom' if stem not in SOURCE else 'Wave12 unchanged'},
            files=f,parts=[dict(glb_node=n,bounds_m=e['bounds_m'],unit_id='roof' if n.startswith(('Roof','RidgePost')) else 'base') for n,e in expected.items()])
        if stem in SOURCE:
            native=json.loads((src/'roof-native-report.json').read_text())['accepted'][stem]
            manifest['roof_geometry']={k:native[k] for k in ('supports_mm2','ridge_z_mm','reference_underside_slope_z_per_abs_x','rafter_plane_to_beam_min_clearance_mm','plane_residual_mm')}
            manifest['future_handoff']={'assembly_reference_only':True,'actual_rafter_compound_joints':False,
                     'rafters_contact_on':'two staggered bevel planes, upper cap faces of RoofPurlin_W/E and RoofRidge',
                     'supports_at_x_mm':[-600,0,600],
                     'remaining':'eave packing, overhang, fasteners, wind-uplift path, tolerance and historical check'}
        (dst/(stem+'.manifest.json')).write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    shutil.copyfile(src/'roof-native-report.json',dst/'roof-native-report.json')

if __name__=='__main__': write(Path(sys.argv[1]),Path(sys.argv[2]))
