const {chromium,webkit}=require(process.env.PLAYWRIGHT_PATH||'playwright');
const path=require('node:path');const assert=require('node:assert/strict');
(async()=>{
const folder=path.resolve(process.argv[2]), results=[];
for(const [name,kind,exe] of [['Chromium',chromium,process.env.CHROMIUM],['WPE-WebKit',webkit,process.env.WEBKIT]]){
 if(!exe) continue;
 const browser=await kind.launch({executablePath:exe,headless:true,args:name==='Chromium'?['--no-sandbox']:[]});
 try{
 for(const width of [1280,390]){
  const page=await browser.newPage({viewport:{width,height:850}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto('file://'+folder+'/index.html'); await page.locator('img').evaluate(img=>img.decode());
  await page.locator('#pick').selectOption('D15.svg'); await page.locator('img').evaluate(img=>img.decode());
  assert.match(await page.locator('#caption').textContent(),/隠れ線/);
  assert.equal(await page.locator('#direct').getAttribute('href'),'D15.svg');
  await page.locator('#q').fill('Beam_N');await page.getByRole('button',{name:'Beam_N',exact:true}).click();
  assert.match(await page.locator('#part').textContent(),/Beam_N.*用途.*包絡.*体積/);
  await page.locator('#zoom').evaluate(n=>{n.value=180;n.dispatchEvent(new Event('input'));});
  assert.match(await page.locator('#zoomVal').textContent(),/180/);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),true);
  assert.equal(await page.locator('a[href="drawings-A3.pdf"]').count(),1);
  assert.deepEqual(errors,[]);
  await page.screenshot({path:folder+'/screen-'+name+'-'+width+'.png',fullPage:false});
  results.push({name,width,check:'file launch/image decode/sheet selection/CAD ID cross-reference/zoom/no page overflow/PDF anchor/no JS error',status:'PASS'});
  await page.close();
 }
 }finally{await browser.close();}
}
console.log(JSON.stringify(results,null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
