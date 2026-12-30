"""What tells the story. Two states share one building:
before: the sale is on, every shop is open or lit, nothing is broken.
outbreak: minutes after the outbreak began. People dropped what they carried and ran. Nothing here is old: no dust, cracks or decay."""
from geom import *
import geom
OUTBREAK = geom.STATE == 'outbreak'
crnd = random.Random(77)                      # separate stream, so chaos never changes the building itself
BAGS = [S(h) for h in ('b3263a', 'f1e9df', '1f7a7c', 'e8b33c', '2a2a30', 'e88fa2')]
CLOTH = [S(h) for h in ('c9b8a4', '8a4f5e', '4f6a86', 'd0a24f', '59705c', 'b3463a')]
PARTY = [S('b3263a'), S('f0c040'), S('1f8a8c'), S('f3ece0')]

class Lay(Fr):
    """Frame tipped onto its back: whatever stood along z now lies along -y."""
    def __init__(s, f, off=0): s.c, s.o, s.r, s.cs, s.sn, s.off = f.c, f.o, f.r, f.cs, f.sn, off
    def P(s, p): return Fr.P(s, (p[0], -p[2], p[1] + s.off))
    def V(s, v): return Fr.V(s, (v[0], -v[2], v[1]))
    def solid(s, lo, hi, occ=False):
        if s.r % 90 == 0: Fr.solid(s, lo, hi, occ)

def free(lo, hi, m=.05):
    return not any(c[0] < hi[0] + m and c[3] > lo[0] - m and c[1] < hi[1] + m and c[4] > lo[1] - m and c[2] < hi[2] and c[5] > lo[2] for c in colliders)
def clear(f, r, h=.9): x, y, z = f.o; return free((x - r, y - r, z + .02), (x + r, y + r, z + h))

# ───────── the sale: present in both states ─────────
def balloon(f, z, col, r=.15): f.cyl(0, 0, z, z + r * .9, r * .35, col, 6, r, False); f.cyl(0, 0, z + r * .9, z + r * 2.1, r, col, 6, r * .4)
def balloons(f, n=5, z=1.9):
    for i in range(n): a = i * 2.4; g = f.sub(math.cos(a) * .2, math.sin(a) * .2); zz = z + (i % 3) * .24; balloon(g, zz, PARTY[i % 4]); g.box((-.004, -.004, 0), (.004, .004, zz), WHITE, '-z+z')
def bunting(f, y0, y1, z=5.15, n=11):
    for i in range(n):
        a, b = i / n, (i + .86) / n; h = lambda t: z - .5 * (1 - (2 * t - 1) ** 2); ya, yb = y0 + (y1 - y0) * a, y0 + (y1 - y0) * b; q = [(0, ya, h(a)), (0, yb, h(b)), (0, (ya + yb) / 2 + .01, h((a + b) / 2) - .34), (0, (ya + yb) / 2 - .01, h((a + b) / 2) - .34)]
        f.quad(q, PARTY[i % 4]); f.quad(q[::-1], PARTY[i % 4])
def hang_sale(f, z=3.5, torn=False):
    """Double-sided sale banner facing +-x. Torn: hangs from one string."""
    for s, n in ((-1, '-x'), (1, '+x')):
        if not torn: f.sign('today_only', (s * .01, 0, z + .72), n, .96)
        else: c, k = math.cos(.5), math.sin(.5); f.decal('today_only', (s * .01, .2, z + .55), (0, s * c, k), (0, -s * k, c) if s > 0 else (0, k, c), .96)
    for y in ((-.4, .4) if not torn else (.62,)): f.box((-.006, y - .006, z + 1.3), (.006, y + .006, 6.1), WHITE, '-z+z')
def cloth_pile(f, n=3):
    for _ in range(n):
        a = crnd.uniform(0, 6.3); w, d = crnd.uniform(.16, .3), crnd.uniform(.14, .24); x, y = crnd.uniform(-.2, .2), crnd.uniform(-.2, .2); c, s = math.cos(a), math.sin(a); R = lambda u, v, z: (x + u * c - v * s, y + u * s + v * c, z); col = crnd.choice(CLOTH)
        h = crnd.uniform(.03, .09); f.quad([R(-w, -d, .008), R(0, -d * .8, h), R(0, d, h * .8), R(-w, d * .7, .008)], col); f.quad([R(0, -d * .8, h), R(w, -d, .008), R(w * .8, d, .01), R(0, d, h * .8)], dim(col, .88))
