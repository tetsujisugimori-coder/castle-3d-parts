import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {dirname} from 'node:path';
const root='assembly/stage4b-wave12/';
const catalog=JSON.parse(await readFile(root+'catalog.json','utf8'));
const paths=[root+'catalog.json',root+'example.json',root+'example-two.json',root+'example-slope.json',
  ...catalog.definitions.flatMap(({glb,manifest})=>[glb,manifest])];
const assets={};
for(const path of paths){
  const raw=await readFile(path);
  assets[path]=createHash('sha256').update(raw).digest('hex');
  const def=catalog.definitions.find(d=>d.glb===path);
  if(def&&def.glb_sha256!==assets[path])throw Error('Wave 12 GLB hash mismatch: '+path);
  await mkdir(dirname('dist/'+path),{recursive:true});
  await cp(path,'dist/'+path);
}
function replace(s,a,b){
  if(s.split(a).length!==2)throw Error('Wave 12 HTML marker changed: '+a);
  return s.replace(a,b);
}
const home='dist/index.html';
await writeFile(home,replace(await readFile(home,'utf8'),'</nav>',
  '<p><a id="timber-wave12" href="./stage4b/wave12/exhibit/">西櫓の上部架構</a>（第12便・参考模型）</p></nav>'));
const folder='dist/stage4b/wave12/exhibit';
await mkdir(folder,{recursive:true});
let html=(await readFile('dist/stage4a/workshop/index.html','utf8'))
  .replace('href="../../"','href="../../../"').replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
  .replace('STAGE 4-A','STAGE 4-B / 第12便')
  .replaceAll('城郭組立工房','西櫓の上部架構')
  .replace('部品を選び、配置し、接続する。','床組から屋根を受ける面まで、木の骨格と柱脚の納まりを見ます。');
html=replace(html,'<body>','<body data-model="timber-upper-wave12" data-view="exhibit">');
html=replace(html,'</nav>',' · <a id="underfloor-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav>');
html=replace(html,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
html=replace(html,'<p id="status"',`<section class="note" aria-labelledby="underfloor-title">
<h2 id="underfloor-title">床板を通して、梁で柱を受ける</h2>
<div class="buttons">
<label for="underfloor-model">模型</label><select id="underfloor-model" data-edit disabled>
${catalog.definitions.map(d=>'<option value="'+d.id+'"'+(d.id==='TIMBER-UPPER-BAY-D'?' selected':'')+'>'+d.label+'</option>').join('')}
</select><button id="underfloor-load" type="button" data-edit disabled>表示</button>
<button id="underfloor-hide" type="button" data-view disabled aria-pressed="false">床板を隠す</button>
<button id="underfloor-explode" type="button" data-view disabled aria-pressed="false">分解表示</button>
<button id="underfloor-oblique" type="button" data-view disabled>斜視</button>
<button id="underfloor-side" type="button" data-view disabled>側面</button>
<button id="underfloor-detail" type="button" data-view disabled>柱脚と床板を拡大</button>
<button id="upper-reference" type="button" data-view disabled aria-pressed="false">屋根支持候補を表示</button></div>
<button id="upper-only" type="button" data-view disabled aria-pressed="false">上部架構だけ表示</button>
<p><strong>B1（第12便）：</strong>上下の柱を同芯にし、派生床板の182 mm角開口を通して、180 mm角の柱を外周梁上面に載せます。床板は上部柱を支えません。</p>
<p>新しい柱は高さ2,160 mm。柱→横梁→桁の順に積み、屋根支持候補の桁上面はZ=5,780 mmです。青点は候補位置で、確定接続ポートではありません。</p>
<p>無加工床板のB0は体積交差します。別受け座のB2は柱を外にずらして梁を延ばすため偏心が生じ、床割りを変えるB3は床の連続性を損なうため、今回はB1を採用しました。</p>
<p>支持面の接触を確認する参考設計です。浮上や横ずれの固定、筋交い、実物強度・耐震・施工方法、山中城西櫓の当時の寸法・材種・仕口は未確定です。</p>
</section>
<p id="status"`);
await writeFile(folder+'/index.html',html);
const workshop='dist/stage4a/workshop/index.html';
await writeFile(workshop,replace(await readFile(workshop,'utf8'),'</nav>',' · <a id="upper-frame-exhibit" href="../../stage4b/wave12/exhibit/">西櫓の上部架構の展示へ</a></nav>'));
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...JSON.parse(await readFile(m,'utf8')),stage4b_wave12_assets:assets},null,2)+'\n');
