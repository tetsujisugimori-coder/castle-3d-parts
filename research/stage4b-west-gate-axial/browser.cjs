const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const pw=require(process.env.PW_MODULE||'playwright');const root=process.argv[2];const html=new URL(process.env.TEST_URL||pathToFileURL(path.resolve(root,'West-Gate-Bearing-3D.html')));
(async()=>{for(const engine of ['chromium','webkit']){let browser;
try{browser=await pw[engine].launch(engine==='chromium'?{executablePath:process.env.CHROME||'/usr/bin/chromium',args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}:{executablePath:process.env.WPE});}
catch(e){console.log(engine,'NOT_TESTED',e.message);continue;}
for (const width of [1280,390]){
const p=await browser.newPage({viewport:{width,height:850},offline:!process.env.TEST_URL});const errors=[],external=[];p.on('pageerror',e=>errors.push(e.message));p.on('request',q=>{if(/^https?:/.test(q.url())&&q.url()!==html.href)external.push(q.url())});
await p.goto(html.href);await p.waitForSelector('body[data-ready=yes]',{timeout:5000});const counts=[];
for(const span of ['4200','4600'])for(const method of ['A','B','C']){await p.selectOption('#span',span);await p.selectOption('#option',method);counts.push(await p.locator('#count').textContent());}
assert.deepEqual(counts,['33 点','33 点','35 点','33 点','33 点','35 点']);await p.selectOption('#span','4200');await p.locator('#angle').evaluate(e=>{e.value=48;e.dispatchEvent(new Event('input'));});assert.equal(await p.locator('#degrees').textContent(),'48°');await p.locator('[data-view=back]').click();await p.locator('[data-view=iso]').click();await p.screenshot({path:path.join(root,engine+'-'+width+'-whole.png'),fullPage:true});await p.locator('[data-view=detail]').click();
await p.locator('#angle').evaluate(e=>{e.value=0;e.dispatchEvent(new Event('input'));});await p.screenshot({path:path.join(root,engine+'-'+width+'-detail.png'),fullPage:true});await p.check('#service');await p.screenshot({path:path.join(root,engine+'-'+width+'-service.png'),fullPage:true});
assert.deepEqual(errors,[]);assert.deepEqual(external,[]);console.log(engine,width,'PASS',counts.join(','));await p.close();}
await browser.close();}})().catch(e=>{console.error(e);process.exit(1);})
