#!/usr/bin/env python3
"""Terrassa's painted day skyline (assets/skylines/terrassa_day.svg), drawn from photos of the real place.

Keeps the measured geometry of the old grey day skyline, read from terrassa_night.svg (the Masia Freixa, the Torre del
Palau, the Seu d'Egara, the brick xemeneies, the SRTM ridge profiles of La Mola and Montserrat, the town outlines) and
paints it from Wikimedia Commons photos ("credits" in assets/skylines/terrassa.json):
  * La Mola / Sant Llorenc del Munt: a blue-grey forested massif in the haze, with faint pinkish conglomerate cliff
    bands under the flat summit and the monastery on top; the Obac foothills greener; Montserrat lavender, far off
  * far town (1 m ~ 0.42 dp): the 8-12 storey blocks of the north of town, beige, cream and brick with balcony bands,
    and a few saw-tooth roofed textile factories
  * near town (1 m ~ 0.6 dp): the old centre, 3-5 storey houses rendered cream, ochre or salmon, or in bare brick,
    flat terraces (terrats) and low terracotta roofs; brick chimneys; the brick vaults of the Vapor Aymerich
  * the Torre del Palau in rounded river-stone rubble, the Seu d'Egara in golden Romanesque stone among cypresses
  * the Masia Freixa (1 m ~ 3.3 dp): white walls, grey granular vaults with wave-edged rims, dark green louvred
    shutters in parabolic openings, the white belvedere tower, on the sandy plaza of the Parc de Sant Jordi with its
    plane trees and fan palms
  * front: the rooftops south of the centre (1 m ~ 1.2 dp): terracotta gables, bare-brick walls, terraces with
    parapets, water tanks and aerials, 1960s blocks with balcony bands and awnings, a stone pine

Light: the view looks north, so the sun stands behind the viewer all day, from behind-right in the morning to
behind-left in the afternoon. We take the afternoon side (the app's reference time is 14:30, sun in the south-west):
fronts are sunlit, walls and slopes facing left are lit, faces turned right are in shade, and shadows fall to the
right. This also matches the shade side already measured on the Masia tower.

usage: tools/daypaint/terrassa.py assets/skylines/terrassa_night.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/terrassa_day.svg
"""
import math
import random
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 5
svg = open(SRC).read()
ELS = re.findall(r'<(path|rect)\b([^>]*?)/?>', svg)
BOTTOM = 162.5
COARSE = False


# ------------------------------------------------------------------ helpers
def attr(a, k):
    m = re.search(r'\b%s="([^"]*)"' % k, a)
    return m.group(1) if m else None


def subpaths(d):
    return [[(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sp)]
            for sp in re.findall(r'M[^M]*', d)]


# The measured outlines come from terrassa_night.svg (same geometry as the old grey day skyline), by role:
ROLES = ['url(#gMont)', 'url(#gFar)', 'url(#gFoot)', 'url(#gTownF)', '#26222a', 'url(#gMid)', 'url(#gTorre)',
         'url(#gDome)', 'url(#gWall)', '#3a4150', 'url(#gBand)', '#25262e', '#dfe5eb', '#1a1b22', '#17161c']
BYFILL = {attr(a, 'fill'): attr(a, 'd') for t, a in ELS if t == 'path'}
# the Bobila Almirall chimney stood in the old day skyline only (the night one leaves it dark), so it is kept here
ALMIRALL = ('M178.59,148L178.59,131.62L178.85,131.22L179.27,113.26L179.03,112.91L179.03,112.4L180.83,112.4L180.83,112.91'
            'L180.59,113.26L181.01,131.22L181.27,131.62L181.27,148Z')


def D(i):
    """Outline group i: 0 Montserrat, 1 La Mola ridge + monastery + mast, 2 foothills, 3 far town, 4 chimneys and the
    Vapor Aymerich, 5 near town, 6 Torre del Palau + Seu d'Egara + cypresses + Almirall chimney, 7 Masia vaults,
    8 Masia walls, 9 tower shade, 10 vault rims, 11 openings, 12 porch rib, 13 balustrade, 14 front row and trees."""
    if i == 6:
        return BYFILL['url(#gTorre)'] + BYFILL['#2a2427'] + ALMIRALL
    return BYFILL[ROLES[i]]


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


def R(x0, y0, x1, y1, fill, op=None):
    if x1 - x0 <= 0.01 or y1 - y0 <= 0.01:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    if COARSE and x1 - x0 >= 0.3 and y1 - y0 >= 0.3:   # town detail: 0.1 dp is plenty and keeps the file small
        x0, y0, x1, y1 = (round(v, 1) for v in (x0, y0, x1, y1))
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"%s/>' % (x0, y0, x1 - x0, y1 - y0, fill, o)


def P(pts, fill, op=None, fine=None):
    if len(pts) < 3:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    f = '%.2f,%.2f' if (fine if fine is not None else not COARSE) else '%.1f,%.1f'
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join(f % p for p in pts), fill, o)


def simplify(pts, tol):
    """Douglas-Peucker on an open polyline."""
    if len(pts) < 3:
        return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy) or 1e-9
    best, bi = -1, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * (pts[i][0] - ax) - dx * (pts[i][1] - ay)) / L
        if d > best:
            best, bi = d, i
    if best <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[:bi + 1], tol)[:-1] + simplify(pts[bi:], tol)


def clip(pts, axis, v, keep_greater):
    """Sutherland-Hodgman against one axis-aligned half plane."""
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        ina = a[axis] >= v if keep_greater else a[axis] <= v
        inb = b[axis] >= v if keep_greater else b[axis] <= v
        if ina:
            out.append(a)
        if ina != inb:
            t = (v - a[axis]) / (b[axis] - a[axis])
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def span_at(pts, y):
    """x extent of a polygon on the scanline y (outermost crossings)."""
    xs = []
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        if (ay - y) * (by - y) <= 0 and ay != by:
            xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
    return (min(xs), max(xs)) if len(xs) >= 2 else None


def bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def blob(cx, cy, rx, ry, rnd, n=11, jit=0.14):
    a0 = rnd.uniform(0, 6.283)
    pts = []
    for i in range(n):
        a = a0 + 6.283 * i / n
        r = 1 + rnd.uniform(-jit, jit)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return pts


def profile(pts):
    """top(x) of a ridge outline (its upper edge)."""
    top = [p for p in pts if p[1] < 151]
    top.sort()

    def at(x):
        best = 999
        for (ax, ay), (bx, by) in zip(top, top[1:]):
            if ax <= x <= bx and bx > ax:
                best = min(best, ay + (by - ay) * (x - ax) / (bx - ax))
        return best
    return at


class Layer:
    """Shapes collected in passes (walls, then shade, then windows, ...) so same-coloured details of a whole row end
    up next to each other and svgpack can merge them."""

    def __init__(self):
        self.p = {}

    def add(self, k, s):
        if s:
            self.p.setdefault(k, []).append(s)

    def svg(self):
        return '\n'.join(s for k in sorted(self.p) for s in self.p[k])


