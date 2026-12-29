"use strict";
// Compare analytic line intervals with independently rasterized cell centres.
// Sample across the whole sorted allocation of every body, including thin parts.
const L=require("./layers.js");
const {Cells}=require("./pages.js");
const {sample}=require("./volume.js");
const design=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const density=128, stride=[1,1024,1048576];
const {components,materials}=sample(design,density,Cells);
const parts=Object.create(null), examples=[];
let tested=0,solid=0,disagree=0,lines=0;
for(const {p,cells} of components){
  const anchors=[],count=Math.min(9,cells.size);
  let n=0;
  for(const key of cells.keys()){
    if(n===Math.floor((anchors.length+.5)*cells.size/count))
      anchors.push(stride.map((_,k)=>((key>>>(10*k))&1023)-512));
    n++;
  }
  const stat=parts[p.id]={lines:0,tested:0,solid:0,disagree:0};
  for(const order of L.axes){
    const scene=L.prepare(design,order,p.id);
    const [u,v,w]=[...order].map(k=>"xyz".indexOf(k));
    for(const xyz of anchors){
      const x=(xyz[u]+.5)/density,z=(xyz[w]+.5)/density;
      const rows=L.measure(scene,x,z);
      stat.lines++;
      for(let j=Math.floor(scene.lo[1]*density)-1;j<=Math.ceil(scene.hi[1]*density);j++){
        const point=[...xyz];
        point[v]=j;
        const key=point.reduce((acc,i,k)=>acc+(i+512)*stride[k],0);
        const y=(j+.5)/density;
        const voxel=cells.get(key);
        const computed=rows.find(s=>s.a<=y&&s.b>=y)?.layers[0];
        const expected=computed?((materials.indexOf(computed.material)+1)<<24)|parseInt(computed.color,16):0;
        stat.tested++;
        if(voxel)stat.solid++;
        if((voxel>>>0)!==(expected>>>0)){
          stat.disagree++;
          if(examples.length<6)examples.push({id:p.id,order,point,voxel,expected});
        }
      }
    }
  }
  cells.release();
  tested+=stat.tested;solid+=stat.solid;disagree+=stat.disagree;lines+=stat.lines;
}
console.log(JSON.stringify({schema:"matterfactory.sections/1",density,parts,lines,tested,solid,disagree,examples}));
