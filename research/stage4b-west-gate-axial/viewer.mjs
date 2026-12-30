import * as T from 'three';import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
const g=globalThis.gateCAD, $=x=>document.getElementById(x), cn=$('canvas');
const r=new T.WebGLRenderer({canvas:cn,antialias:true,preserveDrawingBuffer:true});r.setPixelRatio(Math.min(devicePixelRatio,2));r.outputColorSpace=T.SRGBColorSpace;
const scene=new T.Scene();scene.background=new T.Color(0xf0eae0);
const cam=new T.PerspectiveCamera(36,1,0.02,70);const orbit=new OrbitControls(cam,cn);
scene.add(new T.HemisphereLight(0xffffff,0x9a6a47,2.4));const key=new T.DirectionalLight(0xffffff,2.4);key.position.set(3,-6,7);scene.add(key);
const group=new T.Group();scene.add(group);
const color=(k,o)=>/seat/.test(k)?0xb47535:/plinth/.test(k)?({A:0x926746,B:0x747a80,C:0x697376})[o]:/bearing|pin/.test(k)?0x3c4246:/base|foot/.test(k)?0x928f84:/post|lintel/.test(k)?0x6b432b:/-B/.test(k)?0xa77047:0x805334;
const moving=k=>/^([LR])-(B|R|pin-)/.test(k);
let section=false,anim=false,objects=[],last=0;
function draw(){r.render(scene,cam);}
function resize(){const b=cn.getBoundingClientRect();r.setSize(b.width,b.height,false);cam.aspect=b.width/b.height;cam.updateProjectionMatrix();draw();}
function positions(){const a=+$('angle').value, mode=$('span').value, half=mode==='4200'?1.8:2.0;
for(const [k,m] of objects){m.position.set(0,0,0);m.rotation.set(0,0,0);m.visible=!section||(/^L-/.test(k)&&!/L-B/.test(k));
if(moving(k)){const side=k[0]==='L'?1:-1;const x=-half*side,y=.2,t=a*side*Math.PI/180; m.position.set(x-(x*Math.cos(t)-y*Math.sin(t)),y-(x*Math.sin(t)+y*Math.cos(t)),0);m.rotation.z=t;if($('service').checked&&k[0]==='L')m.position.z+=.055;}
if($('service').checked&&k==='L-seat')m.position.y-=.16;}
$('degrees').textContent=a+'°';draw();}
function load(){for(const m of group.children){m.geometry?.dispose();m.material?.dispose();}group.clear();objects=[];const mode=$('span').value,o=$('option').value;
for(const [k,d] of Object.entries({...g[mode],...g[mode+o]})){const geo=new T.BufferGeometry();
geo.setAttribute('position',new T.Float32BufferAttribute(d.p.flat().map(x=>x/1000),3));geo.setIndex(d.f.flat());geo.computeVertexNormals();
const m=new T.Mesh(geo,new T.MeshStandardMaterial({color:color(k,o),roughness:0.77,metalness:/seat|bearing|pin/.test(k)?.42:0,side:T.DoubleSide}));group.add(m);objects.push([k,m]);}
$('count').textContent=objects.length+' 点';positions();document.body.dataset.ready='yes';}
function view(name){const h=$('span').value==='4200'?1.8:2;
section=name==='detail';if(section){orbit.target.set(-h,.2,.25);cam.position.set(-h+.65,-1.4,1.02);}
else{orbit.target.set(0,.15,1.55);cam.position.set(...(name==='front'?[0,-10,1.65]:name==='back'?[0,10,1.75]:name==='side'?[9,.25,1.8]:[5.8,-8.8,5.1]));}
cam.up.set(0,0,1);orbit.update();positions();}
for(const x of ['span','option'])$(x).onchange=()=>{if($('option').value!=='C')$('service').checked=false;load();if(section)view('detail');};
$('angle').oninput=positions;$('service').onchange=()=>{if($('option').value!=='C'){$('option').value='C';load();}positions();};
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>view(b.dataset.view));
$('play').onclick=()=>{anim=!anim;last=0;$('play').setAttribute('aria-pressed',String(anim));};
orbit.addEventListener('change',draw);new ResizeObserver(resize).observe(cn);
function frame(t){if(anim&&t-last>40){$('angle').value=(+$('angle').value+2)%92;positions();last=t;}requestAnimationFrame(frame);}requestAnimationFrame(frame);load();view('iso');resize();
