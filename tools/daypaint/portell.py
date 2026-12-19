#!/usr/bin/env python3
"""Portell (Sant Ramon, Segarra): the painted day skyline (assets/skylines/portell_day.svg), from photos of the place.

From the top of Portell looking south-west (bearing 215) over the village roofs and the Segarra plateau to the
Santuari / Convent de Sant Ramon, 2.2 km away. Keeps the measured convent geometry of the old day SVG (the ranges
around the cloister, the church facade with its espadanya, the cimbori with its octagonal drum and open lantern, the
west wing) and paints it in its real materials; rebuilds everything else:
  * the convent: grey-buff Segarra limestone, dressed-sandstone quoins and window frames (oculi under the eaves,
    balcony windows with iron railings alternating with small windows), weathered terracotta roofs, the lantern's
    glazed tile cap, pale stone balls on the roof corners, iron crosses, bronze bells
  * the far uplands of the Conca de Barbera (26-37 km) in blue haze with their white wind turbines
  * the Segarra plateau: long, gently rolling strips of cereal fields (green young barley, ploughed pale earth,
    golden stubble) seen at a grazing angle, scrubby margins with hedges and holm oaks, an almond orchard, a masia
  * the trees at the convent's foot, the cypress, a few houses of Sant Ramon and a pale farm shed beside the
    convent (the newer buildings that really stand in front of its north range are left out, as in the old
    drawing, so that the landmark stays whole)
  * the foreground: the roofs of Portell below the viewpoint, grey-buff rubble-stone houses under very weathered
    Arabic tiles with lichen, small shuttered windows, chimneys, stacked down the hill as in the village photos
Real proportions: the convent and Sant Ramon at 1 m = 1.35 dp (a storey ~5.4 dp, a window ~1.2 x 2.8 dp), the
nearer Portell houses at about 2.2 dp per m (a storey ~6.4 dp, a window ~1.6 x 2.2 dp).

Light: the sun comes from the LEFT. Looking south-west, the sun stands to the left of the view from sunrise until
early afternoon (azimuth 90-200 deg against the 215 deg view), so the faces turned to the left (the convent's east
faces, the east faces of the drum and lantern, the left-hand walls of the houses) are lit; the faces turned towards
us (north and north-east faces: the long north range, the church's north facade with its espadanya, the house
fronts) are in soft shade, as they are for most of the day (the north facade only sees the sun on summer evenings).

usage: git show d069112:assets/skylines/portell_day.svg > /var/tmp/portell_grey.svg   (the grey day SVG it was painted from)
       tools/daypaint/portell.py /var/tmp/portell_grey.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/portell_day.svg
References: "credits" in assets/skylines/portell.json (Wikimedia Commons) and OpenStreetMap (convent footprint, Sant Ramon buildings).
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


def D(i):
    return attr(ELS[i][1], 'd')


def FILL(i):
    return attr(ELS[i][1], 'fill')


def OPAC(i):
    return attr(ELS[i][1], 'opacity')


def parse(d, steps=8):
    """Subpaths of an absolute M/L/C/Z path as point lists (cubics flattened)."""
    out, cur, pos = [], None, (0.0, 0.0)
    for cmd, args in re.findall(r'([MLCZ])([^MLCZ]*)', d):
        v = [float(x) for x in re.findall(r'-?\d*\.?\d+(?:e-?\d+)?', args)]
        if cmd == 'M':
            cur = [(v[0], v[1])]
            out.append(cur)
            pos = cur[0]
            for j in range(2, len(v), 2):
                cur.append((v[j], v[j + 1]))
                pos = cur[-1]
        elif cmd == 'L':
            for j in range(0, len(v), 2):
                cur.append((v[j], v[j + 1]))
                pos = cur[-1]
        elif cmd == 'C':
            for j in range(0, len(v), 6):
                p0, p1, p2, p3 = pos, (v[j], v[j + 1]), (v[j + 2], v[j + 3]), (v[j + 4], v[j + 5])
                for s in range(1, steps + 1):
                    t = s / steps
                    a, b, c, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
                    cur.append((a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1]))
                pos = p3
    return out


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
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join('%.2f,%.2f' % p for p in pts), fill, o)


def E(cx, cy, rx, ry, fill, op=None):
    """An ellipse as a small polygon, so that svgpack can merge it with the other shapes of its colour."""
    n = 8 if max(rx, ry) < 0.7 else (12 if max(rx, ry) < 2.2 else 16)
    return P([(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)], fill, op)


def PD(d, fill, op=None):
    o = ' opacity="%s"' % op if op else ''
    return '<path d="%s" fill="%s"%s/>' % (d, fill, o)


def top_of(d):
    """top(x): the highest point (smallest y) of a region's outline at x."""
    segs = []
    for sp in parse(d):
        segs += list(zip(sp, sp[1:] + sp[:1]))

    def at(x):
        best = 999.0
        for (ax, ay), (bx, by) in segs:
            if min(ax, bx) - 1e-6 <= x <= max(ax, bx) + 1e-6:
                y = min(ay, by) if abs(bx - ax) < 1e-6 else ay + (by - ay) * (x - ax) / (bx - ax)
                best = min(best, y)
        return best
    return at


def inside(pt, poly):
    x, y = pt
    c = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            c = not c
    return c


# ------------------------------------------------------------------ palette (from the reference photos)
HAZE = '#b9c6d2'


def haze(c, k):
    return mix(c, HAZE, round(k * 25) / 25)


K_CONV = 0.08                     # 2.2 km of clear Segarra air
# Segarra limestone of the convent: lit (east faces), half-lit, shade (north faces), deep shade (north-west faces)
STONE = {'E': '#cabb9e', 'NE': '#b6a98f', 'N': '#a19684', 'NW': '#8f8675'}
CORN = {'E': '#d9ceb4', 'NE': '#c4b99f', 'N': '#b2a893', 'NW': '#a09784'}          # cornices, pilasters
LANT = {'E': '#d6cdba', 'NE': '#c3baa7', 'N': '#afa694', 'NW': '#9c9483'}          # the lantern's paler stone
ROOF = {'E': '#ab7257', 'NE': '#9e6850', 'N': '#90604a', 'NW': '#7d533f'}          # weathered Arabic tile
GLAZE = {'E': '#a45a42', 'NE': '#904e39', 'N': '#7f4434', 'NW': '#6d3b2e'}         # the lantern's glazed tiles
FRAME = {'E': '#ae9470', 'N': '#8a785e'}                                            # dressed sandstone
SHUTTER = {'E': ['#6f4e3a', '#5e4636', '#7a5840', '#3d3733'], 'N': ['#503d31', '#45372e', '#5a4535', '#2f2b29']}
IRON = '#2e2b2a'
BALL = '#cdbf9f'
BRONZE = '#6b5a3c'

