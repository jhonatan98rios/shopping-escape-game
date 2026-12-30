/** Thumb travel, in CSS pixels, for full walking speed. */
export const STICK = 52;
const DEAD = 0.14, RUN = 1.35;

export interface Stick { forward: number; right: number; run: boolean }

/** Thumb offset from where it landed -> walking input. Pushing well past the ring, forwards, runs. */
export function readStick(dx: number, dy: number): Stick {
  const x = dx / STICK, y = -dy / STICK, len = Math.hypot(x, y);
  if (len < DEAD) return { forward: 0, right: 0, run: false };
  const k = Math.min(1, (len - DEAD) / (1 - DEAD)) / len;
  return { forward: y * k, right: x * k, run: len > RUN && y / len > 0.5 };
}

/**
 * Two thumbs on the canvas: one that lands on the left walks, one that lands on the right looks.
 * Each finger keeps its job until it lifts, wherever it slides to. The ring is drawn by CSS from variables on `ui`.
 */
export class TouchControls {
  stick: Stick = readStick(0, 0);
  private walk: { id: number; x: number; y: number } | null = null;
  private view: { id: number; x: number; y: number } | null = null;
  private off: (() => void)[] = [];

  constructor(canvas: HTMLElement, private ui: HTMLElement, private active: () => boolean, private onLook: (dx: number, dy: number) => void) {
    const on = (t: EventTarget, k: string, f: (e: PointerEvent) => void) => { t.addEventListener(k, f as EventListener); this.off.push(() => t.removeEventListener(k, f as EventListener)); };
    on(canvas, 'pointerdown', (e) => {
      if (e.pointerType !== 'touch' || !this.active()) return;
      const p = { id: e.pointerId, x: e.clientX, y: e.clientY };
      if (e.clientX < window.innerWidth * 0.45) { if (!this.walk) { this.walk = p; this.draw(0, 0); } }
      else if (!this.view) this.view = p;
    });
    on(window, 'pointermove', (e) => {
      if (e.pointerId === this.walk?.id) {
        const dx = e.clientX - this.walk.x, dy = e.clientY - this.walk.y;
        this.stick = readStick(dx, dy); this.draw(dx, dy);
      } else if (e.pointerId === this.view?.id) {
        this.onLook(e.clientX - this.view.x, e.clientY - this.view.y);
        this.view.x = e.clientX; this.view.y = e.clientY;
      }
    });
    const up = (e: PointerEvent) => {
      if (e.pointerId === this.walk?.id) this.dropStick();
      else if (e.pointerId === this.view?.id) this.view = null;
    };
    on(window, 'pointerup', up); on(window, 'pointercancel', up);
  }

  private draw(dx: number, dy: number) {
    const s = this.ui.style, k = Math.min(1, STICK / (Math.hypot(dx, dy) || 1));
    s.setProperty('--stick-x', `${this.walk!.x}px`); s.setProperty('--stick-y', `${this.walk!.y}px`);
    s.setProperty('--thumb-x', `${dx * k}px`); s.setProperty('--thumb-y', `${dy * k}px`);
    this.ui.dataset.stick = this.stick.run ? 'run' : 'walk';
  }
  private dropStick() {
    this.walk = null; this.stick = readStick(0, 0);
    for (const v of ['--stick-x', '--stick-y', '--thumb-x', '--thumb-y']) this.ui.style.removeProperty(v);
    delete this.ui.dataset.stick;
  }
  /** Lets go of everything, e.g. when the game pauses with thumbs still down. */
  reset() { this.dropStick(); this.view = null; }
  dispose() { this.off.forEach((f) => f()); this.reset(); }
}
