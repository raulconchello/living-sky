#!/usr/bin/env python3
"""Ulm's painted day skyline (assets/skylines/ulm_day.svg), drawn from photos of the real place.

The view (ulm.json): from the Neu-Ulm bank of the Danube near the Herdbruecke, looking north-west across the river at
the old town. Keeps the measured landmarks of the current ulm_day.svg (the Minster: west tower, nave, choir and choir
towers; the leaning Metzgerturm; the Alb ridges; the big tree on the Neu-Ulm bank) and rebuilds everything else:
  * the Minster in its real stone: a light, warm grey limestone/sandstone that weathers darker on the tower, with dark
    tracery; the nave and choir roofs in red-brown tiles; flying buttresses and pinnacles over the aisle
  * the Metzgerturm: tan-grey brick, a steep hipped roof of glazed tiles in mottled browns, two finials on its short
    ridge, small arched windows and the corbel frieze
  * the houses behind the Danube wall: the Fischerviertel gable fronts (white and pastel plaster, green and red
    shutters, one half-timbered, one stepped gable), the glass pyramid of the Zentralbibliothek peeking out, low old
    town roofs in front of the Minster, and the tall four- and five-storey row on the wall to the right
  * the red-brown brick city wall with its coping, the lawn and path along it (red benches, the promenade lamps of the
    night skyline), the stone riprap and the Danube, green-blue, with the town reflected in it
Real proportions: the houses by the wall at 1 m = 0.72 dp (a storey is about 2.2 dp, a window 0.8 x 1.05 dp), the
Minster at 1 m = 0.6 dp. The old-town roofs in front of the Minster are kept lower than real so the aisle stays in view.

Light: the view faces north-west (about 315 degrees). The sun stands south-east in the morning (behind the viewer),
south at noon (behind-left) and south-west to west in the afternoon and evening (left, then ahead-left), so for most
of the day it comes from the left and from behind: the faces towards us (the south side of the Minster, the river
fronts of the houses) are lit, the left edges catch the most light, and the faces turned to the right (east-facing:
the receding right roof slopes and side walls, the right faces of buttresses, pinnacles and the spire, the apse) lie in
shade.

usage: git show d069112:assets/skylines/ulm_day.svg > /var/tmp/ulm_grey.svg   (the grey day SVG it was painted from)
       tools/daypaint/ulm.py /var/tmp/ulm_grey.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/ulm_day.svg
References (Wikimedia Commons): see "credits" in assets/skylines/ulm.json.
"""
import math
import random
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 7
svg = open(SRC).read()
ELS = re.findall(r'<(path|rect)\b([^>]*?)/?>', svg)


def attr(a, k):
    m = re.search(r'\b%s="([^"]*)"' % k, a)
    return m.group(1) if m else None


def subpaths(d):
    return [[(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sp)]
            for sp in re.findall(r'M[^M]*', d)]


def D(i):
    return attr(ELS[i][1], 'd')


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
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"%s/>' % (x0, y0, x1 - x0, y1 - y0, fill, o)


def P(pts, fill, op=None):
    if len(pts) < 3:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join('%.2f,%.2f' % p for p in pts), fill, o)


def E(cx, cy, rx, ry, fill, op=None, n=10):
    """an ellipse as a polygon, so svgpack can merge the foliage clumps of one colour into one path"""
    return P([(cx + rx * math.cos(2 * math.pi * (i + 0.5) / n), cy + ry * math.sin(2 * math.pi * (i + 0.5) / n))
              for i in range(n)], fill, op)


def clip(poly, a, b):
    """Sutherland-Hodgman: the part of poly on the left of the directed line a->b (y down: 'left' = cross < 0)."""
    def inside(p):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0

    def inter(p, q):
        x1, y1, x2, y2 = p[0], p[1], q[0], q[1]
        x3, y3, x4, y4 = a[0], a[1], b[0], b[1]
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-12:
            return q
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    out = []
    for i in range(len(poly)):
        p, q = poly[i - 1], poly[i]
        if inside(q):
            if not inside(p):
                out.append(inter(p, q))
            out.append(q)
        elif inside(p):
            out.append(inter(p, q))
    return out


def band(poly, x0, x1, y0=-999, y1=999):
    """poly cut to the box [x0, x1] x [y0, y1]."""
    p = clip(poly, (x0, 1000), (x0, -1000))      # keep x >= x0
    p = clip(p, (x1, -1000), (x1, 1000)) if p else p        # keep x <= x1
    p = clip(p, (-1000, y0), (1000, y0)) if p else p        # keep y >= y0
    p = clip(p, (1000, y1), (-1000, y1)) if p else p        # keep y <= y1
    return p


def inside(pt, poly):
    x, y = pt
    c = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            c = not c
    return c


def envelope(polys):
    """top(x): the highest point (smallest y) over all outlines at x."""
    segs = []
    for pts in polys:
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            segs.append((ax, ay, bx, by))

    def at(x):
        best = 999
        for ax, ay, bx, by in segs:
            if min(ax, bx) - 1e-6 <= x <= max(ax, bx) + 1e-6:
                y = min(ay, by) if abs(bx - ax) < 1e-6 else ay + (by - ay) * (x - ax) / (bx - ax)
                best = min(best, y)
        return best
    return at


# ------------------------------------------------------------------ palette (from the reference photos)
HAZE = '#b6c4d1'
STONE = dict(lit='#c3bbab', bright='#d3ccbd', mid='#aca495', shade='#847c70', deep='#5f5850', win='#3f3e42',
             roof='#8d5444', roofHi='#93594a', roofS='#5f3a31', roofEave='#5a372f', aisle='#6d5d55')
MZ = dict(lit='#b59c80', low='#a38b71', shade='#7c6a58', win='#3a322d', frieze='#c7b096', roof='#806a55',
          roofS='#5c4b3c', fin='#3c3a38')
WALLS = ['#f2efe8', '#efe9dc', '#ebe2cf', '#f0e2b9', '#e9cfc2', '#ddd8ce', '#ecdcbf', '#f3eee2', '#e8d3a8',
         '#f1ede5', '#f4f1ea', '#e6e0d2', '#efe4c8']
ROOFS = ['#a95a3e', '#b4634a', '#9d5238', '#93503a', '#b86b4f', '#8a4a37', '#a3583f']
SHUT = ['#4d6a4c', '#9a3d33', '#6b4a36', '#4b5e6e']
WIN = '#454a53'
BRICK = dict(lit='#a1705a', dark='#8d5e4b', cap='#bca38f', capS='#6f4a3c', base='#7a5141')


def haze(c, k):
    return mix(c, HAZE, k)


