import * as T from 'three';
import { animals } from './animals.js';
import { land, solid, height } from './land.js';
import { PI, clamp } from './shapes.js';
import { sounds } from './audio.js';

const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
const canvas = $('canvas');
const capture = new URLSearchParams(location.search).has('capture');
function start() {
  const renderer = new T.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: false,
    powerPreference: 'high-performance',
    preserveDrawingBuffer: capture,
  });
  renderer.setPixelRatio(capture ? 1 : Math.min(1.7, devicePixelRatio));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(38, 1, 0.04, 150);
  const props = land(scene),
    sound = sounds(),
    herd = animals(scene, props, sound.play);
  const controls = new Set(),
    eye = new T.Vector3(-0.84, 1.46, 5.63);
  const modes = {
    farm: [[5.68, 5.35, 15.4], [-0.48, 1.95, -1.34], 39.5],
    herd: [[3.19, 2.74, 9.94], [-0.49, 1.32, 1.68], 43.5],
    barn: [[-1.54, 1.45, -3.96], [-2.15, 1.19, -7.42], 67],
  };
  let mode = 'farm',
    yaw = 0,
    pitch = 0,
    scale = 1,
    hold = null,
    state = null;
  const at = new T.Vector3(),
    pending = new T.Vector3();
  function view() {
    const a = innerWidth / innerHeight;
    camera.aspect = a;
    if (mode === 'walk') {
      camera.position.copy(eye);
      camera.rotation.order = 'YXZ';
      camera.rotation.set(pitch, yaw, 0);
      camera.fov = a < 0.86 ? 82 : 67;
    } else {
      const [spot, target, fov] = modes[mode];
      at.fromArray(target);
      pending.fromArray(spot).sub(at);
      if (a < 1 && mode !== 'barn') at.z += 1.03;
      const polar = new T.Spherical().setFromVector3(pending);
      polar.theta += yaw;
      polar.phi = clamp(polar.phi - pitch, 0.21, 1.502);
      polar.radius *= scale * (mode === 'barn' ? 1 : clamp(1.01 / Math.max(a, 0.5), 1, 1.35));
      camera.position.setFromSpherical(polar).add(at);
      camera.lookAt(at);
      camera.fov = fov * (1 + clamp(1.16 - a, 0, 0.7) * 0.585);
    }
    camera.updateProjectionMatrix();
  }
  function resize() {
    renderer.setSize(innerWidth, innerHeight, false);
    view();
  }
  function select(key) {
    if (mode === 'barn' && key === 'walk') eye.set(-1.55, 1.46, -5.17);
    mode = key;
    yaw = 0;
    pitch = key === 'walk' ? -0.136 : 0;
    scale = 1;
    $('.pad').hidden = mode !== 'walk';
    $('#help').textContent =
      mode === 'walk' ? 'Drag to turn · WASD to walk' : 'Drag to look · WASD to walk';
    $$('[data-camera]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.camera === key)));
    view();
  }
  function walk(dt) {
    if (!controls.size) return;
    if (mode !== 'walk') select('walk');
    const dx = Number(controls.has('d')) - Number(controls.has('a'));
    const dz = Number(controls.has('s')) - Number(controls.has('w'));
    const d = (dt * 3.07) / Math.max(1, Math.hypot(dx, dz));
    const x = eye.x + d * (dx * Math.cos(yaw) + dz * Math.sin(yaw)),
      z = eye.z + d * (-dx * Math.sin(yaw) + dz * Math.cos(yaw));
    if (!solid(x, eye.z)) eye.x = x;
    if (!solid(eye.x, z)) eye.z = z;
    eye.y = 1.46 + height(eye.x, eye.z);
    view();
  }
  function updateHud(next) {
    const desc = {
      waiting: 'The cow is hungry',
      approach: 'Coming to eat',
      eating: 'Eating hay',
      leaving: 'Heading to pasture',
      resting: 'The cow is full',
    };
    const mode = next.mode;
    const level = Math.ceil(next.amount * 100);
    $('#cow').textContent = desc[mode];
    $('#hay').style.width = level + '%';
    $('#level').textContent = level ? 'Hay ' + level + '%' : 'Empty trough';
    $('#meals').textContent = next.meals + (next.meals === 1 ? ' meal' : ' meals');
    $('#feed').disabled = mode !== 'waiting';
    $('#feed span').textContent =
      mode === 'waiting'
        ? 'Refill trough'
        : mode === 'approach' || mode === 'eating'
          ? 'Feeding…'
          : 'Resting…';
  }
  function step(dt) {
    const next = herd.update(dt, camera);
    if (
      !state ||
      next.mode !== state.mode ||
      next.meals !== state.meals ||
      Math.ceil(next.amount * 100) !== Math.ceil(state.amount * 100)
    ) {
      updateHud(next);
    }
    state = next;
    props.wheel.rotation.z = 0.31 + state.time * 0.2;
    props.plume.children.forEach((p, i) => {
      const t = (state.time * 0.29 + i * 0.25) % 1;
      p.position.set(t * t * 1.21, 0.17 + t * 1.89, 0.21 * Math.sin(t * 2.9));
      p.scale.setScalar(Math.sin(t * PI) * 0.581 + 0.007);
    });
    walk(dt);
  }
  function render(dt) {
    const n = Math.max(1, Math.ceil(dt * 60));
    for (let i = 0; i < n; i++) step(dt / n);
    renderer.render(scene, camera);
  }
  const movingKeys = {
    arrowup: 'w',
    arrowdown: 's',
    arrowleft: 'a',
    arrowright: 'd',
    w: 'w',
    a: 'a',
    s: 's',
    d: 'd',
  };
  const cameras = { 1: 'farm', 2: 'herd', 3: 'barn', v: 'walk' };
  function movement(key, on) {
    if (on) controls.add(key);
    else controls.delete(key);
  }
  addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.altKey || e.metaKey) return;
    const k = e.key.toLowerCase();
    if (Object.hasOwn(movingKeys, k)) {
      movement(movingKeys[k], true);
      e.preventDefault();
    }
    if (e.repeat) return;
    if (k === 'e') herd.fill();
    if (k === 'r') location.reload();
    if (Object.hasOwn(cameras, k)) select(cameras[k]);
  });
  addEventListener('keyup', (e) => {
    const k = e.key.toLowerCase();
    if (Object.hasOwn(movingKeys, k)) movement(movingKeys[k], false);
  });
  addEventListener('blur', () => controls.clear());
  for (const button of $$('[data-move]')) {
    button.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      button.setPointerCapture(e.pointerId);
      movement(button.dataset.move, true);
    });
    for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture'])
      button.addEventListener(ev, () => movement(button.dataset.move, false));
  }
  canvas.addEventListener('pointerdown', (e) => {
    canvas.setPointerCapture(e.pointerId);
    hold = { x: e.clientX, y: e.clientY, yaw, pitch };
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!hold) return;
    const walking = mode === 'walk';
    const dx = e.clientX - hold.x,
      dy = e.clientY - hold.y;
    yaw = hold.yaw - dx * 0.0063;
    pitch = clamp(hold.pitch + dy * 0.0042 * (walking ? -1 : 1), walking ? -1.15 : -1.22, 1.12);
    view();
  });
  canvas.addEventListener('lostpointercapture', () => (hold = null));
  canvas.addEventListener(
    'wheel',
    (e) => {
      if (mode === 'walk') return;
      e.preventDefault();
      scale = clamp(scale * Math.exp(0.00087 * e.deltaY), 0.41, 1.57);
      view();
    },
    { passive: false },
  );
  for (const b of $$('[data-camera]')) b.onclick = () => select(b.dataset.camera);
  $('#feed').onclick = () => herd.fill();
  $('#reset').onclick = () => location.reload();
  $('#sound').onclick = async () => {
    try {
      const on = await sound.toggle();
      $('#sound').setAttribute('aria-pressed', String(on));
      $('#sound').textContent = on ? 'Sound on' : 'Sound off';
    } catch {
      $('#sound').textContent = 'Audio unavailable';
    }
  };
  addEventListener('resize', resize);
  resize();
  render(0);
  if (capture) {
    // The test driver only advances time. Interactions still require the real input path.
    $('#hud').hidden = true;
    window.farmView = {
      advance(seconds) {
        if (!Number.isFinite(seconds) || seconds < 0 || seconds > 30)
          throw new Error('Invalid simulation step');
        render(seconds);
      },
      read() {
        const position = (o) => o.getWorldPosition(new T.Vector3()).toArray();
        const report = (o) => ({
          feet: position(o.root),
          head: position(o.head),
          nod: o.neck.rotation.x,
          leg: o.legs[0].joint.rotation.x,
        });
        return {
          cow: report(herd.cow),
          pig: report(herd.pig),
          hen: report(herd.hen),
          feed: props.hay.visible ? props.hay.scale.y : 0,
          eye: position(camera),
          camera: mode,
          meshCalls: renderer.info.render.calls,
          triangles: renderer.info.render.triangles,
        };
      },
    };
  } else {
    let last = performance.now();
    document.addEventListener('visibilitychange', () => {
      last = performance.now();
      controls.clear();
    });
    const loop = (t) => {
      const dt = Math.max(0, Math.min(0.95, (t - last) / 1000));
      last = t;
      if (!document.hidden) render(dt);
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }
  document.body.dataset.ready = 'true';
}
try {
  start();
} catch (e) {
  $('#issue').hidden = false;
  $('#hud').hidden = true;
  console.error(e.message);
}
