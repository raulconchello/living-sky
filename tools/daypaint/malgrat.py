#!/usr/bin/env python3
"""Malgrat de Mar's painted day skyline (assets/skylines/malgrat_day.svg), drawn from photos of the real place.

Keeps the hand-drawn church, Torreta, hill, pines and ridges (geometry from malgrat_night.svg) and rebuilds the town:
  * back row (gMid envelope): old town and, to the left, the taller apartment blocks and hotels along the coast
  * front row (gOld envelope): the Passeig Maritim front: 3-5 storey apartment blocks with balcony bands and flat
    roofs, mixed with older 2-3 storey houses under low terracotta hip roofs
  * promenade: tamarisks, palms and the blue lamp posts, then the sand slope of the beach and the sea
Real proportions at the town-landmark scale (1 m ~ 1.4 dp): a storey is about 4 dp, a window 1.5 x 2 dp.

The sun stays on the left: from this view (looking west-north-west) it moves from behind-left in the morning to
ahead-left in the evening, so walls facing left are lit and the right-hand sides and slopes are in shade.

usage: tools/daypaint/malgrat.py assets/skylines/malgrat_night.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/malgrat_day.svg
References (Wikimedia Commons): see "credits" in assets/skylines/malgrat.json.
"""
import random
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 11
svg = open(SRC).read()
ELS = re.findall(r'<(path|rect)\b([^>]*?)/?>', svg)


def attr(a, k):
    m = re.search(r'\b%s="([^"]*)"' % k, a)
    return m.group(1) if m else None


