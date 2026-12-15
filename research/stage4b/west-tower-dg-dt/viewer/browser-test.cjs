const {pathToFileURL}=require('node:url'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium,webkit}=require(process.env.PW_MODULE||'playwright');
const dir=process.argv[2],runs=[];
(async()=>{
 for(const [name,kind,path] of [['Chromium',chromium,process.env.CHROMIUM_PATH],['WPE WebKit',webkit,process.env.WPE_PATH]]){
 if(!path){runs.push({name,status:'NOT_TESTED'});continue}
 let b;
 try{b=await kind.launch({executablePath:path,headless:true,args:name==='Chromium'?['--no-sandbox']:[]})}
 catch(e){runs.push({name,status:'BLOCKED',error:String(e)});continue}
 let passes=0,errors=[];
 for(const width of [390,1280]){
 const p=await b.newPage({viewport:{width,height:950}});const issues=[];p.on('pageerror',e=>issues.push(String(e)));
 try{
 await p.goto(pathToFileURL(dir+'/West-Tower-DG-DT.html').href);
 const within=()=>p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1);
 assert(await within());passes++;
 assert.equal(await p.locator('#variant').inputValue(),'old');passes++;
 const pixels=()=>p.locator('#cad').evaluate(q=>q.toDataURL());
 const before=await pixels();
 await p.locator('#right').click();assert.notEqual(before,await pixels());passes++;
 await p.locator('#reset').click();assert.equal(before,await pixels());passes++;
 await p.locator('#layer').selectOption('inside');
 assert.notEqual(before,await pixels());passes++;
 await p.locator('#member').selectOption('Girder_C');
 assert.match(await p.locator('#result').innerText(),/選択：Girder_C/);passes++;
 await p.locator('#next-hit').click();assert.doesNotMatch(await p.locator('#result').innerText(),/この観測点ではなし/);passes++;
 await p.locator('#play').click();assert.equal(await p.locator('#play').getAttribute('aria-pressed'),'true');await p.locator('#play').click();assert.equal(await p.locator('#play').getAttribute('aria-pressed'),'false');passes++;
 await p.locator('#pose').focus();await p.keyboard.press('End');
 assert.match(await p.locator('#result').innerText(),/干渉：/);passes++;
 for(const v of await p.locator('#variant option').evaluateAll(l=>l.map(o=>o.value).filter(v=>v!=='old'))){
 await p.locator('#variant').selectOption(v);assert(await within());assert(await p.locator('#member option').count()>1);
 const shot=await pixels();await p.locator('#right').click();assert.notEqual(shot,await pixels());passes++;
 }
 assert.equal(issues.length,0,issues.join(' '));passes++;
 await p.locator('#variant').selectOption((await p.locator('#variant option[value=D5]').count())?'D5':'old');
 await p.locator('#layer').selectOption('inside');
 await p.screenshot({path:`${dir}/${name.replaceAll(' ','-')}-${width}.png`});
 const q=await b.newPage({viewport:{width,height:950},javaScriptEnabled:false});
 await q.goto(pathToFileURL(dir+'/West-Tower-DG-DT-Static.html').href);
 assert.match(await q.locator('main').innerText(),/82・100・138/);
 assert.deepEqual((await q.locator('.cards').first().locator('h3').allTextContents()).map(s=>s.split(' ')[0]),['D1','D2','D3','D4','D5','D5R']);passes++;
 await q.close();
 }catch(e){errors.push({width,error:e.stack,issues})}finally{await p.close()}
 }
 runs.push({name,version:b.version(),passes,status:errors.length?'FAIL':'PASS',errors});await b.close()
 }
 fs.writeFileSync(dir+'/Browser-Tests.json',JSON.stringify(runs,null,2));console.log(JSON.stringify(runs));if(runs.some(r=>r.status==='FAIL'))process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1})
