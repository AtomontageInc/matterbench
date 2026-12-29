"use strict";

/* Read-only instrument for inspecting the recipe. No game runtime or engine data here. */
const Volume = (()=>{
  const density=76, axes="xyz", rad=Math.PI/180;
  const stride=[1,1024,1048576];
  const coord=(index,axis)=>((index>>>(10*axis))&1023)-512;
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  const metals=new Set(["steel","bronze","gold","copper","aluminium","nickel","chromium"]);

  // Match inspection.py. Operations only write to their own part, in the original order.
  function sample(design,density=76,Grid=Map){
    if(density!==76&&density!==128)throw Error("Unsupported inspection resolution");
    let work=0,budget=0;
    const min=[Infinity,Infinity,Infinity], max=[-Infinity,-Infinity,-Infinity], materials=[];
    const components=design.parts.map(p=>{
      const cells=new Grid();
      for(const brush of p.brushes){
        const [shape,material,hex,...a]=brush;
        const isBox=shape==="box", line=shape==="rod"||shape==="bar";
        const r=a.at(-1),d=line?[a[3]-a[0],a[4]-a[1],a[5]-a[2]]:[0,0,0];
        const len=d[0]**2+d[1]**2+d[2]**2, ll=line?1/len:0;
        const lo=[],hi=[];
        for(let i=0;i<3;i++){
          const side=isBox?a[i+3]/2:shape==="rod"?r*Math.sqrt(Math.max(0,1-d[i]**2/len)):r;
          const other=line?a[i+3]:a[i];
          lo.push(Math.floor((Math.min(a[i],other)-side)*density));
          hi.push(Math.ceil((Math.max(a[i],other)+side)*density));
        }
        work+=(hi[0]-lo[0])*(hi[1]-lo[1])*(hi[2]-lo[2]);
        if(work>(density===128?22000000:5500000))throw Error("This design exceeds the preview limit.");
        if(material!=="cut"&&!materials.includes(material))materials.push(material);
        const rgb=parseInt(hex,16)|((materials.indexOf(material)+1)<<24);
        for(let iz=lo[2];iz<hi[2];iz++){
          const z=(iz+.5)/density-a[2];
          for(let iy=lo[1];iy<hi[1];iy++){
            const y=(iy+.5)/density-a[1];
            const base=(iz+512)*stride[2]+(iy+512)*stride[1]+512;
            for(let ix=lo[0];ix<hi[0];ix++){
              const x=(ix+.5)/density-a[0];
              if(isBox){
                if(Math.abs(x)*2>a[3]||Math.abs(y)*2>a[4]||Math.abs(z)*2>a[5])continue;
              }else{
                let t=(x*d[0]+y*d[1]+z*d[2])*ll;
                if(shape==="rod"&&(t<0||t>1))continue;
                t=clamp(t,0,1);
                const u=x-d[0]*t,v=y-d[1]*t,w=z-d[2]*t;
                if(u*u+v*v+w*w>r*r)continue;
              }
              if(material==="cut")cells.delete(base+ix);
              else cells.set(base+ix,rgb);
            }
          }
        }
        const cap=density===128?(Grid===Map?1180000:2800000):650000;
        if(budget+cells.size>cap)throw Error("Large inspection volume. Use the saved cutaways.");
      }
      budget+=cells.size;
      for(const pos of cells.keys())for(let i=0;i<3;i++){
        const c=coord(pos,i);
        min[i]=Math.min(c,min[i]);
        max[i]=Math.max(c+1,max[i]);
      }
      return {p,cells};
    });
    return {components,min,max,materials};
  }

  // Merge coplanar faces of the same colour, material and occlusion. Each slice gets cap faces from
  // the retained interior samples. Changing the slider never changes the source map.
  function surfaces(grid,materials,axis=-1,plane=0,isolated=0){
    const exterior=axis<0;
    const patches=[];
    const solid=i=>isolated?(grid.get(i)>>>24)===isolated:grid.has(i);
    for(let f=0;f<6;f++){
      if(!exterior&&f!==axis*2+1)continue;
      const i=f>>1,a=stride[(i+1)%3],b=stride[(i+2)%3];
      const delta=stride[i]*((f&1)?1:-1),sheet=new Map();
      for(const [pos,rgb] of grid){
        if(isolated&&(rgb>>>24)!==isolated)continue;
        const near=pos+delta;
        if(exterior){
          if(solid(near))continue;
          const shadow=Number(solid(near-a))+Number(solid(near+a))+Number(solid(near-b))+Number(solid(near+b));
          sheet.set(pos,rgb|(shadow<<29));
        }else if(coord(pos,axis)===plane&&solid(near))sheet.set(pos,rgb);
      }
      for(const start of Array.from(sheet.keys()).sort((a,b)=>a-b)){
        const value=sheet.get(start);
        if(value===undefined)continue;
        let w=1,h=1;
        while(sheet.get(start+w*a)===value)w++;
        outer:for(;;h++){
          for(let u=0;u<w;u++)if(sheet.get(start+a*u+b*h)!==value)break outer;
        }
        for(let v=0;v<h;v++)for(let u=0;u<w;u++)sheet.delete(start+a*u+b*v);
        const metal=metals.has(materials[((value>>>24)&31)-1]);
        patches.push(start,value&0xffffff,f+(metal?8:0)+16*(value>>>29),w+(h<<10));
      }
    }
    // One draw per visible part. Avoid one software renderer invocation per voxel.
    const faces=new Int32Array(patches.length*6);
    for(let i=0;i<patches.length;i+=4){
      for(let j=0;j<24;j+=4){
        for(let k=0;k<4;k++)faces[6*i+j+k]=patches[i+k];
      }
    }
    return faces;
  }

  const vertex=`#version 300 es
    precision highp float;
    precision highp int;
    layout(location=0) in ivec4 cell;
    uniform mat3 joint,camera;
    uniform vec3 pivot,offset,center;
    uniform vec2 projection;
    uniform int cut,edge;
    uniform bool cap,ocular;
    flat out vec3 shade;
    out vec3 grid;
    void main(){
      int code=cell.x;
      ivec3 xyz=ivec3(code&1023,(code>>10)&1023,(code>>20)&1023)-512;
      if(cut>=0&&xyz[cut]>edge){gl_Position=vec4(3,3,3,1);return;}
      int face=cell.z&7, axis=face/2;
      vec3 corner=vec3(xyz),norm=vec3(0);
      corner[axis]+=float(face&1);
      norm[axis]=(face&1)==1?1.0:-1.0;
      int id=gl_VertexID%6;
      if(id>2)id=id==3?2:(id==4?1:3);
      corner[(axis+1)%3]+=float((id&1)*(cell.w&1023));
      corner[(axis+2)%3]+=float(((id>>1)&1)*(cell.w>>10));
      if(cut>=0)corner[cut]=min(corner[cut],float(edge+1));
      grid=corner-norm*.01;
      vec3 location=joint*(corner-pivot)+pivot+offset-center;
      vec3 eye=camera*location,n=joint*norm;
      gl_Position=ocular?vec4(eye.xy*projection,-eye.z*1.002-1.6,-eye.z):
        vec4(eye.xy*projection,-eye.z*.0009,1);
      int c=cell.y;
      vec3 base=vec3((c>>16)&255,(c>>8)&255,c&255)/255.0;
      vec3 light=normalize(vec3(-.25,.84,.59));
      float exposure=.69+max(0.0,dot(n,light))*.51+.06*n.y;
      float cavity=1.0-.075*float(cell.z>>4);
      vec3 halfVector=normalize(light+transpose(camera)*vec3(0,0,1));
      float shine=(cell.z&8)!=0?.32:.038;
      float highlight=shine*pow(max(0.0,dot(n,halfVector)),18.0);
      shade=base*exposure*cavity+highlight;
      if(cap)shade=base;
    }`;
  const fragment=`#version 300 es
    precision highp float;
    flat in vec3 shade;
    in vec3 grid;
    uniform bool cap,ocular;
    out vec4 color;
    void main(){
      float hatch=mod(dot(floor(grid),vec3(1)),4.0);
      color=vec4(cap?mix(shade,vec3(1,.92,.72),hatch==0.0?.33:.08):shade,1);
    }
  `;
  function program(gl){
    const p=gl.createProgram();
    function add(which,src){
      const shader=gl.createShader(which);
      gl.shaderSource(shader,src);gl.compileShader(shader);
      if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
      gl.attachShader(p,shader);gl.deleteShader(shader);
    }
    add(gl.VERTEX_SHADER,vertex);
    add(gl.FRAGMENT_SHADER,fragment);
    gl.linkProgram(p);
    if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
    gl.useProgram(p);
    gl.enable(gl.DEPTH_TEST);
    gl.clearColor(240/255,237/255,228/255,1);
    return p;
  }
  function rotation(i,t){
    const c=Math.cos(t),s=Math.sin(t);
    return i===0?[1,0,0,0,c,s,0,-s,c]:i===1?[c,0,-s,0,1,0,s,0,c]:[c,s,0,-s,c,0,0,0,1];
  }
  const mul=(a,b)=>a.map((_,k)=>{
    const i=k%3,j=k-i;
    return a[i]*b[j]+a[i+3]*b[j+1]+a[i+6]*b[j+2];
  });
  function joint(p,s,density=76,parts){
    const [drive,axis,k]=p.drive,i=axes.indexOf(axis);
    let progress=s.dials?(p.dial===0?s.pointer:s.grant):s.amount;
    if(s.sight)progress=p.id===s.sight.pan?s.az:p.id===s.sight.tube?s.el:s.grant;
    const spin=s.dials&&p.dial?s.dials[p.dial-1]:s.spin;
    if(p.window){
      const [a,b]=p.window,t=Math.max(0,Math.min(1,(progress-a)/(b-a)));
      progress=t*t*(3-2*t);
    }
    const offset=(p.phase||0)*rad;
    const sine=Math.sin(s.spin+offset)-Math.sin(offset);
    const stroke=(Math.cos(offset)-Math.cos(s.spin+offset))*.5;
    const distance=s.front==null?s.travel:p.pivot[0]>0?s.front:s.travel-s.yaw*p.pivot[2];
    const angles={fixed:0,slide:0,reciprocate:0,stroke:0,spin:spin*k,roll:-distance/k,crank:-s.travel*k/.84,
      swing:progress*k*rad,wave:Math.sin(s.spin)*k*rad*s.amount,
      rock:sine*k*rad,sweep:stroke*k*rad,
      pulse:Math.sin(s.pulse*Math.PI)*k*rad,steer:s.steer*k*rad};
    let turn=rotation(i,angles[drive]);
    if(drive==="roll"&&p.pivot[0]>0)turn=mul(rotation(1,24*rad*s.steer),turn);
    const shift=[0,0,0];
    if(drive==="slide")shift[i]=progress*k*density;
    if(drive==="reciprocate")shift[i]=sine*k*density;
    if(drive==="stroke")shift[i]=stroke*k*density;
    if(p.parent){
      const parent=parts.get(p.parent);
      const inherited=joint(parent,s,density,parts);
      const m=inherited.turn;
      const rest=p.pivot.map((x,j)=>(x-parent.pivot[j])*density);
      const [x,y,z]=rest.map((v,j)=>v+shift[j]);
      for(let j=0;j<3;j++)
        shift[j]=inherited.shift[j]+m[j]*x+m[j+3]*y+m[j+6]*z-rest[j];
      turn=mul(m,turn);
    }
    return {turn,shift};
  }

  function advanceIndex(state,dt,rate){
    if(!state.active)return;
    state.progress=Math.min(1,state.progress+rate*dt);
    if(state.progress===1){
      state.turns++;
      state.slot=state.turns%4;
      state.progress=0;
      state.active=false;
    }
    const t=state.progress,f=t*t*(3-2*t);
    state.amount=Math.sin(Math.PI*f)**2;
    state.spin=(state.turns+f)*Math.PI*.5;
  }

  // Measure rotated marker centres from the same matrices used for drawing.
  // A stopped dial cannot score again until the shaft actually moves.
  function judge(parts,task,state,previousSpin){
    if(state.spin!==previousSpin)state.tracking=true;
    if(state.active||!state.tracking||state.amount!==0)return null;
    state.tracking=false;
    const errors=task.targets.map(t=>{
      const {turn:m}=joint(parts.get(t.part),state,1,parts);
      const [x,y,z]=t.offset;
      const centre=[0,1,2].map(j=>m[j]*x+m[j+3]*y+m[j+6]*z);
      centre["xyz".indexOf(t.axis)]=0;
      const dot=centre.reduce((sum,c,j)=>sum+t.aim[j]*c,0);
      return Math.acos(clamp(dot/Math.hypot(...centre),-1,1));
    });
    const hit=errors.filter(e=>e<=task.limit).length;
    const win=hit===errors.length;
    state.attempts=(state.attempts||0)+1;
    state.wins=(state.wins||0)+Number(win);
    if(win)state.pulse=1;
    return {hit,win,total:errors.length,attempts:state.attempts,wins:state.wins};
  }

  function blankSort(){
    return {dials:[0,0,0],selected:0,pointer:0,grant:0,aligned:0,won:false,active:false,
      amount:0,spin:0,pulse:0,turns:0,progress:0,slot:0};
  }
  function pressSort(s,which){
    if(s.active||s.won)return false;
    if(which==="dial")s.selected=(s.selected+1)%3;
    else if(which==="turn")s.active=true;
    else return false;
    return true;
  }
  function advanceSort(parts,design,s,dt){
    const before=s.spin,turning=s.active,winner=s.won;
    const goal=s.selected*.5;
    s.pointer+=clamp(goal-s.pointer,-dt*3,dt*3);
    advanceIndex(s,dt,design.rate);
    s.dials[s.selected]+=s.spin-before;
    if(turning){
      const result=judge(parts,design.sorter,s,before);
      if(result){s.won=result.win;s.aligned=result.hit;s.pulse=0}
    }
    const start=s.grant;
    if(winner)s.grant=Math.min(1,start+dt*.54);
    return start<.57&&s.grant>=.57;
  }

  function blankSight(design){
    return {sight:design.sight,az:0,el:0,ia:0,ie:0,grant:0,found:0,stars:0,hit:0,won:false,
      amount:0,active:false,axis:"",spin:0,progress:0,pulse:0};
  }
  function pressSight(s,axis){
    if(s.active||s.won||!["pan","tilt"].includes(axis))return false;
    s.active=true;s.axis=axis;s.progress=0;s.hit=0;
    return true;
  }
  function advanceSight(parts,design,s,dt){
    if(s.won){s.grant=Math.min(1,s.grant+.54*dt);return false}
    if(!s.active)return false;
    s.progress=Math.min(1,s.progress+dt*design.rate);
    const pan=s.axis==="pan",key=pan?"ia":"ie",n=pan?8:4;
    const wave=i=>pan?1-Math.abs((i+2)%8-4)/2:1-Math.abs(i%4-2)/2;
    const t=s.progress*s.progress*(3-2*s.progress);
    s[pan?"az":"el"]=(1-t)*wave(s[key])+t*wave(s[key]+1);
    if(s.progress<1)return false;
    s.active=false;s.progress=0;s[key]=(s[key]+1)%n;
    const m=joint(parts.get(s.sight.tube),s,76,parts).turn;
    const i=s.sight.targets.findIndex(g=>g.direction.reduce((v,a,k)=>v-a*m[k+6],0)>.99999);
    s.hit=i+1;
    if(i<0||s.stars&(1<<i))return false;
    s.stars|=1<<i;s.found++;s.won=s.found===3;
    return true;
  }

  // Inspection poses are independent of live state, attempts and sound.
  function motionTracks(design){
    const labels={path:design.sight?"Launch":design.sorter?"Prize release":design.cart?"Display":({
      toggle:"Shaft turn",ride:"Wheel travel",index:"Four stops",latch:"Opening",spring:"Press"
    })[design.mode]};
    if(design.sight){labels.pan="Pan";labels.tilt="Tilt"}
    if(design.cart)labels.roll="Wheel travel";
    if(design.mode==="ride")labels.steer="Steering";
    if(design.parts.some(p=>p.drive[0]==="pulse"))labels.pulse="Cue movement";
    return labels;
  }
  function motionPose(design,track,position){
    const t=clamp(position,0,1);
    const s={spin:0,amount:0,travel:0,steer:0,pulse:0};
    if(track==="pulse"){s.pulse=1-t;return s}
    if(track==="steer"){s.steer=2*t-1;return s}
    if(design.sight){
      const g=design.sight.targets[2];
      s.sight=design.sight;s.grant=track==="path"?t:0;
      s.az=track==="pan"?t*2-1:track==="tilt"?0:g.yaw/2;
      s.el=track==="tilt"?t:track==="pan"?0:g.pitch/2;
    }else if(design.sorter){
      s.dials=design.sorter.targets.map(mark=>mark.turns*Math.PI/2);
      s.grant=t;s.pointer=1;
    }else if(design.cart&&track!=="roll"){
      s.amount=t;
    }else if(design.mode==="ride"){
      s.travel=t*2*Math.PI*.84;
      if(design.cart){s.front=s.travel;s.yaw=0}
    }else if(design.mode==="index"){
      const f=4*t%1;
      s.spin=2*Math.PI*t;s.amount=Math.sin(Math.PI*f)**2;
    }else if(design.mode==="toggle"){
      s.spin=2*Math.PI*t;s.amount=1;
    }else s.amount=t;
    return s;
  }

  function mount(canvas,design,ui){
    const sampleData=sample(design);
    const parts=new Map(design.parts.map(p=>[p.id,p]));
    const {components,min,max,materials}=sampleData;
    const gl=canvas.getContext("webgl2",{alpha:false,antialias:true,powerPreference:"low-power"});
    if(!gl)throw Error("3D inspection needs WebGL 2. Saved views and sections are available on the workbench.");
    const shader=program(gl);
    const uniforms={};
    for(const key of ["projection","ocular","camera","center","joint","pivot","offset","edge","cap","cut"])
      uniforms[key]=gl.getUniformLocation(shader,key);
    function upload(faces,existing){
      const buffer=existing||gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
      gl.bufferData(gl.ARRAY_BUFFER,faces,gl.STATIC_DRAW);
      return buffer;
    }
    function draw(buffer,count){
      if(!count)return;
      gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribIPointer(0,4,gl.INT,0,0);
      gl.drawArrays(gl.TRIANGLES,0,count);
    }
    for(const {p} of components)ui.part.add(new Option(p.id.replaceAll("_"," "),p.id));
    for(const [index,name] of materials.entries()){
      ui.material.add(new Option(name.charAt(0).toUpperCase()+name.slice(1),String(index+1)));
    }
    for(const c of components){
      c.pivot=c.p.pivot.map(n=>n*density);
      c.lo=[...max];c.hi=[...min];
      for(const index of c.cells.keys())for(let i=0;i<3;i++){
        c.lo[i]=Math.min(c.lo[i],coord(index,i));
        c.hi[i]=Math.max(c.hi[i],coord(index,i)+1);
      }
    }
    const selected=c=>!ui.part.value||ui.part.value===c.p.id;
    const mode=design.cart?"latch":design.mode,rate=design.cart?.63:design.rate;
    let looking=false;
    const blank=()=>design.sight?blankSight(design):design.sorter?blankSort():({spin:0,amount:0,travel:0,pulse:0,steer:0,active:false,progress:0,slot:0,turns:0});
    const angle=design.sight?[10,10]:design.sorter?[12,9]:design.alignment?[0,1]:[25,21];
    let state=blank(),az=angle[0],el=angle[1],zoom=1,request=0,dead=false,last=0;
    let lastFilter=-1,lastPlane="",axis=-1,edge=0;
    const lab=ui.study,tracks=motionTracks(design);
    let inspecting=false,playing=false,elapsed=0,previous=0;
    const sampleAt=t=>motionPose(design,lab.track.value,t);
    const watch=new AbortController();
    const on=(target,event,fn)=>target.addEventListener(event,fn,{signal:watch.signal});
    function cuts(){
      const isolated=Number(ui.material.value);
      axis=axes.indexOf(ui.axis.value);
      const fraction=Number(ui.depth.value)/1000;
      // A part can be far from the origin. Its midpoint should always cut
      // through its own bounding box, even while the parent carries it.
      const piece=ui.part.value?components.find(selected):null;
      const lo=(piece?piece.lo:min)[axis],hi=(piece?piece.hi:max)[axis];
      edge=clamp(Math.round(lo+(hi-lo)*fraction)-1,lo,hi-1);
      ui.mm.textContent=fraction===1?"Whole":String(Math.round((edge+1)*1000/density))+" mm";
      if(fraction===1)axis=-1;
      const key=[axis,edge,ui.part.value,isolated].join("/");
      if(key===lastPlane)return;
      let total=0;
      for(const c of components){
        if(lastFilter!==isolated){
          const faces=surfaces(c.cells,materials,-1,0,isolated);
          c.skin=upload(faces,c.skin);
          c.count=faces.length/4;
        }
        if(!selected(c))continue;
        if(axis!==-1){
          const cap=surfaces(c.cells,materials,axis,edge,isolated);
          c.cap=upload(cap,c.cap);c.cutCount=cap.length/4;
        }
        if(axis===-1&&!isolated)total+=c.cells.size;
        else for(const [index,value] of c.cells){
          if((axis<0||coord(index,axis)<=edge)&&(!isolated||(value>>>24)===isolated))total++;
        }
      }
      ui.count.textContent=total?total.toLocaleString()+" samples":"No material in selection";
      lastPlane=key;lastFilter=isolated;
    }
    // Fit the hinged parts through their stroke without following every turn of a gear.
    function frame(camera,dpr){
      const lo=[Infinity,Infinity],hi=[-Infinity,-Infinity];
      const samples=mode==="latch"||mode==="spring"?6:0;
      const follow=inspecting&&ui.part.value;
      for(const c of components){
        if(!selected(c))continue;
        const cycle=mode==="index"||mode==="toggle"&&(c.p.parent||["stroke","reciprocate","wave","slide","swing","rock","sweep"].includes(c.p.drive[0]));
        const steps=follow||c.p.drive[0]==="fixed"?0:inspecting?16:cycle?8:samples;
        for(let n=0;n<=steps;n++){
          let test={...blank(),amount:mode==="index"?n%2:cycle&&n?1:steps?n/steps:0,spin:cycle?n*Math.PI/4:0};
          if(inspecting)test=sampleAt(follow?Number(lab.seek.value)/1000:steps?n/steps:0);
          else if(design.sight&&steps){
            test.az=2*n/steps-1;test.el=(n%3)/2;test.grant=n/steps;
          }else if(design.sorter&&steps){
            test.dials=[test.spin,test.spin,test.spin];test.grant=n/steps;test.pointer=n/steps;
          }
          const {turn,shift}=joint(c.p,test,density,parts);
          const m=mul(camera,turn);
          for(let a=0;a<2;a++){
            let low=0,high=0;
            for(let i=0;i<3;i++){
              const k=3*i+a,add=camera[k]*(c.pivot[i]+shift[i])-m[k]*c.pivot[i];
              const l=m[k]*c.lo[i],h=m[k]*c.hi[i];
              low+=Math.min(l,h)+add;high+=Math.max(l,h)+add;
            }
            lo[a]=Math.min(lo[a],low);hi[a]=Math.max(hi[a],high);
          }
        }
      }
      const x=(lo[0]+hi[0])/2,y=(lo[1]+hi[1])/2;
      // Keep roof edges clear of the zoom controls on narrow portrait screens.
      const narrow=canvas.clientWidth<480&&canvas.clientHeight>=canvas.clientWidth*.9;
      const h=narrow?Math.min(canvas.height*.86,Math.max(canvas.height*.62,canvas.height-104*dpr)):canvas.height*.86;
      const size=Math.min(.86*canvas.width/(hi[0]-lo[0]),h/(hi[1]-lo[1]))*2*zoom;
      gl.uniform2f(uniforms.projection,size/canvas.width,size/canvas.height);
      gl.uniform3f(uniforms.center,camera[0]*x+camera[1]*y,camera[3]*x+camera[4]*y,camera[6]*x+camera[7]*y);
    }
    function paint(){
      const dpr=Math.min(devicePixelRatio||1,1.7,1400/(canvas.clientWidth||1));
      const w=Math.max(2,Math.round(canvas.clientWidth*dpr));
      const h=Math.max(2,Math.round(canvas.clientHeight*dpr));
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
      gl.viewport(0,0,w,h);
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      let camera=mul(rotation(0,el*rad),rotation(1,-az*rad));
      gl.uniform1i(uniforms.ocular,looking?1:0);
      if(looking){
        const tube=parts.get(state.sight.tube),m=joint(tube,state,density,parts).turn;
        camera=[m[0],m[3],m[6],m[1],m[4],m[7],m[2],m[5],m[8]];
        const lens=3.45*Math.min(w,h)*clamp(zoom,.7,2.2);
        gl.uniform2f(uniforms.projection,lens/w,lens/h);
        gl.uniform3fv(uniforms.center,tube.pivot.map((v,i)=>(v-.28*m[i+6])*density));
      }else frame(camera,dpr);
      cuts();
      gl.uniformMatrix3fv(uniforms.camera,false,camera);
      gl.uniform1i(uniforms.cut,axis);gl.uniform1i(uniforms.edge,edge);
      const pose=inspecting?sampleAt(Number(lab.seek.value)/1000):state;
      for(const c of components){
        if(!selected(c))continue;
        const {turn,shift}=joint(c.p,pose,density,parts);
        gl.uniform3fv(uniforms.pivot,c.pivot);gl.uniform3fv(uniforms.offset,shift);
        gl.uniformMatrix3fv(uniforms.joint,false,turn);
        gl.uniform1i(uniforms.cap,0);draw(c.skin,c.count);
        if(axis!==-1){gl.uniform1i(uniforms.cap,1);draw(c.cap,c.cutCount)}
      }
    }
    function redraw(){
      if(!dead&&!request)request=requestAnimationFrame(step);
    }
    function step(time){
      request=0;
      if(dead||gl.isContextLost())return;
      if(inspecting){
        if(playing){
          if(previous&&time-previous<34){redraw();return}
          if(previous)elapsed=Math.min(1000,elapsed+Math.min(95,time-previous)/6);
          previous=time;
          lab.seek.value=String(Math.round(elapsed));
          showMotion();
          if(elapsed>=1000)pauseMotion();else redraw();
        }
        paint();return;
      }
      const goal=state.active?1:0;
      const previousSpin=state.spin;
      const moving=design.sight&&state.won&&state.grant<1||design.sorter&&(state.pointer!==state.selected*.5||state.won&&state.grant<1)||goal!==state.amount||state.pulse>0||(state.active&&["ride","toggle","index"].includes(mode));
      if(moving&&last&&time-last<30){redraw();return}
      const dt=last?Math.min(.08,(time-last)/1000):1/60;
      last=moving?time:0;
      const change=dt*(mode==="toggle"?1.1:mode==="ride"?2.9:rate);
      if(design.sight){
        const signal=advanceSight(parts,design,state,dt);
        describeSight(signal);
      }else if(design.sorter){
        const signal=advanceSort(parts,design,state,dt);
        describeSort(signal);
      }else if(mode==="index"){
        const turning=state.active;
        advanceIndex(state,dt,rate);
        if(turning&&!state.active)labelIndex();
      }else state.amount+=clamp(goal-state.amount,-change,change);
      state.pulse=Math.max(0,state.pulse-dt*3);
      if(mode==="ride"){
        state.travel+=dt*Math.min(rate,1.9)*state.amount;
        state.steer=state.amount*Math.sin(state.travel*1.25)*.55;
      }else if(mode!=="index")state.spin+=rate*state.amount*dt*2*Math.PI;
      if(design.alignment){
        const score=judge(parts,design.alignment,state,previousSpin);
        if(score)ui.score(score);
      }
      ui.speed(state.amount,state.active);
      paint();
      if(moving)redraw();
    }
    function describeSight(signal=false){
      ui.action.textContent=state.active&&state.axis==="pan"?"Panning":"Pan";
      ui.cue.textContent=state.active&&state.axis==="tilt"?"Tilting":"Tilt";
      ui.action.disabled=ui.cue.disabled=state.active||state.won;
      ui.survey(state,signal);
    }
    function sightButton(key){
      if(inspecting||!pressSight(state,key))return;
      ui.engage(true,0);describeSight();redraw();
    }
    function sightView(enable){
      if(!design.sight||enable&&inspecting)return;
      looking=enable;
      ui.ocular.textContent=looking?"Outside":"Through scope";
      ui.ocular.setAttribute("aria-pressed",String(looking));
      ui.crosshair.hidden=!looking;
      if(looking){
        ui.part.value="";ui.material.value="0";ui.depth.value="1000";
        ui.part.dispatchEvent(new Event("change"));
        ui.material.dispatchEvent(new Event("change"));
        zoom=1;
      }
      redraw();
    }
    if(design.sight){
      on(ui.ocular,"click",()=>sightView(!looking));
      for(const field of [ui.depth,ui.part,ui.axis,ui.material])on(field,"input",()=>sightView(false));
    }
    function describeSort(signal=false){
      ui.action.textContent=state.won?"Solved":state.active?"Turning":"Turn";
      ui.action.disabled=ui.cue.disabled=state.active||state.won;
      ui.cue.textContent="Dial";
      ui.sort(state,signal);
    }
    function sortButton(which){
      if(inspecting)return;
      if(!pressSort(state,which))return;
      ui.engage(which==="turn",0);describeSort();redraw();
    }
    function labelIndex(){
      ui.action.textContent=state.active?"Turning":"Next · "+(state.slot+1)+"/4";
      ui.action.disabled=state.active;
    }
    function act(active){
      if(inspecting)return;
      if(design.sight){
        if(active)sightButton("pan");
        else {describeSight();redraw()}
        return;
      }
      if(design.sorter){
        if(active)sortButton("turn");
        else {describeSort();redraw()}
        return;
      }
      if(active&&design.alignment)ui.score("moving");
      if(mode==="index"){
        if(active&&!state.active)ui.engage(true,0);
        state.active=active;
        labelIndex();redraw();return;
      }
      if(active!==state.active)ui.engage(active,state.amount);
      state.active=active;
      ui.action.textContent=({latch:["Open","Close"],spring:["Hold","Release"],ride:["Pedal","Brake"],toggle:["Start","Stop"]})[mode][Number(active)];
      ui.action.setAttribute("aria-pressed",String(active));
      redraw();
    }
    const spring=mode==="spring";
    if(spring){
      on(ui.action,"pointerdown",e=>{ui.action.setPointerCapture(e.pointerId);act(true)});
      on(ui.action,"lostpointercapture",()=>act(false));
      on(ui.action,"keydown",e=>{if([" ","Enter"].includes(e.key)){e.preventDefault();act(true)}});
      on(ui.action,"keyup",()=>act(false));
      on(ui.action,"blur",()=>act(false));
    }else on(ui.action,"click",()=>act(!state.active));
    on(ui.cue,"click",()=>{if(inspecting)return;if(design.sight){sightButton("tilt");return}if(design.sorter){sortButton("dial");return}
      state.pulse=1;redraw();ui.hear()});
    const reset=()=>{
      sightView(false);state=blank();last=0;[az,el]=angle;zoom=1;
      if(design.alignment)ui.score(null);
      ui.depth.value=1000;ui.axis.value="z";ui.part.value="";ui.material.value="0";
      act(false);
    };
    on(ui.reset,"click",reset);
    if(design.sorter||design.sight)on(window,"keydown",e=>{
      if(inspecting)return;
      if(e.altKey||e.ctrlKey||e.metaKey||e.repeat||e.target.closest("select,input,textarea"))return;
      const key=e.key.toLowerCase();
      if(design.sight&&key==="o"){e.preventDefault();sightView(!looking);return}
      if(["e","j","r"].includes(key)){
        e.preventDefault();
        if(key==="r")reset();else if(design.sight)sightButton(key==="e"?"pan":"tilt");else sortButton(key==="e"?"turn":"dial");
      }
    });
    for(const el of [ui.depth,ui.part,ui.axis,ui.material])on(el,"input",redraw);
    on(ui.axis,"change",()=>{
      if(ui.depth.value==="1000")ui.depth.value="500";
      if(ui.axis.value==="x"){az=73;el=14}
      if(ui.axis.value==="y"){az=15;el=70}
      if(ui.axis.value==="z"){az=20;el=14}
      redraw();
    });
    function magnify(x){zoom=clamp(zoom*x,.4,4);redraw()}
    on(ui.out,"click",()=>magnify(.8));on(ui.in,"click",()=>magnify(1.25));
    on(canvas,"wheel",e=>{e.preventDefault();magnify(Math.exp(clamp(-e.deltaY*.002,-.2,.2)))});
    const fingers=new Map();
    const distance=()=>{const [a,b]=fingers.values();return Math.hypot(a.x-b.x,a.y-b.y)};
    on(canvas,"pointerdown",e=>{
      if(fingers.size>1)return;
      canvas.setPointerCapture(e.pointerId);fingers.set(e.pointerId,{x:e.clientX,y:e.clientY});
    });
    on(canvas,"pointermove",e=>{
      const prev=fingers.get(e.pointerId);
      if(!prev)return;
      const start=fingers.size===2?distance():0;
      fingers.set(e.pointerId,{x:e.clientX,y:e.clientY});
      if(start>0)magnify(distance()/start);
      else{
        if(looking)return;
        az-=(e.clientX-prev.x)*.46;el=clamp(el+(e.clientY-prev.y)*.45,-89.9,89.9);
        redraw();
      }
    });
    on(canvas,"lostpointercapture",e=>fingers.delete(e.pointerId));
    on(canvas,"keydown",e=>{
      if(!["ArrowUp","ArrowLeft","ArrowRight","ArrowDown"].includes(e.key))return;
      e.preventDefault();
      az+=(e.key==="ArrowLeft"?1:e.key==="ArrowRight"?-1:0)*12;
      el=clamp(el+(e.key==="ArrowUp"?1:e.key==="ArrowDown"?-1:0)*9,-89.9,89.9);redraw();
    });
    function pauseMotion(){
      previous=0;playing=false;
      lab.play.textContent=lab.seek.value==="1000"?"Replay":"Play";
      lab.play.setAttribute("aria-pressed","false");
    }
    function showMotion(){
      const t=Number(lab.seek.value)/1000,key=lab.track.value;
      const units=key==="steer"?Math.round((2*t-1)*24)+"°":
        key==="roll"||key==="path"&&mode==="ride"?(t*2*Math.PI*.84).toFixed(2)+" m":
        key==="pan"?Math.round(t*96-48)+"°":key==="tilt"?Math.round(t*36)+"°":
        key==="path"&&!design.sight&&!design.sorter&&(mode==="toggle"||mode==="index")?Math.round(t*360)+"°":
        +(100*t).toFixed(1)+"%";
      lab.readout.textContent=units;
      lab.seek.setAttribute("aria-valuetext",tracks[key]+" "+units);
      lab.minus.disabled=t===0;lab.plus.disabled=t===1;
      lab.address.hidden=true;
    }
    function study(enabled){
      inspecting=enabled;
      if(design.sight){ui.ocular.hidden=enabled;if(enabled)sightView(false)}
      last=0;pauseMotion();showMotion();
      lab.panel.hidden=!enabled;
      for(const row of lab.live)row.hidden=enabled;
      lab.toggle.setAttribute("aria-expanded",String(enabled));
      lab.toggle.textContent=enabled?"Back to controls":"Inspect motion";
      lab.halt();
      if(!enabled&&(state.active||state.amount>0))ui.engage(state.active,state.amount);
      redraw();
    }
    function openPose(value){
      if(!value)return;
      const q=new URLSearchParams(value);
      const n=(name,a,b,fallback)=>{
        if(!q.has(name)||q.get(name)==="")return fallback;
        const x=Number(q.get(name));
        return Number.isFinite(x)?clamp(x,a,b):fallback;
      };
      if(!q.has("at"))return;
      if(Object.hasOwn(tracks,q.get("track")))lab.track.value=q.get("track");
      lab.seek.value=String(Math.round(n("at",0,1000,500)));
      const part=q.get("part"),material=q.get("material");
      if(part&&parts.has(part))ui.part.value=part;
      if(material&&materials.includes(material))ui.material.value=String(materials.indexOf(material)+1);
      const plane=q.get("axis");
      if(plane&&plane.length===1&&"xyz".includes(plane))ui.axis.value=plane;
      ui.depth.value=String(Math.round(n("cut",0,1000,1000)));
      az=n("az",-360,360,az);el=n("el",-89.9,89.9,el);zoom=n("zoom",.4,4,1);
      study(true);
    }
    if(lab){
      for(const [key,text] of Object.entries(tracks))lab.track.add(new Option(text,key));
      lab.track.disabled=lab.track.length<2;
      on(lab.toggle,"click",()=>study(!inspecting));
      on(lab.play,"click",()=>{
        if(playing){pauseMotion();return}
        elapsed=Number(lab.seek.value)%1000;
        playing=true;previous=0;
        lab.play.setAttribute("aria-pressed","true");
        lab.play.textContent="Pause";redraw();
      });
      const seek=()=>{pauseMotion();showMotion();redraw()};
      on(lab.seek,"input",seek);
      on(lab.track,"change",seek);
      for(const [target,delta] of [[lab.minus,-10],[lab.plus,10]])on(target,"click",()=>{
        lab.seek.value=String(Number(lab.seek.value)+delta);seek();
      });
      const clearAddress=()=>{lab.address.hidden=true};
      on(canvas,"pointermove",e=>{if(e.buttons)clearAddress()});
      on(canvas,"keydown",clearAddress);
      on(canvas,"wheel",clearAddress);
      for(const el of [ui.part,ui.axis,ui.material,ui.depth])on(el,"input",clearAddress);
      for(const el of [ui.in,ui.out])on(el,"click",clearAddress);
      on(lab.link,"click",()=>{
        pauseMotion();
        const q=new URLSearchParams({at:lab.seek.value});
        if(lab.track.value!=="path")q.set("track",lab.track.value);
        if(ui.part.value)q.set("part",ui.part.value);
        if(ui.material.value!=="0")q.set("material",materials[Number(ui.material.value)-1]);
        if(ui.depth.value!=="1000"){q.set("axis",ui.axis.value);q.set("cut",ui.depth.value)}
        for(const [k,v] of Object.entries({az:az%360,el,zoom}))q.set(k,String(Number(v.toFixed(5))));
        const url=new URL(location.href);
        url.hash="view-"+lab.id+"?"+q;
        lab.address.value=url.href;lab.address.hidden=false;lab.address.select();
      });
    }
    const resize=new ResizeObserver(redraw);
    resize.observe(canvas);
    act(false);if(lab)openPose(lab.bookmark);paint();
    return ()=>{
      dead=true;resize.disconnect();watch.abort();
      cancelAnimationFrame(request);
      for(const c of components){gl.deleteBuffer(c.skin);if(c.cap)gl.deleteBuffer(c.cap)}
      gl.deleteProgram(shader);
      gl.getExtension("WEBGL_lose_context")?.loseContext();
    };
  }
  return {mount,sample,joint,surfaces,advanceIndex,judge,blankSort,pressSort,advanceSort,blankSight,pressSight,advanceSight,motionTracks,motionPose};
})();

// The optional offline motion diagnostic uses exactly the same sampled cells.
if(typeof module!=="undefined"&&module.exports)module.exports=Volume;
