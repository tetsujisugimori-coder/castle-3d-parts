import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector
d=Path(sys.argv[sys.argv.index('--')+1])
roles={'new-wood':(.72,.39,.13),'new-stone':(.30,.55,.69),'sill':(.59,.28,.116),'wall':(.80,.75,.62),'roof':(.20,.14,.105),'ladder':(.72,.47,.212),'floor':(.45,.29,.156),'frame':(.31,.17,.09)}
def mat(name,col):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);return m
mats={n:mat(n,col) for n,col in roles.items()}
rn=json.loads((d/'technical.json').read_text()) if (d/'technical.json').exists() else {}
checks={}
for src in sorted(d.glob('*.mesh.json')):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 rows=json.loads(src.read_text())
 for r in rows:
  me=bpy.data.meshes.new(r['name'])
  me.from_pydata(r['vertices'],[],r['faces']);me.validate();me.update()
  ob=bpy.data.objects.new(r['name'],me);bpy.context.scene.collection.objects.link(ob)
  ob.data.materials.append(mats[r['role']])
  ob['role']=r['role']
  ob['source']='Stage 4B first-completion reference'
 b=d/(src.name.removesuffix('.mesh.json')+'.glb')
 bpy.ops.export_scene.gltf(filepath=str(b),export_format='GLB',export_extras=True)
 if src.name in ('tower-full.mesh.json','tower-kit.mesh.json'):
  p=d/(src.name.removesuffix('.mesh.json')+'.blend')
  bpy.ops.wm.save_as_mainfile(filepath=str(p))
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.gltf(filepath=str(b))
 objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
 assert set(objects)=={r['name'] for r in rows},(b,objects.keys())
 dev=0.
 for r in rows:
  o=objects[r['name']]; b2=[o.matrix_world@Vector(corner) for corner in o.bound_box]
  actual=[min(v[i] for v in b2)*1000 for i in range(3)]+[max(v[i] for v in b2)*1000 for i in range(3)]
  dev=max(dev,*[abs(x-y) for x,y in zip(actual,r['bounds_mm'])])
  assert len(o.data.polygons)==len(r['faces']),(r['name'],len(o.data.polygons),len(r['faces']))
 assert dev<.005,dev
 checks[b.name]={'named_meshes':len(objects),'max_reimport_edge_difference_mm':dev,'triangle_counts_check':'PASS'}
(d/'glb-roundtrip.json').write_text(json.dumps(checks,indent=2)+'\n')
