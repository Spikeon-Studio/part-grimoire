"""Aluminum T-slot extrusions (rails) and the nuts that go into their slots.

`extrusion()` makes a rail, for example a 2020 rail. `t_nut()` makes a nut for the slot of a rail in one of three
styles:

- `slide_in`: a T-nut that slides in from the end of the rail.
- `drop_in`: a roll-in T-nut with a spring ball. It goes into the slot from the front at any point, and turns into
  place.
- `rock_in`: a hammer-head nut. It goes into the slot from the front, and turns 90 degrees when you tighten the
  screw.

To hold a printed part on a rail, use `fasteners.install(..., end=RailNut(style, grip))`. The fastener then has
the screw, the clearance hole through the part, and the nut in the slot.
"""
from dataclasses import dataclass

from badcad import cube, cylinder, polygon, sphere, square


class ExtrusionError(ValueError):
    pass


@dataclass(frozen=True)
class Series:
    """The dimensions of one series of T-slot extrusion, in mm."""
    name: str
    size: float          # the width of the square profile
    opening: float       # the width of the slot at the outer face
    lip: float           # the thickness of the lips at the two sides of the opening
    cavity: float        # the width of the slot behind the lips
    depth: float         # the depth of the slot from the outer face
    bore: float          # the diameter of the center bore
    sizes: tuple         # the screw sizes of the nuts


SERIES = {
    '2020': Series('2020', 20.0, 6.2, 1.8, 11.0, 6.1, 4.2, ('M3', 'M4', 'M5')),
}
STYLES = {'slide_in': 'slide-in T-nut', 'drop_in': 'drop-in T-nut', 'rock_in': 'rock-in T-nut'}
NUT_LENGTH = {'slide_in': 10.0, 'drop_in': 10.0, 'rock_in': 6.0}
THREAD = {'M3': 3.0, 'M4': 4.0, 'M5': 5.0}
FIT = 0.4            # mm: the nut is this much narrower than the slot


def series(name='2020'):
    key = str(int(name)) if isinstance(name, float) else str(name)
    if key not in SERIES:
        raise ExtrusionError(f'series {name!r}: use one of {", ".join(SERIES)}')
    return SERIES[key]


def _side(s):
    """The slot of the +y side of the profile, as a 2D shape to remove."""
    half = s.size / 2
    opening = square(s.opening, s.lip + 1.0).move(-s.opening / 2, half - s.lip)
    top = half - s.lip
    taper = top - (s.depth - s.lip)
    cavity = polygon([(-s.cavity / 2, top), (s.cavity / 2, top), (s.cavity / 2, top - 1.5),
                      (s.opening / 2 - 0.3, taper), (-s.opening / 2 + 0.3, taper), (-s.cavity / 2, top - 1.5)][::-1])
    if cavity.area() < 0:
        cavity = polygon([(-s.cavity / 2, top), (-s.cavity / 2, top - 1.5), (-s.opening / 2 + 0.3, taper),
                          (s.opening / 2 - 0.3, taper), (s.cavity / 2, top - 1.5), (s.cavity / 2, top)])
    return opening + cavity


def profile(name='2020'):
    """The 2D profile of a rail, centered on the origin, with a slot on each side."""
    s = series(name)
    out = square(s.size, s.size, center=True) - square(s.bore, s.bore, center=True).rotate(z=45)
    side = _side(s)
    for k in range(4):
        out = out - side.rotate(z=90 * k)
    return out


def extrusion(length, name='2020'):
    """A rail of `length` mm. The seat is the center of one end, and the rail goes along -z from it."""
    return profile(name).extrude(length).move(z=-length)


def t_nut(style='slide_in', size='M5', name='2020'):
    """A nut for the slot of a rail. The seat is the outer face of the rail, where the screw goes in. The nut is
    below the seat, and its long side is along y (along the slot)."""
    s = series(name)
    if style not in STYLES:
        raise ExtrusionError(f'style {style!r}: use one of {", ".join(STYLES)}')
    size = size if isinstance(size, str) else f'M{size:g}'
    if size not in s.sizes:
        raise ExtrusionError(f'size {size!r}: the nuts of the {s.name} series are {", ".join(s.sizes)}')
    length = NUT_LENGTH[style]
    tongue_w, body_w = s.opening - FIT, s.cavity - FIT
    body_h = s.depth - s.lip - 1.0
    tongue = cube(tongue_w, length, s.lip - 0.2).move(-tongue_w / 2, -length / 2, -s.lip)
    if style == 'slide_in':
        body = cube(body_w, length, body_h).move(-body_w / 2, -length / 2, -s.lip - body_h)
    elif style == 'drop_in':
        # one side is cut away at an angle, so that the nut rolls into the slot
        xz = [(-body_w / 2, -s.lip), (body_w / 2, -s.lip), (body_w / 2, -s.lip - 0.4 * body_h),
              (tongue_w / 2, -s.lip - body_h), (-body_w / 2, -s.lip - body_h)]
        body = _xz_prism(xz, length) + sphere(d=2.0).move(body_w / 2 - 1.5, 0, -s.lip - 0.3 * body_h)
    else:
        # a hammer head: a rounded bottom, and two corners cut off so that it turns in the slot
        xz = [(-body_w / 2, -s.lip), (body_w / 2, -s.lip), (body_w / 2 - 1.5, -s.lip - body_h),
              (-body_w / 2 + 1.5, -s.lip - body_h)]
        body = _xz_prism(xz, length)
        c = 0.45 * length                          # the size of the two cut corners
        corner = cube(2 * c, 2 * c, body_h + 2).move(-c, -c, -s.lip - body_h - 1).rotate(z=45)
        body = body - corner.move(body_w / 2, length / 2) - corner.move(-body_w / 2, -length / 2)
    slot = _side(s).move(0, -s.size / 2).offset(-FIT / 2, 'miter')      # the slot, with the outer face at z = 0
    nut = (tongue + body) & slot.extrude(length + 2).rotate(x=90).move(y=length / 2 + 1)
    return nut - cylinder(h=s.depth + 2, d=THREAD[size] * 0.85).move(z=-s.depth - 1)


def _xz_prism(points, length):
    shape = polygon(points)
    if shape.area() < 0:
        shape = polygon(points[::-1])
    return shape.extrude(length).rotate(x=90).move(y=length / 2)


def nut_name(style, size, name='2020'):
    """The reagent name of a nut, for example "M5 slide-in T-nut, 2020"."""
    size = size if isinstance(size, str) else f'M{size:g}'
    return f'{size} {STYLES[style]}, {series(name).name}'


def rail_name(length, name='2020'):
    """The reagent name of a rail, for example "2020 rail, 250 mm"."""
    return f'{series(name).name} rail, {length:g} mm'


# The rubric kinds. The import is here, at the end, because hardware.py imports this module.
from .hardware import STEEL, kind  # noqa: E402

ALUMINUM = '#9ea3a8'


@kind('extrusion', ALUMINUM)
def _extrusion_kind(length, series='2020'):
    return extrusion(length, series)


@kind('t_nut', STEEL)
def _t_nut_kind(size='M5', style='slide_in', series='2020'):
    return t_nut(style, size, series)
