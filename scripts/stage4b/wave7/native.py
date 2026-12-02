"""Generate or validate Wave 7 FreeCAD/STEP, and tessellate analytic originals."""
import argparse
import json
import math
from pathlib import Path

import FreeCAD as FC
import Part

ROOT = Path(__file__).resolve().parents[3]
D = json.loads((ROOT / "cad/stage4b/west-gate-wave7/spec.json").read_text())
DEST = ROOT / "cad/stage4b/west-gate-wave7"
V = FC.Vector


def shape(key):
    b = D["parts"][key]["bounds_mm"]
    return Part.makeBox(*(b[i+3]-b[i] for i in range(3)), V(*b[:3]))


def assert_valid(s, spec):
    b = s.BoundBox
    actual = [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
    if any(abs(a-b) > .00001 for a,b in zip(actual,spec["bounds_mm"])) or not s.isValid() or len(s.Solids) != 1:
        raise ValueError(f"Invalid solid/dimensions: {spec['node']} {actual}")
    if s.Volume <= 0 or not math.isfinite(s.Volume):
        raise ValueError("Invalid volume")


def check():
    meshes={}
    for key,spec in D["parts"].items():
        stem=spec["stem"]
        d = FC.openDocument(str(DEST / f"{stem}.FCStd"))
        obj=d.getObject(spec["node"])
        if obj is None or obj.PartID != key or obj.Revision != D["revision"]:
            raise ValueError("Wrong native part identity")
        if obj.TypeId != "Part::Box":
            raise ValueError("Expected an editable parametric FreeCAD box")
        box = spec["bounds_mm"]
        if tuple(getattr(obj, name).Value for name in ("Length", "Width", "Height")) != tuple(
            box[i+3] - box[i] for i in range(3)
        ):
            raise ValueError("Native editable dimensions differ")
        a=obj.Shape.copy()
        FC.closeDocument(d.Name)
        b=Part.read(str(DEST / f"{stem}.step"))
        expected=shape(key)
        for s in [a,b,expected]:
            assert_valid(s,spec)
        for s in [a,b]:
            if abs(s.Volume-expected.Volume)>.001 or s.cut(expected).Volume>.001 or expected.cut(s).Volume>.001:
                raise ValueError(f"native/STEP differs from analytic construction: {stem}")
        vertices,triangles=a.tessellate(.14)
        meshes[key]={"verts":[[x/1000 for x in v] for v in vertices],"triangles":triangles}
        print(f"PASS {key}: FCStd, STEP and analytic solid agree; volume={a.Volume:.3f} mm³")
    return meshes


def generate():
    for key,spec in D["parts"].items():
        stem=spec["stem"]
        if any((DEST / f"{stem}.{suffix}").exists() for suffix in ["FCStd","step"]):
            raise ValueError("refusing to overwrite a native original")
    for key,spec in D["parts"].items():
        stem=spec["stem"]
        d=FC.newDocument(stem)
        o=d.addObject("Part::Box",spec["node"])
        b=spec["bounds_mm"]
        o.Length,o.Width,o.Height=(b[i+3]-b[i] for i in range(3))
        o.Placement.Base=V(*b[:3])
        o.addProperty("App::PropertyString","PartID")
        o.PartID=key
        o.addProperty("App::PropertyString","Revision")
        o.Revision=D["revision"]
        d.recompute()
        d.saveAs(str(DEST / f"{stem}.FCStd"))
        Part.export([o],str(DEST / f"{stem}.step"))
        FC.closeDocument(d.Name)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--generate",action="store_true")
    parser.add_argument("--mesh",type=Path)
    options=parser.parse_args()
    if options.generate:
        generate()
    meshes=check()
    if options.mesh:
        with options.mesh.open("x") as f:
            json.dump(meshes,f)
    print("FreeCAD", ".".join(FC.Version()[:3]), "OCCT", Part.OCC_VERSION)
