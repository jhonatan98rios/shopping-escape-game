"""Geometry buffers, local frames, colliders and furniture for the mall. Blender axes: Z up."""
import json, math, os, random, sys
STATE = sys.argv[sys.argv.index('--state') + 1] if '--state' in sys.argv else 'outbreak'      # before | outbreak
HERE = os.path.dirname(os.path.abspath(__file__))
ATLAS = json.load(open(os.path.join(HERE, 'atlas.json')))
PLAIN, PORC, CHECK, PLASTER, WOOD, METAL, CONC, CEILT, CERAM, SHUT, CARPET, SLAT, MARBLE, CARD, HAZ, TERR = range(16)
def S(h, layer=PLAIN, k=1): return (*[min(1, int(h[i:i+2], 16) / 255 * k) for i in (0, 2, 4)], layer)
def dim(c, k): return (c[0] * k, c[1] * k, c[2] * k, c[3])
rnd = random.Random(11)

class Chunk:
    """Quads: (4 points, colour, layer, material, uv). Materials: m map, g glass, e emissive (layer 1 = lamp), d decal (layer 1 = lit sign)."""
    def __init__(s, name): s.name, s.q = name, []
    def quad(s, p, col, mat='m', uv=None): s.q.append((p, col[:3], col[3], mat, uv))
    def rect(s, ax, pos, sign, a, b, col, mat='m'):
        (a0, a1), (b0, b1) = a, b
        if a1 - a0 < 1e-3 or b1 - b0 < 1e-3: return
        c = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        if ax == 'x': v = [(pos, u, w) for u, w in c]; fl = sign < 0
        elif ax == 'y': v = [(u, pos, w) for u, w in c]; fl = sign > 0
        else: v = [(u, w, pos) for u, w in c]; fl = sign < 0
        s.quad(v[::-1] if fl else v, col, mat)
    def wall(s, ax, pos, sign, a0, a1, z0, z1, ops=(), col=None, band=None):
        def r(a, b):
            if band and b[0] < z0 + band[0]: m = min(b[1], z0 + band[0]); s.rect(ax, pos, sign, a, (b[0], m), band[1]); b = (m, b[1])
            s.rect(ax, pos, sign, a, b, col)
        cur = a0
        for c, w, h in sorted(ops): r((cur, c - w / 2), (z0, z1)); r((c - w / 2, c + w / 2), (z0 + h, z1)); cur = c + w / 2
        r((cur, a1), (z0, z1))
    def jamb(s, ax, p0, p1, c, w, h, z, col, fl):
        a, b = c - w / 2, c + w / 2; o = 'y' if ax == 'x' else 'x'; R = lambda v: ((p0, p1), v) if ax == 'x' else (v, (p0, p1))
        for q, sg in ((a, 1), (b, -1)): s.rect(o, q, sg, (p0, p1), (z, z + h), col)
        s.rect('z', z + h, -1, *R((a, b)), col); s.rect('z', z, 1, *R((a, b)), fl)
    def plane(s, z, sign, area, col, layers=(), holes=()):
        """Horizontal surface made of non-overlapping rects. Later layers win. Rects are (x0, x1, y0, y1)."""
        rs = [area] + [l[0] for l in layers] + list(holes); cl = lambda v, a, b: min(b, max(a, v))
        xs = sorted({round(cl(v, area[0], area[1]), 3) for r in rs for v in r[:2]}); ys = sorted({round(cl(v, area[2], area[3]), 3) for r in rs for v in r[2:]})
        inside = lambda r, x, y: r[0] < x < r[1] and r[2] < y < r[3]
        for y0, y1 in zip(ys, ys[1:]):
            run = None
            for x0, x1 in list(zip(xs, xs[1:])) + [(None, None)]:
                c = None
                if x0 is not None:
                    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
                    if not any(inside(h, mx, my) for h in holes): c = next((l[1] for l in reversed(layers) if inside(l[0], mx, my)), col)
                if run and run[2] == c and c is not None: run[1] = x1; continue
                if run and run[2] is not None: s.rect('z', z, sign, (run[0], run[1]), (y0, y1), run[2])
                run = [x0, x1, c]

