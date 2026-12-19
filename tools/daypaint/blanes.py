#!/usr/bin/env python3
"""Blanes' painted day skyline (assets/skylines/blanes_day.svg), drawn from photos of the real place.

Keeps the measured geometry of blanes_night.svg (Sa Palomera, the Portal de la Costa Brava, Santa Maria's bell tower,
the Turo de Sant Joan with the castle keep and the hermitage, the port and Marimurtra) and paints it in full colour:
  * Sa Palomera in its real granite: golden-tan masses, sunlit on the faces turned right and to us, brown in shade on
    those turned left, split by dark joints, darker and wet at the foot, a few patches of scrub on top, the railing
    and the senyera on its flagpole; the isthmus walkway with its boulders and the corten-steel Portal on the sand
  * the Turo de Sant Joan: dark olive pine and holm-oak wood, villas (white, cream and ochre walls under terracotta hip
    roofs) climbing its south-west slope almost to the top, orange granite cliffs on its right-hand flank, and on
    the summit the stone keep with its flag, the whitewashed hermitage and the red-and-white telecom mast
  * the town at the foot of the hill: white, cream and yellow 3-6 storey houses under terracotta roofs (one with the
    blue tile front of the seafront square), white apartment blocks, and Santa Maria's Gothic tower in golden-grey
    sandstone with its crown of merlons and two stages of paired openings
  * S'Abanell on the left: apartment blocks with balcony bands (white, cream, peach and one ochre-orange), umbrella
    pines, palms, lamp posts and shrubs on the promenade, the cream sea wall and the coarse golden sand of the beach
  * the Mediterranean: deep blue, lighter at the horizon, the shallows and the surf on S'Abanell
Scales as in blanes.json: rock 1.4 dp/m, town 0.65 dp/m (a storey ~2 dp), hill 0.40 dp/m (a villa ~3 x 2.2 dp).
The S'Abanell blocks keep the old outline (a storey ~2.6 dp), so the left side stays under the clock.

Light: the camera looks north-east (bearing ~50 deg), so the sun is behind the viewer and to the right all day:
south-east (ahead-right) in the morning, south (right) at noon and south-west (behind, slightly right) in the
afternoon. Faces turned to the right and to the camera are lit; faces turned to the left are in shade. With the sun
behind us there is no glint on the sea: the water takes the sky's blue, lighter towards the horizon.

Shapes are drawn role by role (all walls of a row, then all windows, ...) and foliage colour by colour, so that
svgpack can merge them into few paths.

usage: tools/daypaint/blanes.py assets/skylines/blanes_night.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/blanes_day.svg
References (Wikimedia Commons): see "credits" in assets/skylines/blanes.json.
"""
import math
import random
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 2
svg = open(SRC).read()
PATHS = [re.search(r'\bd="([^"]*)"', a).group(1) for a in re.findall(r'<path\b([^>]*?)/?>', svg)]
NAMES = ['far', 'hill', 'ridgetrees', 'summit', 'hermitage', 'keep', 'sea', 'port', 'town', 'nave', 'tower', 'belfry',
         'rock', 'rockcrest', 'cracks', 'flagpole', 'flag', 'front', 'portal']
assert len(PATHS) == len(NAMES), len(PATHS)
G = dict(zip(NAMES, PATHS))
WL = 137.0          # the waterline at Sa Palomera's foot


# ------------------------------------------------------------------ geometry helpers
def polys(d, n=8):
    """The subpaths of d as polylines (curves sampled with n steps)."""
    toks = re.findall(r'[MLHVCQZmlhvcqz]|-?(?:\d+\.?\d*|\.\d+)', d)
    out, cur, i, cmd = [], [], 0, None
    x = y = 0.0

    def num():
        nonlocal i
        i += 1
        return float(toks[i - 1])
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
        if cmd in 'Zz':
            if cur:
                out.append(cur)
            cur = []
            continue
        if cmd == 'M':
            if cur:
                out.append(cur)
            x, y = num(), num()
            cur = [(x, y)]
            cmd = 'L'
        elif cmd == 'L':
            x, y = num(), num()
            cur.append((x, y))
        elif cmd in 'HhVv':
            v = num()
            if cmd == 'H':
                x = v
            elif cmd == 'h':
                x += v
            elif cmd == 'V':
                y = v
            else:
                y += v
            cur.append((x, y))
        elif cmd == 'C':
            x1, y1, x2, y2, x3, y3 = [num() for _ in range(6)]
            for k in range(1, n + 1):
                t = k / n
                a, b, c, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
                cur.append((a * x + b * x1 + c * x2 + e * x3, a * y + b * y1 + c * y2 + e * y3))
            x, y = x3, y3
        elif cmd == 'Q':
            x1, y1, x2, y2 = [num() for _ in range(4)]
            for k in range(1, n + 1):
                t = k / n
                a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
                cur.append((a * x + b * x1 + c * x2, a * y + b * y1 + c * y2))
            x, y = x2, y2
        else:
            raise ValueError(cmd)
    if cur:
        out.append(cur)
    return out


def top_fn(pts):
    """top(x): the smallest y where a vertical line at x crosses the polygon (None outside)."""
    segs = list(zip(pts, pts[1:] + pts[:1]))

    def at(x):
        best = None
        for (ax, ay), (bx, by) in segs:
            if abs(bx - ax) > 1e-9 and min(ax, bx) <= x <= max(ax, bx):
                yy = ay + (by - ay) * (x - ax) / (bx - ax)
                best = yy if best is None else min(best, yy)
        return best
    return at


def bbox(sp):
    xs = [p[0] for p in sp]
    ys = [p[1] for p in sp]
    return min(xs), min(ys), max(xs), max(ys)


# ------------------------------------------------------------------ colour and shape helpers
def hexrgb(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def rgbhex(c):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    a, b = hexrgb(a), hexrgb(b)
    return rgbhex([a[i] + (b[i] - a[i]) * t for i in range(3)])


def mul(a, k):
    return rgbhex([v * k for v in hexrgb(a)])


HAZE = '#b8c5d3'


def haze(c, k):
    return mix(c, HAZE, k)


def R(x0, y0, x1, y1, fill, op=None):
    if x1 - x0 <= 0.01 or y1 - y0 <= 0.01:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"%s/>' % (x0, y0, x1 - x0, y1 - y0, fill, o)


def P(pts, fill, op=None, prec=2):
    o = ' opacity="%.2f"' % op if op is not None else ''
    f = '%%.%df,%%.%df' % (prec, prec)
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join(f % p for p in pts), fill, o)


def blob(cx, cy, rx, ry, fill, rnd=None, n=7, op=None):
    """An ellipse as a small polygon (so svgpack can merge it), a little irregular when rnd is given."""
    ph = rnd.uniform(0, 6.28) if rnd else 0
    pts = []
    for k in range(n):
        a = ph + 2 * math.pi * k / n
        j = rnd.uniform(0.86, 1.1) if rnd else 1
        pts.append((cx + rx * j * math.cos(a), cy + ry * j * math.sin(a)))
    return P(pts, fill, op, prec=1 if rx > 0.7 else 2)


