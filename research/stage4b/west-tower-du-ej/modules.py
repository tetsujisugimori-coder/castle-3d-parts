"""Isolated M3 floor/opening/stair and M4 stair-linked layout; dimensions mm. Not tower CAD."""
import itertools, json, math, pathlib, sys
import cadquery as cq

def box(x,y,z,a,b,c):
    assert min(a,b,c)>0
    return cq.Solid.makeBox(a,b,c,cq.Vector(x,y,z))

def m3(span, stair_width=720, total_rise=1800, rise_count=10, run=170, header=70):
    # Separate model, void and treads projected to plan; no compliance claims.
    if not isinstance(rise_count,int) or rise_count<4: raise ValueError('riser count')
    if not all(math.isfinite(x) and x>0 for x in (span,stair_width,total_rise,run,header)): raise ValueError('finite positive dimensions')
    opening_length=(rise_count-1)*run+100
    depth=span+700
    x0=(span-stair_width)/2; x1=x0+stair_width
    y0=(depth-opening_length)/2; y1=y0+opening_length
    if min(x0,span-x1)<header+100: raise ValueError('no feasible opening trimmer/outside joist')
    if min(y0,depth-y1)<header+120: raise ValueError('no feasible opening headers and remaining joist')
    if header<45: raise ValueError('unsupported header bearing rule')
    if stair_width<450 or run<100 or total_rise/rise_count>280: raise ValueError('outside prototype input range')
    b=[]
    def add(id,*dims): b.append((id,box(*dims)))
    # E-W full-width end beams. Trimmers butt between faces, headers span inward.
    for label,y in [('N',0),('S',depth-90)]:
        add('end-beam-'+label,0,y,total_rise-160,span,90,160)
    for label,x in [('W',x0-header),('E',x1)]:
        add('trimmer-'+label,x,90,total_rise-140,header,depth-180,140)
    for label,y in [('N',y0-header),('S',y1)]:
        add('header-'+label,x0,y,total_rise-140,stair_width,header,140)
    # Remaining field joists: terminate on header facing side when inside opening span.
    for i,x in enumerate(range(95,int(span)-70,240)):
        if x+45<=x0-header or x>=x1+header:
            add(f'joist-{i}',x,90,total_rise-115,45,depth-180,115)
        elif x>=x0 and x+45<=x1:
            add(f'joist-{i}-N',x,90,total_rise-115,45,y0-header-90,115)
            add(f'joist-{i}-S',x,y1+header,total_rise-115,45,depth-90-y1-header,115)
    for label,(x,y,w,d) in {
        'N':(0,0,span,y0),'S':(0,y1,span,depth-y1),
        'W':(0,y0,x0,opening_length),'E':(x1,y0,span-x1,opening_length)
    }.items(): add('deck-'+label,x,y,total_rise,w,d,28)
    # Tread positions only; geometrical stringers are added by M4.
    rise=total_rise/rise_count
    for i in range(rise_count-1):
        add(f'tread-{i+1:02}',x0,y0+50+i*run,(i+1)*rise-40,stair_width,run,40)
    return b,dict(span=span,opening=[x0,y0,x1,y1],width=stair_width,rise=rise,run=run,total_rise=total_rise,header_width=header,
       conceptual_paths=['interrupted joist → header → trimmer → end beam','outer joist → end beam'],
       limits=['geometric face contact only; joist hangers, bearing seats, stair anchorage and structural resistance not verified','treads are layout solids, not a supported stair assembly'])

def m4(span,stair_width=720,total_rise=1800,rise_count=10,run=170,header=70):
    model,meta=m3(span,stair_width,total_rise,rise_count,run,header)
    x0,y0,x1,y1=meta['opening']
    rise=meta['rise']; first=y0+50; last=y1-50
    if rise<95 or run<125: raise ValueError('outside stringer geometry envelope')
    # Sawtooth tops provide an explicit rectangular support patch under each tread.
    # Terminations seat on independent synthetic fixture pads, not existing tower parts.
    top=[]
    for i in range(rise_count-1):
        y=first+i*run; z=(i+1)*rise-40
        top.extend([(y,z),(y+run,z)])
    startZ=top[0][1]-rise-65; endZ=top[-1][1]-rise-65
    poly=top+[(last,endZ),(last-55,endZ),(first+55,startZ),(first,startZ)]
    for name,x in [('W',x0+30),('E',x1-30-55)]:
        w=cq.Wire.makePolygon([cq.Vector(x,y,z) for y,z in poly+[poly[0]]])
        model.append(('stringer-'+name,cq.Solid.extrudeLinear(w,[],cq.Vector(55,0,0))))
        # 55 mm longitudinal shoe seats; stand-alone anchors stop at the seat.
        model.append(('lower-seat-'+name,box(x,first,startZ-28,55,55,28)))
        model.append(('upper-seat-'+name,box(x,last-55,endZ-28,55,55,28)))
    meta=dict(meta,stringer_count=2,tread_bearing_patch_each_mm2=55*run,
              terminal_seat_each_mm2=55*55,
              limits=['stringer, treads, and fixture seats only; upper seat attachment/load transfer and construction resistance not verified','not integrated into west tower; no headroom or human use certificate'])
    return model,meta

