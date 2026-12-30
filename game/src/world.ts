import * as THREE from 'three';
import { LAYER_GLOW, LAYERS, makeGlassMaterial, makeMapMaterial, type Shared } from './shader';
import { makeLowMaterials } from './lowShader';
import type { Cell, MallData, MallState } from './types';

const UNIT = 1 / 500; // positions are stored as 2 mm steps

async function image(url: string): Promise<ImageBitmap> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
}
function pixels(b: ImageBitmap): Uint8ClampedArray {
  const c = new OffscreenCanvas(b.width, b.height), g = c.getContext('2d', { willReadFrequently: true })!;
  g.drawImage(b, 0, 0);
  return g.getImageData(0, 0, b.width, b.height).data;
}
type Kind = 'map' | 'decal' | 'glass';
const idle = () => new Promise((r) => setTimeout(r));

export class World {
  readonly group = new THREE.Group();
  readonly shared: Shared = { uTiles: { value: null }, uLight: { value: null }, uDecals: { value: null }, uCells: { value: null }, uLighter: { value: new THREE.Vector4() }, uAim: { value: new THREE.Vector3(0, 0, -1) }, uTime: { value: 0 }, uEmergency: { value: 0 }, uLamps: { value: 1.5 } };
  private meshes: THREE.Mesh[][] = [];
  private cellData: Uint8Array;
  private cellTex: THREE.DataTexture;
  /** lamp level now and wanted, per cell */
  private lamp: Float32Array; private want: Float32Array; private delay: Float32Array;
  /** cells whose supply is failing: they dip now and then while on */
  private failing = new Set<number>();
  current = -1;
  byName = new Map<string, number>();

  private mats!: Record<'full' | 'lite', Record<Kind, THREE.Material>>;
  private lite = false; private loading = 0;

  private constructor(readonly data: MallData) {
    const n = data.cells.length;
    this.lamp = new Float32Array(n); this.want = new Float32Array(n); this.delay = new Float32Array(n);
    this.cellData = new Uint8Array(n * 2 * 4);
    this.cellTex = new THREE.DataTexture(this.cellData, n, 2);
    const tint: Record<string, number[]> = { atrium: [60, 84, 130], corridor: [52, 62, 92], shop: [56, 54, 74], service: [66, 58, 54], room: [74, 60, 48], stairs: [56, 64, 70] };
    data.cells.forEach((c, i) => {
      this.byName.set(c.name, i);
      this.cellData.set([0, c.floor, c.cool ? 255 : 0, 255], i * 4);
      this.cellData.set([...tint[c.zone], 255], (n + i) * 4);
    });
    this.shared.uCells.value = this.cellTex;
    if (data.state === 'before') { this.shared.uLamps.value = 2.6; for (let i = 0; i < n; i++) this.power(i); }
    else { this.shared.uEmergency.value = 1; for (const [i, mode] of data.power) { this.power(i); if (mode === 3) this.failing.add(i); } }
    this.cellTex.needsUpdate = true;
  }

  private power(i: number) { this.lamp[i] = this.want[i] = 1; this.cellData[i * 4] = 255; }

  static async load(base: string, state: MallState, lite: boolean, progress: (f: number) => void): Promise<World> {
    let done = 0;
    const step = <T,>(p: Promise<T>) => p.then((v) => { progress(++done / 8); return v; });
    const bin = async () => {
      const r = await fetch(`${base}/${state}/mall.bin.gz`);
      if (!r.ok) throw new Error(`mall.bin.gz: ${r.status}`);
      const raw = new Uint8Array(await r.arrayBuffer());
      // some servers undo gzip on their own
      if (raw[0] !== 0x1f || raw[1] !== 0x8b) return raw.buffer;
      return new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    };
    const [data, buf, ...images] = await Promise.all([
      step(fetch(`${base}/${state}/mall.json`).then((r) => r.json() as Promise<MallData>)), step(bin()), ...World.files(base, state, lite).map((f) => step(image(f))),
    ]);
    const w = new World(data);
    w.base = base;
    await w.useImages(images);
    w.geometry(buf);
    w.setMaterials(lite);
    return w;
  }

  private base = '';
  private static files(base: string, state: MallState, lite: boolean) {
    const end = lite ? '_low.webp' : '.webp';
    return [`${base}/tiles${end}`, `${base}/decals${end}`, ...[1, 2, 3, 4].map((i) => `${base}/${state}/light_p${i}${end}`)];
  }
  private async useImages([tiles, decals, ...lights]: ImageBitmap[]) {
    const s = this.shared, old = [s.uTiles.value, s.uDecals.value, s.uLight.value], light = await this.lightmaps(lights);
    this.textures(tiles, decals); s.uLight.value = light;
    old.forEach((t) => t?.dispose()); [tiles, ...lights].forEach((b) => b.close());
  }
  private setMaterials(lite: boolean) {
    this.lite = lite;
    const set = this.mats[lite ? 'lite' : 'full'];
    for (const l of this.meshes) for (const m of l) { m.material = set[m.userData.kind as Kind]; m.receiveShadow = !lite && m.userData.kind !== 'glass'; }
  }
  /** Switches renderer at once; the textures that go with it follow when they arrive. */
  async setLite(lite: boolean) {
    if (lite === this.lite) return;
    this.setMaterials(lite);
    const turn = ++this.loading, images = await Promise.all(World.files(this.base, this.data.state, lite).map(image));
    if (turn === this.loading) await this.useImages(images);
  }

