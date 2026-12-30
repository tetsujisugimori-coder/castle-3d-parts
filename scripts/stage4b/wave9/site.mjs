import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {dirname} from 'node:path';
const root='assembly/stage4b-wave9/';
const catalog=JSON.parse(await readFile(root+'catalog.json','utf8'));
const paths=[root+'catalog.json',root+'example.json',...catalog.definitions.flatMap(({glb,manifest})=>[glb,manifest])];
const assets={};
for(const path of paths){
  const raw=await readFile(path);
  assets[path]=createHash('sha256').update(raw).digest('hex');
  const def=catalog.definitions.find(d=>d.glb===path);
  if(def&&def.glb_sha256!==assets[path])throw Error('Wave 9 GLB hash mismatch: '+path);
  await mkdir(dirname('dist/'+path),{recursive:true});
  await cp(path,'dist/'+path);
}
function replace(s,a,b){
  if(s.split(a).length!==2)throw Error('Wave 9 HTML marker changed: '+a);
  return s.replace(a,b);
}
const home='dist/index.html';
await writeFile(home,replace(await readFile(home,'utf8'),'</nav>',
  '<p><a id="timber-wave9" href="./stage4b/wave9/exhibit/">西櫓を想定した床下架構</a>（第9便・試作D）</p></nav>'));
const folder='dist/stage4b/wave9/exhibit';
await mkdir(folder,{recursive:true});
let html=(await readFile('dist/stage4a/workshop/index.html','utf8'))
  .replace('href="../../"','href="../../../"').replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
  .replace('STAGE 4-A','STAGE 4-B / 第9便')
  .replaceAll('城郭組立工房','西櫓を想定した床下架構')
  .replace('部品を選び、配置し、接続する。','床を支える部材と、荷重を下へ伝える面を見比べます。');
html=replace(html,'<body>','<body data-model="timber-underfloor-wave9" data-view="exhibit">');
html=replace(html,'</nav>',' · <a id="underfloor-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav>');
html=replace(html,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
html=replace(html,'<p id="status"',`<section class="note" aria-labelledby="underfloor-title">
<h2 id="underfloor-title">床板の下を観察する</h2>
<div class="buttons">
<label for="underfloor-model">模型</label><select id="underfloor-model" data-edit disabled>
${catalog.definitions.map(d=>'<option value="'+d.id+'">'+d.label+'</option>').join('')}
</select><button id="underfloor-load" type="button" data-edit disabled>表示</button>
<button id="underfloor-hide" type="button" data-view disabled aria-pressed="false">床板を隠す</button>
<button id="underfloor-explode" type="button" data-view disabled aria-pressed="false">分解表示</button>
<button id="underfloor-oblique" type="button" data-view disabled>斜視</button>
<button id="underfloor-side" type="button" data-view disabled>側面</button></div>
<p>床板（淡い木色）→ 根太 → 中央受け梁 → 中央支持柱 → 仮想支持面。端の床板は外周梁から四隅の柱へ。周囲の建物、岩・礎石、地盤、仕口を追加していません。</p>
<p>仮定の柱芯2,100 mm、床上端3,300 mm。二間は境界の柱2本・外周梁1本・床板1枚を共用。高低差120 mmは感度用の仮定に限ります。史実寸法、実物の安全、山中城での配置は未確定です。</p>
</section>
<p id="status"`);
await writeFile(folder+'/index.html',html);
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...JSON.parse(await readFile(m,'utf8')),stage4b_wave9_assets:assets},null,2)+'\n');
