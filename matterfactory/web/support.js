"use strict";
// Proximity between the surfaces of individual bodies, after all parent
// transforms. A short gap can be a bearing, a gap in space or a hinge.
// No inference about forces or friction follows from a proximity path.
const {joint}=require("./volume.js");
const neighbours=[-1,1,-1024,1024,-1048576,1048576];
const axis=(n,a)=>(n>>>(10*a))&1023;
const reach=6, floorHeight=2;

function tree(points,start,end){
  let xmin=1024,ymin=1024,zmin=1024,xmax=-1,ymax=-1,zmax=-1;
  for(let i=start;i<end;i++){
    const n=points[i],x=n&1023,y=(n>>>10)&1023,z=n>>>20;
    xmin=Math.min(xmin,x);xmax=Math.max(xmax,x);
    ymin=Math.min(ymin,y);ymax=Math.max(ymax,y);
    zmin=Math.min(zmin,z);zmax=Math.max(zmax,z);
  }
  const dx=xmax-xmin,dy=ymax-ymin,dz=zmax-zmin;
  const node={start,end,x:(xmin+xmax)/2-511.5,y:(ymin+ymax)/2-511.5,z:(zmin+zmax)/2-511.5,
    w:dx/2,h:dy/2,d:dz/2,extent:Math.max(dx,dy,dz),left:null,right:null,
    tick:-1,cx:0,cy:0,cz:0,rx:0,ry:0,rz:0};
  if(end-start<=16)return node;
  const a=node.extent===dx?0:node.extent===dy?1:2;
  const mid=a===0?xmin+dx/2:a===1?ymin+dy/2:zmin+dz/2;
  let j=start;
  for(let i=start;i<end;i++){
    const n=points[i];
    if(axis(n,a)<=mid){points[i]=points[j];points[j++]=n}
  }
  if(j===start||j===end)throw Error("Invalid motion tree");
  node.left=tree(points,start,j);node.right=tree(points,j,end);
  return node;
}

function shell({p,cells}){
  const indices=new Uint32Array(cells.size);
  let length=0;
  for(const n of cells.keys()){
    for(const delta of neighbours){
      if(!cells.get(n+delta)){indices[length++]=n;break}
    }
  }
  if(length===0)throw Error("Empty part "+p.id);
  const points=indices.slice(0,length);
  return {p,points,xyz:new Float64Array(3*length),root:tree(points,0,length)};
}

// Bounds of the rotated boxes are conservative. At a leaf compare actual
// transformed cell centres, so loose bounds never join two separate pieces.
function pose(body,node){
  if(node.tick===body.tick)return;
  node.tick=body.tick;
  const m=body.m;
  node.cx=body.tx+node.x*m[0]+node.y*m[3]+node.z*m[6];
  node.cy=body.ty+node.x*m[1]+node.y*m[4]+node.z*m[7];
  node.cz=body.tz+node.x*m[2]+node.y*m[5]+node.z*m[8];
  node.rx=node.w*Math.abs(m[0])+node.h*Math.abs(m[3])+node.d*Math.abs(m[6]);
  node.ry=node.w*Math.abs(m[1])+node.h*Math.abs(m[4])+node.d*Math.abs(m[7]);
  node.rz=node.w*Math.abs(m[2])+node.h*Math.abs(m[5])+node.d*Math.abs(m[8]);
  if(!node.left){
    for(let i=node.start;i<node.end;i++){
      const n=body.points[i], x=(n&1023)-511.5,y=((n>>>10)&1023)-511.5,z=(n>>>20)-511.5;
      body.xyz[i*3]=body.tx+x*m[0]+y*m[3]+z*m[6];
      body.xyz[i*3+1]=body.ty+x*m[1]+y*m[4]+z*m[7];
      body.xyz[i*3+2]=body.tz+x*m[2]+y*m[5]+z*m[8];
    }
  }
}