def sale_bin(f, tipped=False):
    """Waist-high bargain bin."""
    c = S('b3263a')
    if tipped:
        g = Lay(f, .4); [g.box(a, b, c) for a, b in (((-.6, -.4, 0), (.6, -.36, .8)), ((-.6, .36, 0), (.6, .4, .8)), ((-.6, -.36, 0), (-.56, .36, .8)), ((.56, -.36, 0), (.6, .36, .8)), ((-.56, -.36, .05), (.56, .36, .1)))]; g.solid((-.6, -.4, 0), (.6, .4, .8)); [cloth_pile(f.sub(crnd.uniform(-.6, .6), -1.1 - i * .25), 2) for i in range(4)]; return
    f.box((-.6, -.4, 0), (.6, .4, .8), c, '-z+z'); f.face('z', .66, 1, (-.6, .6), (-.4, .4), dim(c, .5)); f.solid((-.6, -.4, 0), (.6, .4, .85)); [f.sign('sale_sticker', (0, s * .4, .42), n, .56) for s, n in ((-1, '-y'), (1, '+y'))]
    for x, u in ((-.35, 0), (0, .012), (.35, 0)): f.quad([(x - .22, -.34, .67 + u), (x + .22, -.34, .67 + u), (x + .12, .02, .86 + u), (x - .12, .02, .86 + u)], crnd.choice(CLOTH)); f.quad([(x - .12, .02, .86 + u), (x + .12, .02, .86 + u), (x + .22, .34, .67 + u), (x - .22, .34, .67 + u)], crnd.choice(CLOTH))
def post(f, down=False):
    g = Lay(f, .16) if down else f; g.cyl(0, 0, 0, .03, .16, GRAPH, 6); g.cyl(0, 0, .03, .95, .025, STEEL, 5); g.cyl(0, 0, .95, 1.0, .04, RED, 5)
def queue(f, n=4, broken=False):
    """Belt barrier along x."""
    for i in range(n):
        down = broken and i % 3 != 0; post(f.sub(i * 1.3 + (crnd.uniform(-.3, .3) if down else 0), crnd.uniform(-.4, .4) if down else 0, 0, crnd.uniform(0, 360) if down else 0), down)
        if not down: f.solid((i * 1.3 - .06, -.06, 0), (i * 1.3 + .06, .06, 1))
        if i < n - 1 and not broken: [f.quad(q, RED) for q in (lambda a: (a, a[::-1]))([(i * 1.3, 0, .84), (i * 1.3 + 1.3, 0, .84), (i * 1.3 + 1.3, 0, .9), (i * 1.3, 0, .9)])]; f.solid((i * 1.3, -.03, 0), (i * 1.3 + 1.3, .03, .95))
def tray(f, tipped=False):
    if tipped: f.box((-.2, -.14, 0), (.2, .14, .02), S('8a4a30'), '-z'); g = Lay(f.sub(.32, .1, 0, crnd.uniform(0, 360)), .05); g.cyl(0, 0, 0, .14, .035, WHITE, 6, .05); return
    f.box((-.2, -.14, 0), (.2, .14, .02), S('8a4a30'), '-z'); f.cyl(.1, .05, .02, .16, .034, crnd.choice(PARTY), 6, .045); f.box((-.13, -.07, .02), (.0, .05, .08), S('d99a4e'), '-z')
def stage(f):
    """Low stage against the wall behind y = 0, opening towards +y. One step high, so it can be walked on."""
    f.box((-3.2, 0, 0), (3.2, 2.9, .17), S('3a2a34', WOOD), '-z-y'); f.solid((-3.2, 0, 0), (3.2, 2.9, .17)); f.sign('mega', (0, .02, 2.3), '+y', 5.4)
    for x in (-2.8, 2.8): f.box((x - .28, .2, .17), (x + .28, .75, 1.55), BLACK, '-z'); f.solid((x - .28, .2, 0), (x + .28, .75, 1.55)); [f.cyl(x, .76, z, z + .01, .01, GRAPH, 4) for z in (.5,)]; f.box((x - .2, .75, .3), (x + .2, .76, .75), GRAPH, '-y'); f.box((x - .14, .75, .95), (x + .14, .76, 1.3), GRAPH, '-y')
    mic = f.sub(.3, 1.7, .17, 35); (lambda g: (g.cyl(0, 0, 0, .03, .15, GRAPH, 6), g.cyl(0, 0, .03, 1.45, .015, STEEL, 4), g.cyl(0, 0, 1.45, 1.6, .025, BLACK, 5, .035)))(Lay(mic, .15) if OUTBREAK else mic)

