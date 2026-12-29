"use strict";
// Per-body checks, before compositing. No two pieces can manufacture a shared core.
const {sample}=require("./volume.js");
const {Cells,Owners}=require("./pages.js");
const d=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const density=128,steps=[1,-1,1024,-1024,1048576,-1048576];
const {components,materials}=sample(d,density,Cells);
const parts=Object.create(null),totals=Object.create(null),owner=new Owners(d.parts.map(p=>p.id));
const near=new Map(),fixed=new Set();
let lowest=Infinity,overlap=0;
function edge(a,b,gap){
  if(a===b)return;
  const key=a<b?a+"/"+b:b+"/"+a;
  if((near.get(key)??Infinity)>gap)near.set(key,gap);
}
for(const {p,cells} of components){
  if(p.drive[0]==="fixed")fixed.add(p.id);
  let min=Infinity,inner=0;
  const composition=Object.create(null);
  for(const [index,entry] of cells){
    const y=((index>>>10)&1023)-512;
    if(y<min)min=y;
    const prior=owner.get(index);
    if(prior!==undefined){overlap++;edge(p.id,prior,0)}
    owner.set(index,p.id);
    const code=entry>>>24,mat=materials[code-1];
    const record=composition[mat]??={cells:0,inner:0};
    record.cells++;
    let solid=true;
    for(const step of steps){
      if((cells.get(index+step)>>>24)!==code){solid=false;break}
    }
    if(solid){record.inner++;inner++}
  }
  for(const [material,r] of Object.entries(composition)){
    const row=totals[material]??={cells:0,inner:0};
    row.cells+=r.cells;row.inner+=r.inner;
  }
  lowest=Math.min(lowest,min);
  parts[p.id]={cells:cells.size,inner,min,composition};
  cells.release();
}
// Find neighbouring surfaces along X, Y and Z. The graph is a screen for
// unsupported solids at rest. Hinges, intentional gaps and magnetic suspensions
// still require human judgement. Thin diagonals can miss the parallel rays.
const horizon=5;
for(const [index,id] of owner){
  for(const step of [1,1024,1048576]){
    for(let i=1;i<=horizon+1;i++){
      const other=owner.get(index+i*step);
      if(other!==undefined){edge(id,other,i-1);break}
    }
  }
}
const gaps=Object.fromEntries([...near].sort((a,b)=>a[1]-b[1]));
const grounded=new Set(components.filter(c=>parts[c.p.id].min<=lowest+1).map(c=>c.p.id));
const supports=Object.create(null);
for(const id of grounded)supports[id]=0;
for(let clearance=0;clearance<=horizon;clearance++){
  let added;
  do{
    added=false;
    for(const [pair,gap] of Object.entries(gaps)){
      if(gap>clearance)continue;
      const [a,b]=pair.split("/");
      if(grounded.has(a)===grounded.has(b))continue;
      const target=grounded.has(a)?b:a;
      grounded.add(target);added=true;supports[target]=clearance;
    }
  }while(added);
}
const unlinked=Object.keys(parts).filter(k=>!grounded.has(k));
const thin=Object.keys(parts).filter(k=>!parts[k].inner);
const empty=Object.keys(parts).filter(k=>!parts[k].cells);
console.log(JSON.stringify({schema:"matterfactory.stock/1",density,parts,materials:totals,lowest,overlap,gaps,
  supports,horizon,unlinked,thin,empty,base:[...fixed],
  method:"Independent rest grids per part. Inner cells have six same-material neighbours on the same body. Gaps count empty cells along axis-aligned rays between surfaces. Support paths start at the lowest occupied level. This does not establish load bearing or continuity in Studio."}));