def blob_pts(cx, cy, rx, ry, rnd, n=5):
    """A smooth irregular blob: n points round an ellipse joined by quadratic curves (the first control point at the
    tangents' crossing, the others reflected by T), written by compact() as M p0 q c0 p1 t p2 ... t p0."""
    ph = rnd.uniform(0, 6.28)
    j = [rnd.uniform(0.88, 1.1) for _ in range(n)]
    pts = [(cx + rx * j[k] * math.cos(ph + 2 * math.pi * k / n), cy + ry * j[k] * math.sin(ph + 2 * math.pi * k / n))
           for k in range(n)]
    a = ph + math.pi / n
    s = (j[0] + j[1]) / 2 / math.cos(math.pi / n)
    ctl = (cx + rx * s * math.cos(a), cy + ry * s * math.sin(a))
    return ('Q', pts, ctl)


def compact(fill, shapes, prec=1):
    """Many small shapes of one colour as one path in relative coordinates (svgpack keeps it as it is)."""
    q = 10 ** prec

    def f(v):
        t = ('%.*f' % (prec, v / q)).rstrip('0').rstrip('.')
        return '0' if t in ('', '-0') else t

    def pair(a, b):
        return '%s,%s' % (f(b[0] - a[0]), f(b[1] - a[1]))
    d = []
    for sh in shapes:
        if isinstance(sh, tuple) and sh[0] == 'Q':
            pts = [(round(x * q), round(y * q)) for x, y in sh[1]]
            c = (round(sh[2][0] * q), round(sh[2][1] * q))
            seg = 'M%s,%sq%s %s' % (f(pts[0][0]), f(pts[0][1]), pair(pts[0], c), pair(pts[0], pts[1]))
            ring = pts[1:] + pts[:1]
            seg += 't' + ' '.join(pair(a, b) for a, b in zip(ring, ring[1:]))
        else:
            r = [(round(x * q), round(y * q)) for x, y in sh]
            seg = 'M%s,%sl' % (f(r[0][0]), f(r[0][1])) + ' '.join(pair(a, b) for a, b in zip(r, r[1:]))
        d.append(seg.replace(' -', '-') + 'z')
    return '<path fill="%s" d="%s"/>' % (fill, ''.join(d))


class Canvas:
    """Shapes in z buckets: everything of one role is drawn together, so same-coloured shapes end up adjacent.
    addp() collects bare polygons that are written as one compact path per colour."""
    def __init__(self):
        self.z = {}

    def add(self, z, s):
        if s:
            self.z.setdefault(z, []).append(s)

    def addp(self, z, pts, fill):
        self.z.setdefault(z, []).append((fill, pts))

    def svg(self, by_fill=()):
        out = []
        for k in sorted(self.z):
            items = self.z[k]
            if items and isinstance(items[0], tuple):
                cols = {}
                for fill, pts in items:
                    cols.setdefault(fill, []).append(pts)
                out += [compact(f, cols[f]) for f in sorted(cols)]
                continue
            if k in by_fill:   # order free within the role: group it by colour
                items = sorted(items, key=lambda s: re.search(r'fill="([^"]*)"', s).group(1))
            out += items
        return '\n'.join(out)


# ------------------------------------------------------------------ palette (from the reference photos)
GRANITE = dict(lit='#d6b585', lit2='#cfac7b', hi='#e2c596', mid='#c09e70', mid2='#aa8860', shade='#8b6c4c',
               deep='#624b35', crev='#3d2d20', wet='#5f4d3a', scrub='#6d7247', scrub2='#545c38')
SAND = dict(far='#ddc8a2', wet='#b49a74', wet2='#c4a87e')
WALL_BLOCK = ['#f2efe9', '#ede5d3', '#efe6cf', '#e9d8bf', '#ead0b8', '#dedad3', '#f3f0ea', '#e6d4b2']
WALL_OLD = ['#f3efe6', '#efe6d2', '#ecdcae', '#e6cf93', '#ead2c2', '#f1ece2', '#e2d6c0', '#efe3c4', '#f4f1ea']
ROOF = ['#b8623f', '#c06d48', '#a95a3c', '#c27652']
WIN = '#3c4048'
SHUT = ['#5f7f68', '#7a5a43', '#d6c6a3', '#e8e4dc', '#4f6f8a']
AWN = ['#3f6f9a', '#e6e1d6', '#cf7b3b', '#3f7d6a']
STONE = dict(lit='#ccb690', mid='#b7a07a', shade='#94805f', open='#3b3330', cornice='#d8c6a2')
WOOD = dict(dark='#34462c', mid='#475d37', olive='#5b623f', maquis='#6b6a46', top='#78894f')
VILLA = ['#efebe2', '#ebe1cb', '#e4cfa4', '#e0c296', '#e6d3c4']

# z roles of a building
Z_WALL, Z_SIDE, Z_CAP, Z_BOX, Z_BOXS = 10, 11, 12, 13, 14
Z_ROOF, Z_ROOFS, Z_EAVE = 20, 21, 22
Z_REC, Z_WIN, Z_BLIND, Z_SHUT, Z_AWN, Z_DIV, Z_PARA, Z_RAILB, Z_RAIL, Z_RAILC, Z_SLABS = range(30, 41)
Z_BSLAB, Z_BSLABS, Z_BRAIL, Z_TILE, Z_TILE2 = 41, 42, 43, 44, 45


# ------------------------------------------------------------------ buildings
def window(c, x, y, w, h, rnd, k, shutters=True, balcony=False, wall='#eeeeee'):
    c.add(Z_WIN, R(x, y, x + w, y + h, haze(WIN, k)))
    if shutters:
        r = rnd.random()
        if r < 0.45:     # roll-down blind part way down
            c.add(Z_BLIND, R(x, y, x + w, y + h * rnd.choice([0.3, 0.5, 0.7]), haze(rnd.choice(SHUT[2:4]), k)))
        elif r < 0.7:    # louvred shutters open to both sides
            col = haze(rnd.choice(SHUT[:2] + SHUT[4:]), k)
            sw = w * 0.42
            c.add(Z_SHUT, R(x - sw, y, x, y + h, col))
            c.add(Z_SHUT, R(x + w, y, x + w + sw, y + h, col))
    if balcony:
        s = w / 1.45
        c.add(Z_BSLAB, R(x - 0.4 * s, y + h, x + w + 0.4 * s, y + h + 0.28 * s, haze(mul(wall, 1.04), k)))
        c.add(Z_BSLABS, R(x - 0.4 * s, y + h + 0.28 * s, x + w + 0.4 * s, y + h + 0.5 * s, haze(mul(wall, 0.74), k)))
        c.add(Z_BRAIL, R(x - 0.4 * s, y + h - 0.9 * s, x + w + 0.4 * s, y + h - 0.75 * s, haze('#3a3b40', k)))


def old_house(c, x, w, top, rnd, k, storey, base, wall=None, roofed=None, simple=False):
    """An older house: 3-5 storeys, white / cream / ochre, under a low terracotta hip roof or a terrace."""
    wall = wall or rnd.choice(WALL_OLD)
    flat = (rnd.random() < 0.3) if roofed is None else not roofed
    rh = 0 if flat else storey * rnd.uniform(0.55, 0.75)
    eave = top + rh
    c.add(Z_WALL, R(x, eave, x + w, base, haze(wall, k)))
    c.add(Z_SIDE, R(x, eave, x + min(0.45, w * 0.08), base, haze(mul(wall, 0.8), k)))     # the left edge in shade
    if flat:
        c.add(Z_CAP, R(x, top, x + w, top + 0.3, haze(mul(wall, 1.05), k)))
        c.add(Z_CAP, R(x, top + 0.3, x + w, top + 0.55, haze(mul(wall, 0.8), k)))
    else:
        rc = haze(rnd.choice(ROOF), k)
        s = rh * 1.7
        c.add(Z_ROOF, P([(x - 0.25, eave), (x + s, top), (x + w - s, top), (x + w + 0.25, eave)], rc))
        c.add(Z_ROOFS, P([(x - 0.25, eave), (x + s, top), (x + s * 0.25, eave)], mul(rc, 0.8)))   # left slope in shade
        c.add(Z_EAVE, R(x, eave, x + w, eave + 0.3, haze(mul(wall, 0.72), k)))
    n = max(1, min(4, int(w / (storey * 1.35))))
    ww, wh = storey * 0.38, storey * 0.55
    gap = (w - n * ww) / (n + 1)
    y = eave + storey * 0.32
    row = 0
    while y + wh < base - 0.2:
        for i in range(n):
            window(c, x + gap + i * (ww + gap), y, ww, wh, rnd, k, shutters=not simple,
                   balcony=not simple and ((row == 0 and rnd.random() < 0.5) or rnd.random() < 0.3), wall=wall)
        y += storey
        row += 1
    return wall


