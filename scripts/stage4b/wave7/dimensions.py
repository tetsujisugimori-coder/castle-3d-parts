"""Read the closed placement geometry from real STEP files, in millimetres."""
import argparse
import json
import math
from pathlib import Path

from sweep import BASE_DOC, COMPARE_DOC, ROOT, bounds, read

D2_DOC = ROOT / "assembly/stage4b-wave3/example.json"
EPS = .00001


def dims(s):
    b = bounds(s)
    return [b[i+3]-b[i] for i in range(3)]


def check(v, x):
    if isinstance(x, (list, tuple)):
        return len(v) == len(x) and all(check(a,b) for a,b in zip(v,x))
    return math.isclose(v,x,abs_tol=EPS,rel_tol=0)


def cylinder(s, radius):
    matches = [f.Surface for f in s.Faces if getattr(f.Surface,"Radius",None) == radius]
    if len(matches) != 1:
        raise ValueError(f"cylinder profile ambiguous, radius={radius}")
    return {"radius_mm":radius,"centre_mm":list(matches[0].Center),"direction":list(matches[0].Axis)}


def measurements(shapes):
    a,b = (bounds(shapes[f"{side}-post"]) for side in "LR")
    centre_distance = (b[0] + b[3] - a[0] - a[3]) / 2
    axes = {}
    data = {}
    for side in "LR":
        pins = [cylinder(shapes[f"{side}-pin-{i}"],25) for i in range(2)]
        bores = [cylinder(shapes[f"{side}-bearing-{i}"],27) for i in range(2)]
        for pin,bore in zip(pins,bores):
            # An analytic cylinder axis need not have the same sign in CAD
            # and STEP; the intended motion is signed about world +Z.
            if not check(pin["centre_mm"],bore["centre_mm"]) or any(
                not check([abs(k) for k in surface["direction"]],[0,0,1])
                for surface in [pin,bore]
            ):
                raise ValueError("bearing/pin axis mismatch")
        axes[side] = {"pins":pins,"bores":bores}
        k=lambda piece: shapes[f"{side}-{piece}"]
        boards = [bounds(k(f"B{i:02d}")) for i in range(1,7)]
        sorted_boards=sorted(boards,key=lambda b:b[0])
        data[side] = {
          "post_mm":dims(k("post")),
          "post_centre_mm":[sum(bounds(k("post"))[j+3*i] for i in range(2))/2 for j in (0,1)]+[0],
          "board_widths_mm":[q[3]-q[0] for q in boards],
          "board_field_width_mm":max(q[3] for q in boards)-min(q[0] for q in boards),
          "board_gaps_mm":[high[0]-low[3] for low,high in zip(sorted_boards,sorted_boards[1:])],
          "board_height_mm":boards[0][5]-boards[0][2],"board_thickness_mm":boards[0][4]-boards[0][1],
          "rail_mm":[dims(k(f"R0{i}")) for i in (1,2)],
          "leaf_board_bottom_mm":boards[0][2],
          "leaf_depth_with_rails_mm":max(bounds(k("R01"))[4],boards[0][4])-min(bounds(k("R01"))[1],boards[0][1])
        }
        if "lintel" in shapes:
            data[side]["support"]={
                "foot_mm":dims(k("foot")),"foot_bottom_mm":bounds(k("foot"))[2],"foot_top_mm":bounds(k("foot"))[5],
                "base_mm":dims(k("base")),"base_bottom_mm":bounds(k("base"))[2],"base_top_mm":bounds(k("base"))[5]}
    a,b = [bounds(shapes[f"{side}-R01"]) for side in "LR"]
    u,w = [bounds(shapes[f"{side}-B06"]) for side in "LR"]
    output = {
        "post_centres_mm":centre_distance,
        "inside_post_spacing_mm":bounds(shapes["R-post"])[0]-bounds(shapes["L-post"])[3],
        "axis_spacing_mm":axes["R"]["pins"][0]["centre_mm"][0]-axes["L"]["pins"][0]["centre_mm"][0],
        "closed_rail_gap_mm":b[0]-a[3],"closed_board_gap_mm":w[0]-u[3],
        "sides":data, "axes":axes,
        "lintel":({"dimensions_mm":dims(shapes["lintel"]),"bottom_mm":bounds(shapes["lintel"])[2]}
                  if "lintel" in shapes else None),
    }
    return output


def accept(v, new, support):
    expected = {
     "post_centres_mm":4200 if new else 4600,
     "inside_post_spacing_mm":3900 if new else 4300,
     "axis_spacing_mm":3600 if new else 4000,
     "closed_rail_gap_mm":40,"closed_board_gap_mm":170,
    }
    for k,x in expected.items():
        if not check(v[k],x):
            raise ValueError(f"{k}: measured={v[k]}, expected={x}")
    for i,s in enumerate("LR"):
        d=v["sides"][s]
        e={"board_widths_mm":([270]*5+[70] if new else [270]*6),
           "board_gaps_mm":[20]*5,
           "board_field_width_mm":1520 if new else 1720,"board_height_mm":2850,"board_thickness_mm":130,
           "post_mm":[300,300,3000],"leaf_depth_with_rails_mm":300,"leaf_board_bottom_mm":20,
           "rail_mm":[[1650 if new else 1850,170,150]]*2,
           "post_centre_mm":[expected["post_centres_mm"]*(i-.5),200,0]}
        for k,x in e.items():
            if not check(d[k],x):
                raise ValueError(f"{s}/{k}: measured={d[k]}, expected={x}")
        for j,bearing_z in enumerate((400,2100)):
            if not check(v["axes"][s]["pins"][j]["centre_mm"],[expected["axis_spacing_mm"]*(i-.5),200,bearing_z]):
                raise ValueError("unexpected pin centre")
        if support:
            for k,x in {"foot_mm":[460,460,150],"foot_bottom_mm":-150,"foot_top_mm":0,
                        "base_mm":[720,720,200],"base_bottom_mm":-350,"base_top_mm":-150}.items():
                if not check(d["support"][k],x):
                    raise ValueError(f"unexpected support datum: {s}/{k}")
    if support:
        if not check(v["lintel"]["dimensions_mm"],[5100 if new else 5500,390,390]) or not check(v["lintel"]["bottom_mm"],3000):
            raise ValueError("unexpected lintel geometry")
    elif v["lintel"] is not None:
        raise ValueError("D1 comparison input unexpectedly includes a lintel")


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True,type=Path)
    q=p.parse_args()
    doc={"measurement":"closed STEP solids; design coordinate X span, Y depth, Z up in mm", "models":{}}
    for name,path,new,support in (("D1",BASE_DOC,False,False),("D2",D2_DOC,False,True),("D4200",COMPARE_DOC,True,True)):
        values=measurements(read(path))
        accept(values,new,support)
        doc["models"][name]=values
        print(f"PASS {name}: post centres {values['post_centres_mm']:.0f}, axis centres {values['axis_spacing_mm']:.0f}, closed rail/board gaps {values['closed_rail_gap_mm']:.0f}/{values['closed_board_gap_mm']:.0f} mm")
    with q.out.open("x") as stream:
        json.dump(doc,stream,indent=2,allow_nan=False)
        stream.write("\n")
