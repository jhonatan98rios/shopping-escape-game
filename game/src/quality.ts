export type Quality = 'low' | 'medium' | 'high';

export interface Preset {
  /** share of the screen's own pixels, and the most pixels per CSS pixel */
  scale: number; maxRatio: number;
  msaa: number;
  shadow: number;
  outline: boolean;
  /** light shafts and floating dust */
  air: boolean;
}

export const PRESETS: Record<Quality, Preset> = {
  low: { scale: 0.75, maxRatio: 1, msaa: 0, shadow: 512, outline: false, air: false },
  medium: { scale: 1, maxRatio: 1, msaa: 2, shadow: 1024, outline: true, air: true },
  high: { scale: 1, maxRatio: 2, msaa: 4, shadow: 2048, outline: true, air: true },
};

const KEY = 'aurora.quality';

export function loadQuality(): Quality {
  try { const q = localStorage.getItem(KEY); if (q && q in PRESETS) return q as Quality; } catch { /* storage blocked */ }
  return matchMedia('(pointer: coarse)').matches ? 'low' : 'high';
}
export function saveQuality(q: Quality) { try { localStorage.setItem(KEY, q); } catch { /* storage blocked */ } }
