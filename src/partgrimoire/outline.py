"""Read a 2D outline from a DXF file, and find points and normals on the edge of an outline.

A large part often starts as a drawing: a body outline, a horn, a panel. `dxf_plan()` makes a badcad Shape from the
closed loops of a DXF file. `edge_point()` finds a point on the edge of a Shape and the normal that points out of
it, so that a screw, a strap button, or a jack can go into the edge at that point.
"""
import math
from pathlib import Path

import numpy as np
from badcad import polygons

ARC_STEP = 5.0      # degrees between the points of an arc or a circle
JOIN = 1e-3         # mm: two ends nearer than this are the same point


class OutlineError(ValueError):
    pass


def read_dxf(path, layer=None):
    """The closed loops of a DXF file, as arrays of (x, y) points in mm.

    `layer` keeps only the entities of one layer. The function reads LWPOLYLINE, POLYLINE, LINE, ARC, CIRCLE,
    ELLIPSE, and SPLINE entities, and joins open chains end to end into loops."""
    path = Path(path)
    try:
        entities = _ezdxf_entities(path)
    except Exception:  # noqa: BLE001 - a minimal DXF with no header: read the polylines directly
        entities = _plain_entities(path)
    if layer is not None:
        entities = [(lyr, pts, closed) for lyr, pts, closed in entities if lyr == layer]
    loops = [np.asarray(pts, float) for _, pts, closed in entities if closed and len(pts) >= 3]
    loops += _join([np.asarray(pts, float) for _, pts, closed in entities if not closed and len(pts) >= 2])
    loops = [_open(p) for p in loops if len(p) >= 3]
    if not loops:
        where = f' on layer {layer!r}' if layer is not None else ''
        raise OutlineError(f'{path}: no closed loop{where}')
    return loops


def resample(loop, step):
    """A closed loop with its points `step` mm apart along the edge. Fewer points make the solids faster to build.

    The corners of the loop stay: a point with a turn of more than 20 degrees is always kept."""
    p = _open(np.asarray(loop, float))
    ring = np.vstack([p, p[:1]])
    seg = np.hypot(*np.diff(ring, axis=0).T)
    d = np.r_[0.0, np.cumsum(seg)]
    if d[-1] <= 0:
        return p
    a, b = p - np.roll(p, 1, axis=0), np.roll(p, -1, axis=0) - p
    turn = np.degrees(np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(axis=1))))
    keep = d[:-1][turn > 20.0]
    t = np.unique(np.r_[np.arange(0.0, d[-1], step), keep])
    return np.column_stack([np.interp(t, d, ring[:, 0]), np.interp(t, d, ring[:, 1])])


def dxf_layers(path):
    """The names of the layers that have entities in a DXF file."""
    path = Path(path)
    try:
        entities = _ezdxf_entities(path)
    except Exception:  # noqa: BLE001
        entities = _plain_entities(path)
    return sorted({lyr for lyr, _, _ in entities})


def plan(loops):
    """A badcad Shape from closed loops. A loop inside another loop is a hole."""
    return polygons([np.asarray(p, float)[:, :2] for p in loops])


def dxf_plan(path, layer=None):
    """A badcad Shape from the closed loops of a DXF file (see `read_dxf`)."""
    return plan(read_dxf(path, layer))


def edge_point(shape, near, along=None):
    """The point on the edge of `shape` that is nearest to `near`, and the unit normal that points out of the shape.

    With `along="x"` or `along="y"`, the point is where the edge crosses the line through `near` along that axis.
    For example, `edge_point(body, (200, 15), along="x")` gives the point on the edge at y = 15 that is nearest to
    x = 200. Returns `(point, normal)`, two numpy arrays of length 2."""
    near = np.asarray(near, float)
    best = None
    for loop in shape.to_polygons():
        p = _open(np.asarray(loop, float))
        a, b = p, np.roll(p, -1, axis=0)
        for q, k in _candidates(a, b, near, along):
            d = float(np.hypot(*(q - near)))
            if best is None or d < best[0]:
                best = (d, q, k, p)
    if best is None:
        raise OutlineError(f'no edge point near {tuple(near)}' + (f' along {along}' if along else ''))
    _, q, k, p = best
    t = p[(k + 1) % len(p)] - p[k]
    t = t / max(np.hypot(*t), 1e-12)
    n = np.array([t[1], -t[0]])
    probe = q + n * 0.05
    if _inside(shape, probe):
        n = -n
    return q, n


def edge_frame(point, normal, z):
    """The 3D seat and axis of an item that goes into the edge at `point`, at height `z`.

    The axis points out of the part, as `Ritual.reagent()` and the hardware kinds need it."""
    return (float(point[0]), float(point[1]), float(z)), (float(normal[0]), float(normal[1]), 0.0)


