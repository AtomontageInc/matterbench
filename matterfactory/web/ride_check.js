"use strict";
// Run headlessly against the Lua oracle. The browser does not load this file.
const Ride=require("./ride.js");
const {design,inputs,trace}=JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const s=Ride.start(),parts=new Map(design.parts.map(p=>[p.id,p]));
let frame=0,poses=0,peak=0,worst="",fields=0;
function compare(name,expected,actual){
  if(actual.length!==expected.length)throw Error("truncated sample "+name);
  actual.forEach((v,j)=>{
    const error=Math.abs(expected[j]-v);
    if(!Number.isFinite(error))throw Error("invalid number");
    if(error>peak){peak=error;worst=frame+"/"+name+"/"+j}
    fields++;
  });
}
if(trace.length!==inputs.length)throw Error("incomplete rider trace");
for(const [dt,f,t,h,brake,cmd] of inputs){
  const ok=cmd?Ride.button(design,s,cmd):false;
  Ride.step(design,s,dt,f,t,h,brake);
  compare("state",trace[frame].sample,[Number(ok),Number(s.mounted),s.x,s.z,s.yaw,s.px,s.pz,
    s.speed,s.steer,s.travel,s.mounting,s.pulse,s.facing,s.step,...(design.cart?[s.amount,s.front,s.cues]:[])]);
  for(const [name,pose] of Ride.poses(design,s,parts)){
    if(name==="@yard")continue;
    compare(name,trace[frame][name],[...pose.pos,...pose.turn]);poses++;
  }
  frame++;
}
console.log(JSON.stringify({frames:frame,poses,fields,peak,worst}));
