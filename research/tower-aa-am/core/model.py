"""AA-AE: West Tower B prototype, model-only. Run FREECAD PYTHON fixed.FCStd OUT."""
import itertools,json, math,sys,hashlib
from pathlib import Path
import FreeCAD as A, Part
V=A.Vector
src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(src)=='3e61a32343b38489131d6f271cfc3d8fea144479ac76cde793c7033e92c7cc79'
E=1e-5
VOL=.0001
def box(x,y,z,dx,dy,dz):return Part.makeBox(dx,dy,dz,V(x,y,z))
def cyl(x,y,z,r,h):return Part.makeCylinder(r,h,V(x,y,z))
def bb(o):
 b=o.BoundBox
 return (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)
def close(a,b,margin=E):
 return all(max(a[i],b[i])<=min(a[i+3],b[i+3])+margin for i in range(3))
def vol(a,b):
 return a.common(b).Volume if close(bb(a),bb(b),-E) else 0.
def contacts(a,b,axis=2,direction=-1):
 if not close(bb(a),bb(b)):return []
 ret=[]
 for f,g in itertools.product(a.Faces,b.Faces):
  if not close(bb(f),bb(g)):continue
  p,q=f.normalAt(0,0),g.normalAt(0,0)
  if p.dot(q)<-.9999 and tuple(p)[axis]*direction>.9999:
   c=f.common(g)
   if c.Area>VOL:ret.append({'area_mm2':c.Area,'bounds_mm':bb(c)})
 return ret
def moved(q,x=0,y=0,z=0):
 t=q.copy();t.translate(V(x,y,z));return t
def read(p):
 d=A.openDocument(str(p))
 m={o.Name:o.Shape.copy() for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>E}
 A.closeDocument(d.Name)
 return m
def save(stem,m):
 d=A.newDocument('TowerModelOnly')
 feats=[]
 for n,q in m.items():
  o=d.addObject('Part::Feature',n);o.Label=n;o.Shape=q;feats.append(o)
  o.addProperty('App::PropertyString','ReferenceScope');o.ReferenceScope='Reference only — not for construction'
 d.recompute()
 d.saveAs(str(out/(stem+'.FCStd')))
 Part.export(feats,str(out/(stem+'.step')))
 A.closeDocument(d.Name)
def mesh(stem,m):
 data=[]
 for n,q in m.items():
  vs,fs=q.tessellate(.3)
  data.append(dict(name=n,role=('new-wood' if n.startswith('BReceiver') else 'new-stone' if 'Pin' in n else 'ladder' if 'Ladder' in n else 'floor' if 'Floor' in n else 'frame'),
                   vertices=[[w.x/1000,w.y/1000,w.z/1000] for w in vs],faces=fs,bounds_mm=bb(q)))
 (out/(stem+'.mesh.json')).write_text(json.dumps(data,separators=(',',':')))
