#!/usr/bin/env python3
"""Barcelona's painted day skyline (assets/skylines/barcelona_day.svg), drawn from photos of the real place.

Seen from the sea, looking north-west over the city: the Sagrada Familia (2026, the Tower of Jesus Christ with its
cross) as the hero, the Collserola ridge behind with the Torre de Collserola and the Sagrat Cor on Tibidabo, Montjuic
with its castle on the left, the Mirador de Colom at the port, Casa Batllo among the Eixample roofs and Torre Glories.

Keeps the measured outlines of the old day SVG (the Sagrada, the ridges, Montjuic, Colom, Glories, the Tibidabo
landmarks) and repaints them in their real materials; rebuilds the city from references:
  * the basilica: the older, darker, brown-grey Nativity towers (right), the grey-beige Passion towers (left), the
    pale new stone of the central towers with their diamond lattice, the white glazed cross of the Tower of Jesus
    Christ, the glass star of the Tower of Mary, the white Evangelist symbols, the red / gold / white Venetian
    mosaic pinnacles and the pale nave with its gables and coloured fruit pinnacles
  * the Eixample: 6-8 storey blocks (OSM: building:levels 6-8) in cream, ochre, sandstone and pale rose, with rows
    of French windows and iron balconies, flat roof terraces with stair houses, chamfered corners (xamfrans) and
    the occasional modernista corner turret; Casa Batllo with its trencadis facade and dragon roof
  * the waterfront: Port Vell with the yacht masts under Colom, then Barceloneta's 4-6 storey houses, the Passeig
    Maritim with its palms and the beach, and the sea
Real proportions at the hero's scale (1 m ~ 0.55 dp): an Eixample storey is ~1.5 dp, a waterfront storey ~1.7 dp.

Light: the view looks north-west, so the sun stands behind the viewer and to the left over most of the day (south-
east in the morning, south at noon, south-west in the afternoon). Fronts facing the sea are lit, left-facing walls
are the brightest, right-facing walls are in shade; round towers are lit from the left with the terminator about
three quarters across (sun ~60 degrees left of the view axis, the early afternoon).

usage: git show d069112:assets/skylines/barcelona_day.svg > /var/tmp/barcelona_grey.svg   (the grey day SVG it was painted from)
       tools/daypaint/barcelona.py /var/tmp/barcelona_grey.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/barcelona_day.svg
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


def subpaths(d):
    return [[(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sp)]
            for sp in re.findall(r'M[^M]*', d)]


def hexrgb(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def rgbhex(c):
    # snapped to steps of 6: neighbouring tints share a colour and pack into one path (invisible difference)
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(v / 6.0) * 6))) for v in c)


def mix(a, b, t):
    a, b = hexrgb(a), hexrgb(b)
    return rgbhex([a[i] + (b[i] - a[i]) * t for i in range(3)])


def mul(a, k):
    return rgbhex([v * k for v in hexrgb(a)])


HAZE = '#b9c7d4'      # the air at the horizon on a clear day


def haze(c, k):
    return mix(c, HAZE, k)


def R(x0, y0, x1, y1, fill, op=None):
    """A rect; small ones (windows, openings) snap to 0.05 dp, which keeps the packed file small."""
    if x1 - x0 <= 0.01 or y1 - y0 <= 0.01:
        return ''
    if x1 - x0 < 2 and y1 - y0 < 2:
        x0, y0 = round(x0 * 20) / 20, round(y0 * 20) / 20
        x1, y1 = max(x0 + 0.05, round(x1 * 20) / 20), max(y0 + 0.05, round(y1 * 20) / 20)
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"%s/>' % (x0, y0, x1 - x0, y1 - y0, fill, o)


def rdp(pts, tol):
    """Ramer-Douglas-Peucker on an open chain."""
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
    return rdp(pts[:bi + 1], tol)[:-1] + rdp(pts[bi:], tol)


def simplify(pts, tol=0.035):
    if len(pts) <= 8:
        return pts
    i = max(range(len(pts)), key=lambda j: (pts[j][0] - pts[0][0]) ** 2 + (pts[j][1] - pts[0][1]) ** 2)
    return rdp(pts[:i + 1], tol)[:-1] + rdp(pts[i:] + [pts[0]], tol)[:-1]


def P(pts, fill, op=None):
    o = ' opacity="%.2f"' % op if op is not None else ''
    if len(pts) < 3:
        return ''
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if max(xs) - min(xs) < 3 and max(ys) - min(ys) < 3:      # small details snap to 0.05 dp
        pts = [(round(x * 20) / 20, round(y * 20) / 20) for x, y in pts]
    pts = simplify(pts)
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join('%.2f,%.2f' % p for p in pts), fill, o)


def E(cx, cy, rx, ry, fill, op=None, n=None):
    """An ellipse as a small polygon, so that svgpack can merge it with its colour."""
    n = n or (8 if max(rx, ry) > 1.6 else 6)
    return P([(cx + rx * math.cos(2 * math.pi * (j + 0.5) / n), cy + ry * math.sin(2 * math.pi * (j + 0.5) / n))
              for j in range(n)], fill, op)


def PD(d, fill, op=None):
    sp = subpaths(d)
    if len(sp) == 1 and re.fullmatch(r'[ML\d.,\s-]+Z?', d.strip()):
        return P(sp[0], fill, op)
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<path d="%s" fill="%s"%s/>' % (d, fill, o)


# ------------------------------------------------------------------ outline geometry
def span(pts, y):
    """(left, right) of a polygon on the scanline y, or None."""
    xs = []
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        if (ay <= y < by) or (by <= y < ay):
            xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
    if len(xs) < 2:
        return None
    return min(xs), max(xs)


def band(pts, y0, y1, f0, f1, step=None):
    """The part of a round form between the width fractions f0..f1 (0 = left edge) for y in [y0, y1]. The outlines
    are polygons, so sampling just above and below each vertex is exact."""
    ys = {y0 + 1e-4, y1 - 1e-4}
    n = len(pts)
    for i, p in enumerate(pts):
        if y0 < p[1] < y1:
            if abs(pts[i - 1][1] - p[1]) < 1e-6 or abs(pts[(i + 1) % n][1] - p[1]) < 1e-6:
                ys.update((p[1] - 1e-4, p[1] + 1e-4))       # a step: sample both sides
            else:
                ys.add(p[1])
    if step:
        y = y0
        while y < y1:
            ys.add(y)
            y += step
    left, right = [], []
    for y in sorted(ys):
        s = span(pts, y)
        if not s:
            continue
        l, r = s
        left.append((l + (r - l) * f0, y))
        right.append((l + (r - l) * f1, y))
    if len(left) < 2:
        return []
    return left + right[::-1]


def bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


# ------------------------------------------------------------------ occlusion: skip details nobody can see
# Small details (windows, openings) behind nearer layers are not drawn, to keep the file within its budget.
FRONT = [999.0] * 4000          # the skyline of everything nearer, per 0.1 dp from x = -6
OCC = []                        # outlines of nearer shapes (the basilica's towers, Colom)


def front_add(x0, x1, top):
    for i in range(max(0, int((x0 + 6) * 10) + 1), min(4000, int((x1 + 6) * 10))):
        FRONT[i] = min(FRONT[i], top)


def front_at(x):
    i = int(round((x + 6) * 10))
    return FRONT[i] if 0 <= i < 4000 else 999.0


def inside(pts, x, y):
    c = False
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        if (ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay):
            c = not c
    return c


def hidden(x0, y0, x1, y1, occ=None):
    if y0 >= max(front_at(x0), front_at(x1), front_at((x0 + x1) / 2)):
        return True
    for pts in (OCC if occ is None else occ):
        if all(inside(pts, x, y) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))):
            return True
    return False


def area_hidden(x0, y0, x1, y1, step=0.3):
    """True when every sample point of the box is behind a nearer layer (front skyline or an outline)."""
    nx, ny = max(2, int((x1 - x0) / step) + 1), max(2, int((y1 - y0) / step) + 1)
    for a in range(nx):
        x = x0 + (x1 - x0) * a / (nx - 1)
        f = front_at(x)
        for b in range(ny):
            y = y0 + (y1 - y0) * b / (ny - 1)
            if y >= f:
                continue
            if not any(inside(pts, x, y) for pts in OCC):
                return False
    return True


def envelope(d):
    """over(a, b) -> (mean top, highest top) of an outline's top edge over [a, b]."""
    pts = [p for p in subpaths(d)[0] if p[1] < 159]

    def at(x):
        best = 999
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if min(ax, bx) - 1e-6 <= x <= max(ax, bx) + 1e-6:
                y = min(ay, by) if abs(bx - ax) < 1e-6 else ay + (by - ay) * (x - ax) / (bx - ax)
                best = min(best, y)
        return best

    def over(a, b, n=10):
        ys = [at(a + (b - a) * i / n) for i in range(n + 1)]
        return sum(ys) / len(ys), min(ys)
    over.at = at
    return over