def verified(kind,args,out):
    model,meta=kind(**args)
    solids=[s for _,s in model]
    assert len({id for id,_ in model})==len(model)
    assert all(s.isValid() and s.Volume()>0 for s in solids)
    comp=cq.Compound.makeCompound(solids)
    p=out/f'{kind.__name__.upper()}-{args["span"]}.step'
    cq.exporters.export(comp,str(p))
    rr=cq.importers.importStep(str(p)).solids().vals()
    assert len(rr)==len(solids),(len(rr),len(solids))
    assert math.isclose(sum(s.Volume() for s in solids),sum(s.Volume() for s in rr),abs_tol=0.01,rel_tol=1e-10)
    def bbox(s):
        q=s.BoundingBox()
        return [round(x,5) for x in (q.xmin,q.xmax,q.ymin,q.ymax,q.zmin,q.zmax)]
    assert sorted(map(bbox,solids))==sorted(map(bbox,rr))
    if kind in (m3,m4):
        # All headers must contact both trimmers on a positive-area section.
        shapes=dict(model)
        for h,t in itertools.product(['header-N','header-S'],['trimmer-W','trimmer-E']):
            a,c=shapes[h].BoundingBox(),shapes[t].BoundingBox()
            assert min(a.ymax,c.ymax)>max(a.ymin,c.ymin)
            assert min(a.zmax,c.zmax)>max(a.zmin,c.zmin)
            assert math.isclose(a.xmin,c.xmax,abs_tol=1e-6) or math.isclose(a.xmax,c.xmin,abs_tol=1e-6)
    if kind is m4:
        # Independently translated thin slabs intersect a genuine support area,
        # while original volumes must not occupy the same space.
        shapes=dict(model)
        for id,t in shapes.items():
            if not id.startswith('tread-'): continue
            for side in ('W','E'):
                beam=shapes['stringer-'+side]
                assert beam.intersect(t).Volume()<1e-5
                for_mm=t.translate((0,0,-0.1))
                assert math.isclose(beam.intersect(for_mm).Volume(),55*args.get('run',170)*0.1,abs_tol=0.03)
        for side,pos in itertools.product(('W','E'),('lower','upper')):
            beam=shapes['stringer-'+side]; pad=shapes[f'{pos}-seat-{side}']
            assert beam.intersect(pad).Volume()<1e-5
            assert math.isclose(beam.intersect(pad.translate((0,0,0.1))).Volume(),55*55*0.1,abs_tol=0.03)
    return dict(filename=p.name,metadata=meta,solid_count=len(rr),total_solid_volume_mm3=sum(s.Volume() for s in rr),parts=[dict(id=id,bounds=bbox(s),volume_mm3=s.Volume()) for id,s in model])

if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]); out.mkdir(exist_ok=True)
    scenarios=[verified(k,dict(span=s),out) for k in (m3,m4) for s in (1800,2100,2400)]
    assert {r['metadata']['width'] for r in scenarios[:3]}=={720}
    counterpositives=[m3(2100,stair_width=760,total_rise=1900,rise_count=11,run=155)[1],m4(2100,stair_width=690,total_rise=1700,rise_count=11,run=150)[1]]
    failures=[]
    for fn,kw in [(m3,dict(stair_width=1780)),(m3,dict(run=400)),(m3,dict(header=25)),(m3,dict(rise_count=3)),(m3,dict(total_rise=4000)),(m4,dict(run=115)),(m4,dict(total_rise=870)),(m4,dict(stair_width=430))]:
        try: fn(2100,**kw)
        except ValueError as e: failures.append(dict(model=fn.__name__,change=kw,reason=str(e)))
        else: raise AssertionError(kw)
    (out/'modules-results.json').write_text(json.dumps(dict(cadquery=cq.__version__,roundtrips=scenarios,changed_inputs=counterpositives,rejected=failures),indent=2))
    print('STEP solid count/bounds/volume roundtrips 6/6; opposite controls 2/2; invalid inputs rejected 8/8.')
