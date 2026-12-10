import json,os,sys,pathlib
from playwright.sync_api import sync_playwright,expect
path=pathlib.Path(sys.argv[1]).resolve(); out=pathlib.Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
cases=[]
with sync_playwright() as p:
 for engine,bin in [('chromium',os.environ.get('ATLAS_CHROMIUM')),('webkit',os.environ.get('ATLAS_WEBKIT'))]:
  if not bin:continue
  with getattr(p,engine).launch(executable_path=bin,args=['--no-sandbox'] if engine=='chromium' else []) as b:
   for w in [1280,390]:
    page=b.new_page(viewport=dict(width=w,height=900)); errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(path.as_uri()); opts=page.locator('#model option').all_text_contents()
    assert len(opts)>=4
    for ix,op in enumerate(opts):
     page.locator('#model').select_option(op);expect(page.locator('#panelid')).to_contain_text(op)
     page.get_by_role('button',name='正面',exact=True).click()
     page.get_by_role('button',name='上面',exact=True).click()
     page.get_by_role('button',name='部材を離して見る').click()
     assert page.locator('canvas').evaluate('a=>a.width > 0 && a.height >0')
     assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
     page.get_by_role('button',name='全景',exact=True).click()
     if engine=='chromium' and (ix==0 or '木橋A' in op):page.screenshot(path=str(out/f'{engine}-{w}-{ix}.png'))
    assert not errs,errs
    cases.append(dict(engine=engine,version=b.version,width=w,options=len(opts),pass_=True))
    page.close()
(out/'browser.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));print(cases)
