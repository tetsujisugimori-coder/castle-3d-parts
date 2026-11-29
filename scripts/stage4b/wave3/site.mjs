import {cp,mkdir,readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const base='cad/stage4b/west-gate-wave3';
const meta='dist/deployment-manifest.json';
const paths=[
 ...['catalog.json','example.json','design.json','poses.mjs'].map(n=>'assembly/stage4b-wave3/'+n),
 ...['foot','base','lintel'].flatMap(n=>['glb','manifest.json'].map(ext=>base+'/west-gate-'+n+'.'+ext))
];
for(const path of paths) {
 await mkdir('dist/'+path.slice(0,path.lastIndexOf('/')),{recursive:true});
 await cp(path,'dist/'+path);
}
const insert=(s,mark,value)=>{
 if(s.split(mark).length!==2)throw Error('wave3 distribution marker drift: '+mark);
 return s.replace(mark,value);
};
const home='dist/index.html',old='dist/stage4b/wave2/exhibit/index.html';
await writeFile(home,insert(await readFile(home,'utf8'),'</nav>','<p><a id="west-gate-wave3" href="./stage4b/wave3/exhibit/">西木戸口 門の柱脚と横架材</a>（試作D2：柱脚支持と上部横架材）</p></nav>'));
await writeFile(old,insert(await readFile(old,'utf8'),'</nav>',' · <a href="../../wave3/exhibit/">第3便・門の柱脚と横架材</a></nav>'));
const template=await readFile('dist/stage4a/workshop/index.html','utf8');
const buttons=choices=>choices.map(([id,label])=>`<button type="button" data-preset="${id}" aria-pressed="${id==='closed'}" disabled>${label}</button>`).join('');
const order=[['closed','閉鎖'],['left','左だけ開放'],['right','右だけ開放'],['both','両開放']];
for(const kind of ['exhibit','workshop']){
 const folder='dist/stage4b/wave3/'+kind, exhibit=kind==='exhibit';
 await mkdir(folder,{recursive:true});
 let html=template.replaceAll('STAGE 4-A','STAGE 4-B / 第3便')
  .replaceAll('城郭組立工房',exhibit?'西木戸口・門の柱脚と横架材':'西木戸口・組立工房')
  .replaceAll('./workshop.','../../../stage4a/workshop/workshop.')
  .replace('href="../../"','href="../../../"');
 html=insert(html,'<body>',`<body data-model="west-gate-wave3" data-view="${kind}">`);
 html=insert(html,'</nav>',exhibit?' · <a id="open-wave2-workshop" href="../workshop/">この固定姿勢を工房で開く</a> · <a href="../../wave2/exhibit/">第2便・左右の門</a></nav>':' · <a id="open-wave2-exhibit" href="../exhibit/">門の柱脚と横架材の展示に戻る</a></nav>');
 html=insert(html,'部品を選び、配置し、接続する。','D0/D1の部材を再利用した建築組立参考模型D2。');
 html=insert(html,'</header>',`<p aria-live="polite">表示：<strong id="wave2-state">閉鎖</strong></p>
 <div class="buttons" aria-label="門扉の固定姿勢">${buttons(order)}</div>
 ${exhibit ? '<div class="buttons" aria-label="左右と支持部品">'+buttons([['foot','柱脚台'],['base','仮基礎'],['lintel','上部横架材']])+'</div>' : '<p>固定姿勢を選ぶと編集を置き換えます。編集内容は先にv2 JSONとして保存してください。</p>'}</header>`);
 html=insert(html,'試作D・参照模型。接続点の一致のみを検査します。史実、実物強度、全体干渉、連続運動、安全性、山中城への配置は未確認です。',
 '試作D2。固定姿勢の表示と接続点の編集です。画面上の表示はCAD干渉の検証ではありません。史実、施工・実物安全性、現地適合は未確認。');
 html=insert(html,'<section class="panel persistence"',`<section class="note"><h2>見どころと根拠</h2>
 <p>柱芯は4,600 mm。推定C模型の4,200 mmとは400 mm異なるため、現地・C模型へのそのままの適合は確認していません。各門柱の下に柱脚台と仮基礎、上に横架材を配置しました。接合の実態は未確認です。</p>
 <p>三島市資料で確認できる調査・位置と、新規仮設計の形や寸法を区別しています。緑点は工房接続の位置です。荷重・強度・連続運動の実物安全性を意味しません。</p>
 <p><a href="https://www.city.mishima.shizuoka.jp/page/1301.html">三島市・山中城跡の調査</a> · <a href="../../../${base}/west-gate-lintel.manifest.json">横架材の固定メタデータ</a></p></section><section class="panel persistence"`);
 if(exhibit) html=insert(html,'</head>','<style>.workspace{display:block}.workspace>.library,.workspace>.edit,.persistence{display:none}</style></head>');
 await writeFile(folder+'/index.html',html);
}
const manifest=JSON.parse(await readFile(meta,'utf8'));
manifest.stage4b_wave3_assets=Object.fromEntries(await Promise.all(paths.map(async p=>[p,createHash('sha256').update(await readFile('dist/'+p)).digest('hex')])));
await writeFile(meta,JSON.stringify(manifest,null,2)+'\n');
console.log('Stage 4-B wave 3: D2 gallery and workshop entries included');
