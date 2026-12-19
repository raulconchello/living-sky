#!/usr/bin/env python3
"""Fornoles' painted day skyline (assets/skylines/fornoles_day.svg), drawn from photos of the real village.

Keeps the measured geometry of the current day SVG (the Ports de Beceite ray-cast from SRTM, the church of Santa Maria
la Mayor and its Baroque tower, every house outline, the terrace walls, olives and pines) and paints it:
  * the Ports de Beceite: a hazy blue-grey limestone wall, the faces that turn to the sun picked out
  * the hills between: Aleppo pine woods, greener and darker as they come closer
  * the church: golden sandstone ashlar, the north side and the apse in shade, the west front and the tower lit;
    the tower ends in a tall tapering stone spire with ball, cross and weathercock (photos), not a low copper dome
  * the houses: tall 3-4 storey houses of golden sandstone rubble, some rendered cream, ochre or salmon, with small
    windows, brown wooden shutters, roll blinds, iron balconies, open attic galleries under wide eaves, and low roofs
    of old weathered Arab tiles
  * the flank: olive terraces with dry-stone walls on ochre soil; our side of the valley: an Aleppo pine wood
Real proportions at the json's scale (1 m = 1.28 dp): a storey is about 3.7 dp, a window 1.15 x 1.6 dp.

Light: we look east-south-east (bearing ~115 deg). The sun is in the south, so over most of the day it stands to the
RIGHT of the view (south-east in the morning, south-west and nearly behind-right in the afternoon). Faces turned to the
right (SSW) are in full sun, the facades facing us (WNW) take a grazing afternoon light, and faces turned left (NNE:
the church's north side and apse, left-hand side walls) are in shade. Cast shadows (trees) fall to the left.

usage: git show d069112:assets/skylines/fornoles_day.svg > /var/tmp/fornoles_grey.svg   (the grey day SVG it was painted from)
       tools/daypaint/fornoles.py /var/tmp/fornoles_grey.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/fornoles_day.svg
References (Wikimedia Commons): see "credits" in assets/skylines/fornoles.json.
"""
import math
import random
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 7
svg = open(SRC).read()
ELS = re.findall(r'<(path|rect|circle)\b([^>]*?)/?>', svg)
assert len(ELS) == 232, 'unexpected structure of %s (%d shapes)' % (SRC, len(ELS))


def attr(a, k):
    m = re.search(r'\b%s="([^"]*)"' % k, a)
    return m.group(1) if m else None


def subpaths(d):
    return [[(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sp)]
            for sp in re.findall(r'M[^M]*', d)]


def D(i):
    return attr(ELS[i][1], 'd')


def SP(i):
    return subpaths(D(i))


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


HAZE = '#a9b8c8'


def haze(c, k):
    return mix(c, HAZE, k)


def shade(c, k=0.0):
    """The same material out of the sun: darker and a little cooler (lit by the blue sky)."""
    return haze(mix(mul(c, 0.72), '#5d6878', 0.14), k)


def sunlit(c, k=0.0):
    """Faces turned to the sun (the right-hand, SSW sides): brighter and warmer."""
    r, g, b = hexrgb(c)
    return haze(rgbhex([r * 1.09 + 6, g * 1.06 + 3, b * 0.99]), k)


def R(x0, y0, x1, y1, fill, op=None):
    if x1 - x0 <= 0.01 or y1 - y0 <= 0.01:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"%s/>' % (x0, y0, x1 - x0, y1 - y0, fill, o)


def P(pts, fill, op=None, nd=2):
    if len(pts) < 3:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    f = '%%.%df,%%.%df' % (nd, nd)
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join(f % p for p in pts), fill, o)


def blob(cx, cy, rx, ry, rnd, n=8, j=0.18):
    """An irregular crown or bush as a plain polygon (so svgpack can merge it with its neighbours)."""
    a0 = rnd.uniform(0, 6.28)
    return [(cx + rx * (1 + rnd.uniform(-j, j)) * math.cos(a0 + 6.2832 * i / n),
             cy + ry * (1 + rnd.uniform(-j, j)) * math.sin(a0 + 6.2832 * i / n)) for i in range(n)]


def clip_x(pts, xc, keep_left=True):
    """Sutherland-Hodgman clip of a polygon against the vertical line x = xc."""
    inside = (lambda p: p[0] <= xc) if keep_left else (lambda p: p[0] >= xc)
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if inside(a):
            out.append(a)
        if inside(a) != inside(b):
            t = (xc - a[0]) / (b[0] - a[0])
            out.append((xc, a[1] + (b[1] - a[1]) * t))
    return out


def simplify(pts, tol=0.06):
    """Douglas-Peucker on an outline: the ray-cast terrain has a point every 0.6-1 dp, most of them on straight runs."""
    if len(pts) < 3:
        return pts

    def dp(a, b):
        (ax, ay), (bx, by) = pts[a], pts[b]
        L = math.hypot(bx - ax, by - ay) or 1e-9
        best, bi = 0, None
        for i in range(a + 1, b):
            px, py = pts[i]
            d = abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / L
            if d > best:
                best, bi = d, i
        if best > tol:
            return dp(a, bi)[:-1] + dp(bi, b)
        return [pts[a], pts[b]]
    return dp(0, len(pts) - 1)


