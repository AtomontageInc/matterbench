"use strict";
// Offline route measurement on ordered CSG at the bake lattice. The incoming
// validated recipe, with independent moving joints, is the only geometry input.
// Column masks preserve multiple floors and overheads. No baked nav graph.
const {sample,joint}=require("./volume.js");
const {Cells}=require("./pages.js");
const {design:d,marks,start,threshold,margin=2,stories=[]}=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const D=128,scale=d.placement_scale,ppm=D/scale;
const {components,min,max}=sample(d,D,Cells);
const body=Math.ceil(1.76*ppm),step=Math.round(.32*ppm),stride=Math.max(1,Math.floor(.128*ppm));
const ids=new Map(d.parts.map(p=>[p.id,p]));
const bound=Math.ceil(Math.max(Math.abs(start[0]*ppm),Math.abs(start[2]*ppm),...[min[0],min[2],max[0],max[2]].map(Math.abs)) + ppm*margin);
const size=2*bound+1;
const height=Math.ceil(Math.max(...stories,0)*ppm)+body+step+2;
if(size>1100||height>400||size*size*height>85000000)throw Error("Route check outside measured area");
const fixed=new Uint8Array(size*size*height);
const at=(x,z)=>(z+bound)*size+(x+bound);
const round=x=>Math.round(x*1000)/1000;
const coord=(key,i)=>((key>>>(10*i))&1023)-512;
function place(board,{cells,p},amount){
  const s={amount,steer:0,spin:0,pulse:0,yaw:0,travel:0};
  const {turn:m,shift}=joint(p,s,D,ids);
  const a=p.pivot.map(n=>n*D);
  for(const key of cells.keys()){
    let x=coord(key,0),y=coord(key,1),z=coord(key,2);
    if(amount){
      const U=x+.5-a[0],V=y+.5-a[1],W=z+.5-a[2];
      x=Math.floor(a[0]+shift[0]+m[0]*U+m[3]*V+m[6]*W);
      y=Math.floor(a[1]+shift[1]+m[1]*U+m[4]*V+m[7]*W);
      z=Math.floor(a[2]+shift[2]+m[2]*U+m[5]*V+m[8]*W);
    }
    if(y>=0&&y<height&&Math.abs(z)<=bound&&Math.abs(x)<=bound)board[at(x,z)*height+y]=1;
  }
}
const moving=[];
for(const c of components){
  if(c.p.drive[0]==="fixed"){place(fixed,c,0);c.cells.release()}
  else moving.push(c)
}
// Expand obstructions by a 46 cm wide body at every sampled foot elevation.
// The ground is supplied by the flat host terrain. Other surfaces must be
// physical treads or decks. A step never crosses a blocked overhead.
const radius=Math.ceil(.23*ppm);
function navigate(amount){
  const board=fixed.slice();
  for(const c of moving)place(board,c,amount);
  const row=board.slice();
  for(let z=-bound;z<=bound;z++){
    for(let x=-bound;x<=bound;x++){
      const n=at(x,z)*height;
      for(let y=0;y<height;y++)if(board[n+y]){
        for(let i=-radius;i<=radius;i++)if(Math.abs(x+i)<=bound)row[n+y+i*height]=1;
      }
    }
  }
  for(let z=-bound;z<=bound;z++){
    for(let x=-bound;x<=bound;x++){
      const n=at(x,z)*height;
      for(let y=0;y<height;y++)if(row[n+y]){
        for(let i=-radius;i<=radius;i++)if(Math.abs(z+i)<=bound)board[n+y+i*height*size]=1;
      }
    }
  }
  const adjacent=[stride,-stride,stride*size,-stride*size];
  function floor(pos,y){
    let bottom=null;
    const i=pos*height;
    // Pick the highest supporting voxel within one step. Traversal between
    // nodes shorter than the diameter prevents jumping over thin barriers.
    for(let j=y+step-1;j>=0&&j>=y-step-1;j--){
      if(board[i+j]){bottom=j+1;break}
    }
    if(bottom===null&&y>step)return -1;
    const h=bottom??0;
    if(h+body>height)return -1;
    for(let j=h;j<h+body;j++)if(board[i+j])return -1;
    return h;
  }
  const status=new Uint8Array(size*size*height);
  const queue=new Int32Array(2*size*size);
  let length=0;
  const init=at(Math.round(start[0]*ppm), Math.round(start[2]*ppm)),elevation=floor(init,0);
  if(elevation===-1)throw Error("Start inside obstruction");
  queue[length++]=init*height+elevation;
  status[queue[0]]=1;
  for(let head=0;head<length;head++){
    const idx=queue[head],pos=Math.floor(idx/height),y=idx%height;
    const ix=pos%size,iz=Math.floor(pos/size);
    if(ix<stride||ix>=size-stride||iz<stride||iz>=size-stride)continue;
    for(const delta of adjacent){
      const next=pos+delta,base=next*height;
      if(status[base+y])continue;
      const h=floor(next,y);
      if(h===-1||status[base+h])continue;
      if(length>=queue.length)throw Error("Too many floors for this test");
      queue[length++]=base+h;
      status[base+h]=1;
    }
  }
  const out={};
  for(const [name,[mx,my,mz]] of Object.entries(marks)){
    let closest=Infinity,xyz;
    for(let k=0;k<length;k++){
      const idx=queue[k],pos=Math.floor(idx/height);
      const x=(pos%size-bound+.5)/ppm,z=(Math.floor(pos/size)-bound+.5)/ppm,y=(idx%height)/ppm;
      const d=(x-mx)**2+(z-mz)**2+(y-my)**2;
      if(d<closest){closest=d;xyz=[round(x),round(y),round(z)]}
    }
    out[name]={reachable:closest<=threshold**2,nearest_m:round(Math.sqrt(closest)),at:xyz};
  }
  return {nodes:length,checks:out};
}
console.log(JSON.stringify({schema:"matterfactory.walk/1",density:D,metres_per_voxel:scale/D,
  max_step_m:step/ppm,width_m:2*radius/ppm,body_m:body/ppm,closed:navigate(0),open:navigate(1)}));
