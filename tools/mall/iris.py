"""íris: the flagship store on the top floor, all white, selling virtual and augmented reality. The largest shop in the mall: it takes
three ordinary slots. Its opening party is why the player is here. Shop frame as in shops.py: x across the front, y into the shop."""
from geom import *
import outbreak
from outbreak import OUTBREAK, crnd, Lay, queue, bag, phone, shoe, cup, blood, clear
FLOOR, SLOTS, SIDE_DOOR = 3, (14, 15, 16), 6.0            # storey, slots taken, y of the door to the arcade
IN_H, OPEN_H, GLASS_H, CEIL = 5.6, 3.0, 5.2, 6.1; DOOR = 2.2   # half width of the entrance
W1, W2, SILVER, DARK = S('f6f7f8'), S('e6eaee', PLASTER), S('c3cad2', METAL), S('20242e')
TILE, TEAL = S('f3f5f7', PORC), S('1ea0c4')
CYAN, AMBER, VIOLET, PURE = (.38, .9, 1, 0), (1, .62, .3, 0), (.7, .5, 1, 0), (.93, .98, 1, 0)      # layer 0 of 'e' = always lit
irnd = random.Random(41)                      # own stream: this store never changes the rest of the mall

# ───────── shapes ─────────
def lathe(f, x, y, z, prof, col, n=10):
    for i, ((r0, z0), (r1, z1)) in enumerate(zip(prof, prof[1:])): f.cyl(x, y, z + z0, z + z1, r0, col, n, r1, i == len(prof) - 2)
def arch_ring(f, cx, cz, y0, y1, r0, r1, a0, a1, n, col, mat='m'):
    """Ring standing in the xz plane, seen from -y."""
    P = lambda r, a, y: (cx + r * math.cos(a), y, cz + r * math.sin(a))
    for i in range(n):
        a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        f.quad([P(r0, a, y0), P(r1, a, y0), P(r1, b, y0), P(r0, b, y0)], col, mat); f.quad([P(r0, a, y0), P(r0, b, y0), P(r0, b, y1), P(r0, a, y1)], col, mat); f.quad([P(r1, a, y1), P(r1, b, y1), P(r1, b, y0), P(r1, a, y0)], col, mat)
def flat_ring(f, x, y, r0, r1, z0, z1, n, col, mat='m', under=None):
    P = lambda r, a, z: (x + r * math.cos(a), y + r * math.sin(a), z)
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        f.quad([P(r0, a, z1), P(r1, a, z1), P(r1, b, z1), P(r0, b, z1)], col, mat); f.quad([P(r1, a, z0), P(r1, b, z0), P(r1, b, z1), P(r1, a, z1)], col, mat); f.quad([P(r0, a, z1), P(r0, b, z1), P(r0, b, z0), P(r0, a, z0)], col, mat); f.quad([P(r0, b, z0), P(r1, b, z0), P(r1, a, z0), P(r0, a, z0)], under or col, 'e' if under else mat)
def battery(f, x, y, z, sx, sy, power): emergency.append((*f.P((x, y, z)), sx if f.r % 180 == 0 else sy, sy if f.r % 180 == 0 else sx, power))      # product lights keep running without mains
def holo(f, name, x, y, z, w):
    for n in ('-y', '+y'): f.sign(name, (x, y, z), n, w, None, 4)
def screen(f, name, w, h, z=0, lean=.5):
    """Tablet leaning back on its stand, facing +y."""
    s, c = math.sin(lean), math.cos(lean); f.decal(name, (0, 0, z + h / 2 * c + .02), (-1, 0, 0), (0, -s, c), w, h, 2, .004); a, b = (h / 2 + .012) * s, (h / 2 + .012) * c; m = z + h / 2 * c + .02; e = w / 2 + .012
    q = [(e, a, m - b), (-e, a, m - b), (-e, -a, m + b), (e, -a, m + b)]; f.quad(q, DARK); f.quad(q[::-1], SILVER); f.box((-.03, -h * .3, z), (.03, 0, z + .02), SILVER, '-z')