  private textures(tiles: ImageBitmap, decals: ImageBitmap) {
    const s = tiles.width, t = new THREE.DataArrayTexture(new Uint8Array(pixels(tiles).buffer), s, s, LAYERS);
    const lite = s < 512; t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
    t.generateMipmaps = true; t.anisotropy = lite ? 1 : 4; if (lite) t.colorSpace = THREE.NoColorSpace; // low works in gamma space
    t.needsUpdate = true;
    this.shared.uTiles.value = t;
    const d = new THREE.Texture(decals);
    d.colorSpace = lite ? THREE.NoColorSpace : THREE.SRGBColorSpace; d.flipY = false; d.premultiplyAlpha = false; d.anisotropy = lite ? 1 : 4; d.needsUpdate = true;
    this.shared.uDecals.value = d;
  }

  private async lightmaps(im: ImageBitmap[]) {
    const n = im[0].width, out = new Uint8Array(n * n * 4 * 4);
    for (let k = 0; k < 4; k++) {
      const p = pixels(im[k]), o = k * n * n * 4, band = n * n * 4;
      for (let i = 0; i < band; i += 4) { out[o + i] = p[i]; out[o + i + 1] = p[band + i]; out[o + i + 2] = p[2 * band + i]; out[o + i + 3] = p[3 * band + i]; }
      await idle();
    }
    const t = new THREE.DataArrayTexture(out, n, n, 4);
    t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true;
    t.onUpdate = () => { (t.image as { data: Uint8Array | null }).data = null; }; // the GPU has it: free up to 64 MB
    return t;
  }

  private geometry(buf: ArrayBuffer) {
    const n = this.data.vertices, v = new DataView(buf);
    const pos = new Int16Array(n * 4), nor = new Int8Array(n * 4), info = new Uint16Array(n * 2), lm = new Uint16Array(n * 2), uv = new Uint16Array(n * 2), col = new Uint8Array(n * 4);
    const bytes = new Uint8Array(buf);
    for (let i = 0, o = 0; i < n; i++, o += 24) {
      pos[i * 4] = v.getInt16(o, true); pos[i * 4 + 1] = v.getInt16(o + 2, true); pos[i * 4 + 2] = v.getInt16(o + 4, true); pos[i * 4 + 3] = 1;
      info[i * 2] = v.getUint16(o + 6, true); info[i * 2 + 1] = bytes[o + 11];
      nor[i * 4] = v.getInt8(o + 8); nor[i * 4 + 1] = v.getInt8(o + 9); nor[i * 4 + 2] = v.getInt8(o + 10);
      col[i * 4] = bytes[o + 12]; col[i * 4 + 1] = bytes[o + 13]; col[i * 4 + 2] = bytes[o + 14]; col[i * 4 + 3] = 255;
      lm[i * 2] = v.getUint16(o + 16, true); lm[i * 2 + 1] = v.getUint16(o + 18, true);
      uv[i * 2] = v.getUint16(o + 20, true); uv[i * 2 + 1] = v.getUint16(o + 22, true);
    }
    for (const c of this.data.cells) if (c.parts.e) for (let i = c.parts.e[0]; i < c.parts.e[0] + c.parts.e[1] * 4; i++) info[i * 2 + 1] += LAYER_GLOW;
    const index = new Uint32Array((n / 4) * 6);
    for (let q = 0, i = 0; q < n; q += 4) { index[i++] = q; index[i++] = q + 1; index[i++] = q + 2; index[i++] = q; index[i++] = q + 2; index[i++] = q + 3; }
    const A = { position: new THREE.BufferAttribute(pos, 4), normal: new THREE.BufferAttribute(nor, 4, true), aInfo: new THREE.BufferAttribute(info, 2), aLm: new THREE.BufferAttribute(lm, 2, true), aUv: new THREE.BufferAttribute(uv, 2, true), aCol: new THREE.BufferAttribute(col, 4, true) };
    const ix = new THREE.BufferAttribute(index, 1);
    this.mats = { full: { map: makeMapMaterial(this.shared, false), decal: makeMapMaterial(this.shared, true), glass: makeGlassMaterial(this.shared) }, lite: makeLowMaterials(this.shared) };
    this.data.cells.forEach((c, id) => {
      const list: THREE.Mesh[] = [], b = c.box;
      const grow = c.zone === 'shop' ? 0.6 : 0.9, mid = new THREE.Vector3((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2);
      const sphere = new THREE.Sphere(mid.clone().divideScalar(UNIT), (Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) / 2 + grow) / UNIT);
      const add = (first: number, quads: number, kind: Kind, order: number, cast: boolean) => {
        const g = new THREE.BufferGeometry();
        for (const [k, a] of Object.entries(A)) g.setAttribute(k, a);
        g.setIndex(ix); g.setDrawRange((first / 4) * 6, quads * 6); g.boundingSphere = sphere;
        const m = new THREE.Mesh(g, this.mats.full[kind]);
        m.scale.setScalar(UNIT); m.updateMatrix(); m.matrixAutoUpdate = false; m.renderOrder = order; m.visible = false; m.castShadow = cast; m.userData.cast = cast; m.userData.kind = kind;
        list.push(m); this.group.add(m);
      };
      const { m, e, d, g } = c.parts;
      if (m) add(m[0], m[1] + (e?.[1] ?? 0), 'map', 0, true); // emissive quads follow the map quads
      if (d) add(d[0], d[1], 'decal', 1, false);
      if (g) add(g[0], g[1], 'glass', 2, false);
      this.meshes.push(list);
    });
  }