# ------------------------------------------------------------------ houses
def windows_row(g, x0, x1, y, n, rnd, k, shut=None, ww=0.78, wh=1.05):
    if n <= 0:
        return
    gap = (x1 - x0 - n * ww) / (n + 1)
    if gap < 0.35:
        return
    for i in range(n):
        wx = x0 + gap + i * (ww + gap)
        g.append(R(wx, y, wx + ww, y + wh, haze(WIN, k)))
        if shut and gap > 0.75:
            g.append(R(wx - 0.3, y, wx, y + wh, haze(shut, k)))
            g.append(R(wx + ww, y, wx + ww + 0.3, y + wh, haze(shut, k)))


def gable_house(g, x, w, ridge, base, rnd, k, kind='plain', wall=None, roof=None, storey=2.2, depth=3.4):
    """A gable-front house: the gable faces the river, its right roof slope recedes to the right (in shade)."""
    wall = wall or rnd.choice(WALLS)
    roof = roof or rnd.choice(ROOFS)
    rh = w * rnd.uniform(0.62, 0.78)
    eave = ridge + rh
    xc = x + w / 2
    v = (min(depth, w * 0.6), 0.15)
    # the receding right slope and the side wall under it (drawn first: the next house covers most of it)
    g.append(P([(xc, ridge), (xc + v[0], ridge + v[1]), (x + w + v[0] + 0.3, eave + v[1]), (x + w + 0.3, eave)],
               haze(mul(roof, 0.74), k)))
    g.append(P([(xc + v[0], ridge + v[1]), (xc + v[0] + 0.25, ridge + v[1] + 0.2), (x + w + v[0] + 0.55, eave + v[1] + 0.1),
                (x + w + v[0] + 0.3, eave + v[1])], haze(mul(roof, 0.6), k)))
    g.append(R(x + w, eave, x + w + v[0] * 0.9, base, haze(mul(wall, 0.7), k)))
    # the facade and its gable
    g.append(R(x, eave, x + w, base, haze(wall, k)))
    if kind == 'stepped':
        steps = 4
        pts = [(x, eave)]
        for s in range(steps):
            yy = eave - (eave - ridge) * (s + 1) / (steps + 0.4)
            xx = x + (w / 2) * (s + 1) / (steps + 1)
            pts += [(xx - 0.0, pts[-1][1]), (xx, yy)]
        top = (xc - w * 0.09, xc + w * 0.09)
        pts += [(top[0], pts[-1][1]), (top[0], ridge), (top[1], ridge)]
        right = [(2 * xc - px, py) for px, py in reversed(pts[1:])]
        pts = pts + [(top[1], pts[-1][1])] + right[2:] + [(x + w, eave)]
        g.append(P(pts, haze(wall, k)))
        for s in range(steps):
            yy = eave - (eave - ridge) * (s + 1) / (steps + 0.4)
            xx = x + (w / 2) * (s + 1) / (steps + 1)
            g.append(R(xx - 0.15, yy - 0.2, xx + (w / 2) / (steps + 1) + 0.05, yy + 0.05, haze('#d9d2c4', k)))
            g.append(R(2 * xc - xx - (w / 2) / (steps + 1) - 0.05, yy - 0.2, 2 * xc - xx + 0.15, yy + 0.05,
                       haze('#b3aa9a', k)))
        g.append(R(top[0] - 0.1, ridge - 0.25, top[1] + 0.1, ridge + 0.05, haze('#d9d2c4', k)))
    else:
        g.append(P([(x, eave), (xc, ridge), (x + w, eave)], haze(wall, k)))
        # verges: the roof edge along both slopes, a thin shadow under it
        t = 0.5
        g.append(P([(x - 0.35, eave + 0.15), (xc, ridge - t), (x + w + 0.35, eave + 0.15), (x + w + 0.05, eave + 0.15 + t * 0.4),
                    (xc, ridge), (x - 0.05, eave + 0.15 + t * 0.4)], haze(roof, k)))
        g.append(P([(x + 0.1, eave + 0.55), (xc, ridge + 0.4), (x + w - 0.1, eave + 0.55), (x + w - 0.3, eave + 0.75),
                    (xc, ridge + 0.62), (x + 0.3, eave + 0.75)], haze(mul(wall, 0.84), k), 0.8))
    if kind == 'timber':     # half-timbering: sills and posts in red-brown, a few braces
        tc = haze('#7d4232', k)
        yy = eave
        while yy < base - 0.5:
            g.append(R(x, yy, x + w, yy + 0.2, tc))
            yy += storey
        nposts = max(3, int(w / 1.3))
        for i in range(nposts + 1):
            px = x + i * (w - 0.18) / nposts
            g.append(R(px, eave, px + 0.18, base, tc))
        for i in range(0, nposts, 2):
            px = x + i * (w - 0.18) / nposts
            sw = (w - 0.18) / nposts
            yy = eave
            while yy < base - storey:
                g.append(P([(px, yy + storey), (px + 0.2, yy + storey), (px + sw + 0.18, yy + 0.2), (px + sw - 0.02, yy + 0.2)], tc))
                yy += storey
        # the gable timbers
        g.append(R(x + w * 0.2, eave - rh * 0.42, x + w * 0.8, eave - rh * 0.42 + 0.18, tc))
        g.append(R(xc - 0.09, ridge + 0.6, xc + 0.09, eave, tc))
    # windows: floors under the eave, and two or one in the gable
    sh = rnd.choice(SHUT) if rnd.random() < 0.4 else None
    n = max(2, min(4, int(w / 1.9)))
    y = eave + 0.65
    while y + 1.05 < base - 0.2:
        windows_row(g, x, x + w, y, n, rnd, k, sh)
        y += storey
    gy = eave - rh * 0.42 + 0.35
    if rh > 3.0:
        windows_row(g, x + w * 0.22, x + w * 0.78, gy, 2 if w > 5 else 1, rnd, k, sh)
    if rh > 4.6:
        windows_row(g, xc - 0.9, xc + 0.9, eave - rh * 0.72 + 0.2, 1, rnd, k, None, 0.6, 0.8)
    return wall


