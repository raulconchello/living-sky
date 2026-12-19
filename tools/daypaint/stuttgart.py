#!/usr/bin/env python3
"""Stuttgart's painted day skyline (assets/skylines/stuttgart_day.svg), drawn from photos of the real place.

The view (stuttgart.json): from the Birkenkopf on the west rim of the Kessel, looking east over the basin. Keeps the
measured landmarks of the old grey day file (Fernsehturm, Fernmeldeturm Frauenkopf, Hauptbahnhof tower with the star,
Neues Schloss, Jubilaeumssaeule, Stiftskirche, Rathaus, Tagblatt-Turm, the Kriegsberg) and their outlines, and paints
them in their real materials; rebuilds everything else. The outlines are read from stuttgart_night.svg, which shares
them (plus four window rows kept below in DAY_ONLY), so this still runs once the painted file replaces the grey one:
  * the far ridges (Schurwald, Filder edge) in blue haze;
  * the wooded rim (Bopser, Frauenkopf): deciduous woods, crowns in hazy greens;
  * the Halbhoehenlage: houses with red-brown tile roofs and light plaster walls climbing the slopes among gardens
    and trees, thinning out into the woods;
  * the valley floor: the dense city, 4-7 storey blocks (Gruenderzeit houses under tile and mansard roofs, light
    post-war and modern blocks with flat roofs), at the city scale of the json (0.37 dp/m: a storey ~1.2 dp);
  * the Kriegsberg vineyards: terraced vine rows with dry-stone walls, villas on top;
  * the foreground: the treetops of the Birkenkopf woods (birches, oaks, beeches).

Light: the view looks east, so over most of the day the sun stands to the right (south): south-east in the morning,
south at noon, south-west behind the viewer in the afternoon. Right-hand faces are the lit ones, fronts (west faces)
take a middle light, left-hand faces and the left of every round shaft are in shade; roofs are lit on their right
slopes. Haze grows with distance: the city ~3 km, the Bopser ~5 km, the Frauenkopf ~7.5 km.

usage: tools/daypaint/stuttgart.py assets/skylines/stuttgart_night.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/stuttgart_day.svg
References: Wikimedia Commons photos listed in "credits" in assets/skylines/stuttgart.json; building heights, roof shapes and colours from
OpenStreetMap (Neues Schloss walls #FFEBCD and roof #786D4F, Tagblatt-Turm 61 m, Bahnhofsturm 56 m stone).
"""
import math
import random
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 7
svg = open(SRC).read()
NIGHT = [re.search(r'\bd="([^"]*)"', a).group(1) for a in re.findall(r'<path\b([^>]*?)/?>', svg)]
# The old grey day file had 40 paths: the 36 of the night file in the same order, plus these window rows (Neues
# Schloss, Stiftskirche nave, south tower, west tower), which the night file draws as lit windows instead.
DAY_ONLY = {
    21: 'M65.85,134.82L66.41,134.82L66.41,137.04L65.85,137.04ZM69.55,134.82L70.11,134.82L70.11,137.04L69.55,137.04Z'
        'M71.03,134.82L71.58,134.82L71.58,137.04L71.03,137.04ZM80.28,134.82L80.84,134.82L80.84,137.04L80.28,137.04Z'
        'M81.76,134.82L82.31,134.82L82.31,137.04L81.76,137.04ZM85.46,134.82L86.02,134.82L86.02,137.04L85.46,137.04Z',
    28: 'M103.18,138.02L103.18,134.88L103.48,134.39L103.77,134.88L103.77,138.02Z'
        'M105.22,138.02L105.22,134.88L105.51,134.39L105.81,134.88L105.81,138.02Z'
        'M107.25,138.02L107.25,134.88L107.55,134.39L107.84,134.88L107.84,138.02Z'
        'M109.28,138.02L109.28,134.88L109.58,134.39L109.88,134.88L109.88,138.02Z'
        'M114.09,138.02L114.09,134.88L114.39,134.39L114.69,134.88L114.69,138.02Z',
    30: 'M111.47,125.81L112.36,125.81L112.36,128.03L111.47,128.03ZM111.47,129.88L112.36,129.88L112.36,131.36L111.47,131.36Z',
    33: 'M99.04,119.7L99.63,119.7L99.63,122.85L99.04,122.85ZM100.37,119.7L100.81,119.7L100.81,122.85L100.37,122.85Z'
        'M99.7,129.51L100.52,129.51L100.52,134.32L99.7,134.32Z',
}
assert len(NIGHT) == 36, 'expected assets/skylines/stuttgart_night.svg (36 paths), got %d paths' % len(NIGHT)
PATHS = list(NIGHT)
for _i in sorted(DAY_ONLY):
    PATHS.insert(_i, DAY_ONLY[_i])


def attr(a, k):
    m = re.search(r'\b%s="([^"]*)"' % k, a)
    return m.group(1) if m else None


def D(i):
    return PATHS[i]


def subpaths(d):
    return [[(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sp)]
            for sp in re.findall(r'M[^M]*', d)]


# ------------------------------------------------------------------ colour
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


HAZE = '#b6c3d2'


def haze(c, k):
    return mix(c, HAZE, k)


# ------------------------------------------------------------------ shapes
def q(c):
    """Round a colour to steps of 4 so near-equal tones share one fill (and svgpack merges them)."""
    if not c.startswith('#'):
        return c
    return rgbhex([min(255, 4 * round(v / 4)) for v in hexrgb(c)])


PREC = [2]          # decimals: 2 for the landmarks, 1 for the procedural town, woods and vineyards (0.1 dp ~ 0.3 px)
HIDE_X = 274.0       # right of this the timeline covers the card: keep it plausible but simple


def R(x0, y0, x1, y1, fill, op=None):
    if PREC[0] == 1:                    # procedural: a compact shape, packed by compact() below
        a, b, c, d = (int(round(v * 10)) for v in (x0, y0, x1, y1))
        return 'S|%s|r|%d %d %d %d' % (q(fill), a, b, c, d) if c > a and d > b else ''
    if x1 - x0 <= 0.01 or y1 - y0 <= 0.01:
        return ''
    fill = q(fill)
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"%s/>' % (x0, y0, x1 - x0, y1 - y0, fill, o)


def P(pts, fill, op=None):
    if PREC[0] == 1:
        return 'S|%s|p|%s' % (q(fill), ' '.join('%d,%d' % (round(x * 10), round(y * 10)) for x, y in pts))
    fill = q(fill)
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join('%.2f,%.2f' % p for p in pts), fill, o)