def block(c, x, w, top, rnd, k, storey, base, wall=None, style=None, awnings=None, simple=False):
    """An apartment block: balcony bands (a recess per storey behind a parapet or a railing) or a window grid."""
    wall = wall or rnd.choice(WALL_BLOCK)
    c.add(Z_WALL, R(x, top, x + w, base, haze(wall, k)))
    c.add(Z_CAP, R(x, top, x + w, top + 0.4, haze(mul(wall, 1.05), k)))
    c.add(Z_SIDE, R(x, top, x + min(0.55, w * 0.06), base, haze(mul(wall, 0.8), k)))
    style = style or rnd.choices(['recess', 'rail', 'grid'], [0.45, 0.35, 0.2])[0]
    if style == 'grid':
        n = max(2, int(w / (storey * 1.2)))
        ww = storey * 0.4
        gap = (w - n * ww) / (n + 1)
        y = top + storey * 0.4
        while y + storey * 0.55 < base - 0.3:
            for i in range(n):
                window(c, x + gap + i * (ww + gap), y, ww, storey * 0.55, rnd, k, shutters=not simple,
                       balcony=not simple and rnd.random() < 0.55, wall=wall)
            y += storey
        return wall
    span = rnd.choice([(0.06, 0.94), (0.0, 1.0), (0.12, 0.88)])
    bays = max(2, int(w / rnd.uniform(3.6, 5.2)))
    awn = (rnd.random() < 0.4) if awnings is None else awnings
    awc = haze(rnd.choice(AWN), k)
    rec = storey * 0.62
    y = top + storey * 0.3
    while y + storey < base + 0.2:
        rx0, rx1 = x + w * span[0], x + w * span[1]
        c.add(Z_REC, R(rx0, y, rx1, y + rec, haze(mul(wall, 0.6 if style == 'recess' else 0.68), k)))
        bw = (rx1 - rx0) / bays
        for b in range(bays):
            bx = rx0 + b * bw + bw * 0.28
            c.add(Z_WIN, R(bx, y + rec * 0.25, bx + bw * 0.44, y + rec, haze(WIN, k)))
            if awn and rnd.random() < 0.55:
                c.add(Z_AWN, R(rx0 + b * bw + 0.15, y, rx0 + (b + 1) * bw - 0.15, y + rec * 0.35, awc))
            if b > 0:
                c.add(Z_DIV, R(rx0 + b * bw - 0.18, y, rx0 + b * bw + 0.18, y + rec, haze(mul(wall, 0.85), k)))
        if style == 'recess':
            c.add(Z_PARA, R(rx0 - 0.15, y + rec, rx1 + 0.15, y + storey * 0.88, haze(mul(wall, 1.03), k)))
        else:
            c.add(Z_PARA, R(rx0, y + rec, rx1, y + storey * 0.88, haze(mul(wall, 0.68), k)))
            c.add(Z_RAIL, R(rx0 - 0.15, y + rec - 0.05, rx1 + 0.15, y + rec + 0.14, haze('#3a3b40', k)))
            c.add(Z_RAILC, R(rx0 - 0.15, y + storey * 0.74, rx1 + 0.15, y + storey * 0.88, haze(mul(wall, 1.05), k)))
        c.add(Z_SLABS, R(rx0 - 0.15, y + storey * 0.88, rx1 + 0.15, y + storey, haze(mul(wall, 0.72), k)))
        y += storey
    return wall


def rooftop(c, x, w, top, rnd, k, wall):
    """The stair and lift housing on a flat roof, its left side in shade."""
    if w > 5.5 and rnd.random() < 0.8:
        bw = rnd.uniform(2.0, 3.4)
        bx = x + rnd.uniform(0.8, max(0.9, w - bw - 0.8))
        c.add(Z_BOX, R(bx, top - 1.6, bx + bw, top, haze(mul(wall, 0.94), k)))
        c.add(Z_BOXS, R(bx, top - 1.6, bx + bw * 0.3, top, haze(mul(wall, 0.8), k)))


# ------------------------------------------------------------------ the scene, back to front
HILL = polys(G['hill'])[0]
HILL_TOP = top_fn([p for p in HILL if p[0] < 384])
ROCK = polys(G['rock'])[0]
ROCK_OUT = [p for p in ROCK if p[1] < 159]
ROCK_BODY = [p for p in ROCK_OUT if p[0] >= 154.4]
ROCK_TOP = top_fn(ROCK_BODY + [(ROCK_BODY[-1][0], WL), (ROCK_BODY[0][0], WL)])
TOWN = polys(G['town'])


def occluder(x):
    """The top of what stands in front of the hill's foot: Sa Palomera, the town and Santa Maria."""
    ys = [ROCK_TOP(x)]
    for sp in TOWN[16:]:
        x0, y0, x1, y1 = bbox(sp)
        if x0 <= x <= x1:
            ys.append(y0 + 1.0)
    if 167.5 <= x <= 183.4:
        ys.append(112.0)
    ys = [y for y in ys if y is not None]
    return min(ys) if ys else 999


def far_ridge():
    return P(polys(G['far'])[0], 'url(#gFarD)')