def eaves_house(g, x, w, ridge, base, rnd, k, wall=None, roof=None, storey=2.2, depth=2.0, dormers=True, hip=False):
    """An eaves-front house: the roof's front slope faces the river (lit), the right gable end recedes (shade)."""
    wall = wall or rnd.choice(WALLS)
    roof = roof or rnd.choice(ROOFS)
    rh = rnd.uniform(3.6, 5.2)
    eave = ridge + rh
    d = depth
    # right end: the gable end (or hip) receding to the right, in shade
    if hip:
        g.append(P([(x + w - rh * 0.55, ridge), (x + w + d * 0.5, ridge + 0.1), (x + w + d + 0.3, eave + 0.1), (x + w + 0.3, eave)],
                   haze(mul(roof, 0.7), k)))
    else:
        g.append(R(x + w, eave, x + w + d, base, haze(mul(wall, 0.7), k)))
        g.append(P([(x + w, eave), (x + w + d * 0.5, ridge), (x + w + d, eave + 0.1)], haze(mul(wall, 0.7), k)))
        g.append(P([(x + w - 0.1, eave + 0.05), (x + w + d * 0.5 - 0.15, ridge - 0.3), (x + w + d * 0.5 + 0.1, ridge - 0.3),
                    (x + w + 0.15, eave + 0.05)], haze(mul(roof, 0.66), k)))
    g.append(R(x, eave, x + w, base, haze(wall, k)))
    g.append(R(x, eave, x + w, eave + 0.45, haze(mul(wall, 0.78), k)))                     # eave shadow
    # the front slope
    if hip:
        pts = [(x - 0.3, eave), (x + rh * 0.55, ridge), (x + w - rh * 0.55, ridge), (x + w + 0.3, eave)]
    else:
        pts = [(x - 0.3, eave), (x - 0.3 + 0.2, ridge), (x + w + 0.1, ridge), (x + w + 0.3, eave)]
    g.append(P(pts, haze(roof, k)))
    g.append(R(x - 0.3, eave - 0.3, x + w + 0.3, eave, haze(mul(roof, 0.82), k)))                  # gutter line
    g.append(R(pts[1][0], ridge, pts[2][0], ridge + 0.22, haze(mul(roof, 0.8), k)))                # ridge tiles
    # dormers: little gabled boxes with a window, lit fronts, their right cheeks in shade
    if dormers and w > 5:
        nd = max(1, min(4, int(w / 4.2)))
        gap = w / nd
        for i in range(nd):
            if rnd.random() < 0.25:
                continue
            dw = rnd.uniform(1.3, 1.8)
            dx = x + gap * (i + 0.5) - dw / 2
            dy = eave - rh * rnd.uniform(0.45, 0.6)
            dh = 1.5
            g.append(R(dx, dy, dx + dw, dy + dh, haze(mix(wall, '#ffffff', 0.15), k)))
            g.append(R(dx + 0.3, dy + 0.35, dx + dw - 0.3, dy + dh - 0.1, haze(WIN, k)))
            g.append(R(dx + dw, dy + 0.1, dx + dw + 0.35, dy + dh, haze(mul(roof, 0.6), k)))
            g.append(P([(dx - 0.25, dy + 0.1), (dx + dw / 2, dy - 0.75), (dx + dw + 0.25, dy + 0.1)], haze(mul(roof, 0.92), k)))
    # chimney
    if rnd.random() < 0.5:
        cx = x + w * rnd.uniform(0.25, 0.75)
        g.append(R(cx, ridge - 1.4, cx + 0.6, ridge + 0.5, haze(mul(wall, 0.82), k)))
        g.append(R(cx + 0.42, ridge - 1.4, cx + 0.6, ridge + 0.5, haze(mul(wall, 0.62), k)))
        g.append(R(cx - 0.08, ridge - 1.55, cx + 0.68, ridge - 1.3, haze('#5b524c', k)))
    sh = rnd.choice(SHUT) if rnd.random() < 0.5 else None
    n = max(2, min(6, int(w / 1.75)))
    y = eave + 0.75
    while y + 1.05 < base - 0.2:
        windows_row(g, x, x + w, y, n, rnd, k, sh)
        y += storey
    return wall


def low_row(g, x0, x1, top, base, rnd, k):
    """The old town between the wall and the Minster: low roofs and a few gable ends, kept down so the aisle shows."""
    x = x0
    while x < x1:
        w = rnd.uniform(5.5, 9.5)
        w = min(w, x1 - x + 0.5)
        t = top(x, x + w) + rnd.uniform(-0.9, 1.2)
        if rnd.random() < 0.35 and w < 8:
            gable_house(g, x, w * 0.8, t - 1.6, base, rnd, k, storey=2.0, depth=2.0)
        else:
            eaves_house(g, x, w, t, base, rnd, k, storey=2.0, depth=1.4, dormers=rnd.random() < 0.6)
        x += w