def compact(lines):
    """Pack runs of procedural shapes the way svgpack does (a shape joins the latest path of its colour when nothing
    drawn in between overlaps it), and write them in tenths of a dp with relative coordinates inside one
    <g transform="scale(0.1)">: the town, woods and vines would otherwise weigh several hundred KB."""
    out, run = [], []

    def flush():
        if not run:
            return
        groups = []                     # [fill, parts, boxes, box]
        for fill, kind, data in run:
            if kind == 'r':
                x0, y0, x1, y1 = map(int, data.split())
                d = 'M%d,%dh%dv%dh%dz' % (x0, y0, x1 - x0, y1 - y0, x0 - x1)
                box = (x0, y0, x1, y1)
            else:
                pts = [tuple(map(int, p.split(','))) for p in data.split()]
                dd = []
                for p in pts:            # drop repeated points
                    if not dd or p != dd[-1]:
                        dd.append(p)
                pts = dd
                if len(pts) < 3:
                    continue
                area = sum(p[0] * q_[1] - q_[0] * p[1] for p, q_ in zip(pts, pts[1:] + pts[:1]))
                if area == 0:
                    continue
                if area < 0:
                    pts = pts[::-1]
                d = 'M%d,%dl%s z' % (pts[0][0], pts[0][1], ' '.join(
                    '%d,%d' % (b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])))
                d = d.replace(' z', 'z')
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                box = (min(xs), min(ys), max(xs), max(ys))
            target = None
            for g in reversed(groups):
                if g[0] == fill:
                    target = g
                    break
                if g[3][0] < box[2] and box[0] < g[3][2] and g[3][1] < box[3] and box[1] < g[3][3] and any(
                        b[0] < box[2] and box[0] < b[2] and b[1] < box[3] and box[1] < b[3] for b in g[2]):
                    break
            if target is None:
                target = [fill, [], [], box]
                groups.append(target)
            target[1].append(d)
            target[2].append(box)
            target[3] = (min(target[3][0], box[0]), min(target[3][1], box[1]), max(target[3][2], box[2]),
                         max(target[3][3], box[3]))
        out.append('<g transform="scale(0.1)">' + ''.join('<path fill="%s" d="%s"/>' % (g[0], ''.join(g[1]))
                                                        for g in groups) + '</g>')
        run.clear()
    for ln in lines:
        if ln.startswith('S|'):
            _, fill, kind, data = ln.split('|')
            run.append((fill, kind, data))
        else:
            flush()
            if ln:
                out.append(ln)
    flush()
    return out


def simplify(pts, tol=0.06):
    """Douglas-Peucker: drop outline points that lie within tol dp of the line through their neighbours."""
    if len(pts) < 3:
        return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]
    dx, dy = bx - ax, by - ay
    n = math.hypot(dx, dy) or 1e-9
    best, bi = -1, 0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        dist = abs(dy * (px - ax) - dx * (py - ay)) / n if n > 1e-6 else math.hypot(px - ax, py - ay)
        if dist > best:
            best, bi = dist, i
    if best <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[:bi + 1], tol)[:-1] + simplify(pts[bi:], tol)


def outline(pts, fill, tol=0.06):
    """A big outline (ridge, woods, slopes, treetops) as one relative path in tenths: small, and exact to 0.1 dp."""
    pts = simplify(pts, tol)
    r = [(round(x * 10), round(y * 10)) for x, y in pts]
    f = lambda v: ('%.1f' % (v / 10)).replace('.0', '') if v % 10 == 0 else '%.1f' % (v / 10)
    d = 'M%s,%sl' % (f(r[0][0]), f(r[0][1])) + ' '.join('%s,%s' % (f(b[0] - a[0]), f(b[1] - a[1]))
                                                         for a, b in zip(r, r[1:]))
    return '<path d="%sz" fill="%s"/>' % (d, fill)


