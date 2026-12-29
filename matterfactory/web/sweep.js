"use strict";
// Lower-cost, offline diagnostic. The only input is one validated design over stdin.
const {sample,joint}=require("./volume.js");
const {Cells,Owners}=require("./pages.js");
const d=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const density=process.argv.includes("--fine")?128:76, turns=32;
const extended=process.argv.includes("--extended");
const {components}=sample(d,density,Cells);
const links=new Map(d.parts.map(p=>[p.id,p]));
const steps=[1,-1,1024,-1024,1048576,-1048576];
function groups(cells){
  const unseen=new Cells(Uint8Array);
  for(const key of cells.keys())unseen.set(key,1);
  const counts=[];
  const queue=new Uint32Array(cells.size);
  for(const first of unseen.keys()){
    unseen.delete(first);
    queue[0]=first;
    let tail=1;
    for(let i=0;i<tail;i++)for(const step of steps){
      if(unseen.delete(queue[i]+step))queue[tail++]=queue[i]+step;
    }
    counts.push(tail);
  }
  unseen.release();
  counts.sort((a,b)=>b-a);
  return {islands:counts.length,largest:counts[0],other:cells.size-counts[0]};
}
const support=process.argv.includes("--support")?require("./support.js").monitor(components,density,links):null;
const names=d.parts.map(p=>p.id);
const parts=Object.create(null),fixed=new Owners(names),dynamic=new Owners(names),moving=[];
const warnings=[];
for(const {p,cells} of components){
  if(support){cells.release();continue}
  const id=p.id;
  const connected=groups(cells);
  parts[id]={cells:cells.size,...connected};
  if(connected.other>10)warnings.push("Check the connections in "+id+".");
  if(p.drive[0]==="fixed"){
    for(const n of cells.keys())fixed.set(n,id);
    cells.release();
    continue;
  }
  const pivot=p.pivot.map(n=>n*density);
  const local=new Float64Array(cells.size*3);
  let i=0;
  for(const index of cells.keys()){
    for(let ax=0;ax<3;ax++)local[i++]=((index>>>(ax*10))&1023)-511.5-pivot[ax];
  }
  moving.push({p,pivot,local});
  cells.release();
}
const pairs=new Map();
let bounds=false;
let low=0,under=null,poses=0;
function test(index,state){
  poses++;
  if(support){support.inspect(index,state);return}
  dynamic.clear();
  const hits=new Map();
  for(const {p,pivot,local} of moving){
    const {turn:m,shift}=joint(p,state,density,links);
    const [a,b,c]=pivot.map((v,i)=>v+shift[i]+512);
    for(let k=0;k<local.length;k+=3){
      const x=local[k],y=local[k+1],z=local[k+2];
      const i=Math.floor(x*m[0]+y*m[3]+z*m[6]+a);
      const j=Math.floor(x*m[1]+y*m[4]+z*m[7]+b);
      const l=Math.floor(x*m[2]+y*m[5]+z*m[8]+c);
      if(extended&&j-512<low){
        low=j-512;under={part:p.id,at:index,cells:low,state};
      }
      if(i<0||j<0||l<0||i>1023||j>1023||l>1023){bounds=true;continue}
      const cell=i+1024*j+1048576*l;
      const prev=dynamic.get(cell);
      if(prev===p.id)continue;
      dynamic.set(cell,p.id);
      const other=prev||fixed.get(cell);
      if(other){
        const id=other+"/"+p.id;
        hits.set(id,(hits.get(id)||0)+1);
      }
    }
  }
  for(const [pair,count] of hits){
    const [a,b]=pair.split("/");
    const fraction=count/Math.min(parts[a].cells,parts[b].cells);
    const report=pairs.get(pair)||{pair,peak:0,poses:0};
    report.poses++;
    if(count>report.peak){
      Object.assign(report,{peak:count,at:index,fraction});
      if(extended)report.state=state;
    }
    pairs.set(pair,report);
  }
}
const quarter=Math.PI/2;
const solved=d.sorter?.map((mark,i)=>{
  const p=d.parts.find(p=>p.dial===i+1),b=p.brushes[mark-1];
  const mid=k=>b.length===10?(b[k]+b[k+3])*.5:b[k];
  return (Math.round(Math.atan2(mid(3)-p.pivot[0],mid(4)-p.pivot[1])/quarter)+4)%4*quarter;
});
const stars=d.sight?.stars.map(([id,n])=>{
  const b=links.get(id).brushes[n-1], [x,y,z]=links.get(d.sight.pan).pivot.map((p,i)=>b[i+3]-p);
  return [Math.round(Math.atan2(x,-z)*180/Math.PI/24)/2,Math.round(Math.atan2(y,Math.hypot(x,z))*180/Math.PI/18)/2];
});
for(let n=0;n<=turns;n++){
  if(stars){
    const t=n/turns,[a,e]=stars[2];
    test(n,{sight:d.sight,az:a*Math.min(1,t*3),el:e*Math.max(0,Math.min(1,t*3-1)),grant:Math.max(0,3*t-2)});
    continue;
  }
  if(solved){
    const t=n/turns;
    test(n,{spin:0,pulse:0,dials:solved.map(v=>v*Math.min(1,2*t)),
      pointer:Math.min(1,2*t),grant:Math.max(0,2*t-1)});
    continue;
  }
  const t=n/turns;
  const cycle=d.mode==="toggle"||d.mode==="index";
  const ride=d.mode==="ride";
  test(n,{
    spin:cycle?Math.PI*2*t:Math.PI*t*t,
    amount:d.cart?Math.max(0,2*t-1):ride?0:d.mode==="index"?Math.sin(4*Math.PI*t)**2:cycle?Math.min(1,t*8):t,
    travel:d.cart?Math.min(1,2*t):ride?.84*Math.PI*2*t:0,
    ...(d.cart?{front:Math.min(1,2*t)*1.066,yaw:.24*Math.min(1,2*t)}:{}),
    steer:ride?Math.sin(t*4*Math.PI):0,
    pulse:n>0&&n<=8?n/8:0
  });
}
const span={};
if(extended){
  const fire=d.parts.some(p=>p.drive[0]==="pulse");
  function add(state){
    test(poses,{spin:0,amount:0,travel:0,steer:0,pulse:0,...state});
  }
  if(stars){
    // Each of 15 stops, each edge on the two-axis grid, every possible winning bearing.
    span.combinations=15;span.grantSteps=144;
    const gaze=(az,el,grant=0)=>add({sight:d.sight,az,el,grant});
    for(let i=-2;i<=2;i++)for(let j=0;j<=2;j++){
      gaze(i/2,j/2);
      for(let k=1;k<24;k++){
        if(i<2)gaze((i+k/24)/2,j/2);
        if(j<2)gaze(i/2,(j+k/24)/2);
      }
    }
    for(const [a,e] of stars)for(let k=1;k<=144;k++)gaze(a,e,k/144);
  }else if(solved){
    // Every stopped combination and pointer station. Sample individual turns
    // while the other dials remain at their stops. A fork drops only on a win.
    span.combinations=64;span.grantSteps=144;
    for(let n=0;n<64;n++)for(const pointer of [0,.5,1]){
      add({pointer,grant:0,dials:[n&3,(n>>2)&3,n>>4].map(v=>v*quarter)});
    }
    for(let i=0;i<3;i++)for(let n=0;n<65;n++){
      const dials=solved.slice();dials[i]=Math.PI*2*(n+.5)/65;
      add({dials,grant:0,pointer:n/64});
    }
    for(const pointer of [0,.5,1])for(let n=0;n<=144;n++)add({dials:solved,pointer,grant:n/144});
  }else if(d.cart){
    // Separate the parked display stroke from forward and reverse turns.
    const base=d.parts.find(p=>p.drive[0]==="roll"&&p.pivot[0]>0).pivot[0];
    span.steering=9;span.crank=48;span.serving=144;
    for(let k=-4;k<=4;k++){
      const steer=k/4,a=steer*24*Math.PI/180;
      for(let j=0;j<48;j++){
        const travel=(j-20)*.093;
        add({steer,travel,front:travel/Math.cos(a),yaw:-travel*Math.tan(a)/base});
      }
    }
    for(const steer of [-1,0,1])for(let n=0;n<=144;n++)add({steer,amount:n/144});
  }else if(d.mode==="ride"){
    // Test steering independently of pedal phase, including full steering lock
    // and half-crank offsets on a second turn for non-concentric wheels.
    span.steering=9;span.crank=48;
    for(let k=-4;k<=4;k++){
      for(let j=0;j<48;j++){
        add({steer:k/4,travel:.84*2*Math.PI*j/48});
        if(fire||k%2===0)add({steer:k/4,travel:.84*2*Math.PI*(1+(j+.5)/48),
          pulse:fire?((j*7+Math.abs(k)*3)%17)/32:0});
      }
    }
  }else if(d.mode==="toggle"||d.mode==="index"){
    const indexed=d.mode==="index";
    const speeds=d.parts.filter(p=>p.drive[0]==="spin").map(p=>Math.abs(p.drive[2]));
    let turns=1;
    while(turns<=16&&!speeds.every(v=>Math.abs(v*turns-Math.round(v*turns))<1e-6))turns++;
    const periodic=turns<=16;
    if(!periodic)turns=Math.max(16,1/Math.min(...speeds));
    const count=Math.ceil(Math.min(520,Math.max(137,turns*65,Math.max(1,...speeds)*47)));
    span.turns=turns;span.periodic=periodic;
    // An odd sample count catches contacts between the ordinary 32-phase stops.
    for(let n=0;n<count;n++){
      const t=turns*(n+.5)/(count+(count%2===0?.37:0)),spin=Math.PI*2*t;
      add({spin,amount:indexed?Math.sin(2*spin)**2:1,pulse:fire&&n%2?n%17/32:0});
    }
    if(!indexed&&d.parts.some(p=>["wave","swing","slide"].includes(p.drive[0]))){
      // Start or coast through partial power at different phases.
      for(let i=0;i<64;i++)add({spin:(i*.61803398875%1)*2*Math.PI,amount:(i%9)/8});
    }
  }else{
    span.travelSamples=128;
    for(let n=0;n<=128;n++){
      const t=n/128;
      add({amount:t,spin:Math.PI*t*t,pulse:fire?(n*5%17)/32:0});
    }
    // Include each opening and closing stop exactly, even between ordinary frames.
    const windows=new Set();
    for(const p of d.parts)if(p.window){
      const [a,b]=p.window;
      for(let j=0;j<=16;j++)windows.add(a+(b-a)*j/16);
    }
    if(windows.size)span.windowSamples=windows.size;
    for(const t of windows)add({amount:t,spin:Math.PI*t*t});
  }
  if(fire)for(let i=0;i<=24;i++)add({pulse:i/48});
  if(low < -1)warnings.push("Check floor clearance on "+under.part+".");
}
if(support){
  console.log(JSON.stringify(support.report()));
  return;
}
if(bounds)warnings.push("Some poses extend beyond the inspection grid.");
const contacts=[...pairs.values()].sort((a,b)=>b.fraction-a.fraction);
for(const p of contacts)if((p.fraction>.04&&p.peak>8)||p.peak>=96)warnings.push("Inspect the joint "+p.pair+" for interference.");
console.log(JSON.stringify({schema:"matterfactory.sweep/1",density,poses,parts,contacts,warnings,
  ...(extended?{span,under}:{}),
  method:extended?"Additional phases, wheel and steering combinations or stroke samples. Peak contacts include the input state. Cell centres sample the rest grid. This is a finite diagnostic, not continuous collision detection.":
    "Six-neighbour groups at rest. Transformed sample centres at 33 poses across one nominal cycle or stroke, with one cue and steering sweep. Aliasing, small joints and intended contacts can affect results. Independent server checks remain separate."}));