# ------------------------------------------------------------------ palette (from the reference photos)
HAZE = '#bfcad7'
WIN = '#3c3f46'
RAIL = '#2f3136'
RENDER = ['#e9dec7', '#dccaa7', '#eeeae1', '#d8b98a', '#e0bfa4', '#d2c8b6', '#e6d5a9', '#e3d3c0', '#cfb79a', '#e8e0cf', '#d9c3a1']
BRICK = ['#a35d42', '#97553c', '#ab6a4f', '#9e6550', '#a9664a']
ROOF = ['#b4603e', '#a9593b', '#bd6d4a', '#a05b41', '#b66f55']
BLIND = ['#ddd2bb', '#ebe7de', '#bfb9ad', '#d6c39f']
SHUT = ['#55705b', '#7a5c45', '#4f6a63']
AWN = ['#4b7a60', '#c48a42', '#cbb994', '#9a4b3b', '#5d7d97']
CONCRETE = '#d8cfbd'


def haze(c, k):
    return mix(c, HAZE, k)


def tops_of(rects):
    def at(x):
        best = 999
        for x0, x1, t in rects:
            if x0 - 0.05 <= x <= x1 + 0.05:
                best = min(best, t)
        return best
    return at


# ------------------------------------------------------------------ mountains
def mountains(rnd):
    g = []
    mont = subpaths(D(0))[0]
    g.append(P(simplify(mont, 0.03), 'url(#gMont)'))
    # Montserrat's needles: faint lit left flanks of the bigger pinnacles
    top = profile(mont)
    x = -9.5
    while x < 54:
        x += rnd.uniform(1.6, 3.2)
        y = top(x)
        if y > 990:
            continue
        h = rnd.uniform(2.0, 4.5)
        g.append(P([(x - 0.9, y + h), (x - 0.2, y + 0.35), (x + 0.15, y + 0.6), (x - 0.1, y + h)], '#bcbccb', 0.7))
    ridge, mon, ant = subpaths(D(1))
    g.append(P(simplify(ridge, 0.03), 'url(#gMola)'))
    top = profile(ridge)
    # La Mola's south face: broken, nearly level bands of pinkish conglomerate cliff under the flat summit (the strata
    # lie flat, so the bands follow the contours, not the skyline), fading downhill into the holm-oak forest
    for (xa, xb, offs) in [(76, 200, (1.3, 2.9, 4.7)), (10, 60, (1.3,))]:
        summit = min(top(x / 2.0) for x in range(int(xa * 2), int(xb * 2)))
        for n, off in enumerate(offs):
            y = summit + off
            op = 0.5 - 0.09 * n
            x = xa + rnd.uniform(0, 3)
            while x < xb:
                w = rnd.uniform(2.5, 8.5)
                yy = y + rnd.uniform(-0.35, 0.35)
                xs = [x + w * i / 4 for i in range(5)]
                if all(top(v) < yy - 0.35 for v in xs):
                    t = rnd.uniform(0.28, 0.6)
                    up = [(v, yy + rnd.uniform(-0.08, 0.08)) for v in xs]
                    dn = [(v, yy + t * (0.55 if i in (0, 4) else 1)) for i, v in enumerate(xs)]
                    g.append(P(up + dn[::-1], '#aca4a5', op, fine=False))
                    g.append(P(dn + [(v, py + 0.18) for v, py in dn[::-1]], '#6d7c86', op * 0.4, fine=False))
                x += w + rnd.uniform(1.0, 5.5)
    # the summit plateau (grass and rock), the monastery and its mast
    pl = [(x / 4.0, top(x / 4.0)) for x in range(int(122 * 4), int(150 * 4))]
    pl = [p for p in pl if p[1] < 990]
    g.append(P(pl + [(p[0], p[1] + 0.55) for p in pl[::-1]], '#99a09a', 0.8))
    x0, y0, x1, y1 = bbox(mon)
    g.append(R(x0, y0, x1, y1, '#bcb3a5'))
    g.append(R(x0 + (x1 - x0) * 0.62, y0, x1, y1, '#a29a8f'))
    g.append(R(x0 - 0.15, y0 - 0.25, x1 + 0.15, y0 + 0.1, '#a68f7f'))
    g.append(P(ant, '#9a9aa2'))
    foot = subpaths(D(2))[0]
    g.append(P(simplify(foot, 0.03), 'url(#gFoot)'))
    # forest texture on the foothills: darker crowns along the slopes, a few lighter clearings
    ftop = profile(foot)
    for i in range(95):
        x = rnd.uniform(-7, 384)
        ty = ftop(x)
        if ty > 990:
            continue
        y = ty + rnd.uniform(0.4, 5.5)
        g.append(P(blob(x, y, rnd.uniform(0.8, 2.2), rnd.uniform(0.35, 0.7), rnd, 7), rnd.choice(['#64776a', '#6a7d6e']), fine=False))
    return '\n'.join(g)


# ------------------------------------------------------------------ town rows
def far_town(vis):
    """The 8-12 storey blocks of the north of town and saw-tooth factories, 1 m ~ 0.42 dp, deep in the haze."""
    rnd = random.Random(SEED * 7 + 1)
    k = 0.40
    L = Layer()
    st = 1.28
    prev = None
    for sp in subpaths(D(3)):
        x0, top, x1, bot = bbox(sp)
        w = x1 - x0
        if bot < 147:          # a rooftop box (stairs, lift) on the block before
            c = mul(prev, 0.93)
            L.add(0, P(sp, haze(c, k)))
            L.add(1, R(x0 + w * 0.6, top, x1, bot, haze(mul(c, 0.8), k)))
            continue
        vb = min(vis(x0 + 0.5), vis(x1 - 0.5), vis((x0 + x1) / 2)) - 0.2
        if len(sp) > 4:        # saw-tooth weaving shed: brick walls, the sloped roofs facing us
            wall = rnd.choice(BRICK)
            low = max(p[1] for p in sp if p[1] < 147)
            L.add(0, P(sp, haze(wall, k)))
            L.add(6, P(clip(sp, 1, low + 0.15, False), haze(rnd.choice(['#a7a39b', '#b2765c']), k)))
            L.add(7, R(x0, low + 0.15, x1, low + 0.45, haze('#6e6a66', k)))
            y = low + 1.2
            while y < vb:
                n = max(2, int(w / 1.5))
                gap = (w - n * 0.6) / (n + 1)
                for i in range(n):
                    xx = x0 + gap + i * (0.6 + gap)
                    L.add(3, R(xx, y, xx + 0.6, y + 0.9, haze(WIN, k)))
                y += 1.6
            prev = wall
            continue
        tall = top < 126.5
        kind = rnd.choices(['brick', 'render', 'white'], [0.35, 0.45, 0.2] if tall else [0.3, 0.55, 0.15])[0]
        wall = {'brick': rnd.choice(BRICK), 'render': rnd.choice(RENDER), 'white': rnd.choice(['#ece9e2', '#e3e1db'])}[kind]
        L.add(0, P(sp, haze(wall, k)))
        L.add(5, R(x0, top, x1, top + 0.3, haze(mul(wall, 1.06), k)))
        y = top + 0.75
        balc = rnd.random() < (0.7 if tall else 0.4)
        while y < vb:
            if balc:                                   # a balcony band: slab, dark recess and parapet
                L.add(2, R(x0 + 0.3, y, x1 - 0.3, y + 0.62, haze(mul(wall, 0.62), k)))
                L.add(4, R(x0 + 0.3, y + 0.62, x1 - 0.3, y + 0.95, haze(CONCRETE if kind == 'brick' else mul(wall, 1.05), k)))
            else:
                n = max(1, int(w / 1.25))
                gap = (w - n * 0.5) / (n + 1)
                for i in range(n):
                    xx = x0 + gap + i * (0.5 + gap)
                    L.add(3, R(xx, y, xx + 0.5, y + 0.62, haze(WIN, k)))
                if kind == 'brick':
                    L.add(4, R(x0, y + 0.85, x1, y + 1.02, haze(CONCRETE, k)))
            y += st
        prev = wall
    # side walls in shade where a block stands above its right-hand neighbour
    return L.svg()


