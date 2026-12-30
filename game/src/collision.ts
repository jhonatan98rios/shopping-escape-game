import type { MallData } from './types';

const CELL = 2;
const key = (x: number, z: number) => (x + 512) * 1024 + (z + 512);

/** Static world made of axis-aligned boxes and straight ramps. No physics engine: nothing to jitter or snag on. */
export class CollisionWorld {
  private grid = new Map<number, number[]>();
  private stamp: Uint32Array;
  private tick = 0;
  private near: number[] = [];

  constructor(readonly boxes: number[][], readonly slopes: number[][]) {
    this.stamp = new Uint32Array(boxes.length);
    boxes.forEach((b, i) => {
      for (let x = Math.floor((b[0] - 0.5) / CELL); x <= Math.floor((b[3] + 0.5) / CELL); x++)
        for (let z = Math.floor((b[2] - 0.5) / CELL); z <= Math.floor((b[5] + 0.5) / CELL); z++) {
          const k = key(x, z);
          let l = this.grid.get(k);
          if (!l) this.grid.set(k, (l = []));
          l.push(i);
        }
    });
  }

  static from(d: Pick<MallData, 'boxes' | 'slopes'>) { return new CollisionWorld(d.boxes, d.slopes); }

  private query(x: number, z: number): number[] {
    this.near.length = 0;
    const id = ++this.tick;
    const l = this.grid.get(key(Math.floor(x / CELL), Math.floor(z / CELL)));
    if (l) for (const i of l) if (this.stamp[i] !== id) { this.stamp[i] = id; this.near.push(i); }
    return this.near;
  }

  /** Height of a ramp under (x, z), or null when outside its footprint grown by m. */
  private rampY(s: number[], x: number, z: number, m = 0): number | null {
    const a = s[0] === 0 ? x : z, b = s[0] === 0 ? z : x;
    if (a < s[1] - m || a > s[2] + m || b < s[3] - m || b > s[4] + m) return null;
    const t = Math.min(1, Math.max(0, (a - s[1]) / (s[2] - s[1])));
    return s[5] + (s[6] - s[5]) * t;
  }

  /** Highest surface not above maxY. */
  ground(x: number, z: number, maxY: number, foot = 0.12): number {
    let g = -Infinity;
    for (const i of this.query(x, z)) {
      const b = this.boxes[i];
      if (b[4] <= maxY && b[4] > g && x > b[0] - foot && x < b[3] + foot && z > b[2] - foot && z < b[5] + foot) g = b[4];
    }
    for (const s of this.slopes) {
      if (s[7] > 0) continue;
      const y = this.rampY(s, x, z);
      if (y !== null && y <= maxY && y > g) g = y;
    }
    return g;
  }

  /** Lowest obstacle bottom above y, used to know if there is room to stand up. */
  ceiling(x: number, z: number, y: number, r: number): number {
    let c = Infinity;
    for (const i of this.query(x, z)) {
      const b = this.boxes[i];
      if (b[1] > y && b[1] < c && x > b[0] - r && x < b[3] + r && z > b[2] - r && z < b[5] + r) c = b[1];
    }
    return c;
  }

  /** Pushes a vertical cylinder out of everything between y0 and y1. Mutates p. */
  resolve(p: { x: number; z: number }, r: number, y0: number, y1: number) {
    for (let pass = 0; pass < 4; pass++) {
      let moved = false;
      for (const i of this.query(p.x, p.z)) {
        const b = this.boxes[i];
        if (b[4] <= y0 || b[1] >= y1) continue;
        if (this.push(p, r, b[0], b[2], b[3], b[5])) moved = true;
      }
      for (const s of this.slopes) {
        const y = this.rampY(s, p.x, p.z, r);
        if (y === null) continue;
        const top = y + s[7];
        if (top <= y0 || y - 0.5 >= y1) continue;
        const [x0, z0, x1, z1] = s[0] === 0 ? [s[1], s[3], s[2], s[4]] : [s[3], s[1], s[4], s[2]];
        if (this.push(p, r, x0, z0, x1, z1)) moved = true;
      }
      if (!moved) return;
    }
  }

  private push(p: { x: number; z: number }, r: number, x0: number, z0: number, x1: number, z1: number): boolean {
    const cx = Math.min(x1, Math.max(x0, p.x)), cz = Math.min(z1, Math.max(z0, p.z));
    const dx = p.x - cx, dz = p.z - cz, d2 = dx * dx + dz * dz;
    if (d2 >= r * r - 1e-9) return false;
    if (d2 > 1e-10) {
      const d = Math.sqrt(d2), k = (r - d) / d;
      p.x += dx * k; p.z += dz * k;
    } else {
      const l = p.x - x0, rr = x1 - p.x, n = p.z - z0, f = z1 - p.z, m = Math.min(l, rr, n, f);
      if (m === l) p.x = x0 - r; else if (m === rr) p.x = x1 + r; else if (m === n) p.z = z0 - r; else p.z = z1 + r;
    }
    return true;
  }
}