# ------------------------------------------------------------------ the Sagrada Familia
# stone: (bright lit, lit, shade, opening on the lit side, opening in shade); photos 2024-26 (see credits)
PASSION = ('#cbc1b1', '#aba192', '#7a7168', '#463e38', '#342e2a')     # 1954-76, grey-beige, austere
NATIVITY = ('#ad9a7f', '#8f7f69', '#5e5349', '#382e27', '#2a231e')    # 1894-1930, weathered brown-grey
NEW = ('#e1d4b9', '#c9bba0', '#958a76', '#5c5043', '#463d34')         # 2010s-2026 central towers, pale warm
NAVE = ('#e6dcc7', '#cfc4ad', '#9e9481', '#4a4c58', '#3b3d47')        # the nave walls and gables, pale cream
SAG_K = 0.07                                                          # ~5 km of air
F_HALF, F_SHADE = 0.40, 0.72          # width fractions: bright | lit | shade (sun ~60 deg left of the view axis)

MOSAIC_NAT = ['#d9a73c', '#b73a2b', '#efe9dc', '#4d8452', '#e0b94e']   # gold, red, white, green (Nativity)
MOSAIC_PAS = ['#efe6d8', '#c44b3d', '#d7ad4c', '#e9c9b5', '#b0362c']   # cream-white, red, gold, pink (Passion)


def hz(c):
    return haze(c, SAG_K)


def round_form(g, pts, pal, y0, y1, f_shade=F_SHADE):
    """A round tower (or part) between y0 and y1: bright left, lit middle, crisp shade on the right."""
    g.append(P(band(pts, y0, y1, 0, 1), hz(pal[1])))
    b = band(pts, y0, y1, 0.04, F_HALF)
    if b:
        g.append(P(b, hz(pal[0])))
    b = band(pts, y0, y1, f_shade, 1.0)
    if b:
        g.append(P(b, hz(pal[2])))


def cyl_x(l, r, th):
    return (l + r) / 2 + (r - l) / 2 * math.sin(th)


def opening(g, pts, y, th, w, h, pal, shape='rect'):
    """An opening on a round form at angle th (0 = facing us), foreshortened by cos(th)."""
    s = span(pts, y)
    if not s:
        return
    l, r = s
    x = cyl_x(l, r, th)
    ww = w * max(0.25, math.cos(th))
    f = (x - l) / max(0.01, r - l)
    c = hz(pal[3] if f < F_SHADE else pal[4])
    if hidden(x - ww / 2, y, x + ww / 2, y + h):
        return
    if shape == 'rect':
        g.append(R(x - ww / 2, y, x + ww / 2, y + h, c))
    elif shape == 'arch':                  # tall slot windows (their pointed heads are below a pixel)
        g.append(R(x - ww / 2, y, x + ww / 2, y + h, c))
    elif shape in ('diamond', 'tri'):     # too small to show their shape: a narrow mark, lighter at the foot
        g.append(R(x - ww * 0.35, y, x + ww * 0.35, y + h, c))


def bell_tower(g, i_body, i_fin, i_cap, pal, mosaic, rnd):
    """One of the twelve apostles' bell towers: louvred honeycomb spire, tall slots below, mosaic pinnacle."""
    pts = subpaths(D(i_body))[0]
    x0, ytop, x1, ybot = bbox(pts)
    fin = subpaths(D(i_fin))[0]
    fx0, fy0, fx1, fy1 = bbox(fin)
    cap = subpaths(D(i_cap))[0]
    cx0, cy0, cx1, cy1 = bbox(cap)
    y_mos = fy1 + 4.2                     # the mosaic pinnacle runs ~25 m down from the disc
    y_lou = y_mos + (134 - y_mos) * 0.43  # louvred honeycomb above, tall slot windows below
    # stone body
    round_form(g, pts, pal, y_mos - 0.6, 136.5)
    # louvres: a dense ladder of small openings, rows staggered
    y = y_mos + 0.9
    row = 0
    while y < y_lou - 0.6:
        n = 5
        for k in range(n):
            th = (-0.92 + 1.84 * k / (n - 1)) * (1 if row % 2 == 0 else 0.9) + (0.17 if row % 2 else 0)
            if abs(th) < 1.25:
                opening(g, pts, y, th, 0.52, 0.42, pal)
        y += 1.1
        row += 1
    # the "Sanctus" band where the spire meets the shaft
    b = band(pts, y_lou - 0.2, y_lou + 0.45, 0.06, 0.94)
    if b:
        g.append(P(b, hz(mix(pal[1], '#c99a52', 0.45))))
    # tall slot windows in tiers
    y = y_lou + 1.0
    while y < 131:
        for th in (-1.05, -0.36, 0.36, 1.05):
            opening(g, pts, y, th, 0.5, 2.3, pal, 'arch')
        y += 3.4
    # the mosaic pinnacle: shaft and bulb in chevrons, a disc ringed with white balls and the cross on top
    base, red, white, gold, acc = mosaic
    shaft = band(pts, fy1 - 0.2, y_mos, 0, 1, 0.4)
    g.append(P(shaft, hz(base)))
    yy = fy1 + 0.3
    while yy < y_mos - 0.4:           # chevrons of red diamonds and white letters
        s = span(pts, yy)
        if s:
            l, r = s
            cx = l + (r - l) * 0.38
            g.append(P([(cx, yy), (cx + 0.35, yy + 0.55), (cx, yy + 1.1), (cx - 0.35, yy + 0.55)], hz(red)))
            g.append(R(l + (r - l) * 0.68, yy + 0.25, l + (r - l) * 0.8, yy + 0.75, hz(white)))
        yy += 1.35
    b = band(pts, fy1 - 0.2, y_mos, F_SHADE - 0.05, 1.0, 0.4)
    if b:
        g.append(P(b, hz(mul(base, 0.7)), 0.85))
    g.append(P(fin, hz(base)))
    g.append(P(band(fin, fy0, fy1, 0.55, 1.0, 0.4), hz(mul(base, 0.78))))
    g.append(P([((fx0 + fx1) / 2 - 0.45, fy0 + 1.1), ((fx0 + fx1) / 2, fy0 + 0.4), ((fx0 + fx1) / 2 + 0.45, fy0 + 1.1),
                ((fx0 + fx1) / 2, fy0 + 2.0)], hz(red)))
    g.append(R(fx0 + 0.45, fy0 + 2.4, fx0 + 0.95, fy0 + 3.1, hz(white)))
    g.append(R((fx0 + fx1) / 2 + 0.1, fy0 + 3.0, (fx0 + fx1) / 2 + 0.6, fy0 + 3.7, hz(acc)))
    # neck between bulb and disc (part of the body outline), the disc and the cross
    neck = band(pts, cy1 - 0.1, fy0 + 0.05, 0, 1, 0.3)
    if neck:
        g.append(P(neck, hz(gold)))
    mx = (cx0 + cx1) / 2
    g.append(P(cap, hz(red)))
    for k in range(7):                  # the ring of white balls
        a = math.pi * (k / 6.0)
        g.append(E(mx - math.cos(a) * (cx1 - cx0) * 0.55, (cy0 + cy1) / 2 - math.sin(a) * 0.28 + 0.1, 0.17, 0.17, hz(white)))
    cross = [p for p in pts if p[1] < cy0 - 0.05]
    if len(cross) > 2:
        g.append(P(cross, hz(gold)))


def central_tower(g, i_body, pal, y_lat0, y_lat1, rnd, tri=False):
    pts = subpaths(D(i_body))[0]
    x0, ytop, x1, ybot = bbox(pts)
    round_form(g, pts, pal, ytop, ybot)
    # the regular lattice of diamond (or, on the Tower of Jesus Christ, triangular) openings
    y = y_lat0
    row = 0
    while y < min(y_lat1, 131):
        s = span(pts, y)
        if s:
            w = s[1] - s[0]
            n = max(3, int(w / 1.25))
            for k in range(n):
                th = -1.2 + 2.4 * (k + (0.5 if row % 2 else 0)) / n
                if abs(th) < 1.3:
                    opening(g, pts, y, th, 0.55, 0.85, pal, 'tri' if tri else 'diamond')
        y += 1.45
        row += 1
    return pts


def white_piece(g, pts, lit='#f2efe8', shade='#c3c1bc'):
    x0, y0, x1, y1 = bbox(pts)
    g.append(P(pts, hz(lit)))
    b = band(pts, y0, y1, 0.6, 1.0, 0.3)
    if b:
        g.append(P(b, hz(shade)))


def star(g, pts):
    """The Tower of Mary's twelve-pointed star of glass and steel: lit facets left, shaded facets right."""
    x0, y0, x1, y1 = bbox(pts)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    g.append(P(pts, hz('#e9f2ee')))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if (a[0] + b[0]) / 2 > cx + 0.05 or (a[1] + b[1]) / 2 > cy + 0.4:
            g.append(P([(cx, cy), a, b], hz('#9fbab6')))


