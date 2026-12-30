"""Run with FreeCAD/OCCT Python: compare.py upper-one.FCStd output_dir."""
import itertools, json, math, pathlib, sys, hashlib, html
import FreeCAD as F
import Part, Import

input_path, out = map(pathlib.Path,sys.argv[1:])
out.mkdir(exist_ok=True, parents=True)
h=hashlib.sha256(input_path.read_bytes()).hexdigest()
assert h=='12ee85fd3df60a47e277a5ff6e0241e3b82660fbe4b6507466892a8e25ceae2a'
V=F.Vector
d=F.openDocument(str(input_path))
base={o.Name:o.Shape.copy() for o in d.Objects if 'Shape' in o.PropertiesList}
F.closeDocument(d.Name)
assert len(base)==28 and all(s.isValid() and len(s.Solids)==1 for s in base.values())
def box(x,y,z,dx,dy,dz):
 return Part.makeBox(dx,dy,dz,V(x,y,z))
def volume(a,b):
 return a.common(b).Volume
def contact_area(a,b):
 return sum(af.common(bf).Area for af in a.Faces for bf in b.Faces if abs((af.CenterOfMass-bf.CenterOfMass).dot(af.normalAt(0,0)))<1e-6)

def through(cut=True):
 v=dict(base); details=[]
 for tag in ('SW','SE','NW','NE'):
  lo=v.pop('Post_'+tag); up=v.pop('UpperPost_'+tag)
  b=up.BoundBox
  peg=box(b.XMin,b.YMin,3000,180,180,240)
  beam='Beam_'+tag[0]
  removed=volume(v[beam],peg)
  if cut: v[beam]=v[beam].cut(peg)
  v['Through_'+tag]=lo.fuse(peg).fuse(up).removeSplitter()
  details.append({'post':'Through_'+tag,'beam':beam,'relief_mm3':removed,
      'shoulder_face_support_mm2':contact_area(lo, v[beam]),
      'bearing_original_mm2':contact_area(up, base[beam]),'length_mm':v['Through_'+tag].BoundBox.ZLength,
      'stock_mm':[300,300,5400]})
 return v,details

def diagonal():
 # side plane South: longitudinal vector in X/Z, 90-mm thick in both
 # transverse directions. Clip to interior faces of opposite corner posts.
 x0,z0,x1,z1=-960,3380,960,5320
 dx,dz=x1-x0,z1-z0
 length=math.hypot(dx,dz)
 t=V(dx/length,0,dz/length)
 n=V(-dz/length,0,dx/length)
 a,b=V(x0,-1095,z0)-80*t,V(x1,-1095,z1)+80*t
 pts=[a+45*n,b+45*n,b-45*n,a-45*n]
 prism=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,90,0))
 return prism.common(box(-960,-1200,3300,1920,300,2100))
g0=base
g1,tdata=through()
unsafe, _=through(cut=False)
g2=dict(g1)
g2['Brace_S']=diagonal()
g2['Brace_W']=g2['Brace_S'].copy()
g2['Brace_W'].rotate(V(0,0,0),V(0,0,1),-90)
g3=dict(g1)
g3['Nuki_S']=box(-1005,-1085,3860,2010,70,100)
g3['Nuki_W']=box(-1085,-1005,4210,70,2010,100)
for n,joints in [('Nuki_S',('Through_SW','Through_SE')),('Nuki_W',('Through_SW','Through_NW'))]:
 for j in joints:
  g3[j]=g3[j].cut(g3[n])
g={'G0':g0,'G1':g1,'G2':g2,'G3':g3}
opening={'south':box(-450,-1100,3300,900,100,1900),'west':box(-1100,-450,3300,100,900,1900)}
roof_stubs={'S_1':box(-1140,-1140,5780,180,180,100),'S_2':box(960,-1140,5780,180,180,100),
 'N_1':box(-1140,960,5780,180,180,100),'N_2':box(960,960,5780,180,180,100)}
notes={}
colors={'G0':'#3d5965','G1':'#4b9e8e','G2':'#c47438','G3':'#9265a9'}
def pairs(p):
 out=[]
 for (i,a),(j,b) in itertools.combinations(p.items(),2):
  if not a.BoundBox.intersect(b.BoundBox):continue
  v=volume(a,b)
  if v>1e-3:out.append([i,j,v])
 return out
