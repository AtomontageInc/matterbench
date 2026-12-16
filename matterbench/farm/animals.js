// Jointed, procedurally modelled farm animals. Facing local +Z, feet at ground level.
import * as T from 'three';
import { node, piece, oval, box, dot, shade, PI, TAU, clamp } from './shapes.js';

const dark = 0x302935,
  milk = 0xfff4dd,
  hoof = 0x664638,
  muzzle = 0xffa99d,
  pink = 0xf8998a;
const black = 0x201c24;
function eyes(g, x, y, z, r) {
  const pair = [];
  for (const s of [-1, 1]) {
    const p = node(g, x * s, y, z);
    p.rotation.y = s * 0.35;
    oval(p, black, 0, 0, 0, r * 0.87, r * 1.14, r * 0.66);
    dot(p, 0xffffff, -r * 0.12, r * 0.2, r * 0.298, r * 0.26, r * 0.26, r * 0.19);
    pair.push(p);
  }
  return pair;
}
function cow(o) {
  piece(o.body, 'soft', milk, 0, 0, 0, 1.34, 1.25, 1.86);
  for (const s of [-1, 1]) {
    oval(o.body, dark, 0.631 * s, 0.14, -0.38, 0.14, 0.66, 0.72, 0.3, 0, 0.24 * s);
    oval(o.body, dark, 0.612 * s, -0.13, -0.17, 0.142, 0.42, 0.49, -0.41);
    oval(o.body, dark, 0.62 * s, 0.14, 0.46, 0.115, 0.39, 0.33, 0.31);
    oval(o.body, dark, 0.34 * s, 0.565, 0.07, 0.63, 0.15, 0.65);
  }
  const h = o.head;
  piece(h, 'soft', milk, 0, 0, 0, 1.28, 1.2, 1.12);
  oval(h, dark, -0.295, 0.16, 0.49, 0.59, 0.78, 0.197, 0, 0.29, -0.15);
  for (const s of [-1, 1]) {
    const ear = node(h, s * 0.54, 0.26, -0.1);
    oval(ear, dark, s * 0.23, 0, 0, 0.63, 0.33, 0.24, 0, 0.14 * s, s * 0.35);
    oval(ear, 0xf38783, s * 0.22, -0.018, 0.079, 0.45, 0.197, 0.114, 0, 0.14 * s, s * 0.35);
    piece(h, 'horn', 0xefc58a, 0.411 * s, 0.66, -0.018, 0.25, 0.47, 0.246, 0, 0, -0.48 * s);
    oval(h, muzzle, s * 0.435, -0.107, 0.535, 0.243, 0.12, 0.064, 0, 0.35 * s);
    o.ears.push(ear);
  }
  o.eyes = eyes(h, 0.316, 0.114, 0.566, 0.166);
  piece(h, 'soft', muzzle, 0, -0.282, 0.504, 1.13, 0.572, 0.573);
  for (const s of [-1, 1]) {
    oval(h, 0x854447, s * 0.242, -0.235, 0.789, 0.101, 0.118, 0.043, 0, 0, s * 0.14);
    dot(h, 0xfacbc0, s * 0.43, -0.34, 0.739, 0.071, 0.04, 0.019);
  }
  oval(h, 0x8e4545, 0, -0.508, 0.721, 0.148, 0.036, 0.023);
  oval(h, milk, 0, 0.535, 0.305, 0.296, 0.212, 0.445, 0.7);
  piece(h, 'ring', 0xb84423, 0, -0.58, -0.089, 1.03, 1.03, 1.7, PI / 2);
  piece(h, 'horn', 0xe8a121, 0, -0.726, 0.256, 0.218, 0.2, 0.221);
  dot(h, hoof, 0, -0.816, 0.256, 0.071, 0.071, 0.071);
  o.tail = node(o.body, 0, 0.331, -0.887);
  piece(o.tail, 'rod', milk, 0, -0.38, -0.146, 0.092, 0.818, 0.092, 0.35);
  oval(o.tail, dark, 0, -0.754, -0.27, 0.196, 0.342, 0.216);
}
function pig(o) {
  oval(o.body, 0xf7a18e, 0, 0.015, 0, 1.49, 1.18, 1.78);
  const h = o.head;
  piece(h, 'soft', pink, 0, 0, 0, 1.26, 1.06, 1.05);
  for (const s of [-1, 1]) {
    const ear = node(h, 0.38 * s, 0.42, -0.01);
    piece(ear, 'soft', pink, 0.054 * s, 0.124, 0, 0.389, 0.464, 0.207, 0.19, 0, -s * 0.425);
    piece(ear, 'soft', 0xd35e5b, 0.054 * s, 0.124, 0.088, 0.24, 0.31, 0.06, 0.19, 0, -s * 0.425);
    o.ears.push(ear);
    oval(h, 0xf0666b, s * 0.415, -0.13, 0.47, 0.29, 0.135, 0.086, 0, s * 0.48);
  }
  o.eyes = eyes(h, 0.32, 0.11, 0.5, 0.136);
  piece(h, 'soft', 0xed6c74, 0, -0.105, 0.519, 0.644, 0.415, 0.375);
  for (const s of [-1, 1]) oval(h, 0x873944, s * 0.125, -0.09, 0.699, 0.086, 0.155, 0.052);
  oval(h, 0x7d3434, 0, -0.36, 0.497, 0.13, 0.048, 0.045);
  o.tail = node(o.body, 0, 0.19, -0.839);
  piece(o.tail, 'ring', 0xe87266, 0, 0.096, -0.23, 0.359, 0.349, 0.458, 0.27);
  piece(o.tail, 'rod', pink, 0, 0, -0.12, 0.071, 0.331, 0.074, PI / 2);
}
function hen(o) {
  oval(o.body, milk, 0, 0, 0, 1.04, 1, 1.36, -0.21);
  for (let i = 0; i < 3; i++)
    oval(
      o.body,
      i === 0 ? 0xc77731 : 0xffe6b3,
      (i - 1) * 0.141,
      0.285,
      -0.564,
      0.25,
      0.82,
      0.39,
      -0.6,
      0.24 * i,
    );
  for (const side of [-1, 1]) {
    oval(o.body, 0xf7d492, 0.421 * side, 0.019, -0.05, 0.32, 0.621, 0.862, 0.18);
    oval(o.body, 0xffefd1, 0.515 * side, -0.04, -0.172, 0.163, 0.405, 0.58, 0.21);
  }
  const h = o.head;
  oval(h, 0xfff0ce, 0, 0, 0, 0.967, 0.896, 0.926);
  for (let j = 0; j < 3; j++)
    oval(h, 0xe64226, 0, 0.43, j * 0.17 - 0.18, 0.155, 0.438 - j * 0.062, 0.285, 0.12);
  o.eyes = eyes(h, 0.25, 0.044, 0.379, 0.135);
  piece(h, 'cone', 0xffa41b, 0, -0.067, 0.51, 0.337, 0.343, 0.35, PI / 2);
  oval(h, 0xe33423, 0, -0.287, 0.33, 0.179, 0.344, 0.165);
}

