"""FreeCAD M2 + separately parameter-generated M3. Reference geometry only."""
import FreeCAD as A, Part, Import, struct, json, pathlib, itertools, sys, datetime, platform
OUT=pathlib.Path(__file__).resolve().parent
NATIVE='FCStd'
def f(q): return float(getattr(q,'Value',q))
def bounds(s):
 b=s.BoundBox
 return [getattr(b,axis+edge) for edge in ('Min','Max') for axis in 'XYZ']
def sheet(d, rows):
 s=d.addObject('Spreadsheet::Sheet','Params')
 s.setColumnWidth('A',180); s.setColumnWidth('B',130)
 for n,(key,value) in enumerate(rows.items(),1):
  s.set('A'+str(n),key);s.set('B'+str(n),str(value)+' mm');s.setAlias('B'+str(n),key)
 return s
def expr(o,name,v):
 if isinstance(v,str): o.setExpression(name,v)
 else: setattr(o,name,v)
def box(d,n,l,w,h,x,y,z):
 o=d.addObject('Part::Box',n)
 for k,v in zip(['Length','Width','Height','Placement.Base.x','Placement.Base.y','Placement.Base.z'],[l,w,h,x,y,z]):
  expr(o,k,v if isinstance(v,str) else str(v)+' mm')
 return o
def cut(d,n,b,t):
 o=d.addObject('Part::Cut',n);o.Base=b;o.Tool=t
 for v in [b,t]:
  if v.ViewObject:v.ViewObject.Visibility=False
 return o
def fuse(d,n,b,t):
 o=d.addObject('Part::Fuse',n);o.Base=b;o.Tool=t;o.Refine=True
 for v in [b,t]:
  if v.ViewObject:v.ViewObject.Visibility=False
 return o
def cy(d,n,r,l,x,z,y):
 o=d.addObject('Part::Cylinder',n)
 o.Placement=A.Placement(A.Vector(0,0,0),A.Rotation(A.Vector(1,0,0),-90))  # +Y bore axis
 for k,v in zip(['Radius','Height','Placement.Base.x','Placement.Base.z','Placement.Base.y'],[r,l,x,z,y]):
  expr(o,k,v if isinstance(v,str) else str(v)+' mm')
 return o
M2REF=dict(Span=2100,PostWidth=180,BeamWidth=150,BeamDepth=165,RootWidth=75,RootDepth=80,RootLength=62,FitGap=2,PinDiameter=18)
M2N=['LeftPost','RightPost','MainBeam','PinLeft','PinRight','FixedPin']
def make2(params):
 d=A.newDocument('Module_M2'); s=sheet(d,params)
 post='Params.PostWidth'; bw='Params.BeamWidth'; bd='Params.BeamDepth'; rw='Params.RootWidth'; rh='Params.RootDepth'; rl='Params.RootLength'; g='Params.FitGap'
 x1=f'{post}/2'; x2=f'Params.Span-{post}/2'; z0='1450 mm'; tz=f'{z0}+({bd}-{rh})/2'
 beam=box(d,'BeamBlank',f'Params.Span-{post}',bw,bd,x1,f'-{bw}/2',z0)
 for side,c,inner,root_x,tool_x,dx in [('Left','0 mm',x1,f'{x1}-{rl}',f'{x1}-{rl}-{g}',-1),('Right','Params.Span',x2,x2,f'{x2}-1 mm',1)]:
  raw=box(d,'PostBlank'+side,post,post,1900,f'{c}-{post}/2',f'-{post}/2',0)
  mort=box(d,'MortiseTool'+side,f'{rl}+{g}+1 mm',f'{rw}+2*{g}',f'{rh}+{g}',tool_x,f'-{rw}/2-{g}',tz)
  postRoot=cut(d,'PostMortised'+side,raw,mort)
  root=box(d,'Tenon'+side,rl,rw,rh,root_x,f'-{rw}/2',tz)
  beam=fuse(d,'BeamRoot'+side,beam,root)
  cx=f'{inner}+({dx})*{rl}/2'; cz=f'{tz}+{rh}/2'; rad='Params.PinDiameter/2'
  tool=cy(d,'Bore'+side,f'{rad}+{g}',f'{post}+2 mm',cx,cz,f'-{post}/2-1 mm')
  cut(d,side+'Post',postRoot,tool)
  beam=cut(d,'BeamDrilled'+side if dx<0 else 'MainBeam',beam,tool)
  cy(d,'Pin'+side,rad,f'{post}+4 mm',cx,cz,f'-{post}/2-2 mm')
 cy(d,'FixedPin',8,90,-300,1200,-45)
 d.recompute()
 return d
