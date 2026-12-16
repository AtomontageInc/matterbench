import * as T from './three.module.js';
const scene=new T.Scene(),camera=new T.PerspectiveCamera(45,innerWidth/innerHeight,.1,80);
const renderer=new T.WebGLRenderer({antialias:true});
renderer.setSize(innerWidth,innerHeight);
document.body.appendChild(renderer.domElement);
scene.background=new T.Color('#ffd596');
camera.position.set(6,5,8);camera.lookAt(0,1.7,0);
scene.add(new T.HemisphereLight(0xfff3dd,0x697f99,2));
const sun=new T.DirectionalLight(0xffde9c,2);
sun.position.set(6,6,6);scene.add(sun);
function shape(g,color,y,parent=scene){
 const m=new T.Mesh(g,new T.MeshStandardMaterial({color,flatShading:true}));
 m.position.y=y;parent.add(m);return m;
}
shape(new T.CylinderGeometry(21,21,.2,48),0x298190,-.62);
shape(new T.DodecahedronGeometry(3.2),0x737061,-.55).scale.y=.29;
shape(new T.CylinderGeometry(.72,1,3.8,16),0xf4e8d0,1.9);
shape(new T.CylinderGeometry(.87,.93,.7,16),0xd43824,2.4);
shape(new T.ConeGeometry(1,1,12),0xdc372a,5);
const light=new T.Group();scene.add(light);
shape(new T.CylinderGeometry(.54,.54,1,12),0xffbd3a,4.1,light);
const beam=shape(new T.BoxGeometry(4,.25,.25),0xffb21e,4.1,light);
beam.position.x=2;beam.material.emissive.set(0xffa41b);
addEventListener('keydown',e=>{if(e.key==='e')light.visible=!light.visible;if(e.key==='w')camera.translateZ(-.5);});
renderer.setAnimationLoop(t=>{light.rotation.y=t*.0015;renderer.render(scene,camera);});
