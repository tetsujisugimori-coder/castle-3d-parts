import test from 'node:test';
import assert from 'node:assert/strict';
import {existsSync,mkdirSync,mkdtempSync,readFileSync,readdirSync,rmSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createNormalWorkshopCatalog} from '../assembly/stage4a/normal-catalog.mjs';

const h=bytes=>createHash('sha256').update(bytes).digest('hex');

test('Pages connects the exhibition and workshop under the project prefix',()=>{
 const exhibition=new URL('https://example.test/castle-3d-parts/');
 const home=readFileSync('dist/index.html','utf8');
 const entrance=home.match(/<a id="workshop-entry" href="([^"]+)"/);
 assert.ok(entrance);
 const workshop=new URL(entrance[1],exhibition);
 assert.equal(workshop.href,exhibition.href+'stage4a/workshop/');
 const html=readFileSync('dist/stage4a/workshop/index.html','utf8');
 const exit=html.match(/<a id="exhibition-entry" href="([^"]+)"/);
 assert.ok(exit);
 assert.equal(new URL(exit[1],workshop).href,exhibition.href);
 assert.doesNotMatch(html,/開発用|preview\.html/);
 assert.match(html,/試作D・参照模型/);
 for(const file of ['workshop.css','workshop.mjs']){
  assert.ok(html.includes('"./'+file+'"'));
  assert.deepEqual(readFileSync('dist/stage4a/workshop/'+file),readFileSync('previews/stage4a/'+file));
 }
});

test('Pages ships only the runtime workshop files and catalog-pinned assets',async()=>{
 const runtime=['catalog.json','example.json','contract.mjs','json-data.mjs','glb-scene.mjs','workshop.mjs','workshop-ui.mjs','normal-catalog.mjs'].sort();
 assert.deepEqual(readdirSync('dist/assembly/stage4a').sort(),runtime);
 for(const file of runtime)assert.deepEqual(readFileSync('dist/assembly/stage4a/'+file),readFileSync('assembly/stage4a/'+file));
 const original=JSON.parse(readFileSync('dist/assembly/stage4a/catalog.json','utf8'));
 const timberPath='assembly/stage4b-wave6/catalog.json';
 const timber=JSON.parse(readFileSync('dist/'+timberPath,'utf8'));
 const {catalog}=await createNormalWorkshopCatalog(original,timber);
 for(const {manifest,glb,glb_sha256} of catalog.definitions){
  for(const path of [manifest,glb])assert.deepEqual(readFileSync('dist/'+path),readFileSync(path),path);
  assert.equal(h(readFileSync('dist/'+glb)),glb_sha256);
 }
 const {glb,manifest}=timber.definitions[0];
 const release=JSON.parse(readFileSync('dist/deployment-manifest.json','utf8'));
 assert.deepEqual(release.stage4b_wave6_assets,Object.fromEntries([timberPath,glb,manifest].map(path=>{
  assert.deepEqual(readFileSync('dist/'+path),readFileSync(path));
  return [path,h(readFileSync(path))];
 })));
 assert.deepEqual(readdirSync('dist/assembly/stage4b-wave6'),['catalog.json']);
 assert.deepEqual(readdirSync('dist/cad/stage4b/timber-bay').sort(),['timber-floor-bay.glb','timber-floor-bay.manifest.json']);
 assert.deepEqual(readdirSync('dist/cad/stage3a/generated/B0').sort(),['assembly.glb','link-manifest.json']);
 assert.deepEqual(readdirSync('dist/stage4a/workshop').sort(),['index.html','workshop.css','workshop.mjs']);
 assert(!existsSync('dist/previews'));
});

