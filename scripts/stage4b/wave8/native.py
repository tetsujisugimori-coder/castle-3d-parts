"""Produce editable FreeCAD geometry and validate its shape after FCStd and STEP re-open."""
import argparse
import json
import math
from pathlib import Path

import FreeCAD as FC
import Part

ROOT = Path(__file__).resolve().parents[3]
CAD = ROOT / "cad/stage4b/west-gate-wave8"
SPEC = json.loads((CAD / "spec.json").read_text())
V = FC.Vector


def lengths(bounds):
    return [bounds[i + 3] - bounds[i] for i in range(3)]


def solid_box(bounds):
    return Part.makeBox(*lengths(bounds), V(*bounds[:3]))


def expected_shape(part):
    main, *additions = map(solid_box, part["solids_mm"])
    if additions:
        main = main.fuse(additions)
    for cutout in part["cutouts_mm"]:
        main = main.cut(solid_box(cutout))
    return main.removeSplitter()


def generate_part(part_id, part, output):
    doc = FC.newDocument("WestGateWave8")
    try:
        def editable_box(name, bounds):
            box = doc.addObject("Part::Box", name)
            box.Length, box.Width, box.Height = lengths(bounds)
            box.Placement.Base = V(*bounds[:3])
            return box

        main = editable_box(part["node"] if not part["cutouts_mm"] and len(part["solids_mm"]) == 1 else "BodyBox",
                            part["solids_mm"][0])
        additions = [editable_box(f"Tread{i}", bounds) for i, bounds in enumerate(part["solids_mm"][1:], 2)]
        if additions:
            fusion = doc.addObject("Part::MultiFuse", part["node"])
            fusion.Shapes = [main, *additions]
            fusion.Refine = True
            main = fusion
        for i, bounds in enumerate(part["cutouts_mm"], 1):
            final = i == len(part["cutouts_mm"])
            cut = doc.addObject("Part::Cut", part["node"] if final else f"Opening{i}")
            cut.Base = main
            cut.Tool = editable_box(f"Slot{i}", bounds)
            cut.Refine = True
            main = cut
        main.addProperty("App::PropertyString", "PartID")
        main.addProperty("App::PropertyString", "Revision")
        main.PartID = part_id
        main.Revision = SPEC["revision"]
        doc.recompute()
        for item in doc.Objects:
            if item.ViewObject:
                item.ViewObject.Visibility = item == main
        doc.saveAs(str(output / f'{part["stem"]}.FCStd'))
        Part.export([main], str(output / f'{part["stem"]}.step'))
    finally:
        FC.closeDocument(doc.Name)


def verify_shape(shape, expected, part, filename):
    bbox = shape.BoundBox
    actual_bounds = (bbox.XMin, bbox.YMin, bbox.ZMin, bbox.XMax, bbox.YMax, bbox.ZMax)
    if not shape.isValid() or len(shape.Solids) != 1 or any(
        not math.isclose(value, target, abs_tol=1e-5, rel_tol=0)
        for value, target in zip(actual_bounds, part["bounds_mm"])
    ):
        raise ValueError(f"Invalid solid or dimensions: {filename} {actual_bounds}")
    if shapes_differ(shape, expected):
        raise ValueError(f"Unexpected BREP occupancy: {filename}")


def shapes_differ(shape, expected):
    tolerance_mm3 = 0.001
    return (abs(shape.Volume - expected.Volume) > tolerance_mm3
            or shape.cut(expected).Volume > tolerance_mm3
            or expected.cut(shape).Volume > tolerance_mm3)


def check_part(part_id, part, source):
    stem = part["stem"]
    native_path = source / f"{stem}.FCStd"
    step_path = source / f"{stem}.step"
    document = FC.openDocument(str(native_path))
    try:
        obj = document.getObject(part["node"])
        if obj is None or obj.PartID != part_id or obj.Revision != SPEC["revision"]:
            raise ValueError(f"Unexpected CAD part identity: {native_path}")
        native = obj.Shape.copy()
    finally:
        FC.closeDocument(document.Name)
    step = Part.read(str(step_path))
    expected = expected_shape(part)
    verify_shape(native, expected, part, native_path)
    verify_shape(step, expected, part, step_path)
    # An internal cavity preserves all six bounding coordinates but changes occupancy.
    inward = native.copy()
    bounds = part["solids_mm"][0]
    centre = [(bounds[i] + bounds[i + 3]) / 2 for i in range(3)]
    inward = inward.cut(Part.makeBox(1, 1, 1, V(*centre)))
    if not shapes_differ(inward, expected):
        raise ValueError(f"Same-bounds cavity fault escaped: {stem}")
    vertices, triangles = native.tessellate(0.10)
    print(f"PASS {part_id}: FCStd and STEP match verified solid; {native.Volume:.3f} mm³")
    return {
        "verts": [[coordinate / 1000 for coordinate in vertex] for vertex in vertices],
        "triangles": triangles,
        "volume_m3": native.Volume / 1e9,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate-to", type=Path)
    parser.add_argument("--mesh", type=Path)
    args = parser.parse_args()
    location = args.generate_to or CAD
    if args.generate_to:
        location.mkdir(parents=True, exist_ok=True)
        outputs = [location / f'{part["stem"]}.{extension}' for part in SPEC["parts"].values()
                   for extension in ("FCStd", "step")]
        if any(path.exists() for path in outputs):
            raise FileExistsError("Select a fresh output directory for FreeCAD regeneration")
        for part_id, part in SPEC["parts"].items():
            generate_part(part_id, part, location)
    meshes = {part_id: check_part(part_id, part, location) for part_id, part in SPEC["parts"].items()}
    if args.mesh:
        with args.mesh.open("x") as stream:
            json.dump(meshes, stream)
    print("FreeCAD", ".".join(FC.Version()[:3]), "OCCT", Part.OCC_VERSION)


if __name__ == "__main__":
    main()
