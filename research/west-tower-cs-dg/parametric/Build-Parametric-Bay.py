"""Isolated parametric FreeCAD bay, millimetres. Not a construction design."""
import FreeCAD as A, Part, Import, json, datetime, pathlib, platform, math, sys
from collections import OrderedDict
OUT=pathlib.Path(__file__).resolve().parent

def mkdoc():
 d=A.newDocument('CS_DG_Parametric_Bay')
 s=d.addObject('Spreadsheet::Sheet','Params')
 s.Label='寸法表 DB（mm）'
 rows=[('Span',2100,'柱芯間隔'),('PostW',180,'柱断面の辺'),('PostH',1900,'柱高さ'),
 ('BeamW',150,'梁幅'),('BeamH',160,'梁せい'),('BeamLevel',1450,'主梁底高'),
 ('CounterH',110,'相手材せい'),('CounterLen',380,'相手材長'),('RightSetback',260,'右柱芯から関連孔芯まで'),
 ('HoleR',14,'孔半径'),('PinR',12,'ピン半径'),('FixtureX',300,'独立ピン芯（固定）')]
 for r,(key,n,txt) in enumerate(rows,1):
  s.set('A'+str(r),txt);s.set('B'+str(r),str(n)+' mm');s.setAlias('B'+str(r),key)
 s.setColumnWidth('A',283);s.setColumnWidth('B',135)
 s.set('A14','研究用形状。実地施工・荷重・耐久の認定なし。')
 s.mergeCells('A14:C14')
 p='Params.'
 def expr(o,k,v):o.setExpression(k,v.replace('@',p))
 def box(name,label,l,w,h,x,y,z):
  o=d.addObject('Part::Box',name);o.Label=label
  for k,v in zip(('Length','Width','Height','Placement.Base.x','Placement.Base.y','Placement.Base.z'),(l,w,h,x,y,z)):
   expr(o,k,v)
  return o
 def cyl(name,label,r,h,x,z):
  o=d.addObject('Part::Cylinder',name);o.Label=label
  for k,v in zip(('Radius','Height','Placement.Base.x','Placement.Base.z'),(r,h,x,z)):expr(o,k,v)
  return o
 def bore(name,label,blank,tool):
  o=d.addObject('Part::Cut',name);o.Label=label;o.Base=blank;o.Tool=tool
  for part in [blank,tool]:
   if part.ViewObject:part.ViewObject.Visibility=False
  return o
 left=box('LeftPost','柱 左', '@PostW','@PostW','@PostH','-@PostW / 2','-@PostW / 2','0 mm')
 right=box('RightPost','柱 右', '@PostW','@PostW','@PostH','@Span - @PostW / 2','-@PostW / 2','0 mm')
 x='@Span - @RightSetback'
 lower=box('BeamBlank','主梁下地', '@Span - @PostW','@BeamW','@BeamH','@PostW / 2','-@BeamW / 2','@BeamLevel')
 upper=box('CounterBlank','相手材下地', '@CounterLen','@BeamW','@CounterH','@Span - @PostW / 2 - @CounterLen','-@BeamW / 2','@BeamLevel + @BeamH')
 lb=cyl('BeamBore','主梁孔工具','@HoleR','@BeamH + 2 mm',x,'@BeamLevel - 1 mm')
 ub=cyl('CounterBore','相手材孔工具','@HoleR','@CounterH + 2 mm',x,'@BeamLevel + @BeamH - 1 mm')
 main=bore('MainBeam','主梁（孔）',lower,lb)
 coun=bore('CounterBeam','相手材（孔）',upper,ub)
 pin=cyl('RelatedPin','関連ピン','@PinR','@BeamH + @CounterH',x,'@BeamLevel')
 un=cyl('UnrelatedPin','独立比較ピン（N.C.）','@PinR','100 mm','-@FixtureX','1200 mm')
 note=d.addObject('App::FeaturePython','StudyNotes')
 for key,txt in [('Status','HOLD: 実地施工・採用・構造審査なし'),('Edit','ParamsのB1（柱芯間隔）を変更して再計算。モデル採用ではない。'),('Scope','仮形状の同一芯・接触・干渉のみ。孔2mm半径隙間は研究値。')]:
  note.addProperty('App::PropertyString',key,'研究条件');setattr(note,key,txt)
 d.recompute()
 return d

NAMES=['LeftPost','RightPost','MainBeam','CounterBeam','RelatedPin','UnrelatedPin']
def v(q):return float(getattr(q,'Value',q))

