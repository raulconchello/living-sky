#!/usr/bin/env python3
"""Alcañiz's painted day skyline (assets/skylines/alcaniz_day.svg), drawn from photos of the real place.

Keeps the measured landmark geometry of alcaniz_night.svg (Colegiata de Santa María la Mayor, Castillo de los
Calatravos on Pui Pinos, Iglesia del Carmen, the town houses on the slope, mesas) and paints it in its materials:
  * the Colegiata in honey-gold sandstone ashlar, its cupola in blue-and-white glazed tiles (zigzag pattern) on a
    stone drum, Arabic-tile roofs, the Gothic tower with its iron bell cage, the twin baroque towers with octagonal
    belfries and stone bell caps, and the great recessed arch with the retablo portal
  * the castle: honey ashlar palace front with rows of windows, main-floor balconies and the Aragonese gallery of
    small arches under the eaves, red-brown tile pyramid roofs on the corner towers, the keep and the octagonal stone
    spire of the chapel, on terraced curtain walls with sloping buttresses
  * Pui Pinos: ochre sandstone and clay under dense Aleppo-pine woods, a rocky band under the castle walls
  * the old town on the slope: two- and three-storey houses with an attic, plastered in cream, ochre, white and pink,
    some in exposed brick or on a stone ground floor, with balconies, shutters and the attic ("falsa") or its gallery
    of small arches under low Arabic-tile roofs; houses of one row that overlap are cut back so a row is one layer
  * the Guadalope in front: stone embankment, green water, poplars, willows and reeds on the near bank, the huerta
  * behind: the flat-topped sandstone mesas (cabezos) of the Bajo Aragón and the dry plateau, in aerial haze
Real proportions at the json's scale (1 m ~ 1 dp): a storey is about 3 dp, a window 1 x 1.5 dp, a pine crown 4-7 dp.

Light: the view looks north-east, so the sun stands behind the viewer and to the right for most of the day (south-east
in the morning, south at noon, south-west in the afternoon). Faces turned to us are lit, right-hand faces and slopes
catch the sun, left-hand faces, octagon facets and roof slopes are in shade, and cast shadows fall down and to the left.

usage: tools/daypaint/alcaniz.py assets/skylines/alcaniz_night.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/alcaniz_day.svg
References (Wikimedia Commons): see "credits" in assets/skylines/alcaniz.json.
"""
import math
import random
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 5
svg = open(SRC).read()
ELS = re.findall(r'<(path|rect)\b([^>]*?)/?>', svg[svg.index('</defs>'):])


def attr(a, k):
    m = re.search(r'\b%s="([^"]*)"' % k, a)
    return m.group(1) if m else None


def subpaths(d):
    return [[(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sp)]
            for sp in re.findall(r'M[^M]*', d)]


def SP(i):
    return subpaths(attr(ELS[i][1], 'd'))


def D(i):
    return attr(ELS[i][1], 'd')


def RECT(i):
    a = ELS[i][1]
    x, y, w, h = (float(attr(a, k)) for k in ('x', 'y', 'width', 'height'))
    return x, y, x + w, y + h


def bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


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


HAZE = '#b9c3cf'


def haze(c, k):
    return mix(c, HAZE, k) if k else c


def R(x0, y0, x1, y1, fill, op=None):
    if x1 - x0 <= 0.01 or y1 - y0 <= 0.01:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"%s/>' % (x0, y0, x1 - x0, y1 - y0, fill, o)


def P(pts, fill, op=None, prec=2):
    if len(pts) < 3:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    f = '%%.%df,%%.%df' % (prec, prec)
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join(f % p for p in pts), fill, o)


def PD(d, fill, op=None):
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<path d="%s" fill="%s"%s/>' % (d, fill, o)