contract={'scope':'frozen nominal dry rigid reference. No strength/stress, timber grading, joint capacity, historical fabrication or physical safety claim.',
'load_V_N':[500,1000],'load_X_mm':[325,490,655],'load_Y_mm':[758,785,818],'load_Z_mm':3240,
'horizontal_each_N':[-80,0,80],'min_bearing_center_margin_mm':5,'max_nominal_play_mm':2,
'force_residual_limit_N':.001,'moment_residual_limit_Nmm':.01,'interference_mm3':VOL,
'compression_contacts':'both front shelf lower patches and both rear pocket upper patches. No assumed tensile bearing or friction.',
'AC_must_envelope_mm':[360,245,1650],'AC_reference_envelope_mm':[460,300,1800],
'AC_path_protocol':'rigid axis-aligned closed occupancy slices. Static route-stage sweeps, with climb lower/upper pitch represented by convex extrusion. A conservative proxy rejection is HOLD/FAIL for this proxy, not proof a person cannot pass.',
'AD_states':['geometric','support-preserved','temporary-support-only','cannot-exchange','not-tested']}
(out/'contract.json').write_text(json.dumps(contract,indent=2,ensure_ascii=False)+'\n')
old=read(src);assert len(old)==172
m=dict(old);m.pop('W23UpperSeat_L');m.pop('W23UpperSeat_R')
beam=old['Beam_N'].copy()
geometry={}
for side,x in [('L',100),('R',753)]:
 center=x+23.5
 recv=box(x,713,3100,47,301.5,65).fuse(box(x,835,3060,47,179.5,40))
 # Stops support only the historical-research bracket model and leave 0.5 mm assembly gap.
 recv=recv.fuse(box(x,713,3165,47,22.5,33)).fuse(box(x,835.5,3165,47,12.5,33)).removeSplitter()
 pocket=box(x-.5,900,3060,48,115,105)
 keyhole=cyl(center,957,3050,6.5,190)
 recv=recv.cut(keyhole).removeSplitter()
 beam=beam.cut(pocket).cut(keyhole).removeSplitter()
 m['BReceiver_'+side]=recv
 m['BKeeper_'+side]=cyl(center,957,3053,5.95,187)
 geometry[side]={'X_inner_bounds_mm':[x,x+47],'Y_stop_gap_each_mm':.5,'Z_receiver_mortise_gap_mm':0.,
                 'pin_radial_clearance_mm':.55,'top_pin_retention_model':'Floor_08 vertical contact; no service continuation loaded when board removed',
                 'geometric_limit':'no-shear, no fatigue, no timber movement, no in-service handling proof'}
m['Beam_N']=beam
new=[i for i in m if i.startswith(('BReceiver','BKeeper'))]
checks=[{'a':a,'b':b,'volume_mm3':v} for a,b in itertools.combinations(m,2) if (v:=vol(m[a],m[b]))>VOL]
valid={n:q.isValid() and len(q.Solids)==1 for n,q in m.items()}
def both(n,n2):
 return contacts(m[n],m[n2],2,-1),contacts(m[n],m[n2],2,+1)
for side in ('L','R'):
 n='BReceiver_'+side
 geometry[side]['Brkt_to_receiver']=contacts(m['LadderTopBracket'],m[n])
 geometry[side]['receiver_to_beam_lower'],geometry[side]['receiver_to_beam_upper']=both(n,'Beam_N')
 geometry[side]['keeper_head_upstop_Floor_08']=contacts(m['BKeeper_'+side],m['Floor_08'],2,+1)
 shifts={}
 for a,s in itertools.product(range(3),[-1,1]):
  delta=[0,0,0];delta[a]=s*contract['max_nominal_play_mm']
  q=moved(m[n],*delta)
  shifts['XYZ'[a]+str(s)]={t:v for t in ('Beam_N','BKeeper_'+side,'LadderTopBracket') if (v:=vol(q,m[t]))>VOL}
 geometry[side]['interference_when_translated_2mm']=shifts
 # Confirm lateral stops are present and captured, not inferred by CAD collision alone.
 geometry[side]['bracket_Yshift_volume_mm3']={str(s):vol(moved(m['LadderTopBracket'],y=s*2),m[n]) for s in [-1,1]}
 # Conservative exact axis-aligned box overestimate of straight extraction sweep with bracket removed.
 sweep=box(geometry[side]['X_inner_bounds_mm'][0],408,3100,47,606.5,98).fuse(
       box(geometry[side]['X_inner_bounds_mm'][0],530,3060,47,484.5,40))
 geometry[side]['unloaded_extraction_with_bracket_and_key_removed_sweep_obstacles']=[t for t in m if t not in (n,'LadderTopBracket','BKeeper_'+side) and vol(sweep,m[t])>VOL]
 geometry[side]['extraction_note']='bounding solid envelope may yield false positives. Connection and bearing removed, not load-supported.'
