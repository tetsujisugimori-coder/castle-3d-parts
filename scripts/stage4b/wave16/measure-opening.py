"""Check actual jamb heads and clear apertures against the published FCStd."""
import importlib.util,json,sys
from pathlib import Path
pth=Path(__file__).resolve().parent/'native.py'
imp=importlib.util.spec_from_file_location('w16',pth)
n=importlib.util.module_from_spec(imp);imp.loader.exec_module(n)
out=Path(sys.argv[1]).resolve()
interface=json.loads((out/'wall-interface.json').read_text())
placements=json.loads((out/'placements.json').read_text())['variants']
def from_cad(stem):
    doc=n.App.openDocument(str(out/(stem+'.FCStd')))
    try:return {ob.Name:ob.Shape.copy() for ob in doc.Objects if hasattr(ob,'Shape')}
    finally:n.App.closeDocument(doc.Name)
n.b.equal=lambda a,b:abs(a-b)<=max(n.E,1e-10*max(abs(a),abs(b)))
standalone={}
for stem in {r['stem'] for v in placements.values() for r in v}:standalone[stem]=from_cad(stem)
ans={}
for variant,contract in interface['variants'].items():
    parts=from_cad('wall-'+variant)
    res={}
    count=0
    for r in placements[variant]:
        for local,name in r['nodes'].items():
            p=n.mv(standalone[r['stem']][local],r['xyz_mm'],r['yaw_quarters'])
            n.b.compare_geometry(p,[parts[name]],variant+' workshop '+name)
            count+=1
    res['standalone_placement_exact_rows']=count
    for r in contract['openings']:
        ident=r['id'];w,h=r['clear_width_mm'],r['clear_height_mm']
        frm=parts[f'WallOpening_{ident}']
        q=n.reserve_volume(r)
        n.check(not any(n.overlap(q,t)>n.E for t in parts.values()), ident+' clear probe')
        # 1 mm strips inside each bordering part; use only half depth to
        # avoid conflating the roof or other nearby wall layers.
        probes={'left':(-w/2-1,0,1,1,10,h-2),'right':(w/2,0,1,1,10,h-2),
                'head':(-w/2,0,h,w,10,1)}
        if r['kind']=='win':probes['sill']=(-w/2,0,-1,w,10,1)
        vols={}
        for tag,co in probes.items():
            f=n.mv(n.box(*co),r['wall_plane_origin_mm'],r['rotation_quarters_z'])
            vol=n.overlap(f,frm)
            n.require_close(vol,f.Volume,ident+' '+tag+' barrier')
            vols[tag]=vol
        res[ident]={'width_mm':w,'height_mm':h,'intrusion_mm3':0,'border_probe_intersections_mm3':vols}
    # Test interior points of the repaired enclosure interfaces at 3 heights.
    # Expected outer bounds and Z datums come from approved predecessor assets;
    # points on an exact plane are excluded to avoid ambiguous BRep classification.
    side_centres=[0,2100] if variant=='two' else [0]
    point_groups={'mid_floor_side':[n.V(x,cy+t,z)
                      for x in (-1139,1139) for cy in side_centres
                      for t in range(-875,876,50) for z in (3020,3115,3220)],
                  'gable_tie':[n.V(x,y,z) for y in (-1139,3239 if variant=='two' else 1139)
                      for x in range(-930,931,60) for z in (5620,5685,5750)]}
    res['closure_probe']={}
    for tag,points in point_groups.items():
        members={k:p for k,p in parts.items() if k.startswith(('WallBand','Beam_','UpperGirder_'))}
        missed=[list(p) for p in points if not any(t.isInside(p,n.E,True) for t in members.values())]
        n.check(not missed,tag+' uncovered: '+str(missed[:12]))
        trial=dict(members)
        dropped='WallBandFloor_E_1' if tag=='mid_floor_side' else 'WallBandGable_S'
        trial.pop(dropped)
        uncovered_after_removal=sum(not any(t.isInside(p,n.E,True) for t in trial.values()) for p in points)
        n.check(uncovered_after_removal>0,tag+' cannot detect removed closure')
        res['closure_probe'][tag]={'sampled_points':len(points),'uncovered':len(missed),
           'negative_removed_member':dropped,'negative_sampled_uncovered':uncovered_after_removal}
    ans[variant]=res
n.emit('opening-readback.json',ans,out)
