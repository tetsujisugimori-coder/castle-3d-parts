import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
const out=resolve(process.env.STAGE4A_OUT??'wave15-evidence');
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
const ready=p=>p.locator('#status[data-state="ready"]').waitFor({timeout:25000});
const stageDir='assembly/stage4b-wave15/';
const {definitions}=JSON.parse(await readFile(stageDir+'catalog.json','utf8'));
const [one,two,slope,deck]=definitions;
const rows=[];
let status=0;
try{
 for(const engine of process.env.STAGE4A_ENGINE?[process.env.STAGE4A_ENGINE]:['chromium','webkit']){
  let browser;
  try{
   browser=await pw[engine].launch({headless:true,executablePath:process.env['WAVE15_'+engine.toUpperCase()+'_PATH'],
    ...(engine==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']}:{}),
   });
   for(const width of [1280,390]){
    const c=await browser.newContext({viewport:{width,height:900}});
    const p=await c.newPage(), checks=[], errors=[], measurements={};
    p.on('pageerror',e=>errors.push(e.message));
    const screenshot=async label=>p.locator('#viewport').screenshot({path:resolve(out,engine+'-wave15-'+width+'-'+label+'.png')});
    try{
     await p.route('https://cdn.jsdelivr.net/npm/three@0.180.0/**',async route=>{
      const path=new URL(route.request().url()).pathname.split('/three@0.180.0/')[1],x=resolve(assets,path);
      if(!x.startsWith(assets+sep))return route.abort();
      return route.fulfill({status:200,contentType:'text/javascript',body:await readFile(x)});
     });
     const mesh=async n=>assert.match(await p.locator('#summary').textContent(),new RegExp('メッシュ数：'+n+' /'));
     const choose=async d=>{
      await p.selectOption('#cover-model',d.id);await p.locator('#cover-load').click();await ready(p);await mesh(d.nodes.length);
     };
     await p.goto(base,{waitUntil:'domcontentloaded'});
     const exhibit=base+'stage4b/wave15/exhibit/';
     const link=p.locator('#timber-wave15');
     assert.equal(await link.evaluate(a=>a.href),exhibit);
     const start=performance.now();
     await Promise.all([p.waitForURL(exhibit),link.press('Enter')]);await ready(p);
     await mesh(62);
     measurements.initialLocalMs=Math.round(performance.now()-start);
     measurements.initialDrawCalls=Number(await p.locator('#viewport').getAttribute('data-draw-calls'));
     measurements.initialTriangles=Number(await p.locator('#viewport').getAttribute('data-triangles'));
     assert.ok(measurements.initialDrawCalls>0&&measurements.initialTriangles>0);
     assert.equal(await p.locator('canvas').count(),1);
     assert.match(await p.locator('#cover-title').textContent(),/屋根下地と葺材/);
     if(width===1280)await p.screenshot({fullPage:true,path:resolve(out,engine+'-wave15-exhibition.png')});
     for(const [key,mode] of [['front','front'],['side','gable'],['upper','top'],['ridge','ridge'],['eave','eave'],['verge','verge']]){
      await p.locator('#cover-'+mode).click();await screenshot(key);
     }
     for(const [key,expected] of [['isolate',null],['hide',57],['frame',55],['explode',62]]){
      const b=p.locator('#cover-'+key),viewport=p.locator('#viewport');
      await b.click();assert.equal(await b.getAttribute('aria-pressed'),'true');
      const visible=Number(await viewport.getAttribute('data-visible-meshes'));
      if(expected===null)assert.ok(visible>7&&visible<62);
      else assert.equal(visible,expected);
      assert.equal(await viewport.getAttribute('data-exploded'),String(key==='explode'));
      await screenshot(key);await b.click();assert.equal(await b.getAttribute('aria-pressed'),'false');
     }
     checks.push('exhibit linked route and camera, details, visibility and exploded');
     await p.locator('#cover-oblique').click();
     const sameView=await p.locator('#viewport').getAttribute('data-camera-pose');
     for(const d of [one,...definitions.slice(10)]){
      await choose(d);
      assert.equal(await p.locator('#viewport').getAttribute('data-camera-pose'),sameView);
      await screenshot(d.glb.split('/').at(-1).replace('.glb',''));
     }
     checks.push('all same-view reference comparisons');
     for(const d of [two,slope,deck])await choose(d);
     checks.push('two bay, 120 mm step and a standalone deck');
     await Promise.all([p.waitForURL(base+'stage4a/workshop/'),p.locator('#cover-workshop').click()]);await ready(p);
     for(const d of [one,two,slope,deck]){
      await p.selectOption('#definition',d.id);await p.locator('#add').click();await ready(p);
     }
     assert.equal(await p.locator('#definition option').evaluateAll(nodes=>nodes.some(n=>n.textContent.includes('比較のみ｜瓦葺'))),false);
     const addPreset=async (variant,layer)=>{
      await p.selectOption('#cover-variant',variant);await p.selectOption('#cover-layer',layer);
      await p.locator('#cover-add').click();await ready(p);
     };
     await addPreset('one','deck');await addPreset('two','finish');await addPreset('slope','roof');
     await p.locator('#x').fill('3.25');await p.locator('#y').fill('-.5');await p.locator('#z').fill('.2');
     await p.locator('#move').click();await ready(p);await p.locator('#right').click();await ready(p);
     await p.locator('#save').click();await ready(p);
     const saved=JSON.parse(await p.locator('#json').inputValue());
     assert.equal(saved.instances.filter(i=>i.id.startsWith('P')).length,18);
     const moved=saved.instances.find(i=>i.id===saved.instances.filter(i=>i.id.startsWith('P')).at(-7).id);
     assert.deepEqual(moved.translation_m,[3.25,-.5,.2]);assert.equal(moved.yaw_quarters,1);
     await p.locator('#load').click();await ready(p);await p.locator('#save').click();await ready(p);
     assert.deepEqual(JSON.parse(await p.locator('#json').inputValue()),saved);
     checks.push('parts shelf and all separated placements; move, quarter turn and exact v2 round-trip');
     for(const [path,n] of [['assembly/stage4a/example.json',21],['assembly/stage4b-wave6/example.json',17],
      ['assembly/stage4b-wave9/example.json',null],['assembly/stage4b-wave10/example-two.json',36],['assembly/stage4b-wave11/example-two.json',36],
      ['assembly/stage4b-wave12/example.json',28],['assembly/stage4b-wave13/example.json',39],['assembly/stage4b-wave14/example-two.json',90],
      [stageDir+'example-two.json',97]]){
      await p.locator('#json').fill(await readFile(path,'utf8'));await p.locator('#load').click();await ready(p);if(n!==null)await mesh(n);
     }
     await p.locator('#fit').click();await screenshot('workshop');
     if(width===1280)await p.screenshot({fullPage:true,path:resolve(out,engine+'-wave15-workshop.png')});
     const bad=structuredClone(saved);bad.instances[0].definition_id='NOT-A-ROOF';
     await p.locator('#json').fill(JSON.stringify(bad));await p.locator('#load').click();
     await p.locator('#status[data-state=error]').waitFor();await mesh(97);
     assert.match(await p.locator('#status').textContent(),/最後の有効配置を保持/);
     assert.deepEqual(errors,[]);
     checks.push('eight legacy v2 saves, Wave 15 save and failed import retains valid state');
     rows.push({engine,browser:browser.version(),width,checks,measurements,status:'PASS'});
    }catch(e){rows.push({engine,width,checks,status:'FAIL',url:p.url(),error:String(e),errors});status=1;await p.screenshot({path:resolve(out,engine+'-wave15-failure-'+width+'.png')}).catch(()=>{});}
    finally{await c.close()}
   }
  }catch(e){rows.push({engine,status:'NOT_TESTED',error:String(e)});status=1}
  finally{await browser?.close()}
 }
}finally{await new Promise(r=>server.close(r))}
const git=(...args)=>execFileSync('git',args,{encoding:'utf8'}).trim();
await writeFile(resolve(out,'wave15-browser.json'),JSON.stringify({head:git('rev-parse','HEAD'),tree:git('rev-parse','HEAD^{tree}'),source_changes:git('status','--porcelain'),rows},null,2)+'\n');
console.log(JSON.stringify(rows,null,2));process.exitCode=status;
