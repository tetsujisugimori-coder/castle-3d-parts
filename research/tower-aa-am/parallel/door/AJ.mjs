import fs from 'node:fs';
function run(input) {
 const stages=[
  ["normal",0,1,1],["temporary_touch",0,1,1],
  ["out25",.25,1,1],["out50",.50,1,1],["out75",.75,1,1],["full_seat_present",1,1,1],
  ["seat_out",1,0,0],["exchange",1,0,0],["new_seat_unloaded",1,1,1],
  ["back75",.75,1,1],["back50",.50,1,1],["back25",.25,1,1],["normal_reload",0,1,1],
  ["temporary_off",0,1,1]];
 const forceTol=1e-6,momentTol=.001,lever=1698;
 const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
 function solve(points,t,W){
  let best=null;let solutions=0;
  for(let i=0;i<points.length;i++) for(let j=i+1;j<points.length;j++) for(let k=j+1;k<points.length;k++){
    const a=points[i],b=points[j],c=points[k];const d=cross(a,b,c);if(Math.abs(d)<1e-10)continue;
    const f=[cross(t,b,c)/d,cross(a,t,c)/d,cross(a,b,t)/d];
    if(f.some(x=>x < -1e-10))continue;
    solutions++;const rs=points.map(()=>0);rs[i]=W*f[0];rs[j]=W*f[1];rs[k]=W*f[2];
    if(!best)best=rs;
  }
  return [best,solutions];
 }
 function one(w,d,meta,pads,q){
  const [stage,alpha,seat,natural]=meta;const W=d.W_N,[cx,cy,cz]=d.cg_mm,[px,py]=d.axis_xy_mm;
  const Rseat=seat?(1-alpha)*W:0;const padW=alpha*W;
  // Horizontal X/Y couple is a free couple about Z separation; its two forces sum to zero.
  const uprX=q?(1-alpha)*W*(cx-px)/lever:0;
  const uprY=q?(1-alpha)*W*(cy-py)/lever:0;
  const goal=[(W*cx-Rseat*px-lever*uprX)/Math.max(padW,1e-30),(W*cy-Rseat*py-lever*uprY)/Math.max(padW,1e-30)];
  let [rs,ns]=padW?solve(pads,goal,padW):[pads.map(()=>0),1];
  const residue=rs?[
   Rseat+rs.reduce((a,b)=>a+b,0)-W,
   Rseat*py+rs.reduce((a,b,i)=>a+b*pads[i][1],0)+lever*uprY-W*cy,
   W*cx-Rseat*px-rs.reduce((a,b,i)=>a+b*pads[i][0],0)-lever*uprX
  ]:null;
  const pass=!!residue&&Math.abs(residue[0])<=forceTol&&Math.abs(residue[1])<=momentTol&&Math.abs(residue[2])<=momentTol;
  return {width_mm:+w,stage,alpha,seat,retained_lower_geometric_state:!!natural,ideal_couple:!!q,seat_reaction_N:Rseat,pad_points:pads.map(p=>p[2]),pad_reactions_N:rs,nonnegative_bases:ns,target_xy_mm:padW?goal:null,
          upper_horizontal_XY_N:[-uprX,-uprY],lower_horizontal_XY_N:[uprX,uprY],vertical_and_rotational_residual_N_Nmm:residue,compression_equilibrium:pass,
          uplift_and_yaw: "NOT_PROVEN", shared_stability:"HOLD"};
 }
 const result=[];
 for(const [w,d] of Object.entries(input)){
  const pts=Object.entries(d.pads_r0_xy_bounds_and_top_mm).map(([n,[x,y,z,x2,y2]])=>[(x+x2)/2,(y+y2)/2,n]);
  for(const m of stages){result.push({...one(w,d,m,pts,true),kind:"ideal_couple_nominal",expected:true});}
  for(const i of [2,3,4,10,11,12]){result.push({...one(w,d,stages[i],pts,false),kind:"no_couple_fault",expected:false});}
  for(const i of [2,3]){const rem=pts.filter((_,j)=>j!==i);result.push({...one(w,d,stages[6],rem,true),kind:"single_front_support_missing",expected:false});}
  // Removal at full transfer of both front (board-side) pads.
  result.push({...one(w,d,stages[6],pts.slice(0,2),true),kind:"rear_only_fault",expected:false});
  result.push({...one(w,d,["seat_out_early",.75,0,0],pts,true),kind:"premature_seat_removal_fault",expected:false});
  const uneven=pts.filter((_,i)=>i!==2);
  result.push({...one(w,d,stages[6],uneven,true),kind:"front1_unengaged_due_to_uneven_contact",expected:false});
 }
 return {not_a_construction_or_lifting_guide:true,source:["#98 fa478247 nominal lineage","#99 66e07b75 cassette geometry fixed","Rev5 f20f86cb fixed input hashes"], tolerance:{force_N:forceTol,moment_Nmm:momentTol}, staged_states:stages,lever_mm:lever,
     assumed_support:"Fixed-centre compression-only reactions at R0 cap centres; rigid leaf; ideal flat reference; commanded load fractions are algebraic tests, not achieved preload or operating steps.",
     assumed_ideal_couple:"Hypothetical continuation of directional upper/lower reactions at the Rev5 lever; no actual fixture proof. For alpha=1 ideal couple vanishes for gravity-only state, but disturbance/yaw/uplift resistance remains unknown.",
     result,result_count:result.length,pass_count:result.filter(r=>r.expected===r.compression_equilibrium).length};
}
const r=run(JSON.parse(fs.readFileSync(process.argv[2],'utf8')));
console.log(JSON.stringify(r,null,2));process.exitCode=r.result_count===r.pass_count?0:1;