def top_at(pts):
    """y of the top edge of an outline polygon at x (smallest y over the edges that span x)."""
    segs = [(a, b) for a, b in zip(pts, pts[1:] + pts[:1]) if abs(b[0] - a[0]) > 1e-6]

    def at(x):
        best = 999
        for (ax, ay), (bx, by) in segs:
            if min(ax, bx) <= x <= max(ax, bx):
                best = min(best, ay + (by - ay) * (x - ax) / (bx - ax))
        return best
    return at


# ------------------------------------------------------------------ palette (from the reference photos)
STONE = ['#c2a275', '#bb9c70', '#c8aa7f', '#b5976d', '#c0a47e']            # golden sandstone rubble
RENDER = {'cream': ['#dccfb2', '#d5c7a8', '#e1d7c2'], 'ochre': ['#cba56c', '#c7a274'],
          'salmon': ['#d0a68e', '#c99f8a'], 'grey': ['#c3b6a0', '#bbae98']}
ROOF = ['#a9805c', '#a07a5c', '#b07c56', '#a1876b']                       # old Arab tiles, lichen and sun
WIN = '#3a3029'
SHUTTER = ['#6f5038', '#5d4431', '#80654b']
BLIND = '#cdb894'
IRON = '#2c2826'
CH = dict(lit='#d3b17b', litB='#dfbf8a', shade='#a58a66', shadeD='#977d5e', cornice='#e4cb99', corniceS='#7b6247',
          open='#2c231e', bell='#6d5536', bellL='#94784c', roof='#a98463', roofS='#94735a', roofL='#b99372',
          iron='#2e2a2a')


# ------------------------------------------------------------------ the parsed houses
houses = []
for i in list(range(6, 90)) + list(range(127, 226)):
    a = ELS[i][1]
    sps = subpaths(attr(a, 'd'))
    if attr(a, 'opacity') == '0.5' and len(sps) == 1:
        houses[-1]['eave'] = sps[0]
    elif len(sps) == 2:
        houses[-1].setdefault('chim', []).append(sps)
    elif houses and 'roof' not in houses[-1]:
        houses[-1]['roof'] = sps[0]
    else:
        xs = [p[0] for p in sps[0]]
        ys = [p[1] for p in sps[0]]
        houses.append({'i': i, 'wall': (min(xs), min(ys), max(xs), max(ys))})
for h in houses:
    h['row'] = 'back' if h['i'] < 90 else ('left' if h['i'] >= 213 else 'front')
    h['top'] = min(p[1] for p in h['roof'])
    h['eaveY'] = max(p[1] for p in h['roof'])
assert len(houses) == 55


def pick_material(rnd):
    if rnd.random() < 0.56:
        return 'stone', rnd.choice(STONE)
    kind = rnd.choices(['cream', 'ochre', 'salmon', 'grey'], [0.34, 0.22, 0.17, 0.27])[0]
    return kind, rnd.choice(RENDER[kind])


def window(g, x, y, w, h, rnd, k, frame=None):
    kind = rnd.choices(['blind', 'dark', 'shut', 'half'], [0.34, 0.26, 0.24, 0.16])[0]
    if frame:
        g.append(R(x - 0.2, y - 0.25, x + w + 0.2, y + h + 0.15, haze(frame, k)))
    if kind == 'shut':                          # closed wooden shutters
        g.append(R(x, y, x + w, y + h, haze(rnd.choice(SHUTTER), k)))
        return
    g.append(R(x, y, x + w, y + h, haze(WIN, k)))
    if kind == 'blind':                         # roll-down blind part way down
        g.append(R(x, y, x + w, y + h * rnd.choice([0.3, 0.5, 0.75]), haze(BLIND, k)))
    elif kind == 'half':                        # one shutter leaf still closed
        g.append(R(x + w * 0.5, y, x + w, y + h, haze(rnd.choice(SHUTTER), k)))


def balcony(g, x, y, w, h, rnd, k, wall):
    g.append(R(x, y, x + w, y + h, haze(WIN, k)))
    if rnd.random() < 0.6:
        g.append(R(x, y, x + w, y + h * rnd.choice([0.4, 0.7]), haze(BLIND, k)))
    bx0, bx1 = x - 0.5, x + w + 0.5
    g.append(R(bx0, y + h, bx1, y + h + 0.3, haze('#cdb995', k)))                     # stone slab
    g.append(R(bx0, y + h + 0.3, bx1, y + h + 0.7, haze('#4a3c30', k), 0.45))        # its shadow
    g.append(R(bx0, y + h - 1.05, bx1, y + h - 0.88, haze(IRON, k), 0.85))           # railing
    g.append(R(bx0, y + h - 1.05, bx0 + 0.16, y + h, haze(IRON, k), 0.85))
    g.append(R(bx1 - 0.16, y + h - 1.05, bx1, y + h, haze(IRON, k), 0.85))
    if rnd.random() < 0.3:                                                           # geraniums on the rail
        g.append(R(bx0 + 0.2, y + h - 1.4, bx0 + 0.75, y + h - 1.0, haze('#b8483a', k)))