# ------------------------------------------------------------------ the Minster
def minster(g):
    m = STONE
    west = subpaths(D(10))
    tower = west[0]
    pins = west[1:]
    # --- west tower: the body in lit stone, weathered a little darker towards the top
    g.append(P(tower, 'url(#gTowerD)'))
    for sp in pins:
        g.append(P(sp, 'url(#gTowerD)'))
    # octagon and spire: the front face lit, the left diagonal face brighter, the right one in shade
    cx = 199.02
    spire_top = (cx, 39.1)
    lf = band(tower, 186, 400, 30, 75.2)
    for a, b, col, op in (((cx + 1.95, 75.2), spire_top, m['shade'], 0.85), ((cx - 1.95, 75.2), spire_top, m['bright'], 0.35)):
        if a[0] > cx:
            part = clip(lf, spire_top, a)        # right of the line apex -> base right
        else:
            part = clip(lf, a, spire_top)        # left of the line base left -> apex
        g.append(P(part, col, op))
    octa = band(tower, 193.9, 204.1, 75.2, 94.2)
    g.append(P(band(octa, cx + 2.0, 210), m['shade'], 0.85))
    g.append(P(band(octa, 180, cx - 2.0), m['bright'], 0.4))
    # the corner pinnacles of the octagon: right halves in shade
    for sp in pins:
        xs = [p[0] for p in sp]
        mid = (min(xs) + max(xs)) / 2
        g.append(P(band(sp, mid + 0.15, 300), m['shade'], 0.85))
    # lower square tower: corner buttresses catch the light on the left, their right faces and the shadows they cast
    # fall to the right
    low = band(tower, 180, 220, 94.2, 140)
    g.append(P(band(low, 180, 192.6), m['bright'], 0.45))
    for x0, x1, op in ((192.6, 193.3, 0.85), (205.9, 207.4, 0.9)):
        g.append(P(band(low, x0, x1), m['shade'], op))
    for xb in (196.2, 201.2):           # inner buttresses: a lit strip and a shade strip
        g.append(R(xb, 95.2, xb + 0.55, 136, m['bright'], 0.75))
        g.append(R(xb + 0.55, 95.2, xb + 0.95, 136, m['shade'], 0.7))
    # string courses and the galleries at 70, 102 and 143 m: a lit ledge with a shadow line under it
    for y, x0, x1 in ((94.0, 190.9, 207.1), (75.0, 192.8, 205.2), (108.6, 191.2, 206.8), (121.7, 190.9, 207.1)):
        g.append(R(x0, y - 0.3, x1, y + 0.05, m['bright']))
        g.append(R(x0, y + 0.05, x1, y + 0.4, m['deep'], 0.55))
    # weathering streaks: the tower's stone runs darker in vertical bands
    rnd = random.Random(5)
    for i in range(16):
        x = rnd.uniform(193.5, 205)
        y0 = rnd.uniform(78, 120)
        g.append(R(x, y0, x + rnd.uniform(0.15, 0.35), y0 + rnd.uniform(6, 16), m['deep'], 0.18))
    # tracery: the openings (spire, octagon windows, belfry and the great west window) in dark stone and glass
    for sp in subpaths(D(12)):
        g.append(P(sp, '#3d3a3a', 0.72))
    # blind tracery: the whole tower is panelled in tall narrow gothic panels; thin shaded mullions with a lit edge
    for y0, y1, xs in ((95.2, 108.2, (193.9, 195.0, 202.9, 204.0)), (109.3, 121.2, (193.9, 195.2, 196.3, 201.7, 202.8, 204.1)),
                       (122.6, 136.0, (194.0, 195.3, 196.6, 197.9, 200.1, 201.4, 202.7, 204.0)),
                       (76.0, 93.4, (195.1, 196.6, 201.4, 202.9))):
        for x in xs:
            g.append(R(x, y0, x + 0.16, y1, m['deep'], 0.42))
            g.append(R(x - 0.14, y0, x, y1, m['bright'], 0.5))
        for x in xs[:-1]:      # little pointed heads of the panels under each course
            g.append(P([(x + 0.16, y0 + 1.1), (x + 0.6, y0 + 0.35), (x + 1.0, y0 + 1.1)], m['deep'], 0.3))
    # the great west porch: its three arches at the foot, in shadow
    for x in (193.1, 197.6, 202.1):
        g.append(P([(x, 136), (x, 131.6), (x + 0.85, 130.2), (x + 1.7, 131.6), (x + 1.7, 136)], m['deep'], 0.75))
    # --- nave: roof, clerestory, aisle roof, aisle wall, buttresses, pinnacles and flyers
    roofs = subpaths(D(4))
    nave_roof, choir_roof = roofs[0], roofs[1]
    g.append(P(nave_roof, 'url(#gRoofD)'))
    for y in [101.6 + 0.9 * i for i in range(9)]:                   # tile courses
        g.append(R(206.9, y, 248.4, y + 0.14, m['roofS'], 0.22))
    g.append(R(206.8, 100.6, 248.56, 101.05, m['roofEave']))       # ridge
    g.append(P(choir_roof, mix(m['roof'], '#6b4a44', 0.35)))
    g.append(P([(260.8, 108.1), (265.0, 117.4), (265, 119.2), (258.6, 119.2)], m['roofS']))    # the apse hip, east
    wall = subpaths(D(6))
    clere, cpins, choir_wall = wall[0], wall[1:9], wall[9]
    g.append(P(clere, m['mid']))
    g.append(R(207.16, 109.48, 248.56, 110.1, m['deep'], 0.5))     # shadow under the eave
    for sp in cpins:
        g.append(P(sp, m['lit']))
        xs = [p[0] for p in sp]
        g.append(P(band(sp, (min(xs) + max(xs)) / 2 + 0.1, 300), m['shade']))
    # the choir: polygonal apse turning away to the right: its facets darken
    g.append(P(choir_wall, m['lit']))
    for x0, x1, c in ((254.8, 258.1, m['mid']), (259.3, 261.9, mix(m['mid'], m['shade'], 0.45)),
                      (262.8, 265.0, m['shade'])):
        g.append(R(x0, 117.4, x1, 144.4, c))
    g.append(R(247.6, 117.4, 265, 118.0, m['deep'], 0.5))
    # aisle roof: the lean-to roof behind the aisle's pierced parapet, mostly in the shadow of the flyers
    band_ = subpaths(D(7))[0]
    g.append(P(band_, m['aisle']))
    g.append(R(207.16, 118.36, 247.3, 118.7, m['deep'], 0.6))
    aw = subpaths(D(8))
    g.append(P(aw[0], m['lit']))
    g.append(R(207.16, 121.5, 247.3, 122.5, m['bright']))                 # the parapet along the aisle
    for x in [207.6 + 0.9 * i for i in range(44)]:                           # its tracery openings
        g.append(R(x, 121.7, x + 0.45, 122.25, m['shade'], 0.7))
    g.append(R(207.16, 122.5, 247.3, 123.0, m['deep'], 0.45))
    # windows of the clerestory, the aisle and the choir: dark glass in stone frames
    for sp in subpaths(D(11)):
        xs = [p[0] for p in sp]
        ys = [p[1] for p in sp]
        g.append(P(sp, '#43444a'))
        g.append(R(min(xs) - 0.25, max(ys), max(xs) + 0.25, max(ys) + 0.3, m['bright']))           # sill
        mx = (min(xs) + max(xs)) / 2
        g.append(R(mx - 0.07, min(ys) + 0.9, mx + 0.07, max(ys), m['mid'], 0.8))                     # mullion
    # flying buttresses: from each aisle buttress up to the clerestory, receding to the right
    for sp in aw[1:]:
        xs = [p[0] for p in sp]
        ys = [p[1] for p in sp]
        if len(sp) == 4 and min(ys) < 117 and max(xs) < 248:
            x0 = (min(xs) + max(xs)) / 2
            g.append(P([(x0 + 0.2, 117.2), (x0 + 0.55, 117.6), (x0 + 2.1, 112.4), (x0 + 1.75, 112.2)], m['mid']))
            g.append(P([(x0 + 0.55, 117.6), (x0 + 0.75, 117.9), (x0 + 2.25, 112.8), (x0 + 2.1, 112.4)], m['shade']))
    # buttresses and pinnacles: front faces lit, right faces in shade, and the shadow cast on the wall
    for sp in aw[1:]:
        xs = [p[0] for p in sp]
        ys = [p[1] for p in sp]
        x0, x1 = min(xs), max(xs)
        if len(sp) == 4:
            g.append(R(x1, max(min(ys), 122.1), x1 + 0.55, 144.4, m['shade'], 0.55))     # cast shadow on the wall
            g.append(P(sp, m['bright']))
            g.append(R(x1 - 0.42, min(ys), x1, 144.4, m['shade']))
            g.append(R(x0, min(ys) + 3.2, x1, min(ys) + 3.5, m['deep'], 0.6))            # weathering offsets
            g.append(R(x0, min(ys) + 12.0, x1, min(ys) + 12.3, m['deep'], 0.6))
        else:
            g.append(P(sp, m['bright']))
            g.append(P(band(sp, (x0 + x1) / 2 + 0.05, 300), m['shade']))
            for yy in (min(ys) + 2.0, min(ys) + 4.0, min(ys) + 6.0):     # crockets: little lit knobs on the left
                if yy < max(ys) - 0.4:
                    g.append(R(x0 - 0.12, yy, x0 + 0.2, yy + 0.3, m['bright']))
    # --- choir towers: the rear (north) one mostly in shade, the front (south) one lit
    for i, shade_k in ((5, 0.55), (9, 0.0)):
        sp = subpaths(D(i))[0]
        base = mix(m['lit'], m['shade'], shade_k)
        g.append(P(sp, base))
        xs = [p[0] for p in sp]
        x0, x1 = min(xs), max(xs)
        cxt = (x0 + x1) / 2
        g.append(P(band(sp, x1 - 1.0, 300), m['shade']))
        g.append(P(band(sp, x0 - 1, x0 + 0.9, 84, 140), m['bright'], 0.6 * (1 - shade_k)))
        g.append(P(clip(band(sp, cxt + 0.35, 300, 80, 100.2), (cxt, 84.4), (cxt + 2.6, 100.2)), m['shade']))
        g.append(R(x0, 100.0, x1, 100.35, m['bright']))
        g.append(R(x0, 100.35, x1, 100.7, m['deep'], 0.5))
    # the opening in the front choir tower is part of D(12); repeat it so it stays on top
    for sp in subpaths(D(12)):
        xs = [p[0] for p in sp]
        if min(xs) > 240:
            g.append(P(sp, '#3d3a3a', 0.72))