  private inside(c: Cell, x: number, y: number, z: number) { const b = c.box; return x >= b[0] - 0.2 && x <= b[3] + 0.2 && z >= b[2] - 0.2 && z <= b[5] + 0.2 && y >= b[1] - 0.1 && y < b[1] + 6.4; }

  /** Shows only the cells that can be seen from where the player stands. */
  updateVisibility(x: number, y: number, z: number): boolean {
    const cs = this.data.cells;
    if (this.current >= 0 && this.inside(cs[this.current], x, y, z)) return false;
    let best = -1;
    for (let i = 0; i < cs.length; i++) if (this.inside(cs[i], x, y, z)) { best = i; break; }
    if (best < 0 || best === this.current) return false;
    this.current = best;
    const on = new Set(cs[best].vis);
    this.meshes.forEach((l, i) => l.forEach((m) => { m.visible = on.has(i); }));
    return true;
  }
  /** Only cells near the flame render into its shadow map. */
  updateShadowCasters(p: THREE.Vector3, range: number) {
    this.data.cells.forEach((c, i) => {
      const b = c.box, dx = Math.max(b[0] - p.x, 0, p.x - b[3]), dy = Math.max(b[1] - p.y, 0, p.y - b[4]), dz = Math.max(b[2] - p.z, 0, p.z - b[5]);
      const near = dx * dx + dy * dy + dz * dz < range * range;
      for (const m of this.meshes[i]) if (m.userData.cast) m.castShadow = near;
    });
  }

  isLit(name: string) { const i = this.byName.get(name); return i !== undefined && this.want[i] > 0; }
  lampLevel(i: number) { return this.lamp[i]; }
  setLamp(i: number, on: boolean, delay = 0) { this.want[i] = on ? 1 : 0; this.delay[i] = delay; }
  /** Turns a shop, or every mall and service cell of a storey, on or off. */
  toggle(target: string): boolean {
    const one = this.byName.get(target);
    if (one !== undefined) { const on = this.want[one] === 0; this.setLamp(one, on); return on; }
    const ids = this.data.cells.map((c, i) => [c, i] as const).filter(([c]) => c.name.startsWith(target) && c.zone !== 'shop').map(([, i]) => i);
    const on = this.want[ids[0]] === 0, cur = this.data.cells[Math.max(0, this.current)].box;
    for (const i of ids) { const b = this.data.cells[i].box; this.setLamp(i, on, on ? 0.25 + Math.hypot((b[0] + b[3] - cur[0] - cur[3]) / 2, (b[2] + b[5] - cur[2] - cur[5]) / 2) * 0.035 : 0); }
    return on;
  }
  update(dt: number, time: number) {
    let dirty = false;
    for (let i = 0; i < this.lamp.length; i++) {
      if (this.delay[i] > 0) { this.delay[i] -= dt; continue; }
      if (this.lamp[i] === this.want[i]) {
        if (this.want[i] && this.failing.has(i)) {
          // mostly steady, with slow dips; kept under three changes a second on purpose
          const a = Math.sin(time * 1.1 + i) + Math.sin(time * 2.7 + i * 2) * 0.8 + Math.sin(time * 5.3) * 0.35;
          this.cellData[i * 4] = a < -0.85 ? 18 : a < -0.6 ? 120 : 235; dirty = true;
        }
        continue;
      }
      if (this.want[i] > this.lamp[i]) {
        // fluorescent start: a few stutters, then steady
        const t = this.lamp[i] + dt * 0.9; this.lamp[i] = Math.min(1, t);
        const v = t >= 1 ? 1 : (Math.sin(time * 61 + i) * Math.sin(time * 23 + i * 3) > 0.35 - t * 0.5 ? t : t * 0.15);
        this.cellData[i * 4] = v * 255;
      } else { this.lamp[i] = Math.max(0, this.lamp[i] - dt * 6); this.cellData[i * 4] = this.lamp[i] * 255; }
      dirty = true;
    }
    if (dirty) this.cellTex.needsUpdate = true;
    this.shared.uTime.value = time;
  }
}
