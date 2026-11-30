"""Hollow pieces: a closed front face, walls along the outline, an open pocket at the back, and a back cover.

A large printed piece, for example the body of a guitar or the case of a device, is not solid. It is a shell: a
skin at the front, walls along the outline, and a pocket that opens at the back. A back cover closes the pocket. It
sits in a recess, flush with the back face, and screws go through it into bosses in the pocket.

The back face is at z = 0 and the front face is at z = height. The cover is at the back, so the pieces print with
the front face down.
"""
from dataclasses import dataclass, field

import numpy as np
from badcad import Solid, circle, compose, cube, cylinder, polygon

from .outline import edge_point


def slab(shape, z0, z1):
    """The solid of a 2D Shape from z0 to z1."""
    return shape.extrude(z1 - z0).move(z=z0)


LUG_LEN = 15.0               # mm: the length of a hinge lug along the edge
LATCH_SLOT = (50.0, 1.5)     # mm: (length, width) of the slot that makes the latch strip flexible
LATCH_STRIP = 2.0            # mm: the width of the latch strip between the slot and the edge
TOOTH = (0.8, 1.6, 6.0)      # mm: (how far the tooth goes out, its height, its length along the edge)
TOOTH_Z = 1.0                # mm: the height of the tooth above the outer face of the cover
CLIP_FIT = 0.2               # mm: the clearance around the lugs and the tooth


@dataclass(frozen=True)
class Clip:
    """A back cover with no screws: hinge lugs at one edge, and a latch with a tooth at the opposite edge.

    `lugs` is a list of (x, y) points near the edge of the cover: a hinge lug goes out from the edge at each point,
    into a slot in the wall of the recess. `latch` is an (x, y) point near the opposite edge: a tooth goes out from
    the edge there and clicks into a notch. A slot along the edge behind the tooth makes the strip flexible.
    `release` is (length, depth) of a notch in the recess next to the latch, for a small flat screwdriver.

    To attach the cover, put the lugs into their slots, turn the cover down, and push the latch edge until it
    clicks. To remove it, push the latch strip in with the screwdriver, then lift the latch edge."""
    lugs: tuple
    latch: tuple
    release: tuple = (6.0, 1.5)
    slot: tuple = LATCH_SLOT


@dataclass(frozen=True)
class Cover:
    """A back cover in a recess in the back face.

    `t` is the thickness of the cover. `recess` is the depth of the recess: if it is equal to `t`, the cover is flush
    with the back face. `reach` is how far the cover goes past the edge of the pocket, onto the walls. `gap` is the
    clearance around the cover in the recess. `clip` holds the cover with hinge lugs and a latch (see `Clip`),
    with no screws."""
    t: float = 3.0
    recess: float = 3.0
    reach: float = 2.0
    gap: float = 0.2
    clip: Clip = None


