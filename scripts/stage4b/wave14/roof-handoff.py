"""Read fixed FreeCAD assembly surfaces and validate a no-overlap roof interface."""
import json, sys
from pathlib import Path
import FreeCAD as A
import Part

V=A.Vector
work=Path(sys.argv[1])
result={}
def roof_skin(a,b,y0,y1,z,h):
    lo=lambda x:z-.5*abs(x)
    p=[V(a,y0,lo(a)),V(b,y0,lo(b)),V(b,y0,lo(b)+h),V(a,y0,lo(a)+h)]
    return Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(0,y1-y0,0))
for variant in ('rafter-one','rafter-two','rafter-slope'):
    doc=A.openDocument(str(work/(variant+'.FCStd')))
    values={}
    for sign,side in [(1,'E'),(-1,'W')]:
        shapes=[o.Shape for o in doc.Objects if o.Name.startswith('Rafter_'+side+'_')]
        points=[v.Point for s in shapes for v in s.Vertexes]
        y0=min(p.y for p in points);y1=max(p.y for p in points)
        z=max(p.z for p in points); tip=max(abs(p.x) for p in points)
        xt=sign*tip
        assert all(abs(max(v.Point.z+.5*abs(v.Point.x) for v in s.Vertexes)-z)<1e-7 for s in shapes)
        skin=roof_skin(min(0,xt),max(0,xt),y0,y1,z,60)
        volume=sum(skin.common(s).Volume for s in shapes)
        assert volume<1e-4
        area=sum(f.common(g).Area for s in shapes for f in s.Faces for g in skin.Faces)
        assert abs(area-len(shapes)*75*tip*1.25**.5)<1e-4
        entry=dict(corners_mm=[[0,y0,z],[xt,y0,z-.5*tip],[xt,y1,z-.5*tip],[0,y1,z]],
                    reference_skin_trial_contact_mm2=round(area,3), trial_volume_overlap_mm3=round(volume,6),
                    actual_cover_supplied=False)
        if variant=='rafter-one':
            # Faithful recreation of the fixed Yamanaka PR #83 generator, not its exported file.
            old=roof_skin(min(0,sign*1600),max(0,sign*1600),-1520,1520,6620,60)
            intersection=sum(old.common(s).Volume for s in shapes)
            assert intersection>1e-4
            entry['yamanaka_pr83_old_proxy_overlap_mm3']=round(intersection,3)
        values[side]=entry
    A.closeDocument(doc.Name)
    result[variant]=values
print(json.dumps(dict(frame='X,Y,Z, mm, Z up', pitch_z_per_x=.5,
    reference_boundary='from rafter tops and their outer faces; gable overhang is not designed',
    trial_thickness_vertical_mm=60, status='reference_only', variants=result),indent=2))