def pair_volume(objs):
 return max((a.Shape.common(b.Shape).Volume for a,b in itertools.combinations(objs,2) if a.Shape.BoundBox.intersect(b.Shape.BoundBox)),default=0)
def contacts(a,b):
 return a.Shape.common(b.Shape).Volume
def valid(objs):return all(o.Shape.isValid() and len(o.Shape.Solids)==1 for o in objs)
def geom(objs): return [[o.Name,round(o.Shape.Volume,5),bounds(o.Shape)] for o in objs]
def check2(d,p):
 a=[d.getObject(n) for n in M2N]
 maxover=pair_volume(a)
 L,R=d.PinLeft,d.PinRight
 wantL=p['PostWidth']/2-p['RootLength']/2; wantR=p['Span']-wantL
 expected_beam=p['Span']-p['PostWidth']; required_bearing=p['RootWidth']*p['RootLength']
 def area(o,post):
  # Explicit coplanar contact on the bottom flank, not merely matching bounds.
  z=1450+(p['BeamDepth']-p['RootDepth'])/2
  return sum(x.common(y).Area for x in o.Shape.Faces for y in post.Shape.Faces
             if abs(x.CenterOfMass.z-z)<1e-6 and abs(y.CenterOfMass.z-z)<1e-6 and x.BoundBox.ZLength<1e-5 and y.BoundBox.ZLength<1e-5)
 bear=[round(area(d.MainBeam,x),4) for x in a[:2]]
 actual={'pin_x_mm':[L.Placement.Base.x,R.Placement.Base.x], 'beam_core_mm':f(d.BeamBlank.Length),
  'beam_depth_mm':f(d.BeamBlank.Height),'beam_width_mm':f(d.BeamBlank.Width),'post_width_mm':f(d.PostBlankLeft.Length),
  'tenon_dimensions_mm':[f(d.TenonLeft.Length),f(d.TenonLeft.Width),f(d.TenonLeft.Height)],
  'pin_diameter_mm':2*f(L.Radius),'pin_hole_diameter_mm':2*f(d.BoreLeft.Radius),'max_pair_overlap_mm3':round(maxover,8),
  'bearing_mm2':bear,'fixed_pin_signature':geom([d.FixedPin])[0]}
 checks=dict(valid_solids=valid(a), all_positive_dimensions=min(p.values())>0,
  independent_fixed_pin=all(abs(x-y)<1e-6 for x,y in zip(bounds(d.FixedPin.Shape),[-308,-45,1192,-292,45,1208])),
  span_maintained=abs(d.PostBlankRight.Placement.Base.x+f(d.PostBlankRight.Length)/2-p['Span'])<1e-6,
  dimensional_drive=actual['beam_core_mm']==expected_beam and actual['post_width_mm']==p['PostWidth'] and actual['beam_depth_mm']==p['BeamDepth'] and actual['beam_width_mm']==p['BeamWidth'] and actual['tenon_dimensions_mm']==[p[key] for key in ['RootLength','RootWidth','RootDepth']] and actual['pin_diameter_mm']==p['PinDiameter'],
  no_interpenetration=maxover<1e-5,
  pin_core_match=abs(L.Placement.Base.x-wantL)<1e-6 and abs(R.Placement.Base.x-wantR)<1e-6,
  both_bores_coaxial=all(abs(pin.Placement.Base.x-d.getObject('Bore'+side).Placement.Base.x)<1e-6 and abs(pin.Placement.Base.z-d.getObject('Bore'+side).Placement.Base.z)<1e-6 for side,pin in [('Left',L),('Right',R)]),
  positive_fit=f(d.BoreLeft.Radius)-f(L.Radius)>0 and f(d.BoreRight.Radius)-f(R.Radius)>0,
  tenon_surrounds_bore=min(p['RootDepth'],p['RootLength'])-p['PinDiameter']-2*p['FitGap']>0,
  post_ligament=p['PostWidth']>p['RootLength']+p['FitGap'] and p['PostWidth']>p['RootWidth']+2*p['FitGap'],
  two_bearing_flanks=all(abs(b-required_bearing)<1e-3 for b in bear))
 return actual,checks