def subpaths(d):
    return [[(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', sp)]
            for sp in re.findall(r'M[^M]*', d)]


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


def envelope(d):
    """top(x): the highest point (smallest y) of an outline's top edge over [a, b]."""
    pts = [p for p in subpaths(d)[0] if p[1] < 160]

    def at(x):
        best = 999
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if min(ax, bx) - 1e-6 <= x <= max(ax, bx) + 1e-6:
                y = min(ay, by) if abs(bx - ax) < 1e-6 else ay + (by - ay) * (x - ax) / (bx - ax)
                best = min(best, y)
        return best

    def over(a, b, n=12):
        ys = [at(a + (b - a) * i / n) for i in range(n + 1)]
        return sum(ys) / len(ys), min(ys)
    return over


# ------------------------------------------------------------------ palette (from the reference photos)
HAZE = '#b8c5d3'
WALL_OLD = ['#f2eee6', '#efe7d8', '#eadbbd', '#ecd8a6', '#dfc18c', '#e8c3a6', '#f0e9dc', '#d8cdbb', '#e4d2b4',
            '#b4674b', '#f3efe8', '#e9d9c4']
WALL_BLOCK = ['#f1eee9', '#ebe3d3', '#eee5cf', '#e6d6bd', '#e9cdb5', '#dcd8d1', '#f2efe9', '#ad6248', '#e3cfae']
ROOF = ['#b8623f', '#c06d48', '#a95a3c', '#c27652', '#ad6a4f', '#b45e43']
WIN = '#3c4048'
SHUT = ['#5f7f68', '#7a5a43', '#d6c6a3', '#e8e4dc', '#55705f']
AWN = ['#3f7d6a', '#cf7b3b', '#cbb58b', '#4f6f9a', '#e6e1d6']
CHURCH = dict(lit='#d9bd90', shade='#ac906b', wall='#d2b488', wallS='#ae9270', cornice='#e8d4ab', dome='#a2725a',
              roof='#b0613f', open='#3b3337')


def haze(c, k):
    return mix(c, HAZE, k)


# ------------------------------------------------------------------ buildings
def window(g, x, y, w, h, rnd, k, shutters=True, balcony=False, wall='#eeeeee'):
    g.append(R(x, y, x + w, y + h, haze(WIN, k)))
    if shutters:
        r = rnd.random()
        if r < 0.45:     # roll-down blind part way down
            g.append(R(x, y, x + w, y + h * rnd.choice([0.25, 0.4, 0.55, 0.7]), haze(rnd.choice(SHUT[2:4]), k)))
        elif r < 0.75:   # louvred shutters open to both sides
            c = haze(rnd.choice(SHUT[:2] + SHUT[4:]), k)
            sw = w * 0.42
            g.append(R(x - sw, y, x, y + h, c))
            g.append(R(x + w, y, x + w + sw, y + h, c))
    if balcony:
        g.append(R(x - 0.45, y + h, x + w + 0.45, y + h + 0.32, haze(mul(wall, 1.04), k)))         # slab
        g.append(R(x - 0.45, y + h + 0.32, x + w + 0.45, y + h + 0.6, haze(mul(wall, 0.72), k)))   # its shadow
        g.append(R(x - 0.45, y + h - 1.0, x + w + 0.45, y + h - 0.82, haze('#2f3035', k), 0.75))   # iron railing
        for xx in (x - 0.45, x + w + 0.27):
            g.append(R(xx, y + h - 1.0, xx + 0.18, y + h, haze('#2f3035', k), 0.75))


def old_house(g, x, w, top, rnd, k, storey):
    wall = rnd.choice(WALL_OLD)
    flat = rnd.random() < (0.22 if k > 0.1 else 0.32)
    rh = 0 if flat else rnd.uniform(1.5, 2.2)
    eave = top + rh
    g.append(R(x, eave, x + w, 160, haze(wall, k)))
    if flat:   # terrace: parapet cap, sometimes a stair box set back
        g.append(R(x, top, x + w, top + 0.4, haze(mul(wall, 1.05), k)))
        g.append(R(x, top + 0.4, x + w, top + 0.75, haze(mul(wall, 0.82), k)))
        if w > 7 and rnd.random() < 0.6:
            bw = rnd.uniform(2.5, 3.8)
            bx = x + rnd.uniform(1.0, w - bw - 1.0)
            g.append(R(bx, top - 2.6, bx + bw, top, haze(mul(wall, 0.93), k)))
            g.append(R(bx + bw * 0.62, top - 2.6, bx + bw, top, haze(mul(wall, 0.78), k)))
    else:      # low Catalan hip roof, seen nearly edge-on
        rc = haze(rnd.choice(ROOF), k)
        s = rh * 1.7
        g.append(P([(x - 0.35, eave), (x + s, top), (x + w - s, top), (x + w + 0.35, eave)], rc))
        g.append(P([(x + w - s, top), (x + w + 0.35, eave), (x + w - s * 0.2, eave)], mul(rc, 0.82)))
        g.append(R(x - 0.35, eave - 0.3, x + w + 0.35, eave, mul(rc, 0.85)))                     # eave tiles
        g.append(R(x, eave, x + w, eave + 0.45, haze(mul(wall, 0.72), k)))                       # eave shadow
    # windows: 1-3 per storey, balconies on the upper floors
    n = max(1, min(3, int(w / 3.6)))
    ww, wh = 1.45, 2.3
    gap = (w - n * ww) / (n + 1)
    y = eave + 1.5
    row = 0
    while y < 140:
        for i in range(n):
            wx = x + gap + i * (ww + gap)
            window(g, wx, y, ww, wh, rnd, k, balcony=(row == 0 and rnd.random() < 0.6) or rnd.random() < 0.3, wall=wall)
        y += storey
        row += 1
    return wall


def block(g, x, w, top, rnd, k, storey, hotel=False):
    wall = rnd.choice(WALL_BLOCK)
    g.append(R(x, top, x + w, 160, haze(wall, k)))
    g.append(R(x, top, x + w, top + 0.45, haze(mul(wall, 1.05), k)))
    # rooftop: stair box and lift housing, sometimes a railing
    if rnd.random() < 0.8:
        bw = rnd.uniform(3, 5.5)
        bx = x + rnd.uniform(1, max(1.1, w - bw - 1))
        g.append(R(bx, top - 2.8, bx + bw, top, haze(mul(wall, 0.9), k)))
        g.append(R(bx + bw * 0.65, top - 2.8, bx + bw, top, haze(mul(wall, 0.75), k)))
    style = rnd.choices(['recess', 'rail', 'grid'], [0.45, 0.3, 0.25])[0]
    if style == 'grid':   # older block: a plain window grid with small iron balconies
        n = max(2, int(w / 3.4))
        gap = (w - n * 1.45) / (n + 1)
        y = top + 1.3
        while y < 141:
            for i in range(n):
                window(g, x + gap + i * (1.45 + gap), y, 1.45, 2.2, rnd, k, balcony=rnd.random() < 0.55, wall=wall)
            y += storey
        return wall
    # balcony bands: a deep recess per storey behind a solid parapet (or a railing); some awnings
    span = rnd.choice([(0.08, 0.92), (0.0, 1.0), (0.15, 0.85)])
    bays = max(2, int(w / rnd.uniform(4.5, 6.5)))
    awn = rnd.random() < (0.25 if hotel else 0.55)
    awc = rnd.choice(AWN)
    y = top + 1.0
    while y < 141:
        rx0, rx1 = x + w * span[0], x + w * span[1]
        g.append(R(rx0, y, rx1, y + storey - 1.4, haze(mul(wall, 0.58 if style == 'recess' else 0.68), k)))  # recess
        bw = (rx1 - rx0) / bays
        for b in range(bays):                                                              # doors at the back
            bx = rx0 + b * bw + bw * 0.28
            g.append(R(bx, y + 0.5, bx + bw * 0.44, y + storey - 1.4, haze(WIN, k)))
            if awn and rnd.random() < 0.6:
                g.append(R(rx0 + b * bw + 0.2, y, rx0 + (b + 1) * bw - 0.2, y + 0.9, haze(awc, k)))
            if b > 0:                                                                      # dividing walls
                g.append(R(rx0 + b * bw - 0.25, y, rx0 + b * bw + 0.25, y + storey - 1.4, haze(mul(wall, 0.85), k)))
        if style == 'recess':
            g.append(R(rx0 - 0.2, y + storey - 1.4, rx1 + 0.2, y + storey - 0.35, haze(mul(wall, 1.03), k)))  # parapet
        else:
            g.append(R(rx0, y + storey - 1.4, rx1, y + storey - 0.35, haze(mul(wall, 0.68), k)))
            g.append(R(rx0 - 0.2, y + storey - 1.45, rx1 + 0.2, y + storey - 1.22, haze('#2f3035', k), 0.8))  # railing
            g.append(R(rx0 - 0.2, y + storey - 0.6, rx1 + 0.2, y + storey - 0.35, haze(mul(wall, 1.05), k)))
        g.append(R(rx0 - 0.2, y + storey - 0.35, rx1 + 0.2, y + storey, haze(mul(wall, 0.7), k)))         # slab shadow
        y += storey
    return wall


def row(over, xa, xb, rnd, k, storey, mode):
    """Fill [xa, xb] with buildings whose tops follow the outline envelope; returns svg and the tops for side walls."""
    g, tops = [], []
    x = xa
    while x < xb:
        if mode == 'back':
            big = (x < 150 and rnd.random() < 0.5) or (x > 255 and rnd.random() < 0.2)
        else:
            big = (x < 160 and rnd.random() < 0.5) or (x > 250 and rnd.random() < 0.3)
        w = rnd.uniform(16, 26) if big else rnd.uniform(7, 12)
        w = min(w, xb - x + 0.01) if xb - x - w < 4 else w
        mean, hi = over(x, x + w)
        if big and x < 160:   # the apartment blocks and hotels along the coast to the south-west stand taller
            top = mean - (rnd.uniform(4, 10) if mode == 'back' else rnd.uniform(2, 6))
        else:
            top = mean - (rnd.uniform(1.5, 5) if big else rnd.uniform(-0.5, 1.5))
        # quantise to whole storeys above the promenade (y ~ 137 at the front, ~133 behind)
        ground = 137.0 if mode == 'front' else 133.0
        n = max(1, round((ground - top) / storey))
        top = ground - n * storey - 0.8
        if 162 < x + w and x < 248:      # never over the church's lower walls more than the outline did
            top = max(top, hi)
        if big:
            wall = block(g, x, w, top, rnd, k, storey, hotel=(mode == 'back' and x < 150))
        else:
            wall = old_house(g, x, w, top, rnd, k, storey)
        tops.append((x, x + w, top, wall))
        x += w
    # side walls in shade where a building stands above its right-hand neighbour (sun from the left)
    for (a0, a1, at, aw), (b0, b1, bt, bw_) in zip(tops, tops[1:]):
        if at < bt - 1:
            g.append(R(a1 - 0.9, at, a1, bt, haze(mul(aw, 0.74), k)))
    return '\n'.join(g)


# ------------------------------------------------------------------ promenade, beach and sea
def promenade(rnd, palms_d):
    g = []
    # sea: shallow blue-green under the beach, deeper below
    g.append('<rect x="-6" y="138.6" width="392" height="34" fill="url(#gSeaDay)"/>')
    for i in range(26):   # soft sun glints, more of them towards the sun (left)
        x = rnd.uniform(-5, 280) ** 1.0
        y = rnd.uniform(140.5, 150)
        w = rnd.uniform(3, 14) * (1.2 - x / 380)
        g.append(R(x, y, x + w, y + 0.28, '#e9f1f4', 0.35 + 0.3 * (1 - x / 380)))
    # beach: the sand slope facing us, a darker wet band and the foam line
    g.append(P([(-6, 135.6), (392, 135.6), (392, 139.4), (-6, 139.4)], 'url(#gSand)'))
    g.append(R(-6, 138.75, 392, 139.35, '#bba67f'))
    g.append(R(-6, 139.25, 392, 139.75, '#f1f3ef', 0.9))
    # promenade: tamarisks (grey-green, irregular crowns) on thin trunks
    x = -4
    while x < 390:
        x += rnd.uniform(9, 15)
        cx, cy = x, rnd.uniform(130.6, 132.2)
        g.append(R(cx - 0.22, cy + 1.2, cx + 0.22, 136.3, '#6a5a48'))
        lit, sh = rnd.choice([('#7d8a5a', '#5e6c45'), ('#738257', '#566440'), ('#87925f', '#66734a')])
        for j in range(7):
            ox, oy = rnd.uniform(-2.6, 2.6), rnd.uniform(-1.3, 1.0)
            rx, ry = rnd.uniform(1.4, 2.4), rnd.uniform(1.0, 1.6)
            g.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s"/>' % (cx + ox, cy + oy + 0.5, rx, ry, sh))
        for j in range(4):
            ox, oy = rnd.uniform(-2.2, 1.6), rnd.uniform(-1.5, 0.0)
            g.append('<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s"/>' % (cx + ox, cy + oy, rnd.uniform(1.0, 1.8),
                                                                                       rnd.uniform(0.7, 1.1), lit))
    # the blue lamp posts: a pole with a curved arm and a small head
    x = 2
    while x < 390:
        x += rnd.uniform(19, 27)
        g.append(R(x - 0.16, 127.0, x + 0.16, 136.4, '#3461b8'))
        g.append('<path d="M%.2f,127.2 Q%.2f,126.1 %.2f,126.6" fill="none" stroke="#3461b8" stroke-width="0.3"/>' % (x, x + 1.0, x + 1.9))
        g.append('<ellipse cx="%.2f" cy="%.2f" rx="0.6" ry="0.28" fill="#2c549f"/>' % (x + 2.0, 126.85))
    # palms: the hand-drawn ones, trunks brown and fronds green
    for sp in subpaths(palms_d):
        xs = [p[0] for p in sp]
        ys = [p[1] for p in sp]
        trunk = len(sp) == 4 and (max(ys) - min(ys)) > 6
        c = '#8a7458' if trunk else ('#5d7a40' if min(ys) < 126.4 else '#4b6535')
        pts = sp if not trunk else [(x, min(136.4, y)) for x, y in sp]
        g.append(P(pts, c))
    return '\n'.join(g)


DEFS = '''
<linearGradient id="gFarD" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a9b8c6"/><stop offset="1" stop-color="#b9c5d1"/></linearGradient>
<linearGradient id="gFar2D" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b9c6d3"/><stop offset="1" stop-color="#c5d0db"/></linearGradient>
<linearGradient id="gHillD" gradientUnits="userSpaceOnUse" x1="0" y1="105" x2="0" y2="134"><stop offset="0" stop-color="#5a7146"/><stop offset="1" stop-color="#46593a"/></linearGradient>
<linearGradient id="gPine" gradientUnits="userSpaceOnUse" x1="0" y1="105" x2="0" y2="127"><stop offset="0" stop-color="#6c8750"/><stop offset="0.45" stop-color="#4c683b"/><stop offset="1" stop-color="#3a5030"/></linearGradient>
<linearGradient id="gPine2" gradientUnits="userSpaceOnUse" x1="0" y1="105" x2="0" y2="127"><stop offset="0" stop-color="#607d48"/><stop offset="0.45" stop-color="#435e35"/><stop offset="1" stop-color="#33472b"/></linearGradient>
<linearGradient id="gSand" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6d2a6"/><stop offset="1" stop-color="#d3bb8c"/></linearGradient>
<linearGradient id="gSeaDay" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6aa2b4"/><stop offset="0.25" stop-color="#4f88a8"/><stop offset="1" stop-color="#2f5f86"/></linearGradient>
'''


def church_fill(f):
    m = CHURCH
    return {
        'url(#gMin)': m['lit'], 'url(#gMinF)': m['shade'], 'url(#gWallF)': m['wall'], 'url(#gWallS)': m['wallS'],
        '#d7a468': m['cornice'], '#3b2d29': m['dome'], '#2a2124': m['roof'], '#211b20': m['open'], '#2b2025': m['open'],
    }.get(f, m['wall'])


def build():
    rnd = random.Random(SEED)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % DEFS]
    torreta = ['#9d8566', '#d6c09a', '#c9ad84', '#3d3631', '#ab9172']
    pines = {3: 'url(#gPine)', 9: 'url(#gPine2)', 10: 'url(#gPine)', 11: 'url(#gPine2)'}
    for i, (tag, a) in enumerate(ELS):
        f, d, op = attr(a, 'fill'), attr(a, 'd'), attr(a, 'opacity')
        if i == 0:
            out.append(P(subpaths(d)[0], 'url(#gFar2D)'))
        elif i == 1:
            out.append(P(subpaths(d)[0], 'url(#gFarD)'))
        elif i == 2:
            out.append('<path d="%s" fill="url(#gHillD)"/>' % d)
        elif i in pines:
            out.append('<path d="%s" fill="%s"/>' % (d, pines[i]))
        elif 4 <= i <= 8:
            out.append('<path d="%s" fill="%s"%s/>' % (d, torreta[i - 4], ' opacity="0.8"' if i in (7, 8) else ''))
        elif i == 12:
            out.append(row(envelope(d), -6, 392, rnd, 0.16, 3.6, 'back'))
        elif 52 <= i <= 98:
            c = church_fill(f)
            o = ' opacity="%s"' % op if op else ''
            out.append('<path d="%s" fill="%s"%s/>' % (d, c, o))
        elif i == 99:
            out.append(row(envelope(d), -6, 392, rnd, 0.05, 4.0, 'front'))
        elif i == 138:
            out.append(promenade(rnd, d))
    out.append('</svg>')
    open(OUT, 'w').write('\n'.join(out))


build()
print('ok', OUT)