def facade(g, h, rnd, k, xv):
    """Everything on the wall of a house, kept inside its visible part [x0, xv)."""
    x0, wt, x1, wb = h['wall']
    kind, wall = h['kind'], h['wallc']
    eave = h['eaveY']
    w = xv - x0
    if kind == 'stone':                          # rubble masonry: a few lighter and darker stones, pale quoins
        for _ in range(int(w * (wb - wt) / 14)):
            sx = rnd.uniform(x0 + 0.3, xv - 1.2)
            sy = rnd.uniform(eave + 0.8, wb - 0.5)
            g.append(R(sx, sy, sx + rnd.uniform(0.6, 1.3), sy + rnd.uniform(0.3, 0.45),
                       haze(mul(wall, rnd.choice([0.92, 1.06])), k)))
        if xv >= x1 - 0.01 and rnd.random() < 0.5:
            y = eave + 0.6
            alt = 0
            while y < wb - 0.5:
                qw = 0.9 if alt % 2 == 0 else 0.55
                g.append(R(x1 - qw, y, x1, y + 0.42, haze(mul(wall, 1.07), k)))
                y += 0.5
                alt += 1
        frame = None
    else:                                        # rendered: often stone window frames
        frame = rnd.choice(['#d2b98c', '#c9ad7f', None])
    # windows: storeys of ~3.7 dp from under the eave; an open attic gallery on some houses
    storey = rnd.uniform(3.5, 3.9)
    y = eave + 0.85
    if w > 6.5 and rnd.random() < 0.4:
        n = 3 if w < 9 else 4
        gw = (w - 1.2) / n
        for j in range(n):
            gx = x0 + 0.6 + j * gw + 0.25
            g.append(R(gx, y, gx + gw - 0.5, y + 1.2, haze('#2e2620', k)))
        y += 1.2 + 1.7
    else:
        y += 0.6
    n = 1 if w < 5.8 else (2 if w < 10 else 3)
    row = 0
    while y < wb - 1.0:
        for j in range(n):
            if rnd.random() < 0.15:
                continue
            cx = x0 + (j + 0.5) * w / n + rnd.uniform(-0.3, 0.3)
            if row >= 1 and rnd.random() < 0.26:
                balcony(g, cx - 0.62, y - 0.9, 1.24, 2.5, rnd, k, wall)
            else:
                window(g, cx - 0.57, y, 1.15, 1.6, rnd, k, frame)
        y += storey
        row += 1