# old grey -> lighting of that face (the old drawing already had the light from the left)
WALLKEY = {'#545763': 'E', '#535662': 'E', 'url(#gWS)': 'E', '#4d505c': 'NE', '#464955': 'N', '#434652': 'N',
           'url(#gWF)': 'N', '#40434f': 'NW', '#444753': 'N'}
ROOFKEY = {'#666974': 'E', '#646772': 'E', '#636672': 'E', '#636671': 'E', '#626570': 'NE', '#626571': 'NE',
           '#5f626e': 'N', '#5e616d': 'N', '#5d606c': 'N', '#5f626d': 'N', '#5c5f6b': 'NW', '#5b5e6a': 'NW'}


def C(c):
    return haze(c, K_CONV)


# ------------------------------------------------------------------ trees
OAK = {'sh': '#3d4a2c', 'mid': '#4f5c36', 'lit': '#687444', 'hi': '#7f8a54'}      # holm oak, dark glossy olive


def blob(cx, cy, rx, ry, rnd, n=None):
    """An irregular rounded outline (a leaf mass)."""
    n = n or (7 if max(rx, ry) < 0.9 else (10 if max(rx, ry) < 2.0 else 13))
    a0, p1, p2 = rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28)
    out = []
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        f = 0.96 + 0.08 * math.sin(2 * a + p1) + 0.06 * math.sin(3 * a + p2) + rnd.uniform(-0.04, 0.04)
        out.append((cx + rx * f * math.cos(a), cy + ry * f * math.sin(a)))
    return out


def crown(cx, cy, rx, ry, k, rnd, pal=OAK):
    """One rounded crown lit from the upper left: a shade mass, a lit mass, a small highlight on big ones."""
    g = [P(blob(cx, cy, rx, ry, rnd), haze(pal['sh'], k))]
    g.append(P(blob(cx - rx * 0.22, cy - ry * 0.25, rx * 0.62, ry * 0.55, rnd), haze(pal['mid'] if rx < 1.2 else pal['lit'], k)))
    if rx > 1.8:
        g.append(P(blob(cx - rx * 0.4, cy - ry * 0.45, rx * 0.3, ry * 0.25, rnd), haze(pal['hi'], k)))
    return g


def tree_blob(poly, k, rnd, dens=1.0, pal=OAK):
    """A hand-drawn tree outline as a crown: shade body, lit masses on its upper left."""
    g = [P(poly, haze(pal['sh'], k))]
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    h = max(0.8, y1 - y0)
    n = int(max(2, (x1 - x0) / max(1.6, h * 0.7) * dens))
    for j in range(n):
        for _t in range(12):
            cx = rnd.uniform(x0, x1)
            cy = rnd.uniform(y0 + h * 0.15, y0 + h * 0.55)
            if inside((cx, cy), poly):
                break
        else:
            continue
        r = min(h * 0.32, 2.2) * rnd.uniform(0.7, 1.1)
        g.append(P(blob(cx - r * 0.2, cy, r * 1.15, r * 0.8, rnd), haze(pal['lit'] if j % 3 else pal['mid'], k)))
        if r > 1.4 and rnd.random() < 0.5:
            g.append(P(blob(cx - r * 0.45, cy - r * 0.3, r * 0.4, r * 0.3, rnd), haze(pal['hi'], k)))
    return g


def oak(cx, base, w, h, k, rnd, pal=OAK, trunk=True):
    """A free-standing holm oak (or a clump of two or three): short trunk, rounded lumpy crowns."""
    g = []
    if cx < -12 or cx > 392:
        return g
    if trunk and h > 2.5:
        g.append(R(cx - w * 0.05, base - h * 0.35, cx + w * 0.05, base, haze('#4a4034', k)))
    parts = [(0, 0, 1.0)] if w < 3 or rnd.random() < 0.5 else [(-0.22, 0.05, 0.75), (0.2, 0.0, 0.8), (0, -0.1, 0.7)]
    for ox, oy, f in parts:
        g += crown(cx + ox * w, base - h * 0.58 + oy * h, w * 0.5 * f, h * 0.42 * f, k, rnd, pal)
    return g


# ------------------------------------------------------------------ the Segarra fields
FIELD = {
    'green': ['#829653', '#7a8e4f', '#8c9d5b', '#86975a'],     # young barley / wheat (autumn to spring)
    'plough': ['#ad9474', '#a28a6a', '#b59d7d', '#9a8264'],    # pale calcareous ploughed earth
    'stubble': ['#c4b087', '#bca77c', '#c9b68f'],              # golden stubble and dry grass
    'fallow': ['#a29d78', '#989673'],                          # fallow with grass and thyme
}
KINDS = ['green'] * 8 + ['plough'] * 8 + ['stubble'] * 3 + ['fallow'] * 2
MARGIN = '#6f6d4c'          # scrubby field margin (marge)
BUSH = '#4c5433'
ALMOND = {'sh': '#646a4a', 'mid': '#7c8460', 'lit': '#959b74', 'hi': '#a9ad86'}   # grey-green almond trees
STEP = 7.0                  # sampling of the strip edges along x