def jesus_cross(g, pts):
    """The cross of white glazed ceramic and glass: faceted arms, lit from the left, dark glass panes."""
    x0, y0, x1, y1 = bbox(pts)        # stem 216.79-219.21, arms 214.29-221.71 at 43.53-46.06
    sx0, sx1 = 216.79, 219.21
    ay0, ay1 = 43.53, 46.06
    lit, mid, shade, glass = hz('#f5f3ee'), hz('#dcdad4'), hz('#aeb0b2'), hz('#3e4d66')
    g.append(P(pts, mid))
    g.append(R(sx0, y0, sx0 + (sx1 - sx0) * 0.5, y1, lit))                      # stem: lit left face
    g.append(R(x0, ay0, sx1, ay0 + (ay1 - ay0) * 0.5, lit))                     # arms: lit upper faces
    g.append(R(sx0 + (sx1 - sx0) * 0.72, y0, sx1, y1, shade))                    # stem: shaded right face
    g.append(R(sx1, ay0 + (ay1 - ay0) * 0.55, x1, ay1, shade))                   # right arm underside
    g.append(R(x0, ay0 + (ay1 - ay0) * 0.7, sx0, ay1, mul(mid, 0.9)))            # left arm underside
    # the faceted, diamond-pointed ends
    g.append(P([(x0, ay0), (x0 - 0.35, (ay0 + ay1) / 2), (x0, ay1)], lit))
    g.append(P([(x1, ay0), (x1 + 0.35, (ay0 + ay1) / 2), (x1, ay1)], shade))
    g.append(P([(sx0, y0), ((sx0 + sx1) / 2, y0 - 0.4), (sx1, y0)], lit))
    # the dark glass panes along the arms and the stem
    g.append(P([(x0 + 0.5, ay0 + 0.45), (sx0 - 0.25, ay0 + 0.45), (sx0 - 0.25, ay0 + 0.95), (x0 + 0.9, ay0 + 0.95)], glass))
    g.append(P([(sx1 + 0.25, ay0 + 0.45), (x1 - 0.5, ay0 + 0.45), (x1 - 0.9, ay0 + 0.95), (sx1 + 0.25, ay0 + 0.95)], glass))
    g.append(P([((sx0 + sx1) / 2 - 0.35, ay1 + 0.5), ((sx0 + sx1) / 2 + 0.35, ay1 + 0.5), ((sx0 + sx1) / 2, y1 - 0.6)], glass))
    g.append(P([((sx0 + sx1) / 2 - 0.3, y0 + 0.6), ((sx0 + sx1) / 2 + 0.3, y0 + 0.6), ((sx0 + sx1) / 2, ay0 - 0.4)], glass))


def sagrada(rnd):
    g = []
    # Nativity facade behind its towers: the portals in shade, the green cypress of the Portal of Charity on top
    nat = subpaths(D(11))[0]
    g.append(P(nat, hz(NATIVITY[2])))
    cyp = band(nat, 100.9, 112.0, 0, 1, 0.5)
    g.append(P(cyp, hz('#4f6a45')))
    g.append(P(band(nat, 100.9, 112.0, 0, 0.45, 0.5), hz('#6f8a5b')))
    for y in (103.5, 106.2, 108.8):
        g.append(E(232.75, y, 0.22, 0.18, hz('#eeeee8')))
    # Passion facade (hidden behind its four towers but for slivers): the white pediment and the dark portico
    pas = subpaths(D(31))[0]
    g.append(P(pas, hz(mul(PASSION[2], 0.8))))
    g.append(P(band(pas, 113.8, 117.4, 0, 1, 0.5), hz('#e6e2da')))

    towers = {
        12: (13, 14, NATIVITY, MOSAIC_NAT), 19: (20, 21, NATIVITY, MOSAIC_NAT), 27: (28, 29, NATIVITY, MOSAIC_NAT),
        44: (45, 46, NATIVITY, MOSAIC_NAT),
        36: (37, 38, PASSION, MOSAIC_PAS), 52: (53, 54, PASSION, MOSAIC_PAS), 67: (68, 69, PASSION, MOSAIC_PAS),
        71: (72, 73, PASSION, MOSAIC_PAS),
    }
    evangelists = {32: (33, 34), 23: (24, 25), 48: (49, 50), 56: (57, 58)}
    solids = [i for i in range(11, 75) if i in towers or i in evangelists or i in (16, 40, 60)]
    for i in range(11, 75):              # the old drawing order is the depth order
        OCC[:] = [subpaths(D(j))[0] for j in solids if j > i]
        if i in towers:
            f, c, pal, mos = towers[i]
            bell_tower(g, i, f, c, pal, mos, rnd)
        elif i in evangelists:
            top, sym = evangelists[i]
            pts = central_tower(g, i, NEW, 71.6, 113.6, rnd)
            # wheat-ear mosaic under the crown: green and gold
            b = band(pts, 70.4, 76.5, 0.05, 0.95, 0.5)
            g.append(P(b, hz('#c6b78c')))
            g.append(P(band(pts, 70.4, 76.5, F_SHADE, 0.95), hz('#8a7f61')))
            # the crown: the white glazed symbol (ox, eagle, angel, lion) with its wings on a gilded ring
            tp = subpaths(D(top))[0]
            white_piece(g, tp)
            g.append(P(band(tp, 68.0, 69.4, 0, 1, 0.3), hz('#d4a33a')))
            g.append(P(band(tp, 68.0, 69.4, 0.62, 1, 0.3), hz('#9b7429')))
            g.append(P(band(tp, 69.4, 70.6, 0, 1, 0.3), hz('#a8a272')))
            white_piece(g, subpaths(D(sym))[0])
        elif i == 16:                     # Tower of the Virgin Mary
            pts = central_tower(g, 16, NEW, 70.5, 108, rnd)
            g.append(P(band(pts, 62.7, 66.2, 0, 1, 0.3), hz('#d4e4ea')))      # blue-white glass neck
            g.append(P(band(pts, 62.7, 66.2, 0.62, 1, 0.3), hz('#93a9b3')))
            g.append(P(band(pts, 66.2, 70.2, 0, 1, 0.4), hz('#d4b25e')))      # golden tiles
            g.append(P(band(pts, 66.2, 70.2, 0.66, 1, 0.4), hz('#9b8040')))
            star(g, subpaths(D(17))[0])
        elif i == 40:                     # Tower of Jesus Christ
            pts = subpaths(D(40))[0]
            body = [p for p in pts if p[1] >= 50.0]
            round_form(g, body, NEW, 50.07, 108.1)
            y = 61.5
            row = 0
            while y < 108:
                s = span(body, y)
                if s:
                    n = max(4, int((s[1] - s[0]) / 1.3))
                    for k in range(n):
                        th = -1.25 + 2.5 * (k + (0.5 if row % 2 else 0)) / n
                        if abs(th) < 1.32:
                            opening(g, body, y, th, 0.7, 0.9, NEW, 'tri')
                y += 1.45
                row += 1
            # the lettered top: "Dominus Altissimus" in white tesserae up the ribs, a stone ring, the white neck
            top = subpaths(D(41))[0]
            g.append(P(top, hz('#b8a98c')))
            g.append(P(band(top, 50.07, 60.25, 0.62, 1, 0.3), hz('#7d725f')))
            for k, y in enumerate([51.6, 52.6, 53.6, 54.6, 55.6, 58.4, 59.4]):
                s = span(top, y)
                if s:
                    for f in (0.22, 0.48):
                        xx = s[0] + (s[1] - s[0]) * f
                        g.append(R(xx - 0.16, y, xx + 0.16, y + 0.55, hz('#f1eee6')))
            g.append(P(band(top, 56.62, 57.72, 0, 1, 0.3), hz('#d6cbb2')))
            g.append(P(band(top, 56.62, 57.72, 0.66, 1, 0.3), hz('#968b77')))
            g.append(R(216.9, 49.3, 219.1, 50.4, hz('#ece9e2')))
            jesus_cross(g, subpaths(D(42))[0])
        elif i == 60:
            g.extend(nave(rnd))
    OCC[:] = []
    return g


