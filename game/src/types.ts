export type Vec3 = [number, number, number];
export type Zone = 'shop' | 'corridor' | 'atrium' | 'service' | 'room' | 'stairs';
export type Part = 'm' | 'e' | 'd' | 'g';

export interface Cell {
  name: string;
  floor: number;
  zone: Zone;
  /** min xyz, max xyz */
  box: number[];
  /** material -> [first vertex, quad count] */
  parts: Partial<Record<Part, [number, number]>>;
  /** ids of cells that can be seen from this one */
  vis: number[];
  /** shop name shown to the player */
  label?: string;
  /** what a back room is for */
  room?: string;
  /** cool white lighting, and battery lights that shine blue instead of red */
  cool?: boolean;
}

export interface Interact { kind: 'light' | 'power'; pos: Vec3; target: string }

export type MallState = 'before' | 'outbreak';

export interface MallData {
  state: MallState;
  /** cells that start with power: [id, 2 = steady | 3 = failing] */
  power: [number, number][];
  stride: number;
  vertices: number;
  lightmap: number;
  spawn: { pos: Vec3; yaw: number };
  floors: string[];
  cells: Cell[];
  boxes: number[][];
  /** axis (0 = x, 1 = z), a0, a1, b0, b1, y at a0, y at a1, rail height (0 = walkable ramp) */
  slopes: number[][];
  interact: Interact[];
  markers: { kind: string; pos: Vec3 }[];
  glows: Vec3[];
}
