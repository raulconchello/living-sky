#!/usr/bin/env python3
"""Shrink a generated skyline SVG without changing how it looks: merge rects and simple polygons that share a fill
(and opacity) into one <path>, moving a shape into an earlier path only when nothing drawn in between overlaps it.
Everything else (curved or multi-part paths, ellipses, circles, groups) is kept as it is, in order.

usage: svgpack.py in.svg out.svg
"""
import re
import sys
import xml.etree.ElementTree as ET

NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)


def tag(e):
    return e.tag.split('}')[-1]


def num(v):
    s = ('%.2f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def nums(d):
    return [float(x) for x in re.findall(r'-?\d*\.?\d+(?:e-?\d+)?', d)]


def bbox_pts(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def simple_polygon(d):
    """Points of a one-part absolute M/L polygon, or None."""
    d = d.strip()
    if re.search(r'[^MLZz\d\s,.\-e]', d) or d.count('M') != 1 or not d.startswith('M'):
        return None
    v = nums(d)
    if len(v) < 6 or len(v) % 2:
        return None
    return list(zip(v[::2], v[1::2]))


def convert(e):
    """(key, d, box) for a mergeable shape, else (None, None, box)."""
    t = tag(e)
    a = e.attrib
    plain = set(a) <= {'x', 'y', 'width', 'height', 'fill', 'opacity', 'd'} and not a.get('fill', '').startswith('url(')
    if t == 'rect' and plain and 'rx' not in a:
        x, y, w, h = (float(a.get(k, 0)) for k in ('x', 'y', 'width', 'height'))
        if w <= 0 or h <= 0:
            return 'skip', None, None
        return (a.get('fill', '#000'), a.get('opacity', '1')), 'M%s,%sh%sv%sh%sz' % (num(x), num(y), num(w), num(h), num(-w)), (x, y, x + w, y + h)
    if t == 'path' and plain:
        pts = simple_polygon(a['d'])
        if pts:
            area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
            if area < 0:                      # one winding for all parts, so overlaps never cut holes (nonzero)
                pts = pts[::-1]
            return (a.get('fill', '#000'), a.get('opacity', '1')), 'M' + 'L'.join('%s,%s' % (num(x), num(y)) for x, y in pts) + 'Z', bbox_pts(pts)
    # not mergeable: a conservative box for the overlap tests
    v = []
    if t == 'path':
        v = nums(a.get('d', ''))
        pts = list(zip(v[::2], v[1::2]))
    elif t in ('ellipse', 'circle'):
        cx, cy = float(a.get('cx', 0)), float(a.get('cy', 0))
        rx = float(a.get('rx', a.get('r', 0)))
        ry = float(a.get('ry', a.get('r', 0)))
        sw = float(a.get('stroke-width', 0))
        pts = [(cx - rx - sw, cy - ry - sw), (cx + rx + sw, cy + ry + sw)]
    elif t == 'rect':
        x, y, w, h = (float(a.get(k, 0)) for k in ('x', 'y', 'width', 'height'))
        pts = [(x, y), (x + w, y + h)]
    else:
        pts = []
    if 'transform' in a or tag(e) == 'g' or not pts:
        return None, None, (-1e9, -1e9, 1e9, 1e9)
    sw = float(a.get('stroke-width', 0))
    x0, y0, x1, y1 = bbox_pts(pts)
    return None, None, (x0 - sw, y0 - sw, x1 + sw, y1 + sw)


def hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Group:
    def __init__(self, key, el=None):
        self.key, self.el, self.parts, self.boxes, self.box = key, el, [], [], None

    def add(self, d, box):
        self.parts.append(d)
        self.boxes.append(box)
        self.box = box if self.box is None else (min(self.box[0], box[0]), min(self.box[1], box[1]),
                                                 max(self.box[2], box[2]), max(self.box[3], box[3]))

    def overlaps(self, box):
        return self.box is not None and hit(self.box, box) and any(hit(b, box) for b in self.boxes)


def flatten(parent):
    for e in parent:
        if tag(e) == 'g' and not e.attrib:
            yield from flatten(e)
        else:
            yield e


def main(src, dst):
    root = ET.parse(src).getroot()
    defs = [e for e in root if tag(e) == 'defs']
    shapes = [e for e in flatten(root) if tag(e) != 'defs']
    groups = []
    for e in shapes:
        key, d, box = convert(e)
        if key == 'skip':
            continue
        if key is None:
            g = Group(None, e)
            g.box, g.boxes = box, [box]
            groups.append(g)
            continue
        target = None
        for g in reversed(groups):
            if g.key == key:
                if key[1] != '1' and g.overlaps(box):   # translucent: overlapping parts would no longer add up
                    break
                target = g
                break
            if g.overlaps(box):
                break
        if target is None:
            target = Group(key)
            groups.append(target)
        target.add(d, box)
    out = ['<svg xmlns="%s" viewBox="%s" width="%s" height="%s">' % (NS, root.get('viewBox'), root.get('width', '379.4'),
                                                                     root.get('height', '192.4'))]
    for d in defs:
        out.append(re.sub(r'\s*xmlns(:\w+)?="[^"]*"', '', ET.tostring(d, encoding='unicode')).strip())
    for g in groups:
        if g.key is None:
            out.append(re.sub(r'\s*xmlns(:\w+)?="[^"]*"', '', ET.tostring(g.el, encoding='unicode')).strip())
        else:
            op = '' if g.key[1] == '1' else ' opacity="%s"' % g.key[1]
            out.append('<path fill="%s"%s d="%s"/>' % (g.key[0], op, ''.join(g.parts)))
    out.append('</svg>')
    open(dst, 'w').write('\n'.join(out) + '\n')
    print('svgpack: %d shapes -> %d elements' % (len(shapes), len(groups)))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
