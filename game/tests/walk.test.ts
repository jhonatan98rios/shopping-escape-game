import { describe, expect, test } from 'bun:test';
import before from '../public/map/before/mall.json';
import outbreak from '../public/map/outbreak/mall.json';
import { CollisionWorld } from '../src/collision';
import { Player, RADIUS } from '../src/player';
import type { MallData, Vec3 } from '../src/types';

for (const [state, data] of Object.entries({ before, outbreak })) describe(state, () => {
const mall = data as unknown as MallData;
const world = CollisionWorld.from(mall);
const DT = 1 / 60;
const still = { forward: 0, right: 0, run: false, crouch: false };
const cell = (n: string) => mall.cells.find((c) => c.name === n)!;

/** Walks the real controller through waypoints. Fails when it stops making progress. */
function walk(from: Vec3, path: Vec3[], run = false) {
  const p = new Player(world, from, 0);
  for (const [i, [tx, ty, tz]] of path.entries()) {
    let best = Infinity, stuck = 0;
    while (true) {
      const dx = tx - p.x, dz = tz - p.z, d = Math.hypot(dx, dz);
      if (d < 0.35) break;
      p.yaw = Math.atan2(-dx, -dz);
      p.update(DT, { ...still, forward: 1, run });
      if (d < best - 0.005) { best = d; stuck = 0; } else if (++stuck > 90) throw new Error(`stuck before waypoint ${i} (${tx}, ${ty}, ${tz}) at ${p.x.toFixed(2)}, ${p.y.toFixed(2)}, ${p.z.toFixed(2)}`);
      if (p.y < -1) throw new Error(`fell out of the map near waypoint ${i}`);
    }
    if (Math.abs(p.y - ty) > 0.4) throw new Error(`waypoint ${i}: height ${p.y.toFixed(2)}, expected ${ty}`);
  }
  return p;
}

describe('walking', () => {
  test('stands on the floor at the spawn point', () => {
    const p = new Player(world, mall.spawn.pos, 0);
    for (let i = 0; i < 120; i++) p.update(DT, still);
    expect(p.grounded).toBe(true);
    expect(p.y).toBeCloseTo(0, 3);
  });

  for (const run of [false, true]) test(`emergency stairs, up and down, ${run ? 'running' : 'walking'}`, () => {
    for (const s of [-1, 1]) {
      const up: Vec3[] = [];
      for (let k = 0; k < 3; k++) { const y = k * 6.4; up.push([s * 48.8, y, 3.5], [s * 50.3, y, 3.3], [s * 50.3, y + 3.2, -3.3], [s * 48.7, y + 3.2, -3.3], [s * 48.7, y + 6.4, 3.5]); }
      const p = walk([s * 46.5, 0, 3.5], up, run);
      expect(p.y).toBeCloseTo(19.2, 1);
      walk([p.x, p.y, p.z], [...up].reverse(), run);
    }
  });

  for (const run of [false, true]) test(`escalators, up and down, ${run ? 'running' : 'walking'}`, () => {
    for (let k = 0; k < 3; k++) for (const s of [-1, 1]) {
      const z = (k % 2 === 0 ? 4.7 : -4.7) * s, y = k * 6.4;
      const a: Vec3 = [s * 25.6, y, z], b: Vec3 = [s * 41.4, y + 6.4, z];
      walk(a, [b], run); walk(b, [a], run);
    }
  });

  test('every open shop can be crossed from the corridor to its back exit', () => {
    const shops = mall.cells.filter((c) => c.zone === 'shop');
    expect(shops.length).toBeGreaterThan(20);
    for (const c of shops) {
      const [x0, y, z0, x1, , z1] = c.box, m = (x0 + x1) / 2;
      const front = [z0, z1].find((z) => Math.abs(Math.abs(z) - 15) < 0.1 || Math.abs(Math.abs(z) - 7) < 0.1)!;
      const inward = front === z0 ? 1 : -1, deep = z1 - z0 > 10;
      const path: Vec3[] = [[m, y, front + inward * 1.5], [m, y, front + inward * 6]];
      if (deep) path.push([m, y, front + inward * 11], [m, y, front + inward * 13.5]);
      try { walk([m, y, front - inward * 1.6], [...path, ...[...path].reverse()], true); } catch (e) { throw new Error(`${c.name}: ${(e as Error).message}`); }
    }
  });

  test('service corridors run the full length of each storey', () => {
    for (let k = 0; k < 4; k++) for (const s of [-1, 1]) { const y = k * 6.4; walk([-44, y, s * 28.45], [[44, y, s * 28.45]], true); walk([s * 46.4, y, -27], [[s * 46.4, y, 27]], true); }
  });
});

describe('hiding', () => {
  test('cannot stand up under something low', () => {
    const w = new CollisionWorld([[-5, -1, -5, 5, 0, 5], [-1, 1.2, -1, 1, 1.4, 1]], []);
    const p = new Player(w, [0, 0, 3], 0);
    for (let i = 0; i < 180; i++) p.update(DT, { ...still, forward: p.z > 0 ? 1 : 0, crouch: true });
    expect(Math.abs(p.z)).toBeLessThan(0.4);
    for (let i = 0; i < 30; i++) p.update(DT, still);
    expect(p.crouched).toBe(true);
  });
});

describe('robustness', () => {
  // Random sprinting with sudden turns, in every cell: must never leave the building, fall, or end up inside something.
  test('random walks never escape or get trapped', () => {
    let seed = 7;
    const rnd = () => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);
    const bad: string[] = [];
    for (const c of mall.cells) {
      const b = c.box, open: Vec3[] = [];
      for (let t = 0; t < 200 && open.length < 3; t++) {
        const x = b[0] + 0.5 + rnd() * (b[3] - b[0] - 1), z = b[2] + 0.5 + rnd() * (b[5] - b[2] - 1), q = { x, z };
        if (Math.abs(world.ground(x, z, b[1] + 0.1) - b[1]) > 0.02) continue;
        world.resolve(q, RADIUS, b[1] + 0.2, b[1] + 1.72);
        if (Math.hypot(q.x - x, q.z - z) < 1e-6) open.push([x, b[1], z]);
      }
      if (!open.length) bad.push(`${c.name}: no free spot`);
      for (const o of open) {
        const p = new Player(world, o, rnd() * 6.28);
        let moved = 0, air = 0;
        for (let i = 0; i < 60 * 20; i++) {
          if (i % 40 === 0) p.yaw += (rnd() - 0.5) * 3.5;
          const x = p.x, z = p.z;
          p.update(DT, { forward: 1, right: rnd() < 0.3 ? 1 : 0, run: true, crouch: i % 400 > 300 });
          moved += Math.hypot(p.x - x, p.z - z); air = p.grounded ? 0 : air + 1;
          if (air > 90 || p.y < -0.5 || Math.abs(p.x) > 51.3 || Math.abs(p.z) > 30.3) { bad.push(`${c.name}: left the map at ${p.x.toFixed(1)}, ${p.y.toFixed(1)}, ${p.z.toFixed(1)}`); break; }
        }
        if (moved < 5) bad.push(`${c.name}: trapped at ${o.map((v) => v.toFixed(1))}`);
      }
    }
    expect(bad).toEqual([]);
  }, 60000);
});

describe('map data', () => {
  test('every place the player can be belongs to a cell, and visibility is symmetric', () => {
    mall.cells.forEach((c, i) => { expect(c.vis).toContain(i); for (const v of c.vis) expect(mall.cells[v].vis).toContain(i); });
    expect(cell('P1_ATR_W')).toBeDefined();
  });
});
});
