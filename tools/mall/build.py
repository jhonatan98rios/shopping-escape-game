"""Builds the mall. Usage: blender -b --factory-startup --python tools/mall/build.py -- --state before|outbreak
Writes game/public/map/<state>/{mall.bin.gz,mall.json}, tools/mall/bake_<state>.npz and models/shopping_<state>.blend."""
import sys, os, gzip, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from shops import *
import shops, geom, outbreak, iris
from outbreak import OUTBREAK, LIT, FAIL_HALL
ROOT = os.path.join(HERE, '..', '..'); MAP = os.path.join(ROOT, 'game', 'public', 'map'); OUT = os.path.join(MAP, geom.STATE); os.makedirs(OUT, exist_ok=True); FAST = '--fast' in sys.argv
H, SERV, LMS = 6.4, 3.2, 2048; VX0, VX1, VY = 27.0, 40.0, 7.0; T = .15
chunks, cells = {}, {}
SEEDS = json.load(open(os.path.join(HERE, 'seeds.json')))
def seed(name): return int(SEEDS[name], 16) if name in SEEDS else name      # fixed numbers keep the approved layout; a new name seeds itself
def ch(n): return chunks.setdefault(n, Chunk(n))
def cell(n, k, zone, lo, hi, **kw): cells[n] = dict(id=len(cells), k=k, zone=zone, lo=lo, hi=hi, **kw); return ch(n)
FLOOR = [S('d6d1c6', PORC), S('d2ccc8', MARBLE), S('cdd0d2', PORC), S('dad2c0', TERR)]; EDGE = [S('7d5b52', PORC), S('5b6f70', MARBLE), S('9a7a4a', PORC), S('6b5a78', TERR)]
GYP, WALLC = S('e6e3dc', PLASTER), S('d9d2c4', PLASTER); SERVW, SERVB, SERVF = S('b9beb0', PLASTER), S('77806f', PLASTER), S('9b9a94', CONC)

def esc_y(s, k): return (4.7 if k % 2 == 0 else -4.7) * (-s)
def shop_slots():
    """(number, x0, width, front y, rotation, depth, island?)"""
    o = [(1 + i, -45 + 11.25 * i, 11.25, 15, 0, 12) for i in range(8)] + [(9 + i, -45 + 11.25 * i, 11.25, -15, 180, 12) for i in range(8)]
    return o + [(17 + i, -16 + 8 * i, 8, -7, 0, 7) for i in range(4)] + [(21 + i, -16 + 32 / 3 * i, 32 / 3, 7, 180, 7) for i in range(3)]
LINK = {(17, 21): -10.5, (18, 22): -2.7, (19, 22): 2.7, (20, 23): 10.5}

