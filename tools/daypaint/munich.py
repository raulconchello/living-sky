#!/usr/bin/env python3
"""Munich's painted day skyline (assets/skylines/munich_day.svg), drawn from photos of the real place.

The view (munich.json): from the Olympiaberg looking SSE (bearing about 153 deg) across Maxvorstadt to the Altstadt,
3.9 km to the Frauenkirche, with the moraine forests and the Alps behind on a Foehn day. One perspective scale for
the old town: 2.85 dp per m per km of distance (Frauenkirche 0.74 dp/m).

Keeps the measured landmark geometry of munich_night.svg (the Frauenkirche towers, nave and roof, the Neues Rathaus
tower and gables, Alter Peter, the Mariahilf spire in the Au, the Alps, the foothills) and paints it in its real
materials, and rebuilds the town rows procedurally, following the old outline envelopes:
  * far row (gFar): Isarvorstadt, Au and Giesing at 5-7 km, hazy, tiled and slate roofs
  * mid row (gMid): the old town around and behind the landmarks: 5-6 storey plastered blocks, steep tile or slate
    roofs with dormers
  * hero row (in front of the cathedral): Altstadt houses with mansard roofs and dormer rows, and the green copper
    clock tower that shows at the foot of the north tower in every photo from the hill
  * front row: Maxvorstadt and the Kunstareal at about 3 km: Gruenderzeit blocks with cornices, mansards, dormer
    gables and bay windows, a few modern flat-roofed institutes, street trees
  * near row: the blocks and institutes below the hill at about 2.6 km
  * the trees of the Olympiapark slope in the foreground, under the forecast strip
The canvas is a narrow telephoto view (about 7.6 deg wide), so the scale grows quickly towards the camera: far row
0.42 dp/m, mid 0.6, hero 0.76, front 0.92, near 1.08 (a storey of 3.5 m, windows about 1 x 1.6 m on a 3 m bay).
Windows are only drawn where the rows in front do not hide them, and every row is painted in passes, to stay
within the size budget.
Materials from the photos: Frauenkirche in red-brown brick with pale stone string courses, verdigris onion domes with
gilt knobs, a long steep red-brown tile roof with rows of small dormers and a pale cornice frieze; the Rathaus tower
in pale grey limestone; Alter Peter cream plaster under a green copper clock bulb and spire; the Mariahilf spire in
buff stone, openwork. Town: cream, white, pale yellow and ochre plaster, terracotta tiles and grey slate.

Light: the view faces SSE, so the sun is ahead of the camera all day: to the left in the morning (SE), to the right
in the afternoon (SW to WSW). As the brief asks for views facing roughly south, we take the afternoon: the west faces,
which show on the RIGHT of every tower and building, are sunlit; the north faces that look at the camera are in
shade, lifted by the open sky; roof slopes facing us get some sun. The Foehn photos from the hill show exactly that:
dark tower fronts with glowing west sides, and the Alps lit on their west-facing slopes.

usage: tools/daypaint/munich.py assets/skylines/munich_night.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/munich_day.svg
References (Wikimedia Commons): see "credits" in assets/skylines/munich.json.
"""
import math
import random
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 5
svg = open(SRC).read()
ELS = re.findall(r'<(path|rect|circle|ellipse)\b([^>]*?)/?>', svg)


def attr(a, k):
    m = re.search(r'\b%s="([^"]*)"' % k, a)
    return m.group(1) if m else None


def subpaths(d):
    return [[(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sp)]
            for sp in re.findall(r'M[^M]*', d)]


def poly(i, k=0):
    return subpaths(attr(ELS[i][1], 'd'))[k]


# ------------------------------------------------------------------ colour helpers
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


def tint(a, r, g, b):
    c = hexrgb(a)
    return rgbhex([c[0] * r, c[1] * g, c[2] * b])


SKY = '#9db4cf'      # the open sky that lifts the shade
HAZE = '#b7c6d6'     # aerial haze towards the horizon


def lit(c):          # west faces in the afternoon sun: warm, full
    return tint(c, 1.02, 1.0, 0.95)


def front(c):        # north faces, looking at the camera: in shade, lifted by the sky
    return mix(mul(c, 0.82), SKY, 0.08)


def dark(c):         # east faces and deep shade
    return mix(mul(c, 0.6), SKY, 0.12)


def slope(c):        # roof slopes facing the camera: some sun
    return mix(mul(c, 0.92), SKY, 0.05)


def hz(c, k):
    return mix(c, HAZE, k)


# ------------------------------------------------------------------ shape helpers
def f2(v):
    return ('%.2f' % v).rstrip('0').rstrip('.')


def R(x0, y0, x1, y1, fill, op=None):
    if x1 - x0 <= 0.01 or y1 - y0 <= 0.01:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"%s/>' % (f2(x0), f2(y0), f2(x1 - x0), f2(y1 - y0), fill, o)


def P(pts, fill, op=None, prec=2):
    if len(pts) < 3:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    fm = f2 if prec == 2 else (lambda v: ('%.1f' % v).rstrip('0').rstrip('.'))
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join('%s,%s' % (fm(x), fm(y)) for x, y in pts), fill, o)


def E(cx, cy, rx, ry, fill, op=None):
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"%s/>' % (f2(cx), f2(cy), f2(rx), f2(ry), fill, o)