def nave(rnd):
    """The nave seen past the transept: pale, lacy stone; tall pointed gables with the coloured fruit baskets of
    Venetian glass between them, pairs of lancets, rose windows and the cloister arcade below."""
    g = []
    pts = subpaths(D(60))[0]
    g.append(P(pts, hz(NAVE[1])))
    peaks = [(205.07, 107.39), (211.12, 102.55), (217.18, 100.45), (223.22, 101.07), (229.28, 104.41)]
    fruits = [(208.1, 104.19), (214.15, 100.72), (220.2, 99.98), (226.25, 101.96), (231.75, 106.13)]
    glass, glassS = hz('#3e4456'), hz('#2f3443')
    for px, py in peaks:
        # the gable: lit left slope, a shaded right slope, a deep pointed niche with a lancet pair and an oculus
        g.append(P([(px - 3.0, 111.0), (px, py + 0.2), (px + 0.35, py + 0.9), (px - 2.1, 111.0)], hz(NAVE[0])))
        g.append(P([(px + 3.0, 111.0), (px, py + 0.2), (px - 0.35, py + 0.9), (px + 2.1, 111.0)], hz(NAVE[2])))
        g.append(P([(px - 1.7, 111.0), (px - 1.7, 108.6), (px, py + 2.4), (px + 1.7, 108.6), (px + 1.7, 111.0)], hz(mix(NAVE[1], NAVE[2], 0.55))))
        g.append(E(px, py + 3.9, 0.5, 0.5, glass))
        for dx in (-0.75, 0.35):
            g.append(P([(px + dx, 111.0), (px + dx, 108.8), (px + dx + 0.2, 108.3), (px + dx + 0.4, 108.8), (px + dx + 0.4, 111.0)], glass))
    # the fruit baskets: Venetian glass in orange, red, yellow, green and purple, on slender shafts
    fc = ['#d8902f', '#b8342d', '#e3c149', '#5f8f4a', '#7c4a78', '#e7e1d2']
    for fx, fy in fruits:
        g.append(R(fx - 0.18, fy + 1.3, fx + 0.18, 111.0, hz(NAVE[0])))
        g.append(R(fx + 0.05, fy + 1.3, fx + 0.18, 111.0, hz(NAVE[2])))
        for kk in range(5):
            a = kk * 1.25 + rnd.uniform(-0.3, 0.3)
            g.append(E(fx + math.cos(a) * 0.3, fy + 0.65 + math.sin(a) * 0.42, 0.27, 0.27, hz(fc[(kk + int(fx)) % 6]), n=5))
        g.append(E(fx, fy + 0.25, 0.22, 0.22, hz(fc[5]), n=5))
    # cornice, then bays between buttresses: lancets, rose windows, the arcade
    g.append(R(204.0, 110.8, 232.8, 111.3, hz(NAVE[0])))
    g.append(R(204.0, 111.3, 232.8, 111.6, hz(NAVE[2])))
    g.append(R(204.0, 118.0, 232.8, 118.3, hz(NAVE[0])))
    g.append(R(204.0, 123.5, 232.8, 123.8, hz(NAVE[0])))
    for k in range(5):
        bx = 205.07 + k * 6.05
        for dx in (-1.6, -0.5, 0.6):
            g.append(P([(bx + dx, 117.4), (bx + dx, 113.4), (bx + dx + 0.45, 112.6), (bx + dx + 0.9, 113.4), (bx + dx + 0.9, 117.4)],
                       glass if dx < 0.5 else glassS))
        g.append(E(bx, 120.9, 1.9, 1.9, hz(mul(NAVE[1], 0.9)), n=10))
        g.append(E(bx, 120.9, 1.55, 1.55, glass, n=10))
        g.append(E(bx, 120.9, 0.5, 0.5, hz(NAVE[0]), n=6))
        for a in range(8):
            aa = a * math.pi / 4
            g.append(R(bx + math.cos(aa) * 1.0 - 0.12, 120.9 + math.sin(aa) * 1.0 - 0.12,
                       bx + math.cos(aa) * 1.0 + 0.12, 120.9 + math.sin(aa) * 1.0 + 0.12, hz('#9aa2b4')))
        for dx in (-2.0, -0.6, 0.8):
            g.append(P([(bx + dx, 129.5), (bx + dx, 125.4), (bx + dx + 0.6, 124.5), (bx + dx + 1.2, 125.4), (bx + dx + 1.2, 129.5)], glassS))
        # the buttress between bays: a pale shaft with its shaded right side
        px = bx + 3.02
        if px < 232.5:
            g.append(R(px - 0.35, 111.6, px + 0.35, 131, hz(NAVE[0])))
            g.append(R(px + 0.1, 111.6, px + 0.35, 131, hz(NAVE[2])))
    return g


# ------------------------------------------------------------------ hills, ridge and the far city
def ridge_far(rnd):
    """Collserola: a forested ridge 8-10 km away, blue-grey in the haze, the upper city climbing its foot."""
    g = []
    d = D(0)
    pts = subpaths(d)[0]
    g.append(PD(d, 'url(#gRidge)'))
    over = envelope(d)
    # the forest a touch darker just under the crest, and shallow ravines running down from it
    top = [(x * 3.0, over.at(x * 3.0)) for x in range(-2, 130)]
    g.append(P([(x, t + 0.25) for x, t in top] + [(x, t + 2.6 + 0.8 * math.sin(x * 0.21)) for x, t in top][::-1], '#93a5af'))
    # Sarria, Sant Gervasi, Vallvidrera: pale villas and blocks on the lower slopes
    for _ in range(110):
        x = rnd.uniform(-4, 384)
        t = over.at(x)
        y = rnd.uniform(max(t + 2.5, 121.5), 127.5)
        w = rnd.uniform(0.5, 1.6)
        h = rnd.uniform(0.35, 0.8)
        c = rnd.choice(['#bcc4c8', '#c1c6c6', '#b6bec4', '#c4c6c2'])
        g.append(R(x, y, x + w, y + h, c))
    return g


def tibidabo():
    """Torre de Collserola (288 m, concrete shaft, steel mast) and the Sagrat Cor (stone, bronze Christ)."""
    g = []
    k = 0.42
    tw = subpaths(D(2))[0]
    g.append(P(tw, haze('#a4abb0', k)))
    g.append(P(band(tw, 83.8, 113.8, 0.55, 1, 0.5), haze('#7d868e', k)))
    g.append(R(144.1, 100.6, 147.9, 101.1, haze('#d7d9d8', k)))     # the decks of the platform, white
    g.append(R(144.5, 101.8, 147.5, 102.3, haze('#d7d9d8', k)))
    g.append(R(144.5, 102.9, 147.5, 103.4, haze('#d7d9d8', k)))
    g.append(R(145.86, 84.0, 146.14, 91.9, haze('#c9533f', k)))     # the red and white mast tip
    g.append(R(145.86, 86.0, 146.14, 87.6, haze('#e6e6e2', k)))
    sc = subpaths(D(3))[0]
    g.append(P(sc, haze('#b3ada2', k)))
    g.append(P(band(sc, 98.5, 110.4, 0.58, 1, 0.4), haze('#8c877e', k)))
    g.append(R(163.95, 98.6, 164.45, 101.2, haze('#7c6c55', k)))     # the bronze Christ
    return g


def city_band(rnd):
    """The city climbing towards Collserola behind the Eixample (Gracia, Sant Gervasi, Horta and the green turons):
    a carpet of pale houses, hazier the higher and farther they stand."""
    g = []
    d = D(1)
    g.append(PD(d, 'url(#gBand)'))
    over = envelope(d)
    walls = ['#e8e0cf', '#efe9dc', '#dcc9a8', '#e4d5bb', '#d7b99c', '#f1eee6', '#cfae8f']
    for r, k in ((1, 0.5), (0, 0.4)):
        x = -4 + rnd.uniform(0, 2)
        while x < 384:
            w = rnd.uniform(1.4, 3.6) if r == 0 else rnd.uniform(2.5, 5.5)
            top = over.at(x + w / 2) - r * 1.7 + rnd.uniform(-0.5, 1.2)
            c = rnd.choice(walls)
            g.append(R(x, top, x + w, 131, haze(c, k)))
            if r == 0:
                g.append(R(x + w * 0.7, top, x + w, 131, haze(mul(c, 0.84), k)))
            if r == 0 and w > 2.2 and rnd.random() < 0.6:
                g.append(R(x + 0.35, top + 0.8, x + w * 0.62, top + 1.05, haze('#5d6068', k + 0.05)))
            x += w + (rnd.uniform(0.4, 1.4) if rnd.random() < 0.18 else 0)
    # parks and the green turons among the houses (Park Guell, the Putxet, the Rovira): hazy tree clumps
    for cx, wd in ((20, 9), (66, 12), (121, 7), (171, 10), (272, 8), (318, 11), (352, 7)):
        for j in range(int(wd * 1.3)):
            x = cx + rnd.uniform(-wd / 2, wd / 2)
            t = over.at(x)
            g.append(E(x, t + rnd.uniform(-0.6, 0.9), rnd.uniform(0.8, 1.5), rnd.uniform(0.5, 0.8),
                       haze(rnd.choice(['#5b7253', '#667d5c', '#536a4d']), 0.5)))
    return g