def glb(objs,out):
 # Cad tessellation directly; glTF Y-up and metre units, no independent recreation.
 binary=bytearray();views=[];acs=[];nodes=[];meshes=[]
 def acc(data, target, typ, component, count, lo=None, hi=None):
  while len(binary)%4:binary.extend(b'\0')
  views.append({'buffer':0,'byteOffset':len(binary),'byteLength':len(data),'target':target})
  binary.extend(data);a={'bufferView':len(views)-1,'componentType':component,'count':count,'type':typ}
  if lo is not None:a.update(min=lo,max=hi)
  acs.append(a);return len(acs)-1
 for o in objs:
  verts,tris=o.Shape.tessellate(0.3); ps=[(p.x/1000,p.z/1000,-p.y/1000) for p in verts]
  packed=struct.pack('<'+'f'*len(ps)*3,*itertools.chain.from_iterable(ps))
  pi=acc(packed,34962,'VEC3',5126,len(ps),[min(x[i] for x in ps) for i in range(3)],[max(x[i] for x in ps) for i in range(3)])
  index=list(itertools.chain.from_iterable(tris))
  ai=acc(struct.pack('<'+'I'*len(index),*index),34963,'SCALAR',5125,len(index))
  meshes.append({'name':o.Name,'primitives':[{'attributes':{'POSITION':pi},'indices':ai}]})
  nodes.append({'name':o.Name,'mesh':len(meshes)-1})
 g=dict(asset={'version':'2.0','generator':'FreeCAD/OCC tessellation, 0.3 mm'}, scene=0,scenes=[{'nodes':list(range(len(nodes)))}],nodes=nodes,meshes=meshes,accessors=acs,bufferViews=views,buffers=[{'byteLength':len(binary)}])
 js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);binary+=b'\0'*(-len(binary)%4)
 out.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(binary))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(binary),b'BIN\0')+binary)
def step_and_glb(d, names, fbase):
 objs=[d.getObject(n) for n in names];st=OUT/(fbase+'.step');g=OUT/(fbase+'.glb')
 analytical={o.Name:bounds(o.Shape) for o in objs}
 src=sorted([(o.Shape.Volume,analytical[o.Name]) for o in objs],key=lambda r:tuple(round(x,4) for x in r[1]))
 Import.export(objs,str(st))
 order=lambda rows:sorted(rows,key=lambda r:tuple(round(x,4) for x in r[1]))
 loaded=Part.read(str(st)).Solids
 rt=order([(s.Volume,bounds(s)) for s in loaded])
 sp=len(src)==len(rt) and all(abs(s[0]-r[0])<0.002 and all(abs(a-b)<1e-6 for a,b in zip(s[1],r[1])) for s,r in zip(src,rt))
 glb(objs,g);b=g.read_bytes();ln,typ=struct.unpack_from('<I4s',b,12);q=json.loads(b[20:20+ln])
 gp=(typ==b'JSON' and struct.unpack_from('<4sII',b,0)==(b'glTF',2,len(b))
   and [n['name'] for n in q['nodes']]==names)
 off=28+ln
 for o,m in zip(objs,q['meshes']):
  anchor=m['primitives'][0];ac=q['accessors'][anchor['attributes']['POSITION']];view=q['bufferViews'][ac['bufferView']]
  vs=struct.unpack_from('<'+('fff'*ac['count']),b,off+view['byteOffset'])
  xyz=list(zip(vs[::3],vs[1::3],vs[2::3]))
  rebuilt=[(x*1000,-z*1000,y*1000) for x,y,z in xyz];actual=[func(p[i] for p in rebuilt) for func in (min,max) for i in range(3)]
  gp=gp and all(abs(a-z)<0.35 for a,z in zip(actual,analytical[o.Name]))
  ia=q['accessors'][anchor['indices']]; iv=q['bufferViews'][ia['bufferView']]
  idx=struct.unpack_from('<'+'I'*ia['count'],b,off+iv['byteOffset'])
  gp=gp and len(idx)>0 and len(idx)%3==0 and max(idx)<ac['count']
 return dict(step_solid_bounds_volume=sp,glb_header_ids_bounds=gp)
