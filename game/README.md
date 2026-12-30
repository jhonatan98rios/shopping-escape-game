# Aurora Shopping

First-person exploration prototype: a closed mall during a power cut. Next.js 16, plain three.js, no physics engine.

```bash
bun install
bun run dev      # http://localhost:3000
bun run test     # walks the real controller through the whole map
bun run build && bun run start
```

## Controls

| Key | Action |
| --- | --- |
| WASD / arrows, mouse | walk, look |
| Shift | run |
| C | crouch (toggle; stays down while there is no headroom) |
| F | lighter |
| E | shop light switch, storey breaker |
| F3 | frame rate, draw calls, cell and position; then L switches every lamp |

On a touch screen (`src/touch.ts`):

| Finger | Action |
| --- | --- |
| Left thumb, anywhere on the left | walk; the further from where it landed, the faster. Push well past the ring to run |
| Right thumb, anywhere else | look |
| Buttons | lighter, crouch, pause, and the shop light or breaker when one is in reach |

The tap that starts the game picks the controls, so a laptop with a touch screen gets either. Android goes full screen and sideways; iPhones do not let a page do that, so there it plays inside the browser, upright or sideways.

In development, or with `?debug`, the engine is available as `window.mall`.

## Two states of the same mall

| State | How to open | What it is |
| --- | --- | --- |
| `outbreak` | default | Minutes after the outbreak began, in the middle of a crowded sale. Power is out, except for a few shops |
| `before` | `?map=before`, or the menu | The mall intact, lights on, sale running. For the opening of the game |

Both come from the same generator, so walls, shops and routes match. Damage only ever goes into `outbreak` (`tools/mall/outbreak.py`, inside `chaos` or behind `if OUTBREAK`). Keep it recent: dropped bags, tipped furniture, fresh blood. No dust, cracks, rust or decay.

## How the map is made

Everything in `public/map` is generated. Edit the scripts, not the output.

| Step | Command (from the repository root) | Output |
| --- | --- | --- |
| Textures | `python3 tools/mall/textures.py` | `tiles.webp`, `decals.webp`, `tools/mall/atlas.json` |
| Geometry, collision, visibility | `blender -b --factory-startup --python tools/mall/build.py -- --state outbreak` | `outbreak/mall.bin.gz`, `outbreak/mall.json`, `models/shopping_outbreak.blend` |
| Light | `blender -b --factory-startup --python tools/mall/bake.py -- 28 outbreak` | `outbreak/light_p1..4.webp` |
| Half-size copies for the low preset | `python3 tools/mall/low.py` | every `*_low.webp` |

Run geometry and light again with `before` for the other state. Run the half-size step last, after any change to textures or light, or the low preset shows the old ones.

Bake again after any geometry change: lightmap coordinates come from the geometry build. The number is samples; 6 is enough for a preview. Add storeys to bake only those: `-- 6 outbreak 4`.

- `tools/mall/shops.json`: brands, and which shops are open on each storey. To open a closed shop, add its number there, then run geometry and light. Numbers: 1-8 north row, 9-16 south row (both west to east), 17-20 island south, 21-23 island north.
- `tools/mall/seeds.json`: fixed random seeds. They keep the approved layout; changing one rearranges that part of the mall.
- `tools/mall/shops.py`: storefronts and one interior layout per kind of shop.
- `tools/mall/geom.py`: primitives and furniture. Solid furniture adds its own collision box.
- `tools/mall/outbreak.py`: sale decoration (both states), chaos (`outbreak` only), and which shops still have power (`LIT`: 2 steady, 3 failing).
- `tools/mall/iris.py`: íris, the VR and AR store on the top floor. It takes three slots (33.75 x 12 m), has its own random stream, and holds its opening party (both states) and its wreckage (`outbreak` only).
- `tools/mall/build.py`: mall, service corridors, stairs, escalators, export.

The `.blend` files are for looking around. Changes made in them do not reach the game.

## How it stays light

- One vertex buffer for the whole mall, and one draw per material per cell. Each cell stores the list of cells visible from it; the rest is never submitted.
- Light is baked per storey in four bands: occlusion, moonlight, lamps, battery-powered emergency lights. Lamp level is a value per cell, so switching a shop on costs nothing.
- The lighter is the only light with a shadow map, and the low preset has none. Occlusion also darkens its light, which keeps corners dark without screen-space effects.
- The ink look comes from the surface shader (`src/shader.ts`: five light bands with hatching on the dark side of each edge) and one full-screen pass that draws lines from the depth buffer (`src/post.ts`).

## Graphics and resolution

Two separate choices in the menu, both remembered by the browser. Values are in `src/quality.ts` (`low`, `medium`, `high`, `max`); the menu shows them in Portuguese, like all text the player reads.

| Preset | Renderer | Textures | Anti-aliasing | Lighter shadow | Ink lines | Dust and moonlight shafts |
| --- | --- | --- | --- | --- | --- | --- |
| Low | light | half size | none | none | no | no |
| Medium | full | full size | none | 512 | no | no |
| High | full | full size | 2x | 1024 | yes | yes |
| Max | full | full size | 4x | 2048 | yes | yes |

Low is a renderer of its own (`src/lowShader.ts`), made for weak phones. It draws straight to the screen, with no shadow map, no three.js lights on the map and no full-screen pass. Anything constant across a quad is worked out per vertex, so a pixel costs two texture reads and the lighter's falloff. Baked light, power switches and light bands all still work. Half-size lightmaps take 16 MB of GPU memory instead of 64. The preset can change during play: the renderer switches at once and its textures follow when they arrive.

A new effect in `src/shader.ts` does not reach low by itself. Add it to `src/lowShader.ts` only if the game cannot be read without it.

Resolution is a share of the screen's real pixels, per side: 25, 50, 75 or 100%. Half the resolution is a quarter of the pixels, so this is the setting with the largest effect on speed. A phone with a very dense screen can still look sharp at 50%.

Touch devices start on Low, at the lowest resolution that is still readable (25% on a 3x screen). Others start on Max, at up to 2 pixels per CSS pixel.

## Naming

Folders, files, code, data keys and docs are in English. Only what the player reads (menu, prompts, signs, shop names) is in Portuguese.

Cells are named `P<storey>_<place>`: `ATR` atrium, `COR` mall corridor, `HALL` back hall, `SERV` service corridor, `ROOM`, `STAIR`, `SHOP_<number>`, with N, S, E, W for the side.

## Hooks for later

Rules for items, combat and health: [docs/design-notes.md](docs/design-notes.md).

`mall.json` has `markers`: `hiding` (hiding spots), `scare_shutter` and `scare_window` (closed shops something can come out of). Nothing uses them yet.