def hill(rnd):
    """The Turo de Sant Joan: the wood, the villas on its south-west slope, orange cliffs on its right-hand flank."""
    out = ['<path d="%s" fill="url(#gHillD)"/>' % G['hill']]
    # orange granite cliffs on the right-hand flank, streaked and broken up by the maquis
    for cx, cy, w, h in [(240, 95, 9, 13), (250, 101, 9, 10), (259, 104, 6, 7), (233, 101, 5, 7), (265, 108, 6, 5),
                         (246, 88, 5, 6)]:
        k = 0.2
        n = 6
        tops = [(cx - w / 2 + w * i / n, cy - h / 2 + rnd.uniform(-1.2, 1.2) + (i - n / 2) * 0.35) for i in range(n + 1)]
        bots = [(x + rnd.uniform(-0.5, 0.5), cy + h / 2 + rnd.uniform(-1.5, 1.5)) for x, _ in tops]
        out.append(P(tops + bots[::-1], haze('#a8774f', k), prec=1))
        for i in range(n):
            x0, x1 = tops[i][0], tops[i + 1][0]
            if rnd.random() < 0.55:      # faces turned right catch the sun
                out.append(P([tops[i], tops[i + 1], (x1 + 0.3, bots[i + 1][1] - h * 0.3), (x0 + 0.5, bots[i][1] - h * 0.2)],
                             haze('#c39367', k), prec=1))
            elif rnd.random() < 0.5:
                out.append(P([(x0, tops[i][1]), (x0 + 0.45, tops[i][1]), (x0 + 0.65, bots[i][1]), (x0 + 0.2, bots[i][1])],
                             haze('#7a5539', k), prec=1))

    def built(x, y):    # the villa-covered south-west slope: everywhere left of the summit, thinning out to the right
        if x < 162:
            return 0
        if x < 214:
            return 0.9
        return max(0.0, 0.55 - (x - 214) / 30) if y > 88 else 0
    bands = [(56, 72), (72, 82), (82, 90), (90, 97), (97, 104), (104, 111), (111, 118), (118, 126), (126, 136)]
    for y0, y1 in bands:
        k = round(0.19 + 0.11 * (125 - (y0 + y1) / 2) / 60, 2)
        c = Canvas()
        # trees: a dark crown and its sunlit top-right, scattered over the band
        n = int((y1 - y0) * 29)
        for _ in range(n):
            x = rnd.uniform(119, 384)
            t = HILL_TOP(x)
            if t is None:
                continue
            y = rnd.uniform(max(y0, t + 0.6), y1)
            if y > y1 or y < t + 0.5 or y > occluder(x) + 1.0:
                continue
            if x > 272 and rnd.random() < 0.7:
                continue          # behind the timeline: the gradient is enough
            if rnd.random() < built(x, y) * 0.55:
                continue          # gardens: fewer trees between the villas
            rx, ry = rnd.uniform(1.5, 2.6), rnd.uniform(1.0, 1.5)
            base = rnd.choice([WOOD['dark'], WOOD['mid'], WOOD['mid'], WOOD['olive']])
            if 228 < x < 270 and 84 < y < 112 and rnd.random() < 0.5:
                base = WOOD['maquis']
            c.addp(60, blob_pts(x - 0.2, y + 0.2, rx, ry, rnd), haze(mul(base, 0.86), k))
            if rnd.random() < 0.7:
                c.addp(61, blob_pts(x + 0.45, y - 0.3, rx * 0.5, ry * 0.45, rnd, 5), haze(mix(base, WOOD['top'], 0.5), k))
        # villas between them
        m = int((y1 - y0) * 5.0)
        for _ in range(m):
            x = rnd.uniform(161, 236)
            t = HILL_TOP(x)
            if t is None:
                continue
            y = rnd.uniform(max(y0, t + 4.0), y1)
            if y > y1 or y < t + 3.5 or y > occluder(x) + 0.5 or rnd.random() > built(x, y):
                continue
            w = rnd.uniform(2.0, 3.6)
            h = rnd.choice([1.2, 2.1, 2.1, 3.0])
            wall = rnd.choice(VILLA)
            rc = rnd.choice(ROOF)
            c.add(40, R(x, y - h, x + w, y + 0.5, haze(wall, k)))
            c.add(41, R(x, y - h, x + w * 0.25, y + 0.5, haze(mul(wall, 0.8), k)))
            rh = rnd.uniform(0.6, 0.85)
            c.add(42, P([(x - 0.2, y - h), (x + rh, y - h - rh * 0.75), (x + w - rh, y - h - rh * 0.75), (x + w + 0.2, y - h)],
                        haze(rc, k), prec=1))
            c.add(43, P([(x - 0.2, y - h), (x + rh, y - h - rh * 0.75), (x + rh * 0.4, y - h)], haze(mul(rc, 0.8), k), prec=1))
            for j in range(max(1, int(w / 1.3))):
                wx = x + 0.75 + j * 1.25
                if wx + 0.45 < x + w - 0.25:
                    fy = y - h + 0.4
                    while fy + 0.5 < y:
                        c.add(44, R(wx, fy, wx + 0.45, fy + 0.5, haze(WIN, k)))
                        fy += 1.0
            if rnd.random() < 0.5:   # a pine in the garden in front
                c.addp(62, blob_pts(x + rnd.uniform(-1, w + 1), y + 0.2, 1.4, 0.95, rnd), haze(WOOD['mid'], k))
        out.append(c.svg(by_fill=(40, 42, 43)))
    # a few blocks at the foot of the right-hand flank, by the port
    c = Canvas()
    for x, w, t in [(268, 4, 127.5), (274.5, 5, 125), (281, 3.5, 128), (288, 4.5, 126.5), (296, 4, 128.5), (303, 3, 129.5)]:
        block(c, x, w, t, rnd, 0.17, 2.0, base=134, style='grid', simple=True)
    out.append(c.svg())
    return '\n'.join(out)


def ridge_trees(rnd):
    c = Canvas()
    for sp in polys(G['ridgetrees']):
        x0, ty, x1, by = bbox(sp)
        cx, w = (x0 + x1) / 2, x1 - x0
        k = 0.22 if by < 95 else 0.19
        c.addp(1, blob_pts(cx, by - (by - ty) * 0.35, w * 0.58, (by - ty) * 0.75, rnd, 6), haze(WOOD['mid'], k))
        c.addp(2, blob_pts(cx + w * 0.15, ty + (by - ty) * 0.35, w * 0.3, (by - ty) * 0.35, rnd, 5),
               haze(mix(WOOD['mid'], WOOD['top'], 0.5), k))
    return c.svg()


def summit(rnd):
    g = []
    k = 0.24
    sm = polys(G['summit'])[0]
    g.append(P(sm, haze('#a38e6c', k)))                                     # the castle's ruined enclosure
    g.append(P(sm[1:-1] + [(sm[-2][0], sm[-2][1] + 0.7), (sm[1][0], sm[1][1] + 0.7)], haze('#bca785', k)))
    for x in [207.2, 208.6, 210.0, 224.2, 225.6]:                           # pines round the summit
        g.append(blob(x, 67.7 + rnd.uniform(-0.4, 0.3), 1.2, 0.8, haze(WOOD['mid'], k), rnd))
    # the hermitage: whitewashed, a terracotta roof and the little belfry with its pointed white cap
    body, bel = polys(G['hermitage'])[:2]
    g.append(P(body, haze('#efebe3', k)))
    g.append(R(209.6, 64.6, 210.5, 67.2, haze('#c8c5bf', k)))
    g.append(P([(209.35, 64.75), (211.5, 63.35), (213.6, 64.75), (213.6, 65.05), (211.5, 63.75), (209.35, 65.05)], haze('#b8623f', k)))
    g.append(P(bel, haze('#f1eee8', k)))
    g.append(R(213.4, 62.5, 213.85, 67.2, haze('#cdcac4', k)))
    g.append(R(213.85, 62.9, 214.35, 63.8, haze('#4a4440', k)))
    # the telecom mast behind it, red and white
    g.append(R(212.25, 56.6, 212.6, 64.0, haze('#d4d1cc', k)))
    for y in (56.6, 58.4, 60.2):
        g.append(R(212.25, y, 212.6, y + 0.8, haze('#c25a4a', k)))
    # the keep: rubble stone lit on its right, a loophole, the senyera on top
    g.append('<path d="%s" fill="url(#gKeep)"/>' % G['keep'])
    g.append(P([(219.1, 63.31), (219.1, 62.21), (219.4, 61.81), (219.7, 62.21), (219.7, 63.31)], haze('#3c3530', k)))
    g.append(R(219.35, 57.6, 219.5, 60.35, haze('#e4e0d8', k)))
    g.append(R(219.5, 57.7, 220.8, 58.55, haze('#e3b23c', k)))
    for j in range(4):
        g.append(R(219.5, 57.79 + j * 0.19, 220.8, 57.79 + j * 0.19 + 0.09, haze('#c03a2b', k)))
    return '\n'.join(g)