# ───────── products: standing on z = 0, facing +y ─────────
def helmet(f, s=1.0, shell=W1, glow=CYAN, trim=DARK):
    """Full VR helmet: smooth shell, wraparound light visor, ear pods, crest and battery pack."""
    lathe(f, 0, 0, 0, [(r * s, z * s) for r, z in ((.11, 0), (.152, .05), (.17, .13), (.155, .22), (.11, .29), (.04, .325))], shell)
    B = lambda lo, hi, c, skip='': f.box([v * s for v in lo], [v * s for v in hi], c, skip)
    n = 6; P = lambda r, a, z: (r * s * math.cos(a), r * s * math.sin(a), z * s)
    for i in range(n):
        a, b = math.radians(12 + 156 * i / n), math.radians(12 + 156 * (i + 1) / n)
        f.quad([P(.186, a, .1), P(.186, b, .1), P(.18, b, .205), P(.18, a, .205)], trim); f.quad([P(.19, a, .125), P(.19, b, .125), P(.187, b, .178), P(.187, a, .178)], glow, 'e'); f.quad([P(.15, a, .215), P(.18, a, .205), P(.18, b, .205), P(.15, b, .215)], trim)
    for x in (-1, 1): B((min(x * .16, x * .205), -.055, .08), (max(x * .16, x * .205), .05, .19), trim); B((min(x * .205, x * .209), -.03, .105), (max(x * .205, x * .209), .025, .165), glow[:3] + (PLAIN,))
    B((-.022, -.13, .27), (.022, .1, .345), trim); B((-.07, -.215, .04), (.07, -.13, .2), trim); B((-.06, .1, .02), (.06, .176, .085), trim)
def headset(f, z=0, col=W1, glow=CYAN):
    f.box((-.095, .0, z), (.095, .075, z + .105), col); f.box((-.088, .075, z + .008), (.088, .092, z + .097), DARK, '-y'); f.box((-.07, .092, z + .046), (.07, .0935, z + .056), glow, '-y', 'e')
    for x in (-.1, .09): f.box((x, -.17, z + .035), (x + .01, .02, z + .07), DARK)
    f.box((-.1, -.185, z + .02), (.1, -.165, z + .085), col)
def stand(f, col=W1, glow=CYAN):
    """Headset on an abstract head."""
    f.cyl(0, 0, 0, .015, .085, SILVER, 8); lathe(f, 0, -.05, .015, ((.035, 0), (.035, .09), (.078, .13), (.088, .21), (.07, .28), (.02, .305)), S('cfd6dc'), 7); headset(f, .185, col, glow)
def glasses(f, col=DARK, s=1.0, lens=(.55, .85, .95, PLAIN)):
    f.box((-.07 * s, 0, .036 * s), (.07 * s, .007 * s, .048 * s), col)
    for x in (-1, 1): a, b = sorted((x * .009 * s, x * .064 * s)); q = [(b, .004, 0), (a, .004, 0), (a, .004, .04 * s), (b, .004, .04 * s)]; f.quad(q, lens); f.quad(q[::-1], dim(lens, .6)); a, b = sorted((x * .064 * s, x * .07 * s)); f.box((a, -.13 * s, .036 * s), (b, 0, .045 * s), col, '+y')
def visor(f, s=1.0, glow=CYAN, col=W1):
    """Pocket-size glasses in one piece: a curved band of light with two thin arms."""
    n = 8; P = lambda r, i, z: (r * s * math.sin(math.radians(-62 + 124 * i / n)), (r * math.cos(math.radians(-62 + 124 * i / n)) - .08) * s, z * s)
    for i in range(n):
        for r, z0, z1, c, m in ((.08, 0, .038, DARK, 'm'), (.081, .013, .026, glow, 'e'), (.082, .038, .045, col, 'm')): f.quad([P(r, i + 1, z0), P(r, i, z0), P(r, i, z1), P(r, i + 1, z1)], c, m)
        f.quad([P(.076, i, 0), P(.076, i + 1, 0), P(.076, i + 1, .045), P(.076, i, .045)], col); f.quad([P(.082, i, .045), P(.076, i, .045), P(.076, i + 1, .045), P(.082, i + 1, .045)][::-1], col); f.quad([P(.08, i, 0), P(.076, i, 0), P(.076, i + 1, 0), P(.08, i + 1, 0)], DARK)
    for x in (-1, 1): a, b = sorted((x * .067 * s, x * .073 * s)); f.box((a, -.165 * s, .02 * s), (b, -.04 * s, .036 * s), col)
