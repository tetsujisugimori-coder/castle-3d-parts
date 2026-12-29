import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {dirname} from 'node:path';
import {createHash} from 'node:crypto';
const dir='assembly/stage4b-wave17/';
const read=async p=>JSON.parse(await readFile(p,'utf8'));
const catalog=await read(dir+'catalog.json'),counts=await read(dir+'subset-counts.json'),layers=await read(dir+'layers.json');
const paths=[...['catalog','workshop-catalog','layers','path','subset-counts','exhibit',
 ...Object.entries(counts).flatMap(([v,row])=>Object.keys(row).map(p=>p+'-'+v))].map(s=>dir+s+'.json'),
 ...catalog.definitions.flatMap(({glb,manifest})=>[glb,manifest])];
const assets={};
for(const path of paths){
 const data=await readFile(path);
 assets[path]=createHash('sha256').update(data).digest('hex');
 const d=catalog.definitions.find(x=>x.glb===path);
 if(d&&d.glb_sha256!==assets[path])throw Error('Wave 17 GLB hash mismatch: '+path);
 await mkdir(dirname('dist/'+path),{recursive:true});await cp(path,'dist/'+path);
}
function replace(s,a,b){
 if(s.split(a).length!==2)throw Error('Wave 17 HTML marker changed: '+a);
 return s.replace(a,b);
}
const index='dist/index.html';
await writeFile(index,replace(await readFile(index,'utf8'),'</nav>',
 '<p><a id="timber-wave17" href="./stage4b/wave17/exhibit/">西櫓の梯子と床開口</a>（第17便・開発参照模型）</p></nav>'));
const workshop='dist/stage4a/workshop/index.html',page=await readFile(workshop,'utf8');
const template=(await readFile('previews/stage4a/workshop.html','utf8'))
 .replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
 .replace('<body><main>','<body data-model="timber-ladder-wave17" data-view="exhibit"><main>')
 .replace('STAGE 4-A / 開発用','STAGE 4-B / 第17便')
 .replaceAll('城郭組立工房','西櫓の梯子と床開口')
 .replace('<p><a href="./preview.html">固定GLB配置プレビュー</a></p>','')
 .replace('部品を選び、配置し、接続する。','梯子・床開口・昇降経路の参考模型を観察。');
const esc=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const option=d=>'<option value="'+esc(d.id)+'">'+esc(d.label)+'</option>';
const pick=[catalog.definitions.filter(d=>layers[d.id].variant),catalog.definitions.filter(d=>layers[d.id].study),
 catalog.definitions.filter(d=>!layers[d.id].variant&&!layers[d.id].study)];
const buttons=(list,pressed=false)=>list.map(([id,caption])=>'<button id="ladder-'+id+'" type="button" data-view disabled'+(pressed?' aria-pressed="false"':'')+'>'+caption+'</button>').join('');
const views=buttons([['front','正面'],['back','背面'],['left','左側面'],['right','右側面'],['oblique','斜め上'],['detail','床開口・取付部の拡大']]);
const toggles=buttons([['section','断面表示'],['hide-roof','屋根を隠す'],['hide-walls','壁を隠す'],['path','昇降姿勢・経路'],['explode','梯子・床板を分解表示']],true);
let exhibit=replace(template,'<header>','<nav aria-label="展示導線"><a href="../../../">展示室へ戻る</a> · <a id="ladder-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav><header>');
exhibit=replace(exhibit,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence,#free-placement-note{display:none}</style></head>');
exhibit=replace(exhibit,'<p id="status"',`<section aria-label="模型の比較操作">
<div class="buttons"><label for="ladder-model">模型</label><select id="ladder-model" data-edit disabled>
${pick.map((a,i)=>'<optgroup label="'+['基準組立','比較専用','単体部品'][i]+'">'+a.map(option).join('')+'</optgroup>').join('')}
</select><button id="ladder-load" type="button" data-edit disabled>表示</button></div>
</section><p id="status"`);
exhibit=replace(exhibit,'<p id="summary"',`<div class="buttons" aria-label="視点">${views}</div>
<div class="buttons" aria-label="部材・経路表示">${toggles}</div><p id="ladder-measures" aria-live="polite"></p><p id="summary"`);
const caveat=`<section class="note" aria-labelledby="ladder-info"><h2 id="ladder-info">模型の前提</h2>
<p>青線は記録された簡易人体模型の軌跡、透過形状は代表位置を読み取るための記号です。手足動作、人体の安全、実建物での施工・固定、史実、山中城の動線を保証しません。</p>
<p>下部Z0は地盤基準で、完成した下階床ではありません。断面は描画用の切断面、分解図は部材識別用で加工・施工順を示しません。床開口の蓋と可動機構は次便です。</p>
<p><a href="../../../assembly/stage4b-wave17/catalog.json">詳細：固定配信カタログ</a></p></section>`;
exhibit=replace(exhibit,'<p class="note">試作D・参照模型。接続点の一致のみを検査します。史実、実物強度、全体干渉、連続運動、安全性、山中城への配置は未確認です。</p>','');
exhibit=replace(exhibit,'<section class="panel persistence"',caveat+'<section class="panel persistence"');
const exhibitPath='dist/stage4b/wave17/exhibit';
await mkdir(exhibitPath,{recursive:true});
await writeFile(exhibitPath+'/index.html',exhibit);
const kit=Object.values(counts).every(x=>x.kit);
const presets=`<div class="buttons">
<label for="ladder-variant">第17便</label>
<select id="ladder-variant" data-edit disabled><option value="one">一間</option><option value="two">二間</option><option value="slope">支持差120 mm</option></select>
<label for="ladder-layer">配置範囲</label>
<select id="ladder-layer" data-edit disabled><option value="example">西櫓全体</option>${kit?'<option value="kit">梯子・床開口部品</option>':''}</select>
<button id="ladder-add" type="button" data-edit disabled>第17便の組立を追加</button></div>`;
const nav=replace(page,'</nav>',' · <a id="ladder-exhibit" href="../../stage4b/wave17/exhibit/">西櫓の梯子・床開口の展示へ</a></nav>');
await writeFile(workshop,replace(nav,'</header>',presets+'</header>'));
const m='dist/deployment-manifest.json';
await writeFile(m,JSON.stringify({...await read(m),stage4b_wave17_assets:assets},null,2)+'\n');
