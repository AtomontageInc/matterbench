"use strict";
// Optional offline exhibition course. The Lua assets themselves stay independent.
const FortYard=(()=>{
  const line=5.6;
  function make(gate){
    const api=typeof module!=="undefined"&&module.exports?require("./volume.js"):Volume;
    const ride=typeof module!=="undefined"&&module.exports?require("./ride.js"):Ride;
    const parts=new Map(gate.parts.map(p=>[p.id,p]));
    const [rear,front,width]=gate.extent;
    const mesh={parts:gate.parts.map(p=>({...p,scale:2,pivot:p.pivot.map(n=>2*n)}))};
    const local={amount:0,spin:0,pulse:0,travel:0,steer:0};
    // Double the gate's size and point its front toward the approaching driver.
    function pose(poses){
      for(const p of gate.parts){
        const {turn:m,shift}=api.joint(p,local,1,parts);
        const [x,y,z]=p.pivot.map((v,k)=>(v+shift[k])*2);
        poses.set("#"+p.id,{pos:[line-z,y,x],turn:[-m[2],m[1],m[0],-m[5],m[4],m[3],-m[8],m[7],m[6]]});
      }
    }
    function clear(s){
      // Three overlapping discs along the chassis. The half-width includes
      // the mirrors. Hold back until the bolt and both leaves are clear.
      const r=s.mounted?width:.24;
      const x=s.mounted?s.x:s.px,z=s.mounted?s.z:s.pz;
      const xs=s.mounted?[r-rear,0,front-r]:[0];
      for(const u of xs){
        const a=x+Math.cos(s.yaw)*u-line,b=Math.abs(z+Math.sin(s.yaw)*u);
        if(b>3.06+r||a<-.58-r||a>1.40+r)continue;
        if(a<=.58+r&&b>=1.39-r&&b<=3.06+r)return false;
        if(b<1.46+r&&a>=-.22-r&&(local.amount<1||b>.98-r))return false;
      }
      return true;
    }
    function step(d,s,dt,f,t,heading,brake){
      if(s.mounted||s.px>1||local.amount>0)local.amount=Math.min(1,local.amount+dt*gate.rate);
      const old={x:s.x,z:s.z,px:s.px,pz:s.pz,yaw:s.yaw,travel:s.travel,step:s.step};
      ride.step(d,s,dt,f,t,heading,brake);
      if(s.mounted&&s.speed<.01&&!s.mounting&&!brake&&f<-.1){
        const distance=dt*f*1.6;
        s.yaw+=distance*t*.57;
        s.x+=Math.cos(s.yaw)*distance;s.z+=Math.sin(s.yaw)*distance;s.travel+=distance;
        s.px=s.x;s.pz=s.z;
      }
      if(!clear(s)||Math.max(Math.abs(s.x),Math.abs(s.z))>10.2){
        Object.assign(s,old,{speed:0});
      }
      // Crossing behind a tower or circling the outside of the wall does not count.
      if(s.x<=line)s.entered=false;
      if(s.mounted&&old.x<=line&&s.x>line)s.entered=local.amount===1&&Math.abs(s.z)<.98;
      if(s.entered&&s.mounted&&s.x>line+rear+1.40)s.through=true;
    }
    function reset(s){local.amount=0;s.entered=false;s.through=false}
    // Look over the stonework when a turned camera would hide the player.
    // Test the requested line of sight so a raised view cannot oscillate.
    function elevation([x,y,z],angle,pitch,distance){
      const vx=Math.cos(angle),vz=Math.sin(angle);
      const reach=distance*Math.cos(pitch);
      let result=pitch;
      for(let d=.28;d<reach;d+=.14){
        const a=x-line-vx*d,b=Math.abs(z-vz*d);
        if(a<-.66||a>1.47||b>2.91)continue;
        const beam=Math.abs(a)<.43&&b<1.38;
        const corner=(a>-.29&&b>.69&&b<1.66)||(Math.abs(a)<.66&&b>1.07);
        if(!corner&&(!beam||y+Math.tan(pitch)*d<2.02))continue;
        result=Math.max(result,Math.atan2(3.43-y,Math.max(.5,d-.92)));
      }
      return result;
    }
    function caption(s){
      if(s.through)return "Through the gate";
      if(local.amount===0)return "Ride to open";
      if(local.amount<1)return local.amount<.21?"Unlocking":"Opening";
      return "Gate open";
    }
    return {mesh,pose,step,caption,reset,elevation,moving:()=>local.amount>0&&local.amount<1};
  }
  return {make};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=FortYard;