def pad(f, glow=CYAN):
    """Hand controller: grip and tracking ring."""
    f.box((-.016, -.05, 0), (.016, .06, .03), W1, '-z'); flat_ring(f, 0, .085, .035, .046, .008, .02, 8, DARK)
def pads(f): pad(f.sub(-.08, 0, 0, 14)); pad(f.sub(.08, 0, 0, -14))

# ───────── furniture ─────────
def long_table(f, k, wrecked=False):
    """Centre origin, long side along y, products on both sides."""
    f.box((-.62, -1.6, .86), (.62, 1.6, .92), S('cfa678', WOOD)); f.box((-.5, -1.48, .825), (.5, 1.48, .86), PURE, '-z+z', 'e')
    for y in (-1.3, 1.22): f.box((-.5, y, 0), (.5, y + .08, .825), W1, '-z+z')
    f.solid((-.62, -1.6, 0), (.62, 1.6, .92)); battery(f, 0, 0, .8, .9, 2.6, .5); T = (stand, lambda g: screen(g, 'iris_app', .3, .21), pads, lambda g: (glasses(g.sub(0, 0, .05), s=1.25), g.box((-.09, -.06, 0), (.09, .06, .05), W1, '-z')), lambda g: headset(g, 0, DARK, AMBER), lambda g: stand(g, DARK, VIOLET))
    for i, y in enumerate((-1.2, -.42, .42, 1.2)):
        for j, (x, r) in enumerate(((.32, 270), (-.32, 90))):
            t = T[(i + j * 2 + k) % len(T)]; gone = wrecked and irnd.random() < .4
            if not gone: t(f.sub(x, y, .92, r + (irnd.uniform(-50, 50) if wrecked else 0)))
def case(f, glow, shell, broken=False):
    """Glass case on a plinth with one helmet."""
    f.box((-.32, -.32, 0), (.32, .32, 1.0), W1, '-z'); f.box((-.325, -.325, .9), (.325, .325, .93), glow, '-z+z', 'e'); f.solid((-.32, -.32, 0), (.32, .32, 1.68)); battery(f, 0, 0, 2.6, .6, .6, .32)
    if broken: f.floor('shards', (.1, .75, 0), 1.3); f.floor('shards', (0, 0, 1.0), .58); return
    helmet(f.sub(0, 0, 1.02), 1.15, shell, glow); n = Chunk('')
    for ax, sg in (('x', -1), ('x', 1), ('y', -1), ('y', 1)): f.face(ax, sg * .3, sg, (-.3, .3), (1.0, 1.66), (1, 1, 1, 0), 'g')
    f.face('z', 1.66, 1, (-.3, .3), (-.3, .3), (1, 1, 1, 0), 'g')
def wall_rack(f, n, k):
    """AR glasses on lit shelves. x along the wall, y out of it."""
    f.box((0, 0, .55), (n, .04, 2.6), W2, '-y'); f.solid((0, 0, 0), (n, .32, 2.6)); f.box((0, 0, 0), (n, .3, .5), W1, '-z-y'); m = max(2, round(n / .62)); F = (DARK, W1, S('b8894e', METAL), S('3a5f8a'))
    for i, z in enumerate((1.0, 1.45, 1.9)):
        f.box((.05, .04, z), (n - .05, .3, z + .03), W1, '-y'); f.box((.05, .29, z - .02), (n - .05, .3, z), PURE, '-y+z', 'e')
        for j in range(m): g = f.sub((j + .5) * n / m, .19, z + .03); glasses(g.sub(0, 0, .03), F[(i + j + k) % 4], 1.9, ((.55, .85, .95, PLAIN), (.95, .7, .45, PLAIN), (.7, .6, .95, PLAIN))[(j + i * 2) % 3])
    battery(f, n / 2, .5, 2.7, n - .6, .4, .6)
