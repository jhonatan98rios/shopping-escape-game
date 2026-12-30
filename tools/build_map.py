"""Builds the horror-game mall: shopping_v2.blend, one GLB per storey, kit.glb and layout.json.

Usage: blender -b --factory-startup --python tools/build_map.py
Blender is Z-up. Everything written to layout.json is converted to three.js (Y-up).
"""
import bpy, json, math, os, random, struct
from mathutils import Matrix, Vector, Quaternion

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'models', 'v2')
BLEND = os.path.join(ROOT, 'models', 'shopping_v2.blend')
os.makedirs(OUT, exist_ok=True)

H = 6.4            # storey height
CEIL, SHOP_CEIL, SERV_CEIL = 6.1, 5.2, 3.2
FLOORS = 4
VOID = (27.0, 40.0, 7.0)          # |x| from, |x| to, |y|
T = .15                           # half thickness of inner walls

def hexc(h): return tuple(int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
C = {k: hexc(v) for k, v in dict(
    floor='8d8a94', floor2='6f6c78', ceil='4a4854', slab='b9b5ad', wall='a7a19a', metal='23232b', dark='15151c',
    serv='6d7468', serv2='474d45', servfloor='55575a', column='9a948c', rail='2b2b33', wood='7a5236',
    exit='2fe07a', sky='27406e', white='d9d6cc', step='3a3a44', stepedge='d8b23a').items()}
ACCENT = [hexc(h) for h in ('b3263a', '1f8a8c', 'd08a24', '7a4bb0')]     # one colour per storey: wayfinding

SHOPS = [  # type, label, colour, product style, battery weight
    ('electronics', 'VOLTZ', '2f6fd0', 'electronics', 1.0), ('grocery', 'MERCADINHO SOL', 'd9a441', 'boxes', .6),
    ('clothing', 'TRAMA', 'b56a8a', 'clothing', 0), ('toys', 'PIPOCA TOYS', 'e0633a', 'boxes', .8),
    ('pharmacy', 'VIDA+', '3fa86b', 'jars', .3), ('bookstore', 'PAGINA 9', '8a6a4a', 'books', .1),
    ('hardware', 'PARAFUSO', '7d8894', 'jars', .8), ('sports', 'ARENA', '4aa3c7', 'boxes', .2),
    ('pet', 'FOCINHO', '9bbf4d', 'boxes', .1), ('games', 'PIXEL', '7b4fd6', 'electronics', .9),
    ('perfumery', 'AURA', 'c98bb8', 'bottles', 0), ('shoes', 'PASSO', 'a8744a', 'boxes', 0),
    ('stationery', 'RABISCO', 'e3c04a', 'books', .4), ('phones', 'SINAL', '3cc0c0', 'electronics', .9),
    ('drinks', 'ADEGA 3', '7c2f45', 'bottles', 0), ('bedding', 'NINHO', 'b9a68c', 'clothing', 0),
    ('decor', 'CASA LUA', '8f9f7a', 'jars', .2), ('optician', 'FOCO', '5f8fb0', 'jars', .1),
    ('music', 'VINIL', 'c24d5e', 'books', .5), ('kids', 'CIRANDA', 'e08fa0', 'clothing', .3),
    ('housewares', 'TEM TUDO', 'd47a2c', 'boxes', .7), ('cafe', 'GRAO', '6e4a34', 'jars', 0),
    ('watches', 'TIC', 'b8a050', 'electronics', .7)]

# ───────────────────────── geometry buffers ─────────────────────────
class Chunk:
    def __init__(s, name): s.name, s.q = name, []
    def quad(s, pts, col, mat='M_Map'): s.q.append((pts, col, mat))
    def rect(s, ax, pos, sign, a, b, col, mat='M_Map'):
        """Rectangle on the plane axis=pos facing sign. a,b = ranges on the other two axes, in xyz order."""
        (a0, a1), (b0, b1) = a, b
        if a1 - a0 < 1e-4 or b1 - b0 < 1e-4: return
        p = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        if ax == 'x': v = [(pos, u, w) for u, w in p]; flip = sign < 0
        elif ax == 'y': v = [(u, pos, w) for u, w in p]; flip = sign > 0
        else: v = [(u, w, pos) for u, w in p]; flip = sign < 0
        s.quad(v[::-1] if flip else v, col, mat)
    def box(s, lo, hi, col, mat='M_Map', skip=''):
        for i, ax in enumerate('xyz'):
            o = [j for j in range(3) if j != i]
            for sg, pos in ((-1, lo[i]), (1, hi[i])):
                if ('-' if sg < 0 else '+') + ax in skip: continue
                s.rect(ax, pos, sg, (lo[o[0]], hi[o[0]]), (lo[o[1]], hi[o[1]]), col, mat)
    def wall(s, ax, pos, sign, a0, a1, z0, z1, ops=(), col=C['wall'], band=None):
        """Wall face with openings [(centre, width, height)]; band = (height, colour) paints the lower part."""
        def r(a, b):
            if band and b[0] < z0 + band[0]:
                m = min(b[1], z0 + band[0])
                s.rect(ax, pos, sign, a, (b[0], m), band[1]); b = (m, b[1])
            s.rect(ax, pos, sign, a, b, col)
        cur = a0
        for c, w, h in sorted(ops):
            r((cur, c - w / 2), (z0, z1)); r((c - w / 2, c + w / 2), (z0 + h, z1)); cur = c + w / 2
        r((cur, a1), (z0, z1))
    def jamb(s, ax, p0, p1, c, w, h, z, col=C['metal']):
        """Inside faces of a doorway cut through a wall going from p0 to p1."""
        a, b = c - w / 2, c + w / 2
        if ax == 'x':
            s.rect('y', a, 1, (p0, p1), (z, z + h), col); s.rect('y', b, -1, (p0, p1), (z, z + h), col)
            s.rect('z', z + h, -1, (p0, p1), (a, b), col); s.rect('z', z, 1, (p0, p1), (a, b), C['floor2'])
        else:
            s.rect('x', a, 1, (p0, p1), (z, z + h), col); s.rect('x', b, -1, (p0, p1), (z, z + h), col)
            s.rect('z', z + h, -1, (a, b), (p0, p1), col); s.rect('z', z, 1, (a, b), (p0, p1), C['floor2'])
    def prism(s, prof, y0, y1, col, mat='M_Map'):
        """Convex xz profile (counter-clockwise seen from -y) extruded along y."""
        n = len(prof)
        s.quad([(x, y0, z) for x, z in prof], col, mat); s.quad([(x, y1, z) for x, z in prof][::-1], col, mat)
        for i in range(n):
            (xa, za), (xb, zb) = prof[i], prof[(i + 1) % n]
            s.quad([(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)], col, mat)

chunks, cells, colliders, instances, doors, lights, markers = {}, {}, [], [], [], [], []
def ch(name): return chunks.setdefault(name, Chunk(name))
def cell(name, k, kind, lo, hi, **kw): cells[name] = dict(k=k, kind=kind, lo=lo, hi=hi, **kw); return ch(name)

def solid(k, lo, hi, occ=True, tag='wall'):
    if min(h - l for l, h in zip(lo, hi)) < 1e-4: return
    c = [(l + h) / 2 for l, h in zip(lo, hi)]
    colliders.append(dict(k=k, c=c, h=[(h - l) / 2 for l, h in zip(lo, hi)], q=None, occ=occ, tag=tag))
def slanted(k, p0, p1, width, thick, tag, occ=False, lift=0):
    """Oriented box whose TOP face runs from p0 to p1 (centre line)."""
    a, b = Vector(p0), Vector(p1); d = b - a; L = d.length; X = d.normalized()
    Y = Vector((0, 0, 1)).cross(X).normalized(); Z = X.cross(Y)
    q = Matrix((X, Y, Z)).transposed().to_quaternion()
    colliders.append(dict(k=k, c=list((a + b) / 2 + Z * (lift - thick / 2)), h=[L / 2, width / 2, thick / 2], q=q, occ=occ, tag=tag))
def wall_solid(k, ax, p0, p1, a0, a1, z0, z1, ops=()):
    def b(a, z):
        lo, hi = ((p0, a[0], z[0]), (p1, a[1], z[1])) if ax == 'x' else ((a[0], p0, z[0]), (a[1], p1, z[1]))
        solid(k, lo, hi)
    cur = a0
    for c, w, h in sorted(ops):
        b((cur, c - w / 2), (z0, z1)); b((c - w / 2, c + w / 2), (z0 + h, z1)); cur = c + w / 2
    b((cur, a1), (z0, z1))
def inst(m, c, p, r=0, **kw): instances.append(dict(m=m, c=c, p=list(p), r=r, **kw))

# ───────────────────────── shops ─────────────────────────
DOOR = (1.6, 2.4)
def shop(k, n, x0, x1, front, d, depth, lat_l, lat_r, back):
    """d: depth direction in y. lat_l/lat_r: side passages. back: x of the back door or None."""
    z = k * H; W = x1 - x0; name = f'P{k+1}_SHOP_{n:02d}'
    typ, label, colr, style, bat = SHOPS[(n - 1 + k * 7) % 23]; acc = hexc(colr)
    yb = front + d * depth; ylo, yhi = sorted((front, yb)); fi = front + d * .08
    y0, y1 = sorted((fi, yb - d * T)); a, b = x0 + T, x1 - T; big = depth > 10
    c = cell(name, k, 'shop', (x0, ylo, z), (x1, yhi, z + SHOP_CEIL), type=typ, label=label, batteries=bat)
    light = tuple(.55 * v + .45 * w for v, w in zip(C['wall'], acc)); band = (1.0, tuple(v * .55 for v in acc))
    c.rect('z', z, 1, (a, b), (y0, y1), tuple(v * .8 for v in C['floor'])); c.rect('z', z + SHOP_CEIL, -1, (a, b), (y0, y1), C['ceil'])
    latc = front + d * (depth / 2); lop = [(latc, 1.8, 2.4)]
    c.wall('x', a, 1, y0, y1, z, z + SHOP_CEIL, lop if lat_l else (), light, band)
    c.wall('x', b, -1, y0, y1, z, z + SHOP_CEIL, lop if lat_r else (), light, band)
    bop = [(back, *DOOR)] if back is not None else []
    c.wall('y', yb - d * T, -d, a, b, z, z + SHOP_CEIL, bop, acc, band)
    if lat_r:
        c.jamb('x', x1 - T, x1 + T, latc, 1.8, 2.4, z)
        doors.append(dict(id=f'{name}_PASSAGE', type='passage', m=None, k=k, p=(x1, latc, z), r=math.pi / 2, w=1.8, a=name, b=f'P{k+1}_SHOP_{n+1:02d}'))
    # storefront
    f = ch(name + '_FAC0'); g = ch(name + '_FAC1'); mid = (x0 + x1) / 2; ow = 3.2 if big else 2.8; oh = 3.5
    dl, dr = mid - ow / 2, mid + ow / 2; ya, yc = front - .07, front + .07; M = C['metal']
    for px in (x0 + .08, dl - .06, dr + .06, x1 - .08): f.box((px - .06, ya, z), (px + .06, yc, z + SHOP_CEIL), M, skip='-z+z')
    f.box((x0, ya, z + 5.03), (x1, yc, z + 5.2), M, skip='-x+x+z'); f.box((dl, ya, z + oh), (dr, yc, z + oh + .12), M, skip='-x+x')
    for r0, r1, z0 in ((x0 + .12, dl - .12, 0), (dr + .12, x1 - .12, 0), (dl, dr, oh + .12)):
        f.rect('y', front, -1, (r0, r1), (z + z0, z + 5.03), C['white'], 'M_Glass')
    A = ACCENT[k]; yo = front - d * .4
    lo, hi = sorted((front, yo))
    for t, det in ((f, True), (g, False)):
        t.rect('y', yo, -d, (x0, x1), (z + 5.2, z + CEIL), A)
        t.rect('y', yo - d * .03, -d, (mid - 2, mid + 2), (z + 5.35, z + 5.95), acc)
        if not big:                                             # island: the sign band is seen from the side
            for px, sg in ((x0, -1), (x1, 1)): t.rect('x', px, sg, (lo, hi), (z + 5.2, z + CEIL), A)
        if det: t.rect('z', z + 5.2, -1, (x0, x1), (lo, hi), tuple(v * .6 for v in A))
    g.rect('y', front, -d, (x0, x1), (z, z + 5.2), C['dark'])
    cells[name]['sign'] = dict(p=(mid, yo - d * .04, z + 5.65), w=4.0, h=.6, n=-d)
    solid(k, (x0, front - .08, z), (dl, front + .08, z + 5.2), False, 'glass'); solid(k, (dr, front - .08, z), (x1, front + .08, z + 5.2), False, 'glass')
    solid(k, (dl, front - .08, z + oh), (dr, front + .08, z + 5.2), False, 'glass'); solid(k, (x0, front - .08, z + 5.2), (x1, front + .08, z + H - .3))
    mall = ('P%d_CORR_' % (k + 1)) + ('N' if front > 0 else 'S')
    doors.append(dict(id=f'{name}_SHUTTER', type='shutter', m='roller_shutter', k=k, p=(mid, front, z), r=0, w=ow, a=name, b=mall))
    # furniture: u across, v deep
    P = lambda u, v: (x0 + u, front + d * v, z)
    faceL, faceR, faceB = -math.pi / 2, math.pi / 2, (0 if d < 0 else math.pi)
    def shelf(u, v, r, m='wall_shelf'): inst(m, name, P(u, v), r, load=style, v=random.random())
    def block(u0, u1, v0, v1, h):
        ys = sorted((front + d * v0, front + d * v1)); solid(k, (x0 + u0, ys[0], z), (x0 + u1, ys[1], z + h), False, 'furniture')
    if big:
        for v0 in (.9, 6.95):                                   # runs share one collider: nothing to snag on
            for v in (v0 + 1, v0 + 3): shelf(T, v, faceL); shelf(W - T, v, faceR)
            block(T, T + .45, v0, v0 + 4, 2.2); block(W - T - .45, W - T, v0, v0 + 4, 2.2)
        for u in (W / 2 - 2.4, W / 2 + 2.4): shelf(u, depth - T, faceB); block(u - 1, u + 1, depth - T - .45, depth - T, 2.2)
        for u, v in ((W/2 - 1.9, 3.4), (W/2 + 1.9, 3.4), (W/2 - 1.9, 8.6)):
            shelf(u, v, math.pi / 2, 'gondola'); block(u - .4, u + .4, v - 1, v + 1, 1.5)
        inst('counter', name, P(W/2 + 1.9, 8.6), math.pi / 2); block(W/2 + 1.5, W/2 + 2.3, 7.4, 9.8, 1.05)
    else:
        for v in (1.9, 3.9): shelf(W - T, v, faceR)
        block(W - T - .45, W - T, .9, 4.9, 2.2)
        shelf(T, 1.6, faceL); block(T, T + .45, .6, 2.6, 2.2)
        inst('counter', name, P(T + .4, 4.0), math.pi / 2); block(T, T + .8, 2.8, 5.2, 1.05)
        for u in ((W/2 - 1.9, W/2 + 1.9) if W > 9 else (W/2 + 1.3,)):
            shelf(u, 2.9, math.pi / 2, 'gondola'); block(u - .4, u + .4, 1.9, 3.9, 1.5)
    return name

def side_wall_solids(k, x, y0, y1, ops, thick=T): wall_solid(k, 'x', x - thick, x + thick, y0, y1, k * H, (k + 1) * H - .3, ops)

def build_shops(k):
    z = k * H; odd = k % 2
    lat = {1, 3, 5} if odd else {0, 2, 4, 6}                    # passage between shop i and i+1
    backs = {0, 2, 5, 7} if odd else {1, 3, 4, 6}
    w = 11.25
    for s, (front, d) in enumerate(((15, 1), (-15, -1))):
        bx = []
        for i in range(8):
            x0 = -45 + i * w; bk = x0 + w / 2 if i in backs else None
            if bk is not None: bx.append(bk)
            nm = shop(k, 1 + s * 8 + i, x0, x0 + w, front, d, 12, i - 1 in lat, i in lat, bk)
            if bk is not None:
                sv = f'P{k+1}_SERV_{"N" if d > 0 else "S"}{min(2, max(0, int((bk + 45) // 30)))}'
                doors.append(dict(id=nm + '_BACK', type='service', m='service_door', k=k, p=(bk, d * (27 + T), z), r=0 if d > 0 else math.pi, w=DOOR[0], a=nm, b=sv))
        ya, yb = sorted((d * 15.0, d * 27.0))
        for i in range(9):
            side_wall_solids(k, -45 + i * w, ya, yb, [(d * 21, 1.8, 2.4)] if i - 1 in lat else ())
        wall_solid(k, 'y', d * 27 - T, d * 27 + T, -45, 45, z, z + H - .3, [(b, *DOOR) for b in bx])
        yield d, bx
    links = [-10.5, -2.7, 2.7, 10.5]
    n = 17
    for i in range(4): shop(k, n, -16 + 8 * i, -8 + 8 * i, -7, 1, 7, False, False, links[i]); n += 1
    ww = 32 / 3
    for i in range(3):                                          # the middle north shop has two back doors
        shop(k, n, -16 + ww * i, -16 + ww * (i + 1), 7, -1, 7, False, False, (links[0], None, links[3])[i]); n += 1
    mid = chunks[f'P{k+1}_SHOP_22']; acc = hexc(SHOPS[(21 + k * 7) % 23][2])
    mid.q = [q for q in mid.q if not all(abs(p[1] - T) < 1e-6 for p in q[0])]
    mid.wall('y', T, 1, -16 + ww + T, -16 + 2 * ww - T, z, z + SHOP_CEIL, [(links[1], *DOOR), (links[2], *DOOR)], acc, (1.0, tuple(v * .55 for v in acc)))
    for i, l in enumerate(links):
        s_, n_ = f'P{k+1}_SHOP_{17+i}', f'P{k+1}_SHOP_{(21, 22, 22, 23)[i]}'
        chunks[s_].jamb('y', -T, T, l, *DOOR, z)
        doors.append(dict(id=s_ + '_BACK', type='passage', m=None, k=k, p=(l, 0, z), r=0, w=DOOR[0], a=s_, b=n_))
    wall_solid(k, 'y', -T, T, -16, 16, z, z + H - .3, [(l, *DOOR) for l in links])
    for i in range(1, 4): side_wall_solids(k, -16 + 8 * i, -7, -T, ())
    for i in range(1, 3): side_wall_solids(k, -16 + ww * i, T, 7, ())
    for s in (-1, 1): solid(k, (min(s*16, s*(16-T)), -7, z), (max(s*16, s*(16-T)), 7, z + H - .3))

# ───────────────────────── mall corridors, atria, service ring ─────────────────────────
def ring(c, z, sign, xa, xb, y, hole, col):
    x0, x1, hy = hole
    for r in (((xa, x0), (-y, y)), ((x1, xb), (-y, y)), ((x0, x1), (-y, -hy)), ((x0, x1), (hy, y))): c.rect('z', z, sign, *r, col)

def esc_y(s, k): return (4.7 if k % 2 == 0 else -4.7) * (-s)       # west (-1) starts at +y, east at -y

def build_floor(k):
    z = k * H; p = f'P{k+1}_'; A = ACCENT[k]; serv = dict(build_shops(k))
    for nm, y0, y1 in (('CORR_N', 7, 15), ('CORR_S', -15, -7)):
        c = cell(p + nm, k, 'corridor', (-16, y0, z), (16, y1, z + CEIL))
        c.rect('z', z, 1, (-16, 16), (y0, y1), C['floor']); c.rect('z', z + CEIL, -1, (-16, 16), (y0, y1), C['ceil'])
        my = (y0 + y1) / 2; c.rect('z', z + .004, 1, (-16, 16), (my - .12, my + .12), A)
    for s, nm in ((-1, 'ATRIUM_W'), (1, 'ATRIUM_E')):
        xa, xb = sorted((s * 16, s * 45)); vx = tuple(sorted((s * VOID[0], s * VOID[1]))); hole = (*vx, VOID[2]); vy = VOID[2]
        c = cell(p + nm, k, 'atrium', (xa, -15, z), (xb, 15, z + H))
        if k: ring(c, z, 1, xa, xb, 15, hole, C['floor'])
        else: c.rect('z', z, 1, (xa, xb), (-15, 15), C['floor'])
        ring(c, z + CEIL, -1, xa, xb, 15, hole, C['ceil'])
        for y in (-11, 11): c.rect('z', z + .004, 1, (xa, xb), (y - .12, y + .12), A)
        ops = [(-11, 2.4, 2.4), (11, 2.4, 2.4)]
        c.wall('x', s * (45 - T), -s, -15, 15, z, z + CEIL, ops, C['wall'], (1.0, tuple(v * .6 for v in A)))
        c.wall('x', s * 16, s, -7, 7, z, z + CEIL, (), C['wall'], (1.0, tuple(v * .6 for v in A)))
        wall_solid(k, 'x', s * 45 - T, s * 45 + T, -15, 15, z, z + H - .3, ops)
        def edge(t, z0, z1, col):
            t.rect('x', vx[0], 1, (-vy, vy), (z0, z1), col); t.rect('x', vx[1], -1, (-vy, vy), (z0, z1), col)
            t.rect('y', -vy, 1, vx, (z0, z1), col); t.rect('y', vy, -1, vx, (z0, z1), col)
        if k:
            edge(c, z - .3, z, A)
            gaps = {s * VOID[1]: esc_y(s, k - 1)}
            if k < FLOORS - 1: gaps[s * VOID[0]] = esc_y(s, k)
            def rail(ax, pos, a, b):
                q = (lambda u, w, zz: (u, w, zz)) if ax == 'x' else (lambda u, w, zz: (w, u, zz))
                c.rect(ax, pos, 1, (a, b), (z + .1, z + 1.03), C['white'], 'M_Glass')
                c.box(q(pos - .05, a, z + 1.03), q(pos + .05, b, z + 1.1), C['rail'])
                c.box(q(pos - .04, a, z), q(pos + .04, b, z + .1), C['rail'], skip='-z')
                solid(k, q(pos - .07, a, z), q(pos + .07, b, z + 1.1), False, 'railing')
            for x in vx:
                gy = gaps.get(x)
                if gy is None: rail('x', x, -vy, vy)
                else: rail('x', x, -vy, gy - 1.1); rail('x', x, gy + 1.1, vy)
            for y in (-vy, vy): rail('y', y, *vx)
        if k == FLOORS - 1:                                     # skylight: the only outside light
            edge(c, z + CEIL, z + H, C['slab']); c.rect('z', z + H, -1, vx, (-vy, vy), C['sky'], 'M_Emissive')
            for i in range(1, 4): x = vx[0] + i * 3.25; c.box((x - .08, -vy, z + 6.2), (x + .08, vy, z + H), C['metal'], skip='+z-y+y')
            for i in range(1, 3): y = -vy + i * 14 / 3; c.box((vx[0], y - .08, z + 6.22), (vx[1], y + .08, z + H), C['metal'], skip='+z-x+x')
            lights.append(dict(type='moonlight', c=p + nm, p=((vx[0]+vx[1])/2, 0, z + H - .2), color='#6f8fd0', range=30))
        for y in (-7, 7):
            x = s * 21.5; c.box((x - .4, y - .4, z), (x + .4, y + .4, z + CEIL), C['column'], skip='-z+z')
            solid(k, (x - .4, y - .4, z), (x + .4, y + .4, z + CEIL), True, 'column')
        for y in (-3.2, 3.2):
            inst('bench', p + nm, (s * 21.5, y, z), math.pi / 2); solid(k, (s*21.5 - .3, y - 1, z), (s*21.5 + .3, y + 1, z + .45), False, 'furniture')
        inst('planter', p + nm, (s * 21.5, 0, z)); solid(k, (s*21.5 - .5, -.5, z), (s*21.5 + .5, .5, z + 1.0), False, 'furniture')
        # end hall
        e = 'W' if s < 0 else 'E'; hn = p + 'HALL_' + e; x0, x1 = 45 + T, 47.85
        X = lambda u, v: tuple(sorted((s * u, s * v)))
        t = cell(hn, k, 'service', (X(x0, x1)[0], -30, z), (X(x0, x1)[1], 30, z + SERV_CEIL)); band = (1.1, C['serv2'])
        t.rect('z', z, 1, X(x0, x1), (-30, 30), C['servfloor']); t.rect('z', z + SERV_CEIL, -1, X(x0, x1), (-30, 30), C['ceil'])
        t.wall('x', s * x0, s, -27 - T, 27 + T, z, z + SERV_CEIL, ops, C['serv'], band)
        stair = (-3.5, 1.7, 2.6); rooms = [(-11, *DOOR), (11, *DOOR)]
        t.wall('x', s * x1, -s, -30, 30, z, z + SERV_CEIL, [stair] + rooms, C['serv'], band)
        for y in (-30, 30): t.rect('y', y, 1 if y < 0 else -1, X(x0, x1), (z, z + SERV_CEIL), C['serv'])
        for o in ops: t.jamb('x', *X(45 - T, 45 + T), *o, z)
        for o in [stair] + rooms: t.jamb('x', *X(47.85, 48), *o, z)
        wall_solid(k, 'x', *X(47.85, 48), -30, 30, z, z + H, [stair] + rooms)
        for y in (-30.2, 30): solid(k, (X(x0, 48)[0], y, z), (X(x0, 48)[1], y + .2, z + H))
        solid(k, (X(45, 48)[0], -30, z + SERV_CEIL), (X(45, 48)[1], 30, z + SERV_CEIL + .2), True, 'ceiling')
        for y in (-11, 11):
            doors.append(dict(id=f'{hn}_{"N" if y > 0 else "S"}', type='fire_door', m='double_door', k=k, p=(s * (45 + T), y, z), r=-s * math.pi / 2, w=2.4, a=p + nm, b=hn))
            c.box((*(X(44.78, 44.85)[:1]), y - .35, z + 2.6), (X(44.78, 44.85)[1], y + .35, z + 2.85), C['exit'], 'M_Emissive')
            lights.append(dict(type='exit', c=p + nm, p=(s * 44.5, y, z + 2.7), color='#2fe07a', range=7))
        # rooms
        for y, rn in ((11, 'N'), (-11, 'S')):
            kind = {('W','N'): 'safe_room' if k in (0, 2) else 'storage', ('W','S'): 'restroom', ('E','N'): 'storage', ('E','S'): 'safe_room' if k in (1, 3) else 'security'}[(e, rn)]
            r = cell(f'{p}ROOM_{e}{rn}', k, 'room', (X(48, 51)[0], y - 3, z), (X(48, 51)[1], y + 3, z + SERV_CEIL), type=kind)
            col = hexc('c9a86a') if kind == 'safe_room' else C['serv']; xr = X(48, 51)
            r.rect('z', z, 1, xr, (y-3, y+3), C['floor2']); r.rect('z', z + SERV_CEIL, -1, xr, (y-3, y+3), C['ceil'])
            r.wall('x', s * 48, s, y-3, y+3, z, z + SERV_CEIL, [(y, *DOOR)], col); r.wall('x', s * 51, -s, y-3, y+3, z, z + SERV_CEIL, (), col)
            r.rect('y', y-3, 1, xr, (z, z + SERV_CEIL), col); r.rect('y', y+3, -1, xr, (z, z + SERV_CEIL), col)
            solid(k, (X(51, 51.2)[0], y-3, z), (X(51, 51.2)[1], y+3, z+H))
            for yy in (y - 3.2, y + 3): solid(k, (xr[0], yy, z), (xr[1], yy + .2, z + H))
            solid(k, (xr[0], y-3, z + SERV_CEIL), (xr[1], y+3, z + SERV_CEIL + .2), True, 'ceiling')
            doors.append(dict(id=f'{p}ROOM_{e}{rn}_DOOR', type='service', m='service_door', k=k, p=(s * 48, y, z), r=-s * math.pi / 2, w=DOOR[0], a=hn, b=f'{p}ROOM_{e}{rn}'))
            markers.append(dict(type=kind, c=f'{p}ROOM_{e}{rn}', p=(s * 49.8, y, z)))
        build_stairs(k, s, e, X)
    # service corridors
    for d, sd in ((1, 'N'), (-1, 'S')):
        yi, yo = d * (27 + T), d * 30; ys = tuple(sorted((yi, yo)))
        for i, (xa, xb) in enumerate(((-45-T, -15), (-15, 15), (15, 45+T))):
            c = cell(f'{p}SERV_{sd}{i}', k, 'service', (xa, ys[0], z), (xb, ys[1], z + SERV_CEIL)); band = (1.1, C['serv2'])
            c.rect('z', z, 1, (xa, xb), ys, C['servfloor']); c.rect('z', z + SERV_CEIL, -1, (xa, xb), ys, C['ceil'])
            ops = [(b, *DOOR) for b in serv[d] if xa < b < xb]
            c.wall('y', yi, d, xa, xb, z, z + SERV_CEIL, ops, C['serv'], band); c.wall('y', yo, -d, xa, xb, z, z + SERV_CEIL, (), C['serv'], band)
            for o in ops: c.jamb('y', *sorted((d*(27-T), yi)), *o, z)
            py = d * 29.7; c.box((xa, py - .12, z + 2.75), (xb, py + .12, z + 2.99), C['serv2'], skip='-x+x')
            if i < 2:                                           # fire frame: breaks the 90 m sight line
                m = d * 28.575
                for a_, b_ in ((ys[0], m - 1.0), (m + 1.0, ys[1])):
                    c.box((xb - .15, a_, z), (xb + .15, b_, z + SERV_CEIL), A, skip='-z+z'); solid(k, (xb - .15, a_, z), (xb + .15, b_, z + H))
                c.box((xb - .15, m - 1, z + 2.5), (xb + .15, m + 1, z + SERV_CEIL), A, skip='+z-y+y'); solid(k, (xb - .15, m - 1, z + 2.5), (xb + .15, m + 1, z + H))
        solid(k, (-45, min(yo, yo + d*.2), z), (45, max(yo, yo + d*.2), z + H)); solid(k, (-45, ys[0], z + SERV_CEIL), (45, ys[1], z + SERV_CEIL + .2), True, 'ceiling')
        lights.append(dict(type='emergency', c=f'{p}SERV_{sd}1', p=(0, d * 28.5, z + 3.0), color='#c03a2a', range=8, flicker=True))
    # floor slabs: every walkable top is exactly at z
    F = lambda x0, x1, y0, y1: solid(k, (x0, y0, z - .3), (x1, y1, z), True, 'floor')
    if k == 0: F(-51.2, 51.2, -30.2, 30.2)
    else:
        x0, x1, vy = VOID
        F(-48, 48, vy, 30.2); F(-48, 48, -30.2, -vy); F(-x0, x0, -vy, vy)
        for s in (-1, 1):
            a, b = sorted((s * x1, s * 48)); F(a, b, -vy, vy)
            a, b = sorted((s * 48, s * 51.2)); F(a, b, 4.4, 30.2); F(a, b, -30.2, STAIR_Y0)
    if k == FLOORS - 1: solid(k, (-51.2, -30.2, z + H), (51.2, 30.2, z + H + .3), True, 'ceiling')

# ───────────────────────── emergency stairs ─────────────────────────
STAIR_Y0, STAIR_Y1, NSTEP = -2.6, 2.6, 18
def build_stairs(k, s, e, X):
    z = k * H; nm = f'P{k+1}_STAIRS_{e}'; ya, yb = -4.4, 4.4
    c = cell(nm, k, 'stairs', (X(48, 51)[0], ya, z), (X(48, 51)[1], yb, z + H))
    w = X(48, 51); col = C['serv']; f1, f2 = X(49.6, 51), X(48, 49.4); core = X(49.4, 49.6)
    if k == 0: c.rect('z', z, 1, w, (ya, yb), C['servfloor'])
    else: c.rect('z', z, 1, w, (ya, STAIR_Y0), C['servfloor']); c.rect('y', STAIR_Y0, 1, w, (z - .2, z), C['stepedge'])
    c.wall('x', s * 48, s, ya, yb, z, z + H, [(-3.5, 1.7, 2.6)], col); c.rect('x', s * 51, -s, (ya, yb), (z, z + H), col)
    c.rect('y', ya, 1, w, (z, z + H), col); c.rect('y', yb, -1, w, (z, z + H), col)
    solid(k, (X(51, 51.2)[0], ya, z), (X(51, 51.2)[1], yb, z + H))
    solid(k, (w[0], ya - .2, z), (w[1], ya, z + H)); solid(k, (w[0], yb, z), (w[1], yb + .2, z + H))
    if k: solid(k, (w[0], ya, z - .2), (w[1], STAIR_Y0 + .01, z), True, 'floor')
    if k == FLOORS - 1:
        c.rect('z', z + H, -1, w, (ya, yb), C['ceil'])
        g = (X(49.4, 51)[0], STAIR_Y0 - .1, z), (X(49.4, 51)[1], STAIR_Y0, z + 1.1); c.box(*g, C['rail'], skip='-z'); solid(k, *g, False, 'railing')
        return
    c.box((core[0], STAIR_Y0, z), (core[1], STAIR_Y1, z + H), C['serv2'], skip='-z+z'); solid(k, (core[0], STAIR_Y0, z), (core[1], STAIR_Y1, z + H), True)
    mz = z + H / 2
    if k == 0:                                                  # closes the low wedge under the first flight
        c.rect('y', .9, 1, f1, (z, z + 1.96), col); solid(k, (f1[0], .7, z), (f1[1], .9, z + 1.78))
    c.box((w[0], STAIR_Y1, mz - .2), (w[1], yb, mz), C['servfloor'], skip='-x+x+y'); solid(k, (w[0], STAIR_Y1 - .01, mz - .2), (w[1], yb, mz), True, 'floor')
    dy, dz = (STAIR_Y1 - STAIR_Y0) / NSTEP, H / 2 / NSTEP
    for fx, up, z0 in ((f1, 1, z), (f2, -1, mz)):
        ys = STAIR_Y0 if up > 0 else STAIR_Y1; ye = STAIR_Y1 if up > 0 else STAIR_Y0
        for i in range(NSTEP):
            a = ys + up * dy * i; b = a + up * dy; zt = z0 + dz * (i + 1)
            c.rect('y', a, -up, fx, (zt - dz, zt), C['step']); c.rect('z', zt, 1, fx, tuple(sorted((a, b))), C['servfloor'])
        t = .22; q = [(fx[0], ys, z0 - t), (fx[1], ys, z0 - t), (fx[1], ye, z0 + H/2 - t), (fx[0], ye, z0 + H/2 - t)]
        c.quad(q[::-1] if up > 0 else q, C['ceil'])
        slanted(k, ((fx[0]+fx[1])/2, ys, z0), ((fx[0]+fx[1])/2, ye, z0 + H/2), 1.4, .2, 'ramp')
    markers.append(dict(type='stairs', c=nm, start=(s*50.3, STAIR_Y0 - .4, z), mid=(s*49.5, 3.5, mz), end=(s*48.7, STAIR_Y0 - .4, z + H)))

# ───────────────────────── escalators (stopped: they work as stairs) ─────────────────────────
E0, E1, EL = 1.2, 12.29, 13.49
def escalators():
    for k in range(FLOORS - 1):
        for s in (-1, 1):
            z, y = k * H, esc_y(s, k); bx = s * 26.75; P = lambda u, v=0, w=0: (bx + s * u, y + v, z + w)
            cn = f'P{k+1}_ATRIUM_' + ('W' if s < 0 else 'E')
            inst('escalator', cn, P(0), math.pi if s < 0 else 0, k=k)
            for a, b, w in ((0, E0, 0), (E1, EL, H)):
                xs = sorted((P(a)[0], P(b)[0]))
                ov = sorted((P(a - (.01 if a else 0))[0], P(b + (0 if a else .05))[0]))      # overlaps the ramp: no seam to fall through
                solid(k, (ov[0], y - 1, z + w - .3), (ov[1], y + 1, z + w), False, 'floor')
                for v in (-.95, .95): solid(k, (xs[0], y + v - .1, z + w), (xs[1], y + v + .1, z + w + 1.05), False, 'railing')
            slanted(k, P(E0), P(E1, 0, H), 2.0, .5, 'ramp')
            for v in (-.95, .95): slanted(k, P(E0, v, 0), P(E1, v, H), .2, 1.0, 'railing', lift=.95)
            if k == 0:                                          # closed base: no low wedge to get stuck under
                for u0, u1 in ((1.9, 2.9), (2.9, 3.9), (3.9, 4.9), (4.9, 5.4)):
                    q = sorted((P(u0)[0], P(u1)[0])); solid(0, (q[0], y - 1.05, z), (q[1], y + 1.05, z + (u0 - E0) * H / (E1 - E0)), False, 'furniture')
                ch(cn).box((min(P(1.9)[0], P(5.4)[0]), y - 1.0, z), (max(P(1.9)[0], P(5.4)[0]), y + 1.0, z + .38), C['metal'], skip='-z')
                t = ch(cn); top = lambda u: (u - E0) * H / (E1 - E0) - .1
                for v, sg in ((-1.0, -1), (1.0, 1)):
                    q = [P(1.9, v, 0), P(5.4, v, 0), P(5.4, v, top(5.4)), P(1.9, v, top(1.9))]; t.quad(q if sg * s < 0 else q[::-1], C['metal'])
                t.rect('x', P(5.4)[0], s, (y - 1, y + 1), (z, z + top(5.4)), C['metal'])
            markers.append(dict(type='escalator', c=cn, start=P(-.6), end=P(EL + .6, 0, H)))

# ───────────────────────── kit: instanced pieces with LODs ─────────────────────────
kit = {}
PAL = {'boxes': 'd8493a e8b33c 3d7fc4 5cae5a e07f3a efe6d2', 'bottles': '2f6b4a 7a2f3c c9a24a 3f5f86 d8d2c0', 'clothing': 'c9b8a4 8a4f5e 4f6a86 d8d3cc 59705c',
       'electronics': '2a2d38 3b4356 d8dbe0 1f7fae', 'books': 'a2453a 3f5b7a c79a45 5c7a55 7a5a86 e0d6be', 'jars': 'e6e2d8 4fa07c d6603f 4b86b8'}
DIM = {'boxes': (.22, .32, .28, .37), 'bottles': (.09, .11, .28, .36), 'clothing': (.32, .4, .12, .26), 'electronics': (.3, .42, .2, .34), 'books': (.05, .09, .24, .34), 'jars': (.12, .17, .14, .24)}
ROWS_W, ROWS_G = (.12, .55, .98, 1.41, 1.84), (.12, .55, .98)
SOCK = {'wall_shelf': [(.45, .28, .98), (-.45, .28, 1.41)], 'gondola': [(.45, .24, .98), (-.45, -.24, .98)]}
def build_kit():
    rnd = random.Random(7)
    def K(n): kit[n] = Chunk(n); return kit[n]
    M, W = C['rail'], C['slab']
    a = K('wall_shelf_LOD0'); a.box((-1, 0, 0), (1, .04, 2.2), M, skip='-y-z'); [a.box((x, .04, 0), (x + .04, .45, 2.2), M, skip='-y-z') for x in (-1, .96)]
    for r in ROWS_W: a.box((-.96, .04, r - .04), (.96, .45, r), W, skip='-x+x-y')
    K('wall_shelf_LOD1').box((-1, 0, 0), (1, .28, 2.2), M, skip='-y-z')
    g = K('gondola_LOD0'); g.box((-1, -.03, 0), (1, .03, 1.45), M, skip='-z')
    for r in ROWS_G: g.box((-1, -.4, r - .04), (1, .4, r), W)
    g.box((-1, -.4, 0), (1, .4, .08), M, skip='-z'); K('gondola_LOD1').box((-1, -.27, 0), (1, .27, 1.45), M, skip='-z')
    for st, pal in PAL.items():
        cols = [hexc(h) for h in pal.split()]; w0, w1, h0, h1 = DIM[st]
        for fur, rows, sides in (('wall_shelf', ROWS_W, (1,)), ('gondola', ROWS_G, (1, -1))):
            c0, c1 = K(f'load_{fur}_{st}_LOD0'), K(f'load_{fur}_{st}_LOD1'); base = .06 if fur == 'wall_shelf' else .05
            for r in rows:
                for sd in sides:
                    x = -.93; col = rnd.choice(cols); left = rnd.randint(2, 5); hh = rnd.uniform(h0, h1); gap = [q[0] for q in SOCK[fur] if abs(q[2] - r) < .01 and q[1] * sd > 0]
                    ys = lambda d_: tuple(sorted((sd * base, sd * (base + d_)))); back = '-y' if sd > 0 else '+y'
                    while x < .9:
                        w = rnd.uniform(w0, w1)
                        if x + w > .94: break
                        if any(x < q + .15 and x + w > q - .15 for q in gap): x = max(q + .15 for q in gap if x < q + .15); gap = [q for q in gap if q > x]; continue
                        if left == 0: col = rnd.choice(cols); left = rnd.randint(2, 5); hh = rnd.uniform(h0, h1)
                        left -= 1; y0, y1 = ys(rnd.uniform(.24, .32)); h = hh * rnd.uniform(.94, 1)
                        if rnd.random() < .93: c0.box((x, y0, r), (x + w, y1, r + h), tuple(v * rnd.uniform(.88, 1.05) for v in col), skip='-z' + back)
                        x += w + .015
                    y0, y1 = ys(.28); avg = tuple(sum(c[i] for c in cols) / len(cols) * .8 for i in range(3)); c1.box((-.93, y0, r), (.93, y1, r + (h0 + h1) / 2), avg, skip='-z' + back)
    b = K('counter_LOD0'); b.box((-1.2, -.4, 0), (1.2, .4, 1.0), C['wood'], skip='-z+z'); b.box((-1.25, -.45, 1.0), (1.25, .45, 1.05), M)
    b.box((.4, -.18, 1.05), (.85, .2, 1.2), C['dark'], skip='-z'); b.box((.45, .1, 1.2), (.8, .14, 1.45), C['dark'], skip='-z'); K('counter_LOD1').box((-1.2, -.4, 0), (1.2, .4, 1.05), C['wood'], skip='-z')
    b = K('bench_LOD0'); b.box((-1, -.3, .38), (1, .3, .45), C['wood']); [b.box((x, -.25, 0), (x + .1, .25, .38), M, skip='-z+z') for x in (-.8, .7)]; K('bench_LOD1').box((-1, -.3, 0), (1, .3, .45), C['wood'], skip='-z')
    b = K('planter_LOD0'); b.box((-.5, -.5, 0), (.5, .5, .6), C['slab'], skip='-z')
    for i in range(7):
        t = i * 2.4; x, y = math.cos(t) * .25, math.sin(t) * .25; h = 1.0 + .1 * (i % 4)
        for sg in (1, -1): b.quad([(x*.3, y*.3, .6), (x*1.2 - y*.4, y*1.2 + x*.4, h*.85), (x*1.7, y*1.7, h), (x*1.2 + y*.4, y*1.2 - x*.4, h*.85)][::sg], hexc('3f6b3a'))
    K('planter_LOD1').box((-.5, -.5, 0), (.5, .5, .95), hexc('4c6048'), skip='-z')
    b = K('item_battery'); b.box((-.05, -.004, 0), (.05, .004, .15), hexc('f2c230'))
    for x in (-.022, .022): b.box((x - .014, .004, .02), (x + .014, .03, .095), hexc('2b2b33')); b.box((x - .014, .004, .095), (x + .014, .03, .115), hexc('e0803a'), skip='-z'); b.box((x - .005, .012, .115), (x + .005, .022, .122), C['white'], skip='-z')
    # doors: origin on the hinge, closed along +x, opening towards +y
    b = K('service_door'); b.box((0, -.03, .01), (1.6, .03, 2.38), hexc('7f8a86')); [b.box((1.42, y, 1.0), (1.5, y + .05, 1.12), C['stepedge']) for y in (-.08, .03)]
    b = K('double_door'); b.box((0, -.03, .01), (1.19, .03, 2.38), hexc('9a3b36')); [b.box((.15, y, 1.0), (1.1, y + .04, 1.07), C['white']) for y in (-.07, .03)]
    b = K('roller_shutter'); [b.box((-1.6, -.02, i * .35), (1.6, .02, i * .35 + .3), hexc('6c727c')) for i in range(10)]
    # escalator
    e, l = K('escalator_LOD0'), K('escalator_LOD1'); n = 32; dx, dz = (E1 - E0) / n, H / n; S = C['step']
    e.box((0, -.83, 0), (E0, .83, .03), S, skip='-z'); e.box((E1, -.83, H - .3), (EL, .83, H + .01), S)
    for i in range(n):
        x, zt = E0 + dx * i, dz * (i + 1)
        e.rect('x', x, -1, (-.83, .83), (zt - dz, zt - .03), S); e.rect('x', x, -1, (-.83, .83), (zt - .03, zt), C['stepedge']); e.rect('z', zt, 1, (x, x + dx), (-.83, .83), S)
    l.quad([(E0, -.83, .1), (E1, -.83, H), (E1, .83, H), (E0, .83, .1)], S)
    for t in (e, l):
        t.quad([(E0, -1, -.5), (E0, 1, -.5), (E1, 1, H - .5), (E1, -1, H - .5)], C['dark'])
        for y0, y1 in ((-1, -.83), (.83, 1)):
            t.prism([(E0, -.5), (E1, H - .5), (E1, H + .15), (E0, .15)], y0, y1, C['metal'])
            m = (y0 + y1) / 2
            for v0, v1, col, mat in ((.15, .92, C['white'], 'M_Glass'),): t.quad([(E0, m, v0), (E1, m, H + v0), (E1, m, H + v1), (E0, m, v1)], col, mat)
            t.prism([(E0, .92), (E1, H + .92), (E1, H + 1.02), (E0, 1.02)], m - .05, m + .05, C['rail'])
            for a, b_, w in ((0, E0, 0), (E1, EL, H)): t.box((a, y0, w - (0 if a == 0 else .5)), (b_, y1, w + .15), C['metal']); t.rect('y', m, -1, (a, b_), (w + .15, w + .92), C['white'], 'M_Glass'); t.box((a, m - .05, w + .92), (b_, m + .05, w + 1.02), C['rail'])

# ───────────────────────── Blender objects ─────────────────────────
mats = {}
def make_materials():
    for n, rough in (('M_Map', .85), ('M_Glass', .2), ('M_Emissive', 1)):
        m = mats[n] = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree
        b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = rough
        v = nt.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'Color'
        if n == 'M_Glass':
            nt.nodes.remove(v); b.inputs['Base Color'].default_value = (.35, .5, .6, 1); b.inputs['Alpha'].default_value = .16; m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
        else:
            nt.links.new(v.outputs['Color'], b.inputs['Base Color']); m.use_backface_culling = True
            if n == 'M_Emissive': nt.links.new(v.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1
def to_mesh(c):
    names = [m for m in ('M_Emissive', 'M_Map', 'M_Glass') if any(q[2] == m for q in c.q)]; vs, fs = [], []      # glass last: the exporter takes the colour format from the first one
    for pts, _, _ in c.q: fs.append(tuple(range(len(vs), len(vs) + len(pts)))); vs += pts
    me = bpy.data.meshes.new(c.name); me.from_pydata(vs, [], fs); me.validate(); [me.materials.append(mats[n]) for n in names]
    col = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER'); uv = me.uv_layers.new(name='UVMap'); li = 0
    for p, (pts, cc, m) in zip(me.polygons, c.q):
        p.material_index = names.index(m); n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); u, w = [(1, 2), (0, 2), (0, 1)][ax]
        for i in range(len(pts)): col.data[li].color_srgb = (*[min(1, x) for x in cc], 1); uv.data[li].uv = (pts[i][u], pts[i][w]); li += 1
    me.color_attributes.active_color = col
    return me
def coll(name, parent=None): c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c
def obj(name, data, col, p=(0, 0, 0), r=0):
    o = bpy.data.objects.new(name, data); o.location = p; o.rotation_euler.z = r; col.objects.link(o); return o
def tris(c): return sum(len(q[0]) - 2 for q in c.q)

def main():
    random.seed(3); bpy.ops.wm.read_factory_settings(use_empty=True); make_materials()
    for k in range(FLOORS): build_floor(k)
    escalators(); build_kit()
    cf = [coll(f'P{k+1}') for k in range(FLOORS)]; sub = [(coll(f'P{k+1}_LOD0', cf[k]), coll(f'P{k+1}_LOD1', cf[k]), coll(f'P{k+1}_INSTANCES', cf[k])) for k in range(FLOORS)]
    for n, c in chunks.items():
        if c.q: obj(n, to_mesh(c), sub[int(n[1]) - 1][1 if n.endswith('_FAC1') else 0])
    ck = coll('KIT'); km = {n: to_mesh(c) for n, c in kit.items()}
    for i, n in enumerate(sorted(km)): obj(n, km[n], ck, (60 + 3 * (i % 8), -20 + 4 * (i // 8), 0))
    cc = coll('COLLISION')
    for i, c in enumerate(colliders):
        x, y, w = c['h']; b = Chunk(f'COL_{i}'); b.box((-x, -y, -w), (x, y, w), (1, 0, 0)); me = bpy.data.meshes.new(b.name); vs = [p for q in b.q for p in q[0]]
        me.from_pydata(vs, [], [tuple(range(j, j + 4)) for j in range(0, len(vs), 4)]); o = obj(f'COL_P{c["k"]+1}_{c["tag"]}_{i}', me, cc, c['c']); o.display_type = 'WIRE'; o.hide_render = True
        if c['q']: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = c['q']
    for it in instances:
        t = sub[int(it['c'][1]) - 1][2]; obj(it['m'], km[it['m'] + '_LOD0'], t, it['p'], it['r'])
        if 'load' in it: obj('load', km[f'load_{it["m"]}_{it["load"]}_LOD0'], t, it['p'], it['r'])
    for d in doors:
        t = sub[d['k']][2]; x, y, z = d['p']; r = d['r']; cx, sx = math.cos(r), math.sin(r); hw = d['w'] / 2; X = lambda u: (x + cx * u, y + sx * u, z)
        if d['type'] == 'service': obj(d['id'], km['service_door'], t, X(-hw), r + math.radians(172))
        elif d['type'] == 'fire_door':
            obj(d['id'] + '_a', km['double_door'], t, X(-hw), r + math.radians(172)); obj(d['id'] + '_b', km['double_door'], t, X(hw), r + math.radians(8))
        elif d['type'] == 'shutter': o = obj(d['id'], km['roller_shutter'], t, (x, y, z + 3.42)); o.scale = (d['w'] / 3.2, 1, .06)
    for n in ('KIT', 'COLLISION'): bpy.context.view_layer.layer_collection.children[n].hide_viewport = True
    for k in range(FLOORS): bpy.context.view_layer.layer_collection.children[f'P{k+1}'].children[f'P{k+1}_LOD1'].hide_viewport = True; sub[k][1].hide_render = True
    ck.hide_render = True
    # lights for previews only: the engine reads layout.json
    lc = coll('PREVIEW_LIGHTS')
    for i, l in enumerate(lights):
        d = bpy.data.lights.new(l['type'], 'AREA' if l['type'] == 'moonlight' else 'POINT'); d.color = hexc(l['color'][1:]); d.energy = {'moonlight': 900, 'exit': 14, 'emergency': 20}[l['type']]
        if l['type'] == 'moonlight': d.shape = 'RECTANGLE'; d.size, d.size_y = 13, 14
        obj(f'LIGHT_{l["type"]}_{i}', d, lc, l['p'])
    # json
    R = lambda v: round(v, 3) + 0.0
    P = lambda v: [R(v[0]), R(v[2]), R(-v[1])]
    def box3(lo, hi): return dict(min=[R(lo[0]), R(lo[2]), R(-hi[1])], max=[R(hi[0]), R(hi[2]), R(-lo[1])])
    jc = {}
    for n, c in cells.items():
        e = dict(floor=c['k'] + 1, zone=c['kind'], **box3(c['lo'], c['hi']))
        for f in ('type', 'label', 'batteries'):
            if f in c: e[f] = c[f]
        if 'sign' in c: l = c['sign']; e['sign'] = dict(pos=P(l['p']), width=l['w'], height=l['h'], normalZ=-l['n'])
        jc[n] = e
    jcol = []
    for c in colliders:
        h = c['h']; e = dict(a=c['k'] + 1, t=c['tag'], c=P(c['c']), h=[R(h[0]), R(h[2]), R(h[1])], o=int(c['occ']))
        if c['q']: q = c['q']; e['q'] = [round(q.x, 5), round(q.z, 5), round(-q.y, 5), round(q.w, 5)]
        jcol.append(e)
    ji = {}
    for it in instances:
        e = [it['c'], *P(it['p']), R(it['r'])] + ([it['load'], round(it['v'], 2)] if 'load' in it else []); ji.setdefault(it['m'], []).append(e)
    J = dict(unit='metre, Y up (three.js)', floor_height=H, spawn=dict(pos=P((-20, -11, 0)), rotY=-math.pi / 2),
             lod=dict(distances=[9, 20], storefront=22, note='LOD0 < 9 m, LOD1 < 20 m, then hidden. Shop interiors are drawn only within 22 m; past that use _FAC1'),
             cells=jc, colliders=jcol, instances=ji, battery_sockets={m: [P(s) for s in v] for m, v in SOCK.items()},
             doors=[dict(id=d['id'], type=d['type'], model=d['m'], pos=P(d['p']), rotY=R(d['r']), width=d['w'], connects=[d['a'], d['b']], state='open') for d in doors],
             lights=[{**{x: y for x, y in l.items() if x != 'p'}, 'pos': P(l['p'])} for l in lights],
             markers=[{x: (P(y) if isinstance(y, tuple) else y) for x, y in m.items()} for m in markers])
    json.dump(J, open(os.path.join(OUT, 'layout.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump({'map': {n: [tris(c), len({q[2] for q in c.q})] for n, c in chunks.items()}, 'kit': {n: [tris(c), len({q[2] for q in c.q})] for n, c in kit.items()}}, open(os.path.join(OUT, 'stats.json'), 'w'))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    # GLB export
    def export(path, meshes):
        sc = bpy.data.scenes.new('exp'); bpy.context.window.scene = sc
        for n, me in meshes: sc.collection.objects.link(bpy.data.objects.new('X_' + n, me))
        for o in sc.objects: o.name = o.name[2:] + '#'
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_active_scene=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False, export_yup=True)
        for o in list(sc.objects): bpy.data.objects.remove(o)
        raw = open(path, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; g = json.loads(raw[20:20 + n])   # drop the temporary '#'
        for x in g['nodes']: x['name'] = x['name'].rstrip('#')
        t = json.dumps(g, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); rest = raw[20 + n:]
        open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(t) + len(rest)) + struct.pack('<I4s', len(t), b'JSON') + t + rest)
        bpy.context.window.scene = bpy.data.scenes[0]; bpy.data.scenes.remove(sc)
    for k in range(FLOORS): export(os.path.join(OUT, f'map_p{k+1}.glb'), [(n, bpy.data.objects[n].data) for n, c in chunks.items() if c.q and n[1] == str(k + 1)])
    export(os.path.join(OUT, 'kit.glb'), list(km.items()))
    print('@ chunks', len(chunks), 'cells', len(cells), 'colliders', len(colliders), 'instances', len(instances), 'doors', len(doors), 'map tris', sum(tris(c) for c in chunks.values()), 'kit tris', {n: tris(c) for n, c in kit.items()})
main()
