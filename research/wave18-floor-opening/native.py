"""Stage 4-B Wave 18 exploratory primary CAD. Build beside frozen W17."""
import sys, hashlib, importlib.util, json, re
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
root=here.parents[1]
spec=importlib.util.spec_from_file_location("fixed_w17",root/"scripts/stage4b/wave17/native.py")
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
import FreeCAD as App,Part
B=w.box; V=App.Vector; EPS=1e-4
variants=("one","two","slope")
def translated(q,*d):
    q=q.copy();q.translate(V(*d));return q
def dump(p,data): p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
def overlaps(q,m):
    return {k:round(n,4) for k,s in m.items() if (n:=w.inter(q,s))>EPS}
def contacts(q,m):
    return {k:round(n,4) for k,s in m.items()
            if all(max(w.bbox(q)[i],w.bbox(s)[i])<=min(w.bbox(q)[i+3],w.bbox(s)[i+3])+EPS for i in range(3)) and (n:=w.pressure(q,s))>EPS}
def frozen_assembly(v):
    src,_=w.w.w15.w14.roof.upper.read_fixed("wall-"+v,w.SRC)
    m,rem,pairs,met=w.geometry(src,w.DESIGN)
    mf=json.loads((root/f"cad/stage4b/timber-ladder/ladder-{v}.manifest.json").read_text())
    canonical_glb=root/f"cad/stage4b/timber-ladder/ladder-{v}.glb"
    assert hashlib.sha256(canonical_glb.read_bytes()).hexdigest()==mf["files"]["glb"]["sha256"]
    assert set(m)=={r["glb_node"] for r in mf["parts"]}
    for row in mf["parts"]:
        assert all(abs(a-1000*b)<EPS for a,b in zip(w.bbox(m[row["glb_node"]]),row["bounds_m"]))
    return m,src,pairs,met
def guards():
    ans={}
    for tag,x in [("W",115),("E",805)]:
        for j,y in enumerate((290,740),1):
            ans[f"StudyGuardPost{tag}{j}"]=B(x,y,3300,65,65,690)
        ans[f"StudyGuardTop{tag}"]=B(x,270,3990,65,555,75)
    return ans
def removable():
    return {"StudyCoverRaised":B(145,210,3315,690,590,25),
            "StudyLooseBattenW":B(115,210,3300,65,590,15),
            "StudyLooseBattenE":B(805,210,3300,65,590,15)}
def moved(m):
    return dict(m,**{k:translated(s,0,-75,0) for k,s in m.items() if re.fullmatch(r"Ladder(?:Stile[AB]|Rung_\d+|Foot)",k)})
def local_frame(m):
    return {k:q for k,q in m.items()
            if w.bbox(q)[3]>=50 and w.bbox(q)[0]<=910 and w.bbox(q)[4]>=90 and w.bbox(q)[1]<=920
            and w.bbox(q)[5]>=3100 and w.bbox(q)[2]<3320
            and not k.startswith(("Wall","Post","UpperPost","OpeningFrame"))}
def export(stem,m):
    w.b.out_model(stem,m)
