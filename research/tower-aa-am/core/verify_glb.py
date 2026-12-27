import json,sys,pathlib,bpy
root=pathlib.Path(sys.argv[-1]); results=[]
for name,expected in [('tower-full',174),('tower-detail',45),('tower-section',156)]:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(root/(name+'.glb')))
 obs=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert len(obs)==expected,(name,len(obs))
 results.append(dict(name=name,mesh_count=len(obs),bounds=[round(x,5) for x in (min((o.matrix_world @ v.co).z for o in obs for v in o.data.vertices),max((o.matrix_world @ v.co).z for o in obs for v in o.data.vertices))]))
print('Roundtrip:',json.dumps(results))
(root/'glb-roundtrip.json').write_text(json.dumps(dict(version=bpy.app.version_string,outcomes=results),indent=2))