def montjuic(rnd):
    """Montjuic: pine woods and gardens, the pale rock of the old quarries above the port, the castle on top."""
    g = []
    d = D(4)
    pts = subpaths(d)[0]
    k = 0.2
    g.append(PD(d, haze('#5f7650', k)))
    over = envelope(d)
    # the sunlit left slope and the steep right face in shade
    g.append(P([(-4, 125.6), (28.6, 117.2), (37.2, 117.2), (30, 124), (14, 131), (-4, 134)], haze('#6c8558', k)))
    g.append(P([(37.2, 118.2), (40.5, 120.3), (43.5, 124.64), (46.5, 130.76), (49.5, 135.77), (53, 138.9),
                (47, 139), (42, 132), (38, 125)], haze('#4f6244', k)))
    # the quarry cliffs and the cactus gardens above the port: pale ochre rock
    for (x0, y0, x1, y1) in ((38.6, 121.4, 41.6, 123.6), (41.4, 125.8, 44.4, 128.4), (36.0, 123.9, 38.6, 125.4)):
        g.append(P([(x0, y1), (x0 + 0.5, y0 + 0.6), (x0 + 1.4, y0), (x1 - 0.6, y0 + 0.3), (x1, y1 - 0.4),
                    (x1 - 0.8, y1)], haze('#b7a37f', k)))
        g.append(P([(x0 + 0.6, y1 - 0.1), (x0 + 1.5, y0 + 0.9), (x1 - 0.5, y0 + 1.1), (x1 - 0.9, y1 - 0.2)], haze('#988561', k)))
    # pines: rounded crowns in two greens over the whole hill
    for _ in range(130):
        x = rnd.uniform(-4, 50)
        t = over.at(x)
        if t > 137:
            continue
        y = rnd.uniform(t + 0.4, min(t + 10, 138))
        lit = x < 31
        c = rnd.choice(['#5d7649', '#647d4f', '#566e44']) if lit else rnd.choice(['#4b5f40', '#506640', '#47593c'])
        g.append(E(x, y, rnd.uniform(0.6, 1.2), rnd.uniform(0.35, 0.6), haze(c, k)))
        if lit and rnd.random() < 0.5:
            g.append(E(x - 0.25, y - 0.2, 0.45, 0.25, haze('#728b5a', k)))
    # the castle: ochre sandstone bastions, the watchtower with its signal mast
    wall, wallS = haze('#c4a676', k), haze('#977e5c', k)
    g.append(P([(27.9, 118.6), (28.6, 117.1), (29.4, 116.8), (29.9, 117.25), (31.4, 117.05), (31.7, 116.55),
                (34.1, 116.55), (34.1, 117.1), (35.6, 116.95), (36.0, 116.5), (36.6, 116.9), (37.4, 118.6)], wall))
    g.append(P([(34.1, 117.1), (35.6, 116.95), (36.0, 116.5), (36.6, 116.9), (37.4, 118.6), (35.2, 118.6)], wallS))
    g.append(R(31.9, 115.6, 33.2, 116.6, wall))
    g.append(R(32.75, 115.6, 33.2, 116.6, wallS))
    g.append(R(32.5, 114.4, 32.62, 115.6, haze('#5b5550', k)))
    g.append(R(28.6, 118.0, 37.0, 118.4, haze('#7a6a52', k)))
    return g


def glories():
    """Torre Glories (144 m): glass louvres over a skin of coloured panels, red at the foot to blue and silver
    higher up; a cylinder lit from the left, the glass dome on top."""
    g = []
    pts = subpaths(D(5))[0]
    k = 0.12
    g.append(PD(D(5), 'url(#gGlo)'))
    sh = band(pts, 83, 133, 0.7, 1.0, 0.5)
    g.append(P(sh, haze('#3f5470', k)))
    g.append(P(band(pts, 83, 133, 0.06, 0.36, 0.5), haze('#a9bfcf', k), 0.55))
    # the panel grid: rows of small lighter and darker panes
    rnd = random.Random(5)
    y = 86.0
    while y < 132.5:
        s = span(pts, y)
        if s:
            l, r = s
            n = int((r - l) / 0.9)
            for j in range(n):
                th = -1.35 + 2.7 * (j + 0.5) / n
                x = cyl_x(l, r, th)
                f = (x - l) / (r - l)
                if rnd.random() < 0.2:
                    base = '#bccbd8' if y < 108 else ('#a3b7cc' if y < 120 else '#b99aa0')
                    if f > 0.7:
                        base = mul(base, 0.6)
                    w = 0.5 * max(0.3, math.cos(th))
                    g.append(R(x - w / 2, y, x + w / 2, y + 0.42, haze(base, k)))
        y += 0.85
    g.append(P(band(pts, 83, 86.5, 0, 1, 0.3), haze('#8b98a6', k)))     # the dome: glass and steel
    g.append(P(band(pts, 83, 86.5, 0.6, 1, 0.3), haze('#5f6b78', k)))
    return g


# ------------------------------------------------------------------ the Eixample
EIX_WALL = ['#e9dcc3', '#e2cfae', '#d9c3a0', '#eee6d6', '#e6d2b8', '#d8b994', '#efe9de', '#dcc8ad', '#e3c9b4',
            '#c99b78', '#d8cdb9', '#e8d9c2', '#cfb592', '#b57b5c', '#f1ece2']
SHUT = ['#5e7a62', '#6b7f6d', '#7b5b45', '#8a7a63', '#4f6b5a']
ROOF_TILE = ['#b4664a', '#a95c44', '#bd7356']
WIN_D = '#3d3f47'


def eix_building(g, x, w, top, rnd, k, st, base=141.0, wall=None, corner=None, cut=133.8):
    """An Eixample house: rows of tall French windows with iron balconies and shutters, a cornice, a set-back
    attic floor and stair houses on the flat roof terrace. corner: 'L' or 'R' chamfered corner (xamfra).
    Windows below cut are hidden by the waterfront and not drawn."""
    wall = wall or rnd.choice(EIX_WALL)
    c = haze(wall, k)
    g.append(R(x, top, x + w, base, c))
    if corner == 'L':      # chamfer facing front-left: the brightest wall
        g.append(R(x, top, x + min(1.6, w * 0.3), base, haze(mul(wall, 1.07), k)))
    elif corner == 'R':    # chamfer facing front-right: in shade
        g.append(R(x + w - min(1.6, w * 0.3), top, x + w, base, haze(mul(wall, 0.76), k)))
    g.append(R(x - 0.15, top, x + w + 0.15, top + 0.32, haze(mul(wall, 1.05), k)))     # cornice and its shadow
    g.append(R(x, top + 0.32, x + w, top + 0.55, haze(mul(wall, 0.78), k)))
    r = rnd.random()
    if r < 0.45 and w > 4:   # the set-back attic floor (atic), lighter, with its own windows
        aw = w * rnd.uniform(0.55, 0.85)
        ax = x + rnd.uniform(0.2, w - aw - 0.2)
        ah = st * rnd.choice([0.9, 1.0, 1.0, 1.8])
        ac = rnd.choice(['#efebe3', wall, '#e8e2d6'])
        g.append(R(ax, top - ah, ax + aw, top, haze(ac, k)))
        g.append(R(ax + aw - 0.35, top - ah, ax + aw, top, haze(mul(ac, 0.78), k)))
        nn = max(1, int(aw / 1.5))
        for j in range(nn):
            wx = ax + (j + 0.3) * aw / nn
            g.append(R(wx, top - ah + 0.45, wx + 0.45, top - ah + 1.05, haze(WIN_D, k)))
        if rnd.random() < 0.3:      # a strip of tiled roof on the attic
            g.append(R(ax, top - ah - 0.35, ax + aw, top - ah, haze(rnd.choice(ROOF_TILE), k)))
    elif r < 0.8:            # a stair house and a water tank on the terrace
        bw = rnd.uniform(1.0, 2.0)
        bx = x + rnd.uniform(0.3, max(0.35, w - bw - 0.3))
        bh = rnd.uniform(0.9, 1.5)
        g.append(R(bx, top - bh, bx + bw, top, haze(mul(wall, 0.95), k)))
        g.append(R(bx + bw * 0.65, top - bh, bx + bw, top, haze(mul(wall, 0.78), k)))
        if rnd.random() < 0.5:
            tx = x + rnd.uniform(0.2, max(0.25, w - 0.9))
            g.append(R(tx, top - 0.7, tx + 0.7, top, haze('#d9d8d3', k)))
    g.append(R(x, top - 0.45, x + w, top - 0.3, haze(mul(wall, 0.9), k)))   # the balustrade
    bay = rnd.uniform(1.45, 1.8)
    n = max(1, int(w / bay))
    gap = w / n
    shut = rnd.choice(SHUT)
    full_balc = rnd.random() < 0.4
    balc = rnd.random() < 0.5
    y = top + 0.95
    while y < cut:
        for j in range(n):
            wx = x + gap * j + (gap - 0.55) / 2
            r1, r2 = rnd.random(), rnd.random()
            if hidden(wx - 0.2, y, wx + 0.75, y + 0.95):
                continue
            g.append(R(wx, y, wx + 0.55, y + 0.95, haze(WIN_D, k)))
            if x > 276:          # behind the timeline: windows only
                continue
            if r1 < 0.22:                # persianes: slatted shutters, half down or folded open
                if r2 < 0.6:
                    g.append(R(wx, y, wx + 0.55, y + (0.3 if r2 < 0.3 else 0.5), haze(shut, k)))
                else:
                    g.append(R(wx - 0.2, y, wx, y + 0.95, haze(shut, k)))
            if not full_balc and balc:
                g.append(R(wx - 0.18, y + 0.66, wx + 0.73, y + 0.76, haze('#3a3b40', k)))
        if full_balc and x <= 276 and not hidden(x, y + 0.66, x + w, y + 1.08):    # long balconies across the facade
            g.append(R(x + 0.15, y + 0.66, x + w - 0.15, y + 0.76, haze('#3a3b40', k)))
            g.append(R(x + 0.15, y + 0.95, x + w - 0.15, y + 1.08, haze(mul(wall, 0.74), k)))
        y += st
    return wall


