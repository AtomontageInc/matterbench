"use strict";
const {sample}=require("./volume.js");
const {Cells}=require("./pages.js");
// Project each occupied vehicle cell into each limb's voxel grid using the
// actual Lua pose matrices. Keep hand contact and edge-only samples separate.
const {d,actor,frames,hands}=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const D=128;
const cc=(n,k)=>((n>>>(10*k))&1023)-512;
function bounds(cells){
 const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
 for(const index of cells.keys())for(let j=0;j<3;j++){
   const k=cc(index,j);
   if(k<lo[j])lo[j]=k;
   if(k+1>hi[j])hi[j]=k+1;
 }
 return {lo,hi};
}
function midpoint(lo,hi){return lo.map((v,j)=>(hi[j]+v)*.5)}
function span(lo,hi){return lo.map((v,j)=>(hi[j]-v)*.5)}
function riderMask({p,cells}){
 const {lo,hi}=bounds(cells);
 const n=hi.map((v,j)=>v-lo[j]+2);
 const a=n[0],b=n[1]*a;
 const at=(x,y,z)=>x+1-lo[0]+a*(y+1-lo[1])+b*(z+1-lo[2]);
 const bits=new Uint8Array(b*n[2]);
 for(const index of cells.keys())bits[at(cc(index,0),cc(index,1),cc(index,2))]=255;
 // Eight-corner plus edge and face neighbours. A complete layer is conservative.
 const offsets=[1,a-1,a,a+1,b-a-1,b-a,b-a+1,b-1,b,b+1,b+a-1,b+a,b+a+1];
 for(const sign of [1,-1])for(let i=sign>0?0:bits.length-1;i>=0&&i<bits.length;i+=sign){
    if(!bits[i])continue;
    let v=bits[i];
    for(const k of offsets)v=Math.min(v,bits[i-k*sign]+1);
    bits[i]=v;
 }
 cells.release();
 return {id:p.id,lo,hi,centre:midpoint(lo,hi),radius:span(lo,hi),bits,a,b,c:at(0,0,0)};
}
function vehicle({p,cells}){
 const batches=new Map(),pivot=p.pivot.map(n=>n*D);
 for(const index of cells.keys()){
   const key=index&0x3f0fc3f0; // 16^3 tile
   if(!batches.has(key))batches.set(key,[]);
   const tab=batches.get(key);
   for(let j=0;j<3;j++)tab.push(cc(index,j)+.5-pivot[j]);
 }
 const {lo,hi}=bounds(cells);
 cells.release();
 const tiles=Array.from(batches,([key,v])=>({c:pivot.map((m,i)=>cc(key,i)+8-m),pts:new Float64Array(v)}));
 return {id:p.id,centre:midpoint(lo,hi).map((m,i)=>m-pivot[i]),radius:span(lo,hi),tiles};
}
const masks=sample(actor,D,Cells).components.map(riderMask);
const parts=sample(d,D,Cells).components.map(vehicle);
// Each pose is a position and three world-space basis vectors. Form Q^T P
// with the translation in cells so yaw and carrier motion cancel correctly.
function rel(p,q){
 const M=[];
 for(let i=0;i<3;i++){
   const j=i*3+3;
   M.push(((p[0]-q[0])*q[j]+(p[1]-q[1])*q[j+1]+(p[2]-q[2])*q[j+2])*D);
   for(let k=3;k<12;k+=3)M.push(p[k]*q[j]+p[k+1]*q[j+1]+p[k+2]*q[j+2]);
 }
 return M;
}
function hits(v,r,T){
 const m=v.centre,w=v.radius;
 const {lo,hi,bits,a,b,c}=r;
 const [x,A,B,C,y,E,F,G,z,H,I,J]=T;
 for(let j=0;j<3;j++){
   const k=j*4,l=T[k+1],m2=T[k+2],n=T[k+3];
   const offset=T[k]+l*m[0]+m2*m[1]+n*m[2]-r.centre[j];
   if(Math.abs(offset)>r.radius[j]+Math.abs(l)*w[0]+Math.abs(m2)*w[1]+Math.abs(n)*w[2])return null;
 }
 let count=0,inner=0,peak=0,pt=null;
 const glove=v.id===hands && (r.id==="forearml"||r.id==="forearmr");
 const minX=lo[0]-13.9,maxX=hi[0]+13.9,minY=lo[1]-13.9,maxY=hi[1]+13.9,minZ=lo[2]-13.9,maxZ=hi[2]+13.9;
 for(const t of v.tiles){
   let u=t.c[0],o=t.c[1],s=t.c[2];
   const X=x+A*u+B*o+C*s;
   if(X<minX||X>maxX)continue;
   const Y=y+E*u+F*o+G*s;
   if(Y<minY||Y>maxY)continue;
   const Z=z+H*u+I*o+J*s;
   if(Z<minZ||Z>maxZ)continue;
   const P=t.pts;
   for(let k=0;k<P.length;k+=3){
     u=P[k];o=P[k+1];s=P[k+2];
     const i=Math.floor(x+A*u+B*o+C*s);
     if(i<lo[0]||i>=hi[0])continue;
     const j=Math.floor(y+E*u+F*o+G*s);
     if(j<lo[1]||j>=hi[1])continue;
     const h=Math.floor(z+H*u+I*o+J*s);
     if(h<lo[2]||h>=hi[2])continue;
     const depth=bits[i+a*j+b*h+c];
     if(!depth)continue;
     if(glove && ((i+.5)**2+(j+.5+D*.325)**2+(h+.5)**2)<(D*.073)**2){
       report.gripSamples++;
       inContact.add(r.id);
       continue;
     }
     count++;
     if(depth>=2)inner++;
     if(depth>peak){
       peak=depth;
       pt={rider:[i,j,h].map(n=>(n+.5)/D),body:[u/D,o/D,s/D]};
     }
   }
 }
 return count?{count,inner,peak,pt}:null;
}
const inContact=new Set();
const report={density:D,frames:frames.length,pairs:{},gripSamples:0,bothHands:0,rideFrames:0};
for(const [state,t] of frames){
 inContact.clear();
 for(const v of parts)for(const r of masks){
   const rec=hits(v,r,rel(t[v.id],t[r.id]));
   if(!rec)continue;
   const key=[state[0],v.id,r.id].join("/");
   const pair=report.pairs[key]??={frames:0,volume:0,peak:0,deep:0};
   pair.frames++;
   pair.volume=Math.max(pair.volume,rec.count);
   pair.deep=Math.max(pair.deep,rec.inner);
   if(rec.peak>pair.peak){pair.peak=rec.peak;pair.at=state;pair.pt=rec.pt}
 }
 if(state[0]==="ride"){
   report.rideFrames++;
   if(inContact.size===2)report.bothHands++;
 }
}
console.log(JSON.stringify(report));
