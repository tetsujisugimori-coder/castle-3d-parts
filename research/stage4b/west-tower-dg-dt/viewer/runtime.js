'use strict';
const D=JSON.parse(document.querySelector('#data').textContent), $=id=>document.getElementById(id);
const cv=$('cad'), c=cv.getContext('2d'), state={yaw:-.63,pitch:.34,zoom:1,hit:[]};
let timer=null;
const sel=$('variant'), layer=$('layer'), selected=$('member'), slider=$('pose'), label=$('result');
for (const m of D.models) sel.add(new Option(m.label,m.id));
function model(){return D.models.find(m=>m.id===sel.value)}
function route(m){return m.route||[]}
function refresh(){
 stop();const m=model();state.zoom=1;state.yaw=-.63;state.pitch=.34;slider.max=Math.max(0,route(m).length-1);slider.value=0;slider.disabled=route(m).length===0;$('play').disabled=slider.disabled;$('next-hit').disabled=!route(m).some(q=>q.hits.length);
 selected.replaceChildren(new Option('部材を選ぶ',''));for(const o of m.mesh)selected.add(new Option(o.name,o.name));
 $('kind').textContent=m.kind;draw()
}
const wire=(p,q)=>{c.beginPath();c.moveTo(...p.slice(0,2));c.lineTo(...q.slice(0,2));c.stroke()};
function draw(){
 const m=model(); if(!m)return;
 const pr=devicePixelRatio||1,w=cv.clientWidth,h=cv.clientHeight;if(!w)return;
 if(cv.width!==Math.ceil(w*pr)||cv.height!==Math.ceil(h*pr)){cv.width=Math.ceil(w*pr);cv.height=Math.ceil(h*pr)}
 c.setTransform(pr,0,0,pr,0,0); c.clearRect(0,0,w,h);
 const parts=m.mesh.filter(o=>layer.value!=='inside'||(!/Roof|Wall|Board|Window|Door/i.test(o.name)||/Floor|Stair/i.test(o.name)));
 const bounds=m.bounds, cent=bounds[0].map((v,i)=>(v+bounds[1][i])/2), ext=Math.max(...bounds[1].map((v,i)=>v-bounds[0][i])), scale=.68*Math.min(w,h)/Math.max(1,ext)*state.zoom;
 const Y=state.yaw,P=state.pitch,sp=Math.sin(P),cp=Math.cos(P),sy=Math.sin(Y),cy=Math.cos(Y);
 function proj(v){const x=v[0]-cent[0],y=v[1]-cent[1],z=v[2]-cent[2],a=x*cy-y*sy,b=x*sy+y*cy;return [w/2+a*scale,h/2-(z*cp-b*sp)*scale,b*cp+z*sp]}
 const triangles=[];
 const sample=route(m)[Number(slider.value)],hitNames=new Set(sample?.hits||[]);
 for(const o of parts){
    const vs=o.vertices.map(proj);
    for(const ids of o.faces){
      const points=ids.map(i=>vs[i]);if(points.length!==3||points.some(x=>!x))continue;
      if(layer.value==='cut'&&ids.some(i=>o.vertices[i][1]>cent[1]))continue;
      const depth=points.reduce((a,p)=>a+p[2],0)/3;
      const cross=(points[1][0]-points[0][0])*(points[2][1]-points[0][1])-(points[1][1]-points[0][1])*(points[2][0]-points[0][0]);
      if(Math.abs(cross)<.00001)continue;
      const cls=selected.value===o.name?'pick':hitNames.has(o.name)?'hit':/post|pillar/i.test(o.name)?'post':/Tread|Stair|Landing|Stringer/i.test(o.name)?'stair':/Roof|Wall|Tile/i.test(o.name)?'shell':'frame';
      triangles.push({points,depth,cls,name:o.name,cross});
    }
 }
 const color={pick:['#006c99','#006c99'],hit:['#a92118','#bb401c'],post:['#ad6e32','#945824'],stair:['#236859','#397f6c'],shell:['#b8af92','#a59a7b'],frame:['#c29663','#a6784e']};
 triangles.sort((a,b)=>b.depth-a.depth);state.hit=triangles;
 for(const t of triangles){const [a,b,d]=t.points;c.beginPath();c.moveTo(...a.slice(0,2));c.lineTo(...b.slice(0,2));c.lineTo(...d.slice(0,2));c.closePath();c.fillStyle=color[t.cls][t.cross>0?0:1];c.fill();if(t.cls==='pick'||t.cls==='hit'){c.strokeStyle='#f9fafa';c.lineWidth=.5;c.stroke()}}
 if(route(m).length){
   c.strokeStyle='#146e86';c.lineWidth=2;c.setLineDash([3,4]);
   const pts=route(m).map(r=>proj(r.point));
   for(let i=1;i<pts.length;i++)wire(pts[i-1],pts[i]);c.setLineDash([]);
   if(sample){const p=pts[+slider.value];c.beginPath();c.arc(p[0],p[1],5,0,2*Math.PI);c.fillStyle=hitNames.size?'#ad2d25':'#07576b';c.fill();}
 }
 label.textContent=(sample?'フレーム '+slider.value+' / '+slider.max+' ｜干渉：'+(hitNames.size?[...hitNames].join('、'):'この観測点ではなし'):'このCADには人体経路を収録していません。')+(selected.value?' ｜選択：'+selected.value:'');
}
function inside(t,x,y){const p=t.points,k=p.map((a,i)=>{const b=p[(i+1)%3];return (b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])});return k.every(v=>v>=0)||k.every(v=>v<=0)}
cv.addEventListener('click',e=>{const r=cv.getBoundingClientRect();const t=[...state.hit].reverse().find(z=>inside(z,e.clientX-r.left,e.clientY-r.top));if(t){selected.value=t.name;draw()}});
for(const [id,fn] of [['left',()=>state.yaw-=.3],['right',()=>state.yaw+=.3],['up',()=>state.pitch=Math.min(1.55,state.pitch+.23)],['zoom-in',()=>state.zoom=Math.min(3,state.zoom*1.23)],['zoom-out',()=>state.zoom=Math.max(.45,state.zoom/1.23)],['reset',()=>Object.assign(state,{yaw:-.63,pitch:.34,zoom:1})]])$(id).onclick=()=>{fn();draw()};
function stop(){if(timer!==null)clearInterval(timer);timer=null;$('play').textContent='再生';$('play').setAttribute('aria-pressed','false')}
$('next-hit').onclick=()=>{stop();const r=route(model());let j=r.findIndex((q,i)=>i>Number(slider.value)&&q.hits.length);if(j<0)j=r.findIndex(q=>q.hits.length);if(j>=0){slider.value=j;draw()}};
$('play').onclick=()=>{if(timer!==null){stop();return}if(+slider.value>=+slider.max)slider.value=0;$('play').textContent='停止';$('play').setAttribute('aria-pressed','true');timer=setInterval(()=>{if(+slider.value>=+slider.max){stop();return}slider.value=+slider.value+1;draw()},80)};
sel.onchange=refresh;layer.onchange=draw;selected.onchange=draw;slider.oninput=()=>{stop();draw()};new ResizeObserver(draw).observe(cv);refresh();