def corner_turret(g, x, top, rnd, k, wall):
    """A modernista corner tower with a dome of glazed tiles."""
    tw = rnd.uniform(1.6, 2.2)
    th = rnd.uniform(1.8, 3.2)
    dome = rnd.choice(['#6b8f8a', '#8f5f4c', '#c9a65a', '#5d7686'])
    g.append(R(x, top - th, x + tw, top, haze(wall, k)))
    g.append(R(x + tw * 0.62, top - th, x + tw, top, haze(mul(wall, 0.78), k)))
    g.append(P([(x - 0.15, top - th), (x + tw / 2, top - th - tw * 0.75), (x + tw + 0.15, top - th)], haze(dome, k)))
    g.append(P([(x + tw / 2, top - th - tw * 0.75), (x + tw + 0.15, top - th), (x + tw * 0.55, top - th)], haze(mul(dome, 0.72), k)))
    g.append(R(x + tw / 2 - 0.06, top - th - tw * 0.75 - 0.7, x + tw / 2 + 0.06, top - th - tw * 0.75, haze('#4a4a4a', k)))


def batllo(g, k):
    """Casa Batllo and its neighbours on the Passeig de Gracia, at real size: Casa Amatller with its stepped
    gable, then Batllo: the trencadis facade of broken tiles in blues and greens, the mask-like balconies, the
    dragon-back roof of glazed scales and the turret with its four-armed cross; a taller block on the right."""
    rnd = random.Random(3)
    # Casa Amatller: pale ochre, stepped Flemish gable with ceramic bands
    ax0, ax1 = 85.2, 91.0
    am = '#e1c7a1'
    g.append(P([(ax0, 141), (ax0, 124.6), (ax0 + 0.9, 124.6), (ax0 + 0.9, 123.5), (ax0 + 1.8, 123.5), (ax0 + 1.8, 122.4),
                (ax0 + 2.7, 122.4), (ax0 + 2.7, 121.4), (ax1 - 2.4, 121.4), (ax1 - 2.4, 122.4), (ax1 - 1.5, 122.4),
                (ax1 - 1.5, 123.5), (ax1 - 0.6, 123.5), (ax1 - 0.6, 124.6), (ax1, 124.6), (ax1, 141)], haze(am, k)))
    g.append(R(ax0 + 0.9, 124.4, ax1 - 0.6, 124.75, haze('#b9634a', k)))
    g.append(R(ax0 + 2.7, 122.6, ax1 - 2.4, 122.9, haze('#b9634a', k)))
    for y in (125.6, 127.3, 129.0, 130.7, 132.4):
        for xx in (86.1, 87.7, 89.3):
            g.append(R(xx, y, xx + 0.55, y + 0.95, haze(WIN_D, k)))
    # Casa Batllo
    x0, x1, eave = 91.0, 100.6, 125.2
    g.append(R(x0, eave, x1, 141, haze('#b4c7c0', k)))
    g.append(R(x1 - 0.8, eave, x1, 141, haze('#8fa29c', k)))
    for _ in range(70):                                     # the trencadis
        x = rnd.uniform(x0 + 1.4, x1 - 0.3)
        y = rnd.uniform(eave + 0.4, 134)
        g.append(R(x, y, x + 0.25, y + 0.25, haze(rnd.choice(['#5f8fb5', '#7fae95', '#d9b56a', '#e1a99a', '#4f7fa8']), k)))
    for y in (126.0, 127.8, 129.6, 131.4, 133.2):          # windows behind the mask balconies
        for xx in (93.4, 95.9, 98.4):
            g.append(R(xx, y, xx + 0.65, y + 1.05, haze('#3b3f44', k)))
            g.append(P([(xx - 0.15, y + 0.75), (xx + 0.8, y + 0.75), (xx + 0.7, y + 1.15), (xx + 0.33, y + 1.3), (xx - 0.05, y + 1.15)], haze('#efe8da', k)))
    # the dragon's back: an uneven scaled hump, highest by the turret, its tiles green-blue at the top turning ochre
    # and rose down to the right; lit on the left, with a spine of round tiles along the ridge
    def h(t):
        return 3.5 * math.exp(-((t - 0.26) / 0.3) ** 2) + 0.7 * math.exp(-((t - 0.78) / 0.14) ** 2) + 0.4 * (1 - t)
    ts = [j / 20.0 for j in range(21)]
    hump = [(x0 + 1.3 + (x1 + 0.3 - x0 - 1.3) * t, eave + 0.3 - h(t)) for t in ts]
    cols = ['#4f8a86', '#5f9688', '#8ca689', '#b9a47c', '#c98c74']
    for j in range(5):
        seg = hump[j * 4:j * 4 + 5]
        g.append(P(seg + [(seg[-1][0], eave + 0.3), (seg[0][0], eave + 0.3)], haze(cols[j], k)))
    for j in range(0, 20, 2):                                 # rows of scales
        (xa, ya), (xb, yb) = hump[j], hump[j + 1]
        for dy in (0.9, 1.9):
            if ya + dy < eave - 0.2:
                g.append(R(xa + 0.1, ya + dy, xb + 0.1, ya + dy + 0.22, haze('#2f5f5a' if j < 10 else '#9a6454', k)))
    g.append(P(hump[11:] + [(x1 + 0.3, eave + 0.3), (hump[11][0], eave + 0.3)], haze('#22403f', k), 0.35))
    for x, y in hump[1:20:2]:
        g.append(E(x, y - 0.12, 0.26, 0.26, haze('#e3cf98', k), n=5))
    # the turret and its bulb with the four-armed cross
    tx0, tx1 = 91.0, 92.3
    g.append(R(tx0, 121.4, tx1, eave + 0.3, haze('#e8dfcc', k)))
    g.append(R(tx0 + 0.85, 121.4, tx1, eave + 0.3, haze('#b9ae9b', k)))
    g.append(E(91.65, 120.9, 0.75, 0.7, haze('#e6dcc6', k), n=8))
    g.append(R(91.5, 118.6, 91.8, 120.3, haze('#e6dcc6', k)))
    g.append(R(91.0, 119.2, 92.3, 119.5, haze('#e6dcc6', k)))
    g.append(R(91.5, 119.0, 91.8, 119.25, haze('#9b8a4e', k)))
    # the taller block on the right
    g.append(R(x1, 122.6, 106.4, 141, haze('#ddc9aa', k)))
    g.append(R(x1, 122.3, 106.4, 122.7, haze('#efe2cb', k)))
    for y in (123.5, 125.2, 126.9, 128.6, 130.3, 132.0):
        for xx in (101.3, 102.9, 104.5):
            g.append(R(xx, y, xx + 0.55, y + 0.95, haze(WIN_D, k)))
            g.append(R(xx - 0.15, y + 0.65, xx + 0.7, y + 0.75, haze('#3a3b40', k)))
    return (85.2, 106.4, 118.6)


def eixample(rnd, d, k, st, x_from, x_to, lift, keep=None, front_of=None, register=False):
    """A row of Eixample blocks along an outline: houses in a block, a chamfered corner at each street."""
    over = envelope(d)
    g = []
    x = x_from
    block_left = rnd.uniform(25, 45)
    first = True
    while x < x_to:
        w = rnd.uniform(4.2, 8.5)
        if keep and keep[0] < x + w and x < keep[1]:      # leave room for Casa Batllo
            if x < keep[0] - 1.5:
                w = keep[0] - x
            else:
                x = keep[1]
                continue
        mean, hi = over(x, x + w)
        top = mean - lift - rnd.uniform(-0.6, 1.6)
        n = max(3, round((139.5 - top) / st))
        top = 139.5 - n * st + 0.3
        if front_of and front_of[0] < x + w and x < front_of[1]:
            top = max(top, front_of[2] + rnd.uniform(0, 1.2))
        corner = None
        if block_left <= 0:
            corner = 'R'
        if not register and area_hidden(x - 0.2, top - 3.6, x + w + 0.2, 141):   # wholly behind the basilica
            x += w
            block_left -= w
            continue
        wall = eix_building(g, x, w, top, rnd, k, st, corner=corner, cut=134.6 if x < 80 else 133.6)
        if register:
            front_add(x, x + w, top)
        if corner == 'R':          # a street: the chamfer, a gap and the next block's chamfer
            gap = rnd.uniform(1.2, 2.2)
            g.append(R(x + w, top + 1.0, x + w + gap, 141, haze('#8f8b86', k + 0.1)))
            g.append(R(x + w, top + 2.2, x + w + gap, 141, haze('#6f6d6c', k + 0.08)))
            x += w + gap
            block_left = rnd.uniform(25, 45)
            w2 = rnd.uniform(3.5, 6)
            mean, hi = over(x, x + w2)
            top2 = 139.5 - max(3, round((139.5 - (mean - lift)) / st)) * st + 0.3
            if front_of and front_of[0] < x + w2 and x < front_of[1]:
                top2 = max(top2, front_of[2] + rnd.uniform(0, 1.2))
            w2_wall = eix_building(g, x, w2, top2, rnd, k, st, corner='L', cut=134.6 if x < 80 else 133.6)
            if register:
                front_add(x, x + w2, top2)
            if rnd.random() < 0.45:
                corner_turret(g, x + 0.1, top2, rnd, k, w2_wall)
            x += w2
            block_left -= w2
            continue
        # a shaded party wall where this house stands above its right-hand neighbour is drawn by the next one
        x += w
        block_left -= w
    return g