def observe(d,span):
 listed=[d.getObject(n) for n in NAMES]
 left,right,beam,counter,pin,un=listed
 expect=span-260
 vals={'span':span,'shape_valid':{o.Name:o.Shape.isValid() and len(o.Shape.Solids)==1 for o in listed},
 'right_post_center':v(right.Placement.Base.x)+v(right.Length)/2,
 'beam_length':v(d.BeamBlank.Length),'beam_r_end':beam.Shape.BoundBox.XMax,
 'counter_l_end':counter.Shape.BoundBox.XMin,
 'lower_bore_x':v(d.BeamBore.Placement.Base.x),'upper_bore_x':v(d.CounterBore.Placement.Base.x),
 'related_pin_x':v(pin.Placement.Base.x),'unrelated_pin_x':v(un.Placement.Base.x),
 'unrelated_pin_signature':[un.Shape.Volume,*[getattr(un.Shape.BoundBox,k) for k in ('XMin','YMin','ZMin','XMax','YMax','ZMax')]],
 'clearance_radial_mm':v(d.BeamBore.Radius)-v(pin.Radius),
 'overlap_mm3':{o.Name+'_'+b.Name:o.Shape.common(b.Shape).Volume for i,o in enumerate(listed) for b in listed[i+1:]},
 'contact_faces_mm2':{a.Name+'_'+b.Name:sum(x.common(y).Area for x in a.Shape.Faces for y in b.Shape.Faces) for a,b in [(left,beam),(beam,right),(beam,counter),(counter,right)]}}
 ok={'valid_solids':all(vals['shape_valid'].values()),'right_post_center':abs(vals['right_post_center']-span)<1e-6,
 'beam_length_exact':abs(vals['beam_length']-(span-180))<1e-6, 'beam_end_exact':abs(vals['beam_r_end']-(span-90))<1e-6,
 'counter_l_end_exact':abs(vals['counter_l_end']-(span-90-380))<1e-6,
 'coaxial':all(abs(vals[k]-expect)<1e-6 for k in ('lower_bore_x','upper_bore_x','related_pin_x')),
 'no_unintended_overlap':all(abs(x)<1e-6 for x in vals['overlap_mm3'].values()),
 'positive_face_contact':all(x>100 for x in vals['contact_faces_mm2'].values()),
 'unrelated_pin_unchanged_coordinates':vals['unrelated_pin_x']==-300,
 'radial_clearance_is_geometry_assumption_only':vals['clearance_radial_mm']==2}
 vals['checks']=ok;return vals

def xyz(o):return [v(getattr(o.Placement.Base,k)) for k in 'xyz']

def bounds(obj):
 bb=obj.BoundBox;return [getattr(bb,k) for k in ['XMin','YMin','ZMin','XMax','YMax','ZMax']]

if __name__=='__main__':
 d=mkdoc(); central=OUT/'CS-DG-Bay-2100.FCStd';d.saveAs(str(central));A.closeDocument(d.Name)
 records=[]
 for span in [2100,1800,2400]:
  d=A.openDocument(str(central))
  d.Params.set('B1',str(span)+' mm');d.recompute()
  data=observe(d,span)
  f=OUT/f'CS-DG-Bay-{span}.FCStd'
  if span!=2100:d.saveAs(str(f))
  d2_name=d.Name
  step=OUT/f'CS-DG-Bay-{span}.step'
  Import.export([d.getObject(n) for n in NAMES],str(step))
  ref=[{'volume':d.getObject(n).Shape.Volume,'bounds':bounds(d.getObject(n).Shape)} for n in NAMES]
  A.closeDocument(d2_name)
  d=A.openDocument(str(f));d.recompute()
  rep=observe(d,span)
  data['checks']['native_closed_reopened_same_geometry']=rep['checks']==data['checks'] and rep['contact_faces_mm2']==data['contact_faces_mm2'] and rep['beam_length']==data['beam_length'] and rep['related_pin_x']==data['related_pin_x']
  stepSolids=Part.read(str(step)).Solids
  actual=[{'volume':s.Volume,'bounds':bounds(s)} for s in stepSolids]
  def key(a):return a['bounds'][:3]
  data['checks']['step_roundtrip_geometry']=len(actual)==len(ref) and all(abs(a['volume']-b['volume'])<1e-4 and all(abs(x-y)<1e-6 for x,y in zip(a['bounds'],b['bounds'])) for a,b in zip(sorted(actual,key=key),sorted(ref,key=key)))
  A.closeDocument(d.Name)
  records.append(data)
 inv=all(r['unrelated_pin_signature']==records[0]['unrelated_pin_signature'] for r in records)
 report={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'platform':platform.platform(),'freecad':list(A.Version()),'python':sys.version.split()[0],'scope':'isolated synthetic B-bay geometric study; geometry not structural acceptance; headless Linux, GUI interaction NOT_TESTED','unchanged_negative_control':inv,'cases':records,'pass':inv and all(all(r['checks'].values()) for r in records)}
 (OUT/'Parametric-Bay-Verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print('PARAMETRIC_PASS=',report['pass'])
 sys.exit(0 if report['pass'] else 1)
