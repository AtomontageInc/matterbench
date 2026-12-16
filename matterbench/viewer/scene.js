import * as T from './three.module.js';

// All GPU programs belong to the starter. A world supplies finite numbers and colors only.
export function makeScene(w) {
  const renderer = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  document.body.append(renderer.domElement);
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(42, 1, 0.035, 175);
  const dusk = w.palette === 'dusk',
    warm = w.palette === 'tropical';
  const fog = dusk ? 0xf9bd93 : 0xffebc8,
    sea = warm ? 0x0aa59c : dusk ? 0x386f89 : 0x167f94;
  scene.background = new T.Color(fog);
  scene.fog = new T.FogExp2(fog, 0.017);
  const hemi = new T.HemisphereLight(0xfffaf4, 0xb4c1ce, 1.77);
  const sun = new T.DirectionalLight(dusk ? 0xffba70 : 0xffebc9, 2.38);
  sun.position.set(-12, dusk ? 10 : 21, 10);
  scene.add(hemi, sun, sun.target);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  Object.assign(sun.shadow.camera, { left: -16, right: 16, top: 16, bottom: -16, near: 0.1, far: 65 });
  sun.shadow.mapSize.set(1536, 1536);
  sun.shadow.normalBias = 0.023;
  sun.shadow.bias = -0.0002;
  sun.castShadow = true;
  const sky = new T.Mesh(
    new T.SphereGeometry(114, 32, 20),
    new T.ShaderMaterial({
      side: T.BackSide,
      depthWrite: false,
      uniforms: {
        top: { value: new T.Color(dusk ? 0x655a9a : 0x438dd1) },
        base: { value: new T.Color(fog) },
      },
      vertexShader:
        'varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: `varying vec3 v;uniform vec3 top,base;
    void main(){vec3 d=normalize(v);float h=smoothstep(-.05,.55,d.y);
    float sun=length(d-normalize(vec3(-.72,.22,-.8)));
    gl_FragColor=vec4(mix(base,top,h)+vec3(1.,.72,.39)*(.09/(sun+.07)+1.-smoothstep(.059,.062,sun)),1.);
    #include <colorspace_fragment>
    }`,
    }),
  );
  scene.add(sky);
  const water = new T.Mesh(
    new T.PlaneGeometry(185, 185, 108, 108),
    new T.ShaderMaterial({
      uniforms: {
        sea: { value: new T.Color(sea) },
        haze: { value: new T.Color(fog) },
        clock: { value: 0 },
      },
      vertexShader: `varying vec2 p; varying float dist; void main(){p=position.xy;vec4 v=modelViewMatrix*vec4(position,1.);dist=length(v.xyz);gl_Position=projectionMatrix*v;}`,
      fragmentShader: `varying vec2 p; varying float dist; uniform vec3 sea,haze;uniform float clock;
    float hash(vec2 p){return fract(sin(dot(p,vec2(54.1,291.7)))*1734.66);}
    void main(){
      vec2 uv=vec2(p.x*.68+p.y*.34,p.y*3.4);
      if(abs(p.x)<8.6&&abs(p.y)<7.1&& ${w.rail?.[1] < 0 || w.parts.some((p) => p[11] === 'hatch') ? 'true' : 'false'})discard;
      float stripe=hash(vec2(floor(uv.x+.22*sin(uv.y)),floor(uv.y)));
      float v=.58+.52*(1.-smoothstep(5.,21.,length(p)))+.20*stripe;
      vec3 col=sea*v+vec3(.02,.15,.086)*(1.-smoothstep(6.,12.,length(p)));
      col+=vec3(.86,.78,.62)*step(.985,stripe)*(.5+.5*cos(p.x*3.+clock*2.7));
      col=mix(col,haze,smoothstep(14.,84.,dist)); gl_FragColor=vec4(col,1.);
      #include <colorspace_fragment>
    }`,
    }),
  );
  water.rotation.x = -Math.PI / 2;
  water.position.y = -0.795;
  scene.add(water);
  const geo = {
    box: new T.BoxGeometry(),
    cylinder: new T.CylinderGeometry(0.5, 0.5, 1, 16),
    rock: new T.DodecahedronGeometry(0.56),
    cone: new T.ConeGeometry(0.5, 1, 10),
    orb: new T.IcosahedronGeometry(0.5, 1),
    prism: new T.OctahedronGeometry(0.55),
  };
  const tr = new T.Shape();
  tr.moveTo(-0.5, -0.5);
  tr.lineTo(0.5, -0.5);
  tr.lineTo(0, 0.5);
  tr.closePath();
  geo.roof = new T.ExtrudeGeometry(tr, { depth: 1, bevelEnabled: false });
  geo.roof.translate(0, 0, -0.5);
  const mats = new Map(),
    fixed = new Map(),
    roles = {},
    train = new T.Group();
  scene.add(train);
  const lights = [];
  function material(color, role) {
    const key = color + role;
    if (!mats.has(key)) {
      let m = new T.MeshStandardMaterial({ color, flatShading: true, roughness: 0.93 });
      if (role === 'glass') {
        m.transparent = true;
        m.opacity = 0.21;
        m.depthWrite = false;
      }
      if (role === 'lamp' || role === 'gold') {
        m.emissive = new T.Color(color);
        m.emissiveIntensity = 0.88;
      }
      if (role === 'beam')
        m = new T.MeshBasicMaterial({
          color,
          opacity: 0.45,
          transparent: true,
          depthWrite: false,
          blending: T.AdditiveBlending,
        });
      mats.set(key, m);
    }
    return mats.get(key);
  }
  for (const [shape, x, y, z, a, b, c, color, ry, rx, rz, role] of w.parts) {
    const fixedRole = ['floor', 'decor', 'wall'].includes(role);
    const m = material(color, fixedRole ? 'fixed' : role);
    const obj = new T.Mesh(geo[shape], m);
    obj.scale.set(a, b, c);
    obj.position.set(x, y, z);
    obj.rotation.set(rx, ry, rz, 'YXZ');
    obj.castShadow = !['beam', 'glass', 'lamp', 'train', 'npc', 'gold'].includes(role);
    obj.receiveShadow = true;
    if (fixedRole) {
      const key = color + shape;
      if (!fixed.has(key)) fixed.set(key, []);
      obj.updateMatrix();
      fixed.get(key).push(obj);
      continue;
    }
    if (role === 'beam') {
      const pivot = new T.Group();
      pivot.position.copy(obj.position);
      obj.position.set(a / 2, 0, 0);
      obj.rotation.set(0, 0, 0);
      pivot.rotation.y = ry;
      pivot.add(obj);
      scene.add(pivot);
      const glow = new T.PointLight(color, 10, 5);
      pivot.add(glow);
      (roles.beam ??= []).push(pivot);
      continue;
    }
    (roles[role] ??= []).push(obj);
    if (role === 'lamp' && lights.length < 8) {
      const light = new T.PointLight(color, 2, 5);
      light.position.set(x, y - 0.22, z);
      scene.add(light);
      lights.push(light);
    }
    if (role === 'npc') {
      const head = new T.Mesh(geo.orb, material('#eea66d', 'skin'));
      head.position.y = 0.69;
      head.scale.set(1, 0.42, 1);
      obj.add(head);
    }
    (role === 'train' ? train : scene).add(obj);
  }
  for (const batch of fixed.values()) {
    const m = new T.InstancedMesh(batch[0].geometry, batch[0].material, batch.length);
    batch.forEach((v, i) => m.setMatrixAt(i, v.matrix));
    m.castShadow = true;
    m.receiveShadow = true;
    scene.add(m);
  }
  if (w.rail) train.position.fromArray(w.rail);
  function avatar(col) {
    const group = new T.Group();
    for (const [shape, x, y, z, a, b, c, color] of [
      ['cylinder', 0, 0.53, 0, 0.42, 0.71, 0.42, col],
      ['orb', 0, 1.08, 0, 0.46, 0.49, 0.45, '#eeb47c'],
      ['cylinder', 0, 1.3, 0, 0.52, 0.16, 0.52, INK],
      ['box', 0, 0.14, 0, 0.34, 0.29, 0.26, INK],
      ['box', 0, 0.85, 0, 0.43, 0.09, 0.43, '#fff6de'],
    ]) {
      const part = new T.Mesh(geo[shape], material(color, 'avatar'));
      part.position.set(x, y, z);
      part.scale.set(a, b, c);
      group.add(part);
    }
    scene.add(group);
    return group;
  }
  const INK = '#20354b',
    player = avatar('#e85737'),
    peer = avatar('#2495c3');
  peer.visible = false;
  function illuminate(night, on) {
    sky.visible = !night;
    scene.background.set(night ? 0x11223c : fog);
    scene.fog.color.copy(scene.background);
    water.material.uniforms.sea.value.set(night ? 0x0a2443 : sea);
    water.material.uniforms.haze.value.copy(scene.background);
    hemi.intensity = night ? 0.31 : 1.77;
    sun.intensity = night ? 0.16 : 2.38;
    for (const m of [...(roles.beam || []), ...(roles.lamp || [])]) m.visible = on;
    for (const l of lights) {
      l.visible = on;
      l.intensity = night ? 11 : 2;
    }
  }
  function resize() {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  }
  resize();
  addEventListener('resize', resize);
  function draw(t) {
    sky.position.copy(camera.position);
    water.material.uniforms.clock.value = t;
    renderer.render(scene, camera);
  }
  return { renderer, scene, camera, player, peer, roles, train, sun, illuminate, draw };
}