# ------------------------------------------------------------------ the waterfront
WATER_WALL = ['#e3c48c', '#dca486', '#efe5cf', '#e9d79f', '#bf7556', '#f2efe8', '#d8cfc0', '#e6c9a9', '#cfa77a',
              '#f0e6d2', '#c98d6a', '#e8dcc0']


def water_building(g, x, w, top, rnd, k, st, base=138.6):
    """Barceloneta: narrow 4-6 storey houses, each window with its own iron balcony, shutters and washing; flat
    roof terraces. Sometimes a larger modern block with horizontal window bands."""
    modern = w > 9 and rnd.random() < 0.35
    wall = rnd.choice(['#ecebe6', '#dcdcd8', '#e9e2d3']) if modern else rnd.choice(WATER_WALL)
    c = haze(wall, k)
    g.append(R(x, top, x + w, base, c))
    g.append(R(x - 0.12, top, x + w + 0.12, top + 0.35, haze(mul(wall, 1.04), k)))
    g.append(R(x, top + 0.35, x + w, top + 0.6, haze(mul(wall, 0.76), k)))
    if rnd.random() < 0.55:                       # terrace: stair house, water tank, railing
        bw = rnd.uniform(1.1, 2.2)
        bx = x + rnd.uniform(0.2, max(0.25, w - bw - 0.2))
        g.append(R(bx, top - 1.2, bx + bw, top, haze(mul(wall, 0.96), k)))
        g.append(R(bx + bw * 0.62, top - 1.2, bx + bw, top, haze(mul(wall, 0.78), k)))
    g.append(R(x, top - 0.5, x + w, top - 0.36, haze('#3a3b40', k), 0.7))
    if modern:
        y = top + 1.0
        while y < base - 1.6:
            g.append(R(x + 0.3, y + 0.15, x + w - 0.3, y + 0.7, haze('#66788d', k)))
            g.append(R(x + 0.3, y + 0.7, x + w - 0.3, y + 0.86, haze(mul(wall, 0.8), k)))
            y += st
        g.append(R(x + w - 0.6, top, x + w, base, haze(mul(wall, 0.8), k)))
        return wall
    n = max(1, int(w / 1.7))
    gap = w / n
    shut = rnd.choice(SHUT + ['#a24a35', '#3f6e8f'])
    balc = rnd.random() < 0.65
    y = top + 1.0
    row = 0
    while y < base - 2.2:
        for j in range(n):
            wx = x + gap * j + (gap - 0.62) / 2
            g.append(R(wx, y, wx + 0.62, y + 1.05, haze(WIN_D, k)))
            r = rnd.random()
            if x > 276:          # behind the timeline: windows only
                continue
            if r < 0.3:
                g.append(R(wx, y, wx + 0.62, y + rnd.choice([0.35, 0.6]), haze(shut, k)))
            elif r < 0.42:
                g.append(R(wx - 0.24, y, wx, y + 1.05, haze(shut, k)))
                g.append(R(wx + 0.62, y, wx + 0.86, y + 1.05, haze(shut, k)))
            if balc:
                g.append(R(wx - 0.2, y + 0.68, wx + 0.82, y + 0.78, haze('#33343a', k)))       # iron balcony
            if rnd.random() < 0.07:                                                           # the washing
                g.append(R(wx - 0.1, y + 0.75, wx + 0.25, y + 1.05, haze(rnd.choice(['#f3f1ec', '#c95b4a', '#5b7fb5', '#e8c04f']), k)))
        y += st
        row += 1
    # shopfronts and awnings on the ground floor
    g.append(R(x + 0.2, base - 1.9, x + w - 0.2, base - 0.2, haze('#4a4b50', k)))
    if rnd.random() < 0.5:
        g.append(R(x + 0.1, base - 2.15, x + w - 0.1, base - 1.65, haze(rnd.choice(['#3f7d6a', '#b0473a', '#d9cfb8', '#4f6f9a']), k)))
    return wall


def waterfront(rnd, k, st, x_from, x_to, sag):
    g, tops = [], []
    x = x_from
    while x < x_to:
        big = rnd.random() < 0.28
        w = rnd.uniform(9.5, 15) if big else rnd.uniform(3.6, 6.4)
        n = rnd.choice([2, 3, 3, 4]) if not big else rnd.choice([3, 4, 4])
        top = 138.6 - 2.3 - n * st
        if sag[0] < x + w and x < sag[1]:
            top = max(top, 131.2 + rnd.uniform(0, 0.8))
        wall = water_building(g, x, w, top, rnd, k, st)
        front_add(x, x + w, top)
        tops.append((x, x + w, top, wall))
        x += w + (rnd.uniform(0.0, 0.6) if rnd.random() < 0.3 else 0)
    for (a0, a1, at, aw), (b0, b1, bt, bw_) in zip(tops, tops[1:]):     # party walls: shade on the right
        if at < bt - 0.8:
            g.append(R(a1 - 0.55, at, a1, bt, haze(mul(aw, 0.72), k)))
        elif bt < at - 0.8:
            g.append(R(b0, bt, b0 + 0.5, at, haze(mul(bw_, 1.06), k)))
    return g


def colom():
    """The Mirador de Colom: a stone plinth with bronze reliefs, the iron column painted rust-brown, the gilded
    globe and the bronze Columbus pointing out to sea."""
    g = []
    pts = subpaths(D(10))[0]
    k = 0.04
    stone, stoneS = haze('#cfc3b0', k), haze('#988c7b', k)
    iron, ironL, ironS = haze('#8a5642', k), haze('#a86d55', k), haze('#5a382c', k)
    bronze, bronzeL = haze('#3f3a33', k), haze('#6d6150', k)
    g.append(P(pts, iron))
    g.append(P(band(pts, 128.3, 146.3, 0, 1), stone))                                # plinth and drum
    g.append(P(band(pts, 128.3, 146.3, 0.66, 1), stoneS))
    g.append(R(50.3, 130.6, 54.9, 133.4, haze('#5e5242', k)))                         # bronze reliefs
    g.append(R(50.3, 130.6, 51.2, 133.4, haze('#7b6b54', k)))
    g.append(R(49.6, 129.4, 55.6, 129.9, haze('#e2d8c7', k)))                         # cornice
    g.append(P(band(pts, 111.4, 128.4, 0.08, 0.45), ironL))
    g.append(P(band(pts, 111.4, 128.4, 0.7, 1), ironS))
    for y in (114.0, 117.0, 120.0, 123.0, 126.0):                                     # column rings
        g.append(R(51.66, y, 53.54, y + 0.25, ironS))
    top = [p for p in pts if p[1] <= 111.4]                                           # capital, globe, statue
    g.append(P(top, bronze))
    g.append(P(band(pts, 107.2, 111.4, 0, 1), haze('#9a7d44', k)))                    # the gilded globe
    g.append(P(band(pts, 107.2, 111.4, 0.62, 1), haze('#6b5530', k)))
    g.append(R(52.2, 103.2, 52.55, 106.9, bronzeL))
    return g