def sea(rnd):
    g = ['<rect x="150" y="133.95" width="242" height="32" fill="url(#gSeaDay)"/>']
    # the sky in the water: long pale ripples near the horizon, shorter and sparser nearer; darker troughs
    c = Canvas()
    for i in range(60):
        y = 134.3 + (rnd.random() ** 1.6) * 26
        near = (y - 134) / 26
        x = rnd.uniform(150, 392)
        w = rnd.uniform(4, 16) * (1 - 0.5 * near)
        c.add(1, R(x, y, x + w, y + 0.22 + 0.25 * near, '#a9c8dc', 0.3 if near < 0.3 else 0.2))
    for i in range(40):
        y = 136 + (rnd.random() ** 1.3) * 24
        near = (y - 134) / 26
        x = rnd.uniform(150, 392)
        c.add(2, R(x, y, x + rnd.uniform(3, 10), y + 0.3 + 0.4 * near, '#1f4f78', 0.3))
    g.append(c.svg())
    return '\n'.join(g)


def port(rnd):
    g = []
    sps = polys(G['port'])
    k = 0.16
    g.append(P(sps[0], haze('#d4cab6', k)))                                    # the breakwater, lit face
    g.append(R(262, 133.5, 318, 134.4, haze('#a89e8b', k)))
    g.append(R(299.2, 127.2, 300.4, 132.6, haze('#eeeae2', k)))                 # the harbour light
    g.append(R(299.2, 127.2, 299.6, 132.6, haze('#c8c4bc', k)))
    g.append(P([(298.9, 127.3), (299.8, 126.2), (300.7, 127.3)], haze('#5c8a5e', k)))
    for sp in sps[3:19]:                                                        # masts in the marina
        x0, y0, x1, y1 = bbox(sp)
        g.append(R(x0, y0, x1, 132.8, haze('#e8e6e2', k)))
    for sp in sps[19:25]:                                                       # Marimurtra's cypresses
        g.append(P(sp, haze(WOOD['dark'], k)))
        x0, y0, x1, y1 = bbox(sp)
        cx = (x0 + x1) / 2
        g.append(P([(cx, y0), (x1 - 0.05, y1), (cx + 0.1, y1)], haze('#5f7444', k)))
    for sp in sps[25:]:                                                         # the Templet de Linne
        g.append(P(sp, haze('#efeae0', k)))
    g.append(R(322, 118.8, 325.2, 120.6, haze('#efeae0', k)))
    for x in (322.0, 323.0, 324.0, 325.0):
        g.append(R(x + 0.35, 118.9, x + 0.65, 120.6, haze('#8d8a84', k)))
    return '\n'.join(g)


def town(rnd):
    """The town at the foot of the hill (behind the rock) and S'Abanell's blocks on the left."""
    out = []
    # --- back row: houses and blocks climbing the hill's foot behind the front row (hazier)
    c = Canvas()
    x = 118.5
    while x < 170:
        w = rnd.uniform(3.5, 6.5)
        top = (HILL_TOP(x + w / 2) or 130) + rnd.uniform(1.0, 3.0)
        if rnd.random() < 0.6:
            old_house(c, x, w, top, rnd, 0.16, 2.0, base=136, simple=True)
        else:
            block(c, x, w, top, rnd, 0.16, 2.0, base=136, style='grid', simple=True)
        x += w + rnd.uniform(-0.3, 0.6)
    out.append(c.svg())
    # --- S'Abanell: the apartment blocks of the promenade (the old outline: one rectangle per block)
    rects = [bbox(sp) for sp in TOWN[:15]]
    blocks = sorted([r for r in rects if r[3] > 135])
    boxes = [r for r in rects if r[3] <= 135]
    c = Canvas()
    for (a0, at, a1, ab), (b0, bt, b1, bb) in zip(blocks, blocks[1:]):     # lower blocks behind, in the gaps
        if b0 - a1 > 0.8:
            block(c, a1 - 1, b0 - a1 + 2, max(at, bt) + rnd.uniform(1.5, 4), rnd, 0.12, 2.5, base=139,
                  style=rnd.choice(['rail', 'grid']), simple=True)
    out.append(c.svg())
    c = Canvas()
    colours = ['#f2efe9', '#eadbc0', '#f3f0ea', '#e9cdb4', '#dfa45c', '#ede5d3', '#e8d6b5', '#f1ede6', '#e3dfd8']
    styles = ['recess', 'rail', None, 'rail', 'recess', None, 'recess', 'rail', 'grid']
    for i, (x0, t, x1, b) in enumerate(blocks):
        wall = colours[i % 9]
        if x1 - x0 < 9 and t > 127:
            old_house(c, x0, x1 - x0, t, rnd, 0.06, 2.6, base=139, wall=wall, roofed=True)
        else:
            block(c, x0, x1 - x0, t, rnd, 0.06, 2.6, base=139, wall=wall, style=styles[i % 9])
        for bx0, bt, bx1, bb in boxes:
            if x0 - 0.5 <= bx0 and bx1 <= x1 + 0.5:
                if bb - bt > 1.6 and bx1 - bx0 > 5:     # the taller part of a stepped block
                    continue
                c.add(Z_BOX, R(bx0, bt + 0.2, bx1, bb, haze(mul(wall, 0.93), 0.06)))
                c.add(Z_BOXS, R(bx0, bt + 0.2, bx0 + (bx1 - bx0) * 0.3, bb, haze(mul(wall, 0.8), 0.06)))
    out.append(c.svg())
    # --- the old town behind the isthmus: one house per old outline, with a roof where the outline had a gable
    c = Canvas()
    for sp in TOWN[16:]:
        x0, t, x1, _ = bbox(sp)
        gable = len(sp) == 5
        w = x1 - x0
        if 136 < x0 < 141:          # the house with the blue tile front, by the seafront square
            old_house(c, x0, w, t, rnd, 0.1, 2.0, base=137.5, wall='#f2efe8', roofed=True)
            for yy in (t + 2.6, t + 4.6, t + 6.6):
                c.add(Z_TILE, R(x0 + 0.8, yy, x1 - 0.8, yy + 1.3, haze('#4a74a8', 0.1)))
                c.add(Z_TILE2, R(x0 + 1.3, yy + 0.35, x1 - 1.3, yy + 1.05, haze('#30558a', 0.1)))
            continue
        if not gable and w > 5 and rnd.random() < 0.6:
            wall = block(c, x0, w, t, rnd, 0.1, 2.0, base=137.5)
            rooftop(c, x0, w, t, rnd, 0.1, wall)
        else:
            old_house(c, x0, w, t, rnd, 0.1, 2.0, base=137.5, roofed=gable or None)
    out.append(c.svg())
    return '\n'.join(out)


