import * as THREE from 'three';
import { CollisionWorld } from './collision';
import { Player } from './player';
import { World } from './world';
import { Sound } from './audio';
import { makeHand } from './hand';
import { Post } from './post';
import { Air } from './air';
import { TouchControls } from './touch';
import { PRESETS, type Quality, type Resolution } from './quality';
import type { Interact } from './types';

export interface Hud { prompt: string | null; area: { title: string; sub: string; id: number } | null; stats: string | null; crouch: boolean; lighter: boolean }

const REACH = 1.9;
const ROOMS: Record<string, string> = { safe: 'Sala segura', storage: 'Depósito', restroom: 'Banheiro', power: 'Quadro de energia' };

export class Engine {
  readonly player: Player;
  readonly collision: CollisionWorld;
  readonly camera = new THREE.PerspectiveCamera(72, 1, 0.06, 130);
  readonly renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private handScene = new THREE.Scene();
  private handCam = new THREE.PerspectiveCamera(50, 1, 0.01, 5);
  private hand = makeHand();
  private lighter = new THREE.SpotLight(0xffb066, 0, 13, 1.12, 0.8, 1.25);
  private halo = new THREE.PointLight(0xff9a4a, 0, 4.2, 1.7);
  private spill = new THREE.SpotLight(0xffe2b8, 0, 11, 1.0, 0.8, 1.2);
  private handLight = new THREE.PointLight(0xffb870, 0, 1, 1.2);
  private handFill = new THREE.HemisphereLight(0x6f86b8, 0x1a1a22, 0.35);
  private keys = new Set<string>();
  private lite = false;
  private crouch = false;
  private flame = 0; private flameWant = 0;
  private sway = new THREE.Vector2();
  private time = 0; private last = 0; private raf = 0; private frames = 0; private fpsT = 0; private fps = 0;
  private target: Interact | null = null;
  private hud: Hud = { prompt: null, area: null, stats: null, crouch: false, lighter: false };
  private showStats = false;
  private sound = new Sound();
  private glows: THREE.Points;
  private post = new Post();
  private air: Air;
  private off: (() => void)[] = [];
  playing = false;
  private everLocked = false; private dragLook = false;
  sensitivity = 0.0021; touchSensitivity = 0.0052;
  private touch: TouchControls;
  /** playing with fingers: no pointer capture, on-screen controls */
  touching = false;

