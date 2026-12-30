# Mall map v2

Horror game map for the browser. Units are metres, Y up (three.js), P1 floor at y = 0, storey height 6.4.

| File | Content |
|---|---|
| `../shopping_v2.blend` | Editable scene. Collections: `P1`..`P4` (`_LOD0`, `_LOD1`, `_INSTANCES`), `KIT`, `COLLISION`, `PREVIEW_LIGHTS` |
| `map_p1.glb`..`map_p4.glb` | One storey each. One node per cell, plus `_FAC0` (detailed) and `_FAC1` (far) per storefront |
| `kit.glb` | Pieces to instance: shelves, product loads, doors, shutter, escalator, battery (`_LOD0`, `_LOD1`) |
| `layout.json` | Cells, colliders, instances, doors, lights, battery sockets, markers, spawn |
| `pvs.json` | `visible`: cells to draw from each cell. `storefronts`: storefronts to draw from each cell |
| `stats.json` | Triangle and primitive counts, used by the checker |

## Using it
- **Colliders** (`colliders`) are all cuboids: `c` centre, `h` half extents, `q` quaternion xyzw (ramps and rails only), `a` storey, `t` tag. Stairs and escalators are smooth ramps. Doors have no collider here: the game owns their state.
- **Instances**: `[cell, x, y, z, rotY, load?, variation?]`. When a load is given, also instance `load_<piece>_<load>` with the same transform.
- **Batteries**: `battery_sockets` holds free slots in local space for each shelf type. Products never overlap them. `batteries` in a shop cell is a 0..1 weight for the loot roll.
- **LOD**: LOD0 under 9 m, LOD1 under 20 m, then hidden. Past 22 m skip the shop interior and use `_FAC1`, which is opaque.
- **Materials**: `M_Map` (vertex colour), `M_Glass`, `M_Emissive`. Swap `M_Map` for a toon material and the whole map follows.

## Rebuilding
The generator overwrites `shopping_v2.blend` and this folder's GLB/JSON files. Save manual Blender edits under another name.

    blender -b --factory-startup --python tools/build_map.py
    blender -b --factory-startup --python tools/check_map.py

Run the checker after any layout change. It also regenerates `pvs.json`.
