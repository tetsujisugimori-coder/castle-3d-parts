"""Optional consolidation of three fresh independently generated variant directories."""
import json
from pathlib import Path
import shutil
import sys

out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
combined={}
json_names=('wall-native-report.json','wall-interface.json','placements.json','standalone-roles.json')
for label,src in zip(('one','two','slope'),map(Path,sys.argv[2:]),strict=True):
    def read(n):return json.loads((src/n).read_text())
    for n in json_names:
        d=read(n)
        if label=='one':combined[n]=d
        else:
            target=combined[n]
            key={'wall-native-report.json':'assets','wall-interface.json':'variants',
                 'placements.json':'variants'}.get(n)
            if key is not None:
                for k in ('source_head','source_tree','schema_version','frames','tools'):
                    if k in d and d[k]!=target[k]:raise ValueError(k+' differs across variants')
                target[key].update(d[key])
            else:
                for stem,r in d.items():
                    if stem in target and target[stem]!=r:raise ValueError(stem+' roles mismatch')
                target.update(d)
    for p in src.iterdir():
        if p.name not in json_names and not (out/p.name).exists():
            shutil.copyfile(p,out/p.name)
for n,d in combined.items():
    (out/n).write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