# ───────── left behind ─────────
def bag(f, fallen=True):
    c = crnd.choice(BAGS); g = Lay(f, .07) if fallen else f; g.box((-.16, -.07, 0), (.16, .07, .36), c, '-z' if not fallen else '+z'); fallen and g.face('z', .34, 1, (-.16, .16), (-.07, .07), dim(c, .45))
    for y in (-.05, .05): g.box((-.07, y - .004, .36), (-.055, y + .004, .46), c, '-z+z'); g.box((.055, y - .004, .36), (.07, y + .004, .46), c, '-z+z'); g.box((-.07, y - .004, .46), (.07, y + .004, .475), c)
    if fallen and crnd.random() < .55: cloth_pile(f.sub(crnd.uniform(-.1, .1), -.62), 2) if crnd.random() < .6 else [f.sub(crnd.uniform(-.3, .3), -.55 - .2 * i, 0, crnd.uniform(0, 90)).box((-.08, -.05, 0), (.08, .05, .09), crnd.choice(GOODS), '-z') for i in range(2)]
def phone(f): f.box((-.036, -.075, 0), (.036, .075, .009), BLACK, '-z'); f.decal('phone', (0, 0, .009), (1, 0, 0), (0, 1, 0), .062, .135, 2, .002)
def shoe(f, col=None): c = col or crnd.choice(CLOTH + [S('e6e2da')]); f.box((-.045, -.13, 0), (.045, .13, .035), WHITE, '-z'); f.box((-.04, -.125, .035), (.04, .0, .1), c, '-z'); f.box((-.04, .0, .035), (.04, .12, .065), c, '-z')
def cup(f): Lay(f, .045).cyl(0, 0, 0, .13, .033, WHITE, 6, .045); f.floor('puddle', (.05, -.3, 0), .5)
def stroller(f):
    c = S('35608a'); f.box((-.24, -.35, .42), (.24, .35, .5), c); f.box((-.24, -.35, .5), (-.21, .35, .72), c, '-z'); f.box((.21, -.35, .5), (.24, .35, .72), c, '-z'); f.box((-.24, .32, .5), (.24, .35, .95), c, '-z'); f.box((-.25, .02, .95), (.25, .35, .99), dim(c, .8)); f.box((-.24, .62, 1.0), (.24, .65, 1.03), GRAPH)
    for x in (-.24, .22): f.box((x, .34, .5), (x + .02, .64, 1.02), GRAPH, '-z'); [Lay(f.sub(x, y, .09, 90), 0) and f.box((x - .01, y - .09, 0), (x + .03, y + .09, .18), BLACK) for y in (-.28, .28)]; f.box((x, -.28, .16), (x + .02, .3, .42), GRAPH, '-z')
def barricade(f, w=2.8):
    """Whatever was at hand, thrown against a shutter (y = 0 is the shutter, +y the corridor)."""
    def table_side(g): g.box((-.8, .0, 0), (.8, .05, .85), OAK); [g.box((x, .05, z), (x + .06, .68, z + .06), GRAPH) for x in (-.7, .64) for z in (.08, .7)]
    def bench_up(g): t = Lay(g.sub(0, .5, 0, 90), 0); g.box((-.28, .06, 0), (.28, .12, 1.95), OAK, '-z'); g.box((-.24, .12, .2), (.24, .5, .3), GRAPH); g.box((-.24, .12, 1.6), (.24, .5, 1.7), GRAPH)
    def crate(g): g.box((-.6, .05, 0), (.6, .8, .8), S('b3263a'), '-z'); g.sign('sale_sticker', (0, .8, .42), '+y', .56)
    def cabinet(g): c = crnd.choice((S('6b6f76', METAL), WOODC)); g.box((-.65, .05, 0), (.65, .6, .95), c, '-z'); g.box((-.6, .6, .06), (-.02, .62, .9), dim(c, 1.15)); g.box((.02, .6, .06), (.6, .62, .9), dim(c, 1.15))
    def seat(g): sofa_c = crnd.choice(CLOTH); g.box((-.75, .05, .05), (.75, .3, .85), sofa_c); g.box((-.75, .3, .05), (.75, .8, .42), sofa_c)
    kinds = [table_side, crate, cabinet, seat]; crnd.shuffle(kinds); [q(f.sub(x, 0)) for q, x in zip(kinds, (-.68, .72))]; bench_up(f.sub(crnd.choice((-1.05, 0, 1.05)), .72))
    for x in (-.8, .55): g = f.sub(x + crnd.uniform(-.15, .15), .42, .9, crnd.uniform(-60, 60)); crnd.choice((lambda: chair(g, crnd.choice(CLOTH), True), lambda: g.box((-.28, -.2, 0), (.26, .2, .38), CARDB, '-z'), lambda: Lay(g, .1).box((-.2, -.1, -.3), (.2, .1, .3), CARDB)))()
    chair(f.sub(crnd.uniform(-1.2, 1.2), 1.35, 0, crnd.uniform(0, 360)), RED, True); f.solid((-w / 2, 0, 0), (w / 2, .85, 1.3))