def shops_floor(k):
    z = k * H; op = {int(a): b for a, b in OPEN[str(k + 1)]['open'].items()}; rnd.seed(seed(f'facades{k}')); spare = [b for b in BRAND if b not in op.values()]; rnd.shuffle(spare); back = {1: [], -1: []}
    name = lambda n: f'P{k+1}_SHOP_{n:02d}'; bag = []; inside = {}
    for n, x0, W, fy, rot, D in shop_slots():
        kindr = random.Random(seed(f'{k}-{n}-kind')); rnd.seed(f'{k}-{n}'); outbreak.crnd.seed(f'{k}-{n}'); big = D > 10; mid = x0 + W / 2; mall = f'P{k+1}_' + ('ATR_W' if mid < -16 else 'ATR_E' if mid > 16 else 'COR_N' if fy > 0 else 'COR_S')
        F = lambda c: Fr(c, x0 if rot == 0 else x0 + W, fy, z, rot); lx = lambda x: x - x0 if rot == 0 else x0 + W - x
        ends = (n in (17,), n in (20,)) if n in (17, 18, 19, 20) else (n == 23, n == 21) if n > 20 else (False, False); f = F(ch(mall))
        if k == iris.FLOOR and n in iris.SLOTS:                  # one store over three slots; the draws below keep every other shop as it was
            if not bag: bag = ['shutter'] * 5 + ['window'] * 4 + ['hoarding'] * 2; kindr.shuffle(bag)
            bag.pop(); spare and spare.pop()
            if n == iris.SLOTS[0]:
                W = 11.25 * len(iris.SLOTS); c = cell(name(n), k, 'shop', (x0, fy - D, z), (x0 + W, fy, z + iris.IN_H), label='íris', cool=True); iris.build(ch(mall), c, x0, W, fy, z, D, name(n)); back[-1].append(x0 + W / 2)
                for xx, l in ((x0, True), (x0 + W, False)): wall_solid('x', xx - T, xx + T, fy - D, fy, z, z + H, [(fy - iris.SIDE_DOOR, 1.8, 2.4)] if l else ())
            continue
        if n in op:
            key = op[n]; c = cell(name(n), k, 'shop', (x0, min(fy, fy + D * (1 if rot == 0 else -1)), z), (x0 + W, max(fy, fy + D * (1 if rot == 0 else -1)), z + SHOP_H), label=BRAND[key][0]); front(f, W, 'open', key, big, k, name(n), ends, LIT.get(k, {}).get(n, 1)); inside[n] = (c, F(c), W, D, key); g = F(c); d = 1 if fy > 0 else -1
            if big:
                wl, wr = (n - 1 in op and (n - 1) // 8 == (n - 2) // 8), ((n + 1 in op or (k == iris.FLOOR and n + 1 == iris.SLOTS[0])) and (n - 1) // 8 == n // 8 and n + 1 <= 16); lat = (wl, wr) if rot == 0 else (wr, wl); interior(c, g, W, D, key, k, lat, [W / 2], name(n)); back[d].append(mid); ya, yb = sorted((fy, fy + d * D))
                if wr:
                    ch(name(n)).jamb('x', x0 + W - T, x0 + W + T, d * 21, 1.8, 2.4, z, GRAPH, SERVF)
                for xx, l in ((x0, wl), (x0 + W, wr)): wall_solid('x', xx - T, xx + T, ya, yb, z, z + H, [(d * 21, 1.8, 2.4)] if l else ())
            else:
                ln = [(p, x) for p, x in LINK.items() if n in p and all(q in op for q in p)]; interior(c, g, W, D, key, k, (False, False), [lx(x) for _, x in ln], name(n))
                for p, x in ln:
                    if n == p[0]: c.jamb('y', -T, T, x, 1.6, 2.4, z, GRAPH, SERVF)
                ya, yb = sorted((fy, 0)); [wall_solid('x', xx - T, xx + T, ya, yb, z, z + H) for xx in (x0, x0 + W)]
        else:
            if not bag: bag = ['shutter'] * 5 + ['window'] * 4 + ['hoarding'] * 2; kindr.shuffle(bag)
            kind = bag.pop(); kind = 'window' if kind == 'shutter' and not OUTBREAK else kind; key = spare.pop() if spare else rnd.choice([b for b in BRAND]); front(f, W, kind, key, big, k, None, ends); dd = 1.3 if kind == 'window' else .3; f.solid((0, dd, 0), (W, D - .15, H), True)
    links = [(x, 1.6, 2.4) for p, x in LINK.items() if all(q in op for q in p)]; wall_solid('y', -T, T, -16, 16, z, z + H, links)
    for d in (1, -1): wall_solid('y', d * 27 - T, d * 27 + T, -45, 45, z, z + H, [(x, 1.6, 2.4) for x in back[d]])
    return back, inside

def mall_floor(k):
    rnd.seed(f'mall{k}'); z = k * H; p = f'P{k+1}_'; fl, ed, ac = FLOOR[k], EDGE[k], ACC[k]
    for nm, y0, y1 in (('COR_N', 7, 15), ('COR_S', -15, -7)):
        c = cell(p + nm, k, 'corridor', (-16, y0, z), (16, y1, z + CEIL)); m = (y0 + y1) / 2; f = Fr(c, 0, m, z)
        c.plane(z, 1, (-16, 16, y0, y1), fl, [((-16, 16, y0, y0 + .9), ed), ((-16, 16, y1 - .9, y1), ed), ((-16, 16, m - .5, m + .5), dim(ed, 1.25)), ((-16, 16, m - .1, m + .1), ac)]); c.plane(z + CEIL, -1, (-16, 16, y0, y1), GYP)
        ceiling(f, -16, 16, 3.4); f.solid((-16, -4, CEIL), (16, 4, H - .3), True)
        kiosk(f.sub(rnd.choice((-7, 7)), 0, 0, rnd.choice((0, 180))), *(('cafe', S('6b4a30', WOOD)) if y0 > 0 else ('phones', S('0f6d74')))); bench(f.sub(0, .0)); plant(f.sub(1.6, 0), .38); plant(f.sub(-1.6, 0), .38); bin_(f.sub(12.4, -.2)); hang_sign(f.sub(-13.5, 0), 'sign_b' if y0 > 0 else 'sign_a'); hang_sign(f.sub(13.5, 0), 'sign_a' if y0 > 0 else 'sign_b')
        for x in (-14.5, 14.5): emergency_light(f, x, 0, CEIL - .1, 1.3)
    for s, nm in ((-1, 'ATR_W'), (1, 'ATR_E')):
        xa, xb = sorted((s * 16, s * 45)); vx = tuple(sorted((s * VX0, s * VX1))); hole = (*vx, -VY, VY); c = cell(p + nm, k, 'atrium', (xa, -15, z), (xb, 15, z + H)); f = Fr(c, 0, 0, z); X = lambda a, b: tuple(sorted((s * a, s * b))); cx = s * 33.5
        L = [((xa, xb, -15, -14.1), ed), ((xa, xb, 14.1, 15), ed), ((vx[0] - 1.1, vx[1] + 1.1, -VY - 1.1, VY + 1.1), dim(ed, 1.2)), ((vx[0] - .5, vx[1] + .5, -VY - .5, VY + .5), fl), ((*X(16, 26), 10.9, 11.1), ac), ((*X(16, 26), -11.1, -10.9), ac)]
        if k == 0: L += [((*vx, -VY, VY), S('c9b49a', TERR)), ((cx - 3.2, cx + 3.2, -3.2, 3.2), ed), ((cx - 2.8, cx + 2.8, -2.8, 2.8), S('e8dfce', TERR))]
        c.plane(z, 1, (max(xa, -45 + T), min(xb, 45 - T), -15, 15), fl, L, [hole] if k else []); c.plane(z + CEIL, -1, (xa, xb, -15, 15), GYP, [], [hole])
        for a in ((xa, vx[0]), (vx[1], xb)): Fr(c, 0, 0, z) and None
        for y in (-11, 11): ceiling(f.sub(0, y), xa, xb, 3.4)
        def edge(z0, z1, col, off=0):
            c.rect('x', vx[0] + off, 1, (-VY + off, VY - off), (z0, z1), col); c.rect('x', vx[1] - off, -1, (-VY + off, VY - off), (z0, z1), col); c.rect('y', -VY + off, 1, (vx[0] + off, vx[1] - off), (z0, z1), col); c.rect('y', VY - off, -1, (vx[0] + off, vx[1] - off), (z0, z1), col)
        # bulkhead around the opening
        for a, b in (((vx[0] - .5, -VY - .5), (vx[1] + .5, -VY)), ((vx[0] - .5, VY), (vx[1] + .5, VY + .5)), ((vx[0] - .5, -VY), (vx[0], VY)), ((vx[1], -VY), (vx[1] + .5, VY))): c.q += [q for q in _box((*a, z + 5.7), (*b, z + CEIL), CREAM, '+z')]
        if k:
            edge(z - .3, z, ac); gaps = {s * VX1: esc_y(s, k - 1)}
            if k < 3: gaps[s * VX0] = esc_y(s, k)
            def rail(ax, pos, a, b):
                q = (lambda u, w, h: (u, w, h)) if ax == 'x' else (lambda u, w, h: (w, u, h)); c.rect(ax, pos, 1, (a, b), (z + .1, z + 1.03), (1, 1, 1, 0), 'g'); c.q += _box(q(pos - .05, a, z + 1.03), q(pos + .05, b, z + 1.1), STEEL) + _box(q(pos - .05, a, z), q(pos + .05, b, z + .1), GRAPH, '-z'); n = max(1, round((b - a) / 2.2)); [c.q.extend(_box(q(pos - .03, a + (b - a) * i / n - .03, z + .1), q(pos + .03, a + (b - a) * i / n + .03, z + 1.03), GRAPH, '-z+z')) for i in range(n + 1)]; solid(q(pos - .07, a, z), q(pos + .07, b, z + 1.12))
            for x in vx:
                g = gaps.get(x); rail('x', x, -VY, VY) if g is None else (rail('x', x, -VY, g - 1.1), rail('x', x, g + 1.1, VY))
            for y in (-VY, VY): rail('y', y, *vx)
            if k < 3 or True: [f.sign(f'banner_{(s > 0) * 1}', (cx + q * .02, 0, -.4 + 1.6), fc, 1.15, 4.0, 0, .0) for q, fc in ((-1, '-x'), (1, '+x'))]
        if k == 3:
            edge(z + CEIL, z + H + .5, GYP); c.rect('z', z + H + .5, -1, vx, (-VY, VY), S('36507e'), 'e')
            for i in range(1, 6): x = vx[0] + i * 13 / 6; c.q += _box((x - .07, -VY, z + 6.45), (x + .07, VY, z + 6.9), GRAPH, '+z-y+y')
            for i in range(1, 6): y = -VY + i * 14 / 6; c.q += _box((vx[0], y - .07, z + 6.5), (vx[1], y + .07, z + 6.9), GRAPH, '+z-x+x')
            moons.append((cx, 0, z + H + .4, 12.6, 13.6)); solid((vx[0], -VY, z + H + .5), (vx[1], VY, z + H + .8), True)
        else: [c.rect('z', z + CEIL, -1, r, q, GYP) for r, q in ()]
        # columns
        for x, y in ((21.5, 7), (21.5, -7)):
            f.box((s*x - .45, y - .45, 0), (s*x + .45, y + .45, CEIL), S('d8cfc0', MARBLE), '-z+z'); f.box((s*x - .5, y - .5, 0), (s*x + .5, y + .5, .25), GRAPH, '-z'); f.box((s*x - .47, y - .47, 3.0), (s*x + .47, y + .47, 3.08), ac); f.solid((s*x - .5, y - .5, 0), (s*x + .5, y + .5, CEIL), True); f.sign(f'floor_{k+1}', (s * x, y - .45, 2.45), '-y', .7); f.sign('iris_poster' if y > 0 else f'poster_{k % 6}', (s * x, y + .45, 1.75), '+y', .78)
            fire_box(f.sub(s * x - s * .45, y, 0, 90 if s > 0 else 270))
        # end wall
        ops = [(-11, 2.4, 2.4), (11, 2.4, 2.4)]; xw = s * (45 - T); fc = '+x' if s < 0 else '-x'; c.wall('x', xw, -s, -15, 15, z, z + CEIL, ops, WALLC, (1.1, dim(ed, .9))); c.wall('x', s * 16, s, -7, 7, z, z + CEIL, (), S('d8cfc0', MARBLE), (.25, GRAPH)); wall_solid('x', s * 45 - T, s * 45 + T, -15, 15, z, z + H, ops); solid((min(s*16, s*15.85), -7, z), (max(s*16, s*15.85), 7, z + H), True)
        for y in (-11, 11):
            f.sign('exit', (xw, y, 2.78), fc, .95, None, 1); glows.append(f.P((s * 44.6, y, 2.75))); w = f.sub(xw, y, 0, 0); f.sign('staff_only', (xw, y + 1.9, 1.7), fc, .7)
            for y0, y1 in ((y - 1.32, y - 1.2), (y + 1.2, y + 1.32)): f.box((*sorted((xw, xw - s * .05))[:1], y0, 0), (sorted((xw, xw - s * .05))[1], y1, 2.52), RED, '-z')
            f.box((min(xw, xw - s * .05), y - 1.32, 2.4), (max(xw, xw - s * .05), y + 1.32, 2.52), RED)
        if k == 0 and s < 0: entrance(f, xw)
        elif k: f.sign(f'billboard_{(k + (s > 0)) % 2}', (xw, 0, 3.5), fc, 6.4); f.sign('clock', (xw, 5.4, 4.3), fc, 1.2)
        f.sign(('sign_a', 'sign_b')[s > 0], (s * 16.0, 0, 3.2), '-x' if s < 0 else '+x', 3.4, None, 1); f.sign(f'poster_{k}', (s * 16, -4.5, 1.9), '-x' if s < 0 else '+x', 1.5); f.sign(f'poster_{(k+2) % 6}', (s * 16, 4.5, 1.9), '-x' if s < 0 else '+x', 1.5)
        furniture(f, s, k, cx)
        for y in (-11, 11): emergency_light(f, s * 44.4, y, 3.3, .8); emergency_light(f, s * 24.6, y, CEIL - .1, 1.2)
        # slabs over the corridors
        if k < 3: c.rect('z', z + CEIL, -1, (0, 0), (0, 0), GYP)
        hall(k, s)
def _box(lo, hi, col, skip=''): t = Chunk(''); Fr(t).box(lo, hi, col, skip); return t.q
def ceiling(f, xa, xb, hw):
    """Recessed light line, downlights and air grilles along a corridor."""
    n = round((xb - xa) / 4)
    for i in range(n):
        x = xa + (i + .5) * (xb - xa) / n
        for y in (-hw + .6, hw - .6): f.lamp(x, y, CEIL - .012, 2.2, .22, .9, i % 2 == 0); f.box((x - 1.16, y - .16, CEIL - .03), (x + 1.16, y - .11, CEIL), GRAPH, '+z'); f.box((x - 1.16, y + .11, CEIL - .03), (x + 1.16, y + .16, CEIL), GRAPH, '+z')
        if i % 2: f.decal('vent', (x, 0, CEIL), (1, 0, 0), (0, -1, 0), .8)
        else: f.cyl(x, 0, CEIL - .06, CEIL, .1, WHITE, 6); f.c.q += [q for q in ()]

def entrance(f, xw):
    """Main doors, shuttered from outside. Frosted panes let moonlight in."""
    f.box((xw, -4.6, 0), (xw + .3, -4.3, 4.58), GRAPH, '-z-x'); f.box((xw, 4.3, 0), (xw + .3, 4.6, 4.58), GRAPH, '-z-x'); f.box((xw, -4.62, 3.6), (xw + .5, 4.62, 4.6), ACC[0], '-x'); f.sign('entrance', (xw + .5, 0, 4.1), '+x', 4.2, None, 1); n = 6; w = 8.6 / n
    for i in range(n):
        y = -4.3 + i * w; f.face('x', xw + .02, 1, (y + .06, y + w - .06), (.12, 3.54), S('2b4168' if OUTBREAK else '4a6a9c'), 'e'); f.box((xw, y - .05, 0), (xw + .12, y + .05, 3.6), STEEL, '-z-x'); f.box((xw, y, 1.0), (xw + .1, y + w, 1.08), STEEL, '-x-y+y')
        for j in range(5 if OUTBREAK else 0): yy = y + w * (j + .5) / 5; f.box((xw + .03, yy - .012, .1), (xw + .055, yy + .012, 3.55), GRAPH, '-x-z+z')
    f.box((xw, 4.25, 0), (xw + .12, 4.35, 3.6), STEEL, '-z-x'); [f.box((xw + .12, y - .5, 1.02), (xw + .2, y + .5, 1.12), S('c9a23a', METAL)) for y in (-2.9, 0, 2.9) if OUTBREAK]; f.solid((xw, -4.6, 0), (xw + .2, 4.6, 4.6)); moons.append((xw + .5, 0, 1.9, -3.2, 8.2)); [f.box((xw + .5, y - 1.6, 0), (xw + 2.6, y + 1.6, .012), S('4a4a50', CARPET), '-z') for y in (-2.2, 2.2)]

def furniture(f, s, k, cx):
    """Free-standing pieces. Corridor lanes stay at least 2.4 m wide."""
    kc = [('sweets', S('f0b8c4')), ('jewelry', S('4a3a6c')), ('travel', S('1f86a8')), ('pizza', S('2f5a34'))][k]; Y = lambda y: y * s
    kiosk(f.sub(s * 33.5, Y(11), 0, 0), *kc); totem(f.sub(s * 23.6, Y(-10.6), 0, 0)); hang_sign(f.sub(s * 18.4, 11), 'sign_c'); hang_sign(f.sub(s * 18.4, -11), 'sign_c' if s < 0 else 'sign_a')
    for y in (-3.4, 3.4): bench(f.sub(s * 21.5, y, 0, 90)); plant(f.sub(s * 21.5, y + (1.6 if y > 0 else -1.6), 0), .38)
    bin_(f.sub(s * 21.5, 0)); [atm(f.sub(s * 16.0 + s * 0, y, 0, 90 if s < 0 else 270)) for y in ((-1.4, -.55) if s < 0 and k == 0 else ())]; [vending(f.sub(s * 16, y, 0, 90 if s < 0 else 270)) for y in ((1.8, 2.8) if k % 2 == (s > 0) else ())]
    for x in (29.2, 37.8)[1 if k == iris.FLOOR and s > 0 else 0:]: bench(f.sub(s * x, Y(-10.9))); plant(f.sub(s * (x + 1.55), Y(-10.9)), .38)
    if k == 0 and s < 0:                                        # planter with trees under the skylight
        f.box((cx - 1.7, -1.7, 0), (cx + 1.7, 1.7, .5), S('d8cfc0', MARBLE), '-z'); f.box((cx - 1.5, -1.5, .5), (cx + 1.5, 1.5, .52), S('3a2c22'), '-z'); f.solid((cx - 1.7, -1.7, 0), (cx + 1.7, 1.7, .5)); f.solid((cx - .7, -.7, .5), (cx + .7, .7, 3))
        for a, b, h in ((-.6, -.5, 3.6), (.7, .1, 4.3), (-.2, .8, 3.0)):
            f.cyl(cx + a, b, .5, h, .1, WOODC, 6, .07)
            for i in range(9): t = i * .7; ca, sa = math.cos(t), math.sin(t); [f.quad(q, LEAF if i % 2 else dim(LEAF, .8)) for P0 in ([(cx+a, b, h), (cx+a + ca*.7 - sa*.22, b + sa*.7 + ca*.22, h + .35), (cx+a + ca*1.5, b + sa*1.5, h - .25), (cx+a + ca*.7 + sa*.22, b + sa*.7 - ca*.22, h + .35)],) for q in (P0, P0[::-1])]
    elif k == 0:                                                # information desk
        for a, b in (((-1.8, -1.4), (1.8, -.9)), ((-1.8, -.9), (-1.3, 1.4)), ((1.3, -.9), (1.8, 1.4)), ((-1.3, .9), (.2, 1.4))): f.box((cx + a[0], a[1], 0), (cx + b[0], b[1], 1.1), S('d8cfc0', MARBLE), '-z', sol=True)
        f.box((cx - 1.8, -1.42, .8), (cx + 1.8, -1.4, .95), ACC[0]); register(f.sub(cx - .8, -1.15, 1.1, 0)); f.sign('directory', (cx + .9, -1.4, .55), '-y', .3); markers.append(('hiding', f.P((cx, 0, 0)))); wet_sign(f.sub(cx + 4.6, 1.5, 0, 20))
    if k == 3:                                                  # food court tables
        for x in (18.6, 24.4, 27.8, 40.6, 42.6):
            for y in (-1, 1):
                if x in (18.6, 24.4) or abs(x) > 40: dining(f.sub(s * x + (0 if x > 40 else 0), y * (9.9 if x < 40 else 3.0) + (rnd.uniform(-.2, .2)), 0), ACC[k], 4, True) if not (x in (18.6, 24.4) and x == 24.4 and y * s < 0) else None
    if k == 2: [arcade(f.sub(s * (45 - T) - s * 0, y, 0, 270 if s < 0 else 90)) for y in (-6.2, -5.4)] if s > 0 else None
    boxes(f.sub(s * 43.4, Y(14.2), 0, 0), 4); wet_sign(f.sub(s * 25.2, Y(9.3), 0, 40)); (cart(f.sub(s * 42, Y(-8.4), 0, 25)) if k == 0 else None)

def hall(k, s):
    rnd.seed(f'hall{k}{s}'); z = k * H; p = f'P{k+1}_'; e = 'W' if s < 0 else 'E'; hn = p + 'HALL_' + e; X = lambda a, b: tuple(sorted((s * a, s * b))); x0, x1 = 45 + T, 47.85; ops = [(-11, 2.4, 2.4), (11, 2.4, 2.4)]
    c = cell(hn, k, 'service', (X(x0, x1)[0], -30, z), (X(x0, x1)[1], 30, z + SERV)); band = (1.1, SERVB); f = Fr(c, 0, 0, z); stair = (-3.5, 1.7, 2.6); rooms = [(-11, 1.6, 2.4), (11, 1.6, 2.4)]
    c.rect('z', z, 1, X(x0, x1), (-30, 30), SERVF); c.rect('z', z + SERV, -1, X(x0, x1), (-30, 30), S('8f8f8a', CONC)); c.wall('x', s * x0, s, -27 - T, 27 + T, z, z + SERV, ops, SERVW, band); c.wall('x', s * x1, -s, -30, 30, z, z + SERV, [stair] + rooms, SERVW, band)
    for y in (-30, 30): c.rect('y', y, 1 if y < 0 else -1, X(x0, x1), (z, z + SERV), SERVW); solid((X(x0, 48)[0], min(y, y * 1.007), z), (X(x0, 48)[1], max(y, y * 1.007), z + H), True)
    for o in ops: c.jamb('x', *X(45 - T, 45 + T), *o, z, GRAPH, SERVF)
    for o in [stair] + rooms: c.jamb('x', *X(47.85, 48), *o, z, GRAPH, SERVF)
    wall_solid('x', *X(47.85, 48), -30, 30, z, z + H, [stair] + rooms); solid((X(45, 48)[0], -30, z + SERV), (X(45, 48)[1], 30, z + SERV + .2), True)
    for y in range(-24, 25, 8): f.lamp(s * 46.5, y, SERV - .05, .25, 1.2, .7, y % 16 == 0); f.box((s * 46.5 - .16, y - .65, SERV - .045), (s * 46.5 + .16, y + .65, SERV), GRAPH, '+z')
    for i, x in enumerate((45.4, 45.65)): f.box((*X(x, x + .14)[:1], -27, SERV - .35 - i * .05), (X(x, x + .14)[1], 27, SERV - .21 - i * .05), (S('a8453a', METAL), S('8d9298', METAL))[i], '-y+y')
    f.sign('exit', (s * x1, -3.5, 2.8), '+x' if s < 0 else '-x', .7, None, 1); glows.append(f.P((s * 47.4, -3.5, 2.8))); f.sign(f'floor_{k+1}', (s * x1, -5.4, 1.8), '+x' if s < 0 else '-x', .8, tint=None) if False else f.sign(f'floor_{k+1}', (s * x1, -5.4, 1.8), '+x' if s < 0 else '-x', .8)
    for y in (-20, 3, 20): emergency_light(f, s * 46.5, y, SERV - .1, .45)
    wr = 90 if s > 0 else 270                                  # back against the outer wall
    lockers(f.sub(s * x1, 16 if s > 0 else 17.6, 0, wr), 4); boxes(f.sub(s * 47.3, 21.5, 0, 90), 4); boxes(f.sub(s * 47.3, -17, 0, 90), 3); fire_box(f.sub(s * x1, 2.4, 0, wr)); shelf(f.sub(s * x1, -22 if s > 0 else -20, 0, wr), 2.0, 2.0, .45, GRAPH, CARDB)
    for y, rn in ((11, 'N'), (-11, 'S')):
        kind = {'WN': 'safe' if k in (0, 2) else 'storage', 'WS': 'restroom', 'EN': 'storage' if k != 1 else 'safe', 'ES': 'power'}[e + rn]; rnm = f'{p}ROOM_{e}{rn}'; r = cell(rnm, k, 'room', (X(48, 51)[0], y - 3, z), (X(48, 51)[1], y + 3, z + SERV), room=kind); xr = X(48, 51)
        fc_, wc = {'safe': (S('9a6f4c', WOOD), S('d9b98a', PLASTER)), 'restroom': (S('cfd6d6', CHECK), S('dfe6e4', CERAM)), 'storage': (SERVF, SERVW), 'power': (SERVF, S('a9b0a2', CONC))}[kind]
        r.rect('z', z, 1, xr, (y - 3, y + 3), fc_); r.rect('z', z + SERV, -1, xr, (y - 3, y + 3), S('c9c9c4', CEILT)); r.wall('x', s * 48, s, y - 3, y + 3, z, z + SERV, [(y, 1.6, 2.4)], wc); r.rect('x', s * 51, -s, (y - 3, y + 3), (z, z + SERV), wc); r.rect('y', y - 3, 1, xr, (z, z + SERV), wc); r.rect('y', y + 3, -1, xr, (z, z + SERV), wc)
        solid((X(51, 51.2)[0], y - 3, z), (X(51, 51.2)[1], y + 3, z + H), True); [solid((xr[0], a, z), (xr[1], a + .2, z + H), True) for a in (y - 3.2, y + 3)]; solid((xr[0], y - 3, z + SERV), (xr[1], y + 3, z + SERV + .2), True)
        g = Fr(r, s * 51, y, z, 90 if s > 0 else 270); g.lamp(0, 1.5, SERV - .012, 1.2, .5, .8); room(g, kind, k, rnm, p); f.sign('staff_only' if kind != 'restroom' else 'vent', (s * x1, y + 1.3, 1.7), '+x' if s < 0 else '-x', .55)
        leaf(f.sub(s * (48 - .15), y + .8, 0, 0), s, S('6f8a96', METAL))
    stairs(k, s, e, X)
def leaf(f, s, col): f.box((min(0, -s * .06), .02, .01), (max(0, -s * .06), 1.6, 2.38), col, '-z'); f.box((min(0, -s * .12), 1.4, 1.0), (max(0, -s * .12), 1.46, 1.14), STEEL)

def room(g, kind, k, nm, p):
    """x along the outer wall (-3..3), y from that wall to the door (3)."""
    if kind == 'safe': sofa(g.sub(-2.9, .1), 1.8, S('7a5a3a', CARPET)); table(g.sub(1.9, .5), 1.6, .75, .76, WOODC); register(g.sub(1.6, .45, .76)); chair(g.sub(1.8, 1.25, 0, 180), WOODC); shelf(g.sub(2.95, 1.3, 0, 90), 1.5, 1.9, .35, WOODC, OAK); plant(g.sub(-2.6, 1.6), .28, 1.4); g.sign('poster_2', (-2, .0, 1.75), '+y', .7); lockers(g.sub(-.75, 0), 2); g.box((-1.3, .9, 0), (1.3, 2.3, .012), S('8a3a3a', CARPET), '-z')
    elif kind == 'restroom':
        for i in range(2): x = -2.95 + i * 1.15; g.box((x + 1.1, 0, .15), (x + 1.15, 1.5, 2.1), S('5f7f86'), sol=True); g.box((x + .3, 0, .5), (x + .8, .2, 1.0), WHITE, '-y'); g.box((x + .33, .2, 0), (x + .77, .68, .44), WHITE, '-z', sol=True)
        g.box((.4, 0, .75), (2.9, .5, .88), WHITE, sol=True); [g.sign('screen', (x, 0, 1.6), '+y', .7, .9) for x in (.9, 1.7, 2.5)]; [g.box((x - .02, .05, .88), (x + .02, .2, 1.08), STEEL, '-z') for x in (.9, 1.7, 2.5)]; g.floor('puddle', (1.5, 1.6, 0), 1.6)
    elif kind == 'power':
        for i in range(3): x = -2.6 + i * .95; g.box((x, 0, .3), (x + .85, .3, 2.2), S('8f9a94', METAL), '-y'); g.sign('danger', (x + .42, .3, 1.75), '+y', .3); g.box((x + .7, .3, 1.1), (x + .76, .34, 1.3), BLACK)
        g.box((.6, 0, 1.1), (1.1, .16, 1.8), S('d8b23a', METAL), '-y'); g.box((.82, .16, 1.35), (.88, .3, 1.42), RED); interact.append(('power', g.P((.85, .25, 1.4)), p)); table(g.sub(2.1, .45), 1.3, .7, .75, GRAPH); [g.sign('screen', (x, 0, 1.5), '+y', .55, .4) for x in (1.8, 2.45)]; g.solid((-2.6, 0, 0), (.25, .3, 2.2))
    else: shelf(g.sub(-2.9, 0), 2.6, 2.1, .5, GRAPH, CARDB, 4, True, .5); shelf(g.sub(.3, 0), 2.6, 2.1, .5, GRAPH, CARDB, 4, True, .5); boxes(g.sub(2.4, 1.9), 4)

def service(k, back):
    rnd.seed(seed(f'service{k}'))
    z = k * H; p = f'P{k+1}_'
    for d, sd in ((1, 'N'), (-1, 'S')):
        yi, yo = d * (27 + T), d * 30; ys = tuple(sorted((yi, yo)))
        for i, (xa, xb) in enumerate(((-45 - T, -15), (-15, 15), (15, 45 + T))):
            c = cell(f'{p}SERV_{sd}{i}', k, 'service', (xa, ys[0], z), (xb, ys[1], z + SERV)); f = Fr(c, 0, 0, z); band = (1.1, SERVB); ops = [(b, 1.6, 2.4) for b in back[d] if xa < b < xb]
            c.rect('z', z, 1, (xa, xb), ys, SERVF); c.rect('z', z + SERV, -1, (xa, xb), ys, S('8f8f8a', CONC)); c.wall('y', yi, d, xa, xb, z, z + SERV, ops, SERVW, band); c.rect('y', yo, -d, (xa, xb), (z, z + 1.1), SERVB); c.rect('y', yo, -d, (xa, xb), (z + 1.1, z + SERV), SERVW)
            for o in ops:
                c.jamb('y', *sorted((d * (27 - T), yi)), *o, z, GRAPH, SERVF); g = f.sub(o[0], yi, 0, 0 if d > 0 else 180); g.box((.82, .0, .01), (2.42, .06, 2.38), S('6f8a96', METAL), '-z-y'); g.box((2.2, .06, 1.0), (2.26, .12, 1.14), STEEL); g.sign('staff_only', (-1.3, 0, 1.7), '+y', .6)
            for j in range(3): x = xa + (j + .5) * (xb - xa) / 3; f.lamp(x, d * 28.6, SERV - .05, 1.2, .25, .7, True); f.box((x - .65, d * 28.6 - .16, SERV - .045), (x + .65, d * 28.6 + .16, SERV), GRAPH, '+z')
            for j, (q, col) in enumerate(((29.75, S('a8453a', METAL)), (29.5, S('8d9298', METAL)), (27.45, S('4f7a5a', METAL)))): f.box((xa, d * q - .07, SERV - .4 + j * .04), (xb, d * q + .07, SERV - .26 + j * .04), col, '-x+x')
            g = f.sub(0, yo, 0, 180 if d > 0 else 0); m = -1 if d > 0 else 1; x = xa + 3
            while x < xb - 3:
                what = rnd.randrange(7); h = g.sub(m * x, 0)
                if what == 0: lockers(h, 3)
                elif what == 1: boxes(h.sub(.6, .32), 4)
                elif what == 2: shelf(h, 2.0, 2.0, .45, GRAPH, CARDB, 4, True, .4)
                elif what == 3: h.box((0, 0, .9), (.7, .2, 2.0), S('8f9a94', METAL), '-y'); h.sign('danger', (.35, .2, 1.6), '+y', .28)
                elif what == 4: fire_box(h)
                elif what == 5: h.sign(f'poster_{rnd.randrange(6)}', (.5, 0, 1.7), '+y', .7)
                else: bin_(h.sub(.3, .3)); wet_sign(h.sub(1.1, .5, 0, 15))
                x += rnd.uniform(3.6, 6)
            emergency_light(f, (xa + xb) / 2 + 2.4, d * 28.6, SERV - .1, .45)
            for _ in range(3 if OUTBREAK else 0): f.floor(outbreak.crnd.choice(('paper', 'puddle', 'footprints')), (outbreak.crnd.uniform(xa + 1.5, xb - 1.5), d * 28.6, 0), 1.3)
            if i < 2:
                mm = d * 28.575; hz = S('ffffff', HAZ)
                for a, b in ((ys[0], mm - 1), (mm + 1, ys[1])): f.box((xb - .15, a, 0), (xb + .15, b, SERV), hz, '-z+z-y+y'); f.solid((xb - .15, a, 0), (xb + .15, b, H), True)
                c.rect('y', mm - 1, 1, (xb - .15, xb + .15), (z, z + 2.5), GRAPH); c.rect('y', mm + 1, -1, (xb - .15, xb + .15), (z, z + 2.5), GRAPH); f.box((xb - .15, mm - 1, 2.5), (xb + .15, mm + 1, SERV), hz, '+z-y+y'); f.solid((xb - .15, mm - 1, 2.5), (xb + .15, mm + 1, H), True)
        solid((-45, min(yo, yo + d * .2), z), (45, max(yo, yo + d * .2), z + H), True); solid((-45, ys[0], z + SERV), (45, ys[1], z + SERV + .2), True)
    F = lambda x0, x1, y0, y1: solid((x0, y0, z - .3), (x1, y1, z), True)
    if k == 0: F(-51.2, 51.2, -30.2, 30.2)
    else:
        F(-48, 48, VY, 30.2); F(-48, 48, -30.2, -VY); F(-VX0, VX0, -VY, VY)
        for s in (-1, 1): F(*sorted((s * VX1, s * 48)), -VY, VY); F(*sorted((s * 48, s * 51.2)), 4.4, 30.2); F(*sorted((s * 48, s * 51.2)), -30.2, SY0)
    if k == 3: [solid(a, b, True) for a, b in (((-51.2, VY, z + H), (51.2, 30.2, z + H + .3)), ((-51.2, -30.2, z + H), (51.2, -VY, z + H + .3)), ((-VX0, -VY, z + H), (VX0, VY, z + H + .3)), ((VX1, -VY, z + H), (51.2, VY, z + H + .3)), ((-51.2, -VY, z + H), (-VX1, VY, z + H + .3)))]

SY0, SY1, NST = -2.6, 2.6, 18
def stairs(k, s, e, X):
    z = k * H; ya, yb = -4.4, 4.4; w = X(48, 51); c = cell(f'P{k+1}_STAIR_{e}', k, 'stairs', (w[0], ya, z), (w[1], yb, z + H)); col = SERVW; f1, f2, core = X(49.6, 51), X(48, 49.4), X(49.4, 49.6); f = Fr(c, 0, 0, z)
    c.rect('z', z, 1, w, (ya, yb if k == 0 else SY0), SERVF)
    if k: c.rect('y', SY0, 1, w, (z - .2, z), S('d8b23a')); solid((w[0], ya, z - .2), (w[1], SY0 + .01, z), True)
    c.wall('x', s * 48, s, ya, yb, z, z + H, [(-3.5, 1.7, 2.6)], col); c.rect('x', s * 51, -s, (ya, yb), (z, z + H), col); c.rect('y', ya, 1, w, (z, z + H), col); c.rect('y', yb, -1, w, (z, z + H), col)
    f.decal(f'floor_{k+1}', (s * 49.5, ya, 2.2), (-1, 0, 0), (0, 0, 1), 1.3, None, 0); f.lamp(s * 49.5, -3.5, H - .35 if k < 3 else H - .1, .9, .25, .8) if k == 3 else None
    solid((X(51, 51.2)[0], ya, z), (X(51, 51.2)[1], yb, z + H), True); solid((w[0], ya - .2, z), (w[1], ya, z + H), True); solid((w[0], yb, z), (w[1], yb + .2, z + H), True)
    if k == 3: c.rect('z', z + H, -1, w, (ya, yb), GYP); g = X(49.4, 51); f.box((g[0], SY0 - .1, 0), (g[1], SY0, 1.1), GRAPH, '-z', sol=True); return
    c.q += _box((core[0], SY0, z), (core[1], SY1, z + H), SERVB, '-z+z'); solid((core[0], SY0, z), (core[1], SY1, z + H), True); mz = z + H / 2
    f.decal(f'floor_{k+1}', (s * 49.4, 0, 1.6), (0, s * 1.0, 0), (0, 0, 1), .8) if False else None
    if k == 0: c.rect('y', .9, 1, f1, (z, z + 1.96), col); solid((f1[0], .7, z), (f1[1], .9, z + 1.78))
    c.q += _box((w[0], SY1, mz - .2), (w[1], yb, mz), SERVF, '-x+x+y'); solid((w[0], SY1 - .01, mz - .2), (w[1], yb, mz), True); f.lamp(s * 49.5, 3.5, H / 2 - .21, .9, .25, .8); emergency_light(f, s * 50.6, 3.5, H / 2 - .3, .5); emergency_light(f, s * 49.5, -3.5, H - .1 if k == 3 else H - .3, .5)
    dy, dz = (SY1 - SY0) / NST, H / 2 / NST
    for fx, up, z0 in ((f1, 1, z), (f2, -1, mz)):
        a0, a1 = (SY0, SY1) if up > 0 else (SY1, SY0)
        for i in range(NST): a = a0 + up * dy * i; zt = z0 + dz * (i + 1); c.rect('y', a, -up, fx, (zt - dz, zt - .03), S('6c6c70', CONC)); c.rect('y', a, -up, fx, (zt - .03, zt), S('d8b23a')); c.rect('z', zt, 1, fx, tuple(sorted((a, a + up * dy))), SERVF)
        q = [(fx[0], a0, z0 - .22), (fx[1], a0, z0 - .22), (fx[1], a1, z0 + H/2 - .22), (fx[0], a1, z0 + H/2 - .22)]; c.quad(q[::-1] if up > 0 else q, S('8f8f8a', CONC)); slope('y', a0, a1, *fx, z0, z0 + H / 2)
        rx = core[1] + .05 if (fx[0] >= core[1] - .01) else core[0] - .05; q = lambda x, o: [(x, a0, z0 + .85 + o), (x, a1, z0 + H/2 + .85 + o)]
        for sg in (-1, 1): A = q(rx + sg * .025, 0); B = q(rx + sg * .025, .06); v = [A[0], A[1], B[1], B[0]]; c.quad(v if (sg > 0) == (up > 0) else v[::-1], RED)
        A, B = q(rx - .025, .06), q(rx + .025, .06); v = [A[0], B[0], B[1], A[1]]; c.quad(v if up > 0 else v[::-1], RED)

E0, E1, EL = 1.2, 12.29, 13.49
def escalators():
    for k in range(3):
        for s in (-1, 1):
            y = esc_y(s, k); f = Fr(ch(f'P{k+1}_ATR_' + ('W' if s < 0 else 'E')), s * 26.75, y, k * H, 180 if s < 0 else 0); n = 32; dx, dz = (E1 - E0) / n, H / n; ST = S('5a5d66', METAL)
            f.box((0, -.83, 0), (E0, .83, .012), ST, '-z'); f.box((E1, -.83, H - .33), (EL, .83, H + .006), ST)
            for i in range(n): x, zt = E0 + dx * i, dz * (i + 1); f.face('x', x, -1, (-.83, .83), (zt - dz, zt - .03), ST); f.face('x', x, -1, (-.83, .83), (zt - .03, zt), S('d8b23a')); f.face('z', zt, 1, (x, x + dx), (-.83, .83), ST)
            f.quad([(E0, -.83, -.5), (E0, .83, -.5), (E1, .83, H - .5), (E1, -.83, H - .5)], GRAPH)
            def bar(y0, y1, a, b, col):
                pr = [(E0, a), (E1, H + a), (E1, H + b), (E0, b)]; f.quad([(x, y0, zz) for x, zz in pr], col); f.quad([(x, y1, zz) for x, zz in pr][::-1], col); f.quad([(E0, y0, b), (E1, y0, H + b), (E1, y1, H + b), (E0, y1, b)], col); f.quad([(E0, y1, a), (E1, y1, H + a), (E1, y0, H + a), (E0, y0, a)], col)
            for y0, y1 in ((-1, -.83), (.83, 1)):
                m = (y0 + y1) / 2; bar(y0, y1, -.5, .15, STEEL); bar(m - .05, m + .05, .92, 1.02, BLACK); f.quad([(E0, m, .15), (E1, m, H + .15), (E1, m, H + .92), (E0, m, .92)], (1, 1, 1, 0), 'g')
                for a, b, w in ((0, E0, 0), (E1, EL, H)): f.box((a, y0, w - (.5 if a else 0)), (b, y1, w + .15), STEEL); f.face('y', m, -1, (a, b), (w + .15, w + .92), (1, 1, 1, 0), 'g'); f.box((a, m - .05, w + .92), (b, m + .05, w + 1.02), BLACK)
            f.solid((0, -1, -.3), (E0 + .05, 1, 0)); f.solid((E1 - .01, -1, H - .3), (EL, 1, H)); xs = [f.P((E0, 0, 0))[0], f.P((E1, 0, 0))[0]]; slope('x', *xs, y - 1, y + 1, k * H, (k + 1) * H)
            for v in (-.95, .95): slope('x', *xs, y + v - .1, y + v + .1, k * H, (k + 1) * H, 'rail', 1.05); [f.solid((a, v - .1, w), (b, v + .1, w + 1.05)) for a, b, w in ((0, E0, 0), (E1, EL, H))]
            if k == 0:
                top = lambda u: (u - E0) * H / (E1 - E0) - .1; f.box((1.9, -.97, 0), (5.4, .97, .3), GRAPH, '-z-y+y')      # set in from the side panels, or the two flicker
                for v, sg in ((-.97, -1), (.97, 1)): q = [(1.9, v, 0), (5.4, v, 0), (5.4, v, top(5.4)), (1.9, v, top(1.9))]; f.quad(q if sg < 0 else q[::-1], GRAPH)
                f.face('x', 5.4, 1, (-.97, .97), (0, top(5.4)), GRAPH); [f.solid((a, -1.05, 0), (b, 1.05, top(a))) for a, b in ((1.9, 2.9), (2.9, 3.9), (3.9, 4.9), (4.9, 5.4))]

# ───────────────────────── lightmap packing ─────────────────────────
def pack(quads, size):
    """Shelf-packs one floor. Every quad is a w x h rectangle of texels plus a 1 texel gutter. Returns rects and density."""
    dims = np.array([(max(math.dist(p[0], p[1]), math.dist(p[3], p[2])), max(math.dist(p[0], p[3]), math.dist(p[1], p[2]))) for p in quads]); d = .05
    while True:
        wh = np.maximum(2, np.ceil(dims / d)).astype(int); rot = wh[:, 1] > wh[:, 0]; a = np.where(rot[:, None], wh[:, ::-1], wh); order = np.lexsort((-a[:, 0], -a[:, 1])); x = 4; y = 0; row = int(a[order[0], 1]) + 2; pos = np.zeros_like(a); ok = a[:, 0].max() + 2 <= size
        if ok:
            for i in order:
                w, h = a[i] + 2
                if x + w > size: x = 0; y += row; row = h
                if y + row > size: ok = False; break
                pos[i] = (x + 1, y + 1); x += w
        if ok: return pos, a, rot, d
        d *= 1.06

def main():
    t0 = time.time()
    data = []
    for k in range(4): mall_floor(k); b, i = shops_floor(k); service(k, b); data.append(i)
    escalators()
    for k in range(4):
        halls = {n: Fr(ch(f'P{k+1}_{n}'), 0, 0, k * H) for n in ('COR_N', 'COR_S', 'ATR_W', 'ATR_E')}; outbreak.crnd.seed(seed(f'scene{k}')); outbreak.event(k, halls); OUTBREAK and outbreak.chaos(k, halls, data[k])
    tri = {n: len(c.q) * 2 for n, c in chunks.items()}
    P3 = lambda v: [round(v[0], 3) + 0., round(v[2], 3) + 0., round(-v[1], 3) + 0.]
    names = list(cells); assert all(n in cells for n in chunks), [n for n in chunks if n not in cells]
    verts, index, bake, dens, lost, voff = [], {}, {}, [], 0, 0
    for k in range(4):
        cs = [n for n in names if cells[n]['k'] == k]; ms = [(n, q) for n in cs for q in chunks[n].q if q[3] == 'm']; pos, a, rot, d = pack([q[0] for _, q in ms], LMS); dens.append(round(d, 3)); luv = np.zeros((len(ms), 4, 2)); host = {}
        for i, (n, q) in enumerate(ms):
            (x, y), (w, h) = pos[i], a[i]; r = np.array([(0, 0), (w, 0), (w, h), (0, h)], float); r = np.array([(0, 0), (0, h), (w, h), (w, 0)], float) if rot[i] else r; luv[i] = (r + (x, y)) / LMS
            p = np.array(q[0]); nn = np.cross(p[1] - p[0], p[3] - p[0]); ax = int(np.argmax(abs(nn)))
            if np.ptp(p[:, ax]) < 1e-4: host.setdefault((n, ax, nn[ax] > 0), []).append((p[0, ax], np.delete(p, ax, 1).min(0), np.delete(p, ax, 1).max(0), p, luv[i]))
        bake[f'p{k}'] = np.array([q[0] for _, q in ms], 'f4'); bake[f'u{k}'] = luv.astype('f4'); bake[f'r{k}'] = np.concatenate([pos, a], 1); it = iter(luv)
        for n in cs:
            index[n] = {}
            for mat in 'medg':
                qs = [q for q in chunks[n].q if q[3] == mat]
                if not qs: continue
                index[n][mat] = [voff, len(qs)]; b = np.zeros((len(qs), 4), [('p', '<i2', 3), ('c', '<u2'), ('n', 'i1', 3), ('l', 'u1'), ('col', 'u1', 4), ('lm', '<u2', 2), ('uv', '<u2', 2)])
                for i, (p, col, lay, _, uv) in enumerate(qs):
                    q = np.array(p, float); nn = np.cross(q[1] - q[0], q[3] - q[0]); nn = np.cross(q[1] - q[0], q[2] - q[0]) if np.linalg.norm(nn) < 1e-9 else nn; nn /= np.linalg.norm(nn) + 1e-12
                    b[i]['p'] = np.round(np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1) * 500); b[i]['c'] = cells[n]['id']; b[i]['n'] = np.round(np.array([nn[0], nn[2], -nn[1]]) * 127); b[i]['l'] = lay; b[i]['col'] = [*[int(max(0, min(1, v)) * 255) for v in col], 255]
                    if mat == 'm': b[i]['lm'] = np.round(next(it) * 65535)
                    if mat == 'd':
                        ax = int(np.argmax(abs(nn))); c = q.mean(0); o = np.delete(c, ax); best = None
                        for h in host.get((n, ax, nn[ax] > 0), ()):
                            e = abs(h[0] - c[ax])
                            if e < .06 and (h[1] - .02 <= o).all() and (o <= h[2] + .02).all() and (best is None or e < best[0]): best = (e, h)
                        if best: _, h = best; A, B, D_ = h[3][0], h[3][1] - h[3][0], h[3][3] - h[3][0]; u, v = np.clip((q - A) @ B / (B @ B), .02, .98), np.clip((q - A) @ D_ / (D_ @ D_), .02, .98); b[i]['lm'] = np.round((h[4][0] + u[:, None] * (h[4][1] - h[4][0]) + v[:, None] * (h[4][3] - h[4][0])) * 65535)
                        else: lost += 1
                        b[i]['uv'] = np.round(np.array(uv) * 65535)
                verts.append(b.reshape(-1)); voff += len(qs) * 4
    raw = np.concatenate(verts); gz = gzip.compress(raw.tobytes(), 9, mtime=0); open(os.path.join(OUT, 'mall.bin.gz'), 'wb').write(gz)
    np.savez(os.path.join(HERE, f'bake_{geom.STATE}.npz'), lamps=np.array(lamps, 'f4'), moons=np.array(moons, 'f4'), emergency=np.array(emergency, 'f4'), **bake)
    vis = pvs(names) if not FAST else {n: [] for n in names}
    def box3(lo, hi): return [*[round(v, 3) + 0. for v in (lo[0], lo[2], -hi[1])], *[round(v, 3) + 0. for v in (hi[0], hi[2], -lo[1])]]
    J = dict(state=geom.STATE, power=[[cells[f'P{k+1}_SHOP_{n:02d}']['id'], m] for k, q in LIT.items() for n, m in q.items()] + [[cells[n]['id'], 3] for n in FAIL_HALL.values()], stride=24, vertices=len(raw), lightmap=LMS, spawn=dict(pos=P3((-41.5, 0, 0)), yaw=-math.pi / 2), floors=[OPEN[str(k + 1)]['label'] for k in range(4)],
        cells=[dict(name=n, floor=cells[n]['k'], zone=cells[n]['zone'], box=box3(cells[n]['lo'], cells[n]['hi']), parts=index.get(n, {}), vis=[cells[v]['id'] for v in vis[n]], **{q: cells[n][q] for q in ('label', 'room', 'cool') if q in cells[n]}) for n in names],
        boxes=[box3(c[:3], c[3:6]) for c in colliders], slopes=[], interact=[dict(kind=a, pos=P3(b), target=t) for a, b, t in interact], markers=[dict(kind=a, pos=P3(b)) for a, b in markers], glows=[P3(g) for g in glows])
    for s in slopes:
        (a0, a1), (b0, b1), (z0, z1) = s['a'], s['b'], s['z']
        J['slopes'].append([0, *[round(v, 3) for v in (a0, a1, -b1, -b0, z0, z1)], s['h']] if s['ax'] == 'x' else [1, *[round(v, 3) for v in (-a1, -a0, b0, b1, z1, z0)], s['h']])
    json.dump(J, open(os.path.join(OUT, 'mall.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
    # frame cost before frustum culling
    T_ = sorted((sum(tri.get(v, 0) for v in vis[n]), n) for n in names); D_ = sorted((sum(len(index.get(v, {})) for v in vis[n]), n) for n in names)
    print('@ tris', sum(tri.values()), 'verts', len(raw), 'gz KB', len(gz) // 1024, 'cells', len(cells), 'boxes', len(colliders), 'lamps', len(lamps), 'density', dens, 'decals without host', lost, 'open', sum(c['zone'] == 'shop' for c in cells.values()))
    print('@ visible tris median/max', T_[len(T_)//2], T_[-1], 'draws median/max', D_[len(D_)//2], D_[-1], f'{time.time()-t0:.0f}s')
    blend(names, bake)
def pvs(names):
    V, F = [], []
    for c in colliders:
        if not c[6]: continue
        n = len(V); V += [(x, y, z) for x in (c[0], c[3]) for y in (c[1], c[4]) for z in (c[2], c[5])]; F += [tuple(n + i for i in f) for f in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
    occ = BVHTree.FromPolygons(V, F); r = random.Random(1); vis = {n: {n} for n in names}
    def pt(c, eye): return Vector((r.uniform(c['lo'][0] + .05, c['hi'][0] - .05), r.uniform(c['lo'][1] + .05, c['hi'][1] - .05), c['lo'][2] + (r.uniform(.6, 1.9) if eye else r.uniform(.05, c['hi'][2] - c['lo'][2] - .05))))
    def sees(a, b, m):
        for _ in range(m):
            p, q = pt(a, 1), pt(b, 0); d = q - p; L = d.length
            if occ.ray_cast(p, d, L - .01)[0] is None: return True
        return False
    gap = lambda a, b: math.sqrt(sum(max(0, a['lo'][i] - b['hi'][i], b['lo'][i] - a['hi'][i]) ** 2 for i in range(3)))
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = cells[a], cells[b]; g = gap(A, B)
            if g < .4 and A['k'] == B['k'] or (g < 62 and (abs(A['k'] - B['k']) == 0 or {A['zone'], B['zone']} <= {'atrium', 'corridor', 'shop', 'stairs'}) and (sees(A, B, 130) or sees(B, A, 130))): vis[a].add(b); vis[b].add(a)
    return vis
def blend(names, bake):
    """Editable-looking scene for inspection: one object per cell, real textures."""
    bpy.ops.wm.read_factory_settings(use_empty=True); mats = {}; root = bpy.context.scene.collection; tiles = bpy.data.images.load(os.path.abspath(os.path.join(MAP, 'tiles.webp'))); dec = bpy.data.images.load(os.path.abspath(os.path.join(MAP, 'decals.webp'))); SC = [2, 2.4, 1.6, 3, 2, 2, 4, 2.4, 1.2, 1, 2, 1.2, 3, 1, 1, 2]
    def mat(key):
        if key in mats: return mats[key]
        m = mats[key] = bpy.data.materials.new('_'.join(map(str, key))); m.use_nodes = True; nt = m.node_tree; b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = .8; m.use_backface_culling = key[0] != 'g'
        if key[0] == 'g': b.inputs['Alpha'].default_value = .12; m.surface_render_method = 'BLENDED'; return m
        v = nt.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'Color'; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = dec if key[0] == 'd' else tiles; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0 if key[0] == 'e' else 1; nt.links.new(v.outputs[0], mx.inputs[6]); nt.links.new(tx.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        if key[0] == 'd': nt.links.new(tx.outputs[1], b.inputs['Alpha']); m.surface_render_method = 'BLENDED'
        if key[0] == 'e' or key == ('d', 1): nt.links.new(mx.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1
        return m
    for k in range(4):
        co = bpy.data.collections.new(f'P{k+1}'); root.children.link(co)
        for n in names:
            if cells[n]['k'] != k or not chunks.get(n) or not chunks[n].q: continue
            qs = chunks[n].q; me = bpy.data.meshes.new(n); me.from_pydata([p for q in qs for p in q[0]], [], [tuple(range(i * 4, i * 4 + 4)) for i in range(len(qs))]); keys = sorted({(q[3], q[2]) for q in qs}); [me.materials.append(mat(x)) for x in keys]; me.polygons.foreach_set('material_index', [keys.index((q[3], q[2])) for q in qs])
            me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color_srgb', [v for q in qs for _ in range(4) for v in (*[max(0, min(1, x)) for x in q[1]], 1)]); uv = []
            for p, _, lay, m, u in qs:
                if m == 'd': uv += [v for a in u for v in (a[0], 1 - a[1])]; continue
                q = np.array(p); nn = abs(np.cross(q[1] - q[0], q[3] - q[0])); ax = int(np.argmax(nn)); w = np.delete(q, ax, 1) / SC[lay]; o = np.floor(w.min(0)); w = w - o; hh = max(1.0, w[:, 1].max()); uv += [v for a in w for v in (a[0], 1 - (lay + 1 - min(a[1], .999)) / 16)]
            me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv); ob = bpy.data.objects.new(n, me); co.objects.link(ob)
    bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(ROOT, 'models', f'shopping_{geom.STATE}.blend')), compress=True)
main()
