import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {dirname} from 'node:path';
import {createHash} from 'node:crypto';
const name='west-gate-support-p2', dir='assembly/stage4b-'+name+'/';
const {definitions}=JSON.parse(await readFile(dir+'catalog.json','utf8'));
const paths=[...['catalog','workshop-catalog','example','example-4200','example-4600'].map(stem=>dir+stem+'.json'),
 ...definitions.flatMap(d=>[d.manifest,d.glb])];
const hashes={};
for(const p of paths){
 const data=await readFile(p);hashes[p]=createHash('sha256').update(data).digest('hex');
 const d=definitions.find(x=>x.glb===p);
 if(d?.glb_sha256&&d.glb_sha256!==hashes[p])throw Error('Support P2 GLB hash mismatch: '+p);
 await mkdir(dirname('dist/'+p),{recursive:true});
 await cp(p,'dist/'+p);
}
function replace(s,a,b){
 if(s.split(a).length!==2)throw Error('Support P2 markup changed: '+a);
 return s.replace(a,b);
}
const home='dist/index.html';
const url='./stage4b/'+name+'/exhibit/';
await writeFile(home,replace(await readFile(home,'utf8'),'</nav>',
  '<p><a id="gate-support-p2-exhibit" href="'+url+'">西木戸口｜門扉の支持・保守の参考模型</a>（臨時便・非供給）</p></nav>'));
const workshop='dist/stage4a/workshop/index.html';
const page=await readFile(workshop,'utf8');
const ui=`<section class="note" aria-labelledby="wg-p2-title">
<h2 id="wg-p2-title">柱芯別の組立・支持部と保守</h2>
<div class="buttons">
<label for="wg-p2-model">参考形状</label>
<select id="wg-p2-model" data-edit disabled>${definitions.map(d=>'<option value="'+d.id+'">'+d.label+'</option>').join('')}</select>
<button id="wg-p2-load" type="button" data-edit disabled>表示</button>
<button id="wg-p2-wide" type="button" data-view disabled>全体</button>
<button id="wg-p2-lower" type="button" data-view disabled>下部詳細</button>
<button id="wg-p2-upper" type="button" data-view disabled>上部詳細</button>
<button id="wg-p2-section" type="button" data-view disabled aria-pressed="false">中央面で断面</button>
<button id="wg-p2-explode" type="button" data-view disabled aria-pressed="false">分解</button>
</div>
<div class="buttons">
<label>左扉 <input type="range" min="0" max="90" id="wg-p2-angle-l" value="0" disabled><output id="wg-p2-value-l">0°</output></label>
<label>右扉 <input type="range" min="0" max="90" id="wg-p2-angle-r" value="0" disabled><output id="wg-p2-value-r">0°</output></label>
</div>
<p>参考模型の幾何表示。開閉と分解は観察用で、実門扉の操作や重量物の取扱手順ではありません。仮支持模型は特定時点の形状に限ります。</p></section>`;
let exhibit=page.replaceAll('href="../../','href="../../../').replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
  .replaceAll('城郭組立工房','西木戸口｜門扉支持と保守').replace('STAGE 4-A','STAGE 4-B / 臨時便');
exhibit=replace(exhibit,'<body>','<body data-model="west-gate-support-p2" data-view="exhibit">');
exhibit=replace(exhibit,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence,.shop-controls{display:none}</style></head>');
exhibit=replace(exhibit,'<p id="status"',ui+'<p id="status"');
exhibit=exhibit.replace(/<header>[\s\S]*?<\/header>/, '<header><p class="eyebrow">CASTLE 3D PARTS · STAGE 4-B / 臨時便</p><h1>西木戸口｜門扉支持と保守</h1><p>柱芯別に、交換式受け座と上部抜け止めを観察できます。</p></header>');
const folder='dist/stage4b/'+name+'/exhibit';
await mkdir(folder,{recursive:true});
await writeFile(folder+'/index.html',exhibit);
await writeFile(workshop,replace(page,'</nav>',' · <a id="gate-support-p2" href="../../stage4b/'+name+'/exhibit/">西木戸口の門扉支持を観察</a></nav>'));
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...JSON.parse(await readFile(m,'utf8')),stage4b_gate_support_p2_assets:hashes},null,2)+'\n');
