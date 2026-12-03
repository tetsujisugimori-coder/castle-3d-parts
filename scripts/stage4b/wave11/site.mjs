import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {dirname} from 'node:path';
const root='assembly/stage4b-wave11/';
const catalog=JSON.parse(await readFile(root+'catalog.json','utf8'));
const paths=[root+'catalog.json',root+'example.json',root+'example-two.json',root+'example-slope.json',
  ...catalog.definitions.flatMap(({glb,manifest})=>[glb,manifest])];
const assets={};
for(const path of paths){
  const raw=await readFile(path);
  assets[path]=createHash('sha256').update(raw).digest('hex');
  const def=catalog.definitions.find(d=>d.glb===path);
  if(def&&def.glb_sha256!==assets[path])throw Error('Wave 11 GLB hash mismatch: '+path);
  await mkdir(dirname('dist/'+path),{recursive:true});
  await cp(path,'dist/'+path);
}
function replace(s,a,b){
  if(s.split(a).length!==2)throw Error('Wave 11 HTML marker changed: '+a);
  return s.replace(a,b);
}
const home='dist/index.html';
await writeFile(home,replace(await readFile(home,'utf8'),'</nav>',
  '<p><a id="timber-wave11" href="./stage4b/wave11/exhibit/">床組の外周支持と上部接続</a>（第11便・参考模型）</p></nav>'));
const folder='dist/stage4b/wave11/exhibit';
await mkdir(folder,{recursive:true});
let html=(await readFile('dist/stage4a/workshop/index.html','utf8'))
  .replace('href="../../"','href="../../../"').replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
  .replace('STAGE 4-A','STAGE 4-B / 第11便')
  .replaceAll('城郭組立工房','床組の外周支持と上部接続')
  .replace('部品を選び、配置し、接続する。','床板を隠し、根太の端を何が受けるのか第10便と比較します。');
html=replace(html,'<body>','<body data-model="timber-edge-wave11" data-view="exhibit">');
html=replace(html,'</nav>',' · <a id="underfloor-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav>');
html=replace(html,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
html=replace(html,'<p id="status"',`<section class="note" aria-labelledby="underfloor-title">
<h2 id="underfloor-title">根太端の下に、新しく支える面</h2>
<div class="buttons">
<label for="underfloor-model">模型</label><select id="underfloor-model" data-edit disabled>
${catalog.definitions.map(d=>'<option value="'+d.id+'"'+(d.id==='TIMBER-EDGE-BAY-D'?' selected':'')+'>'+d.label+'</option>').join('')}
</select><button id="underfloor-load" type="button" data-edit disabled>表示</button>
<button id="underfloor-hide" type="button" data-view disabled aria-pressed="false">床板を隠す</button>
<button id="underfloor-explode" type="button" data-view disabled aria-pressed="false">分解表示</button>
<button id="underfloor-oblique" type="button" data-view disabled>斜視</button>
<button id="underfloor-side" type="button" data-view disabled>側面</button>
<button id="underfloor-detail" type="button" data-view disabled>外周支持を拡大</button>
<button id="upper-reference" type="button" data-view disabled aria-pressed="false">上部柱芯候補を表示</button></div>
<p><strong>D0（第10便）：</strong>肩付き中央受け梁が根太を下から支え、横ずれと長手軸回りの転びを抑えます。根太端と外周梁は側面で触れますが、端を下から受ける面はありません。</p>
<p><strong>D2（第11便）：</strong>中央支持はそのまま。外周梁から内側へ張り出した座が根太端を下から受けます。二間では境目だけ両側に座がある梁です。浮上を止める固定ではありません。</p>
<p><strong>上部への引継ぎ：</strong>青い点は下部柱芯の真上の候補です。床高3,300 mm、梁上面3,240 mm。候補柱を梁上で受けるには床板との取り合いを次便で設計します。青い点は工房の確定接続ポートではありません。</p>
<p>山中城の当時の床組・仕口、実物強度、施工方法、現地採用は未確定です。西櫓の掘立柱跡と元西櫓の礎石跡は別の遺構です。詳しい仕口・材質・耐力は完成後の研究候補です。</p>
</section>
<p id="status"`);
await writeFile(folder+'/index.html',html);
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...JSON.parse(await readFile(m,'utf8')),stage4b_wave11_assets:assets},null,2)+'\n');