def blood(f, name, w, turn=0): a = math.radians(turn); f.decal(name, (0, 0, 0), (math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), w)

LIT = {0: {3: 2, 17: 3}, 1: {11: 2, 8: 3}, 2: {3: 2, 22: 3}, 3: {5: 2, 10: 3}} if OUTBREAK else {}      # shops still powered: 2 steady, 3 failing
FAIL_HALL = {2: 'P3_COR_N'} if OUTBREAK else {}

def event(k, halls):
    """Sale decoration. halls: name -> frame at the storey's floor."""
    for nm, m in (('COR_N', 11), ('COR_S', -11)):
        f = halls[nm]
        for i, x in enumerate((-10.3, -3.5, 3.5, 10.3)): sale_bin(f.sub(x, m, 0, 0), OUTBREAK and (i + k) % 3 == 0)
        for x in (-12, -5, 5, 12): bunting(f.sub(x, m), -3.6, 3.6)
        for i, x in enumerate((-9, 9)): hang_sale(f.sub(x, m), torn=OUTBREAK and (i + k) % 4 == 1)
        balloons(f.sub(0, m + 1.0))
    for s, nm in ((-1, 'ATR_W'), (1, 'ATR_E')):
        f = halls[nm]
        for y in (-11, 11):
            if k == 3 and s > 0 > y: f.floor('sale_sticker', (s * 19.4, y, 0), 1.7); continue      # íris has its own party here
            for x in (25.2, 41.5): bunting(f.sub(s * x, y), -3.4, 3.4)
            hang_sale(f.sub(s * 27.4, y), torn=OUTBREAK and k == 1 and y > 0); f.floor('sale_sticker', (s * 19.4, y, 0), 1.7)
        for y in (-7, 7): balloons(f.sub(s * 20.7, y * 1.0), 4)
        if k == 0: queue(f.sub(s * 17.2 if s > 0 else -21.1, 8.6, 0), 4, OUTBREAK)
    if k == 0: stage(halls['ATR_E'].sub(44.85, 0, 0, 90))

