import {createGlbAssembler} from '../../assembly/stage4a/glb-scene.mjs';
import {catalogSha256,saveAssembly} from '../../assembly/stage4a/contract.mjs';
import {parseUniqueJson} from '../../assembly/stage4a/json-data.mjs';
import {createWorkshopController,nextPlacement,translationFromFields,portOptions,MAX_IMPORT_BYTES} from '../../assembly/stage4a/workshop-ui.mjs';

const $=id=>document.getElementById(id);
const host=$('viewport'),status=$('status'),root=new URL('../../',import.meta.url);
const msg=(state,text)=>{status.dataset.state=state;status.textContent=text};
const gatePage=document.body.dataset.model==='west-gate-left';
const wave4=document.body.dataset.model==='wooden-defence-wave4';
const wave5=document.body.dataset.model==='wooden-defence-wave5';
const lockStates=['unlocked','partial','locked','open'];
const wave3=document.body.dataset.model==='west-gate-wave3';
const wave2=wave3||document.body.dataset.model==='west-gate-wave2';
const wave7=document.body.dataset.model==='west-gate-wave7';
const wave8=document.body.dataset.model==='west-gate-wave8';
const wave17=document.body.dataset.model==='timber-ladder-wave17';
const wave16=document.body.dataset.model==='timber-wall-wave16';
const wave15=document.body.dataset.model==='timber-cover-wave15';
const wave14=document.body.dataset.model==='timber-rafter-wave14';
const wave13=document.body.dataset.model==='timber-roof-wave13';
const wave12=document.body.dataset.model==='timber-upper-wave12';
const wave11=document.body.dataset.model==='timber-edge-wave11';
const wave10=document.body.dataset.model==='timber-restraint-wave10';
const wave9=document.body.dataset.model==='timber-underfloor-wave9';
const regular=!(gatePage||wave2||wave4||wave5||wave7||wave8||wave9||wave10||wave11||wave12||wave13||wave14||wave15||wave16||wave17);
const viewing=!regular&&document.body.dataset.view==='exhibit';
const modelRoot=wave17?'assembly/stage4b-wave17/':wave16?'assembly/stage4b-wave16/':wave15?'assembly/stage4b-wave15/':wave14?'assembly/stage4b-wave14/':wave13?'assembly/stage4b-wave13/':wave12?'assembly/stage4b-wave12/':wave11?'assembly/stage4b-wave11/':wave10?'assembly/stage4b-wave10/':wave9?'assembly/stage4b-wave9/':wave8?'assembly/stage4b-wave8/':wave7?'assembly/stage4b-wave7/':wave5?'assembly/stage4b-wave5/':wave4?'assembly/stage4b-wave4/':wave3?'assembly/stage4b-wave3/':wave2?'assembly/stage4b-wave2/':gatePage?'assembly/stage4b/':'assembly/stage4a/';
const label=d=>d.label??(d.id==='PAL-U01'?'木柵 U01（B0）':'簡易木戸（固定B0）');
const opt=(text,value)=>new Option(text,value);
const endLabel=e=>e.instance_id+' / '+e.port;
async function fetchText(path){const r=await fetch(new URL(path,root));if(!r.ok)throw Error('HTTP '+r.status+' '+path);return r.text()}
let lost=false;
try{
  const [THREE,{GLTFLoader},{OrbitControls},catalogText,sourceExample]=await Promise.all([
    import('three'),import('three/addons/loaders/GLTFLoader.js'),import('three/addons/controls/OrbitControls.js'),
    fetchText(modelRoot+'catalog.json'),fetchText(modelRoot+(wave15||wave16||wave17?'exhibit.json':'example.json'))
  ]);
  let catalog=parseUniqueJson(catalogText),exampleText=sourceExample,normalCatalog=null;
  let gate4200Catalog=wave7?catalog:null;
  if(regular){
    const [{createNormalWorkshopCatalog},timberCatalogText,gateCatalogText,sitingCatalogText,underfloorCatalogText,restraintCatalogText,edgeCatalogText,upperCatalogText,roofCatalogText,rafterCatalogText,coverCatalogText,wallCatalogText,ladderCatalogText]=await Promise.all([
      import('../../assembly/stage4a/normal-catalog.mjs'),fetchText('assembly/stage4b-wave6/catalog.json'),fetchText('assembly/stage4b-wave7/catalog.json'),fetchText('assembly/stage4b-wave8/catalog.json'),fetchText('assembly/stage4b-wave9/catalog.json'),fetchText('assembly/stage4b-wave10/catalog.json'),fetchText('assembly/stage4b-wave11/catalog.json'),fetchText('assembly/stage4b-wave12/catalog.json'),fetchText('assembly/stage4b-wave13/catalog.json'),fetchText('assembly/stage4b-wave14/catalog.json'),fetchText('assembly/stage4b-wave15/workshop-catalog.json'),fetchText('assembly/stage4b-wave16/workshop-catalog.json'),fetchText('assembly/stage4b-wave17/workshop-catalog.json')
    ]);
    gate4200Catalog=parseUniqueJson(gateCatalogText);
    normalCatalog=await createNormalWorkshopCatalog(catalog,parseUniqueJson(timberCatalogText),gate4200Catalog,parseUniqueJson(sitingCatalogText),parseUniqueJson(underfloorCatalogText),parseUniqueJson(restraintCatalogText),parseUniqueJson(edgeCatalogText),parseUniqueJson(upperCatalogText),parseUniqueJson(roofCatalogText),parseUniqueJson(rafterCatalogText),parseUniqueJson(coverCatalogText),parseUniqueJson(wallCatalogText),parseUniqueJson(ladderCatalogText));
    catalog=normalCatalog.catalog;
    exampleText=await normalCatalog.rebind(sourceExample);
  }
  if(gatePage){
    const {validateFixedLeaf}=await import('../../assembly/stage4b/fixed-leaf.mjs');
    await validateFixedLeaf(catalog,exampleText);
  }
  let initialText=exampleText,wave2Preset=null,initialPreset='closed';
  let lockActions=null,lockLayout=null,observedGate=null,isolatedObservation=null,wave4Catalog=null,wave4Digest=null;
  if(wave5){
    const [actions,layoutText,priorText]=await Promise.all([
      import('../../assembly/stage4b-wave5/poses.mjs'),fetchText(modelRoot+'layout.json'),
      fetchText('assembly/stage4b-wave4/catalog.json')
    ]);
    lockActions=actions;lockLayout=parseUniqueJson(layoutText);
    wave4Catalog=parseUniqueJson(priorText);wave4Digest=await catalogSha256(wave4Catalog);
    if(await actions.poseDocument(catalog,lockLayout,'unlocked')!==exampleText)throw Error('閉鎖解除の固定配置と不一致');
    const linked=new URLSearchParams(location.search).get('pose');
    if(lockStates.includes(linked)){
      initialText=await actions.poseDocument(catalog,lockLayout,linked);
    }
    observedGate=parseUniqueJson(initialText);
  }
  if(wave2){
    const [{poseDocument,poses},designText,leftText]=await Promise.all([
      wave3?import('../../assembly/stage4b-wave3/poses.mjs'):import('../../assembly/stage4b-wave2/poses.mjs'),
      fetchText(modelRoot+'design.json'),fetchText('assembly/stage4b/example.json')
    ]);
    const design=parseUniqueJson(designText),left=parseUniqueJson(leftText);
    const predecessors=wave3?{left,d1:parseUniqueJson(await fetchText('assembly/stage4b-wave2/design.json'))}:left;
    wave2Preset=key=>poseDocument(catalog,design,predecessors,key);
    if(await wave2Preset('closed')!==exampleText)throw Error('固定基準姿勢の不一致');
    const linked=new URLSearchParams(location.search).get('pose');
    if(Object.hasOwn(poses,linked)){
      initialText=await wave2Preset(linked);
      initialPreset=linked;
    }
  }
  if(wave4){
    const [{poseDocument,presets},layoutText]=await Promise.all([
      import('../../assembly/stage4b-wave4/poses.mjs'),fetchText(modelRoot+'layout.json')
    ]);
    const layout=parseUniqueJson(layoutText);
    wave2Preset=key=>poseDocument(catalog,layout,key);
    if(await wave2Preset('closed')!==exampleText)throw Error('固定基準姿勢の不一致');
    const linked=new URLSearchParams(location.search).get('pose');
    if(presets.includes(linked)&&!['fence','gate'].includes(linked)){
      initialText=await wave2Preset(linked);initialPreset=linked;
    }
  }
  let gate4200Document=null;
  if(regular||wave7){
    const {poseDocument,poses}=await import('../../assembly/stage4b-wave7/poses.mjs');
    const fixed=key=>poseDocument(gate4200Catalog,key);
    const gateExample=wave7?sourceExample:await fetchText('assembly/stage4b-wave7/example.json');
    if(await fixed('closed')!==gateExample)throw Error('4,200 mmの固定基準姿勢と不一致');
    gate4200Document=async key=>{
      if(!Object.hasOwn(poses,key))throw Error('不明な比較姿勢');
      const text=await fixed(key);
      return normalCatalog?normalCatalog.rebind(text):text;
    };
  }
  let siting=null,supportDesign=null;
  if(regular||wave8){
    const [module,designText]=await Promise.all([
      import('../../assembly/stage4b-wave8/siting.mjs'),fetchText('assembly/stage4b-wave3/design.json'),
    ]);
    siting=module;supportDesign=parseUniqueJson(designText);
  }
  const renderer=new THREE.WebGLRenderer({antialias:true,powerPreference:'low-power'});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
  host.append(renderer.domElement);
  const scene=new THREE.Scene();scene.background=new THREE.Color('#c7cdbb');
  const camera=new THREE.PerspectiveCamera(40,1,.05,200);camera.position.set(9,6,15);
  const orbit=new OrbitControls(camera,renderer.domElement);
  orbit.enableDamping=false;orbit.minDistance=.5;orbit.maxDistance=100;orbit.target.set(0,1,0);
  scene.add(new THREE.HemisphereLight(0xffffff,0x554c3b,2.4));
  const light=new THREE.DirectionalLight(0xffeed0,3);light.position.set(-4,8,5);scene.add(light);
  const grid=new THREE.GridHelper(24,24,0x9aa99a,0xaeb9a9);grid.position.y=-.015;scene.add(grid);
  const markerGeometry=new THREE.SphereGeometry(.045,12,8),markerMaterial=new THREE.MeshBasicMaterial({color:0x17834b});
  const assembler=createGlbAssembler({THREE,GLTFLoader,catalog,root});
  let view=null,selected='',busy=false,selectionBox=null,syncWall=null,syncLadder=null,resetLadder=null;
  const render=()=>{if(!lost)renderer.render(scene,camera)};
  const size=()=>{
    if(lost||!host.clientWidth||!host.clientHeight)return;
    renderer.setSize(host.clientWidth,host.clientHeight,false);
    camera.aspect=host.clientWidth/host.clientHeight;camera.updateProjectionMatrix();render();
  };
  function fit(target=view, direction=null, comparisonFrame=false){
    if(!target||lost)return;
    const b=new THREE.Box3().setFromObject(target.group,true);
    const centre=comparisonFrame?new THREE.Vector3(0,1.45,-.2):b.getCenter(new THREE.Vector3());
    const radius=comparisonFrame?3.7:Math.max(.2,b.getBoundingSphere(new THREE.Sphere()).radius);
    const halfY=THREE.MathUtils.degToRad(camera.fov)/2;
    const halfX=Math.atan(Math.tan(halfY)*camera.aspect);
    const dist=1.2*radius/Math.sin(Math.min(halfX,halfY));
    orbit.maxDistance=Math.max(100,dist*2);camera.far=Math.max(200,dist*4);camera.updateProjectionMatrix();
    orbit.target.copy(centre);camera.position.copy(centre).add((direction??new THREE.Vector3(wave2 ? .34 : gatePage ? .08 : .30,wave2 ? .58 : gatePage ? .22 : .36,gatePage ? -1 : 1)).normalize().multiplyScalar(dist));
    orbit.update();render();
  }
  function clearBox(){
    if(selectionBox){scene.remove(selectionBox);selectionBox.geometry.dispose();selectionBox.material.dispose();selectionBox=null}
  }
  function showSelection(){
    clearBox();
    const g=view?.instances.get(selected);
    if(g&&!viewing){selectionBox=new THREE.BoxHelper(g,0x1465a3);scene.add(selectionBox)}
    render();
  }
  function publish(candidate,next){
    const old=view;
    const oldCamera=camera.position.clone(),oldTarget=orbit.target.clone(),oldFar=camera.far,oldMax=orbit.maxDistance;
    const markers=new THREE.Group();
    for(const row of candidate.connectionRows){
      const marker=new THREE.Mesh(markerGeometry,markerMaterial);marker.position.fromArray(row.point);markers.add(marker);
    }
    candidate.group.add(markers);
    candidate.markers=markers;
    if(old)scene.remove(old.group);
    clearBox();scene.add(candidate.group);
    try{
      if(!old||viewing)fit(candidate);else render();
      if(lost||renderer.getContext().isContextLost())throw Error('WebGL context lost');
      view=candidate;
      if(resetLadder)resetLadder();
      if(wave16)for(const key of ['hide-roof','hide-walls','explode'])$('wall-'+key).setAttribute('aria-pressed','false');
      if(wave15)for(const key of ['isolate','hide','frame','explode'])$('cover-'+key).setAttribute('aria-pressed','false');
      if(wave8)$('siting-explode').setAttribute('aria-pressed','false');
      if(wave13||wave14)$('roof-only').setAttribute('aria-pressed','false');
      if(wave12)$('upper-only').setAttribute('aria-pressed','false');
      if(wave11||wave12)$('upper-reference').setAttribute('aria-pressed','false');
      if(wave9||wave10||wave11||wave12||wave13||wave14)for(const name of ['underfloor-hide','underfloor-explode'])$(name).setAttribute('aria-pressed','false');
    }catch(e){
      scene.remove(candidate.group);
      if(old)scene.add(old.group);
      camera.position.copy(oldCamera);orbit.target.copy(oldTarget);camera.far=oldFar;orbit.maxDistance=oldMax;camera.updateProjectionMatrix();
      view=old;
      if(!lost){try{orbit.update();showSelection()}catch{}}
      throw e;
    }
  }
  const controller=createWorkshopController({catalog,prepare:a=>assembler.prepare(a),publish});
  function setOptions(el,options,preferred){
    const keep=preferred??el.value;
    el.replaceChildren(...options);
    if([...el.options].some(o=>o.value===keep))el.value=keep;
  }
  // Before acting, classify the loaded instance, not the last button pressed.
  // This remains correct after v2 restoration or after moving/adding other parts.
  const simpleGate='GATE-SIMPLE-01';
  const lockState=i=>{const key=i?lockActions.gatePreset(i.definition_id):null;return lockStates.includes(key)?key:null};
  const lockTarget=a=>{
    if(!a)return null;
    const isGate=i=>lockState(i)!==null||i.definition_id===simpleGate;
    return a.instances.find(i=>i.id===selected&&isGate(i))??a.instances.find(i=>i.id==='G01'&&isGate(i))??null;
  };
  function syncLock(a,ready){
    const target=lockTarget(viewing?observedGate:a),pose=lockState(target);
    const displayed=isolatedObservation??pose;
    for(const b of document.querySelectorAll('button[data-lock-pose]')){
      const state=b.dataset.lockPose;
      b.disabled=!ready||(lockStates.includes(state)&&!pose);
      b.setAttribute('aria-pressed',String(state===displayed));
    }
    const install=$('wave5-install'),remove=$('wave5-remove');
    if(install)install.disabled=!ready||target?.definition_id!==simpleGate;
    if(remove)remove.disabled=!ready||!pose;
    const name=document.querySelector('button[data-lock-pose][aria-pressed="true"]')?.textContent;
    $('wave5-state').textContent=name??(target?.definition_id===simpleGate?'簡易木戸（閂未装着）':'閂付き木戸なし');
    $('wave5-lock-state').textContent=pose?document.querySelector('button[data-lock-pose="'+pose+'"]').textContent:target?.definition_id===simpleGate?'閂なし':'対象なし';
    $('wave5-target').textContent=target?.id??'—';
    const transfer=$('open-wave5-workshop');
    if(transfer)transfer.href='../workshop/'+(pose?'?pose='+pose:'');
  }
  function syncEnabled(){
    const a=controller.snapshot(),ready=Boolean(a)&&!busy&&!lost;
    for(const el of document.querySelectorAll('[data-edit]'))el.disabled=!ready;
    for(const el of document.querySelectorAll('[data-selected]'))el.disabled=!ready||!selected;
    for(const el of document.querySelectorAll('button[data-view], button[data-preset]'))el.disabled=!view||lost||busy;
    for(const el of document.querySelectorAll('[data-connect]'))el.disabled=!ready||!$('port-a').value||!$('port-b').value;
    $('disconnect').disabled=!ready||!$('connection').value;
    if(wave5)syncLock(a,ready);
    if(syncWall)syncWall(ready);
    if(syncLadder)syncLadder(ready);
    if(siting){
      const exchange=a?.instances.some(i=>i.id===$('siting-side').value+'-foot');
      $('siting-exchange').disabled=!ready||!exchange;
    }
  }
  function fillSelection(a){
    const i=a.instances.find(i=>i.id===selected);
    $('selection').textContent=i?i.id+' / '+label(catalog.definitions.find(d=>d.id===i.definition_id)):'未選択';
    ['x','y','z'].forEach((key,k)=>$(key).value=i?String(i.translation_m[k]):'');
    $('yaw').textContent='回転角：'+(i?i.yaw_quarters*90+'°':'—');
    showSelection();
  }
  function refresh(preferred){
    const a=controller.snapshot();if(!a){syncEnabled();return}
    selected=a.instances.some(i=>i.id===preferred)?preferred:
      a.instances.some(i=>i.id===selected)?selected:a.instances[0].id;
    setOptions($('instance'),a.instances.map(i=>opt(i.id+' · '+label(catalog.definitions.find(d=>d.id===i.definition_id)),i.id)),selected);
    const free=portOptions(catalog,a).filter(p=>!p.occupied);
    for(const id of ['port-a','port-b'])setOptions($(id),[opt('選択してください',''),...free.map(p=>opt(endLabel(p.endpoint),p.key))]);
    setOptions($('connection'),[opt('選択してください',''),...a.connections.map(c=>opt(endLabel(c.a)+' ↔ '+endLabel(c.b),JSON.stringify(c)))]);
    $('summary').textContent='配置数：'+a.instances.length+' / メッシュ数：'+view.rows.length+' / 接続数：'+a.connections.length+'（接続点一致のみ）';
    fillSelection(a);syncEnabled();
  }
  async function run(action,success,preferred){
    if(busy||lost)return;
    busy=true;syncEnabled();msg('loading','処理中…');
    let applied=false;
    try{
      await action();applied=true;
      if(lost)return;
      refresh(typeof preferred==='function'?preferred():preferred);
      msg('ready',success);
    }catch(e){
      if(!lost){
        if(applied){controller.stop();lost=true;msg('error','操作完了後の画面更新に失敗しました。ページを再読み込みしてください：'+e.message);}
        else msg('error','操作を拒否しました：'+e.message+(controller.snapshot()?'（最後の有効配置を保持）':''));
      }
    }finally{busy=false;syncEnabled()}
  }
  const edit=(command,success,preferred)=>run(()=>controller.edit(command()),success,preferred);
  const current=()=>controller.snapshot().instances.find(i=>i.id===selected);
  const pair=()=>({a:JSON.parse($('port-a').value),b:JSON.parse($('port-b').value)});
  const addable=new Set(['PAL-U01',simpleGate,'GATE-LOCK-01-UNLOCKED']);
  setOptions($('definition'),catalog.definitions.filter(d=>!wave5||addable.has(d.id)).map(d=>opt(label(d),d.id)));
  function select(id){
    if(busy||lost)return;
    selected=id;$('instance').value=id;
    try{fillSelection(controller.snapshot());syncEnabled()}
    catch(e){controller.stop();lost=true;syncEnabled();msg('error','選択表示に失敗しました。ページを再読み込みしてください：'+e.message)}
  }
  $('instance').onchange=()=>select($('instance').value);
  for(const id of ['port-a','port-b','connection'])$(id).onchange=syncEnabled;
  $('add').onclick=()=>{
    let id='';
    return edit(()=>{const definition=$('definition').value;if(wave5&&!addable.has(definition))throw Error('追加できるのは固定初期部品のみです');const op=nextPlacement(controller.snapshot(),definition);id=op.id;return op},'部品を追加しました。',()=>id);
  };
  $('move').onclick=()=>edit(()=>({kind:'move',id:selected,translation_m:translationFromFields(['x','y','z'].map(k=>$(k).value))}),'座標を更新しました。');
  for(const [id,step] of [['left',3],['right',1]])$(id).onclick=()=>edit(()=>({kind:'rotate',id:selected,yaw_quarters:(current().yaw_quarters+step)%4}),'回転しました。');
  $('remove').onclick=()=>edit(()=>({kind:'remove',id:selected}),'部品を削除しました。');
  $('connect').onclick=()=>edit(()=>({kind:'connect',...pair()}),'接続点を照合し、接続しました。');
  $('align').onclick=()=>edit(()=>({kind:'align-connect',...pair()}),'移動側を位置合わせし、接続しました。');
  $('disconnect').onclick=()=>edit(()=>({kind:'disconnect',...JSON.parse($('connection').value)}),'接続を解除しました。');
  $('save').onclick=()=>run(async()=>{$('json').value=await controller.save()},'保存用JSONを作成しました。');
  $('download').onclick=()=>run(async()=>{
    const text=await controller.save();$('json').value=text;
    const url=URL.createObjectURL(new Blob([text],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='castle-assembly-v2.json';document.body.append(a);
    a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
  },'保存用JSONを作成し、ダウンロードを要求しました。');
  async function loadSaved(text){
    if(normalCatalog)text=await normalCatalog.rebind(text);
    if(wave5&&text.length<=MAX_IMPORT_BYTES){
      const saved=parseUniqueJson(text);
      // Rebinding is allowed only for the known previous catalog, never a
      // fallback for corrupted current saves or unsupported foreign files.
      if(saved?.catalog_commit===wave4Catalog.baseline_commit&&saved.catalog_sha256===wave4Digest){
        text=await lockActions.importWave4(catalog,wave4Catalog,text);
      }
    }
    if(wave5)await lockActions.assertWorkshopDocument(catalog,text);
    return controller.load(text);
  }
  $('load').onclick=()=>run(()=>loadSaved($('json').value),'JSONを読み込みました。');
  $('load-file').onclick=()=>run(async()=>{
    const file=$('file').files[0];if(!file)throw Error('ファイルを選択してください。');
    if(file.size>MAX_IMPORT_BYTES)throw Error('ファイルが大きすぎます。');
    await loadSaved(await file.text());
  },'ファイルを読み込みました。');
  $('example').onclick=()=>run(async()=>{await controller.load(exampleText);if(wave2||wave4)setWave2Preset('closed');if(wave5){observedGate=parseUniqueJson(exampleText);isolatedObservation=null}},gatePage?'左門扉の初期配置に戻しました。':'代表配置に戻しました。',gatePage?'B01':'F01');
  $('fit').onclick=()=>fit();$('turn').onclick=()=>{camera.position.sub(orbit.target).applyAxisAngle(new THREE.Vector3(0,1,0),Math.PI/6).add(orbit.target);orbit.update()};
  function zoom(scale){
    const d=camera.position.clone().sub(orbit.target);
    d.setLength(THREE.MathUtils.clamp(d.length()*scale,orbit.minDistance,orbit.maxDistance));
    camera.position.copy(orbit.target).add(d);orbit.update();
  }
  $('zoom').onclick=()=>zoom(.8);$('zoom-out').onclick=()=>zoom(1.25);
  orbit.addEventListener('change',render);
  new ResizeObserver(size).observe(host);size();
  let pointer=null;
  const ray=new THREE.Raycaster();
  renderer.domElement.addEventListener('pointerdown',e=>{if(e.isPrimary)pointer={id:e.pointerId,x:e.clientX,y:e.clientY};else pointer=null});
  renderer.domElement.addEventListener('pointercancel',()=>pointer=null);
  renderer.domElement.addEventListener('pointerup',e=>{
    const p=pointer;pointer=null;
    if(!p||p.id!==e.pointerId||busy||lost||!view||Math.hypot(e.clientX-p.x,e.clientY-p.y)>5)return;
    const b=renderer.domElement.getBoundingClientRect();
    if(!b.width||!b.height)return;
    ray.setFromCamera(new THREE.Vector2((e.clientX-b.left)/b.width*2-1,-(e.clientY-b.top)/b.height*2+1),camera);
    const hit=ray.intersectObjects([...view.instances.values()],true)[0]?.object;
    if(hit?.parent?.userData.instance_id){
      select(hit.parent.userData.instance_id);
    }
  });
  renderer.domElement.addEventListener('webglcontextlost',e=>{
    e.preventDefault();lost=true;controller.stop();syncEnabled();msg('error','WebGL接続喪失。ページを再読み込みしてください。');
  });
  if(viewing&&gatePage){
    const a=parseUniqueJson(exampleText);
    const choices={assembly:null,board:'YAM-WEST-LEFT-BOARD',rail:'YAM-WEST-LEFT-RAIL'};
    for(const button of document.querySelectorAll('button[data-preset]')){
      button.onclick=()=>run(async()=>{
        const key=button.dataset.preset;
        if(!Object.hasOwn(choices,key))throw new Error('不明な展示');
        const entry=catalog.definitions.find(d=>d.id===choices[key]);
        await controller.load(entry?await saveAssembly(catalog,{...a,instances:[{
          id:'P01',definition_id:entry.id,revision:entry.revision,pose:entry.pose,translation_m:[0,0,0],yaw_quarters:0,
        }],connections:[]}):exampleText);
        for(const b of document.querySelectorAll('button[data-preset]'))b.setAttribute('aria-pressed',String(b===button));
      },button.textContent+'を表示しました。');
    }
  }
  function setWave2Preset(key){
    for(const b of document.querySelectorAll('button[data-preset]'))b.setAttribute('aria-pressed',String(b.dataset.preset===key));
    const link=$('open-wave2-workshop');
    if(link)link.href='../workshop/'+((wave4?['closed','half','open','extension']:['closed','left','right','both']).includes(key)?'?pose='+key:'');
    $('wave2-state').textContent=key?document.querySelector('button[data-preset="'+key+'"]').textContent:'編集・読込済みの配置';
  }
  if(wave2||wave4){
    for(const button of document.querySelectorAll('button[data-preset]')){
      button.onclick=()=>run(async()=>{
        await controller.load(await wave2Preset(button.dataset.preset));
        setWave2Preset(button.dataset.preset);
        if(!viewing)fit();
      },button.textContent+'を表示しました。');
    }
    for(const id of ['add','move','left','right','remove','connect','align','disconnect','load','load-file']){
      const original=$(id).onclick;
      $(id).onclick=async()=>{await original();if(status.dataset.state==='ready')setWave2Preset(null)};
    }
    setWave2Preset(initialPreset);
  }
  if(regular||wave7){
    const comparison=$('west-gate-compare');
    comparison.hidden=false;
    const choose=$('west-gate-pose');
    const load=$('west-gate-load');
    const comparisonStatus=$('west-gate-selection');
    let fixedPose=wave7?'closed':null;
    comparisonStatus.textContent=wave7?'4,200 mm・閉鎖':'比較模型は未選択';
    load.onclick=()=>run(async()=>{
      await controller.load(await gate4200Document(choose.value));
      fixedPose=choose.value;
      comparisonStatus.textContent=choose.selectedOptions[0].textContent;
      fit();
    },'比較模型を読み込みました。');
    const directions={front:[0,0,1],side:[1,0,0],top:[0,1,0.000001],oblique:[.34,.58,1]};
    for(const button of comparison.querySelectorAll('[data-gate-camera]')){
      button.onclick=()=>fit(view,new THREE.Vector3(...directions[button.dataset.gateCamera]),Boolean(fixedPose&&!['board','rail','lintel'].includes(fixedPose)));
    }
    for(const id of ['add','move','left','right','remove','connect','align','disconnect','load','load-file','example']){
      const original=$(id).onclick;
      $(id).onclick=async()=>{await original();if(status.dataset.state==='ready'){fixedPose=null;comparisonStatus.textContent='編集・読込済みの配置';}};
    }
  }
  if(siting){
    $('west-gate-siting').hidden=false;
    $('siting-load').onclick=()=>run(async()=>{
      const options={
        span:Number($('siting-span').value),situation:$('siting-condition').value,
        pose:$('siting-pose').value,lift:Number($('siting-lift').value),
      };
      await controller.load(await siting.sitingDocument(catalog,supportDesign,options));
      fit();
    },'設置比較を読み込みました。');
    $('siting-side').onchange=syncEnabled;
    $('siting-exchange').onclick=()=>run(async()=>{
      const side=$('siting-side').value;
      const next=siting.replaceSupport(catalog,controller.snapshot(),side,Number($('siting-height').value));
      await controller.load(await saveAssembly(catalog,next));
    },'柱脚と基礎の接続を照合して交換しました。',()=>$('siting-side').value+'-foot');
    if(wave8){
      $('siting-component-load').onclick=()=>run(async()=>{
        await controller.load(await siting.componentDocument(catalog,$('siting-component').value));
      },'部品単体を表示しました。');
      $('siting-explode').onclick=()=>{
        if(!view||busy||lost)return;
        const button=$('siting-explode'),explode=button.getAttribute('aria-pressed')!=='true';
        for(const [id,group] of view.instances){
          const vertical=id==='lintel'?.55:id.endsWith('-base')?-.55:id.endsWith('-foot')?-.28:0;
          const lateral=id.startsWith('L-')?-.36:id.startsWith('R-')?.36:0;
          if(!group.userData.sitingPosition)group.userData.sitingPosition=group.position.clone();
          group.position.copy(group.userData.sitingPosition);
          if(explode){
            group.position.x+=lateral;
            group.position.y+=vertical;
            if(id==='stairs')group.position.z+=.55;
            if(id==='landing')group.position.z-=.55;
          }
        }
        view.markers.visible=!explode;
        button.setAttribute('aria-pressed',String(explode));
        fit();
      };
    }
  }
  if(regular&&$('ladder-add')){
    const ladderRoot='assembly/stage4b-wave17/';
    let selectedPreset, counts;
    $('ladder-add').onclick=()=>run(async()=>{
      const variant=$('ladder-variant').value,layer=$('ladder-layer').value;
      counts??=parseUniqueJson(await fetchText(ladderRoot+'subset-counts.json'));
      if(!Object.hasOwn(counts,variant)||!Object.hasOwn(counts[variant],layer))throw Error('不明な梯子の組立');
      const {loadAssembly}=await import('../../assembly/stage4a/contract.mjs');
      const path=ladderRoot+layer+'-'+variant+'.json';
      const example=await loadAssembly(catalog,await normalCatalog.rebind(await fetchText(path)));
      if(example.connections.length||example.instances.length!==counts[variant][layer])throw Error('梯子配置の契約が不正です');
      const before=controller.snapshot(),used=new Set(before.instances.map(i=>i.id));
      const dx=nextPlacement(before,example.instances[0].definition_id).translation_m[0];
      let n=1;
      const parts=example.instances.map(i=>{
        while(used.has('P'+n))n++;
        return {...i,id:'P'+n++,translation_m:[i.translation_m[0]+dx,i.translation_m[1],i.translation_m[2]]};
      });
      selectedPreset=parts[0].id;
      await controller.load(await saveAssembly(catalog,{...before,instances:[...before.instances,...parts]}));
      fit();
    },'第17便の組立を追加しました。',()=>selectedPreset);
  }
  if(wave17){
    const [layers,paths]=await Promise.all(['layers','path'].map(async key=>parseUniqueJson(await fetchText(modelRoot+key+'.json'))));
    const keys=['section','hide-roof','hide-walls','path','explode'];
    const buttons=Object.fromEntries(keys.map(k=>[k,$('ladder-'+k)]));
    const directions={front:[0,0,1],back:[0,0,-1],left:[-1,0,0],right:[1,0,0],oblique:[.85,.56,1]};
    let facing=directions.oblique,detail=false,overlay=null;
    const pressed=k=>buttons[k].getAttribute('aria-pressed')==='true';
    const meta=()=>layers[controller.snapshot()?.instances[0]?.definition_id];
    const path=()=>paths[meta()?.variant];
    const meshes=()=>[...view.instances.values()].flatMap(g=>g.children);
    const kind=m=>meta()?.nodes[m.name]??'frame';
    const cadPoint=([x,y,z])=>new THREE.Vector3(x/1000,z/1000,-y/1000);
    function disposeOverlay(){
      if(!overlay)return;
      scene.remove(overlay);
      overlay.traverse(o=>{if(o.geometry)o.geometry.dispose();if(o.material)o.material.dispose()});
      overlay=null;
    }
    resetLadder=()=>{
      for(const k of keys)buttons[k].setAttribute('aria-pressed','false');
      disposeOverlay();
      renderer.clippingPlanes=[];
      host.dataset.pathSamples='0';
      host.dataset.section='false';
      host.dataset.exploded='false';
    };
    syncLadder=ready=>{
      const m=ready?meshes():[];
      buttons['hide-roof'].disabled=!m.some(o=>kind(o)==='roof');
      buttons['hide-walls'].disabled=!m.some(o=>kind(o)==='wall');
      const canShowPath=ready&&Object.hasOwn(paths,meta()?.variant??'');
      for(const k of ['section','path'])buttons[k].disabled=!canShowPath;
      buttons.explode.disabled=!canShowPath||!m.some(o=>['ladder','opening'].includes(kind(o)));
      $('ladder-detail').disabled=!canShowPath;
    };
    function publishStats(){
      host.dataset.visibleMeshes=String(meshes().filter(m=>m.visible).length);
      host.dataset.pathSamples=String(overlay?.userData.samples??0);
      const opening=path()?.opening_bbox_mm;
      const proxies=path()?.proxy_results;
      const results=proxies?Object.entries(proxies).map(([k,b])=>({'small':'小型','reference':'基準','clothed-large':'着衣・大型'}[k])+': '+b.map(x=>x?'非交差':'干渉').join('/')).join('・'):'';
      $('ladder-measures').textContent=opening
        ?`床板の切欠き：${Math.round(opening[3]-opening[0])} × ${Math.round(opening[4]-opening[1])} mm（X × Y）。${overlay?' 経路の記録点：'+overlay.userData.samples+'。接近 / 昇降 / 乗り移り（簡易形状、サンプル姿勢）：'+results:''}`
        :meta()?.study?'比較専用模型：採用案の経路は重ねていません。':'単体部品';

      host.dataset.exploded=String(pressed('explode'));
      host.dataset.section=String(pressed('section'));
      host.dataset.cameraPose=JSON.stringify([...camera.position.toArray(),...orbit.target.toArray()]);
      host.dataset.drawCalls=String(renderer.info.render.calls);
      host.dataset.triangles=String(renderer.info.render.triangles);
    }
    function aim(centre,radius,xyz){
      const half=THREE.MathUtils.degToRad(camera.fov)/2;
      const dist=1.14*Math.max(.12,radius)/Math.sin(Math.min(half,Math.atan(Math.tan(half)*camera.aspect)));
      orbit.target.copy(centre);
      camera.position.copy(centre).add(new THREE.Vector3(...xyz).normalize().multiplyScalar(dist));
      orbit.update();
      render();
      publishStats();
    }
    function cameraView(xyz,isDetail=false){
      facing=xyz;detail=isDetail;
      if(!view||lost)return;
      grid.visible=!isDetail;
      if(isDetail&&path()){
        const box=path().opening_bbox_mm;
        const centre=cadPoint(box.slice(0,3)).lerp(cadPoint(box.slice(3)),.5);
        aim(centre,Math.max(.85,.65*cadPoint(box.slice(0,3)).distanceTo(cadPoint(box.slice(3)))),xyz);return;
      }
      if(meta()?.sameCamera||meta()?.variant==='one'){
        // Fixed perspective for the adopted single-bay model and comparison studies.
        aim(new THREE.Vector3(0,3.4,0),4.35,xyz);return;
      }
      const b=new THREE.Box3();view.group.updateMatrixWorld(true);
      for(const m of meshes())if(m.visible)b.union(new THREE.Box3().setFromObject(m,true));
      if(!b.isEmpty()){const s=b.getBoundingSphere(new THREE.Sphere());aim(s.center,s.radius,xyz)}
    }
    function redraw(){
      disposeOverlay();renderer.clippingPlanes=[];
      const route=path();
      if(pressed('section')&&route){
        const x=route.opening_bbox_mm[3]/1000+.012;
        renderer.clippingPlanes=[new THREE.Plane(new THREE.Vector3(-1,0,0),x)];
      }
      if(pressed('path')&&route){
        const points=route.trajectory_mm.map(cadPoint);
        overlay=new THREE.Group();overlay.userData.samples=points.length;
        overlay.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points),new THREE.LineBasicMaterial({color:0x004bb8,depthTest:false})));
        const chosen=points.filter((_,i)=>i===points.length-1||i%Math.max(1,Math.ceil(points.length/5))===0);
        for(const p of chosen){
          const symbol=new THREE.Mesh(new THREE.CapsuleGeometry(.09,.36,5,8),
            new THREE.MeshBasicMaterial({color:0x006ada,transparent:true,opacity:.46,depthWrite:false,depthTest:false}));
          symbol.position.copy(p);symbol.position.y+=.73;overlay.add(symbol);
        }
        scene.add(overlay);
      }
      for(const m of meshes()){
        const type=kind(m);
        m.visible=!(pressed('hide-roof')&&type==='roof')&&!(pressed('hide-walls')&&type==='wall');
        m.userData.ladderOriginal??=m.matrix.clone();m.matrix.copy(m.userData.ladderOriginal);
        if(pressed('explode')&&type==='ladder')m.matrix.elements[12]+=.95;
        if(pressed('explode')&&type==='opening')m.matrix.elements[13]+=.48;
        m.matrixWorldNeedsUpdate=true;
      }
      cameraView(pressed('section')?[1,.24,.26]:facing,detail);
      syncEnabled();
    }
    for(const [key,xyz] of Object.entries(directions))$('ladder-'+key).onclick=()=>cameraView(xyz);
    $('ladder-detail').onclick=()=>cameraView([.55,.54,1],true);
    for(const [key,button] of Object.entries(buttons))button.onclick=()=>{
      if(!view||busy||lost||button.disabled)return;
      const restoredFacing=facing;
      button.setAttribute('aria-pressed',String(!pressed(key)));redraw();
      facing=restoredFacing;
    };
    $('ladder-load').onclick=()=>run(async()=>{
      const d=catalog.definitions.find(d=>d.id===$('ladder-model').value);
      if(!d)throw Error('不明な梯子の模型');
      await controller.load(await saveAssembly(catalog,{...controller.snapshot(),connections:[],instances:[
        {id:'Ladder001',definition_id:d.id,revision:d.revision,pose:null,translation_m:[0,0,0],yaw_quarters:0},
      ]}));
      cameraView(facing);
    },'梯子の模型を表示しました。','Ladder001');
  }
  if(regular&&$('wall-add')){
    const wallRoot='assembly/stage4b-wave16/';
    let selectedPreset, counts;
    $('wall-add').onclick=()=>run(async()=>{
      const variant=$('wall-variant').value,layer=$('wall-layer').value;
      counts??=parseUniqueJson(await fetchText(wallRoot+'subset-counts.json'));
      if(!Object.hasOwn(counts,variant)||!Object.hasOwn(counts[variant],layer))throw Error('不明な壁の組立');
      const {loadAssembly}=await import('../../assembly/stage4a/contract.mjs');
      const path=wallRoot+layer+'-'+variant+'.json';
      const example=await loadAssembly(catalog,await normalCatalog.rebind(await fetchText(path)));
      if(example.connections.length||example.instances.length!==counts[variant][layer])throw Error('壁配置の契約が不正です');
      const before=controller.snapshot(),used=new Set(before.instances.map(i=>i.id));
      const dx=nextPlacement(before,example.instances[0].definition_id).translation_m[0];
      let n=1;
      const parts=example.instances.map(i=>{
        while(used.has('P'+n))n++;
        return {...i,id:'P'+n++,translation_m:[i.translation_m[0]+dx,i.translation_m[1],i.translation_m[2]]};
      });
      selectedPreset=parts[0].id;
      await controller.load(await saveAssembly(catalog,{...before,instances:[...before.instances,...parts]}));
      fit();
    },'第16便の組立を追加しました。',()=>selectedPreset);
  }
  if(wave16){
    const layers=parseUniqueJson(await fetchText(modelRoot+'layers.json'));
    const buttons=Object.fromEntries(['hide-roof','hide-walls','explode'].map(k=>[k,$('wall-'+k)]));
    const directions={front:[0,0,1],back:[0,0,-1],left:[-1,0,0],right:[1,0,0],oblique:[.85,.6,1]};
    let facing=directions.oblique;
    const pressed=k=>buttons[k].getAttribute('aria-pressed')==='true';
    const meta=()=>layers[controller.snapshot()?.instances[0]?.definition_id];
    const meshes=()=>[...view.instances.values()].flatMap(g=>g.children);
    const kind=m=>meta()?.nodes[m.name]??'frame';
    const matches={
      door:m=>kind(m)==='opening'&&m.name.startsWith('WallOpening_S_'),
      window:m=>kind(m)==='opening'&&m.name.startsWith('WallOpening_E_1_'),
      gable:m=>kind(m)==='gable'&&m.name.endsWith('_S'),
    };
    syncWall=ready=>{
      const m=ready?meshes():[];
      buttons['hide-roof'].disabled=!ready||!m.some(o=>kind(o)==='roof');
      buttons['hide-walls'].disabled=!ready||!meta()?.isAssembly||!m.some(o=>!['frame','roof','study'].includes(kind(o)));
      buttons.explode.disabled=buttons['hide-walls'].disabled;
      for(const [button,detail] of [['opening','door'],['window','window'],['gable','gable']])
        $('wall-'+button+'-detail').disabled=!m.some(o=>o.visible&&matches[detail](o));
    };
    function report(){
      host.dataset.visibleMeshes=String(meshes().filter(m=>m.visible).length);
      host.dataset.exploded=String(pressed('explode'));
      host.dataset.cameraPose=JSON.stringify([...camera.position.toArray(),...orbit.target.toArray()]);
      host.dataset.drawCalls=String(renderer.info.render.calls);
      host.dataset.triangles=String(renderer.info.render.triangles);
    }
    function aim(centre,radius,xyz){
      const half=THREE.MathUtils.degToRad(camera.fov)/2;
      const dist=1.18*Math.max(.12,radius)/Math.sin(Math.min(half,Math.atan(Math.tan(half)*camera.aspect)));
      orbit.target.copy(centre);camera.position.copy(centre).add(new THREE.Vector3(...xyz).normalize().multiplyScalar(dist));
      orbit.update();render();report();
    }
    function orient(xyz,detail=null){
      if(!detail)facing=xyz;
      if(!view||lost)return;
      grid.visible=!detail;
      if(!detail&&meta()?.sameCamera&&!Object.keys(buttons).some(pressed)){
        aim(new THREE.Vector3(0,3.45,0),4.26,xyz);return;
      }
      view.group.updateMatrixWorld(true);
      const bounds=new THREE.Box3();
      for(const m of meshes())if(m.visible&&(!detail||matches[detail](m)))bounds.union(new THREE.Box3().setFromObject(m,true));
      if(bounds.isEmpty()){if(!detail){fit(view,new THREE.Vector3(...xyz));report()}return}
      const s=bounds.getBoundingSphere(new THREE.Sphere());
      aim(s.center,s.radius,xyz);
    }
    function redraw(){
      for(const m of meshes()){
        const type=kind(m);
        m.visible=!(pressed('hide-roof')&&type==='roof')&&!(pressed('hide-walls')&&!['frame','roof','study'].includes(type));
        m.userData.wallOriginal??=m.matrix.clone();m.matrix.copy(m.userData.wallOriginal);
        if(pressed('explode')){
          const side=['substrate','finish','opening','gable'].includes(type);
          if(side){
            const b=new THREE.Box3().setFromObject(m,true),c=b.getCenter(new THREE.Vector3());
            const offset=({substrate:.34,finish:.8,opening:.58,gable:.74})[type];
            const zDominant=type==='gable'||Math.abs(c.z)>Math.abs(c.x);
            m.matrix.elements[zDominant?14:12]+=Math.sign(c[zDominant?'z':'x']||1)*offset;
          }
        }
        m.matrixWorldNeedsUpdate=true;
      }
      orient(facing);syncEnabled();
    }
    for(const [key,xyz] of Object.entries(directions))$('wall-'+key).onclick=()=>orient(xyz);
    $('wall-opening-detail').onclick=()=>orient([.28,.13,1],'door');
    $('wall-window-detail').onclick=()=>orient([1,.18,.26],'window');
    $('wall-gable-detail').onclick=()=>orient([.4,.25,1],'gable');
    for(const [key,b] of Object.entries(buttons))b.onclick=()=>{
      if(!view||busy||lost||!meta()?.isAssembly)return;
      b.setAttribute('aria-pressed',String(!pressed(key)));redraw();
    };
    $('wall-load').onclick=()=>run(async()=>{
      const d=catalog.definitions.find(d=>d.id===$('wall-model').value);
      if(!d)throw Error('不明な壁の模型');
      await controller.load(await saveAssembly(catalog,{...controller.snapshot(),connections:[],instances:[
        {id:'Wall001',definition_id:d.id,revision:d.revision,pose:null,translation_m:[0,0,0],yaw_quarters:0},
      ]}));orient(facing);
    },'壁の模型を表示しました。','Wall001');
  }
  if(regular&&$('cover-add')){
    let selectedPreset;
    $('cover-add').onclick=()=>run(async()=>{
      const variant=$('cover-variant').value,layer=$('cover-layer').value;
      if(!['one','two','slope'].includes(variant)||!['example','deck','finish','roof'].includes(layer))throw Error('不明な屋根の組立');
      const {loadAssembly}=await import('../../assembly/stage4a/contract.mjs');
      const path='assembly/stage4b-wave15/'+layer+'-'+variant+'.json';
      const example=await loadAssembly(catalog,await normalCatalog.rebind(await fetchText(path)));
      if(example.connections.length||example.instances.length!==({example:1,deck:2,finish:5,roof:7})[layer])throw Error('屋根配置の契約が不正です');
      const before=controller.snapshot(), used=new Set(before.instances.map(i=>i.id));
      const dx=nextPlacement(before,example.instances[0].definition_id).translation_m[0];
      let n=1;
      const parts=example.instances.map(i=>{
        while(used.has('P'+n))n++;
        return {...i,id:'P'+n++,translation_m:[i.translation_m[0]+dx,i.translation_m[1],i.translation_m[2]]};
      });
      selectedPreset=parts[0].id;
      await controller.load(await saveAssembly(catalog,{...before,instances:[...before.instances,...parts]}));
      fit();
    },'第15便の組立を追加しました。',()=>selectedPreset);
  }
  if(wave15){
    const buttons=Object.fromEntries(['isolate','hide','frame','explode'].map(k=>[k,$('cover-'+k)]));
    const direction={oblique:[.85,.65,1],front:[1,0,0],gable:[0,0,1],top:[.55,1.7,.60]};
    const layers=parseUniqueJson(await fetchText(modelRoot+'layers.json'));
    function reportDisplay(){
      const meshes=[...view.instances.values()].flatMap(group=>group.children);
      host.dataset.visibleMeshes=String(meshes.filter(m=>m.visible).length);
      host.dataset.rigidRows=String(meshes.length);
      host.dataset.exploded=String(pressed('explode'));
      host.dataset.cameraPose=JSON.stringify([...camera.position.toArray(),...orbit.target.toArray()]);
      host.dataset.drawCalls=String(renderer.info.render.calls);
      host.dataset.triangles=String(renderer.info.render.triangles);
    }
    let facing=direction.oblique;
    const pressed=k=>buttons[k].getAttribute('aria-pressed')==='true';
    const active=()=>controller.snapshot()?.instances[0]?.definition_id;
    const layer=(id,name)=>layers[id]?.nodes[name]??'frame';
    function aim(centre,radius,xyz){
      const half=THREE.MathUtils.degToRad(camera.fov)/2;
      const dist=1.2*Math.max(.15,radius)/Math.sin(Math.min(half,Math.atan(Math.tan(half)*camera.aspect)));
      orbit.target.copy(centre);camera.position.copy(centre).add(new THREE.Vector3(...xyz).normalize().multiplyScalar(dist));
      orbit.update();render();reportDisplay();
    }
    function orient(xyz){
      facing=xyz;
      if(!view||lost)return;
      if(layers[active()]?.sameCamera&&!Object.keys(buttons).some(pressed)){
        // Fixed camera and model framing for all one-bay CAD comparisons.
        aim(new THREE.Vector3(0,3.49,0),4.30,xyz);return;
      }
      const occupied=new THREE.Box3();
      view.group.updateMatrixWorld(true);
      for(const group of view.instances.values())for(const mesh of group.children){
        if(mesh.visible)occupied.union(new THREE.Box3().setFromObject(mesh,true));
      }
      if(occupied.isEmpty()){fit(view,new THREE.Vector3(...xyz));reportDisplay();return}
      const sphere=occupied.getBoundingSphere(new THREE.Sphere());
      aim(sphere.center,sphere.radius,xyz);
    }
    function redraw(){
      const id=active();
      for(const group of view.instances.values())for(const mesh of group.children){
        const type=layer(id,mesh.name);
        const top=type==='deck'||type==='cover'||type==='trim';
        const roof=type==='rafters'||type==='roof-frame'||top;
        mesh.visible=(!pressed('isolate')||roof)&&(!pressed('frame')||!top)&&(!pressed('hide')||(type!=='cover'&&type!=='trim'));
        mesh.userData.coverOriginal??=mesh.matrix.clone();
        mesh.matrix.copy(mesh.userData.coverOriginal);
        if(pressed('explode'))mesh.matrix.elements[13]+=({'roof-frame':.33,rafters:.70,deck:1.20,cover:1.68,trim:2.10})[type]??0;
        mesh.matrixWorldNeedsUpdate=true;
      }
      orient(facing);
    }
    for(const [key,xyz] of Object.entries(direction))$('cover-'+key).onclick=()=>orient(xyz);
    for(const [key,[point,size,xyz]] of Object.entries({
      ridge:[[0,6.78,0],.48,[.85,.7,1]],eave:[[1.53,5.98,0],.48,[1,.2,.7]],
      verge:[[.81,6.32,1.23],.53,[.8,.45,1]],
    }))$('cover-'+key).onclick=()=>{
      if(!view||!layers[active()]?.isAssembly||pressed('explode'))return;
      aim(new THREE.Vector3(...point),size,xyz);
    };
    for(const [key,b] of Object.entries(buttons))b.onclick=()=>{
      if(!view||busy||lost||!layers[active()]?.isAssembly)return;
      b.setAttribute('aria-pressed',String(!pressed(key)));redraw();
    };
    $('cover-load').onclick=()=>run(async()=>{
      const d=catalog.definitions.find(d=>d.id===$('cover-model').value);
      if(!d)throw Error('不明な屋根の模型');
      await controller.load(await saveAssembly(catalog,{...controller.snapshot(),connections:[],instances:[{
        id:'Roof01',definition_id:d.id,revision:d.revision,pose:null,translation_m:[0,0,0],yaw_quarters:0,
      }]}));orient(facing);
    },'屋根の模型を表示しました。','Roof01');
  }
  if(wave9||wave10||wave11||wave12||wave13||wave14){
    const hidden=$('underfloor-hide'),exploded=$('underfloor-explode');
    const direction={oblique:[.65,.65,1],side:wave14?[0,0,1]:[1,0,0]};
    const compareIds=new Set(['TIMBER-RAFTER-BAY-D','TIMBER-RAFTER-SHORT-EAVE-D','TIMBER-RAFTER-LONG-EAVE-D']);
    let compareView=direction.oblique;
    function orient(xyz){
      compareView=xyz;
      if(wave14&&compareIds.has(controller.snapshot()?.instances[0]?.definition_id)&&
        exploded.getAttribute('aria-pressed')==='false'&&$('roof-only').getAttribute('aria-pressed')==='false'){
        // Same bounds for all three one-bay overhang alternatives (m, GLB Y-up).
        const centre=new THREE.Vector3(0,3.36,0), radius=3.89;
        const half=THREE.MathUtils.degToRad(camera.fov)/2;
        const dist=1.2*radius/Math.sin(Math.min(half,Math.atan(Math.tan(half)*camera.aspect)));
        orbit.target.copy(centre);camera.position.copy(centre).add(new THREE.Vector3(...xyz).normalize().multiplyScalar(dist));
        orbit.update();render();return;
      }
      fit(view,new THREE.Vector3(...xyz),false);
    }
    for(const [key,xyz] of Object.entries(direction))$('underfloor-'+key).onclick=()=>orient(xyz);
    if(wave14){
      $('rafter-front').onclick=()=>orient([1,0,0]);
      $('rafter-top').onclick=()=>orient([.55,1.7,.60]);
      $('rafter-eave-detail').onclick=()=>{
        if(!view||lost||!isRoofAssembly(controller.snapshot().instances[0]?.definition_id)||exploded.getAttribute('aria-pressed')==='true')return fit();
        orbit.target.set(1.10,5.89,.70);camera.position.set(2.08,6.61,1.91);orbit.update();render();
      };
    }
    $('underfloor-load').onclick=()=>run(async()=>{
      const chosen=catalog.definitions.find(d=>d.id===$('underfloor-model').value);
      if(!chosen)throw Error('不明な床下架構の部品');
      await controller.load(await saveAssembly(catalog,{
        ...controller.snapshot(),connections:[],instances:[{
          id:'Underfloor01',definition_id:chosen.id,revision:chosen.revision,pose:null,
          translation_m:[0,0,0],yaw_quarters:0,
        }],
      }));
      orient(wave14?compareView:direction.oblique);
    },wave14?'垂木と軒の模型を表示しました。':wave13?'小屋組の模型を表示しました。':wave12?'上部架構の模型を表示しました。':'床下架構の模型を表示しました。','Underfloor01');
    const isRoofAssembly=id=>compareIds.has(id)||['TIMBER-ROOF-BAY-D','TIMBER-ROOF-TWO-BAY-D','TIMBER-ROOF-SLOPE120-D','TIMBER-RAFTER-TWO-BAY-D','TIMBER-RAFTER-SLOPE120-D'].includes(id);
    if(wave10||wave11||wave12||wave13||wave14){
      $('underfloor-detail').onclick=()=>{
        if(!view||lost)return;
        // First bay of every assembly shares the same center seat. The
        // individual saddle is drawn from its manufacturing datum instead.
        const id=controller.snapshot().instances[0]?.definition_id;
        const standAlone=(wave12&&!['TIMBER-UPPER-BAY-D','TIMBER-UPPER-TWO-BAY-D','TIMBER-UPPER-STEP-D','TIMBER-EDGE-BAY-D'].includes(id))||['TIMBER-JOIST-SADDLE-GIRDER-D','TIMBER-OUTER-SEAT-BEAM-D','TIMBER-SHARED-SEAT-BEAM-D'].includes(id);
        if(standAlone||((wave13||wave14)&&!isRoofAssembly(id))){fit();return}
        if(wave13||wave14){
          if(exploded.getAttribute('aria-pressed')==='true')return fit();
          if(wave14){
            orbit.target.set(.32,6.42,.70);camera.position.set(.88,7.16,2.06);
          }else{
            orbit.target.set(.72,6.02,1.05);camera.position.set(2.2,6.9,2.9);
          }
        }else if(wave12){
          const lift=exploded.getAttribute('aria-pressed')==='true'?1.15:0;
          orbit.target.set(1.05,3.27+lift,1.05);camera.position.set(1.95,3.94+lift,1.89);
        }else if(wave11){
          const lift=exploded.getAttribute('aria-pressed')==='true'?.36:0;
          orbit.target.set(0,3.05+lift,.88);camera.position.set(.56,3.70+lift,-.05);
        }else{
          orbit.target.set(0,3.10,0);camera.position.set(.62,3.82,.82);
        }
        orbit.update();render();
      };
    }
    if(wave11||wave12){
      const upper=$('upper-reference');
      const upperMaterial=new THREE.MeshBasicMaterial({color:0x1552d1});
      upper.onclick=()=>{
        if(!view||lost||busy)return;
        const id=controller.snapshot().instances[0]?.definition_id;
        const show=upper.getAttribute('aria-pressed')!=='true';
        if(view.upperMarkers){
          view.group.remove(view.upperMarkers);
          view.upperMarkers=null;
        }
        if(show&&(wave12?['TIMBER-UPPER-BAY-D','TIMBER-UPPER-TWO-BAY-D','TIMBER-UPPER-STEP-D'].includes(id):!id?.endsWith('SEAT-BEAM-D'))){
          // Reference only: CAD axes x,y,z -> WebGL x,z,-y; no connection added.
          const y=['TIMBER-EDGE-TWO-BAY-D','TIMBER-UPPER-TWO-BAY-D'].includes(id)?[-1.05,1.05,3.15]:[-1.05,1.05];
          view.upperMarkers=new THREE.Group();
          for(const x of [-1.05,1.05])for(const row of y){
            const marker=new THREE.Mesh(markerGeometry,upperMaterial);
            marker.position.set(x,wave12?5.80:3.35,-row);view.upperMarkers.add(marker);
          }
          view.group.add(view.upperMarkers);
        }
        upper.setAttribute('aria-pressed',String(Boolean(view.upperMarkers)));
        render();
      };
    }
    const layer={Post:0,Pier:0,Beam:.36,Girder:.28,Block:.50,Joist:.71,Floor:1.15,UpperPost:1.65,UpperBeam:2.12,UpperGirder:2.59,RoofBeam:3.03,RoofPost:3.48,RidgePost:3.48,RoofPurlin:3.98,RoofRidge:4.38,EaveSeat:3.48,Rafter:5.02};
    function display(){
      for(const group of view.instances.values()){
        for(const mesh of group.children){
          const type=mesh.name.split('_')[0];
          const upperOnly=wave12&&$('upper-only').getAttribute('aria-pressed')==='true';
          const roofOnly=(wave13||wave14)&&$('roof-only').getAttribute('aria-pressed')==='true';
          mesh.visible=(!roofOnly||type.startsWith('Roof')||['RidgePost','Rafter','EaveSeat'].includes(type))&&(!upperOnly||type.startsWith('Upper'))&&(type!=='Floor'||hidden.getAttribute('aria-pressed')!=='true');
          if(!mesh.userData.underfloorBase)mesh.userData.underfloorBase=mesh.matrix.clone();
          mesh.matrix.copy(mesh.userData.underfloorBase);
          if(exploded.getAttribute('aria-pressed')==='true')mesh.matrix.elements[13]+=layer[type]??0;
          mesh.matrixWorldNeedsUpdate=true;
        }
      }
      if((wave13||wave14)&&$('roof-only').getAttribute('aria-pressed')==='true'){
        const boxes=new THREE.Box3();
        view.group.updateMatrixWorld(true);
        for(const group of view.instances.values())for(const mesh of group.children)if(mesh.visible)boxes.union(new THREE.Box3().setFromObject(mesh,true));
        if(!boxes.isEmpty()){
          const sphere=boxes.getBoundingSphere(new THREE.Sphere());
          const half=THREE.MathUtils.degToRad(camera.fov)/2;
          const dist=1.2*sphere.radius/Math.sin(Math.min(half,Math.atan(Math.tan(half)*camera.aspect)));
          orbit.target.copy(sphere.center);
          camera.position.copy(sphere.center).add(new THREE.Vector3(...direction.oblique).normalize().multiplyScalar(dist));
          orbit.update();render();return;
        }
      }
      orient(wave14?compareView:direction.oblique);
    }
    for(const button of [hidden,exploded,...(wave12?[$('upper-only')]:[]),...((wave13||wave14)?[$('roof-only')]:[])])button.onclick=()=>{
      if(!view||busy||lost)return;
      if((wave13||wave14)&&button.id==='roof-only'&&!isRoofAssembly(controller.snapshot().instances[0]?.definition_id))return;
      if(wave12&&button.id==='upper-only'&&!['TIMBER-UPPER-BAY-D','TIMBER-UPPER-TWO-BAY-D','TIMBER-UPPER-STEP-D'].includes(controller.snapshot().instances[0]?.definition_id))return;
      button.setAttribute('aria-pressed',String(button.getAttribute('aria-pressed')!=='true'));
      display();
    };
  }
  if(wave5){
    for(const button of document.querySelectorAll('button[data-lock-pose]')){
      button.onclick=()=>run(async()=>{
        const key=button.dataset.lockPose;
        if(viewing&&!lockStates.includes(key)){
          await controller.load(await lockActions.poseDocument(catalog,lockLayout,key));
          isolatedObservation=key;
        }else{
          const active=viewing?observedGate:controller.snapshot();
          const target=lockTarget(active);
          if(!target)throw Error('閂を観察する木戸を選んでください');
          const next=await lockActions.transitionDocument(catalog,active,key,target.id);
          await controller.load(next);
          if(viewing)observedGate=parseUniqueJson(next);
          isolatedObservation=null;
        }
      },button.textContent+'を表示しました。');
    }
    for(const [button,apply,message] of [
      ['wave5-install',lockActions.installLock,'簡易木戸を外し、同じ接続位置に閂付き木戸を置きました。'],
      ['wave5-remove',lockActions.removeLock,'閂付き木戸を外し、同じ接続位置に簡易木戸を置きました。'],
    ]){
      if($(button))$(button).onclick=()=>run(async()=>{
        const a=controller.snapshot(),target=lockTarget(a);
        if(!target||typeof apply!=='function')throw Error('交換する木戸を選んでください');
        await controller.load(await apply(catalog,a,target.id));
      },message);
    }
  }
  await run(async()=>{await controller.load(initialText);if(wave15)$('cover-oblique').onclick();if(wave16)$('wall-oblique').onclick();if(wave17)$('ladder-oblique').onclick()},wave2?'西木戸口の組立を読み込みました。':gatePage?'左門扉を読み込みました。':'代表配置を読み込みました。',gatePage?'B01':'F01');
  // Initial loading may fail; a reload is a deliberate fresh page request.
  if(!controller.snapshot()&&!lost)msg('error',status.textContent+' ページを再読み込みしてください。');
}catch(e){msg('error','3D工房を開始できません：'+e.message)}