def mid_town(vis, ground_rects):
    """The old centre, 1 m ~ 0.6 dp: 3-5 storey houses, cream, ochre, salmon or bare brick; terraces and low roofs."""
    rnd = random.Random(SEED * 11 + 3)
    k = 0.2
    L = Layer()
    st = 1.85
    prev = None
    blocks = []
    for sp in subpaths(D(5)):
        x0, top, x1, bot = bbox(sp)
        w = x1 - x0
        if bot < 147:          # rooftop box: stair housing with a tiny pent roof, or a water tank
            c = mul(prev, 0.95)
            if rnd.random() < 0.3 and w < 1.8:
                L.add(6, P(blob((x0 + x1) / 2, bot - 0.45, w * 0.45, 0.45, rnd, 8), haze('#d9d6ce', k)))
                L.add(7, R((x0 + x1) / 2, bot - 0.9, x1 - 0.1, bot, haze('#a9a7a1', k)))
            else:
                L.add(6, P(sp, haze(c, k)))
                L.add(7, R(x0 + w * 0.62, top, x1, bot, haze(mul(c, 0.8), k)))
                L.add(7, R(x0 - 0.15, top - 0.25, x1 + 0.15, top + 0.05, haze(rnd.choice(ROOF), k)))
            continue
        vb = min(vis(x0 + 0.4), vis(x1 - 0.4), vis((x0 + x1) / 2)) - 0.1
        kind = rnd.choices(['render', 'brick', 'white'], [0.6, 0.28, 0.12])[0]
        wall = {'brick': rnd.choice(BRICK), 'render': rnd.choice(RENDER), 'white': rnd.choice(['#efece5', '#e7e3da'])}[kind]
        roof = rnd.random() < 0.38
        L.add(0, P(sp, haze(wall, k)))
        eave = top
        if roof:               # low tiled roof, eave side towards us
            rc = rnd.choice(ROOF)
            eave = top + 0.9
            L.add(6, P([(x0 - 0.2, eave), (x0 + 0.8, top), (x1 - 0.8, top), (x1 + 0.2, eave)], haze(rc, k)))
            L.add(7, R(x0 - 0.2, eave - 0.2, x1 + 0.2, eave, haze(mul(rc, 0.84), k)))
            L.add(5, R(x0, eave, x1, eave + 0.3, haze(mul(wall, 0.75), k)))
        else:                  # flat terrace: parapet cap and its shadow line
            L.add(5, R(x0, top, x1, top + 0.28, haze(mul(wall, 1.07), k)))
            L.add(5, R(x0, top + 0.28, x1, top + 0.48, haze(mul(wall, 0.84), k)))
        n = max(1, int(w / 1.9))
        ww, wh = 0.72, 1.05
        gap = (w - n * ww) / (n + 1)
        y = eave + 0.65
        row = 0
        balc = rnd.random() < 0.55
        while y < vb:
            for i in range(n):
                xx = x0 + gap + i * (ww + gap)
                L.add(2, R(xx, y, xx + ww, y + wh, haze(WIN, k)))
                r = rnd.random()
                if r < 0.45:
                    L.add(3, R(xx, y, xx + ww, y + wh * rnd.choice([0.3, 0.5, 0.7]), haze(rnd.choice(BLIND), k)))
                elif r < 0.6:
                    L.add(3, R(xx - 0.3, y, xx, y + wh, haze(rnd.choice(SHUT), k)))
                    L.add(3, R(xx + ww, y, xx + ww + 0.3, y + wh, haze(rnd.choice(SHUT), k)))
                if balc and row < 4:
                    L.add(4, R(xx - 0.2, y + wh, xx + ww + 0.2, y + wh + 0.18, haze(mul(wall, 1.05), k)))
                    L.add(4, R(xx - 0.2, y + wh - 0.42, xx + ww + 0.2, y + wh - 0.32, haze(RAIL, k), 0.8))
            y += st
            row += 1
        blocks.append((x0, x1, top, wall))
        prev = wall
    blocks.sort()
    for (a0, a1, at, aw), (b0, b1, bt, bw) in zip(blocks, blocks[1:]):
        if at < bt - 0.6 and abs(a1 - b0) < 0.3:
            L.add(1, R(a1 - 0.45, at + 0.3, a1, bt, haze(mul(aw, 0.76), k)))
    return L.svg()


# ------------------------------------------------------------------ chimneys, factories, old town landmarks
def chimney(g, sp, k):
    """A brick xemeneia: tapered shaft, lit on the left, crown ring at the top."""
    x0, top, x1, bot = bbox(sp)
    cx = (x0 + x1) / 2
    lit, sh = haze('#a8634a', k), haze('#7f4a39', k)
    g.append(P(sp, lit))
    g.append(P(clip(sp, 0, cx + (x1 - x0) * 0.08, True), sh))
    g.append(R(x0, top, x1, top + 0.45, haze('#8c5442', k)))                 # crown
    g.append(R(x0 + (x1 - x0) * 0.18, top + 0.45, x1 - (x1 - x0) * 0.18, top + 0.7, haze('#5e392e', k)))
    for f in (0.33, 0.62):                                                   # iron hoops
        y = top + (bot - top) * f * 0.5
        s = span_at(sp, y)
        if s:
            g.append(R(s[0], y, s[1], y + 0.12, haze('#6b4438', k), 0.8))