def chaos(k, halls, shops):
    f0 = halls['ATR_W']; z = f0.o[2]
    def hole(x, y): return k and 26 < abs(x) < 41 and abs(y) < 7.7
    def small(f, dense=1.0):
        r = crnd.random(); g = f.sub(0, 0, 0, crnd.uniform(0, 360))
        if r < .42: bag(g, crnd.random() < .8)
        elif r < .55: shoe(g); crnd.random() < .5 and shoe(g.sub(crnd.uniform(.3, .6), crnd.uniform(-.4, .4), 0, crnd.uniform(0, 360)))
        elif r < .68: phone(g)
        elif r < .8: cup(g)
        elif r < .9: cloth_pile(g)
        else: g.floor('paper', (0, 0, 0), crnd.uniform(.7, 1.2))
    def scatter(f, n, X, Y):
        t = 0
        while n and t < 400:
            t += 1; x, y = crnd.uniform(*X), crnd.uniform(*Y)
            if hole(x, y): continue
            g = f.sub(x, y)
            if clear(g, .42): small(g); n -= 1
    # people ran for the exits, so most things lie near them
    scatter(halls['ATR_W'], 34 if k == 0 else 15, (-44, -17), (-14.4, 14.4)); k == 0 and scatter(halls['ATR_W'], 26, (-44.4, -38), (-7, 7)); scatter(halls['ATR_E'], 22 if k in (0, 3) else 15, (17, 44), (-14.4, 14.4))
    for nm, m in (('COR_N', 11), ('COR_S', -11)): scatter(halls[nm], 13, (-15.5, 15.5), (m - 3.6, m + 3.6))
    for s, nm in ((-1, 'ATR_W'), (1, 'ATR_E')): [scatter(halls[nm], 4, tuple(sorted((s * 41, s * 44))), (y - 2, y + 2)) for y in (-11, 11)]
    for nm, spot in (('ATR_W', (-24, -9.4)), ('ATR_E', (42.6, 8.7)), ('COR_N', (-1, 13.3)), ('ATR_E', (18.4, -13))):
        g = halls[nm].sub(*spot, 0, crnd.uniform(0, 360)); clear(g, .7) and (stroller(g) if spot[0] in (-24, 42.6) and (k % 2 == (spot[0] > 0)) else Lay(g, .27) and cart(Lay(g, .25)))
    if k == 0:                                                  # the main doors: shutters came down with the crowd still inside
        for y, w, n in ((-3.1, .34, 'hand'), (-1.2, .5, 'hands'), (.4, .34, 'hand'), (2.3, .5, 'hands'), (3.4, .34, 'hand')): f0.sign(n, (-44.85 + .13, y, 1.35 + crnd.uniform(-.25, .3)), '+x', w)
        blood(f0.sub(-43.4, 2.4), 'blood_0', 1.9, 20); blood(f0.sub(-41.6, 3.6), 'drag', 2.8, 160); g = f0.sub(-43, -3.6, 0, 0); clear(g, .5) and post(g, True)
    # one struggle per wing, always leading somewhere
    for nm, (x, y), turn in (('COR_S', (6, -13.2), 200), ('ATR_E', (43.2, 11.8), 0), ('COR_N', (-8.6, 9.0), 170), ('ATR_W', (-30, 13.4), 10))[k % 2::2] + (('ATR_E', (24.8, 12.9), 90),) * (k == 3): f = halls[nm]; blood(f.sub(x, y), 'blood_0', crnd.uniform(1.3, 1.8), turn); d = math.radians(turn); blood(f.sub(x + 1.7 * math.cos(d), y + 1.0 * math.sin(d)), 'drag', 2.4, turn); blood(f.sub(x - 1.0, y - .2), 'footprints', 1.7, turn + 180)
    for n, (c, f, W, D, key) in shops.items():                  # f: shop frame, x along the front
        big = D > 10; t = 0; m = 9 if big else 5
        while m and t < 160:
            t += 1; g = f.sub(crnd.uniform(.8, W - .8), crnd.uniform(1.4, D - .8), 0, 0)
            if clear(g, .34): (small(g) if crnd.random() < .6 else cloth_pile(g) if key in ('clothing', 'clothing2', 'kids') else [g.sub(crnd.uniform(-.3, .3), crnd.uniform(-.3, .3), 0, crnd.uniform(0, 90)).box((-.1, -.06, 0), (.1, .06, crnd.uniform(.08, .2)), crnd.choice(GOODS), '-z') for _ in range(3)]); m -= 1
        t = 0; big_one = 2 if big else 1
        while big_one and t < 120:                              # something large went over, never in the middle aisle
            t += 1; x = crnd.uniform(1.4, W - 1.4); y = crnd.uniform(2.6, D - 1)
            if abs(x - W / 2) < 2.0 or (big and 4.7 < y < 7.3): continue
            g = f.sub(x, y); w = g.P((0, -.8, 0)); q = Fr(g.c, w[0], w[1], g.o[2])
            if clear(g, .95) and clear(q, .75): (mannequin(Lay(f.sub(x, y, 0, crnd.uniform(-25, 25)), .17)) if key in ('clothing', 'clothing2', 'kids', 'shoes') else chair(f.sub(x, y, 0, crnd.uniform(0, 360)), RED, True) if key in ('cafe', 'burger', 'pizza', 'sushi', 'sweets') else shelf(Lay(f.sub(x - .7, y + .4), .02), 1.4, 1.5, .36, GRAPH, WHITE, 4)); big_one -= 1