def edge_block(point, normal, width, depth, out=1.0):
    """A rectangle at the edge point that goes `depth` mm into the part, `width` mm wide.

    Add it to the `keep` of a Shell to keep solid material behind a screw in the edge."""
    from badcad import polygon
    q, n = np.asarray(point, float), np.asarray(normal, float)
    t = np.array([-n[1], n[0]])
    a, b = q + n * out, q - n * depth
    pts = [a - t * width / 2, a + t * width / 2, b + t * width / 2, b - t * width / 2]
    s = polygon(pts)
    return s if s.area() > 0 else polygon(pts[::-1])


def _candidates(a, b, near, along):
    if along is None:
        ab = b - a
        L2 = np.maximum((ab ** 2).sum(axis=1), 1e-18)
        t = np.clip(((near - a) * ab).sum(axis=1) / L2, 0.0, 1.0)
        q = a + ab * t[:, None]
        k = int(np.argmin(np.hypot(*(q - near).T)))
        yield q[k], k
        return
    if along not in ('x', 'y'):
        raise OutlineError(f'along must be "x" or "y", not {along!r}')
    i = 1 if along == 'x' else 0                       # the coordinate that stays fixed
    c = near[i]
    lo, hi = np.minimum(a[:, i], b[:, i]), np.maximum(a[:, i], b[:, i])
    for k in np.flatnonzero((lo <= c) & (c <= hi) & (hi > lo)):
        t = (c - a[k, i]) / (b[k, i] - a[k, i])
        yield a[k] + (b[k] - a[k]) * t, int(k)


def _inside(shape, xy):
    from badcad import circle
    return (shape & circle(d=0.02).move(*xy)).area() > 1e-6


def _open(p):
    p = np.asarray(p, float)
    if len(p) > 1 and np.hypot(*(p[0] - p[-1])) <= JOIN:
        p = p[:-1]
    return p


def _join(chains):
    loops, chains = [], [c for c in chains]
    while chains:
        cur = chains.pop()
        grew = True
        while grew and np.hypot(*(cur[0] - cur[-1])) > JOIN:
            grew = False
            for k, c in enumerate(chains):
                if np.hypot(*(cur[-1] - c[0])) <= JOIN:
                    cur = np.vstack([cur, c[1:]])
                elif np.hypot(*(cur[-1] - c[-1])) <= JOIN:
                    cur = np.vstack([cur, c[::-1][1:]])
                else:
                    continue
                chains.pop(k)
                grew = True
                break
        if np.hypot(*(cur[0] - cur[-1])) <= JOIN:
            loops.append(cur)
    return loops


def _arc(cx, cy, r, a0, a1):
    a1 = a1 if a1 > a0 else a1 + 360.0
    n = max(2, int(math.ceil((a1 - a0) / ARC_STEP)) + 1)
    a = np.radians(np.linspace(a0, a1, n))
    return np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)])


def _ezdxf_entities(path):
    import ezdxf
    from ezdxf import path as ezpath
    doc = ezdxf.readfile(str(path))
    out = []
    for e in doc.modelspace():
        kind, layer = e.dxftype(), e.dxf.layer
        if kind == 'LWPOLYLINE':
            p = ezpath.make_path(e)
            pts = [(v.x, v.y) for v in p.flattening(0.01)]
            out.append((layer, pts, bool(e.closed)))
        elif kind == 'POLYLINE':
            pts = [(v.dxf.location.x, v.dxf.location.y) for v in e.vertices]
            out.append((layer, pts, bool(e.is_closed)))
        elif kind == 'LINE':
            out.append((layer, [(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)], False))
        elif kind == 'ARC':
            c = e.dxf.center
            out.append((layer, _arc(c.x, c.y, e.dxf.radius, e.dxf.start_angle, e.dxf.end_angle), False))
        elif kind == 'CIRCLE':
            c = e.dxf.center
            out.append((layer, _arc(c.x, c.y, e.dxf.radius, 0.0, 360.0)[:-1], True))
        elif kind in ('ELLIPSE', 'SPLINE'):
            pts = [(v.x, v.y) for v in ezpath.make_path(e).flattening(0.01)]
            closed = len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= JOIN
            out.append((layer, pts, closed))
    return out


def _plain_entities(path):
    """The LWPOLYLINE entities of a minimal DXF file (an ENTITIES section with no header), as some tools write."""
    lines = Path(path).read_text().splitlines()
    out, cur = [], None
    for code, value in zip(lines[0::2], lines[1::2]):
        code, value = code.strip(), value.strip()
        if code == '0':
            if cur is not None:
                out.append((cur['layer'], cur['pts'], cur['closed']))
            cur = {'layer': '0', 'pts': [], 'closed': False} if value == 'LWPOLYLINE' else None
        elif cur is not None:
            if code == '8':
                cur['layer'] = value
            elif code == '70':
                cur['closed'] = bool(int(value) & 1)
            elif code == '10':
                cur['pts'].append([float(value), 0.0])
            elif code == '20' and cur['pts']:
                cur['pts'][-1][1] = float(value)
    return out
