import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {dirname} from 'node:path';
const root='assembly/stage4b-wave10/';
const catalog=JSON.parse(await readFile(root+'catalog.json','utf8'));
const paths=[root+'catalog.json',root+'example.json',root+'example-two.json',
  ...catalog.definitions.flatMap(({glb,manifest})=>[glb,manifest])];
const assets={};
for(const path of paths){
  const raw=await readFile(path);
  assets[path]=createHash('sha256').update(raw).digest('hex');
  const def=catalog.definitions.find(d=>d.glb===path);
  if(def&&def.glb_sha256!==assets[path])throw Error('Wave 10 GLB hash mismatch: '+path);
  await mkdir(dirname('dist/'+path),{recursive:true});
  await cp(path,'dist/'+path);
}
function replace(s,a,b){
  if(s.split(a).length!==2)throw Error('Wave 10 HTML marker changed: '+a);
  return s.replace(a,b);
}
const home='dist/index.html';
await writeFile(home,replace(await readFile(home,'utf8'),'</nav>',
  '<p><a id="timber-wave10" href="./stage4b/wave10/exhibit/">床組の根太と回転拘束</a>（第10便・比較模型）</p></nav>'));
const folder='dist/stage4b/wave10/exhibit';
await mkdir(folder,{recursive:true});
let html=(await readFile('dist/stage4a/workshop/index.html','utf8'))
  .replace('href="../../"','href="../../../"').replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
  .replace('STAGE 4-A','STAGE 4-B / 第10便')
  .replaceAll('城郭組立工房','床組の根太と回転拘束')
  .replace('部品を選び、配置し、接続する。','床板を隠し、第9便と肩付きの座を比較します。');
html=replace(html,'<body>','<body data-model="timber-restraint-wave10" data-view="exhibit">');
html=replace(html,'</nav>',' · <a id="underfloor-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav>');
html=replace(html,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
html=replace(html,'<p id="status"',`<section class="note" aria-labelledby="underfloor-title">
<h2 id="underfloor-title">どの向きに動けなくなるか</h2>
<div class="buttons">
<label for="underfloor-model">模型</label><select id="underfloor-model" data-edit disabled>
${catalog.definitions.map(d=>'<option value="'+d.id+'"'+(d.id==='TIMBER-RESTRAINED-BAY-D'?' selected':'')+'>'+d.label+'</option>').join('')}
</select><button id="underfloor-load" type="button" data-edit disabled>表示</button>
<button id="underfloor-hide" type="button" data-view disabled aria-pressed="false">床板を隠す</button>
<button id="underfloor-explode" type="button" data-view disabled aria-pressed="false">分解表示</button>
<button id="underfloor-oblique" type="button" data-view disabled>斜視</button>
<button id="underfloor-side" type="button" data-view disabled>側面</button>
<button id="underfloor-detail" type="button" data-view disabled>中央接合部を拡大</button></div>
<p><strong>C0（第9便）：</strong>床板 → 根太 → 中央受け梁 → 中央支持柱。端の床板は外周梁から四隅の柱へ。荷重の経路と、動きを抑える面は別です。</p>
<p><strong>C2（参考採用）：</strong>緑色の中央受け梁に肩を設け、根太を横から受けます。床板を隠して拡大すると座が見えます。根太は上へ抜け、長手の押さえを追加したものではありません。</p>
<p><strong>対照：</strong>C1の端部差込みは加工が増え、C3の横つなぎは固定先がなく、C4は両方を加工します。C2では第9便の根太と床板を変えず、幅141 mmの座に幅140 mmの根太を入れます。</p>
<p>第10便の仕口は展示用の比較設計です。西櫓の掘立柱跡と元西櫓の礎石跡は別で、当時の床組・仕口、実物強度、現地採用は未確定です。</p>
</section>
<p id="status"`);
await writeFile(folder+'/index.html',html);
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...JSON.parse(await readFile(m,'utf8')),stage4b_wave10_assets:assets},null,2)+'\n');
