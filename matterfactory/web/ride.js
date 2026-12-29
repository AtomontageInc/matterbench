"use strict";
// Browser companion to MF Use, MF Motion and MF Player. Its numerical inputs,
// state and joint matrices are checked against the trusted Lua implementation.
// This preview has no access to the editor or to a model.
const Ride=(()=>{
  const {sin,cos,hypot,PI}=Math,rad=PI/180;
  const V=typeof module!=="undefined"&&module.exports?require("./volume.js"):Volume;
  const clamp=(n,a,b)=>Math.max(a,Math.min(n,b)),smooth=v=>v*v*(3-2*v);
  const approach=(v,t,step)=>v+clamp(t-v,-step,step);
  const add=([x,y,z],[u,v,w])=>[x+u,y+v,z+w];
  const sub=([x,y,z],[u,v,w])=>[x-u,y-v,z-w];
  const scale=([x,y,z],s)=>[x*s,y*s,z*s];
  const dot=([x,y,z],[u,v,w])=>x*u+y*v+z*w;
  const rot=a=>[cos(a),sin(a),0,-sin(a),cos(a),0,0,0,1];
  const yaw=a=>[cos(a),0,sin(a),0,1,0,-sin(a),0,cos(a)];
  const apply=(m,[x,y,z])=>[m[0]*x+m[3]*y+m[6]*z,m[1]*x+m[4]*y+m[7]*z,m[2]*x+m[5]*y+m[8]*z];
  const mul=(a,b)=>a.map((_,k)=>{
    const i=k%3,j=k-i;
    return a[i]*b[j]+a[i+3]*b[j+1]+a[i+6]*b[j+2];
  });
  const start=()=>({x:0,z:0,yaw:0,turn:0,steer:0,speed:0,travel:0,spin:0,amount:0,front:null,display:false,cues:0,
    mounted:false,mounting:0,px:-1.44,pz:1.55,facing:-.78,step:0,pulse:0,lx:-1.44,lz:1.55});
  const near=s=>s.mounted||(s.px-s.x)**2+(s.pz-s.z)**2<=2.15**2;
  function occupied(s,fit,x,z){
    const dx=x-s.x,dz=z-s.z;
    if(!fit?.parking)return dx*dx+dz*dz<.42**2;
    const c=cos(s.yaw),b=sin(s.yaw),i=2*(Math.floor((c*dx+b*dz)*20)+48);
    const side=(c*dz-b*dx)*1000,line=fit.parking.extent;
    return line[i]!==undefined&&side>line[i]&&side<line[i+1];
  }
  function behind(d,s){
    return (s.px-s.x)*cos(s.yaw)+(s.pz-s.z)*sin(s.yaw)<=d.seat[0]+.065&&!occupied(s,d.fit,s.px,s.pz);
  }
  function grip(d,s){
    s.px=s.x+cos(s.yaw)*d.seat[0];s.pz=s.z+sin(s.yaw)*d.seat[0];s.facing=s.yaw;
  }
  function cartButton(d,s,name){
    if(s.mounting>0||Math.abs(s.speed)>.001)return false;
    if(name==="cue"){
      if(s.pulse>=.7||s.amount>0&&s.amount<1||!s.mounted&&occupied(s,d.fit,s.px,s.pz))return false;
      s.pulse=1;s.display=!s.display;s.cues++;
    }else if(name==="use"){
      if(s.mounted){
        grip(d,s);s.speed=0;s.mounted=false;
      }else{
        if(!behind(d,s))return false;
        s.lx=s.px;s.lz=s.pz;s.mounted=true;s.mounting=1;
      }
    }else return false;
    return true;
  }
  function push(d,s,dt,forward,turn,brake){
    s.mounting=Math.max(0,s.mounting-dt/.62);
    const locked=s.mounting>0||s.display||s.amount>0,stop=locked||brake;
    s.steer=approach(s.steer,locked?0:-turn,dt*4.8);
    const goal=stop?0:Math.max(-.52,forward)*d.rate;
    s.speed=approach(s.speed,goal,dt*(stop?7:goal===0?3.4:2.45));
    const a=24*s.steer*rad,ds=dt*s.speed,dy=-ds*Math.tan(a)/d.fit.base;
    const chord=Math.abs(dy)<1e-8?ds:2*ds*sin(.5*dy)/dy;
    const x=s.x+cos(s.yaw+.5*dy)*chord,z=s.z+sin(s.yaw+.5*dy)*chord;
    if(Math.max(Math.abs(x),Math.abs(z))>10.2)s.speed=0;
    else{
      s.x=x;s.z=z;s.yaw+=dy;s.front+=ds/cos(a);s.travel+=ds;s.step+=ds*5.6;
    }
    grip(d,s);return s;
  }
  function button(d,s,name){
    if(name==="reset"){Object.assign(s,start());return true}
    if(!near(s))return false;
    if(d.cart)return cartButton(d,s,name);
    if(name==="cue"&&s.pulse<.7){s.pulse=1;return true}
    if(name!=="use"||s.mounting>0)return false;
    if(s.mounted){
      if(Math.abs(s.speed)>.38)return false;
      const at=d.fit?.parking?.exit_z??.82;
      s.mounted=false;s.speed=s.steer=0;
      s.px=s.x-sin(s.yaw)*at;s.pz=s.z+cos(s.yaw)*at;s.facing=s.yaw;
    }else{
      if(occupied(s,d.fit,s.px,s.pz))return false;
      s.lx=s.px;s.lz=s.pz;s.mounted=true;s.mounting=1;
    }
    return true;
  }
  function step(d,s,dt,forward,turn,heading,brake){
    dt=clamp(dt,0,.1);
    forward=clamp(forward,-1,1);turn=clamp(turn,-1,1);
    s.pulse=Math.max(0,s.pulse-3*dt);
    if(d.cart){
      s.front??=0;
      s.amount=approach(s.amount,s.display?1:0,.63*dt);
      if(s.mounted)return push(d,s,dt,forward,turn,brake);
    }
    if(s.mounted){
      s.mounting=Math.max(0,s.mounting-dt/.46);
      const stop=brake||forward<-.1;
      s.steer=approach(s.steer,-turn,dt*4.8);
      const target=stop||s.mounting>0?0:Math.max(0,forward)*d.rate;
      s.speed=approach(s.speed,target,dt*(stop?8.5:target>0?2.9:1.05));
      const delta=s.speed*dt,angle=s.yaw-delta*s.steer*.57;
      const x=s.x+cos(angle)*delta,z=s.z+sin(angle)*delta;
      if(Math.abs(x)>10.2||Math.abs(z)>10.2){
        s.speed=0;s.yaw-=s.steer*dt*2.35;
      }else{
        s.x=x;s.z=z;s.yaw=angle;s.travel+=delta;
      }
      s.px=s.x;s.pz=s.z;
    }else{
      const k=2.1*dt/Math.max(1,hypot(turn,forward));
      const dx=(cos(heading)*forward-sin(heading)*turn)*k;
      const dz=(sin(heading)*forward+cos(heading)*turn)*k;
      const x=s.px+dx,z=s.pz+dz;
      if(!occupied(s,d.fit,x,z)&&Math.max(Math.abs(x),Math.abs(z))<11.85){
        s.px=x;s.pz=z;
        if(Math.abs(dx)+Math.abs(dz)>.0001){
          s.facing=Math.atan2(dz,dx);s.step+=hypot(dx,dz)*5.6;
        }
      }
    }
    return s;
  }
  function aim([dx,dy,dz]){
    const span=hypot(dx,dz);
    if(span<1e-8)return rot(dy>0?PI:0);
    const x=-dz/span,z=dx/span,a=Math.atan2(span,-dy),c=cos(a),k=1-c,b=sin(a);
    return [c+x*x*k,z*b,x*z*k,-z*b,c,x*b,x*z*k,-x*b,c+z*z*k];
  }
  function elbow(delta,side){
    const d=Math.max(.0001,hypot(...delta)),forward=scale(delta,1/d);
    let bend=[-.25,-1,.46*side];
    bend=sub(bend,scale(forward,dot(bend,forward)));
    if(dot(bend,bend)<1e-9)bend=sub([1,0,0],scale(forward,forward[0]));
    const a=.315,b=.325,along=clamp((a*a-b*b+d*d)/(2*d),-a,a);
    return add(scale(forward,along),scale(bend,Math.sqrt(Math.max(0,a*a-along*along)/dot(bend,bend))));
  }
  function poses(d,s,parts){
    const out=new Map(),base=yaw(s.yaw),pos=[s.x,0,s.z];
    for(const p of d.parts){
      const {turn,shift}=V.joint(p,s,1,parts);
      out.set(p.id,{pos:add(pos,apply(base,add(p.pivot,shift))),turn:mul(base,turn)});
    }
    const ride=s.mounted&&!d.cart,q=yaw(s.mounted?s.yaw:s.facing),hop=1-s.mounting;
    const lift=smooth(clamp((hop-.18)/.64,0,1)),leap=sin(hop*PI);
    const fit=d.fit||{},seat=fit.hip||d.seat;
    let hip=[s.px,.852,s.pz],gait=s.step,weight=1,take=0;
    if(d.cart&&s.mounted){
      const walk=Math.min(1,hop/.8),origin=[s.lx,.852,s.lz],target=add(pos,apply(q,seat));
      const delta=sub(target,origin);
      hip=add(origin,scale(delta,smooth(walk)));
      weight=walk<1?Math.min(1,hypot(...delta)*3)*sin(walk*PI):Math.min(1,Math.abs(s.speed)*1.3);
      if(walk<1)gait=walk*PI*3;
      take=smooth(clamp((hop-.67)/.33,0,1));
    }
    function socket(p,point){
      const o=out.get(p.id);
      const pt=add(o.pos,apply(o.turn,sub(point,p.pivot)));
      return sub(apply(yaw(-s.yaw),sub(pt,pos)),seat);
    }
    if(ride){
      const target=add(pos,apply(q,seat)),origin=[s.lx,.852,s.lz],ahead=apply(q,[1,0,0]);
      const lead=dot(sub(target,origin),ahead)*(smooth(clamp((hop-.07)/.49,0,1))-lift);
      hip=add(add(add(origin,scale(sub(target,origin),lift)),scale(ahead,lead)),[0,leap*.525,0]);
    }
    function put(name,offset,orientation){
      out.set("@"+name,{pos:add(hip,apply(q,offset)),turn:mul(q,orientation)});
    }
    const lean=ride?-22*rad*(lift+leap):-9*rad*take,phase=-s.travel/.84+.736;
    put("pilot",[0,0,0],rot(lean));
    for(const side of [-1,1]){
      const id=side===1?"r":"l";
      let ax=.212*side*sin(gait)*weight,ay=-.762+.12*Math.max(0,side*cos(gait)-.11)*weight,z=side*.101;
      if(ride){
        let x=-.095-seat[0]+.158*cos(phase)*side,y=.431-seat[1]+.158*sin(phase)*side,w=.154*side;
        if(fit.feet){
          const foot=fit.feet[id],pt=socket(foot.body||fit.feet,foot.at),a=foot.body?0:s.travel/.84;
          const [sx,sy,sz]=foot.support,rise=Math.abs(sin(a))*sx+Math.abs(cos(a))*sy+sz;
          x=pt[0]-.024;y=pt[1]+.092+rise;w=pt[2];
        }
        const kick=sin(PI*clamp((hop-.72)/.28,0,1));
        ax=x*lift+.067*leap*leap+.126*kick*kick*clamp((.108-x)/.112,0,1);
        ay=y*lift-.762*(1-lift)+.484*leap;
        z=w*lift+z*(1-lift);
      }
      const len=Math.max(.001,hypot(ax,ay)),spread=Math.sqrt(Math.max(0,.16-len*len*.25));
      const kx=ax*.5-ay/len*spread,ky=ay*.5+ax/len*spread;
      put("thigh"+id,[0,0,z],rot(Math.atan2(kx,-ky)));
      put("shin"+id,[kx,ky,z],rot(Math.atan2(ax-kx,ky-ay)));
      put("boot"+id,[ax,ay,z],rot(0));
      const upper=apply(rot(lean),[0,.41,side*.206]);
      let reach=apply(rot(-16*rad*side*sin(gait)*weight),[.121,-.592,0]);
      if(d.cart&&s.mounted){
        const target=sub(add(sub(fit.hands[id],seat),[0,.07,0]),upper);
        reach=add(scale(reach,1-take),scale(target,take));
      }
      if(ride){
        const grip=fit.hands?socket(fit.hands,fit.hands[id]):sub([.3,1.08,.21*side],seat);
        reach=add(scale(reach,1-lift),scale(sub(add(grip,[0,.07,0]),upper),lift));
      }
      const bent=elbow(reach,side);
      put("arm"+id,upper,aim(bent));
      put("forearm"+id,add(upper,bent),aim(sub(reach,bent)));
    }
    out.set("@yard",{pos:[0,0,0],turn:rot(0)});
    return out;
  }
  return {start,step,button,near,poses,behind};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=Ride;