def pod(f, glow):
    """Immersion pod: a white shell you can walk into. Hiding place."""
    w, d, t = .85, 1.7, .09; O = [(-w, 0), (-w, 1.62), (-w * .62, 2.2), (w * .62, 2.2), (w, 1.62), (w, 0)]; I = [(-w + t, 0), (-w + t, 1.58), (-w * .62 + .04, 2.11), (w * .62 - .04, 2.11), (w - t, 1.58), (w - t, 0)]
    for (a, b), (c, e) in zip(zip(O, O[1:]), zip(I, I[1:])):
        f.quad([(b[0], 0, b[1]), (b[0], d, b[1]), (a[0], d, a[1]), (a[0], 0, a[1])], W1); f.quad([(e[0], d, e[1]), (e[0], .05, e[1]), (c[0], .05, c[1]), (c[0], d, c[1])], S('39404e')); f.quad([(a[0], d, a[1]), (b[0], d, b[1]), (e[0], d, e[1]), (c[0], d, c[1])], glow, 'e')
    f.face('y', .05, 1, (-w + t, w - t), (0, 1.6), S('39404e')); f.quad([(w - t, .05, 1.58), (-w + t, .05, 1.58), (-w * .62 + .04, .05, 2.11), (w * .62 - .04, .05, 2.11)], S('39404e')); f.sign('iris_ui_2', (0, .06, 1.5), '+y', .9, None, 2)
    f.box((-w + t, .05, 0), (w - t, .5, .42), W2, '-z-y-x+x', sol=True); [f.solid(a, b) for a, b in (((-w, 0, 0), (-w + t, d, 2.2)), ((w - t, 0, 0), (w, d, 2.2)), ((-w, 0, 0), (w, .05, 2.2)), ((-w, 0, 2.1), (w, d, 2.2)))]; markers.append(('hiding', f.P((0, 1.05, 0)))); battery(f, 0, 1.1, 2.05, .7, .7, .22)
def demo(f, glow):
    """Try-it spot: wireless glasses floating over a slim pedestal, inside a circle of light. Nothing is tethered: the products are portable."""
    lathe(f, 0, 0, 0, ((.4, 0), (.36, .05), (.13, .22), (.1, .6), (.24, .9), (.28, .95)), W1, 14); f.cyl(0, 0, .95, .955, .21, DARK, 14); flat_ring(f, 0, 0, .215, .245, .945, .965, 14, glow, 'e'); flat_ring(f, 0, 0, .4, .43, 0, .03, 14, glow, 'e')
    flat_ring(f, 0, 0, .37, .39, 1.26, 1.275, 18, glow, 'e'); visor(f.sub(0, .06, 1.36), 2.4, glow); holo(f, 'iris_ui_1', 0, -.1, 1.98, .85)
    f.solid((-.3, -.3, 0), (.3, .3, 1.5)); f.floor('iris_floor', (0, 0, 0), 2.6); battery(f, 0, 0, 2.3, .8, .8, .45)
def tree(f):
    f.box((-.6, -.6, 0), (.6, .6, .45), W1, '-z'); f.box((-.68, -.68, .4), (.68, .68, .46), S('cfa678', WOOD)); f.box((-.4, -.4, .46), (.4, .4, .47), S('3a2c22'), '-z'); f.solid((-.68, -.68, 0), (.68, .68, .46)); f.solid((-.2, -.2, .46), (.2, .2, 2.4)); f.cyl(0, 0, .46, 2.5, .07, WOODC, 6, .045, False)
    for x, y, z, r, c in ((0, 0, 2.2, .78, LEAF), (.42, .2, 1.95, .5, dim(LEAF, .85)), (-.4, -.22, 2.0, .54, dim(LEAF, 1.12)), (.05, -.1, 3.05, .55, dim(LEAF, 1.12))): lathe(f, x, y, z, [(r * a, r * b) for a, b in ((.5, 0), (1, .4), (.92, .9), (.45, 1.3))], c, 7)