# ------------------------------------------------------------------ the Metzgerturm
def metzgerturm(g):
    body = subpaths(D(15))[0]
    roof = subpaths(D(17))[0]
    # the lean: left edge from (140.92, 145.82) to (138.97, 123.07)
    def lx(y):
        return 140.92 + (138.97 - 140.92) * (145.82 - y) / (145.82 - 123.07)

    def rx(y):
        return 147.69 + (146.46 - 147.69) * (145.82 - y) / (145.82 - 123.07)
    g.append(P(body, 'url(#gMzD)'))
    # the right (east) face in shade
    a, b = (rx(123.0) - 1.25, 123.0), (rx(146) - 1.25, 146)
    g.append(P(clip(body, a, b), MZ['shade']))
    # brick courses and patches: a few faint darker bands
    rnd = random.Random(3)
    for i in range(14):
        y = rnd.uniform(124.5, 136)
        x = rnd.uniform(lx(y) + 0.2, rx(y) - 2.2)
        g.append(R(x, y, x + rnd.uniform(0.6, 1.6), y + 0.22, '#8a7562', 0.45))
    # corbel frieze under the top: a light band with small dark arches (the old drawing's marks)
    g.append(P([(lx(125.0), 125.0), (rx(125.0) - 1.25, 125.0), (rx(125.9) - 1.25, 125.9), (lx(125.9), 125.9)], MZ['frieze']))
    for sp in subpaths(D(16)):
        g.append(P(sp, '#4d4038'))
    # small arched windows
    for y, fx in ((128.0, 0.28), (128.0, 0.62), (131.4, 0.45), (134.6, 0.3)):
        x = lx(y) + (rx(y) - lx(y)) * fx
        g.append(P([(x, y + 1.15), (x, y + 0.3), (x + 0.28, y), (x + 0.56, y + 0.3), (x + 0.56, y + 1.15)], MZ['win']))
    # the roof: glazed tiles in mottled browns; front face lit, right (east) face in shade, two finials on the ridge
    g.append(P(roof, MZ['roof']))
    g.append(P(clip(roof, (143.0, 116.4), (146.9, 123.3)), MZ['roofS']))
    g.append(R(138.76, 122.75, 146.68, 123.21, '#4a3d33'))
    rnd = random.Random(9)
    flecks = ['#9a8460', '#6f7350', '#5a4535', '#94664a', '#a8946c']
    n = 0
    while n < 46:
        x, y = rnd.uniform(139, 146.5), rnd.uniform(117.0, 122.6)
        if inside((x, y), roof) and inside((x + 0.35, y + 0.25), roof):
            c = rnd.choice(flecks)
            g.append(R(x, y, x + 0.34, y + 0.24, mul(c, 0.78) if x > 143.3 + (y - 117) * 0.6 else c, 0.8))
            n += 1
    for fx in (141.62, 142.78):         # two finials, as the photos show (the old drawing had one)
        g.append(R(fx, 114.5, fx + 0.14, 116.7, MZ['fin']))
        g.append(E(fx + 0.07, 115.3, 0.2, 0.2, MZ['fin']))


# ------------------------------------------------------------------ the glass pyramid of the Zentralbibliothek
def pyramid(g):
    ax, ay = 159.5, 117.4
    l, r, base = 151.0, 168.0, 131.0
    g.append(P([(ax, ay), (l, base), (ax + 0.8, base)], '#a9bccb'))         # front-left face, lit, reflecting sky
    g.append(P([(ax, ay), (ax + 0.8, base), (r, base)], '#73899b'))         # right face in shade
    for i in range(1, 6):                                                    # the steel grid
        t = i / 6
        y = ay + (base - ay) * t
        g.append(R(ax + (l - ax) * t, y, ax + (r - ax) * t, y + 0.12, '#5f7282', 0.55))
    for t in (0.25, 0.5, 0.75):
        g.append(P([(ax, ay), (ax + (l - ax) * t - 0.06, base), (ax + (l - ax) * t + 0.06, base)], '#5f7282', 0.5))
        g.append(P([(ax, ay), (ax + (r - ax) * t - 0.06, base), (ax + (r - ax) * t + 0.06, base)], '#4e6070', 0.5))