def field_strips(top, x0, x1, y_end, rows, k0, k1, rnd, fan=0.0, vx=185.0, texture=True, trees=0.0, tree_dp=1.0,
                 tree_x=((-10, 392),), roll=0.0, bushes=False, orchard=None):
    """Horizontal strips of fields from top(x) down to y_end, rolling gently (roll): row heights grow downwards
    (perspective), each row is split into a few wide fields (at this telephoto scale one field spans 60-250 dp), with
    scrubby margins between the rows, holm oaks on some margins and furrow / drill lines seen at a grazing angle."""
    g = []
    sample = [x0 + i * STEP for i in range(int((x1 - x0) / STEP) + 2)]
    ts = [top(x) for x in sample]
    ph1, ph2 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    wave = [0.7 * math.sin(x / 34.0 + ph1) + 0.3 * math.sin(x / 15.0 + ph2) for x in sample]

    def yrow(u, i):     # the rolling offset vanishes at both ends of the band, so the rows never cross
        return ts[i] + (y_end - ts[i]) * u + roll * 4 * u * (1 - u) * wave[i]

    def X(x, y):
        return min(392.0, max(-10.0, vx + (x - vx) * (1 + fan * (y - 136))))

    def ok(x):
        return any(a_ <= x <= b_ for a_, b_ in tree_x)

    def dedupe(pts):
        out = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - out[-1][0]) > 0.05 or abs(p[1] - out[-1][1]) > 0.05:
                out.append(p)
        return out
    us = [(r / rows) ** 1.75 for r in range(rows + 1)]
    for r in range(rows):
        ua, ub = us[r], us[r + 1]
        k = k0 + (k1 - k0) * (r + 0.5) / rows
        near = (r + 0.5) / rows
        cuts = [x0 - 30]
        while cuts[-1] < x1 + 30:
            cuts.append(cuts[-1] + rnd.uniform(50, 150) * (0.7 + 1.1 * near))
        for a, b in zip(cuts, cuts[1:]):
            kind = rnd.choice(KINDS)
            if orchard and r == orchard[0] and a < orchard[1] < b:
                kind = 'plough'
            base = rnd.choice(FIELD[kind])
            col = haze(base, k)
            idx = [i for i, x in enumerate(sample) if a - STEP <= x <= b + STEP]
            if len(idx) < 2:
                continue
            xa, xb = max(a, sample[idx[0]]), min(b, sample[idx[-1]])
            pts_top = [(X(xa, yrow(ua, idx[0])), yrow(ua, idx[0]))] + \
                      [(X(sample[i], yrow(ua, i)), yrow(ua, i)) for i in idx if xa < sample[i] < xb] + \
                      [(X(xb, yrow(ua, idx[-1])), yrow(ua, idx[-1]))]
            pts_bot = [(X(xa, yrow(ub, idx[0])), yrow(ub, idx[0]) + 0.05)] + \
                      [(X(sample[i], yrow(ub, i)), yrow(ub, i) + 0.05) for i in idx if xa < sample[i] < xb] + \
                      [(X(xb, yrow(ub, idx[-1])), yrow(ub, idx[-1]) + 0.05)]
            pts_top, pts_bot = dedupe(pts_top), dedupe(pts_bot)
            if pts_top[-1][0] - pts_top[0][0] < 0.5:
                continue
            g.append(P(pts_top + pts_bot[::-1], col))
            hgt = pts_bot[0][1] - pts_top[0][1]
            if texture and hgt > 1.1:
                # furrows / drill rows: thin lines a shade darker (lighter on stubble)
                n = int(hgt / (0.8 + 0.5 * near))
                lc = haze(mul(base, 0.9 if kind != 'stubble' else 1.05), k)
                tt = pts_top[:-1:3] + pts_top[-1:]
                bb = [(px, qy) for (px, py), (qx, qy) in zip(tt, [min(pts_bot, key=lambda q: abs(q[0] - p[0])) for p in tt])]
                for j in range(1, n):
                    f = j / n
                    seg = [(px, py + (qy - py) * f) for (px, py), (qx, qy) in zip(tt, bb)]
                    th = 0.1 + 0.1 * near
                    g.append(P(seg + [(px, py + th) for px, py in seg[::-1]], lc))
            if orchard and r == orchard[0] and a < orchard[1] < b:
                # an almond orchard: rows of small grey-green trees across the field
                lines = 2
                for j in range(lines):
                    f = (j + 0.7) / (lines + 0.2)
                    sz = tree_dp * (1 + 0.035 * (pts_top[0][1] - 137))
                    xx = max(pts_top[0][0], orchard[1] - orchard[2] / 2) + (j % 2) * 1.2 * sz
                    while xx < min(pts_top[-1][0], orchard[1] + orchard[2] / 2):
                        q = min(range(len(pts_top)), key=lambda m: abs(pts_top[m][0] - xx))
                        yy = pts_top[q][1] + (min(pts_bot, key=lambda p: abs(p[0] - xx))[1] - pts_top[q][1]) * f
                        g.append(R(xx - 0.3 * sz, yy - 0.05, xx + 0.9 * sz, yy + 0.18 * sz, haze('#857558', k)))  # shadow
                        g.append(P(blob(xx, yy - 0.5 * sz, 0.6 * sz, 0.48 * sz, rnd, 6), haze(ALMOND['sh'], k)))
                        g.append(P(blob(xx - 0.15 * sz, yy - 0.65 * sz, 0.36 * sz, 0.28 * sz, rnd, 5), haze(ALMOND['lit'], k)))
                        xx += 2.9 * sz * rnd.uniform(0.9, 1.1)
            elif trees and rnd.random() < trees * 0.35:      # a lone holm oak in the field
                i = rnd.randrange(len(pts_top))
                tx, ty = pts_bot[i][0], pts_top[i][1] + hgt * rnd.uniform(0.4, 0.8)
                if ok(tx):
                    sz = tree_dp * (1 + 0.035 * (ty - 137))
                    g += oak(tx, ty, 5.0 * sz * rnd.uniform(0.75, 1.1), 4.0 * sz * rnd.uniform(0.85, 1.1), k, rnd)
        if r < rows - 1:      # the margin under this row: an earth bank with scrub, bushes and holm oaks
            mpts = dedupe([(X(x, yrow(ub, i)), yrow(ub, i)) for i, x in enumerate(sample)])
            th = 0.2 + 0.6 * near ** 1.3
            g.append(P(mpts + [(px, py + th) for px, py in mpts[::-1]], haze(MARGIN, k)))
            if bushes:
                xx = x0 + rnd.uniform(0, 8)
                while xx < x1:
                    i = min(len(sample) - 1, max(0, int(round((xx - x0) / STEP))))
                    ty = yrow(ub, i)
                    X_ = X(xx, ty)
                    if ok(X_) and rnd.random() < 0.6:
                        sz = tree_dp * (1 + 0.035 * (ty - 137))
                        bx = X_
                        for _ in range(rnd.randint(2, 6)):      # a short hedge of touching bushes
                            rr = rnd.uniform(0.45, 0.8) * sz
                            g.append(P(blob(bx, ty + th * 0.5 - rr * 0.5, rr, rr * 0.72, rnd, 6), haze(BUSH, k)))
                            if rnd.random() < 0.4:
                                g.append(P(blob(bx - rr * 0.3, ty + th * 0.5 - rr * 0.85, rr * 0.45, rr * 0.3, rnd, 6),
                                           haze(OAK['mid'], k)))
                            bx += rr * rnd.uniform(1.1, 1.6)
                    xx += rnd.uniform(9, 22)
            if trees:
                xx = x0 + rnd.uniform(0, 30)
                while xx < x1:
                    i = min(len(sample) - 1, max(0, int(round((xx - x0) / STEP))))
                    ty = yrow(ub, i)
                    sz = tree_dp * (1 + 0.035 * (ty - 137))
                    if rnd.random() < trees and ok(X(xx, ty)):
                        for _ in range(rnd.randint(1, 3)):
                            g += oak(X(xx, ty) + rnd.uniform(-2.5, 2.5) * sz, ty + 0.2, 4.4 * sz * rnd.uniform(0.6, 1.05),
                                     3.5 * sz * rnd.uniform(0.7, 1.05), k, rnd, trunk=False)
                    xx += rnd.uniform(18, 55)
    return g