function separation(a,b){
  const x=Math.max(0,Math.abs(a.cx-b.cx)-a.rx-b.rx);
  const y=Math.max(0,Math.abs(a.cy-b.cy)-a.ry-b.ry);
  const z=Math.max(0,Math.abs(a.cz-b.cz)-a.rz-b.rz);
  return x*x+y*y+z*z;
}
function onFloor(body,n){
  pose(body,n);
  if(n.cy-n.ry>floorHeight)return false;
  if(n.left)return onFloor(body,n.left)||onFloor(body,n.right);
  for(let i=n.start;i<n.end;i++)if(body.xyz[3*i+1]<=floorHeight)return true;
  return false;
}
function connects(a,p,b,q){
  pose(a,p);pose(b,q);
  if(separation(p,q)>reach*reach+1e-8)return false;
  if(p.left&&(!q.left||p.extent>=q.extent)){
    pose(a,p.left);pose(a,p.right);
    const left=separation(p.left,q)<=separation(p.right,q);
    return connects(a,left?p.left:p.right,b,q)||connects(a,left?p.right:p.left,b,q);
  }
  if(q.left)return connects(b,q,a,p);
  for(let i=p.start*3;i<p.end*3;i+=3){
    for(let j=q.start*3;j<q.end*3;j+=3){
      const x=a.xyz[i]-b.xyz[j],y=a.xyz[i+1]-b.xyz[j+1],z=a.xyz[i+2]-b.xyz[j+2];
      if(x*x+y*y+z*z<=reach*reach+1e-8)return true;
    }
  }
  return false;
}

function monitor(components,density,links){
  if(density!==128)throw Error("Check support at 128 cells per metre");
  const bodies=components.map(shell);
  const edges=[];
  for(const [i,a] of bodies.entries())for(let j=0;j<i;j++){
    edges.push({a,b:bodies[j],last:false});
  }
  const problems=new Map();
  let poses=0,unlinked=0;
  const root=a=>a.parent===a?a:(a.parent=root(a.parent));
  const floor={};
  function inspect(index,state){
    poses++;
    floor.parent=floor;
    for(const a of bodies){
      const {turn:m,shift}=joint(a.p,state,density,links);
      const [x,y,z]=a.p.pivot.map(k=>k*density);
      a.tick=a.p.drive[0]==="fixed"?0:poses;
      a.m=m;
      a.tx=x+shift[0]-m[0]*x-m[3]*y-m[6]*z;
      a.ty=y+shift[1]-m[1]*x-m[4]*y-m[7]*z;
      a.tz=z+shift[2]-m[2]*x-m[5]*y-m[8]*z;
      a.parent=onFloor(a,a.root)?floor:a;
    }
    // Try the previous frame's spanning forest first. A failed edge never
    // excludes another path, even when the carried object changes hands.
    for(const e of edges)e.cost=e.last?-1:separation(e.a.root,e.b.root);
    edges.sort((a,b)=>a.cost-b.cost);
    for(const e of edges){
      const {a,b}=e,r=root(a),s=root(b);
      e.last=false;
      if(r===s||e.cost>reach*reach+1e-8)continue;
      if(!connects(a,a.root,b,b.root))continue;
      if(r===floor)s.parent=floor;
      else r.parent=s;
      e.last=true;
    }
    const missing=bodies.filter(a=>root(a)!==floor).map(a=>a.p.id);
    if(!missing.length)return;
    unlinked++;
    for(const part of missing){
      const issue=problems.get(part)||{part,first:index,state,counts:0};
      issue.last=index;
      issue.counts++;
      problems.set(part,issue);
    }
  }
  return {inspect,report:()=>({schema:"matterfactory.support/1",density,reach,floorHeight,
    poses,unlinked,issues:[...problems.values()],method:"Look for a chain to the floor through moving surface samples at 128 cells per metre. Adjacent sampled centres must be within six cells and a base centre within two cells of the ground or below. Proximity does not demonstrate a load path."})};
}
module.exports={monitor};