# ───────── the store ─────────
def front(f, W):
    """Seen from the atrium: a wall of glass under a white band."""
    m = W / 2; a, b = m - DOOR, m + DOOR
    for x0, x1 in ((0, .25), (W - .25, W)): f.box((x0, -.2, 0), (x1, .02, GLASS_H), W1, '-z+z+y'); f.solid((x0, -.2, 0), (x1, .1, GLASS_H), True)
    f.box((0, -.4, GLASS_H), (W, 0, CEIL), W2, '+y+z'); f.face('z', GLASS_H - .012, -1, (.3, W - .3), (-.36, -.3), PURE, 'e'); f.solid((0, -.4, GLASS_H), (W, .1, 6.4), True); f.decal('iris_logo', (m, -.4, 5.66), (1, 0, 0), (0, 0, 1), 2.3, None, 2 if OUTBREAK else 0, .02, (1, 1, 1) if OUTBREAK else (.1, .12, .17))      # white and lit in the dark, dark on white by day
    glass = lambda x0, x1, z0, z1: f.face('y', 0, -1, (x0, x1), (z0, z1), (1, 1, 1, 0), 'g')
    for x0, x1 in ((.25, a), (b, W - .25)):
        n = 5; w = (x1 - x0) / n; f.box((x0, -.05, 0), (x1, .05, .08), SILVER, '-z-x+x'); f.solid((x0, -.08, 0), (x1, .08, GLASS_H))
        for i in range(n + 1): f.box((x0 + i * w - .03, -.06, 0), (x0 + i * w + .03, .06, GLASS_H), SILVER, '-z+z')
        for i in range(n): glass(x0 + i * w + .03, x0 + (i + 1) * w - .03, .08, GLASS_H)
        f.box((x0 + .1, .22, 0), (x1 - .3, .92, .22), W1, '-z', sol=True); f.box((x0 + .1, .2, .17), (x1 - .3, .22, .2), CYAN, '+y', 'e')
        for i in range(n):                                       # helmets on columns, readable from across the atrium
            x = x0 + (i + .5) * w; h = .75 + .25 * (i % 2); glow, shell = ((CYAN, W1), (AMBER, DARK), (VIOLET, W1), (CYAN, S('d9502e')), (AMBER, W1))[i]; f.cyl(x, .57, .22, h, .2, W2, 10); f.solid((x - .2, .37, .22), (x + .2, .77, h + .5)); helmet(f.sub(x, .57, h, 180), 1.55, shell, glow)
        battery(f, (x0 + x1) / 2, .75, 3.2, (x1 - x0) - 2, .4, .8)
    f.box((a, -.05, OPEN_H), (b, .05, OPEN_H + .1), SILVER, '-x+x'); glass(a + .03, b - .03, OPEN_H + .1, GLASS_H); f.solid((a, -.08, OPEN_H), (b, .1, GLASS_H))

