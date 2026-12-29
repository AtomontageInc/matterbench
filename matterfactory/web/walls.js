"use strict";
// Choose a pair of opposed interior walls at an actual removal in one part.
// A sleeve can be occupied by a different part. Each measurement isolates
// the sleeve so that a shaft cannot stand in for its interior surface.
const L=require("./layers.js");
const d=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const lines=[],limit=24,minimum=.020;
const orders=["yxz","xyz","xzy"];
function interval(part,i,x,z){
  const cut=L.hit(part.ops[i],x,z);
  if(!cut)return;
  // A cut must take something out at the measured location.
  const before=L.spans({ops:part.ops.slice(0,i)},x,z);
  const filled=L.spans(part,x,z).sort((a,b)=>a.a-b.a);
  const candidates=[];
  for(let n=1;n<filled.length;n++){
    const l=filled[n-1],r=filled[n];
    const a=l.b,b=r.a,mid=(a+b)/2;
    if(b-a<.040||mid<cut[0]||mid>cut[1])continue;
    if(!before.some(s=>s.a<=mid&&mid<=s.b))continue;
    if(a-l.a<minimum||r.b-b<minimum)continue;
    candidates.push({a,b,left:l.brush.material,right:r.brush.material});
  }
  return candidates.sort((s,t)=>(t.b-t.a)-(s.b-s.a))[0];
}
function choose(part,i,order){
  const cut=part.ops[i],x0=(cut.min[0]+cut.max[0])/2,z0=(cut.min[2]+cut.max[2])/2;
  for(const [u,v] of [[0,0],[.24,0],[-.24,0],[0,.24],[0,-.24]]){
    const x=x0+(cut.max[0]-cut.min[0])*u,z=z0+(cut.max[2]-cut.min[2])*v;
    const pair=interval(part,i,x,z);
    if(!pair)continue;
    // Reject grazing cuts, very thin walls, and a material boundary within
    // the width of one native cell. Keep a margin even at angled surfaces.
    let stable=true;
    for(const dx of [-.008,0,.008])for(const dz of [-.008,0,.008]){
      if(!dx&&!dz)continue;
      const s=interval(part,i,x+dx,z+dz);
      if(!s||s.left!==pair.left||s.right!==pair.right||
         Math.abs(s.a-pair.a)>.005||Math.abs(s.b-pair.b)>.005)stable=false;
    }
    if(!stable)continue;
    const c=[x,(pair.a+pair.b)/2,z];
    const point=[..."xyz"].map(key=>c[order.indexOf(key)]);
    return {part:part.id,cut:i+1,axis:order[1],point,radius:(pair.b-pair.a)/2,
      walls:[pair.left,pair.right]};
  }
}
// Spread a bounded sample across bodies before filling in extra directions.
const candidates=[];
for(const p of d.parts){
  const targets=[];
  if(!p.brushes.some(b=>b[1]==="cut"))continue;
  const variants=orders.map(order=>L.prepare(d,order,p.id).parts[0]);
  for(let i=0;i<p.brushes.length;i++){
    if(p.brushes[i][1]!=="cut")continue;
    for(let n=0;n<orders.length;n++){
      const target=choose(variants[n],i,orders[n]);
      if(target&&!targets.some(q=>q.axis===target.axis&&
        q.point.every((v,k)=>Math.abs(v-target.point[k])<.001)))targets.push(target);
    }
  }
  if(targets.length)candidates.push(targets);
}
for(let n=0;lines.length<limit&&candidates.some(v=>v[n]);n++){
  for(const picks of candidates)if(picks[n]&&lines.length<limit)lines.push(picks[n]);
}
console.log(JSON.stringify({schema:"matterfactory.walls/1",lines}));
