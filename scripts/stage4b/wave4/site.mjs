import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const paths=[
 ...['catalog.json','layout.json','example.json','poses.mjs'].map(n=>'assembly/stage4b-wave4/'+n),
 ...['B1','B2'].flatMap(p=>['assembly.glb','link-manifest.json'].map(f=>'cad/stage3a/generated/'+p+'/'+f)),
];
for(const p of paths){
 await mkdir('dist/'+p.slice(0,p.lastIndexOf('/')),{recursive:true});
 await cp(p,'dist/'+p);
}
const drawings={
 'fence-b0.svg':'cad/stage2c/generated/B0/drawing.svg',
 'fence-front-b0.svg':'cad/stage2c/generated/B0/native-front.svg',
 ...Object.fromEntries(['B0','B1','B2'].flatMap(p=>[
  ['gate-'+p.toLowerCase()+'.svg','cad/stage3a/generated/'+p+'/drawing.svg'],
  ['connection-'+p.toLowerCase()+'.svg','cad/stage3a/generated/'+p+'/native-connection.svg'],
 ]))
};
for(const [name,source] of Object.entries(drawings)){
 const path='stage4b/wave4/drawings/'+name;
 await mkdir('dist/stage4b/wave4/drawings',{recursive:true});
 await cp(source,'dist/'+path);paths.push(path);
}
function insert(s,mark,value){
 if(s.split(mark).length!==2)throw Error('wave4 distribution marker drift: '+mark);
 return s.replace(mark,value);
}
const home='dist/index.html';
await writeFile(home,insert(await readFile(home,'utf8'),'</nav>','<p><a id="wooden-defence-wave4" href="./stage4b/wave4/exhibit/">木柵と簡易木戸</a>（試作D：防御施設の組立模型）</p></nav>'));
const template=await readFile('dist/stage4a/workshop/index.html','utf8');
const buttons=choices=>choices.map(([id,label])=>`<button type="button" data-preset="${id}" aria-pressed="${id==='closed'}" disabled>${label}</button>`).join('');
for(const kind of ['exhibit','workshop']){
 const gallery=kind==='exhibit',dir='dist/stage4b/wave4/'+kind;
 await mkdir(dir,{recursive:true});
 let html=template.replaceAll('STAGE 4-A','STAGE 4-B / 第4便')
  .replaceAll('城郭組立工房',gallery?'木柵と簡易木戸の展示':'木柵と簡易木戸の組立工房')
  .replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
  .replace('href="../../"','href="../../../"');
 html=insert(html,'<body>',`<body data-model="wooden-defence-wave4" data-view="${kind}">`);
 html=insert(html,'</nav>',gallery?
  ' · <a id="open-wave2-workshop" href="../workshop/">この組立を工房で開く</a></nav>':
  ' · <a id="open-wave4-exhibit" href="../exhibit/">第4便の展示に戻る</a></nav>');
 html=insert(html,'部品を選び、配置し、接続する。','既存の木柵 U01 と簡易木戸を組み合わせた参照模型。');
 html=insert(html,'</header>',`<p aria-live="polite">表示：<strong id="wave2-state">閉鎖 0°</strong></p>
 <div class="buttons" aria-label="組立の固定姿勢">${buttons([['closed','閉鎖 0°'],['half','半開 45°'],['open','開放 90°'],['extension','木柵を1区画延長']])}</div>
 ${gallery?'<div class="buttons" aria-label="単体模型">'+buttons([['fence','木柵 U01 単体'],['gate','簡易木戸 B0 単体']])+'</div>':'<p>固定姿勢を選ぶと編集を置き換えます。先にv2 JSONで保存できます。</p>'}</header>`);
 html=insert(html,'<section class="panel persistence"',`<section class="note" aria-labelledby="wave4-evidence">
 <h2 id="wave4-evidence">設計図と試作の根拠</h2>
 <p>木柵の改訂は常にB0、U01のみ。木戸のB0・B1・B2はそれぞれ0°・45°・90°の既存静的姿勢です。木戸の左右には既存の接続材を使っています。</p>
 <p>緑点は工房の接続位置です。標準組立と直線延長1区画の固定配置のみをCADで観測し、任意の配置、連続開閉、強度や山中城への採用・配置は保証しません。史実の形状・寸法・仕口は未確認です。</p>
 <ul>
 <li><a id="fence-drawing" href="../drawings/fence-b0.svg">木柵 B0 設計図（U01・U02 の比較図）</a> · <a href="../drawings/fence-front-b0.svg">木柵のTechDraw正面原出力</a></li>
 <li><a id="gate-drawing" href="../drawings/gate-b0.svg">簡易木戸 B0 設計図</a> · <a href="../drawings/connection-b0.svg">接続材のTechDraw原出力</a></li>
 <li><a href="../drawings/gate-b1.svg">45°の設計図</a> · <a href="../drawings/gate-b2.svg">90°の設計図</a></li>
 </ul></section><section class="panel persistence"`);
 if(gallery) html=insert(html,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
 await writeFile(dir+'/index.html',html);
}
const meta='dist/deployment-manifest.json',m=JSON.parse(await readFile(meta,'utf8'));
const deliveredPaths=[...paths,'cad/stage3a/generated/B0/assembly.glb','cad/stage3a/generated/B0/link-manifest.json','cad/stage2c/generated/B0/assembly.glb','cad/stage2c/generated/B0/link-manifest.json','stage4b/wave4/exhibit/index.html','stage4b/wave4/workshop/index.html'];
m.stage4b_wave4_assets=Object.fromEntries(await Promise.all(deliveredPaths.map(async p=>[p,createHash('sha256').update(await readFile('dist/'+p)).digest('hex')])));
await writeFile(meta,JSON.stringify(m,null,2)+'\n');
console.log('Stage 4-B wave 4: fixed wooden defence gallery and workshop entries included');
