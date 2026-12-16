// Original procedural geometry for the public task reference. All dimensions in metres.
import * as T from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
export const PI = Math.PI,
  TAU = 2 * PI;
export const clamp = (v, a, b) => Math.max(a, Math.min(v, b));
let s = 1627;
export const rand = () => (s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296;
export const range = (a, b) => a + (b - a) * rand();
export const pick = (arr) => arr[Math.floor(rand() * arr.length)];

const shapes = {
  cube: new T.BoxGeometry(1, 1, 1),
  board: new RoundedBoxGeometry(1, 1, 1, 1, 0.045),
  soft: new RoundedBoxGeometry(1, 1, 1, 3, 0.23),
  ball: new T.SphereGeometry(0.5, 20, 13),
  bud: new T.SphereGeometry(0.5, 9, 6),
  lump: new T.IcosahedronGeometry(0.5, 1),
  pebble: new T.IcosahedronGeometry(0.5, 0),
  rod: new T.CylinderGeometry(0.5, 0.5, 1, 12),
  bar: new T.CylinderGeometry(0.5, 0.5, 1, 7),
  cone: new T.ConeGeometry(0.5, 1, 7),
  horn: new T.CylinderGeometry(0.12, 0.5, 1, 15),
  ring: new T.TorusGeometry(0.43, 0.07, 8, 28),
};
const mats = new Map();
export function mat(color) {
  if (color?.isMaterial) return color;
  if (!mats.has(color)) mats.set(color, new T.MeshLambertMaterial({ color }));
  return mats.get(color);
}
export function node(parent, x = 0, y = 0, z = 0) {
  const n = new T.Group();
  n.position.set(x, y, z);
  parent.add(n);
  return n;
}
export function piece(parent, shape, color, x, y, z, w, h, d, rx = 0, ry = 0, rz = 0) {
  const part = new T.Mesh(shapes[shape] || shape, mat(color));
  part.scale.set(w, h, d);
  part.position.set(x, y, z);
  part.rotation.set(rx, ry, rz, 'YXZ');
  part.castShadow = part.receiveShadow = true;
  parent.add(part);
  return part;
}
export const box = (g, c, ...args) => piece(g, 'board', c, ...args);
export const oval = (g, c, ...args) => piece(g, 'ball', c, ...args);
export const dot = (g, c, ...args) => piece(g, 'bud', c, ...args);
export const beam = (g, c, a, b, size, round = false) => {
  const va = new T.Vector3(...a),
    vb = new T.Vector3(...b);
  const mid = va.clone().lerp(vb, 0.5);
  const p = piece(g, round ? 'bar' : 'board', c, ...mid.toArray(), size, va.distanceTo(vb), size);
  p.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), vb.sub(va).normalize());
  return p;
};
export function combine(scene, root) {
  root.updateMatrixWorld(true);
  const groups = new Map();
  root.traverse((m) => {
    if (!m.isMesh) return;
    if (m.geometry === shapes.board && Math.min(...m.scale.toArray()) < 0.2) m.geometry = shapes.cube;
    const pos = new T.Vector3().setFromMatrixPosition(m.matrixWorld);
    if (Math.hypot(pos.x, pos.z) > 16) m.castShadow = false;
    const k = m.geometry.uuid + String(m.castShadow);
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(m);
  });
  const shader = new T.MeshLambertMaterial();
  for (const rows of groups.values()) {
    const mesh = new T.InstancedMesh(rows[0].geometry, shader, rows.length);
    mesh.castShadow = rows[0].castShadow;
    mesh.receiveShadow = true;
    rows.forEach((p, i) => {
      mesh.setMatrixAt(i, p.matrixWorld);
      mesh.setColorAt(i, p.material.color);
    });
    mesh.computeBoundingSphere();
    scene.add(mesh);
  }
  root.removeFromParent();
}
const mask = new T.PlaneGeometry(1, 1);
const aoMat = new T.ShaderMaterial({
  transparent: true,
  depthWrite: false,
  vertexShader: `varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader: `varying vec2 v;void main(){float a=1.-smoothstep(.0,.51,length(v-.5));gl_FragColor=vec4(.16,.11,.08,.28*a*a);}`,
});
export function shade(g, x, z, w, d, y = 0.018) {
  const p = new T.Mesh(mask, aoMat);
  p.scale.set(w, d, 1);
  p.rotation.x = -PI / 2;
  p.position.set(x, y, z);
  g.add(p);
  return p;
}