test('Wave 7 routes use the published workshop, and every comparison GLB is pinned',async()=>{
 const origin='https://example.test/castle-3d-parts/';
 const index=readFileSync('dist/index.html','utf8');
 const link=(html,id)=>html.match(new RegExp('<a id="'+id+'" href="([^"]+)"'))?.[1];
 const gallery=new URL(link(index,'west-gate-wave7'),origin);
 assert.equal(gallery.href,origin+'stage4b/wave7/exhibit/');
 const exhibit=readFileSync('dist/stage4b/wave7/exhibit/index.html','utf8');
 const workshop=readFileSync('dist/stage4a/workshop/index.html','utf8');
 assert.equal(new URL(link(exhibit,'open-wave7-workshop'),gallery).href,origin+'stage4a/workshop/');
 assert.match(exhibit,/data-model="west-gate-wave7" data-view="exhibit"/);
 assert.match(workshop,/id="west-gate-pose"/);
 const base='assembly/stage4b-wave7/';
 const read=path=>JSON.parse(readFileSync(path,'utf8'));
 const original=read('assembly/stage4a/catalog.json'),timber=read('assembly/stage4b-wave6/catalog.json');
 const wave7=read(base+'catalog.json');
 const live=await createNormalWorkshopCatalog(original,timber,wave7);
 const prior=await createNormalWorkshopCatalog(original,timber);
 const priorTimber=await prior.rebind(readFileSync('assembly/stage4b-wave6/example.json','utf8'));
 const imported=JSON.parse(await live.rebind(priorTimber));
 assert.deepEqual(imported.instances,JSON.parse(priorTimber).instances);
 assert.notEqual(imported.catalog_sha256,JSON.parse(priorTimber).catalog_sha256);
 const disagreement=structuredClone(wave7);
 disagreement.definitions[0]={...original.definitions[0],glb_sha256:'b'.repeat(64)};
 await assert.rejects(createNormalWorkshopCatalog(original,timber,disagreement),/部品IDが重複/);
 const show=read('dist/deployment-manifest.json').stage4b_wave7_assets;
 const expected=new Set(['catalog.json','example.json','layout.mjs','poses.mjs'].map(f=>base+f));
 for(const {manifest,glb,glb_sha256} of wave7.definitions){
  expected.add(manifest);expected.add(glb);
  assert.equal(show[glb],glb_sha256);
 }
 assert.deepEqual(Object.keys(show).sort(),[...expected].sort());
 for(const p of expected){
  assert.deepEqual(readFileSync(p),readFileSync('dist/'+p),p);
  assert.equal(show[p],h(readFileSync('dist/'+p)),p);
 }
});

test('Wave 7 offline D1 navigation only links to bundled local targets',t=>{
 const root=mkdtempSync(join(tmpdir(),'wave7-offline-'));
 t.after(()=>rmSync(root,{recursive:true,force:true}));
 const three=join(root,'three'),output=join(root,'viewer');
 // The generator copies Three.js, but checking the HTML links needs no browser package.
 mkdirSync(join(three,'build'),{recursive:true});
 mkdirSync(join(three,'examples/jsm'),{recursive:true});
 writeFileSync(join(three,'LICENSE'),'Test fixture');
 writeFileSync(join(three,'package.json'),'{"name":"three","version":"0.180.0"}');
 const d1='stage4b/wave2/exhibit/index.html';
 const original=readFileSync('dist/'+d1,'utf8');
 const links=html=>[...html.matchAll(/<a\b[^>]*\bhref="([^"]+)"/g)].map(([,href])=>href);
 const publishedOnly=['../workshop/','../../exhibit/','../../wave3/exhibit/'];
 for(const href of publishedOnly)assert.ok(links(original).includes(href),href);
 execFileSync(process.execPath,['scripts/stage4b/wave7/offline.mjs',three,output]);
 const offline=links(readFileSync(join(output,d1),'utf8'));
 assert.deepEqual(offline,links(original).filter(href=>!publishedOnly.includes(href)));
 const origin='https://offline.test';
 for(const href of offline){
  const target=new URL(href,origin+'/'+d1);
  if(target.origin!==origin)continue;
  const path=target.pathname.endsWith('/')?target.pathname+'index.html':target.pathname;
  assert.ok(existsSync(join(output,path)),href);
 }
 assert.equal(readFileSync('dist/'+d1,'utf8'),original);
});

