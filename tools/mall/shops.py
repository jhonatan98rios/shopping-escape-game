"""Storefronts and interiors. Shop frame: x across the front (0..W), y into the shop (0..D), corridor at y < 0."""
from geom import *
from outbreak import OUTBREAK, LIT, crnd, barricade
SH = json.load(open(os.path.join(HERE, 'shops.json'))); BRAND, TYPE, OPEN = SH['brands'], SH['types'], SH['floors']
FRONT_H, SHOP_H, CEIL = 4.0, 4.2, 6.1
ACC = [S('b3263a'), S('1f8a8c'), S('d08a24'), S('7a4bb0')]
LOOK = {  # floor, wall, accent wall
 'grocery': (S('d9d4c6', PORC), S('ece4d2', PLASTER), S('d9a441', SLAT)), 'pharmacy': (S('e3e6e2', PORC), S('eef0ea', PLASTER), S('4fae7c', SLAT)),
 'electronics': (S('8f959e', CARPET), S('cfd4da', PLASTER), S('2a3a5c', SLAT)), 'bookstore': (S('a8754a', WOOD), S('dccbb0', PLASTER), S('6b4a36', WOOD)),
 'shoes': (S('b8a088', WOOD), S('e6d8c4', PLASTER), S('b06a3c', SLAT)), 'furniture': (S('b98a5e', WOOD), S('d6d8c8', PLASTER), S('76866a', PLASTER)),
 'food': (S('e0d6c6', CHECK), S('eadfc9', CERAM), S('a8453a', CERAM)), 'clothing': (S('c2a27e', WOOD), S('e9dfd6', PLASTER), S('8a6a78', SLAT)),
 'arcade': (S('5a4a8c', CARPET), S('4a4468', PLASTER), S('6a3f9c', SLAT)), 'toys': (S('e6c27a', CHECK), S('f0dfc0', PLASTER), S('d9683c', SLAT))}