def port_vell(rnd, x0, x1):
    """Port Vell under Colom: the Drassanes and the Duana with its corner towers behind the Moll de la Fusta
    palms, the quay and a marina of white yachts and masts."""
    g = []
    k = 0.03
    # the Drassanes: long medieval shipyard halls, stone walls and low tiled gables
    front_add(x0, 47.4, 134.7)
    front_add(58.0, 73.0, 132.4)
    front_add(73.0, x1, 134.8)
    g.append(R(x0, 134.6, 47.4, 138.4, haze('#cdb894', k)))
    xx = x0
    while xx < 47.4:
        g.append(P([(xx, 134.7), (xx + 2.6, 133.7), (xx + 5.2, 134.7)], haze('#cdb894', k)))
        g.append(P([(xx, 134.75), (xx + 2.6, 133.7), (xx + 5.2, 134.75), (xx + 5.2, 134.95), (xx + 2.6, 133.95), (xx, 134.95)], haze('#9a6a4e', k)))
        g.append(P([(xx + 1.4, 138.4), (xx + 1.4, 136.6), (xx + 2.6, 135.8), (xx + 3.8, 136.6), (xx + 3.8, 138.4)], haze('#8a775e', k)))
        g.append(R(xx + 5.0, 134.7, xx + 5.2, 138.4, haze('#b39d7a', k)))
        xx += 5.2
    # the Duana (customs house, 1902): pale stone, dark slate domes on the corner towers, winged figures
    dx0, dx1 = 58.0, 73.0
    g.append(R(dx0, 132.4, dx1, 138.4, haze('#ddd0b8', k)))
    g.append(R(dx1 - 1.0, 132.4, dx1, 138.4, haze('#aa9d86', k)))
    for tx in (dx0, dx1 - 2.6):
        g.append(R(tx, 130.2, tx + 2.6, 132.4, haze('#d6c8ae', k)))
        g.append(R(tx + 1.8, 130.2, tx + 2.6, 132.4, haze('#a79a83', k)))
        g.append(P([(tx - 0.1, 130.2), (tx + 1.3, 128.9), (tx + 2.7, 130.2)], haze('#565a62', k)))
        g.append(R(tx + 1.15, 127.9, tx + 1.45, 128.9, haze('#4c463c', k)))
    for row in (133.4, 135.3):
        for j in range(7):
            wx = dx0 + 1.2 + j * 1.95
            g.append(R(wx, row, wx + 0.6, row + 1.1, haze(WIN_D, k)))
    g.append(R(dx0, 132.4, dx1, 132.8, haze('#efe6d4', k)))
    g.append(R(dx1, 134.8, x1, 138.4, haze('#d9ccb4', k)))
    # Moll de la Fusta: Canary palms with stout trunks and full crowns
    x = x0 + 2
    while x < x1:
        if abs(x - 52.6) > 4.5:
            palm(g, x, 138.4, rnd.uniform(5.0, 6.4), k, rnd, canary=True)
        x += rnd.uniform(5, 7.5)
    # the quay and the marina: hulls along the pontoons, a forest of masts
    g.append(R(x0, 138.3, x1, 139.5, haze('#bdb3a2', k)))
    g.append(R(x0, 139.1, x1, 139.5, haze('#8d857a', k)))
    x = x0 + 0.5
    while x < x1 - 1:
        if abs(x - 52.6) > 3.5:
            L = rnd.uniform(1.6, 3.0)
            g.append(R(x, 139.5, x + L, 140.3, haze('#f4f3ef', k)))
            g.append(R(x, 140.1, x + L, 140.35, haze('#9aa3ab', k)))
            mh = L * rnd.uniform(2.6, 3.6)
            mx = x + L * 0.45
            g.append(R(mx - 0.06, 139.5 - mh, mx + 0.06, 139.5, haze('#e8e8e4', k)))
        x += rnd.uniform(1.3, 2.6)
    return g


def palm(g, x, base, h, k, rnd, canary=False):
    """A palm on the promenade: Washingtonia (thin trunk, small crown) or Canary palm (stout, full crown)."""
    top = base - h
    tw = 0.42 if canary else 0.24
    g.append(P([(x - tw / 2 - 0.08, base), (x - tw / 2, top + 0.4), (x + tw / 2, top + 0.4), (x + tw / 2 + 0.08, base)], haze('#8b7356', k)))
    g.append(R(x, top + 0.4, x + tw / 2 + 0.08, base, haze('#6b5842', k)))
    rx = 2.0 if canary else 1.3
    lit, sh = haze('#6f8a45', k), haze('#4b6334', k)
    # the crown as two fans of drooping fronds: sunlit on the left, shaded on the right
    def fan(a0, a1):
        pts = [(x, top + 0.75)]
        for j in range(3):
            a = a0 + (a1 - a0) * j / 2.0
            ex, ey = x + math.cos(a) * rx, top + 0.3 + math.sin(a) * rx * 0.45 + 0.55
            pts += [(ex, ey), (ex + 0.25 * math.cos(a + 1.2), ey + 0.5)]
        return pts
    g.append(P(fan(-2.9, -1.4), lit))
    g.append(P(fan(-1.3, 0.2), sh))
    if not canary:
        g.append(R(x - 0.18, top + 0.6, x + 0.18, top + 1.6, haze('#a6906a', k)))   # the skirt of dry fronds


def promenade(rnd, x0, x1):
    """The Passeig Maritim: Washingtonia palms and tall lamp posts, then the beach and the sea."""
    g = []
    k = 0.02
    x = x0 + rnd.uniform(1, 4)
    while x < x1:
        palm(g, x, 138.5, rnd.uniform(8.0, 10.5), k, rnd)
        x += rnd.uniform(6.5, 10)
    x = x0 + 4
    while x < x1:
        g.append(R(x - 0.09, 131.2, x + 0.09, 138.5, haze('#6e7378', k)))
        g.append(R(x - 0.7, 131.1, x + 0.7, 131.35, haze('#6e7378', k)))
        x += rnd.uniform(16, 22)
    return g


def sea_and_beach(rnd, x_beach):
    g = []
    g.append('<rect x="-6" y="139.4" width="392" height="34" fill="url(#gSeaDay)"/>')
    for _ in range(40):                     # soft reflections of the sky and small wind ripples
        x = rnd.uniform(-5, 380)
        y = rnd.uniform(140.6, 160)
        w = rnd.uniform(3, 12) * (0.6 + (y - 140) / 30)
        g.append(R(x, y, x + w, y + 0.26, '#a9c6d8', 0.35 + 0.25 * (160 - y) / 20))
    for _ in range(26):
        x = rnd.uniform(-5, 380)
        y = rnd.uniform(142, 160)
        g.append(R(x, y, x + rnd.uniform(1.5, 5), y + 0.3, '#24527c', 0.4))
    # the beach: a strip of pale golden sand from Barceloneta on, a darker wet band, the foam line
    g.append(R(x_beach, 137.7, 386, 139.7, 'url(#gSand)'))
    g.append(R(x_beach, 139.15, 386, 139.65, '#bba47d'))
    g.append(R(x_beach, 139.55, 386, 139.95, '#f2f4f2', 0.85))
    return g


DEFS = """
<linearGradient id="gRidge" gradientUnits="userSpaceOnUse" x1="0" y1="109" x2="0" y2="128"><stop offset="0" stop-color="#8b9eaa"/><stop offset="0.5" stop-color="#9dadb7"/><stop offset="1" stop-color="#b0bcc4"/></linearGradient>
<linearGradient id="gBand" gradientUnits="userSpaceOnUse" x1="0" y1="124" x2="0" y2="133"><stop offset="0" stop-color="#9eaaa9"/><stop offset="1" stop-color="#aeb6b6"/></linearGradient>
<linearGradient id="gGlo" gradientUnits="userSpaceOnUse" x1="0" y1="83" x2="0" y2="133"><stop offset="0" stop-color="#8fa7bd"/><stop offset="0.45" stop-color="#6f8fb0"/><stop offset="0.72" stop-color="#6c84a6"/><stop offset="0.84" stop-color="#8a7f98"/><stop offset="1" stop-color="#9c727a"/></linearGradient>
<linearGradient id="gSeaDay" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7fa9c4"/><stop offset="0.18" stop-color="#5d8fb6"/><stop offset="1" stop-color="#2d5f8e"/></linearGradient>
<linearGradient id="gSand" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e2d2ae"/><stop offset="1" stop-color="#cdb78e"/></linearGradient>
"""


def build():
    rnd = random.Random(SEED)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % DEFS]
    # the nearer layers are generated first (own random streams), so that what they hide is known
    water = waterfront(random.Random(SEED + 1), 0.04, 1.75, 78, 392, (192, 246))
    port = port_vell(random.Random(SEED + 2), -6, 78)
    prom = promenade(random.Random(SEED + 3), 78, 392)
    sea = sea_and_beach(random.Random(SEED + 4), 78)
    front_eix = eixample(random.Random(SEED + 5), D(75), 0.12, 1.55, 186.5, 249.0, 0.0, front_of=(186, 249, 128.9), register=True)
    sag = sagrada(random.Random(SEED + 6))
    out += ridge_far(rnd)
    out += city_band(rnd)
    out += tibidabo()
    out += montjuic(rnd)
    out += glories()
    g = []
    bx0, bx1, btop = batllo(g, 0.13)
    # the Eixample behind the basilica and Colom: their outlines hide its windows too
    OCC[:] = [subpaths(D(j))[0] for j in (10, 11, 31, 36, 44, 40, 16, 60, 67, 71, 12, 52)]
    out += eixample(rnd, D(9), 0.14, 1.55, -6, 392, 3.2, keep=(bx0, bx1))
    OCC[:] = []
    out += g
    out += colom()
    out += sag
    out += front_eix
    out += port + water + prom + sea
    out.append('</svg>')
    open(OUT, 'w').write('\n'.join(x for x in out if x))


build()
print('ok', OUT)