test('Wave 8 layout, dimension drawing and offline entry ship under Pages',t=>{
 const paths=['assembly/stage4b-wave8/catalog.json','assembly/stage4b-wave8/siting.mjs','cad/stage4b/west-gate-wave8/siting-drawing.svg'];
 const home=readFileSync('dist/index.html','utf8');
 assert.match(home,/id="west-gate-wave8" href="\.\/stage4b\/wave8\/exhibit\//);
 const metadata=JSON.parse(readFileSync('dist/deployment-manifest.json','utf8')).stage4b_wave8_assets;
 for(const path of paths){
  const asset=readFileSync('dist/'+path);
  assert.deepEqual(asset,readFileSync(path));
  assert.equal(metadata[path],h(asset));
 }
 const root=mkdtempSync(join(tmpdir(),'wave8-offline-'));
 t.after(()=>rmSync(root,{recursive:true,force:true}));
 const three=join(root,'three'),output=join(root,'viewer');
 mkdirSync(join(three,'build'),{recursive:true});
 mkdirSync(join(three,'examples/jsm'),{recursive:true});
 writeFileSync(join(three,'LICENSE'),'Test fixture');
 writeFileSync(join(three,'package.json'),'{"name":"three","version":"0.180.0"}');
 execFileSync(process.execPath,['scripts/stage4b/wave7/offline.mjs',three,output,'--wave8']);
 const exhibit=readFileSync(join(output,'stage4b/wave8/exhibit/index.html'),'utf8');
 assert.match(exhibit,/id="siting-explode"/);
 assert.doesNotMatch(exhibit,/cdn\.jsdelivr/);
 assert.match(readFileSync(join(output,'index.html'),'utf8'),/id="west-gate-wave8"/);
});

test('Wave 11 exhibition uses the same Pages workshop and the fixed asset inventory',()=>{
 const p='dist/stage4b/wave11/exhibit/index.html';
 const html=readFileSync(p,'utf8');
 assert.match(readFileSync('dist/index.html','utf8'),/id="timber-wave11" href="\.\/stage4b\/wave11\/exhibit\//);
 assert.match(html,/data-model="timber-edge-wave11" data-view="exhibit"/);
 assert.match(html,/id="underfloor-workshop" href="\.\.\/\.\.\/\.\.\/stage4a\/workshop\//);
 assert.match(html,/id="upper-reference"/);
 const dir='assembly/stage4b-wave11/';
 const expected=new Set(['catalog','example','example-two','example-slope'].map(s=>dir+s+'.json'));
 const assets=JSON.parse(readFileSync('dist/deployment-manifest.json','utf8')).stage4b_wave11_assets;
 const {definitions}=JSON.parse(readFileSync(dir+'catalog.json','utf8'));
 for(const d of definitions){
   expected.add(d.glb);expected.add(d.manifest);
   assert.equal(assets[d.glb],d.glb_sha256);
 }
 assert.deepEqual(Object.keys(assets).sort(),[...expected].sort());
 for(const path of expected){
   const bytes=readFileSync('dist/'+path);
   assert.deepEqual(bytes,readFileSync(path),path);
   assert.equal(assets[path],h(bytes),path);
 }
});

test('Wave 12 exhibition uses the same Pages workshop and the fixed asset inventory',()=>{
 const p='dist/stage4b/wave12/exhibit/index.html';
 const html=readFileSync(p,'utf8');
 assert.match(readFileSync('dist/index.html','utf8'),/id="timber-wave12" href="\.\/stage4b\/wave12\/exhibit\//);
 assert.match(html,/data-model="timber-upper-wave12" data-view="exhibit"/);
 assert.match(html,/id="underfloor-workshop" href="\.\.\/\.\.\/\.\.\/stage4a\/workshop\//);
 assert.match(html,/id="upper-reference"/);
 assert.match(html,/id="upper-only"/);
 const dir='assembly/stage4b-wave12/';
 const expected=new Set(['catalog','example','example-two','example-slope'].map(s=>dir+s+'.json'));
 const assets=JSON.parse(readFileSync('dist/deployment-manifest.json','utf8')).stage4b_wave12_assets;
 const {definitions}=JSON.parse(readFileSync(dir+'catalog.json','utf8'));
 for(const d of definitions){
   expected.add(d.glb);expected.add(d.manifest);
   assert.equal(assets[d.glb],d.glb_sha256);
 }
 assert.deepEqual(Object.keys(assets).sort(),[...expected].sort());
 for(const path of expected){
   const bytes=readFileSync('dist/'+path);
   assert.deepEqual(bytes,readFileSync(path),path);
   assert.equal(assets[path],h(bytes),path);
 }
});

test('Wave 13 exhibition uses the same Pages workshop and the fixed asset inventory',()=>{
 const p='dist/stage4b/wave13/exhibit/index.html';
 const html=readFileSync(p,'utf8');
 assert.match(readFileSync('dist/index.html','utf8'),/id="timber-wave13" href="\.\/stage4b\/wave13\/exhibit\//);
 assert.match(html,/data-model="timber-roof-wave13" data-view="exhibit"/);
 assert.match(html,/id="roof-workshop" href="\.\.\/\.\.\/\.\.\/stage4a\/workshop\//);
 assert.match(html,/id="underfloor-detail"/);
 assert.match(html,/id="roof-only"/);
 const route=new URL('https://example.test/castle-3d-parts/stage4b/wave13/exhibit/');
 for(const link of html.matchAll(/<a[^>]+href="([^"]+)"/g)){
  const url=new URL(link[1],route);
  if(url.origin===route.origin){
   const path=url.pathname.replace('/castle-3d-parts/','');
   assert.ok(existsSync('dist/'+path+(path.endsWith('/')||path===''?'index.html':'')),url.href);
  }
 }
 const dir='assembly/stage4b-wave13/';
 const expected=new Set(['catalog','example','example-two','example-slope','example-roof','example-roof-two','example-roof-slope'].map(s=>dir+s+'.json'));
 const assets=JSON.parse(readFileSync('dist/deployment-manifest.json','utf8')).stage4b_wave13_assets;
 const {definitions}=JSON.parse(readFileSync(dir+'catalog.json','utf8'));
 for(const d of definitions){
   expected.add(d.glb);expected.add(d.manifest);
   assert.equal(assets[d.glb],d.glb_sha256);
 }
 assert.deepEqual(Object.keys(assets).sort(),[...expected].sort());
 for(const path of expected){
   const bytes=readFileSync('dist/'+path);
   assert.deepEqual(bytes,readFileSync(path),path);
   assert.equal(assets[path],h(bytes),path);
 }
});

test('Wave 14 exhibition uses the same Pages workshop and the fixed asset inventory',()=>{
 const p='dist/stage4b/wave14/exhibit/index.html';
 const html=readFileSync(p,'utf8');
 assert.match(readFileSync('dist/index.html','utf8'),/id="timber-wave14" href="\.\/stage4b\/wave14\/exhibit\//);
 assert.match(html,/data-model="timber-rafter-wave14" data-view="exhibit"/);
 assert.match(html,/id="rafter-workshop" href="\.\.\/\.\.\/\.\.\/stage4a\/workshop\//);
 assert.match(html,/id="underfloor-detail"/);
 assert.match(html,/id="roof-only"/);
 assert.match(html,/id="rafter-eave-detail"/);
 assert.match(readFileSync("dist/stage4a/workshop/index.html","utf8"),/id="rafter-frame-exhibit"/);
 const route=new URL('https://example.test/castle-3d-parts/stage4b/wave14/exhibit/');
 for(const link of html.matchAll(/<a[^>]+href="([^"]+)"/g)){
  const url=new URL(link[1],route);
  if(url.origin===route.origin){
   const path=url.pathname.replace('/castle-3d-parts/','');
   assert.ok(existsSync('dist/'+path+(path.endsWith('/')||path===''?'index.html':'')),url.href);
  }
 }
 const dir='assembly/stage4b-wave14/';
 const expected=new Set(['catalog','example','example-two','example-slope','example-rafter','example-rafter-two','example-rafter-slope'].map(s=>dir+s+'.json'));
 const assets=JSON.parse(readFileSync('dist/deployment-manifest.json','utf8')).stage4b_wave14_assets;
 const {definitions}=JSON.parse(readFileSync(dir+'catalog.json','utf8'));
 for(const d of definitions){
   expected.add(d.glb);expected.add(d.manifest);
   assert.equal(assets[d.glb],d.glb_sha256);
 }
 assert.deepEqual(Object.keys(assets).sort(),[...expected].sort());
 for(const path of expected){
   const bytes=readFileSync('dist/'+path);
   assert.deepEqual(bytes,readFileSync(path),path);
   assert.equal(assets[path],h(bytes),path);
 }
});

test('Wave 15 fixed model, separated layers, and project-relative routes',()=>{
 const dir='assembly/stage4b-wave15/';
 const html=readFileSync('dist/stage4b/wave15/exhibit/index.html','utf8');
 assert.match(readFileSync('dist/index.html','utf8'),/id="timber-wave15" href="\.\/stage4b\/wave15\/exhibit\//);
 assert.match(html,/data-model="timber-cover-wave15" data-view="exhibit"/);
 for(const id of ['cover-oblique','cover-gable','cover-ridge','cover-eave','cover-verge','cover-hide','cover-frame','cover-explode'])
  assert.match(html,new RegExp('id="'+id+'"'));
 const r=new URL('https://example.test/castle-3d-parts/stage4b/wave15/exhibit/');
 for(const [,path] of html.matchAll(/<a[^>]+href="([^"]+)"/g)){
  const u=new URL(path,r);
  if(u.origin===r.origin){
   const rel=u.pathname.replace('/castle-3d-parts/','');
   assert.ok(existsSync('dist/'+rel+(rel.endsWith('/')||rel===''?'index.html':'')),u.href);
  }
 }
 const workshop=readFileSync('dist/stage4a/workshop/index.html','utf8');
 for(const id of ['cover-frame-exhibit','cover-variant','cover-layer','cover-add'])assert.match(workshop,new RegExp('id="'+id+'"'));
 const all=JSON.parse(readFileSync(dir+'catalog.json','utf8'));
 const allowed=JSON.parse(readFileSync(dir+'workshop-catalog.json','utf8'));
 assert.equal(all.definitions.length,14);
 assert.equal(allowed.definitions.length,10);
 assert.ok(allowed.definitions.every(d=>!d.glb.includes('/study-')));
 const expected=new Set(['catalog','workshop-catalog','layers','exhibit',
   ...['one','two','slope'].flatMap(v=>['example','deck','finish','roof'].map(p=>p+'-'+v))].map(p=>dir+p+'.json'));
 const assets=JSON.parse(readFileSync('dist/deployment-manifest.json','utf8')).stage4b_wave15_assets;
 for(const d of all.definitions){expected.add(d.glb);expected.add(d.manifest);assert.equal(assets[d.glb],d.glb_sha256)}
 assert.deepEqual(Object.keys(assets).sort(),[...expected].sort());
 for(const path of expected){
  const bytes=readFileSync('dist/'+path);
  assert.deepEqual(bytes,readFileSync(path),path);assert.equal(assets[path],h(bytes),path);
 }
});

test('Wave 16 walls distribute the fixed GLB files and both exhibition/workshop routes',()=>{
 const dir='assembly/stage4b-wave16/';
 const base=new URL('https://example.test/castle-3d-parts/stage4b/wave16/exhibit/');
 const html=readFileSync('dist/stage4b/wave16/exhibit/index.html','utf8');
 assert.match(readFileSync('dist/index.html','utf8'),/id="timber-wave16" href="\.\/stage4b\/wave16\/exhibit\//);
 assert.match(html,/data-model="timber-wall-wave16" data-view="exhibit"/);
 assert.ok(html.indexOf('id="viewport"')<html.indexOf('id="wall-info"'));
 assert.equal(new URL(html.match(/src="([^"]*workshop\.mjs)"/)[1],base).pathname,'/castle-3d-parts/stage4a/workshop/workshop.mjs');
 assert.match(readFileSync('dist/stage4a/workshop/index.html','utf8'),/id="wall-add"/);
 const d=JSON.parse(readFileSync('dist/deployment-manifest.json','utf8')).stage4b_wave16_assets;
 for(const [name,hash] of Object.entries(d)){
  assert.match(name,/\.(json|glb)$/);
  assert.equal(createHash('sha256').update(readFileSync('dist/'+name)).digest('hex'),hash);
 }
 const all=JSON.parse(readFileSync('dist/'+dir+'catalog.json','utf8'));
 for(const a of all.definitions){
  assert.equal(d[a.glb],a.glb_sha256);assert.ok(Object.hasOwn(d,a.manifest));
  const stem=a.glb.slice(0,-4);
  for(const ext of ['FCStd','step','blend'])assert.equal(existsSync('dist/'+stem+'.'+ext),false);
 }
 for(const variant of ['one','two','slope'])for(const part of ['example','substrate','finish','opening','gable','walls'])
  assert.ok(Object.hasOwn(d,dir+part+'-'+variant+'.json'));
});

test('Wave 17 separates distributed geometry and both exhibition/workshop routes',()=>{
 const dir='assembly/stage4b-wave17/';
 const base=new URL('https://example.test/castle-3d-parts/stage4b/wave17/exhibit/');
 const html=readFileSync('dist/stage4b/wave17/exhibit/index.html','utf8');
 assert.match(readFileSync('dist/index.html','utf8'),/id="timber-wave17" href="\.\/stage4b\/wave17\/exhibit\//);
 assert.match(html,/data-model="timber-ladder-wave17" data-view="exhibit"/);
 assert.ok(html.indexOf('id="viewport"')<html.indexOf('id="ladder-info"'));
 assert.equal(new URL(html.match(/src="([^"]*workshop\.mjs)"/)[1],base).pathname,'/castle-3d-parts/stage4a/workshop/workshop.mjs');
 assert.match(readFileSync('dist/stage4a/workshop/index.html','utf8'),/id="ladder-add"/);
 const d=JSON.parse(readFileSync('dist/deployment-manifest.json','utf8')).stage4b_wave17_assets;
 for(const [name,hash] of Object.entries(d)){
  assert.match(name,/\.(json|glb)$/);
  assert.equal(createHash('sha256').update(readFileSync('dist/'+name)).digest('hex'),hash);
 }
 const all=JSON.parse(readFileSync('dist/'+dir+'catalog.json','utf8'));
 const normal=JSON.parse(readFileSync('dist/'+dir+'workshop-catalog.json','utf8'));
 assert.deepEqual(normal.definitions,all.definitions.filter(d=>!d.glb.includes('/study-')));
 for(const a of all.definitions){
  assert.equal(d[a.glb],a.glb_sha256);assert.ok(Object.hasOwn(d,a.manifest));
  const stem=a.glb.slice(0,-4);
  for(const ext of ['FCStd','step','blend'])assert.equal(existsSync('dist/'+stem+'.'+ext),false);
 }
 assert.ok(Object.hasOwn(d,dir+'path.json'));
 for(const variant of ['one','two','slope'])assert.ok(Object.hasOwn(d,dir+'example-'+variant+'.json'));
});