def front(f, W, kind, key, big, k, power, ends=(False, False), glow=1):
    """Everything seen from the corridor. ends: island corners that need their outer side drawn."""
    bg, fg = S(BRAND[key][1]), S(BRAND[key][2]); m = W / 2; dw = 3.2 if big else 2.8; a, b = m - dw/2, m + dw/2; pil = S(('d8cfc0', 'cfd0d2', 'c9b8a2', '8f8a92')[k], MARBLE)
    for x0, x1, sk in ((0, .25, '-x' if not ends[0] else ''), (W - .25, W, '+x' if not ends[1] else '')): f.box((x0, -.2, 0), (x1, .02, FRONT_H), pil, '-z+z+y' + sk); f.solid((x0, -.2, 0), (x1, .1, FRONT_H), True)
    fas = (S('efece4', PLASTER), dim(bg, .62)[:3] + (METAL,), S('3a3a44', METAL), S('a9825c', WOOD))[rnd.randrange(4)]
    f.box((0, -.4, FRONT_H), (W, 0, CEIL), fas, '+y+z' + ('' if ends[0] else '-x') + ('' if ends[1] else '+x')); f.box((0, -.43, FRONT_H), (W, -.4, FRONT_H + .1), ACC[k], '+y')
    f.sign('shop_' + key, (m, -.4, 5.05), '-y', min(W - 1.2, 5.2), None, glow, .02); f.solid((0, -.4, FRONT_H), (W, .1, 6.4), True)
    for x in (W * .25, W * .75): f.lamp(x, -.2, FRONT_H - .004, .5, .2, .25, False)
    glass = lambda x0, x1, z0, z1, y=0: f.face('y', y, -1, (x0, x1), (z0, z1), (1, 1, 1, 0), 'g'); post = lambda x, z1=FRONT_H: f.box((x - .04, -.05, 0), (x + .04, .05, z1), GRAPH, '-z+z')
    if kind == 'open':
        for x in (.29, a - .04, b + .04, W - .29): post(x)
        for x0, x1 in ((.25, a), (b, W - .25)):
            f.box((x0, -.05, 0), (x1, .05, .14), GRAPH, '-z-x+x'); f.box((x0, -.05, 3.92), (x1, .05, FRONT_H), GRAPH, '+z-x+x'); glass(x0 + .08, x1 - .08, .14, 3.92); f.solid((x0, -.08, 0), (x1, .08, FRONT_H))
            f.box((x0 + .1, .12, 0), (x1 - .15, .85, .3), WHITE, '-z', sol=True); c = (x0 + x1) / 2; t = TYPE[key]
            if t in ('clothing', 'shoes'): [mannequin(f.sub(c + q, .48, .3, 180 + rnd.uniform(-25, 25))) for q in ((-.6, .6) if big else (0,))]
            elif t == 'food': f.sign('menu', (c, .06, 1.5), '-y', 1.5, .75, 1); plant(f.sub(c, .48, .3), .26, 1.2, sol=False)
            else: [f.box((c + q - .25, .25, .3), (c + q + .25, .7, .3 + h), rnd.choice(GOODS), '-z') for q, h in ((-.8, .5), (0, .8), (.8, .35)) if big or q <= 0]; f.sign(f'poster_{rnd.randrange(5)}', (c + (.9 if big else .5), -.004, 1.9), '-y', .8, 1.2)
        if OUTBREAK and crnd.random() < .45:                        # hit from outside while people ran
            x = crnd.choice((a / 2, (b + W) / 2)) + crnd.uniform(-.4, .4); f.sign('crack', (x, -.012, crnd.uniform(1.2, 1.9)), '-y', 1.5); f.floor('shards', (x, -.55, 0), 1.3)
        f.box((a, -.05, 3.0), (b, .05, 3.1), GRAPH, '-x+x'); glass(a, b, 3.1, 3.92); f.box((a, -.05, 3.92), (b, .05, FRONT_H), GRAPH, '+z-x+x'); f.box((a, .06, 3.02), (b, .42, 3.45), S('7d828a', SHUT), '-x+x'); f.solid((a, -.08, 3.0), (b, .42, FRONT_H))
    elif kind == 'shutter':
        lift = .5 if rnd.random() < .3 else 0; c = S(('8c9199', 'a7a296', '6f7a86')[rnd.randrange(3)], SHUT); n = 3 if big else 2; xs = [.25 + (W - .5) * i / n for i in range(n + 1)]
        for i in range(n):
            z0 = .06 + (lift if i == n // 2 else 0); f.face('y', .1, -1, (xs[i] + .06, xs[i+1] - .06), (z0, FRONT_H), c); f.box((xs[i] + .06, .04, z0 - .06), (xs[i+1] - .06, .1, z0 + .05), GRAPH, '+y-x+x')
            if z0 > .1: f.face('y', 1.6, -1, (xs[i], xs[i+1]), (0, .62), BLACK); f.face('z', 0, 1, (xs[i], xs[i+1]), (.1, 1.6), dim(BLACK, 1.6)); markers.append(('scare_shutter', f.P((m, .8, 0))))
        for x in xs: f.box((x - .06, 0, 0), (x + .06, .1, FRONT_H), GRAPH, '-z+z+y')
        if rnd.random() < .6: f.sign('coming_soon' if rnd.random() < .3 else f'poster_{rnd.randrange(6)}', ((xs[0] + xs[1]) / 2, .1, 1.7), '-y', .9)
        if OUTBREAK and big and not lift and crnd.random() < .4: barricade(f.sub(m, 0, 0, 180))
        elif OUTBREAK and crnd.random() < .3: f.sign('hands', (m + crnd.uniform(-1, 1), .09, 1.3), '-y', .5)
        f.solid((0, 0, 0), (W, .3, FRONT_H), True)
    elif kind == 'hoarding':
        n = int(W // 1.25); w = (W - .5) / n
        for i in range(n): f.box((.25 + i * w, -.06, 0), (.25 + (i + 1) * w - .015, .02, 3.1), dim(S('e8e2d4', PLASTER), .94 + .06 * (i % 2)), '-z+y')
        f.box((.25, -.08, .9), (W - .25, -.06, 1.15), ACC[k], '+y'); f.box((.25, -.06, 3.1), (W - .25, .02, 3.2), WOODC, '+y'); f.face('y', .35, -1, (.25, W - .25), (3.0, FRONT_H), BLACK); f.sign('coming_soon', (m, -.062, 2.1), '-y', 2.8 if big else 2.3); [f.sign(f'poster_{rnd.randrange(6)}', (x, -.062, 2.05), '-y', .8) for x in (1.2, W - 1.2)]
        f.solid((0, -.1, 0), (W, .4, FRONT_H), True)
    else:                                                       # display window: closed shop with a lit-looking front
        wc = dim(bg, .75)[:3] + (SLAT,); f.face('y', 1.3, -1, (.25, W - .25), (.2, FRONT_H), wc); f.face('x', .25, 1, (.05, 1.3), (.2, FRONT_H), wc); f.face('x', W - .25, -1, (.05, 1.3), (.2, FRONT_H), wc); f.face('z', FRONT_H - .01, -1, (.25, W - .25), (0, 1.3), CREAM); f.box((.25, -.05, 0), (W - .25, 1.3, .2), OAK, '-z+y-x+x')
        n = 3 if big else 2; xs = [.25 + (W - .5) * i / n for i in range(n + 1)]; [post(x) for x in xs]; [glass(xs[i] + .04, xs[i+1] - .04, .2, 3.92) for i in range(n)]; f.box((.25, -.05, 3.92), (W - .25, .05, FRONT_H), GRAPH, '+z-x+x')
        for i in range(n):
            c = (xs[i] + xs[i+1]) / 2
            if i % 2: f.sign(f'poster_{rnd.randrange(5)}', (c, 1.3, 1.9), '-y', 1.5); f.box((c - .5, .5, .2), (c + .5, .95, .55), WHITE, '-z')
            else: [mannequin(f.sub(c + q, .65, .2, 180 + rnd.uniform(-30, 30))) for q in ((-.55, .5) if big else (0,))]
            f.lamp(c, .5, FRONT_H - .02, .4, .2, .5)
        f.solid((0, -.08, 0), (W, .1, FRONT_H)); markers.append(('scare_window', f.P((m, .7, 0))))

def interior(c, f, W, D, key, k, laterals, backs, power):
    """Shell of an open shop. f draws in shop space; c is the cell chunk. backs: x of back doors."""
    fl, wl, ac = LOOK[TYPE[key]]; ac = (*dim(S(BRAND[key][1]), .85)[:3], ac[3]) if TYPE[key] in ('food', 'clothing', 'shoes', 'furniture', 'toys') else ac; d = D - .15; band = dim(wl, .72)
    f.face('z', 0, 1, (.15, W - .15), (.0, d), fl); f.face('z', SHOP_H, -1, (.15, W - .15), (.0, d), S('d9d6d0', CEILT))
    for x, sg, lat in ((.15, 1, laterals[0]), (W - .15, -1, laterals[1])):
        t = Chunk(''); t.wall('x', x, sg, 0, d, 0, SHOP_H, [(D / 2, 1.8, 2.4)] if lat else (), wl, (.9, band)); t.rect('x', x + sg * .012, sg, (0, D/2 - (.9 if lat else 0)), (.9, .98), dim(ac, .8)); t.rect('x', x + sg * .012, sg, (D/2 + (.9 if lat else 0), d), (.9, .98), dim(ac, .8)); [f.quad(q[0], (*q[1], q[2]), q[3]) for q in t.q]
    t = Chunk(''); t.wall('y', d, -1, .15, W - .15, 0, SHOP_H, [(x, 1.6, 2.4) for x in backs], ac); [f.quad(q[0], (*q[1], q[2]), q[3]) for q in t.q]
    f.face('y', .05, 1, (.15, W - .15), (FRONT_H, SHOP_H), wl)
    ys = (2.7, 8.8) if D > 10 else (3.4,)
    for y in ys:
        for x in (W * .24, W * .76): f.lamp(x, y, SHOP_H - .012, 1.2, .6, 1.0); f.box((x - .66, y - .36, SHOP_H - .03), (x + .66, y - .3, SHOP_H), GRAPH, '+z'); f.box((x - .66, y + .3, SHOP_H - .03), (x + .66, y + .36, SHOP_H), GRAPH, '+z')
    f.decal('vent', (W / 2, ys[0] + 1.4, SHOP_H), (1, 0, 0), (0, -1, 0), .7)
    if D > 10: f.box((W/2 - .25, .3, SHOP_H - .45), (W/2 + .25, d, SHOP_H - .1), S('8d9298', METAL), '-y+y')
    sx = backs[0] + (1.12 if backs[0] + 1.5 < W else -1.12); f.box((sx - .06, d - .03, 1.25), (sx + .06, d, 1.42), WHITE, '+y'); interact.append(('light', f.P((sx, d - .1, 1.33)), power))
    if D > 10: f.sign('staff_only', (backs[0], d, 2.62), '-y', .8); f.sign('exit', (backs[0] - 1.35, d, 2.3), '-y', .5, None, 1)
    furnish(f, W, D, key)

def furnish(f, W, D, key):
    """Regions stay clear of the centre aisle (|x - W/2| < 1.1) and, in deep shops, of the cross aisle (y 5..7)."""
    t = TYPE[key]; big = D > 10; L = W/2 - 1.15; col = S(BRAND[key][1]); y0 = 1.25; ld = f.sub(0, 0)
    regs = [(y0, 4.75), (7.2, 11.75)] if big else [(y0, 4.7)]
    for i, (a, b) in enumerate(regs):
        for sd in (0, 1):
            # g: x runs along the side wall (0 .. n), y points from the wall into the shop
            g = f.sub(.15, b, 0, 270) if sd == 0 else f.sub(W - .15, a, 0, 90); n = b - a; M = L - .15; deep = i == len(regs) - 1; at = (lambda y: b - y) if sd == 0 else (lambda y: y - a)
            if t == 'grocery':
                if i == 0 and sd: [(counter(g.sub(at(y) - .35, M - 2.3, 0), .7, 2.0, .95, S('d9d4c6'), GRAPH), register(g.sub(at(y), M - .7, .95, 0))) for y in (1.9, 3.7)]; shelf(g.sub(0, 0), n, 1.9)
                else: shelf(g.sub(0, 0), n/2, 2.1); shelf(g.sub(n/2, 0), n/2, 2.1); gondola(g.sub(.1 if sd else .3, 2.45), n - .5, 1.4, through=deep and not sd); (gondola(g.sub(.3, 4.05), n - .5, 1.4) if M > 4.4 else None)
                if deep and big and sd: cart(g.sub(n - .6, 1.4, 0, 30))
            elif t == 'pharmacy':
                if deep and (sd or not big): counter(g.sub(.25, 1.35), n - 1.3, .65, 1.05, WHITE, S('4fae7c') if key == 'pharmacy' else S('c98bb8')); register(g.sub(1.2, 1.7, 1.05)); [shelf(g.sub(j * 1.5, 0), 1.5, 2.2, .35, WHITE) for j in range(int(n // 1.5))]
                else: [shelf(g.sub(j * n / 2, 0), n / 2, 1.8, .38, WHITE) for j in (0, 1)]; gondola(g.sub(.4, 2.35), n - .8, 1.3, WHITE)
            elif t == 'clothing':
                if deep and sd: [booth(g.sub(j * 1.25, 0), 1.2, 1.35, OAK, S('8a2f3f'), j != 1) for j in range(int(n // 1.25))]; rack(g.sub(n * .45, 2.9))
                else:
                    for j in range(2): g.box((j * n/2 + .1, 0, 1.75), ((j + 1) * n/2 - .1, .4, 1.8), OAK); rack(g.sub((j + .5) * n/2, .32), n/2 - .3)
                    rack(g.sub(n * .3, 2.2, 0, 90) if M > 3 else g.sub(n * .5, 1.75)); (table(g.sub(n * .72, 2.5), 1.1, .9, .8), mannequin(g.sub(n * .72, 3.35, 0, rnd.uniform(0, 90))), g.solid((n*.72 - .2, 3.15, 0), (n*.72 + .2, 3.55, 1.8))) if big else None
                if big and not (deep and sd): rack(g.sub(n * .28, 3.75), 1.7)
                if not big and sd == 0: counter(g.sub(.1, 1.9), 1.6)
            elif t == 'bookstore':
                if deep and sd: [shelf(g.sub(j * n/2, 0), n/2, 2.3, .34, WOODC, OAK, 5) for j in (0, 1)]; sofa(g.sub(.6, 1.6), 1.8, S('4f6a5c')); table(g.sub(3.2, 2.2), .8, .8, .45, WOODC); plant(g.sub(n - .5, .95), .3)
                elif i == 0 and sd: counter(g.sub(.9, 1.4), 2.0, .7, 1.05, WOODC); register(g.sub(1.5, 1.75, 1.05)); shelf(g.sub(0, 0), n, 2.2, .34, WOODC, OAK, 5)
                else: shelf(g.sub(0, 0), n, 2.3, .34, WOODC, OAK, 5); [gondola(g.sub(x, 1.35, 0, 90), min(2.6, M - 1.6), 1.9, WOODC, OAK, True) for x in ((n * .28, n * .75) if big else (n * .5,))]
            elif t == 'electronics':
                if deep and sd: counter(g.sub(.3, 1.3), n - 1.4, .7, 1.05, S('2a3a5c'), WHITE); register(g.sub(1.2, 1.65, 1.05)); shelf(g.sub(0, 0), n, 2.0, .35, WHITE)
                else:
                    for j in range(int(n // 1.5)): g.box((j * 1.5 + .1, 0, 1.2), (j * 1.5 + 1.4, .06, 1.95), BLACK, '-y'); g.sign('screen', (j * 1.5 + .75, .06, 1.575), '+y', 1.22, .68)
                    g.box((0, 0, .3), (n, .4, .75), S('3a4356'), '-y', sol=True)
                    for x in ((n * .27, n * .73) if big else (n * .5,)): plinth(g.sub(x, 2.5), 1.0, 1.9 if M > 3 else 1.1, .9); [g.box((x + q - .12, 2.5 + w - .1, .9), (x + q + .12, 2.5 + w + .1, .92 + rnd.uniform(0, .14)), BLACK, '-z') for q in (-.25, .25) for w in (-.5, 0, .5) if rnd.random() < .5]
            elif t == 'shoes':
                if deep and sd and big: [gondola(g.sub(.15, y), n - 1.0, 2.0, S('6b6f76', METAL), S('8d9298', METAL), True, .12) for y in (.9, 2.6)]; boxes(g.sub(n - .4, .5))
                else: [shelf(g.sub(j * n/2, 0), n/2, 1.9, .34, OAK, WHITE, 5) for j in (0, 1)]; bench(g.sub(n * .5, 1.75), 1.6); (gondola(g.sub(.35, 3.35), n - .7, 1.35, OAK, WHITE, False, .25) if big else None)
                if i == 0 and sd == 0 and not big: counter(g.sub(.1, 2.6), 1.5)
            elif t == 'furniture':
                j = i * 2 + sd
                if j == 0: sofa(g.sub(.7, .15), 2.0); table(g.sub(1.7, 1.75), 1.1, .6, .42, WOODC); g.box((.5, .02, 1.3), (1.5, .04, 2.1), CREAM); plant(g.sub(3.1, .5), .3); sofa(g.sub(2.7, 3.5, 0, 180), 2.0, S('4f6a86'))
                elif j == 1: table(g.sub(1.7, 2.0), 1.8, .95, .76, WOODC); [chair(g.sub(1.7 + q, 2.0 + w * .78, 0, 0 if w < 0 else 180), OAK) for q in (-.5, .5) for w in (-1, 1)]; shelf(g.sub(.2, 0), 2.6, 2.0, .4, WOODC, OAK, 4); shelf(g.sub(.3, 3.55), 2.4, 1.7, .4, OAK, WHITE, 4)
                elif j == 2: bed(g.sub(1.3, 0)); wardrobe(g.sub(2.6, 0), 1.5, .65, 2.1, WOODC, True); table(g.sub(.2, .3), .4, .4, .5, WOODC)
                else: wardrobe(g.sub(.2, 0), 1.4, .65, 2.1, OAK, False); bed(g.sub(2.9, 0), S('8a4f5e')); wardrobe(g.sub(.3, 3.4), 1.4, .65, 2.1, WHITE, True)
            elif t == 'food':
                if deep and big:
                    if sd == 0: [dining(g.sub(x, y), col, 4) for x, y in ((1.2, 1.3), (3.2, 1.3), (1.2, 3.3), (3.2, 3.3))]
                    else: counter(g.sub(.2, 2.6), n - .5, .7, 1.1, dim(col, .8), WHITE); register(g.sub(1.0, 2.95, 1.1)); fridge(g.sub(.1, 0), 1.6); g.box((1.9, 0, 0), (n - .1, .65, .9), STEEL, '-z-y', sol=True); g.box((1.9, 0, 1.9), (n - .1, .8, 2.5), STEEL, '-y'); [g.sign('menu', (x, 2.35, 2.75), '+y', 1.5, .75, 1) for x in (1.1, 2.9)]; g.box((.2, 2.25, 2.3), (n - .3, 2.34, 3.2), GRAPH)
                elif big: [dining(g.sub(x, y), col, 4) for x, y in ((.9, 1.0), (2.7, 1.0), (1.8, 2.9))]
                elif sd: counter(g.sub(.1, 1.5), n - .9, .6, 1.1, dim(col, .8), WHITE); register(g.sub(1.0, 1.8, 1.1)); g.box((0, 0, 0), (n, .5, .9), STEEL, '-z-y', sol=True); g.sign('menu', (n/2, .01, 2.6), '+y', 1.8, .9, 1)
                else: [dining(g.sub(x, 1.0), col, 3) for x in (.9, 2.6)]
            elif t == 'arcade':
                if deep and sd: counter(g.sub(.3, 1.2), 2.4, .7, 1.05, S('3a2470'), GRAPH); shelf(g.sub(0, 0), n, 1.9); vending(g.sub(n - 1.0, .5)) if n > 4 else None
                else: [arcade(g.sub(j * .85 + .1, 0)) for j in range(int((n - .1) // .85))]; m = int((n - 1.0) // .85); [(arcade(g.sub(j * .85 + .5, 2.75)), arcade(g.sub(j * .85 + 1.2, 2.7, 0, 180))) for j in range(m)] if M > 4 else None
            elif t == 'toys':
                cs = [S(h) for h in ('e0582e', '3d7fc4', 'e8b33c', '5cae5a')]
                if deep and sd and big:
                    g.box((.5, .3, 0), (.6, 2.3, 1.7), cs[2], '-z', sol=True); g.box((.5, .3, 0), (2.7, .4, 1.7), cs[2], '-z', sol=True); g.box((2.6, .3, 0), (2.7, 2.3, 1.7), cs[2], '-z', sol=True)      # play house
                    [g.quad(q, cs[0]) for q in ([(.3, .1, 1.7), (.3, 2.5, 1.7), (1.6, 2.5, 2.6), (1.6, .1, 2.6)][::-1], [(2.9, .1, 1.7), (1.6, .1, 2.6), (1.6, 2.5, 2.6), (2.9, 2.5, 1.7)][::-1], [(.3, .1, 1.7), (.3, 2.5, 1.7), (1.6, 2.5, 2.6), (1.6, .1, 2.6)], [(2.9, .1, 1.7), (1.6, .1, 2.6), (1.6, 2.5, 2.6), (2.9, 2.5, 1.7)])]; markers.append(('hiding', g.P((1.6, 1.3, 0)))); [plinth(g.sub(3.5, y), .7, .7, .5 + .2 * q, cs[q]) for q, y in enumerate((.5, 1.7))]
                else: shelf(g.sub(0, 0), n/2, 1.5, .4, cs[sd], WHITE); shelf(g.sub(n/2, 0), n/2, 1.5, .4, cs[2 + sd], WHITE); gondola(g.sub(.4, 2.3), n - .8, 1.15, cs[3 - sd], WHITE)
                if not big and sd == 0: counter(g.sub(.1, 3.3), 1.4, .6) if M > 4 else None