def blob(cx, cy, rx, ry, rnd, n=8):
    """A tree crown: an irregular rounded polygon (mergeable by svgpack, unlike an ellipse)."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.15, 0.15)
        k = rnd.uniform(0.78, 1.1)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts


def envelope(paths):
    """top(x) over one or more outlines: the highest point (smallest y) of their edges."""
    segs = []
    for pts in paths:
        segs += [(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]

    def at(x):
        best = 999
        for (ax, ay), (bx, by) in segs:
            if min(ax, bx) - 1e-6 <= x <= max(ax, bx) + 1e-6:
                y = min(ay, by) if abs(bx - ax) < 1e-6 else ay + (by - ay) * (x - ax) / (bx - ax)
                best = min(best, y)
        return best
    return at



def PB(pts, fill):
    """A soft shape (tree crown, garden): procedural, packed by compact()."""
    return P(pts, fill)


# ------------------------------------------------------------------ what hides what: shapes that end up fully behind
# a nearer layer are not drawn at all (the file must stay small: AndroidSVG renders it on every card update)
OCC = [999.0] * 1700          # per 0.25 dp column from x = -6: the highest y of anything nearer already known
OX0 = -6.0


def occlude(x0, x1, ytop):
    for i in range(max(0, int((x0 - OX0) * 4) + 1), min(len(OCC), int((x1 - OX0) * 4))):
        OCC[i] = min(OCC[i], ytop)


def hidden(x0, x1, y0):
    """True if the box from x0 to x1 below y0 is fully behind what is already in OCC."""
    i0, i1 = max(0, int((x0 - OX0) * 4)), min(len(OCC) - 1, int((x1 - OX0) * 4) + 1)
    return max(OCC[i0:i1 + 1]) <= y0


def occlude_env(top, x0, x1, inset=0.6):
    x = x0
    while x < x1:
        occlude(x, x + 0.25, top(x + 0.125) + inset)
        x += 0.25


# ------------------------------------------------------------------ palette (from the reference photos)
WIN = '#4c535e'
ROOF_TILE = ['#a8573f', '#b2634a', '#9c513c', '#93503e', '#b76d52', '#a45f4a']
ROOF_GREY = ['#6e7176', '#7c7b78', '#66625f']
FLAT = ['#a3a29d', '#b0aea8', '#94938f']
WALL_OLD = ['#ece3cf', '#e9dcc0', '#e4d2ab', '#eadbd0', '#e2d5bf', '#f0ebe1', '#d9cdb6', '#e8d7b4', '#ddd0bd']
WALL_NEW = ['#e6e4de', '#dcdad3', '#d2d1cb', '#e6dfcf', '#ddd6c9', '#cbcbc6', '#ebe6da']


# ------------------------------------------------------------------ the far ridges and the wooded rim
def far_ridge():
    return outline(subpaths(D(0))[0], 'url(#gFarD)')


def rim_woods(rnd):
    """The Bopser / Frauenkopf rim: deciduous woods (beech, oak), seen from ~5 km: a dark hazy green with the crowns
    as a soft mottle, lighter on the side of the sun (right); hazier on the low far side of the basin (left)."""
    pts = subpaths(D(1))[0]
    top = envelope([pts])
    g = [outline(pts, 'url(#gRimD)')]
    shade, lit = [], []
    x = -5.0
    while x < 388:
        t = top(x)
        y = t + rnd.uniform(1.6, 2.4)
        while y < 134:
            r = rnd.uniform(1.6, 2.6)
            if not hidden(x - r, x + r, y - r * 0.6) and (x < HIDE_X or rnd.random() < 0.3):
                shade.append(blob(x + rnd.uniform(-0.5, 0.5), y + 0.4, r * 1.15, r * 0.66, rnd, 8))
                if rnd.random() < 0.55:
                    lit.append(blob(x + r * 0.45, y - r * 0.22, r * 0.6, r * 0.34, rnd, 6))
            y += rnd.uniform(2.6, 3.8)
        x += rnd.uniform(3.0, 4.2)
    for src, c in ((shade, '#566857'), (lit, '#6e8067')):
        for p in src:
            if min(q_[1] for q_ in p) > top(p[0][0]) + 0.5:
                kx = max(0.0, min(1.0, (170 - p[0][0]) / 120))       # the far side of the basin: hazier
                g.append(PB(p, haze(c, 0.36 * kx)))
    return '\n'.join(g)


# ------------------------------------------------------------------ the Frauenkopf telecom tower (far, hazy)
def frauenkopf():
    """Fernmeldeturm Frauenkopf, 192 m: slender concrete shaft, the big operating platform just above the trees,
    small antenna platforms above and a red and white antenna. Drawn before the rim, which hides its foot."""
    k = 0.42
    lit, mid, shade = haze('#e9e7e1', k), haze('#d3d1cb', k), haze('#a7aab0', k)
    red, white = haze('#c84a3a', k), haze('#f1efe9', k)
    g = []
    sp = subpaths(D(2))
    shaft = sp[0]   # left edge then right edge
    n = len(shaft) // 2
    left, right = shaft[:n], shaft[n:][::-1]
    # strips along the shaft: shade on the left, lit on the right
    for f0, f1, c in ((0, 0.4, shade), (0.4, 0.7, mid), (0.7, 1.0, lit)):
        a = [(l[0] + (r[0] - l[0]) * f0, l[1]) for l, r in zip(left, right)]
        b = [(l[0] + (r[0] - l[0]) * f1, l[1]) for l, r in zip(left, right)]
        g.append(P(a + b[::-1], c))
    # platforms: the big one (lit top, shaded underside), the ring above, three small ones high up
    (dx0, dy0), (dx1, _), (dx2, dy1), (dx3, _) = sp[1][:4]
    g.append(P([(dx0, dy0), (dx1, dy0), (dx2, dy1), (dx3, dy1)], mid))
    g.append(R(dx0 + 0.3, dy0, dx1 - 0.3, dy0 + 0.3, lit))
    g.append(R(dx3 + 0.2, dy1 - 0.25, dx2 - 0.2, dy1, shade))
    g.append(P(sp[2], mid))
    for p in sp[3:6]:
        g.append(P(p, mid))
    # the antenna, red and white
    ant = sp[6]
    y0, y1 = 68.08, 80.06
    g.append(P(ant, white))
    nb = 7
    for i in range(nb):
        a = y0 + (y1 - y0) * i / nb
        b = a + (y1 - y0) / nb * 0.5
        w0 = 0.22 + (0.53 - 0.22) * (a - y0) / (y1 - y0)
        w1 = 0.22 + (0.53 - 0.22) * (b - y0) / (y1 - y0)
        g.append(P([(181 - w0, a), (181 + w0, a), (181 + w1, b), (181 - w1, b)], red))
    return '\n'.join(g)


# ------------------------------------------------------------------ the Fernsehturm
def tv_tower(rnd):
    """Fernsehturm Stuttgart, 216.6 m, 1956: the first reinforced concrete TV tower. Pale grey concrete shaft with a
    slight entasis, the four-storey basket (white concrete bands and dark glass bands, the dark underside), the
    observation deck with its railing, the antenna platform and the red and white antenna."""
    k = 0.1
    C = {n: haze(c, k) for n, c in dict(
        lit='#f0efea', lit2='#e4e3de', mid='#d0cfca', shade='#adb0b4', dark='#8f949b',
        glass='#4d5866', glassL='#6c7987', under='#5f646b', underL='#80858c', rail='#c9cac8',
        red='#c8402e', redS='#9c3426', white='#f2f0ea', whiteS='#c9cbcc').items()}
    g = []
    shaft = subpaths(D(4))[0]
    # the outline: left edge up (15 pts), right edge down to the wavy foot
    left = shaft[:15]
    right = shaft[15:30]
    ys = [p[1] for p in left]

    def edge(side, y):
        pts = sorted(side, key=lambda p: p[1])
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if ay <= y <= by:
                return ax + (bx - ax) * (y - ay) / (by - ay)
        return pts[0][0] if y < pts[0][1] else pts[-1][0]
    yb = [63.23 + (104.6 - 63.23) * i / 16 for i in range(17)]
    strips = ((0, 0.16, C['dark']), (0.16, 0.38, C['shade']), (0.38, 0.6, C['mid']), (0.6, 0.86, C['lit']),
              (0.86, 1.0, C['lit2']))
    for f0, f1, c in strips:
        a = [(edge(left, y) + (edge(right, y) - edge(left, y)) * f0, y) for y in yb]
        b = [(edge(left, y) + (edge(right, y) - edge(left, y)) * f1, y) for y in yb]
        g.append(P(a + b[::-1], c))
    # a few small dark marks on the shaft (the lift-shaft windows) high up
    for y in (66.5, 72.0, 78.5):
        g.append(R(221.95, y, 222.2, y + 0.35, C['shade']))

    # the basket: barrel outline of the source (58.24 - 63.68)
    def bx(y):     # half width of the basket at y
        if y <= 58.5:
            return 2.43
        if y <= 59.39:
            return 2.30
        if y <= 62.85:
            return 2.30 - (2.30 - 1.79) * (y - 59.39) / (62.85 - 59.39)
        return 1.79 - (1.79 - 0.81) * (y - 62.85) / (63.68 - 62.85)

    def band(y0, y1, cs, cm, cl):
        """a horizontal ring of the basket from y0 to y1, shaded left -> lit right"""
        for f0, f1, c in ((0, 0.22, cs), (0.22, 0.62, cm), (0.62, 1.0, cl)):
            pts = [(222 - bx(y0) + 2 * bx(y0) * f0, y0), (222 - bx(y0) + 2 * bx(y0) * f1, y0),
                   (222 - bx(y1) + 2 * bx(y1) * f1, y1), (222 - bx(y1) + 2 * bx(y1) * f0, y1)]
            g.append(P(pts, c))
    band(62.85, 63.68, C['dark'], C['under'], C['underL'])             # the underside cone
    band(62.0, 62.85, C['under'], C['underL'], C['underL'])
    rings = [(58.5, 59.05, 'w'), (59.05, 59.5, 'g'), (59.5, 60.02, 'w'), (60.02, 60.47, 'g'), (60.47, 60.98, 'w'),
             (60.98, 61.43, 'g'), (61.43, 62.0, 'w')]
    for y0, y1, t in rings:
        if t == 'w':
            band(y0, y1, C['shade'], C['lit2'], C['lit'])
        else:
            band(y0, y1, C['glass'], C['glass'], C['glassL'])
    # the deck: parapet and railing
    g.append(R(219.57, 58.24, 224.43, 58.5, C['mid']))
    g.append(R(223.3, 58.24, 224.43, 58.5, C['lit']))
    g.append(R(219.57, 57.98, 224.43, 58.1, C['rail']))
    for xx in (219.62, 220.6, 221.6, 222.6, 223.6, 224.32):
        g.append(R(xx, 57.98, xx + 0.08, 58.24, C['rail']))
    # the antenna platform (source element 7): white structure, a deck, then the antenna foot
    top = subpaths(D(7))[0]
    g.append(P(top, C['mid']))
    g.append(R(222.25, 57.54, 222.99, 58.24, C['lit']))
    g.append(R(222.3, 54.95, 222.93, 57.28, C['lit']))
    g.append(R(221.07, 54.95, 221.4, 57.28, C['shade']))
    g.append(R(220.72, 57.28, 223.28, 57.54, C['lit2']))
    # the antenna: red and white bands, top down; lattice reads as bands, shaded on the left
    ant = subpaths(D(8))[0]
    g.append(P(ant, C['white']))
    yt, yb_ = 39.55, 54.21

    def aw(y):
        return 0.1 + (0.43 - 0.1) * (y - yt) / (yb_ - yt)
    nb = 9
    for i in range(nb):
        a = yt + (yb_ - yt) * i / nb
        b = a + (yb_ - yt) / nb * 0.5
        g.append(P([(222 - aw(a), a), (222 + aw(a), a), (222 + aw(b), b), (222 - aw(b), b)], C['red']))
        g.append(P([(222 - aw(a), a), (222 - aw(a) * 0.3, a), (222 - aw(b) * 0.3, b), (222 - aw(b), b)], C['redS']))
        c = b + (yb_ - yt) / nb * 0.5
        g.append(P([(222 - aw(b), b), (222 - aw(b) * 0.3, b), (222 - aw(c) * 0.3, c), (222 - aw(c), c)], C['whiteS']))
    g.append(R(221.9, 37.12, 222.1, 39.55, C['red']))                 # the tip
    for y in (45.0, 49.6):                                              # small antenna panels
        g.append(R(221.45, y, 222.55, y + 0.5, C['white']))
        g.append(R(221.45, y, 221.75, y + 0.5, C['whiteS']))
    # the woods close around its foot
    for i in range(9):
        cx = 219.6 + i * 0.6 + rnd.uniform(-0.2, 0.2)
        cy = 104.0 + rnd.uniform(-0.2, 0.5) + abs(cx - 222) * 0.05
        g.append(P(blob(cx, cy, rnd.uniform(0.8, 1.1), rnd.uniform(0.55, 0.75), rnd, 7),
                   '#607061' if i % 3 else '#6e8067'))
    return '\n'.join(g)


# ------------------------------------------------------------------ houses on the slopes
SLOPE_WALL = ['#ebe4d4', '#e7dcc4', '#e2d4b4', '#efeae2', '#ddd5c6', '#e6d6c8']
SLOPE_ROOF = ['#9e5642', '#94513f', '#a6604a', '#8a5040', '#9a5a47', '#6d6965', '#7a706a']


def house_small(g, x, w, base, rnd, k):
    """A villa or small apartment house on the slopes, ~4 km away (0.32 dp/m): a light plaster wall showing above the
    trees and houses in front, a tile roof (mostly hipped), lit on its right slope. No windows: at this distance they
    melt into the wall."""
    wh = round(rnd.uniform(1.0, 1.9), 1)
    rh = round(min(rnd.uniform(0.32, 0.45) * w, 1.3), 1)
    eave = round(base - wh, 1)
    peak = eave - rh
    if hidden(x - 0.2, x + w + 0.2, peak):
        return
    wall = rnd.choice(SLOPE_WALL)
    tile = rnd.choice(SLOPE_ROOF)
    g['wall'].append(R(x, eave, x + w, base, haze(wall, k)))
    if rnd.random() < 0.12:              # a flat-roofed newer house
        g['roof'].append(R(x - 0.1, eave - 0.2, x + w + 0.1, eave, haze('#9c9a94', k)))
        return
    s_ = rh * rnd.uniform(0.8, 1.1)
    g['roof'].append(P([(x - 0.2, eave), (x + s_, peak), (x + w - s_, peak), (x + w + 0.2, eave)], haze(tile, k)))
    if rnd.random() < 0.6:
        g['roofL'].append(P([(x + w - s_, peak), (x + w + 0.2, eave), (x + w - s_ * 0.2, eave)], haze(mul(tile, 1.2), k)))
    if w > 2.8 and rnd.random() < 0.5 and x < HIDE_X:     # a dark band of windows on the bigger ones
        g['win'].append(R(x + 0.4, eave + 0.35, x + w - 0.4, eave + 0.7, haze(mix(wall, WIN, 0.55), k)))


def slopes(rnd):
    """The Halbhoehenlage below the rim: dark gardens and woods with the houses strung along the contour roads, in
    clusters; sparse high up, denser towards the valley floor (the photos from the Birkenkopf)."""
    pts = subpaths(D(3))[0]
    top = envelope([pts])
    out = [outline(pts, 'url(#gSlopeD)')]
    # the tree cover: a mottle of crowns on the dark ground
    dk, lt = [], []
    x = 52.0
    while x < 390:
        y = top(x) + rnd.uniform(0.9, 1.4)
        while y < 141:
            r = rnd.uniform(1.1, 1.8)
            if not hidden(x - r, x + r, y - r * 0.7):
                dk.append(blob(x, y + 0.3, r, r * 0.7, rnd, 6))
                if rnd.random() < 0.5:
                    lt.append(blob(x + r * 0.3, y - r * 0.25, r * 0.55, r * 0.34, rnd, 5))
            y += rnd.uniform(2.4, 3.4)
        x += rnd.uniform(2.4, 3.4) * (1 if x < HIDE_X else 1.8)
    for src, c in ((dk, '#4e6247'), (lt, '#68795c')):
        for p in src:
            if min(q_[1] for q_ in p) > top(p[0][0]) + 0.3:
                out.append(PB(p, c))
    # the contour roads: each wanders along the slope; the houses stand along it in clusters, trees between
    phase = [rnd.uniform(0, 6.28) for _ in range(4)]
    for t in range(9):
        k = (0.4, 0.34, 0.28)[min(2, t // 3)]
        density = (0.18, 0.26, 0.36, 0.46, 0.54, 0.6, 0.66, 0.7, 0.74)[t]
        layer = {n: [] for n in ('wall', 'win', 'roof', 'roofL', 'tree', 'treeL')}
        x = 52.0 + rnd.uniform(0, 3)
        while x < 389:
            run = rnd.random() < density * (1 if x < HIDE_X else 0.6)
            if not run:                     # a stretch of gardens and trees
                tw = rnd.uniform(2.0, 7.0) * (1.4 - density)
                ytop = top(x + tw / 2)
                yb = ytop + 2.0 + t * 1.85 + 0.6 * math.sin(x / 9.0 + phase[0] + t) + 0.4 * math.sin(x / 4.3 + phase[1] + t)
                cx = x + tw / 2
                rr = rnd.uniform(1.0, 1.6)
                cy = max(yb - 0.6, ytop + 0.3 + rr * 0.7)
                if yb < 141.5 and not hidden(cx - rr, cx + rr, cy - rr * 0.7):
                    layer['tree'].append(PB(blob(cx, cy, rr, rr * 0.72, rnd, 6), '#4a6040'))
                    if rnd.random() < 0.6:
                        layer['treeL'].append(PB(blob(cx + rr * 0.3, cy - rr * 0.25, rr * 0.5, rr * 0.34, rnd, 5), '#677e55'))
                x += tw
                continue
            for j in range(rnd.randint(2, 6)):    # a cluster of houses along the road
                w = round(rnd.uniform(2.0, 3.6), 1)
                ytop = top(x + w / 2)
                yb = round(ytop + 2.0 + t * 1.85 + 0.6 * math.sin(x / 9.0 + phase[0] + t)
                           + 0.4 * math.sin(x / 4.3 + phase[1] + t) + rnd.uniform(-0.25, 0.25), 1)
                if yb - ytop > 1.6 and yb < 141.5:
                    house_small(layer, round(x, 1), w, yb, rnd, k)
                    if rnd.random() < 0.32:       # a garden tree in front, half hiding it
                        cx = x + rnd.uniform(0, w)
                        rr = rnd.uniform(0.7, 1.0)
                        layer['tree'].append(PB(blob(cx, yb - 0.3, rr, rr * 0.7, rnd, 6), '#4a6040'))
                x += w + rnd.uniform(0.3, 1.0)
        for n in ('wall', 'win', 'roof', 'roofL', 'tree', 'treeL'):
            out += layer[n]
    return '\n'.join(out)


# ------------------------------------------------------------------ the city on the valley floor
def city_block(g, x, w, top, base, rnd, k):
    """A building of the dense city at 0.37 dp/m (a storey ~1.2 dp), seen a little from above: Gruenderzeit houses
    under red-brown tile and mansard roofs, or post-war and modern blocks with flat roofs and window bands. Only the
    part above the row in front (base) is drawn."""
    storey = 1.2
    kind = rnd.choices(['old', 'mansard', 'post', 'modern'], [0.5, 0.15, 0.25, 0.1])[0]
    if kind in ('old', 'mansard'):
        wall = rnd.choice(WALL_OLD)
        tile = rnd.choice(ROOF_TILE + ROOF_TILE + ROOF_GREY)
        rh = round(rnd.uniform(1.4, 2.2) if kind == 'old' else 1.8, 1)
        eave = top + rh
        g['wall'].append(R(x, eave, x + w, base, haze(wall, k)))
        if kind == 'old':
            s_ = rh * rnd.uniform(0.7, 1.1)
            g['roof'].append(P([(x - 0.2, eave), (x + s_, top), (x + w - s_, top), (x + w + 0.2, eave)], haze(tile, k)))
            g['roofL'].append(P([(x + w - s_, top), (x + w + 0.2, eave), (x + w - s_ * 0.3, eave)], haze(mul(tile, 1.15), k)))
            if w > 4 and rnd.random() < 0.5:                  # dormers
                for dx in (x + w * 0.3, x + w * 0.62):
                    g['win'].append(R(dx, eave - 0.8, dx + 0.45, eave - 0.3, haze(mix(wall, WIN, 0.45), k)))
        else:   # mansard: steep lower roof with dormers, a low top
            g['roof'].append(P([(x - 0.2, eave), (x + 0.35, top + 0.6), (x + w - 0.35, top + 0.6), (x + w + 0.2, eave)],
                               haze(tile, k)))
            g['roofL'].append(R(x + 0.5, top, x + w - 0.5, top + 0.6, haze(mul(tile, 0.85), k)))
            nd = max(1, int(w / 1.8))
            for i in range(nd):
                dx = x + (i + 0.5) * w / nd - 0.25
                g['win'].append(R(dx, eave - 1.1, dx + 0.5, eave - 0.45, haze(mul(wall, 0.92), k)))
        g['shadow'].append(R(x, eave, x + w, eave + 0.28, haze('#8a8070', k)))
        nw = max(2, int(w / 1.3))
        gap = (w - nw * 0.46) / (nw + 1)
        y = eave + 0.45
        while y + 0.6 < base and x < HIDE_X:
            for i in range(nw):
                wx = x + gap + i * (0.46 + gap)
                if not hidden(wx, wx + 0.46, y):
                    g['win'].append(R(wx, y, wx + 0.46, y + 0.6, haze(WIN, k)))
            y += storey
    else:
        wall = rnd.choice(WALL_NEW)
        g['wall'].append(R(x, top, x + w, base, haze(wall, k)))
        g['roof'].append(R(x - 0.1, top - 0.25, x + w + 0.1, top + 0.05, haze(rnd.choice(FLAT), k)))
        if rnd.random() < 0.45 and w > 4:                     # a set-back top floor or plant room
            bw = rnd.uniform(1.5, min(4, w - 1.5))
            bx = x + rnd.uniform(0.5, w - bw - 0.5)
            g['wall'].append(R(bx, top - 1.0, bx + bw, top, haze(mul(wall, 0.93), k)))
            g['side'].append(R(bx + bw - 0.35, top - 1.0, bx + bw, top, haze('#f6f3ec', k)))
        y = top + 0.45
        while y + 0.5 < base and x < HIDE_X:
            if not hidden(x, x + w, y):
                if kind == 'modern':      # continuous window bands
                    g['win'].append(R(x + 0.25, y, x + w - 0.25, y + 0.5, haze(WIN, k)))
                else:                     # a regular grid of windows
                    nw = max(2, int(w / 1.15))
                    gap = (w - nw * 0.5) / (nw + 1)
                    for i in range(nw):
                        wx = x + gap + i * (0.5 + gap)
                        g['win'].append(R(wx, y, wx + 0.5, y + 0.58, haze(WIN, k)))
            y += storey
    if rnd.random() < 0.5 and x < HIDE_X:      # the lit right-hand side face
        g['side'].append(R(x + w - 0.45, top + (0 if kind in ('post', 'modern') else rh), x + w, base,
                           haze('#f6f3ec', k)))


def city(rnd):
    """The valley floor: the dense city seen a little from above, as rows of roofs one behind the other (the back
    row follows the old outline), light facades under red-brown tile roofs and the flat roofs of newer blocks, with
    street trees. Generated front to back, so hidden parts are skipped."""
    paths = subpaths(D(11))
    top = envelope(paths)
    rows = []
    for r in range(4):                   # 0 is the back row
        rows.append(r)
    out = []
    for r in (3, 2, 1, 0):
        k = (0.24, 0.21, 0.18, 0.15)[r]
        g = {n: [] for n in ('wall', 'shadow', 'side', 'roof', 'roofL', 'win', 'tree', 'treeL')}
        x = -6.0 + rnd.uniform(0, 3)
        rowtops = []
        while x < 392:
            big = rnd.random() < 0.25
            w = round(rnd.uniform(6.0, 10.5) if big else rnd.uniform(3.4, 6.2), 1)
            t = top(x + w / 2)
            if t > 150:
                t = 137.5
            tp = t + 2.3 * r - rnd.uniform(-0.4, 1.2)
            if r == 0 and big and 132 < x < 185:     # the taller blocks of the centre stand out at the back
                tp -= rnd.uniform(1.0, 3.0)
            tp = round(tp, 1)
            if tp < 141.5 and not hidden(x, x + w, tp - 2.4):
                city_block(g, round(x, 1), w, tp, round(tp + 6.0, 1), rnd, k)
            rowtops.append((x, x + w, tp))
            x += w
        x = -6.0
        while x < 392:                   # street trees between the rows
            x += rnd.uniform(4, 10)
            rr = rnd.uniform(0.9, 1.5)
            cy = top(x) + 2.3 * r + 2.4 + rnd.uniform(-0.3, 0.3)
            if cy > 141.5 or hidden(x - rr, x + rr, cy - rr * 0.75):
                continue
            g['tree'].append(PB(blob(x, cy, rr, rr * 0.72, rnd, 6), haze('#4a6536', k)))
            g['treeL'].append(PB(blob(x + rr * 0.3, cy - rr * 0.25, rr * 0.5, rr * 0.34, rnd, 5), haze('#78924c', k)))
        part = []
        for n in ('wall', 'side', 'shadow', 'win', 'roof', 'roofL', 'tree', 'treeL'):
            part += g[n]
        out.insert(0, '\n'.join(part))
        for x0, x1, tp in rowtops:
            occlude(x0, x1, tp + 0.4)
    return '\n'.join(out)


# ------------------------------------------------------------------ the Kriegsberg
def kriegsberg(rnd):
    """The Kriegsberg north of the station: terraced vineyards (vine rows running down the slope between dry-stone
    walls), villas among trees on top. The slope faces south (right), into the sun."""
    sp = subpaths(D(9))
    hill = sp[0]
    top = envelope([hill])
    k = 0.16
    g = [outline(hill, q(haze('#6f7d40', k)))]
    # trees and gardens on the top and the upper slope (behind the villas)
    for i in range(46):
        x = rnd.uniform(-5, 31)
        t = top(x)
        cy = t + rnd.uniform(1.0, 3.6) + max(0, x - 12) * 0.1
        rr = rnd.uniform(1.0, 1.7)
        g.append(P(blob(x, cy, rr, rr * 0.75, rnd, 7), haze(rnd.choice(['#4b6536', '#55703d']), k)))
    for i in range(26):
        x = rnd.uniform(-5, 31)
        t = top(x)
        cy = t + rnd.uniform(0.8, 2.8) + max(0, x - 12) * 0.1
        rr = rnd.uniform(0.5, 0.9)
        g.append(P(blob(x + 0.3, cy - 0.2, rr, rr * 0.65, rnd, 6), haze('#7a944f', k)))
    # villas on top (the three small gabled houses of the outline), in their gardens
    for p in sp[1:]:
        xs = [q_[0] for q_ in p]
        ys = [q_[1] for q_ in p]
        x0, x1, ytop = min(xs), max(xs), min(ys)
        eave = p[1][1]
        mx = (x0 + x1) / 2
        wall = rnd.choice(['#ece3cf', '#efe7d6', '#e6d7b8'])
        g.append(R(x0, eave, x1, eave + 2.0, haze(wall, k)))
        g.append(R(x1 - 0.45, eave, x1, eave + 2.0, haze('#f6f2ea', k)))
        g.append(P([(x0 - 0.2, eave), (mx, ytop), (mx, eave)], haze('#94503c', k)))
        g.append(P([(mx, ytop), (x1 + 0.2, eave), (mx, eave)], haze('#b26a4e', k)))
        for wx in (x0 + 0.45, x1 - 0.95):
            g.append(R(wx, eave + 0.5, wx + 0.42, eave + 1.05, haze(WIN, k)))
        for cx in (x0 - 0.3, mx + rnd.uniform(-0.5, 0.5), x1 + 0.3):
            rr = rnd.uniform(0.8, 1.1)
            g.append(P(blob(cx, eave + 2.0, rr, rr * 0.7, rnd, 6), haze('#4b6536', k)))
    # the vineyard terraces: the source's terrace lines are the dry-stone walls; on each terrace the vine rows run
    # down the slope as fine dark green strokes over the grassy ground
    lines = subpaths(D(10))
    edges = []
    for ln in lines:
        n = len(ln) // 2
        upper = ln[:n]
        edges.append((envelope([upper + [(upper[-1][0], 200), (upper[0][0], 200)]]), upper[0][0], upper[-1][0]))
    rows = []
    for j in range(len(edges)):
        f_up = (lambda x, t=top: t(x) + 1.6) if j == 0 else edges[j - 1][0]
        f_lo, xa, xb = edges[j]
        if j > 0:
            xb = min(xb, edges[j - 1][2])
        x = xa + 0.2
        while x < xb - 0.2:
            y0 = f_up(x) + (0.5 if j > 0 else 0.2)
            y1 = f_lo(x) - 0.05
            if y1 - y0 > 0.3:
                rows.append((x, y0, y1))
            x += 0.6
    for x, y0, y1 in rows:
        g.append(R(x, y0, x + 0.3, y1, haze('#4c5e2c', k)))
    # below and west of the vineyard: the gardens and trees of the lower slope (Stuttgart-Nord), a few houses
    low = {}
    for x, y0, y1 in rows:
        low[int(x)] = max(low.get(int(x), 0), y1)
    lowg = {'h': [], 'd': [], 'l': []}
    x = -5.0
    while x < 60:
        y = max(top(x) + 3.4, low.get(int(x), 0) + 1.0)
        while y < 139:
            rr = rnd.uniform(1.0, 1.6)
            if not hidden(x - rr, x + rr, y - rr * 0.7):
                if rnd.random() < 0.22:
                    w = rnd.uniform(2.2, 3.2)
                    lowg['h'].append(R(x - w / 2, y - 1.1, x + w / 2, y + 1.0, haze(rnd.choice(SLOPE_WALL), 0.18)))
                    lowg['h'].append(P([(x - w / 2 - 0.2, y - 1.1), (x - w / 2 + 0.8, y - 2.0), (x + w / 2 - 0.8, y - 2.0),
                                        (x + w / 2 + 0.2, y - 1.1)], haze(rnd.choice(SLOPE_ROOF[:5]), 0.18)))
                else:
                    lowg['d'].append(P(blob(x, y, rr, rr * 0.72, rnd, 7), haze('#4b6536', k)))
                    if rnd.random() < 0.5:
                        lowg['l'].append(P(blob(x + rr * 0.3, y - rr * 0.25, rr * 0.5, rr * 0.34, rnd, 6), haze('#6f8a4a', k)))
            y += rnd.uniform(1.8, 2.6)
        x += rnd.uniform(1.8, 2.6)
    g += lowg['h'] + lowg['d'] + lowg['l']
    for ln in lines:
        n = len(ln) // 2
        upper, lower = ln[:n], ln[n:][::-1]
        g.append(P(upper + lower[::-1], haze('#b8ad88', k)))
        g.append(P([(x, y + 0.14) for x, y in lower] + [(x, y - 0.02) for x, y in lower][::-1], haze('#585a39', k)))
    return '\n'.join(g)


# ------------------------------------------------------------------ the city landmarks
def landmarks(rnd):
    k = 0.12
    ST = {n: haze(c, k) for n, c in dict(
        # Bahnhofsturm: rough shell limestone (Muschelkalk), warm grey-beige
        lime='#c9bc9f', limeL='#ddd2b8', limeS='#a59a82', limeD='#8f8571',
        # Stiftskirche: yellow-grey sandstone, red tile roofs, slate spire
        sand='#d2bf97', sandL='#e3d3ad', sandS='#a99777', tileR='#a2543d', tileL='#bb6a4f', slate='#4f535b',
        slateL='#6b7079',
        # Neues Schloss: buff sandstone walls, dark grey-brown mansard roofs
        pal='#e3d4b0', palL='#efe4c8', palS='#bfae8b', proof='#66645e', proofL='#7f7d76',
        # Rathaus: pale limestone grid; Tagblatt-Turm: exposed concrete
        rath='#dcd8cc', rathL='#ebe8df', rathS='#b6b3aa', conc='#bcb7ab', concL='#d2cdc1', concS='#9b978d',
        win=WIN, winL='#6a7380', clock='#c0502f', gold='#c9a54a', silver='#e2e4e7', silverS='#9ea4ac',
        gran='#b5b1a8', granS='#8e8b84', granL='#d0cdc5', bronze='#6c6a55').items()}
    g = []
    # --- Hauptbahnhof (12, 13 low buildings; 14 tower; 15 slits; 16 top; 17, 18 the star)
    for p in subpaths(D(12))[:1] + subpaths(D(13)):
        g.append(P(p, ST['lime']))
    g.append(P(subpaths(D(12))[1], haze('#77736b', k)))
    for p in subpaths(D(13)):
        xs = [q[0] for q in p]
        ys = [q[1] for q in p]
        x0, x1, y0 = min(xs), max(xs), min(ys)
        g.append(R(x1 - 0.5, y0, x1, 139.7, ST['limeL']))
        g.append(R(x0, y0, x1, y0 + 0.35, ST['limeL']))
        yy = y0 + 1.2
        while yy < 139:                                   # the long rows of the Bonatz windows
            xx = x0 + 0.5
            while xx < x1 - 0.8:
                g.append(R(xx, yy, xx + 0.35, yy + 0.9, ST['limeD']))
                xx += 0.9
            yy += 2.0
    g.append(R(24.42, 134.7, 37, 135.0, ST['limeL']))
    for xx in range(0, 12):
        g.append(R(25.0 + xx * 1.0, 136.0, 25.35 + xx * 1.0, 138.8, ST['limeD']))
    tower = subpaths(D(14))[0]
    g.append(P(tower, ST['lime']))
    g.append(R(41.9, 119.87, 43.29, 139.7, ST['limeL']))        # the south face in the sun
    g.append(R(37.0, 119.87, 37.45, 139.7, ST['limeS']))
    g.append(R(36.81, 118.98, 43.48, 119.87, ST['limeL']))       # cornice
    g.append(R(36.81, 119.6, 43.48, 119.87, ST['limeS']))
    for p in subpaths(D(15)):                                    # the tall windows of the top storey
        g.append(P(p, ST['win']))
    for i in range(6):                                           # small windows of the stair storeys
        yy = 128.9 + i * 1.65
        for xx in (38.3, 39.75, 41.2):
            g.append(R(xx, yy, xx + 0.55, yy + 0.7, ST['limeD']))
    g.append(P([(40.15 + 1.15 * math.cos(a * math.pi / 8), 126.45 + 1.15 * math.sin(a * math.pi / 8))
                for a in range(16)], ST['limeD']))                # the clock: dark ring, red face, gold hands
    g.append(P([(40.15 + 0.92 * math.cos(a * math.pi / 8), 126.45 + 0.92 * math.sin(a * math.pi / 8))
                for a in range(16)], ST['clock']))
    g.append(R(40.07, 125.75, 40.23, 126.48, ST['gold']))
    g.append(R(40.15, 126.38, 40.7, 126.53, ST['gold']))
    for p in subpaths(D(16)):
        g.append(P(p, ST['limeS']))
    # the Mercedes star: silver ring and star, lit from the right
    ring = subpaths(D(17))
    g.append('<path d="M%sZM%sZ" fill="%s" fill-rule="evenodd"/>' % (
        'L'.join('%.2f,%.2f' % p for p in ring[0]), 'L'.join('%.2f,%.2f' % p for p in ring[1]), ST['silverS']))
    arc = lambda r, a0, a1: [(40.15 + r * math.cos(math.radians(a)), 116.02 + r * math.sin(math.radians(a)))
                             for a in range(a0, a1 + 1, 15)]
    g.append(P(arc(1.52, -80, 80) + arc(1.1, -80, 80)[::-1], ST['silver']))
    star = subpaths(D(18))
    g.append(P(star[0], ST['silver']))
    g.append(P(star[1], ST['silverS']))
    g.append(P(star[2], ST['silver']))
    # --- Neues Schloss (19 walls, 20 roofs, 21 windows)
    for p in subpaths(D(19)):
        g.append(P(p, ST['pal']))
    for x0, x1 in ((63.63, 68.07), (73.25, 78.43), (83.61, 88.05)):     # the risalits, lit on the right
        g.append(R(x1 - 0.55, 132.41, x1, 140, ST['palL']))
        g.append(R(x0, 132.41, x0 + 0.35, 140, ST['palS']))
    g.append(R(64, 132.97, 87.68, 133.3, ST['palS']))                  # cornice shadow
    g.append(R(64, 136.3, 87.68, 136.55, ST['palL']))
    for p in subpaths(D(20)):
        g.append(P(p, ST['proof']))
    for p in subpaths(D(20))[:4]:
        tr, br = p[2], p[3]
        g.append(P([(tr[0] - 0.9, tr[1]), tr, br, (tr[0] - 0.9, br[1])], ST['proofL']))
    xx = 64.4
    while xx < 87.4:                                             # dormers and the two rows of tall windows
        g.append(R(xx, 131.3, xx + 0.45, 131.95, ST['palL']))
        g.append(R(xx, 133.9, xx + 0.42, 135.4, ST['win']))
        g.append(R(xx, 137.0, xx + 0.42, 138.7, ST['win']))
        xx += 1.12
    for x0, x1 in ((63.63, 68.07), (83.61, 88.05)):              # statues on the attic
        for sx in (x0 + 0.5, x1 - 0.8):
            g.append(R(sx, 128.95, sx + 0.3, 129.46, ST['proof']))
    # --- Jubilaeumssaeule: granite column, Concordia on top
    for p in subpaths(D(22)):
        g.append(P(p, ST['gran']))
    g.append(R(92.51, 131.69, 92.72, 138.5, ST['granS']))
    g.append(R(92.95, 131.69, 93.21, 138.5, ST['granL']))
    g.append(P(subpaths(D(22))[4], ST['bronze']))
    # --- Stiftskirche (26 nave, 27 roofs, 28 windows, 29 south tower, 30 its windows, 31 west tower, 32-34)
    for p in subpaths(D(26)):
        g.append(P(p, ST['sand']))
    g.append(R(101.7, 133.21, 112.8, 133.55, ST['sandS']))
    roofs = subpaths(D(27))
    g.append(P(roofs[0], ST['tileR']))
    g.append(P([(111.69, 125.62), (113.17, 133.21), (110.5, 133.21), (109.6, 125.62)], ST['tileL']))
    g.append(P(roofs[1], ST['tileL']))
    for i in range(5):                                            # tile courses
        y = 126.9 + i * 1.3
        g.append(R(101.7, y, 111.55 + (y - 125.62) * 0.195, y + 0.18, haze('#8f4934', k)))
    for p in subpaths(D(28)):
        g.append(P(p, haze('#5a5f68', k)))
    for x in (103.6, 105.6, 107.7, 109.7, 114.5):                 # buttresses between the windows, lit right
        g.append(R(x + 0.25, 134.0, x + 0.6, 139.5, ST['sandL']))
    south = subpaths(D(29))[0]
    g.append(P(south, ST['sand']))
    g.append(R(112.6, 124.52, 113.61, 139.5, ST['sandL']))
    g.append(P([(109.99, 123.96), (111.84, 119.59), (111.84, 118.85), (111.99, 118.85), (111.99, 119.59),
                (113.84, 123.96), (113.84, 124.52), (109.99, 124.52)], ST['slate']))      # the slate spire
    g.append(P([(111.92, 119.59), (113.84, 123.96), (113.84, 124.52), (112.6, 124.52)], ST['slateL']))
    g.append(R(109.99, 124.3, 113.84, 124.52, ST['sandS']))
    for p in subpaths(D(30)):
        g.append(P(p, haze('#4a4f58', k)))
    west = subpaths(D(31))[0]
    g.append(P(west, ST['sand']))
    g.append(P(subpaths(D(32))[0], ST['sandL']))                  # the octagon's sunlit face
    g.append(R(98.0, 126.36, 98.45, 139.5, ST['sandS']))
    g.append(R(98.3, 118.67, 98.7, 125.66, ST['sandS']))
    g.append(R(101.72, 126.36, 102.22, 139.5, ST['sandL']))
    g.append(R(97.74, 125.66, 102.48, 126.36, ST['sandL']))       # gallery between the square and the octagon
    g.append(R(97.74, 126.2, 102.48, 126.36, ST['sandS']))
    g.append(R(98.07, 117.89, 102.14, 118.2, ST['sandL']))        # the crown balustrade
    for p in subpaths(D(33)):
        g.append(P(p, haze('#4a4f58', k)))
    g.append(P(subpaths(D(34))[0], ST['gold']))                   # the clock
    # --- Rathaus (23 hall, 24 tower, 25 clock)
    for p in subpaths(D(23)):
        g.append(P(p, ST['rath']))
    g.append(R(131.9, 132.23, 132.6, 140, ST['rathL']))
    yy = 132.8
    while yy < 139.6:                                               # the stone window grid
        xx = 115.3
        while xx < 132.0:
            if not (121.0 < xx < 125.4):
                g.append(R(xx, yy, xx + 0.5, yy + 0.62, haze('#5d6670', k)))
            xx += 0.88
        yy += 1.15
    tw = subpaths(D(24))[0]
    g.append(P(tw, ST['rath']))
    g.append(R(124.35, 120.58, 125.13, 140, ST['rathL']))
    g.append(R(121.5, 120.58, 121.85, 140, ST['rathS']))
    g.append(R(121.65, 118.72, 124.98, 120.02, ST['rathS']))       # the roof of the tower
    g.append(R(122.0, 120.9, 124.5, 122.1, haze('#2f3238', k)))     # the carillon gallery
    g.append(P(subpaths(D(25))[0], ST['clock']))
    yy = 124.6
    while yy < 139:
        for xx in (122.0, 123.55):
            g.append(R(xx, yy, xx + 0.6, yy + 0.75, haze('#5d6670', k)))
        yy += 1.5
    # --- Tagblatt-Turm (35 neighbours, 36 tower, 37 its side, 38 window bands)
    for p in subpaths(D(35)):
        g.append(P(p, ST['conc']))
        xs = [q[0] for q in p]
        ys = [q[1] for q in p]
        yy = min(ys) + 0.7
        while yy < 139.2:
            g.append(R(min(xs) + 0.3, yy, max(xs) - 0.3, yy + 0.5, haze('#5d6670', k)))
            yy += 1.2
    tg = subpaths(D(36))[0]
    g.append(P(tg, ST['conc']))
    for p in subpaths(D(37)):
        g.append(P(p, ST['concL']))                                  # the south face, in the sun
    g.append(R(136.5, 121.56, 136.85, 139.5, ST['concS']))
    for p in subpaths(D(38)):
        g.append(P(p, haze('#4f5762', k)))
    yy = 132.1
    while yy < 139:
        g.append(R(136.83, yy, 140.57, yy + 0.37, haze('#4f5762', k)))
        g.append(R(140.85, yy, 141.95, yy + 0.37, haze('#66707b', k)))
        yy += 1.48
    for y in (122.11, 123.59, 125.07, 126.55, 128.03, 129.51, 130.99):
        g.append(R(140.85, y, 141.95, y + 0.37, haze('#66707b', k)))
    return '\n'.join(g)


# ------------------------------------------------------------------ the foreground: Birkenkopf treetops
def foreground(rnd):
    """The treetops of the Birkenkopf woods right below the viewpoint (oaks, beeches, birches): a dark canopy, its
    crowns lit on the right, a few airy lighter birch crowns."""
    pts = subpaths(D(39))[0]
    top = envelope([pts])
    g = [outline(pts, 'url(#gFore)')]
    L = {n: [] for n in ('dark', 'shade', 'mid', 'lit', 'birch')}
    x = -6.0
    while x < 390:
        t = top(x)
        r = rnd.uniform(2.2, 3.6)
        cy = t + r * 0.6
        if rnd.random() < 0.06:          # a birch: lighter, airy, a little above the rest
            L['birch'].append(blob(x, t + 0.9, r * 0.6, r * 0.75, rnd, 8))
        L['mid'].append(blob(x + r * 0.15, cy - r * 0.1, r * 0.85, r * 0.55, rnd, 7))
        if rnd.random() < 0.75:
            L['lit'].append(blob(x + r * 0.45, cy - r * 0.28, r * 0.42, r * 0.28, rnd, 6))
        for j in range(1 if x < HIDE_X else 0):   # crowns further down, darker
            yy = cy + 3.2 + j * 4.2 + rnd.uniform(-0.8, 0.8)
            xx = x + rnd.uniform(-1.5, 1.5)
            rr = rnd.uniform(2.0, 3.2)
            L['dark' if j else 'shade'].append(blob(xx, yy, rr, rr * 0.6, rnd, 7))
        x += rnd.uniform(3.0, 4.6) * (1 if x < HIDE_X else 1.6)
    cols = dict(dark='#2a3a25', shade='#33462b', mid='#43593a', lit='#5c7444', birch='#687f4a')
    for n in ('birch', 'shade', 'dark', 'mid', 'lit'):
        for p in L[n]:
            p = [(q_[0], max(q_[1], 138.2)) for q_ in p]
            g.append(PB(p, cols[n]))
    return '\n'.join(g)


DEFS = '''
<linearGradient id="gFarD" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9eabb6"/><stop offset="1" stop-color="#a9b3bd"/></linearGradient>
<linearGradient id="gRimD" gradientUnits="userSpaceOnUse" x1="50" y1="0" x2="170" y2="0"><stop offset="0" stop-color="#808e88"/><stop offset="1" stop-color="#607061"/></linearGradient>
<linearGradient id="gSlopeD" gradientUnits="userSpaceOnUse" x1="0" y1="116" x2="0" y2="140"><stop offset="0" stop-color="#5a6c55"/><stop offset="1" stop-color="#627459"/></linearGradient>
<linearGradient id="gFore" gradientUnits="userSpaceOnUse" x1="0" y1="138" x2="0" y2="165"><stop offset="0" stop-color="#2f4128"/><stop offset="1" stop-color="#222e1c"/></linearGradient>
'''


def landmark_occluders():
    """The landmarks' solid walls (drawn later, in front of the city and the slopes)."""
    boxes = [(12, 0), (13, 0), (13, 1), (14, 0), (19, 0), (23, 0), (26, 0), (35, 0), (35, 1)]
    for i, j in boxes:
        p = subpaths(D(i))[j]
        xs = [q_[0] for q_ in p]
        occlude(min(xs), max(xs), min(q_[1] for q_ in p))
    for x0, x1, y in ((121.5, 125.13, 120.58), (110.21, 113.61, 124.52), (98.0, 102.22, 126.36), (136.5, 142.05, 121.56),
                      (63.63, 88.05, 132.41)):
        occlude(x0, x1, y)


def build():
    rnd = random.Random(SEED)
    PREC[0] = 1
    occlude_env(envelope(subpaths(D(39))[:1]), -6, 392, 0.8)       # the foreground treetops
    landmark_occluders()
    town = city(rnd)
    occlude_env(envelope(subpaths(D(9))[:1]), -6, 60, 0.4)          # the Kriegsberg
    slope = slopes(rnd)
    occlude_env(envelope(subpaths(D(3))[:1]), 52, 389, 0.8)         # the slopes in front of the rim
    rim = rim_woods(rnd)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % DEFS]
    kb = kriegsberg(rnd)
    fore = foreground(rnd)
    PREC[0] = 2
    out += [far_ridge(), frauenkopf(), rim, slope, tv_tower(rnd), kb, town, landmarks(rnd), fore, '</svg>']
    lines = '\n'.join(s for s in out if s).split('\n')
    open(OUT, 'w').write('\n'.join(compact(lines)))


build()
print('ok', OUT)