M3REF=dict(Span=2100,Depth=1900,OpenLeft=600,OpenRight=1450,OpenFront=480,OpenRear=1260,MaxPitch=330,JoistWidth=58,JoistDepth=125,BearWidth=85)
def layout3(p):
 s,L,R,F,B,D,jw,bw=[p[k] for k in ['Span','OpenLeft','OpenRight','OpenFront','OpenRear','Depth','JoistWidth','BearWidth']]
 if not (jw<L<R<s-jw and bw<F<B<D-bw and p['MaxPitch']>=jw and min(p.values())>0):
  raise ValueError('opening removes perimeter bearing or invalid clearances')
 pitch=p['MaxPitch']; centers=[]
 for a,b in [(0,L-jw),(L,R),(R+jw,s)]:
  start=a+jw/2;end=b-jw/2
  if end<start:continue
  n=max(1,__import__('math').ceil((end-start)/pitch))
  for j in range(n+1):
   x=start+(end-start)*j/n
   if not centers or abs(centers[-1]-x)>1e-6:centers.append(x)
 return centers
def make3(p):
 centers=layout3(p)
 d=A.newDocument('Module_M3');sheet(d,p)
 s,D,L,R,F,B,jw,jh,bw=[p[k] for k in ['Span','Depth','OpenLeft','OpenRight','OpenFront','OpenRear','JoistWidth','JoistDepth','BearWidth']]
 names=[]
 def add(n,*args):names.append(n);return box(d,n,*args)
 add('FrontBearing',s,bw,130,0,0,-130)
 add('RearBearing',s,bw,130,0,D-bw,-130)
 add('TrimmerLeft',jw,D,jh,L-jw,0,0);add('TrimmerRight',jw,D,jh,R,0,0)
 add('HeaderFront',R-L,jw,jh,L,F-jw,0);add('HeaderRear',R-L,jw,jh,L,B,0)
 for i,x in enumerate(centers,1):
  xa=x-jw/2
  if L-1e-6<=xa and xa+jw<=R+1e-6:
   add(f'Joist{i:02}A',jw,F-jw,jh,xa,0,0);add(f'Joist{i:02}B',jw,D-B-jw,jh,xa,B+jw,0)
  else: add(f'Joist{i:02}Full',jw,D,jh,xa,0,0)
 d.recompute();return d,names