def shell(c, f, W, D, name):
    m, d = W / 2, D - .15; f.face('z', 0, 1, (.15, W - .15), (0, d), TILE); f.face('z', IN_H, -1, (.15, W - .15), (0, d), W2); f.face('y', .05, 1, (.15, W - .15), (GLASS_H, IN_H), W2)
    for x, sg, ops in ((.15, 1, ()), (W - .15, -1, [(SIDE_DOOR, 1.8, 2.4)])): t = Chunk(''); t.wall('x', x, sg, 0, d, 0, IN_H, ops, W2, (.12, SILVER)); [f.quad(q[0], (*q[1], q[2]), q[3]) for q in t.q]
    t = Chunk(''); t.wall('y', d, -1, .15, W - .15, 0, IN_H, [(m, 1.6, 2.4)], W2, (.12, SILVER)); [f.quad(q[0], (*q[1], q[2]), q[3]) for q in t.q]
    for i in range(8):                                          # long light lines, front to back
        x = W * (i + .5) / 8; f.face('z', IN_H - .012, -1, (x - .13, x + .13), (1.2, d - 1.0), (1, 1, 1, 1), 'e'); lamps.append((*f.P((x, 5.9, IN_H - .05)), .5, 9.4, 2.4))
    flat_ring(f, m, 6.0, 2.0, 2.16, 4.25, 4.4, 28, W1, 'm', (1, 1, 1, 1)); [f.box((m + 2.08 * c_ - .008, 6 + 2.08 * s_ - .008, 4.4), (m + 2.08 * c_ + .008, 6 + 2.08 * s_ + .008, IN_H), SILVER, '-z+z') for c_, s_ in ((.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))]
    # back wall: two screens and, between them, a ring of light around the staff door
    arch_ring(f, m, 1.2, d - .3, d, 1.62, 1.86, -math.asin(1.2 / 1.74), math.pi + math.asin(1.2 / 1.74), 26, W1); arch_ring(f, m, 1.2, d - .31, d - .29, 1.69, 1.77, -math.asin(1.2 / 1.74), math.pi + math.asin(1.2 / 1.74), 26, CYAN, 'e'); f.solid((m - 1.9, d - .3, 0), (m - 1.42, d, 2.6)); f.solid((m + 1.42, d - .3, 0), (m + 1.9, d, 2.6)); battery(f, m, d - 1.0, 3.0, 2.4, .5, .55)
    f.sign('staff_only', (m, d, 2.58), '-y', .6); f.sign('exit', (m, d, 3.4), '-y', .7, None, 2)
    for x, n in ((m - 7.2, 'iris_vr'), (m + 7.2, 'iris_ar')): f.box((x - 4.7, d - .1, 1.05), (x + 4.7, d, 4.75), DARK, '+y'); f.sign(n, (x, d - .1, 2.9), '-y', 9.2, 3.46, 2); battery(f, x, d - 1.1, 3.6, 7.5, .5, 1.1)
    f.box((m + 2.3 - .06, d - .03, 1.25), (m + 2.3 + .06, d, 1.42), W1, '+y'); interact.append(('light', f.P((m + 2.3, d - .1, 1.33)), name)); f.decal('iris_logo', (.15, 6.0, 3.3), (0, 1, 0), (0, 0, 1), 3.4, None, 0, .006, (.1, .12, .17))

def fill(f, W):
    """Middle: tables. Low x: things to try. High x: glasses and cases. The middle aisle and the strip y 5..7 stay clear."""
    m = W / 2; k = 0
    for y in (3.2, 9.0):
        for x in (-5.5, -2.7, 2.7, 5.5): long_table(f.sub(m + x, y), k, OUTBREAK); k += 1
    for i, (x, y) in enumerate(((-2.7, 3.2), (5.5, 3.2), (-5.5, 9.0), (2.7, 9.0))): holo(f, ('iris_ui_0', 'iris_ui_1', 'iris_globe', 'iris_ui_2')[i], m + x, y, 1.75, (.8, .8, .62, .8)[i])
    for x in (m - 8.6, m + 8.6): [tree(f.sub(x, y)) for y in (3.2, 9.0)]
    demo(f.sub(4.6, 3.0, 0, 270), CYAN); demo(f.sub(4.9, 9.2, 0, 270), AMBER); wall_rack(f.sub(.15, 4.7, 0, 270), 3.4, 0)
    for y, g in ((8.2, CYAN), (10.3, VIOLET)): pod(f.sub(.17, y, 0, 270), g)
    g = f.sub(W - .15, 0, 0, 90); wall_rack(g.sub(1.3, 0), 3.4, 1); wall_rack(g.sub(7.4, 0), 4.0, 2)
    for i, (x, y) in enumerate(((3.0, 2.2), (3.0, 4.2), (5.2, 3.2), (3.0, 8.2), (3.0, 10.2), (5.2, 9.2))): case(f.sub(W - x, y, 0, 180), (CYAN, AMBER, VIOLET)[i % 3], (W1, DARK, S('d9502e'), S('2f5fa8'), W1, DARK)[i], OUTBREAK and i in (1, 5))

