import bpy,sys,json,pathlib
D=pathlib.Path(sys.argv[-1])
data=json.loads((D/'meshes.json').read_text())
def make(k,d,variant):
    def mat(name,color,metal=0):
        m=bpy.data.materials.new(name);m.diffuse_color=(*color,1)
        m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=.73;return m
    if 'seat' in k:p=mat('replaceable seat',(.49,.23,.07),.7)
    elif 'plinth' in k:p=mat('oak' if variant=='A' else 'stone',(.27,.13,.05) if variant=='A' else (.21,.24,.26))
    elif 'pin' in k or 'bearing' in k:p=mat('iron',(.12,.14,.16),.7)
    elif 'foot' in k or 'base' in k:p=mat('foundation',(.34,.33,.28))
    else:p=mat('timber',(.40,.22,.12))
    mesh=bpy.data.meshes.new(k);mesh.from_pydata([[a/1000 for a in v] for v in d['p']],[],d['f']);mesh.update()
    o=bpy.data.objects.new(k,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(p)
def export(name,geom,variant,blend=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for k,d in geom.items(): make(k,d,variant)
    bpy.ops.export_scene.gltf(filepath=str(D/(name+'.glb')),export_format='GLB',export_yup=True)
    if blend:bpy.ops.wm.save_as_mainfile(filepath=str(D/(name+'.blend')))
    yup=sum(len(x.data.polygons) for x in bpy.context.scene.objects if x.type=='MESH')
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(D/(name+'.glb')))
    assert sum(len(x.data.polygons) for x in bpy.context.scene.objects if x.type=='MESH')==yup
for m in ['4200','4600']:
    for v in 'ABC':export(m+'-'+v,{**data[m],**data[m+v]},v,m=='4200' and v=='C')
