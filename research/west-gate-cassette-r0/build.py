"""Reference-only CAD for flat-datum maintenance geometry; not lifting equipment."""
import hashlib,itertools,json,math,sys
from pathlib import Path
import FreeCAD as A, Part, Import
from FreeCAD import Vector as V

SRC,OUT=[Path(x).resolve() for x in sys.argv[1:]]
OUT.mkdir(exist_ok=True,parents=True)
EPS=1e-5
def B(x,y,z,w,d,h):return Part.makeBox(w,d,h,V(x,y,z))
def key(x,y,z):return Part.makeCylinder(8,6,V(x+65,y+50,z))
def bounds(s):
 b=s.BoundBox
 return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
def overlap(a,b):
 p,q=bounds(a),bounds(b)
 if any(min(p[i+3],q[i+3])-max(p[i],q[i])<EPS for i in range(3)):return 0
 return a.common(b).Volume
def faces(obj,z):
 return [f for f in obj.Faces if max(abs(v-z) for v in (f.BoundBox.ZMin,f.BoundBox.ZMax))<EPS]
def contact(a,b,z):
 return sum(f.common(g).Area for f in faces(a,z) for g in faces(b,z))
def translation(a,x=0,y=0,z=0):
 a=a.copy();a.translate(V(x,y,z));return a
def set_support(x,y,end,shim):
 # Socketed CAD-only registration, with model clearance. No strength certification.
 z=-80-shim; core=62 if end==22 else 462
 base=B(x,y,z,130,100,20).fuse(key(x,y,z+20)).removeSplitter()
 def body(start,height,spigot):
  blank=B(x,y,start,130,100,height)
  if spigot:blank=blank.fuse(key(x,y,start+height))
  socket=Part.makeCylinder(8.25,6.25,V(x+65,y+50,start))
  return blank.cut(socket).removeSplitter()
 s={'base':base}
 z+=20
 if shim:
  s['cassette']=body(z,shim,True);z+=shim
 s['core']=body(z,core,True)
 s['cap']=body(z+core,20,False)
 assert abs(z+core+20-end)<EPS
 return s

def read(path):
 d=A.openDocument(str(path))
 try:return {x.Label:x.Shape.copy() for x in d.Objects}
 finally:A.closeDocument(d.Name)
def save(name,parts):
 d=A.newDocument('GateServiceRef')
 for k,s in parts.items():
  assert len(s.Solids)==1 and s.isValid(),k
  o=d.addObject('Part::Feature','Member');o.Label=k;o.Shape=s
 d.recompute();native=OUT/(name+'.FCStd');step=OUT/(name+'.step')
 d.saveAs(str(native));Import.export(d.Objects,str(step));A.closeDocument(d.Name)
 rr=read(native)
 assert rr.keys()==parts.keys()
 for k,v in rr.items():assert abs(v.Volume-parts[k].Volume)<.001
 rs=Part.read(str(step));assert len(rs.Solids)==len(parts) and abs(rs.Volume-sum(s.Volume for s in parts.values()))<1
 data={}
 for k,s in parts.items():
  p,f=s.tessellate(.5)
  data[k]={'vertices':[[round(c,5) for c in v] for v in p],'faces':f,'bounds_mm':bounds(s)}
 return data

def mechanics(r):
 force=r['gravity_kN']*1e3;horizontal=r['reference_force_1_698m_kN']*1e3
 # Parametric stress proxy only: independent non-design examples, not as-built ratios.
 cases=[]
 for d in (40,50,60):
  for lever in (10,25,40):
   cases.append({'example_d_mm':d,'example_lever_mm':lever,'single_shear_avg_MPa':horizontal/(math.pi*d*d/4),'simple_cantilever_surface_MPa':32*horizontal*lever/(math.pi*d**3)})
 return {'mass_kg':r['mass_kg'],'vertical_kN':r['gravity_kN'],'horizontal_each_kN':r['reference_force_1_698m_kN'],'nominal_areas_mm2':r['vertical_mm2'],'average_pressure_MPa':r['pressures_MPa'],'wood_patch_25_50_75pct_pressure_MPa':{str(p):force/(r['vertical_mm2'][1]*p) for p in (.25,.50,.75)},'hypothetical_pin_sweep':cases,'retainer_not_load_rated':True}