def factories_and_chimneys(rnd):
    g = []
    subs = subpaths(D(4))
    for j, sp in enumerate(subs):
        if j in (3, 4):        # the Vapor Aymerich's brick vaults with their north-light skylights
            k = 0.2
            x0, top, x1, bot = bbox(sp)
            g.append(P(sp, haze('#b56a47', k)))
            g.append(P(clip(sp, 1, 131.9, False), haze('#c27a55', k)))
            x = x0
            while x < x1 - 0.5:
                g.append(R(x + 0.95, 131.35, x + 1.55, 131.75, haze('#d9dde0', k)))   # skylight glazing
                g.append(R(x + 1.55, 131.2, x + 1.95, 132.1, haze('#8e5038', k)))       # vault in shade
                x += 3.86
            g.append(R(x0, 131.9, x1, 132.25, haze('#8e5038', k)))
            for xx in (x0 + 1.2, x0 + 4.5, x0 + 7.8):
                g.append(P([(xx, 135.2), (xx, 133.6), (xx + 0.5, 133.0), (xx + 1.0, 133.6), (xx + 1.0, 135.2)], haze('#3f3c3e', k)))
        else:
            chimney(g, sp, 0.24)
    return '\n'.join(g)


def old_town_landmarks(rnd):
    """Torre del Palau, the three churches of the Seu d'Egara with their cypresses, and the Almirall chimney."""
    g = []
    subs = subpaths(D(6))
    k = 0.14
    # Torre del Palau: round tower of rounded river stones, corbelled and crenellated top
    tw = subs[0]
    x0, top, x1, bot = bbox(tw)
    g.append(P(tw, haze('#bba486', k)))
    g.append(P(clip(tw, 0, x0 + (x1 - x0) * 0.62, True), haze('#937e66', k)))
    g.append(P(clip(clip(tw, 0, x0 + (x1 - x0) * 0.22, True), 0, x0 + (x1 - x0) * 0.62, False), haze('#ac9577', k)))
    g.append(R(x0, 119.0, x1, 120.25, haze('#a48d70', k)))                    # machicolation band
    for xx in (x0 + 0.5, x0 + 1.9, x0 + 3.3):
        g.append(R(xx, 119.75, xx + 0.5, 120.25, haze('#6d5d4c', k)))
    for sp in subs[1:4]:
        g.append(P(sp, haze('#b39c7e', k)))
    g.append(P(subs[4], haze('#5a5a5e', k)))
    g.append(R(98.45, 116.3, 99.6, 117.0, haze('#c9443a', k)))               # the flag (senyera, by day a red patch)
    g.append(R(98.75, 116.55, 99.6, 116.75, haze('#e8c54a', k)))
    rng = random.Random(4)
    for i in range(26):                                                       # stone texture
        xx, yy = rng.uniform(x0 + 0.4, x1 - 0.6), rng.uniform(120.6, 136)
        g.append(R(xx, yy, xx + rng.uniform(0.35, 0.6), yy + 0.28, haze(rng.choice(['#a08a6e', '#c7b394', '#8e7a63']), k)))
    g.append(R(99.1, 124.0, 99.55, 125.1, haze('#3e3631', k)))               # loophole window
    # Seu d'Egara: Sant Pere with its bell gable, Sant Miquel with the little lantern, Santa Maria's tower
    stone, stoneS, roof = haze('#c39d70', k), haze('#9a7656', k), haze('#a95d41', k)
    for j in (5, 6, 7):
        sp = subs[j]
        x0, top, x1, bot = bbox(sp)
        g.append(P(sp, stone))
        g.append(P(clip(sp, 0, x1 - (x1 - x0) * 0.22, True), stoneS))
    # roofs: Sant Pere and Santa Maria pitched, stone-slab and tile
    g.append(P([(113.3, 129.65), (117.1, 128.35), (117.1, 128.9), (114.2, 130.1)], roof))
    g.append(P([(119.8, 128.35), (122.7, 129.65), (121.9, 130.1), (119.8, 128.9)], mul(roof, 0.85)))
    for bx in (117.35, 118.65):                                                # the bell gable's two arches
        g.append(P([(bx, 127.1), (bx, 126.3), (bx + 0.35, 125.95), (bx + 0.7, 126.3), (bx + 0.7, 127.1)], haze('#4a3a30', k)))
    g.append(R(117.1, 125.6, 119.8, 125.85, haze('#a7825f', k)))
    g.append(R(126.0, 128.2, 126.8, 129.2, haze('#5b4e45', k)))
    g.append(P([(124.85, 128.05), (126.4, 127.05), (127.95, 128.05)], haze('#9b6a55', k)))
    g.append(P([(133.85, 123.55), (135.55, 122.1), (137.25, 123.55)], haze('#9b6a55', k)))
    g.append(P([(135.55, 122.1), (137.25, 123.55), (135.55, 123.55)], haze('#7f5747', k)))
    for by in (124.2, 126.0):                                                  # Santa Maria's lombard windows
        g.append(R(134.6, by, 135.15, by + 0.9, haze('#4a3a30', k)))
        g.append(R(135.95, by, 136.5, by + 0.9, haze('#4a3a30', k)))
    g.append(R(133.9, 125.65, 137.2, 125.85, haze('#a7825f', k)))
    for sp in (subs[5], subs[6], subs[7]):                                     # rubble stone courses
        x0, top, x1, bot = bbox(sp)
        y = top + 2.2
        while y < 134:
            s_ = span_at(sp, y)
            if s_:
                g.append(R(s_[0] + 0.2, y, s_[1] - 0.2, y + 0.1, haze('#a9855f', k), 0.6))
            y += 0.9
    g.append(R(130.1, 129.1, 133.9, 129.8, mul(roof, 0.9)))
    g.append(R(137.2, 128.5, 140.1, 129.2, mul(roof, 0.82)))
    for j in (8, 9, 10):                                                     # cypresses
        sp = subs[j]
        x0, top, x1, bot = bbox(sp)
        g.append(P(sp, haze('#465f3a', k)))
        g.append(P(clip(sp, 0, (x0 + x1) / 2 + 0.05, True), haze('#34492e', k)))
    chimney(g, subs[11], 0.1)                                                # Almirall brickworks
    return '\n'.join(g)


# ------------------------------------------------------------------ the park around the Masia
def palm(g, x, base, top, rnd):
    """A Washingtonia fan palm: slim grey-brown trunk, a ball of fan leaves and the dry skirt under it."""
    g.append(P([(x - 0.42, base), (x - 0.28, top + 2), (x + 0.28, top + 2), (x + 0.42, base)], '#8e7b63'))
    g.append(P([(x + 0.05, base), (x + 0.12, top + 2), (x + 0.28, top + 2), (x + 0.42, base)], '#6f604f'))
    g.append(P([(x - 0.9, top + 1.2), (x + 0.9, top + 1.2), (x + 0.6, top + 3.6), (x - 0.6, top + 3.6)], '#9c8462'))
    for i in range(13):
        a = math.pi * (1.05 + 0.9 * i / 12)
        L = rnd.uniform(2.6, 3.4)
        ex, ey = x + L * math.cos(a), top + 1.3 + L * math.sin(a) * 0.85
        c = '#6a8743' if ex < x else '#4f6a35'
        g.append(P([(x, top + 1.5), (ex - 0.5, ey - 0.15), (ex + 0.5, ey + 0.15)], c))
    for i in range(6):
        a = math.pi * (0.1 + 0.8 * i / 5)
        ex, ey = x + 2.6 * math.cos(a), top + 1.4 + 1.6 * math.sin(a)
        g.append(P([(x, top + 1.4), (ex - 0.45, ey), (ex + 0.45, ey)], '#4a6232'))


