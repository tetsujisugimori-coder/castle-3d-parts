"""Reference metric audit. Not structural analysis or a rating."""
from pathlib import Path
import sys, math, json
src=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
db=json.loads(src.read_text())
result={}
for width,v in db.items():
    result[width]={}
    for side,row in v['sides'].items():
        weight=row['mass_kg']*9.80665
        moment=weight*row['eccentric_mm']/1e6
        H=moment/1.698
        pressures=[weight/a for a in row['vertical_mm2']]
        assert math.isclose(row['gravity_kN'],weight/1000,rel_tol=1e-9)
        assert math.isclose(row['moment_kNm'],moment,rel_tol=1e-9)
        assert math.isclose(row['reference_force_1_698m_kN'],H,rel_tol=1e-9)
        for a,b in zip(pressures,row['pressures_MPa']): assert math.isclose(a,b,rel_tol=1e-9)
        result[width][side]=dict(center_mm=row['center_mm'],vertical_kN=weight/1000, moment_kNm=moment,
          nominal_force_kN=H,nominal_mean_MPa=pressures,
          half_assumed_contact_mean_MPa=[2*a for a in pressures],
          excluded=['real contact stress','material yield','foundation','dynamic loads','piece capacity'])
out.write_text(json.dumps(result,indent=2)+'\n')
print('PASS: algebraic recheck of archived geometry-derived constants, 4 leaves; no remeasurement of volume')
