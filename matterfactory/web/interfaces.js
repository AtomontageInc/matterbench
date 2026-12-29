"use strict";
// Sub-cell overlaps at rest. Sample lines parallel to each axis and calculate
// exact intersection lengths along them, preserving the identity of both parts.
const L=require("./layers.js");
const d=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const density=128,pairs=[],axes=["yzx","zxy","xyz"];
let rays=0;
for(let i=0;i<d.parts.length;i++){
  for(let j=0;j<i;j++){
    const first=d.parts[j].id,second=d.parts[i].id;
    const result={pair:[first,second],observations:[]};
    for(const order of axes){
      const a=L.prepare(d,order,first),b=L.prepare(d,order,second);
      const lo=a.lo.map((v,k)=>Math.max(v,b.lo[k]));
      const hi=a.hi.map((v,k)=>Math.min(v,b.hi[k]));
      if(lo.some((v,k)=>v>=hi[k]-1e-8))break;
      const n=Math.ceil((hi[0]-lo[0])*density),m=Math.ceil((hi[2]-lo[2])*density);
      rays+=n*m;
      if(rays>2000000)throw Error("Section line budget exceeded");
      const row={direction:order[1],lines:0,volume_mm3:0,max_mm:0,xyz:null};
      for(let u=0;u<n;u++){
        const x=lo[0]+(hi[0]-lo[0])*(u+.5)/n;
        for(let v=0;v<m;v++){
          const z=lo[2]+(hi[2]-lo[2])*(v+.5)/m;
          const right=L.spans(b.parts[0],x,z);
          if(!right.length)continue;
          const left=L.spans(a.parts[0],x,z);
          let length=0;
          for(const s of left)for(const t of right){
            const low=Math.max(s.a,t.a),high=Math.min(s.b,t.b);
            if(high-low<=1e-8)continue;
            length+=high-low;
            if(1000*(high-low)>row.max_mm){
              row.max_mm=1000*(high-low);
              row.xyz=[..."xyz"].map(key=>[x,(low+high)/2,z][order.indexOf(key)]);
            }
          }
          if(length>0){
            row.lines++;
            row.volume_mm3+=length*(hi[0]-lo[0])*(hi[2]-lo[2])*1e9/n/m;
          }
        }
      }
      if(row.lines)result.observations.push(row);
    }
    if(result.observations.length)pairs.push(result);
  }
}
console.log(JSON.stringify({schema:"matterfactory.interfaces/1",density,rays,pairs}));