def church():
    g = []
    k = 0.1
    nave = polys(G['nave'])
    g.append(P(nave[0], haze(STONE['mid'], k)))
    for x in [168.2 + 1.2 * i for i in range(9)]:                          # the nave's crenellated parapet
        if x + 0.6 < 178.9:
            yt = 111.7 if x > 171.5 else 115.3 - (x - 167.5) * 0.9
            g.append(R(x, yt - 0.55, x + 0.6, yt + 0.05, haze(STONE['mid'], k)))
    g.append(R(171.5, 111.7, 178.94, 112.3, haze(STONE['cornice'], k)))
    for sp in nave[1:]:                                                     # buttresses: their left face in shade
        x0, _, x1, _ = bbox(sp)
        g.append(R(x0, 115.3, x1, 126.3, haze(STONE['shade'], k)))
        g.append(R(x1, 115.3, x1 + 0.35, 126.3, haze(STONE['lit'], k)))
    g.append(blob(176.0, 115.4, 0.85, 0.85, haze(STONE['cornice'], k), None, 12))     # the rose window
    g.append(blob(176.0, 115.4, 0.6, 0.6, haze('#4a4038', k), None, 12))
    # the bell tower: its south face lit, the west face (left) a little darker
    g.append(P(polys(G['tower'])[0], haze(STONE['lit'], k)))
    g.append(R(178.94, 103.15, 179.9, 126.3, haze(STONE['mid'], k)))
    g.append(R(178.69, 102.25, 183.62, 103.15, haze(STONE['cornice'], k)))
    for x in (180.37, 181.5):                                              # the crown's merlons between the corners
        g.append(R(x, 101.3, x + 0.45, 102.3, haze(STONE['lit'], k)))
    g.append(R(178.69, 103.15, 183.62, 103.45, haze(STONE['shade'], k)))
    for y in (108.0, 114.0, 119.5):                                        # string courses
        g.append(R(178.94, y, 183.37, y + 0.3, haze(STONE['cornice'], k)))
        g.append(R(178.94, y + 0.3, 183.37, y + 0.45, haze(STONE['shade'], k)))
    for sp in polys(G['belfry'], 6):                                       # the belfry's paired openings
        g.append(P(sp, haze(STONE['open'], k)))
    for x0 in (179.9, 181.4):                                              # and the lower stage
        g.append(P([(x0, 112.6), (x0, 110.4), (x0 + 0.35, 109.9), (x0 + 0.7, 110.4), (x0 + 0.7, 112.6)], haze(STONE['open'], k)))
    return '\n'.join(g)


def rock(rnd):
    """Sa Palomera: granite masses lit on the faces turned right and to us, shaded on those turned left, split by dark
    joints; the isthmus; scrub, railing, flagpole and senyera on top."""
    g = []
    C = GRANITE
    top = ROCK_TOP

    def Pw(pts, fill, op=None):        # a rock shape, never below the waterline
        return P([(x, min(y, WL)) for x, y in pts], fill, op)
    # the isthmus: the stone walkway on the sand, boulders on the S'Abanell side
    isth = [p for p in ROCK_OUT if p[0] <= 155.8]
    g.append(P(isth + [(155.8, WL), (137.6, WL)], SAND['far']))
    g.append(R(137.6, 136.3, 155.8, 136.62, '#cfc3ad'))
    for x in [138.3 + 1.5 * i for i in range(12)]:
        g.append(P([(x - 0.8, 137.1), (x - 0.6, 136.55), (x + 0.1, 136.35), (x + 0.7, 136.6), (x + 0.8, 137.1)],
                   rnd.choice(['#7d7466', '#6a6357', '#8f8574'])))
        g.append(P([(x - 0.1, 136.45), (x + 0.1, 136.35), (x + 0.7, 136.6), (x + 0.75, 136.85)], '#a39885'))
    body = ROCK_BODY + [(ROCK_BODY[-1][0], WL), (ROCK_BODY[0][0], WL)]
    g.append(P(body, C['mid2']))

    def crest(xa, xb):
        n = max(3, int((xb - xa) / 0.7))
        return [(xa + (xb - xa) * i / n, top(min(max(xa + (xb - xa) * i / n, 154.5), 347.5))) for i in range(n + 1)]
    # the granite: a darker ground, then irregular blocks lit on their faces, each casting a shadow to its lower left
    # (the sun is high and to the right), so the gaps between them read as the joints of the rock
    def slope_at(x):
        a, b = top(max(154.5, x - 3)), top(min(347.5, x + 3))
        return 0 if a is None or b is None else (b - a) / 6

    def tones_for(sl):
        if sl < -0.5:                # the outline climbs to the right: faces turned left, away from the sun
            return [C['mid2']] * 4 + [C['shade']] * 2 + [C['mid']] * 2
        if sl > 0.45:                # falling to the right: faces turned to the sun
            return [C['lit']] * 4 + [C['hi']] * 2 + [C['lit2']] * 2 + [C['mid']]
        return [C['lit']] * 3 + [C['lit2']] * 3 + [C['mid']] * 3 + [C['hi']] + [C['mid2']]
    c = Canvas()
    crest_all = crest(154.6, 347.4)
    c.addp(0, crest_all + [(x, y + rnd.uniform(0.8, 1.8)) for x, y in crest_all[::-1]], C['lit'])
    for i in range(190):
        x = rnd.uniform(155, 347.4)
        t = top(x)
        if t is None or WL - t < 0.8:
            continue
        if x > 270 and rnd.random() < 0.4:
            continue                             # behind the timeline
        y = rnd.uniform(t - 0.8, WL + 0.3)
        w, h = rnd.uniform(2.8, 8.0), rnd.uniform(2.2, 5.5)
        if rnd.random() < 0.45:
            w, h = w * 0.65, h * 1.35          # the vertical joints dominate: tall slabs
        ang = rnd.uniform(-0.3, 0.3)
        ch = 0.3 * min(w, h)
        corners = [(-w / 2 + ch, -h / 2), (w / 2 - ch * 0.6, -h / 2), (w / 2, -h / 2 + ch * 0.6), (w / 2, h / 2),
                   (-w / 2 + ch * 0.5, h / 2), (-w / 2, h / 2 - ch * 0.5), (-w / 2, -h / 2 + ch)]
        pts = []
        for u, v in corners:
            px = x + u * math.cos(ang) - v * math.sin(ang) + rnd.uniform(-0.2, 0.2)
            py = y + u * math.sin(ang) + v * math.cos(ang) + rnd.uniform(-0.2, 0.2)
            px = min(max(px, 154.6), 347.4)
            tt = top(px)
            py = min(max(py, (tt if tt is not None else WL) + 0.12), WL)
            pts.append((px, py))
        if max(p[1] for p in pts) - min(p[1] for p in pts) < 0.5:
            continue
        tone = rnd.choice(tones_for(slope_at(x)))
        c.addp(1, [(px - 0.45, py + 0.4) for px, py in pts], C['deep'] if rnd.random() < 0.7 else C['crev'])
        c.addp(2, pts, tone)
        # the sunlit upper-right edge of the bigger ones
        if w * h > 9:
            tr = pts[1:4]
            c.addp(3, tr + [(px - 0.35, py + 0.3) for px, py in tr[::-1]], C['hi'] if tone != C['hi'] else C['lit'])
    g.append(c.svg())
    # a few long joints, slanting
    for i in range(14):
        x = rnd.uniform(158, 340)
        t = top(x)
        if t is None or WL - t < 4:
            continue
        l = (WL - t) * rnd.uniform(0.35, 0.8)
        dx = rnd.uniform(-1.5, 1.5)
        g.append(Pw([(x - 0.2, t + 0.3), (x + 0.2, t + 0.3), (x + dx + 0.07, t + l), (x + dx - 0.07, t + l)], C['crev']))
    # the long crevices of the measured drawing, a shaded lip to their right
    for sp in polys(G['cracks']):
        g.append(Pw([(x + 0.35, y + 0.3) for x, y in sp], C['shade']))
        g.append(Pw(sp, C['crev']))
    # the foot: darker, wet, with weed at the waterline; fallen blocks lit on their right
    g.append(P(body, 'url(#gRockFoot)'))
    for i in range(22):
        x = rnd.uniform(157, 344)
        if top(x) is None or WL - top(x) < 3:
            continue
        w, h = rnd.uniform(1.8, 4.5), rnd.uniform(1.0, 2.2)
        y = WL - 0.2
        g.append(P([(x, y), (x + w * 0.1, y - h * 0.8), (x + w * 0.45, y - h), (x + w, y - h * 0.6), (x + w * 1.05, y)], C['shade']))
        g.append(P([(x + w * 0.45, y - h), (x + w, y - h * 0.6), (x + w * 1.05, y), (x + w * 0.6, y - h * 0.3)], C['mid']))
    # its broken reflection in the water below, warm and soft
    c = Canvas()
    for i in range(70):
        x = rnd.uniform(156, 346)
        t = top(x)
        if t is None or WL - t < 1.5:
            continue
        y = WL + 0.25 + (rnd.random() ** 1.5) * min(5.5, (WL - t) * 0.3)
        w = rnd.uniform(1.5, 6.0)
        c.add(1 if y < WL + 1.5 else 2, R(x, y, x + w, y + rnd.uniform(0.25, 0.5), '#8a7a5e', 0.45 if y < WL + 1.5 else 0.3))
    g.append(c.svg())
    wet = [(x, max(top(x) + 0.5, WL - 0.9 - 0.4 * math.sin(x * 0.7) - 0.3 * math.sin(x * 2.3)))
           for x in [155 + 1.0 * i for i in range(193)] if top(x) is not None]
    g.append(P(wet + [(wet[-1][0], WL + 0.15), (wet[0][0], WL + 0.15)], C['wet']))
    # the crest: sunlit top surfaces (the bands the night drawing floodlights)
    for sp in polys(G['rockcrest']):
        g.append(P(sp, C['hi']))
    for x, y, r in [(205, 111.6, 1.6), (210.5, 110.6, 1.3), (216, 109.6, 1.0), (199, 114.6, 1.2), (176.5, 121.6, 1.1),
                    (182.5, 120.4, 0.9), (244, 118.6, 0.9), (227, 108.7, 0.8), (275.5, 125.2, 0.8)]:      # scrub on top
        g.append(blob(x, y, r * 1.5, r * 0.55, C['scrub2'], rnd))
        g.append(blob(x + 0.3, y - 0.2, r * 1.0, r * 0.35, C['scrub'], rnd))
    # the railing round the top, the flagpole and the senyera
    fp = polys(G['flagpole'])
    for sp in fp[1:5]:
        g.append(P(sp, '#4a4b4f'))
    g.append(P(fp[0], '#e9e7e2'))
    g.append(R(230.62, 95.65, 230.8, 107.85, '#a19e98'))
    g.append(P(polys(G['flag'], 10)[0], '#e8b729'))
    x0, x1 = 231.04, 233.76
    for j in range(4):                       # four red stripes on the yellow, following the waving edge
        f0, f1 = (1 + 2 * j) / 9, (2 + 2 * j) / 9
        row = []
        for i in range(9):
            x = x0 + (x1 - x0) * i / 8
            yt = 95.8 + 0.25 * math.sin((x - x0) * 2.3) - 0.05 * (x - x0)
            row.append((x, yt + 1.8 * f0, yt + 1.8 * f1))
        g.append(P([(x, a) for x, a, b in row] + [(x, b) for x, a, b in row[::-1]], '#c4362a'))
    return '\n'.join(g)