def crown(g, cx, top, w, h, rnd, lit=('#7d9349', '#71893f'), mid='#5c773b', sh='#435c30', dens=1.0):
    """A broadleaf crown (plane tree, holm oak) built from clumps: dark mass, mid clumps, sunlit clumps upper-left."""
    cy = top + h / 2
    g.append(P(blob(cx, cy + h * 0.06, w / 2, h / 2, rnd, 12, 0.1), sh))
    n = max(3, int(w * h / 9 * dens))
    for i in range(n):
        a = rnd.uniform(0, 6.283)
        r = rnd.uniform(0, 0.62)
        x, y = cx + math.cos(a) * r * w / 2, cy + math.sin(a) * r * h / 2 - h * 0.05
        g.append(P(blob(x, y, rnd.uniform(0.18, 0.3) * w, rnd.uniform(0.16, 0.26) * h, rnd, 8), mid))
    for i in range(max(2, int(n * 0.8))):
        a = rnd.uniform(2.6, 5.2)      # the upper-left half of the crown faces the sun
        r = rnd.uniform(0.25, 0.75)
        x, y = cx + math.cos(a) * r * w / 2, cy + math.sin(a) * r * h / 2
        g.append(P(blob(x, y, rnd.uniform(0.11, 0.2) * w, rnd.uniform(0.09, 0.16) * h, rnd, 8), rnd.choice(lit)))


def trunk(g, x, y0, y1, wd=0.45):
    g.append(P([(x - wd, y1), (x - wd * 0.7, y0), (x + wd * 0.7, y0), (x + wd, y1)], '#6c5b49'))
    g.append(P([(x + 0.05, y1), (x + 0.05, y0), (x + wd * 0.7, y0), (x + wd, y1)], '#54473a'))


def tree_in(g, pts, rnd, bottom, **kw):
    """Crowns that fill an old outline: one big crown per ~8 dp of width, trunks below to the ground."""
    x0, top, x1, bot = bbox(pts)
    n = max(1, round((x1 - x0) / 8))
    w = (x1 - x0) / n
    for i in range(n):
        cx = x0 + w * (i + 0.5)
        s = [p[1] for p in pts if abs(p[0] - cx) < w / 2 and p[1] < bot - 1]
        t = min(s) if s else top
        h = min(11, max(6, (bot - t) * 0.6))
        trunk(g, cx + rnd.uniform(-0.6, 0.6), t + h * 0.7, bottom)
        crown(g, cx, t, w * 1.15, h, rnd, **kw)


def park_back(rnd):
    """Plane trees and holm oaks along the far side of the park; behind the Masia only their edges show."""
    g = []
    for x0, x1 in ((165, 187), (249, 272)):
        x = x0
        while x < x1:
            w = rnd.uniform(6, 9)
            top = rnd.uniform(130.6, 133.4)
            trunk(g, x + w / 2, top + 5, 141)
            crown(g, x + w / 2, top, w, 141.5 - top - 1.5, rnd, lit=('#7f944b', '#748c45'), mid='#5f7840',
                  sh='#4a6034', dens=0.7)
            x += w * rnd.uniform(0.6, 0.85)
    # behind the Masia, a low band of canopy so its walls stand in the park
    g.append(P([(186, 141), (186, 136.5), (200, 135.6), (215, 136.2), (230, 135.4), (250, 136.3), (250, 141)], '#4f6637'))
    return '\n'.join(g)


def park_ground():
    g = ['<path d="M148,%.1fL148,140.2L392,140.2L392,%.1fZ" fill="url(#gSaulo)"/>' % (BOTTOM, BOTTOM)]
    g.append(R(148, 140.2, 392, 140.6, '#b3a07d'))                          # the far edge of the plaza in shade
    # lawn borders either side of the plaza, the Masia's shadow falls to the right
    g.append(P([(148, 141.2), (178, 141.2), (175, 146.5), (148, 147.5)], '#7d9150'))
    g.append(P([(148, 141.2), (178, 141.2), (177.4, 142.2), (148, 142.6)], '#8ea35b'))
    g.append(P([(262, 141.2), (392, 141.2), (392, 148), (266, 147)], '#7d9150'))
    g.append(P([(250.5, 144.2), (256.5, 144.2), (257.5, 145.6), (251.0, 145.6)], '#bba680'))
    # the lawn in front of the plaza, its edge curving round the Masia, and a low clipped hedge on it
    edge = [(x, 147.6 + 0.9 * math.cos((x - 218) / 60.0 * math.pi)) for x in range(160, 283, 4)]
    g.append(P([(160, BOTTOM)] + edge + [(282, BOTTOM)], '#7a8f4c'))
    g.append(P(edge + [(x, y + 0.5) for x, y in edge[::-1]], '#8fa35c'))
    for x0, x1 in ((164, 184), (252, 268)):
        g.append(P([(x0, 149.2), (x0 + 0.6, 147.4), (x1 - 0.6, 147.4), (x1, 149.2)], '#4e6a35'))
        g.append(R(x0 + 0.6, 147.4, x1 - 0.6, 147.9, '#64803f'))
    return '\n'.join(g)


# ------------------------------------------------------------------ the Masia Freixa
MASIA = dict(wall='#f3efe6', side='#d6d4cd', base='#b9c0c1', baseP='#9aa5aa', vault='#a6a8a1', vaultS='#81847f',
             rim='#8f918b', rimU='#6f726e', shut='#355247', shutL='#4c6b5f', glass='#2d3438', door='#4b3628',
             porch='#aeaba2', porchD='#94918a', rib='#dedbd3', shadow='#d9d5cb')


