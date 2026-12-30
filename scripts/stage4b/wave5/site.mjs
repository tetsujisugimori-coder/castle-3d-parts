// Stage 4-B wave 5: public preview composition only, no release step.
import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {writeWave5Assets} from './assets.mjs';

const stem='stage4b/wave5';
const src='assembly/stage4b-wave5';
const delivered=Object.keys(await writeWave5Assets());
delivered.push('stage4a/workshop/workshop.mjs','stage4a/workshop/workshop.css','assembly/stage4a/contract.mjs','assembly/stage4a/workshop-ui.mjs','assembly/stage4a/glb-scene.mjs','assembly/stage4a/json-data.mjs','assembly/stage4b-wave4/catalog.json');
for(const file of ['native-assembly.svg','native-joinery.svg','native-support.svg']){
 const p=stem+'/drawings/'+file;
 await mkdir('dist/'+stem+'/drawings',{recursive:true});
 await cp('cad/stage3c/generated/'+file,'dist/'+p);
 delivered.push(p);
}
const catalog=JSON.parse(await readFile('dist/'+src+'/catalog.json','utf8'));
for(const d of catalog.definitions){
 if(typeof d.glb==='string')delivered.push(d.glb);
 if(typeof d.manifest==='string')delivered.push(d.manifest);
}

function once(html,mark,replacement){
 if(html.split(mark).length!==2)throw Error('wave5 distribution marker drift: '+mark);
 return html.replace(mark,replacement);
}
const home='dist/index.html';
await writeFile(home,once(await readFile(home,'utf8'),'</nav>',
 '<p><a id="wooden-defence-wave5" href="./stage4b/wave5/exhibit/">木戸を閉じて固定する閂</a>（試作D：閂・案内・受け・戸当たり）</p></nav>'));
const template=await readFile('dist/stage4a/workshop/index.html','utf8');
const button=(key,label)=>`<button type="button" data-lock-pose="${key}" aria-pressed="${String(key==='unlocked')}" disabled>${label}</button>`;
const full=[
 ['unlocked','閉鎖・解除（0°／0 mm）'],
 ['partial','途中挿入（0°／70 mm）'],
 ['locked','固定（0°／140 mm）'],
 ['open','解除・開放（90°／0 mm）'],
];
const observations=[['exploded','分解表示'],['bolt','閂'],['guides','案内2個'],['receiver','受け'],['stop','戸当たり']];
for(const kind of ['exhibit','workshop']){
 const gallery=kind==='exhibit',dir='dist/'+stem+'/'+kind;
 await mkdir(dir,{recursive:true});
 let html=template.replaceAll('STAGE 4-A','STAGE 4-B / 第5便')
   .replaceAll('城郭組立工房',gallery?'木戸の閂：閉鎖と固定':'木戸の閂：組立工房')
   .replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
   .replace('href="../../"','href="../../../"');
 html=once(html,'<body>',`<body data-model="wooden-defence-wave5" data-view="${kind}">`);
 html=once(html,'</nav>',gallery?
  ' · <a id="open-wave5-workshop" href="../workshop/">この組立を工房で開く</a></nav>':
  ' · <a id="open-wave5-exhibit" href="../exhibit/">第5便の展示に戻る</a></nav>');
 html=once(html,'部品を選び、配置し、接続する。','左右の木柵を残し、中央の簡易木戸を、閂を備えた木戸ユニットに置き換えた参考組立です。');
 html=once(html,'</header>',`
  <p aria-live="polite">表示：<strong id="wave5-state">閉鎖・解除（0°／0 mm）</strong> · 機構：<span id="wave5-lock-state">閉鎖・解除</span> · 操作対象：<span id="wave5-target">G01</span></p>
  <div class="buttons" aria-label="木戸の有限姿勢">${full.map(x=>button(...x)).join('')}</div>
  <p class="hint">開けるには閂を0 mmに戻します。開放中は先に閉じて解除位置へ戻し、その後に閂を挿入します。姿勢は静止した比較点です。</p>
  ${gallery?`<div class="buttons" aria-label="分解と部品の観察">${observations.map(x=>button(...x)).join('')}</div><p class="hint">単体・分解表示は配置観察だけで、木戸の状態を変更しません。</p>`:
   '<div class="buttons" aria-label="中央ユニットの交換"><button id="wave5-install" type="button" disabled>簡易木戸から閂付き木戸へ</button><button id="wave5-remove" type="button" disabled>解除している木戸を簡易木戸に交換</button></div><p class="hint">木戸は部品棚で選択できます。交換は同じ接続点・配置を使用します。第4便の閉鎖B0のv2は検証後に取り込めます（半開・開放は非対応）。v2 JSONの読込は保存された固定配置の復帰であり、実際の開閉にはなりません。</p>'}
 </header>`);
 html=once(html,'<section class="panel persistence"',`<section class="note" aria-labelledby="wave5-evidence">
 <h2 id="wave5-evidence">閂の仕組みと図面</h2>
 <p>閉鎖した木戸では、2つの案内に沿って閂を滑らせ、固定側の受けへ差し込みます。戸当たりは木戸が止まる位置を示します。</p>
 <p>この展示は既存CAD由来の試作Dです。単体・分解は部材の位置関係を読むための表示です。有限の姿勢の比較であり、連続運動・実物の強度、安全性、史実の形状・寸法は保証しません。山中城への採用・配置は承認されていません。</p>
 <ul>
  <li><a id="wave5-assembly-drawing" href="../drawings/native-assembly.svg">組立のTechDraw原出力</a></li>
  <li><a href="../drawings/native-bolt.svg">閂</a> · <a href="../drawings/native-joinery.svg">仕口</a> · <a href="../drawings/native-support.svg">支持構造</a> · <a href="../drawings/native-doorstop.svg">戸当たり</a></li>
  <li><a href="../drawings/native-positions.svg">解除位置図</a> · <a href="../drawings/native-positions-locked.svg">固定位置図</a></li>
 </ul>
 </section><section class="panel persistence"`);
 if(gallery)html=once(html,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
 await writeFile(dir+'/index.html',html);
 delivered.push(stem+'/'+kind+'/index.html');
}
const meta='dist/deployment-manifest.json',manifest=JSON.parse(await readFile(meta,'utf8'));
manifest.stage4b_wave5_assets=Object.fromEntries(await Promise.all([...new Set(delivered)].sort().map(async p=>
 [p,createHash('sha256').update(await readFile('dist/'+p)).digest('hex')])));
await writeFile(meta,JSON.stringify(manifest,null,2)+'\n');
console.log('Stage 4-B wave 5: lock gallery, drawings and v2 workshop included');
