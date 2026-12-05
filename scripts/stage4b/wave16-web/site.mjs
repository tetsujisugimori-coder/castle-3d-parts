import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {dirname} from 'node:path';
import {createHash} from 'node:crypto';

const dir='assembly/stage4b-wave16/';
const catalog=JSON.parse(await readFile(dir+'catalog.json','utf8'));
const paths=[...['catalog','workshop-catalog','layers','subset-counts','exhibit',
  ...['one','two','slope'].flatMap(v=>['example','substrate','finish','gable','opening','walls'].map(p=>p+'-'+v))].map(s=>dir+s+'.json'),
  ...catalog.definitions.flatMap(({glb,manifest})=>[glb,manifest])];
const assets={};
for(const path of paths){
 const data=await readFile(path);
 assets[path]=createHash('sha256').update(data).digest('hex');
 const d=catalog.definitions.find(x=>x.glb===path);
 if(d&&d.glb_sha256!==assets[path])throw Error('Wave 16 GLB hash mismatch: '+path);
 await mkdir(dirname('dist/'+path),{recursive:true});await cp(path,'dist/'+path);
}
function replace(s,a,b){
 if(s.split(a).length!==2)throw Error('Wave 16 HTML marker changed: '+a);
 return s.replace(a,b);
}
const index='dist/index.html';
await writeFile(index,replace(await readFile(index,'utf8'),'</nav>',
 '<p><a id="timber-wave16" href="./stage4b/wave16/exhibit/">西櫓の壁と開口</a>（第16便・比較用の参考模型）</p></nav>'));
const workshop='dist/stage4a/workshop/index.html',page=await readFile(workshop,'utf8');
// Clone the original workshop template, not the accumulated normal-workshop presets.
const template=(await readFile('previews/stage4a/workshop.html','utf8'))
 .replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
 .replace('<body><main>','<body data-model="timber-wall-wave16" data-view="exhibit"><main>')
 .replace('STAGE 4-A / 開発用','STAGE 4-B / 第16便')
 .replaceAll('城郭組立工房','西櫓の壁と開口')
 .replace('<p><a href="./preview.html">固定GLB配置プレビュー</a></p>','')
 .replace('部品を選び、配置し、接続する。','板壁、出入口・窓、補助架構を同じ視点で比較。');
const esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const option=d=>'<option value="'+esc(d.id)+'">'+esc(d.label)+'</option>';
const pick=[catalog.definitions.slice(0,3),catalog.definitions.filter(d=>d.glb.split('/').at(-1).startsWith('study-')),
 catalog.definitions.filter(d=>d.glb.split('/').at(-1).startsWith('wall-')&&!catalog.definitions.slice(0,3).includes(d))];
const buttons=(list,pressed=false)=>list.map(([id,caption])=>'<button id="wall-'+id+'" type="button" data-view disabled'+(pressed?' aria-pressed="false"':'')+'>'+caption+'</button>').join('');
const views=buttons([['front','正面'],['back','背面'],['left','左側面'],['right','右側面'],['oblique','斜め上'],
  ['opening-detail','出入口の詳細'],['window-detail','窓の詳細'],['gable-detail','妻壁の詳細']]);
const toggles=buttons([['hide-roof','屋根を隠す'],['hide-walls','壁を隠す'],['explode','壁を分解表示']],true);
let exhibit=replace(template,'<header>','<nav aria-label="展示導線"><a href="../../../">展示室へ戻る</a> · <a id="wall-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav><header>');
exhibit=replace(exhibit,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence,#free-placement-note{display:none}</style></head>');
exhibit=replace(exhibit,'<p id="status"',`<section aria-label="壁の比較操作">
<div class="buttons"><label for="wall-model">模型</label><select id="wall-model" data-edit disabled>
${pick.map((a,i)=>'<optgroup label="'+['基準組立','比較専用','単体部品'][i]+'">'+a.map(option).join('')+'</optgroup>').join('')}
</select><button id="wall-load" type="button" data-edit disabled>表示</button></div>
</section>
<p id="status"`);
exhibit=replace(exhibit,'<p id="summary"',`<div class="buttons" aria-label="外観と接続部の視点">${views}</div>
<div class="buttons" aria-label="部材表示">${toggles}</div>
<p id="summary"`);
const caveat=`<section class="note" aria-labelledby="wall-info">
<h2 id="wall-info">壁・開口の観察条件</h2>
<p>板張り、柱を見せた真壁、土壁と板張りの併用を比較します。板壁の基準案では、面材と下地を別資産にして既存の屋根架構を再利用しました。分解表示は部材を見分けるための表示で、施工順を示しません。</p>
<p>開口の比較は壁の構成とは別です。下段の入口側と上段の窓は配置の候補で、山中城の現地動線や史実を示しません。下段の床は未追加で、入口敷居の確定や内部の昇降・建具は次便の検討範囲です。</p>
<p>通し柱・筋交い・貫は比較模型です。採用・史実・実物強度・耐風・耐震・防火・耐久は未確認。工房の配置は構造安全性を判定しません。</p>
<p><a href="../../../assembly/stage4b-wave16/catalog.json">詳細：固定配信カタログ</a></p>
</section>`;
exhibit=replace(exhibit,'<p class="note">試作D・参照模型。接続点の一致のみを検査します。史実、実物強度、全体干渉、連続運動、安全性、山中城への配置は未確認です。</p>','');
exhibit=replace(exhibit,'<section class="panel persistence"',caveat+'<section class="panel persistence"');
const exhibitPath='dist/stage4b/wave16/exhibit';
await mkdir(exhibitPath,{recursive:true});
await writeFile(exhibitPath+'/index.html',exhibit);
const presets=`<div class="buttons">
<label for="wall-variant">第16便</label>
<select id="wall-variant" data-edit disabled><option value="one">一間</option><option value="two">二間</option><option value="slope">支持差120 mm</option></select>
<label for="wall-layer">配置する範囲</label>
<select id="wall-layer" data-edit disabled><option value="example">西櫓全体</option><option value="substrate">壁下地</option><option value="finish">外壁</option><option value="gable">妻壁</option><option value="opening">開口部の壁</option><option value="walls">壁全体</option></select>
<button id="wall-add" type="button" data-edit disabled>第16便の組立を追加</button></div>`;
const nav=replace(page,'</nav>',' · <a id="wall-exhibit" href="../../stage4b/wave16/exhibit/">西櫓の壁の展示へ</a></nav>');
await writeFile(workshop,replace(nav,'</header>',presets+'</header>'));
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...JSON.parse(await readFile(m,'utf8')),stage4b_wave16_assets:assets},null,2)+'\n');
