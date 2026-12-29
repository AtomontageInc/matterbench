"use strict";
// Render the native recipes, articulated test rider and scaled demonstration yard.
// All drawing data comes from ordered voxel brushes. No model or remote assets.
const RideView=(()=>{
  const vertex=`#version 300 es
    precision highp float;
    precision highp int;
    layout(location=0) in ivec4 cell;
    uniform mat3 joint,camera;
    uniform vec3 pivot,offset,eye;
    uniform float size;
    uniform vec2 projection;
    uniform bool shadow;
    flat out vec3 shade;
    out float depth;
    void main(){
      int code=cell.x;
      int face=cell.z&7, axis=face/2;
      vec3 corner=vec3(ivec3(code&1023,(code>>10)&1023,(code>>20)&1023)-512);
      vec3 n=vec3(0);
      corner[axis]+=float(face&1);
      n[axis]=(face&1)==1?1.0:-1.0;
      int id=gl_VertexID%6;
      if(id>2)id=id==3?2:(id==4?1:3);
      corner[(axis+1)%3]+=float((id&1)*(cell.w&1023));
      corner[(axis+2)%3]+=float(((id>>1)&1)*(cell.w>>10));
      vec3 world=joint*(corner*size-pivot)+offset;
      vec3 light=normalize(vec3(.48,.88,.36));
      if(shadow)world-=light*(world.y/light.y);
      vec3 view=camera*(world-eye);
      depth=view.z;
      gl_Position=vec4(view.xy*projection,view.z*1.0016-.18,view.z);
      if(shadow){shade=vec3(.11,.18,.26);return;}
      int c=cell.y;
      vec3 base=vec3((c>>16)&255,(c>>8)&255,c&255)/255.0;
      n=joint*n;
      float sun=max(0.,dot(n,light));
      vec3 skylight=vec3(.70,.75,.80)+vec3(.105,.103,.08)*n.y;
      vec3 reflection=normalize(eye-world)+light;
      float shine=(cell.z&8)!=0?.33:.035;
      float highlight=shine*pow(max(0.,dot(n,normalize(reflection))),18.);
      float cavity=1.-.072*float(cell.z>>4);
      shade=(base*(skylight+vec3(.41,.37,.31)*sun)+highlight)*cavity;
    }`;
  const fragment=`#version 300 es
    precision highp float;
    flat in vec3 shade;
    in float depth;
    uniform bool shadow;
    out vec4 color;
    void main(){
      float haze=smoothstep(9.,42.,depth)*.21;
      color=vec4(mix(shade,vec3(.87,.91,.89),haze),shadow?.32:1.);
    }`;
  const clamp=(n,a,b)=>Math.max(a,Math.min(n,b));
  const {sin,cos,hypot}=Math;
  // Use the cells left after all cuts, in precisely the same coordinates
  // as the vertex shader. These eight points enclose every drawn vertex.
  function corners(cells,p){
    if(!cells.size||p.id==="yard")return [];
    const lo=[1024,1024,1024],hi=[0,0,0];
    for(const word of cells.keys())for(let i=0;i<3;i++){
      const n=(word>>>(10*i))&1023;
      lo[i]=Math.min(lo[i],n);hi[i]=Math.max(hi[i],n+1);
    }
    return Array.from({length:8},(_,k)=>lo.map((v,i)=>
      (((k>>i)&1?hi[i]:v)-512)*(p.scale||1)/76-p.pivot[i]));
  }
  // Solve the four perspective inequalities for the minimum eye distance.
  // Leave the parked vehicle behind once the player is out of boarding range.
  function framing(moving,poses,cam,view,side,up,fx,fy){
    const [x,y,z]=cam.focus;
    let distance=0;
    for(const part of moving){
      if(cam.walking&&part.id[0]!=="@")continue;
      const {pos:p,turn:q}=poses.get(part.id);
      for(const [a,b,c] of part.corners){
        const u=p[0]-x+a*q[0]+b*q[3]+c*q[6];
        const v=p[1]-y+a*q[1]+b*q[4]+c*q[7];
        const w=p[2]-z+a*q[2]+b*q[5]+c*q[8];
        const right=u*side[0]+w*side[2],top=u*up[0]+v*up[1]+w*up[2];
        const depth=u*view[0]+v*view[1]+w*view[2];
        distance=Math.max(distance,Math.max(Math.abs(right)*fx,Math.abs(top)*fy)-depth);
      }
    }
    return distance;
  }
  function renderer(canvas,d,actor,course){
    const gl=canvas.getContext("webgl2",{alpha:true,antialias:true,stencil:true,powerPreference:"low-power"});
    if(!gl)throw Error("Ride preview needs WebGL 2. Rider drawings are available on the workbench.");
    const shader=gl.createProgram();
    function attach(type,source){
      const s=gl.createShader(type);
      gl.shaderSource(s,source);gl.compileShader(s);
      if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
      gl.attachShader(shader,s);gl.deleteShader(s);
    }
    attach(gl.VERTEX_SHADER,vertex);attach(gl.FRAGMENT_SHADER,fragment);
    gl.linkProgram(shader);
    if(!gl.getProgramParameter(shader,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(shader));
    gl.useProgram(shader);
    const u={};
    for(const name of ["joint","camera","projection","eye","size","offset","pivot","shadow"])
      u[name]=gl.getUniformLocation(shader,name);
    const drawable=[];
    function upload(design,prefix){
      const {components,materials}=Volume.sample(design);
      for(const {p,cells} of components){
        const faces=Volume.surfaces(cells,materials);
        const b=gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,faces,gl.STATIC_DRAW);
        drawable.push({id:prefix+p.id,pivot:p.pivot,scale:p.scale||1,buffer:b,count:faces.length/4,
                       corners:corners(cells,p)});
        cells.clear();
      }
    }
    upload({parts:actor},"@");
    upload(d,"");
    const pad=drawable.find(p=>p.id==="@yard"),moving=drawable.filter(p=>p!==pad);
    if(course)upload(course.mesh,"#");
    const subjects=course?drawable.filter(p=>p!==pad):moving;
    gl.enableVertexAttribArray(0);
    gl.clearColor(0,0,0,0);
    gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
    function draw(part,pose){
      gl.uniformMatrix3fv(u.joint,false,pose.turn);
      gl.uniform3fv(u.offset,pose.pos);
      gl.uniform3fv(u.pivot,part.pivot);
      gl.uniform1f(u.size,part.scale/76);
      gl.bindBuffer(gl.ARRAY_BUFFER,part.buffer);
      gl.vertexAttribIPointer(0,4,gl.INT,0,0);
      gl.drawArrays(gl.TRIANGLES,0,part.count);
    }
    const parts=new Map(d.parts.map(p=>[p.id,p]));
    function paint(s,cam){
      if(gl.isContextLost())return;
      const w=canvas.clientWidth,h=canvas.clientHeight;
      if(!w||!h)return;
      const ratio=Math.min(1.6,window.devicePixelRatio||1,Math.sqrt(1000000/(w*h)));
      const width=Math.round(w*ratio),height=Math.round(h*ratio);
      if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height}
      const {angle:a,pitch:e,focus}=cam,aspect=width/height;
      const f=2.27;
      const forward=[cos(e)*cos(a),-sin(e),cos(e)*sin(a)];
      const side=[-sin(a),0,cos(a)],up=[sin(e)*cos(a),cos(e),sin(e)*sin(a)];
      const poses=Ride.poses(d,s,parts);
      if(course)course.pose(poses);
      const fit=cam.overview?37*Math.max(1,1/aspect):Math.max(
        cam.extra+Math.max(3.6,4.36/aspect),
        framing(moving,poses,cam,forward,side,up,f/aspect/.89,f/(h<440?.75:.83)));
      // Pull back at once to avoid cropping. Ease in as the leap ends.
      cam.distance=Math.max(fit,fit+((cam.distance??fit)-fit)*cam.decay);
      const distance=cam.distance/(cam.overview?1:cam.zoom);
      const eye=focus.map((v,k)=>v-forward[k]*distance);
      gl.uniform3fv(u.eye,eye);
      gl.uniformMatrix3fv(u.camera,false,[-sin(a),sin(e)*cos(a),forward[0],0,cos(e),forward[1],
                                         cos(a),sin(e)*sin(a),forward[2]]);
      gl.uniform2f(u.projection,f/aspect,f);
      gl.viewport(0,0,width,height);
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT|gl.STENCIL_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.enable(gl.STENCIL_TEST);
      gl.stencilFunc(gl.ALWAYS,1,1);
      gl.stencilOp(gl.KEEP,gl.KEEP,gl.REPLACE);
      gl.uniform1i(u.shadow,0);
      draw(pad,poses.get(pad.id));
      // One layer of projected shadow on the native pad, even where an
      // articulated limb and the vehicle cast overlapping silhouettes.
      gl.stencilFunc(gl.EQUAL,1,1);
      gl.stencilOp(gl.KEEP,gl.KEEP,gl.ZERO);
      gl.disable(gl.DEPTH_TEST);
      gl.enable(gl.BLEND);
      gl.uniform1i(u.shadow,1);
      for(const p of subjects)draw(p,poses.get(p.id));
      gl.disable(gl.STENCIL_TEST);gl.disable(gl.BLEND);
      gl.enable(gl.DEPTH_TEST);gl.uniform1i(u.shadow,0);
      for(const p of subjects)draw(p,poses.get(p.id));
    }
    function dispose(){
      for(const p of drawable)gl.deleteBuffer(p.buffer);
      gl.deleteProgram(shader);
      gl.getExtension("WEBGL_lose_context")?.loseContext();
    }
    return {paint,dispose};
  }

  function mount(root,d,stage,media,gate=null){
    const course=gate?FortYard.make(gate):null;
    const $=id=>root.querySelector("#"+id);
    const canvas=$("testTrack"),gpu=renderer(canvas,d,stage,course);
    const s=Ride.start(),watch=new AbortController();
    const on=(t,key,fn,opts={})=>t.addEventListener(key,fn,{...opts,signal:watch.signal});
    const keys=new Set(),looks=new Map();
    const loop=new Audio(),cue=new Audio(),click=new Audio();
    loop.loop=true;loop.volume=.18;cue.volume=.54;click.volume=.38;
    if(media.mechanism)loop.src=media.mechanism;
    if(media.click)click.src=media.click;
    if(media.sound)cue.src=media.sound;
    const play=snd=>{if(snd.src){snd.currentTime=0;snd.play().catch(()=>{})}};
    let sound=false,dead=false,stickID=null,brakeID=null,request=0,last=0;
    let dx=0,dy=0,overview=false,pan=0,tilt=0,zoom=1,calm=0;
    const stick=$("steerPad"),handle=$("knob"),brake=$("holdBrake");
    let cam=null;
    function camera(dt){
      const on=s.mounted;
      const narrow=course&&canvas.clientWidth<.78*canvas.clientHeight;
      const a=overview?-.89:on?s.yaw-(d.cart?1.08:course?.067:.66):course?(narrow?-.52:-.84):-1.38;
      const angle=a+pan,pitch=clamp((overview?1.09:on?(course?.17:.36):narrow?.47:.32)+tilt,.12,1.42);
      const walking=!on&&hypot(s.px-s.x,s.pz-s.z)>2.15;
      const weight=on&&d.cart?.36:on||walking?1:.27;
      const focus=overview?[0,0,0]:[s.x*(1-weight)+s.px*weight,.88,s.z*(1-weight)+s.pz*weight];
      const extra=course?(on?1.9:narrow?5.3:3.6):(on?.49:1.04);
      if(course&&!overview&&!on&&!walking){
        focus[0]+=1.32;
        if(narrow)focus[2]+=.99;
      }
      if(!cam||overview!==cam.overview)cam={angle,pitch,focus,zoom,overview,extra};
      const follow=1-Math.exp(-dt*12);
      const delta=Math.atan2(sin(angle-cam.angle),cos(angle-cam.angle));
      cam.angle+=follow*delta;
      cam.focus=focus.map((v,k)=>cam.focus[k]+follow*(v-cam.focus[k]));
      const target=course&&!overview?course.elevation(cam.focus,cam.angle,pitch,(cam.distance||6)/zoom):pitch;
      cam.pitch+=(target-cam.pitch)*follow;
      cam.zoom=zoom;cam.extra+=(extra-cam.extra)*follow;
      cam.walking=walking;cam.decay=Math.exp(-dt*5);
      return cam;
    }
    function caption(){
      const near=Ride.near(s);
      const moving=d.cart?Math.abs(s.speed)>.001:s.speed>.38;
      const back=d.cart&&Ride.behind(d,s);
      const opening=!!d.cart&&s.amount>0&&s.amount<1;
      const name=d.cart?(s.mounted?(s.mounting>0?"Gripping":moving?"Slow down":"Let go"):
        !near?"Get closer":back?"Push":"Stand behind"):
        s.mounted?(s.mounting>0?"Boarding":moving?"Slow down":"Step off"):near?"Ride":"Get closer";
      if(d.cart){
        const label=opening?(s.display?"Opening":"Closing"):s.display?"Close":"Open";
        if($("trackCue").textContent!==label)$("trackCue").textContent=label;
      }
      const use=$("board");
      if(use.textContent!==name)use.textContent=name;
      use.setAttribute("aria-disabled",String(!near||s.mounting>0||moving||!!d.cart&&!s.mounted&&!back));
      $("trackCue").setAttribute("aria-disabled",String(!near||!!d.cart&&(s.mounting>0||moving||opening)));
      const bearing=Math.atan2(s.z-s.pz,s.x-s.px)-(cam?.angle??-1.38);
      const arrow="↑↗→↘↓↙←↖"[Math.round(bearing*4/Math.PI)&7];
      const status=d.cart&&s.mounted&&(s.display||opening)?"Parked":s.mounted?`${(s.speed*3.6).toFixed(1)} km/h`:near?"On foot":
        `${arrow} Ride ${hypot(s.z-s.pz,s.x-s.px).toFixed(1)} m`;
      if($("velocity").textContent!==status)$("velocity").textContent=status;
      const range=course?course.caption(s):`${s.travel.toFixed(1)} m`;
      if($("odometer").textContent!==range)$("odometer").textContent=range;
      const v=$("trackView"),title=overview?"Follow":"Overview";
      if(v.textContent!==title)v.textContent=title;
      v.setAttribute("aria-pressed",String(overview));
      const b=brakeID!==null||keys.has("Space");
      if(brake.dataset.active!==String(b))brake.dataset.active=String(b);
      const rpm=d.cart?opening?.57:Math.min(1,Math.abs(s.speed)/2.4):Math.min(1,s.speed/5);
      if(sound&&rpm>.01&&loop.src){
        loop.playbackRate=.63+.87*rpm;
        if(loop.paused)loop.play().catch(()=>{});
      }else if(!loop.paused)loop.pause();
    }
    const redraw=()=>{if(!dead&&!request)request=requestAnimationFrame(frame)};
    function change(){calm=0;redraw()}
    function frame(time){
      request=0;
      if(dead||document.hidden){last=0;return}
      if(last&&time-last<28){redraw();return}
      const dt=last?Math.min(.08,(time-last)/1000):1/60;
      last=time;
      const key=(a,b)=>Number(keys.has(a)||keys.has(b));
      const f=clamp(dy+key("KeyW","ArrowUp")-key("KeyS","ArrowDown"),-1,1);
      const t=clamp(dx+key("KeyD","ArrowRight")-key("KeyA","ArrowLeft"),-1,1);
      const step=course?course.step:Ride.step;
      step(d,s,dt,f,t,cam?.angle??-1.38,brakeID!==null||keys.has("Space"));
      gpu.paint(s,camera(dt));
      caption();
      if(f||t||course?.moving()||s.mounting||s.speed||s.pulse||s.mounted&&s.steer||d.cart&&s.amount>0&&s.amount<1)calm=0;
      else calm+=dt;
      if(calm<.62)redraw();
      else last=0;
    }
    function stopStick(){
      dx=dy=0;handle.style.transform="";stickID=null;
    }
    function clear(){
      keys.clear();looks.clear();brakeID=null;stopStick();last=0;change();
    }
    function action(name){
      if(name==="overview"){
        overview=!overview;pan=tilt=0;zoom=1;
      }else if(name==="sound"){
        sound=!sound;
        $("trackSound").setAttribute("aria-pressed",String(sound));
        $("trackSound").textContent=sound?"Ride FX on":"Ride FX off";
        if(sound)play(click);
        else{loop.pause();cue.pause();click.pause()}
      }else if(Ride.button(d,s,name)){
        if(name==="reset"){
          if(course)course.reset(s);
          clear();overview=false;pan=tilt=0;zoom=1;cam=null;
          cue.pause();loop.pause();click.pause();
        }else if(name==="cue"){if(sound)play(cue)}
        else if(name==="use"){
          pan=tilt=0;zoom=1;
          if(sound)play(click);
        }
      }
      caption();change();
    }
    for(const [id,cmd] of Object.entries({board:"use",trackCue:"cue",trackReset:"reset",trackView:"overview",trackSound:"sound"}))
      on($(id),"click",()=>action(cmd));
    const actions={KeyE:"use",KeyO:"overview",KeyR:"reset",KeyJ:"cue",KeyM:"sound"};
    on(window,"keydown",e=>{
      if(e.metaKey||e.altKey||e.ctrlKey)return;
      if(actions[e.code]){
        e.preventDefault();if(!e.repeat)action(actions[e.code]);
      }else if(["ArrowLeft","ArrowRight","ArrowUp","ArrowDown","Space","KeyW","KeyS","KeyD","KeyA"].includes(e.code)){
        e.preventDefault();keys.add(e.code);change();
      }
    });
    on(window,"keyup",e=>{if(keys.delete(e.code))change()});
    const look=()=>{
      const [a,b]=looks.values();
      return hypot(a[0]-b[0],a[1]-b[1]);
    };
    on(canvas,"pointerdown",e=>{
      if(looks.size>=2)return;
      canvas.setPointerCapture(e.pointerId);looks.set(e.pointerId,[e.clientX,e.clientY]);
    });
    on(canvas,"pointermove",e=>{
      const prev=looks.get(e.pointerId);
      if(!prev)return;
      const size=looks.size===2?look():0;
      looks.set(e.pointerId,[e.clientX,e.clientY]);
      if(looks.size===2){
        if(size>4)zoom=clamp(zoom*look()/size,.55,1.8);
      }else{
        pan-=(e.clientX-prev[0])*.009;
        tilt=clamp(tilt+(e.clientY-prev[1])*.006,-.19,.92);
      }
      change();
    });
    on(canvas,"lostpointercapture",e=>looks.delete(e.pointerId));
    on(canvas,"wheel",e=>{e.preventDefault();zoom=clamp(zoom*Math.exp(-e.deltaY*.0011),.55,1.8);change()},{passive:false});
    function steer(e){
      if(e.pointerId!==stickID)return;
      const box=stick.getBoundingClientRect(),r=box.width*.34;
      const x=e.clientX-box.left-box.width/2,y=e.clientY-box.top-box.height/2;
      const n=Math.max(r,hypot(x,y));
      dx=x/n;dy=-y/n;
      // Leave enough room to drive straight with a thumb on a narrow phone.
      if(course&&s.mounted&&Math.abs(dy)>.12)dx=Math.sign(dx)*Math.max(0,(Math.abs(dx)-.14)/.86);
      handle.style.transform=`translate(${dx*r}px,${-dy*r}px)`;
      change();
    }
    on(stick,"pointerdown",e=>{
      if(stickID!==null)return;
      stickID=e.pointerId;stick.setPointerCapture(e.pointerId);steer(e);
    });
    on(stick,"pointermove",steer);
    on(stick,"lostpointercapture",e=>{if(e.pointerId===stickID){stopStick();change()}});
    on(brake,"pointerdown",e=>{
      if(brakeID!==null)return;
      brakeID=e.pointerId;brake.setPointerCapture(e.pointerId);change();
    });
    on(brake,"lostpointercapture",e=>{if(e.pointerId===brakeID){brakeID=null;change()}});
    on(window,"blur",clear);
    on(document,"visibilitychange",()=>{clear();if(document.hidden){loop.pause();cue.pause();click.pause()}});
    on(root,"contextmenu",e=>e.preventDefault());
    const observer=new ResizeObserver(()=>change());
    observer.observe(canvas);
    caption();change();
    return ()=>{
      dead=true;watch.abort();observer.disconnect();
      if(request)cancelAnimationFrame(request);
      for(const a of [loop,click,cue]){a.pause();a.removeAttribute("src")}
      gpu.dispose();
    };
  }
  return {mount};
})();