# ------------------------------------------------------------------ the convent
def stone_courses(x0, x1, y0, y1, col, rnd, n=None):
    """Faint rubble coursing on a wall: short horizontal streaks a shade darker or lighter."""
    g = []
    n = n if n is not None else int((x1 - x0) * (y1 - y0) * 0.06)
    for _ in range(n):
        y = rnd.uniform(y0 + 0.3, y1 - 0.2)
        xa = rnd.uniform(x0, x1 - 0.8)
        xb = min(x1, xa + rnd.uniform(1.0, 5.5))
        g.append(R(xa, y, xb, y + 0.12, C(mul(col, rnd.choice([0.88, 0.92, 1.06])))))
    return g


def quoins(x, y0, y1, side, face, rnd, w_long=1.0, w_short=0.55):
    """Dressed sandstone corner blocks, alternating long and short, on one side (+1 right, -1 left) of a corner."""
    g = []
    y, i = y0, 0
    col = C(mix(FRAME[face], STONE[face], 0.25))
    while y < y1 - 0.3:
        h = 0.62
        w = w_long if i % 2 == 0 else w_short
        xa, xb = (x, x + w) if side > 0 else (x - w, x)
        g.append(R(xa, y, xb, min(y1, y + h - 0.08), col))
        y += h
        i += 1
    return g


def window(x, y, w, h, face, rnd, balcony=False):
    g = []
    f = C(FRAME[face])
    t = 0.24
    g.append(R(x - t, y - t, x + w + t, y + h + t * 0.6, f))
    g.append(R(x - t - 0.12, y - t - 0.12, x + w + t + 0.12, y - t + 0.12, f))         # lintel ears
    sh = rnd.choice(SHUTTER[face])
    g.append(R(x, y, x + w, y + h, C(sh)))
    if sh not in ('#3d3733', '#2f2b29') and h > 1.5 and rnd.random() < 0.5:         # one leaf open: dark glass
        g.append(R(x + w * 0.5, y + 0.1, x + w - 0.08, y + h - 0.1, C('#2c2927')))
    if balcony:
        g.append(R(x - 0.4, y + h - 0.02, x + w + 0.4, y + h + 0.2, C(mix(STONE[face], '#ffffff', 0.15))))
        g.append(R(x - 0.4, y + h - 0.85, x + w + 0.4, y + h - 0.7, IRON, 0.85))
        for xx in (x - 0.4, x + w * 0.5 - 0.06, x + w + 0.28):
            g.append(R(xx, y + h - 0.85, xx + 0.12, y + h, IRON, 0.85))
    return g


def oculus(cx, cy, rx, ry, face):
    return [E(cx, cy, rx + 0.26, ry + 0.24, C(FRAME[face])), E(cx, cy, rx * 0.72, ry * 0.68, C('#3a3431'))]