  constructor(readonly canvas: HTMLCanvasElement, readonly world: World, private onHud: (h: Hud) => void, private onPlaying: (p: boolean) => void, private quality: Quality, private resolution: Resolution) {
    const r = (this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' }));
    r.autoClear = false; r.info.autoReset = false;
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap;
    this.scene.background = new THREE.Color(0.0035, 0.005, 0.009);
    this.collision = CollisionWorld.from(world.data);
    this.player = new Player(this.collision, world.data.spawn.pos, world.data.spawn.yaw);
    this.player.onStep = (l) => this.sound.step(l);
    if (world.data.state === 'outbreak') this.flame = this.flameWant = 1;
    this.camera.rotation.order = 'YXZ';
    this.lighter.castShadow = true;
    this.lighter.shadow.camera.near = 0.12; this.lighter.shadow.bias = -0.002; this.lighter.shadow.normalBias = 0.03;
    this.scene.add(world.group, this.lighter, this.lighter.target, this.halo, this.spill, this.spill.target);
    this.handScene.add(this.hand.group, this.handLight, this.handFill);
    this.glows = this.makeGlows(); this.scene.add(this.glows);
    this.air = new Air(world.shared, world.data); this.scene.add(this.air.group);
    this.touch = new TouchControls(canvas, canvas.parentElement!, () => this.playing, (dx, dy) => this.look(dx, dy, this.touchSensitivity));
    this.listen(); this.setQuality(quality);
  }

  /** Soft halos on emergency signs: the landmarks when everything else is black. */
  private makeGlows() {
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d')!, gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, 'rgba(90,255,150,.55)'); gr.addColorStop(0.35, 'rgba(50,220,110,.16)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(this.world.data.glows.flat(), 3));
    return new THREE.Points(geo, new THREE.PointsMaterial({ map: new THREE.CanvasTexture(c), size: 2.6, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  }

  private listen() {
    const on = <K extends keyof WindowEventMap>(t: EventTarget, k: K, f: (e: WindowEventMap[K]) => void) => { t.addEventListener(k, f as EventListener); this.off.push(() => t.removeEventListener(k, f as EventListener)); };
    on(window, 'resize', () => this.resize());
    on(window, 'blur', () => this.keys.clear());
    on(window, 'keydown', (e) => {
      if (e.code === 'F3') { e.preventDefault(); this.showStats = !this.showStats; return; }
      if (!this.playing) return;
      if (e.code === 'Escape' && this.dragLook) { this.setPlaying(false); return; }
      if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab'].includes(e.code)) e.preventDefault();
      this.keys.add(e.code);
      if (e.repeat) return;
      if (e.code === 'KeyC') this.toggleCrouch();
      if (e.code === 'KeyF') this.toggleLighter();
      if (e.code === 'KeyE') this.interact();
      if (e.code === 'KeyL' && this.showStats) this.world.data.cells.forEach((c, i) => this.world.setLamp(i, !this.world.isLit(c.name)));
    });
    on(window, 'keyup', (e) => this.keys.delete(e.code));
    on(document, 'mousemove' as 'mousemove', (e) => {
      if (!this.playing || (document.pointerLockElement !== this.canvas && !(this.dragLook && e.buttons))) return;
      // some browsers report one huge jump after the pointer is captured
      if (Math.abs(e.movementX) > 400 || Math.abs(e.movementY) > 400) return;
      this.look(e.movementX, e.movementY, this.sensitivity);
    });
    const lock = () => { const on = document.pointerLockElement === this.canvas; if (on) { this.everLocked = true; this.dragLook = false; } this.setPlaying(on); };
    // leaving the app or the full screen (the back gesture) pauses, as Esc does on a keyboard
    on(document, 'visibilitychange' as 'blur', () => { if (document.hidden && this.touching) this.setPlaying(false); });
    on(document, 'fullscreenchange' as 'blur', () => { if (!document.fullscreenElement && this.touching) this.setPlaying(false); });
    document.addEventListener('pointerlockchange', lock); this.off.push(() => document.removeEventListener('pointerlockchange', lock));
  }

  private look(dx: number, dy: number, sens: number) {
    this.player.look(dx, dy, sens);
    const k = sens * 0.057;
    this.sway.x = THREE.MathUtils.clamp(this.sway.x - dx * k, -0.03, 0.03);
    this.sway.y = THREE.MathUtils.clamp(this.sway.y + dy * k, -0.025, 0.025);
  }

  async play(touch = false) {
    this.sound.start();
    this.touching = touch;
    if (touch) { this.setPlaying(true); void this.fillScreen(); return; }
    try { await this.canvas.requestPointerLock(); } catch { /* handled below */ }
    // Browsers refuse the lock for about a second after Esc: the menu just stays open. A page that never got it
    // (embedded views) plays with drag-to-look instead.
    if (!this.everLocked) setTimeout(() => { if (!this.everLocked && !this.playing) { this.dragLook = true; this.setPlaying(true); } }, 300);
  }
  /** Full screen, on its side. iPhones allow neither from a page, so failing is fine. */
  private async fillScreen() {
    try {
      if (!document.fullscreenElement) await document.documentElement.requestFullscreen({ navigationUI: 'hide' });
      await (screen.orientation as ScreenOrientation & { lock(o: string): Promise<void> }).lock('landscape');
    } catch { /* plays in the page instead */ }
  }
  setPlaying(p: boolean) { if (p === this.playing) return; this.playing = p; this.keys.clear(); this.touch.reset(); if (!p) this.sound.suspend(); this.onPlaying(p); }
  toggleCrouch() { this.crouch = !this.crouch; }
  toggleLighter() { this.flameWant = this.flameWant ? 0 : 1; this.sound.lighter(this.flameWant > 0); }

  setQuality(q: Quality) {
    this.quality = q;
    const s = PRESETS[q], l = this.lighter.shadow;
    this.air.group.visible = s.air;
    this.lite = s.lite; this.spill.visible = this.lighter.visible = this.halo.visible = !s.lite;
    this.world.setLite(s.lite).catch((e) => console.error(e));
    if (s.shadow && l.mapSize.x !== s.shadow) { l.mapSize.set(s.shadow, s.shadow); l.map?.dispose(); l.map = null; }
    this.resize();
  }

  setResolution(r: Resolution) { this.resolution = r; this.resize(); }

  private resize() {
    const w = window.innerWidth, h = window.innerHeight, s = PRESETS[this.quality];
    this.renderer.setPixelRatio(window.devicePixelRatio * this.resolution);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = this.handCam.aspect = w / h;
    // held upright, a phone would see a narrow slit: open the view until it is about 50 degrees across
    this.camera.fov = Math.min(92, Math.max(72, 2 * THREE.MathUtils.radToDeg(Math.atan(0.466 / this.camera.aspect))));
    this.handCam.fov = this.camera.aspect < 1 ? 68 : 50;
    this.camera.updateProjectionMatrix(); this.handCam.updateProjectionMatrix();
    const b = this.renderer.getDrawingBufferSize(new THREE.Vector2());
    this.post.setup(b.x, b.y, s); this.air.setHeight(b.y);
  }

  private down(...k: string[]) { return k.some((c) => this.keys.has(c)) ? 1 : 0; }

  interact() {
    if (!this.target) return;
    this.sound.toggle(this.target.kind === 'power');
    this.world.toggle(this.target.target);
  }

  private findTarget() {
    const d = new THREE.Vector3(), f = this.camera.getWorldDirection(new THREE.Vector3());
    let best: Interact | null = null, score = 0.72;
    for (const i of this.world.data.interact) {
      d.set(...i.pos).sub(this.camera.position);
      const l = d.length();
      if (l > REACH) continue;
      const s = d.dot(f) / l;
      if (s > score) { score = s; best = i; }
    }
    this.target = best;
  }

  /** One lamp in the doorway of the nearest lit shop, so its light reaches the corridor. */
  private updateSpill(dt: number) {
    let best = -1, bd = 26;
    const p = this.player;
    this.world.data.cells.forEach((c, i) => {
      if (c.zone !== 'shop' || Math.abs(c.box[1] - p.y) > 4 || this.world.lampLevel(i) <= 0) return;
      const d = Math.hypot((c.box[0] + c.box[3]) / 2 - p.x, (c.box[2] + c.box[5]) / 2 - p.z);
      if (d < bd) { bd = d; best = i; }
    });
    let want = 0;
    if (best >= 0) {
      const b = this.world.data.cells[best].box, x = (b[0] + b[3]) / 2, front = [b[2], b[5]].find((z) => Math.abs(Math.abs(z) - 15) < 0.1 || Math.abs(Math.abs(z) - 7) < 0.1)!, out = front === b[2] ? -1 : 1;
      this.spill.position.set(x, b[1] + 3.1, front - out * 0.6); this.spill.target.position.set(x, b[1] - 0.6, front + out * 3.4);
      want = 16 * this.world.lampLevel(best);
    }
    this.spill.intensity += (want - this.spill.intensity) * Math.min(1, dt * 8);
  }

  step(dt: number) {
    this.time += dt;
    const p = this.player, w = this.world;
    const s = this.touch.stick;
    if (this.playing) p.update(dt, { forward: this.down('KeyW', 'ArrowUp') - this.down('KeyS', 'ArrowDown') + s.forward, right: this.down('KeyD', 'ArrowRight') - this.down('KeyA', 'ArrowLeft') + s.right, run: s.run || this.down('ShiftLeft', 'ShiftRight') > 0, crouch: this.crouch });
    const t = this.time, pace = Math.min(1, p.speed / 2.7), ph = p.travel * 3.3, bob = pace * (p.running ? 0.03 : 0.016);
    this.camera.position.set(p.x + Math.cos(p.yaw) * Math.cos(ph) * bob * 0.5, p.eyeY + Math.sin(ph * 2) * bob, p.z - Math.sin(p.yaw) * Math.cos(ph) * bob * 0.5);
    this.camera.rotation.set(p.pitch + Math.sin(t * 1.3) * 0.0025, p.yaw, 0);
    this.camera.updateMatrixWorld();

    // lighter: held low on the left, always a little unsteady
    this.flame += (this.flameWant - this.flame) * Math.min(1, dt * 9);
    const flick = 1 + Math.sin(t * 11.3) * 0.035 + Math.sin(t * 23.7 + 1) * 0.03 + Math.sin(t * 5.1) * 0.03 - pace * 0.06 * Math.abs(Math.sin(ph));
    const power = this.flame * flick;
    this.lighter.position.set(-0.2, -0.13 + Math.sin(t * 7) * 0.004, -0.12).applyMatrix4(this.camera.matrixWorld);
    this.lighter.target.position.set(0.06, -0.12, -3).applyMatrix4(this.camera.matrixWorld);
    this.halo.position.set(-0.2, -0.1, -0.1).applyMatrix4(this.camera.matrixWorld);
    this.lighter.intensity = 9.5 * power; this.halo.intensity = 0.6 * power;
    this.lighter.castShadow = !this.lite && this.flame > 0.02;
    w.shared.uLighter.value.set(this.lighter.position.x, this.lighter.position.y, this.lighter.position.z, power);
    w.shared.uAim.value.subVectors(this.lighter.target.position, this.lighter.position).normalize();

    // hand
    this.sway.multiplyScalar(Math.exp(-dt * 7));
    const g = this.hand.group, drop = (1 - this.flame) * 0.16 + (p.running ? 0.025 : 0);
    g.scale.setScalar(0.78); g.position.set((this.camera.aspect < 1 ? -0.13 * this.camera.aspect : -0.175) + this.sway.x + Math.cos(ph) * pace * 0.006, -0.092 + this.sway.y - Math.abs(Math.sin(ph)) * pace * 0.007 - drop + Math.sin(t * 1.3) * 0.0015, -0.36);
    g.rotation.set(0, 0.12, -0.03 + this.sway.x);
    this.hand.flame.scale.set(0.9 + Math.sin(t * 17) * 0.08, this.flame * flick * (1 + Math.sin(t * 13) * 0.08), 1); this.hand.flame.rotation.z = -this.sway.x * 12 + Math.sin(t * 6) * 0.06;
    this.hand.flame.visible = this.flame > 0.05;
    this.handLight.position.set(g.position.x + 0.03, g.position.y + 0.07, g.position.z + 0.05); this.handLight.intensity = 0.03 * power;

    if (w.updateVisibility(p.x, p.y + 0.2, p.z)) this.announce();
    if (!this.lite) w.updateShadowCasters(this.lighter.position, 13);
    w.update(dt, t);
    if (!this.lite) this.updateSpill(dt);
    this.findTarget();
    this.emit();
  }

  private areaId = 0; private areaName = '';
  private announce() {
    const c = this.world.data.cells[this.world.current], fl = `${c.floor + 1}º piso · ${this.world.data.floors[c.floor]}`;
    const title = c.label ?? (c.room ? ROOMS[c.room] : c.zone === 'service' ? 'Corredor de serviço' : c.zone === 'stairs' ? 'Escada de emergência' : 'Aurora Shopping');
    if (title + fl === this.areaName) return;
    this.areaName = title + fl;
    this.hud = { ...this.hud, area: { title, sub: fl, id: ++this.areaId } }; this.onHud(this.hud);
  }

  private emit() {
    const on = this.target && (this.target.kind === 'light' ? this.world.isLit(this.target.target) : this.world.isLit(this.target.target + 'ATR_W'));
    const prompt = this.target ? (this.target.kind === 'light' ? (on ? 'Apagar luzes da loja' : 'Acender luzes da loja') : on ? 'Desligar energia do andar' : 'Religar energia do andar') : null;
    const i = this.renderer.info.render, p = this.player;
    const stats = this.showStats ? `${this.fps} fps · ${i.calls} draws · ${(i.triangles / 1000).toFixed(0)}k tris\n${this.world.data.cells[Math.max(0, this.world.current)].name} · ${p.x.toFixed(1)} ${p.y.toFixed(1)} ${p.z.toFixed(1)}\nL: todas as luzes` : null;
    const crouch = this.crouch, lighter = this.flameWant > 0;
    if (prompt !== this.hud.prompt || crouch !== this.hud.crouch || lighter !== this.hud.lighter || (stats !== this.hud.stats && (this.frames % 15 === 0 || !stats))) { this.hud = { ...this.hud, prompt, stats, crouch, lighter }; this.onHud(this.hud); }
  }

  render() {
    const r = this.renderer;
    r.info.reset(); this.post.render(r, this.scene, this.camera, this.handScene, this.handCam);
  }

  start() {
    this.last = this.fpsT = performance.now();
    const loop = (now: number) => {
      this.raf = requestAnimationFrame(loop);
      const dt = Math.min(0.05, Math.max(0.001, (now - this.last) / 1000)); this.last = now;
      this.frames++;
      if (now - this.fpsT > 500) { this.fps = Math.round((this.frames * 1000) / (now - this.fpsT)); this.frames = 0; this.fpsT = now; }
      this.step(dt); this.render();
    };
    this.raf = requestAnimationFrame(loop);
  }
  dispose() { cancelAnimationFrame(this.raf); this.off.forEach((f) => f()); this.touch.dispose(); this.sound.suspend(); this.post.dispose(); this.renderer.dispose(); }
}