report={'scope':'Closed rigid digital service moment; flat artificial datum, not ground placement or actual heavy-gate maintenance. No material qualification or restraint proof.','widths':{},'faults':[]}
dims={};geom={};values=json.loads((SRC/'measurements.json').read_text())
for width in (4200,4600):
 path=SRC/f'{width}-service.FCStd';old=read(path)
 pads={k:v for k,v in old.items() if k.startswith('L-support-')}
 scene={k:v for k,v in old.items() if k not in pads}
 assert len(scene)==47 and len(pads)==4
 report['widths'][str(width)]={'input_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'prior_mechanics':mechanics(values[str(width)]['sides']['L']),'variants':[]}
 for shim in (0,20,40):
  parts={};rows=[]
  for k,s in pads.items():
   x,y,_,_,_,end=bounds(s)
   pp=set_support(x,y,end,shim)
   support=sorted(pp.keys(),key=lambda k:bounds(pp[k])[2])
   areas=[contact(pp[a],pp[b],max(v.BoundBox.ZMin for v in (pp[a],pp[b]))) for a,b in zip(support,support[1:])]
   leaf='L-R01' if end==422 else 'board group'
   touched={n:contact(pp['cap'],a,end) for n,a in scene.items() if n=='L-R01' or n.startswith('L-B')}
   touched={n:a for n,a in touched.items() if a>EPS}
   assert min(areas)>12000 and sum(touched.values())>=10999.99,(width,k,areas,touched)
   assert pp['base'].BoundBox.ZMin==-80-shim
   rows.append({'pad':k,'top_mm':end,'contact_members':touched,'support_interfaces_mm2':areas,'datum_mm':-80-shim})
   parts|={k+'-'+n:b for n,b in pp.items()}
  pairs=[(a,b,overlap(sa,sb)) for (a,sa),(b,sb) in itertools.combinations(parts.items(),2)]
  pairs.extend((a,b,overlap(sa,sb)) for a,sa in parts.items() for b,sb in scene.items())
  assert not [p for p in pairs if p[2]>.001],[(a,b,v) for a,b,v in pairs if v>.001]
  report['widths'][str(width)]['variants'].append({'shim_mm':shim,'datum_mm':-80-shim,'pad_rows':rows,'total_parts':len(parts),'checked_pairs':len(pairs),'positive_overlap':0})
  if shim==20:
   geom[f'{width}-assembly']=save(f'{width}-assembly',scene|parts)
   # Independent defect controls at same frozen coordinate system.
   base=parts['L-support-1-base'];cass=parts['L-support-1-cassette'];core=parts['L-support-1-core'];cap=parts['L-support-1-cap'];rail=scene['L-R01']
   raw={'cap_floating_1mm_contact_area':contact(translation(cap,z=-1),rail,422),
        'cassette_missing_gap_mm':base.distToShape(core)[0],
        'offset_registration_overlap_mm3':overlap(translation(cass,x=1),base),
        'cap_too_high_overlap_mm3':overlap(translation(cap,z=1),rail)}
   assert raw['cap_floating_1mm_contact_area']==0 and raw['cassette_missing_gap_mm']>0 and raw['offset_registration_overlap_mm3']>0 and raw['cap_too_high_overlap_mm3']>0,raw
   report['faults'].append({'width_mm':width,**raw})
   dim={}
   for a,b in parts.items():
    if a.startswith(('L-support-1','L-support-3')):
     name=a.replace('L-support-1','rail').replace('L-support-3','board')
     px,py,pz,*_=bounds(b)
     q=translation(b,-px,-py,-pz)
     dim[name]=q
   dims[str(width)]=dim
# Exploded detail, from exact same separate solids, CAT.
pieces=dims['4200'];order=['base','cassette','core','cap'];exploded={}
for col,typ in enumerate(('rail','board')):
 z=0
 for code in order:
  k=typ+'-'+code;b=pieces[k]
  exploded[k]=translation(b,x=col*200,z=z)
  z=b.BoundBox.ZMax+z+40
geom['support-exploded']=save('support-exploded',exploded)
# Two-pad rejection comes from actual prior fixed CAD mechanics note: rear footprint starts Y=138.
for width in (4200,4600):
 r=values[str(width)]['sides']['L'];cx,cy,cz=r['center_mm'];m=report['widths'][str(width)]
 old=read(SRC/f'{width}-service.FCStd');sl=[bounds(s) for k,s in old.items() if k.startswith('L-support-')]
 m['projected_inside_convex_footprint']=min(p[0] for p in sl)<cx<max(p[3] for p in sl) and min(p[1] for p in sl)<cy<max(p[4] for p in sl)
 m['projected_inside_rear_only']=min(p[0] for p in sl[:2])<cx<max(p[3] for p in sl[:2]) and min(p[1] for p in sl[:2])<cy<max(p[4] for p in sl[:2])
 assert m['projected_inside_convex_footprint'] and not m['projected_inside_rear_only']
(OUT/'measurements.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
(OUT/'geometry.json').write_text(json.dumps(geom,separators=(',',':')))
print('VALIDATED: 6 nominal combinations; 8 injected geometric faults; 3 FCStd + STEP reread',flush=True)