colliders, slopes, lamps, moons, interact, markers, glows = [], [], [], [], [], [], []
emergency = []                                # battery lights that stay on when the power fails
def solid(lo, hi, occ=False):
    if min(h - l for l, h in zip(lo, hi)) > 1e-3: colliders.append((*lo, *hi, int(occ)))
def wall_solid(ax, p0, p1, a0, a1, z0, z1, ops=()):
    def b(a, z): solid(*(((p0, a[0], z[0]), (p1, a[1], z[1])) if ax == 'x' else ((a[0], p0, z[0]), (a[1], p1, z[1]))), True)
    cur = a0
    for c, w, h in sorted(ops): b((cur, c - w / 2), (z0, z1)); b((c - w / 2, c + w / 2), (z0 + h, z1)); cur = c + w / 2
    b((cur, a1), (z0, z1))
def slope(ax, a0, a1, b0, b1, z0, z1, kind='walk', h=0):
    """Ramp whose top goes from z0 at a0 to z1 at a1 along ax; kind rail = slanted wall of height h."""
    if a0 > a1: a0, a1, z0, z1 = a1, a0, z1, z0
    slopes.append(dict(ax=ax, a=(a0, a1), b=(min(b0, b1), max(b0, b1)), z=(z0, z1), kind=kind, h=h))

