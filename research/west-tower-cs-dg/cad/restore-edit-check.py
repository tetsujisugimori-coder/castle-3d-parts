"""Fresh copy/reopen control; does not recreate the historical generated file."""
import FreeCAD as A, json, hashlib, shutil,sys,zipfile
from pathlib import Path
src=Path(sys.argv[1]);out=Path(sys.argv[2]);tmp=out/'restoration-control';tmp.mkdir(exist_ok=True)
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
origin_hash=sha(src)
def inspect(path, edit=False):
 d=A.openDocument(str(path)); b,p=d.getObject('Beam_N'),d.getObject('BBPin_NE')
 b0,p0=b.Shape.BoundBox.XMin,p.Shape.BoundBox.XMin
 r={'parts':sum(1 for o in d.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and o.Shape.Volume>1e-6),'beamDeps':[o.Name for o in b.OutList],'pinDeps':[o.Name for o in p.OutList],'beamExp':list(b.ExpressionEngine),'pinExp':list(p.ExpressionEngine)}
 if edit:
  loc=b.Placement;loc.Base=loc.Base+A.Vector(1.25,0,0);b.Placement=loc;d.recompute()
  r['beamDeltaMm']=b.Shape.BoundBox.XMin-b0;r['pinDeltaMm']=p.Shape.BoundBox.XMin-p0
  destination=path.with_stem(path.stem+'-edited')
  d.saveAs(str(destination));A.closeDocument(d.Name)
  d=A.openDocument(str(destination))
  r['reopenBeamDeltaMm']=d.getObject('Beam_N').Shape.BoundBox.XMin-b0;r['reopenPinDeltaMm']=d.getObject('BBPin_NE').Shape.BoundBox.XMin-p0
 A.closeDocument(d.Name);return r
copied=tmp/'byte-copy.FCStd';shutil.copyfile(src,copied);assert sha(copied)==origin_hash
d=A.openDocument(str(src));resaved=tmp/'fresh-resave.FCStd';d.recompute();d.saveAs(str(resaved));A.closeDocument(d.Name)
with zipfile.ZipFile(src) as a,zipfile.ZipFile(resaved) as b:
 common=set(a.namelist())&set(b.namelist())
 container=dict(originalMembers=len(a.namelist()),resavedMembers=len(b.namelist()),memberNamesEqual=set(a.namelist())==set(b.namelist()),different=sorted(n for n in common if a.read(n)!=b.read(n)),memberOrderEqual=a.namelist()==b.namelist())
results={p.name:inspect(p,True) for p in (copied,resaved)}
assert all(x['reopenBeamDeltaMm']==1.25 and x['reopenPinDeltaMm']==0 for x in results.values())
assert sha(src)==origin_hash
(out/'Fresh-Restore-Edit.json').write_text(json.dumps(dict(scope='New read/save cycle, not historical regenerated FCStd',source=origin_hash,byteCopyHash=sha(copied),resaveHash=sha(resaved),container=container,results=results),indent=2)+'\n')
print(json.dumps([container,results]))
