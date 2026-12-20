"""Inspect the Wave 8 reference installation using reopened STEP solids."""
import argparse
import importlib.util
from itertools import combinations
import json
import subprocess
import tempfile
from pathlib import Path

import FreeCAD as FC
import Part

ROOT = Path(__file__).resolve().parents[3]
CAD = ROOT / "cad/stage4b/west-gate-wave8"
spec = importlib.util.spec_from_file_location("wave7", ROOT / "scripts/stage4b/wave7/sweep.py")
wave7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wave7)
wave7.PARTS.update({
    key: CAD / (part["stem"] + ".step")
    for key, part in json.loads((CAD / "spec.json").read_text())["parts"].items()
})
V = FC.Vector
Z = V(0, 0, 1)
cases_script = """
import fs from 'node:fs';
import {sitingModel} from './assembly/stage4b-wave8/siting.mjs';
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const catalog=read('assembly/stage4b-wave8/catalog.json');
const design=read('assembly/stage4b-wave3/design.json');
console.log(JSON.stringify([4200,4600].flatMap(span=>['A','B','C','D','E'].map(situation=>[
 span,situation,sitingModel(catalog,design,{span,situation})
]))));
"""

def close(label, value, expected, tolerance=.001):
    if abs(value - expected) > tolerance:
        raise ValueError(f"{label}: {value} vs {expected}")

def assert_contact(a, b, area):
    close("interface area", wave7.face_area(a, b), area, .01)
    close("interface volume", a.common(b).Volume, 0)

def inspect(span, case, shapes):
    rows = {"span_mm": span, "case": case, "foot_seating_mm2": 0,
            "checked_leaf_site_pairs": 0, "combined_poses": 0, "combined_pairs": 0}
    for side, sign in (("L", -1), ("R", 1)):
        base, foot, post, lower, upper = (shapes[side + "-" + part] for part in
                                            ("base","foot","post","bearing-0","bearing-1"))
        assert_contact(base, foot, 211600)
        assert_contact(post, foot, 90000)
        assert_contact(post, shapes["lintel"], 90000)
        rows["foot_seating_mm2"] += 211600
        close("half post spacing", post.BoundBox.Center.x, sign * span/2)
        close("coaxial X", lower.BoundBox.Center.x, upper.BoundBox.Center.x)
        close("coaxial Y", lower.BoundBox.Center.y, upper.BoundBox.Center.y)
    close("post tops match", shapes["L-post"].BoundBox.ZMax, shapes["R-post"].BoundBox.ZMax)
    close("lintel underside", shapes["lintel"].BoundBox.ZMin, 3000)

    if "landing" in shapes:
        for name in ("L-base","R-base","L-foot","R-foot"):
            dis, volume = wave7.distance(shapes[name],shapes["landing"])
            if dis < 9.999 or volume > .001:
                raise ValueError(f"{name} occupies reserved terrain slot: {dis}, {volume}")
    if "stairs" in shapes:
        assert_contact(shapes["landing"],shapes["stairs"],120000)

    solids = {n:s for n,s in shapes.items() if n in ("landing","stairs")}
    if "landing" not in solids:
        # A and B are a flat reference grade with independent foundation beds.
        solids["grade-datum"] = Part.makePlane(5600,3200,V(-2800,-800,0))
    stairs_y = shapes["stairs"].BoundBox.YMax if "stairs" in shapes else None
    minima = {key: float("inf") for key in solids}
    step_margin = float("inf")
    for name, shape in shapes.items():
        if name[2:3] not in ("B","R") or not name.startswith(("L-","R-")):
            continue
        side = -1 if name.startswith("L-") else 1
        pivot = V(side * (span/2-300),200,0)
        for angle in wave7.ANGLES:
            moved = shape.copy()
            moved.rotate(pivot,Z,-side * angle)
            box = moved.BoundBox
            if (box.XMin < -2800 or box.XMax > 2800 or box.YMin < -800 or box.YMax > 2400):
                raise ValueError(f"{name} projects outside the reference grade: {angle}")
            if stairs_y is not None:
                step_margin = min(step_margin, box.YMin - stairs_y)
            for other, solid in solids.items():
                dis, volume = wave7.distance(moved,solid)
                if dis <= .001 or volume > .001:
                    raise ValueError(f"unintended {name}/{other} contact: {angle} degrees")
                minima[other] = min(minima[other],dis)
                rows["checked_leaf_site_pairs"] += 1
    if case == "E":
        sites = set(solids)
        leaf_parts = [name for name in shapes if wave7.moving(name)]
        for left_angle, right_angle in wave7.KEY_POSES:
            placed = dict(shapes)
            for name in leaf_parts:
                side = -1 if name.startswith("L-") else 1
                angle = left_angle if side == -1 else right_angle
                placed[name] = shapes[name].copy()
                placed[name].rotate(V(side * (span/2-300),200,0),Z,-side * angle)
            bboxes = {name:wave7.bounds(shape) for name,shape in placed.items()}
            for a,b in combinations(placed,2):
                if a in sites or b in sites:
                    continue  # component/site tests are already exercised through all 19 angles
                rows["combined_pairs"] += 1
                gap = wave7.box_distance(bboxes[a],bboxes[b])
                expected = wave7.expected_area(a,b,span==4200)
                if expected is not None and gap > .001:
                    raise ValueError(f"lost designated contact {a}/{b}")
                if gap <= .001:
                    dis,volume = wave7.distance(placed[a],placed[b])
                    if volume > .001 or ((dis <= .001) != (expected is not None)):
                        raise ValueError(f"unexpected combined pose {left_angle},{right_angle}: {a}/{b}, {dis}, {volume}")
            rows["combined_poses"] += 1
    rows.update(site_clearance_mm={k:round(v,6) for k,v in minima.items()},
                stairs_y_margin_mm=None if stairs_y is None else round(step_margin,6))
    if "stairs" in solids:
        # Intrude at the closed doorway and raise the top tread to the leaf height.
        bad_stair = solids["stairs"].translated(V(0,1000,400))
        if shapes["L-B06"].common(bad_stair).Volume <= .001:
            raise ValueError("wrong stair position/height control was not detected")
    return rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(subprocess.check_output(["node","--input-type=module","-e",cases_script],cwd=ROOT,text=True))
    result = []
    with tempfile.TemporaryDirectory() as tmp:
        for span, case, doc in data:
            source = Path(tmp) / "placement.json"
            source.write_text(json.dumps(doc))
            shapes = wave7.read(source)
            result.append(inspect(span,case,shapes))
        wrong = data[0][2]
        wrong["unit"] = "mm"
        source.write_text(json.dumps(wrong))
        try:
            wave7.read(source)
        except ValueError as exc:
            if str(exc) != "wrong pose units/frame":
                raise
        else:
            raise ValueError("wrong unit control unexpectedly passed")
    with args.out.open("x") as stream:
        json.dump(result,stream,indent=2)
    print("STEP cases:", len(result), "leaf/site checks:", sum(r["checked_leaf_site_pairs"] for r in result))

if __name__ == "__main__":
    main()
