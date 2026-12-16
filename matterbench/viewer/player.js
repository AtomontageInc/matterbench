import * as T from './three.module.js';
import { makeScene } from './scene.js';
import { playerLink } from './link.js';

async function start() {
  const query = new URLSearchParams(location.search);
  const id = query.get('world');
  if (id && !/^[a-z0-9._-]+$/.test(id)) throw Error('Invalid world');
  const url = id ? '../data/' + id + '/world.json' : 'world.json';
  const embedded = document.getElementById('world');
  const w = embedded ? JSON.parse(embedded.textContent) : await (await fetch(url)).json();
  const auto = query.has('capture');
  const { renderer, camera, player, peer, roles, train, sun, illuminate, draw } = makeScene(w);
  const el = (s) => document.getElementById(s);
  const has = (name) => (w.features || []).includes(name);
  const pos = player.position.fromArray(w.spawn),
    vec = (...v) => new T.Vector3(...v);
  const views = { overview: [12, 10, 16, 0, 1, 0], ground: [0, 1.56, 6, 0, 1.6, 0], ...w.views };
  const floors = w.parts.filter((p) => p[11] === 'floor'),
    walls = w.parts.filter((p) => p[11] === 'wall');
  const gems = roles.gold || [],
    pads = roles.pad || [],
    npcs = roles.npc || [];
  const origins = npcs.map((o) => o.position.clone());
  let time = 0,
    on = true,
    night = false,
    aboard = false,
    moving = false,
    atEnd = false,
    unlocked = false;
  let view = 'overview',
    yaw = 0,
    pitch = 0,
    radius = 1,
    aim = vec(),
    held = false,
    dirty = true;
  const channel = has('cooperative') ? playerLink(id) : null;
  const near = (a, b) => a.distanceTo(b) < 0.84;
  function send(op = 'update') {
    channel?.postMessage({ op, pos: pos.toArray(), items: gems.map((o) => o.visible), unlocked });
  }
  function localInteractions() {
    if (!channel) return;
    if (
      pads.length === 2 &&
      peer.visible &&
      ((near(pos, pads[0].position) && near(peer.position, pads[1].position)) ||
        (near(pos, pads[1].position) && near(peer.position, pads[0].position)))
    )
      unlocked = true;
    if (unlocked) for (const gem of gems) if (near(pos, gem.position)) gem.visible = false;
    for (const pad of pads) pad.material.emissive.set(unlocked ? 0x24714a : 0);
  }
  function ui() {
    const n = gems.filter((o) => !o.visible).length;
    el('state').textContent =
      (aboard ? (moving ? 'In transit · ' : 'Aboard · ') : '') +
      (channel
        ? (unlocked && n === gems.length ? 'Victory · ' : '') +
          (unlocked ? 'Unlocked' : 'Locked') +
          ' · ' +
          n +
          ' / ' +
          gems.length +
          ' · ' +
          (peer.visible ? '2 players' : '1 player')
        : has('toggle')
          ? on
            ? 'Light on'
            : 'Light off'
          : '');
    el('mode').textContent = view === 'walk' ? 'Overview' : 'Walk';
    dirty = true;
  }
  if (channel) {
    channel.onmessage = ({ data }) => {
      if (data.op === 'leave') {
        peer.visible = false;
        ui();
        return;
      }
      peer.visible = true;
      peer.position.fromArray(data.pos);
      if (data.op === 'reset') {
        reset();
        send();
        return;
      }
      unlocked ||= data.unlocked;
      gems.forEach((g, i) => {
        g.visible &&= data.items[i] !== false;
      });
      const old = unlocked;
      localInteractions();
      ui();
      if (data.op === 'join' || old !== unlocked) send();
    };
    send('join');
    addEventListener('pagehide', () => send('leave'));
  }
  function reset() {
    pos.fromArray(w.spawn);
    aboard = moving = atEnd = night = unlocked = false;
    on = true;
    if (w.rail) train.position.fromArray(w.rail);
    train.userData.reverse = false;
    gems.forEach((g) => (g.visible = true));
    illuminate(false, true);
    localInteractions();
    ui();
  }
  function move(dx, dz) {
    if (aboard) return;
    const x = pos.x + dx,
      z = pos.z + dz;
    const contains = (p, m) => Math.abs(x - p[1]) <= p[4] / 2 + m && Math.abs(z - p[3]) <= p[6] / 2 + m;
    const heights = floors
      .filter((p) => contains(p, 0.015))
      .map((p) => p[2] + p[5] / 2)
      .filter((h) => Math.abs(h - pos.y) < 0.305);
    if (!heights.length) return;
    const y = Math.max(...heights);
    if (
      (roles.water || []).some(
        (o) =>
          Math.abs(x - o.position.x) <= o.scale.x / 2 &&
          Math.abs(z - o.position.z) <= o.scale.z / 2 &&
          y <= o.position.y + o.scale.y / 2 &&
          y >= o.position.y - 0.5,
      )
    )
      return;
    if (walls.some((p) => contains(p, 0.095) && y + 0.08 < p[2] + p[5] / 2 && y + 1.53 > p[2] - p[5] / 2))
      return;
    pos.set(x, y, z);
    player.rotation.y = Math.atan2(dx, dz);
    localInteractions();
    send();
  }
  function setView(name) {
    if (name !== 'walk' && !views[name]) return;
    view = name;
    if (name === 'walk') {
      yaw = 0;
      pitch = 0;
      radius = 0;
    } else {
      const p = views[name];
      aim.fromArray(p, 3);
      const delta = vec().fromArray(p).sub(aim);
      radius = delta.length();
      yaw = Math.atan2(delta.x, delta.z);
      pitch = Math.asin(delta.y / radius);
    }
    ui();
  }
  function key(k) {
    if (k === 'w') move(0, -0.5);
    if (k === 's') move(0, 0.5);
    if (k === 'a') move(-0.5, 0);
    if (k === 'd') move(0.5, 0);
    if (k === 'r') {
      reset();
      send('reset');
    }
    if (k === 'v') setView(view === 'walk' ? 'overview' : 'walk');
    if (['1', '2', '3', '4'].includes(k))
      setView(['overview', 'ground', 'detail', 'interior'][Number(k) - 1]);
    if (k === 'f' && !aboard) {
      const src = roles.hatch?.find((h) => near(pos, h.position));
      const dst =
        src &&
        roles.hatch.find(
          (h) =>
            h !== src &&
            Math.abs(h.position.x - src.position.x) < 0.05 &&
            Math.abs(h.position.z - src.position.z) < 0.05 &&
            Math.abs(h.position.y - src.position.y) > 1.5,
        );
      const y = dst?.position.y - 0.04;
      if (
        dst &&
        floors.some(
          (p) =>
            Math.abs(pos.x - p[1]) <= p[4] / 2 &&
            Math.abs(pos.z - p[3]) <= p[6] / 2 &&
            Math.abs(y - p[2] - p[5] / 2) < 0.05,
        )
      ) {
        pos.y = y;
        send();
        if (!auto) {
          setView('walk');
          yaw = -Math.PI / 2;
        }
      }
    }
    if (k === 'e' && has('toggle')) on = !on;
    if (k === 'n' && has('night')) night = !night;
    if (k === 'e' && has('ride') && w.rail && roles.train?.length) {
      if (!aboard && pos.distanceTo(train.position) < 0.86) {
        aboard = true;
        pos.copy(train.position);
      } else if (aboard && !moving) {
        if (atEnd) {
          aboard = false;
          atEnd = false;
        } else {
          moving = true;
        }
      }
    }
    illuminate(night, on);
    ui();
  }
  function tick(dt) {
    time += dt;
    for (const b of roles.beam || []) b.rotation.y += dt * 1.35;
    for (const g of gems) g.rotation.y += dt * 1.73;
    npcs.forEach((o, j) => (o.position.x = origins[j].x + 1.55 * Math.sin(time + j)));
    if (moving) {
      const goal = train.position.x,
        [start, , , end] = w.rail;
      const dest = train.userData.reverse ? start : end;
      train.position.x += Math.sign(dest - goal) * Math.min(Math.abs(dest - goal), dt * 4);
      pos.copy(train.position);
      if (Math.abs(dest - train.position.x) < 0.001) {
        moving = false;
        atEnd = true;
        train.userData.reverse = !train.userData.reverse;
        ui();
      }
    }
  }
  function render() {
    player.visible = view !== 'walk' && !aboard;
    const dir = vec(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
    if (view === 'walk') {
      camera.position.copy(pos).add(vec(0, 1.46, 0));
      camera.lookAt(camera.position.clone().sub(dir));
    } else {
      camera.position.copy(aim).addScaledVector(dir, radius);
      camera.lookAt(aim);
    }
    draw(time);
    dirty = false;
  }
  const canvas = renderer.domElement;
  canvas.onpointerdown = (e) => {
    held = true;
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointerup = canvas.onpointercancel = () => (held = false);
  canvas.onpointermove = (e) => {
    if (!held) return;
    yaw -= e.movementX * 0.006;
    pitch = Math.max(-1.5, Math.min(1.5, pitch + e.movementY * 0.006));
    dirty = true;
  };
  canvas.onwheel = (e) => {
    if (view !== 'walk') radius = Math.max(1.4, Math.min(42, radius * Math.exp(0.001 * e.deltaY)));
    dirty = true;
  };
  el('goal').textContent = w.goal || 'Explore with WASD.';
  el('mode').onclick = () => key('v');
  el('full').onclick = () =>
    document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
  if (channel) {
    el('join').hidden = false;
    el('join').onclick = () => window.open(location.href, '_blank', 'noopener');
  }
  if (!roles.hatch) document.querySelector('[data-key=f]').hidden = true;
  if (!has('night')) document.querySelector('[data-key=n]').hidden = true;
  if (!has('ride') && !has('toggle')) document.querySelector('[data-key=e]').hidden = true;
  document.querySelectorAll('[data-key]').forEach((b) => (b.onclick = () => key(b.dataset.key)));
  addEventListener('keydown', (e) => {
    if (!e.altKey && !e.ctrlKey && !e.metaKey && (!e.repeat || 'wasd'.includes(e.key.toLowerCase())))
      key(e.key.toLowerCase());
  });
  setView('overview');
  illuminate(false, true);
  render();
  if (auto) {
    el('hud').hidden = true;
    // Only inspection handles and deterministic clock/camera controls. No task or grade logic.
    globalThis.runtime = {
      player,
      peer,
      train,
      roles,
      camera,
      renderer,
      sun,
      render,
      setView,
      tick,
      walls,
      floors,
    };
  } else {
    let last = performance.now();
    function frame(t) {
      const dt = Math.min(0.1, (t - last) / 1000);
      if (dirty || dt > 0.02) {
        tick(dt);
        render();
        last = t;
      }
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }
}
start();
