import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {execFileSync} from 'node:child_process';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {extname,resolve,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {poseDocument,poses,ids} from '../../../assembly/stage4b-wave7/poses.mjs';

const out=resolve(process.env.STAGE4B_WAVE7_OUT||'stage4b-wave7-ui-evidence');
mkdirSync(out,{recursive:true});
const roots={dist:resolve('dist'),three:resolve(process.env.THREE_ROOT)};
const playwright=await import(pathToFileURL(resolve(process.env.PW_MODULE)));
const types={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.glb':'model/gltf-binary','.css':'text/css'};
const prefix='/castle-3d-parts/';
const server=createServer((req,res)=>{
  try {
    const path=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
    assert(path.startsWith(prefix));
    let relative=path.slice(prefix.length);
    if(!relative||relative.endsWith('/'))relative+='index.html';
    const file=resolve(roots.dist,relative);
    assert(file.startsWith(roots.dist+sep));
    const bytes=readFileSync(file);
    res.writeHead(200,{'Content-Type':types[extname(file)]||'application/octet-stream'}).end(bytes);
  } catch {
    res.writeHead(404).end('missing');
  }
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin='http://127.0.0.1:'+server.address().port+prefix;
const report={head:execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim(),
  tree:execFileSync('git',['rev-parse','HEAD^{tree}'],{encoding:'utf8'}).trim(),
  scope:'Pages distribution, standard home/exhibit/workshop paths; emulated viewport, not physical Safari',browsers:{},rows:[]};
const catalog=JSON.parse(readFileSync('assembly/stage4b-wave7/catalog.json','utf8'));
const old=JSON.parse(readFileSync('assembly/stage4a/example.json','utf8'));
const timber=JSON.parse(readFileSync('assembly/stage4b-wave6/example.json','utf8'));
const input=id=>'#'+id;
const ready=async(p,want='ready')=>{
  await p.waitForFunction(()=>['ready','error'].includes(document.querySelector('#status')?.dataset.state));
  assert.equal(await p.locator('#status').getAttribute('data-state'),want,await p.locator('#status').textContent());
};
const click=async(p,id,want='ready')=>{await p.locator(input(id)).click();await ready(p,want)};
const save=async p=>{await click(p,'save');return JSON.parse(await p.locator('#json').inputValue())};
const choose=async(p,key)=>{
  await p.selectOption('#west-gate-pose',key);await click(p,'west-gate-load');
  const label=await p.locator('#west-gate-pose option:checked').textContent();
  assert.equal(await p.locator('#west-gate-selection').textContent(),label);
};
const load=async(p,doc,expected='ready')=>{
  await p.locator('#json').fill(JSON.stringify(doc));await click(p,'load',expected);
};
const open=async(p,selector,url)=>{
  await Promise.all([p.waitForURL(url),p.locator(selector).click()]);
};

try {
  for(const engine of (process.env.STAGE4B_WAVE7_ENGINE||'chromium,webkit').split(',')){
    const executablePath=engine==='chromium'?process.env.CHROMIUM_PATH:process.env.WEBKIT_PATH;
    const browser=await playwright[engine].launch({
      ...(executablePath?{executablePath}:{}),
      ...(engine==='chromium'?{args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}:{}),
    });
    report.browsers[engine]=browser.version();
    try{
      for(const width of [1280,390]){
        const c=await browser.newContext({viewport:{width,height:900}});
        const row={engine,width,status:'FAIL',checks:[]};
        report.rows.push(row);
        await c.route('https://cdn.jsdelivr.net/npm/three@0.180.0/**',r=>{
          const path=resolve(roots.three,r.request().url().split('/three@0.180.0/')[1]);
          if(!path.startsWith(roots.three+sep))return r.abort();
          return r.fulfill({path,contentType:'text/javascript'});
        });
        const p=await c.newPage();
        const errors=[];p.on('pageerror',e=>errors.push(e.message));
        const exhibit=origin+'stage4b/wave7/exhibit/';
        const workshop=origin+'stage4a/workshop/';
        try{
          await p.goto(origin,{waitUntil:'domcontentloaded'});
          await open(p,'#west-gate-wave7',exhibit);await ready(p);
          assert.equal(await p.locator('#viewport canvas').count(),1);
          const viewportWidth=await p.evaluate(()=>document.documentElement.scrollWidth);
          assert(viewportWidth<=width,'Document width exceeds viewport');
          for(const key of ['closed','d1-closed','left','right','both','d1-both','board','rail','lintel']){
            await choose(p,key);
            const canonical=JSON.parse(await poseDocument(catalog,key));
            assert.match(await p.locator('#summary').textContent(),new RegExp('配置数：'+canonical.instances.length+' /'));
            if(width===1280){
              const views=['closed','d1-closed'].includes(key)?['front','side','top','oblique']:
                ['left','right','both','d1-both'].includes(key)?['oblique']:[];
              for(const angle of views){
                await p.locator('[data-gate-camera="'+angle+'"]').click();
                await p.screenshot({path:resolve(out,engine+'-exhibit-'+key+'-'+angle+'.png'),fullPage:true});
              }
            }
          }
          row.checks.push('exhibition entry, canonical variants, components, fit/camera and viewport');
          await open(p,'#open-wave7-workshop',workshop);await ready(p);
          for(const part of Object.values(ids))assert.equal(await p.locator('#definition option[value="'+part+'"]').count(),1);
          for(const key of Object.keys(poses)){
            await choose(p,key);
            const expected=JSON.parse(await poseDocument(catalog,key));
            const actual=await save(p);
            assert.deepEqual(actual.instances,expected.instances);
            assert.deepEqual(actual.connections,expected.connections);
          }
          row.checks.push('standard workshop part shelf and all canonical layouts');
          await choose(p,'both');
          await p.selectOption('#definition',ids.board);await click(p,'add');
          const selected=await p.locator('#instance').inputValue();
          await p.locator('#x').fill('9.25');await click(p,'move');
          await click(p,'right');
          const saved=await save(p);
          const added=saved.instances.find(i=>i.id===selected);
          assert.equal(added.definition_id,ids.board);
          assert.equal(added.translation_m[0],9.25);
          assert.equal(added.yaw_quarters,1);
          await click(p,'example');await load(p,saved);
          assert.deepEqual(await save(p),saved);
          await load(p,{...saved,instances:saved.instances.map(i=>i.id===selected?{...i,definition_id:'BAD-UNKNOWN'}:i)},'error');
          assert.deepEqual(await save(p),saved);
          const fileInput=p.locator('#file');
          await fileInput.setInputFiles({name:'broken.json',mimeType:'application/json',buffer:Buffer.from('{broken')});
          await click(p,'load-file','error');assert.deepEqual(await save(p),saved);
          row.checks.push('add, move, rotate, v2 roundtrip, unknown ID and malformed file preserve last valid design');
          for(const oldSave of [old,timber]){
            await load(p,oldSave);
            const rebound=await save(p);
            assert.deepEqual(rebound.instances,oldSave.instances);
            assert.deepEqual(rebound.connections,oldSave.connections);
          }
          row.checks.push('legacy and wave6 saves still import in normal workshop');
          await choose(p,'both');
          if(width===1280)await p.screenshot({path:resolve(out,engine+'-regular-workshop.png'),fullPage:true});
          await open(p,'#exhibition-entry',origin);
          await p.locator('#west-gate-wave7').waitFor({state:'visible'});
          assert.deepEqual(errors,[]);
          row.checks.push('normal workshop returns to gallery without page errors');
          row.status='PASS';
        }catch(e){row.error=String(e.stack||e);process.exitCode=1;}
        finally{console.log(JSON.stringify(row));await c.close();}
      }
    }finally{await browser.close();}
  }
} catch(e){report.fatal=String(e.stack||e);process.exitCode=1;}
finally{
  writeFileSync(resolve(out,'results.json'),JSON.stringify(report,null,2)+'\n');
  await new Promise(r=>server.close(r));
}
