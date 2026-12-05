import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {dirname} from 'node:path';

const dir='assembly/stage4b-wave14/';
const catalog=JSON.parse(await readFile(dir+'catalog.json','utf8'));
const paths=[...['catalog','example','example-two','example-slope','example-rafter','example-rafter-two','example-rafter-slope'].map(s=>dir+s+'.json'),
 ...catalog.definitions.flatMap(({glb,manifest})=>[glb,manifest])];
const assets={};
for(const path of paths){
 const data=await readFile(path);
 assets[path]=createHash('sha256').update(data).digest('hex');
 const d=catalog.definitions.find(x=>x.glb===path);
 if(d&&d.glb_sha256!==assets[path])throw Error('Wave 14 GLB hash mismatch: '+path);
 await mkdir(dirname('dist/'+path),{recursive:true});
 await cp(path,'dist/'+path);
}
function replace(s,a,b){
 if(s.split(a).length!==2)throw Error('Wave 14 HTML marker changed: '+a);
 return s.replace(a,b);
}
const index='dist/index.html';
await writeFile(index,replace(await readFile(index,'utf8'),'</nav>',
 '<p><a id="timber-wave14" href="./stage4b/wave14/exhibit/">西櫓の垂木と軒</a>（第14便・比較用の参考模型）</p></nav>'));
const workshop='dist/stage4a/workshop/index.html';
const page=await readFile(workshop,'utf8');
const dimensions=[];
for(const d of catalog.definitions.filter(x=>x.nodes.length===1)){
 const m=JSON.parse(await readFile(d.manifest,'utf8')), b=m.parts[0].bounds_m;
 dimensions.push('<li>'+d.label+'：'+[0,1,2].map(i=>Math.round((b[i+3]-b[i])*1000)).join(' × ')+' mm（X × Y × Z、外形）</li>');
}
const folder='dist/stage4b/wave14/exhibit';
await mkdir(folder,{recursive:true});
let exhibit=page.replaceAll('href="../../','href="../../../').replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
 .replace('STAGE 4-A','STAGE 4-B / 第14便')
 .replaceAll('城郭組立工房','西櫓の垂木と軒')
 .replace('部品を選び、配置し、接続する。','床下から垂木の先端まで。軒の出や支持面を比較できます。');
exhibit=replace(exhibit,'<body>','<body data-model="timber-rafter-wave14" data-view="exhibit">');
exhibit=replace(exhibit,'</nav>',' · <a id="rafter-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav>');
exhibit=replace(exhibit,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
exhibit=replace(exhibit,'<p id="status"',`<section class="note" aria-labelledby="rafter-title">
<h2 id="rafter-title">桁・母屋・棟木で受ける垂木</h2>
<div class="buttons">
<label for="underfloor-model">模型</label><select id="underfloor-model" data-edit disabled>
${catalog.definitions.map(d=>'<option value="'+d.id+'">'+d.label+'</option>').join('')}
</select><button id="underfloor-load" type="button" data-edit disabled>表示</button>
<button id="underfloor-oblique" type="button" data-view disabled>斜視</button>
<button id="underfloor-side" type="button" data-view disabled>妻側</button>
<button id="rafter-front" type="button" data-view disabled>平側</button>
<button id="rafter-top" type="button" data-view disabled>斜め上</button>
<button id="rafter-eave-detail" type="button" data-view disabled>桁と軒側支持の詳細</button>
<button id="underfloor-detail" type="button" data-view disabled>棟木・母屋との接続を拡大</button>
<button id="roof-only" type="button" data-view disabled aria-pressed="false">屋根架構だけ表示</button>
<button id="underfloor-explode" type="button" data-view disabled aria-pressed="false">分解表示</button>
<button id="underfloor-hide" type="button" data-view disabled aria-pressed="false">床板を隠す</button>
</div>
<p>桁上面 Z=5,780 mmに専用受け材を載せ、垂木を棟木・母屋・軒側の3箇所で支持する参考案。支持面の傾きは5:10。二間も同じ垂木を使い、120 mmの支持差は下部で吸収します。</p>
<p>軒の出は外壁予定面から水平に300・450・650 mmの3案。一間の3模型を切り替えると、最後に選んだ観察方向と同じ縮尺で表示されます。葺材と屋根面は次便。</p>
<details><summary>部品の外形寸法</summary><ul>
${dimensions.join('\n')}
</ul></details>
<p>第13便からの比較用の参考模型です。史実、山中城での採用、仕口の固定・浮上・横変形への耐力、実物強度は未確定。接触面を構造接続ポートとして登録していません。</p>
</section>
<p id="status"`);
await writeFile(folder+'/index.html',exhibit);
await writeFile(workshop,replace(page,'</nav>',' · <a id="rafter-frame-exhibit" href="../../stage4b/wave14/exhibit/">西櫓の垂木と軒の展示へ</a></nav>'));
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...JSON.parse(await readFile(m,'utf8')),stage4b_wave14_assets:assets},null,2)+'\n');
