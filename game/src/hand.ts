import * as THREE from 'three';

type V = [number, number, number];

/** Tube through points, each with its own width and depth: enough for fingers, palm and sleeve. */
function limb(path: { p: V; w: number; d: number }[], sides = 10, round = 0.75): THREE.BufferGeometry {
  const pts = path.map((q) => new THREE.Vector3(...q.p)), pos: number[] = [], ix: number[] = [];
  const side = new THREE.Vector3(), up = new THREE.Vector3(), t = new THREE.Vector3(), ref = new THREE.Vector3(0, 0, 1);
  path.forEach((q, i) => {
    t.subVectors(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)]).normalize();
    side.crossVectors(t, ref); if (side.lengthSq() < 0.05) side.set(1, 0, 0).cross(t); side.normalize(); up.crossVectors(side, t).normalize();
    for (let k = 0; k < sides; k++) {
      const a = (k / sides) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), sq = (v: number) => Math.sign(v) * Math.abs(v) ** round;
      pos.push(pts[i].x + side.x * sq(c) * q.w + up.x * sq(s) * q.d, pts[i].y + side.y * sq(c) * q.w + up.y * sq(s) * q.d, pts[i].z + side.z * sq(c) * q.w + up.z * sq(s) * q.d);
      if (i) { const o = (i - 1) * sides, n = (k + 1) % sides; ix.push(o + k, o + n, o + sides + k, o + n, o + sides + n, o + sides + k); }
    }
  });
  for (const e of [0, path.length - 1]) { const c = pos.length / 3; pos.push(...path[e].p); for (let k = 0; k < sides; k++) { const a = e * sides + k, b = e * sides + ((k + 1) % sides); if (e) ix.push(a, b, c); else ix.push(b, a, c); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(ix); g.computeVertexNormals();
  // the winding depends on the frame: make sure normals point outwards
  const n = g.getAttribute('normal'), a = g.getAttribute('position'), v = new THREE.Vector3(a.getX(sides) - pts[1].x, a.getY(sides) - pts[1].y, a.getZ(sides) - pts[1].z);
  if (v.dot(new THREE.Vector3(n.getX(sides), n.getY(sides), n.getZ(sides))) < 0) { for (let i = 0; i < ix.length; i += 3) [ix[i], ix[i + 1]] = [ix[i + 1], ix[i]]; g.setIndex(ix); g.computeVertexNormals(); }
  return g;
}

/** Left hand holding a lighter, seen from the thumb side. Three tones and an ink outline. */
export function makeHand() {
  const group = new THREE.Group();
  const ramp = new THREE.DataTexture(new Uint8Array([84, 84, 96, 255, 165, 160, 165, 255, 255, 255, 255, 255]), 3, 1);
  ramp.minFilter = ramp.magFilter = THREE.NearestFilter; ramp.needsUpdate = true;
  const toon = (c: number) => new THREE.MeshToonMaterial({ color: c, gradientMap: ramp });
  const skin = toon(0xe8b592), nail = toon(0xf6d3bd), sleeve = toon(0x3d5170), cuff = toon(0x5f789c), steel = toon(0xc3c7d0), dark = toon(0x50545f);
  const ink = new THREE.MeshBasicMaterial({ color: 0x08070a, side: THREE.BackSide });
  const add = (g: THREE.BufferGeometry, m: THREE.Material, p: V = [0, 0, 0], r: V = [0, 0, 0], parent: THREE.Object3D = group, line = 0.0014) => {
    const o = new THREE.Mesh(g, m); o.position.set(...p); o.rotation.set(...r); parent.add(o);
    if (!line) return o;
    const h = g.clone(), a = h.getAttribute('position'), n = h.getAttribute('normal');
    // hard-edged boxes need one shared direction per corner, or the outline splits open
    const box = g instanceof THREE.BoxGeometry;
    for (let i = 0; i < a.count; i++) { const x = a.getX(i), y = a.getY(i), z = a.getZ(i), d = box ? [Math.sign(x), Math.sign(y), Math.sign(z)] : [n.getX(i), n.getY(i), n.getZ(i)]; a.setXYZ(i, x + d[0] * line, y + d[1] * line, z + d[2] * line); }
    const l = new THREE.Mesh(h, ink); l.position.copy(o.position); l.rotation.copy(o.rotation); parent.add(l);
    return o;
  };

  // forearm, cuff, palm
  add(limb([{ p: [-0.088, -0.262, 0.15], w: 0.05, d: 0.05 }, { p: [-0.062, -0.18, 0.08], w: 0.042, d: 0.042 }, { p: [-0.046, -0.13, 0.036], w: 0.036, d: 0.036 }], 12, 0.95), sleeve);
  add(limb([{ p: [-0.049, -0.139, 0.044], w: 0.0395, d: 0.0395 }, { p: [-0.041, -0.115, 0.022], w: 0.038, d: 0.038 }], 12, 0.95), cuff);
  add(limb([{ p: [-0.042, -0.118, 0.022], w: 0.021, d: 0.025 }, { p: [-0.035, -0.095, 0.006], w: 0.024, d: 0.027 }, { p: [-0.03, -0.07, -0.01], w: 0.0245, d: 0.032 }, { p: [-0.026, -0.04, -0.02], w: 0.021, d: 0.034 }, { p: [-0.023, -0.014, -0.028], w: 0.016, d: 0.029 }, { p: [-0.021, -0.004, -0.032], w: 0.009, d: 0.018 }], 12, 0.85), skin);
  // four fingers: out from the knuckles, around the case, tips back towards the viewer
  for (let i = 0; i < 4; i++) {
    const y = -0.014 - i * 0.0168, r = [0.0088, 0.0092, 0.0088, 0.0076][i], reach = [0.026, 0.0285, 0.027, 0.022][i];
    add(limb([{ p: [-0.026, y + 0.002, -0.05], w: r, d: r }, { p: [-0.006, y + 0.001, -0.058], w: r * 1.05, d: r * 1.05 }, { p: [0.014, y, -0.052], w: r, d: r }, { p: [reach, y - 0.001, -0.036], w: r * 0.98, d: r * 0.98 }, { p: [reach - 0.002, y - 0.002, -0.019], w: r * 0.94, d: r * 0.94 }, { p: [reach - 0.009, y - 0.002, -0.0085], w: r * 0.82, d: r * 0.82 }, { p: [reach - 0.0125, y - 0.002, -0.0055], w: r * 0.45, d: r * 0.45 }], 9, 0.95), skin);
  }
  // thumb: up the near side, resting next to the wheel
  add(limb([{ p: [-0.034, -0.078, 0.012], w: 0.013, d: 0.014 }, { p: [-0.031, -0.052, 0.016], w: 0.0135, d: 0.0135 }, { p: [-0.025, -0.028, 0.012], w: 0.0112, d: 0.0112 }, { p: [-0.018, -0.008, 0.003], w: 0.0108, d: 0.0104 }, { p: [-0.0105, 0.0075, -0.007], w: 0.0098, d: 0.009 }, { p: [-0.006, 0.0145, -0.012], w: 0.0055, d: 0.005 }], 10, 0.95), skin);
  add(new THREE.SphereGeometry(0.0062, 8, 6).scale(0.85, 1.25, 0.4), nail, [-0.0125, 0.0075, 0.0022], [-0.55, 0, -0.55], group, 0);

  // lighter: case, chimney, wheel, open lid
  add(new THREE.BoxGeometry(0.03, 0.05, 0.0135), steel, [0.004, -0.024, -0.026]);
  add(new THREE.BoxGeometry(0.0185, 0.0125, 0.0105), dark, [0.006, 0.0065, -0.026], [0, 0, 0], group, 0.001);
  for (let i = 0; i < 3; i++) add(new THREE.CircleGeometry(0.0014, 6), ink.clone(), [0.0015 + i * 0.0045, 0.0065, -0.0206], [0, 0, 0], group, 0);
  group.children.forEach((o) => { const m = (o as THREE.Mesh).material as THREE.Material; if (m instanceof THREE.MeshBasicMaterial && m !== ink) m.side = THREE.FrontSide; });
  add(new THREE.CylinderGeometry(0.0042, 0.0042, 0.005, 9), dark, [-0.007, 0.0065, -0.026], [Math.PI / 2, 0, 0], group, 0.0008);
  const lid = new THREE.Group(); lid.position.set(0.019, 0.001, -0.026); lid.rotation.z = -1.95; group.add(lid);
  add(new THREE.BoxGeometry(0.03, 0.02, 0.0135), steel, [-0.015, 0.01, 0], [0, 0, 0], lid);

  // flame: two flat drops and a soft halo
  const flame = new THREE.Group(); flame.position.set(0.006, 0.0135, -0.026); group.add(flame);
  const drop = (r: number, h: number, c: number, z: number) => { const s = new THREE.Shape(); s.moveTo(0, 0); s.bezierCurveTo(r * 1.5, h * 0.08, r * 1.15, h * 0.42, 0, h); s.bezierCurveTo(-r * 1.15, h * 0.42, -r * 1.5, h * 0.08, 0, 0); const m = new THREE.Mesh(new THREE.ShapeGeometry(s, 8), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); m.position.z = z; flame.add(m); };
  drop(0.0082, 0.044, 0xff7a1c, 0); drop(0.0056, 0.031, 0xffb93c, 0.001); drop(0.0034, 0.018, 0xfff3c4, 0.002);
  const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!, gr = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,150,60,.5)'); gr.addColorStop(0.3, 'rgba(255,120,40,.16)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = gr; x.fillRect(0, 0, 64, 64);
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true })); halo.scale.setScalar(0.17); halo.position.y = 0.02; flame.add(halo);
  return { group, flame, lid };
}
