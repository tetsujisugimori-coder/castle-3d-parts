"""Build Blender and GLB files from verified FreeCAD tessellation and re-import both."""
import json
import math
import sys
from itertools import product
from pathlib import Path

import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[3]
D = json.loads((ROOT / "cad/stage4b/west-gate-wave7/spec.json").read_text())
CAD = ROOT / "cad/stage4b/west-gate-wave7"
BLENDS = ROOT / "blender/stage4b/wave7"


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1


def assert_cad_box(mesh, points, spec):
    # For these three explicit orthogonal box solids only. Authority is the
    # tessellation of re-opened FCStd, previously compared with actual STEP.
    # Compare the entire corner set, every triangle's plane and signed volume,
    # not merely mesh extrema or agreement between two derivative formats.
    def key(v):
        return tuple(round(float(c),6) for c in v)
    oracle = {key(v) for v in mesh["verts"]}
    actual = {key(v) for v in points}
    levels = [sorted({v[i] for v in oracle}) for i in range(3)]
    if any(len(l)!=2 for l in levels) or oracle != set(product(*levels)):
        raise ValueError(f"{spec['node']}: CAD tessellation is not a rectangular box")
    if actual != oracle:
        raise ValueError(f"{spec['node']}: all world-space mesh corners must equal CAD")
    return levels


def metrics(spec, native, require_units=False, fault=False):
    objects = list(bpy.context.scene.objects)
    if len(objects) != 1 or objects[0].type != "MESH" or objects[0].name != spec["node"]:
        raise ValueError("unexpected imported object set")
    if require_units and (bpy.context.scene.unit_settings.system != "METRIC" or bpy.context.scene.unit_settings.scale_length != 1):
        raise ValueError("Blender meter units mismatch")
    o=objects[0]
    bpy.context.view_layer.update()
    if any(o.get(k) != v for k,v in {"basis":"D","assembly_revision":"D4200","cad_eligibility":"reference_only"}.items()):
        raise ValueError("mesh identity differs")
    bm=bmesh.new()
    try:
        bm.from_mesh(o.data)
        for v in bm.verts:
            v.co=o.matrix_world @ v.co
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=2e-6)
        points=[v.co for v in bm.verts]
        if fault:
            # Coordinated drift applied independently to both in-memory
            # derivatives. Both retain the six extrema and identical counts.
            # They are never saved back to the authoring or delivery files.
            corner=min(points,key=lambda v:tuple(v))
            corner.x+=.025
        bounds=[f(v.co[i] for v in bm.verts) for f in [min,max] for i in range(3)]
        if any(not math.isfinite(v) or abs(v-e/1000)>.0001 for v,e in zip(bounds,spec["bounds_mm"])):
            raise ValueError(f"mesh bounds differ {bounds}")
        if any(not e.is_manifold or not e.is_contiguous for e in bm.edges) or any(f.calc_area()<1e-12 for f in bm.faces):
            raise ValueError(f"non-manifold, non-oriented or degenerate surface: {len(bm.verts)} vertices, {len(bm.faces)} faces, {sum(not e.is_manifold for e in bm.edges)} boundary, {sum(not e.is_contiguous for e in bm.edges)} unoriented, {sum(f.calc_area()<1e-12 for f in bm.faces)} small")
        levels=None if fault else assert_cad_box(native,points,spec)
        if levels is not None:
            for face in bm.faces:
                vertices=[tuple(round(float(c),6) for c in v.co) for v in face.verts]
                if not any(all(v[i]==level for v in vertices)
                           for i in range(3) for level in levels[i]):
                    raise ValueError(f"{spec['node']}: triangle outside the six CAD faces")
        volume=bm.calc_volume(signed=True)
        if not math.isfinite(volume) or volume<=0:
            raise ValueError("invalid oriented mesh volume")
        if levels is not None:
            expected=math.prod(b-a for a,b in levels)
            if not math.isclose(volume,expected,rel_tol=1e-6,abs_tol=1e-9):
                raise ValueError(f"{spec['node']}: actual mesh volume differs from CAD")
        if fault:
            # Demonstrate that these two bounds-preserving mutant derivatives
            # still match each other under the old comparison and are each
            # rejected by the actual CAD oracle.
            try:
                assert_cad_box(native,points,spec)
            except ValueError as exc:
                if 'must equal CAD' not in str(exc):
                    raise
            else:
                raise ValueError(f"{spec['node']}: drifted corner escaped CAD comparison")
        return (len(bm.verts),len(bm.faces),volume)
    finally:
        bm.free()


def generate(geometry,spec):
    stem=spec["stem"]
    if (CAD/(stem+".glb")).exists() or (BLENDS/(stem+".blend")).exists():
        raise ValueError("refusing to overwrite an authored mesh")
    fresh()
    mesh=bpy.data.meshes.new(spec["node"])
    mesh.from_pydata(geometry["verts"],[],geometry["triangles"])
    mesh.update()
    mat=bpy.data.materials.new(spec["material"])
    mat.diffuse_color=spec["color"]
    mat.metallic=0
    mat.roughness=.55
    mesh.materials.append(mat)
    obj=bpy.data.objects.new(spec["node"],mesh)
    for k,v in {"basis":"D","assembly_revision":"D4200","cad_eligibility":"reference_only"}.items():
        obj[k]=v
    bpy.context.scene.collection.objects.link(obj)
    metrics(spec,geometry,True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLENDS/(stem+".blend")),compress=True)
    bpy.ops.export_scene.gltf(filepath=str(CAD/(stem+".glb")),export_format="GLB",export_yup=True,export_extras=True)


mode,*params=sys.argv[sys.argv.index("--")+1:]
if mode not in ["check","generate"] or len(params)!=1:
    raise ValueError("use check|generate <native-mesh.json>")
native=json.loads(Path(params[0]).read_text())
if set(native)!=set(D["parts"]):
    raise ValueError("incomplete native CAD oracle")
for ident,spec in D["parts"].items():
    oracle=native[ident]
    if mode=="generate":
        generate(native[ident],spec)
    stem=spec["stem"]
    bpy.ops.wm.open_mainfile(filepath=str(BLENDS/(stem+".blend")))
    authored=metrics(spec,oracle,True)
    authored_fault=metrics(spec,oracle,True,fault=True)
    fresh()
    bpy.ops.import_scene.gltf(filepath=str(CAD/(stem+".glb")))
    delivered=metrics(spec,oracle)
    delivered_fault=metrics(spec,oracle,fault=True)
    if authored[:2]!=delivered[:2] or abs(authored[2]-delivered[2])>1e-10:
        raise ValueError("geometry validation differs after GLB import")
    if authored_fault[:2]!=delivered_fault[:2] or abs(authored_fault[2]-delivered_fault[2])>1e-10:
        raise ValueError("shared drift fixture does not model the synchronized derivative failure")
    print(f"PASS {ident}: both derivatives match retained CAD corners, planes, volume {delivered}")
    print(f"PASS {ident}: unchanged-bounds shared-drift negative rejected (old derivative check would pass)")
print("Blender",bpy.app.version_string)
