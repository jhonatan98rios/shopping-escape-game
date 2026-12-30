export type Quality = 'low' | 'medium' | 'high';

export interface Preset {
  msaa: number;
  shadow: number;
  outline: boolean;
  /** light shafts and floating dust */
  air: boolean;
}

export const PRESETS: Record<Quality, Preset> = {
  low: { msaa: 0, shadow: 512, outline: false, air: false },
  medium: { msaa: 2, shadow: 1024, outline: true, air: true },
  high: { msaa: 4, shadow: 2048, outline: true, air: true },
};

const KEY = 'aurora.quality';

export function loadQuality(): Quality {
  try { const q = localStorage.getItem(KEY); if (q && q in PRESETS) return q as Quality; } catch { /* storage blocked */ }
  return matchMedia('(pointer: coarse)').matches ? 'low' : 'high';
}
export function saveQuality(q: Quality) { try { localStorage.setItem(KEY, q); } catch { /* storage blocked */ } }

/** Share of the screen's real pixels, per side. Independent of the preset. */
export const RESOLUTIONS = [0.25, 0.5, 0.75, 1] as const;
export type Resolution = (typeof RESOLUTIONS)[number];
const RES_KEY = 'aurora.resolution';

/** Phones: the lightest choice that is still readable. Others: the sharpest up to 2 pixels per CSS pixel. */
export function defaultResolution(pixelRatio: number, touch: boolean): Resolution {
  return (touch ? RESOLUTIONS.find((r) => r * pixelRatio >= 0.75) : RESOLUTIONS.findLast((r) => r * pixelRatio <= 2)) ?? (touch ? 1 : 0.25);
}
export function loadResolution(): Resolution {
  try { const r = Number(localStorage.getItem(RES_KEY)); if ((RESOLUTIONS as readonly number[]).includes(r)) return r as Resolution; } catch { /* storage blocked */ }
  return defaultResolution(window.devicePixelRatio, matchMedia('(pointer: coarse)').matches);
}
export function saveResolution(r: Resolution) { try { localStorage.setItem(RES_KEY, String(r)); } catch { /* storage blocked */ } }
