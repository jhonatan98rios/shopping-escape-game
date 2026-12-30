"""Half-size textures for the low preset. Usage: python3 tools/mall/low.py   (after textures.py and bake.py)
Reads tiles.webp, decals.webp and <state>/light_p1..4.webp in game/public/map. Writes the same names ending in _low."""
import os, glob
import numpy as np
from PIL import Image
MAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'game', 'public', 'map')
def half(a): return (a[0::2, 0::2].astype(np.uint16) + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2] + 2 >> 2).astype(np.uint8)
def save(p, im, q): o = p.replace('.webp', '_low.webp'); im.save(o, quality=q, method=4); print(os.path.relpath(o, MAP), im.size, os.path.getsize(o) // 1024, 'KB')
for p in sorted(glob.glob(MAP + '/*/light_p?.webp')): save(p, Image.fromarray(half(np.asarray(Image.open(p).convert('L')))), 84)      # blocks of 2 never cross a band: bands are 2048 tall
save(MAP + '/tiles.webp', Image.fromarray(half(np.asarray(Image.open(MAP + '/tiles.webp').convert('RGB')))), 82)
d = Image.open(MAP + '/decals.webp').convert('RGBA'); save(MAP + '/decals.webp', d.resize((d.width // 2, d.height // 2), Image.BOX), 86)      # PIL weighs colour by alpha
