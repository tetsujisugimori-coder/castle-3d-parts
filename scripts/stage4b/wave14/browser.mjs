import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
const out=resolve(process.env.STAGE4A_OUT??'wave14-evidence');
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
const rafterOnly='TIMBER-RAFTER-ONLY-BAY-D', testId='TIMBER-RAFTER-BAY-D', partId='TIMBER-RAFTER-D', sharedId='TIMBER-EAVE-SEAT-TWO-D', doubleId='TIMBER-RAFTER-TWO-BAY-D';
const short='TIMBER-RAFTER-SHORT-EAVE-D',long='TIMBER-RAFTER-LONG-EAVE-D';
const rows=[];
let status=0;
try{
  for(const engine of process.env.STAGE4A_ENGINE?[process.env.STAGE4A_ENGINE]:['chromium','webkit']){
    let b;
    const executablePath=process.env['WAVE14_'+engine.toUpperCase()+'_PATH'];
    try{
      b=await pw[engine].launch({headless:true,executablePath,
        ...(engine==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']}:{}),
      });
      for(const width of [1280,390]){
        const c=await b.newContext({viewport:{width,height:900}});
        const p=await c.newPage(), checks=[], errors=[];
        p.on('pageerror',e=>errors.push(e.message));
        const screenshot=async label=>{
          await p.locator('#viewport').screenshot({path:resolve(out,engine+'-wave14-'+width+'-'+label+'.png')});
        };
        try{
          await p.route('https://cdn.jsdelivr.net/npm/three@0.180.0/**',async route=>{
            const path=new URL(route.request().url()).pathname.split('/three@0.180.0/')[1];
            const x=resolve(assets,path);
            if(!x.startsWith(assets+sep))return route.abort();
            return route.fulfill({status:200,contentType:'text/javascript',body:await readFile(x)});
          });
          const mesh=async n=>assert.match(await p.locator('#summary').textContent(),new RegExp('メッシュ数：'+n+' /'));
          const load=async (id,n)=>{
            await p.selectOption('#underfloor-model',id);await p.locator('#underfloor-load').click();await ready(p);await mesh(n);
          };
          await p.goto(base,{waitUntil:'domcontentloaded'});
          await p.locator('#viewport canvas').waitFor({state:'visible'});
          const exhibitUrl=base+'stage4b/wave14/exhibit/';
          const entry=p.locator('#timber-wave14');
          assert.equal(await entry.evaluate(a=>a.href),exhibitUrl);
          // Let the exhibition canvas finish initialization before keyboard navigation.
          await Promise.all([p.waitForURL(exhibitUrl),entry.press('Enter')]);await ready(p);
          await mesh(55);assert.equal(await p.locator('canvas').count(),1);
          assert.match(await p.locator('#rafter-title').textContent(),/桁・母屋・棟木で受ける垂木/);
          await p.locator('#underfloor-oblique').click();await screenshot('oblique');
          if(width===1280)await p.screenshot({fullPage:true,path:resolve(out,engine+'-wave14-exhibition.png')});
          checks.push('linked exhibit, CAD-sourced 55-node initialization');
          const overhangs=[[short,'300'],[testId,'450'],[long,'650']];
          for(const [view,button] of [['front','rafter-front'],['gable','underfloor-side'],['upper-oblique','rafter-top']]){
            await p.locator('#'+button).click();
            for(const [id,mm] of overhangs){
              await load(id,55);await screenshot(view+'-'+mm);
            }
          }
          await load(testId,55);
          await p.locator('#underfloor-detail').click();await screenshot('ridge-purlin');
          await p.locator('#rafter-eave-detail').click();await screenshot('eave-seat');
          await p.locator('#roof-only').click();assert.equal(await p.locator('#roof-only').getAttribute('aria-pressed'),'true');
          await screenshot('roof-only');
          await p.locator('#underfloor-explode').click();assert.equal(await p.locator('#underfloor-explode').getAttribute('aria-pressed'),'true');
          await screenshot('exploded');
          checks.push('3 overhangs × 3 fixed camera positions; ridge, eave, roof isolation and exploded controls');
          for(const [id,n] of [['TIMBER-ROOF-BAY-D',39],[doubleId,90],['TIMBER-RAFTER-SLOPE120-D',55],[partId,1],['TIMBER-EAVE-SEAT-D',1],[sharedId,1],[rafterOnly,16],['TIMBER-RAFTER-ONLY-TWO-BAY-D',28],['TIMBER-RAFTER-ONLY-SLOPE120-D',16]]){
            await load(id,n);assert.equal(await p.locator('#underfloor-explode').getAttribute('aria-pressed'),'false');
            assert.equal(await p.locator('#roof-only').getAttribute('aria-pressed'),'false');
            if(id===doubleId)await screenshot('two-bay');
          }
          checks.push('Wave 13, new two-bay/step, three individual parts and roof subset');
          await p.locator('#rafter-workshop').click();await ready(p);
          assert.match(await p.locator('#free-placement-note').textContent(),/構造安全性は自動判定しません/);
          for(const id of [testId,doubleId,'TIMBER-RAFTER-SLOPE120-D',rafterOnly,sharedId,partId]){
            await p.selectOption('#definition',id);await p.locator('#add').click();await ready(p);
          }
          await p.locator('#x').fill('3.25');await p.locator('#y').fill('-.5');await p.locator('#z').fill('.2');
          await p.locator('#move').click();await ready(p);await p.locator('#right').click();await ready(p);
          await p.locator('#save').click();await ready(p);
          const saved=JSON.parse(await p.locator('#json').inputValue());
          const rafter=saved.instances.find(i=>i.definition_id===partId);
          assert.deepEqual(rafter.translation_m,[3.25,-.5,.2]);assert.equal(rafter.yaw_quarters,1);
          for(const id of [testId,doubleId,'TIMBER-RAFTER-SLOPE120-D',rafterOnly,sharedId,partId])assert.equal(saved.instances.filter(i=>i.definition_id===id).length,1);
          await p.locator('#load').click();await ready(p);await p.locator('#save').click();await ready(p);
          assert.deepEqual(JSON.parse(await p.locator('#json').inputValue()),saved);
          await p.locator('#json').fill(await readFile('assembly/stage4b-wave14/example-two.json','utf8'));
          await p.locator('#load').click();await ready(p);await mesh(90);
          await p.locator('#fit').click();await screenshot('workshop');
          if(width===1280)await p.screenshot({fullPage:true,path:resolve(out,engine+'-wave14-workshop.png')});
          checks.push('normal workshop adds whole assemblies, rafter-only and individuals; moves, quarter-turns and exact v2 reload');
          for(const [path,n] of [['assembly/stage4a/example.json',21],['assembly/stage4b-wave6/example.json',17],['assembly/stage4b-wave9/example.json',null],['assembly/stage4b-wave10/example-two.json',36],['assembly/stage4b-wave11/example-two.json',36],['assembly/stage4b-wave12/example.json',28],['assembly/stage4b-wave13/example.json',39],['assembly/stage4b-wave13/example-two.json',62],['assembly/stage4b-wave13/example-slope.json',39],['assembly/stage4b-wave13/example-roof.json',11]]){
            await p.locator('#json').fill(await readFile(path,'utf8'));await p.locator('#load').click();await ready(p);if(n!==null)await mesh(n);
          }
          checks.push('ten prior v2 examples preserving actual mesh counts');
          const broken=structuredClone(saved);broken.instances[0].definition_id='INVALID';
          await p.locator('#json').fill(JSON.stringify(broken));await p.locator('#load').click();
          await p.locator('#status[data-state=error]').waitFor();assert.match(await p.locator('#status').textContent(),/最後の有効配置を保持/);
          await p.locator('#rafter-frame-exhibit').click();await ready(p);await mesh(55);
          assert.deepEqual(errors,[]);checks.push('corrupt save rejected; navigation back; no page errors');
          rows.push({engine,browser:b.version(),width,checks,status:'PASS'});
        }catch(e){rows.push({engine,width,checks,errors,status:'FAIL',url:p.url(),error:String(e)});console.error(engine,width,String(e));status=1;await p.screenshot({path:resolve(out,engine+'-wave14-failure-'+width+'.png')}).catch(()=>{});}
        finally{await c.close()}
      }
    }catch(e){rows.push({engine,status:'NOT_TESTED',error:String(e)});status=1}
    finally{await b?.close()}
  }
}finally{await new Promise(r=>server.close(r))}
const git=(...args)=>execFileSync('git',args,{encoding:'utf8'}).trim();
await writeFile(resolve(out,'wave14-browser.json'),JSON.stringify({head:git('rev-parse','HEAD'),tree:git('rev-parse','HEAD^{tree}'),source_changes:git('status','--porcelain'),rows},null,2)+'\n');
console.log(JSON.stringify(rows,null,2));process.exitCode=status;
