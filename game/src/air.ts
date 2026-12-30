import * as THREE from 'three';
import type { Shared } from './shader';
import type { MallData } from './types';

const COUNT = 260, BOX = 7;

/** Dust that follows the player and moonlight falling through the two open halls. */
export class Air {
  readonly group = new THREE.Group();
  private dust: THREE.ShaderMaterial;

  constructor(shared: Shared, data: MallData) {
    const p = new Float32Array(COUNT * 3), s = new Float32Array(COUNT);
    for (let i = 0; i < COUNT; i++) { for (let k = 0; k < 3; k++) p[i * 3 + k] = Math.random() * BOX; s[i] = Math.random(); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('aSeed', new THREE.BufferAttribute(s, 1));
    this.dust = new THREE.ShaderMaterial({
      uniforms: { uLighter: shared.uLighter, uTime: shared.uTime, uHeight: { value: 800 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: /* glsl */ `
        attribute float aSeed; uniform vec4 uLighter; uniform float uTime, uHeight; varying vec3 vC;
        void main() {
          vec3 q = position + vec3(sin(uTime * 0.21 + aSeed * 40.0) * 0.35, uTime * 0.03 * (aSeed - 0.7), cos(uTime * 0.17 + aSeed * 70.0) * 0.35);
          q = mod(q - cameraPosition, ${BOX.toFixed(1)}) - ${(BOX / 2).toFixed(1)} + cameraPosition;   // endless box around the camera
          float d = length(q - uLighter.xyz), z = length(q - cameraPosition);
          vC = vec3(1.0, 0.68, 0.36) * uLighter.w * 0.55 / (0.6 + d * d) + vec3(0.25, 0.38, 0.7) * 0.012;
          vC *= smoothstep(0.35, 0.9, z) * smoothstep(${(BOX / 2).toFixed(1)}, 2.2, z);
          gl_Position = projectionMatrix * viewMatrix * vec4(q, 1.0);
          gl_PointSize = clamp(uHeight * (0.004 + aSeed * 0.005) / gl_Position.w, 1.0, 9.0);
        }`,
      fragmentShader: 'varying vec3 vC; void main() { float r = length(gl_PointCoord - 0.5); if (r > 0.5) discard; gl_FragColor = vec4(vC * (1.0 - r * 1.4), 1.0); }',
    });
    const dust = new THREE.Points(g, this.dust); dust.frustumCulled = false; dust.renderOrder = 5; this.group.add(dust);

    const shaft = new THREE.ShaderMaterial({
      uniforms: { uTime: shared.uTime }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vUv; varying vec3 vW; void main() { vUv = uv; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: /* glsl */ `
        varying vec2 vUv; varying vec3 vW; uniform float uTime;
        void main() {
          float side = smoothstep(0.0, 0.3, vUv.x) * smoothstep(1.0, 0.7, vUv.x);
          float bars = 0.12 + 0.88 * smoothstep(0.1, 0.9, sin(vUv.x * 26.0 + sin(uTime * 0.05) * 0.4) * 0.5 + 0.5) * (0.6 + 0.4 * sin(vUv.x * 9.0 + vW.z));
          float fall = mix(0.25, 1.0, vUv.y) * smoothstep(0.0, 0.12, vUv.y);
          float near = smoothstep(0.8, 5.0, length(cameraPosition - vW));
          gl_FragColor = vec4(vec3(0.3, 0.46, 0.9) * 0.013 * side * bars * fall * near, 1.0);
        }`,
    });
    const top = Math.max(...data.cells.filter((c) => c.zone === 'atrium').map((c) => c.box[1])) + 6.6;
    for (const x of [-33.5, 33.5]) for (let i = 0; i < 3; i++) {
      const w = 9.5, g2 = new THREE.PlaneGeometry(w, top), a = g2.getAttribute('position');
      for (let j = 0; j < a.count; j++) if (a.getY(j) < 0) a.setX(j, a.getX(j) * 1.12 + 1.6);      // moon is not straight above
      const m = new THREE.Mesh(g2, shaft); m.position.set(x, top / 2, -4 + i * 4); m.rotation.y = i % 2 ? 0.22 : -0.16; m.renderOrder = 4; this.group.add(m);
    }
  }
  setHeight(h: number) { this.dust.uniforms.uHeight.value = h; }
}
