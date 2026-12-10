import json,sys
from pathlib import Path
here=Path(__file__).parent
template=(here/'panel.html').read_text()
spec=Path(sys.argv[1]); spec.parent.mkdir(parents=True,exist_ok=True)
payload={'views':{},'links':[
 ['試験・判断（報告）','REPORT.md'],['建築図面・仕上と台帳','drawings/index.html'],['門扉の名目比較','gate/index.html'],['木橋の地形比較','bridge/terrain-summary.csv'],['寸法体系の史料照合','AK.md']
]}
for arg in sys.argv[2:]:
 payload['views'].update(json.loads(Path(arg).read_text()))
spec.write_text(template.replace('__PAYLOAD__',json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')),encoding='utf8')
