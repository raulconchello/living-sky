#!/usr/bin/env python3
"""Chicago's painted day skyline (assets/skylines/chicago_day.svg), drawn from photos of the real place.

The view (chicago.json): from the Museum Campus lakefront by the Shedd Aquarium, looking north-north-west (about
337 deg) across Monroe Harbor at the Loop, Lakeshore East and Streeterville. The signature towers keep the measured
geometry of the current chicago_day.svg (one scale, 0.18 dp per metre, bases at y ~ 136) and get their real materials:
  * Willis Tower: black anodised aluminium and bronze glass, the louvred mechanical belts, white masts
  * 311 South Wacker: pinkish granite and silver glass under its glass crown cylinder
  * Trump Tower: stainless steel and pale blue glass that mirrors the sky, bright setback ledges
  * Aon Center: white granite on fine vertical piers, grey glass between them
  * Two Prudential Plaza: light grey granite with dark window strips, chevron tiers, steel pyramid and spire
  * 875 North Michigan (Hancock): black aluminium and bronze glass, the X braces, the louvred top, white masts
  * St. Regis: blue-green glass in stacked frustums, light where the glass tilts up to the sky, dark where it tilts
    down to the lake, the open blow-through floor
  * behind them: the red CNA Center ("Big Red"), grey-granite Chase Tower with its curved sides, the white Crain
    building and its glass diamond, Aqua's white wavy balconies, limestone and glass towers, hazier further away
  * in front: the Michigan Avenue street wall (cream terracotta, limestone, brown brick), the South Loop on the left,
    Grant Park's trees along the shore, Monroe Harbor in Lake Michigan's teal with moored sailboats, and in the near
    left the Museum Campus lawn, the Lakefront Trail with its lamp posts and the stepped concrete revetment.

Light. The sun is behind the camera. From about 11:00 to sunset it stands behind-LEFT (azimuth 160-260 deg against a
337 deg view); only in the early morning is it behind-right. The Loop stands on the north-south street grid, so from
here every tower shows its south face on the left and its east face on the right: the south faces are in sun all
day, the east faces only in the early morning. So the left faces are lit and the right faces in shade. Glass on the
lit (south) faces mirrors the bright sky around the sun (pale, silvery); glass on the shade (east) faces mirrors the
deep blue sky to the north-east; stone in shade takes the blue of the open sky.

usage: git show d069112:assets/skylines/chicago_day.svg > /var/tmp/chicago_grey.svg   (the grey day SVG it was painted from)
       tools/daypaint/chicago.py /var/tmp/chicago_grey.svg raw.svg [seed]
       tools/daypaint/svgpack.py raw.svg assets/skylines/chicago_day.svg
References (Wikimedia Commons): "credits" in assets/skylines/chicago.json.
"""
import math
import random
import re
import sys

SRC, OUT = sys.argv[1], sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 5
BOATS = True              # Monroe Harbor's moored sailboats (May to October)
svg = open(SRC).read()
ELS = re.findall(r'<(path|rect)\b([^>]*?)/?>', svg)
assert len(ELS) == 318, len(ELS)


def attr(a, k):
    m = re.search(r'\b%s="([^"]*)"' % k, a)
    return m.group(1) if m else None


