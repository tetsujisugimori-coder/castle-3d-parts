"""Generate and read back the fixed timber bay. Run with FreeCAD's Python modules."""
import hashlib
import json
import sys
from itertools import combinations
from pathlib import Path

import FreeCAD as App
import Part

ROOT = Path(__file__).resolve().parents[3]
DESIGN = ROOT / 'assembly/stage4b-wave6/design.json'
TOL = 1e-5

def require(condition, message):
    if not condition:
        raise ValueError(message)

def bounds(shape):
    box = shape.BoundBox
    return [box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax]

def close(a, b):
    return len(a) == len(b) and all(abs(x-y) <= TOL for x,y in zip(a,b))

def expected_bounds(instance, profile):
    lo = [x + y for x,y in zip(instance['at'], profile.get('anchor',[0,0,0]))]
    return lo + [x+y for x,y in zip(lo, profile['size'])]

def validate_solid(shape, expected):
    require(shape.isValid() and len(shape.Solids) == 1, 'expected one valid solid')
    require(close(bounds(shape), expected), f'CAD bounds differ from design: {bounds(shape)}')
    dims = [expected[i+3]-expected[i] for i in range(3)]
    box = Part.makeBox(*dims, App.Vector(*expected[:3]))
    require(abs(box.Volume-shape.Volume) <= TOL and
            abs(shape.common(box).Volume-shape.Volume) <= TOL, 'solid differs from rectangular member')

def contact_area(first, second):
    return sum(a.common(b).Area for a in first.Faces for b in second.Faces)

def validate_contacts(shapes):
    expected = {}
    def connect(a, b, area):
        expected[frozenset((a,b))] = area
    for side, board in [('S','Floor_01'),('N','Floor_08')]:
        for end in ('W','E'):
            connect(f'Post_{side}{end}', f'Beam_{side}', 90_000)
        connect(f'Beam_{side}', board, 720_000)
    for location in ('W','C','E'):
        for side in ('S','N'):
            connect(f'Joist_{location}', f'Beam_{side}', 25_200)
        for number in range(2,8):
            connect(f'Joist_{location}', f'Floor_{number:02}', 42_000)
    for number in range(1,8):
        connect(f'Floor_{number:02}', f'Floor_{number+1:02}', 144_000)
    observed = 0
    for (first, a), (second, b) in combinations(shapes.items(), 2):
        require(a.common(b).Volume <= TOL, f'volume intersection: {first} / {second}')
        ba, bb = bounds(a), bounds(b)
        if any(min(ba[i+3],bb[i+3]) < max(ba[i],bb[i])-TOL for i in range(3)):
            area = 0
        else:
            area = contact_area(a,b)
        target = expected.get(frozenset((first,second)),0)
        require(abs(area-target) <= TOL, f'face contact {first} / {second}: {area} != {target}')
        observed += area > TOL
    require(observed == len(expected), 'missing expected contact')
    return observed

def main(out):
    out.mkdir(parents=True, exist_ok=True)
    design = json.loads(DESIGN.read_text())
    source = ROOT / design['post_source']['path']
    require(hashlib.sha256(source.read_bytes()).hexdigest() == design['post_source']['sha256'],
            'upstream D1 post checksum mismatch')
    original = App.openDocument(str(source))
    originals = [obj.Shape.copy() for obj in original.Objects if hasattr(obj,'Shape') and not obj.Shape.isNull()]
    App.closeDocument(original.Name)
    require(len(originals) == 1, 'unexpected CAD source objects')
    doc = App.newDocument('TimberFloorBay')
    members = design['instances']
    require(len({i['id'] for i in members}) == len(members) == 17, 'assembly must contain 17 unique members')
    layout = {}
    templates = {key: Part.makeBox(*profile['size']) for key,profile in design['types'].items()
                 if key != 'post'}
    templates['post'] = originals[0]
    for instance in members:
        name, profile = instance['id'], instance['type']
        shape = templates[profile].copy()
        shape.translate(App.Vector(*instance['at']))
        dimensions = expected_bounds(instance,design['types'][profile])
        validate_solid(shape,dimensions)
        element = doc.addObject('Part::Feature',name)
        element.Label = name
        element.Shape = shape
        layout[name] = dimensions
    doc.recompute()
    cad_path, step_path = out/'timber-floor-bay.FCStd', out/'timber-floor-bay.step'
    doc.saveAs(str(cad_path))
    Part.export(doc.Objects,str(step_path))
    App.closeDocument(doc.Name)
    reopened = App.openDocument(str(cad_path))
    shapes = {obj.Name: obj.Shape for obj in reopened.Objects}
    require(shapes.keys() == layout.keys(), 'FCStd names differ after readback')
    step = Part.read(str(step_path))
    require(len(step.Solids) == len(shapes), 'STEP solid count mismatch')
    for name,shape in shapes.items():
        expected = layout[name]
        validate_solid(shape,expected)
        matches = [solid for solid in step.Solids if close(bounds(solid),expected)]
        require(len(matches) == 1, f'STEP does not uniquely match {name}')
        validate_solid(matches[0],expected)
    contacts = validate_contacts(shapes)
    # Fault controls exercise the contact verifier on an actual overlap and a gap.
    for delta, witness in [(-1,'volume intersection'),(1,'face contact')]:
        moved = dict(shapes)
        moved['Floor_01'] = moved['Floor_01'].copy()
        moved['Floor_01'].translate(App.Vector(0,0,delta))
        try:
            validate_contacts(moved)
        except ValueError as error:
            require(witness in str(error), f'wrong negative-control witness: {error}')
        else:
            raise ValueError(f'undetected {witness}')
    mesh = {}
    for name,shape in shapes.items():
        vertices,faces = shape.tessellate(0.01)
        mesh[name] = {'points_m': [tuple(p/1000 for p in v) for v in vertices],
                      'triangles': faces, 'bounds_m': [p/1000 for p in layout[name]]}
    (out/'mesh-transfer.json').write_text(json.dumps(mesh,indent=2)+'\n')
    report = {'fcstd_solids':len(shapes), 'step_solids':len(step.Solids),
              'pairs':len(shapes)*(len(shapes)-1)//2,'expected_face_contacts':contacts,
              'overlaps':0, 'negative_controls':2, 'freecad':'.'.join(App.Version()[:3])}
    (out/'native-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
