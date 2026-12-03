"""Produce and validate editable Blender masters and meter-scale glTF from CAD."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[3]
CAD = ROOT / "cad/stage4b/west-gate-wave8"
BLENDER = ROOT / "blender/stage4b/wave8"
SPEC = json.loads((CAD / "spec.json").read_text())
IDENTITY = {
    "basis": SPEC["basis"],
    "assembly_revision": SPEC["revision"],
    "cad_eligibility": SPEC["eligibility"],
}


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1


def make_blend_and_glb(part, oracle, blend_file, glb_file):
    fresh()
    mesh = bpy.data.meshes.new(part["node"])
    mesh.from_pydata(oracle["verts"], [], oracle["triangles"])
    mesh.update()
    mat = bpy.data.materials.new(part["material"])
    mat.diffuse_color = part["color"]
    mat.roughness = 0.8
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(part["node"], mesh)
    bpy.context.scene.collection.objects.link(obj)
    for key, value in IDENTITY.items():
        obj[key] = value
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_file.resolve()), compress=True)
    bpy.ops.export_scene.gltf(filepath=str(glb_file.resolve()), export_format="GLB", export_yup=True, export_extras=True)


def triangle_key(points):
    return tuple(sorted(tuple(round(float(coord), 6) for coord in point) for point in points))


def shape_keys(expected, candidate):
    if candidate != expected:
        raise ValueError("Tessellated faces differ from verified FreeCAD shape")


def verify(part, oracle, check_units):
    objects = bpy.context.scene.objects
    if len(objects) != 1 or objects[0].type != "MESH" or objects[0].name != part["node"]:
        raise ValueError("Unexpected object count or mesh identity")
    units = bpy.context.scene.unit_settings
    if check_units and (units.system != "METRIC" or units.scale_length != 1):
        raise ValueError("Authoring unit differs from one metre")
    obj = objects[0]
    for key, value in IDENTITY.items():
        if obj.get(key) != value:
            raise ValueError(f"Missing or wrong part property: {key}")
    bpy.context.view_layer.update()
    coords = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    basis_triangles = Counter(triangle_key(oracle["verts"][i] for i in face) for face in oracle["triangles"])
    triangles = Counter(triangle_key(coords[i] for i in face.vertices) for face in obj.data.polygons)
    shape_keys(basis_triangles, triangles)
    # Shift a single tessellated point inside the overall bounds. Derivative agreement
    # and dimensions would not catch this drift if it occurred before both exports.
    triangle = next(iter(triangles))
    a, b, c = triangle
    perturbed = triangles.copy()
    perturbed[triangle] -= 1
    if not perturbed[triangle]:
        del perturbed[triangle]
    midpoint = [(a[i] + b[i] + c[i]) / 3 for i in range(3)]
    perturbed[triangle_key([midpoint, b, c])] += 1
    try:
        shape_keys(basis_triangles, perturbed)
    except ValueError:
        pass
    else:
        raise ValueError("The known bad face passed CAD comparison")
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        for vertex in bm.verts:
            vertex.co = obj.matrix_world @ vertex.co
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=2e-6)
        if any(not edge.is_manifold or not edge.is_contiguous for edge in bm.edges):
            raise ValueError("Open or inconsistently oriented mesh")
        if any(face.calc_area() < 1e-12 for face in bm.faces):
            raise ValueError("Degenerate triangle")
        volume = bm.calc_volume(signed=True)
        if not math.isclose(volume, oracle["volume_m3"], rel_tol=2e-6, abs_tol=1e-9):
            raise ValueError(f"Signed mesh volume differs from CAD: {volume}")
    finally:
        bm.free()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("native_mesh", type=Path)
    parser.add_argument("--generate-glb-to", type=Path)
    parser.add_argument("--generate-blender-to", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if bool(args.generate_glb_to) != bool(args.generate_blender_to):
        parser.error("Provide both generation destinations, or neither to check tracked assets")
    meshes = json.loads(args.native_mesh.read_text())
    if set(meshes) != set(SPEC["parts"]):
        raise ValueError("Incomplete CAD export")
    glb_dir = args.generate_glb_to or CAD
    blend_dir = args.generate_blender_to or BLENDER
    if args.generate_glb_to:
        for path in (glb_dir, blend_dir):
            path.mkdir(parents=True, exist_ok=True)
        outputs = [directory / f'{part["stem"]}.{extension}' for part in SPEC["parts"].values()
                   for directory, extension in ((glb_dir, "glb"), (blend_dir, "blend"))]
        if any(path.exists() for path in outputs):
            raise FileExistsError("Select fresh destinations for Blender regeneration")
    for part_id, part in SPEC["parts"].items():
        oracle = meshes[part_id]
        stem = part["stem"]
        blend = blend_dir / f"{stem}.blend"
        glb = glb_dir / f"{stem}.glb"
        if args.generate_glb_to:
            make_blend_and_glb(part, oracle, blend, glb)
        bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()))
        verify(part, oracle, check_units=True)
        fresh()
        bpy.ops.import_scene.gltf(filepath=str(glb.resolve()))
        verify(part, oracle, check_units=False)
        print(f"PASS {part_id}: Blender and GLB reimport match CAD triangles, units and signed volume")
    print("Blender", bpy.app.version_string)


if __name__ == "__main__":
    main()
