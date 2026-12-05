import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
const out=resolve(process.env.STAGE4A_OUT??'wave16-evidence');
await mkdir(out,{recursive:true});
const root=resolve('dist'),prefix='/castle-3d-parts/';
const assets=resolve(process.env.THREE_ROOT);
const types={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.glb':'model/gltf-binary'};
const server=createServer(async (req,res)=>{
  try{
    const u=new URL(req.url,'http://local').pathname;
    if(!u.startsWith(prefix))throw Error('bad prefix');
    const file=resolve(root,decodeURIComponent(u.slice(prefix.length))+(u.endsWith('/')?'index.html':''));
    if(!file.startsWith(root+sep))throw Error('outside the site');
    res.setHeader('Content-Type',types[extname(file)]??'application/octet-stream');
    res.end(await readFile(file));
  }catch{res.statusCode=404;res.end('not found')}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base='http://127.0.0.1:'+server.address().port+prefix;
const pw=await import(pathToFileURL(resolve(process.env.PW_MODULE)).href);
const ready=async p=>{
 const message=p.locator('#status');
 await p.locator('#status:is([data-state="ready"],[data-state="error"])').waitFor({timeout:25000});
 assert.equal(await message.getAttribute('data-state'),'ready',await message.textContent());
};
const stageDir='assembly/stage4b-wave16/';
const {definitions}=JSON.parse(await readFile(stageDir+'catalog.json','utf8'));
const [one,two,slope,sample]=definitions;
const counts=JSON.parse(await readFile(stageDir+'subset-counts.json','utf8'));
const {definitions:placements}=JSON.parse(await readFile(stageDir+'workshop-catalog.json','utf8'));
const rows=[];
let status=0;
try{
 for(const engine of process.env.STAGE4A_ENGINE?[process.env.STAGE4A_ENGINE]:['chromium','webkit']){
  let browser;
  try{
   browser=await pw[engine].launch({headless:true,executablePath:process.env['WAVE16_'+engine.toUpperCase()+'_PATH'],
    ...(engine==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']}:{}),
   });
   for(const width of [1280,390]){
    const c=await browser.newContext({viewport:{width,height:900}});
    const p=await c.newPage(),checks=[],errors=[],measurements={};
    p.on('pageerror',e=>errors.push(e.message));
    const shot=async label=>p.locator('#viewport').screenshot({path:resolve(out,engine+'-wave16-'+width+'-'+label+'.png')});
    try{
     await p.route('https://cdn.jsdelivr.net/npm/three@0.180.0/**',async route=>{
      const path=new URL(route.request().url()).pathname.split('/three@0.180.0/')[1],x=resolve(assets,path);
      if(!x.startsWith(assets+sep))return route.abort();
      return route.fulfill({status:200,contentType:'text/javascript',body:await readFile(x)});
     });
     const click=async id=>{await p.locator('#'+id).click();await ready(p)};
     const mesh=async n=>assert.match(await p.locator('#summary').textContent(),new RegExp('メッシュ数：'+n+' /'));
     const choose=async d=>{await p.selectOption('#wall-model',d.id);await click('wall-load');await mesh(d.nodes.length)};
     await p.goto(base,{waitUntil:'domcontentloaded'});
     const exhibit=base+'stage4b/wave16/exhibit/';
     const link=p.locator('#timber-wave16');
     assert.equal(await link.evaluate(a=>a.href),exhibit);
     const start=performance.now();
     await Promise.all([p.waitForURL(exhibit),link.press('Enter')]);await ready(p);await mesh(one.nodes.length);
     const viewport=p.locator('#viewport');
     await viewport.locator('canvas').waitFor();
     measurements.initialLocalMs=Math.round(performance.now()-start);
     measurements.initialDrawCalls=Number(await viewport.getAttribute('data-draw-calls'));
     measurements.initialTriangles=Number(await viewport.getAttribute('data-triangles'));
     const bounds=await viewport.boundingBox();measurements.viewportTop=Math.round(bounds.y);
     measurements.noHorizontalOverflow=await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
     assert.ok(measurements.initialDrawCalls>0&&measurements.initialTriangles>0&&measurements.noHorizontalOverflow);
     assert.ok(bounds.y<650,'the model is unnecessarily far below the initial panel');
     assert.equal(await p.locator('canvas').count(),1);
     await p.screenshot({path:resolve(out,engine+'-wave16-'+width+'-initial.png')});
     if(width===1280)await p.screenshot({fullPage:true,path:resolve(out,engine+'-wave16-exhibition.png')});
     for(const id of ['front','back','left','right','oblique','opening-detail','window-detail','gable-detail']){
      await p.locator('#wall-'+id).click();await shot(id);
     }
     const active=()=>viewport.getAttribute('data-visible-meshes').then(Number);
     for(const id of ['hide-roof','hide-walls','explode']){
      const b=p.locator('#wall-'+id);await b.click();assert.equal(await b.getAttribute('aria-pressed'),'true');
      if(id==='explode')assert.equal(await viewport.getAttribute('data-exploded'),'true');
      else assert.ok(await active()>0&&await active()<one.nodes.length);
      await shot(id);await b.click();assert.equal(await active(),one.nodes.length);
     }
     await p.locator('#wall-hide-roof').click();await p.locator('#wall-hide-walls').click();
     assert.ok(await active()>0&&await active()<one.nodes.length);await shot('underlying-frame');
     await p.locator('#wall-hide-roof').click();await p.locator('#wall-hide-walls').click();
     checks.push('exhibit route, first viewport, fixed views, opening and gable details, visibility and separation');
     // A currently unloaded fixed asset fails closed while the prior view remains playable.
     const brokenUrl=base+two.glb, unavailable=route=>route.fulfill({status:404,body:'intentionally unavailable'});
     await p.route(brokenUrl,unavailable);
     await p.selectOption('#wall-model',two.id);await p.locator('#wall-load').click();
     await p.locator('#status[data-state=error]').waitFor();await mesh(one.nodes.length);
     assert.match(await p.locator('#status').textContent(),/最後の有効配置を保持/);
     await p.unroute(brokenUrl,unavailable);
     checks.push('missing new GLB rejects and keeps last valid model');
     await p.locator('#wall-oblique').click();
     const camera=await viewport.getAttribute('data-camera-pose');
     for(const d of definitions.filter(d=>d.glb.includes('/study-'))){
      await choose(d);
      if(!d.glb.endsWith('/study-wall-exploded.glb'))assert.equal(await viewport.getAttribute('data-camera-pose'),camera);
      await shot(d.glb.split('/').at(-1).replace('.glb',''));
     }
     for(const d of [two,slope,sample])await choose(d);
     checks.push('comparison models with equal camera and two bay, 120 mm step, single part');
     await Promise.all([p.waitForURL(base+'stage4a/workshop/'),p.locator('#wall-workshop').click()]);await ready(p);
     const shelf=p.locator('#definition');
     assert.equal(await shelf.locator('option').evaluateAll((nodes,ids)=>nodes.some(n=>ids.includes(n.value)),definitions.filter(d=>d.glb.includes('/study-')).map(d=>d.id)),false);
     for(const d of placements.slice(3)){await p.selectOption('#definition',d.id);await click('add')}
     const saved=async()=>{await click('save');return JSON.parse(await p.locator('#json').inputValue())};
     const baseline=await saved(),seen=new Set(baseline.instances.map(i=>i.id));
     assert.deepEqual(baseline.instances.slice(-placements.slice(3).length).map(i=>i.definition_id),placements.slice(3).map(d=>d.id));
     for(const [variant,layer] of [['one','substrate'],['two','finish'],['slope','gable'],['one','opening'],['two','walls'],['slope','example']]){
      await p.locator('#json').fill(JSON.stringify(baseline));await click('load');
      await p.selectOption('#wall-variant',variant);await p.selectOption('#wall-layer',layer);await click('wall-add');
      const after=await saved();assert.equal(after.instances.filter(i=>!seen.has(i.id)).length,counts[variant][layer]);
     }
     const editId=await p.locator('#instance').inputValue();assert.ok(!seen.has(editId));
     await p.locator('#x').fill('3.25');await p.locator('#y').fill('-.5');await p.locator('#z').fill('.2');
     await click('move');await click('right');
     const edited=await saved(),picked=edited.instances.find(i=>i.id===editId);
     assert.deepEqual(picked.translation_m,[3.25,-.5,.2]);assert.equal(picked.yaw_quarters,1);
     await click('load');assert.deepEqual(await saved(),edited);await shot('workshop');
     if(width===1280)await p.screenshot({fullPage:true,path:resolve(out,engine+'-wave16-workshop.png')});
     checks.push('parts shelf, all preset categories, translation, 90-degree rotation and v2 round-trip');
     for(const [path,n] of [['assembly/stage4a/example.json',21],['assembly/stage4b-wave6/example.json',17],
      ['assembly/stage4b-wave10/example-two.json',36],['assembly/stage4b-wave11/example-two.json',36],
      ['assembly/stage4b-wave12/example.json',28],['assembly/stage4b-wave13/example.json',39],['assembly/stage4b-wave14/example-two.json',90],
      ['assembly/stage4b-wave15/example-two.json',97],[stageDir+'example-two.json',two.nodes.length]]){
      await p.locator('#json').fill(await readFile(path,'utf8'));await click('load');await mesh(n);
     }
     const bad=structuredClone(edited);bad.instances[0].definition_id='NOT-A-WALL';
     await p.locator('#json').fill(JSON.stringify(bad));await p.locator('#load').click();
     await p.locator('#status[data-state=error]').waitFor();await mesh(two.nodes.length);
     assert.match(await p.locator('#status').textContent(),/最後の有効配置を保持/);
     assert.deepEqual(errors,[]);
     checks.push('eight legacy v2 saves and failed v2 import retains last valid model');
     rows.push({engine,browser:browser.version(),width,checks,measurements,status:'PASS'});
    }catch(e){rows.push({engine,width,checks,status:'FAIL',url:p.url(),error:String(e),errors});status=1;await p.screenshot({path:resolve(out,engine+'-wave16-failure-'+width+'.png')}).catch(()=>{});}
    finally{await c.close()}
   }
  }catch(e){rows.push({engine,status:'NOT_TESTED',error:String(e)});status=1}
  finally{await browser?.close()}
 }
}finally{await new Promise(r=>server.close(r))}
const git=(...args)=>execFileSync('git',args,{encoding:'utf8'}).trim();
await writeFile(resolve(out,'wave16-browser.json'),JSON.stringify({head:git('rev-parse','HEAD'),tree:git('rev-parse','HEAD^{tree}'),source_changes:git('status','--porcelain'),rows},null,2)+'\n');
console.log(JSON.stringify(rows,null,2));process.exitCode=status;