def convent(rnd):
    g = []
    for i in range(9, 102):
        f, d, op = FILL(i), D(i), OPAC(i)
        if i in (11, 12, 15, 18, 21, 22, 25, 26, 60, 61, 64, 86, 87) or (36 <= i <= 39) or (94 <= i <= 97):
            key = ROOFKEY.get(f, 'N')
            if i in (21,):
                key = 'E'
            g.append(PD(d, C(ROOF[key])))
            # eave line: tile ends and their shadow along the lowest edge of a roof slope
            pts = parse(d)[0]
            yb = max(p[1] for p in pts)
            xs = [p[0] for p in pts if abs(p[1] - yb) < 0.05]
            if len(xs) >= 2 and max(xs) - min(xs) > 3:
                g.append(R(min(xs), yb - 0.32, max(xs), yb, C(mul(ROOF[key], 0.8))))
            # tile channels: faint vertical striations on the larger slopes
            if i in (11, 15, 18, 60, 64, 86, 25, 26):
                ytop = min(p[1] for p in pts)
                xt = [p[0] for p in pts if abs(p[1] - ytop) < 0.05]
                if len(xt) >= 1:
                    xa, xb = min(xs), max(xs)
                    ta, tb = min(xt), max(xt)
                    x = xa + 0.5
                    while x < xb - 0.4:
                        # clip the line to the trapezoid (hips on both ends)
                        if x < ta:
                            yy = yb - (yb - ytop) * (x - xa) / max(0.01, ta - xa)
                        elif x > tb:
                            yy = yb - (yb - ytop) * (xb - x) / max(0.01, xb - tb)
                        else:
                            yy = ytop
                        if yb - yy > 0.4:
                            g.append(R(x, yy + 0.15, x + 0.13, yb - 0.3, C(mul(ROOF[key], 0.88))))
                        x += rnd.uniform(0.55, 0.8)
        elif 48 <= i <= 55:                                  # the lantern's glazed tile cap
            g.append(PD(d, C(GLAZE[ROOFKEY.get(f, 'N')])))
            if i == 55:   # its polychrome pattern: green and ochre glazed lozenges
                for n_, (cx, cy) in enumerate(((225.9, 92.0), (227.5, 91.9), (229.2, 91.9), (230.5, 92.0), (227.2, 90.2),
                                               (228.6, 90.2))):
                    c_ = '#4f6b4c' if n_ % 2 == 0 else '#b8913f'
                    g.append(P([(cx, cy - 0.38), (cx + 0.3, cy), (cx, cy + 0.38), (cx - 0.3, cy)], C(c_)))
        elif 40 <= i <= 43:                                  # the lantern
            g.append(PD(d, C(LANT[WALLKEY[f]])))
        elif i in (32, 33, 34, 35, 44, 45, 46, 47, 78, 79):  # cornices
            key = 'E' if i in (33, 45, 79) else ('NW' if i in (32, 44) else 'N')
            g.append(PD(d, C(CORN[key])))
        elif i == 31:                                        # drum: a small oculus on each face, then the pilasters
            for cx, face in ((221.7, 'E'), (226.7, 'NE'), (232.45, 'N')):
                g.append(E(cx, 106.3, 0.62, 0.62, C(CORN[face])))
                g.append(E(cx, 106.3, 0.36, 0.36, C('#4a423d')))
            g.append(PD(d, C(CORN['NE']), '0.7'))
        elif i in (66, 67, 68):                              # the facade's cornice and pediment mouldings
            g.append(PD(d, C(CORN['N']), op))
        elif i in (69, 70):                                  # its pilaster strips
            g.append(PD(d, C(CORN['N']), '0.55'))
        elif i == 71:                                        # the oculus: a moulded stone ring, dark glass
            pts = parse(d)[0]
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            g.append(E(cx, cy, 1.85, 1.85, C(CORN['N'])))
            g.append(E(cx, cy, 1.2, 1.2, C('#3b3533')))
            g.append(E(cx - 0.25, cy - 0.25, 0.55, 0.55, C('#4b4644')))
        elif i == 75:                                        # the baroque portal and its green door
            g.append(PD(d, C(CORN['N'])))
            g.append(R(247.85, 129.6, 251.32, 136.73, C('#40564a')))
            g.append(R(249.52, 129.6, 249.65, 136.73, C('#2f3d35')))
            g.append(P([(246.4, 128.4), (249.58, 126.75), (252.76, 128.4), (252.76, 128.75), (249.58, 127.2),
                        (246.4, 128.75)], C(mul(CORN['N'], 0.85))))
            for xx in (246.9, 251.75):                       # the twisted columns
                g.append(R(xx, 129.0, xx + 0.5, 136.73, C(CORN['NE'])))
                for yy in range(5):
                    g.append(R(xx, 129.4 + yy * 1.5, xx + 0.5, 129.75 + yy * 1.5, C(mul(CORN['N'], 0.86))))
        elif f == '#444753' and i not in (65, 80):           # balls, crosses, bells
            if i in (57, 74, 83, 98):
                g.append(PD(d, IRON))
            elif i == 100:
                g.append(PD(d, C(BRONZE)))
            else:
                g.append(PD(d, C(BALL)))
        elif i in (88, 89):                                  # the shadow under the eaves
            g.append(PD(d, C('#5c5347'), '0.55'))
        elif i == 99:                                        # the lantern's arched openings
            g.append(PD(d, C('#4a4441')))
        elif i == 76:                                        # espadanya front, with its two bell arches
            g.append(PD(d, C(STONE['N'])))
            for xa in (255.86, 257.5):
                g.append(P([(xa, 114.25), (xa, 112.0), (xa + 0.18, 111.55), (xa + 0.6, 111.35), (xa + 1.02, 111.55),
                            (xa + 1.2, 112.0), (xa + 1.2, 114.25)], C('#3e3835')))
            g.append(R(255.53, 114.25, 259.05, 114.6, C(CORN['N'])))
        else:
            key = WALLKEY.get(f, 'N')
            g.append(PD(d, C(STONE[key])))
            # stone coursing on the big wall faces
            if i in (9, 10, 13, 14, 16, 17, 19, 20, 23, 24, 58, 62, 84, 85, 65, 76, 77):
                pts = parse(d)[0]
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                if i == 65:
                    g += stone_courses(239.5, 259.8, 121.0, 137, STONE['N'], rnd)
                    g += stone_courses(244.0, 255.2, 116.5, 121.0, STONE['N'], rnd, 6)
                else:
                    g += stone_courses(min(xs), max(xs), min(ys), max(ys), STONE[key], rnd)
    return g


def convent_windows(rnd):
    g = []
    subs = parse(D(107))
    cols = {}
    for sp in subs:
        xs = [p[0] for p in sp]
        ys = [p[1] for p in sp]
        x, y, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
        cols.setdefault(round(y, 1), []).append((x, y, w, h))
    for yk in sorted(cols):
        row = sorted(cols[yk])
        for j, (x, y, w, h) in enumerate(row):
            face = 'E' if x < 190.02 else 'N'
            idx = j if face == 'E' else j - sum(1 for r in row if r[0] < 190.02)
            tall = idx % 2 == 0
            if abs(yk - 122.3) < 0.2:          # under the eaves: oval oculi over the balcony windows
                if tall:
                    g += oculus(x + w / 2, y + h / 2 + 0.1, w * 0.48, 0.55, face)
            elif abs(yk - 125.5) < 0.2:        # main floor: balcony windows alternating with small windows
                if tall:
                    g += window(x, y, w, h, face, rnd, balcony=rnd.random() < 0.8)
                else:
                    g += window(x, y + 0.55, w, 1.55, face, rnd)
            elif abs(yk - 132.1) < 0.2:        # ground floor: irregular small windows
                if rnd.random() < 0.7:
                    g += window(x, y + 0.2, w, h * 0.8, face, rnd)
            else:
                g += window(x, y, w, h, face, rnd)
    return g


# ------------------------------------------------------------------ houses (Sant Ramon at 1.35 dp/m, Portell nearer)
# Portell: grey-buff limestone rubble, some walls golden, some rendered; very weathered Arabic tiles, pinkish brown
# with grey and yellow lichen (photos of the village roofs)
WALL_V = ['#c4b597', '#bcac8e', '#c8b893', '#b6a88d', '#c6ad84', '#cdc0a4', '#c2a988', '#bfb197']
ROOF_V = ['#a27b64', '#a9836a', '#99775f', '#ad7d5f', '#9c806b', '#b08567', '#a5745a']
SHUT_V = ['#6e4f38', '#5d4a3a', '#7b5a3f', '#56634f', '#8b7b62', '#2f2c2b', '#2f2c2b', '#3b3633']


