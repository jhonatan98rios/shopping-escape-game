"""Validates layout.json (walkability, loops, ramps) and writes pvs.json (cell -> visible cells).
Usage: blender -b --factory-startup --python tools/check_map.py [-- nav | -- pvs]   (no argument runs both; the two parts are independent)"""
import json, os, random, sys, time
from collections import deque
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models', 'v2')
J = json.load(open(D + '/layout.json')); S = json.load(open(D + '/stats.json')); H = J['floor_height']; ok = True
PART = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'both'
def report(name, good, info=''):
    global ok; ok &= bool(good); print('@', 'OK  ' if good else 'FAIL', name, info)
def bvh(cols):
    V, F = [], []
    for c in cols:
        q = Quaternion((c['q'][3], *c['q'][:3])) if 'q' in c else Quaternion(); o = Vector(c['c']); h = c['h']; n = len(V)
        V += [o + q @ Vector((x*h[0], y*h[1], z*h[2])) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        F += [tuple(n + i for i in f) for f in ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
    return BVHTree.FromPolygons(V, F)
full = bvh(J['colliders']); cells = J['cells']
if PART in ('nav', 'both'):
    # ── 1. walkable grid per storey ──
    G = .1; X0, Z0 = -51.5, -30.5; NX, NZ = 1030, 610
    def grid(k, r, block=()):
        y = k * H; g = np.zeros((NX, NZ), bool); w = np.ones((NX, NZ), bool)
        def rng(lo, hi, o, n): return max(0, int(np.ceil((lo - o) / G - .5))), min(n, int(np.floor((hi - o) / G - .5)) + 1)
        for c in J['colliders']:
            if 'q' in c: 
                if c['t'] == 'ramp' and abs(c['c'][1] - y) < H: hx, hz = (6.0, 1.05) if c['h'][2] == 1.0 else (.7, 2.6); lo = c['c'][0]-hx, c['c'][2]-hz; hi = c['c'][0]+hx, c['c'][2]+hz
                else: continue
                a, b = rng(lo[0], hi[0], X0, NX); d, e = rng(lo[1], hi[1], Z0, NZ); w[a:b, d:e] = False; continue
            lo = [c['c'][i] - c['h'][i] for i in range(3)]; hi = [c['c'][i] + c['h'][i] for i in range(3)]
            if c['t'] == 'floor' and abs(hi[1] - y) < .01:
                a, b = rng(lo[0], hi[0], X0, NX); d, e = rng(lo[2], hi[2], Z0, NZ); g[a:b, d:e] = True
            elif hi[1] > y + .1 and lo[1] < y + 1.75:
                a, b = rng(lo[0] - r, hi[0] + r, X0, NX); d, e = rng(lo[2] - r, hi[2] + r, Z0, NZ); w[a:b, d:e] = False
        for x, z, s in block: a, b = rng(x - s, x + s, X0, NX); d, e = rng(z - s, z + s, Z0, NZ); w[a:b, d:e] = False
        return g & w
    def flood(g, x, z):
        lab = np.zeros_like(g); i, j = int((x - X0) / G), int((z - Z0) / G)
        if not g[i, j]: return lab
        lab[i, j] = True; q = deque([(i, j)])
        while q:
            i, j = q.popleft()
            for a, b in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if g[a, b] and not lab[a, b]: lab[a, b] = True; q.append((a, b))
        return lab
    def share(lab, c): a = slice(int((c['min'][0]-X0)/G)+3, int((c['max'][0]-X0)/G)-3); b = slice(int((c['min'][2]-Z0)/G)+3, int((c['max'][2]-Z0)/G)-3); return lab[a, b].sum()
    fronts = {d['connects'][0]: d for d in J['doors'] if d['type'] == 'shutter'}; rampdoors = J['doors']
    for k in range(4):
        for r in (.35, .6):
            lab = flood(grid(k, r), -20, 11); miss = [n for n, c in cells.items() if c['floor'] == k+1 and c['zone'] != 'stairs' and share(lab, c) < 40]
            report(f'P{k+1} every cell reachable, body radius {r}', not miss, miss[:6])
        g = grid(k, .35); lab = flood(g, -20, 11); xs = np.abs(X0 + G * (np.arange(NX) + .5)) < 47.9; iso = int((g & ~lab)[xs].sum()); report(f'P{k+1} isolated walkable area', iso * G * G < 1, f'{iso*G*G:.1f} m2')
        shut = [(d['pos'][0], d['pos'][2], d['width'] / 2) for d in J['doors'] if d['type'] == 'shutter' and d['id'][1] == str(k+1)]
        gg = grid(k, .35)
        for x, z, s in shut: a = slice(int((x-s-X0)/G), int((x+s-X0)/G)+1); b = slice(int((z-.2-Z0)/G), int((z+.2-Z0)/G)+1); gg[a, b] = False
        lab = flood(gg, -20, 11); miss = [n for n in fronts if n[1] == str(k+1) and share(lab, cells[n]) < 40]
        print('@ info', f'P{k+1} with EVERY storefront shut, shops still reachable by the back: {len(fronts)//4 - len(miss)}/23', miss)
    ex = {n: 0 for n in fronts}
    for d in J['doors']:
        for a in d['connects']:
            if a in ex: ex[a] += 1
    report('every shop has 2+ exits', min(ex.values()) >= 2, f'min {min(ex.values())} max {max(ex.values())}')
    # ── 2. ramps: walk down the middle and near both edges, 4 cm at a time ──
    dn = Vector((0, -1, 0)); worst = 0; low = 9; bad = []
    def walk(pts, off):
        global worst, low; last = None
        for a, b in zip(pts, pts[1:]):
            a, b = Vector(a), Vector(b); d = b - a; n = max(2, int(Vector((d.x, 0, d.z)).length / .04)); side = Vector((-d.z, 0, d.x)).normalized() * off
            for i in range(n + 1):
                p = a + d * i / n + side; h = full.ray_cast(p + Vector((0, 1.0, 0)), dn, 3)[0]
                if h is None: worst = 9; bad.append(tuple(round(v, 2) for v in p)); continue
                if last is not None and i: worst = max(worst, abs(h.y - last)); (abs(h.y - last) > .06 and bad.append((tuple(round(v, 2) for v in h), round(last, 2))))
                last = h.y; u = full.ray_cast(h + Vector((0, .05, 0)), -dn, 6); low = min(low, u[3] + .05 if u[0] is not None else 9)
    paths = 0
    for m in J['markers']:
        if m['type'] == 'escalator':
            a, b = m['start'], m['end']; s = 1 if b[0] > a[0] else -1; x0 = s * 26.75; pts = [a, (x0 + s*1.2, a[1], a[2]), (x0 + s*12.29, b[1], b[2]), b]
            for o in (-.5, 0, .5): walk(pts, o); paths += 1
        if m['type'] == 'stairs':
            a, c, b = m['start'], m['mid'], m['end']
            for o in (-.35, 0, .35):
                walk([a, (a[0], a[1], 2.6), (a[0], c[1], -2.6), (a[0], c[1], -3.2)], o); walk([(b[0], c[1], -3.2), (b[0], c[1], -2.6), (b[0], b[1], 2.6), b], o); paths += 2
    report('stairs and escalators continuous', worst < .06, f'{paths} paths, biggest jump {worst*100:.1f} cm {sorted(set(bad))[:6]}'); report('headroom on ramps', low > 1.95, f'min {low:.2f} m')
if PART in ('pvs', 'both'):
    fronts = {d['connects'][0]: d for d in J['doors'] if d['type'] == 'shutter'}
    # ── 3. potentially visible set ──
    occ = bvh([c for c in J['colliders'] if c['o']]); rnd = random.Random(1); names = list(cells); t0 = time.time()
    def pt(c, eye): return Vector((rnd.uniform(c['min'][0]+.05, c['max'][0]-.05), c['min'][1] + (rnd.uniform(.6, 2.2) if eye else rnd.uniform(.05, c['max'][1]-c['min'][1]-.05)), rnd.uniform(c['min'][2]+.05, c['max'][2]-.05)))
    def sees(a, b, n):
        for _ in range(n):
            p, q = pt(cells[a], 1), pt(cells[b], 0); d = q - p; L = d.length
            if L < 60 and occ.ray_cast(p, d, L - .01)[0] is None: return True
        return False
    def gap(a, b): return sum(max(0, cells[a]['min'][i]-cells[b]['max'][i], cells[b]['min'][i]-cells[a]['max'][i])**2 for i in range(3))**.5
    touch = {tuple(sorted(d['connects'])) for d in J['doors']}; vis = {n: {n} for n in names}
    near = [(a, b) for i, a in enumerate(names) for b in names[i+1:] if gap(a, b) < 60]
    for a, b in near:
        lim = 22 if 'shop' in (cells[a]['zone'], cells[b]['zone']) else 60          # shop interiors are never drawn past 22 m
        if (a, b) in touch or (b, a) in touch or (gap(a, b) < lim and (sees(a, b, 160) or sees(b, a, 160))): vis[a].add(b); vis[b].add(a)
    missed = tot = 0; rnd = random.Random(99)                                           # independent sample
    for _ in range(150000):
        a, b = rnd.choice(near)
        if rnd.random() < .5: a, b = b, a
        p, q = pt(cells[a], 1), pt(cells[b], 0); d = q - p; L = d.length
        if L > 60 or ('shop' in (cells[a]['zone'], cells[b]['zone']) and L > 22): continue
        if occ.ray_cast(p, d, L - .01)[0] is None:
            tot += 1
            if b not in vis[a]: missed += 1; vis[a].add(b); vis[b].add(a)
    report('visibility list agrees with fresh rays', missed / max(tot, 1) < .005, f'{missed} misses in {tot} clear rays (added back), {time.time()-t0:.0f}s')
    # storefronts are drawn from the corridor, so they follow the corridor's visibility
    fac = {n: sorted({s for c in vis[n] for s, d in fronts.items() if d['connects'][1] == c} | {s for s in vis[n] if s in fronts}) for n in names}
    json.dump(dict(visible={n: sorted(v) for n, v in vis.items()}, storefronts=fac), open(D + '/pvs.json', 'w'), separators=(',', ':'))
    # ── 4. cost per frame, before frustum culling ──
    rows = []; byc = {}
    for m, l in J['instances'].items():
        for i in l: byc.setdefault(i[0], []).append((m, i))
    for n in names:
        c = cells[n]
        for _ in range(12):
            p = pt(c, 1); T = B = 0; kinds = set()
            for v in vis[n]:
                g = sum(max(0, cells[v]['min'][i]-p[i], p[i]-cells[v]['max'][i])**2 for i in range(3))**.5
                if g > (22 if cells[v]['zone'] == 'shop' else 60): continue
                if v in S['map']: T += S['map'][v][0]; B += S['map'][v][1]
                for m, i in byc.get(v, ()):
                    dist = (Vector(i[1:4]) - p).length; L = 'LOD0' if dist < 9 else 'LOD1'
                    if dist > 20 and m != 'escalator': continue
                    for q in [m] + ([f'load_{m}_{i[5]}'] if len(i) > 5 else []): s = S['kit'][f'{q}_{L}']; T += s[0]; kinds.add((q, L, s[1]))
            for s in fac[n]:
                f = S['map'][s + ('_FAC0' if (Vector(fronts[s]['pos']) - p).length < 22 else '_FAC1')]; T += f[0]; B += f[1]
            rows.append((T, B + sum(x[2] for x in kinds), n))
    t = sorted(r[0] for r in rows); b = sorted(r[1] for r in rows)
    print('@ cost triangles median/p95/max', t[len(t)//2], t[int(len(t)*.95)], t[-1], '| draw calls median/p95/max', b[len(b)//2], b[int(len(b)*.95)], b[-1], max(rows, key=lambda r: r[1])[2])
print('@ RESULT', PART, 'ALL OK' if ok else 'HAS FAILURES')