def pts_of(i):
    """The outline of element i as a list of points (rects as 4 corners)."""
    t, a = ELS[i]
    if t == 'rect':
        x, y, w, h = (float(attr(a, k)) for k in ('x', 'y', 'width', 'height'))
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    d = attr(a, 'd')
    return [(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', re.findall(r'M[^M]*', d)[0])]


def bbox(p):
    xs = [q[0] for q in p]
    ys = [q[1] for q in p]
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


def R(x0, y0, x1, y1, fill, op=None):
    if x1 - x0 <= 0.01 or y1 - y0 <= 0.01:
        return ''
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s"%s/>' % (x0, y0, x1 - x0, y1 - y0, fill, o)


def P(pts, fill, op=None):
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<path d="M%sZ" fill="%s"%s/>' % ('L'.join('%.2f,%.2f' % p for p in pts), fill, o)


def E(cx, cy, rx, ry, fill, op=None):
    o = ' opacity="%.2f"' % op if op is not None else ''
    return '<ellipse cx="%.2f" cy="%.2f" rx="%.2f" ry="%.2f" fill="%s"%s/>' % (cx, cy, rx, ry, fill, o)


def blobs(ells, fill, op=None):
    """Many ellipses of one colour as one path of arcs (svgpack keeps curved paths as they are)."""
    o = ' opacity="%.2f"' % op if op is not None else ''
    d = ''.join('M%.2f,%.2fa%.2f,%.2f 0 1,0 %.2f,0a%.2f,%.2f 0 1,0 %.2f,0Z' % (cx - rx, cy, rx, ry, 2 * rx, rx, ry, -2 * rx)
                for cx, cy, rx, ry in ells)
    return '<path d="%s" fill="%s"%s/>' % (d, fill, o) if ells else ''


def span_at(p, y):
    """x interval of a convex outline at height y, or None."""
    xs = []
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if abs(by - ay) > 1e-9 and min(ay, by) - 1e-6 <= y <= max(ay, by) + 1e-6:
            xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
    return (min(xs), max(xs)) if xs else None


def union(iv):
    iv = sorted(i for i in iv if i)
    out = []
    for a, b in iv:
        if out and a <= out[-1][1] + 0.02:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


# ------------------------------------------------------------------ palette (from the reference photos)
HAZE = '#b6c4d2'          # the haze over the lake: the colour of the sky at the horizon
BASE = 139.0              # buildings are drawn down to here; the trees and the shore cover their feet
LOW = 134.9               # below this the trees hide everything: no texture there


def hz(c, k):
    return mix(c, HAZE, k)


# ------------------------------------------------------------------ occlusion: no texture where it can't be seen
# ENV[c] is the top of whatever stands in front of the layer being drawn, per 0.25 dp column (the tree line at most).
# Floor lines, window rows and mullions are clipped to it, which keeps the file small without changing the look.
RES, X0 = 0.25, -8.0
NCOL = int(400 / RES)
ENV = [LOW] * NCOL


def top_at(p, x):
    """The highest point (smallest y) of a convex outline above x, or None."""
    ys = []
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if abs(bx - ax) > 1e-9 and min(ax, bx) <= x <= max(ax, bx):
            ys.append(ay + (by - ay) * (x - ax) / (bx - ax))
        elif abs(bx - ax) <= 1e-9 and abs(x - ax) < RES / 2:
            ys.append(min(ay, by))
    return min(ys) if ys else None


def set_env(polys):
    """ENV for a layer: the given outlines in front of it, and the tree line."""
    env = [LOW] * NCOL
    for p in polys:
        x0, _, x1, _ = bbox(p)
        for c in range(max(0, int((x0 - X0) / RES)), min(NCOL, int((x1 - X0) / RES) + 1)):
            t = top_at(p, X0 + (c + 0.5) * RES)
            if t is not None and t < env[c]:
                env[c] = t
    ENV[:] = env


def cols(xa, xb):
    return range(max(0, int((xa - X0) / RES)), min(NCOL, int((xb - X0) / RES) + 1))


def hline(g, xa, xb, y, h, col, op=None):
    """A horizontal line, only where it shows above what stands in front."""
    run = None
    for c in cols(xa, xb):
        if ENV[c] > y + h * 0.5:
            a, b = max(xa, X0 + c * RES), min(xb, X0 + (c + 1) * RES)
            if run and a <= run[1] + 1e-6:
                run[1] = b
            else:
                if run:
                    g.append(R(run[0], y, run[1], y + h, col, op))
                run = [a, b]
    if run:
        g.append(R(run[0], y, run[1], y + h, col, op))


def vline(g, xa, xb, y0, y1, col, op=None):
    """A vertical strip, cut off where something stands in front of its lower part."""
    e = max([ENV[c] for c in cols(xa + 0.01, xb - 0.01)] or [LOW])
    g.append(R(xa, y0, xb, min(y1, e), col, op))


def hidden(x0, x1, top):
    return all(ENV[c] <= top + 0.3 for c in cols(x0 + 0.1, x1 - 0.1))


def floors(g, polys, y0, y1, pitch, h, col, op):
    """Floor lines (slab edges, spandrels) across the union of the outlines, one rect per floor and run."""
    y = min(y1, LOW) - pitch * 0.5
    while y > y0 + 0.1:
        runs = union([span_at(p, y + h / 2) for p in polys if bbox(p)[1] < y and bbox(p)[3] > y + h])
        for a, b in runs:
            hline(g, a + 0.05, b - 0.05, y, h, col, op)
        y -= pitch


def mullions(g, x0, x1, y0, y1, n, w, col, op=None):
    """n - 1 vertical lines dividing [x0, x1] into n bays."""
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        vline(g, x - w / 2, x + w / 2, y0, y1, col, op)


# ------------------------------------------------------------------ the landmarks
def willis(g):
    """Willis Tower: nine bundled tubes in black aluminium and bronze glass, the louvred belts at floors 29-32, 64-66,
    88-89 and 104-106, two white masts. The lit south faces mirror the bright sky as dark slate; the east faces black."""
    k = 0.12
    lit, shade = hz('#4b505a', k), hz('#202227', k)
    mlit, msh = hz('#2c2f35', k), hz('#17181c', k)
    belt_l, belt_s, louv = hz('#26282d', k), hz('#141518', k), hz('#3c3f46', k)
    tubes, i = [], 123
    while i <= 172:
        if ELS[i][0] == 'path' and attr(ELS[i][1], 'fill') == '#353843':
            x0, top, xm, _ = bbox(pts_of(i))
            x1 = bbox(pts_of(i + 1))[2]
            bands, j = [], i + 2
            while ELS[j][0] == 'rect' and attr(ELS[j][1], 'fill') == '#30323b':
                _, by, _, by1 = bbox(pts_of(j))
                bands.append((by, by1))
                j += 1
            tubes.append((x0, xm, x1, top, bands))
            i = j
        else:
            i += 1
    for x0, xm, x1, top, bands in tubes:
        g.append(R(x0, top, xm, BASE, lit))
        g.append(R(xm, top, x1, BASE, shade))
        mullions(g, x0, xm, top + 0.3, BASE, 5, 0.13, mlit)
        mullions(g, xm, x1, top + 0.3, BASE, 5, 0.13, msh)
        g.append(R(x0, top, xm, top + 0.3, hz('#626874', k)))           # the parapet catches the sun
        g.append(R(xm, top, x1, top + 0.3, hz('#2c2e33', k)))
    floors(g, [[(a, t), (c, t), (c, BASE), (a, BASE)] for a, _, c, t, _ in tubes], 40, BASE, 0.737, 0.2, '#0c0d10', 0.3)
    for x0, xm, x1, top, bands in tubes:                                  # belts over the floors
        for by, by1 in bands:
            g.append(R(x0, by, xm, by1, belt_l))
            g.append(R(xm, by, x1, by1, belt_s))
            yy = by + 0.28
            while yy < by1 - 0.2:                                         # louvres
                hline(g, x0, xm, yy, 0.12, louv, 0.7)
                yy += 0.4
    for b, m in ((173, 174), (175, 176)):                                 # the masts on their dark bases
        x0, y0, x1, y1 = bbox(pts_of(b))
        g.append(R(x0, y0, x1, y1, hz('#2b2d33', k)))
        g.append(R(x0, y0, x0 + (x1 - x0) * 0.45, y0 + 0.4, hz('#4d525c', k)))
        p = pts_of(m)
        g.append(P(p, hz('#ebebe8', k)))
        mx0, my0, mx1, my1 = bbox(p)
        cx = (mx0 + mx1) / 2
        g.append(P([(cx, my0 + 0.3), (mx1, my1), (cx, my1)], hz('#a7abb2', k)))


def wacker311(g, defs):
    """311 South Wacker: pinkish granite with silver glass in vertical bays, a chamfered corner, and the crown: a
    glass cylinder in a white frame among four small turrets."""
    k = 0.12
    gl, gc, gs = hz('#cbada0', k), hz('#a68d86', k), hz('#7a6c71', k)
    wl, wc, ws = hz('#8c9eb1', k), hz('#6f7f91', k), hz('#55606f', k)
    x0, top, xa, _ = bbox(pts_of(113))
    xb = bbox(pts_of(114))[2]
    x1 = bbox(pts_of(115))[2]
    g.append(R(x0, top, xa, BASE, gl))
    g.append(R(xa, top, xb, BASE, gc))
    g.append(R(xb, top, x1, BASE, gs))
    for a, b, n, c in ((x0, xa, 4, wl), (xa, xb, 2, wc), (xb, x1, 7, ws)):     # window bays between granite piers
        bw = (b - a) / n
        for j in range(n):
            vline(g, a + j * bw + bw * 0.3, a + j * bw + bw * 0.78, top + 1.2, LOW, c)
    floors(g, [[(x0, top), (x1, top), (x1, BASE), (x0, BASE)]], top + 1.2, BASE, 0.81, 0.22, '#3b3236', 0.35)
    g.append(R(x0, top, xb, top + 0.5, hz('#dbc5b9', k)))                  # the cornice under the crown
    g.append(R(xb, top, x1, top + 0.5, hz('#94848a', k)))
    g.append(P(pts_of(116), gl))                                            # setback storey under the crown
    g.append(P(pts_of(117), gs))
    defs.append('<linearGradient id="gCyl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="%s"/>'
                '<stop offset="0.3" stop-color="%s"/><stop offset="0.65" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
                '</linearGradient>' % (hz('#b9c6d2', k), hz('#dbe2e8', k), hz('#97a5b4', k), hz('#6f7d8d', k)))
    for i in (118, 119, 120):                                               # glass cylinders in a white frame
        a, b, c, d = bbox(pts_of(i))
        g.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="url(#gCyl)"/>' % (a, b, c - a, d - b))
        yy = b + 0.55
        while yy < d - 0.2:
            g.append(R(a, yy, c, yy + 0.12, hz('#eef0f0', k), 0.6))
            yy += 0.75
    g.append(P(pts_of(121), hz('#d8dde1', k)))
    a, b, c, d = bbox(pts_of(122))
    g.append(R(a, b, c, d, hz('#c4cad0', k)))


def trump(g, defs):
    """Trump International Hotel & Tower: brushed stainless steel and pale blue glass mirroring the sky, silvery on
    the south face (left, towards the sun), deeper blue on the east face; bright steel setback ledges and spire."""
    k = 0.13
    defs.append('<linearGradient id="gTrL" gradientUnits="userSpaceOnUse" x1="0" y1="60" x2="0" y2="136">'
                '<stop offset="0" stop-color="%s"/><stop offset="0.55" stop-color="%s"/><stop offset="1" stop-color="%s"/>'
                '</linearGradient>' % (hz('#94b3d4', k), hz('#abc2d9', k), hz('#bdcddc', k)))
    defs.append('<linearGradient id="gTrS" gradientUnits="userSpaceOnUse" x1="0" y1="60" x2="0" y2="136">'
                '<stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>'
                % (hz('#5f88b8', k), hz('#7f9cbd', k)))
    polys = []
    for il, ir in ((177, 178), (185, 186), (193, 194), (200, 201)):
        x0, y0, xm, y1 = bbox(pts_of(il))
        x1 = bbox(pts_of(ir))[2]
        y1 = BASE if il == 177 else y1
        g.append('<path d="M%.2f,%.2fH%.2fV%.2fH%.2fZ" fill="url(#gTrL)"/>' % (x0, y0, xm, y1, x0))
        g.append('<path d="M%.2f,%.2fH%.2fV%.2fH%.2fZ" fill="url(#gTrS)"/>' % (xm, y0, x1, y1, xm))
        polys.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        mullions(g, x0, xm, y0 + 0.4, y1, max(3, int((xm - x0) / 0.62)), 0.11, hz('#e4eaef', k), 0.5)
        mullions(g, xm, x1, y0 + 0.4, y1, 3, 0.1, hz('#a9bcd0', k), 0.55)
        g.append(R(x0, y0, xm, y0 + 0.35, hz('#e9eef2', k)))              # the top of each block: a steel band
        g.append(R(xm, y0, x1, y0 + 0.35, hz('#9fb1c3', k)))
    floors(g, polys, 70, BASE, 0.656, 0.15, hz('#4b6987', k), 0.35)
    for i in (187, 195, 202):                                               # setback roofs, catching the sun
        a, b, c, d = bbox(pts_of(i))
        g.append(R(a, b, c, d + 0.1, hz('#dde4ea', k)))
        g.append(R(a, d + 0.1, c, d + 0.35, hz('#7f95ab', k)))
    a, b, c, d = bbox(pts_of(206))                                          # the roof and the spire base
    g.append(R(a, b, c, d, hz('#8ea3b8', k)))
    g.append(R(a, b, a + (c - a) * 0.6, b + 0.3, hz('#cfd8e0', k)))
    a, b, c, d = bbox(pts_of(207))
    g.append(R(a, b, c, d, hz('#a9b5c1', k)))
    g.append(R(a + (c - a) * 0.6, b, c, d, hz('#7a8a9b', k)))
    p = pts_of(208)                                                         # the stainless spire
    g.append(P(p, hz('#e1e6ea', k)))
    x0, y0, x1, y1 = bbox(p)
    cx = (x0 + x1) / 2
    g.append(P([(cx, y0), (x1, y1), (cx, y1)], hz('#99a3ad', k)))


def aon(g):
    """Aon Center: white granite (Mount Airy, since 1992) on V-shaped piers every ~3 m, grey glass between them. The
    lit south face reads white with fine grey lines; the east face, in shade, takes the blue of the open sky."""
    k = 0.12
    x0, top, xm, _ = bbox(pts_of(209))
    x1 = bbox(pts_of(210))[2]
    g.append(R(x0, top, xm, BASE, hz('#8293a6', k)))                     # glass of the lit face
    g.append(R(xm, top, x1, BASE, hz('#a3acb8', k)))                     # the shade face: piers close up, granite
    n = 18
    pw = (xm - x0) / n
    for j in range(n + 1):
        px = x0 + j * pw - pw * 0.32
        a, b = max(x0, px), min(xm, px + pw * 0.64)
        if b > a:
            vline(g, a, b, top, BASE, hz('#f0eee9', k))                   # pier, sunlit side
            vline(g, max(a, b - pw * 0.2), b, top, BASE, hz('#c9ccd0', k))     # its shaded flank
    for j in range(1, 7):                                                  # shade face: glass between the piers
        px = xm + (x1 - xm) * j / 7
        vline(g, px - 0.07, px + 0.07, top + 0.2, LOW, hz('#7c8797', k))
    g.append(R(x0, top, xm, top + 0.45, hz('#f4f2ed', k)))                # the flat top edge
    g.append(R(xm, top, x1, top + 0.45, hz('#b9c0ca', k)))
    floors(g, [[(x0, top), (x1, top), (x1, BASE), (x0, BASE)]], top + 0.4, BASE, 0.75, 0.1, '#5d6676', 0.2)


def prudential2(g):
    """Two Prudential Plaza: warm grey granite with punched windows and recessed corners of blue glass; the top steps
    back in tiers, each rising to a chevron on every face, up to a pyramid of steel louvres and the spire."""
    k = 0.12
    gl, gs = hz('#c2bbb1', k), hz('#878b93', k)
    wl, ws = hz('#555e6b', k), hz('#3f4651', k)
    cg_l, cg_s = hz('#3f6390', k), hz('#2b4365', k)          # the recessed glass corners mirror the sky
    tiers = []
    for il in (224, 226, 228, 230):
        x0, y0, xm, y1 = bbox(pts_of(il))
        x1 = bbox(pts_of(il + 1))[2]
        tiers.append((x0, y0, xm, x1, BASE if il == 224 else y1))
    for x0, y0, xm, x1, y1 in tiers:
        g.append(R(x0, y0, xm, y1, gl))
        g.append(R(xm, y0, x1, y1, gs))
        y = y0 + 0.5
        while y < min(y1, LOW) - 0.2:                         # punched windows: a row per floor, cut by piers
            hline(g, x0 + 0.35, xm - 0.35, y, 0.4, wl)
            hline(g, xm + 0.35, x1 - 0.2, y, 0.4, ws)
            y += 0.85
        mullions(g, x0 + 0.35, xm - 0.35, y0 + 0.5, y1, max(2, int((xm - x0) / 0.55)), 0.2, gl)
        mullions(g, xm + 0.35, x1 - 0.2, y0 + 0.5, y1, 2, 0.2, gs)
        vline(g, xm - 0.3, xm + 0.3, y0 + 0.2, y1, cg_l)       # the glass corners
        vline(g, x0, x0 + 0.3, y0 + 0.2, y1, cg_s)
    for n, (x0, y0, xm, x1, y1) in enumerate(tiers[1:]):      # chevrons, in front of the tier behind each
        cx = (x0 + xm) / 2
        g.append(P([(x0, y0 + 0.05), (cx, y0 - 1.0), (xm, y0 + 0.05)], gl))
        g.append(P([(cx, y0 - 1.0), (xm, y0 + 0.05), (cx + (xm - cx) * 0.35, y0 + 0.05)], mix(gl, gs, 0.35)))
        g.append(P([(xm, y0 + 0.05), ((xm + x1) / 2, y0 - 0.6), (x1, y0 + 0.05)], gs))
        g.append(P([(x0, y0 + 0.05), (cx, y0 - 1.0), (cx, y0 - 0.75), (x0 + 0.25, y0 + 0.05)], hz('#e6e2db', k)))
    x0, y0, x1, y1 = bbox(pts_of(232))                        # the pyramid: steel louvres, lit on the left
    cx = (x0 + x1) / 2
    g.append(P([(x0, y1), (cx, y0), (cx, y1)], hz('#d5dbe0', k)))
    g.append(P([(cx, y0), (x1, y1), (cx, y1)], hz('#87919c', k)))
    for t in (0.3, 0.52, 0.72, 0.9):
        yy = y0 + (y1 - y0) * t
        half = (x1 - x0) / 2 * t
        g.append(R(cx - half, yy, cx + half, yy + 0.16, hz('#6d7783', k), 0.7))
    p = pts_of(233)
    x0, y0, x1, y1 = bbox(p)
    g.append(P(p, hz('#d0d6db', k)))
    g.append(P([((x0 + x1) / 2, y0), (x1, y1), ((x0 + x1) / 2, y1)], hz('#8c96a0', k)))


def hancock(g):
    """875 North Michigan (John Hancock Center): tapering, black aluminium and bronze glass, the X braces on every
    face, the louvred top and two white masts. The furthest of the hero towers (3.5 km), so the haziest."""
    k = 0.15
    pl, pr = pts_of(234), pts_of(235)
    g.append(P([(x, min(y, BASE)) for x, y in pl], hz('#353439', k)))
    g.append(P([(x, min(y, BASE)) for x, y in pr], hz('#1c1d20', k)))
    floors(g, [pl, pr], 76, BASE, 0.619, 0.17, '#0d0d0f', 0.3)
    for i in range(236, 264):
        p = pts_of(i)
        x0, y0, x1, y1 = bbox(p)
        if y0 > LOW:
            continue
        right = x0 > 247 and (x1 - x0) < 3 and i not in (262, 263)
        g.append(P(p, hz('#18181b', k) if right else hz('#232326', k)))
    g.append(P(pts_of(264), hz('#26272b', k)))                               # the louvred mechanical top
    a, b, c, d = bbox(pts_of(264))
    yy = b + 0.3
    while yy < d - 0.15:
        g.append(R(a + 0.2, yy, c - 0.2, yy + 0.12, hz('#45474d', k), 0.8))
        yy += 0.42
    a, b, c, d = bbox(pts_of(265))
    g.append(R(a, b, c, d, hz('#2f3035', k)))
    for i in (266, 267):                                                    # the masts: white, shade on the right
        p = pts_of(i)
        g.append(P(p, hz('#e6e6e3', k)))
        x0, y0, x1, y1 = bbox(p)
        cx = (x0 + x1) / 2
        g.append(P([(cx, y0 + 0.3), (x1, y1), (cx, y1)], hz('#a3a7ae', k)))


def stregis(g, defs):
    """St. Regis Chicago: blue-green glass in stacked frustums. Frustums that narrow upwards tilt their glass to the sky
    and read light; those that widen upwards tilt it down to the lake and the city and read dark. The east faces
    (right) are in shade. The blow-through floor of the tallest tower is open to the sky."""
    k = 0.12
    defs.append('<linearGradient id="gSrUp" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/>'
                '<stop offset="1" stop-color="%s"/></linearGradient>' % (hz('#74a6c2', k), hz('#4e88a8', k)))
    defs.append('<linearGradient id="gSrDn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/>'
                '<stop offset="1" stop-color="%s"/></linearGradient>' % (hz('#264d68', k), hz('#376684', k)))
    up_s, dn_s = hz('#33607d', k), hz('#203f55', k)
    polys = []
    for i in range(268, 311):
        if i == 286:
            continue
        p = [(x, min(y, BASE)) for x, y in pts_of(i)]
        f = attr(ELS[i][1], 'fill')
        d = 'L'.join('%.2f,%.2f' % q for q in p)
        if f == '#5b5e6a':
            g.append('<path d="M%sZ" fill="url(#gSrUp)"/>' % d)
        elif f == '#4b4e5a':
            g.append('<path d="M%sZ" fill="url(#gSrDn)"/>' % d)
        else:   # an east face: of the frustum drawn just before
            g.append(P(p, up_s if attr(ELS[i - 1][1], 'fill') == '#5b5e6a' else dn_s))
        polys.append(p)
        x0, y0, x1, y1 = bbox(p)
        if f in ('#5b5e6a', '#4b4e5a'):        # a light rim where two frustums meet (the widest floor slab)
            yy = y1 if f == '#5b5e6a' else y0
            if yy < LOW:
                g.append(R(x0, yy - 0.12, x1, yy + 0.12, hz('#a9c6d4', k), 0.8))
    floors(g, polys, 70, BASE, 0.646, 0.12, '#0e2434', 0.28)
    a, b, c, d = bbox(pts_of(286))                                          # blow-through floor: the sky through it
    g.append(R(a, b, c, d, hz('#a6c0d8', 0.2)))
    for x in (a + 0.5, (a + c) / 2, c - 0.6):
        g.append(R(x - 0.12, b, x + 0.12, d, hz('#2f4d61', k)))
    g.append(R(a, b, c, b + 0.18, hz('#24445a', k)))


# ------------------------------------------------------------------ the other towers
MATS = {   # lit, shade, windows lit, windows shade, window style
    'limestone': ('#d6cebe', '#9a9aa0', '#5f6670', '#4b5059', 'punch'),
    'granite': ('#c7c4bd', '#8d929a', '#59616c', '#474d57', 'vert'),
    'cream': ('#e0d4bd', '#a49f9c', '#6a6560', '#4e4c4f', 'punch'),
    'brick': ('#a4614e', '#6c4946', '#4a3a38', '#38302f', 'punch'),
    'redbrown': ('#8e5649', '#5c4141', '#3f3433', '#2f2a2b', 'punch'),
    'bigred': ('#b4473b', '#7a3533', '#6d2c29', '#4f2424', 'grid'),
    'darkglass': ('#4b5562', '#2c323b', '#3e4753', '#262b33', 'grid'),
    'blueglass': ('#7c9bb8', '#4d6884', '#6b89a6', '#445c76', 'grid'),
    'tealglass': ('#76a0ae', '#496d7a', '#668f9d', '#3f606c', 'grid'),
    'greyglass': ('#95a2ae', '#63707c', '#7f8b97', '#56606c', 'grid'),
    'white': ('#e6e5e0', '#a5adb7', '#6f7a88', '#56606d', 'bands'),
    'bronze': ('#5a4c44', '#352d2a', '#4a3f39', '#2b2523', 'grid'),
}


def tower(g, x0, x1, top, k, mat, storey, rnd, split=0.68):
    """A plain tower in one of the MATS: lit left face, shaded right face, its windows, a parapet."""
    lit, sh, wl, ws, style = MATS[mat]
    wl, ws = mix(wl, lit, 0.25), mix(ws, sh, 0.25)     # at this distance windows and wall blend a little
    lit, sh, wl, ws = hz(lit, k), hz(sh, k), hz(wl, k), hz(ws, k)
    xm = x0 + (x1 - x0) * split
    if hidden(x0, x1, top):
        return
    g.append(R(x0, top, xm, BASE, lit))
    g.append(R(xm, top, x1, BASE, sh))
    y0 = top + 0.6
    if style == 'punch':     # masonry: a row of windows per storey (one rect), cut by piers (one rect each)
        y = y0
        while y < LOW:
            hline(g, x0 + 0.25, xm - 0.2, y, storey * 0.5, wl)
            hline(g, xm + 0.15, x1 - 0.15, y, storey * 0.5, ws)
            y += storey
        mullions(g, x0, xm, y0, BASE, max(2, int((xm - x0) / 0.55)), 0.22, lit)
        mullions(g, xm, x1, y0, BASE, max(2, int((x1 - xm) / 0.5)), 0.2, sh)
    elif style == 'vert':    # granite piers and window strips
        n = max(2, int((xm - x0) / 0.6))
        bw = (xm - x0) / n
        for j in range(n):
            vline(g, x0 + j * bw + bw * 0.35, x0 + j * bw + bw * 0.7, y0, LOW, wl)
        n = max(1, int((x1 - xm) / 0.6))
        bw = (x1 - xm) / n
        for j in range(n):
            vline(g, xm + j * bw + bw * 0.35, xm + j * bw + bw * 0.7, y0, LOW, ws)
    elif style == 'grid':    # curtain wall: slab lines and a few mullions
        y = y0
        while y < LOW:
            hline(g, x0, x1, y, 0.13, mul(sh, 0.8), 0.45)
            y += storey
        mullions(g, x0, xm, y0, BASE, max(2, int((xm - x0) / 0.9)), 0.09, mix(lit, '#ffffff', 0.25), 0.5)
    elif style == 'bands':   # concrete balcony slabs with dark glass between (Lakeshore East)
        y = y0
        while y < LOW:
            hline(g, x0, xm, y + storey * 0.4, storey * 0.5, wl)
            hline(g, xm, x1, y + storey * 0.4, storey * 0.5, ws)
            y += storey
    g.append(R(x0, top, xm, top + 0.35, mix(lit, '#ffffff', 0.15)))
    g.append(R(xm, top, x1, top + 0.35, mul(sh, 0.9)))


def back_hero(g, rnd):
    """The towers behind the landmarks (gBack in the old drawing), in their Loop and Lakeshore East materials."""
    k = 0.22
    spec = {1: 'darkglass', 2: 'bigred', 5: 'limestone', 7: 'cream', 8: 'darkglass', 9: 'bronze', 10: 'white',
            11: 'blueglass'}
    for i in range(1, 12):
        p = pts_of(i)
        x0, top, x1, _ = bbox(p)
        if i == 3:    # Chase Tower: grey granite, its long sides curving in as they rise
            body = [(x, min(y, BASE)) for x, y in p]
            g.append(P(body, hz('#c9c6bf', k)))
            right = [(x, y) for x, y in p if x > 199 and y < 140]
            g.append(P([(200.0, top)] + right + [(202.9, BASE), (200.4, BASE)], hz('#8d929b', k)))
            for j in range(8):
                xx = 196.55 + j * 0.42
                vline(g, xx, xx + 0.17, top + 0.8, LOW, hz('#5f6873', k))
            continue
        if i == 4:    # the Crain building: white granite, a glass diamond on top
            xm = x0 + (x1 - x0) * 0.7
            g.append(R(x0, 108.34, xm, BASE, hz('#dad9d4', k)))
            g.append(R(xm, 108.34, x1, BASE, hz('#9ea6b0', k)))
            g.append(P([(x0, 108.34), (x1, 104.14), (x1, 108.34)], hz('#b9cadb', k)))
            g.append(P([(xm, 105.4), (x1, 104.14), (x1, 108.34), (xm, 108.34)], hz('#7f97b0', k)))
            for j in range(4):
                xx = x0 + 0.5 + j * 0.85
                vline(g, xx, xx + 0.3, 109.0, LOW, hz('#6d7886', k))
            continue
        if i == 6:    # Aqua: blue-green glass behind white, wavy balcony slabs
            g.append(R(x0, top, x1, BASE, hz('#7fa3b6', k)))
            g.append(R(x0 + (x1 - x0) * 0.7, top, x1, BASE, hz('#5c7f93', k)))
            y = top + 0.3
            ph = rnd.uniform(0, 6)
            while y < LOW:
                w0 = 0.55 * math.sin(y * 0.55 + ph) + 0.25 * math.sin(y * 1.7 + ph * 2)
                w1 = 0.5 * math.sin(y * 0.43 + ph + 2) + 0.2 * math.sin(y * 1.3)
                hline(g, x0 + 0.6 + w0, x1 - 0.4 + w1 * 0.5, y, 0.22, hz('#f3f2ee', k))
                y += 0.6
            continue
        mat = spec.get(i, 'limestone')
        if ELS[i][0] == 'path' and len(p) > 4:     # stepped crowns: the outline as it is, then the faces
            body_top = max(q[1] for q in p if q[1] < 140 and abs(q[0] - x0) < 0.01)
            g.append(P([(x, min(y, BASE)) for x, y in p], hz(MATS[mat][0], k)))
            tower(g, x0, x1, body_top, k, mat, 0.72, rnd)
            xs = sorted(set(round(q[0], 2) for q in p))
            g.append(R(xs[1] + (xs[-2] - xs[1]) * 0.68, top, xs[-2], body_top, hz(MATS[mat][1], k)))
            continue
        tower(g, x0, x1, top, k, mat, 0.8 if mat == 'bigred' else 0.72, rnd)


def far_layer(g, rnd):
    """The furthest towers (the gFar outline): each flat run of the outline is one tower, hazy, floors only."""
    top = [(x, y) for x, y in pts_of(0) if y < 150]
    k = 0.42
    mats = ['limestone', 'greyglass', 'granite', 'darkglass', 'blueglass', 'darkglass', 'bronze', 'greyglass']
    for (ax, ay), (bx, by) in zip(top, top[1:]):
        if abs(ay - by) < 0.05 and bx - ax > 1.2:
            x0, x1, y = min(ax, bx), max(ax, bx), ay
            m = rnd.choice(mats)
            lit, sh = hz(MATS[m][0], k), hz(MATS[m][1], k)
            xm = x0 + (x1 - x0) * rnd.uniform(0.6, 0.75)
            g.append(R(x0 - 0.15, y, xm, BASE, lit))
            g.append(R(xm, y, x1 + 0.15, BASE, sh))
            yy = y + 0.8
            while yy < LOW:
                hline(g, x0, x1, yy, 0.16, hz(MATS[m][3], k), 0.45)
                yy += 0.75


def left_side(g, rnd, front):
    """The South Loop on the left: the back row (gBack) and the mid towers (pairs of faces) as limestone, brick and
    terracotta blocks and the glass condo towers behind them (One Museum Park, The Grant, NEMA)."""
    mid = [pts_of(i) for i in range(54, 112)]
    set_env(front + mid)
    mats = ['greyglass', 'limestone', 'darkglass', 'blueglass', 'cream', 'tealglass', 'brick', 'white', 'granite']
    for i in range(12, 54):
        x0, top, x1, _ = bbox(pts_of(i))
        tower(g, x0, x1, top, 0.2, rnd.choice(mats), 0.9, rnd, split=0.7)
    set_env(front)
    mats = ['greyglass', 'blueglass', 'darkglass', 'white', 'tealglass', 'limestone', 'cream', 'brick', 'darkglass']
    for i in range(54, 112, 2):
        x0, top, xm, _ = bbox(pts_of(i))
        x1 = bbox(pts_of(i + 1))[2]
        tower(g, x0, x1, top, 0.1, rnd.choice(mats), 1.0, rnd, split=(xm - x0) / (x1 - x0))


def street_wall_plan(rnd, x0, x1, tops):
    """The Michigan Avenue street wall and the South Loop's lower blocks: 10-25 storey masonry (cream terracotta,
    grey limestone, brown and red brick, a few glass infills) with cornices, compressed in height so the towers
    behind still show. tops(x) gives the height band. Returns (x, w, top, wall, storey)."""
    walls = ['#e2d7c2', '#d5c9b2', '#c6b499', '#b48a72', '#a06e5c', '#d2cdc2', '#ddd0b4', '#c3a389', '#e8e2d6',
             '#9aa3ad', '#8b6656', '#86817b', '#b9b2a6']
    plan, x = [], x0
    while x < x1:
        w = rnd.uniform(3.2, 7.5)
        lo, hi = tops(x)
        plan.append((x, w, rnd.uniform(lo, hi), rnd.choice(walls), rnd.uniform(0.75, 0.95)))
        x += w * rnd.uniform(0.9, 1.0)
    return plan


def street_wall(g, plan):
    k = 0.12
    for x, w, top, wall, storey in plan:
        lit = hz(wall, k)
        xm = x + w * 0.82
        g.append(R(x, top, xm, BASE, lit))
        g.append(R(xm, top, x + w, BASE, hz(mix(mul(wall, 0.62), '#8d9bb0', 0.25), k)))
        win, wsh = hz(mix('#5a5c62', wall, 0.2), k), hz('#46484f', k)
        y = top + 0.9
        while y < LOW:
            hline(g, x + 0.3, xm - 0.25, y, storey * 0.5, win)
            hline(g, xm + 0.15, x + w - 0.15, y, storey * 0.5, wsh)
            y += storey
        mullions(g, x + 0.3, xm - 0.25, top + 0.9, BASE, max(2, int((xm - x) / 0.5)), 0.2, lit)
        g.append(R(x - 0.15, top, xm, top + 0.4, hz(mul(wall, 1.06), k)))     # cornice and its shadow
        g.append(R(x - 0.15, top + 0.4, xm, top + 0.6, hz(mul(wall, 0.62), k)))
        r = (x * 7.31) % 1.0                                                     # what stands on the roof
        if r < 0.3:      # a penthouse or a lift tower
            a = x + w * (0.2 + r)
            g.append(R(a, top - 1.1, a + w * 0.3, top, hz(mul(wall, 0.94), k)))
            g.append(R(a + w * 0.22, top - 1.1, a + w * 0.3, top, hz(mul(wall, 0.66), k)))
        elif r < 0.42:   # a stepped top (the 1920s towers)
            g.append(R(x + w * 0.25, top - 1.6, x + w * 0.62, top, lit))
            g.append(R(x + w * 0.62, top - 1.6, x + w * 0.72, top, hz(mul(wall, 0.66), k)))
            g.append(R(x + w * 0.36, top - 2.5, x + w * 0.56, top - 1.6, lit))
        elif r < 0.5:    # a timber water tank on legs
            a = x + w * 0.55
            g.append(R(a, top - 1.0, a + 0.9, top - 0.35, hz('#6e5a4a', k)))
            g.append(P([(a - 0.05, top - 1.0), (a + 0.45, top - 1.4), (a + 0.95, top - 1.0)], hz('#4a4440', k)))
            g.append(R(a + 0.1, top - 0.35, a + 0.2, top, hz('#3a3633', k)))
            g.append(R(a + 0.7, top - 0.35, a + 0.8, top, hz('#3a3633', k)))


# ------------------------------------------------------------------ trees, shore, harbour
def shore_y(x):
    """The far shore (Grant Park's seawall) under the city: nearer, so a little lower, on the left."""
    return 137.35 + max(0.0, (130 - x) / 130) * 0.7


NEAR = [(24, 137.95), (44, 140.2), (62, 143.6), (78, 147.6), (92, 152.2), (103, 157.4), (111, 163.5)]


def near_x(y):
    """x of the near shore (the Museum Campus revetment) at height y: land to the left, harbour to the right."""
    for (ax, ay), (bx, by) in zip(NEAR, NEAR[1:]):
        if ay <= y <= by:
            return ax + (bx - ax) * (y - ay) / (by - ay)
    return NEAR[0][0] if y < NEAR[0][1] else NEAR[-1][0]


def blobs1(ells, fill):
    """Like blobs(), one decimal: the crowns are many and small."""
    d = ''.join('M%.1f,%.1fa%.1f,%.1f 0 1,0 %.1f,0a%.1f,%.1f 0 1,0 %.1f,0Z' % (cx - rx, cy, rx, ry, 2 * rx, rx, ry, -2 * rx)
                for cx, cy, rx, ry in ells)
    return '<path d="%s" fill="%s"/>' % (d, fill) if ells else ''


def trees(rnd, xa, xb, tops, k):
    """Grant Park's trees along the shore (elms, honey locusts, maples): rounded crowns, sunlit on the upper left.
    The canopy in shade is one outline; the mid and lit tones are blobs on it."""
    crowns, mid, lit, hi = [], [], [], []
    x = xa
    while x < xb:
        base = shore_y(x) + 0.1
        top = tops(x) + rnd.uniform(-0.8, 0.6)
        h = base - top
        r = h * rnd.uniform(0.42, 0.62)                       # crowns about as wide as they are tall
        x += r * rnd.uniform(1.0, 1.5)
        crowns.append((x, top + h * 0.5, r, h * 0.5))
        mid.append((x - r * 0.12, top + h * 0.44, r * 0.8, h * 0.38))
        for _ in range(rnd.choice([1, 1, 2])):
            lit.append((x - r * 0.32 + rnd.uniform(-0.25, 0.2) * r, top + h * rnd.uniform(0.24, 0.36),
                        r * rnd.uniform(0.32, 0.48), h * rnd.uniform(0.15, 0.22)))
        if rnd.random() < 0.3:
            hi.append((x - r * 0.45, top + h * 0.24, r * 0.22, h * 0.09))
    # the canopy outline: the top of the union of the crowns, sampled every 0.5 dp
    edge = []
    xx = xa
    while xx <= xb:
        t = min([cy - ry * math.sqrt(max(0.0, 1 - ((xx - cx) / rx) ** 2)) for cx, cy, rx, ry in crowns
                 if abs(xx - cx) < rx] or [shore_y(xx) - 1.5])
        edge.append((xx, min(t, LOW)))
        xx += 0.5
    canopy = '<path d="M%sZ" fill="%s"/>' % ('L'.join('%.1f,%.1f' % q for q in
                                                       edge + [(xb, shore_y(xb) + 0.4), (xa, shore_y(xa) + 0.4)]),
                                              hz('#2c4325', k))
    return [canopy, blobs1(mid, hz('#3c582e', k)), blobs1(lit, hz('#557538', k)), blobs1(hi, hz('#6b8a46', k))]


def tree_tops(x):
    """Crown tops: the park trees on the left stand nearer (bigger); along the harbour they are 1-2 km away."""
    t = min(1.0, max(0.0, (x - 90) / 70))
    return 132.0 + t * 1.5 + 0.45 * math.sin(x * 0.23) + 0.3 * math.sin(x * 0.071)


def harbour(rnd, defs):
    """Monroe Harbor: Lake Michigan's teal, the far seawall, the city's broken reflections, ripples, moored boats."""
    defs.append('<linearGradient id="gLakeD" gradientUnits="userSpaceOnUse" x1="0" y1="137" x2="0" y2="163">'
                '<stop offset="0" stop-color="#5a96a2"/><stop offset="0.1" stop-color="#438b9a"/>'
                '<stop offset="0.45" stop-color="#337b8f"/><stop offset="1" stop-color="#25647a"/></linearGradient>')
    g = ['<rect x="-6" y="137" width="392" height="27" fill="url(#gLakeD)"/>']
    # tree reflections just below the far seawall, then the towers' reflections broken by the ripples
    xs = 40
    while xs < 392:
        w = rnd.uniform(3, 7)
        g.append(R(xs, shore_y(xs) + 0.45, xs + w, shore_y(xs) + rnd.uniform(1.0, 1.7), '#2c5e5c', 0.55))
        xs += w
    refl = [(169.6, 178.5, '#6f6a72', 0.3), (181, 194.8, '#1f2a33', 0.4), (198.2, 211.8, '#a9c2d6', 0.3),
            (212, 218.4, '#b8bcc0', 0.3), (218.4, 231.8, '#dfe2e2', 0.35), (232.6, 250.8, '#20272e', 0.4),
            (249.9, 266.9, '#2f5f7c', 0.35), (195, 203, '#c0c2c2', 0.15), (191.5, 197.5, '#a24a40', 0.25)]
    for x0, x1, c, op in refl:
        y = 138.3
        while y < 146.5:
            fade = 1 - (y - 138.3) / 8.5
            for _ in range(2):
                a = rnd.uniform(x0 - 0.3, x1 - 0.8)
                b = min(x1 + 0.4, a + rnd.uniform(0.8, 3.0))
                g.append(R(a, y, b, y + rnd.uniform(0.18, 0.32), c, round(op * fade + 0.04, 2)))
            y += rnd.uniform(0.35, 0.6)
    # ripples: light ones mirror the sky, dark ones the deeper water; larger as they come nearer
    for i in range(330):
        y = 138.0 + (rnd.random() ** 1.5) * 25
        s = 0.35 + (y - 138) / 25 * 1.6
        x = rnd.uniform(near_x(y) - 2, 386)
        w = rnd.uniform(0.8, 2.6) * s
        if rnd.random() < 0.5:
            g.append(R(x, y, x + w, y + 0.11 * s + 0.05, '#86bcc6', 0.45))
        else:
            g.append(R(x, y, x + w, y + 0.13 * s + 0.06, '#1f5868', 0.4))
    return g


def seawall_and_boats(rnd):
    """The far seawall (concrete, lit on top) in front of the trees, then the boats moored off it."""
    g = []
    pts_top = [(x, shore_y(x)) for x in range(-6, 393, 8)]
    g.append(P(pts_top + [(x, y + 0.42) for x, y in reversed(pts_top)], '#b9b5aa'))
    g.append(P([(x, y + 0.42) for x, y in pts_top] + [(x, y + 0.62) for x, y in reversed(pts_top)], '#6f7471'))
    if BOATS:
        g += boats(rnd)
    return g


def boats(rnd):
    """Moored sailboats (and a few cruisers) in rows off the Grant Park shore, white hulls, aluminium masts."""
    g = []
    for row, (y0, n, s) in enumerate(((138.25, 34, 0.8), (139.2, 22, 1.0), (140.6, 12, 1.3))):
        for _ in range(n):
            x = rnd.uniform(max(150.0, near_x(y0) + 8), 384)
            y = y0 + rnd.uniform(-0.25, 0.3)
            L = rnd.uniform(1.0, 1.6) * s
            hh = 0.32 * s
            g.append(P([(x, y - hh), (x + L, y - hh), (x + L * 0.9, y), (x + L * 0.12, y)], '#f1f1ec'))
            g.append(P([(x + L * 0.62, y - hh), (x + L, y - hh), (x + L * 0.9, y), (x + L * 0.6, y)], '#c3c8cb'))
            g.append(R(x + L * 0.12, y - 0.02, x + L * 0.9, y + 0.12, '#2e5f6a', 0.6))       # its shadow on the water
            if rnd.random() < 0.82:     # sailboat: a mast and a small cabin
                mx = x + L * rnd.uniform(0.4, 0.5)
                g.append(R(x + L * 0.25, y - hh - 0.22 * s, x + L * 0.6, y - hh, '#e4e5e2'))
                g.append(R(mx - 0.05 * s, y - hh - rnd.uniform(2.4, 3.4) * s, mx + 0.05 * s, y - hh, '#d9dcdc'))
            else:                       # a cruiser: a taller white superstructure, a dark windscreen
                g.append(R(x + L * 0.3, y - hh - 0.38 * s, x + L * 0.75, y - hh, '#eeeeea'))
                g.append(R(x + L * 0.3, y - hh - 0.3 * s, x + L * 0.6, y - hh - 0.15 * s, '#38444c'))
    return g


def near_left(rnd, defs):
    """The near left: the Lakefront Trail along the harbour (a broad concrete walk with the park's lamp posts, the
    lawn behind it) and the stepped concrete revetment down to the water. Widths grow with nearness (y - 134)."""
    defs.append('<linearGradient id="gLawn" gradientUnits="userSpaceOnUse" x1="0" y1="137" x2="0" y2="163">'
                '<stop offset="0" stop-color="#68824a"/><stop offset="1" stop-color="#56713c"/></linearGradient>')
    g = []
    ys = [NEAR[0][1] + i * 0.4 for i in range(int((NEAR[-1][1] - NEAR[0][1]) / 0.4) + 1)] + [NEAR[-1][1]]

    def at(y, f):    # a line parallel to the shore, f * (y - 134) inland
        return near_x(y) - f * (y - 134), y

    land = [(-6, shore_y(-6) + 0.3)] + [(x, shore_y(x) + 0.3) for x in range(0, int(NEAR[0][0]), 6)] + \
        [at(y, 0) for y in ys] + [(-6, 163.5)]
    g.append('<path d="M%sZ" fill="url(#gLawn)"/>' % 'L'.join('%.2f,%.2f' % q for q in land))
    for t in range(9):    # mown stripes and tree shadows on the lawn, darker
        y = 138.6 + t * 2.7 + rnd.uniform(0, 1)
        x1 = at(y, 1.05)[0] - rnd.uniform(1, 6)
        x0 = x1 - rnd.uniform(6, 18) * (y - 134) / 8
        g.append(R(max(-6, x0), y, x1, y + 0.25 + (y - 134) * 0.03, '#58763a', 0.6))

    def band(f0, f1, col):
        g.append(P([at(y, f0) for y in ys] + [at(y, f1) for y in reversed(ys)], col))
    band(0.98, 0.3, '#cfc8b7')      # the walk
    band(0.98, 0.95, '#b3ad9f')     # its kerb on the lawn side
    band(0.3, 0.0, '#d9d2c3')       # the steps: treads in the sun ...
    band(0.21, 0.195, '#a19b8e')    # ... and their risers
    band(0.12, 0.105, '#a19b8e')
    band(0.035, 0.0, '#76837e')     # the wet bottom step
    y = 139.0
    while y < 163:                  # joints across the walk
        a, b = at(y, 0.95), at(y, 0.31)
        g.append(P([a, b, (b[0], b[1] + 0.06 + (y - 134) * 0.004), (a[0], a[1] + 0.06 + (y - 134) * 0.004)], '#b8b1a2'))
        y += 0.9 + (y - 134) * 0.22
    for y in (139.8, 143.2, 148.2):  # lamp posts: dark poles with a white globe
        d = y - 134
        x = at(y, 0.9)[0]
        hgt, w = 0.52 * d, 0.022 * d
        g.append(R(x - w, y - hgt, x + w, y, '#2a2d2f'))
        g.append(R(x - w * 2.2, y - hgt - 0.02, x + w * 2.2, y - hgt + w * 1.2, '#2a2d2f'))
        g.append(E(x, y - hgt - w * 3, w * 2.6, w * 3.2, '#f2efe6'))
        g.append(E(x + w * 0.9, y - hgt - w * 2.6, w * 1.4, w * 2.4, '#c9c6bd'))
    return g


MASTS = (174, 176, 208, 233, 266, 267)
GROUPS = {'w311': (112, 122), 'willis': (123, 176), 'trump': (177, 208), 'aon': (209, 223), 'pru': (224, 233),
          'hancock': (234, 267), 'stregis': (268, 310)}


def group(*names):
    """The solid outlines of landmark groups (no masts, no translucent lines)."""
    out = []
    for n in names:
        lo, hi = GROUPS[n]
        out += [pts_of(i) for i in range(lo, hi + 1) if i not in MASTS and attr(ELS[i][1], 'opacity') is None]
    return out


def build():
    rnd = random.Random(SEED)
    defs, g = [], []
    bands = lambda x: (128.6, 131.0) if x < 95 else ((126.5, 130.0) if x < 140 else (123.0, 128.6))
    plan = street_wall_plan(rnd, -6, 217, bands)
    wall = [[(x, t), (x + w, t), (x + w, BASE), (x, BASE)] for x, w, t, _, _ in plan]
    hero = group(*GROUPS)
    set_env(hero + wall + [pts_of(i) for i in range(1, 112)])
    far_layer(g, rnd)
    set_env(hero + wall)
    back_hero(g, rnd)
    left_side(g, rnd, hero + wall)
    set_env(group('willis') + wall)
    wacker311(g, defs)
    set_env(wall)
    willis(g)
    trump(g, defs)
    set_env(group('pru', 'hancock') + wall)
    aon(g)
    set_env(wall)
    prudential2(g)
    set_env(group('stregis'))
    hancock(g)
    set_env([])
    stregis(g, defs)
    street_wall(g, plan)
    g += harbour(rnd, defs)
    g += trees(rnd, -6, 392, tree_tops, 0.04)
    g += seawall_and_boats(rnd)
    g += near_left(rnd, defs)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 379.4 192.4" width="379.4" height="192.4">',
           '<defs>%s</defs>' % ''.join(defs)]
    out += [x for x in g if x]
    out.append('</svg>')
    open(OUT, 'w').write('\n'.join(out))


build()
print('ok', OUT)