def masia():
    m = MASIA
    g = []
    domes = subpaths(D(7))
    walls = subpaths(D(8))
    shade = subpaths(D(9))
    rims = subpaths(D(10))
    holes = subpaths(D(11))
    rib = subpaths(D(12))[0]
    balc = subpaths(D(13))
    # vaults: grey granular render, modelled by a gradient lit from the upper left, a darker lip low down
    for sp in domes:
        x0, top, x1, bot = bbox(sp)
        g.append(P(sp, 'url(#gVault)'))
        g.append(P(clip(sp, 1, bot - (bot - top) * 0.18, True), '#868982', 0.55))
    # walls: whitewashed, the side returns in shade
    for j, sp in enumerate(walls):
        g.append(P(sp, m['side'] if j == 2 else m['wall']))
    x0, top, x1, bot = bbox(walls[5])
    g.append(P(walls[5], '#e6e2d9'))
    # the belvedere's chimney pinnacle on the right dome: white with a grey cap
    sp = walls[4]
    x0, top, x1, bot = bbox(sp)
    g.append(R(x0, top, x1, top + 0.7, m['vault']))
    g.append(R(x0 + (x1 - x0) * 0.6, top + 0.7, x1 - 0.35, bot, m['side']))
    # the tower: shade on its right, the cupola grey, cornice shadow
    tw = walls[7]
    for sp in shade:
        g.append(P(sp, '#c3c6c6'))
    g.append(R(226.0, 93.3, 226.52, 113.44, '#c3c6c6'))
    cup = clip(tw, 1, 85.3, False)
    g.append(P(cup, 'url(#gVault)'))
    g.append(R(223.07, 81.56, 223.49, 83.3, '#6d706d'))
    g.append(R(216.9, 87.45, 229.4, 87.85, '#c9c9c4'))                      # under the cornice
    g.append(R(217.4, 89.99, 229.2, 90.4, '#cfcfca'))                       # under the balcony
    g.append(P([(220.05, 93.34), (219.97, 92.59), (219.73, 91.88), (219.34, 91.25), (218.83, 90.72), (218.22, 90.32),
                (217.53, 90.07), (216.81, 89.99), (217.39, 89.99), (217.39, 90.6), (220.05, 93.6)], '#e3e1db'))
    g.append(P([(226.52, 93.34), (226.6, 92.59), (226.84, 91.88), (227.22, 91.25), (227.73, 90.72), (228.35, 90.32),
                (229.03, 90.07), (229.75, 89.99), (229.17, 89.99), (229.17, 90.6), (226.52, 93.6)], '#bfc2c2'))
    for sp in balc:                                                          # balustrade openings
        g.append(P(sp, '#6f747a'))
    # the tiled dado along the foot of the walls
    for sp in walls:
        base = clip(sp, 1, 141.9, True)
        if len(base) < 3:
            continue
        g.append(P(base, m['base']))
        x0, _, x1, _ = bbox(base)
        xx = x0 + 0.4
        while xx < x1 - 0.5:
            g.append(R(xx, 142.4, xx + 0.55, 142.95, m['baseP']))
            g.append(R(xx + 0.27, 143.3, xx + 0.82, 143.85, m['baseP']))
            xx += 1.1
        g.append(R(x0, 141.75, x1, 141.95, '#a7adae'))
    # vault rims: the grey wave-edged band, its shadow on the white wall just under it
    for sp in rims:
        g.append(P([(x, y + 0.55) for x, y in sp], m['shadow']))
        g.append(P(sp, m['rim']))
        x0, top, x1, bot = bbox(sp)
        g.append(P(clip(sp, 1, top + 0.45, False), '#a9aba5'))
    # openings
    for j, sp in enumerate(holes):
        x0, top, x1, bot = bbox(sp)
        if j in (13, 14, 15):           # the parabolic porches: shaded interior, a dark door at the back
            g.append(P(sp, m['porch']))
            g.append(P(clip(sp, 1, top + (bot - top) * 0.35, False), m['porchD']))
            if j != 15:
                cx = (x0 + x1) / 2 + (0.6 if j == 13 else -0.3)
                g.append(P([(cx - 0.9, bot), (cx - 0.9, bot - 3.0), (cx, bot - 4.2), (cx + 0.9, bot - 3.0), (cx + 0.9, bot)],
                           '#5a4636'))
        elif j == 10:                   # balcony railing
            g.append(P(sp, '#3d3f42'))
        elif j in (16, 17, 18, 19):     # tower slits
            g.append(P(sp, m['glass']))
        else:                           # parabolic windows with green louvred shutters
            g.append(P(sp, m['shut']))
            y = top + 0.9
            while y < bot - 0.3:
                s = span_at(sp, y)
                if s and s[1] - s[0] > 0.5:
                    g.append(R(s[0] + 0.2, y, s[1] - 0.2, y + 0.13, m['shutL']))
                y += 0.55
            s = span_at(sp, top + (bot - top) * 0.5)
            if s and j in (0, 1, 2):
                c = (s[0] + s[1]) / 2
                g.append(R(c - 0.07, top + 1.2, c + 0.07, bot, '#26392f'))
            g.append(P([(x, y) for x, y in clip(sp, 0, x1 - 0.35, True)], '#243832'))
    # porch rib (the white arch inside the right porch, in half shade)
    g.append(P(rib, m['rib']))
    # sill shadow of the windows
    return '\n'.join(g)


# ------------------------------------------------------------------ the rooftops in front
FACADE_END = 151.0     # the daily forecast covers everything below y ~149


def facade(L, x0, x1, top, wall, kind, rnd, st=3.5):
    """Windows, blinds, shutters and balconies of a front-row facade from y=top down to FACADE_END."""
    w = x1 - x0
    if kind in ('block', 'brickblock'):
        bays = max(2, int(w / 4.2))
        bw = w / bays
        y = top + 0.4
        awn = rnd.choice(AWN)
        while y < FACADE_END:
            L.add(2, R(x0 + 0.4, y, x1 - 0.4, y + st - 1.1, mul(wall if kind == 'block' else '#cfc4b0', 0.6)))
            for b in range(bays):
                bx = x0 + b * bw + bw * 0.25
                L.add(3, R(bx, y + 0.5, bx + bw * 0.5, y + st - 1.1, WIN))
                if rnd.random() < 0.5:
                    L.add(3, R(bx, y + 0.5, bx + bw * 0.5, y + 0.5 + (st - 1.6) * rnd.choice([0.3, 0.5, 0.8]), rnd.choice(BLIND)))
                if rnd.random() < 0.35:
                    L.add(4, P([(x0 + b * bw + 0.5, y), (x0 + (b + 1) * bw - 0.5, y), (x0 + (b + 1) * bw - 0.3, y + 1.3),
                                (x0 + b * bw + 0.3, y + 1.3)], awn))
            L.add(4, R(x0 + 0.2, y + st - 1.1, x1 - 0.2, y + st - 0.3, CONCRETE if kind == 'brickblock' else mul(wall, 1.04)))
            L.add(4, R(x0 + 0.2, y + st - 1.6, x1 - 0.2, y + st - 1.45, RAIL, 0.8))
            L.add(4, R(x0 + 0.2, y + st - 0.3, x1 - 0.2, y + st, mul(wall, 0.7)))
            y += st
        return
    n = max(1, min(3, int(w / 3.4)))
    ww, wh = 1.25, 2.0
    gap = (w - n * ww) / (n + 1)
    y = top + 0.9
    row = 0
    sill = mul(wall, 1.08) if kind != 'brick' else '#d8cdb7'
    while y < FACADE_END:
        for i in range(n):
            xx = x0 + gap + i * (ww + gap) + rnd.uniform(-0.2, 0.2)
            L.add(2, R(xx, y, xx + ww, y + wh, WIN))
            r = rnd.random()
            if r < 0.5:
                L.add(3, R(xx, y, xx + ww, y + wh * rnd.choice([0.25, 0.45, 0.7, 0.9]), rnd.choice(BLIND)))
            elif r < 0.75:
                c = rnd.choice(SHUT)
                L.add(3, R(xx - 0.5, y, xx, y + wh, c))
                L.add(3, R(xx + ww, y, xx + ww + 0.5, y + wh, c))
            L.add(4, R(xx - 0.15, y - 0.25, xx + ww + 0.15, y, sill))
            if rnd.random() < 0.45:         # iron balcony
                L.add(4, R(xx - 0.5, y + wh, xx + ww + 0.5, y + wh + 0.3, sill))
                L.add(4, R(xx - 0.5, y + wh + 0.3, xx + ww + 0.5, y + wh + 0.55, mul(wall, 0.7)))
                L.add(4, R(xx - 0.5, y + wh - 1.0, xx + ww + 0.5, y + wh - 0.85, RAIL, 0.8))
                for px in (xx - 0.5, xx + ww + 0.35):
                    L.add(4, R(px, y + wh - 1.0, px + 0.15, y + wh, RAIL, 0.8))
        y += st
        row += 1


