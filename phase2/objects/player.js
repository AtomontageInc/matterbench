// Only data primitives. No user-provided scripts, HTML, external resources or textures.
import * as T from "./three.module.js";
const view = new T.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
view.setPixelRatio(1);
view.shadowMap.enabled = true;
view.shadowMap.type = T.PCFShadowMap;
document.body.prepend(view.domElement);
const scene = new T.Scene();
scene.background = new T.Color(0xd0deea);
const camera = new T.PerspectiveCamera(43,1,0.02,65);
const ground = new T.Mesh(new T.BoxGeometry(32,0.1,32), new T.MeshStandardMaterial({color:0x989893,roughness:0.93}));
ground.position.y = -0.05;
ground.receiveShadow = true;
scene.add(ground);
const sun = new T.DirectionalLight(0xfff8ea,2.25);
sun.position.set(-5,8,4);
sun.castShadow = true;
sun.shadow.mapSize.set(1024,1024);
Object.assign(sun.shadow.camera,{left:-3,right:3,bottom:-3,top:3,near:0.1,far:25});
sun.shadow.camera.updateProjectionMatrix();
sun.shadow.normalBias = 0.002;
scene.add(sun,new T.HemisphereLight(0xfafcff,0xe3e0de,1.58));
const group = new T.Group();
scene.add(group);
const make = {
  box: args => new T.BoxGeometry(...args),
  cylinder: ([top,bottom,h]) => new T.CylinderGeometry(top,bottom,h,64),
  ring: ([radius,tube]) => new T.TorusGeometry(radius,tube,20,64).rotateX(Math.PI/2),
  sphere: ([radius]) => new T.SphereGeometry(radius,40,28)
};
const pad=document.querySelector("#walk"), overview=document.querySelector("#overview");
const controls=document.querySelector("#controls"), keys=new Set();
let x=0,z=3.8,yaw=0,pitch=-.212,mode="walk",left=null,right=null,last=0;
function reset(){
  x=0;z=3.8;yaw=0;pitch=-.212;mode="walk";
  keys.clear();left=null;right=null;
  overview.textContent="Overview";
}
function toggle(){
  mode=mode==="overview"?"walk":"overview";
  overview.textContent=mode==="overview"?"Resume":"Overview";
}
function motion(now){
  const dt=Math.max(0,Math.min(.08,(now-last)/1000));
  last=now;
  if(mode==="walk"){
    const forward=(left?.f || 0)+Number(keys.has("w"))-Number(keys.has("s"));
    const side=(left?.s || 0)+Number(keys.has("d"))-Number(keys.has("a"));
    const k=1.5*dt/Math.max(1,Math.hypot(forward,side));
    x=T.MathUtils.clamp(x+k*(side*Math.cos(yaw)-forward*Math.sin(yaw)),-5,5);
    z=T.MathUtils.clamp(z-k*(forward*Math.cos(yaw)+side*Math.sin(yaw)),-5,5);
    camera.position.set(x,1.35,z);camera.rotation.set(pitch,yaw,0,"YXZ");
  } else if(mode==="overview"){
    camera.position.set(1.7,3.8,2.6);camera.lookAt(0,.35,0);
  }
  view.render(scene,camera);
  requestAnimationFrame(motion);
}
function size(){
  view.setSize(innerWidth,innerHeight);
  camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
}
size();
addEventListener("resize",size);
addEventListener("keydown",ev=>{
  const k=ev.key.toLowerCase();
  if(!ev.repeat&&k==="r")reset();
  if(!ev.repeat&&k==="o")toggle();
  keys.add(k);
});
addEventListener("keyup",ev=>keys.delete(ev.key.toLowerCase()));
overview.onclick=toggle;
document.querySelector("#reset").onclick=reset;
pad.onpointerdown=e=>{
  if(left)return;
  pad.setPointerCapture(e.pointerId);
  left={id:e.pointerId,x:e.clientX,y:e.clientY,f:0,s:0};
};
pad.onpointermove=e=>{
  if(left?.id!==e.pointerId)return;
  left.f=T.MathUtils.clamp((left.y-e.clientY)/32,-1,1);
  left.s=T.MathUtils.clamp((e.clientX-left.x)/32,-1,1);
};
view.domElement.onpointerdown=e=>{
  if(right)return;
  view.domElement.setPointerCapture(e.pointerId);
  right={id:e.pointerId,x:e.clientX,y:e.clientY};
};
view.domElement.onpointermove=e=>{
  if(right?.id!==e.pointerId || mode!=="walk")return;
  yaw-=(e.clientX-right.x)*.006;
  pitch=T.MathUtils.clamp(pitch-(e.clientY-right.y)*.005,-1.42,1.42);
  right.x=e.clientX;right.y=e.clientY;
};
for(const name of ["pointerup","pointercancel","lostpointercapture"]){
  addEventListener(name,e=>{
    if(left?.id===e.pointerId) left=null;
    if(right?.id===e.pointerId) right=null;
  });
}
addEventListener("blur",()=>{keys.clear();left=null;right=null;});
function load(parts){
  if(group.children.length)throw Error("One object per session");
  for(const [name,shape,color,px,py,pz,...args] of parts){
    const material=new T.MeshStandardMaterial({color,roughness:.48,metalness:.06});
    const mesh=new T.Mesh(make[shape](args),material);
    mesh.name=name;mesh.position.set(px,py,pz);mesh.castShadow=mesh.receiveShadow=true;
    group.add(mesh);
  }
  scene.updateMatrixWorld(true);
  view.render(scene,camera);
}
function measure(){
  return group.children.map(m=>{
    const b=new T.Box3().setFromObject(m,true);
    const p=m.geometry.getAttribute("position");
    return {name:m.name,shape:m.geometry.type,color:"#"+m.material.color.getHexString(),lo:b.min.toArray(),
      hi:b.max.toArray(),center:m.position.toArray(),vertices:p.count,visible:m.visible};
  });
}
function frame(family){
  mode="still";controls.hidden=true;
  const poses={photo:[.02,1.49,1.97],object:[1.0,1.34,2.05],changes:[1,1.65,4.0],iteration:[1.48,1.6,2.55]};
  camera.position.set(...poses[family]);camera.lookAt(0,.47,0);
  view.render(scene,camera);
}
function rays(points){
  const ray=new T.Raycaster();
  return points.map(([x,z])=>{
    ray.set(new T.Vector3(x,4,z),new T.Vector3(0,-1,0));
    return ray.intersectObjects(group.children,false).map(h=>({y:h.point.y,name:h.object.name}));
  });
}
window.inspectObject={load,measure,frame,rays,state:()=>({x,z,yaw,pitch,mode,fingers:Number(!!left)+Number(!!right)})};
reset();requestAnimationFrame(motion);