function animal(scene, kind, x, z, scale, angle, offset) {
  const root = node(scene, x, 0, z);
  root.rotation.y = angle;
  root.scale.setScalar(scale);
  shade(root, 0, 0.08, 2.7, 3.8, 0.019);
  const height = kind === 'cow' ? 1.115 : kind === 'pig' ? 0.91 : 0.797;
  const body = node(root, 0, height, 0);
  const neck = node(body, 0, 0.2, kind === 'hen' ? 0.28 : 0.65);
  const head = node(neck, 0, kind === 'hen' ? 0.301 : 0.045, kind === 'hen' ? 0.27 : 0.458);
  const o = {
    kind,
    root,
    body,
    neck,
    head,
    legs: [],
    eyes: [],
    ears: [],
    offset,
    angle,
    height,
    pace: 0,
    motion: 0,
  };
  ({ cow, pig, hen })[kind](o);
  const henLegs = kind === 'hen';
  for (const sign of [-1, 1])
    for (const end of henLegs ? [0] : [-1, 1]) {
      const len = height - 0.117;
      const joint = node(root, sign * (henLegs ? 0.168 : 0.437), len, end * 0.584);
      if (henLegs) {
        piece(joint, 'rod', 0xe98918, 0, -len * 0.49, 0, 0.077, len, 0.077);
        for (let j = -1; j <= 1; j++)
          dot(joint, 0xf2a525, j * 0.059, -len + 0.034, 0.094, 0.084, 0.085, 0.293, 0, j * 0.422);
      } else {
        const tone = kind === 'cow' ? milk : 0xf9a593;
        piece(joint, 'soft', tone, 0, -len * 0.36, 0, 0.353, len * 0.85, 0.37);
        piece(joint, 'soft', kind === 'cow' ? hoof : 0x9a4939, 0, -len + 0.116, 0.02, 0.307, 0.245, 0.35);
      }
      o.legs.push({ joint, phase: sign * (end === 0 ? 1 : end) });
    }
  return o;
}
function angular(v) {
  return Math.atan2(Math.sin(v), Math.cos(v));
}
function headToward(o, a, dt) {
  o.angle += clamp(angular(a - o.angle), -dt * 4, dt * 4);
  o.root.rotation.y = o.angle;
}
function move(o, x, z, dt, speed, face = 0) {
  const p = o.root.position,
    dx = x - p.x,
    dz = z - p.z,
    dist = Math.hypot(dx, dz);
  if (dist < 0.012) {
    headToward(o, face, dt);
    return Math.abs(angular(o.angle - face)) < 0.047;
  }
  const requested = Math.atan2(dx, dz);
  headToward(o, requested, dt);
  const amt = Math.min(dist, dt * speed * clamp(1.34 - Math.abs(angular(requested - o.angle)), 0, 1));
  p.x += (amt * dx) / dist;
  p.z += (amt * dz) / dist;
  o.pace += amt * (o.kind === 'hen' ? 12 : 5.8);
  o.motion = amt / Math.max(0.00001, dt * speed);
  return false;
}
function animate(o, t, dt, lower = 0) {
  const q = t + o.offset,
    phase = o.pace;
  const f = Math.sin(phase) * o.motion;
  // Lower a neck around its attachment. Leg pairs rotate in opposition.
  const bob = (1 - Math.cos(phase * 2)) * 0.031 * o.motion;
  o.body.position.y = o.height + 0.008 * Math.sin(q * 2.7) + bob;
  o.body.rotation.z = f * 0.052;
  o.body.rotation.x = 0.019 * Math.sin(q * 2.3) + lower * (o.kind === 'hen' ? 0.48 : 0.29);
  o.neck.rotation.x = 0.062 * Math.cos(q * 2.5) + f * 0.064 + lower * (o.kind === 'hen' ? 1.25 : 0.72);
  o.neck.rotation.y = (1 - lower) * 0.166 * Math.sin(q * 1.41);
  o.head.rotation.z = Math.sin(q * 0.83) * 0.046;
  o.neck.position.y = 0.2 - lower * (o.kind === 'hen' ? 0.25 : 0.228);
  if (o.tail) o.tail.rotation.z = Math.sin(q * 3.1) * 0.3;
  o.eyes.forEach((eye) => (eye.scale.y = 0.09 + 0.91 * clamp(Math.abs((q % 4.53) - 2.36) / 0.086, 0, 1)));
  o.ears.forEach((ear, i) => (ear.rotation.x = 0.135 * Math.cos(q * 3.7 + 0.51 * i) + 0.22 * f));
  o.legs.forEach(({ joint, phase }) => {
    joint.rotation.x = f * phase * 0.43;
    joint.position.y = o.height - 0.117 - Math.abs(f) * 0.048 * o.motion;
  });
  o.motion *= Math.exp(-dt * 12);
}
function graze(o, t, dt, a, b) {
  const phase = (t + o.offset) % 15;
  const target = phase < 7.5 ? a : b;
  const idle = move(o, ...target.slice(0, 2), dt, o.kind === 'hen' ? 1.28 : 0.97, target[2]);
  const motion = o.kind === 'hen' ? Math.max(0, Math.sin(t * 7.7)) : 0.77 + 0.21 * Math.sin(t * 4.8);
  o.nod = T.MathUtils.damp(
    o.nod || 0,
    idle && phase % 7.5 > 3.1 && phase % 7.5 < 6.88 ? motion : 0,
    10,
    dt,
  );
  animate(o, t, dt, o.nod);
}
export function animals(scene, farm, signal) {
  const cow = animal(scene, 'cow', -1.92, 1.55, 1.064, 0.45, 0);
  const pig = animal(scene, 'pig', -3.52, 3.88, 0.714, 0.43, 1.76);
  const hen = animal(scene, 'hen', 3.42, 3.43, 0.753, -0.49, 3.7);
  const hungry = node(cow.root, 0, 2.59, 0);
  // A tiny bowl and a loose blade of hay signal hunger without text baked into the scene.
  const bubble = oval(hungry, 0xfff8de, 0, 0, 0, 0.62, 0.56, 0.14);
  bubble.castShadow = false;
  dot(hungry, 0xfff8de, -0.13, -0.25, 0, 0.13, 0.12, 0.08).castShadow = false;
  piece(hungry, 'soft', 0x945327, 0, -0.045, 0.082, 0.347, 0.129, 0.073);
  for (let i = -1; i <= 1; i++)
    piece(hungry, 'bar', 0xe39819, i * 0.079, 0.083, 0.087, 0.045, 0.197, 0.046, 0, 0, -i * 0.38);
  let mode = 'waiting',
    duration = 0,
    amount = 0,
    meals = 0,
    played = 0,
    time = 0;
  let lower = 0;
  function change(state) {
    mode = state;
    duration = 0;
  }
  function fill() {
    if (mode !== 'waiting') return;
    amount = 1;
    change('approach');
    signal('fill');
  }
  function update(dt, cam) {
    time += dt;
    duration += dt;
    hungry.visible = mode === 'waiting';
    hungry.position.y = 2.57 + Math.sin(time * 3) * 0.06;
    hungry.quaternion.copy(cam.quaternion);
    hungry.quaternion.premultiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 1, 0), -cow.angle));
    graze(pig, time, dt, [-3.73, 3.95, 0.49], [-3.85, 1.94, 0.97]);
    graze(hen, time, dt, [3.55, 3.02, -0.56], [4.57, 2.04, -0.35]);
    let target = 0;
    if (mode === 'waiting') {
      const phase = duration % 18;
      const goal = phase < 6 ? [-1.92, 1.55, 0.45] : phase < 12 ? [-2.64, 0.01, 0.81] : [-1.48, 1.23, 0.3];
      const still = move(cow, goal[0], goal[1], dt, 0.79, goal[2]);
      if (still && phase % 6 > 3.18) target = 0.92 + 0.075 * Math.sin(time * 3.2);
    } else if (mode === 'approach') {
      if (move(cow, 1.03, 1.69, dt, 1.1, 0)) {
        change('eating');
        signal('cow');
      }
    } else if (mode === 'eating') {
      target = clamp(duration / 0.58, 0, 1) * (0.785 + 0.034 * Math.cos(duration * 7.7));
      amount = 1 - clamp((duration - 0.52) / 2.99, 0, 1);
      if (duration > 3.89) {
        amount = 0;
        change('leaving');
      }
    } else if (mode === 'leaving') {
      if (duration > 0.52 && move(cow, -1.92, 1.55, dt, 1.03, 0.45)) {
        meals++;
        change('resting');
      }
    } else if (duration > 2.95) change('waiting');
    lower = T.MathUtils.damp(lower, target, 6.1, dt);
    animate(cow, time, dt, lower);
    farm.hay.visible = amount > 0;
    farm.hay.scale.y = Math.max(0.001, amount);
    const index = Math.floor((time + 0.6) / 4.3);
    if (index > played) {
      played = index;
      signal(['cow', 'pig', 'hen'][index % 3]);
    }
    return { mode, amount, meals, x: cow.root.position.x, z: cow.root.position.z, lower, time };
  }
  return { update, fill, cow, pig, hen };
}