for name,m in g.items():
 clashes=pairs(m); assert not clashes
 assert all(s.isValid() and len(s.Solids)==1 for s in m.values())
 notes[name]=dict(solids=len(m),solid_pairs=len(m)*(len(m)-1)//2,volume_conflicts=clashes,
   unchanged_from_G0=sum(n in g0 and g0[n].cut(s).Volume<1e-5 and s.cut(g0[n]).Volume<1e-5 for n,s in m.items()),
   conflicts_with_hypothetical_opening={o:{n:round(volume(s,b),3) for n,s in m.items() if n.startswith(('Brace','Nuki'))} for o,b in opening.items()},
   roof_bound_datum_mm=max(s.BoundBox.ZMax for s in m.values()),
   roof_contact_mm2=sum(contact_area(r,s) for r in roof_stubs.values() for s in m.values()),
   roof_penetration_mm3=sum(volume(r,s) for r in roof_stubs.values() for s in m.values()))
 doc=F.newDocument('Option_'+name)
 for n,s in m.items():
  obj=doc.addObject('Part::Feature',n);obj.Label=n;obj.Shape=s
 doc.recompute()
 f=out/(name+'.FCStd'); doc.saveAs(str(f))
 step=out/(name+'.step'); Import.export(doc.Objects,str(step))
 reread=Part.read(str(step)); assert reread.isValid() and len(reread.Solids)==len(m)
 diff=abs(sum(s.Volume for s in reread.Solids)-sum(s.Volume for s in m.values()))
 assert diff<.1;notes[name]['step_volume_delta_mm3']=round(diff,8)
 F.closeDocument(doc.Name)
 doc=F.openDocument(str(f))
 assert len([z for z in doc.Objects if 'Shape' in z.PropertiesList and z.Shape.isValid()])==len(m)
 F.closeDocument(doc.Name)
notes['through_details']=tdata
notes['faults']={'through_no_relief':pairs(unsafe),'nuki_no_pocket':pairs({**g1,'Nuki_S':g3['Nuki_S'],'Nuki_W':g3['Nuki_W']})}
assert len(notes['faults']['through_no_relief'])==4 and len(notes['faults']['nuki_no_pocket'])==4
notes['g2_butt_contacts_mm2']={j:{k:contact_area(g2[j],g2[k]) for k in g2 if k.startswith('Through')} for j in ('Brace_S','Brace_W')}
notes['g3_pocket_reduction_mm3']={k:g1[k].Volume-g3[k].Volume for k in g3 if k.startswith('Through')}
notes['g3_pocket_contacts_mm2']={j:{k:contact_area(g3[j],g3[k]) for k in g3 if k.startswith('Through')} for j in ('Nuki_S','Nuki_W')}
notes['baseline_sha256']=h
notes['freecad_version']=F.Version()
(out/'measurements.json').write_text(json.dumps(notes,indent=2,ensure_ascii=False)+'\n')

# Orthographic vector panels sourced from the FreeCAD exact solids above.
# Graphic output is not a solve or historical illustration.
u=V(.82,-.57,0);w=V(.28,.40,.87); depth=u.cross(w)
light=V(-.35,-.48,.8)
def render(arr,selected,scale,ox,oy):
 ts=[]
 for n,s in arr.items():
  pts,tris=s.tessellate(.5)
  if n.startswith(('Through','Brace','Nuki')): color=colors[selected]
  elif n.startswith('Floor'):color='#d3b28b'
  elif n.startswith('Upper'):color='#8e644b'
  else:color='#a7805a'
  for i,j,k in tris:
   a,b,c=[pts[q] for q in (i,j,k)]
   norms=(b-a).cross(c-a)
   if norms.Length<1e-6:continue
   if norms.dot(depth)<=0:continue
   shade=.77+.23*max(0,norms.dot(light)/norms.Length)
   rgb=[round(int(color[q:q+2],16)*shade) for q in (1,3,5)]
   fill='#'+''.join('%02x'%z for z in rgb)
   q=' '.join(f'{ox+p.dot(u)*scale:.1f},{oy-p.dot(w)*scale:.1f}' for p in (a,b,c))
   ts.append(((a+b+c).dot(depth)/3,f'<polygon points="{q}" fill="{fill}" stroke="{fill}" stroke-width=".18"> <title>{html.escape(n)}</title></polygon>'))
 return '\n'.join(t for d,t in sorted(ts))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1480" height="560" viewBox="0 0 1480 560"><rect width="100%" height="100%" fill="#fbf8f1"/>',
 '<text x="40" y="45" font-size="26" font-family="sans-serif" font-weight="700" fill="#24313b">WEST TURRET / WAVE 13 · CAD ALTERNATIVES</text>',
 '<text x="40" y="70" font-size="15" font-family="sans-serif" fill="#414d56">Same Wave 12 eave datum: 5,780 mm · one-bay study · not a structural analysis</text>']
labels=['Stacked posts','Continuous corner posts','Continuous posts + braces','Continuous posts + nuki']
for ix,(name,m) in enumerate(g.items()):
 ox=185+370*ix
 svg.append(f'<rect x="{ox-165}" y="91" width="330" height="395" rx="12" fill="#f4f0e6" stroke="#d3c9b9"/>')
 svg.append(render(m,name,.064,ox,443))
 svg.append(f'<text x="{ox}" y="522" text-anchor="middle" font-size="18" font-family="sans-serif" font-weight="700" fill="{colors[name]}">{name} · {labels[ix]}</text>')
svg.append('</svg>')
(out/'G-comparison.svg').write_text('\n'.join(svg))
print(json.dumps(notes,ensure_ascii=False))
