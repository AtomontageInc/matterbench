import * as T from 'three';
import {
  node,
  piece,
  box,
  oval,
  dot,
  beam,
  combine,
  shade,
  rand,
  range,
  pick,
  clamp,
  PI,
  TAU,
} from './shapes.js';

const cream = 0xffefcf,
  oak = 0xad6236,
  bark = 0x77412e,
  blue = 0x325464,
  red = 0xc83329,
  butter = 0xffbf50,
  leaf = 0x589538;
const walls = [];
function block(x, z, w, d) {
  walls.push([x, z, w * 0.5 + 0.22, d * 0.5 + 0.22]);
}
export function solid(x, z) {
  return (
    Math.abs(x) > 14.4 ||
    z > 10 ||
    z < -12 ||
    walls.some(([a, b, w, d]) => Math.abs(x - a) < w && Math.abs(z - b) < d)
  );
}
const smooth = (t) => {
  t = clamp(t, 0, 1);
  return t * t * (3 - 2 * t);
};
export function height(x, z) {
  const r = Math.hypot(x * 0.93, z);
  const v =
    1.5 +
    1.9 * Math.sin(x * 0.18 + Math.sin(z * 0.12)) * Math.cos(z * 0.2) +
    Math.sin(z * 0.29 + x * 0.17) * 0.8;
  return (
    smooth((r - 10) / 10) * v +
    smooth((r - 19) / 27) * (4 + 3 * Math.sin(0.11 * x + 0.7) * Math.sin(z * 0.17))
  );
}
function road(x, z) {
  return Math.min(
    Math.abs(x + 1.55 - 0.65 * Math.sin((z + 4) * 0.43)) * 1.02 + Math.max(0, -z - 4),
    Math.abs(z + 0.55 + 0.48 * Math.sin(x * 0.69)) + Math.max(0, Math.abs(x + 0.6) - 6.3),
    Math.hypot(x - 0.7, (z - 2.95) * 1.25) * 0.46,
    Math.abs(x + 8.9) + Math.max(0, z + 0.1, -z - 4.1),
  );
}
function field(scene) {
  const geometry = new T.PlaneGeometry(115, 115, 166, 166);
  geometry.rotateX(-PI / 2);
  const pos = geometry.attributes.position;
  const colors = [],
    v = new T.Color(),
    meadow = new T.Color(0x75af48),
    sunny = new T.Color(0xb9d950),
    dirt = new T.Color(0xe4b370);
  for (let i = 0; i < pos.count; i++) {
    const compress = (v) => 0.44 * v + (0.56 * v ** 3) / 57.5 ** 2;
    const x = compress(pos.getX(i)),
      z = compress(pos.getZ(i));
    pos.setX(i, x);
    pos.setZ(i, z);
    pos.setY(i, height(x, z));
    const a = clamp(
      0.42 +
        0.24 * Math.cos(x * 0.88) +
        0.18 * Math.cos(z * 1.35 + x * 0.32) +
        0.1 * Math.sin(z * 1.66 + x * 0.89) +
        0.16 * rand(),
      0,
      1,
    );
    v.copy(meadow).lerp(sunny, a);
    v.lerp(dirt, 1 - smooth((road(x, z) - 0.63 + range(-0.17, 0.17)) / 0.52));
    v.multiplyScalar(range(0.96, 1.035));
    colors.push(v.r, v.g, v.b);
  }
  geometry.setAttribute('color', new T.Float32BufferAttribute(colors, 3));
  geometry.computeVertexNormals();
  const mesh = new T.Mesh(geometry, new T.MeshLambertMaterial({ vertexColors: true }));
  mesh.receiveShadow = true;
  scene.add(mesh);
}
function skies(scene, staticRoot) {
  const sky = new T.Mesh(
    new T.SphereGeometry(105, 32, 24),
    new T.ShaderMaterial({
      side: T.BackSide,
      depthWrite: false,
      vertexShader: `varying float h;void main(){h=position.y/105.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `varying float h;void main(){vec3 a=vec3(1.,.945,.755);vec3 b=vec3(.39,.75,.93);gl_FragColor=vec4(mix(a,b,smoothstep(-.09,.32,h)),1.);}`,
    }),
  );
  scene.add(sky);
  for (let j = 0; j < 20; j++) {
    const a = (j * TAU) / 20,
      r = range(36, 55),
      x = r * Math.sin(a),
      z = r * Math.cos(a);
    const y = range(10, 18);
    for (let i = -2; i <= 2; i++) {
      const size = range(2.5, 5) * (1 - Math.abs(i) * 0.15);
      const c = dot(
        staticRoot,
        0xfffcf4,
        x + i * 2.7,
        y - 0.65 * Math.abs(i),
        z,
        1.9 * size,
        size * 0.86,
        size,
      );
      c.castShadow = false;
    }
  }
}
function tree(g, x, z, factor = 1, apple = false) {
  const y = height(x, z),
    s = factor;
  const o = node(g, x, y, z);
  o.scale.setScalar(s);
  if (apple) block(x, z, 0.55 * s, 0.55 * s);
  const trunk = pick([bark, 0x965632, 0x77432b]);
  piece(o, 'bar', trunk, 0, 1, 0, 0.4, 2.1, 0.39, 0, 0, 0.07);
  for (let i = 0; i < 4; i++) {
    const a = (TAU * i) / 4;
    beam(o, trunk, [0, 0.78, 0], [0.8 * Math.sin(a), 2.12, 0.8 * Math.cos(a)], 0.21, true);
  }
  const shade = pick([0x4f8832, 0x448749, 0x689737]);
  const crown = [
    [0, 2.86, 0, 2.45],
    [-0.82, 2.17, 0, 1.95],
    [0.94, 2.41, 0, 1.86],
    [0, 2.15, 0.72, 1.9],
    [0, 2.17, -0.87, 1.78],
  ];
  crown.forEach(([a, b, c, r], i) => {
    const t = piece(
      o,
      apple ? 'bud' : 'lump',
      i === 0 ? 0x87b935 : i === 1 ? 0x669f38 : shade,
      a,
      b,
      c,
      r,
      r * 0.91,
      r * 0.95,
      0,
      i,
    );
    if (!apple && s < 0.78) t.castShadow = false;
  });
  if (apple)
    for (let i = 0; i < 18; i++) {
      const a = (i / 18) * TAU;
      const r = range(1.13, 1.64);
      const px = Math.sin(a) * r,
        pz = Math.cos(a) * r,
        h = range(1.62, 2.88);
      beam(o, 0x4c792d, [px, h, pz], [px * 0.8, h + 0.38, pz * 0.8], 0.032, true);
      dot(o, pick([0xe33123, 0xee4e26, 0xf79320]), px, h, pz, 0.31, 0.32, 0.31);
      dot(o, 0x85ba31, px + 0.07, h + 0.17, pz, 0.2, 0.08, 0.11, 0, 0, 0.6);
    }
}
function fence(g, x1, z1, x2, z2, n) {
  for (let i = 0; i <= n; i++) {
    const x = x1 + ((x2 - x1) * i) / n,
      z = z1 + ((z2 - z1) * i) / n;
    const y = height(x, z);
    block(x, z, 0.17, 0.17);
    box(g, pick([oak, 0xb87943, 0xcf904f]), x, y + 0.54, z, 0.18, 1.13, 0.19, 0, 0, range(-0.08, 0.08));
    box(g, 0xe8b573, x, y + 1.09, z, 0.21, 0.08, 0.22);
    if (!i) continue;
    const a = x - (x2 - x1) / n,
      b = z - (z2 - z1) / n,
      u = height(a, b);
    block((x + a) * 0.5, (z + b) * 0.5, Math.abs(x - a) + 0.12, Math.abs(z - b) + 0.12);
    for (const dy of [0.4, 0.82]) {
      beam(g, 0xd19351, [x, y + dy, z], [a, u + dy, b], 0.12);
      dot(g, 0x583a26, x, y + dy, z + 0.098, 0.054, 0.054, 0.037);
    }
  }
}
function windmill(g, scene, x, z) {
  const y = height(x, z),
    o = node(g, x, y, z);
  piece(o, 'horn', cream, 0, 2.95, 0, 4.2, 7.8, 4.2);
  piece(o, 'cone', red, 0, 7, 0, 3.8, 2.75, 3.8);
  for (let i = 0; i < 3; i++) box(o, blue, 0, 1.5 + i * 1.7, 1.55 - i * 0.35, 0.46, 0.74, 0.1);
  const wheel = node(scene, x, y + 6.05, z + 2);
  for (let i = 0; i < 4; i++) {
    const blade = node(wheel);
    blade.rotation.z = PI * i * 0.5;
    box(blade, bark, 0, 1.96, 0, 0.12, 4, 0.12);
    box(blade, cream, 0.37, 2.51, 0.02, 0.69, 2.9, 0.05);
    for (let j = 0; j < 6; j++) box(blade, oak, 0.38, 1.17 + j * 0.53, 0.056, 0.8, 0.053, 0.04);
  }
  piece(wheel, 'rod', red, 0, 0, 0.15, 0.61, 0.32, 0.61, PI / 2);
  return wheel;
}
function gable(p, w, top, d, col) {
  const shape = new T.Shape();
  shape.moveTo(-w / 2, 0);
  shape.lineTo(0, top);
  shape.lineTo(w / 2, 0);
  shape.lineTo(-w / 2, 0);
  const geo = new T.ExtrudeGeometry(shape, { depth: d, bevelEnabled: false });
  piece(p, geo, col, 0, 0, -d * 0.5, 1, 1, 1);
}
function roof(o, width, rise, d, c, flash, tiles = 12) {
  const tilt = Math.atan2(rise, width / 2),
    slant = Math.hypot(rise, width / 2);
  for (const sign of [-1, 1]) {
    box(o, c, (sign * width) / 4, rise / 2, 0, slant + 0.3, 0.18, d + 0.88, 0, 0, -sign * tilt);
    for (let i = 0; i <= tiles; i++) {
      const z = ((d + 0.72) * i) / tiles - d / 2 - 0.36;
      box(o, flash, (sign * width) / 4, rise / 2 + 0.102, z, slant + 0.33, 0.052, 0.04, 0, 0, -sign * tilt);
    }
    for (const k of [-1, 1])
      box(
        o,
        cream,
        (sign * width) / 4,
        rise / 2 + 0.02,
        k * (d / 2 + 0.46),
        slant + 0.34,
        0.23,
        0.145,
        0,
        0,
        -sign * tilt,
      );
  }
  box(o, c, 0, rise + 0.07, 0, 0.22, 0.2, d + 0.94);
}
function windowFrame(g, x, y, z, w, h) {
  box(g, cream, x, y, z, w + 0.15, h + 0.18, 0.13);
  box(g, blue, x, y, z + 0.055, w, h, 0.1);
  box(g, 0x78b5bb, x - w * 0.26, y + h * 0.23, z + 0.105, w * 0.37, h * 0.33, 0.018);
  box(g, cream, x, y, z + 0.115, 0.062, h, 0.053);
  box(g, cream, x, y, z + 0.115, w, 0.061, 0.053);
  box(g, oak, x, y - h * 0.55, z + 0.05, w + 0.27, 0.1, 0.25);
}
function hay(g, x, y, z, rot = 0) {
  const o = node(g, x, y, z);
  o.rotation.y = rot;
  piece(o, 'soft', 0xe8ad27, 0, 0.35, 0, 1.27, 0.7, 0.83);
  for (const a of [-0.38, 0.38]) box(o, 0xa86821, a, 0.357, 0, 0.063, 0.723, 0.843);
  for (let j = 0; j < 15; j++)
    box(
      o,
      pick([0xffcf4b, 0xffdf62, 0xdda21b]),
      range(-0.47, 0.47),
      range(0.12, 0.59),
      0.414,
      range(0.085, 0.24),
      0.029,
      0.021,
      0,
      0,
      range(-0.18, 0.18),
    );
}
function barn(g, scene) {
  const x = -1.55,
    z = -6.4,
    d = 5.1,
    w = 6.4,
    y = 3.64,
    f = d / 2;
  const o = node(g, x, 0, z);
  const colors = [0xbd3429, 0xc33c2a, 0xd3452d, 0xc62d28, 0xdb4431];
  for (let j = 0; j < 24; j++) {
    const a = ((j - 11.5) * w) / 24;
    for (const sign of [-1, 1]) {
      const door = sign === 1 && Math.abs(a) < 1.32;
      const h = door ? 0.82 : y;
      box(o, pick(colors), a, y - h / 2, sign * f, w / 24 + 0.009, h, 0.17);
      if (!door && sign === 1)
        for (let k = 0; k < 2; k++)
          box(
            o,
            0xa22720,
            a + range(-0.08, 0.08),
            range(0.2, 3.23),
            f + 0.088,
            0.018,
            range(0.12, 0.48),
            0.007,
          );
    }
  }
  for (const sign of [-1, 1]) {
    for (let j = 0; j < 20; j++)
      box(o, pick(colors), (sign * w) / 2, y / 2, ((j - 9.5) * d) / 20, 0.19, y, d / 20 + 0.012);
    for (const end of [-1, 1]) box(o, cream, (sign * w) / 2, y / 2, end * f, 0.25, y + 0.24, 0.29);
    for (let j = 0; j < 4; j++) box(o, oak, sign * 3.03, 1.72, (j - 1.6) * 1.47, 0.21, 3.58, 0.22);
    box(o, cream, sign * 1.32, 1.45, f + 0.1, 0.16, 2.9, 0.2);
    const door = node(o, sign * 2.08, 0, f + 0.19);
    for (let j = -2; j <= 2; j++) box(door, pick(colors), j * 0.248, 1.37, 0, 0.247, 2.73, 0.145);
    for (const k of [-1, 1]) {
      box(door, cream, k * 0.65, 1.4, 0.04, 0.113, 2.7, 0.12);
      box(door, cream, 0, 1.4 + k * 1.29, 0.04, 1.36, 0.134, 0.12);
      beam(door, cream, [-0.62, 1.4 + k * 1.22, 0.073], [0.62, 1.4 - k * 1.22, 0.073], 0.108);
    }
    box(door, blue, -sign * 0.46, 1.42, 0.15, 0.066, 0.36, 0.076);
    block(x + (sign * w) / 2, z, 0.2, d);
    block(x + sign * 2.2, z + f, 1.96, 0.5);
  }
  block(x, z - f, w, 0.22);
  box(o, cream, 0, 2.89, f + 0.13, 5.75, 0.15, 0.19);
  box(o, blue, 0, 3.03, f + 0.18, 5.76, 0.08, 0.13);
  const up = node(o, 0, y, 0);
  gable(up, w, 2.05, d + 0.1, red);
  roof(up, w + 0.61, 2.28, d, 0x344c61, 0x496175);
  box(up, cream, 0, -0.045, f + 0.075, w + 0.14, 0.22, 0.21);
  for (let j = -2; j <= 2; j++) {
    if (!j) continue;
    const a = j * 1.19;
    beam(up, cream, [j * 0.13, 0.03, f + 0.1], [a, 2.1 - Math.abs(a) * 0.64, f + 0.1], 0.104);
  }
  windowFrame(up, 0, 0.87, f + 0.125, 0.95, 1);
  const vent = node(up, 0, 2.02, -0.16);
  box(vent, cream, 0, 0.44, 0, 1.05, 1.07, 1.1);
  for (let j = 0; j < 4; j++) box(vent, blue, 0, 0.33 + j * 0.135, 0.567, 0.72, 0.069, 0.09);
  piece(vent, 'cone', blue, 0, 1.43, 0, 2.1, 1, 2.1, 0, PI / 4);
  piece(vent, 'rod', 0x6e422b, 0, 2.02, 0, 0.048, 0.73, 0.048);
  box(vent, butter, 0.19, 2.28, 0, 0.41, 0.19, 0.04);
  // A walkable aisle, decorated working stalls, loft ladder, hay and water barrel.
  for (let i = -9; i <= 9; i++)
    box(o, pick([0xb57840, 0xc68a50, 0x9f6136]), i * 0.33, 0.007, 0, 0.326, 0.04, d + 0.12);
  for (let i = -1; i <= 1; i++) box(o, oak, 0, 3.37, i * 2.14, w, 0.19, 0.18);
  for (let i = 0; i < 3; i++) hay(o, -2.14, 0, -1.62 + i * 1.31, range(-0.19, 0.19));
  hay(o, -2.19, 0.69, -1.14, 0.11);
  hay(o, -2.17, 0.69, 0.02, 0);
  hay(o, -2.21, 1.36, -0.65, -0.08);
  for (let k of [-1, 1]) box(o, oak, 1.7 + k * 0.4, 1.45, -1.94, 0.09, 3.12, 0.1, -0.17);
  for (let j = 0; j < 9; j++) box(o, 0xe1b26d, 1.7, 0.23 + j * 0.33, -1.69 - j * 0.055, 0.92, 0.07, 0.111);
  windowFrame(o, -0.31, 1.85, -f + 0.12, 1.27, 1.25);
  piece(o, 'rod', oak, 2.16, 0.5, 1.04, 1, 1, 1);
  for (let dy of [0.15, 0.78]) piece(o, 'rod', blue, 2.16, dy, 1.04, 1.03, 0.095, 1.03);
  piece(o, 'rod', 0x67bcc5, 2.16, 1.015, 1.04, 0.87, 0.04, 0.87);
  block(x - 2.15, z, 1.46, 4.3);
  block(x + 2.17, z + 1, 1.15, 1.15);
  block(x + 1.7, z - 2, 0.99, 0.6);
  // Worn floor planks, nail heads and offset grain.
  for (let i = -9; i <= 9; i++) {
    for (let j = 0; j < 3; j++) {
      const v = Math.sin(i * 37 + j * 4);
      piece(
        o,
        'cube',
        j === 1 ? 0xa56a37 : 0xb37437,
        i * 0.33 + 0.09 * v,
        0.029,
        -1.62 + j * 1.41 + 0.36 * v,
        0.012,
        0.003,
        0.48 + 0.27 * v,
      );
    }
    for (let k of [-1, 1])
      piece(o, 'bar', 0x583f30, i * 0.33 + 0.075, 0.031, 2.31 * k, 0.033, 0.005, 0.033);
  }
  const light = new T.PointLight(0xffcd80, 16, 6.8, 1.7);
  light.position.set(x, 2.85, z + 0.15);
  scene.add(light);
  piece(o, 'rod', blue, 0, 2.94, 0, 0.5, 0.18, 0.5);
  oval(o, 0xffcc75, 0, 2.74, 0, 0.27, 0.39, 0.27);
  shade(scene, x, z + f, 8, 2.4);
  hay(g, x - 4.05, 0, z + f + 0.23, -0.27);
  hay(g, x - 3.85, 0, z + f + 1.16, 0.13);
  hay(g, x - 4.25, 0.66, z + f + 0.52, 0.16);
  block(x - 4, z + f + 0.51, 1.52, 1.87);
}

function house(g, scene) {
  const x = -9,
    z = -6.7,
    o = node(g, x, 0, z);
  o.rotation.y = 0.18;
  box(o, 0xeab95e, 0, 1.53, 0, 4.35, 3.06, 4.1);
  block(x, z, 5, 4.8);
  const up = node(o, 0, 3.06, 0);
  gable(up, 4.35, 1.45, 4.1, 0xf3cb72);
  roof(up, 4.92, 1.73, 4.1, 0xc5462f, 0xee6b42);
  for (let i = 0; i < 9; i++) {
    box(o, pick([0x898284, 0x806c60, 0xac9f87]), (i - 4) * 0.5, 0.24, 2.067, 0.49, 0.42, 0.18);
    box(o, 0xffdb82, 0, 0.54 + i * 0.282, 2.051, 4.27, 0.029, 0.035);
  }
  for (const s of [-1, 1]) {
    windowFrame(o, s * 1.35, 1.64, 2.09, 0.81, 1.15);
    box(o, cream, s * 2.15, 1.57, 2.08, 0.14, 3.1, 0.19);
    const side = node(o, 2.18, 0, s * 0.97);
    side.rotation.y = PI / 2;
    windowFrame(side, 0, 1.69, 0, 0.81, 1.15);
    box(o, 0x884331, s * 1.35, 0.95, 2.25, 1.08, 0.28, 0.3);
    for (let i = -2; i <= 2; i++)
      dot(o, pick([0xbb2c35, 0xfffceb, 0xfc9222]), s * 1.35 + i * 0.18, 1.16, 2.27, 0.22, 0.21, 0.23);
  }
  windowFrame(up, 0, 0.57, 2.09, 0.65, 0.63);
  box(o, cream, 0, 1.18, 2.11, 1.26, 2.4, 0.15);
  box(o, 0x487b71, 0, 1.11, 2.2, 1.01, 2.23, 0.12);
  box(o, cream, 0, 1.71, 2.26, 0.68, 0.58, 0.08);
  dot(o, butter, 0.35, 1, 2.31, 0.1, 0.1, 0.1);
  box(o, oak, 0, 2.52, 2.42, 1.63, 0.19, 0.9, 0.13);
  box(o, 0xb35b43, -1.23, 4.05, -0.28, 0.63, 2.6, 0.7);
  box(o, 0x723937, -1.23, 5.35, -0.28, 0.82, 0.22, 0.9);
  const plume = node(scene, x - 1.25, 5.49, z);
  for (let i = 0; i < 4; i++)
    dot(plume, 0xe7ede1, 0.12 * i, 0.3 * i, 0, 0.46, 0.39, 0.39).castShadow = false;
  return plume;
}

function coop(g) {
  const x = 5.1,
    z = -4.93,
    o = node(g, x, 0, z);
  o.rotation.y = -0.24;
  block(x, z, 3.35, 3.04);
  for (let i of [-1, 1]) for (let j of [-1, 1]) box(o, bark, 1.32 * i, 0.52, j * 0.95, 0.17, 1.04, 0.17);
  box(o, 0xb7703f, 0, 0.7, 0, 3.19, 0.25, 2.55);
  for (let i = -6; i <= 6; i++) {
    box(o, pick([0xe5913f, 0xe9a64a, 0xd78b3c]), i * 0.22, 1.49, 1.02, 0.216, 1.47, 0.14);
    box(o, pick([0xeaaa58, 0xd28a40]), -1.43, 1.52, i * 0.16, 0.11, 1.44, 0.15);
  }
  box(o, 0xefa955, 0, 1.48, -0.09, 2.83, 1.49, 2.05);
  const up = node(o, 0, 2.17, 0);
  gable(up, 2.96, 1.02, 2.2, 0xe79741);
  roof(up, 3.34, 1.16, 2.2, 0x467c72, 0x5a9481, 9);
  windowFrame(o, 0.72, 1.58, 1.09, 0.65, 0.65);
  box(o, cream, -0.58, 1.31, 1.102, 1.05, 1.12, 0.16);
  box(o, 0x352829, -0.58, 1.27, 1.176, 0.82, 1, 0.067);
  piece(o, 'rod', cream, 0, 2.52, 1.11, 0.48, 0.13, 0.48, PI / 2);
  piece(o, 'rod', blue, 0, 2.53, 1.19, 0.33, 0.13, 0.33, PI / 2);
  box(o, oak, -0.6, 0.42, 2.31, 0.97, 0.11, 2.55, 0.33);
  for (let j = 0; j < 7; j++)
    box(o, 0xe1ad68, -0.6, 0.87 - 0.104 * j, 1.26 + j * 0.31, 1, 0.079, 0.13, 0.33);
  for (const a of [-1, 1]) box(o, cream, 1.4 * a, 1.47, 1.1, 0.12, 1.53, 0.145);
}

function flowers(g, x, z, s = 1, c = 0xffefbb) {
  const y = height(x, z);
  piece(g, 'bar', leaf, x, y + 0.16 * s, z, 0.025 * s, 0.34 * s, 0.025 * s).castShadow = false;
  for (let i = 0; i < 5; i++) {
    const a = (TAU * i) / 5;
    const px = x + 0.076 * s * Math.cos(a),
      pz = z + 0.054 * s * Math.sin(a);
    piece(
      g,
      'pebble',
      c,
      px,
      y + 0.34 * s + 0.046 * s * Math.sin(-a),
      pz,
      0.146 * s,
      0.1 * s,
      0.132 * s,
      0.7,
    ).castShadow = false;
  }
  dot(g, 0xffac20, x + 0.01, y + 0.377 * s, z + 0.026, 0.12 * s, 0.106 * s, 0.113 * s).castShadow = false;
}

function pumpkin(g, x, y, z) {
  const p = node(g, x, y, z);
  p.rotation.y = range(0, 2);
  for (let j = 0; j < 8; j++) {
    const a = (TAU * j) / 8;
    dot(
      p,
      j % 2 ? 0xf38116 : 0xdf5c0e,
      0.17 * Math.cos(a),
      0.237,
      0.17 * Math.sin(a),
      0.32,
      0.48,
      0.32,
      0.01,
      a,
    );
  }
  piece(p, 'bar', 0x54652f, 0.01, 0.46, 0, 0.08, 0.23, 0.09, 0, 0, 0.21);
}
function patch(g) {
  for (let i = 0; i < 4; i++) {
    const x = -8.26 + i * 0.94;
    box(g, 0xa65e38, x, 0.012, 2.83, 0.81, 0.174, 4.38);
    for (let j = 0; j < 6; j++) {
      const z = 1.07 + j * 0.68;
      if (i === 2) {
        pumpkin(g, x, 0.08, z);
        continue;
      }
      dot(g, i === 0 ? 0xc2285b : 0xfe771e, x, 0.132, z, 0.32, 0.35, 0.32);
      for (let k = 0; k < 6; k++) {
        const a = (TAU * k) / 6;
        piece(
          g,
          'bud',
          pick([0x8dbd37, 0x587b20, 0xa5cc41]),
          x + 0.124 * Math.sin(a),
          0.38,
          z + 0.127 * Math.cos(a),
          0.12,
          0.53,
          0.2,
          0.6,
          a,
        );
      }
    }
  }
  for (let j = 0; j < 3; j++) {
    const x = -9.16,
      z = 1.44 + j * 1.3;
    const h = range(1.35, 1.93);
    piece(g, 'bar', leaf, x, h / 2, z, 0.085, h, 0.081);
    const o = node(g, x, h, z);
    o.rotation.y = 0.56;
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * TAU;
      dot(o, 0xffb916, 0.26 * Math.cos(a), 0.26 * Math.sin(a), 0, 0.38, 0.16, 0.13, 0, 0, a);
    }
    dot(o, 0x8b4324, 0, 0, 0.066, 0.45, 0.45, 0.16);
    for (const sign of [-1, 1])
      dot(o, 0x589230, sign * 0.15, -0.45 - 0.17 * sign, 0, 0.48, 0.23, 0.3, 0, 0, sign * 0.45);
  }
}
function trough(g, scene) {
  const at = node(g, 1.03, 0, 3.35),
    x = 1.03,
    z = 3.35;
  block(x, z, 2.38, 0.88);
  for (const side of [-1, 1]) {
    for (const k of [-1, 1]) {
      box(at, bark, side * 1, 0.28, k * 0.24, 0.138, 0.6, 0.17, 0.12 * k);
      box(at, 0x63442d, side * 0.8, 0.51, k * 0.42, 0.094, 0.36, 0.076, 0.18 * k);
      dot(at, blue, side * 0.8, 0.53, k * 0.46, 0.058, 0.058, 0.056);
    }
    box(at, 0xc38642, 0, 0.47, side * 0.36, 2.19, 0.372, 0.113, 0.2 * side);
    box(at, 0xb4703c, side * 1.09, 0.46, 0, 0.128, 0.39, 0.84);
    box(at, 0xecad60, 0, 0.65, side * 0.4, 2.36, 0.096, 0.117);
    for (let j = 0; j < 12; j++)
      box(
        at,
        0xb0703a,
        range(-0.94, 0.94),
        range(0.4, 0.58),
        side * 0.419,
        range(0.12, 0.33),
        0.014,
        0.009,
        0.2 * side,
      );
  }
  box(at, 0x754229, 0, 0.29, 0, 2.12, 0.15, 0.69);
  const hay = node(scene, x, 0.315, z);
  piece(hay, 'soft', 0xfac137, 0, 0.234, 0, 2.09, 0.51, 0.698);
  for (let i = 0; i < 38; i++)
    piece(
      hay,
      'bar',
      pick([0xffdb50, 0xffb82d, 0xffef69]),
      range(-0.91, 0.91),
      range(0.42, 0.54),
      range(-0.28, 0.28),
      0.046,
      range(0.2, 0.48),
      0.035,
      range(-1.3, 1.3),
      range(0, 1.47),
      range(0.71, 1.87),
    );
  shade(scene, x, z, 3.34, 1.8);
  return hay;
}

export function land(scene) {
  scene.background = new T.Color(0xbde7ef);
  scene.fog = new T.FogExp2(0xfff0d7, 0.017);
  const g = node(scene);
  skies(scene, g);
  field(scene);
  const hemi = new T.HemisphereLight(0xfff9ef, 0xc8bdbe, 1.71);
  scene.add(hemi);
  const sun = new T.DirectionalLight(0xffedcd, 2.46);
  sun.position.set(-11, 17, 8);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, near: 0.1, far: 49 });
  sun.shadow.normalBias = 0.021;
  sun.shadow.bias = -0.0002;
  sun.shadow.radius = 2;
  scene.add(sun);
  for (let i = 0; i < 72; i++) {
    const a = (i * TAU) / 72,
      r = range(19, 38);
    tree(g, r * Math.sin(a), r * Math.cos(a), range(0.58, 1.75));
  }
  for (const [x, z, r] of [
    [-11.6, -1, 0.86],
    [-6.2, -1.57, 0.82],
    [7.6, 1.04, 1.24],
    [10.23, -4, 1.07],
    [11, 4.3, 0.99],
    [-8.75, 7, 1.03],
  ])
    tree(g, x, z, r, true);
  for (const t of [
    [-5, -13.6, 1.37],
    [3.19, -13.8, 1.42],
    [10, -9, 1.82],
    [-12, -11, 1.8],
    [13, 7, 1.1],
    [-13, 4, 1.42],
  ])
    tree(g, ...t);
  const wheel = windmill(g, scene, 6.1, -18.6),
    plume = house(g, scene);
  barn(g, scene);
  coop(g);
  patch(g);
  const hay = trough(g, scene);
  for (const line of [
    [-13, -1, -11, 7, 5],
    [-10, 7, -4, 7, 3],
    [3.9, 7.44, 11.3, 6.7, 4],
    [12.5, -8.7, 12.5, 6.77, 9],
    [-4.6, -9.6, 7.8, -9.6, 7],
    [-12, -9, -5, -9.9, 4],
    [-5.7, 0.45, -8.7, 0.45, 2],
    [-9, -1, -9, 4, 3],
    [7.6, -1, 11, -1, 2],
  ]) {
    fence(g, ...line);
  }
  for (let i = 0; i < 1090; i++) {
    const x = range(-16, 16),
      z = range(-13, 15),
      y = height(x, z);
    if (
      (x > -5 && x < 2 && z < -3.69) ||
      road(x, z) < 1.17 ||
      solid(x, z) ||
      (x < -5 && x > -9.5 && z > 0.1 && z < 5) ||
      (x > -5 && x < 5 && z > -4 && z < 4 && rand() < 0.75)
    )
      continue;
    const h = range(0.08, 0.26);
    for (let j = -1; j < 2; j++)
      piece(
        g,
        'cone',
        pick([0x689737, 0xb3ce42, 0x709b2e, 0x81b63b]),
        x + j * 0.046,
        y + h * 0.38,
        z,
        0.06,
        h,
        0.04,
        0.05,
        0.15,
        -j * 0.54,
      ).castShadow = false;
  }
  for (let i = 0; i < 56; i++) {
    const x = range(-12, 10),
      z = range(-2.6, 8.25);
    if (road(x, z) < 1.64 || Math.abs(x) < 4 || solid(x, z)) continue;
    const c = pick([0xf25346, 0xfffaf1, 0xfdb827, 0xe67ea5]);
    for (let j = 0; j < 3; j++)
      flowers(g, x + range(-0.3, 0.3), z + range(-0.32, 0.32), range(0.51, 1.38), c);
  }
  for (let i = 0; i < 100; i++) {
    const x = range(-8, 8),
      z = range(-3.76, 8.25);
    if (road(x, z) > 1.2) continue;
    piece(
      g,
      'pebble',
      pick([0xb9864c, 0xf5c880, 0xdeb675]),
      x,
      0.011,
      z,
      range(0.07, 0.24),
      0.03,
      range(0.059, 0.16),
      0,
      range(0, 3),
    ).castShadow = false;
  }
  for (let k = 0; k < 22; k++) {
    const a = (k * TAU) / 22,
      x = 14.9 * Math.sin(a),
      z = 12 * Math.cos(a),
      y = height(x, z);
    for (let i = -1; i <= 1; i++)
      piece(
        g,
        'lump',
        pick([0x618931, 0x85ad3e, 0x87b946]),
        x + i,
        y + 0.36,
        z,
        1.8,
        range(1.3, 2.5),
        2,
        0,
        range(0, 4),
      );
  }
  combine(scene, g);
  return { hay, wheel, plume };
}