def check3(d,names,p):
 objs=[d.getObject(n) for n in names];js=[o for o in objs if o.Name.startswith('Joist')]
 def face_area(a,b):
  if not a.Shape.BoundBox.intersect(b.Shape.BoundBox): return 0
  return sum(x.common(y).Area for x in a.Shape.Faces for y in b.Shape.Faces if x.BoundBox.intersect(y.BoundBox))
 def supports(o, expected):
  return all(face_area(o,d.getObject(x))>1e-5 for x in expected)
 F,B,L,R=p['OpenFront'],p['OpenRear'],p['OpenLeft'],p['OpenRight']
 void=Part.makeBox(R-L,B-F,p['JoistDepth'],A.Vector(L,F,0))
 overlaps=pair_volume(objs)
 blocked=sum(x.Shape.common(void).Volume for x in objs)
 j_details={o.Name:round(min(face_area(o,d.getObject(v)) for v in (['FrontBearing','RearBearing'] if o.Name.endswith('Full') else (['FrontBearing','HeaderFront'] if o.Name.endswith('A') else ['RearBearing','HeaderRear']))),4) for o in js}
 return dict(joist_segments=len(js),joist_grid_count=len(layout3(p)),cut_segments=sum(not o.Name.endswith('Full') for o in js),
  opening_mm=[R-L,B-F], max_overlap_mm3=round(overlaps,7),void_blocked_mm3=round(blocked,7),min_joist_end_contact_mm2=min(j_details.values()),joist_contacts_mm2=j_details),dict(valid_solids=valid(objs),
  opening_clear=blocked<1e-5, no_interior_overlap=overlaps<1e-5, all_joist_ends_contact=all(a>1e-5 for a in j_details.values()),
  both_headers_have_end_contacts=all(supports(d.getObject(n),['TrimmerLeft','TrimmerRight']) for n in ['HeaderFront','HeaderRear']),
  both_trimmers_have_base_contacts=all(supports(d.getObject(n),['FrontBearing','RearBearing']) for n in ['TrimmerLeft','TrimmerRight']))
