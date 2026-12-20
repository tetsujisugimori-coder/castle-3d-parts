"""Compare canonical D1 and nominal 4,200 mm STEP geometry at finite poses."""
import argparse
from functools import lru_cache
from itertools import combinations, product
import json
import math
from pathlib import Path
import FreeCAD as FC
import Part

ROOT = Path(__file__).resolve().parents[3]
CAD = ROOT / "cad/stage4b"
V = FC.Vector
Z = V(0, 0, 1)
DIST = .001  # mm; reporting tolerance, not certified OCCT error bound
VOL = .001   # mm³
BASE_DOC = ROOT / "assembly/stage4b-wave2/example.json"
COMPARE_DOC = ROOT / "assembly/stage4b-wave7/example.json"
NEW_DIR = CAD / "west-gate-wave7"
PARTS = {
    "YAM-WEST-LEFT-BOARD": CAD / "west-gate-left/west-gate-board-draft.step",
    "YAM-WEST-LEFT-RAIL": CAD / "west-gate-left/west-gate-rail-draft.step",
}
for wave in (2, 3):
    d = json.loads((ROOT / f"assembly/stage4b-wave{wave}/design.json").read_text())
    PARTS.update({k: CAD / f"west-gate-wave{wave}/{v['stem']}.step" for k, v in d["parts"].items()})
d = json.loads((NEW_DIR / "spec.json").read_text())
PARTS.update({k: NEW_DIR / (v["stem"] + ".step") for k, v in d["parts"].items()})
KEY_POSES = ((0, 0), (30, 0), (0, 30), (30, 30), (45, 45), (60, 60), (90, 90), (30, 60), (60, 30), (90, 45), (45, 90))
ANGLES = tuple(range(0, 91, 5))


def distance(a, b):
    dist = a.distToShape(b)[0]
    vol = a.common(b).Volume if dist <= DIST else 0.0
    if min(dist, vol) < 0 or not math.isfinite(dist + vol):
        raise ValueError("invalid BRep query")
    return dist, vol


def bounds(s):
    b = s.BoundBox
    return (b.XMin, b.YMin, b.ZMin, b.XMax, b.YMax, b.ZMax)


def box_distance(a, b):
    return math.hypot(*(max(0, a[i] - b[i+3], b[i] - a[i+3]) for i in range(3)))


def face_area(s, t):
    return sum(a.common(b).Area for a in s.Faces for b in t.Faces)


def read(document):
    d = json.loads(document.read_text())
    if "assembly" in d:
        d = d["assembly"]
    if d["unit"] != "m" or d["frame"] != "right-handed-Z-up":
        raise ValueError("wrong pose units/frame")
    placements = d["instances"]
    if len(placements) != len({p["id"] for p in placements}):
        raise ValueError("duplicate placement")
    source = {k: Part.read(str(PARTS[k])) for k in {p["definition_id"] for p in placements}}
    for k, s in source.items():
        if not s.isValid() or len(s.Solids) != 1 or s.Volume <= 0:
            raise ValueError(f"invalid STEP asset: {k}")
    shapes = {}
    for p in placements:
        shape = source[p["definition_id"]].copy()
        shape.rotate(V(), Z, p["yaw_quarters"]*90)
        shape.translate(V(*(x*1000 for x in p["translation_m"])))
        shapes[p["id"]] = shape
    return shapes


def moving(n):
    return n[0] if n[2:3] in ("B", "R") or n[2:].startswith("pin-") else None


def expected_area(a, b, new):
    if {a,b} in ({"lintel","L-post"},{"lintel","R-post"}):
        return 90000
    if a[:2] != b[:2]:
        return None
    p,q = sorted((a[2:], b[2:]))
    if p.startswith("B0") and q.startswith("R0"):
        return (70 if new and p == "B06" else 270) * 150
    if q.startswith("pin-") and p == f"R0{int(q[-1])+1}":
        return 2500
    if p.startswith("bearing") and q == "post":
        return 2800
    if (p,q)==("base","foot"):
        return 211600
    if (p,q)==("foot","post"):
        return 90000
    return None


