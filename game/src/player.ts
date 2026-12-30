import type { CollisionWorld } from './collision';
import type { Vec3 } from './types';

export interface Input { forward: number; right: number; run: boolean; crouch: boolean }

export const RADIUS = 0.3;
const STEP = 0.2, SNAP = 0.35, GRAVITY = 18;
const STAND = { height: 1.72, eye: 1.62 }, CROUCH = { height: 1.05, eye: 0.86 };
const SPEED = { walk: 2.7, run: 4.7, crouch: 1.35 };
const ease = (rate: number, dt: number) => 1 - Math.exp(-rate * dt);

/** First-person walker. Pure logic, so tests can drive it without a browser. */
export class Player {
  x: number; y: number; z: number;
  vx = 0; vy = 0; vz = 0;
  yaw: number; pitch = 0;
  crouched = false;
  grounded = true;
  running = false;
  eye = STAND.eye;
  /** eye height in the world, smoothed so stairs feel like a slope */
  eyeY: number;
  /** metres walked, drives head bob and footsteps */
  travel = 0;
  private stride = 0;
  onStep?: (loud: number) => void;

  constructor(private world: CollisionWorld, spawn: Vec3, yaw: number) {
    [this.x, this.y, this.z] = spawn;
    this.yaw = yaw;
    this.eyeY = this.y + this.eye;
  }

  get speed() { return Math.hypot(this.vx, this.vz); }

  teleport(x: number, y: number, z: number, yaw = this.yaw, pitch = 0) {
    Object.assign(this, { x, y, z, yaw, pitch, vx: 0, vy: 0, vz: 0 });
    this.eyeY = y + this.eye;
  }

  look(dx: number, dy: number, sens: number) {
    this.yaw -= dx * sens;
    this.pitch = Math.max(-1.45, Math.min(1.45, this.pitch - dy * sens));
  }

  update(dt: number, i: Input) {
    if (i.crouch) this.crouched = true;
    else if (this.crouched && this.world.ceiling(this.x, this.z, this.y + 0.6, RADIUS * 0.8) - this.y > STAND.height) this.crouched = false;
    const body = this.crouched ? CROUCH : STAND;
    this.eye += (body.eye - this.eye) * ease(11, dt);

    let f = i.forward, r = i.right;
    const len = Math.hypot(f, r);
    if (len > 1) { f /= len; r /= len; }
    this.running = i.run && !this.crouched && f > 0.1;
    const top = this.crouched ? SPEED.crouch : this.running ? SPEED.run : SPEED.walk * (f < -0.1 ? 0.8 : 1);
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    const wx = (-s * f + c * r) * top, wz = (-c * f - s * r) * top;
    const k = ease(len > 0.01 ? 11 : 15, dt);
    this.vx += (wx - this.vx) * k;
    this.vz += (wz - this.vz) * k;

    const n = Math.max(1, Math.ceil((this.speed * dt) / 0.08));
    const x0 = this.x, z0 = this.z;
    for (let j = 0; j < n; j++) this.move((this.vx * dt) / n, (this.vz * dt) / n, dt / n, body.height);
    // walking into a wall must not leave stored speed behind
    const mx = (this.x - x0) / dt, mz = (this.z - z0) / dt;
    if (Math.abs(mx) < Math.abs(this.vx) * 0.5) this.vx = mx;
    if (Math.abs(mz) < Math.abs(this.vz) * 0.5) this.vz = mz;

    const d = Math.hypot(this.x - x0, this.z - z0);
    if (this.grounded) {
      this.travel += d;
      this.stride += d;
      const gait = this.crouched ? 0.85 : this.running ? 1.25 : 0.95;
      if (this.stride > gait) { this.stride = 0; this.onStep?.(this.crouched ? 0.25 : this.running ? 1 : 0.55); }
    }
    const eyeTarget = this.y + this.eye;
    this.eyeY += (eyeTarget - this.eyeY) * ease(20, dt);
    if (Math.abs(eyeTarget - this.eyeY) > 0.6) this.eyeY = eyeTarget;
  }

  private move(dx: number, dz: number, dt: number, height: number) {
    this.x += dx; this.z += dz;
    this.world.resolve(this, RADIUS, this.y + STEP, this.y + height);
    const g = this.world.ground(this.x, this.z, this.y + STEP + 0.01);
    if (g >= this.y - (this.grounded ? SNAP : 0) && this.vy <= 0) { this.y = g; this.vy = 0; this.grounded = true; }
    else { this.grounded = false; this.vy -= GRAVITY * dt; this.y += this.vy * dt; if (this.y < g) { this.y = g; this.vy = 0; this.grounded = true; } }
  }
}