# ------------------------------------------------------------------ trees
def tree(g, cx, base, top, half, rnd, k=0.0, lit=None):
    """A broad deciduous tree (lime, chestnut): trunk, then clumps of foliage, shade below-right, light top-left."""
    tones = lit or rnd.choice([('#74904a', '#5a7438', '#41572c'), ('#7a944d', '#5f7a3b', '#455c2e'),
                               ('#6f8945', '#556d35', '#3d5229')])
    lt, md, dk = (haze(c, k) for c in tones)
    ch = base - top
    g.append(R(cx - 0.35, top + ch * 0.55, cx + 0.35, base, haze('#5d5042', k)))
    g.append(P([(cx - 0.2, top + ch * 0.6), (cx - 1.4, top + ch * 0.42), (cx - 1.2, top + ch * 0.4), (cx + 0.1, top + ch * 0.55)],
               haze('#5d5042', k)))
    cy = top + ch * 0.4
    ry = ch * 0.42
    for i in range(13):
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0.2, 0.75)
        x = cx + math.cos(a) * half * rr * 0.85
        y = cy + math.sin(a) * ry * rr * 0.8 + 0.6
        g.append(E(x, y, rnd.uniform(0.4, 0.6) * half, rnd.uniform(0.32, 0.5) * ry, dk))
    for i in range(14):
        a = rnd.uniform(math.pi * 0.85, math.pi * 2.15)
        rr = rnd.uniform(0.15, 0.75)
        x = cx + math.cos(a) * half * rr * 0.8 - half * 0.1
        y = cy + math.sin(a) * ry * rr * 0.75 - ry * 0.05
        g.append(E(x, y, rnd.uniform(0.2, 0.34) * half, rnd.uniform(0.17, 0.3) * ry, md, n=8))
    for i in range(9):
        a = rnd.uniform(math.pi * 1.0, math.pi * 1.8)
        rr = rnd.uniform(0.3, 0.8)
        x = cx + math.cos(a) * half * rr * 0.8
        y = cy + math.sin(a) * ry * rr * 0.8
        g.append(E(x, y, rnd.uniform(0.1, 0.18) * half, rnd.uniform(0.09, 0.16) * ry, lt, n=7))


# ------------------------------------------------------------------ the wall, the bank and the river
WALL_TOP, WALL_BOT, BANK_BOT, WATER = 136.4, 140.9, 142.5, 143.3


def city_wall(g, rnd):
    g.append(R(-6, WALL_TOP, 392, WALL_BOT, 'url(#gWallD)'))
    # brick: patches of darker and lighter brick, damp streaks, ivy
    for i in range(70):
        x = rnd.uniform(-5, 390)
        y = rnd.uniform(WALL_TOP + 0.6, WALL_BOT - 0.8)
        w = rnd.uniform(1.5, 6)
        c = rnd.choice([BRICK['dark'], '#a97a62', '#94675a', '#8a6150'])
        g.append(R(x, y, x + w, y + rnd.uniform(0.3, 1.2), c, 0.55))
    for i in range(28):
        x = rnd.uniform(-5, 390)
        g.append(R(x, WALL_TOP + 0.4, x + rnd.uniform(0.25, 0.7), WALL_TOP + rnd.uniform(1.5, 4.0), '#6f4f42', 0.35))
    for x in (52, 131, 236, 300, 352):       # ivy over the wall
        for j in range(5):
            g.append(E(x + rnd.uniform(-1.5, 1.5), WALL_TOP + rnd.uniform(0.6, 2.6), rnd.uniform(0.6, 1.3), rnd.uniform(0.5, 1.0),
                       rnd.choice(['#566c34', '#4a5f2e', '#627a3c'])))
    # buttress joints: a lit edge and a shade edge every so often
    for x in (24.0, 88.0, 118.0, 170.0, 214.0, 258.0, 322.0, 371.0):
        g.append(R(x, WALL_TOP + 0.5, x + 0.3, WALL_BOT, '#b08470', 0.6))
        g.append(R(x + 0.3, WALL_TOP + 0.5, x + 0.75, WALL_BOT, '#6e4b3e', 0.5))
    # gates: two small arched doorways at the foot
    for x in (101.0, 287.0):
        g.append(P([(x, WALL_BOT), (x, WALL_BOT - 1.6), (x + 0.6, WALL_BOT - 2.25), (x + 1.2, WALL_BOT - 1.6), (x + 1.2, WALL_BOT)],
                   '#3e2f2a'))
    # coping: lighter stone along the top and its shadow
    g.append(R(-6, WALL_TOP - 0.15, 392, WALL_TOP + 0.35, BRICK['cap']))
    g.append(R(-6, WALL_TOP + 0.35, 392, WALL_TOP + 0.7, BRICK['capS'], 0.6))
    g.append(R(-6, WALL_BOT - 0.35, 392, WALL_BOT, BRICK['base'], 0.7))


def bank(g, rnd):
    # lawn and path at the foot of the wall, then the riprap down to the water
    g.append(R(-6, WALL_BOT, 392, BANK_BOT, '#7e9846'))
    g.append(R(-6, WALL_BOT, 392, WALL_BOT + 0.3, '#5f7538'))            # the shadow of the wall
    g.append(R(-6, WALL_BOT + 0.62, 392, WALL_BOT + 0.98, '#cfc6ae'))     # the path
    for x in (18, 46, 63, 84, 108, 127, 156, 178, 222, 247, 276, 304, 338):   # red benches along the path
        g.append(R(x, WALL_BOT + 0.25, x + 2.1, WALL_BOT + 0.55, '#b23a2e'))
        g.append(R(x, WALL_BOT + 0.55, x + 2.1, WALL_BOT + 0.7, '#6b2a22'))
    g.append(R(-6, BANK_BOT - 0.55, 392, BANK_BOT, '#6a823a'))           # grass on the bank edge
    for i in range(60):
        x = rnd.uniform(-6, 390)
        g.append(E(x, BANK_BOT - 0.35, rnd.uniform(0.6, 2.2), rnd.uniform(0.25, 0.55), rnd.choice(['#5a7232', '#88a050', '#6f8a40'])))
    g.append(R(-6, BANK_BOT, 392, WATER, '#a39b88'))                     # riprap
    for i in range(160):
        x = rnd.uniform(-6, 390)
        g.append(R(x, BANK_BOT + rnd.uniform(0.0, 0.5), x + rnd.uniform(0.4, 1.2), BANK_BOT + rnd.uniform(0.35, 0.8),
                   rnd.choice(['#8a8272', '#b9b19d', '#77705f']), 0.85))
    g.append(R(-6, WATER - 0.2, 392, WATER, '#5d594c', 0.7))


def lamps(g):
    """The promenade lamps (where the night skyline puts their glow): slim dark posts with a lantern."""
    for x in (29.29, 53.12, 74.68, 97.53, 115.36, 140.15, 158.03, 179.98, 200.1, 267.49):
        g.append(R(x - 0.11, 136.2, x + 0.11, WALL_BOT + 0.65, '#3f4245'))
        g.append(R(x - 0.36, 135.5, x + 0.36, 136.25, '#33363a'))
        g.append(R(x - 0.46, 135.35, x + 0.46, 135.55, '#2b2d30'))
        g.append(R(x - 0.2, 135.7, x + 0.2, 136.1, '#d8d4c4', 0.8))