def evaluate(shapes, half_axes, new):
    expected_count = 31 if new else 26
    if len(shapes) != expected_count:
        raise ValueError(f"geometry selection {len(shapes)} != {expected_count}")
    pivots = {"L":V(-half_axes, 200, 0), "R":V(half_axes, 200, 0)}

    @lru_cache(None)
    def at(n, ang):
        s = shapes[n]
        side = moving(n)
        if ang and side:
            s = s.copy()
            s.rotate(pivots[side], Z, ang if side=="L" else -ang)
        return s, bounds(s)

    key_poses = {f"{a},{b}": {"minimum_nondesignated_mm": None, "minimum_pair":None,"max_intersection_mm3":0.0,"checked_pairs":0,"designated_contacts":0,"failures":[]} for a,b in KEY_POSES}
    pairs = []
    for n,m in combinations(sorted(shapes), 2):
        l,r = moving(n),moving(m)
        area = expected_area(n,m,new)
        if area is not None:
            actual = face_area(shapes[n],shapes[m])
            if abs(area-actual)>.01 or l!=r:
                raise ValueError(f"expected contact {n} / {m} area/relative motion: {actual} vs {area}")
        else:
            actual = None

        def pose(a,b,side):
            return a if side=="L" else b if side=="R" else 0

        def observe(a,b):
            x,xb=at(n,pose(a,b,l))
            y,yb=at(m,pose(a,b,r))
            return x,y,box_distance(xb,yb)

        def assessment(d,v):
            return v>VOL or (d<=DIST and area is None) or (d>DIST and area is not None)

        for a,b in KEY_POSES:
            x,y,lo=observe(a,b)
            row=key_poses[f"{a},{b}"]
            row["checked_pairs"]+=1
            if area is None and lo>DIST and row["minimum_nondesignated_mm"] is not None and lo>row["minimum_nondesignated_mm"]:
                continue  # AABB certified disjoint and cannot improve the exact minimum at this pose
            dis,vol=distance(x,y)
            if area is not None:
                row["designated_contacts"]+=1
            else:
                best=row["minimum_nondesignated_mm"]
                if best is None or dis<best:
                    row["minimum_nondesignated_mm"],row["minimum_pair"]=dis,[n,m]
            row["max_intersection_mm3"]=max(row["max_intersection_mm3"],vol)
            if assessment(dis,vol):
                row["failures"].append([n,m,dis,vol])

        # Same-leaf or fixed-fixed relative placement does not change under
        # rigid motion. Opposite leaves exercise a complete 5-degree grid.
        if l == r:
            choices = [(0,0)]
        elif l and r:
            choices = list(product(ANGLES,repeat=2))
        elif l == "L" or r == "L":
            choices = [(a,0) for a in ANGLES]
        else:
            choices = [(0,b) for b in ANGLES]
        low,peak,closest,rejected=math.inf,0,None,[]
        for a,b in choices:
            x,y,lo=observe(a,b)
            if lo>DIST and lo>low:
                continue
            d,v=distance(x,y)
            if d<low:
                low,closest=d,[a,b]
            peak=max(peak,v)
            if assessment(d,v):
                rejected.append([a,b,d,v])
        pairs.append({"parts":[n,m],"samples":len(choices),"minimum_mm":low,
            "max_intersection_mm3":peak,"closest_ab_deg":closest,"designated_contact_mm2":actual,
            "failures":rejected})
    return key_poses,pairs


def negative_checks(d1, candidate):
    railla,railra=(d1[k].translated(V(dx,0,0)) for k,dx in (("L-R01",200),("R-R01",-200)))
    by_x = min(bounds(railla)[3],bounds(railra)[3])-max(bounds(railla)[0],bounds(railra)[0])
    v=distance(railla,railra)[1]
    if abs(by_x-360)>.001 or abs(v-9_180_000)>.001:
        raise ValueError("canonical D1 A control drift")

    r=candidate["R-R01"].translated(V(-41,0,0))
    l=candidate["L-R01"]
    intersection=distance(l,r)[1]
    if abs(intersection-25_500)>.001:
        raise ValueError("1 mm rail overlap control was not detected")
    separation = distance(candidate["L-foot"],candidate["L-post"].translated(V(0,0,1)))[0]
    if abs(separation-1)>.001:
        raise ValueError("1 mm prescribed support gap control was not detected")
    left_pin=candidate["L-pin-0"].translated(V(4,0,0))
    axis_error=distance(candidate["L-bearing-0"],left_pin)[1]
    if axis_error<=VOL:
        raise ValueError("offset pin axis control was not detected")
    tilt=candidate["L-pin-0"].copy()
    tilt.rotate(V(-1800,200,400),V(0,1,0),10)
    axis_tilt=distance(candidate["L-bearing-0"],tilt)[1]
    if axis_tilt<=VOL:
        raise ValueError("tilted pin axis control was not detected")
    return {"A_shift_only":{"overlap_mm":by_x,"single_rail_intersection_mm3":v},
            "one_mm_rail_penetration_mm3":intersection,"one_mm_support_gap_mm":separation,
            "offset_pin_intersection_mm3":axis_error,"tilted_pin_intersection_mm3":axis_tilt}


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--candidate",type=Path,default=COMPARE_DOC)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    base, candidate=read(BASE_DOC),read(args.candidate)
    results={"status_scope":"finite nominal model; no continuous, historical, site or physical approval",
        "software":{"FreeCAD":".".join(FC.Version()[:3]), "OCCT":Part.OCC_VERSION},
        "angle_increment_deg":5,"distance_tolerance_mm":DIST,"volume_tolerance_mm3":VOL,
        "angles":{"left_positive":"CCW","right_positive":"CW (clockwise signed negative in CAD)"},
        "negative_controls":negative_checks(base,candidate),"models":{}}
    success=True
    for model,data,pivot,new in [("D1",base,2000,False),("D4200",candidate,1800,True)]:
        poses, pairs=evaluate(data,pivot,new)
        success=success and all(not r["failures"] for r in [*poses.values(),*pairs])
        print(model,len(pairs),"pairs",sum(row["samples"] for row in pairs),"pair-angle conditions",
              "failure pairs",sum(bool(row["failures"]) for row in pairs))
        best=min((r["minimum_mm"],r["parts"]) for r in pairs if r["designated_contact_mm2"] is None)
        print(model,"min non-designated separation",best)
        results["models"][model]={"placements":len(data),"checked_poses":poses,"pairs":pairs,
                                  "minimum_non_designated":best}
    results["status"]="PASS" if success else "FAIL"
    with args.out.open("x") as stream:
        json.dump(results,stream,indent=2,allow_nan=False)
        stream.write("\n")
    if not success:
        raise SystemExit("unexpected contact or penetration detected")
