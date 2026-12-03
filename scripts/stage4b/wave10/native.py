"""Rerunnable Wave10 BRep design/verification; writes exclusively to a new output directory."""
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys
import FreeCAD as App
import Part

R = Path(__file__).resolve().parents[3]
D = json.loads((R/'assembly/stage4b-wave10/design.json').read_text())
BASE = R/'cad/stage4b/timber-underfloor'
OUT = Path(sys.argv[1])
EPS = 1e-4
V = App.Vector

def check(ok, s):
    if not ok: raise ValueError(s)

def box(x, y, z, dx, dy, dz):
    return Part.makeBox(dx,dy,dz,V(x,y,z))

def limits(s):
    b=s.BoundBox
    return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]

def equal(a,b):
    return abs(a-b)<EPS

def solid(s):
    check(s.isValid() and len(s.Solids)==1 and s.Volume>EPS,'invalid solid')

def read_base(name):
    stem='underfloor-'+name
    m=json.loads((BASE/(stem+'.manifest.json')).read_text())
    for f in m['files'].values():
        check(hashlib.sha256((BASE/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path'])
    doc=App.openDocument(str(BASE/m['files']['cad']['path']))
    ss={o.Name:o.Shape.copy() for o in doc.Objects}
    App.closeDocument(doc.Name)
    step=Part.read(str(BASE/m['files']['step']['path']))
    for n,s in ss.items(): compare_geometry(s,step.Solids,n)
    return ss

def compare_geometry(s, matches, tag):
    hits=[t for t in matches if all(equal(a,b) for a,b in zip(limits(s),limits(t)))]
    check(len(hits)==1,tag+' unique bounds')
    t=hits[0]
    solid(t)
    check(equal(s.Volume,t.Volume) and equal(s.common(t).Volume,s.Volume),tag+' BRep overlap')

def measure(ss):
    faces={}
    intersections=[]
    for (a,s),(b,t) in itertools.combinations(ss.items(),2):
        l,m=limits(s),limits(t)
        if any(max(l[d],m[d])>min(l[d+3],m[d+3])+EPS for d in range(3)): continue
        vol=s.common(t).Volume
        if vol>EPS:
            intersections.append((a,b,vol)); continue
        if s.distToShape(t)[0]>EPS: continue
        area=sum(f.common(g).Area for f in s.Faces for g in t.Faces if f.BoundBox.intersect(g.BoundBox))
        if area>EPS: faces[a+'→'+b]=area
    return dict(members=len(ss),pairs=len(ss)*(len(ss)-1)//2,face_contacts=faces,intersections=intersections)

def saddle(base,width=141,offset=0):
    raised=base.fuse(box(-1050+offset,-110,3060,2100,220,60))
    for x in D['joist_centres_x_mm']:
        raised=raised.cut(box(x-width/2+offset,-110,3060,width,220,60))
    return raised.removeSplitter()

def assembly(ss,mode):
    out={n:s.copy() for n,s in ss.items()}
    if mode in ('C2','C4'):
        for n,s in out.items():
            if n.startswith('Girder_'):
                dy=s.BoundBox.YMin+110
                b=s.copy(); b.translate(V(0,-dy,0))
                s=saddle(b);s.translate(V(0,dy,0));out[n]=s
    if mode in ('C1','C4'):
        for direction,beam,extension in [('S','Beam_S',-945),('N','Beam_N',900)]:
            for tag,x in zip('WCE',D['joist_centres_x_mm']):
                tongue=box(x-70,extension,3180,140,45,60)
                pocket=box(x-70.5,extension-(.5 if direction=='S' else 0),3180,141,45.5,60)
                out[beam]=out[beam].cut(pocket).removeSplitter()
                j='Joist_'+tag
                out[j]=out[j].fuse(tongue).removeSplitter()
    if mode=='C3':
        for n,x in [('Block_W',-829.5),('Block_E',70.5)]:
            out[n]=box(x,-110,3060,759,220,60)
    return out

def probes(ss):
    support={n:s for n,s in ss.items() if not n.startswith(('Joist','Floor'))}
    rows=[]
    for n in ('Joist_W','Joist_C','Joist_E'):
        j=ss[n]
        b=limits(j)
        for mode,values in [('roll-deg',[-2,-1,-.5,-.1,.1,.5,1,2]),
                            ('lateral-mm',[-2,-1,-.5,-.1,.1,.5,1,2]),
                            ('axial-mm',[-2,-1,-.5,-.1,.1,.5,1,2]),('uplift-mm',[1,60,61,150])]:
            for x in values:
                moved=j.copy()
                if mode=='roll-deg':
                    # Roll about the bottom toe that stays on the girder; no artificial penetration.
                    moved.rotate(V(b[3] if x>0 else b[0],0,b[2]),V(0,1,0),x)
                else:
                    moved.translate(V(*[x if a==mode else 0 for a in ('lateral-mm','axial-mm','uplift-mm')]))
                actual={}
                for k,s in support.items():
                    if not moved.BoundBox.intersect(s.BoundBox): continue
                    vv=moved.common(s).Volume
                    if vv>EPS: actual[k]=vv
                rows.append(dict(joist=n,mode=mode,displacement=x,volumes_mm3=actual))
    return rows

def by(rows,mode,x,member):
    return [r for r in rows if r['mode']==mode and equal(r['displacement'],x) and
            member in r['volumes_mm3']]

def out_model(name, ss):
    doc=App.newDocument('Wave10')
    for n,s in ss.items():
        solid(s)
        o=doc.addObject('Part::Feature',n);o.Shape=s;o.Label=n
    doc.recompute()
    fc,st=OUT/(name+'.FCStd'),OUT/(name+'.step')
    doc.saveAs(str(fc));Part.export(doc.Objects,str(st));App.closeDocument(doc.Name)
    # STEP record separators are preserved; remove only exporter line-end padding.
    st.write_bytes(b'\n'.join(row.rstrip(b' \t\r') for row in st.read_bytes().splitlines())+b'\n')
    doc=App.openDocument(str(fc));read={o.Name:o.Shape.copy() for o in doc.Objects};App.closeDocument(doc.Name)
    check(set(read)==set(ss),'FCStd members')
    step=Part.read(str(st));check(len(step.Solids)==len(ss),name+' STEP count')
    for n,s in ss.items():
        compare_geometry(s,[read[n]],name+'/'+n+'/FCStd')
        compare_geometry(s,step.Solids,name+'/'+n+'/STEP')
    mesh={}
    for n,s in read.items():
        vs,fs=s.tessellate(.01)
        mesh[n]={'points_m':[[c/1000 for c in v] for v in vs],'triangles':fs,'bounds_m':[c/1000 for c in limits(s)]}
    (OUT/(name+'.mesh-transfer.json')).write_text(json.dumps(mesh))

def insertion(ss):
    # Explicit floor-removed vertical assembly path. Bound by all obstructions
    # being vertical extrusions ending no higher than the underside of the joist tabs.
    joists={n:s for n,s in ss.items() if n.startswith('Joist')}
    fixed={n:s for n,s in ss.items() if not n.startswith(('Floor','Joist'))}
    for gap in [0,.1,1,15,30,59.9,60,61,180]:
        for n,s in joists.items():
            q=s.copy();q.translate(V(0,0,gap))
            for k,t in fixed.items():
                check(q.common(t).Volume<EPS,f'insertion {n}/{k}: {gap}')
    return dict(direction='+Z and reverse',floorboards_removed=True,samples_mm=[0,.1,1,15,30,59.9,60,61,180])

def main():
    OUT.mkdir(parents=True,exist_ok=False)
    one=read_base('one');two=read_base('two');step=read_base('slope')
    check([len(one),len(two),len(step)]==[20,36,20],'baseline counts')
    check(max(limits(s)[5] for s in one.values())==3300,'baseline floor top')
    comparison={mode:assembly(one,mode) for mode in ['C0','C1','C2','C3','C4']}
    summary={}
    for mode,ss in comparison.items():
        m=measure(ss)
        check(not m['intersections'],mode+' nominal overlaps')
        m['probes']=probes(ss)
        m['insertion']=insertion(ss)
        m['changed_volume_mm3']={n:s.Volume-(one[n].Volume if n in one else 0) for n,s in ss.items()
                                 if n not in one or not equal(s.Volume,one[n].Volume)}
        summary[mode]=m
        if mode!='C0': out_model('joist-'+mode.lower(),ss)
    for role,source in [('two',two),('slope',step)]:
        ss=assembly(source,'C2');m=measure(ss)
        check(not m['intersections'] and max(limits(s)[5] for s in ss.values())==3300,role)
        summary[role]=m
        out_model('joist-'+role,ss)
    s=comparison['C2']['Girder_C'].copy();s.translate(V(1050,110,-2820))
    out_model('joist-saddle',{'Girder_Saddle':s})
    c2=summary['C2']['probes'];c0=summary['C0']['probes']
    c3=comparison['C3']
    shifted={n:s.copy() for n,s in c3.items()}
    for n,s in shifted.items():
        if n.startswith(('Joist','Block')):
            s.translate(V(2,0,0))
    c3_moving=measure(shifted)
    check(not c3_moving['intersections'],'free C3 set unexpectedly grounded')
    for v in [-1,1]:
        check(len(by(c2,'roll-deg',v,'Girder_C'))==3,'missed roll on saddle')
        check(not by(c0,'roll-deg',v,'Girder_C'),'C0 supported toe confounds roll')
        check(len(by(c2,'lateral-mm',v,'Girder_C'))==3,'missed lateral on saddle')
        check(not by(c2,'uplift-mm',abs(v),'Girder_C'),'unjustified uplift capture')
    check(not by(c2,'roll-deg',.1,'Girder_C'),'nominal seat falsely restrained')
    injected={
      'missing-cheeks':measure({**comparison['C2'],'Girder_C':one['Girder_C']}),
      'narrow-slot-139':measure({**comparison['C2'],'Girder_C':saddle(one['Girder_C'],139)}),
      'offset-slot-1mm':measure({**comparison['C2'],'Girder_C':saddle(one['Girder_C'],141,1)}),
      'widened-slot-145':probes({**comparison['C2'],'Girder_C':saddle(one['Girder_C'],145)}),
    }
    check(not by(injected['widened-slot-145'],'roll-deg',1,'Girder_C'),'widened-slot fault not reducing restraint')
    check(injected['narrow-slot-139']['intersections'] and injected['offset-slot-1mm']['intersections'],'fit faults missed')
    check(not any('Girder_C' in k and 'Joist' in k for k in injected['missing-cheeks']['face_contacts']
                  if injected['missing-cheeks']['face_contacts'][k]!=30800),'missing-shoulder spec incorrect')
    for n in ['Joist_W','Joist_C','Joist_E']:
        check(equal(summary['C2']['face_contacts'][n+'→Girder_C'],30800),'vertical contact not preserved')
    # Compare sections using a 1 mm slice away from any edge or pocket boundary.
    sections={}
    for mode in ['C0','C1','C2','C4']:
        for n,x in [('Beam_S',0),('Girder_C',0),('Girder_C',450)]:
            s=comparison[mode][n]
            sections[f'{mode}/{n}/{x}']=s.common(box(x-.5,-2000,0,1,4000,4000)).Volume
    check(equal(sections['C0/Girder_C/0'],52800) and equal(sections['C2/Girder_C/0'],52800),'seat net section')
    check(equal(sections['C1/Beam_S/0'],69270),'end pocket net section')
    reduced=comparison['C2']['Girder_C'].cut(box(-1051,-111,2819,2102,222,6))
    reduced_section=reduced.common(box(-.5,-2000,0,1,4000,4000)).Volume
    check(reduced_section<52800 and equal(reduced_section,51700),'over-cut did not reject section contract')
    # For the annotated static comparison only: 1 kN, ideal rigid unilateral bearing,
    # no tensile resistance, wedges, floor fastenings or friction in the load path.
    ideal_static=[
      dict(load='deck-center',point_xy_mm=[0,0],assumed_force_N=1000,
           path=['floor','joist','central girder','central post','support'],
           note='load projection within modeled joist and girder bearing'),
      dict(load='mid-deck side edge',point_xy_mm=[1200,0],assumed_force_N=1000,
           moment_about_outer_joist_centre_Nm=300.,moment_about_near_edge_of_bearing_Nm=230.,
           note='floorboard-to-joist fastening UNKNOWN; cannot assert torque delivered to joist'),
      dict(load='end of joist centreline',point_xy_mm=[0,900],assumed_force_N=1000,
           pitch_moment_about_central_bearing_edge_Nm=790.,
           note='pitch about X, not roll about Y; Wave9/selected C2 has no added joist end bearing'),
      dict(load='deck corner',point_xy_mm=[1200,1200],assumed_force_N=1000,
           path=['end board','perimeter beam','corner column','support'],
           note='on support footprint boundary in ideal model; no reserve or certified load limit')]
    (OUT/'native-report.json').write_text(json.dumps(dict(freecad=App.Version()[:3],baseline=D['baseline_commit'],
      history='UNKNOWN',real_strength='UNKNOWN',models=summary,negative_controls=injected,sections_mm2=sections,
      over_cut_section_mm2=reduced_section,c3_group_displaced_2mm=c3_moving,ideal_static=ideal_static),indent=2)+'\n')
    print(json.dumps({k:{'members':v['members'],'pairs':v['pairs'],'contacts':len(v['face_contacts'])}
                      for k,v in summary.items()}))

if __name__=='__main__': main()