@dataclass
class Shell:
    """A hollow piece made from a 2D plan.

    `plan` is the outline of the piece, a badcad Shape. `height` is the thickness of the piece. `wall` is the
    thickness of the walls along the outline, and `skin` the thickness of the front face. `keep` is a list of Shapes
    that stay solid in the pocket, for example the material behind a screw in the edge (see
    `outline.edge_block()`). `trim` is a Shape where the pocket does not go, for example a flange along one edge.
    `round` rounds the inner corners of the pocket. `cover` adds a back cover (see `Cover`). `bosses` is a list of
    (x, y) points: a boss of diameter `boss_d` goes from the cover to the front skin at each point."""
    plan: object
    height: float
    wall: float = 3.0
    skin: float = 2.0
    keep: list = field(default_factory=list)
    trim: object = None
    round: float = 0.0
    cover: Cover = None
    bosses: list = field(default_factory=list)
    boss_d: float = 10.0

    @property
    def floor(self):
        """The z of the inner side of the front skin."""
        return self.height - self.skin

    def pocket(self):
        """The 2D shape of the pocket. The shell keeps it, so change a copy of the shell, not its fields."""
        if getattr(self, '_pocket', None) is not None:
            return self._pocket
        p = self.plan.offset(-self.wall, 'round')
        if self.trim is not None:
            p = p - self.trim
        for k in self.keep:
            p = p - k
        if self.round > 0:
            p = p.offset(-self.round, 'round').offset(self.round, 'round')
        self._pocket = p
        return p

    def cover_outline(self):
        """The 2D shape of the back cover."""
        return self.pocket().offset(self.cover.reach, 'round')

    def boss_solid(self):
        """The bosses, from the cover to the front skin."""
        z0 = self.cover.recess if self.cover else 0.0
        out = Solid()
        for x, y in self.bosses:
            out = out + cylinder(h=self.floor - z0 + 0.5, d=self.boss_d).move(x, y, z0)
        return out

    def solid(self):
        """The piece: the plan to the full height, less the pocket, plus the bosses, less the cover recess."""
        body = slab(self.plan, 0.0, self.height)
        cut = slab(self.pocket(), -1.0, self.floor)
        if self.bosses:
            cut = cut - self.boss_solid()
        body = body - cut
        if self.cover:
            recess = self.cover_outline().offset(self.cover.gap, 'round')
            body = body - slab(recess, -1.0, self.cover.recess)
            if self.cover.clip:
                body = body - compose(clip_room(recess, self.cover.clip, self.cover.recess - self.cover.t,
                                                self.cover.recess))
        return body

    def cover_plate(self):
        """The back cover in its location: in the recess, with its outer face at z = recess - t."""
        c = self.cover
        if c.clip:
            return clip_cover(self.cover_outline(), c.clip, c.recess - c.t, c.recess)
        return slab(self.cover_outline(), c.recess - c.t, c.recess)


def boss_points(pocket, spacing=80.0, inset=4.0, least=3):
    """Points for cover bosses along the edge of a pocket, about `spacing` mm apart.

    Each point is `inset` mm in from the edge of the pocket. Use an inset a little less than the radius of the boss,
    so that the boss joins the wall. Each part of the pocket gets at least `least` points."""
    out = []
    for part in pocket.decompose():
        inner = part.offset(-inset, 'round')
        for loop in inner.to_polygons():
            p = np.asarray(loop, float)
            seg = np.hypot(*(np.roll(p, -1, axis=0) - p).T)
            if seg.sum() <= 0:
                continue
            area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
            if area < 0:          # a hole in the pocket: no bosses on it
                continue
            d = np.r_[0.0, np.cumsum(seg)]
            n = max(least, int(round(d[-1] / spacing)))
            ring = np.vstack([p, p[:1]])
            for t in (np.arange(n) + 0.5) * d[-1] / n:
                out.append((float(np.interp(t, d, ring[:, 0])), float(np.interp(t, d, ring[:, 1]))))
    return out


# The clip cover. `face` is the z of the outer face of the cover, and `top` the z of its inner face. Each lug, tooth,
# and notch is built at the origin with the edge along y and the inside of the cover at +x, then turned to its edge
# point.

def clip_cover(outline, clip, face, top):
    """The cover plate with its hinge lugs and its latch tooth, less the slot of the latch strip."""
    plate = slab(outline, face, top)
    adds = [_at_edge(_lug(face, top, 0.0), q, n) for q, n in _frames(outline, clip.lugs)]
    adds.append(_at_edge(_tooth(face), *_frame(outline, clip.latch)))
    slot = slab(_latch_slot(outline, clip.latch, clip.slot), face - 1.0, top + 1.0)
    return plate + compose(adds) - slot


def clip_room(recess, clip, face, top):
    """The cuts in the piece for a clip cover: a slot for each lug, a notch for the tooth, and the release notch."""
    tools = [_at_edge(_lug(face, top, CLIP_FIT), q, n) for q, n in _frames(recess, clip.lugs)]
    tools.append(_at_edge(_notch(face), *_frame(recess, clip.latch)))
    length, depth = clip.release
    q, n = _along_edge(recess, clip.latch, TOOTH[2] / 2 + 2.0 + length / 2)
    tools.append(_at_edge(cube(depth + 1.0, length, top - face + 1.0).move(-depth, -length / 2, face - 1.0), q, n))
    return tools


def _frame(outline, near):
    """The edge point and the inward normal."""
    q, n = edge_point(outline, near)
    return q, -n


