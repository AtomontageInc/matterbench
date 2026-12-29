"use strict";

// The recipe is an ordered list of solids and cuts per body. Intersect those
// solids with a line before voxelization, preserving independent moving parts.
const Layers=(()=>{
  const axes=["xyz","zyx","xzy","yxz","yzx","zxy"];
  const epsilon=1e-10;
  function prepare(design,order="xyz",id=""){
    if(!axes.includes(order))throw Error("Unknown section");
    const perm=[...order].map(k=>"xyz".indexOf(k));
    const lo=perm.map(()=>Infinity),hi=perm.map(()=>-Infinity);
    const parts=design.parts.filter(p=>!id||id===p.id).map(p=>{
      const ops=p.brushes.map(([shape,material,color,...a])=>{
        const origin=perm.map(i=>a[i]);
        const line=shape==="rod"||shape==="bar";
        const delta=perm.map(i=>line?a[i+3]-a[i]:0);
        const length2=delta.reduce((sum,n)=>sum+n*n,0);
        const radius=a.at(-1);
        const half=perm.map((i,k)=>shape==="box"?a[i+3]/2:
          shape==="rod"?radius*Math.sqrt(Math.max(0,1-delta[k]**2/length2)):radius);
        const min=origin.map((n,k)=>n+Math.min(0,delta[k])-half[k]);
        const max=origin.map((n,k)=>n+Math.max(0,delta[k])+half[k]);
        if(material!=="cut")for(let k=0;k<3;k++){
          lo[k]=Math.min(lo[k],min[k]);hi[k]=Math.max(hi[k],max[k]);
        }
        return {shape,material,color,id:p.id,origin,delta,length2,r2:radius*radius,min,max};
      });
      return {id:p.id,ops};
    });
    if(!parts.length)throw Error("No matching part");
    return {lo,hi,parts,order};
  }

  // Local y increases along the measurement. x chooses a line, z a sheet.
  function hit(b,x,z){
    if(x<b.min[0]||x>b.max[0]||z<b.min[2]||z>b.max[2])return null;
    if(b.shape==="box")return [b.min[1],b.max[1]];
    const [ox,oy,oz]=b.origin, u=x-ox,w=z-oz;
    if(b.shape==="ball"){
      const k=b.r2-u*u-w*w;
      if(k<=0)return null;
      const span=Math.sqrt(k);
      return [oy-span,oy+span];
    }
    const [dx,dy,dz]=b.delta, l=b.length2,s=dx*u+dz*w;
    // Squared distance to an infinite line, A*y^2 + 2*B*y + C.
    const A=(dx*dx+dz*dz)/l, B=-dy*s/l, C=u*u+w*w-s*s/l-b.r2;
    let low=-Infinity,high=Infinity;
    if(A===0){
      if(C>0)low=Infinity;
    }else{
      const k=B*B-A*C;
      if(k<0)low=Infinity;
      else{const span=Math.sqrt(k);low=(-B-span)/A;high=(-B+span)/A}
    }
    // Clip at the two planes perpendicular to the shaft.
    if(dy===0){
      if(s<0||s>l)low=Infinity;
    }else{
      const p=-s/dy,q=(l-s)/dy;
      low=Math.max(low,Math.min(p,q));high=Math.min(high,Math.max(p,q));
    }
    if(b.shape==="bar"){
      // A capsule is convex. The union of the finite cylinder and its
      // endpoint spheres is either empty or one contiguous line segment.
      if(low>high){low=Infinity;high=-Infinity}
      for(let end=0;end<=1;end++){
        const k=b.r2-(u-end*dx)**2-(w-end*dz)**2;
        if(k<=0)continue;
        const span=Math.sqrt(k);
        low=Math.min(low,end*dy-span);high=Math.max(high,end*dy+span);
      }
    }
    return high-low>epsilon?[low+oy,high+oy]:null;
  }

  function spans(part,x,z){
    let filled=[];
    for(const brush of part.ops){
      const segment=hit(brush,x,z);
      if(!segment)continue;
      const [a,b]=segment, next=[];
      for(const row of filled){
        if(row.b<=a||row.a>=b)next.push(row);
        else{
          if(a-row.a>epsilon)next.push({...row,b:a});
          if(row.b-b>epsilon)next.push({...row,a:b});
        }
      }
      if(brush.material!=="cut")next.push({a,b,brush});
      filled=next;
    }
    return filled;
  }

  function measure(scene,x,z){
    const solids=scene.parts.flatMap(p=>spans(p,x,z));
    const ends=[...new Set(solids.flatMap(s=>[s.a,s.b]))].sort((a,b)=>a-b);
    const out=[];
    for(let i=1;i<ends.length;i++){
      const a=ends[i-1],b=ends[i],mid=(a+b)/2;
      if(b-a<epsilon)continue;
      const layers=solids.filter(s=>s.a<=mid&&s.b>=mid).map(s=>s.brush);
      const last=out.at(-1);
      const key=layers.map(k=>[k.id,k.material,k.color].join("/")).join("+");
      if(last&&last.key===key)last.b=b;
      else out.push({a,b,layers,key});
    }
    return out;
  }

  // Prefer broad layers of distinct materials inside a single part. Avoid
  // presenting a tangent, a stack of decorative stripes or a joint as a core.
  function score(rows){
    const materials=new Set(), bodies=new Map();
    let solid=0,count=0;
    for(const r of rows){
      if(r.layers.length!==1||r.b-r.a<.008)continue;
      const layer=r.layers[0];
      materials.add(layer.material);
      if(!bodies.has(layer.id))bodies.set(layer.id,new Set());
      bodies.get(layer.id).add(layer.material);
      solid+=r.b-r.a;count++;
    }
    return materials.size+Math.max(0,...[...bodies.values()].map(s=>s.size))+
      Math.min(7,count)*.12+solid*.5;
  }
  function find(scene){
    const {lo,hi}=scene;
    let best={score:-1,x:(lo[0]+hi[0])/2,z:(lo[2]+hi[2])/2};
    for(let i=0;i<21;i++){
      const z=lo[2]+(hi[2]-lo[2])*(i+.5)/21;
      for(let j=0;j<57;j++){
        const x=lo[0]+(hi[0]-lo[0])*(j+.5)/57;
        const rank=score(measure(scene,x,z));
        if(rank>best.score)best={score:rank,x,z};
      }
    }
    return best;
  }
  return {prepare,measure,find,hit,spans,axes};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=Layers;
