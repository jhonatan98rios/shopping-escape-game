import { expect, test } from 'bun:test';
import { defaultResolution } from '../src/quality';

test('default resolution: light on phones, sharp elsewhere', () => {
  expect(defaultResolution(3, true)).toBe(0.25);
  expect(defaultResolution(2, true)).toBe(0.5);
  expect(defaultResolution(1, true)).toBe(0.75);
  expect(defaultResolution(1, false)).toBe(1);
  expect(defaultResolution(2, false)).toBe(1);
  expect(defaultResolution(3, false)).toBe(0.5);
});
