import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {dirname} from 'node:path';

const root='assembly/stage4b-wave8/';
const catalog=JSON.parse(await readFile(root+'catalog.json','utf8'));
const paths=[root+'catalog.json',root+'example.json',root+'siting.mjs','cad/stage4b/west-gate-wave8/siting-drawing.svg'];
const pinned=new Map();
for(const part of catalog.definitions){
  if(!/^cad\/[a-z0-9_/-]+\.(glb|json)$/i.test(part.glb)||!/^cad\/[a-z0-9_.\/-]+\.json$/i.test(part.manifest)||part.manifest.includes('..')){
    throw Error('Unexpected siting asset path: '+part.id);
  }
  paths.push(part.glb,part.manifest);
  pinned.set(part.glb,part.glb_sha256);
}
const assets={};
for(const path of new Set(paths)){
  const raw=await readFile(path);
  assets[path]=createHash('sha256').update(raw).digest('hex');
  if(pinned.has(path)&&assets[path]!==pinned.get(path))throw Error('Siting GLB hash mismatch: '+path);
  await mkdir(dirname('dist/'+path),{recursive:true});
  await cp(path,'dist/'+path);
}
function replace(html,marker,content){
  if(html.split(marker).length!==2)throw Error('Siting page marker changed: '+marker);
  return html.replace(marker,content);
}
const home='dist/index.html';
await writeFile(home,replace(await readFile(home,'utf8'),'</nav>',
  '<p><a id="west-gate-wave8" href="./stage4b/wave8/exhibit/">西木戸口：柱脚・整地・通路の比較</a>（第8便・試作D）</p></nav>'));
const folder='dist/stage4b/wave8/exhibit';
await mkdir(folder,{recursive:true});
const template=await readFile('dist/stage4a/workshop/index.html','utf8');
let html=template
  .replace('href="../../"','href="../../../"')
  .replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
  .replace('STAGE 4-A','STAGE 4-B / 第8便')
  .replaceAll('城郭組立工房','西木戸口・地形への設置比較')
  .replace('部品を選び、配置し、接続する。','門を開くための高さと足元の通路を比較します。');
html=replace(html,'<body>','<body data-model="west-gate-wave8" data-view="exhibit">');
html=replace(html,'</nav>',' · <a id="open-wave8-workshop" href="../../../stage4a/workshop/">通常工房へ</a></nav>');
html=replace(html,'<p id="status"',`<section class="note" aria-labelledby="components">
<h2 id="components">部品と取合い</h2>
<div class="buttons">
<label>観察する部品 <select id="siting-component" data-edit disabled>
<option value="YAM-WEST-FOOT-100">柱脚台 100 mm</option><option value="YAM-WEST-FOOT">柱脚台 150 mm</option>
<option value="YAM-WEST-FOOT-200">柱脚台 200 mm</option><option value="YAM-WEST-BASE">既存仮基礎</option>
<option value="YAM-WEST-LANDING">開閉スペース</option><option value="YAM-WEST-STAIR">通路の階段</option>
</select></label>
<button id="siting-component-load" type="button" data-edit disabled>部品単体を表示</button>
<button id="siting-explode" type="button" aria-pressed="false" data-view disabled>分解表示</button>
<a href="../../../cad/stage4b/west-gate-wave8/siting-drawing.svg">寸法入り配置図</a>
</div>
<p>左右の柱脚台は460 mm角で、100・150・200 mmの高さを交換できます。仮基礎は既存D2の720 mm角、階段は参考設計の3段です。段差は開閉範囲の外に置きます。現地の標高・施工、連続開閉、実物強度は未確認です。</p>
</section>
<p id="status"`);
html=replace(html,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence,[data-siting-edit]{display:none}</style></head>');
await writeFile(folder+'/index.html',html);
const release='dist/deployment-manifest.json';
const metadata=JSON.parse(await readFile(release,'utf8'));
metadata.stage4b_wave8_assets=assets;
await writeFile(release,JSON.stringify(metadata,null,2)+'\n');