def _frames(outline, points):
    return [_frame(outline, p) for p in points]


def _lug(face, top, grow):
    g, lug = grow, (top - face) / 2
    length = LUG_LEN + 2 * g
    zc = face + lug
    box = cube(lug + g + 1.0, length, lug + g).move(-lug - g, -length / 2, zc)
    head = box & _across(circle(r=lug + g).move(0.0, zc), length)
    d = g * np.sqrt(2.0)
    under = _across(_profile([(1.0, face - 1.0 - d), (1.0, zc + 0.01), (-lug - d, zc + 0.01)]), length)
    if not g:
        under = under & cube(lug + 2.0, length + 2.0, lug + 1.0).move(-lug - 1.0, -length / 2 - 1.0, face)
    return head + under


def _tooth(face):
    out, high, long_ = TOOTH
    z = face + TOOTH_Z
    return _across(_profile([(0.5, z - 0.5), (-out, z + out), (-out, z + out + 0.2), (0.5, z + high)]), long_)


def _notch(face):
    out, high, long_ = TOOTH
    f = CLIP_FIT
    tz = face + TOOTH_Z
    low = tz - f * np.sqrt(2.0)
    return _across(_profile([(1.0, low - 1.0), (-(out + f), low + out + f), (-(out + f), tz + high + f),
                             (1.0, tz + high + f)]), long_ + 2 * f)


def _latch_slot(outline, near, slot):
    length, width = slot
    band = outline.offset(-LATCH_STRIP, 'round') - outline.offset(-(LATCH_STRIP + width), 'round')
    mid = outline.offset(-(LATCH_STRIP + width / 2), 'round')
    half = length / 2 - width / 2
    run = [_along_edge(mid, near, s) for s in np.linspace(-half, half, int(np.ceil(length / 2.0)) + 1)]
    pts = np.array([q for q, _ in run])
    ns = np.array([n for _, n in run])
    a = width / 2 + 0.5
    window = _profile([tuple(p) for p in pts - ns * a] + [tuple(p) for p in (pts + ns * a)[::-1]])
    return (band & window) + circle(d=width).move(*pts[0]) + circle(d=width).move(*pts[-1])


def _across(profile, width):
    return profile.extrude(width).rotate(x=90).move(0.0, width / 2, 0.0)


def _profile(pts):
    area = 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return polygon(pts if area > 0 else pts[::-1])


def _at_edge(solid, q, n):
    return solid.rotate(z=float(np.degrees(np.arctan2(n[1], n[0])))).move(float(q[0]), float(q[1]), 0.0)


def _along_edge(shape, near, s):
    """The point `s` mm along the edge from the point nearest to `near`, and the inward normal there."""
    near = np.asarray(near, float)
    poly = min((np.asarray(p, float) for p in shape.to_polygons()),
               key=lambda p: float(np.min(np.linalg.norm(p - near, axis=1))))
    seg = np.diff(np.vstack([poly, poly[:1]]), axis=0)
    lens = np.linalg.norm(seg, axis=1)
    cum = np.concatenate([[0.0], np.cumsum(lens)])
    total = cum[-1]
    ccw = 0.5 * np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]) > 0

    def at(t):
        t %= total
        i = int(min(np.searchsorted(cum, t, side='right') - 1, len(seg) - 1))
        d = seg[i] / max(lens[i], 1e-12)
        inward = np.array([-d[1], d[0]]) if ccw else np.array([d[1], -d[0]])
        return poly[i] + (t - cum[i]) * d, inward, d

    best = None
    for i in range(len(seg)):
        if lens[i] == 0:
            continue
        u = float(np.clip(np.dot(near - poly[i], seg[i]) / lens[i] ** 2, 0.0, 1.0))
        dist = float(np.linalg.norm(poly[i] + u * seg[i] - near))
        if best is None or dist < best[0]:
            best = (dist, cum[i] + u * lens[i])
    t0 = best[1]
    _, n0, d0 = at(t0)
    v = np.array([-n0[1], n0[0]])
    sign = 1.0 if np.dot(d0, v) > 0 else -1.0
    q, n, _ = at(t0 + sign * s)
    return q, n
