"""Work Cloud headless Blender FCStd tessellation -> blend / GLB round trip."""
import importlib.util, json,sys
from pathlib import Path
import bpy
here=Path(__file__).resolve().parent
root=here.parents[1]
spec=importlib.util.spec_from_file_location("wave16mesh",root/"scripts/stage4b/wave16/mesh.py")
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
arg=sys.argv[sys.argv.index("--")+1:]
src=Path(arg[0]);out=Path(arg[1]);out.mkdir(parents=True,exist_ok=False)
palette={"timber":(.40,.24,.11,1),"floor":(.60,.37,.18,1),"ladder":(.71,.39,.13,1),
         "comparison":(.205,.41,.53,1),"wall":(.76,.66,.50,1),"roof":(.245,.20,.15,1),"stone":(.41,.40,.37,1)}
q.PALETTE.update(palette)
def mat(name):
    if name.startswith("Study"):return "comparison"
    if name.startswith(("Ladder","OpeningTie")):return "ladder"
    if name.startswith(("Floor","OpeningFloor")):return "floor"
    if name.startswith(("Deck","Roof","Eave","Cover","Rafter","Verge")):return "roof"
    if name.startswith(("Wall","Gable","Frame","Window")):return "wall"
    if name.startswith(("Pier","Stone")):return "stone"
    return "timber"
reports=[]
for p in sorted(src.glob("*.mesh-transfer.json")):
    stem=p.name.removesuffix(".mesh-transfer.json"); original=json.loads(p.read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True); scene=bpy.context.scene
    scene.unit_settings.system="METRIC"
    mats={}; mapping={}
    for n,data in original.items():
        mesh=bpy.data.meshes.new(n);mesh.from_pydata(data["points_m"],[],data["triangles"]);mesh.update()
        obj=bpy.data.objects.new(n,mesh);scene.collection.objects.link(obj)
        k=mat(n)
        if k not in mats:
            material=bpy.data.materials.new(k);material.diffuse_color=palette[k];material.use_nodes=True
            shader=material.node_tree.nodes.get("Principled BSDF");shader.inputs["Base Color"].default_value=palette[k]
            shader.inputs["Roughness"].default_value=.85;mats[k]=material
        obj["revision"]="W18-UR1";obj["research_only"]=True;obj["comparison_only"]=not stem.startswith("A-")
        mesh.materials.append(mats[k]);mapping[n]=k
    b=out/(stem+".blend");g=out/(stem+".glb")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(b),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(b));q.verify(original)
    bpy.ops.export_scene.gltf(filepath=str(g),export_format="GLB",export_extras=True,export_animations=False)
    d=q.glbjson(g.read_bytes()); q.verify_mat(d,mapping)
    assert all(n["extras"]["revision"]=="W18-UR1" for n in d["nodes"] if "mesh" in n)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(g));q.verify(original)
    if stem=="A-opening-detail":
        o=bpy.data.objects.get("LadderStileA")
        o.location.x+=.005;bpy.context.view_layer.update()
        try:q.verify(original)
        except ValueError: pass
        else:raise AssertionError("5 mm displacement escaped")
    reports.append({"stem":stem,"nodes":len(original),"triangles":sum(len(a["triangles"]) for a in original.values()),"blend_and_glb_reimport":"PASS"})
(out/"blender.json").write_text(json.dumps({"blender":bpy.app.version_string,"models":reports,"bad_shift_5mm_rejected":True},indent=2)+"\n")

