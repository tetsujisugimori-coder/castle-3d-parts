"""FreeCAD 1.0 / OCCT BRep. No network; separate analytical comparator."""
import json, math, os, sys
from pathlib import Path
from itertools import combinations
import FreeCAD as A
import Part
V=A.Vector
OUT=Path(__file__).resolve().parent
CAD=OUT/'cad'; CAD.mkdir(exist_ok=True)
P=150; OPEN_H=1740; TREAD_W=400; HOLE_W=580; HOLE_L=700; WALL_GAP=12
LADDER_W=500; RISE=1850; INCL=12
MODES=[(1818,'pillar'),(1909,'pillar'),(1970,'pillar'),(2100,'pillar'),(2121,'pillar'),(1974,'tatami')]
def box(x,y,z,w,d,h):
    return Part.makeBox(w,d,h,V(x,y,z))
def ov(a,b): return a.common(b).Volume
def checked(x,label):
    if not x: raise RuntimeError(label)

def make(span,mode):
    key=f'{mode}-{span}'
    doc=A.newDocument('Module_'+str(span))
    parts={}; items=[]
    def add(name,s, group, export=True):
        checked(s.isValid() and s.Volume>0,name)
        obj=doc.addObject('Part::Feature',name); obj.Shape=s; obj.Label=name
        group.addObject(obj); parts[name]=s
        if export: items.append(obj)
        return obj
    def group(name,label):
        obj=doc.addObject('App::DocumentObjectGroup',name); obj.Label=label; return obj
    frame=group('Frame','構造・壁・建具')
    flooring=group('Floor','板敷・開口・梯子')
    mats=group('MatContrast','畳敷の別条件（開口なし）')
    clear=span-P
    for i,(x,y) in enumerate([(0,0),(span,0),(span,span),(0,span)]):
        add(f'Post{i}',box(x-P/2,y-P/2,-220,P,P,2720),frame)
    for i,y in enumerate((0,span)):
        add(f'BeamX{i}',box(-P/2,y-65,2500,span+P,130,180),frame)
    for i,x in enumerate((0,span)):
        add(f'BeamY{i}',box(x-65,65,2500,130,span-130,180),frame)
    add('FrontInfillWall',box(75,-24,OPEN_H+60,clear,48,700),frame)
    add('BackWall',box(75,span-24,0,clear,48,2500),frame)
    for i,x in enumerate((0,span)):
        add(f'SideWall{i}',box(x-24,75,0,48,clear,2500),frame)
    add('Sill',box(75,-36,0,clear,72,45),frame)
    add('Header',box(75,-36,OPEN_H,clear,72,60),frame)
    overlap=28; end=5; panel=(clear-2*end+overlap)/2
    y1=-30; y2=6; t=24
    door_x=(75+end,span-75-end-panel)
    add('DoorA',box(door_x[0],y1,49,panel,t,OPEN_H-53),frame)
    add('DoorB',box(door_x[1],y2,49,panel,t,OPEN_H-53),frame)
    hx=(span-HOLE_W)/2; hy=span/2-HOLE_L/2
    aperture=box(hx,hy,-160,HOLE_W,HOLE_L,230)
    measured_boards=[]; remaining_boxes=[]
    board_count=math.ceil(clear/140); bw=clear/board_count
    for i in range(board_count):
        blank=box(75+i*bw,75,-32,bw,clear,32)
        cut=blank.cut(aperture)
        if cut.Volume>0.01:
            add(f'Board{i}',cut,flooring); measured_boards.append(cut)
    j=0
    for y in sorted(set([75,hy-60,hy+HOLE_L,span-135])):
        if y>=75:
            shape=box(75,y,-132,clear,60,100).cut(aperture)
            if shape.Volume>0.1: add(f'Joist{j}',shape,flooring); remaining_boxes.append(shape); j+=1
    for i,x in enumerate((hx-60,hx+HOLE_W)):
        add(f'OpeningTrimmer{i}',box(x,hy,-132,60,HOLE_L,100),flooring)
    rail_len=RISE/math.cos(math.radians(INCL))
    dy=RISE*math.tan(math.radians(INCL))
    top_y=hy+HOLE_L/2
    angle=INCL
    rails=[]
    for i,x in enumerate([span/2-LADDER_W/2,span/2+LADDER_W/2-50]):
        rail=box(0,-25,0,50,50,rail_len)
        rail.rotate(V(0,0,0),V(1,0,0),angle)
        rail.translate(V(x,top_y+dy,-RISE))
        add(f'LadderRail{i}',rail,flooring); rails.append(rail)
    for i in range(1,10):
        z=-RISE+i*RISE/10
        y=top_y+(-z)*math.tan(math.radians(INCL))
        add(f'LadderTread{i}',box(span/2-TREAD_W/2,y-25,z-15,TREAD_W,50,30),flooring)
    available=clear-2*WALL_GAP; matW=available/2; matL=available
    # Prefer a separate alternative STEP to avoid conflating tatami with
    # the cut floor or implying tatami in the historical West Tower.
    matObjs=[]
    for i in range(2):
        matObjs.append(add(f'Mat{i}',box(75+WALL_GAP+i*matW,75+WALL_GAP,-55,matW,matL,55),mats,False))
    doc.recompute()
    def floor_overlap(shape): return sum(ov(b,shape) for b in measured_boards)
    def planar_faces(shape,z): return [f for f in shape.Faces if abs(f.BoundBox.ZMin-z)<1e-7 and abs(f.BoundBox.ZMax-z)<1e-7]
    for i,obj in enumerate(rails):
        checked(floor_overlap(obj)<1e-5,'ladder blocks opening')
    checked(sum(floor_overlap(j) for j in remaining_boxes)<1e-4,'floor penetrates joist')
    placed_mat=parts['Mat0']; other_mat=parts['Mat1']
    checked(ov(placed_mat,other_mat)<1e-5,'mat contrast overlap')
    # Nonzero face contact area measured on the actual generated solids.
    seat=sum(a.common(b).Area for board in measured_boards for a in planar_faces(board,-32) for j in remaining_boxes for b in planar_faces(j,-32))
    checked(seat>1000, 'floor support faces absent')
    beam_faces=[]
    for i in range(4):
        post=parts[f'Post{i}']; beam=parts[f'BeamX{int(i >= 2)}']
        beam_faces.append(sum(a.common(b).Area for a in planar_faces(post,2500) for b in planar_faces(beam,2500)))
    checked(min(beam_faces)>1000,'post head to beam seat absent')
    moved=parts['BeamX0'].copy(); moved.translate(V(0,0,1))
    bad_seat=sum(a.common(b).Area for a in planar_faces(parts['Post0'],2500) for b in planar_faces(moved,2501))
    checked(bad_seat<1e-6,'raised beam fault undetected')
    ladder_bad=[]
    for rail in rails:
        shifted=rail.copy(); shifted.translate(V(140,0,0)); ladder_bad.append(floor_overlap(shifted))
    checked(max(ladder_bad)>1,'narrow/shifted ladder negative control')
    doorBad=parts['DoorB'].copy(); doorBad.translate(V(0,-36,0))
    badDoor=ov(parts['DoorA'],doorBad)
    checked(badDoor>1,'same-track fault undetected')
    shift=box(75,75,-32,clear,clear,32)
    blocked=ov(shift,rails[0])+ov(shift,rails[1])
    checked(blocked>1,'uncut opening fault undetected')
    closedClash=ov(parts['DoorA'],parts['DoorB'])
    # Move leaf A in its independent track to the leaf-B x-position.
    slid=parts['DoorA'].copy(); slid.translate(V(door_x[1]-door_x[0],0,0))
    clearance=min(parts['DoorA'].distToShape(parts['Sill'])[0],parts['DoorA'].distToShape(parts['Header'])[0])
    checked(closedClash<1e-5 and ov(slid,parts['DoorB'])<1e-5,'separate-track leaves collide')
    checked(ov(slid,parts['Post1'])<1e-5 and ov(slid,parts['Post0'])<1e-5,'end stop clash')
    checked(clearance>=3.999,'vertical operating clearance')
    checked(abs((parts['Post1'].BoundBox.Center.x-parts['Post0'].BoundBox.Center.x)-span)<1e-6,'center distance')
    fixedGap=available-1800
    std=box(75+WALL_GAP,75+WALL_GAP,-55,1800,1800,55)
    inside=box(75+WALL_GAP,75+WALL_GAP,-55,available,available,55)
    clipped=std.cut(inside).Volume
    if fixedGap<0: checked(clipped>1,'fixed reference mat overage not found')
    else: checked(clipped<1e-5,'fixed reference mat unexpected overage')
    # FreeCAD kernel import/export paths; absolute paths are not user-facing.
    Part.export(items,str(CAD/(key+'.step')))
    Part.export(matObjs,str(CAD/(key+'-tatami-only.step')))
    matShapes=[o.Shape for o in matObjs]
    for o in matObjs: doc.removeObject(o.Name)
    doc.removeObject(mats.Name)
    doc.recompute()
    doc.saveAs(str(CAD/(key+'.FCStd')))
    A.closeDocument(doc.Name)
    comparison=A.newDocument('MatOnly_'+str(span))
    for i,mshape in enumerate(matShapes):
        obj=comparison.addObject('Part::Feature',f'Mat{i}'); obj.Shape=mshape
    comparison.recompute()
    comparison.saveAs(str(CAD/(key+'-tatami-only.FCStd')))
    A.closeDocument(comparison.Name)
    reopened=A.openDocument(str(CAD/(key+'.FCStd')))
    checked(reopened.getObject('DoorA').Shape.isValid() and reopened.getObject('Post1').Shape.isValid(),'FCStd re-open')
    A.closeDocument(reopened.Name)
    reread=Part.read(str(CAD/(key+'.step')))
    checked(reread.isValid() and len(reread.Solids)>=len(items),'STEP re-read')
    matRead=Part.read(str(CAD/(key+'-tatami-only.step')))
    checked(matRead.isValid() and len(matRead.Solids)==2,'tatami STEP re-read')
    return dict(id=key,basis=mode,span_mm=span,column_mm=P,inside_mm=clear,
                door_clear_h_mm=OPEN_H-45,door_panel_h_mm=OPEN_H-53,door_panel_w_mm=panel,
                door_passage_open_mm=round(max(0,door_x[1]-75),3),door_overlap_mm=overlap,door_end_mm=end,door_vertical_gap_mm=round(clearance,5),
                ladder_outer_mm=LADDER_W,tread_width_mm=TREAD_W,opening_w_mm=HOLE_W,opening_y_mm=HOLE_L,
                ladder_clear_lateral_mm=(HOLE_W-LADDER_W)/2,floor_support_faces_mm2=round(seat,3),post_beam_faces_mm2=[round(q,3) for q in beam_faces],raised_beam_seat_mm2=round(bad_seat,3),
                board_count=board_count,board_width_mm=round(bw,3),mat_w_mm=round(matW,3),mat_l_mm=round(matL,3),
                fixed_reference_mat_residual_mm=fixedGap,fixed_reference_mat_overrun_mm3=round(clipped,3),
                negative_controls_mm3={'narrow_or_misaligned_ladder':round(max(ladder_bad),3),'same_door_track':round(badDoor,3),'missing_floor_opening':round(blocked,3)},
                step_solids=len(reread.Solids), assembly_objects=len(items))
def main():
    result=[make(n,m) for n,m in MODES]
    (OUT/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__': main()
