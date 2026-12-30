import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const base='assembly/stage4b-wave7/';
const paths=['catalog.json','example.json','poses.mjs','layout.mjs'].map(name=>base+name);
const catalog=JSON.parse(await readFile(paths[0],'utf8'));
const hashes=new Map();
for(const {glb,manifest,glb_sha256} of catalog.definitions) {
  if(!glb.startsWith('cad/')||!manifest.startsWith('cad/')||/\.\./.test(glb+manifest))
    throw new Error('Unexpected Wave 7 asset root');
  if(hashes.has(glb)&&hashes.get(glb)!==glb_sha256)throw new Error('Conflicting Wave 7 GLB: '+glb);
  hashes.set(glb,glb_sha256);
  paths.push(glb,manifest);
}
const copied={};
for(const path of new Set(paths)) {
  await mkdir('dist/'+path.slice(0,path.lastIndexOf('/')),{recursive:true});
  await cp(path,'dist/'+path);
  copied[path]=createHash('sha256').update(await readFile('dist/'+path)).digest('hex');
  if(hashes.has(path)&&copied[path]!==hashes.get(path))throw new Error('Wave 7 GLB hash mismatch: '+path);
}

function insert(html,marker,text){
  if(html.split(marker).length!==2)throw new Error('Wave 7 display marker changed: '+marker);
  return html.replace(marker,text);
}
const home='dist/index.html';
await writeFile(home,insert(await readFile(home,'utf8'),'</nav>',`<p><a id="west-gate-wave7" href="./stage4b/wave7/exhibit/">西木戸口：柱芯4,600 mm／4,200 mm比較</a>（第7便・試作Dの水平比較）</p></nav>`));
const folder='dist/stage4b/wave7/exhibit';
await mkdir(folder,{recursive:true});
const template=await readFile('dist/stage4a/workshop/index.html','utf8');
let exhibit=template
  .replace('href="../../"','href="../../../"')
  .replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
  .replace('STAGE 4-A','STAGE 4-B / 第7便')
  .replaceAll('城郭組立工房','西木戸口・柱芯の水平比較')
  .replace('部品を選び、配置し、接続する。','D1（4,600 mm）と比較模型（4,200 mm）の固定姿勢や新規部品を観察する。')
  .replace('<p>工房では固定姿勢を読み込むと作業中の配置を置き換えます。必要な編集内容は先にv2 JSONとして保存してください。</p>','');
exhibit=insert(exhibit,'<body>', '<body data-model="west-gate-wave7" data-view="exhibit">');
exhibit=insert(exhibit,'</nav>', ' · <a id="open-wave7-workshop" href="../../../stage4a/workshop/">通常工房で開く</a> · <a href="../../wave2/exhibit/">既存D1展示へ</a></nav>');
exhibit=insert(exhibit,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
await writeFile(folder+'/index.html',exhibit);
const release='dist/deployment-manifest.json';
const metadata=JSON.parse(await readFile(release,'utf8'));
metadata.stage4b_wave7_assets=copied;
await writeFile(release,JSON.stringify(metadata,null,2)+'\n');
console.log('Stage 4-B wave 7: comparison exhibition and regular workshop registered');