def shade_of(c):
    """The same wall turned away from the sun: darker and a touch cooler."""
    return mix(mul(c, 0.79), '#7f7f88', 0.08)


def house(g, x0, x1, eave, rh, k, rnd, s, roof='side', face='N', side=0.0, bottom=172.0, wall=None, rc=None,
          chimney=None, wins=True, floors=None, detail=1.0):
    """One house seen from above and in front. face 'N': its north front (towards us) is in shade and its east side
    wall (left, `side` dp wide) is in the sun; face 'E': its east front is lit and the north side (right) in shade.
    roof 'side': the eave side is towards us and we look onto the slope; 'gable': the gable end is towards us.
    s: dp per metre."""
    wall = wall or rnd.choice(WALL_V)
    rc = rc or rnd.choice(ROOF_V)
    lit, sh = haze(wall, k), haze(shade_of(wall), k)
    front, sidec = (sh, lit) if face == 'N' else (lit, haze(mul(shade_of(wall), 0.92), k))
    w = x1 - x0
    dirn = -1 if face == 'N' else 1            # the depth axis runs to the left (N fronts) or right (E fronts)
    shift = dirn * max(side, 0.35 * s) * 0.5   # where the ridge sits, half way back
    rise = 0.18 * max(side, 0.35 * s)          # farther points look a little higher from up here
    ridge = eave - rh
    # side wall, with its gable when the eave side faces us
    if side > 0:
        xe = x0 if face == 'N' else x1
        xf = xe + dirn * side
        if roof == 'side':
            g.append(P([(xe, eave), (xe + shift, ridge + 0.1), (xf, eave - rise), (xf, bottom), (xe, bottom)], sidec))
        else:
            g.append(P([(xe, eave), (xf, eave - rise), (xf, bottom), (xe, bottom)], sidec))
    g.append(R(x0, eave, x1, bottom, front))
    # rubble coursing; render patches; an old blocked doorway now and then
    base = shade_of(wall) if face == 'N' else wall
    for _ in range(int(w * min(bottom - eave, 22) * 0.03 * detail)):
        y = rnd.uniform(eave + 0.6, bottom)
        xa = rnd.uniform(x0, x1 - 1)
        g.append(R(xa, y, min(x1, xa + rnd.uniform(1.2, 4.0)), y + 0.15, haze(mul(base, rnd.choice([0.9, 1.07])), k)))
    if rnd.random() < 0.35:
        px0 = rnd.uniform(x0, x1 - w * 0.4)
        py0 = rnd.uniform(eave + 1.5, eave + 7)
        g.append(R(px0, py0, min(x1, px0 + rnd.uniform(w * 0.25, w * 0.6)), min(bottom, py0 + rnd.uniform(3, 8)),
                   haze(mix(base, '#efe6d2', 0.25), k)))
    # windows: small, deep-set, wooden shutters, stone lintels; some walls nearly blind
    if wins:
        storey = 2.9 * s
        ww, wh = 0.72 * s, 0.98 * s
        n = max(1, min(3, int(w / (2.8 * s))))
        xs_ = [x0 + (i + 0.5) * w / n - ww / 2 + rnd.uniform(-0.5, 0.5) * s for i in range(n)]
        y = eave + 0.6 * s
        fl = 0
        pw = rnd.uniform(0.55, 0.9)
        lint = haze(mix(base, '#efe6d2', 0.35), k)
        while y < min(bottom, 158.0) - 0.5 and (floors is None or fl < floors):
            for wx in xs_:
                if rnd.random() < pw and y + wh < bottom - 0.2:
                    g.append(R(wx - 0.1 * s, y - 0.14 * s, wx + ww + 0.1 * s, y, lint))
                    sh_ = rnd.choice(SHUT_V)
                    g.append(R(wx, y, wx + ww, y + wh, haze(sh_, k)))
                    if sh_ not in ('#2f2c2b', '#3b3633') and rnd.random() < 0.4:
                        g.append(R(wx + ww * 0.5, y + 0.05 * s, wx + ww - 0.06 * s, y + wh - 0.05 * s, haze('#2c2a29', k)))
                    if fl > 0 and rnd.random() < 0.2:     # a small iron balcony
                        g.append(R(wx - 0.25 * s, y + wh, wx + ww + 0.25 * s, y + wh + 0.12 * s, lint))
                        g.append(R(wx - 0.25 * s, y + wh - 0.45 * s, wx + ww + 0.25 * s, y + wh - 0.38 * s, IRON, 0.8))
            y += storey * rnd.uniform(0.95, 1.08)
            fl += 1
    # roof: Arabic tiles, the slope towards the sun lighter
    lit_slope = face == 'E'
    rm = haze(mul(rc, 1.07 if lit_slope else 1.0), k)
    rl, rd = haze(mul(rc, 1.15), k), haze(mul(rc, 0.82), k)
    ov = 0.3 * s
    if roof == 'side':
        top = [(x0 - ov, eave + 0.05), (x0 + shift - ov * 0.5, ridge), (x1 + shift + ov * 0.5, ridge), (x1 + ov, eave + 0.05)]
        g.append(P(top, rm))
        x = x0 - ov + rnd.uniform(0.1, 0.4)
        while x < x1 + ov - 0.2 and detail >= 0.5:          # tile channels down the slope
            if rnd.random() < 0.85:
                g.append(P([(x, eave - 0.2), (x + shift * 0.96, ridge + 0.2), (x + shift * 0.96 + 0.08 * s, ridge + 0.2),
                            (x + 0.08 * s, eave - 0.2)], rd))
            x += 0.42 * s * rnd.uniform(0.9, 1.2)
        for _ in range(int(rnd.randint(1, 4) * detail)):  # lichen and patched tiles
            cx = rnd.uniform(x0, x1)
            g.append(P(blob(cx + shift * 0.5, rnd.uniform(ridge + rh * 0.3, eave - rh * 0.3), rnd.uniform(0.7, 1.8),
                            rnd.uniform(0.25, 0.5), rnd, 7),
                       haze(rnd.choice(['#ab9d6c', '#9c968a', mul(rc, 0.88), mul(rc, 1.1)]), k)))
        g.append(P([(x0 + shift - ov * 0.5, ridge - 0.16 * s), (x1 + shift + ov * 0.5, ridge - 0.16 * s),
                    (x1 + shift + ov * 0.5, ridge + 0.1 * s), (x0 + shift - ov * 0.5, ridge + 0.1 * s)], rl))   # ridge
        g.append(R(x0 - ov, eave - 0.2 * s, x1 + ov, eave + 0.05, rd))                                      # eave
        g.append(R(x0, eave + 0.05, x1, eave + 0.25 * s, haze(mul(shade_of(wall), 0.72), k)))               # shadow
        ytop = ridge
    else:                      # gable end towards us
        cx = (x0 + x1) / 2
        apex = eave - rh
        g.append(P([(x0, eave), (cx, apex), (x1, eave)], front))
        back = 0.5 * s * dirn
        sl, sr = (rl, rd) if face == 'N' else (rd, rm)
        g.append(P([(x0 - ov, eave + 0.12 * s), (cx, apex - 0.28 * s), (cx + back, apex - 0.28 * s - 0.4 * s),
                    (x0 - ov + back, eave + 0.12 * s - 0.4 * s)], sl))
        g.append(P([(cx, apex - 0.28 * s), (x1 + ov, eave + 0.12 * s), (x1 + ov + back, eave + 0.12 * s - 0.4 * s),
                    (cx + back, apex - 0.28 * s - 0.4 * s)], sr))
        g.append(P([(x0 - ov, eave + 0.12 * s), (cx, apex - 0.28 * s), (cx, apex + 0.12 * s), (x0 + 0.15, eave + 0.12 * s)], rd))
        g.append(P([(cx, apex - 0.28 * s), (x1 + ov, eave + 0.12 * s), (x1 - 0.15, eave + 0.12 * s), (cx, apex + 0.12 * s)], rd))
        ytop = apex - 0.7 * s
    if chimney is not None:
        cxc = x0 + w * chimney + (shift * 0.6 if roof == 'side' else 0)
        cw, chh = 0.6 * s, 1.2 * s
        base_y = ridge + 0.5 * s if roof == 'side' else eave - rh * 0.4
        g.append(R(cxc, base_y - chh, cxc + cw, base_y, haze(wall, k)))
        g.append(R(cxc + cw * 0.55, base_y - chh, cxc + cw, base_y, haze(shade_of(wall), k)))
        g.append(R(cxc - 0.1 * s, base_y - chh - 0.28 * s, cxc + cw + 0.1 * s, base_y - chh, rd))
    return ytop