def clip(pts, x0, y0, x1, y1):
    """Sutherland-Hodgman: polygon pts clipped to the box [x0, x1] x [y0, y1]."""
    def edge(poly, inside, inter):
        out = []
        for i in range(len(poly)):
            cur, prev = poly[i], poly[i - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(inter(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(inter(prev, cur))
        return out

    def ix(xc):
        return lambda p, q: (xc, p[1] + (q[1] - p[1]) * (xc - p[0]) / (q[0] - p[0]))

    def iy(yc):
        return lambda p, q: (p[0] + (q[0] - p[0]) * (yc - p[1]) / (q[1] - p[1]), yc)
    poly = list(pts)
    for inside, inter in ((lambda p: p[0] >= x0, ix(x0)), (lambda p: p[0] <= x1, ix(x1)),
                          (lambda p: p[1] >= y0, iy(y0)), (lambda p: p[1] <= y1, iy(y1))):
        if not poly:
            break
        poly = edge(poly, inside, inter)
    return poly


def inside_poly(x, y, pts):
    c = False
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            c = not c
    return c


def top_of(pts, ymax=1e9):
    """top(x): the highest point (smallest y) of an outline at x, over its segments above ymax."""
    segs = [(a, b) for a, b in zip(pts, pts[1:] + pts[:1]) if min(a[1], b[1]) < ymax]

    def at(x):
        best = 999
        for (ax, ay), (bx, by) in segs:
            if min(ax, bx) - 1e-6 <= x <= max(ax, bx) + 1e-6:
                y = min(ay, by) if abs(bx - ax) < 1e-6 else ay + (by - ay) * (x - ax) / (bx - ax)
                best = min(best, y)
        return best
    return at


def blob(cx, cy, rx, ry, rnd, n=7, flat=0.0):
    """An irregular crown: n points round an ellipse, the bottom a little flattened."""
    pts = []
    a0 = rnd.uniform(0, 2 * math.pi)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n
        r = rnd.uniform(0.84, 1.1)
        s = math.sin(a)
        yy = ry * r * s * (1 - flat if s > 0 else 1)
        pts.append((cx + rx * r * math.cos(a), cy + yy))
    return pts



# ------------------------------------------------------------------ layering: keeps the svg small after svgpack
class Item:
    """A thing drawn in passes (wall, openings, roof...). Items that overlap go to later layers; inside a layer every
    pass is drawn for all items at once, so shapes of one colour merge into one path."""
    def __init__(self, box):
        self.box = box
        self.p = {}

    def add(self, k, s):
        if s:
            self.p.setdefault(k, []).append(s)


def overlap(a, b, m=0.05):
    return a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m


def layered(items, m=0.05):
    lay = []
    for i, it in enumerate(items):
        L = 0
        for j in range(i):
            if lay[j] >= L and overlap(it.box, items[j].box, m):
                L = lay[j] + 1
        lay.append(L)
    return emit(items, lay), (max(lay) + 1 if lay else 0)


def emit(items, lay):
    out = []
    keys = sorted({k for it in items for k in it.p})
    for L in range(max(lay) + 1 if lay else 0):
        for k in keys:
            for it, l in zip(items, lay):
                if l == L:
                    out.extend(it.p.get(k, []))
    return out


# ------------------------------------------------------------------ palette (from the reference photos, midday sun)
# castle: honey sandstone ashlar, red-brown Arabic tiles
K = dict(lit='#c9a77b', lit2='#c3a176', back='#bd9c73', shade='#9c7e5d', dark='#6f5a46', cope='#dcc49e',
         wall='#c2a27a', wallLo='#a88b69', win='#4a3d34', gal='#57473b', roof='#a5634b', roofS='#844d3c',
         roofL='#b77459', iron='#3a3330', door='#3f342d')
# Colegiata: brighter honey-gold sandstone, tawny tiles, blue-and-white glazed cupola
C = dict(lit='#d4b17a', lit2='#cdab75', side='#bf9d6b', shade='#a6875c', light='#e2c792', recess='#a5845a',
         deep='#5f4b38', win='#4d3e31', roof='#a8774f', roofL='#b8875e', roofS='#8d6243',
         tileW='#e7e5df', tileB='#3a5b9c', iron='#36302d')
# Carmen: the same stone, a little browner and weathered
CA = dict(lit='#c6a073', shade='#9c7c56', grime='#b08c62', light='#d7b88b', win='#4d3e31')
# town: plaster in cream, ochre, white and pink, exposed brick and stone; Arabic tiles
WALLS = [('#ebe3d0', 10), ('#eeeae1', 6), ('#e4d2ab', 9), ('#d9be8c', 6), ('#e6d8bd', 6), ('#d3ab86', 3),
         ('#ad6d50', 5), ('#bc8060', 3), ('#c4a67e', 5), ('#ddb99c', 2)]
BRICK = ('#ad6d50', '#bc8060')
ROOFS = ['#ad5e41', '#a5603f', '#b36d4b', '#9b5f48', '#a8684d']
WIN = '#3e3a39'
SHUT = ['#6b5038', '#5f6c50', '#e2dccf']
IRON = '#2e2c2b'
DARK = '#3a2618'      # overlays: eave shadows, the left side walls in shade, balcony shadows
TILE_SH = '#2a160e'   # overlay: roof slopes turned away from the sun
# vegetation: Aleppo pines (olive-green, dense), riverside poplars, willows and tamarisks
WOOD = '#3b4731'
PINE_MID, PINE_LIT, PINE_TOP = '#495735', '#5f6e3e', '#74834b'
POPLAR = ('#506336', '#6f8648', '#8fa35f')


def wchoice(rnd, opts):
    tot = sum(w for _, w in opts)
    r = rnd.uniform(0, tot)
    for v, w in opts:
        r -= w
        if r <= 0:
            return v
    return opts[-1][0]


# ------------------------------------------------------------------ the town houses
def house_from_night(box, roof):
    """(x0, y0, x1, y1, roof type, roof height, stair box) from a night-svg house."""
    x0, y0, x1, y1 = (round(v, 1) for v in box)
    if roof is None:
        return dict(x0=x0, y0=y0, x1=x1, y1=y1, rt='flat', rh=0, sb=None)
    rx0, ry0, rx1, ry1 = bbox(roof)
    if len(roof) == 4 and (rx1 - rx0) < 2.2:
        return dict(x0=x0, y0=y0, x1=x1, y1=y1, rt='flat', rh=0, sb=(round(rx0, 1), round(ry0, 1), round(rx1, 1)))
    return dict(x0=x0, y0=y0, x1=x1, y1=y1, rt='gable' if len(roof) == 3 else 'hip', rh=round(ry1 - ry0, 1), sb=None)


def trim_rows(hs, tol=1.6, minw=2.4):
    """Houses of one row (bases within tol) that overlap: the one behind is cut back to the one in front, so that a
    row is drawn as one layer. Order = the night svg's (back to front)."""
    for j, h in enumerate(hs):
        for e in hs[:j]:
            if e.get('drop') or abs(e['y1'] - h['y1']) > tol or not (e['x0'] < h['x1'] and h['x0'] < e['x1']):
                continue
            if e['y0'] - e['rh'] < h['y0'] - h['rh'] - 1.6:     # the one behind stands taller: keep it whole
                continue
            left = h['x0'] - e['x0']
            right = e['x1'] - h['x1']
            if max(left, right) < minw:
                e['drop'] = True
            elif left >= right:
                e['x1'] = h['x0']
            else:
                e['x0'] = h['x1']
            if e.get('sb') and not (e['x0'] < e['sb'][0] and e['sb'][2] < e['x1']):
                e['sb'] = None
    return [h for h in hs if not h.get('drop')]


def house(it, h, rnd, k, cover, front=False):
    """Paint one house: wall, the shaded left side, windows with shutters and balconies, the attic gallery, the roof.
    cover(x0,y0,x1,y1) tells whether a box is hidden by something drawn later, so hidden windows are skipped."""
    x0, y0, x1, y1 = h['x0'], h['y0'], h['x1'], h['y1']
    w = x1 - x0
    wall = wchoice(rnd, WALLS)
    brick = wall in BRICK
    it.add(0, R(x0, y0, x1, y1, haze(wall, k)))
    if rnd.random() < 0.3 and not brick and not cover(x0, y1 - 2.6, x1, y1):     # stone ground floor
        it.add(1, R(x0, y1 - 2.6, x1, y1, haze('#c2a57e', k)))
    it.add(2, R(x0, y0, x0 + 0.4, y1, DARK, 0.25))                  # a sliver of the left side, in shade
    rc = haze(rnd.choice(ROOFS), k)
    eave = y0
    if h['rt'] == 'flat':
        it.add(5, R(x0 - 0.1, y0, x1 + 0.1, y0 + 0.35, '#ffffff', 0.35))   # parapet cap
        if h['sb']:
            bx0, by0, bx1 = h['sb']
            it.add(0, R(bx0, by0, bx1, y0, haze(wall, k)))
            it.add(2, R(bx0, by0, bx0 + (bx1 - bx0) * 0.4, y0, DARK, 0.25))
    elif h['rt'] == 'gable':     # gable end towards us: left slope in shade
        rh = h['rh']
        xm = (x0 + x1) / 2
        it.add(7, P([(x0 - 0.3, y0), (xm, y0 - rh), (x1 + 0.3, y0)], rc))
        it.add(8, P([(x0 - 0.3, y0), (xm, y0 - rh), (xm, y0)], TILE_SH, 0.27))
        it.add(8, P([(x0 - 0.3, y0), (xm, y0 - rh), (x1 + 0.3, y0), (x1 + 0.3, y0 + 0.25), (xm, y0 - rh + 0.3),
                     (x0 - 0.3, y0 + 0.25)], TILE_SH, 0.27))
    else:                        # hip roof, its long slope facing us (lit); the left hip in shade, eave tiles
        rh = h['rh']
        s = min(rh * 1.6, w * 0.3)
        it.add(7, P([(x0 - 0.3, y0), (x0 + s, y0 - rh), (x1 - s, y0 - rh), (x1 + 0.3, y0)], rc))
        it.add(8, P([(x0 - 0.3, y0), (x0 + s, y0 - rh), (x0 + s * 0.25, y0)], TILE_SH, 0.27))
        it.add(8, R(x0 - 0.3, y0 - 0.3, x1 + 0.3, y0, TILE_SH, 0.27))
    it.add(2, R(x0, eave, x1, eave + 0.4, DARK, 0.25))              # eave shadow on the wall
    # windows: storeys of 3 dp; the top floor is the "falsa": small openings or a gallery of small arches
    n = max(1, min(3, int(round(w / 2.6))))
    ww = 1.0 if w > 5 else 0.8
    gap = round((w - n * ww) / (n + 1), 1)
    y = eave + 1.0
    row = 0
    gallery = rnd.random() < 0.3 and w > 4.5
    shutter = rnd.choice(SHUT)
    while y < y1 - 1.2:
        if row == 0 and h['rt'] != 'flat' and rnd.random() < 0.55:
            if gallery:
                m = max(3, int(w / 1.1))
                g2 = round((w - 0.4) / m, 2)
                for i in range(m):
                    ax = round(x0 + 0.2 + i * g2 + g2 * 0.25, 1)
                    if not cover(ax, y - 0.3, ax + g2 * 0.5, y + 0.8):
                        it.add(3, R(ax, y - 0.3, ax + g2 * 0.5, y + 0.8, haze(WIN, k)))
            else:
                for i in range(n):
                    wx = x0 + gap + i * (ww + gap)
                    if not cover(wx, y - 0.2, wx + ww * 0.8, y + 0.55):
                        it.add(3, R(wx + ww * 0.1, y - 0.2, wx + ww * 0.9, y + 0.55, haze(WIN, k)))
            y += 2.4
            row += 1
            continue
        bal = row <= 2 and rnd.random() < (0.55 if front else 0.45)
        hh = 2.0 if bal else 1.5
        for i in range(n):
            wx = x0 + gap + i * (ww + gap)
            if cover(wx - 0.3, y, wx + ww + 0.3, y + hh):
                continue
            it.add(3, R(wx, y, wx + ww, y + hh, haze(WIN, k)))
            r = rnd.random()
            if r < 0.4:     # wooden shutters / roll blinds part way down
                it.add(4, R(wx, y, wx + ww, y + hh * rnd.choice([0.3, 0.5, 0.7]), haze(shutter, k)))
            elif r < 0.55:  # louvred shutters open against the wall
                it.add(4, R(wx - 0.4, y, wx, y + hh, haze(shutter, k)))
                it.add(4, R(wx + ww, y, wx + ww + 0.4, y + hh, haze(shutter, k)))
            if bal:          # balcony: slab, its shadow and the iron railing
                it.add(5, R(wx - 0.3, y + hh, wx + ww + 0.3, y + hh + 0.28, '#ffffff', 0.35))
                it.add(5, R(wx - 0.3, y + hh + 0.28, wx + ww + 0.3, y + hh + 0.5, DARK, 0.25))
                it.add(6, R(wx - 0.3, y + hh - 0.85, wx + ww + 0.3, y + hh - 0.7, IRON, 0.8))
            elif front:      # stone sill
                it.add(5, R(wx - 0.1, y + hh, wx + ww + 0.1, y + hh + 0.2, '#ffffff', 0.35))
        y += 3.0
        row += 1
    return wall


def house_box(h):
    return (h['x0'] - 0.3, h['y0'] - h['rh'] - (2 if h['sb'] else 0), h['x1'] + 0.3, h['y1'])


def town(out, hs, rnd, k, cover_for, front=False):
    items = []
    for h in hs:
        it = Item(house_box(h))
        house(it, h, rnd, k, cover_for(h), front)
        items.append(it)
    o, n = layered(items, m=-0.35)
    out.extend(o)
    return n


# ------------------------------------------------------------------ pine woods on Pui Pinos
def crown_rows(out, rows, rnd, mid, lit, top=None, plit=0.6, ptop=0.15, npts=None):
    """rows: lists of (cx, cy, rx, ry); each row is one layer: crowns, then the sunlit caps (upper right)."""
    for row in rows:
        for cx, cy, rx, ry in row:
            out.append(P(blob(cx, cy, rx, ry, rnd, npts or (6 if rx > 2.4 else 5), 0.1), mid, prec=1))
        for cx, cy, rx, ry in row:
            if rnd.random() < plit:
                out.append(P(blob(cx + rx * 0.3, cy - ry * 0.35, rx * 0.5, ry * 0.45, rnd, 4), lit, prec=1))
        if top:
            for cx, cy, rx, ry in row:
                if rnd.random() < ptop:
                    out.append(P(blob(cx + rx * 0.4, cy - ry * 0.55, rx * 0.25, ry * 0.22, rnd, 4), top, prec=1))


def cypress(out, cx, base, h):
    w = h * 0.16
    pts = [(cx - w * 0.5, base), (cx - w * 0.55, base - h * 0.45), (cx - w * 0.3, base - h * 0.85), (cx, base - h),
           (cx + w * 0.3, base - h * 0.85), (cx + w * 0.55, base - h * 0.45), (cx + w * 0.5, base)]
    out.append(P(pts, '#33402c'))
    out.append(P([(cx, base - h * 0.97), (cx + w * 0.28, base - h * 0.84), (cx + w * 0.5, base - h * 0.45),
                  (cx + w * 0.42, base - h * 0.08), (cx + w * 0.06, base - h * 0.2)], '#4a5939'))
# ------------------------------------------------------------------ the pieces
DEFS = '''
<linearGradient id="gFarD" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b3bcc8"/><stop offset="1" stop-color="#bfc4c9"/></linearGradient>
<linearGradient id="gMesa" gradientUnits="userSpaceOnUse" x1="0" y1="117" x2="0" y2="136"><stop offset="0" stop-color="#b2aba0"/><stop offset="1" stop-color="#aaa69a"/></linearGradient>
<linearGradient id="gHillE" gradientUnits="userSpaceOnUse" x1="0" y1="85" x2="0" y2="136"><stop offset="0" stop-color="#b09673"/><stop offset="0.3" stop-color="#b59b76"/><stop offset="1" stop-color="#a38a66"/></linearGradient>
<linearGradient id="gKWallD" gradientUnits="userSpaceOnUse" x1="0" y1="79" x2="0" y2="90"><stop offset="0" stop-color="#c6a67e"/><stop offset="0.7" stop-color="#b99a73"/><stop offset="1" stop-color="#a1856a"/></linearGradient>
<linearGradient id="gRiverD" gradientUnits="userSpaceOnUse" x1="0" y1="141.4" x2="0" y2="147"><stop offset="0" stop-color="#6f8c7e"/><stop offset="0.3" stop-color="#83a5a2"/><stop offset="1" stop-color="#6b9594"/></linearGradient>
<linearGradient id="gHuerta" gradientUnits="userSpaceOnUse" x1="0" y1="147" x2="0" y2="176"><stop offset="0" stop-color="#5d6b3e"/><stop offset="1" stop-color="#3c4530"/></linearGradient>
<linearGradient id="gMidL" gradientUnits="userSpaceOnUse" x1="0" y1="126" x2="0" y2="140"><stop offset="0" stop-color="#a9a690"/><stop offset="1" stop-color="#9c9b7f"/></linearGradient>
'''


def far_and_mesas(out, rnd):
    out.append(PD(D(0), 'url(#gFarD)'))
    # a faint lighter band of far terraces and darker scrub lines on the plateau
    for sp in SP(1):
        x0, y0, x1, y1 = bbox(sp)
        out.append(P(sp, 'url(#gMesa)'))
        # caprock cliff: lit honey band (hazed), gullies; the left flank in shade
        capL = min(p[0] for p in sp if p[1] < y0 + 1.5)
        capR = max(p[0] for p in sp if p[1] < y0 + 1.5)
        out.append(P(clip(sp, x0, y0, x1, y0 + 3.4), haze('#c3ae8f', 0.5)))
        out.append(P(clip(sp, x0, y0 + 2.6, x1, y0 + 3.4), haze('#98897a', 0.5), 0.6))
        xx = capL + 1
        while xx < capR - 1 and x0 < 270:
            out.append(R(xx, y0 + 0.9, xx + 0.35, y0 + rnd.uniform(2.2, 3.2), haze('#9f8f7c', 0.5), 0.7))
            xx += rnd.uniform(1.5, 3.5)
        left = [p for p in sp if p[0] <= capL + 0.01]
        out.append(P(left + [(capL + 1.5, y0 + 3.4), (capL + 3.5, y1)], haze('#8e8a86', 0.45), 0.45))
        # scrub on the talus
        for i in range(int((x1 - x0) / 2.2) if x0 < 270 else 0):
            sx = rnd.uniform(x0 + 3, x1 - 3)
            sy = rnd.uniform(y0 + 4.5, y1 - 0.8)
            if inside_poly(sx, sy, sp):
                out.append(R(sx, sy, sx + rnd.uniform(0.5, 1.1), sy + 0.45, haze('#7f8064', 0.45), 0.7))


def distant_row(out, d, xa, xb, rnd, k, ground):
    """Hazed houses and low apartment blocks of the outskirts, their tops following the outline."""
    sp = subpaths(d)[0]
    top = top_of(sp, 150)
    items = []
    x = xa
    while x < xb:
        w = rnd.uniform(5, 11) if rnd.random() < 0.7 else rnd.uniform(11, 17)
        ys = [top(x + w * t) for t in (0.1, 0.5, 0.9)]
        t = min(ys) if min(ys) < 900 else ground - 4
        it = Item((x, t - 1, x + w, ground))
        wall = haze(wchoice(rnd, WALLS), k)
        it.add(0, R(x, t, x + w, ground, wall))
        it.add(1, R(x, t, x + 0.4, ground, '#4a3626', 0.18))
        if w > 11 or rnd.random() < 0.3:     # flat-roofed block with a stair box
            it.add(1, R(x, t, x + w, t + 0.35, haze(mul(wchoice(rnd, WALLS), 1.04), k)))
            yy = t + 1.0
            while yy < ground - 1.5:
                for i in range(int(w / 2.2)):
                    wx = x + 0.9 + i * 2.2
                    if wx < 276:
                        it.add(2, R(wx, yy, wx + 0.9, yy + 1.3, haze(WIN, k)))
                yy += 3.0
        else:                                 # low hipped tile roof
            rc = haze(rnd.choice(ROOFS), k)
            it.add(3, P([(x - 0.3, t + 1.3), (x + 1.4, t), (x + w - 1.4, t), (x + w + 0.3, t + 1.3)], rc))
            it.add(3, P([(x - 0.3, t + 1.3), (x + 1.4, t), (x + 1.6, t + 1.3)], '#2a160e', 0.25))
            yy = t + 2.3
            while yy < ground - 1.5:
                for i in range(max(1, int(w / 2.8))):
                    wx = x + 1.0 + i * 2.8
                    if wx < 276:
                        it.add(2, R(wx, yy, wx + 0.9, yy + 1.4, haze(WIN, k)))
                yy += 3.0
        items.append(it)
        x += w + rnd.uniform(-0.5, 0.8)
    o, _ = layered(items)
    out.extend(o)




def vega_left(out, rnd, top):
    """In front of the outskirts, left of the hill: the huerta, with peach orchards and olive groves in rows, a line
    of trees along an irrigation ditch, hazed a little."""
    xs = [x * 1.0 for x in range(-5, 100)]
    edge = [(x, max(133.8, top(x))) for x in xs if top(x) > 133.3]
    out.append(P([(-5, 141.8)] + edge + [(edge[-1][0], 141.8)], haze('#97996c', 0.12), prec=1))
    for ya, yb, c in ((135.2, 136.4, '#a8a37a'), (137.6, 138.6, '#b1a67c')):
        pts = [(x, max(ya, top(x))) for x, _ in edge if top(x) < yb - 0.2]
        if pts:
            out.append(P([(-5, yb)] + pts + [(pts[-1][0], yb)], haze(c, 0.12), prec=1))
    # rows of fruit trees (fresh green) and olives (grey-green), smaller further back
    for row_y, c in ((134.6, '#7c8656'), (135.9, '#6f7a52'), (137.2, '#7c8a50'), (138.9, '#6c7a4b'), (140.6, '#75844e')):
        x = -4 + rnd.uniform(0, 2)
        r = 0.55 + (row_y - 134) * 0.09
        while x < 96:
            if top(x) > row_y + 0.2:
                out.append(P(blob(x, row_y, r, r * 0.68, rnd, 5), haze(c, 0.1), prec=1))
            x += rnd.uniform(2.2, 3.0) * (1 + (row_y - 134) * 0.05)
    # the dry slope at the foot of the hill: terraces (dry-stone walls) with olive and almond trees
    for i in range(9):
        y = 125.6 + i * 1.5
        pts = [(x, y + 0.08 * math.sin(x * 0.3)) for x in range(40, 100, 3) if top(x) < y - 0.3]
        if len(pts) < 2:
            continue
        out.append(R(pts[0][0] + 1, y, pts[-1][0], y + 0.28, '#94805f', 0.55))
        for x, yy in pts[1:-1]:
            if rnd.random() < 0.5:
                out.append(P(blob(x + rnd.uniform(-1, 1), y - 0.45, 0.75, 0.55, rnd, 5), '#77804f', prec=1))


def hill(out, rnd, cover):
    sp = SP(38)[0]
    out.append(P(sp, 'url(#gHillE)'))
    top = top_of(sp, 141)
    # the open west slope: sandstone and clay in terraces, with olive and almond trees
    for i in range(22):
        y = 104 + i * 1.6 + rnd.uniform(-0.2, 0.2)
        xs = [x for x in range(84, 160, 2) if top(x) < y - 1.2]
        if len(xs) < 2:
            continue
        xa, xb = xs[0] + 1.5, min(152, xs[-1])
        out.append(R(xa, y, xb, y + 0.26, rnd.choice(['#98805f', '#a08867']), 0.5))
        out.append(R(xa, y - 0.3, xb, y, '#cbb18a', 0.35))
        x = xa + rnd.uniform(0, 2)
        while x < xb - 1:
            if rnd.random() < 0.45:
                out.append(P(blob(x, y - 0.5, 0.8, 0.6, rnd, 5), '#717b4c', prec=1))
            x += rnd.uniform(2.4, 3.6)
    # the left flank turns away from the sun a little
    left = [p for p in sp if p[0] < 190 and p[1] < 141][::3]
    out.append(P(left + [(190, 141)], DARK, 0.07, prec=1))

    # the pine wood: a dense dark mass over the slopes (reaching the skyline on the flanks, so the outline's bumps
    # read as crowns), a rocky band left bare under the castle walls, the lower west slope left open
    def wtop(x):
        t = top(x)
        if t > 900 or x < 116:
            return None
        if 184 < x < 264:
            t = max(t, 93.2 + 0.7 * math.sin(x * 0.61) + 0.5 * math.sin(x * 1.7))
        if x < 150:
            t += (150 - x) * 0.32
        return t
    xs = [116 + i * 1.3 for i in range(int((386 - 116) / 1.3) + 1)]
    pts = [(x, wtop(x) + rnd.uniform(-0.25, 0.35)) for x in xs if wtop(x) is not None]
    out.append(P(pts + [(pts[-1][0], 136), (pts[0][0], 136)], WOOD, prec=1))
    rows = []
    y = min(p[1] for p in pts) - 0.2
    while y < 133:
        row = []
        x = 114 + rnd.uniform(0, 3)
        while x < 388:
            rx, ry = rnd.uniform(2.2, 3.0), rnd.uniform(1.55, 2.05)
            cx, cy = x, y + rnd.uniform(-0.5, 0.5)
            x += rx * 2 * rnd.uniform(0.9, 1.12)
            wt = wtop(cx)
            if wt is None or cy < wt + 0.5 or cy > wt + 60:
                continue
            if cover(cx - rx, cy - ry, cx + rx, cy + ry):
                continue
            if cx > 276 and cy > wt + 2.5 and rnd.random() < (0.6 if cx < 296 else 0.8):   # behind the timeline
                continue
            row.append((cx, cy, rx, ry))
        rows.append(row)
        y += rnd.uniform(2.1, 2.5)
    crown_rows(out, rows, rnd, PINE_MID, PINE_LIT, PINE_TOP, 0.62, 0.08)
    # scattered pines and shrubs on the open west slope and in the rocky band under the walls
    lone = []
    for i in range(46):
        cx = rnd.uniform(96, 262)
        t = top(cx)
        wt = wtop(cx)
        lo = t + 1.0
        hi = wt if wt is not None else t + 30
        if hi - lo < 1:
            continue
        cy = rnd.uniform(lo, hi)
        if 186 < cx < 262 and cy < 89.8:
            continue
        r = rnd.uniform(0.6, 1.2) if rnd.random() < 0.7 else rnd.uniform(1.4, 2.1)
        if not cover(cx - r, cy - r, cx + r, cy + r):
            lone.append((cx, cy, r, r * 0.75))
    lone.sort(key=lambda t: t[1])
    for cx, cy, rx, ry in lone:
        out.append(P(blob(cx, cy, rx, ry, rnd, 6, 0.1), WOOD, prec=1))
    for cx, cy, rx, ry in lone:
        out.append(P(blob(cx + rx * 0.25, cy - ry * 0.3, rx * 0.55, ry * 0.5, rnd, 5), PINE_LIT, prec=1))
    # cypresses at the edge of the wood and in gardens
    for cx in (109, 121, 133, 268, 279, 297, 312, 329):
        t = wtop(cx) or top(cx)
        base = t + rnd.uniform(6, 11)
        h = rnd.uniform(6, 8.5)
        if not cover(cx - 0.8, base - h, cx + 0.8, base):
            cypress(out, cx, base, h)
    # (the night drawing's rock ledges are left out: in daylight the band under the walls reads as earth and scrub)
    # scrub on the rocky band under the walls
    for i in range(40):
        cx = rnd.uniform(188, 262)
        t = top(cx)
        cy = rnd.uniform(t + 1.2, 94.5)
        if cy > t + 0.8:
            out.append(P(blob(cx, cy, rnd.uniform(0.4, 0.8), 0.4, rnd, 5), rnd.choice(['#6b7449', '#5d6740']), prec=1))
    return len(rows)
def castle(out):
    walls = SP(41)
    # upper terrace wall and the main curtain wall on the hill, with cubos and sloping buttresses
    out.append(P(walls[0], K['wall']))
    out.append(P(walls[1], 'url(#gKWallD)'))
    # ashlar courses and weathering, very faint
    for y in (81.0, 82.6, 84.2, 85.8):
        out.append(R(192.4, y, 255.6, y + 0.18, '#8a6f55', 0.18))
    for sp in walls[2:6]:           # buttresses: the right face lit, left edge in shade (from the night's shadows)
        out.append(P(sp, '#cdae86'))
    for sp in walls[6:]:            # cubos
        x0, y0, x1, y1 = bbox(sp)
        out.append(P(sp, '#c9a981'))
        out.append(R(x0, y0, x0 + 1.0, y1, '#8f7357', 0.55))
    for i, sp in enumerate(SP(42)):  # shadows: buttress left faces, string course, slits, the gate
        x0, y0, x1, y1 = bbox(sp)
        if (x1 - x0) < 0.7 and (y1 - y0) < 1.5:
            out.append(P(sp, K['dark']))
        elif (y1 - y0) < 1.2:
            out.append(P(sp, '#8f7357', 0.6))
        elif abs(x0 - 222.2) < 0.1:
            out.append(P(sp, K['door']))
        else:
            out.append(P(sp, '#9a7d5e'))
    for sp in SP(43):                # light coping on the wall tops
        out.append(P(sp, K['cope']))
    # the keep (Torre del Homenaje) behind the palace, and the chapel with its octagonal stone spire
    keep = SP(44)[0]
    kx0, ky0, kx1, ky1 = bbox(keep)
    out.append(P(keep, K['back']))
    out.append(R(kx0, ky0, kx1, ky0 + 0.45, K['cope']))
    out.append(R(kx0 + 0.4, ky0 + 1.8, kx1 - 0.4, ky0 + 2.1, '#8f7357', 0.5))
    for i in (45, 46, 47):
        out.append(P(SP(i)[0], K['win']))
    ch = SP(48)
    out.append(P(ch[0], '#b69670'))                           # chapel wall, its gable side
    out.append(P([(229, 58.4), (233.6, 56.8), (233.6, 57.6), (229, 59.2)], K['roof']))
    sx0, sy0, sx1, sy1 = bbox(ch[1])
    out.append(P(ch[1], K['lit2']))
    out.append(P(clip(ch[1], sx0, sy0, 236.8, 56.4), '#a3866a'))    # spire facets: left in shade
    out.append(P(clip(ch[1], 238.6, sy0, sx1, 56.4), '#cbb08c'))
    out.append(R(sx0 - 0.2, 56.1, sx1 + 0.2, 56.6, K['cope']))
    out.append(R(234.9, 58.6, 235.6, 60.6, K['win']))
    out.append(R(237.9, 58.6, 238.6, 60.6, K['win']))
    out.append(P(ch[2], K['iron']))
    # palace roof
    roof = SP(49)[0]
    out.append(P(roof, K['roof']))
    out.append(R(207.5, 59.2, 239.5, 59.8, K['roofS']))
    # palace front and the corner towers
    fr = SP(50)
    out.append(P(fr[0], K['lit']))
    out.append(P(fr[1], K['cope']))
    out.append(R(206.3, 59.8, 240.7, 60.3, '#7a5f48', 0.45))      # shadow under the eaves
    tw = SP(51)
    for j in (0, 2):
        x0, y0, x1, y1 = bbox(tw[j])
        out.append(P(tw[j], K['lit']))
        out.append(P(tw[j + 1], K['cope']))
        out.append(R(x0, y0 + 0.45, x1, y0 + 0.85, '#7a5f48', 0.4))
    out.append(R(239.9, 59.8, 240.7, 75.0, '#8a6e52', 0.4))         # the right tower's shadow on the front
    for y in (62.6, 65.9, 69.4):                                     # string courses between the floors
        out.append(R(206.3, y, 240.7, y + 0.22, '#dcc49e', 0.7))
    # tower pyramids: left half in shade, finials
    tr = SP(52)
    for j in (0, 3):
        pts = tr[j]
        apex = min(pts, key=lambda p: p[1])
        out.append(P(pts, K['roof']))
        out.append(P([pts[0], apex, (apex[0], max(p[1] for p in pts))], K['roofS']))
        out.append(R(min(p[0] for p in pts), max(p[1] for p in pts) - 0.3, max(p[0] for p in pts),
                     max(p[1] for p in pts), '#7a4636'))
        out.append(P(tr[j + 1], '#6b5a4c'))
        out.append(P(tr[j + 2], '#8a7766'))
    # windows: main floor with balconies, the gallery of small arches under the eaves
    portal = [(220.7, 75.0), (220.7, 69.1), (221.4, 68.4), (225.6, 68.4), (226.3, 69.1), (226.3, 75.0)]
    out.append(P(portal, '#d9bd93'))
    out.append(R(221.0, 68.0, 226.0, 68.5, '#cfb185'))
    for i in range(53, 128):
        if ELS[i][0] != 'rect':
            continue
        x0, y0, x1, y1 = RECT(i)
        if x1 - x0 < 0.7:
            out.append(R(x0, y0, x1, y1, K['gal']))
            continue
        out.append(R(x0, y0, x1, y1, K['win']))
        if abs(y0 - 70.2) < 0.05 or abs(y0 - 70.4) < 0.05:     # main floor: balconies
            out.append(R(x0 - 0.3, y1 - 0.9, x1 + 0.3, y1 - 0.75, K['iron'], 0.85))
            out.append(R(x0 - 0.3, y1, x1 + 0.3, y1 + 0.3, K['cope']))
            out.append(R(x0 - 0.3, y1 + 0.3, x1 + 0.3, y1 + 0.5, '#7a5f48', 0.5))
        else:
            out.append(R(x0 - 0.12, y1, x1 + 0.12, y1 + 0.2, K['cope']))
    out.append(P(SP(109)[0], K["door"]))


# The measured drawing ended the churches at y 124.5 (Colegiata) and 130 (Carmen), above the roofs of the front row
# (130.5-132.7): the slope houses behind showed under them, as if the churches stood on their roofs. The Colegiata is
# lowered as one piece by COL_DY (in both drawings, as a translated group), so its base hides behind the front row
# without stretching it, and both churches' walls go on down behind the houses to y 136 (COL_FOOT before lowering).
FOOT = 136.0
COL_DY = 6.5
COL_FOOT = FOOT - COL_DY


def foot(out, i, fill, top, to=FOOT):
    """Continue element i's walls straight down from its base (top) to the street (to), behind the front row."""
    pts = SP(i)[0]
    xs = [x for x, y in pts if y >= top - 0.05]
    if xs:
        out.append(R(min(xs), top - 0.05, max(xs), to, fill))


def colegiata(out):
    # the walls down to the street, behind the front row of houses
    foot(out, 713, C['side'], 124.5, COL_FOOT)
    foot(out, 730, C['lit2'], 124.5, COL_FOOT)
    foot(out, 724, C['lit'], 124.5, COL_FOOT)
    foot(out, 727, C['lit'], 124.5, COL_FOOT)
    foot(out, 721, C['lit'], 124.5, COL_FOOT)
    foot(out, 722, C['recess'], 124.5, COL_FOOT)
    out.append(R(177.95, 124.4, 179.65, COL_FOOT, C['deep']))                           # the door goes on down
    # nave: the long hall church, its side wall seen at an angle (a little less lit), buttresses, chapels
    nave = SP(713)[0]
    out.append(P(nave, C['side']))
    for bx in (155.2, 160.4, 165.6):
        out.append(R(bx, 100.2, bx + 1.5, COL_FOOT, C['lit2']))
        out.append(R(bx - 0.5, 100.2, bx, COL_FOOT, C['shade'], 0.6))
    out.append(R(152, 103.5, 155, 104.1, C['roofS']))
    for wx in (157.6, 162.8, 167.5):
        out.append(P([(wx, 104.2), (wx, 102.4), (wx + 0.5, 101.8), (wx + 1.0, 102.4), (wx + 1.0, 104.2)], C['win']))
    out.append(R(152, 112.6, 170, 113.1, C['light'], 0.7))
    out.append(R(152, 113.1, 170, 113.4, C['shade'], 0.5))
    roof = SP(714)[0]
    out.append(P(roof, C['roof']))
    out.append(P([(154.5, 100.2), (157.5, 95), (158.1, 95), (155.4, 100.2)], C['roofS']))
    out.append(R(155.4, 99.6, 170, 100.2, C['roofS']))
    out.append(R(157.6, 95, 169, 95.35, C['roofL']))
    # octagonal drum: facets, windows, cornice
    drum = SP(715)[0]
    out.append(P(drum, C['lit2']))
    out.append(R(156.4, 88.2, 159.4, 97.5, C['shade']))
    out.append(R(163.8, 88.2, 166.8, 97.5, C['lit']))
    out.append(R(155.9, 87.4, 167.3, 88.2, C['light']))
    out.append(R(156.4, 88.2, 166.8, 88.6, C['shade'], 0.6))
    for i in (719, 720):
        out.append(P(SP(i)[0], C['win']))
    # the cupola in blue-and-white glazed tiles (zigzag courses), its left side turning away from the sun
    dome = SP(716)[0]
    dx0, dy0, dx1, dy1 = bbox(dome)
    out.append(P(dome, C['tileW']))
    cx = (dx0 + dx1) / 2
    for (ya, yb, per) in ((86.6, 87.6, 1.25), (84.5, 85.5, 1.15), (82.4, 83.3, 1.0)):
        # a zigzag band: blue triangles pointing up between ya and yb, clipped to the dome
        x = dx0 - 1
        while x < dx1 + 1:
            tri = [(x, yb), (x + per / 2, ya), (x + per, yb)]
            c = clip(tri, dx0, dy0, dx1, dy1)
            c = [p for p in c]
            if len(c) >= 3 and all(inside_poly(p[0], p[1] - 0.05, dome) or abs(p[1] - yb) < 0.01 for p in c):
                out.append(P(c, C['tileB']))
            x += per
        band = clip(dome, dx0, yb, dx1, yb + 0.35)
        out.append(P(band, C['tileB']))
    out.append(P(clip(dome, dx0, dy0, dx1, 81.6), C['tileB']))
    out.append(P(clip(dome, dx0, dy0, cx - 1.6, dy1), '#1d2a44', 0.22))
    out.append(P(clip(dome, cx + 2.6, dy0, dx1, dy1), '#ffffff', 0.12))
    lan = SP(717)
    out.append(P(lan[0], C['lit2']))
    lx0, ly0, lx1, ly1 = bbox(lan[0])
    out.append(P(clip(lan[0], lx0, ly0, (lx0 + lx1) / 2 - 0.4, ly1), C['shade']))
    out.append(R(160.9, 77.4, 161.3, 79.2, C['win']))
    out.append(R(161.8, 77.4, 162.2, 79.2, C['win']))
    for sp in lan[1:]:
        out.append(P(sp, C['iron']))
    # the twin baroque towers: square shafts, octagonal belfries, stone bell caps; the main front between them
    for ti, ops in ((724, (725, 726)), (727, (728, 729))):
        sp = SP(ti)
        t = sp[0]
        x0, y0, x1, y1 = bbox(t)
        xc = (x0 + x1) / 2
        out.append(P(t, C['lit']))
        out.append(P(clip(t, x0, 79.1, x0 + (x1 - x0) * 0.3, 92.15), C['shade']))     # belfry and cap, left facet
        out.append(P(clip(t, xc - 0.25, 79.1, xc + 0.05, 86.8), C['lit2']))
        out.append(P(clip(t, x0, 76.8, xc, 79.25), C['shade']))
        out.append(R(x0 + 0.4, 92.1, x1 - 0.4, 92.9, C['light']))
        out.append(R(x0, 92.9, x1, 93.3, C['shade'], 0.5))
        out.append(R(x0 + 0.5, 86.8, x1 - 0.5, 87.5, C['light']))
        out.append(R(x0 + 0.4, 108.2, x1 - 0.4, 108.7, C['light'], 0.8))
        out.append(P(sp[1], C['iron']))
        for o in ops:
            out.append(P(SP(o)[0], C['win']))
        out.append(R(x0 + 2.2, 101.0, x1 - 2.2, 103.2, C['win']))
        out.append(R(x0 + 1.9, 103.2, x1 - 1.9, 103.5, C['light']))
    front = SP(721)[0]
    fx0, fy0, fx1, fy1 = bbox(front)
    out.append(P(front, C['lit']))
    out.append(R(fx0, 96.0, fx1, 96.5, C['light']))
    out.append(R(fx0, 96.5, fx1, 96.8, C['shade'], 0.5))
    # the great recessed arch with the retablo portal inside
    arch = SP(722)[0]
    out.append(P(arch, C['recess']))
    out.append(P(clip(arch, 175.7, 103.9, 176.4, 124.5), C['lit2']))               # left reveal catches the sun
    out.append(P(clip(arch, 181.1, 103.9, 181.9, 124.5), '#8c6e4b'))
    out.append(R(175.7, 124.4, 176.4, COL_FOOT, C['lit2']))
    out.append(R(181.1, 124.4, 181.9, COL_FOOT, '#8c6e4b'))
    out.append(R(176.5, 111.6, 181.1, 112.3, C['light']))                           # entablature
    for cx_ in (176.7, 177.4, 180.1, 180.8):                                       # columns
        out.append(R(cx_, 112.3, cx_ + 0.42, COL_FOOT, C['light']))
    out.append(P([(177.9, 111.6), (177.9, 107.6), (178.8, 106.6), (179.7, 107.6), (179.7, 111.6)], '#7d6244'))
    out.append(P([(178.45, 111.2), (178.4, 108.6), (178.8, 107.9), (179.2, 108.6), (179.15, 111.2)], C['light']))
    out.append(R(177.0, 106.0, 180.6, 106.5, C['light'], 0.8))
    out.append(P([(177.95, 124.5), (177.95, 120.4), (178.8, 119.5), (179.65, 120.4), (179.65, 124.5)], C['deep']))
    ocu = SP(723)[0]
    out.append(P(ocu, C['win']))
    out.append(R(fx0 + 0.6, 101.4, fx1 - 0.6, 101.8, C['light'], 0.8))
    # the Gothic bell tower: honey ashlar, string courses, paired openings, corner turret and iron bell cage
    gt = SP(730)[0]
    gx0, gy0, gx1, gy1 = bbox(gt)
    out.append(P(gt, C['lit2']))
    out.append(P(clip(gt, gx0, gy0, 145.6, 79.6), C['shade']))   # the corner turret's left side
    out.append(R(143.1, 79.5, 154.5, 80.0, C['light']))
    out.append(R(143.0, 80.0, 154.5, 80.4, C['shade'], 0.5))
    for y in (93.2, 109.6):
        out.append(R(142.65, y, 154.85, y + 0.7, C['light']))
        out.append(R(143.0, y + 0.7, 154.5, y + 1.0, C['shade'], 0.5))
    for sp in SP(731):
        out.append(P(sp, C['iron']))
    for i in (732, 733, 734):
        out.append(P(SP(i)[0], C['win']))


def carmen(out):
    # the walls down to the street, behind the front row of houses
    foot(out, 735, CA['shade'], 130)
    foot(out, 736, CA['lit'], 130)
    foot(out, 737, CA['lit'], 130)
    side = SP(735)[0]
    out.append(P(side, CA['shade']))
    out.append(R(242.9, 124.5, 247.5, FOOT, '#8a6c4b', 0.5))
    front = SP(736)[0]
    out.append(P(front, CA['lit']))
    out.append(R(247.25, 123.0, 259.75, FOOT, CA['grime'], 0.7))
    # gable cornice
    out.append(P([(247.0, 106.4), (253.5, 102.0), (260.0, 104.1), (260.0, 104.6), (253.5, 102.5), (247.0, 106.9)],
                 CA['light']))
    # baroque portal: Solomonic columns, niche with the Virgin, oculus
    out.append(P([(249.2, FOOT), (249.2, 119.4), (250.2, 118.6), (253.3, 118.6), (254.3, 119.4), (254.3, FOOT)], CA['light']))
    out.append(P([(251.2, 118.6), (251.2, 116.3), (251.75, 115.7), (252.3, 116.3), (252.3, 118.6)], '#7f6446'))
    out.append(R(251.55, 116.4, 251.95, 118.4, CA['light']))
    for i in (742,):
        out.append(P(SP(i)[0], '#4a3a2c'))
    oc = SP(741)[0]
    out.append(P(oc, CA['win']))
    tw = SP(737)[0]
    x0, y0, x1, y1 = bbox(tw)
    out.append(P(tw, CA['lit']))
    out.append(P(clip(tw, x0, 85.3, x0 + 2.4, 97.2), CA['shade']))      # octagonal belfry, left facet
    out.append(P(clip(tw, x0, 83.0, 263.5, 88.4), CA['shade']))         # cupola, left half
    out.append(R(258.1, 97.1, 268.9, 98.0, CA['light']))
    out.append(R(258.5, 98.0, 268.5, 98.4, '#7f6446', 0.5))
    out.append(R(258.1, 113.0, 268.9, 113.75, CA['light']))
    out.append(R(259.4, 88.4, 267.6, 89.25, CA['light']))
    out.append(R(258.5, 124.0, 268.5, FOOT, CA['grime'], 0.6))
    for i in (738, 739, 740):
        for sp in SP(i):
            out.append(P(sp, CA['win']))




def river_and_huerta(out, rnd):
    """The Guadalope in front of the town: stone embankment, green water, poplars, willows and reeds on the near
    bank, then the huerta."""
    # far bank: the embankment wall under the front houses, a grassy bank to the left and right
    out.append(R(-6, 139.4, 392, 141.6, '#87905a'))
    out.append(P([(90, 141.6), (93, 139.0), (316, 139.0), (320, 141.6)], '#b9a07c'))
    out.append(R(93, 139.0, 316, 139.35, '#d0b993'))
    out.append(R(91, 140.9, 319, 141.6, '#8f7b60'))
    x = 96
    while x < 314:
        out.append(R(x, 139.35, x + 0.14, 140.9, '#9c8467', 0.6))
        x += rnd.uniform(4, 9)
    # the water, the reflections of the bank and the town, glints
    out.append(R(-6, 141.4, 392, 147.6, 'url(#gRiverD)'))
    for i in range(22):
        x = round(rnd.uniform(-4, 300), 1)
        w = round(rnd.uniform(2, 8), 1)
        out.append(R(x, 141.6, x + w, 141.6 + round(rnd.uniform(0.6, 1.5), 1), '#a29a7e', 0.3))
    for i in range(20):
        x = rnd.uniform(-4, 380)
        y = rnd.uniform(143.0, 146.4)
        w = rnd.uniform(2, 9)
        out.append(R(x, y, x + w, y + 0.22, '#e6efec', 0.45))
    # near bank and the huerta below it (under the daily forecast: kept calm and dark)
    out.append(R(-6, 147.2, 392, 176, 'url(#gHuerta)'))
    for i in range(8):
        y = 152 + i * 2.8
        out.append(R(-6, y, 392, y + 0.5, '#46512f', 0.5))
    # riparian wood along the near bank: willows, white poplars and tamarisks in dome-shaped clumps of varied size,
    # gaps where the water and the reeds show; slender poplars (chopos) in small groups
    BASE = 148.7
    PAL = [('#4a5c31', '#627641', '#7f9152'),     # willow
           ('#4f6136', '#6c8150', '#8fa271'),     # white poplar, silvery green
           ('#4d5b34', '#66764a', '#839160')]     # tamarisk, grey-green
    clumps = []
    x = -8 + rnd.uniform(0, 4)
    while x < 392:
        w = rnd.uniform(4, 9) if rnd.random() < 0.45 else rnd.uniform(9, 22)
        clumps.append((x, x + w))
        x += w + (rnd.uniform(3, 10) if rnd.random() < 0.5 else rnd.uniform(-1.5, 0.5))
    for xa, xb in clumps:
        domes = []
        xx = xa
        while xx < xb:
            hw = rnd.uniform(1.8, 4.2)
            domes.append((xx + hw * 0.8, hw, rnd.uniform(1.8, 5.2)))
            xx += hw * rnd.uniform(0.9, 1.5)

        def ht(x, domes=domes):
            return max([0.0] + [hh * math.sqrt(max(0.0, 1 - ((x - hx) / hw) ** 2)) for hx, hw, hh in domes])
        x0 = min(hx - hw for hx, hw, hh in domes)
        x1 = max(hx + hw for hx, hw, hh in domes)
        xs = [x0 + i * 0.8 for i in range(int((x1 - x0) / 0.8) + 1)] + [x1]
        sh, md, lt = rnd.choice(PAL) if x0 < 276 else PAL[0]
        out.append(P([(x0, BASE)] + [(xq, BASE - ht(xq)) for xq in xs] + [(x1, BASE)], sh, prec=1))
        rows = [[], []]
        for hx, hw, hh in domes:
            n = max(1, int(hw / 1.8))
            for i in range(n):
                cx = hx - hw * 0.65 + (i + 0.5) * hw * 1.3 / n + rnd.uniform(-0.3, 0.3)
                r = rnd.uniform(1.2, 1.9)
                if x0 > 276 and rnd.random() < 0.5:
                    continue
                rows[0].append((cx, BASE - ht(cx) + r * 0.55, r, r * 0.68))
                if hh > 3.2 and rnd.random() < 0.6:
                    rows[1].append((cx + rnd.uniform(-0.8, 0.8), BASE - ht(cx) + r * 0.55 + 2.0, r * 0.9, r * 0.6))
        crown_rows(out, rows, rnd, md, lt, None, 0.75, 0, 7)
    # poplars: slender and ragged, lit on the right; the tallest about 12 m (kept low so the town still shows)
    groups = []
    x = rnd.uniform(2, 14)
    while x < 392:
        groups.append(x)
        x += rnd.uniform(34, 70)
    pops = []
    for gx in groups:
        for j in range(rnd.choice([2, 2, 3])):
            px = gx + j * rnd.uniform(1.8, 2.8)
            base = rnd.uniform(147.8, 148.6)
            h = rnd.uniform(8.0, 12.0)
            pops.append((px, base, h, h * rnd.uniform(0.22, 0.27)))
    pops.sort(key=lambda p: p[1])
    for px, base, h, w in pops:
        side = [(0.0, 1.0), (0.18, 0.48), (0.35, 0.52), (0.55, 0.47), (0.72, 0.36), (0.86, 0.22), (1.0, 0.0)]
        left = [(px - w * f * rnd.uniform(0.85, 1.1), base - 1.0 - (h - 1.0) * t) for t, f in side]
        right = [(px + w * f * rnd.uniform(0.85, 1.1), base - 1.0 - (h - 1.0) * t) for t, f in side]
        pts = left + right[::-1][1:]
        out.append(P(pts, POPLAR[0], prec=1))
        lit = [(px, base - h * 0.96)] + [(px + w * f * 0.85, base - 1.0 - (h - 1.0) * t) for t, f in side[::-1][1:-1]] + \
              [(px + w * 0.1, base - h * 0.3)]
        out.append(P(lit, POPLAR[1], prec=1))
        out.append(P([(px + w * 0.1, base - h * 0.82), (px + w * 0.32, base - h * 0.66), (px + w * 0.4, base - h * 0.42),
                      (px + w * 0.15, base - h * 0.5)], POPLAR[2], prec=1))
    # the near bank: grass and reeds hiding the feet of the trees
    pts = [(-6, 150.2)]
    x = -6
    while x < 393:
        pts.append((x, 148.3 + rnd.uniform(-0.35, 0.35)))
        x += rnd.uniform(0.8, 1.6)
    pts.append((393, 150.2))
    out.append(P(pts, '#56653a', prec=1))
    x = -4
    while x < 390:
        if rnd.random() < 0.55:
            for j in range(3):
                xx = x + rnd.uniform(-0.6, 0.6)
                hh = rnd.uniform(1.6, 3.2)
                out.append(R(xx, 148.9 - hh, xx + 0.16, 149.0, '#a3a06a'))
            out.append(P(blob(x + 0.2, 148.9 - hh * 0.9, 0.5, 0.25, rnd, 4), '#b5ab7a', prec=1))
        x += rnd.uniform(5, 12)

# ------------------------------------------------------------------ build
def build():
    rnd = random.Random(SEED)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<!-- Alcaniz (day, painted): Colegiata de Santa Maria la Mayor, Castillo de los Calatravos (Parador) on Pui '
           'Pinos, Iglesia del Carmen; from the Guadalope vega. Generated by tools/daypaint/alcaniz.py -->',
           '<defs>%s</defs>' % DEFS]
    # houses of the slope and of the front row, from the night svg (body box + roof)
    raw, cur = [], None
    for i, (t, a) in enumerate(ELS):
        if t != 'path' or not (138 <= i <= 653 or 743 <= i <= 774):
            continue
        pts = subpaths(attr(a, 'd'))[0]
        if attr(a, 'fill') != '#25222a':
            cur = [bbox(pts), None, i]
            raw.append(cur)
        else:
            cur[1] = pts
    hs = []
    for box, roof, idx in raw:
        h = house_from_night(box, roof)
        h['idx'] = idx
        hs.append(h)
    slope = trim_rows([h for h in hs if h['idx'] < 700])
    fronts = trim_rows([h for h in hs if h['idx'] > 700])
    # opaque boxes, with the index they are drawn at: to skip hidden windows and trees
    opaque = [((h['x0'], h['y0'], h['x1'], h['y1']), h['idx']) for h in slope + fronts]
    for i in (713, 721, 724, 727, 730, 735, 736, 737):
        x0, y0, x1, y1 = bbox(SP(i)[0])
        y0 = {724: 93, 727: 93, 737: 98, 730: 82, 736: 106.3}.get(i, y0)
        dy = COL_DY if i < 735 else 0                     # the Colegiata is drawn lowered
        opaque.append(((x0, y0 + dy, x1, y1 + dy), i))
    opaque.append(((-6, 139.0, 392, 176), 900))

    def coverer(after):
        boxes = [b for b, i in opaque if i > after]

        def cov(x0, y0, x1, y1):
            for b in boxes:
                if b[0] <= x0 and b[1] <= y0 and b[2] >= x1 and b[3] >= y1:
                    return True
            return False
        return cov
    # sky side to front
    far_and_mesas(out, rnd)
    out.append(PD(D(2), 'url(#gMidL)'))
    distant_row(out, D(2), -5, 74, rnd, 0.3, 139)
    out.append(PD(D(3), haze('#a49478', 0.3)))
    distant_row(out, D(3), 300, 388, rnd, 0.2, 128)     # behind the timeline: kept simple
    nrows = hill(out, rnd, coverer(137))
    vega_left(out, rnd, top_of(SP(38)[0], 141))
    castle(out)
    nl = town(out, slope, rnd, 0.02, lambda h: coverer(h['idx']))
    out.append('<g transform="translate(0,%g)">' % COL_DY)
    colegiata(out)
    out.append('</g>')
    carmen(out)
    town(out, fronts, rnd, 0.0, lambda h: coverer(h['idx']), front=True)
    river_and_huerta(out, rnd)
    out.append('</svg>')
    open(OUT, 'w').write('\n'.join(s for s in out if s))
    print('ok', OUT, 'wood rows', nrows, 'town layers', nl, 'houses', len(slope), len(fronts), file=sys.stderr)


build()