class Fr:
    """Local frame: position plus rotation about z in degrees. Solids need multiples of 90."""
    def __init__(s, c, x=0, y=0, z=0, r=0):
        s.c, s.o, s.r = c, (x, y, z), r % 360; q = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}.get(s.r); s.cs, s.sn = q or (math.cos(math.radians(r)), math.sin(math.radians(r)))
    def P(s, p): return (s.o[0] + s.cs * p[0] - s.sn * p[1], s.o[1] + s.sn * p[0] + s.cs * p[1], s.o[2] + p[2])
    def V(s, v): return (s.cs * v[0] - s.sn * v[1], s.sn * v[0] + s.cs * v[1], v[2])
    def sub(s, x, y, z=0, r=0): return Fr(s.c, *s.P((x, y, z)), s.r + r)
    def quad(s, pts, col, mat='m', uv=None): s.c.quad([s.P(p) for p in pts], col, mat, uv)
    def face(s, ax, pos, sign, a, b, col, mat='m'):
        t = Chunk(''); t.rect(ax, pos, sign, a, b, col, mat); [s.quad(q[0], (*q[1], q[2]), q[3]) for q in t.q]
    def box(s, lo, hi, col, skip='', mat='m', sol=False, occ=False):
        for i, ax in enumerate('xyz'):
            o = [j for j in range(3) if j != i]
            for sg, pos in ((-1, lo[i]), (1, hi[i])):
                if ('-' if sg < 0 else '+') + ax not in skip: s.face(ax, pos, sg, (lo[o[0]], hi[o[0]]), (lo[o[1]], hi[o[1]]), col, mat)
        if sol: s.solid(lo, hi, occ)
    def cyl(s, x, y, z0, z1, r, col, n=8, r1=None, cap=True):
        r1 = r if r1 is None else r1; p = [(math.cos(2 * math.pi * (i + .5) / n), math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)]
        for i in range(n): (a, b), (c, d) = p[i], p[(i + 1) % n]; s.quad([(x + a*r, y + b*r, z0), (x + c*r, y + d*r, z0), (x + c*r1, y + d*r1, z1), (x + a*r1, y + b*r1, z1)], col)
        if cap and r1 > .01:
            for i in range(1, n - 1, 2): j = min(i + 2, n - 1); s.quad([(x + p[t][0]*r1, y + p[t][1]*r1, z1) for t in (0, i, i + 1, j)], col)
    def solid(s, lo, hi, occ=False):
        a, b = s.P(lo), s.P(hi); solid(tuple(map(min, a, b)), tuple(map(max, a, b)), occ)
    def decal(s, name, p, right, up, w, h=None, lit=0, off=.006, tint=(1, 1, 1)):
        """p = centre on the surface; right/up are unit vectors as the viewer sees them."""
        u0, v0, u1, v1, asp = ATLAS[name]; h = h or w / asp; R, U = s.V(right), s.V(up); n = (R[1]*U[2] - R[2]*U[1], R[2]*U[0] - R[0]*U[2], R[0]*U[1] - R[1]*U[0]); c = s.P(p)
        pt = lambda a, b: tuple(c[i] + R[i] * a * w / 2 + U[i] * b * h / 2 + n[i] * off for i in range(3))
        s.c.quad([pt(-1, -1), pt(1, -1), pt(1, 1), pt(-1, 1)], (*tint, lit), 'd', [(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
    # shorthand for a vertical sign facing -y / +y / +-x of this frame
    def sign(s, name, p, face, w, h=None, lit=0, off=.006): s.decal(name, p, {'-y': (1, 0, 0), '+y': (-1, 0, 0), '+x': (0, 1, 0), '-x': (0, -1, 0)}[face], (0, 0, 1), w, h, lit, off)
    def floor(s, name, p, w, h=None, lit=0): s.decal(name, p, (1, 0, 0), (0, 1, 0), w, h, lit)
    def lamp(s, x, y, z, sx, sy, power=1.0, bake=True):
        s.face('z', z, -1, (x - sx/2, x + sx/2), (y - sy/2, y + sy/2), (1, .95, .86, 1), 'e')
        if bake: lamps.append((*s.P((x, y, z - .03)), max(sx, .5), max(sy, .5), power))

def emergency_light(f, x, y, z, power=1.0):
    f.box((x - .2, y - .09, z), (x + .2, y + .09, z + .09), WHITE, '-z'); f.face('z', z, -1, (x - .19, x + .19), (y - .08, y + .08), (1, .32, .2, 2), 'e'); emergency.append((*f.P((x, y, z - .03)), .4, .2, power))

# ───────────────────────── palette ─────────────────────────
GRAPH, STEEL, BLACK, CREAM = S('2b2b33', METAL), S('9aa0a8', METAL), S('17171d'), S('e9e2d3', PLASTER)
WOODC, OAK, WHITE, RED = S('8a5a3a', WOOD), S('c49a6c', WOOD), S('ecebe6'), S('b3263a')
LEAF, CARDB, SOFA = S('4d7a45'), S('b98d5c', CARD), S('7a4a52')
GOODS = [S(h) for h in ('d8493a', 'e8b33c', '3d7fc4', '5cae5a', 'e07f3a', 'efe6d2', '8a5fa8')]

# ───────────────────────── furniture: origin on the floor, back against y = 0, front towards +y ─────────────────────────
def goods(f, x0, x1, y, z, d, hmax, p=.32):
    """Product blocks: long boxes, so shelves look stocked with few triangles."""
    x = x0 + .05
    while x < x1 - .3:
        w = min(rnd.uniform(.24, .6), x1 - x - .02)
        r, h, q, c = rnd.random(), rnd.uniform(.12, max(.14, hmax)), rnd.uniform(.6, .9), rnd.choice(GOODS)      # drawn either way, so both states share one layout
        if r < p + (.22 if STATE == 'outbreak' else .45): f.box((x, y, z), (x + w, y + d * q, z + h), c, '-z')
        x += w + rnd.uniform(.05, .5)
def shelf(f, w=2.0, h=2.0, d=.42, col=GRAPH, board=WHITE, n=4, back=True, p=.25):
    if back: f.box((0, 0, 0), (w, .03, h), col, '-z-y')
    else:
        for y in (0, d - .04): f.box((0, y, 0), (.04, y + .04, h), col, '-z'); f.box((w - .04, y, 0), (w, y + .04, h), col, '-z')
    if back: [f.box((x, .03, 0), (x + .03, d, h), col, '-z-y') for x in (0, w - .03)]
    for i in range(n): z = .1 + i * (h - .35) / max(1, n - 1); f.box((.04, .03 if back else 0, z - .035), (w - .04, d, z), board, '-x+x' + ('-y' if back else '')); goods(f, .05, w - .05, .04, z, d - .06, min(.34, (h - .35) / max(1, n - 1) - .08), p)
    f.solid((0, 0, 0), (w, d, h))
def gondola(f, w=3.0, h=1.4, col=GRAPH, board=WHITE, through=False, p=.22):
    """Free-standing, centred on y = 0. through = no centre panel: you can peek between the shelves."""
    d = .42
    if not through: f.box((0, -.02, 0), (w, .02, h), col, '-z')
    f.box((0, -d, 0), (w, d, .1), col, '-z')
    for x in (0, w - .05): f.box((x, -d, .1), (x + .05, d, h), col, '-z')
    n = max(2, round((h - .1) / .45))
    for i in range(1, n + 1): z = .1 + i * (h - .14) / n; f.box((.05, -d, z - .04), (w - .05, d, z), board, '-x+x')
    for i in range(n): z = .1 + i * (h - .14) / n; [goods(f, .06, w - .06, y, z, .32, .28, p) for y in (.05, -.38)]
    f.solid((0, -d, 0), (w, d, h))
def counter(f, w, d=.7, h=1.05, col=WOODC, top=GRAPH):
    f.box((0, 0, 0), (w, d, h - .05), col, '-z+z'); f.box((-.04, -.04, h - .05), (w + .04, d + .04, h), top); f.solid((-.04, -.04, 0), (w + .04, d + .04, h))
def register(f): f.box((-.2, -.18, 0), (.2, .18, .12), BLACK, '-z'); f.box((-.18, .02, .12), (.18, .06, .4), BLACK, '-z'); f.sign('screen', (0, .06, .27), '+y', .32, .2)
def rack(f, w=1.6):
    f.box((-w/2, -.02, 1.45), (w/2, .02, 1.49), STEEL)
    for x in (-w/2, w/2 - .04): f.box((x, -.02, .06), (x + .04, .02, 1.45), STEEL, '-z+z'); f.box((x, -.3, 0), (x + .04, .3, .06), STEEL, '-z')
    x = -w/2 + .12
    while x < w/2 - .1:
        if rnd.random() < .6: c = rnd.choice([S(h) for h in ('c9b8a4', '8a4f5e', '4f6a86', '59705c', '2e2e38', 'd0a24f')]); l = rnd.uniform(.7, .95); f.box((x, -.24, 1.42 - l), (x + .05, .24, 1.42), c)
        x += rnd.uniform(.09, .22)
    f.solid((-w/2, -.28, 0), (w/2, .28, 1.5))
def table(f, w=1.2, d=.8, h=.75, col=OAK, leg=GRAPH, sol=True):
    f.box((-w/2, -d/2, h - .05), (w/2, d/2, h), col)
    for x in (-w/2 + .04, w/2 - .1): [f.box((x, y, 0), (x + .06, y + .06, h - .05), leg, '-z+z') for y in (-d/2 + .04, d/2 - .1)]
    if sol: f.solid((-w/2, -d/2, 0), (w/2, d/2, h))
def plinth(f, w, d, h, col=WHITE): f.box((-w/2, -d/2, 0), (w/2, d/2, h), col, '-z'); f.solid((-w/2, -d/2, 0), (w/2, d/2, h))
def chair(f, col=RED, fallen=False):
    if fallen: f.box((-.2, -.2, .02), (.2, -.16, .46), col); f.box((-.2, -.6, .02), (.2, -.2, .06), col); [f.box((x, -.2, z), (x + .03, .22, z + .03), GRAPH) for x in (-.19, .16) for z in (.03, .42)]; return
    f.box((-.2, -.2, .42), (.2, .2, .46), col); f.box((-.2, -.2, .46), (.2, -.16, .88), col, '-z'); [f.box((x, y, 0), (x + .03, y + .03, .42), GRAPH, '-z+z') for x in (-.19, .16) for y in (-.19, .16)]
def dining(f, col=RED, n=4, food=True):
    f.cyl(0, 0, .72, .76, .42, OAK, 8); f.cyl(0, 0, 0, .72, .05, GRAPH, 6, cap=False); f.cyl(0, 0, 0, .04, .24, GRAPH, 6); f.solid((-.36, -.36, 0), (.36, .36, .76))
    if food:
        import outbreak; outbreak.tray(f.sub(.12, .1, .76, 25)); STATE == 'outbreak' and outbreak.crnd.random() < .5 and outbreak.tray(f.sub(-.7, .75, 0, 60), True)
    for i in range(n):
        a = 360 / n * i + rnd.uniform(-14, 14); g = f.sub(.66 * math.sin(math.radians(a)), -.66 * math.cos(math.radians(a)), 0, a + 0)
        r = rnd.random(); chair(g, col, STATE == 'outbreak' and r < .4)
def mannequin(f, col=S('e6ddd0'), cloth=None):
    cl = cloth or rnd.choice([S(h) for h in ('8a4f5e', '4f6a86', '2e2e38', 'd0a24f', '59705c')]); f.cyl(0, 0, 0, .03, .2, STEEL, 6)
    for x in (-.09, .09): f.cyl(x, 0, .03, .86, .055, dim(cl, .6), 5, .085, False)
    f.cyl(0, 0, .84, 1.12, .17, cl, 6, .13, False); f.cyl(0, 0, 1.12, 1.44, .13, cl, 6, .2); f.cyl(0, 0, 1.44, 1.53, .05, col, 5, None, False); f.cyl(0, 0, 1.52, 1.64, .07, col, 6, .11, False); f.cyl(0, 0, 1.64, 1.78, .11, col, 6, .06)
    for x in (-.23, .23): f.cyl(x, 0, .82, 1.42, .035, col, 5, .055)
def booth(f, w=1.2, d=1.3, col=OAK, curtain=S('8a2f3f'), opened=True):
    """Fitting room: three walls and a curtain. Good hiding place."""
    for x in (0, w - .05): f.box((x, 0, 0), (x + .05, d, 2.2), col, '-z', sol=True)
    f.box((0, d - .03, 2.05), (w, d, 2.12), STEEL); f.sign('screen', (w/2, .012, 1.2), '+y', .5, 1.4)
    a, b = (.06, .32) if opened else (.06, w - .06); n = 4
    for i in range(n): x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; y0, y1 = (d - .02, d - .08) if i % 2 else (d - .08, d - .02); [f.quad(q, curtain) for q in ([(x1, y1, .15), (x0, y0, .15), (x0, y0, 2.05), (x1, y1, 2.05)], [(x0, y0, .15), (x1, y1, .15), (x1, y1, 2.05), (x0, y0, 2.05)])]
    if not opened: f.solid((0, d - .1, 0), (w, d, 2.2))
    markers.append(('hiding', f.P((w/2, d/2, 0))))
def wardrobe(f, w=1.4, d=.65, h=2.1, col=WOODC, opened=False):
    f.box((0, 0, 0), (w, .03, h), col, '-z-y'); f.box((0, .03, 0), (.04, d, h), col, '-z'); f.box((w - .04, .03, 0), (w, d, h), col, '-z'); f.box((0, 0, h), (w, d, h + .04), col); f.box((.04, .03, 0), (w - .04, d, .08), col, '-z')
    if opened: f.solid((0, 0, 0), (w, .04, h)); f.solid((0, 0, 0), (.05, d, h)); f.solid((w - .05, 0, 0), (w, d, h)); f.box((-.03, d, .05), (.01, d + w/2, h), dim(col, .9)); markers.append(('hiding', f.P((w/2, d/2, 0))))
    else: f.box((.02, d, .05), (w/2 - .005, d + .03, h), dim(col, 1.1)); f.box((w/2 + .005, d, .05), (w - .02, d + .03, h), dim(col, 1.1)); [f.box((x, d + .03, 1), (x + .02, d + .05, 1.2), STEEL) for x in (w/2 - .06, w/2 + .04)]; f.solid((0, 0, 0), (w, d + .03, h))
def bed(f, col=S('6f86a0')): f.box((-.8, 0, 0), (.8, .08, 1.0), WOODC, '-z'); f.box((-.8, .08, .12), (.8, 2.05, .3), WOODC); f.box((-.77, .1, .3), (.77, 2.02, .52), WHITE, '-z'); f.box((-.79, .75, .3), (.79, 2.04, .55), col, '-z'); [f.box((x, .16, .52), (x + .6, .5, .64), WHITE, '-z') for x in (-.7, .1)]; f.solid((-.8, 0, 0), (.8, 2.05, .56))
def sofa(f, w=2.0, col=SOFA): f.box((0, 0, .08), (w, .85, .42), col); f.box((0, 0, .42), (w, .22, .85), col, '-z'); [f.box((x, 0, .42), (x + .2, .85, .62), col, '-z') for x in (0, w - .2)]; f.solid((0, 0, 0), (w, .85, .8))
def fridge(f, w=2.0): f.box((0, 0, 0), (w, .7, 2.05), S('dfe3e6', METAL), '-z-y'); f.box((.06, .7, .2), (w - .06, .705, 1.8), BLACK, '-y'); [f.box((.08, .71, z), (w - .08, .715, z + .03), STEEL, '-y') for z in (.55, .9, 1.25, 1.55)]; f.box((w/2 - .02, .7, .2), (w/2 + .02, .74, 1.8), STEEL); f.solid((0, 0, 0), (w, .74, 2.05))
def arcade(f):
    c = rnd.choice([S('3a2470'), S('1f3f78'), S('8a2340'), S('20242e')]); f.box((0, 0, 0), (.7, .55, 1.0), c, '-z'); f.box((0, 0, 1.0), (.7, .32, 1.55), c, '-z+z'); f.box((0, 0, 1.55), (.7, .5, 1.85), dim(c, 1.3)); f.box((.03, .55, .82), (.67, .78, .92), BLACK)
    f.sign('screen', (.35, .32, 1.28), '+y', .58, .46); f.sign('arcade_panel', (.35, .5, 1.7), '+y', .6, .26, 1); f.cyl(.2, .68, .92, 1.0, .02, RED, 5); [f.box((x, .64, .92), (x + .04, .68, .935), GOODS[i]) for i, x in enumerate((.36, .44, .52))]; f.solid((0, 0, 0), (.7, .72, 1.85))
def plant(f, r=.4, h=1.7, pot=S('d8d2c4', TERR), sol=True):
    f.box((-r, -r, 0), (r, r, .55), pot, '-z'); f.box((-r + .06, -r + .06, .5), (r - .06, r - .06, .51), S('3a2c22'), '-z-x+x-y+y')
    for i in range(9):
        a = i * 2.4; ca, sa = math.cos(a), math.sin(a); t = h * (.72 + .07 * (i % 5)); w = .1
        for q in ([(ca*.05 + sa*w*.3, sa*.05 - ca*w*.3, .5), (ca*.05 - sa*w*.3, sa*.05 + ca*w*.3, .5), (ca*r*.8 - sa*w, sa*r*.8 + ca*w, t), (ca*r*.8 + sa*w, sa*r*.8 - ca*w, t)], [(ca*r*.8 + sa*w, sa*r*.8 - ca*w, t), (ca*r*.8 - sa*w, sa*r*.8 + ca*w, t), (ca*r*1.5, sa*r*1.5, t * .86), (ca*r*1.5, sa*r*1.5, t * .86)]): f.quad(q, LEAF); f.quad(q[::-1], dim(LEAF, .8))
    if sol: f.solid((-r, -r, 0), (r, r, 1.0))
def bench(f, w=2.0): f.box((-w/2, -.28, .4), (w/2, .28, .46), OAK); [f.box((x, -.24, 0), (x + .1, .24, .4), GRAPH, '-z+z') for x in (-w/2 + .2, w/2 - .3)]; f.solid((-w/2, -.28, 0), (w/2, .28, .46))
def bin_(f): f.box((-.22, -.22, 0), (.22, .22, .85), GRAPH, '-z'); f.box((-.14, .22, .62), (.14, .225, .76), BLACK, '-y'); f.solid((-.22, -.22, 0), (.22, .22, .85))
def totem(f):
    f.box((-.5, -.12, 0), (.5, .12, 2.1), GRAPH, '-z'); [f.sign('directory', (0, s * .12, 1.25), n, .86, 1.29) for s, n in ((-1, '-y'), (1, '+y'))]; f.solid((-.5, -.12, 0), (.5, .12, 2.1))
def vending(f): f.box((0, 0, 0), (.95, .8, 1.85), rnd.choice([S('b0303a', METAL), S('2a5f9a', METAL)]), '-z'); f.sign('vending', (.42, .8, 1.02), '+y', .72, 1.44); f.solid((0, 0, 0), (.95, .8, 1.85))
def atm(f): f.box((0, 0, 0), (.7, .5, 1.6), S('e6b422', METAL), '-z'); f.box((.08, .5, .75), (.62, .62, .85), GRAPH); f.sign('screen', (.35, .5, 1.12), '+y', .46, .34); f.solid((0, 0, 0), (.7, .6, 1.6))
def boxes(f, n=3):
    for i in range(n): w, d, h = rnd.uniform(.35, .55), rnd.uniform(.3, .45), rnd.uniform(.25, .45); x = (i % 2) * .5 - .25; z = 0 if i < 2 else .4; g = f.sub(x, 0, z, rnd.choice((0, 0, 0)) + rnd.uniform(-8, 8)); g.box((-w/2, -d/2, 0), (w/2, d/2, h if i >= 2 else .4), CARDB, '-z')
    f.solid((-.5, -.25, 0), (.5, .25, .42 if n < 3 else .8)) if f.r % 90 == 0 else None
def cart(f): [f.box(a, b, STEEL) for a, b in (((-.25, -.4, .35), (.25, .4, .38)), ((-.25, -.4, .38), (-.23, .4, .85)), ((.23, -.4, .38), (.25, .4, .85)), ((-.25, -.4, .38), (.25, -.38, .85)), ((-.25, .38, .38), (.25, .4, .85)), ((-.25, .5, .95), (.25, .54, .99)))]; [f.cyl(x, y, 0, .35, .02, GRAPH, 4, None, False) for x in (-.2, .2) for y in (-.34, .34)]
def lockers(f, n=4):
    for i in range(n): x = i * .4; f.box((x, 0, 0), (x + .4, .45, 1.9), S('5f7a86', METAL, .92 + .1 * (i % 2)), '-z-y'); [f.box((x + .08, .45, z), (x + .32, .452, z + .02), BLACK, '-y') for z in (1.6, 1.66, 1.72)]; f.box((x + .32, .45, .95), (x + .35, .47, 1.1), STEEL, '-y')
    f.solid((0, 0, 0), (n * .4, .47, 1.9))
def fire_box(f, z=1.0): f.box((-.3, 0, z), (.3, .18, z + .75), RED, '-y'); f.box((-.24, .18, z + .06), (.24, .185, z + .69), S('d8dde0'), '-y')
def kiosk(f, key, col):
    """Island kiosk 3 x 2.2 with roof. The counter ring has a gap at the back: crouch inside to hide."""
    for lo, hi in (((-1.5, -1.1, 0), (1.5, -.65, 1.05)), ((-1.5, -.65, 0), (-1.05, 1.1, 1.05)), ((1.05, -.65, 0), (1.5, 1.1, 1.05)), ((-1.05, .65, 0), (-.1, 1.1, 1.05))): f.box(lo, hi, col, '-z', sol=True)
    for x in (-1.45, 1.37): [f.box((x, y, 1.05), (x + .08, y + .08, 2.5), GRAPH, '-z') for y in (-1.05, .97)]; f.solid((x, -1.05, 1.05), (x + .08, -.97, 2.5)); f.solid((x, .97, 1.05), (x + .08, 1.05, 2.5))
    f.box((-1.6, -1.2, 2.5), (1.6, 1.2, 2.95), dim(col, .7)); [f.sign('shop_' + key, (0, s * 1.2, 2.725), n, 2.0, .39, 1) for s, n in ((-1, '-y'), (1, '+y'))]; register(f.sub(-.6, -.88, 1.05, 0)); f.lamp(0, 0, 2.49, 1.4, .5, .3, False); markers.append(('hiding', f.P((0, 0, 0))))
def wet_sign(f): [f.quad(q, S('f0c832')) for q in ([(-.15, -.16, 0), (.15, -.16, 0), (.12, 0, .6), (-.12, 0, .6)], [(.15, .16, 0), (-.15, .16, 0), (-.12, 0, .6), (.12, 0, .6)])]
def hang_sign(f, name, z=3.55):
    """Double-sided wayfinding board, hung from the ceiling, facing +-x."""
    f.box((-.06, -1.0, z), (.06, 1.0, z + .69), GRAPH); [f.sign(name, (s * .06, 0, z + .345), n, 1.94, .66, 1) for s, n in ((-1, '-x'), (1, '+x'))]; [f.box((-.015, y, z + .69), (.015, y + .03, 6.1), GRAPH, '-z+z') for y in (-.8, .8)]
