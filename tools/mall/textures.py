"""Paints the tiling texture strip and the decal atlas. Usage: python3 tools/mall/textures.py
Outputs game/public/map/{tiles.webp,decals.webp} and tools/mall/atlas.json (decal name -> uv rect, aspect)."""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', '..', 'game', 'public', 'map'); os.makedirs(OUT, exist_ok=True)
N = 512; rnd = random.Random(5); nr = np.random.default_rng(5)

def noise(cell, amp, sx=1, sy=1):
    """Tileable value noise."""
    g = nr.random((max(1, N // (cell * sy)), max(1, N // (cell * sx)))); g = np.pad(g, 1, mode='wrap')
    im = Image.fromarray((g * 255).astype('uint8')); w, h = g.shape[1], g.shape[0]
    im = im.resize((w * cell * sx, h * cell * sy), Image.BICUBIC); a = np.asarray(im, float)[cell*sy:cell*sy+N, cell*sx:cell*sx+N] / 255
    return (a[:N, :N] - .5) * amp
def base(v=.92): return np.full((N, N, 3), v)
def steps(a, n): return np.round(a * n) / n                       # flat painted patches instead of gradients
def add(a, d): return a + (d[..., None] if d.ndim == 2 else d)
def lines(a, period, w, dark, axis, off=0, soft=0):
    i = (np.arange(N) + off) % period; m = (i < w).astype(float); m = m[None, :] if axis == 'x' else m[:, None]; return a * (1 - m[..., None] * dark)
def bevel(a, px, py, k=.05):
    x = np.arange(N) % px; y = np.arange(N) % py
    hi = ((x >= 3) & (x < 7))[None, :] | ((y >= 3) & (y < 7))[:, None]; lo = (x > px - 5)[None, :] | (y > py - 5)[:, None]
    return a + hi[..., None] * k - lo[..., None] * k
def tint_cells(a, px, py, amp):
    gy, gx = np.arange(N) // py, np.arange(N) // px; t = nr.random((N // py + 1, N // px + 1)) - .5; return add(a, t[gy][:, gx] * amp)
def scuffs(a, n, dark=.08, long=60):
    im = Image.new('L', (N * 3, N * 3)); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, t, l = rnd.random() * N, rnd.random() * N, rnd.uniform(-.4, .4), rnd.uniform(10, long)
        for ox in (0, N, 2*N):
            for oy in (0, N, 2*N): d.line([x+ox, y+oy, x+ox+l*math.cos(t), y+oy+l*math.sin(t)], fill=255, width=rnd.choice((1, 1, 2)))
    return a * (1 - np.asarray(im, float)[N:2*N, N:2*N, None] / 255 * dark)
def t_plain(): return add(base(.95), steps(noise(64, .08), 40))
def t_porcelain():
    a = tint_cells(add(base(.93), steps(noise(128, .1), 24)), 256, 256, .05); a = scuffs(bevel(a, 256, 256, .03), 26, .06); return lines(lines(a, 256, 4, .42, 'x'), 256, 4, .42, 'y')
def t_checker():
    a = base(.95); y, x = np.indices((N, N)); a *= np.where(((x // 128 + y // 128) % 2)[..., None], 1, .58); a = add(a, steps(noise(64, .08), 24)); return lines(lines(a, 128, 3, .35, 'x'), 128, 3, .35, 'y')
def t_plaster():
    a = add(add(base(.94), steps(noise(128, .09), 28)), steps(noise(32, .04), 40)); return scuffs(a, 14, .05, 40)
def t_wood():
    a = tint_cells(base(.86), 64, 512, .2); y, x = np.indices((N, N))
    g = np.sin((x + noise(64, 30, 1, 4)) * .55 + np.floor(x / 64) * 9) * .5; a = add(a, steps(g * .09, 26)); return lines(a, 64, 3, .55, 'x')
def t_metal(): return lines(lines(add(base(.9), steps(noise(4, .07, 1, 64), 40)), 256, 3, .5, 'x'), 512, 3, .5, 'y')
def t_concrete():
    a = add(add(base(.88), steps(noise(128, .2), 18)), steps(noise(16, .06), 24)); a = scuffs(a, 20, .12, 90); return lines(lines(a, 512, 3, .4, 'x'), 512, 3, .4, 'y')
def t_ceiling():
    a = tint_cells(base(.93), 128, 128, .04); s = nr.random((N // 4, N // 4)) > .93; a *= 1 - np.kron(s, np.ones((4, 4)))[..., None] * .13; return lines(lines(a, 128, 5, .3, 'x'), 128, 5, .3, 'y')
def t_ceramic():
    a = bevel(tint_cells(base(.92), 64, 64, .07), 64, 64, .06); return lines(lines(a, 64, 3, .35, 'x'), 64, 3, .35, 'y')
def t_shutter():
    y = np.arange(N) % 64; p = np.interp(y, [0, 6, 8, 30, 50, 64], [.42, .5, 1, .93, .8, .62]); return add(np.repeat(np.repeat(p[:, None, None], N, 1), 3, 2), noise(64, .06))
def t_carpet():
    a = add(base(.88), (nr.random((N // 2, N // 2)) - .5).repeat(2, 0).repeat(2, 1) * .14); y, x = np.indices((N, N)); d = (np.abs((x % 128) - 64) + np.abs((y % 128) - 64)); return a * np.where((np.abs(d - 46) < 5)[..., None], .8, 1)
def t_slat():
    y = np.arange(N) % 64; p = np.interp(y, [0, 9, 10, 14, 64], [.38, .38, 1.02, .95, .92]); return add(np.repeat(np.repeat(p[:, None, None], N, 1), 3, 2), steps(noise(64, .05), 40))
def t_marble():
    y, x = np.indices((N, N)); a = add(base(.92), steps(noise(128, .12), 20)); v = np.abs(np.sin((x + y) * 2 * math.pi / N + noise(128, 9) + noise(32, 2.2))); a *= np.where(v < .035, .72, np.where(v < .08, .88, 1))[..., None]; return lines(lines(a, 512, 3, .4, 'x'), 512, 3, .4, 'y')
def t_card(): return lines(add(base(.9), steps(noise(4, .05, 32, 1), 40)), 512, 6, .35, 'y')
def t_hazard():
    y, x = np.indices((N, N)); return add(base(1) * np.where((((x + y) // 128) % 2)[..., None], np.array([.95, .74, .16]), np.array([.12, .12, .14])), noise(32, .08))
def t_terrazzo():
    im = Image.new('RGB', (N, N), (228, 224, 216)); d = ImageDraw.Draw(im)
    for _ in range(620):
        x, y, r = rnd.random() * N, rnd.random() * N, rnd.uniform(3, 10); c = rnd.choice([(150, 140, 132), (196, 150, 120), (110, 116, 126), (250, 248, 240), (176, 170, 160)]); p = [(x + r * math.cos(t) * rnd.uniform(.6, 1), y + r * math.sin(t) * rnd.uniform(.6, 1)) for t in (0, 1.3, 2.5, 3.8, 5)]
        for ox in (-N, 0, N):
            for oy in (-N, 0, N): d.polygon([(a + ox, b + oy) for a, b in p], fill=c)
    return lines(lines(np.asarray(im, float) / 255, 512, 4, .3, 'x'), 512, 4, .3, 'y')
T = [t_plain, t_porcelain, t_checker, t_plaster, t_wood, t_metal, t_concrete, t_ceiling, t_ceramic, t_shutter, t_carpet, t_slat, t_marble, t_card, t_hazard, t_terrazzo]
strip = np.concatenate([np.clip(f(), 0, 1) for f in T], 0); Image.fromarray((strip * 255).astype('uint8')).save(OUT + '/tiles.webp', quality=82, method=6)

# ───────────── decals ─────────────
F = {'black': '/Lato-Black.ttf', 'bold': '/Lato-Bold.ttf', 'light': '/Lato-Light.ttf', 'serif': '/DejaVuSerif-Bold.ttf', 'mono': '/DejaVuSansMono-Bold.ttf', 'sans': '/DejaVuSans-Bold.ttf', 'cond': '/LiberationSansNarrow-Bold.ttf'}
def find(n):
    for r, _, fs in os.walk('/usr/share/fonts'):
        if n[1:] in fs: return os.path.join(r, n[1:])
    return None
F = {k: find(v) or find('/DejaVuSans-Bold.ttf') for k, v in F.items()}
def font(k, s): return ImageFont.truetype(F[k], s)
A, AH = 2048, 3328; atlas = Image.new('RGBA', (A, AH), (0, 0, 0, 0)); rects = {}; items = []
def item(name, w, h, bg=(0, 0, 0, 0)): im = Image.new('RGBA', (w, h), bg); items.append((name, im)); return im, ImageDraw.Draw(im)
def fit(d, box, text, k, fill, anchor='mm', maxs=400):
    x0, y0, x1, y1 = box; s = maxs
    while s > 8:
        b = d.multiline_textbbox((0, 0), text, font=font(k, s), align='center', spacing=s * .12)
        if b[2] - b[0] <= x1 - x0 and b[3] - b[1] <= y1 - y0: break
        s -= max(1, s // 14)
    b = d.multiline_textbbox((0, 0), text, font=font(k, s), align='center', spacing=s * .12)
    d.multiline_text(((x0 + x1) / 2 - (b[0] + b[2]) / 2, (y0 + y1) / 2 - (b[1] + b[3]) / 2), text, font=font(k, s), fill=fill, align='center', spacing=s * .12)
h = lambda c: tuple(int(c[i:i+2], 16) for i in (0, 2, 4)) + (255,)
SHOPS = json.load(open(os.path.join(HERE, 'shops.json')))
STY = ['black', 'serif', 'bold', 'mono', 'cond', 'sans', 'light']
for i, (key, (label, bg, fg)) in enumerate(SHOPS['brands'].items()):
    im, d = item('shop_' + key, 496, 96); d.rounded_rectangle((0, 0, 495, 95), 14, fill=h(bg)); d.rounded_rectangle((5, 5, 490, 90), 10, outline=h(fg), width=3); k = STY[i % 7]; g = i % 4
    if g == 0: d.ellipse((20, 20, 76, 76), fill=h(fg)); d.ellipse((36, 28, 76, 68), fill=h(bg)); x = 92
    elif g == 1: d.polygon([(48, 16), (80, 78), (16, 78)], fill=h(fg)); x = 96
    elif g == 2: d.rectangle((20, 20, 44, 76), fill=h(fg)); d.rectangle((52, 44, 76, 76), fill=h(fg)); x = 92
    else: x = 24
    fit(d, (x, 16, 474, 80), label, k, h(fg))
W, K, R_ = (245, 242, 235, 255), (28, 28, 34, 255), (190, 42, 56, 255)
def arrow(d, x, y, s, di, c):
    p = [(-1, -.22), (.1, -.22), (.1, -.7), (1, 0), (.1, .7), (.1, .22), (-1, .22)]; a = {'d': 0, 'e': math.pi, 'c': -math.pi / 2, 'b': math.pi / 2}[di]; d.polygon([(x + s * (px * math.cos(a) - py * math.sin(a)), y + s * (px * math.sin(a) + py * math.cos(a))) for px, py in p], fill=c)
for name, rows in {'sign_a': [('e', 'ENTRADA'), ('d', 'LOJAS 04-08'), ('c', 'ESCADA ROLANTE')], 'sign_b': [('d', 'SANITÁRIOS'), ('e', 'LOJAS 01-05'), ('c', 'PRAÇA P4')], 'sign_c': [('c', 'SAÍDA'), ('e', 'SERVIÇO'), ('d', 'ESCADAS')]}.items():
    im, d = item(name, 384, 132, K); d.rectangle((0, 0, 383, 6), fill=R_)
    for i, (a, t) in enumerate(rows): y = 30 + i * 40; arrow(d, 30, y, 14, a, (240, 196, 60, 255)); d.text((62, y - 15), t, font=font('bold', 26), fill=W)
for i in range(4): im, d = item(f'floor_{i+1}', 160, 160); fit(d, (6, 6, 154, 154), f'P{i+1}', 'black', W)
im, d = item('exit', 192, 72, (16, 110, 62, 255)); fit(d, (56, 10, 184, 62), 'SAÍDA', 'black', W); arrow(d, 32, 36, 18, 'd', W)
im, d = item('directory', 192, 288, W); d.rectangle((0, 0, 191, 44), fill=R_); fit(d, (8, 6, 184, 38), 'VOCÊ ESTÁ AQUI', 'black', W)
for f in range(4):
    y = 56 + f * 56; d.rectangle((14, y, 178, y + 46), outline=K, width=2)
    for i in range(8): d.rectangle((16 + i * 20, y + 2, 34 + i * 20, y + 13), fill=rnd.choice([(214, 120, 70, 255), (90, 140, 170, 255), (210, 180, 90, 255), (150, 110, 160, 255)])); d.rectangle((16 + i * 20, y + 33, 34 + i * 20, y + 44), fill=rnd.choice([(214, 120, 70, 255), (90, 140, 170, 255), (120, 160, 110, 255)]))
    d.rectangle((66, y + 18, 126, y + 28), fill=(150, 150, 150, 255))
d.ellipse((24, 72, 36, 84), fill=R_)
POST = [('LIQUIDA\nTUDO', '70%', 'b3263a', 'f6e9c8'), ('NOVA\nCOLEÇÃO', 'INVERNO', '27343f', 'e8d7bd'), ('CINE\nMEIA-NOITE', 'EM CARTAZ', '1c1b2e', 'e2b13c'), ('CAFÉ\nEM DOBRO', 'ATÉ 18H', '5a3a28', 'f2dcb8'), ('FÉRIAS\nNO SHOPPING', 'JULHO', '1f7a7c', 'f8edd0'), ('PROCURA-SE', 'VIGIA NOTURNO', 'e9e2d2', '2a2a30')]
for i, (a, b, bg, fg) in enumerate(POST):
    im, d = item(f'poster_{i}', 224, 336, h(bg)); r = 40 + 20 * (i % 3); d.ellipse((112 - r, 150 - r, 112 + r, 150 + r), outline=h(fg), width=10)
    if i % 2: d.polygon([(112, 100), (160, 196), (64, 196)], fill=h(fg))
    else: d.rectangle((86, 124, 138, 176), fill=h(fg))
    fit(d, (12, 14, 212, 92), a, 'black', h(fg)); fit(d, (20, 256, 204, 322), b, 'cond', h(fg)); d.rectangle((4, 4, 219, 331), outline=h(fg), width=3)
for i, (a, b, bg, fg) in enumerate([('AURORA\nSHOPPING', 'desde 1987', '8f1f33', 'f3e2c0'), ('LIQUIDAÇÃO\nDE INVERNO', 'até 70% off', '1d5f66', 'f6e8c6')]):
    im, d = item(f'billboard_{i}', 640, 320, h(bg)); [d.arc((400 - r, 160 - r, 400 + r, 160 + r), 0, 360, fill=tuple(min(255, int(v * 1.25)) for v in h(bg)[:3]) + (255,), width=14) for r in range(60, 460, 50)]; fit(d, (30, 40, 610, 210), a, 'black', h(fg)); fit(d, (150, 230, 490, 290), b, 'light', h(fg))
for i, (a, bg) in enumerate([('AURORA', '8f1f33'), ('INVERNO', '1d5f66')]):
    im, d = item(f'banner_{i}', 128, 448, h(bg)); [fit(d, (24, 24 + j * 404 / len(a), 104, 16 + (j + 1) * 404 / len(a)), c, 'black', h('f3e2c0')) for j, c in enumerate(a)]
im, d = item('coming_soon', 448, 224, W); d.rectangle((0, 150, 447, 223), fill=R_); fit(d, (20, 16, 428, 140), 'EM BREVE', 'black', K); fit(d, (30, 162, 418, 212), 'uma nova loja para você', 'bold', W)
im, d = item('entrance', 384, 80); fit(d, (4, 4, 380, 76), 'ENTRADA PRINCIPAL', 'black', W)
im, d = item('clock', 160, 160); d.ellipse((2, 2, 157, 157), fill=W, outline=K, width=8); [d.line([80 + 58 * math.sin(t * math.pi / 6), 80 - 58 * math.cos(t * math.pi / 6), 80 + 68 * math.sin(t * math.pi / 6), 80 - 68 * math.cos(t * math.pi / 6)], fill=K, width=4) for t in range(12)]; d.line([80, 80, 46, 52], fill=K, width=8); d.line([80, 80, 96, 26], fill=K, width=5)
im, d = item('wet_floor', 96, 144, (240, 200, 50, 255)); fit(d, (6, 10, 90, 60), 'PISO\nMOLHADO', 'black', K); d.polygon([(48, 70), (84, 130), (12, 130)], outline=K, width=6)
im, d = item('staff_only', 224, 96, W); d.rectangle((0, 0, 223, 30), fill=R_); fit(d, (8, 36, 216, 90), 'SOMENTE\nFUNCIONÁRIOS', 'black', K)
im, d = item('danger', 96, 96, (240, 200, 50, 255)); d.polygon([(54, 8), (26, 54), (46, 54), (38, 88), (72, 40), (52, 40)], fill=K)
im, d = item('screen', 192, 112, (12, 14, 20, 255)); d.polygon([(20, 0), (70, 0), (10, 111), (0, 111), (0, 40)], fill=(26, 30, 42, 255))
im, d = item('menu', 256, 128, (30, 30, 34, 255)); [(d.rectangle((14 + c * 82, 12, 80 + c * 82, 52), fill=rnd.choice([(206, 110, 60, 255), (214, 170, 70, 255), (120, 150, 80, 255)])), [d.line([14 + c * 82, 64 + r * 14, 14 + c * 82 + rnd.randint(36, 62), 64 + r * 14], fill=(200, 196, 186, 255), width=4) for r in range(4)]) for c in range(3)]
im, d = item('vent', 128, 128, (52, 54, 60, 255)); [d.rectangle((8, 10 + i * 14, 119, 16 + i * 14), fill=(20, 20, 24, 255)) for i in range(8)]
im, d = item('vending', 128, 256, (24, 28, 40, 255))
for r in range(5):
    for c in range(4): x, y = 10 + c * 28, 12 + r * 38; (d.rounded_rectangle((x, y, x + 20, y + 28), 4, fill=rnd.choice([(200, 60, 60, 255), (230, 180, 60, 255), (70, 140, 190, 255), (90, 160, 90, 255)])) if rnd.random() < .7 else None)
    d.rectangle((6, 42 + r * 38, 122, 45 + r * 38), fill=(90, 94, 104, 255))
d.rectangle((14, 210, 114, 246), fill=(10, 10, 14, 255))
im, d = item('arcade_panel', 128, 128, (40, 24, 70, 255)); fit(d, (8, 20, 120, 60), 'INSERT', 'mono', (240, 90, 120, 255)); fit(d, (8, 64, 120, 104), 'COIN', 'mono', (90, 220, 220, 255))
def blot(name, w, hh, col, n, soft, a):
    im = Image.new('L', (w, hh)); d = ImageDraw.Draw(im)
    for _ in range(n): x, y, r = rnd.gauss(w / 2, w / 6), rnd.gauss(hh / 2, hh / 6), rnd.uniform(.04, .16) * min(w, hh); d.ellipse((x - r * 1.4, y - r, x + r * 1.4, y + r), fill=255)
    e = Image.new('L', (w, hh)); ImageDraw.Draw(e).ellipse((6, 6, w - 6, hh - 6), fill=255); e = e.filter(ImageFilter.GaussianBlur(5)); m = np.asarray(im.filter(ImageFilter.GaussianBlur(soft)), float) * np.asarray(e, float) / 255 * a
    items.append((name, Image.merge('RGBA', [Image.new('L', (w, hh), c) for c in col] + [Image.fromarray(m.astype('uint8'))])))
blot('stain_0', 256, 256, (40, 36, 32), 34, 4, .5); blot('puddle', 256, 256, (30, 40, 52), 26, 2, .6)
im, d = item('paper', 128, 128)
for _ in range(4): x, y, a = rnd.randint(34, 94), rnd.randint(34, 94), rnd.random() * 3; p = [(x + 20 * math.cos(a + t) * s, y + 20 * math.sin(a + t) * s) for t, s in ((.6, 1), (2.5, 1), (3.74, 1), (5.64, 1))]; d.polygon(p, fill=(232, 228, 214, 255), outline=(120, 116, 108, 255))
# the sale
im, d = item('mega', 640, 208, h('b3263a')); d.polygon([(0, 150), (640, 118), (640, 208), (0, 208)], fill=h('f0c040')); fit(d, (24, 10, 616, 122), 'MEGA LIQUIDAÇÃO', 'black', W); fit(d, (40, 146, 600, 198), 'SÓ HOJE · ATÉ 70% OFF', 'black', K)
im, d = item('today_only', 192, 288, h('f0c040')); d.rectangle((0, 0, 191, 92), fill=h('b3263a')); fit(d, (12, 12, 180, 80), 'SÓ HOJE', 'black', W); fit(d, (10, 104, 182, 204), '70%', 'black', h('b3263a')); fit(d, (30, 214, 162, 270), 'OFF', 'black', K)
im, d = item('sale_sticker', 224, 224); d.ellipse((2, 2, 221, 221), fill=h('b3263a')); d.ellipse((12, 12, 211, 211), outline=h('f0c040'), width=6); fit(d, (36, 48, 188, 100), 'LIQUIDA', 'black', W); fit(d, (30, 102, 194, 178), '70%', 'black', h('f0c040'))
im, d = item('phone', 48, 104, (150, 200, 235, 255)); d.rectangle((0, 0, 47, 12), fill=(70, 110, 150, 255)); d.rounded_rectangle((5, 24, 42, 50), 4, fill=W); [d.line([9, 31 + i * 7, 38 - i * 9, 31 + i * 7], fill=(60, 60, 70, 255), width=2) for i in range(3)]; d.ellipse((8, 78, 20, 90), fill=(200, 50, 50, 255)); d.ellipse((28, 78, 40, 90), fill=(60, 170, 90, 255))
# fresh blood: two flat reds, hard edges, like the rest of the drawing
B1, B2 = (112, 10, 16), (150, 22, 26)
def ink_blot(name, w, hh, draw):
    m = Image.new('L', (w * 2, hh * 2)); draw(ImageDraw.Draw(m)); m = m.filter(ImageFilter.GaussianBlur(5)).point(lambda v: 255 if v > 110 else 0); inner = np.asarray(m.filter(ImageFilter.GaussianBlur(9)), float) > 215; a = np.asarray(m.resize((w, hh), Image.LANCZOS)); q = np.asarray(Image.fromarray((inner * 255).astype('uint8')).resize((w, hh), Image.LANCZOS), float)[..., None] / 255
    c = np.array(B2) * (1 - q) + np.array(B1) * q; items.append((name, Image.fromarray(np.dstack([c.astype('uint8'), a]))))
def el(d, x, y, r, q=1): d.ellipse((x - r * q, y - r, x + r * q, y + r), fill=255)
def pool(d):
    for _ in range(16): el(d, rnd.gauss(256, 60), rnd.gauss(256, 46), rnd.uniform(30, 80), 1.2)
    for _ in range(34): a = rnd.random() * 6.3; r = rnd.uniform(150, 236); el(d, 256 + r * math.cos(a), 256 + r * math.sin(a), rnd.uniform(4, 13))
def drag(d):
    for i in range(9): y = 128 + (i - 4) * 17; x = rnd.randint(8, 60); d.line([(x, y), (rnd.randint(300, 500), y + rnd.randint(-14, 14))], fill=255, width=rnd.randint(8, 22))
    for _ in range(10): el(d, rnd.randint(330, 500), rnd.randint(40, 216), rnd.uniform(4, 10))
def palm(d, x, y, s, a):
    p = lambda u, v: (x + s * (u * math.cos(a) - v * math.sin(a)), y + s * (u * math.sin(a) + v * math.cos(a))); el(d, *p(0, 0), s * .34)
    for u, v in ((-.3, -.78), (-.1, -.95), (.12, -.92), (.32, -.7)): d.line([p(u * .8, -.3), p(u, v)], fill=255, width=int(s * .17)); el(d, *p(u, v), s * .09)
    d.line([p(.2, .1), p(.62, -.22)], fill=255, width=int(s * .18)); el(d, *p(.62, -.22), s * .09)
ink_blot('blood_0', 256, 256, pool); ink_blot('drag', 256, 128, drag); ink_blot('hand', 96, 128, lambda d: (palm(d, 92, 140, 104, .1), [d.line([(60 + i * 24, 170), (62 + i * 24, 236 - i * 9)], fill=255, width=11) for i in range(4)])); ink_blot('hands', 192, 128, lambda d: (palm(d, 100, 130, 92, -.25), palm(d, 280, 150, 92, .3), [d.line([(70 + i * 22, 170), (76 + i * 22, 246)], fill=255, width=10) for i in range(3)]))
ink_blot('footprints', 256, 96, lambda d: [(el(d, 40 + i * 92, 60 + 74 * (i % 2), 19, 1.7), el(d, 80 + i * 92, 60 + 74 * (i % 2), 11, 1.4)) for i in range(5)])
im, d = item('shards', 256, 256)
for _ in range(70): x, y, r, a = rnd.gauss(128, 46), rnd.gauss(128, 46), rnd.uniform(3, 13), rnd.random() * 6.3; d.polygon([(x + r * math.cos(a + t) * s, y + r * math.sin(a + t) * s) for t, s in ((0, 1.4), (2.0, .7), (4.1, .9))], fill=rnd.choice([(196, 222, 230, 235), (140, 172, 186, 225), (235, 246, 250, 245)]))
im, d = item('crack', 256, 256)
for i in range(15):
    a = i * 6.283 / 15 + rnd.uniform(-.15, .15); x, y = 128, 128; l = rnd.uniform(60, 124)
    for j in range(1, 5): nx, ny = 128 + l * j / 4 * math.cos(a), 128 + l * j / 4 * math.sin(a); a += rnd.uniform(-.09, .09); d.line([x, y, nx, ny], fill=(222, 238, 244, 235 - j * 30), width=3 if j < 3 else 2); x, y = nx, ny
for r in (16, 34, 58): p = [(128 + r * rnd.uniform(.8, 1.15) * math.cos(t * .57), 128 + r * rnd.uniform(.8, 1.15) * math.sin(t * .57)) for t in range(11)]; d.line(p + p[:1], fill=(214, 232, 240, 200), width=2)
# íris: the VR and AR store on the top floor. No shared random draws here, so nothing above changes.
CY, CYD, INK, OR, VI = (120, 232, 255, 255), (40, 130, 170, 255), (18, 24, 38, 255), (255, 158, 84, 255), (178, 140, 255, 255)
def eye(d, x, y, r, c, w):
    d.arc((x - r, y - r, x + r, y + r), 300, 240, fill=c, width=w); d.arc((x - r * .58, y - r * .58, x + r * .58, y + r * .58), 120, 60, fill=c, width=w); q = r * .2; d.ellipse((x - q, y - q, x + q, y + q), fill=c)
im, d = item('iris_logo', 512, 176, (255, 255, 255, 0)); eye(d, 92, 90, 72, (255, 255, 255, 255), 13); fit(d, (190, 6, 500, 170), 'íris', 'bold', (255, 255, 255, 255))
im, d = item('iris_vr', 1016, 382, (24, 18, 58, 255))
for i in range(10): d.rectangle((0, i * 24, 1016, i * 24 + 24), fill=(24 + i * 14, 18 + i * 7, 58 + i * 11, 255))
d.ellipse((408, 62, 608, 262), fill=(255, 176, 96, 255)); [d.rectangle((400, 176 + i * 20, 616, 180 + i * 20 + i * 2), fill=(24 + 8 * 14, 18 + 8 * 7, 58 + 8 * 11, 255)) for i in range(4)]
d.polygon([(0, 240), (90, 130), (170, 190), (280, 90), (400, 240)], fill=(66, 44, 120, 255)); d.polygon([(280, 90), (330, 152), (296, 150), (262, 128)], fill=(190, 160, 255, 255)); d.polygon([(620, 240), (740, 110), (820, 180), (910, 80), (1016, 200), (1016, 240)], fill=(66, 44, 120, 255)); d.polygon([(910, 80), (962, 140), (916, 134), (884, 114)], fill=(190, 160, 255, 255))
d.rectangle((0, 240, 1016, 382), fill=(20, 14, 48, 255)); [d.line([508 + i * 26, 240, 508 + i * 150, 382], fill=CY, width=2) for i in range(-20, 21)]; [d.line([0, 240 + int(142 * t * t), 1016, 240 + int(142 * t * t)], fill=CY, width=2) for t in (0, .22, .4, .58, .78, .97)]
fit(d, (300, 292, 716, 366), 'ENTRE EM OUTRO MUNDO', 'black', (255, 255, 255, 255))
im, d = item('iris_ar', 1016, 382, (206, 226, 234, 255))
for x, w, t, c in ((0, 120, 120, 170), (104, 90, 60, 150), (200, 150, 150, 178), (360, 80, 90, 160), (590, 110, 70, 152), (690, 140, 140, 176), (840, 90, 40, 158), (920, 96, 110, 170)):
    d.rectangle((x, t, x + w, 320), fill=(c - 34, c - 8, c + 14, 255)); [d.rectangle((x + 12 + i * 24, t + 14 + j * 26, x + 24 + i * 24, t + 26 + j * 26), fill=(236, 246, 250, 255)) for i in range(int((w - 14) // 24)) for j in range(int((300 - t) // 26))]
d.polygon([(0, 320), (1016, 320), (1016, 382), (0, 382)], fill=(120, 134, 146, 255)); [d.rectangle((40 + i * 130, 346, 110 + i * 130, 354), fill=(240, 240, 240, 255)) for i in range(8)]
def tag(x, y, tx, ty, t, c): d.line([x, y, tx + 60, ty + 34], fill=c, width=3); d.ellipse((x - 9, y - 9, x + 9, y + 9), outline=c, width=4); d.rounded_rectangle((tx, ty, tx + 170, ty + 36), 10, fill=(16, 34, 54, 255), outline=c, width=3); fit(d, (tx + 10, ty + 5, tx + 160, ty + 31), t, 'bold', (255, 255, 255, 255))
tag(150, 132, 30, 16, 'CAFÉ · 40 m', CY); tag(640, 120, 572, 14, 'METRÔ 3 min', (20, 120, 170, 255)); tag(890, 90, 820, 6, 'SUA CASA', (240, 120, 40, 255)); [d.polygon([(470 + i * 0, 310 - i * 34), (508, 288 - i * 34), (546, 310 - i * 34), (546, 322 - i * 34), (508, 300 - i * 34), (470, 322 - i * 34)], fill=(20, 150, 200, 255)) for i in range(4)]
fit(d, (330, 14, 530, 70), 'VEJA ALÉM', 'black', INK)
def holo(name): im, d = item(name, 256, 160, (120, 232, 255, 46)); d.rounded_rectangle((3, 3, 252, 156), 12, outline=CY, width=4); return d
d = holo('iris_ui_0'); d.line([20, 120, 60, 92, 96, 104, 140, 60, 178, 74, 232, 34], fill=(255, 255, 255, 255), width=6); [d.rectangle((22 + i * 36, 146 - h_, 42 + i * 36, 146), fill=CY) for i, h_ in enumerate((14, 22, 18, 30, 24, 34))]; d.rectangle((20, 18, 104, 28), fill=CY)
d = holo('iris_ui_1'); eye(d, 72, 80, 48, (255, 255, 255, 255), 8); [d.rectangle((146, 34 + i * 24, 146 + (86, 60, 74, 44)[i], 44 + i * 24), fill=CY) for i in range(4)]
d = holo('iris_ui_2'); [d.rounded_rectangle((20 + (i % 4) * 56, 22 + (i // 4) * 62, 62 + (i % 4) * 56, 68 + (i // 4) * 62), 10, fill=(CY, (255, 255, 255, 255), OR, VI)[(i * 3 + i // 4) % 4]) for i in range(8)]
im, d = item('iris_globe', 256, 256, (120, 232, 255, 0)); d.ellipse((6, 6, 249, 249), fill=(120, 232, 255, 50), outline=CY, width=5); [d.ellipse((128 - w, 6, 128 + w, 249), outline=CY, width=3) for w in (40, 84)]; d.line([128, 6, 128, 249], fill=CY, width=3); [d.line([128 - q, 128 + o, 128 + q, 128 + o], fill=CY, width=3) for o, q in ((0, 120), (-60, 104), (60, 104))]
for p in ([(60, 70), (110, 52), (132, 84), (108, 120), (84, 112)], [(104, 136), (142, 142), (134, 190), (112, 214)], [(158, 66), (206, 84), (214, 130), (176, 150), (152, 112)]): d.polygon(p, fill=(235, 252, 255, 230))
im, d = item('iris_app', 160, 112, (240, 248, 252, 255)); d.rectangle((0, 0, 159, 18), fill=(40, 150, 190, 255)); eye(d, 44, 64, 28, (30, 60, 90, 255), 5); [d.rectangle((88, 34 + i * 18, 88 + (58, 44, 52, 30)[i], 42 + i * 18), fill=(120, 170, 195, 255)) for i in range(4)]
im, d = item('iris_poster', 224, 336, (244, 248, 250, 255)); eye(d, 112, 118, 74, INK, 13); fit(d, (20, 206, 204, 268), 'íris', 'bold', INK); d.rectangle((0, 280, 223, 335), fill=(30, 160, 196, 255)); fit(d, (12, 286, 212, 330), 'INAUGURA HOJE\n4º PISO', 'black', (255, 255, 255, 255))
im, d = item('iris_opening', 640, 128, (30, 160, 196, 255)); eye(d, 66, 64, 42, (255, 255, 255, 255), 8); fit(d, (128, 22, 620, 106), 'INAUGURAÇÃO HOJE', 'black', (255, 255, 255, 255))
im, d = item('iris_floor', 256, 256, (120, 232, 255, 0)); d.ellipse((4, 4, 251, 251), outline=(60, 190, 225, 255), width=9); d.ellipse((26, 26, 229, 229), outline=(60, 190, 225, 170), width=3)
for i in range(24): a = i * math.pi / 12; r0 = 88 if i % 6 else 76; d.line([128 + r0 * math.cos(a), 128 + r0 * math.sin(a), 128 + 100 * math.cos(a), 128 + 100 * math.sin(a)], fill=(60, 190, 225, 230), width=4)
x = y = 4; row = 0
for name, im in sorted(items, key=lambda t: (-t[1].height, -t[1].width)):
    if x + im.width + 4 > A: x, y, row = 4, y + row + 8, 0
    assert y + im.height < AH, 'atlas full'
    big = Image.new('RGBA', (im.width + 4, im.height + 4)); [big.paste(im, o) for o in ((0, 0), (4, 0), (0, 4), (4, 4), (2, 2))]; atlas.paste(big, (x - 2, y - 2)); rects[name] = [x / A, y / AH, (x + im.width) / A, (y + im.height) / AH, im.width / im.height]; x += im.width + 8; row = max(row, im.height)
atlas.save(OUT + '/decals.webp', quality=88, method=6); json.dump(rects, open(HERE + '/atlas.json', 'w'))
print('tiles', len(T), 'decals', len(rects), 'atlas used', round((y + row) / AH, 2), os.path.getsize(OUT + '/tiles.webp') // 1024, 'KB', os.path.getsize(OUT + '/decals.webp') // 1024, 'KB')
