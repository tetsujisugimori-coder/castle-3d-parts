import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {dirname} from 'node:path';
import {createHash} from 'node:crypto';

const dir='assembly/stage4b-wave15/';
const catalog=JSON.parse(await readFile(dir+'catalog.json','utf8'));
const examples=['catalog','workshop-catalog','layers','exhibit',...['one','two','slope'].flatMap(v=>['example','deck','finish','roof'].map(p=>p+'-'+v))];
const paths=[...examples.map(s=>dir+s+'.json'),...catalog.definitions.flatMap(({glb,manifest})=>[glb,manifest])];
const assets={};
for(const path of paths){
 const data=await readFile(path);
 assets[path]=createHash('sha256').update(data).digest('hex');
 const d=catalog.definitions.find(x=>x.glb===path);
 if(d&&d.glb_sha256!==assets[path])throw Error('Wave 15 GLB hash mismatch: '+path);
 await mkdir(dirname('dist/'+path),{recursive:true});
 await cp(path,'dist/'+path);
}
function replace(s,a,b){
 if(s.split(a).length!==2)throw Error('Wave 15 HTML marker changed: '+a);
 return s.replace(a,b);
}
const index='dist/index.html';
await writeFile(index,replace(await readFile(index,'utf8'),'</nav>',
 '<p><a id="timber-wave15" href="./stage4b/wave15/exhibit/">西櫓の屋根</a>（第15便・比較用の参考模型）</p></nav>'));
const workshop='dist/stage4a/workshop/index.html';
const page=await readFile(workshop,'utf8');
const folder='dist/stage4b/wave15/exhibit';
await mkdir(folder,{recursive:true});
let exhibit=page.replaceAll('href="../../','href="../../../').replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
 .replace('STAGE 4-A','STAGE 4-B / 第15便')
 .replaceAll('城郭組立工房','西櫓の屋根とけらば')
 .replace('部品を選び、配置し、接続する。','一間・二間・段差と、同じ視点で葺材を比較。');
exhibit=replace(exhibit,'<body>','<body data-model="timber-cover-wave15" data-view="exhibit">');
exhibit=replace(exhibit,'</nav>',' · <a id="cover-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav>');
exhibit=replace(exhibit,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
exhibit=replace(exhibit,'<p id="status"',`<section class="note" aria-labelledby="cover-title">
<h2 id="cover-title">屋根下地と葺材を分けて観察</h2>
<div class="buttons">
<label for="cover-model">模型</label><select id="cover-model" data-edit disabled>
${catalog.definitions.map(d=>'<option value="'+d.id+'">'+d.label+'</option>').join('')}
</select><button id="cover-load" type="button" data-edit disabled>表示</button>
<button id="cover-oblique" type="button" data-view disabled>斜視</button>
<button id="cover-front" type="button" data-view disabled>平側</button>
<button id="cover-gable" type="button" data-view disabled>妻側</button>
<button id="cover-top" type="button" data-view disabled>斜め上</button>
<button id="cover-ridge" type="button" data-view disabled>棟の詳細</button>
<button id="cover-eave" type="button" data-view disabled>軒先の詳細</button>
<button id="cover-verge" type="button" data-view disabled>けらばの詳細</button>
<button id="cover-isolate" type="button" data-view disabled aria-pressed="false">屋根だけ表示</button>
<button id="cover-hide" type="button" data-view disabled aria-pressed="false">屋根外装を隠す</button>
<button id="cover-frame" type="button" data-view disabled aria-pressed="false">垂木以下の架構</button>
<button id="cover-explode" type="button" data-view disabled aria-pressed="false">分解表示</button>
</div>
<p>軒出は外壁予定面から450 mm。けらばの張り出しは妻側最外端の垂木外縁から測り、軒出とは別寸法です。採用案は垂木外縁から150 mm、野地板24 mm・葺材20 mmは鉛直厚です。一間の比較案は同じ視点・縮尺に保ちます。</p>
<p>板葺案を現行5寸勾配に合わせた参考形状。板の反復意匠は施工方法を確定するものではありません。植物系・瓦葺は外観比較専用で、既存架構が支えられることや史実を示しません。</p>
<p>第14便の試作に積んだ参考模型です。採用・固定・実物強度・耐風・防水・耐久は未確認。屋根面の接触は構造接続ポートではありません。</p>
</section>
<p id="status"`);
await writeFile(folder+'/index.html',exhibit);
const presets=`<div class="buttons">
<label for="cover-variant">第15便</label>
<select id="cover-variant" data-edit disabled><option value="one">一間</option><option value="two">二間</option><option value="slope">支持差120 mm</option></select>
<label for="cover-layer">配置する範囲</label>
<select id="cover-layer" data-edit disabled><option value="example">西櫓全体</option><option value="deck">下地のみ</option><option value="finish">外装のみ</option><option value="roof">下地と外装</option></select>
<button id="cover-add" type="button" data-edit disabled>第15便の組立を追加</button></div>
<p>組立を現在の配置に追加します。下地・外装を分けて配置できます。移動・回転は選んだ配置に適用されます。</p>`;
const nav=replace(page,'</nav>',' · <a id="cover-frame-exhibit" href="../../stage4b/wave15/exhibit/">西櫓の屋根の展示へ</a></nav>');
await writeFile(workshop,replace(nav,'</header>',presets+'</header>'));
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...JSON.parse(await readFile(m,'utf8')),stage4b_wave15_assets:assets},null,2)+'\n');