WATER_STOPS = ((143.0, '#4d6b6c'), (150.5, '#3f6372'), (168.0, '#2c4b5e'))


def water_at(y):
    for (ya, ca), (yb, cb) in zip(WATER_STOPS, WATER_STOPS[1:]):
        if y <= yb:
            return mix(ca, cb, max(0.0, (y - ya) / (yb - ya)))
    return WATER_STOPS[-1][1]


def river(g, rnd, refl):
    """The Danube, calm and green-blue: the bank, the wall and the town mirrored in it, softly, broken by ripples."""
    g.append(R(-6, WATER, 392, 175, 'url(#gWaterD)'))
    g.append(R(-6, WATER, 392, WATER + 0.8, '#40553f', 0.7))                 # the grass bank mirrored
    g.append(R(-6, WATER + 0.8, 392, 150.2, 'url(#gReflWall)'))              # the brick wall mirrored
    kinds = {'light': 'url(#gReflL)', 'green': 'url(#gReflG)', 'stone': 'url(#gReflS)', 'tower': 'url(#gReflT)'}
    # the Minster mirrored (further back than the houses, so only below their reflections' tops)
    def mirror(poly):
        return [(x, WATER + (WATER - y) * 0.9) for x, y in poly]
    g.append(P(band(mirror(subpaths(D(10))[0]), 180, 220, 154.0, 176), 'url(#gReflS)'))
    g.append(P(band(mirror(subpaths(D(9))[0]), 240, 260, 154.0, 176), 'url(#gReflS)'))
    for r in refl:
        if r[0] == 'poly':
            g.append(P(band(mirror(r[1]), -10, 400, r[3], 176), kinds[r[2]]))
        else:
            x0, x1, kind, y0, y1 = r
            g.append(R(x0, y0, x1, y1, kinds[kind]))
    # ripples: thin lines of plain water colour cut the mirror image into bands, closer together far away
    y, step = WATER + 1.3, 0.55
    while y < 170:
        h = 0.14 + step * 0.16
        x = -6
        while x < 392:
            w = rnd.uniform(25, 140)
            g.append(R(x, y, x + w, y + h, water_at(y), 0.75))
            x += w + rnd.uniform(0.5, 6)
        y += step
        step = min(2.4, step * 1.13)
    # sky glints on the ripples, more on the sun side (left), and a few darker troughs
    for i in range(70):
        x = rnd.uniform(-5, 385)
        y = rnd.uniform(WATER + 1.5, 168)
        w = rnd.uniform(1.0, 5.0) * (0.6 + (y - WATER) / 25)
        g.append(R(x, y, x + w, y + 0.2, '#d7e4ea', 0.45 if x < 190 else 0.3))
    for i in range(40):
        x = rnd.uniform(-5, 385)
        y = rnd.uniform(WATER + 3, 168)
        g.append(R(x, y, x + rnd.uniform(3, 10), y + 0.3, '#24404e', 0.3))


def foreground_tree(g, rnd):
    sps = subpaths(D(31))
    crowns, trunk, ground = sps[:-2], sps[-2], sps[-1]
    # the Neu-Ulm bank: grass sloping into the water
    g.append(R(-4, 150.0, 24.5, 152.2, '#22362a', 0.45))                    # its mirror image
    g.append(P(ground, '#3f5729'))
    g.append(P([(-4, 145.6), (2, 144.6), (8, 145.4), (13, 144.9), (19, 146.0), (24, 147.2), (24, 147.9), (19, 146.8),
                (13, 145.7), (8, 146.2), (2, 145.4), (-4, 146.4)], '#5a7434'))
    g.append(R(-4, 149.4, 24, 150.0, '#33472a'))
    g.append(P(trunk, '#3f3a33'))
    g.append(P([(2.6, 139), (3.3, 139), (3.1, 147), (2.0, 147.5)], '#57503f'))
    for sp in crowns:
        g.append(P(sp, '#34482a'))
    # foliage: mid and lit clumps inside the crown, lit from the upper left
    allc = crowns
    n, tries = 0, 0
    while n < 70 and tries < 4000:
        tries += 1
        x, y = rnd.uniform(-14, 17), rnd.uniform(117, 139)
        if any(inside((x, y), c) for c in allc):
            lit = (x + (y - 117) * 0.9) < 6 and rnd.random() < 0.6
            col = rnd.choice(['#5c7a39', '#6a8a42']) if lit else rnd.choice(['#41582f', '#4a6334'])
            g.append(E(x, y, rnd.uniform(0.9, 1.9), rnd.uniform(0.7, 1.4), col))
            n += 1


DEFS = '''
<linearGradient id="gFar2D" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b2c0cd"/><stop offset="1" stop-color="#bfcad5"/></linearGradient>
<linearGradient id="gFarD" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#97a9a8"/><stop offset="1" stop-color="#a8b7b9"/></linearGradient>
<linearGradient id="gTowerD" gradientUnits="userSpaceOnUse" x1="0" y1="39" x2="0" y2="136"><stop offset="0" stop-color="#8d877d"/><stop offset="0.45" stop-color="#a49c8f"/><stop offset="1" stop-color="#b8b0a1"/></linearGradient>
<linearGradient id="gRoofD" gradientUnits="userSpaceOnUse" x1="0" y1="100.6" x2="0" y2="110"><stop offset="0" stop-color="#7e4a3d"/><stop offset="1" stop-color="#965a48"/></linearGradient>
<linearGradient id="gMzD" gradientUnits="userSpaceOnUse" x1="0" y1="123" x2="0" y2="140"><stop offset="0" stop-color="#b9a185"/><stop offset="1" stop-color="#9c856d"/></linearGradient>
<linearGradient id="gWallD" gradientUnits="userSpaceOnUse" x1="0" y1="136.4" x2="0" y2="141"><stop offset="0" stop-color="#9a705d"/><stop offset="1" stop-color="#7e5a49"/></linearGradient>
<linearGradient id="gReflWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6b5245" stop-opacity="0.6"/><stop offset="1" stop-color="#6b5245" stop-opacity="0.3"/></linearGradient>
<linearGradient id="gReflL" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d3cdc0" stop-opacity="0.24"/><stop offset="1" stop-color="#d3cdc0" stop-opacity="0"/></linearGradient>
<linearGradient id="gReflG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a3d26" stop-opacity="0.36"/><stop offset="1" stop-color="#2a3d26" stop-opacity="0"/></linearGradient>
<linearGradient id="gReflS" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b9b2a4" stop-opacity="0.04"/><stop offset="0.3" stop-color="#b9b2a4" stop-opacity="0.18"/><stop offset="1" stop-color="#b9b2a4" stop-opacity="0.03"/></linearGradient>
<linearGradient id="gReflT" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9e8a74" stop-opacity="0.34"/><stop offset="1" stop-color="#9e8a74" stop-opacity="0"/></linearGradient>
<linearGradient id="gWaterD" gradientUnits="userSpaceOnUse" x1="0" y1="143" x2="0" y2="168"><stop offset="0" stop-color="#4d6b6c"/><stop offset="0.3" stop-color="#3f6372"/><stop offset="1" stop-color="#2c4b5e"/></linearGradient>
'''