def tile_roof(L, x0, x1, top, depth, rc, rnd):
    """A terracotta roof sloping towards us, seen from a little above: courses, ridge, eave and its shadow."""
    eave = top + depth
    L.add(6, P([(x0 - 0.4, eave), (x0 + 0.3, top), (x1 - 0.3, top), (x1 + 0.4, eave)], rc))
    L.add(6, R(x0 + 0.3, top, x1 - 0.3, top + 0.3, mul(rc, 1.1)))                      # ridge tiles
    y = top + 0.75
    while y < eave - 0.4:                                                                # tile courses
        f = (y - top) / depth
        L.add(6, R(x0 + 0.3 - 0.7 * f, y, x1 - 0.3 + 0.7 * f, y + 0.12, mul(rc, 0.86)))
        y += rnd.uniform(0.55, 0.7)
    for i in range(int((x1 - x0) / 5)):                                                 # weathered patches
        px = rnd.uniform(x0 + 0.5, x1 - 2.5)
        py = rnd.uniform(top + 0.4, eave - 1.0)
        L.add(6, R(px, py, px + rnd.uniform(1.2, 2.6), py + rnd.uniform(0.4, 0.8), mul(rc, rnd.choice([0.9, 1.07]))))
    L.add(6, R(x0 - 0.4, eave - 0.3, x1 + 0.4, eave, mul(rc, 0.78)))
    return eave


def terrace(L, x0, x1, top, depth, wall, rnd, kind):
    """A flat roof terrace (terrat) seen from a little above: far parapet, tiled floor, clutter, near parapet."""
    floor = rnd.choice(['#b98a72', '#c29a80', '#a9a39a', '#b7836a'])
    cap = mul(wall, 1.06) if kind != 'brickblock' else CONCRETE
    L.add(5, R(x0, top, x1, top + depth, floor))
    L.add(5, R(x0, top, x1, top + 0.5, mul(wall, 0.92)))                                # far parapet
    L.add(5, R(x0, top + 0.5, x1, top + 0.75, mul(floor, 0.8)))                          # its shadow on the floor
    eave = top + depth
    L.add(5, R(x0, eave - 0.85, x1, eave - 0.45, cap))                                   # near parapet cap
    L.add(5, R(x0, eave - 0.45, x1, eave, mul(wall, 0.9)))
    r = rnd.random()
    if r < 0.45 and x1 - x0 > 6:                                                         # stair shed, tiled pent roof
        bw = rnd.uniform(2.6, 3.6)
        bx = rnd.uniform(x0 + 0.8, x1 - bw - 0.8)
        sc = rnd.choice(RENDER)
        L.add(7, R(bx, top - 2.0, bx + bw, eave - 0.85, sc))
        L.add(7, R(bx + bw * 0.68, top - 2.0, bx + bw, eave - 0.85, mul(sc, 0.78)))
        L.add(7, R(bx + 0.5, top - 1.2, bx + 1.3, eave - 0.85, '#5b4a3e'))
        rc = rnd.choice(ROOF)
        L.add(8, P([(bx - 0.3, top - 1.7), (bx + bw + 0.3, top - 2.5), (bx + bw + 0.3, top - 1.9), (bx - 0.3, top - 1.1)], rc))
    if rnd.random() < 0.55:                                                              # water tank
        tx = rnd.uniform(x0 + 0.6, x1 - 2.2)
        L.add(8, R(tx, top - 1.0, tx + 1.6, top + 0.9, '#e7e5df'))
        L.add(8, R(tx + 1.05, top - 1.0, tx + 1.6, top + 0.9, '#c2c1bc'))
        L.add(8, P(blob(tx + 0.8, top - 1.0, 0.8, 0.22, rnd, 8), '#d6d4ce'))
    if rnd.random() < 0.35:                                                              # air conditioner
        ax = rnd.uniform(x0 + 0.6, x1 - 1.8)
        L.add(8, R(ax, eave - 1.9, ax + 1.3, eave - 0.85, '#dedcd6'))
        L.add(8, R(ax + 0.95, eave - 1.9, ax + 1.3, eave - 0.85, '#b9b8b3'))
    if rnd.random() < 0.6:                                                               # TV aerial
        ax = rnd.uniform(x0 + 1, x1 - 1)
        L.add(9, R(ax, top - 4.4, ax + 0.12, top + 0.3, '#55575c'))
        L.add(9, R(ax - 0.9, top - 3.8, ax + 1.0, top - 3.68, '#55575c'))
        L.add(9, R(ax - 0.6, top - 3.1, ax + 0.7, top - 3.0, '#55575c'))
    if rnd.random() < 0.3:                                                               # satellite dish
        dx = rnd.uniform(x0 + 1, x1 - 1.5)
        L.add(9, P(blob(dx, top - 0.3, 0.55, 0.62, rnd, 8), '#dcdad5'))
    if rnd.random() < 0.3:                                                               # laundry on the line
        lx = rnd.uniform(x0 + 0.8, x1 - 3.5)
        for i in range(3):
            L.add(8, R(lx + i * 1.1, top + 0.7, lx + i * 1.1 + 0.8, top + 1.6, rnd.choice(['#f2f0ea', '#8fa6c4', '#d9a58f', '#e6dca8'])))
    return eave


