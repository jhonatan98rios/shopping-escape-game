import { expect, test } from 'bun:test';
import before from '../public/map/before/mall.json';
import outbreak from '../public/map/outbreak/mall.json';
import { CollisionWorld } from '../src/collision';
import type { MallData } from '../src/types';

const S = 0.2, R = 0.3, STEP = 0.21;

for (const [state, data] of Object.entries({ before, outbreak })) {
const mall = data as unknown as MallData;
const world = CollisionWorld.from(mall);

/** Flood fill with the player's own body from the spawn point. */
function flood(radius: number) {
  const seen = new Map<string, [number, number, number]>(), q: [number, number, number][] = [[Math.round(mall.spawn.pos[0] / S) * S, mall.spawn.pos[1], Math.round(mall.spawn.pos[2] / S) * S]]; // on the grid, so rounding never merges two nodes
  const id = (x: number, y: number, z: number) => `${Math.round(x / S)},${Math.round(z / S)},${Math.round(y / 0.8)}`;
  seen.set(id(...q[0]), q[0]);
  for (let h = 0; h < q.length; h++) {
    const [x, y, z] = q[h];
    for (const [dx, dz] of [[S, 0], [-S, 0], [0, S], [0, -S]]) {
      const nx = Math.round((x + dx) / S) * S, nz = Math.round((z + dz) / S) * S, g = world.ground(nx, nz, y + STEP);
      if (g < y - 0.36) continue;
      const k = id(nx, g, nz);
      if (seen.has(k)) continue;
      const p = { x: nx, z: nz };
      world.resolve(p, radius, g + 0.2, g + 1.72);
      if (Math.hypot(p.x - nx, p.z - nz) > 0.03) continue;
      seen.set(k, [nx, g, nz]); q.push([nx, g, nz]);
    }
  }
  return q;
}

test(state + ': every cell and every switch can be reached, with room to spare', () => {
  for (const radius of [R, 0.45]) {
    const pts = flood(radius), hit = new Set<number>();
    for (const [x, y, z] of pts) mall.cells.forEach((c, i) => { const b = c.box; if (!hit.has(i) && x > b[0] && x < b[3] && z > b[2] && z < b[5] && y > b[1] - 0.1 && y < b[1] + 3) hit.add(i); });
    expect(mall.cells.filter((_, i) => !hit.has(i)).map((c) => c.name)).toEqual([]);
    const far = mall.interact.filter((i) => !pts.some(([x, y, z]) => Math.hypot(x - i.pos[0], y + 1.62 - i.pos[1], z - i.pos[2]) < 1.5));
    expect(far).toEqual([]);
    expect(pts.every(([x, y, z]) => y > -0.1 && Math.abs(x) < 51.3 && Math.abs(z) < 30.3)).toBe(true);
  }
}, 60000);
}