def portal():
    """The Portal de la Costa Brava: two arcs of rusted corten steel, their right-hand edges in the sun."""
    g = []
    for sp in polys(G['portal'], 10):
        g.append(P(sp, '#6b3a22'))
        half = sp[len(sp) // 2:]
        g.append(P([(x + 0.12, y) for x, y in half] + half[::-1], '#9b5a34'))
    return '\n'.join(g)


def front(rnd):
    """The beach of S'Abanell, its sea wall and promenade (umbrella pines, palms, lamp posts, shrubs) and the kiosk."""
    raw = re.findall(r'M[^M]*', G['front'])
    ground = [p for p in polys(raw[0])[0] if p[1] < 159.9] + [(226.5, 166), (-4, 166)]   # down under the forecast
    gtop = top_fn(ground)
    out = []
    # --- the promenade's trees from the old drawing: umbrella pines (curved crowns, forked trunk) and palms
    pines, palms, crowns = [], [], []
    for r in raw[1:-1]:
        if 'C' in r:
            crowns.append(polys(r)[0])
        elif 'Q' in r:
            palms[-1][1].append(r)
        else:
            pp = polys(r)[0]
            if len(pp) == 4:
                palms.append((pp, []))
            else:
                pines.append((crowns, pp))
                crowns = []
    c = Canvas()
    for x in [8 + 21.5 * i for i in range(7)]:                              # lamp posts
        c.add(1, R(x - 0.13, 127.4, x + 0.13, 138, '#6f7276'))
        c.add(1, R(x - 0.13, 127.2, x + 1.1, 127.5, '#6f7276'))
        c.add(2, R(x + 0.7, 127.4, x + 1.3, 127.75, '#e9e6de'))
    for crowns, trunk in pines:
        c.add(3, P(trunk, '#6a5140'))
        c.add(4, P([(x + 0.2, y) for x, y in trunk], '#8c6c52', 0.8))
        x0, y0, x1, y1 = bbox([p for cr in crowns for p in cr])
        w, h = x1 - x0, y1 - y0
        # a broad flat umbrella: dark underneath, lobes of needles lit on top and to the right
        c.addp(5, blob_pts((x0 + x1) / 2, y1 - h * 0.3, w * 0.5, h * 0.3, rnd, 7), '#2c3f25')
        for j in range(6):
            c.addp(6, blob_pts(x0 + w * (0.08 + 0.168 * j), y0 + h * 0.5 + rnd.uniform(-0.3, 0.3), w * 0.13, h * 0.34, rnd), '#3c5630')
        for j in range(5):
            c.addp(7, blob_pts(x0 + w * (0.17 + 0.165 * j) + 0.35, y0 + h * 0.32 + rnd.uniform(-0.2, 0.2), w * 0.1, h * 0.2, rnd),
                   '#557140')
        for j in range(2):
            c.addp(8, blob_pts(x1 - w * (0.15 + 0.3 * j), y0 + h * 0.25, w * 0.07, h * 0.13, rnd), '#6a874a')
    lit, shade = [], []
    for trunk, fronds in palms:
        c.add(3, P([(x, min(138.3, y)) for x, y in trunk], '#857055'))
        c.add(4, P([(x + 0.25, min(138.3, y)) for x, y in trunk[1:3]] + [(x, min(138.3, y)) for x, y in trunk[1:3][::-1]], '#a08a6a'))
        hub = min(p[1] for p in trunk)
        for f in fronds:            # the old drawing's fronds, as they are: lit when they reach up or to the right
            pts = polys(f, 6)[0]
            up = sum(p[0] for p in pts) / len(pts) > trunk[0][0] or min(p[1] for p in pts) < hub - 1.2
            (lit if up else shade).append(f.strip())
    c.add(9, '<path fill="#475f33" d="%s"/>' % ''.join(shade))
    c.add(10, '<path fill="#64803f" d="%s"/>' % ''.join(lit))
    out.append(c.svg())
    # --- shrubs along the promenade (the old drawing's low band), up to the isthmus
    c = Canvas()
    ht = top_fn(TOWN[15])
    c.add(1, P([(-4, 134.6), (137.5, 134.6), (137.5, 138.5), (-4, 138.5)], '#465a32'))
    x = -4
    while x < 137:
        t = ht(min(max(x, -3.9), 169.9)) or 133
        r = rnd.uniform(1.6, 3.4)
        c.addp(2, blob_pts(x, t + 1.7, r, r * 0.6, rnd, 6), rnd.choice(['#3f5630', '#4a6236', '#556a3a']))
        if rnd.random() < 0.6:
            c.addp(3, blob_pts(x + r * 0.3, t + 1.1, r * 0.5, r * 0.3, rnd, 5), rnd.choice(['#6a8148', '#5f7840']))
        x += r * rnd.uniform(1.0, 1.6)
    out.append(c.svg())
    # --- the sea wall at the back of the beach (cream cap, its face) and the beach of coarse golden sand
    wall_top = [(x, gtop(x) - 1.6) for x in [-4 + 2 * i for i in range(81)] if gtop(x) is not None]
    out.append(P(wall_top + [(x, y + 2.0) for x, y in wall_top[::-1]], '#d4cab6'))
    out.append(P(wall_top + [(x, y + 0.4) for x, y in wall_top[::-1]], '#ede7da'))
    out.append(P(ground, 'url(#gSandD)'))

    def along(line, step=1.0):
        pts = []
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            n = max(1, int(math.hypot(bx - ax, by - ay) / step))
            pts += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
        return pts + [line[-1]]
    shore = along([p for p in ground if p[0] >= 158 and p[1] < 165] + [(226.5, 166)])
    # the beach slopes down to the water from a berm running parallel to it (converging at the isthmus):
    # its damp face a little darker
    berm = along([(154, 137.3), (159, 139.0), (165, 142.0), (172, 147.0), (179, 153.0), (185, 159.5), (189.5, 166)])
    face = berm + [(226.5, 166)] + [p for p in shore[::-1] if p[1] < 165.9]
    out.append(P(face, '#bd9f74', 0.25, prec=1))
    # the wet band on the sand, the shallows lighter and greener, the swash and the surf further out
    out.append(P(shore + [(x - 3.0 - 0.7 * math.sin(y * 0.9), y + 0.4) for x, y in shore[::-1]], SAND['wet2'], prec=1))
    out.append(P(shore + [(x - 1.2, y + 0.2) for x, y in shore[::-1]], SAND['wet'], prec=1))
    out.append(P(shore + [(x + 4.5 + 1.2 * math.sin(y * 0.8), y - 1.1) for x, y in shore[::-1]], '#5a9ab2', 0.45, prec=1))
    out.append(P([(x + 0.15, y) for x, y in shore] + [(x - 0.45 - 0.35 * (1 + math.sin(y * 3.1)), y + 0.15) for x, y in shore[::-1]],
                 '#f2f5f3', 0.95, prec=1))
    c = Canvas()
    for z, (off, op, thick) in enumerate([(1.5, 0.8, 0.6), (3.6, 0.55, 0.5), (6.8, 0.35, 0.4)]):
        line = [(x + off * 1.25 + 0.5 * math.sin(y * 0.6 + z), y - off * 0.3) for x, y in shore]
        j = rnd.randint(0, 3)
        while j < len(line) - 2:
            n = rnd.randint(5, 16)
            seg = line[j:j + n]
            if len(seg) > 2:
                th = thick * rnd.uniform(0.6, 1.4)
                mid = len(seg) // 2
                lower = [(x - th * 1.2 * (1 - abs(i - mid) / (mid + 1)), y + th * 0.5 * (1 - abs(i - mid) / (mid + 1)))
                         for i, (x, y) in enumerate(seg)]
                c.add(z, P(seg + lower[::-1], '#eef3f3', op, prec=1))
            j += n + rnd.randint(2, 7)
    out.append(c.svg())
    # footprints and wind ripples, soft
    c = Canvas()
    for i in range(45):
        x = rnd.uniform(-4, 190)
        t = gtop(x)
        if t is None:
            continue
        y = rnd.uniform(t + 1.5, 165)
        if x > 150 and (x - 160) > (y - 137) * 0.45:
            continue
        near = (y - 138) / 26
        c.add(1, R(x, y, x + rnd.uniform(0.6, 2.0) * (0.5 + near), y + 0.15 + 0.25 * near, '#b89c74', 0.45))
    out.append(c.svg())
    # --- the beach kiosk (the old drawing's), white with a red roof
    out.append(R(60, 134.6, 71, 139, '#eeeae2'))
    out.append(R(60, 134.6, 61.2, 139, '#cdc9c0'))
    out.append(P([(59.2, 134.6), (61, 133.2), (70, 133.2), (71.8, 134.6)], '#b3493b'))
    out.append(P([(59.2, 134.6), (61, 133.2), (61.6, 133.2), (60.2, 134.6)], '#8f3a2f'))
    out.append(R(62, 135.5, 69.4, 137.0, '#4b4f55'))
    out.append(R(61.6, 137.0, 69.8, 137.4, '#d9d4c9'))
    return '\n'.join(out)


DEFS = '''
<linearGradient id="gFarD" gradientUnits="userSpaceOnUse" x1="0" y1="100" x2="0" y2="134"><stop offset="0" stop-color="#9eaebb"/><stop offset="1" stop-color="#b3bfca"/></linearGradient>
<linearGradient id="gHillD" gradientUnits="userSpaceOnUse" x1="0" y1="62" x2="0" y2="134"><stop offset="0" stop-color="#53634b"/><stop offset="1" stop-color="#435740"/></linearGradient>
<linearGradient id="gKeep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#94826a"/><stop offset="0.45" stop-color="#b3a07f"/><stop offset="1" stop-color="#cfbc98"/></linearGradient>
<linearGradient id="gSeaDay" gradientUnits="userSpaceOnUse" x1="0" y1="134" x2="0" y2="166"><stop offset="0" stop-color="#7aa7c6"/><stop offset="0.12" stop-color="#4f86b0"/><stop offset="0.5" stop-color="#346d9a"/><stop offset="1" stop-color="#2a5d88"/></linearGradient>
<linearGradient id="gRockFoot" gradientUnits="userSpaceOnUse" x1="0" y1="124" x2="0" y2="137"><stop offset="0" stop-color="#4a3826" stop-opacity="0"/><stop offset="1" stop-color="#4a3826" stop-opacity="0.35"/></linearGradient>
<linearGradient id="gSandD" gradientUnits="userSpaceOnUse" x1="0" y1="137" x2="0" y2="162"><stop offset="0" stop-color="#e2cfa9"/><stop offset="0.3" stop-color="#d8bd90"/><stop offset="1" stop-color="#c9a87a"/></linearGradient>
'''


LAYER_SEEDS = {}   # a seed per layer when one should differ from SEED, e.g. {'rock': 11}


def build():
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % DEFS]
    layers = [('far', far_ridge), ('hill', hill), ('ridge', ridge_trees), ('summit', summit), ('sea', sea), ('port', port),
              ('town', town), ('church', church), ('rock', rock), ('front', front), ('portal', portal)]
    for name, f in layers:
        out.append('<!-- %s -->' % name)
        if f.__code__.co_argcount:      # each layer draws from its own random stream
            out.append(f(random.Random('%s-%d' % (name, LAYER_SEEDS.get(name, SEED)))))
        else:
            out.append(f())
    out.append('</svg>')
    open(OUT, 'w').write('\n'.join(x for x in out if x))


build()
print('ok', OUT)