def front_row(rnd):
    """Rooftops south of the centre seen from a roof terrace, 1 m ~ 1.2 dp, storey ~3.5 dp: we look down a little
    onto terracotta roofs and terraces, the top storeys of the facades below them."""
    L = Layer()
    subs = subpaths(D(14))
    houses = list(range(0, 14)) + list(range(22, 34))
    tops = []
    gables = 0
    for j in houses:
        sp = subs[j]
        x0, top, x1, bot = bbox(sp)
        w = x1 - x0
        gable = len(sp) == 5 and gables < 3 and rnd.random() < 0.7
        if gable:
            gables += 1
            kind = rnd.choice(['brick', 'render', 'brick'])
        else:
            kind = rnd.choices(['terrat', 'block', 'brickblock', 'roof'], [0.36, 0.14, 0.12, 0.38])[0]
            if w < 9 and kind in ('block', 'brickblock'):
                kind = 'terrat'
        wall = rnd.choice(BRICK) if kind in ('brick', 'brickblock') else rnd.choice(RENDER + ['#efebe3', '#f1eee8'])
        if gable:
            pts = [(x, BOTTOM if y > 159 else y) for x, y in sp]
            L.add(0, P(pts, wall))
            peak = min(p[1] for p in sp)
            ey = max(p[1] for p in sp if p[1] < 159)
            mx = [p for p in sp if p[1] == peak][0][0]
            rc = rnd.choice(ROOF)
            # verge tiles along both slopes, the right one in shade
            L.add(6, P([(x0 - 0.5, ey + 0.1), (mx, peak - 0.55), (x1 + 0.5, ey + 0.1), (x1 + 0.5, ey + 0.55), (mx, peak),
                        (x0 - 0.5, ey + 0.55)], rc))
            L.add(6, P([(mx, peak - 0.55), (x1 + 0.5, ey + 0.1), (x1 + 0.5, ey + 0.55), (mx, peak)], mul(rc, 0.82)))
            L.add(3, R(mx - 0.45, peak + 0.9, mx + 0.45, peak + 1.5, WIN))
            facade(L, x0, x1, ey + 0.6, wall, kind, rnd)
        else:
            top = min(p[1] for p in sp) + 0.4
            L.add(0, R(x0, top, x1, BOTTOM, wall))
            if kind == 'roof':
                eave = tile_roof(L, x0, x1, top, rnd.uniform(2.8, 4.2), rnd.choice(ROOF), rnd)
                L.add(5, R(x0, eave, x1, eave + 0.5, mul(wall, 0.7)))
                if rnd.random() < 0.5:   # chimney pot
                    cx = rnd.uniform(x0 + 1.5, x1 - 2)
                    L.add(7, R(cx, top - 1.4, cx + 0.8, top + 1.2, mul(wall, 0.95)))
                    L.add(7, R(cx + 0.5, top - 1.4, cx + 0.8, top + 1.2, mul(wall, 0.78)))
                    L.add(7, R(cx - 0.15, top - 1.65, cx + 0.95, top - 1.35, '#8b8781'))
            else:
                eave = terrace(L, x0, x1, top, rnd.uniform(1.6, 2.6), wall, rnd, kind)
            facade(L, x0, x1, eave, wall, kind, rnd)
        tops.append((x0, x1, top, wall))
    # shade on side walls standing above the right-hand neighbour
    tops.sort()
    for (a0, a1, at, aw), (b0, b1, bt, bw_) in zip(tops, tops[1:]):
        if at < bt - 0.8 and abs(a1 - b0) < 0.2:
            L.add(1, R(a1 - 0.8, at, a1, bt + 0.6, mul(aw, 0.74)))
    return L.svg()


def front_trees(rnd):
    g = []
    subs = subpaths(D(14))
    # stone pine: flat dark crown, lit top edge, reddish trunk
    crown, trunk, branch = subs[14], subs[15], subs[16]
    g.append(P([(x, 151 if y > 143 else y) for x, y in trunk], '#7a5a45'))
    g.append(P(branch, '#6b4f3d'))
    g.append(P(crown, '#3f5530'))
    x0, top, x1, bot = bbox(crown)
    x = x0 + 0.6
    while x < x1 - 1:
        s = None
        g.append(P(blob(x + 0.8, top + rnd.uniform(0.7, 1.2), rnd.uniform(1.0, 1.6), rnd.uniform(0.45, 0.7), rnd, 9),
                   rnd.choice(['#5b7540', '#66804a'])))
        x += rnd.uniform(1.4, 2.4)
    g.append(P(clip(crown, 1, bot - 0.8, True), '#33462a'))
    # broadleaf street and park trees
    tree_in(g, subs[17], rnd, 150)
    tree_in(g, subs[18], rnd, 146.5)
    tree_in(g, subs[19], rnd, 147.5)
    return '\n'.join(g)


DEFS = '''
<linearGradient id="gMont" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#aaa9ba"/><stop offset="1" stop-color="#b8bcc9"/></linearGradient>
<linearGradient id="gMola" gradientUnits="userSpaceOnUse" x1="0" y1="114" x2="0" y2="132"><stop offset="0" stop-color="#8291a0"/><stop offset="0.5" stop-color="#7f8f99"/><stop offset="1" stop-color="#8a99a3"/></linearGradient>
<linearGradient id="gFoot" gradientUnits="userSpaceOnUse" x1="0" y1="120" x2="0" y2="134"><stop offset="0" stop-color="#71837a"/><stop offset="1" stop-color="#7b8c84"/></linearGradient>
<radialGradient id="gVault" cx="0.32" cy="0.3" r="0.8" fx="0.3" fy="0.22"><stop offset="0" stop-color="#bdbfb9"/><stop offset="0.5" stop-color="#9c9e98"/><stop offset="1" stop-color="#777a76"/></radialGradient>
<linearGradient id="gSaulo" gradientUnits="userSpaceOnUse" x1="0" y1="140" x2="0" y2="162"><stop offset="0" stop-color="#c9b58f"/><stop offset="0.3" stop-color="#d6c39e"/><stop offset="1" stop-color="#dccaa6"/></linearGradient>
'''


def coarse(fn, *a):
    global COARSE
    COARSE = True
    try:
        return fn(*a)
    finally:
        COARSE = False


def build():
    rnd = random.Random(SEED)
    # visibility: the far town is hidden under the near town's tops, the near town under the front row / park
    mids = [(bbox(sp)[0], bbox(sp)[2], bbox(sp)[1]) for sp in subpaths(D(5)) if bbox(sp)[3] > 147]
    subs14 = subpaths(D(14))
    fronts = [(bbox(subs14[j])[0], bbox(subs14[j])[2], bbox(subs14[j])[1]) for j in list(range(0, 14)) + list(range(22, 34))]
    fronts.append((148, 392, 140.2))
    mid_top, front_top = tops_of(mids), tops_of(fronts)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % DEFS]
    out.append(mountains(rnd))
    out.append(coarse(far_town, lambda x: min(mid_top(x), front_top(x))))
    out.append(factories_and_chimneys(rnd))
    out.append(coarse(mid_town, front_top, fronts))
    out.append(old_town_landmarks(rnd))
    out.append(coarse(park_back, random.Random(SEED + 40)))
    g = []
    palm(g, 171.5, 141.5, 118.5, random.Random(3))
    out.append('\n'.join(g))
    out.append(park_ground())
    out.append(masia())
    g = []
    palm(g, 256.2, 144.6, 121.2, random.Random(9))
    out.append('\n'.join(g))
    out.append(coarse(front_row, random.Random(SEED + 77)))
    out.append(coarse(front_trees, random.Random(SEED + 5)))
    out.append('</svg>')
    open(OUT, 'w').write('\n'.join(s for s in out if s))


build()
print('ok', OUT)