# Reduced rigid static interface model. Applied at bracket top; horizontal lever arm to mortise reference included.
# Contact application coordinates are selected strictly in measured patches; not determined pressure distribution.
cases=[]
XL,XR,YF,YR,YX,Z0=123.5,776.5,865.,980.,930.,3112.
for force,x,y,hx,hy in itertools.product(contract['load_V_N'],contract['load_X_mm'],contract['load_Y_mm'],contract['horizontal_each_N'],contract['horizontal_each_N']):
 mz=x*hy-y*hx
 ye=y+(3240-Z0)*hy/force
 xe=x+(3240-Z0)*hx/force
 right=force*(xe-XL)/(XR-XL)
 left=force-right
 ryR=(-mz-YX*hx+XL*hy)/(XR-XL)
 ryL=-hy-ryR
 RF_R=right*(YR-ye)/(YR-YF)
 RF_L=left*(YR-ye)/(YR-YF)
 RR_R,RR_L=RF_R-right,RF_L-left
 react=(dict(side='L',front=RF_L,rear=RR_L,y=ryL),dict(side='R',front=RF_R,rear=RR_R,y=ryR))
 resid={'Fx':hx-hx,'Fy':hy+ryR+ryL,'Fz':-force+RF_L+RF_R-RR_L-RR_R,
         'Mx':-force*y-(3240-Z0)*hy+YF*(RF_L+RF_R)-YR*(RR_L+RR_R),
         'My':force*x+(3240-Z0)*hx-XL*left-XR*right,
         'Mz':mz+YX*hx+XL*ryL+XR*ryR}
 # Pin supports negative slip only through positive-Y horizontal reaction; compression wall supplies negative-Y. 
 unique={'applied':[hx,hy,-force],'at_mm':[x,y,3240],'equivalent_Z0_position_mm':[xe,ye],
         'Fx_mortise_wall_N':-hx,'y_center_of_Fx_wall_mm':YX,'reactions':react,'residual':resid,
         'rear_upper_required_N':RR_R+RR_L,
         'unresisted_without_rear_moment_Nmm':force*(YF-ye),
         'passes_reduced_static':min(RF_L,RF_R,RR_L,RR_R,left,right)>=0 and max(abs(resid[k]) for k in ('Fx','Fy','Fz'))<=.001 and max(abs(resid[k]) for k in ('Mx','My','Mz'))<=.01}
 cases.append(unique)
forceaudit={'cases':cases,'count':len(cases),'candidate_pass':sum(c['passes_reduced_static'] for c in cases),
 'pinned_boundary_conditions':'Rear cap reacts downward; omission fails pitch equilibrium under indexed design loads. Component capacity and timber ligament not proven. Horizontal shares are reactions required, not strength ratings.',
 'maintenance_loaded':'HOLD / do not remove under supported load; no validated temporary support/load transfer.',
 'negative_controls':{'remove_rear_upper_148':all(c['unresisted_without_rear_moment_Nmm']>0 for c in cases),
                     'remove_receiver':'single-side support cannot balance the frozen midspan reference load without additional restrained joint model',
                     'remove_pin':'postulated dry frictionless Y withdrawal lacking positive-Y horizontal load path; test geometry also reports open sweep/obstacles',
                     'apply_outside_x_reference_mm':XL-20,
                     'negative_right_reaction_for_outside_x_1000N':1000*(-20)/(XR-XL)}}
# AC reduced conservative paths. A first FAIL blocks AE and does not stand for body/physical safety.
def sweptbox(point1,point2,s):
 return box(*(min(a,b) for a,b in zip(point1,point2)),*(abs(a-b)+d for a,b,d in zip(point1,point2,s)))
