import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {dirname} from 'node:path';

const dir='assembly/stage4b-wave13/';
const catalog=JSON.parse(await readFile(dir+'catalog.json','utf8'));
const paths=[...['catalog','example','example-two','example-slope','example-roof','example-roof-two','example-roof-slope'].map(s=>dir+s+'.json'),
 ...catalog.definitions.flatMap(({glb,manifest})=>[glb,manifest])];
const assets={};
for(const path of paths){
 const data=await readFile(path);
 assets[path]=createHash('sha256').update(data).digest('hex');
 const d=catalog.definitions.find(x=>x.glb===path);
 if(d&&d.glb_sha256!==assets[path])throw Error('Wave 13 GLB hash mismatch: '+path);
 await mkdir(dirname('dist/'+path),{recursive:true});
 await cp(path,'dist/'+path);
}
function replace(s,a,b){
 if(s.split(a).length!==2)throw Error('Wave 13 HTML marker changed: '+a);
 return s.replace(a,b);
}
const index='dist/index.html';
await writeFile(index,replace(await readFile(index,'utf8'),'</nav>',
 '<p><a id="timber-wave13" href="./stage4b/wave13/exhibit/">西櫓の小屋組</a>（第13便・比較用の参考模型）</p></nav>'));
const workshop='dist/stage4a/workshop/index.html';
const page=await readFile(workshop,'utf8');
const dimensions=[];
for(const d of catalog.definitions.filter(x=>x.nodes.length===1)){
 const m=JSON.parse(await readFile(d.manifest,'utf8')), b=m.parts[0].bounds_m;
 dimensions.push('<li>'+d.label+'：'+[0,1,2].map(i=>Math.round((b[i+3]-b[i])*1000)).join(' × ')+' mm（X × Y × Z、外形）</li>');
}
const folder='dist/stage4b/wave13/exhibit';
await mkdir(folder,{recursive:true});
let exhibit=page.replaceAll('href="../../','href="../../../').replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
 .replace('STAGE 4-A','STAGE 4-B / 第13便')
 .replaceAll('城郭組立工房','西櫓の小屋組')
 .replace('部品を選び、配置し、接続する。','床下から棟木まで。桁の上に載る小屋組を観察できます。');
exhibit=replace(exhibit,'<body>','<body data-model="timber-roof-wave13" data-view="exhibit">');
exhibit=replace(exhibit,'</nav>',' · <a id="roof-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav>');
exhibit=replace(exhibit,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
exhibit=replace(exhibit,'<p id="status"',`<section class="note" aria-labelledby="roof-title">
<h2 id="roof-title">桁の上から棟木まで</h2>
<div class="buttons">
<label for="underfloor-model">模型</label><select id="underfloor-model" data-edit disabled>
${catalog.definitions.map(d=>'<option value="'+d.id+'">'+d.label+'</option>').join('')}
</select><button id="underfloor-load" type="button" data-edit disabled>表示</button>
<button id="underfloor-oblique" type="button" data-view disabled>斜視</button>
<button id="underfloor-side" type="button" data-view disabled>側面</button>
<button id="underfloor-detail" type="button" data-view disabled>桁・小屋束の接続を拡大</button>
<button id="roof-only" type="button" data-view disabled aria-pressed="false">小屋組だけ表示</button>
<button id="underfloor-explode" type="button" data-view disabled aria-pressed="false">分解表示</button>
<button id="underfloor-hide" type="button" data-view disabled aria-pressed="false">床板を隠す</button>
</div>
<p>桁上面はZ=5,780 mm。小屋梁に小屋束・棟束を載せ、母屋・棟木を受けます。二間は中間列で連続する母屋と棟木を受けます。支持面高低差120 mmは下部で吸収し、小屋組は共通です。</p>
<p>垂木を受ける面は、比較模型では Z=6,620 mm−0.5×|X|（CAD原点からのmm）。屋根勾配は5寸（約26.6度）。垂木・軒・屋根面はこの便には含めません。</p>
<details><summary>部品の外形寸法</summary><ul>
${dimensions.join('\n')}
</ul></details>
<p>第12便B1からの比較用の参考模型です。史実、山中城での採用、仕口の固定・浮上・横変形への耐力、実物強度は未確定。接触面を構造接続ポートとして登録していません。</p>
</section>
<p id="status"`);
await writeFile(folder+'/index.html',exhibit);
await writeFile(workshop,replace(page,'</nav>',' · <a id="roof-frame-exhibit" href="../../stage4b/wave13/exhibit/">西櫓の小屋組の展示へ</a></nav>'));
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...JSON.parse(await readFile(m,'utf8')),stage4b_wave13_assets:assets},null,2)+'\n');
