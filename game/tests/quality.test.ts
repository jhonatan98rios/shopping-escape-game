import { expect, test } from 'bun:test';
import { defaultResolution, PRESETS } from '../src/quality';

test('default resolution: light on phones, sharp elsewhere', () => {
  expect(defaultResolution(3, true)).toBe(0.25);
  expect(defaultResolution(2, true)).toBe(0.5);
  expect(defaultResolution(1, true)).toBe(0.75);
  expect(defaultResolution(1, false)).toBe(1);
  expect(defaultResolution(2, false)).toBe(1);
  expect(defaultResolution(3, false)).toBe(0.5);
});

test('presets go from light to heavy, and only low uses the light renderer', () => {
  const p = Object.values(PRESETS);
  expect(Object.keys(PRESETS)).toEqual(['low', 'medium', 'high', 'max']);
  expect(p.map((q) => q.lite)).toEqual([true, false, false, false]);
  for (let i = 1; i < p.length; i++) { expect(p[i].shadow).toBeGreaterThan(p[i - 1].shadow); expect(p[i].msaa).toBeGreaterThanOrEqual(p[i - 1].msaa); }
});