def run():
 m2=[];m3=[];faults=[]
 for row in [(1800,160,130,145,65,70,54,2,16),(2100,180,150,165,75,80,62,2,18),(2400,220,185,196,88,100,75,3,22)]:
  p=dict(zip(M2REF,row)); n=p['Span']; base='M2-'+str(n)
  # Save default and reopen before editing each parameter, including independent-section changes.
  if not (OUT/'M2-2100.FCStd').exists():
   d=make2(M2REF);d.saveAs(str(OUT/'M2-2100.FCStd'));A.closeDocument(d.Name)
  d=A.openDocument(str(OUT/'M2-2100.FCStd'))
  for i,v in enumerate(p.values(),1):d.Params.set('B'+str(i),str(v)+' mm')
  d.recompute()
  data,checks=check2(d,p)
  checks.update(step_and_glb(d,M2N,base))
  fpath=OUT/(base+'.FCStd');d.saveAs(str(fpath));A.closeDocument(d.Name)
  d=A.openDocument(str(fpath));d.recompute()
  data2,check2b=check2(d,p)
  checks['save_reopen_same_geometry']=data==data2 and all(check2b.values())
  A.closeDocument(d.Name)
  e=make2(p);checks['external_regeneration_same_geometry']=check2(e,p)[0]==data;A.closeDocument(e.Name)
  m2.append(dict(case=base,params=p,result=data,checks=checks,pass_=all(checks.values())))
 for n,p in [('pin_without_expression',dict(M2REF)),('zero_fit_clearance',dict(M2REF,FitGap=0)),('undersized_tenon_surround',dict(M2REF,PinDiameter=68))]:
  d=make2(p)
  if n=='pin_without_expression':
   d.PinRight.setExpression('Placement.Base.x',None);d.PinRight.Placement.Base=A.Vector(d.PinRight.Placement.Base.x-20,-92,1572.5);d.recompute()
  _,v=check2(d,p); expected={'zero_fit_clearance':'positive_fit','undersized_tenon_surround':'tenon_surrounds_bore','pin_without_expression':'pin_core_match'}[n]
  faults.append(dict(case=n,detected=not v[expected],failed=[k for k,a in v.items() if not a]))
  A.closeDocument(d.Name)
 for row in [(1800,1700,510,1160,420,1080,360),(2100,1900,600,1450,480,1260,330),(2400,2100,720,1680,540,1440,280)]:
  p=dict(M3REF);p.update(dict(zip(list(M3REF)[:7],row)));base='M3-'+str(p['Span'])
  d,names=make3(p);data,checks=check3(d,names,p);checks.update(step_and_glb(d,names,base));fpath=OUT/(base+'.FCStd')
  d.saveAs(str(fpath));src=geom([d.getObject(n) for n in names]);A.closeDocument(d.Name)
  d=A.openDocument(str(fpath));d.recompute()
  checks['save_reopen_same_geometry']=geom([d.getObject(n) for n in names])==src
  A.closeDocument(d.Name)
  d,names2=make3(p)
  checks['external_regeneration_same_geometry']=names==names2 and geom([d.getObject(n) for n in names2])==src
  A.closeDocument(d.Name)
  m3.append(dict(case=base,params=p,result=data,checks=checks,pass_=all(checks.values())))
 f3p=dict(M3REF); d,names=make3(f3p)
 d.FrontBearing.setExpression('Placement.Base.z',None); d.FrontBearing.Placement.Base=A.Vector(0,0,-150);d.recompute()
 _,checks=check3(d,names,f3p);faults.append(dict(case='dropped_front_bearing',detected=not checks['both_trimmers_have_base_contacts'] and not checks['all_joist_ends_contact'],failed=[k for k,v in checks.items() if not v]))
 A.closeDocument(d.Name)
 try:layout3(dict(M3REF,OpenFront=30))
 except ValueError: faults.append(dict(case='opening_removes_bearing_zone',detected=True,failed=['prebuild layout rejected']))
 else:faults.append(dict(case='opening_removes_bearing_zone',detected=False,failed=[]))
 m1path=OUT/'Parametric-Bay-Verification.json'
 up=json.loads(m1path.read_text()) if m1path.exists() else {}
 m1=dict(source_head='df3ee1f6722d60e104b3e949825afefd8351174a',pass_=up.get('pass'),spans=[c['span'] for c in up.get('cases',[])],unchanged_control=up.get('unchanged_negative_control'))
 report=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),platform=platform.platform(),freecad=list(A.Version()),python=sys.version.split()[0],
  scope='Reference geometry only. M2 native spreadsheet; M3 external regeneration prototype with editable primitives, its spreadsheet is an input record only. No tower adoption, timeline, construction, Load rating, historical or physical-device approval.',m1=m1,m2=m2,m3=m3,faults=faults)
 (OUT/'Module-Verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('MODULE',json.dumps({'m1':m1['pass_'],'m2':[r['pass_'] for r in m2],'m3':[r['pass_'] for r in m3],'faults':[x['detected'] for x in faults]}))
 return all(r['pass_'] for r in m2+m3) and all(x['detected'] for x in faults)
if __name__=='__main__':
 if len(sys.argv)==1:sys.exit(0 if run() else 1)
 if len(sys.argv)!=4 or sys.argv[1] not in {'M2','M3'}:
  raise SystemExit('Usage: Build-Timber-Modules.py [M2|M3 overrides.json new-output-directory]')
 mode=sys.argv[1]
 p=dict(M2REF if mode=='M2' else M3REF)
 overrides=json.loads(pathlib.Path(sys.argv[2]).read_text())
 if not isinstance(overrides,dict) or any(k not in p or isinstance(v,bool) or not isinstance(v,(int,float)) or not __import__('math').isfinite(v) or v<=0 for k,v in overrides.items()):
  raise SystemExit('Unknown or invalid dimension(s)')
 p.update(overrides)
 OUT=pathlib.Path(sys.argv[3]).resolve()
 OUT.mkdir(parents=True,exist_ok=False)
 if mode=='M2':d=make2(p);names=M2N;actual,checks=check2(d,p)
 else:d,names=make3(p);actual,checks=check3(d,names,p)
 d.saveAs(str(OUT/(mode+'-custom.FCStd')))
 checks.update(step_and_glb(d,names,mode+'-custom'))
 (OUT/'Verification.json').write_text(json.dumps(dict(params=p,result=actual,checks=checks,pass_=all(checks.values())),ensure_ascii=False,indent=2)+'\n')
 A.closeDocument(d.Name)
 sys.exit(0 if all(checks.values()) else 1)

