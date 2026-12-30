export type Vec3 = [number, number, number];
export type Zone = 'loja' | 'corredor' | 'atrio' | 'servico' | 'sala' | 'escada';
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
  nome?: string;
  tipo?: string;
  /** cool white lighting, and battery lights that shine blue instead of red */
  fria?: boolean;
}

export interface Interact { kind: 'luz' | 'energia'; pos: Vec3; target: string }

export type MallState = 'antes' | 'surto';

export interface MallData {
  state: MallState;
  /** cells that start with power: [id, 2 = steady | 3 = failing] */
  power: [number, number][];
  stride: number;
  vertices: number;
  lightmap: number;
  spawn: { pos: Vec3; yaw: number };
  andares: string[];
  cells: Cell[];
  boxes: number[][];
  /** axis (0 = x, 1 = z), a0, a1, b0, b1, y at a0, y at a1, rail height (0 = walkable ramp) */
  slopes: number[][];
  interact: Interact[];
  markers: { kind: string; pos: Vec3 }[];
  glows: Vec3[];
}
