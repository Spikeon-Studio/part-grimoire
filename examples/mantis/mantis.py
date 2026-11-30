"""The Mantis wing set of the ExoGuitar: the body wings of a headless guitar.

The body has a core of two 2020 aluminum rails. The wing set attaches to the rails: a bass wing of two pieces at the
left, a treble wing at the right, and a dark treble horn that curls out from the treble edge. Each wing piece is a
shell with a back cover. The back face is at z = 0 and the front face at z = 50.
"""
from pathlib import Path

import numpy as np
from badcad import square

from partgrimoire import Ritual
from badcad import union

from partgrimoire.extrusions import rail_name
from partgrimoire.fasteners import HeatSetInsert, RailNut, Threaded, install
from partgrimoire.features import knockout, knockout_cap, panel_hole
from partgrimoire.outline import edge_block, edge_frame, edge_point, plan, read_dxf, resample
from partgrimoire.shell import Clip, Cover, Shell, slab

HERE = Path(__file__).parent
BIG = 1000.0

# The core: two rails at x = -50 and x = 50. The rail ends at the tail are at y = -100.
T = 50.0                      # the thickness of the body
CORE = 60.0                   # the half width of the core (the outer faces of the rails)
RAIL_X = 50.0
RAIL_BOTTOM = -100.0
RAILS = {'bass': (-RAIL_X, 250.0), 'treble': (RAIL_X, 200.0)}
SLOT_Z = 10.0                 # the height of the outer slot of each rail

WALL, SKIN, FLANGE = 7.0, 3.0, 7.0
SEAM_Y = 20.0                 # the seam between the two pieces of the bass wing


def box(x0, y0, x1, y1):
    return square(x1 - x0, y1 - y0).move(x0, y0)


REGIONS = {
    'upper-left': box(-BIG, SEAM_Y, -CORE, BIG),
    'lower-left': box(-BIG, -BIG, -CORE, SEAM_Y),
    'right': box(CORE, -BIG, BIG, BIG),
}
SIDE = {'upper-left': -1, 'lower-left': -1, 'right': 1}


# The drawing has a higher bass shoulder than the core. This moves the bass side of the outline down to the
# shoulder, and keeps the outline the same at the core and at the bottom.
SHOULDER, TRACE = 158.3, 188.3