def roof(g, h, rnd, k, xv):
    """The roof, cut at xv where the next house stands taller in front of it."""
    tile = h['tile']
    pts = h['roof']
    top, eave = h['top'], h['eaveY']
    lit, dark = sunlit(tile, k), shade(tile, k)
    front = haze(tile, k)
    cut = (lambda q: clip_x(q, xv)) if xv is not None else (lambda q: q)
    tops = [p for p in pts if abs(p[1] - top) < 0.05]
    if len(pts) == 3:                           # hip end / pyramid: the right half in the sun
        (ax, ay), (tx, ty), (bx, by) = pts
        g.append(P(cut(pts), haze(mul(tile, 0.95), k)))
        g.append(P(cut([(tx, ty), (bx, by), (tx + (bx - tx) * 0.1, by)]), lit))
        g.append(P(cut([(ax, ay), (tx, ty), (tx - (tx - ax) * 0.5, ay)]), dark))
    elif len(tops) == 1:                        # mono-pitch roof seen from its end
        rising_right = tops[0][0] > (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2
        g.append(P(cut(pts), haze(mix(tile, mul(tile, 0.8) if rising_right else mul(tile, 1.08), 0.6), k)))
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        y0 = min(p[1] for p in pts if abs(p[0] - x0) < 0.05)
        y1 = min(p[1] for p in pts if abs(p[0] - x1) < 0.05)
        g.append(P(cut([(x0, y0), (x1, y1), (x1, y1 + 0.4), (x0, y0 + 0.4)]), haze(mul(tile, 1.1), k)))
    else:                                       # hip roof from its long side: front slope, ends left / right
        tl = min(tops, key=lambda p: p[0])
        tr = max(tops, key=lambda p: p[0])
        el = min(pts, key=lambda p: p[0])
        er = max(pts, key=lambda p: p[0])
        g.append(P(cut(pts), front))
        g.append(P(cut([(el[0], eave), tl, (tl[0] + 0.3, eave)]), dark))
        g.append(P(cut([tr, (er[0], eave), (tr[0] - 0.3, eave)]), lit))
        y = top + (eave - top) * 0.5            # one tile course seen nearly edge-on, and the ridge in the light
        xa, xb = (tl[0] + el[0]) / 2 + 0.2, (tr[0] + er[0]) / 2 - 0.2
        if xv is not None:
            xb = min(xb, xv)
        g.append(R(xa, y, xb, y + 0.18, haze(mul(tile, 0.86), k), 0.8))
        g.append(R(tl[0], top, min(tr[0], xv if xv is not None else 999), top + 0.22, haze(mul(tile, 1.12), k)))
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    if xv is not None:
        x1 = min(x1, xv)
    g.append(R(x0, eave - 0.3, x1, eave, haze(mul(tile, 0.74), k)))       # the tile ends along the eave


def chimney(g, sps, k, rnd, wall):
    boxes = []
    for sp in sps:
        xs = [p[0] for p in sp]
        ys = [p[1] for p in sp]
        boxes.append((min(xs), min(ys), max(xs), max(ys)))
    boxes.sort(key=lambda b: b[1], reverse=True)          # the lower box is the stack, the one on top the cap
    sx0, sy0, sx1, sy1 = boxes[0]
    c = rnd.choice(['#d8cbb0', wall])
    g.append(R(sx0, sy0, sx1, sy1, haze(c, k)))
    g.append(R(sx0, sy0, sx0 + (sx1 - sx0) * 0.4, sy1, shade(c, k)))
    cx0, cy0, cx1, cy1 = boxes[1]
    g.append(R(cx0, cy0, cx1, cy1, haze('#9c7458', k)))


def house_row(rows, rnd, k):
    """Three passes so that same-coloured shapes merge: the walls, then everything on them, then roofs on top."""
    for h in rows:                               # each house keeps its material whatever else changes
        hr = random.Random(SEED * 1000 + h['i'])
        h['kind'], h['wallc'] = pick_material(hr)
        h['tile'] = hr.choice(ROOF)
    n = len(rows)
    nb = lambda j: rows[j] if 0 <= j < n else None
    adj = lambda a, b: a is not None and b is not None and b['wall'][0] < a['wall'][2] + 1.0
    walls, faces, sides, roofs = [], [], [], []
    for j, h in enumerate(rows):
        x0, wt, x1, wb = h['wall']
        walls.append(R(x0, wt, x1, wb, haze(h['wallc'], k)))
    for j, h in enumerate(rows):
        x0, wt, x1, wb = h['wall']
        prev, nxt = nb(j - 1), nb(j + 1)
        xv = nxt['wall'][0] if adj(h, nxt) else x1
        facade(faces, h, rnd, k, xv)
        wall = h['wallc']
        # side walls: the left-hand (NNE) side in shade where the house rises above its left neighbour, the right-hand
        # (SSW) side in the sun where it stands above its right neighbour
        if not adj(prev, h):
            sides.append(R(x0, wt, x0 + 0.85, wb, shade(wall, k)))
        elif wt < prev['top'] - 0.5:
            sides.append(R(x0, wt, x0 + 0.85, prev['top'] + 0.3, shade(wall, k)))
        if not adj(h, nxt):
            sides.append(R(x1 - 0.8, wt, x1, wb, sunlit(wall, k)))
        elif wt < nxt['top'] - 0.5:
            sides.append(R(xv - 0.8, wt, xv, nxt['top'] + 0.3, sunlit(wall, k)))
        exs = [p[0] for p in h['eave']]
        sides.append(R(min(exs), h['eaveY'], min(max(exs), xv), h['eaveY'] + 0.75, haze('#3f3128', k), 0.5))
    for j, h in enumerate(rows):
        nxt = nb(j + 1)
        # where the next house is taller its wall hides the end of this roof
        xv = nxt['wall'][0] if adj(h, nxt) and nxt['wall'][1] < h['eaveY'] else None
        roof(roofs, h, rnd, k, xv)
        for sps in h.get('chim', []):
            chimney(roofs, sps, k, rnd, h['wallc'])
    return '\n'.join(walls + faces + sides + roofs)


# ------------------------------------------------------------------ the church of Santa Maria la Mayor
def church(rnd):
    g = []
    k = 0.05
    C = {key: haze(v, k) for key, v in CH.items()}
    # stone retaining walls under the church and the tower (the old platform on the ridge)
    for i in (90, 112):
        pts = SP(i)[0]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
        g.append(R(x0, y0, x1, y1, haze('#a68f69', k)))
        for _ in range(int((x1 - x0) * (y1 - y0) / 7)):
            sx, sy = rnd.uniform(x0, x1 - 1), rnd.uniform(y0 + 0.5, y1 - 0.5)
            g.append(R(sx, sy, sx + rnd.uniform(0.6, 1.3), sy + 0.4, haze(rnd.choice(['#b59d76', '#94805f']), k)))
    g.append(P(SP(91)[0], C['corniceS'], 0.5))
    # north side: upper nave wall and the aisle in shade, the buttresses' west faces lit
    g.append(P(SP(92)[0], C['shade']))
    g.append(P(SP(93)[0], C['roofS']))
    g.append(P([(183.01, 103.9), (185.31, 101.34), (186.4, 103.75)], haze(mul(CH['roofS'], 0.86), k)))
    g.append(P([(185.31, 101.34), (203.1, 100.44), (203.15, 100.7), (185.3, 101.62)], C['roofL']))
    g.append(R(183.5, 103.2, 203.6, 103.55, haze(mul(CH['roofS'], 0.75), k)))
    for s in SP(94):                             # corbels under the eave
        g.append(P(s, C['open'], 0.55))
    g.append(P(SP(95)[0], C['shadeD']))
    g.append(P([(183.78, 110.17), (203.23, 109.4), (203.23, 110.3), (183.78, 111.0)], haze('#5c4a3a', k), 0.5))
    for (xa, xb, ya, yb, sl) in ((183.6, 203.5, 105.0, 106.6, -0.0385), (183.9, 203.1, 111.5, 119.5, -0.033)):
        y = ya
        while y < yb:
            g.append(P([(xa, y), (xb, y + sl * (xb - xa)), (xb, y + sl * (xb - xa) + 0.12), (xa, y + 0.12)], haze('#8a7254', k), 0.45))
            y += 1.15
    g.append(P(SP(96)[0], C['roofS']))
    g.append(P([(184.16, 107.48), (202.98, 106.72), (203.05, 107.0), (184.1, 107.75)], C['roofL']))
    for s in SP(97):
        x1 = max(p[0] for p in s)
        g.append(P(s, C['shade']))
        g.append(R(x1 - 0.5, 110.3, x1, 119.9, C['lit']))
    for i in (98, 99):
        g.append(P(SP(i)[0], C['open'], 0.85))
    # apse: its faces turn further away from the sun, the leftmost one darkest
    g.append(P(SP(100)[0], C['shadeD']))
    g.append(P([(178.4, 119.9), (178.4, 107.1), (179.94, 106.46), (179.94, 119.9)], haze(mul(CH['shadeD'], 0.88), k)))
    g.append(P(SP(101)[0], C['roofS']))
    g.append(P(SP(102)[0], haze('#7a6650', k), 0.6))
    # west front (mixtilinear crown) in the afternoon sun
    g.append(P(SP(103)[0], C['lit']))
    g.append(R(203.62, 102.49, 204.45, 119.9, haze(mix(CH['lit'], CH['shade'], 0.5), k)))   # the corner turning away
    g.append(P([(204.3, 103.1), (207.6, 100.95), (211.0, 100.95), (214.2, 103.1), (214.5, 103.6), (211.0, 101.45),
                (207.6, 101.45), (204.5, 103.6)], haze(CH['shade'], k), 0.55))            # shadow under the crown moulding
    for i in (104, 105):
        g.append(P(SP(i)[0], C['cornice']))
    g.append(P(SP(106)[0], C['lit']))
    for (cx, cy) in ((203.94, 101.72), (207.46, 97.88), (211.17, 97.88)):
        g.append('<circle cx="%.2f" cy="%.2f" r="0.45" fill="%s"/>' % (cx, cy, C['litB']))
        g.append('<path d="M%.2f,%.2fA0.45,0.45 0 0 0 %.2f,%.2fZ" fill="%s"/>' % (cx, cy - 0.45, cx, cy + 0.45, C['shade']))
    # the portal: a round arch in a moulded stone frame, the doors in deep shade, and the oculus over it
    g.append(R(207.55, 114.9, 211.07, 119.9, haze('#e0c694', k)))
    g.append('<circle cx="209.31" cy="114.9" r="1.76" fill="%s"/>' % haze('#e0c694', k))
    g.append(P(SP(110)[0], haze('#3a2c22', k)))
    g.append(R(209.31, 115.6, 210.4, 119.9, haze('#56402f', k)))
    g.append('<circle cx="209.31" cy="108.45" r="0.78" fill="%s"/>' % haze('#e0c694', k))
    g.append(P(SP(111)[0], C['open']))
    # the tower: west face in the sun, a sliver of the north face in shade on the left
    bodies = [(215.14, 102.88, 224.86, 121.05), (215.52, 88.54, 224.48, 101.98), (215.65, 79.71, 224.35, 87.9)]
    for (x0, y0, x1, y1) in bodies:
        g.append(R(x0, y0, x1, y1, 'url(#gTowerLit)'))
        g.append(R(x0, y0, x0 + 1.25, y1, 'url(#gTowerShade)'))
        yy = y0 + 1.1                             # ashlar courses, barely there
        while yy < y1 - 0.3:
            g.append(R(x0 + 1.25, yy, x1, yy + 0.12, haze('#b8986a', k), 0.3))
            yy += 1.15
    for s in SP(115):                            # pilasters at the concave corners: left in shade, right lit
        left = min(p[0] for p in s) < 220
        g.append(P(s, haze(mul(CH['shade'], 0.92), k) if left else C['litB']))
    for s in SP(114):                            # cornices: lit, the shadow under them
        xs = [p[0] for p in s]
        ys = [p[1] for p in s]
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
        g.append(R(x0, y0, x1, y1, C['cornice']))
        g.append(R(x0, y0, x0 + 1.3, y1, C['shade']))
        g.append(R(x0 + 0.3, y1, x1 - 0.3, y1 + 0.42, C['corniceS'], 0.7))
    # the octagonal stage: faces turning left in shade, the SW-facing diagonal in full sun
    g.append(R(216.29, 75.04, 218.4, 78.88, C['shade']))
    g.append(R(218.4, 75.04, 221.6, 78.88, C['lit']))
    g.append(R(221.6, 75.04, 223.71, 78.88, C['litB']))
    for (cx, left) in ((215.65, True), (224.35, False)):      # corner finials on the belfry cornice
        g.append(R(cx - 0.35, 77.6, cx + 0.35, 78.9, C['shade'] if left else C['lit']))
        g.append('<circle cx="%.2f" cy="77.45" r="0.42" fill="%s"/>' % (cx, C['shade'] if left else C['litB']))
    # openings: the belfry arch with its bell, the slit windows, the small window of the octagon
    ops = SP(123)
    g.append(P(ops[0], C['open']))
    g.append(R(218.72, 85.5, 221.28, 85.98, haze('#b89a6c', k)))
    for s in ops[1:]:
        g.append(P(s, C['open'], 0.9))
    g.append(P(SP(124)[0], C['bell']))
    g.append(P([(220.0, 83.36), (220.41, 83.36), (220.64, 84.19), (220.77, 85.08), (220.0, 85.08)], C['bellL']))
    for cy in (101.21, 87.13):
        g.append('<circle cx="220" cy="%.2f" r="0.36" fill="%s" opacity="0.8"/>' % (cy, C['open']))
    # the spire: a tall tapering stone cap (the photos show stone, not a low copper dome), ball, cross, weathercock
    L = [(216.3, 74.42), (217.0, 73.75), (217.9, 73.2), (218.35, 72.45), (218.1, 71.6), (218.35, 70.6),
         (218.85, 69.75), (218.6, 69.45), (219.25, 69.0), (219.65, 68.45), (219.9, 68.15)]
    spire = L + [(220.0, 68.1)] + [(440 - x, y) for (x, y) in reversed(L)]
    g.append(P(spire, C['lit']))
    g.append(P(L + [(220.0, 68.1), (219.9, 69.0), (219.6, 70.6), (219.3, 72.45), (218.9, 73.75), (218.6, 74.42)], C['shade']))
    g.append(P([(221.65, 72.45), (221.9, 71.6), (221.65, 70.6), (221.15, 69.75), (220.75, 69.75), (220.95, 70.6),
                (221.1, 71.6), (220.9, 72.45)], C['litB']))
    g.append(R(218.4, 69.45, 221.6, 69.78, C['cornice']))
    g.append(R(218.4, 69.45, 219.2, 69.78, C['shade']))
    g.append('<circle cx="220" cy="67.55" r="0.62" fill="%s"/>' % haze('#8c8a80', k))
    g.append('<path d="M220.25,67.0A0.62,0.62 0 0 1 220.6,67.75L220.0,67.55Z" fill="%s"/>' % haze('#c9c4b4', k))
    g.append(R(219.7, 64.2, 220.3, 67.0, C['iron']))
    g.append(R(218.95, 65.15, 221.05, 65.75, C['iron']))
    g.append(P([(220.3, 66.2), (221.95, 66.4), (221.6, 66.85), (220.3, 66.95)], C['iron']))
    return '\n'.join(g)


# ------------------------------------------------------------------ land
LAYERS = {i: top_at(SP(i)[0]) for i in (0, 1, 2, 3, 4, 5)}
FG = top_at(SP(231)[0])


def cover(i, x):
    """Top of what is drawn in front of terrain layer i at x (later layers and our pine wood)."""
    return min([LAYERS[j](x) for j in LAYERS if j > i] + [FG(x)])


def ridge(pts):
    top = []
    for p in pts:
        if p[1] < 160 and (not top or p[0] > top[-1][0]):
            top.append(p)
    return top


def facets(i, lit, dark, depth, rnd):
    """Light the slopes that turn to the sun (descending to the right), darken those that turn away: one soft band
    under each run of the ridge that keeps its direction."""
    top = ridge(SP(i)[0])
    runs, cur, sign = [], [top[0]], 0
    for a, b in zip(top, top[1:]):
        s = (b[1] - a[1]) / max(0.01, b[0] - a[0])
        sg = 1 if s > 0.12 else (-1 if s < -0.12 else 0)
        if sg != sign and len(cur) > 1:
            runs.append((sign, cur))
            cur = [a]
        sign = sg
        cur.append(b)
    runs.append((sign, cur))
    lits, darks = [], []
    for sg, pts in runs:
        if sg == 0 or pts[-1][0] - pts[0][0] < 1.5:
            continue
        drop = abs(pts[-1][1] - pts[0][1])
        d = min(depth, 0.5 + drop * 0.8) * rnd.uniform(0.8, 1.2)
        x0, x1 = pts[0][0], pts[-1][0]
        low = []
        for (x, y) in reversed(pts):
            t = min(1, (x - x0) / 1.2, (x1 - x) / 1.2)
            low.append((x, min(y + 0.1 + d * max(0.15, t), cover(i, x))))
        poly = [(x, min(y, cover(i, x))) for (x, y) in pts] + low
        if sg > 0:
            lits.append(P(poly, lit, 0.55, 1))
        else:
            darks.append(P(poly, dark, 0.4, 1))
    return lits + darks


def woods(i, n, c, rnd, depth, size):
    """Woodland texture on a hill: crowns as soft blots, lit on their right; only where the layer shows."""
    g, hl = [], []
    for _ in range(n):
        x = rnd.uniform(-4, 384)
        t, cv = LAYERS[i](x), cover(i, x)
        if t > cv - 0.8:
            continue
        y = t + rnd.uniform(0.5, min(depth, cv - t - 0.3))
        r = rnd.uniform(*size)
        g.append(P(blob(x, y, r, r * 0.6, rnd, 6), c[0], 0.7, 1))
        hl.append(P(blob(x + r * 0.35, y - r * 0.2, r * 0.5, r * 0.35, rnd, 5), c[1], 0.65, 1))
    return g + hl


def land(rnd):
    g = []
    # the Ports de Beceite, 23-33 km away: blue-grey limestone in the haze
    g.append(P(simplify(SP(0)[0]), 'url(#gPorts)', None, 1))
    g += facets(0, '#a9b6c5', '#7d8ea6', 3.0, rnd)
    # the hills between: pine-covered, bluer the farther they are
    g.append(P(simplify(SP(1)[0]), 'url(#gFar2)', None, 1))
    g += woods(1, 70, ('#76877f', '#8d9d97'), rnd, 5, (0.5, 0.9))
    g.append(P(simplify(SP(2)[0]), 'url(#gMid)', None, 1))
    g += woods(2, 70, ('#687a62', '#83937a'), rnd, 5, (0.5, 0.9))
    g.append(P(simplify(SP(3)[0]), 'url(#gNear)', None, 1))
    g += woods(3, 110, ('#506239', '#6e8053'), rnd, 9, (0.7, 1.2))
    # the village's flank: ochre soil and dry grass, darker down into the barranco
    g.append(P(simplify(SP(4)[0]), 'url(#gHillD)', None, 1))
    for _ in range(70):                          # scrub, almonds and grass patches
        x = rnd.uniform(130, 384)
        t = LAYERS[4](x)
        y = rnd.uniform(t + 0.5, 162)
        c = rnd.choice(['#8a855a', '#7b7a51', '#a99468', '#6f7350'])
        g.append(P(blob(x, y, rnd.uniform(0.7, 1.6), rnd.uniform(0.4, 0.7), rnd, 6), c, 0.55, 1))
    # the north spur, under our pines
    g.append(P(simplify(SP(5)[0]), 'url(#gHillD)', None, 1))
    # lower terraces down into the barranco (the measured walls stop at ~152)
    for yb in (156.2, 160.6):
        pts, pts2 = [], []
        x = 118.0
        ph = rnd.uniform(0, 6)
        while x <= 386:
            y = yb - 0.012 * (x - 128) + 0.5 * math.sin(x / 9 + ph)
            pts.append((x, y))
            x += 4
        top = pts
        g.append(P(top + [(p[0], p[1] + 1.1) for p in reversed(top)], '#a4916f', None, 1))
        g.append(P([(p[0], p[1] + 1.1) for p in top] + [(p[0], p[1] + 2.0) for p in reversed(top)], '#55493a', 0.5, 1))
    return '\n'.join(g)


def terraces(rnd):
    g = []
    for sp in SP(228):                           # dry-stone walls: the stone face, its foot in shadow
        g.append(P(sp, '#b5a07c'))
    for sp in SP(227):
        g.append(P(sp, '#584b3c', 0.55))
    for sp in SP(228):                           # the stones: darker joints along the face, sparse
        xs = [p[0] for p in sp]
        x0, x1 = min(xs), max(xs)
        top = top_at(sp)
        x = x0 + rnd.uniform(0, 2)
        while x < x1 - 0.8:
            t = top(x)
            if t < 200:
                g.append(R(x, t + 0.4, x + rnd.uniform(0.5, 1.0), t + 0.6, '#927f61', 0.7))
            x += rnd.uniform(4.0, 7.0)
    return '\n'.join(g)


def ell(cx, cy, rx, ry):
    """An ellipse as two arcs, to merge many of one colour into one path."""
    return 'M%.1f,%.1fa%.1f,%.1f 0 1 0 %.1f,0a%.1f,%.1f 0 1 0 %.1f,0' % (cx - rx, cy, rx, ry, 2 * rx, rx, ry, -2 * rx)


def merged(parts, fill, op=None):
    if not parts:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<path d="%s" fill="%s"%s/>' % (''.join(parts), fill, o)


def olives(rnd):
    """Olive trees: low wide grey-green crowns, silvery where the sun catches them (top right), short dark trunks and
    a shadow to the left on the terrace. Drawn in bands down the slope, one path per colour and band."""
    trees = []
    for i in (229, 230):
        for sp in SP(i):
            xs = [p[0] for p in sp]
            ys = [p[1] for p in sp]
            trees.append((min(xs), min(ys), max(xs), max(ys)))
    for yb in (155.6, 160.0):                    # and on the lower terraces
        x = 126 + rnd.uniform(0, 4)
        while x < 384:
            w = rnd.uniform(4.2, 5.6)
            y1 = yb - 0.012 * (x - 128) + rnd.uniform(-0.4, 0.4)
            trees.append((x, y1 - 3.0, x + w, y1))
            x += rnd.uniform(7, 12)
    trees.sort(key=lambda b: b[3])               # higher up the flank (farther) first
    bands, cur = [], []
    for t in trees:
        if cur and t[3] - cur[0][3] > 3.0:
            bands.append(cur)
            cur = []
        cur.append(t)
    bands.append(cur)
    g = []
    for band in bands:
        sh, tr, cr, lt = [], [], [], []
        for (x0, y0, x1, y1) in band:
            cx, w = (x0 + x1) / 2, x1 - x0
            ch = (y1 - y0) * 0.72
            cy = y0 + ch * 0.55
            near = y1 < 153                         # the lower terraces sit under the forecast row: keep them simple
            if near:
                sh.append(ell(cx - w * 0.28, y1 - 0.15, w * 0.42, 0.42))
                tr.append('M%.1f,%.1fh0.5v%.1fh-0.5z' % (cx - 0.25, cy + ch * 0.3, y1 - 0.1 - cy - ch * 0.3))
                cr.append(ell(cx - w * 0.12, cy + ch * 0.05, w * 0.36, ch * 0.42))
                cr.append(ell(cx + w * 0.14, cy - ch * 0.08, w * rnd.uniform(0.3, 0.36), ch * rnd.uniform(0.4, 0.48)))
            else:
                cr.append(ell(cx, cy, w * 0.48, ch * 0.5))
            lt.append(ell(cx + w * 0.2, cy - ch * 0.22, w * rnd.uniform(0.17, 0.24), ch * 0.24))
        g += [merged(sh, '#4b4634', 0.5), merged(tr, '#4a4136'), merged(cr, '#62684d'), merged(lt, '#8e947a', 0.9)]
    return '\n'.join(g)


def foreground(rnd):
    """Our side of the valley: an Aleppo pine wood seen from above its edge. Rows of crowns, each a dark mass with its
    sunlit top on the right; the rows lower down (nearer) cover the ones above. One path per colour and row."""
    g = []
    sps = SP(231)
    body = sps[0]
    g.append(P(simplify(body), 'url(#gFgD)', None, 1))
    top = top_at(body)
    # crowns scattered at random (no closer than their size allows), smaller and sparser out on the spur
    crowns = []
    tries = 0
    while len(crowns) < 165 and tries < 6000:
        tries += 1
        x = rnd.uniform(-4, 127)
        t = top(x)
        y = t + 0.9 + rnd.random() ** 1.4 * (158 - t)
        if y > 150 and rnd.random() < 0.7:          # under the forecast row: hardly seen
            continue
        r = rnd.uniform(1.1, 2.3) * (1 + (y - 120) / 120)
        if top(min(127.9, x + r)) > y or top(max(-4, x - r)) > y:   # keep the crowns inside the wood's edge
            continue
        if any((x - cx) ** 2 + ((y - cy) * 1.6) ** 2 < (0.8 * (r + cr)) ** 2 for (cx, cy, cr) in crowns):
            continue
        crowns.append((x, y, r))
    x = 62.0                                     # crowns along the wood's lower edge round off its steps
    while x < 128:
        crowns.append((x, top(x) + 0.5, rnd.uniform(1.3, 1.9)))
        x += rnd.uniform(1.8, 2.6)
    crowns += [(127.0, y, 1.7) for y in (157.6, 160.4, 163.0)]
    crowns.sort(key=lambda c: c[1])
    band = []
    for c in crowns + [(0, 999, 0)]:
        if band and (c[1] - band[0][1] > 3.0):
            sh, md, lt = [], [], []
            for (cx, cy, r) in band:
                sh.append(ell(cx - r * 0.15, cy + r * 0.12, r, r * 0.55))
                md.append(ell(cx + r * 0.1, cy - r * 0.08, r * 0.78, r * 0.42))
                if cy < 154:
                    lt.append(ell(cx + r * 0.35, cy - r * 0.22, r * 0.4, r * 0.22))
            g += [merged(sh, '#2c3826', 0.9), merged(md, '#3f5235'), merged(lt, '#5a6f42', 0.85)]
            band = []
        band.append(c)
    for sp in sps[1:]:                           # the hand-drawn pines on the skyline: trunks and flat crowns
        xs = [p[0] for p in sp]
        ys = [p[1] for p in sp]
        if (max(ys) - min(ys)) > 2.5 * (max(xs) - min(xs)):
            g.append(P(sp, '#5b4636'))
        else:
            g.append(P(sp, '#34452b'))
            cx = (min(xs) + max(xs)) / 2
            g.append(P(blob(cx + (max(xs) - min(xs)) * 0.18, min(ys) + (max(ys) - min(ys)) * 0.35,
                            (max(xs) - min(xs)) * 0.3, (max(ys) - min(ys)) * 0.28, rnd, 7), '#55693d', 0.9, 1))
    return '\n'.join(g)


DEFS = '''
<linearGradient id="gPorts" gradientUnits="userSpaceOnUse" x1="0" y1="95" x2="0" y2="130"><stop offset="0" stop-color="#8c9db2"/><stop offset="0.45" stop-color="#97a6b8"/><stop offset="1" stop-color="#a4b2c2"/></linearGradient>
<linearGradient id="gFar2" gradientUnits="userSpaceOnUse" x1="0" y1="96" x2="0" y2="124"><stop offset="0" stop-color="#849590"/><stop offset="1" stop-color="#7a8b84"/></linearGradient>
<linearGradient id="gMid" gradientUnits="userSpaceOnUse" x1="0" y1="112" x2="0" y2="132"><stop offset="0" stop-color="#768870"/><stop offset="1" stop-color="#6c7e66"/></linearGradient>
<linearGradient id="gNear" gradientUnits="userSpaceOnUse" x1="0" y1="115" x2="0" y2="140"><stop offset="0" stop-color="#5d6f46"/><stop offset="1" stop-color="#4f603d"/></linearGradient>
<linearGradient id="gHillD" gradientUnits="userSpaceOnUse" x1="0" y1="112" x2="0" y2="162"><stop offset="0" stop-color="#a39069"/><stop offset="0.45" stop-color="#93835c"/><stop offset="1" stop-color="#6a6145"/></linearGradient>
<linearGradient id="gFgD" gradientUnits="userSpaceOnUse" x1="0" y1="118" x2="0" y2="164"><stop offset="0" stop-color="#405236"/><stop offset="1" stop-color="#2b3725"/></linearGradient>
<linearGradient id="gTowerLit" gradientUnits="userSpaceOnUse" x1="0" y1="64" x2="0" y2="121"><stop offset="0" stop-color="#d8b780"/><stop offset="0.6" stop-color="#d1af7a"/><stop offset="1" stop-color="#c2a070"/></linearGradient>
<linearGradient id="gTowerShade" gradientUnits="userSpaceOnUse" x1="0" y1="64" x2="0" y2="121"><stop offset="0" stop-color="#a2865f"/><stop offset="1" stop-color="#937856"/></linearGradient>
'''


def build():
    rnd = random.Random(SEED)
    rows = lambda r: [h for h in houses if h['row'] == r]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % DEFS,
           land(rnd),
           house_row(rows('back'), rnd, 0.10),
           church(rnd),
           house_row(rows('front'), rnd, 0.06),
           house_row(rows('left'), rnd, 0.06),
           terraces(rnd),
           olives(rnd),
           foreground(rnd),
           '</svg>']
    open(OUT, 'w').write('\n'.join(out))


build()
print('ok', OUT)