def build():
    rnd = random.Random(SEED)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % DEFS]
    g = out
    # far ridges: the Alb edge (Kuhberg, Michelsberg), wooded, in haze
    g.append(P(subpaths(D(0))[0], 'url(#gFar2D)'))
    g.append(P(subpaths(D(1))[0], 'url(#gFarD)'))
    # back row: the old-town roofscape behind the houses on the wall
    back = envelope(subpaths(D(2)) + subpaths(D(3)))

    def btop(a, b):
        return min(back(a + (b - a) * i / 6) for i in range(7))
    x = -6
    while x < 392:
        w = rnd.uniform(6, 11)
        t = btop(x, x + w) + rnd.uniform(-0.6, 0.6)
        if rnd.random() < 0.35:
            gable_house(g, x, w * 0.75, t, 137.5, rnd, 0.26, storey=2.1, depth=1.6)
        else:
            eaves_house(g, x, w, t + 0.6, 137.5, rnd, 0.26, storey=2.1, depth=1.6, dormers=rnd.random() < 0.5,
                        hip=rnd.random() < 0.25)
        x += w
    # the glass pyramid of the library, between the Metzgerturm and the Minster
    pyramid(g)
    # the Minster
    minster(g)
    # front row: the houses on the wall
    front = envelope(subpaths(D(18)) + subpaths(D(19)))

    def ftop(a, b):
        return min(front(a + (b - a) * i / 6) for i in range(7))
    refl = []
    rows = []
    # Fischerviertel gables, left of the Metzgerturm
    x = -7
    # one half-timbered and one stepped gable in each stretch between the trees
    kinds = [((38, 58), 'timber'), ((14, 23), 'stepped'), ((88, 104), 'stepped'), ((108, 128), 'timber')]
    while x < 136.5:
        gable = rnd.random() < 0.7
        w = rnd.uniform(4.8, 8.2) if gable else rnd.uniform(7.5, 12)
        w = min(w, 138.8 - x) if 138.8 - x - w < 4 else w
        t = ftop(x, x + w) - rnd.uniform(-1.0, 2.4)
        if gable:
            kind = next((kd for (a, b), kd in kinds if a <= x <= b), 'plain')
            kinds = [kd for kd in kinds if kd[1] != kind or not (kd[0][0] <= x <= kd[0][1])]
            wall = gable_house(g, x, w, t, 137.5, rnd, 0.03, kind=kind)
        else:
            wall = eaves_house(g, x, w, t + 1.2, 137.5, rnd, 0.03, dormers=True)
        rows.append((x, x + w, t))
        x += w
    # between the Metzgerturm and the Minster
    x = 147.4
    for w, gable in ((6.2, True), (8.6, False), (6.0, True), (7.4, False), (6.4, True), (6.0, True)):
        if x > 190:
            break
        t = min(ftop(x, x + w), 127.8) - rnd.uniform(0.0, 1.2)
        if gable:
            wall = gable_house(g, x, w, t, 137.5, rnd, 0.03, kind='plain')
        else:
            wall = eaves_house(g, x, w, t + 1.0, 137.5, rnd, 0.03)
        rows.append((x, x + w, t))
        x += w
    # in front of the Minster: the old town kept low (the aisle windows stay in view)
    low_row(g, 186.5, 266, lambda a, b: 130.2 + rnd.uniform(-0.6, 0.9), 137.5, rnd, 0.06)
    rows.append((186.5, 266.0, 130.5))
    # right: the tall row on the wall (four and five storeys, pastel, dormers), towards the Herdbruecke
    x = 265.5
    while x < 392:
        w = rnd.uniform(7.5, 12)
        t = ftop(x, x + w) - rnd.uniform(3.0, 5.0)
        if rnd.random() < 0.3:
            wall = gable_house(g, x, w * 0.8, t, 137.5, rnd, 0.03, kind=rnd.choice(['plain', 'stepped']))
        else:
            wall = eaves_house(g, x, w, t + 1.5, 137.5, rnd, 0.03, dormers=True, hip=rnd.random() < 0.2)
        rows.append((x, x + w, t))
        x += w
    # the house fronts mirrored as continuous light bands, one per stretch of the row
    rows.sort()
    seg = [rows[0]]
    for r in rows[1:] + [(9999, 9999, 0)]:
        if r[0] - seg[-1][1] < 1.0:
            seg.append(r)
            continue
        mean = sum(t * (b - a) for a, b, t in seg) / sum(b - a for a, b, t in seg)
        refl.insert(0, (seg[0][0], seg[-1][1], 'light', 150.0, WATER + (WATER - mean) * 0.9))
        seg = [r]
    # the Metzgerturm stands in the wall line among the gables
    metzgerturm(g)
    refl.append(('poly', subpaths(D(15))[0], 'tower', 149.5))
    refl.append(('poly', subpaths(D(17))[0], 'tower', 149.5))
    city_wall(g, rnd)
    bank(g, rnd)
    # trees on the lawn below the wall
    for cx, top, half in ((31.0, 126.5, 5.2), (69.0, 125.5, 6.0), (79.5, 127.5, 4.6), (151.5, 126.0, 5.6),
                          (170.5, 127.2, 4.6), (180.5, 128.4, 4.8), (309.0, 125.0, 6.5), (342.0, 126.0, 5.5)):
        tree(g, cx, WALL_BOT + 0.6, top, half, rnd)
        ch = WALL_BOT + 0.6 - top
        crown = [(cx + half * rnd.uniform(0.75, 1.0) * math.cos(2 * math.pi * i / 14),
                  top + ch * 0.42 + ch * rnd.uniform(0.3, 0.45) * math.sin(2 * math.pi * i / 14)) for i in range(14)]
        refl.append(('poly', crown, 'green', 147.0))
    lamps(g)
    river(g, rnd, refl)
    foreground_tree(g, rnd)
    out.append('</svg>')
    open(OUT, 'w').write('\n'.join(out))


build()
print('ok', OUT)