def portell(rnd):
    """The roofs of Portell below the viewpoint, stacked down the hill (back rows first, nearer houses later)."""
    g = []
    s, k = 2.2, 0.0
    # (x0, x1, eave, ridge height, roof, face, side wall width, storeys of windows)
    rows = [
        # left, farthest down the hill first: the houses step down towards the middle, where the hill falls away
        [(-8, 9, 134.6, 3.8, 'side', 'N', 0), (9, 24, 133.2, 4.0, 'side', 'E', 0), (24, 36, 136.4, 4.4, 'gable', 'N', 2.6),
         (36, 49, 134.8, 3.4, 'side', 'N', 2.2), (49, 61, 137.6, 3.6, 'side', 'E', 0), (61, 73, 139.0, 4.0, 'gable', 'N', 2.4),
         (73, 86, 140.4, 3.2, 'side', 'N', 2.0), (86, 96, 142.0, 3.0, 'side', 'E', 2.2)],
        [(-8, 14, 143.0, 4.8, 'side', 'N', 0), (14, 30, 145.4, 4.4, 'gable', 'E', 2.4), (32, 55, 147.6, 4.6, 'side', 'N', 3.2),
         (57, 78, 150.6, 4.2, 'side', 'E', 2.8)],
        # right (behind the timeline): the same village, simpler
        [(267, 285, 140.2, 3.6, 'side', 'N', 2.4), (285, 299, 138.4, 3.8, 'gable', 'E', 0), (299, 315, 139.8, 3.6, 'side', 'N', 2.2),
         (315, 328, 137.2, 4.0, 'side', 'E', 0), (328, 346, 138.8, 3.6, 'side', 'N', 2.4), (346, 361, 137.8, 3.8, 'gable', 'N', 2.0),
         (361, 386, 139.0, 3.6, 'side', 'E', 0)],
        [(300, 330, 147.0, 4.6, 'side', 'N', 3.0), (330, 352, 145.6, 4.4, 'gable', 'E', 0), (352, 386, 146.4, 4.8, 'side', 'N', 2.6)],
    ]
    for r, row in enumerate(rows):
        sc = s * (0.9 if r in (0, 2) else 1.0)
        for (a, b, e, rh, kind, face, side) in row:
            house(g, a, b, e, rh, k, rnd, sc, roof=kind, face=face, side=side, chimney=rnd.choice([None, 0.22, 0.7]),
                  detail=1.0 if a < 270 else 0.3)
    # a bare fig tree between the houses, as in the photos of the village
    for (cx, base) in ((47.0, 136.2), (293.0, 139.0)):
        for j in range(10):
            a = math.radians(rnd.uniform(-75, 75))
            L = rnd.uniform(2.5, 5.0)
            g.append(P([(cx - 0.13, base), (cx + 0.13, base), (cx + math.sin(a) * L + 0.05, base - math.cos(a) * L),
                        (cx + math.sin(a) * L - 0.05, base - math.cos(a) * L)], '#7a6855', 0.85))
    return g