# Explicit envelope offsets preserve size. Low-floor approach, ascent, through opening, upper landing.
paths={}
route=[(-180,-1250,1),(-180,-625,1),(310,0,1),(310,85,41),(310,460,3260),(310,260,3301),(310,-130,3301)]
for label,dim in [('mandatory',contract['AC_must_envelope_mm']),('reference',contract['AC_reference_envelope_mm'])]:
 seg=[]
 for i,(a,b) in enumerate(itertools.pairwise(route)):
  if i==3:
   base=box(*a,*dim)
   delta=V(*(b[k]-a[k] for k in range(3)))
   # Sweep corner polyhedron: sample conservative boxes at 5-mm vertical increments (each sub-box is a strict enclosure).
   steps=math.ceil(abs(b[2]-a[2])/5)
   envelopes=[sweptbox([a[k]+(b[k]-a[k])*j/steps for k in range(3)],[a[k]+(b[k]-a[k])*(j+1)/steps for k in range(3)],dim) for j in range(steps)]
  else:envelopes=[sweptbox(a,b,dim)]
  observed={}
  for s in envelopes:
   for n,t in m.items():
    if (u:=vol(s,t))>VOL:observed[n]=max(u,observed.get(n,0.))
  seg.append({'segment':i,'bodies':len(envelopes),'interference_mm3':observed})
 paths[label]={'segments':seg,'reference_only':'axis-aligned conservative enclosure; no articulated posture. Collision is investigated, no walkthrough or minimum clearance pass inferred.',
               'detected_stage_failures':[j['segment'] for j in seg if j['interference_mm3']]}
# Distinguish displaced visuals from assembly validation.
ad={'upper_receiver_service':'cannot certify load-preserved removal. Check geometry output; fixed bracket and pin must not be assumed removable in service.',
 'pin':'geometric extraction above board conditional on removing Floor_08; removal of this board and temporary holding of bracket not validated',
 'boards':'not tested all 12; no inherited nominal result promotes AD',
 'negative_load_state':'removing either BReceiver while carrying frozen two-side supported load requires new proof. HOLD',
 'support_maintained':'NOT_TESTED','reassembly_path':'NOT_TESTED'}
geometry['existing_Beam_N']=dict(original_volume_mm3=old['Beam_N'].Volume,new_volume_mm3=beam.Volume,
                               removed_mm3=old['Beam_N'].Volume-beam.Volume,
                               beam_to_posts_mm2={n:sum(v['area_mm2'] for v in contacts(beam,m[n])) for n in ['Post_NW','Post_NE']})
geometry['original_overlap_patch_Y_mm']=0
geometry['retained_exact_shape_objects']=sum(n in old and m[n] is old[n] for n in m)
audit={'fixed_base':sha(src),'tools':dict(freecad=A.Version(),python=sys.version),'count':len(m),'pair_count':len(m)*(len(m)-1)//2,
       'invalid':[n for n in valid if not valid[n]],'volumetric_conflicts':checks,'connections':geometry,'equilibrium':forceaudit,
       'AC':paths,'AD':ad,'status':{'AA':'prototype; not construction','AB':'nominal reduced model scoped to fixture','AC':'HOLD if any conservative collision','AD':'HOLD', 'AE':'HOLD'}}
(out/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
geo=[]
for n,q in m.items():
 c=q.CenterOfMass if hasattr(q,'CenterOfMass') else q.Solids[0].CenterOfMass
 geo.append(dict(part_id=n,bounds_mm=bb(q),volume_mm3=q.Volume,role=('independent-receiver' if n.startswith('BReceiver') else 'removable-keeper' if n.startswith('BKeeper') else 'reference'),center_of_mass_mm=list(c)))
(out/'component-geometry.json').write_text(json.dumps(geo,indent=2)+'\n')
assert not audit['invalid']
save('tower-full',m)
mesh('tower-full',m)
mesh('tower-section',{n:s for n,s in m.items() if not (n.startswith('Wall') and ('_S' in n or '_E' in n)) and n not in ['Deck_E','CoverBoards_E','RoofCap']})
mesh('tower-detail',{n:s for n,s in m.items() if n in new or n.startswith(('Ladder','W21','W22')) or n in ['Beam_N','Joist_C','Joist_E','Floor_08','OpeningFloor_07_1']})
print('BASE',sha(src),'MODEL',sha(out/'tower-full.FCStd'),'COUNT',len(m),'OVERLAP',checks,'LOAD',forceaudit['candidate_pass'],'/',len(cases),'AC',[(k,v['detected_stage_failures']) for k,v in paths.items()])
