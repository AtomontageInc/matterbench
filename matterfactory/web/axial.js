"use strict";
// Recheck a flagged moving pair before rounding either part to a voxel grid.
// If both transforms preserve the same world axis, rays parallel to that
// axis map to lines that the ordered brush evaluator can intersect exactly.
const L=require("./layers.js");
const V=require("./volume.js");
const {design,contacts}=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const all=new Map(design.parts.map(p=>[p.id,p]));
const density=1024;
let allowance=2000000;

function projection({part,turn:r,shift:t},order){
  const [i,j,k]=order;
  const s=L.prepare(design,order.map(n=>"xyz"[n]).join(""),part.id);
  const ax=r[i+3*i],ay=r[k+3*i],bx=r[i+3*k],by=r[k+3*k];
  const px=part.pivot[i],py=part.pivot[k],ox=px+t[i],oy=py+t[k];
  const x=[],y=[];
  for(const a of [s.lo[0]-px,s.hi[0]-px])for(const b of [s.lo[2]-py,s.hi[2]-py]){
    x.push(ox+a*ax+b*bx);
    y.push(oy+a*ay+b*by);
  }
  const body=s.parts[0];
  body.ops.forEach((op,n)=>op.index=n+1);
  return {
    x:[Math.min(...x),Math.max(...x)],y:[Math.min(...y),Math.max(...y)],delta:t[j],
    spans(u,v){
      const a=u-ox,b=v-oy;
      return L.spans(body,a*ax+b*ay+px,a*bx+b*by+py);
    }
  };
}

function recheck({pair,state,at}){
  const transformed=pair.split("/").map(id=>{
    const part=all.get(id);
    return {part,...V.joint(part,state,1,all)};
  });
  const result={pair,at,lines:0,hits:0,sample_volume_cm3:0};
  const axis=[0,1,2].find(j=>transformed.every(({turn:r})=>
    [0,1,2].every(k=>Math.abs(r[k+3*j]-Number(k===j))<1e-10)));
  if(axis===undefined)return {...result,unavailable:"No shared measurement axis"};
  result.axis="xyz"[axis];
  const order=[[1,0,2],[0,1,2],[0,2,1]][axis];
  const [a,b]=transformed.map(p=>projection(p,order));
  const lo=Math.max(a.x[0],b.x[0]),hi=Math.min(a.x[1],b.x[1]);
  const near=Math.max(a.y[0],b.y[0]),far=Math.min(a.y[1],b.y[1]);
  if(lo>=hi||near>=far)return result;
  const cols=Math.ceil((hi-lo)*density),rows=Math.ceil((far-near)*density);
  if(cols*rows>allowance)return {...result,unavailable:"Line limit reached"};
  allowance-=cols*rows;
  const dx=(hi-lo)/cols,dy=(far-near)/rows;
  for(let col=0;col<cols;col++)for(let row=0;row<rows;row++){
    const u=lo+(col+.5)*dx,v=near+(row+.5)*dy;
    result.lines++;
    const ar=a.spans(u,v);
    if(!ar.length)continue;
    const br=b.spans(u,v);
    let overlap=false;
    for(const s of ar)for(const t of br){
      const l=Math.max(s.a+a.delta,t.a+b.delta),h=Math.min(s.b+a.delta,t.b+b.delta);
      if(l>=h-1e-8)continue;
      overlap=true;
      result.sample_volume_cm3+=(h-l)*1e6*dx*dy;
      if(!result.first){
        const point=[0,0,0];
        point[order[0]]=u;point[order[1]]=(l+h)/2;point[order[2]]=v;
        result.first={point,brushes:[s.brush.index,t.brush.index]};
      }
    }
    if(overlap)result.hits++;
  }
  return result;
}
const results=contacts.map(recheck);
process.stdout.write(JSON.stringify({schema:"matterfactory.axial/1",density,results}));