def _ramp(v, lo, hi):
    t = np.clip((v - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fit_to_shoulder(p):
    p = np.array(p, float)
    bass = -(TRACE - SHOULDER) * _ramp(p[:, 1], SEAM_Y, TRACE)
    p[:, 1] += (1.0 - _ramp(p[:, 0], -CORE, 0.0)) * bass
    return p


def drawing(name, layer=None):
    return plan([resample(fit_to_shoulder(lp), 2.0) for lp in read_dxf(HERE / name, layer)])


BODY = drawing('outline.dxf', 'body')            # the body without the treble horn
FULL = drawing('outline.dxf', 'full')            # the body with the treble horn
HORN = drawing('horn.dxf')
WINGS = BODY - box(-CORE, -BIG, CORE, BIG)
FLANGE_ZONE = box(-CORE - FLANGE, RAIL_BOTTOM, CORE + FLANGE, BIG)


def piece_plan(name):
    return WINGS & REGIONS[name]


# The fasteners. Each one is made one time; its cut goes into each piece that it touches.

RAIL_BOLTS = [('upper-left', 50.0), ('upper-left', 128.0), ('lower-left', -45.0), ('lower-left', -5.0),
              ('right', -75.0), ('right', -10.0), ('right', 62.0)]
RAIL_SCREWS = [(name, install('M5', at=(SIDE[name] * (CORE + FLANGE), y, SLOT_Z), direction=(-SIDE[name], 0, 0),
                              length=10, end=RailNut('slide_in', grip=FLANGE), head='button'))
               for name, y in RAIL_BOLTS]

SEAM_SCREWS = [install('M4', at=(x, SEAM_Y - WALL, T / 2), direction=(0, 1, 0), length=12,
                       end=HeatSetInsert(grip=WALL)) for x in (-95.0, -150.0)]

STRAP_H = 12.0
STRAPS = {name: edge_point(piece_plan(name), near) for name, near in
          (('lower-left', (-75.0, -120.0)), ('upper-left', tuple(fit_to_shoulder([(-177.0, 285.0)])[0])))}
STRAP_SCREWS = {name: install('M3', at=edge_frame(q + n * STRAP_H, n, T / 2)[0], direction=(-n[0], -n[1], 0),
                              length=20, end=Threaded(grip=STRAP_H), head='button', tip='self_tapping')
                for name, (q, n) in STRAPS.items()}

HORN_BAND, HORN_FIT, HORN_HEAD = 10.0, 0.2, 3.0
HORN_POINTS = [edge_point(FULL, (300.0, y), along='x') for y in (-10.0, 15.0, 40.0)]
HORN_SCREWS = [install('M3', at=edge_frame(q, n, T / 2)[0], direction=(-n[0], -n[1], 0), length=20,
                       end=Threaded(grip=HORN_BAND + HORN_FIT - HORN_HEAD), recess=HORN_HEAD, head='button',
                       tip='self_tapping') for q, n in HORN_POINTS]

JACK_Z = 25.0
JACK = edge_point(piece_plan('right'), (168.0, -100.0))

CONTROLS = [((86.5, -0.7), 7.5), ((124.4, -13.6), 12.0), ((122.8, -55.3), 7.5)]    # (x, y), hole diameter


def keep(name):
    """The material that stays solid in the pocket: behind each strap screw and each horn screw."""
    out = []
    if name in STRAPS:
        q, n = STRAPS[name]
        out.append(edge_block(q, n, 16.0, 32.0))
    if name == 'right':
        for q, n in HORN_POINTS:
            inner = q - n * (HORN_BAND + HORN_FIT)
            out.append(edge_block(inner, n, 16.0, 25.0, out=2.0))
    return out


# The back covers clip in: two hinge lugs at the rail edge, and a latch at the opposite edge.
CLIPS = {
    'upper-left': Clip(lugs=((-65.0, 60.0), (-65.0, 100.0)), latch=tuple(fit_to_shoulder([(-110.0, 120.0)])[0])),
    'lower-left': Clip(lugs=((-65.0, -60.0), (-65.0, -20.0)), latch=(-160.0, -40.0)),
    'right': Clip(lugs=((65.0, -50.0), (65.0, 10.0)), latch=(150.0, -20.0)),
}


def shell(name):
    cover = Cover(t=3.0, recess=3.0, reach=2.0, clip=CLIPS[name])
    return Shell(piece_plan(name), T, wall=WALL, skin=SKIN, keep=keep(name), trim=FLANGE_ZONE, round=4.0,
                 cover=cover)


SHELLS = {name: shell(name) for name in REGIONS}


def _touches(solid, cut):
    a, b = solid.bounding_box(), cut.bounding_box()
    return all(a[i] <= b[i + 3] and b[i] <= a[i + 3] for i in range(3))


def _cut(solid, cuts):
    cuts = [c for c in cuts if _touches(solid, c)]
    return solid - union(cuts) if cuts else solid


def wing(name):
    solid = SHELLS[name].solid()
    cuts = [f.cut() for piece, f in RAIL_SCREWS if piece == name]
    if name in ('upper-left', 'lower-left'):
        cuts += [f.cut() for f in SEAM_SCREWS]
    if name in STRAP_SCREWS:
        cuts.append(STRAP_SCREWS[name].cut())
    if name == 'right':
        cuts += [f.cut() for f in HORN_SCREWS]
        q, n = JACK
        cuts.append(panel_hole(edge_frame(q, n, JACK_Z)[0], edge_frame(q, n, JACK_Z)[1], 9.7, WALL, 15.0, 0.5))
        cuts += [knockout((x, y, T), (0, 0, 1), d, SKIN) for (x, y), d in CONTROLS]
    return _cut(solid, cuts)


def cover(name):
    return SHELLS[name].cover_plate()


def horn():
    return _cut(slab(HORN, 0.0, T), [f.cut() for f in HORN_SCREWS])


def talismans():
    out = {name: wing(name) for name in REGIONS}
    out['treble-horn'] = horn()
    out.update({f'{name}-cover': cover(name) for name in REGIONS})
    return out


BACK = (-35.0, -40.0)
FRONT = (-35.0, 30.0)


def ritual(talismans):
    r = Ritual()
    r.rite('inserts', camera=BACK)
    r.rite('join', camera=BACK)
    r.rite('straps', camera=BACK)
    r.rite('horn', camera=FRONT)
    r.rite('jack', camera=BACK)
    r.rite('controls', camera=FRONT)
    r.rite('rails', camera=BACK)
    r.rite('covers', camera=BACK)

    r.talisman('upper-left', talismans['upper-left'])
    r.talisman('lower-left', talismans['lower-left'], rite='join', direction=(0, -1, 0), explode=0.4)
    r.talisman('right', talismans['right'])
    for f in SEAM_SCREWS:
        r.fastener(f, rite='join', explode=0.6, end_rite='inserts', end_explode=0.3)

    for name, (q, n) in STRAPS.items():
        seat, axis = edge_frame(q, n, T / 2)
        r.reagent('Strap button', at=seat, axis=axis, rite='straps', explode=0.3)
        r.fastener(STRAP_SCREWS[name], rite='straps', explode=0.5)

    r.talisman('treble-horn', talismans['treble-horn'], rite='horn', direction=(1, 0, 0), explode=0.4)
    for f in HORN_SCREWS:
        r.fastener(f, rite='horn', explode=0.7)

    seat, axis = edge_frame(*JACK, JACK_Z)
    r.reagent('Output jack', at=seat, axis=axis, rite='jack', direction=tuple(-v for v in axis), explode=0.3)

    for (x, y), d in CONTROLS:
        r.talisman(f'cap {x:g}', knockout_cap((x, y, T), (0, 0, 1), d, SKIN), rite='controls', explode=0.4,
                   phantom=True)

    for side, (x, length) in RAILS.items():
        top = RAIL_BOTTOM + length
        r.reagent(rail_name(length), at=(x, top, SLOT_Z), axis=(0, 1, 0), rite='rails', explode=0.0, phantom=True)
    for _, f in RAIL_SCREWS:
        r.fastener(f, rite='rails', explode=0.4, end_explode=0.15)

    for name in REGIONS:
        r.talisman(f'{name}-cover', talismans[f'{name}-cover'], rite='covers', direction=(0, 0, -1), explode=0.4)
    return r