def orb(f, z, col, r): lathe(f, 0, 0, z, [(r * a, r * b) for a, b in ((.12, 0), (.72, .45), (1, 1.15), (.8, 1.85), (.3, 2.2))], col, 8)
def party(f, W):
    """Opening day, outside the door. outbreak: the same things minutes after everyone ran."""
    m = W / 2; COL = (S('f4f6f8'), S('8fdcee'), TEAL, S('c3cad2')); n = 26
    for i in range(n):
        a = math.pi * (i + .5) / n; x, z, r = m + 2.62 * math.cos(a), 3.15 * math.sin(a), irnd.uniform(.17, .25)
        if OUTBREAK and (irnd.random() < .3 or 4 < i < 10): continue
        orb(f.sub(x + irnd.uniform(-.06, .06), -.5 + irnd.uniform(-.1, .1)), z, COL[i % 4], r)
    f.box((m - 1.6, -3.4, 0), (m + 1.6, -.1, .012), S('2aa7c8', CARPET), '-z'); f.sign('iris_opening', (m, -.06, 4.15), '-y', 4.2, None, 1 if not OUTBREAK else 0)
    queue(f.sub(m - 6.9, -1.7), 4, OUTBREAK); queue(f.sub(m + 3.0, -1.7), 4, OUTBREAK)
    if not OUTBREAK:
        for x in (m - 2.9, m + 2.9): outbreak.balloons(f.sub(x, -2.9), 4)
        return
    for _ in range(9): orb(f.sub(m + irnd.uniform(-5, 5), irnd.uniform(-3.4, -.6)), 0, COL[irnd.randrange(4)], .19)
    for x0, y0, x1, y1 in ((m - 2.0, -.7, m - .5, -1.5), (m + .3, -1.2, m + 1.9, -.6)):      # the cut ribbon
        dx, dy = x1 - x0, y1 - y0; l = math.hypot(dx, dy); u, v = -dy / l * .05, dx / l * .05; f.quad([(x0 - u, y0 - v, .02), (x1 - u, y1 - v, .02), (x1 + u, y1 + v, .02), (x0 + u, y0 + v, .02)], RED); f.quad([(x0 + u, y0 + v, .02), (x1 + u, y1 + v, .02), (x1 - u, y1 - v, .02), (x0 - u, y0 - v, .02)], RED)

def wreck(f, g, W, D):
    """What the crowd left. f: atrium side, g: inside."""
    m = W / 2; f.sign('crack', (6.2, -.012, 1.6), '-y', 1.7); f.sign('crack', (m + 5.0, -.012, 1.3), '-y', 1.5); f.floor('shards', (6.2, -.6, 0), 1.4); g.sign('hands', (m + 5.9, .006, 1.35), '+y', .5)
    blood(g.sub(m - .6, 2.2), 'blood_0', 1.9, 30); blood(g.sub(m - .3, 4.3), 'drag', 3.0, 80); blood(g.sub(m + .3, 6.9), 'drag', 2.6, 94); blood(g.sub(m + .5, 9.4), 'footprints', 1.9, 86); g.sign('hand', (m - 1.15, D - .15, 1.3), '-y', .3); blood(g.sub(7.6, 6.3), 'blood_0', 1.3, 200); blood(g.sub(9.4, 6.0), 'footprints', 1.8, 190); g.decal('hands', (.15, 6.6, 1.25), (0, 1, 0), (0, 0, 1), .5)
    for x, y, r, s, c in ((m + 1.1, 5.9, 40, W1, CYAN), (W - 4.2, 5.4, 200, DARK, AMBER), (7.4, 5.3, 120, W1, VIOLET)): helmet(Lay(g.sub(x, y, 0, r), .17), 1.1, s, c)
    for x, y, r in ((m - 1.4, 5.6, 20), (m + 4.1, 6.4, 250), (9.6, 5.2, 80), (W - 7.6, 6.3, 310)): headset(g.sub(x, y, 0, r), 0, W1, CYAN)
    t = n = 0
    while n < 20 and t < 300:
        t += 1; q = g.sub(crnd.uniform(1.5, W - 1.5), crnd.uniform(1.2, D - 1), 0, crnd.uniform(0, 360))
        if clear(q, .3): n += 1; (lambda r: bag(q) if r < .3 else phone(q) if r < .5 else cup(q) if r < .75 else shoe(q) if r < .85 else pad(q))(crnd.random())

def build(chunk_front, c, x0, W, fy, z, D, name):
    """Shop frame turned 180 degrees: the store is on the south side."""
    F = lambda ch: Fr(ch, x0 + W, fy, z, 180); f, g = F(chunk_front), F(c); front(f, W); shell(c, g, W, D, name); fill(g, W); party(f, W); OUTBREAK and wreck(f, g, W, D)