def main():
    out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=False,parents=True);w.b.OUT=out
    w.b.equal=lambda a,z:abs(a-z)<=max(EPS,1e-10*max(abs(a),abs(z)))
    R={"source_head":"901abbdc8b0e23e6ab7ec536bb513af64a43c966",
       "source_tree":"256186ac24e88dd90ff40ba827378fdaba7151de",
       "source_reconstruction":"Frozen W16 CAD/hash + W17 generator; named BRep bounds checked against W17 manifest, canonical GLBs hashed",
       "previous_comparison":"d56870b0fc0ca646da720e7d1bba961cce752a78 not remotely available; public Issue #93 result retained as historical comparison. The C study here is newly generated and not byte identity.",
       "tools":{"FreeCAD":App.Version()[:3],"OCCT":Part.OCC_VERSION},"axis":"right-handed XYZ mm, Z up; GLB (X,Z,-Y)/1000",
       "variants":{},"decision":"A provisional only; B–E comparison only"}
    for v in variants:
        print(v,"source",flush=True)
        m,base,ap,met=frozen_assembly(v)
        f=w.audit(m,base,w.DESIGN,ap)
        a_motion=w.path_audit(m,w.DESIGN,met)
        assert all(a_motion["reference"]["pass_by_phase"])
        assert not all(a_motion["clothed-large"]["pass_by_phase"])
        assert not f["intersections"]
        g=guards()
        g_hits={k:overlaps(q,m) for k,q in g.items()}
        g_bear={k:contacts(q,m if "Post" in k else {a:b for a,b in g.items() if "Post" in a}) for k,q in g.items()}
        assert not any(g_hits.values());assert all(g_bear.values())
        g_motion=w.path_audit(dict(m,**g),w.DESIGN,met)
        assert g_motion["reference"]["pass_by_phase"]==a_motion["reference"]["pass_by_phase"]
        c=removable()
        c_hits={k:overlaps(q,m) for k,q in c.items()}
        c_bear={k:contacts(q,m if k!="StudyCoverRaised" else {a:b for a,b in c.items() if a!=k}) for k,q in c.items()}
        c_ladder=min(c["StudyCoverRaised"].distToShape(q)[0] for k,q in m.items() if k.startswith(("LadderStile","LadderRung")))
        c_motion=w.path_audit(dict(m,**c),w.DESIGN,met)
        assert not any(c_hits.values());assert all(c_bear.values());assert not all(c_motion["reference"]["pass_by_phase"])
        leaf=B(180,210,3275,620,590,25)
        swing=[]
        for angle in [0,1,2,5,10,15,30,45,60,75,90]:
            q=leaf.copy();q.rotate(V(180,800,3300),V(1,0,0),-angle)
            h=overlaps(q,m)
            swing.append({"angle_deg":angle,"hits_mm3":h,"total_mm3":round(sum(h.values()),4)})
        assert abs(swing[0]["total_mm3"]-529000)<EPS
        shift=moved(m)
        e_hits={k:overlaps(q,{a:b for a,b in m.items() if not re.fullmatch(r"Ladder(?:Stile[AB]|Rung_\d+|Foot)",a)})
                for k,q in shift.items() if q is not m[k]}
        e_bear={k:round(w.pressure(shift[k],m["LadderTopBracket"]),4) for k in ("LadderStileA","LadderStileB")}
        assert not any(e_bear.values()) or any(e_hits.values()), (e_bear,e_hits)
        # Exact geometry of accepted A in three variants; the other CAD models
        # show local features only with cover/guard objects explicitly named as study.
        export("A-open-"+v,m)
        if v=="one":
            l=local_frame(m)
            export("A-opening-detail",l)
            export("B-guard-detail",dict(l,**g))
            export("B-guard-exploded",dict(l,**{k:translated(q,(-280 if "W" in k else 280),0,(220 if "Top" in k else 100)) for k,q in g.items()}))
            export("C-stationary-cover-detail",dict(l,**c))
            export("D-hypothetical-flush-detail",dict(l,StudyFlushLeaf=leaf))
            export("E-shifted-ladder-detail",{k:s for k,s in shift.items() if k in l})
            xsection=B(-1200,-1500,-1,1690,3000,7000)
            section={f"{k}_{i+1}":s for k,q in m.items() for i,s in enumerate(q.common(xsection).Solids) if s.Volume>EPS}
            export("A-section-x490",section)
        R["variants"][v]={"A":{"audit":f,"motion":a_motion,"added_parts":0},
            "B":{"new_parts":len(g),"new_intersections_mm3":g_hits,"geometric_contact_mm2":g_bear,
                 "motion":g_motion,"anchorage_and_lateral_load":"NOT_TESTED"},
            "C":{"new_parts":len(c),"new_intersections_mm3":c_hits,"geometric_contact_mm2":c_bear,
                 "nearest_ladder_mm":round(c_ladder,4),"motion":c_motion,"lifting_retention":"NOT_TESTED"},
            "D":{"hypothetical_swing":swing,"hardware_or_continuous_sweep":"NOT_TESTED"},
            "E":{"translation_y_mm":-75,"new_intersections_mm3":e_hits,"top_face_contacts_mm2":e_bear,
                 "path_with_redesigned_joints":"NOT_TESTED"}}
        print(v,"checked",flush=True)
    # A sample altered geometry must fail via exact volume, not visual inspection.
    q=B(180,210,3275,620,590,25)
    assert R["variants"]["one"]["D"]["hypothetical_swing"][0]["total_mm3"]>0
    assert R["variants"]["one"]["E"]["top_face_contacts_mm2"]!={"LadderStileA":4675,"LadderStileB":4675}
    dump(out/"geometry.json",R)
if __name__=="__main__":main()