def sant_ramon(rnd):
    """A few houses of Sant Ramon beside the convent (OpenStreetMap: 1-3 storeys), at the convent's scale."""
    g = []
    s, k = 1.35, 0.1
    # a long, low farm shed with pale walls (the white sheds on the plain, as in the view from the village)
    g.append(P([(118.0, 132.9), (120.0, 131.9), (142.5, 131.9), (143.6, 132.9)], haze('#8e8274', k)))
    g.append(R(118.0, 132.9, 143.6, 138.0, haze('#cfc9bb', k)))
    g.append(R(118.0, 132.9, 143.6, 133.3, haze('#9d968b', k)))
    for xx in range(0, 12):
        g.append(R(119.6 + xx * 2.0, 134.0, 120.5 + xx * 2.0, 134.7, haze('#5d5853', k)))
    for (a, b, e, rh, kind, face, side) in ((101, 112.5, 130.0, 2.4, 'side', 'E', 1.6), (112, 121, 132.0, 2.0, 'gable', 'N', 1.3)):
        house(g, a, b, e, rh, k, rnd, s, roof=kind, face=face, side=side, bottom=138.0, floors=2)
    for (a, b, e, rh, kind, face, side) in ((266, 281, 130.4, 2.2, 'side', 'N', 1.2), (281, 296, 129.2, 2.4, 'side', 'E', 0),
                                            (296, 312, 131.0, 2.2, 'gable', 'N', 1.0), (312, 330, 130.0, 2.4, 'side', 'N', 1.2),
                                            (330, 350, 129.0, 2.6, 'side', 'E', 0), (350, 366, 130.6, 2.2, 'side', 'N', 1.0),
                                            (366, 386, 129.6, 2.4, 'side', 'N', 1.2)):
        house(g, a, b, e, rh, k, rnd, s, roof=kind, face=face, side=side, bottom=138.4, floors=2,
              detail=1.0 if a < 270 else 0.3)
    return g


# ------------------------------------------------------------------ the far uplands and wind turbines
DEFS = '''
<linearGradient id="gFarD" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a3b1c1"/><stop offset="1" stop-color="#b5c1cd"/></linearGradient>
'''


def build():
    rnd = random.Random(SEED)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % DEFS]
    # 0: the Conca de Barbera uplands, 26-37 km, in blue haze
    out.append(P(parse(D(0))[0], 'url(#gFarD)'))
    # 1: their wind turbines: white towers and blades, paled by the haze, the nacelles catching the light
    for n, sp in enumerate(parse(D(1))):
        if n >= 70:     # the turbines behind the convent and Sant Ramon: only blade tips would show, left out
            break
        ys = [p[1] for p in sp]
        tall = max(ys) - min(ys)
        out.append(P(sp, '#dfe4e9' if tall > 5 else '#e8ecef'))
    # 2: the far plateau (5-20 km): pale hazy strips of fields
    t2 = top_of(D(2))
    out.append(P(parse(D(2))[0], haze('#b4a681', 0.5)))
    out += field_strips(t2, -3, 383, 140, 3, 0.52, 0.45, rnd, texture=False)
    # 3: holm oak woods on the far plateau
    for sp in parse(D(3)):
        out.append(P(sp, haze('#55603c', 0.48)))
        xs = [p[0] for p in sp]
        ys = [p[1] for p in sp]
        for _ in range(int((max(xs) - min(xs)) / 2.5)):
            cx = rnd.uniform(min(xs), max(xs))
            cy = min(ys) + rnd.uniform(0.2, 0.7)
            if inside((cx, cy + 0.3), sp):
                out.append(E(cx - 0.3, cy + 0.2, rnd.uniform(0.6, 1.1), rnd.uniform(0.3, 0.45), haze('#75804f', 0.48)))
    # 4: the nearer plateau: fields with hedges and holm oak clumps
    t4 = top_of(D(4))
    out.append(P(parse(D(4))[0], haze('#ad9e78', 0.36)))
    out += field_strips(t4, -3, 383, 141, 3, 0.4, 0.32, rnd, trees=0.3, tree_dp=0.7, roll=0.6,
                        tree_x=((-10, 141), (318, 392)))
    # 5-7: the masia: stone walls, its left wall in the sun, a tile roof
    out.append(PD(D(5), haze('#a8977a', 0.3)))
    out.append(PD(D(7), haze('#b9a684', 0.3)))
    out.append(PD(D(6), haze(ROOF['N'], 0.3)))
    out.append(R(67.4, 129.4, 68.2, 130.4, haze('#4b3e33', 0.3)))
    out.append(R(70.2, 129.4, 71.0, 130.4, haze('#4b3e33', 0.3)))
    out.append(R(68.6, 130.9, 69.6, 132.65, haze('#4b3e33', 0.3)))
    # 8: holm oak clumps on the plateau
    for sp in parse(D(8)):
        out += tree_blob(sp, 0.28, rnd)
    # 9-101 and 107: the convent
    out += convent(rnd)
    g = convent_windows(rnd)
    out += g
    out += quoins(190.02, 121.5, 137, -1, 'E', rnd)
    out += quoins(190.02, 121.5, 137, +1, 'N', rnd, 0.8, 0.45)
    out += quoins(143.8, 121.5, 137, +1, 'E', rnd, 0.75, 0.4)
    out += quoins(262.19, 124.9, 137, +1, 'N', rnd, 0.8, 0.45)
    out += quoins(262.19, 124.9, 137, -1, 'E', rnd, 0.6, 0.35)
    # a plinth of earth and gravel along the foot of the walls
    out.append(R(143.8, 136.4, 262.2, 137.4, C('#a08f72')))
    # Sant Ramon beside the convent
    out += sant_ramon(rnd)
    # 102: the cypress and the trees at the convent's foot
    sps = parse(D(102))
    for n, sp in enumerate(sps):
        if n < 2:     # cypress: dark, columnar, a lit edge on the left
            out.append(P(sp, '#38442a' if n == 0 else '#3f4b2e'))
            xs = [p[0] for p in sp]
            ys = [p[1] for p in sp]
            cx = (min(xs) + max(xs)) / 2
            for j in range(9):
                y = min(ys) + 1.5 + j * 1.5
                out.append(E(cx - 0.55, y, 0.45, 0.8, '#55613a'))
        else:
            out += tree_blob(sp, 0.08, rnd, dens=1.2)
    # 103: the plain between Portell and Sant Ramon: long strips of fields, margins, holm oaks, a farm track
    t103 = top_of(D(103))
    out.append(P([(x, 174.0 if y > 161.9 else y) for x, y in parse(D(103))[0]], '#a59174'))
    out += field_strips(t103, 40, 330, 172, 9, 0.16, 0.0, rnd, fan=0.03, trees=0.4, tree_dp=1.0, roll=2.2,
                        bushes=True, orchard=(3, 150, 70),
                        tree_x=((90, 272),))
    # 104: holm oak clumps nearer by
    for sp in parse(D(104)):
        out += tree_blob(sp, 0.04, rnd, dens=1.1)
    # 105-106: the roofs of Portell
    out += portell(rnd)
    out.append('</svg>')
    open(OUT, 'w').write('\n'.join(x for x in out if x))


build()
print('ok', OUT)
