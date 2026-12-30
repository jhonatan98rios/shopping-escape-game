import { describe, expect, test } from 'bun:test';
import { readStick, STICK } from '../src/touch';

describe('touch stick', () => {
  test('a resting thumb does not walk', () => {
    expect(readStick(0, 0)).toEqual({ forward: 0, right: 0, run: false });
    expect(readStick(4, -4)).toEqual({ forward: 0, right: 0, run: false });
  });
  test('up is forward, right is right', () => {
    const up = readStick(0, -STICK), right = readStick(STICK, 0);
    expect(up.forward).toBeCloseTo(1); expect(up.right).toBeCloseTo(0);
    expect(right.right).toBeCloseTo(1); expect(right.forward).toBeCloseTo(0);
  });
  test('speed grows with travel and never passes 1', () => {
    let last = 0;
    for (let d = 8; d < 300; d += 4) { const s = readStick(d * 0.6, -d * 0.8), v = Math.hypot(s.forward, s.right); expect(v).toBeGreaterThanOrEqual(last - 1e-9); expect(v).toBeLessThanOrEqual(1 + 1e-9); last = v; }
  });
  test('runs only when pushed far and forwards', () => {
    expect(readStick(0, -STICK).run).toBe(false);
    expect(readStick(0, -STICK * 1.5).run).toBe(true);
    expect(readStick(0, STICK * 2).run).toBe(false);
    expect(readStick(STICK * 2, 0).run).toBe(false);
  });
});