def EP(cx, cy, rx, ry, fill, n=10, rnd=None):
    """An ellipse as a polygon (mergeable by svgpack); rnd makes the outline a little lumpy, like a tree crown."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        j = rnd.uniform(0.9, 1.08) if rnd else 1
        pts.append((cx + rx * j * math.cos(a), cy + ry * j * math.sin(a)))
    return P(pts, fill, prec=1)


def C(cx, cy, r, fill, op=None):
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<circle cx="%s" cy="%s" r="%s" fill="%s"%s/>' % (f2(cx), f2(cy), f2(r), fill, o)


def clip(pts, a, b, c):
    """Sutherland-Hodgman: the part of a polygon where a*x + b*y + c >= 0."""
    out = []
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def box(pts, x0=None, x1=None, y0=None, y1=None):
    if x0 is not None:
        pts = clip(pts, 1, 0, -x0)
    if x1 is not None and pts:
        pts = clip(pts, -1, 0, x1)
    if y0 is not None and pts:
        pts = clip(pts, 0, 1, -y0)
    if y1 is not None and pts:
        pts = clip(pts, 0, -1, y1)
    return pts


def rdp(pts, eps):
    """Douglas-Peucker: drop points closer than eps to the simplified outline."""
    if len(pts) < 3:
        return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]
    L = math.hypot(bx - ax, by - ay) or 1e-9
    dmax, imax = -1, 0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        d = abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / L
        if d > dmax:
            dmax, imax = d, i
    if dmax <= eps:
        return [pts[0], pts[-1]]
    return rdp(pts[:imax + 1], eps)[:-1] + rdp(pts[imax:], eps)


def rdp_closed(pts, eps):
    k = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
    return rdp(pts[:k + 1], eps)[:-1] + rdp(pts[k:] + pts[:1], eps)[:-1]


def span(pts, y):
    """Left and right x of a polygon at height y."""
    xs = []
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        if (ay - y) * (by - y) < 0 or (ay == y and by != y):
            xs.append(ax + (bx - ax) * (y - ay) / (by - ay) if by != ay else ax)
    return (min(xs), max(xs)) if xs else None


def envelope(pts, ymax=150):
    pts = [p for p in pts if p[1] < ymax]

    def at(x):
        best = 999
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if min(ax, bx) - 1e-6 <= x <= max(ax, bx) + 1e-6:
                y = min(ay, by) if abs(bx - ax) < 1e-6 else ay + (by - ay) * (x - ax) / (bx - ax)
                best = min(best, y)
        return best

    def over(a, b, n=10):
        ys = [at(a + (b - a) * i / n) for i in range(n + 1)]
        ys = [y for y in ys if y < 900] or [999]
        return sum(ys) / len(ys), min(ys)
    return at, over


# ------------------------------------------------------------------ palette (from the reference photos)
WALLS = ['#efe5cf', '#f2ede3', '#ead9b3', '#e2c58e', '#e6d6c0', '#e8cdb6', '#dedbd3', '#e8dcc2', '#d9b878']
MODERN = ['#dedcd6', '#d2cfc8', '#d6cebf', '#e2ddd2']
TILE = ['#b8583c', '#ad533c', '#c06443', '#a24c38']
SLATE = ['#5b5e66', '#666970']
COPPER = '#6a9e89'
WIN = '#454951'
WIN_SKY = '#7a8a9d'

BRICK = '#a2654f'          # Frauenkirche brick
STONE = '#e2d4bd'          # pale stone string courses
FK_ROOF = '#a64d39'        # red-brown tile
VERD = '#5a937f'           # verdigris
GILT = '#d4aa52'
OPEN = '#2e2a2f'


def roof_kind(rnd, slate=0.3):
    r = rnd.random()
    if r < slate:
        return rnd.choice(SLATE)
    if r < slate + 0.03:
        return COPPER
    return rnd.choice(TILE)


# ------------------------------------------------------------------ town
class Row:
    """A row of buildings, painted in passes (walls, wall details, roofs, roof details) so svgpack can merge the
    shapes of one colour across buildings. Buildings in a row stand side by side and never overlap."""

    def __init__(self):
        self.p = {'wall': [], 'det': [], 'roof': [], 'rdet': [], 'top': []}

    def out(self):
        return '\n'.join(s for k in ('wall', 'det', 'roof', 'rdet', 'top') for s in self.p[k] if s)


def windows(rw, x0, x1, y0, ybot, s, k, rnd, storey, style='grid'):
    """Window grid on a front face from y0 down to ybot: real sizes, about 1 x 1.6 m on a 3 m bay."""
    ww, wh = 1.0 * s, 1.55 * s
    n = max(1, int((x1 - x0 - 0.8 * s) / (3.0 * s)))
    gap = (x1 - x0 - n * ww) / (n + 1)
    y = y0 + storey * 0.3
    sky = rnd.random() < 0.6
    while y + wh < ybot:
        if style == 'band':   # modern: continuous window bands
            rw.p['det'].append(R(x0 + 0.6 * s, y, x1 - 0.6 * s, y + wh * 0.95, hz(WIN, k)))
        else:
            for i in range(n):
                wx = x0 + gap + i * (ww + gap)
                c = WIN_SKY if (sky and rnd.random() < 0.2) else WIN
                rw.p['det'].append(R(wx, y, wx + ww, y + wh, hz(c, k)))
        y += storey


def building(rw, x, w, top, rnd, s, k, kind, nxt_top=None, detail=True, hid=175):
    """One building: front (north) face in shade, its roof, a lit west wall where it rises over its right neighbour.
    hid: below this y the rows in front hide the facade, so no windows are drawn there."""
    wall = rnd.choice(MODERN if kind == 'modern' else WALLS)
    storey = 3.5 * s
    fr = hz(front(wall), k)
    if kind == 'modern':
        eave = top
        rw.p['wall'].append(R(x, top, x + w, 175, fr))
        rw.p['top'].append(R(x, top - 0.3 * s, x + w, top + 0.1, hz(lit(wall), k)))           # parapet catches sun
        if w > 8 * s and rnd.random() < 0.7:                                                 # roof plant
            bw = rnd.uniform(2.5, 5) * s
            bx = x + rnd.uniform(0.15, 0.6) * w
            rw.p['top'].append(R(bx, top - 1.8 * s, bx + bw, top - 0.2 * s, hz(front('#cfcdc8'), k)))
            rw.p['top'].append(R(bx + bw - 0.6 * s, top - 1.8 * s, bx + bw, top - 0.2 * s, hz(lit('#cfcdc8'), k)))
        if detail:
            windows(rw, x, x + w, top + 0.4 * s, hid, s, k, rnd, 3.3 * s, style='band' if rnd.random() < 0.15 else 'grid')
    else:
        roof = roof_kind(rnd)
        rh = rnd.uniform(4.2, 6.0) * s if kind != 'gable' else rnd.uniform(6, 8) * s
        eave = top + rh
        rw.p['wall'].append(R(x, eave, x + w, 175, fr))
        if kind == 'gable':     # gable end facing the camera: wall triangle, the west roof slope lit along its rake
            ax = x + w / 2
            rw.p['wall'].append(P([(x, eave), (ax, top), (x + w, eave)], fr))
            t = 0.35 * s
            rw.p['roof'].append(P([(ax, top - t), (x + w + 0.05, eave - t * 0.5), (x + w + 0.05, eave), (ax, top + 0.05)],
                                  hz(lit(roof), k)))
            rw.p['roof'].append(P([(ax, top - t), (x - 0.05, eave - t * 0.5), (x - 0.05, eave), (ax, top + 0.05)],
                                  hz(dark(roof), k)))
            if detail:
                for dx in (-0.7, 0.7):
                    rw.p['det'].append(R(ax + dx * s - 0.45 * s, top + rh * 0.5, ax + dx * s + 0.45 * s,
                                         top + rh * 0.5 + 1.3 * s, hz(WIN, k)))
        else:
            hip = min(w * 0.25, rh * 0.8)
            mans = kind == 'mansard'
            if mans:            # steep lower slope with dormers, shallow upper slope that catches the sky
                br = top + rh * 0.35
                rw.p['roof'].append(P([(x, eave), (x + 0.3 * s, br), (x + w - 0.3 * s, br), (x + w, eave)], hz(slope(roof), k)))
                rw.p['roof'].append(P([(x + 0.3 * s, br), (x + hip, top), (x + w - hip, top), (x + w - 0.3 * s, br)],
                                      hz(mix(slope(roof), '#c9d3dd', 0.16), k)))
                rw.p['roof'].append(P([(x + w - hip, top), (x + w - 0.3 * s, br), (x + w - 0.75 * hip, br)],
                                      hz(lit(roof), k)))
            else:               # hipped: front slope, the west hip lit
                rw.p['roof'].append(P([(x, eave), (x + hip, top), (x + w - hip, top), (x + w, eave)], hz(slope(roof), k)))
                rw.p['roof'].append(P([(x + w - hip, top), (x + w, eave), (x + w - hip * 0.3, eave)], hz(lit(roof), k)))
            if w - 2 * hip > 0.4:
                rw.p['rdet'].append(R(x + hip, top - 0.12, x + w - hip, top + 0.12, hz(lit(roof), k)))
            # dormers: small, every other bay, on some roofs
            if detail and w > 6 * s and rnd.random() < 0.7:
                pitch = 6.0 * s
                dn = int((w - 2 * hip) / pitch)
                dy = top + rh * (0.5 if mans else 0.5)
                dw, dh = 1.0 * s, 1.25 * s
                if dn > 0:
                    g = (w - dn * dw) / (dn + 1)
                    dcol = hz(front(rnd.choice(['#e6e1d6', '#d6d2c8', roof])), k)
                    for i in range(dn):
                        dx = x + g + i * (dw + g)
                        rw.p['rdet'].append(R(dx, dy, dx + dw, dy + dh, dcol))
                        rw.p['rdet'].append(R(dx + 0.22 * s, dy + 0.3 * s, dx + dw - 0.22 * s, dy + dh, hz(WIN, k)))
                        rw.p['rdet'].append(P([(dx - 0.1 * s, dy), (dx + dw / 2, dy - 0.55 * s), (dx + dw + 0.1 * s, dy)],
                                              hz(slope(roof), k)))
                        rw.p['rdet'].append(P([(dx + dw / 2, dy - 0.55 * s), (dx + dw + 0.1 * s, dy), (dx + dw * 0.55, dy)],
                                              hz(lit(roof), k)))
            if detail and rnd.random() < 0.45:     # chimney
                cx = x + rnd.uniform(0.25, 0.75) * w
                ch = rnd.uniform(1.0, 1.7) * s
                cy = top + rh * rnd.uniform(0.15, 0.35)
                rw.p['top'].append(R(cx, cy - ch, cx + 0.6 * s, cy, hz(front('#b9a898'), k)))
                rw.p['top'].append(R(cx + 0.38 * s, cy - ch, cx + 0.6 * s, cy, hz(lit('#c9b4a0'), k)))
        if detail and kind == 'mansard' and w > 12 * s and rnd.random() < 0.45:     # Zwerchgiebel: a gable over the eave
            gw = rnd.uniform(3.2, 4.6) * s
            gx = x + rnd.choice([0.2, 0.5, 0.8]) * (w - gw)
            gt = top + rh * 0.25
            rw.p['rdet'].append(P([(gx, eave + 0.1), (gx, gt + 1.3 * s), (gx + gw / 2, gt), (gx + gw, gt + 1.3 * s),
                                   (gx + gw, eave + 0.1)], fr))
            rw.p['rdet'].append(P([(gx + gw / 2, gt - 0.35 * s), (gx + gw + 0.2 * s, gt + 1.3 * s), (gx + gw, gt + 1.45 * s),
                                   (gx + gw / 2, gt + 0.05)], hz(lit(roof), k)))
            rw.p['rdet'].append(R(gx + gw / 2 - 0.45 * s, gt + 1.6 * s, gx + gw / 2 + 0.45 * s, gt + 3.0 * s, hz(WIN, k)))
        if detail and kind != 'gable' and w > 11 * s and rnd.random() < 0.3:          # Erker: a bay window
            ew = rnd.uniform(2.6, 3.6) * s
            ex = x + rnd.uniform(0.2, 0.8) * (w - ew)
            rw.p['top'].append(R(ex, eave + 0.6 * s, ex + ew, min(175, hid + 2), mix(fr, '#ffffff', 0.06)))
            rw.p['top'].append(R(ex + ew - 0.45 * s, eave + 0.6 * s, ex + ew, min(175, hid + 2), hz(lit(wall), k)))
            rw.p['top'].append(P([(ex - 0.15 * s, eave + 0.6 * s), (ex + ew / 2, eave - 0.5 * s), (ex + ew + 0.15 * s, eave + 0.6 * s)],
                                 hz(slope(roof), k)))
            yy = eave + 1.4 * s
            while yy + 1.5 * s < hid:
                rw.p['top'].append(R(ex + 0.35 * s, yy, ex + ew - 0.8 * s, yy + 1.5 * s, hz(WIN, k)))
                yy += storey
        # cornice under the eave: pale moulding, its shadow below
        rw.p['det'].append(R(x, eave, x + w, eave + 0.3 * s, hz(mix(lit(wall), '#ffffff', 0.12), k)))
        rw.p['det'].append(R(x, eave + 0.3 * s, x + w, eave + 0.5 * s, hz(mul(fr, 0.85), k)))
        if detail:
            windows(rw, x, x + w, eave + 0.5 * s, hid, s, k, rnd, storey)
    # the west wall where this one rises above its right neighbour (sunlit)
    if nxt_top is not None and nxt_top > eave + 0.8:
        sw = min(w * 0.2, rnd.uniform(0.9, 1.6) * s)
        rw.p['det'].append(R(x + w - sw, eave, x + w, nxt_top, hz(mix(lit(wall), fr, 0.25), k)))
    return eave


def town_row(over, xa, xb, rnd, s, k, kinds, wmin, wmax, detail=True, gaps=0.0, cut=None, lift=0.0, floor=None):
    """Fill [xa, xb] with buildings (widths in metres) whose tops follow the envelope (moved down by lift).
    cut(x0, x1): the y below which the rows in front hide everything; floor(x): the lowest a top may rise to."""
    plan = []
    x = xa
    while x < xb:
        kind = rnd.choices(list(kinds), list(kinds.values()))[0]
        if kind == 'modern' and 168 < x < 272:
            kind = 'mansard'
        w = rnd.uniform(wmin, wmax) * s * (0.6 if kind == 'trees' else 1)
        if xb - x - w < wmin * s * 0.6:
            w = xb - x + 0.01
        mean, hi = over(x, x + w)
        if mean > 900:
            x += w
            continue
        top = mean + lift + rnd.uniform(-0.5, 0.5) * s
        if floor:
            top = max(top, floor(x, x + w))
        plan.append([x, w, top, kind])
        x += w
        if gaps and rnd.random() < gaps:   # a street: the next block starts a bit further on
            x += rnd.uniform(1.2, 2.4) * s
            plan[-1].append('street')
    rw = Row()
    for i, b in enumerate(plan):
        x, w, top, kind = b[:4]
        nxt = plan[i + 1][2] + 5 * s if i + 1 < len(plan) else None
        if len(b) > 4:
            nxt = 175
        hid = cut(x, x + w) if cut else 175
        if kind == 'trees':
            tree_clump(rw, x, w, top, rnd, s, k, hid)
            continue
        building(rw, x, w, top, rnd, s, k, kind, nxt_top=nxt, detail=detail, hid=hid)
    return rw.out()


def tree_clump(rw, x, w, top, rnd, s, k, hid=175):
    """Street and courtyard trees in a gap between the blocks: a mass of crowns from the ground up, lit on the right."""
    greens = [('#6c874e', '#52693d', '#86a05f'), ('#65804a', '#4c6339', '#7e9958'), ('#71894f', '#576f41', '#8aa262')]
    top += 1.5 * s
    rw.p['wall'].append(R(x, top + 2.2 * s, x + w, min(175, hid + 3), hz('#4f663b', k)))
    n = max(2, int(w / (2.6 * s)))
    for j in range(n):
        m, sh, li = greens[rnd.randrange(3)]
        r = rnd.uniform(1.5, 2.3) * s
        cx = x + (j + 0.5) * w / n + rnd.uniform(-0.4, 0.4) * s
        cy = top + r + rnd.uniform(-0.6, 0.9) * s
        rw.p['wall'].append(EP(cx, cy + r * 0.6, r * 1.2, r * 1.3, hz(sh, k), rnd=rnd))
        rw.p['det'].append(EP(cx - r * 0.1, cy, r * 0.95, r * 0.9, hz(m, k), rnd=rnd))
        rw.p['det'].append(EP(cx + r * 0.4, cy - r * 0.2, r * 0.45, r * 0.5, hz(li, k), n=6, rnd=rnd))


# ------------------------------------------------------------------ the Alps and the foothills
def alps():
    g = []
    sil = rdp(poly(0), 0.05)
    ridge = [p for p in sil if p[1] < 169.5]
    ys = [p[1] for p in ridge]
    xs = [p[0] for p in ridge]
    # peaks: lowest y within +-3.5 dp, with some prominence
    peaks = []
    for i, (x, y) in enumerate(ridge):
        nb = [ys[j] for j in range(len(ridge)) if abs(xs[j] - x) <= 3.5]
        if y <= min(nb) + 1e-6:
            peaks.append(i)
    facets = []
    for n, i in enumerate(peaks):
        j_end = peaks[n + 1] if n + 1 < len(peaks) else len(ridge) - 1
        v = max(range(i, j_end + 1), key=lambda j: ys[j])           # the valley to the right
        if ys[v] - ys[i] < 0.7:
            continue
        facets.append((xs[i], ys[i], xs[v], ys[v]))
    ROCK, ROCK_LIT = '#8497af', '#9cadc2'
    SNOW, SNOW_LIT = '#c9d4e2', '#f4f2ec'
    g.append(P(sil, ROCK))
    lit_regions = []
    for (px, py, vx, vy) in facets:
        d1 = (0.55, 1.0)       # crease from the peak, down and to the right
        d2 = (-0.45, 1.0)      # gully from the valley, down and to the left: the lit flank is a hanging triangle
        a1, b1, c1 = d1[1], -d1[0], -d1[1] * px + d1[0] * py
        a2, b2, c2 = -d2[1], d2[0], d2[1] * vx - d2[0] * vy
        lit_regions.append(((a1, b1, c1), (a2, b2, c2)))
        f = clip(clip(sil, a1, b1, c1), a2, b2, c2)
        g.append(P(f, ROCK_LIT))
    # snow: the measured snow fields, plus snow caps on the high peaks as on a Foehn day (autumn to spring)
    snow = [rdp_closed(sp, 0.04) for sp in subpaths(attr(ELS[1][1], 'd'))]
    rnd = random.Random(3)

    def ridge_y(x):
        for (ax, ay), (bx, by) in zip(ridge, ridge[1:]):
            if ax <= x <= bx and bx > ax:
                return ay + (by - ay) * (x - ax) / (bx - ax)
        return 170
    for i in peaks:
        px, py = xs[i], ys[i]
        if px < 168 or py > 111:
            continue
        line = py + min(5.5, 0.42 * (116.5 - py))            # the snowline below this peak
        l, r = i, i
        while l > 0 and ys[l - 1] < line and px - xs[l - 1] < 14:
            l -= 1
        while r < len(ridge) - 1 and ys[r + 1] < line and xs[r + 1] - px < 14:
            r += 1
        if xs[r] - xs[l] < 1.2:
            continue
        top = ridge[l:r + 1]
        low = []
        n = max(2, int((xs[r] - xs[l]) / 1.4))
        for j in range(n + 1):
            x = xs[r] - (xs[r] - xs[l]) * j / n
            jag = rnd.uniform(-0.6, 0.9) * (line - py) * 0.3
            low.append((x, max(ridge_y(x) + 0.15, line + jag)))
        snow.append(top + low)
    for sp in snow:
        g.append(P(sp, SNOW))
        for (h1, h2) in lit_regions:
            f = clip(clip(sp, *h1), *h2)
            if len(f) > 2:
                g.append(P(f, SNOW_LIT))
    return '\n'.join(g)


def foothills():
    """The forested foothills and the moraine forests south of the city: dark blue-green in the haze."""
    return '<path d="%s" fill="url(#gHills)"/>' % attr(ELS[2][1], 'd')


# ------------------------------------------------------------------ landmarks
def tower(i_body, i_ball, i_cross, i_clock, wins_small, wins_tall, wins_shaft):
    """A Frauenkirche tower: brick shaft (north face in shade, west face sunlit), octagonal belfry with three facets,
    pale string courses, clocks, the verdigris onion dome and its gilt knob."""
    g = []
    pts = poly(i_body)
    xl, xr = span(pts, 130)
    shaft = box(pts, y0=94.74)
    octa = box(pts, y0=71.66, y1=94.74)
    dome = box(pts, y1=71.66)
    BF = mul(front(BRICK), 0.95)
    # shaft: north face in shade, the sunlit west face (foreshortened: the towers are seen nearly face-on)
    g.append(P(shaft, BF))
    side = xr - 2.4
    g.append(P(box(shaft, x0=side), lit(BRICK)))
    g.append(R(side - 0.14, 95.2, side + 0.02, 141, mul(BF, 0.84)))                         # the corner's shadow edge
    # lesenes: corner pilasters and the two recessed panels of the north face, small slit windows
    g.append(R(xl + 0.55, 95.6, xl + 0.7, 141, mul(BF, 0.86)))
    for fx in (0.36, 0.64):
        lx = xl + (side - xl) * fx
        g.append(R(lx - 0.07, 95.6, lx + 0.07, 141, mul(BF, 0.86)))
    for (wx, wy0, wy1) in wins_shaft:
        g.append(P([(wx + 0.1, wy1), (wx + 0.1, wy0 + 0.5), (wx + 0.44, wy0), (wx + 0.78, wy0 + 0.5), (wx + 0.78, wy1)], OPEN))
        g.append(R(side + 0.95, wy0 + 0.4, side + 1.35, wy1, mul(OPEN, 1.35)))
    # octagon: left diagonal facet (shade), front, right diagonal (sun)
    ol, orr = span(octa, 82)
    OW = orr - ol
    fa, fb = ol + 0.29 * OW, orr - 0.29 * OW
    g.append(P(octa, BF))
    g.append(P(box(octa, x1=fa), dark(BRICK)))
    g.append(P(box(octa, x0=fb), lit(BRICK)))
    # string courses: the cornice where the octagon starts, the ledges, the cornice under the dome, the shaft courses
    SF = mix(front(STONE), BF, 0.22)
    for (y0, y1) in ((93.86, 95.2), (85.72, 86.35), (78.17, 78.8), (71.66, 72.45),
                     (105.2, 105.62), (112.7, 113.1), (120.0, 120.42), (127.4, 127.8)):
        band = box(pts, y0=y0, y1=y1)
        if not band:
            continue
        octagonal = y1 <= 94.74 and y0 < 93.86
        g.append(P(band, SF))
        g.append(P(box(band, x0=fb if octagonal else side), lit(STONE)))
        if octagonal:
            g.append(P(box(band, x1=fa), dark(STONE)))
        sp = span(band, (y0 + y1) / 2)
        g.append(R(sp[0], y1, sp[1], y1 + 0.22, mul(BF, 0.8), 0.7))
    # blind arcade frieze under the main cornice and under the dome
    for (yy, x0, x1) in ((92.9, ol, orr), (72.45, ol, orr)):
        x = x0 + 0.35
        while x < x1 - 0.5:
            g.append(R(x, yy, x + 0.38, yy + 0.55, mul(BF, 0.8) if x < fb else mul(lit(BRICK), 0.85)))
            x += 0.75
    # small corner turrets where the square turns octagonal
    for tx in (xl + 0.05, xr - 0.75):
        c = lit(STONE) if tx > side else SF
        g.append(P([(tx, 93.86), (tx + 0.35, 91.9), (tx + 0.7, 93.86)], c))
    # belfry openings: the row of small arched windows under the dome and the tall pointed windows
    for (wx, wy, ww, wh) in wins_small:
        g.append(P([(wx, wy + wh + 0.15), (wx, wy + 0.25), (wx + ww / 2, wy - 0.05), (wx + ww, wy + 0.25),
                    (wx + ww, wy + wh + 0.15)], OPEN))
    for (wx, wy0, wy1) in wins_tall:
        g.append(P([(wx, wy1), (wx, wy0 + 0.95), (wx + 0.38, wy0), (wx + 0.76, wy0 + 0.95), (wx + 0.76, wy1)], OPEN))
        g.append(R(wx + 0.33, wy0 + 0.9, wx + 0.43, wy1, SF))                                  # mullion
    # windows on the two diagonal facets: narrower (foreshortened)
    for (wy0, wy1) in ((73.5, 74.7), (78.2, 82.6)):
        cx = fb + (orr - fb) * 0.5
        g.append(R(cx - 0.2, wy0, cx + 0.2, wy1, mix(OPEN, lit(BRICK), 0.15)))
        cx = ol + (fa - ol) * 0.5
        g.append(R(cx - 0.2, wy0, cx + 0.2, wy1, mul(OPEN, 0.9)))
    # clocks: the north facet (white face, black ring, gilt hands) and the west facet (foreshortened)
    cx, cy, r = i_clock
    g.append(C(cx, cy, r, '#2b2a2c'))
    g.append(C(cx, cy, r * 0.8, '#d2cec5'))
    g.append(P([(cx - 0.09, cy + 0.05), (cx - 0.05, cy - r * 0.62), (cx + 0.05, cy - r * 0.62), (cx + 0.09, cy + 0.05)], '#8a6a2c'))
    g.append(P([(cx - 0.05, cy - 0.07), (cx + r * 0.45, cy + r * 0.2), (cx + r * 0.42, cy + r * 0.3), (cx - 0.05, cy + 0.07)], '#8a6a2c'))
    ex = fb + (orr - fb) * 0.5
    g.append(E(ex, cy, 0.42, r * 0.9, '#2b2a2c'))
    g.append(E(ex, cy, 0.28, r * 0.7, '#d8d0c2'))
    # the onion dome: shade on the left, verdigris, sun on the right, ribs and a gilt knob
    dl, dr = span(dome, 69.2)
    DW = dr - dl
    g.append(P(dome, VERD))
    g.append(P(box(dome, x1=dl + 0.22 * DW), mix(mul(VERD, 0.7), SKY, 0.06)))
    g.append(P(box(dome, x0=dl + 0.22 * DW, x1=dl + 0.36 * DW), mul(VERD, 0.86)))
    g.append(P(box(dome, x0=dl + 0.6 * DW), mix(lit(VERD), '#ffffff', 0.12)))
    g.append(P(box(dome, x0=dl + 0.7 * DW, x1=dl + 0.82 * DW), mix(lit(VERD), '#ffffff', 0.28)))
    g.append(P(box(dome, x0=dl + 0.94 * DW), mul(lit(VERD), 0.9)))
    for fr in (0.1, 0.24, 0.38, 0.52, 0.66, 0.8, 0.9):                                     # ribs following the curve
        left, right = [], []
        for yy in [63.7 + 0.5 * j for j in range(17)]:
            sp = span(dome, yy)
            if not sp:
                continue
            xx = sp[0] + (sp[1] - sp[0]) * fr
            left.append((xx - 0.055, yy))
            right.append((xx + 0.055, yy))
        if len(left) > 2:
            col = mul(VERD, 0.78) if fr < 0.6 else mix(lit(VERD), '#ffffff', 0.04)
            g.append(P(left + right[::-1], col))
    g.append(R(dl - 0.15, 71.15, dr + 0.15, 71.7, SF))                                       # the dome's ring
    g.append(R(dr - 1.6, 71.15, dr + 0.15, 71.7, lit(STONE)))
    bx, by, br = i_ball
    g.append(R(bx - 0.15, by - 0.1, bx + 0.15, by + 0.9, mul(GILT, 0.8)))
    g.append(C(bx, by, br, GILT))
    g.append(C(bx + 0.17, by - 0.14, br * 0.42, '#f3da98'))
    cx0, cy0, cw, chh = i_cross
    g.append(R(cx0, cy0, cx0 + cw, cy0 + chh, GILT))
    return '\n'.join(g)


def frauenkirche():
    g = []
    # nave wall (north side in shade), the tall windows, the pale cornice frieze under the roof
    nave = poly(35)
    g.append(P(nave, front(BRICK)))
    g.append(P(poly(36), dark(BRICK)))                                                    # the choir's turning facet
    for i in range(37, 46):
        wp = poly(i)
        g.append(P(wp, '#3b3842'))
        x0 = min(p[0] for p in wp)
        g.append(R(x0 + 0.48, 114.8, x0 + 0.62, 134, mix(front(STONE), front(BRICK), 0.3)))   # mullion
        g.append(R(x0 - 0.6, 113.0, x0 - 0.42, 134, mul(front(BRICK), 0.88)))              # pier edge
    # the long steep roof: red-brown tiles facing north, in partial sun, rows of small dormers, the ridge
    rf = poly(46)
    RF = mul(slope(mix(FK_ROOF, '#7e4538', 0.3)), 0.93)
    g.append(P(rf, RF))
    g.append(P(box(rf, y0=104.5), mix(RF, '#ffffff', 0.03)))
    g.append(P([(188.16, 111.18), (194.86, 93.56), (198.2, 93.56), (192.6, 111.18)], dark(FK_ROOF)))   # east hip
    g.append(R(194.86, 93.56, 259.45, 94.05, mix(lit(FK_ROOF), RF, 0.3)))                     # ridge tiles
    rnd = random.Random(8)
    for t, y in enumerate((96.4, 99.4, 102.4, 105.4, 108.0)):
        xs = 197.0 + (t % 2) * 2.3 + (111.18 - y) * 0.38 * 0
        while xs < 252:
            xl = xs + rnd.uniform(-0.5, 0.5)
            if rnd.random() < 0.12:
                xs += 4.6
                continue
            g.append(R(xl, y + 0.25, xl + 0.7, y + 0.85, mul(RF, 0.6)))                        # the little dormer
            g.append(P([(xl - 0.15, y + 0.28), (xl + 0.35, y - 0.12), (xl + 0.85, y + 0.28)], mix(lit(FK_ROOF), RF, 0.35)))
            xs += 4.6
    g.append(R(188.6, 109.7, 259.45, 110.75, mul(RF, 0.8)))                                   # eave
    g.append(R(189.2, 110.75, 259.45, 111.8, front(STONE)))                                   # cornice frieze
    x = 189.6
    while x < 259:
        g.append(R(x, 111.05, x + 0.75, 111.55, mul(front(STONE), 0.84)))
        x += 1.6
    g.append(R(189.2, 111.8, 259.45, 112.15, mul(front(BRICK), 0.78)))
    g.append(P(poly(61), RF))
    # the towers: south (right) one behind the north one
    g.append(tower(62, (259.45, 62.81, 0.56), (259.33, 62.11, 0.24, 0.69), (258.78, 89.42, 1.52),
                   [(255.9, 73.58, 0.54, 0.96), (258.06, 73.58, 0.54, 0.96), (260.25, 73.58, 0.54, 0.96)],
                   [(256.41, 77.06, 82.61), (258.6, 77.06, 82.61)],
                   [(257.53, 98.96, 102.07), (257.53, 109.68, 112.8), (257.53, 120.4, 123.5)]))
    g.append(tower(85, (246.5, 62.81, 0.56), (246.38, 62.11, 0.24, 0.69), (245.83, 89.42, 1.52),
                   [(242.97, 73.58, 0.54, 0.96), (245.12, 73.58, 0.54, 0.96), (247.3, 73.58, 0.54, 0.96)],
                   [(243.46, 77.06, 82.61), (245.65, 77.06, 82.61)],
                   [(244.58, 98.96, 102.07), (244.58, 109.68, 112.8), (244.58, 120.4, 123.5)]))
    return '\n'.join(g)


def alter_peter():
    """St. Peter: cream plaster tower, gallery, green copper clock bulb, open lantern, small bulb and the spire."""
    g = []
    pts = poly(6)
    CREAM = '#e2d3bc'
    shaft = box(pts, y0=94.8)
    g.append(P(shaft, front(CREAM)))
    g.append(P(box(shaft, x0=189.0), lit(CREAM)))
    for y in (100.0, 108.0, 116.0, 124.0):                                    # blind-arcade friezes
        g.append(R(182.3, y, 189.0, y + 0.35, mul(front(CREAM), 0.86)))
        g.append(R(189.0, y, 190.71, y + 0.35, mul(lit(CREAM), 0.9)))
    for (wx, wy) in ((184.71, 100.6), (186.6, 100.6), (184.71, 104.0), (186.6, 104.0), (185.6, 111.0), (185.6, 118.5)):
        g.append(P([(wx, wy + 2.2), (wx, wy + 0.3), (wx + 0.25, wy), (wx + 0.5, wy + 0.3), (wx + 0.5, wy + 2.2)], OPEN))
    top = box(pts, y1=94.8)
    g.append(P(top, mix(VERD, '#7d9a88', 0.4)))
    g.append(P(box(top, x0=187.4), mix(lit(VERD), '#ffffff', 0.15)))
    g.append(P(box(top, x1=183.6, y0=88.0), mul(VERD, 0.78)))
    g.append(R(181.88, 93.9, 191.12, 94.8, '#3b3c40'))                         # gallery railing
    g.append(R(181.88, 94.8, 191.12, 95.25, mul(front(CREAM), 0.8)))
    for (cx, cy, rx) in ((184.6, 91.1, 0.78), (188.5, 91.1, 0.62)):               # clocks on the bulb
        g.append(E(cx, cy, rx, 0.82, '#2b2a2c'))
        g.append(E(cx, cy, rx * 0.78, 0.64, '#ece9e0'))
    for i in (12, 13, 14):                                                        # the open lantern
        a = ELS[i][1]
        x, y, w, h = (float(attr(a, k)) for k in ('x', 'y', 'width', 'height'))
        g.append(P([(x, y + h), (x, y + 0.3), (x + w / 2, y), (x + w, y + 0.3), (x + w, y + h)], '#36393d'))
    g.append(R(184.53, 84.66, 188.47, 85.0, mix(lit(VERD), '#ffffff', 0.1)))
    # ball and cross, gilt
    g.append(C(186.5, 72.03, 0.49, GILT))
    g.append(R(186.39, 69.96, 186.61, 71.68, GILT))
    g.append(R(186.08, 70.58, 186.92, 70.78, GILT))
    return '\n'.join(g)


def rathaus():
    """The Neues Rathaus: dark slate roofs with copper turrets and a stepped stone gable, the grey limestone tower."""
    g = []
    LIME = '#c4bdac'
    k = 0.05
    blk = poly(20)
    g.append(P(blk, hz(slope('#585b63'), k)))
    gable = [(153, 124), (153, 120.5), (154.2, 120.5), (154.2, 118.6), (155.3, 118.6), (155.3, 116.8), (156.4, 116.8),
             (156.4, 115), (157.4, 114.7), (158.4, 115), (158.4, 116.8), (159.5, 116.8), (159.5, 118.6), (160.4, 118.6),
             (160.4, 124)]
    g.append(P(gable, hz(front(LIME), k)))
    g.append(P(box(gable, x0=159.4), hz(lit(LIME), k)))
    for (wx, wy) in ((155.3, 119.7), (157.05, 117.4), (157.05, 120.4), (158.8, 119.7)):
        g.append(R(wx, wy, wx + 0.5, wy + 1.4, hz(OPEN, k)))
    g.append(P([(163, 116.4), (163, 115.6), (163.8, 114.9), (164.6, 115.6), (164.6, 116.4)], hz(front(COPPER), k)))
    g.append(P([(163.8, 114.9), (164.6, 115.6), (164.6, 116.4), (164.0, 116.4)], hz(lit(COPPER), k)))
    g.append(R(161, 116.4, 168.6, 116.7, hz(lit('#585b63'), k)))                       # ridge catching the sun
    g.append(R(168.6, 113.4, 169.81, 124, hz(lit('#585b63'), k)))
    g.append(P([(183.02, 111.4), (183.59, 107.8), (184.16, 111.4)], hz(lit(LIME), k)))   # pinnacle
    g.append(P(poly(21), hz(front(LIME), k)))
    for dx in (161.4, 164.9, 180.4, 183.6):                                               # dormers on the slate roof
        g.append(R(dx, 118.8, dx + 0.8, 120.0, hz(front('#cfcac0'), k)))
        g.append(R(dx + 0.2, 119.2, dx + 0.6, 120.0, hz(OPEN, k)))
        g.append(P([(dx - 0.1, 118.8), (dx + 0.4, 118.2), (dx + 0.9, 118.8)], hz(lit('#585b63'), k)))
    # the tower: shaft, galleries, the octagonal lantern stages and the spire
    t = poly(22)
    TF = front(LIME)
    g.append(P(t, TF))
    g.append(P(box(t, x0=177.6, y0=93.2), lit(LIME)))
    g.append(P(box(t, x0=176.4, y1=93.2, y0=81.1), lit(LIME)))
    g.append(P(box(t, x0=174.55, y1=81.1), lit(LIME)))
    g.append(P(box(t, x1=171.0, y0=86.0, y1=93.2), mul(TF, 0.88)))
    g.append(P(box(t, x1=172.9, y0=73.0, y1=81.1), mul(TF, 0.9)))
    for i in range(25, 35):
        a = ELS[i][1]
        x, y, w, h = (float(attr(a, k_)) for k_ in ('x', 'y', 'width', 'height'))
        g.append(P([(x, y + h), (x, y + 0.35), (x + w / 2, y), (x + w, y + 0.35), (x + w, y + h)], '#3f4046'))
    for y in (93.2, 96.73, 89.63, 86.15, 80.68):                                         # galleries and cornices
        sp = span(t, y + 0.2)
        if sp:
            g.append(R(sp[0], y, sp[1], y + 0.38, mix(TF, '#ffffff', 0.2)))
            g.append(R(max(sp[0], 176.4 if y < 93 else 177.6), y, sp[1], y + 0.38, mix(lit(LIME), '#ffffff', 0.3)))
    # tracery: blind lancets up the shaft, the clock, the pinnacles' shadow lines
    for y in (99.0, 104.6, 110.2, 123.6, 129.0):
        for x in (170.75, 172.35, 173.95, 175.55):
            g.append(P([(x, y + 4.0), (x, y + 0.45), (x + 0.38, y), (x + 0.76, y + 0.45), (x + 0.76, y + 4.0)],
                       mul(TF, 0.84)))
        g.append(R(177.95, y + 0.4, 178.5, y + 3.8, mul(lit(LIME), 0.88)))
    g.append(C(173.9, 118.4, 1.25, '#3a3b40'))
    g.append(C(173.9, 118.4, 1.0, '#d4bf8e'))
    g.append(R(173.85, 117.6, 173.97, 118.45, '#3a3b40'))
    g.append(R(177.45, 96.9, 177.62, 133.6, mul(TF, 0.78)))
    # the spire: crockets catching the sun on its right edge, the Kindl on top
    for j in range(6):
        y = 75.0 + j * 1.0
        sp = span(t, y)
        if sp:
            g.append(R(sp[1] - 0.18, y, sp[1] + 0.12, y + 0.2, lit(LIME)))
            g.append(R(sp[0] - 0.12, y, sp[0] + 0.18, y + 0.2, mul(TF, 0.85)))
    return '\n'.join(g)


def mariahilf():
    """Mariahilfkirche in the Au, 1.5 km behind the old town: buff stone openwork spire, hazed."""
    g = []
    k = 0.24
    BUFF = '#c3a888'
    pts = poly(5)
    g.append(P(pts, hz(front(BUFF), k)))
    g.append(P(box(pts, x0=199.6, y1=96.5), hz(lit(BUFF), k)))
    g.append(P(box(pts, x0=200.6, y0=96.5), hz(lit(BUFF), k)))
    # openwork: rows of small openings, crocket notches
    for j in range(8):
        y = 84.0 + j * 1.55
        sp = span(pts, y)
        if not sp:
            continue
        cx = (sp[0] + sp[1]) / 2
        w = (sp[1] - sp[0]) * 0.32
        g.append(P([(cx - w / 2, y + 0.8), (cx, y), (cx + w / 2, y + 0.8)], hz(OPEN, k + 0.1)))
    for y in (99.0, 104.0, 110.0, 116.0, 122.0):
        g.append(R(197.6, y, 198.2, y + 2.6, hz(OPEN, k)))
        g.append(R(199.3, y, 199.9, y + 2.6, hz(OPEN, k)))
    g.append(R(196.56, 96.8, 202.44, 97.34, hz(lit(BUFF), k)))
    return '\n'.join(g)


def copper_clock_tower(rnd):
    """The green copper clock tower that stands at the foot of the north tower in the photos from the hill."""
    g = []
    x0, x1, top = 230.0, 238.4, 126.2
    side = x1 - 1.9
    CU = "#5f8c79"
    g.append(R(x0, top, x1, 175, front(CU)))
    g.append(R(side, top, x1, 175, lit(CU)))
    g.append(R(x0 - 0.25, top - 0.55, x1 + 0.25, top + 0.1, mix(front(CU), '#ffffff', 0.12)))      # cornice
    g.append(R(side, top - 0.55, x1 + 0.25, top + 0.1, mix(lit(CU), '#ffffff', 0.2)))
    g.append(P([(x0 + 0.9, top - 0.55), (x0 + 2.2, top - 1.7), (x1 - 2.2, top - 1.7), (x1 - 0.9, top - 0.55)], front(CU)))
    g.append(P([(x1 - 2.2, top - 1.7), (x1 - 0.9, top - 0.55), (x1 - 1.9, top - 0.55)], lit(CU)))
    g.append(R((x0 + x1) / 2 - 0.5, top - 2.9, (x0 + x1) / 2 + 0.5, top - 1.7, front(CU)))     # lantern
    g.append(R((x0 + x1) / 2 + 0.1, top - 2.9, (x0 + x1) / 2 + 0.5, top - 1.7, lit(CU)))
    for cx in (x0 + 1.9, x0 + 4.6):
        g.append(C(cx, top + 2.2, 0.95, '#2f3d38'))
        g.append(C(cx, top + 2.2, 0.74, '#cfccc2'))
    g.append(E(side + 0.95, top + 2.2, 0.42, 0.95, '#2f3d38'))
    g.append(E(side + 0.95, top + 2.2, 0.3, 0.74, '#e6e2d8'))
    for y in (top + 4.3, top + 7.4):
        g.append(R(x0, y - 0.4, x1, y - 0.12, mix(front(CU), '#ffffff', 0.15)))
        for x in (x0 + 0.7, x0 + 2.2, x0 + 3.7, x0 + 5.1):
            g.append(R(x, y, x + 0.8, y + 1.9, '#2f3a37'))
    return '\n'.join(g)


# ------------------------------------------------------------------ the park in front
def park(rnd):
    """The trees on the slope of the Olympiapark below the hill, filling the bottom under the forecast strip.
    Each depth row is painted in passes (shade, crown, sunlit side) so the crowns of one colour merge."""
    g = []
    greens = [('#4b673b', '#394f2e', '#61804f'), ('#52703f', '#3e5733', '#6a8955'), ('#465f36', '#33492a', '#5a7748'),
              ('#5a7444', '#435a36', '#73905a')]
    g.append(R(-6, 154, 392, 175, '#33462b'))
    for (yb, rmin, rmax, step) in ((147.0, 1.6, 2.8, 1.3), (149.6, 2.4, 4.0, 1.35), (154.0, 4.0, 6.5, 1.4)):
        nn = 10 if yb < 148 else 8
        passes = [{}, {}, {}]
        x = -8 + rnd.uniform(0, 3)
        while x < 395:
            gi = rnd.randrange(4)
            m, sh, li = greens[gi]
            r = rnd.uniform(rmin, rmax) * (1.35 if rnd.random() < 0.12 else 1)
            cy = yb + rnd.uniform(-1.4, 1.4) + r * 0.7
            passes[0].setdefault(sh, []).append(EP(x, cy + r * 0.3, r * 1.15, r * 1.05, sh, n=nn, rnd=rnd))
            passes[1].setdefault(m, []).append(EP(x - r * 0.15, cy - r * 0.05, r * 0.95, r * 0.88, m, n=nn, rnd=rnd))
            passes[2].setdefault(li, []).append(EP(x + r * 0.4, cy - r * 0.3, r * 0.48, r * 0.5, li, n=6, rnd=rnd))
            x += r * rnd.uniform(step, step + 0.5)
        for p in passes:
            for col in sorted(p):
                g.extend(p[col])
    return '\n'.join(g)


DEFS = '''
<linearGradient id="gHills" gradientUnits="userSpaceOnUse" x1="0" y1="115" x2="0" y2="130"><stop offset="0" stop-color="#6e8398"/><stop offset="1" stop-color="#5d7287"/></linearGradient>
'''


def build():
    rnd = random.Random(SEED)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % DEFS]
    out.append(alps())
    out.append(foothills())
    at3, over3 = envelope(poly(3), 160)
    at4, over4 = envelope(poly(4), 166)
    at8, over8 = envelope(poly(108), 166)
    at9, over9 = envelope(poly(109), 173)
    NEAR = 6.5           # the near row stands this much lower than the front row's outline
    TREES = 148.5        # the park's crowns start about here

    def hide(*fs):
        """The y below which the given (later) rows hide everything over [x0, x1]."""
        def cut(x0, x1):
            return max(min(f(x0 + (x1 - x0) * i / 6) for f in fs) for i in range(7))
        return cut
    near_at = lambda x: at9(x) + NEAR
    trees_at = lambda x: TREES
    # far city: Isarvorstadt, Au and Giesing, 5-7 km (widths in metres)
    out.append(town_row(over3, -6, 392, rnd, 0.42, 0.5, {'hip': 0.6, 'mansard': 0.25, 'modern': 0.15}, 10, 22,
                        detail=False, cut=hide(at4, at9)))
    # mid city: the old town around and behind the landmarks
    out.append(town_row(over4, -6, 392, rnd, 0.6, 0.26, {'hip': 0.5, 'mansard': 0.35, 'gable': 0.05, 'modern': 0.06,
                                                          'trees': 0.04}, 11, 24, cut=hide(at8, at9)))
    out.append(mariahilf())
    out.append(alter_peter())
    out.append(rathaus())
    out.append(frauenkirche())
    # the hero row: Altstadt houses in front of the cathedral
    out.append(town_row(over8, 150, 230.0, rnd, 0.76, 0.09, {'mansard': 0.55, 'hip': 0.4, 'gable': 0.05}, 9, 18,
                        cut=hide(at9)))
    out.append(copper_clock_tower(rnd))
    out.append(town_row(over8, 238.4, 240.0, rnd, 0.76, 0.09, {'hip': 1.0}, 1, 3, cut=hide(at9)))
    # front row: Maxvorstadt and the Kunstareal
    out.append(town_row(over9, -6, 392, rnd, 0.92, 0.04,
                        {'mansard': 0.42, 'hip': 0.3, 'modern': 0.12, 'gable': 0.03, 'trees': 0.13}, 12, 26, gaps=0.15,
                        cut=hide(near_at, trees_at)))
    # near row: the blocks along the Mittlerer Ring and the institutes below the hill
    out.append(town_row(over9, -6, 392, rnd, 1.08, 0.02,
                        {'mansard': 0.3, 'hip': 0.25, 'modern': 0.3, 'trees': 0.15}, 14, 30, gaps=0.2,
                        cut=hide(trees_at), lift=NEAR))
    out.append(park(rnd))
    out.append('</svg>')
    open(OUT, 'w').write('\n'.join(s for s in out if s))


build()
print('ok', OUT)
