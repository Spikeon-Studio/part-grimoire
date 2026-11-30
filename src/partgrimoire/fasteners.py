"""Screws, nuts, washers, and heat-set inserts, metric and imperial, and the holes that install them.

A system (`METRIC` or `IMPERIAL`) has its sizes and its standard screw lengths. Each `Size` has the dimensions of
its heads, nuts, washers, and inserts, in mm. Edit the tables to change a size for all parts. `install()` gives a
`Fastener`: the cut for the talismans, and the reagents for the ritual.
"""
import math
from dataclasses import dataclass
from fractions import Fraction

import numpy as np
from badcad import Solid, circle, conic, cylinder, polygon

from .hardware import BRASS, STEEL, kind

INCH = 25.4
HEADS = ('grub', 'socket', 'short_socket', 'button', 'countersunk')
BITS = ('hex', 'phillips', 'flathead', 'torx', 'security_torx')
TIPS = ('flat', 'self_tapping')
THREADS = ('coarse', 'fine')
HEAD_NAMES = {'grub': 'grub screw', 'socket': 'socket head screw', 'short_socket': 'short socket head screw',
              'button': 'button head screw', 'countersunk': 'countersunk screw'}
BIT_NAMES = {'hex': 'hex', 'phillips': 'Phillips', 'flathead': 'flathead', 'torx': 'Torx',
             'security_torx': 'security Torx'}
SEAT_ON_TOP = ('grub', 'countersunk')   # the seat of these screws is their top, not the face under the head
HEAD_GAP = 0.6       # mm added to the diameter of a head or washer seat
NUT_GAP = 0.2        # mm added to each side of a nut pocket
TIP_GAP = 1.0        # mm: the hole continues this far past the screw tip
AIR = 1.0            # mm: a cut continues this far out of the face, so that it opens cleanly
ENTRAP_GAP = 0.4     # mm added to the width and the height of an entrapped pocket: the wiggle room
SKIN = 0.5           # mm: the skin around an entrapped pocket that finds the talisman it is in
FN = 48


class FastenerError(ValueError):
    pass


@dataclass(frozen=True)
class Size:
    """One screw size of a system. All dimensions are in mm. A head is (diameter, height, hex key)."""
    name: str
    d: float
    coarse: float            # pitch of the coarse thread
    fine: float              # pitch of the fine thread
    socket: tuple
    short_socket: tuple
    button: tuple
    countersunk: tuple
    grub_key: float
    hex_nut: tuple           # (across flats, height)
    square_nut: tuple        # (width, height)
    washer: tuple            # (inner diameter, outer diameter, thickness)
    insert: tuple            # (outer diameter, length, diameter of the hole in the plastic)
    clearance: float         # the hole that the screw goes through freely
    tpi: tuple = ()          # imperial: threads per inch, (coarse, fine)

    def head(self, head):
        return (self.d, 0.0, self.grub_key) if head == 'grub' else getattr(self, head)

    def pitch(self, thread):
        return self.coarse if thread == 'coarse' else self.fine


@dataclass(frozen=True)
class System:
    name: str
    sizes: dict              # name -> Size
    lengths: tuple           # the standard screw lengths, as labels: "10" (mm) or "1-1/4" (inch)
    unit: float              # mm per length unit
    countersink: float       # the angle of a countersunk head, in degrees

    def size(self, size):
        key = _size_key(size, self)
        if key not in self.sizes:
            other = next((s for s in SYSTEMS.values() if s is not self and _size_key(size, s) in s.sizes), None)
            hint = f'; it is a size of system="{other.name}"' if other else ''
            raise FastenerError(f'"{key}" is not a {self.name} size{hint}. Use one of {", ".join(self.sizes)}')
        return self.sizes[key]

    def length(self, length):
        """Return (mm, label) of a standard length. A metric length is in mm, an imperial length in inches."""
        value = _number(length)
        for label in self.lengths:
            if abs(_number(label) - value) < 1e-6:
                return value * self.unit, label
        near = sorted(self.lengths, key=lambda lb: abs(_number(lb) - value))[:3]
        unit = 'mm' if self.name == 'metric' else 'inch'
        given = f'{length:g}' if isinstance(length, (int, float)) else length
        raise FastenerError(f'"{given}" is not a standard {self.name} screw length ({unit}); the nearest are '
                            f'{", ".join(sorted(near, key=_number))}. Add a length to {self.name.upper()}.lengths '
                            'if you need it')


def _m(name, d, coarse, fine, socket, short_socket, button, countersunk, grub_key, hex_nut, square_nut, washer,
       insert, clearance):
    return Size(name, d, coarse, fine, socket, short_socket, button, countersunk, grub_key, hex_nut, square_nut,
                washer, insert, clearance)


# Metric. Heads: ISO 4762 socket, DIN 7984 short socket, ISO 7380 button, ISO 10642 countersunk (90°),
# ISO 4026 grub. ISO 261 pitch, ISO 4032 hex nut, DIN 562 square nut, ISO 7089 washer, typical heat-set inserts.
METRIC = System('metric', {s.name: s for s in [
    _m('M2', 2.0, 0.4, 0.25, (3.8, 2.0, 1.5), (3.8, 1.3, 1.3), (3.5, 1.3, 1.3), (4.0, 1.2, 1.3), 0.9,
       (4.0, 1.6), (4.0, 1.2), (2.2, 5.0, 0.3), (3.6, 3.0, 3.2), 2.4),
    _m('M2.5', 2.5, 0.45, 0.35, (4.5, 2.5, 2.0), (4.5, 1.6, 1.5), (4.7, 1.5, 1.5), (5.0, 1.5, 1.5), 1.3,
       (5.0, 2.0), (5.0, 1.6), (2.7, 6.0, 0.5), (4.6, 4.0, 4.0), 2.9),
    _m('M3', 3.0, 0.5, 0.35, (5.5, 3.0, 2.5), (5.5, 2.0, 2.0), (5.7, 1.65, 2.0), (6.72, 1.86, 2.0), 1.5,
       (5.5, 2.4), (5.5, 1.8), (3.2, 7.0, 0.5), (4.6, 5.7, 4.0), 3.4),
    _m('M4', 4.0, 0.7, 0.5, (7.0, 4.0, 3.0), (7.0, 2.8, 2.5), (7.6, 2.2, 2.5), (8.96, 2.48, 2.5), 2.0,
       (7.0, 3.2), (7.0, 2.2), (4.3, 9.0, 0.8), (6.3, 8.1, 5.6), 4.5),
    _m('M5', 5.0, 0.8, 0.5, (8.5, 5.0, 4.0), (8.5, 3.5, 3.0), (9.5, 2.75, 3.0), (11.2, 3.1, 3.0), 2.5,
       (8.0, 4.7), (8.0, 2.7), (5.3, 10.0, 1.0), (7.1, 9.5, 6.4), 5.5),
    _m('M6', 6.0, 1.0, 0.75, (10.0, 6.0, 5.0), (10.0, 4.0, 4.0), (10.5, 3.3, 4.0), (13.44, 3.72, 4.0), 3.0,
       (10.0, 5.2), (10.0, 3.2), (6.4, 12.0, 1.6), (8.7, 12.7, 8.0), 6.6),
    _m('M8', 8.0, 1.25, 1.0, (13.0, 8.0, 6.0), (13.0, 5.0, 5.0), (14.0, 4.4, 5.0), (17.92, 4.96, 5.0), 4.0,
       (13.0, 6.8), (13.0, 4.0), (8.4, 16.0, 1.6), (10.1, 12.7, 9.7), 9.0),
]}, ('2', '2.5', '3', '4', '5', '6', '8', '10', '12', '14', '16', '18', '20', '22', '25', '28', '30', '35', '40',
     '45', '50', '55', '60', '65', '70', '75', '80', '90', '100'), 1.0, 90.0)


def _i(name, d, tpi, socket, short_socket, button, countersunk_d, countersunk_key, grub_key, hex_nut, square_nut,
       washer, insert, clearance):
    """An imperial size from inches. The height of the 82° countersunk head comes from its diameter."""
    k = (countersunk_d - d) / 2 / math.tan(math.radians(41))

    def mm(values):
        return tuple(round(v * INCH, 3) for v in values)
    return Size(name, round(d * INCH, 3), round(INCH / tpi[0], 4), round(INCH / tpi[1], 4), mm(socket),
                mm(short_socket), mm(button), mm((countersunk_d, k, countersunk_key)), round(grub_key * INCH, 3),
                mm(hex_nut), mm(square_nut), mm(washer), mm(insert), round(clearance * INCH, 3), tpi)


# Imperial (inch). UNC and UNF threads, ASME B18.3 socket, low-head socket, button, and 82° countersunk heads,
# machine screw nuts, SAE washers, and typical heat-set inserts. Check the datasheet of your insert.
IMPERIAL = System('imperial', {s.name: s for s in [
    _i('#2', 0.086, (56, 64), (0.140, 0.086, 0.078), (0.140, 0.052, 0.062), (0.164, 0.050, 0.050), 0.172, 0.050,
       0.035, (0.1875, 0.0625), (0.1875, 0.0625), (0.094, 0.250, 0.020), (0.130, 0.115, 0.116), 0.096),
    _i('#4', 0.112, (40, 48), (0.183, 0.112, 0.094), (0.183, 0.067, 0.078), (0.213, 0.060, 0.0625), 0.225, 0.0625,
       0.050, (0.25, 0.09375), (0.25, 0.09375), (0.125, 0.312, 0.032), (0.175, 0.135, 0.159), 0.120),
    _i('#6', 0.138, (32, 40), (0.226, 0.138, 0.109), (0.226, 0.083, 0.094), (0.262, 0.075, 0.078), 0.279, 0.078,
       0.0625, (0.3125, 0.109), (0.3125, 0.109), (0.156, 0.375, 0.049), (0.212, 0.150, 0.190), 0.150),
    _i('#8', 0.164, (32, 36), (0.270, 0.164, 0.141), (0.270, 0.098, 0.109), (0.312, 0.090, 0.094), 0.332, 0.094,
       0.078, (0.34375, 0.125), (0.34375, 0.125), (0.188, 0.438, 0.049), (0.244, 0.185, 0.221), 0.177),
    _i('#10', 0.190, (24, 32), (0.312, 0.190, 0.156), (0.312, 0.114, 0.125), (0.361, 0.105, 0.125), 0.385, 0.125,
       0.094, (0.375, 0.125), (0.375, 0.125), (0.219, 0.500, 0.049), (0.272, 0.225, 0.250), 0.201),
    _i('1/4', 0.250, (20, 28), (0.375, 0.250, 0.188), (0.375, 0.150, 0.156), (0.437, 0.132, 0.156), 0.507, 0.156,
       0.125, (0.4375, 0.21875), (0.4375, 0.1875), (0.281, 0.625, 0.065), (0.355, 0.300, 0.332), 0.266),
    _i('5/16', 0.3125, (18, 24), (0.469, 0.312, 0.250), (0.469, 0.188, 0.188), (0.547, 0.164, 0.188), 0.635, 0.188,
       0.156, (0.5, 0.265625), (0.5625, 0.21875), (0.344, 0.688, 0.065), (0.420, 0.375, 0.397), 0.328),
]}, ('1/8', '3/16', '1/4', '5/16', '3/8', '7/16', '1/2', '5/8', '3/4', '7/8', '1', '1-1/4', '1-1/2', '1-3/4', '2',
     '2-1/4', '2-1/2', '3'), INCH, 82.0)

SYSTEMS = {'metric': METRIC, 'imperial': IMPERIAL}


def _number(value):
    """A number from 10, 0.5, "10", "1/2", or "1-1/4"."""
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().rstrip('"')
    whole, frac = text.split('-', 1) if '/' in text and '-' in text else ('0', text)
    try:
        return float(Fraction(whole)) + float(Fraction(frac))
    except (ValueError, ZeroDivisionError):
        raise FastenerError(f'{value!r} is not a length') from None


def _size_key(size, system):
    if isinstance(size, (int, float)):
        return f'M{float(size):g}' if system.name == 'metric' else str(size)
    text = str(size).strip()
    return text.upper() if system.name == 'metric' else text


def _choice(value, choices, what):
    v = str(value).strip().lower().replace(' ', '_').replace('-', '_')
    v = {'course': 'coarse', 'slotted': 'flathead', 'flat_head': 'flathead', 'self_tap': 'self_tapping'}.get(v, v)
    if v not in choices:
        raise FastenerError(f'{what} must be one of {", ".join(choices)}, not {value!r}')
    return v


def _system(system):
    return SYSTEMS[_choice(system, tuple(SYSTEMS), 'system')]


def pilot(size, tip='flat', thread='coarse'):
    """The diameter of the hole in printed plastic that a screw of this Size cuts its own thread into, in mm."""
    if tip == 'self_tapping':
        return round(0.8 * size.d, 2)
    return round(size.d - 0.8 * size.pitch(thread), 2)


def _revolve(points):
    return polygon(points).revolve(fn=FN)


def _hexagon(across_flats, h, z0=0.0):
    r = across_flats / math.sqrt(3)
    pts = [(r * math.cos(math.radians(30 + 60 * k)), r * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    return polygon(pts).extrude(h).move(z=z0)


def _square(width, h, z0=0.0):
    w = width / 2
    return polygon([(-w, -w), (w, -w), (w, w), (-w, w)]).extrude(h).move(z=z0)


def _bar(length, width, h, z0=0.0, turn=0.0):
    a, b = length / 2, width / 2
    return polygon([(-a, -b), (a, -b), (a, b), (-a, b)]).extrude(h).move(z=z0).rotate(z=turn)


def _star(points_across, h, z0=0.0):
    """A six-lobe star, the shape of a Torx bit."""
    ro, ri = points_across / 2, 0.36 * points_across
    pts = [((ro, ri)[k % 2] * math.cos(math.pi * k / 6), (ro, ri)[k % 2] * math.sin(math.pi * k / 6))
           for k in range(12)]
    return polygon(pts).extrude(h).move(z=z0)


def _shank(d, length, p, tip, thread_length=None):
    """The shank, with the thread of pitch p as rings (a helix is too slow for pictures) and a flat or a pointed
    tip. The thread starts `thread_length` above the tip; None is a full thread."""
    r, root = d / 2, d / 2 - 0.55 * p
    point = min(length / 3, 0.9 * d) if tip == 'self_tapping' else min(0.15 * d, length / 4)
    plain = 0.0 if thread_length is None else max(0.0, length - thread_length)
    pts = [(0, 0), (r, 0)]
    z = -max(plain, 0.5 * p)
    if plain:
        pts.append((r, z))
    while z - p > -(length - point):
        pts += [(root, z - 0.5 * p), (r, z - p)]
        z -= p
    end = 0.15 * r if tip == 'self_tapping' else r - point
    return _revolve(pts + [(r, -(length - point)), (end, -length), (0, -length)])


def _bit(bit, dk, s, depth, z_top):
    """The recess of the bit, from z_top down. s is the hex key, dk the diameter of the head."""
    z0, h = z_top - depth, depth + 1
    if bit == 'hex':
        return _hexagon(s, h, z0)
    if bit == 'phillips':
        arm = 0.55 * dk
        return _bar(arm, 0.17 * arm, h, z0) + _bar(arm, 0.17 * arm, h, z0, 90)
    if bit == 'flathead':
        return _bar(dk + 2, max(0.16 * dk, 0.4), h, z0)
    star = _star(1.5 * s, h, z0)
    if bit == 'security_torx':
        star -= cylinder(h=h + 1, d=0.4 * s, fn=FN).move(z=z0 - 0.5)
    return star


# The solids. Each one has its seat at the origin and its axis along +z, as the reagent kinds of hardware.py.
# A screw has its head above the seat. A countersunk head and a grub screw are below the seat: the seat is the top.

def screw(size, length, head='socket', bit='hex', tip='flat', thread='coarse', thread_length='full',
          system='metric'):
    """A screw. `length` is the standard length in its name: under the head, or the full length of a countersunk
    or grub screw. A metric length is in mm, an imperial length in inches."""
    spec = _spec(size, length, head, bit, tip, thread, thread_length, system)
    return _screw_solid(*spec)


def _spec(size, length, head, bit, tip, thread, thread_length, system):
    sys_ = _system(system)
    sz = sys_.size(size)
    length_mm, length_label = sys_.length(length)
    head, bit = _choice(head, HEADS, 'head'), _choice(bit, BITS, 'bit')
    tip, thread = _choice(tip, TIPS, 'tip'), _choice(thread, THREADS, 'thread')
    if str(thread_length).strip().lower() == 'full':
        thread_mm = thread_label_ = None
    else:
        thread_mm, thread_label_ = sys_.length(thread_length)
        if thread_mm >= length_mm:
            raise FastenerError(f'the thread length {thread_length!r} must be less than the screw length {length!r},'
                                ' or "full"')
    return sz, length_mm, head, bit, tip, thread, thread_mm, sys_.countersink, length_label, thread_label_, sys_.name


def _screw_solid(sz, length, head, bit, tip, thread, thread_length, countersink, *_):
    d, p = sz.d, sz.pitch(thread)
    dk, k, s = sz.head(head)
    if head == 'grub':
        return _shank(d, length, p, tip, thread_length) - _bit(bit, dk, s, min(0.5 * length, 1.2 * d), 0)
    if head == 'countersunk':
        k = (dk - d) / 2 / math.tan(math.radians(countersink / 2))
        body = _revolve([(0, -k), (d / 2, -k), (dk / 2, 0), (0, 0)])
        shank = _shank(d, length - k, p, tip, None if thread_length is None else min(thread_length, length - k))
        return body - _bit(bit, dk, s, 0.6 * k, 0) + shank.move(z=-k)
    if head == 'button':
        top = 0.55 * dk / 2
        pts = [(0, 0), (dk / 2, 0), (dk / 2, 0.15 * k)]
        pts += [(top + (dk / 2 - top) * math.cos(math.pi / 16 * i), 0.15 * k + 0.85 * k * math.sin(math.pi / 16 * i))
                for i in range(1, 9)]
        body, depth = _revolve(pts + [(0, k)]), 0.55 * k
    else:
        c = 0.08 * dk
        body, depth = _revolve([(0, 0), (dk / 2, 0), (dk / 2, k - c), (dk / 2 - c, k), (0, k)]), 0.6 * k
    return body - _bit(bit, dk, s, depth, k) + _shank(d, length, p, tip, thread_length)


def hex_nut(size, system='metric'):
    sz = _system(system).size(size)
    s, m = sz.hex_nut
    return (_hexagon(s, m) - cylinder(h=m + 2, d=sz.d, fn=FN).move(z=-1)).move(z=-m)


def square_nut(size, system='metric'):
    sz = _system(system).size(size)
    s, m = sz.square_nut
    return (_square(s, m) - cylinder(h=m + 2, d=sz.d, fn=FN).move(z=-1)).move(z=-m)


def washer(size, system='metric'):
    inner, outer, t = _system(system).size(size).washer
    return _revolve([(inner / 2, -t), (outer / 2, -t), (outer / 2, 0), (inner / 2, 0)])


def heat_set_insert(size, system='metric', teeth=24):
    sz = _system(system).size(size)
    od, length, _ = sz.insert
    depth = min(0.25, 0.05 * od)
    pts = [((od / 2 - (depth if i % 2 else 0.0)) * math.cos(math.pi * i / teeth),
            (od / 2 - (depth if i % 2 else 0.0)) * math.sin(math.pi * i / teeth)) for i in range(2 * teeth)]
    body = cylinder(h=length, d=od - 2 * depth, fn=FN).move(z=-length)
    for z0 in (-0.45 * length, -0.9 * length):
        body += polygon(pts).extrude(0.35 * length).move(z=z0)
    return body - cylinder(h=length + 2, d=sz.d, fn=FN).move(z=-length - 1)


def thread_label(sz, thread='coarse'):
    """M3, M3x0.35, #6-32, #6-40, or 1/4-20."""
    if sz.tpi:
        return f'{sz.name}-{sz.tpi[0 if thread == "coarse" else 1]}'
    return sz.name if thread == 'coarse' else f'{sz.name}x{sz.fine:g}'


def screw_name(sz, length_label, head='socket', bit='hex', tip='flat', thread='coarse', thread_length_label=None):
    """The reagent name: "M3x10 socket head screw", or '#6-32 x 1/2" button head screw, Torx'."""
    unit = '"' if sz.tpi else ' mm'
    extras = ([BIT_NAMES[bit]] if bit != 'hex' else []) + (['self-tapping'] if tip == 'self_tapping' else [])
    extras += [f'{thread_length_label}{unit} thread'] if thread_length_label else []
    label = thread_label(sz, thread)
    name = f'{label} x {length_label}" {HEAD_NAMES[head]}' if sz.tpi else f'{label}x{length_label} {HEAD_NAMES[head]}'
    return ', '.join([name] + extras)


def nut_name(sz, shape='hex', thread='coarse'):
    return f'{thread_label(sz, thread)} {shape} nut'


def washer_name(sz):
    return f'{sz.name} washer'


def insert_name(sz, thread='coarse'):
    return f'{thread_label(sz, thread)} heat-set insert'


# The ends: what holds the screw at its tip. All distances are in mm.

@dataclass(frozen=True)
class Threaded:
    """The screw cuts its own thread into a pilot hole in the plastic. `grip` is the length of the clearance hole
    below the seat: the thickness of the piece that the screw holds down."""
    grip: float = 0.0


@dataclass(frozen=True)
class Through:
    """The screw goes through the part into an item outside the model, for example a T-nut in an aluminum rail or a
    threaded hole in a metal part. `grip` is the thickness of the part below the seat. The cut is a clearance hole,
    and the fastener has no end reagent: add the nut or the other item to the ritual yourself."""
    grip: float = 0.0


@dataclass(frozen=True)
class RailNut:
    """A T-nut in the slot of an aluminum rail holds the screw (see `extrusions`). `style` is "slide_in",
    "drop_in", or "rock_in". `grip` is the thickness of the part below the seat: the outer face of the rail is at
    `recess + grip`. The cut is a clearance hole, and the nut is a reagent of the fastener. For a horizontal screw,
    the long side of the nut is horizontal, at 90 degrees to the screw: along a horizontal rail. For a rail in a
    different direction, give `spin=90` to `install()`."""
    style: str = 'slide_in'
    grip: float = 0.0
    series: str = '2020'


@dataclass(frozen=True)
class HeatSetInsert:
    """A heat-set insert holds the screw. A front insert goes in from the side of the head, with its top at `grip`
    below the seat. A back insert goes in from the opposite face, its end at `recess` below that face. A back insert
    can not pull out when you tighten the screw."""
    mount: str = 'front'
    grip: float = 0.0
    recess: float = 0.0

    def __post_init__(self):
        if self.mount not in ('front', 'back'):
            raise FastenerError(f'mount must be "front" or "back", not {self.mount!r}')


@dataclass(frozen=True)
class HexNut:
    """A hex nut in a pocket that opens to the opposite face. `recess` is the depth of the nut below that face.
    `entrapped=True` closes the pocket: the print stops before the layer that covers it, and you put in the nut."""
    recess: float = 0.0
    entrapped: bool = False


@dataclass(frozen=True)
class SquareNut:
    """A square nut in a pocket that opens to the opposite face. `recess` is the depth of the nut below that face.
    `entrapped=True` closes the pocket: the print stops before the layer that covers it, and you put in the nut."""
    recess: float = 0.0
    entrapped: bool = False


@dataclass(frozen=True)
class Trap:
    """A closed pocket for an entrapped item, in model coordinates. `skin` is the material around the pocket."""
    label: str
    pocket: object
    skin: object


@dataclass(frozen=True)
class Part:
    """One reagent of a fastener, ready for `Ritual.reagent()`."""
    name: str
    solid: object
    at: tuple
    axis: tuple
    direction: tuple
    tincture: str
    role: str
    spin: float = 0.0
    phantom: bool = False
    entrapped: bool = False     # the item goes into its pocket during the print, at a pause

    def placed(self):
        """The solid in its location in the model, as Ritual.resolve() places it."""
        solid = self.solid.rotate(z=self.spin) if self.spin else self.solid
        return solid.orient(self.axis, origin=self.at)


@dataclass(frozen=True)
class Fastener:
    """A screw, its washer, and its end, at one location. Make it with `install()`.

    Distances along the screw are in mm from the face, in the drive direction: the seat is at `recess`, the tip at
    `tip`.
    """
    size: Size
    system: str
    at: tuple
    direction: tuple
    length: float                   # mm
    length_label: str
    end: object
    recess: float = 0.0
    head: str = 'socket'
    bit: str = 'hex'
    tip_shape: str = 'flat'
    thread: str = 'coarse'
    thread_length: float | None = None   # mm; None is a full thread
    thread_length_label: str | None = None
    washer: bool = False
    spin: float = 0.0

    @property
    def screw(self):
        return screw_name(self.size, self.length_label, self.head, self.bit, self.tip_shape, self.thread,
                          self.thread_length_label)

    @property
    def head_seat(self):
        """The distance from the face to the seat of the screw: under the head, or the top of the screw."""
        return self.recess - (self.size.washer[2] if self.washer else 0.0)

    @property
    def tip(self):
        return self.head_seat + self.length

    def point(self, s):
        """The point at distance `s` from the face, along the drive direction."""
        return tuple(np.asarray(self.at, float) + s * np.asarray(self.direction, float))

    def cut(self):
        """The solid to subtract from each talisman that the fastener goes through."""
        sz, recess, tip, end = self.size, self.recess, self.tip, self.end
        clear = sz.clearance
        tool = Solid()
        if self.head == 'countersunk':
            dk = sz.countersunk[0] + HEAD_GAP
            h = (dk - clear) / 2 / math.tan(math.radians(SYSTEMS[self.system].countersink / 2))
            tool += conic(h=h + 0.001, d1=clear, d2=dk, fn=FN).move(z=-recess - h)
            tool += cylinder(h=recess + AIR, d=dk, fn=FN).move(z=-recess)
        elif recess > 0 and self.head != 'grub':
            dk = max(sz.head(self.head)[0], sz.washer[1] if self.washer else 0.0)
            tool += cylinder(h=recess + AIR, d=dk + HEAD_GAP, fn=FN).move(z=-recess)
        if isinstance(end, (Through, RailNut)):
            tool += _bore(clear, -AIR, tip + TIP_GAP)
        elif isinstance(end, Threaded):
            start = recess + end.grip
            tool += _bore(clear, -AIR, start + 0.001)
            tool += _bore(pilot(sz, self.tip_shape, self.thread), start, tip + TIP_GAP)
        elif isinstance(end, HeatSetInsert) and end.mount == 'front':
            _, length, hole = sz.insert
            start = recess + end.grip
            tool += _bore(clear, -AIR, start + 0.001) + _bore(hole, start, start + length + 0.5)
            if tip + TIP_GAP > start + length + 0.5:
                tool += _bore(clear, start + length, tip + TIP_GAP)
        elif isinstance(end, HeatSetInsert):
            _, length, hole = sz.insert
            tool += _bore(clear, -AIR, tip - length + 0.001) + _bore(hole, tip - length - 0.5, tip + end.recess + AIR)
        elif end.entrapped:
            tool += _bore(clear, -AIR, tip + TIP_GAP) + self._trap_local()
        else:
            s, m = sz.hex_nut if isinstance(end, HexNut) else sz.square_nut
            pocket = _hexagon if isinstance(end, HexNut) else _square
            top = tip - m - NUT_GAP
            tool += _bore(clear, -AIR, top + 0.001)
            tool += pocket(s + 2 * NUT_GAP, tip + end.recess + AIR - top, -(tip + end.recess + AIR)).rotate(z=self.spin)
        return tool.orient(_out(self.direction), origin=self.at, x_axis=_x_axis(self.direction))

    def _trap_local(self, grow=0.0):
        sz, end = self.size, self.end
        shape = 'hex' if isinstance(end, HexNut) else 'square'
        s, m = sz.hex_nut if shape == 'hex' else sz.square_nut
        g = ENTRAP_GAP
        return _trap(shape, s + g + 2 * grow, self.tip - m - g / 2 - grow, self.tip + g / 2 + grow,
                     self.direction, self.spin)

    def traps(self):
        """The closed pockets of the fastener, for the pauses of the print."""
        if not getattr(self.end, 'entrapped', False):
            return []
        place = dict(direction=_out(self.direction), origin=self.at, x_axis=_x_axis(self.direction))
        pocket = self._trap_local().orient(**place)
        skin = self._trap_local(SKIN).orient(**place) - pocket
        shape = 'hex' if isinstance(self.end, HexNut) else 'square'
        return [Trap(nut_name(self.size, shape, self.thread), pocket, skin)]

    def parts(self):
        """The reagents of the fastener: the screw, the washer, and the nut or the insert."""
        sz, out, into = self.size, tuple(_out(self.direction)), self.direction
        solid = _screw_solid(sz, self.length, self.head, self.bit, self.tip_shape, self.thread, self.thread_length,
                             SYSTEMS[self.system].countersink)
        parts = [Part(self.screw, solid, self.point(self.head_seat), out, out, STEEL, 'screw')]
        if self.washer:
            parts.append(Part(washer_name(sz), washer(sz.name, self.system), self.point(self.recess - sz.washer[2]),
                              out, out, STEEL, 'washer'))
        end = self.end
        if isinstance(end, HeatSetInsert):
            start = self.recess + end.grip if end.mount == 'front' else self.tip - sz.insert[1]
            parts.append(Part(insert_name(sz, self.thread), heat_set_insert(sz.name, self.system), self.point(start),
                              out, out if end.mount == 'front' else into, BRASS, 'end'))
        elif isinstance(end, RailNut):
            from . import extrusions
            parts.append(Part(extrusions.nut_name(end.style, sz.name, end.series),
                              extrusions.t_nut(end.style, sz.name, end.series), self.point(self.recess + end.grip),
                              out, into, STEEL, 'end', self.spin))
        elif isinstance(end, (HexNut, SquareNut)):
            shape, build = ('hex', hex_nut) if isinstance(end, HexNut) else ('square', square_nut)
            m = (sz.hex_nut if shape == 'hex' else sz.square_nut)[1]
            parts.append(Part(nut_name(sz, shape, self.thread), build(sz.name, self.system), self.point(self.tip - m),
                              out, into, STEEL, 'end', self.spin, entrapped=end.entrapped))
        return parts

    def check(self):
        sz, end, name = self.size, self.end, self.screw
        if not isinstance(end, (Threaded, Through, RailNut, HeatSetInsert, HexNut, SquareNut)):
            raise FastenerError(f'{name}: end must be Threaded, Through, RailNut, HeatSetInsert, HexNut, or '
                                f'SquareNut, not {end!r}')
        if self.recess < 0 or getattr(end, 'recess', 0.0) < 0:
            raise FastenerError(f'{name}: a recess can not be less than 0')
        if getattr(end, 'grip', 0.0) < 0:
            raise FastenerError(f'{name}: the grip can not be less than 0')
        if self.head in SEAT_ON_TOP and self.washer:
            raise FastenerError(f'{name}: a {HEAD_NAMES[self.head]} has no washer')
        if self.head == 'countersunk' and self.length <= sz.countersunk[1]:
            raise FastenerError(f'{name}: the length must be more than the head height')
        if self.tip_shape == 'self_tapping' and not isinstance(end, Threaded):
            raise FastenerError(f'{name}: a self-tapping screw cuts its thread in plastic; use end=Threaded()')
        if isinstance(end, Through) and self.tip <= self.recess + end.grip:
            raise FastenerError(f'{name}: the screw does not go through the grip; make it longer than '
                                f'{self.recess + end.grip - self.head_seat:g} mm')
        if isinstance(end, RailNut):
            from . import extrusions
            s = extrusions.series(end.series)
            extrusions.t_nut(end.style, sz.name, end.series)      # checks the style and the size
            if self.tip < self.recess + end.grip + s.lip + 1.0:
                raise FastenerError(f'{name}: the screw does not reach the nut; make it '
                                    f'{self.recess + end.grip + s.lip + 1.0 - self.tip:.1f} mm longer')
            if self.tip > self.recess + end.grip + s.depth:
                raise FastenerError(f'{name}: the screw goes past the bottom of the slot; make it '
                                    f'{self.tip - self.recess - end.grip - s.depth:.1f} mm shorter')
        if isinstance(end, Threaded) and self.tip <= self.recess + end.grip + sz.d:
            raise FastenerError(f'{name}: the screw ends {self.tip - self.recess - end.grip:.2f} mm past the grip; '
                                f'make it longer than {sz.d:g} mm past the grip, so that it holds')
        if isinstance(end, HeatSetInsert):
            length = sz.insert[1]
            if end.mount == 'front' and self.tip < self.recess + end.grip + 0.6 * length:
                raise FastenerError(f'{name}: the screw does not go far enough into the insert; make it '
                                    f'{self.recess + end.grip + 0.6 * length - self.tip:.1f} mm longer')
            if end.mount == 'back' and self.tip - length < self.recess:
                raise FastenerError(f'{name}: the screw is shorter than the insert; use a longer screw')
        if isinstance(end, (HexNut, SquareNut)):
            m = (sz.hex_nut if isinstance(end, HexNut) else sz.square_nut)[1]
            if self.tip - m < self.recess:
                raise FastenerError(f'{name}: the screw is shorter than the nut; use a longer screw')
            if end.entrapped and end.recess:
                raise FastenerError(f'{name}: an entrapped nut has no recess; its pocket is closed')
            if end.entrapped:
                _trap_up(self.direction, name)
        return self


def install(size, at, direction, length, end=Threaded(), recess=0.0, head='socket', bit='hex', tip='flat',
            thread='coarse', thread_length='full', washer=False, spin=0.0, system='metric'):
    """Install a screw at the point `at` on the face of a part.

    `size` is a size of the system: "M3" (or 3) in metric, "#6" or "1/4" in imperial. `length` and `thread_length`
    are standard lengths of the system: mm in metric, inches in imperial ("1/2" or 0.5). `direction` is the
    direction in which the screw moves when you drive it in. `recess` is the depth of the seat below the face, in
    mm: 0 puts the head on the face. `end` holds the screw at its tip: `Threaded`, `HeatSetInsert`, `HexNut`, or
    `SquareNut`. `washer=True` puts a washer under the head. `spin` turns the nut pocket about the axis, in degrees.
    """
    sz, length_mm, head, bit, tip, thread, thread_mm, _, length_label, thread_label_, system = \
        _spec(size, length, head, bit, tip, thread, thread_length, system)
    direction = np.asarray(direction, float)
    n = np.linalg.norm(direction)
    if n < 1e-12:
        raise FastenerError('the direction can not be (0, 0, 0)')
    return Fastener(sz, system, tuple(float(v) for v in at), tuple(direction / n), length_mm, length_label, end,
                    float(recess), head, bit, tip, thread, thread_mm, thread_label_, bool(washer), float(spin)).check()


# Magnets. A disc magnet is (diameter, height), with its poles on its two flat ends.

MAGNETS = {
    'metric': {f'{d}x{h}': (float(d), float(h)) for d, h in [
        (2, 1), (3, 1), (3, 2), (4, 2), (5, 1), (5, 2), (5, 3), (6, 1), (6, 2), (6, 3), (8, 2), (8, 3), (8, 4),
        (10, 1), (10, 2), (10, 3), (10, 5), (12, 2), (12, 3), (12, 5), (15, 3), (15, 5), (20, 2), (20, 3), (20, 5)]},
    'imperial': {name: (round(_number(name.split('x')[0]) * INCH, 3), round(_number(name.split('x')[1]) * INCH, 3))
                 for name in ('1/8x1/16', '1/8x1/8', '3/16x1/16', '3/16x1/8', '1/4x1/16', '1/4x1/8', '1/4x1/4',
                              '3/8x1/16', '3/8x1/8', '1/2x1/16', '1/2x1/8', '1/2x1/4', '3/4x1/8', '1x1/8')},
}
MOUNTS = ('press_fit', 'entrapped')
PRESS_FIT = 0.2      # mm added to the diameter of a press-fit magnet hole (0.2 for PLA, about 0.3 for PETG)
PRESS_DEPTH = 0.05   # mm added to the depth of a press-fit magnet hole
RIB_CRUSH = 0.1      # mm: the crush ribs reach to the magnet diameter less this value, so that they grip it
RIBS = 8             # the number of crush ribs around a press-fit magnet hole
LEAD_IN = 0.4        # mm: the 45 degree chamfer at the mouth of a press-fit magnet hole
POSITIVE = '#c8352b'  # the colour of the positive half of a magnet
NEGATIVE = '#2f5fc4'  # the colour of the negative half of a magnet
REACH = 1.0          # magnets on one axis that are less than REACH x the diameter apart act on each other


def magnet_halves(d, h, positive_down=True):
    """The two halves of a disc magnet, below the seat: (positive half, negative half). Each end has a mark:
    a plus on the positive end, a minus on the negative end."""
    depth, arm, bar = min(0.15, h / 6), 0.5 * d, max(0.12 * d, 0.3)
    low = cylinder(h=h / 2, d=d, fn=FN).move(z=-h)
    high = cylinder(h=h / 2, d=d, fn=FN).move(z=-h / 2)

    def mark(plus, z_end, sign):
        z0 = z_end - depth if sign > 0 else z_end - 1
        cut = _bar(arm, bar, depth + 1, z0)
        return cut + _bar(arm, bar, depth + 1, z0, 90) if plus else cut
    low -= mark(positive_down, -h, -1)
    high -= mark(not positive_down, 0.0, 1)
    return (low, high) if positive_down else (high, low)


@dataclass(frozen=True)
class Magnet:
    """A disc magnet at one location. Make it with `install_magnet()`.

    `direction` is the direction in which the magnet goes into the part. The positive pole points along
    `direction`, unless `flip` is True. Distances are in mm from the face.
    """
    name: str
    d: float
    h: float
    at: tuple
    direction: tuple
    mount: str = 'press_fit'
    recess: float = 0.0
    flip: bool = False
    repel: bool = False

    @property
    def top(self):
        """The distance from the face to the end of the magnet that is near the face."""
        return self.recess + (ENTRAP_GAP / 2 if self.mount == 'entrapped' else 0.0)

    @property
    def polarity(self):
        """The unit vector from the negative pole to the positive pole."""
        v = np.asarray(self.direction, float)
        return tuple(-v if self.flip else v)

    @property
    def center(self):
        return tuple(np.asarray(self.at, float) + (self.top + self.h / 2) * np.asarray(self.direction, float))

    def cut(self):
        if self.mount == 'press_fit':
            tool = _press_fit_hole(self.d, self.recess + self.h + PRESS_DEPTH, self.direction)
        else:
            tool = self._trap_local()
        return tool.orient(_out(self.direction), origin=self.at, x_axis=_x_axis(self.direction))

    def _trap_local(self, grow=0.0):
        g = ENTRAP_GAP
        return _trap('circle', self.d + g + 2 * grow, self.recess - grow, self.recess + self.h + g + grow,
                     self.direction)

    def traps(self):
        if self.mount != 'entrapped':
            return []
        place = dict(direction=_out(self.direction), origin=self.at, x_axis=_x_axis(self.direction))
        pocket = self._trap_local().orient(**place)
        return [Trap(self.name, pocket, self._trap_local(SKIN).orient(**place) - pocket)]

    def parts(self):
        """The reagents: the positive half (in the reagent list) and the negative half (a phantom)."""
        out = tuple(_out(self.direction))
        pos, neg = magnet_halves(self.d, self.h, positive_down=not self.flip)
        seat = tuple(np.asarray(self.at, float) + self.top * np.asarray(self.direction, float))
        trapped = self.mount == 'entrapped'
        return [Part(self.name, pos, seat, out, out, POSITIVE, 'magnet', entrapped=trapped),
                Part(self.name, neg, seat, out, out, NEGATIVE, 'magnet', phantom=True, entrapped=trapped)]


def install_magnet(size, at, direction, mount='press_fit', recess=0.0, flip=False, repel=False, system='metric'):
    """Install a disc magnet at the point `at` on the face of a part.

    `size` is "6x3" (diameter x height, mm) in metric or "1/4x1/8" (inch) in imperial. `direction` is the
    direction in which the magnet goes into the part; the positive pole points along it, and `flip=True` turns the
    magnet. `mount` is "press_fit" (a hole that opens at the face) or "entrapped" (a closed pocket: the print stops
    before the layer that covers it). `recess` is the depth of the magnet below the face, in mm; an entrapped
    magnet needs a recess, which is the cover over it. `repel=True` silences the warning for magnets that push
    each other away.
    """
    sys_ = _system(system)
    sizes = MAGNETS[sys_.name]
    key = str(size).replace(' ', '').replace('"', '').replace('mm', '')
    if key not in sizes:
        raise FastenerError(f'"{size}" is not a {sys_.name} magnet size. Use one of {", ".join(sizes)}')
    d, h = sizes[key]
    mount = _choice(mount, MOUNTS, 'mount')
    direction = np.asarray(direction, float)
    n = np.linalg.norm(direction)
    if n < 1e-12:
        raise FastenerError('the direction can not be (0, 0, 0)')
    name = f'{key} mm magnet' if sys_.name == 'metric' else '{} x {} magnet'.format(*(f'{s}"' for s in key.split('x')))
    if recess < 0:
        raise FastenerError(f'{name}: the recess can not be less than 0')
    if mount == 'entrapped':
        if recess <= 0:
            raise FastenerError(f'{name}: an entrapped magnet needs a recess more than 0: the cover over the pocket')
        _trap_up(direction / n, name)
    return Magnet(name, d, h, tuple(float(v) for v in at), tuple(direction / n), mount, float(recess), bool(flip),
                  bool(repel))


def magnet_warnings(items):
    """A warning for each pair of magnets on one axis whose like poles face each other, so that they push apart.
    A pair with repel=True on one of the magnets gets no warning."""
    magnets = [m for m in items if isinstance(m, Magnet)]
    out = []
    for i, a in enumerate(magnets):
        for b in magnets[i + 1:]:
            pa, pb = np.asarray(a.polarity), np.asarray(b.polarity)
            if abs(pa @ pb) < 0.99:
                continue
            gap = np.asarray(b.center) - np.asarray(a.center)
            along = gap @ pa
            if np.linalg.norm(gap - along * pa) > max(a.d, b.d) / 2:
                continue
            if abs(along) - (a.h + b.h) / 2 > REACH * max(a.d, b.d) or pa @ pb > 0 or a.repel or b.repel:
                continue
            pole = '+' if along * (pa @ pa) > 0 else '-'
            where = ', '.join(f'{v:g}' for v in np.round(a.center, 2))
            out.append(f'two magnets ({a.name} and {b.name}, near ({where})) face {pole} to {pole}, so they push '
                       'each other away. Give flip=True to one of them, or repel=True if this is on purpose')
    return out


def pause_plan(talismans, items):
    """For each entrapped item, find the talisman around its pocket and the height of the top of the pocket above
    the bottom of that talisman. Return ({talisman: [(height, label, item), ...]}, [labels with no talisman])."""
    plan, lost = {}, []
    for item in items:
        for trap in item.traps():
            whole = trap.skin.volume()
            for name, solid in talismans.items():
                if (trap.skin & solid).volume() > 0.5 * whole:
                    height = trap.pocket.bounding_box()[5] - solid.bounding_box()[2]
                    plan.setdefault(name, []).append((round(height, 4), trap.label, item))
                    break
            else:
                lost.append(trap.label)
    return plan, lost


def _bore(d, s0, s1):
    """A hole from distance s0 to distance s1 below the face, in the local frame (the face at z = 0, +z out)."""
    return cylinder(h=s1 - s0, d=d, fn=FN).move(z=-s1)


def _out(direction):
    return -np.asarray(direction, float)


def _x_axis(direction):
    """The roll that Ritual.reagent() gives a reagent, so that the cut and the reagent agree."""
    return (1, 0, 0) if abs(_out(direction)[2]) > 0.9 else (0, 0, 1)


def _press_fit_hole(d, depth, direction):
    """A press-fit magnet hole with crush ribs, in the local frame: the hole is PRESS_FIT larger than the magnet,
    and RIBS round ribs reach in to grip it. A chamfer at the mouth guides the magnet in. If the hole is on its
    side in the model, its top comes to a point, so that the print needs no support."""
    r = (d + PRESS_FIT) / 2
    rib = 0.12 * d
    reach = (d - RIB_CRUSH) / 2 + rib
    section = circle(r=r, fn=FN * 2)
    for k in range(RIBS):
        a = 2 * math.pi * (k + 0.5) / RIBS
        section -= circle(r=rib, fn=24).move(reach * math.cos(a), reach * math.sin(a))
    out = _out(direction)
    z = out / np.linalg.norm(out)
    x = np.array(_x_axis(direction), float)
    x = x - (x @ z) * z
    x /= np.linalg.norm(x)
    up = np.array([x[2], np.cross(z, x)[2]])
    if abs(z[2]) < 1e-6 and np.linalg.norm(up) > 0.5:      # on its side: a pointed top
        u = up / np.linalg.norm(up)
        w = np.array([-u[1], u[0]])
        s = r / math.sqrt(2)
        section += polygon([tuple(s * w + s * u), tuple(r * math.sqrt(2) * u), tuple(-s * w + s * u),
                            tuple(-s * w - s * u), tuple(s * w - s * u)])
    hole = section.extrude(depth + AIR).move(z=-depth)
    return hole + conic(h=LEAD_IN + AIR, r1=r, r2=r + LEAD_IN + AIR, fn=FN).move(z=-LEAD_IN)


def _trap_up(direction, name):
    """World up (+z) in the local frame of a reagent, as (x, y, z). An entrapped item must be vertical or horizontal
    in the model, because the model orientation is the print orientation."""
    out = _out(direction)
    z = out / np.linalg.norm(out)
    x = np.array(_x_axis(direction), float)
    x = x - (x @ z) * z
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    up = np.array([x[2], y[2], z[2]])
    if 1e-6 < abs(up[2]) < 1 - 1e-6:
        raise FastenerError(f'{name}: an entrapped item must be vertical or horizontal in the model, because the '
                            'model is printed in its own orientation')
    return up


def _hull(points):
    """The convex hull of 2D points, counterclockwise."""
    pts = sorted(set((round(float(x), 9), round(float(y), 9)) for x, y in points))

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) -
                                     (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out
    lower, upper = half(pts), half(reversed(pts))
    return lower[:-1] + upper[:-1]


def _trap(shape, width, s0, s1, direction, spin=0.0):
    """A closed pocket from distance s0 to distance s1 along the direction, in the local frame. If the item lies on
    its side, the pocket continues straight up to one flat roof, so that the item can drop in from above."""
    up = _trap_up(direction, 'the pocket')
    if shape == 'circle':
        section = circle(d=width, fn=FN)
        corners = None
    else:
        r = width / math.sqrt(3) if shape == 'hex' else width / math.sqrt(2)
        start = 30 if shape == 'hex' else 45
        n = 6 if shape == 'hex' else 4
        corners = [(r * math.cos(math.radians(start + spin + 360 * k / n)),
                    r * math.sin(math.radians(start + spin + 360 * k / n))) for k in range(n)]
        section = polygon(corners)
    if abs(up[2]) < 0.5:                       # on its side: add the part above the item, up to a flat roof
        u = up[:2] / np.linalg.norm(up[:2])
        w = np.array([-u[1], u[0]])
        if corners is None:
            r = width / 2
            section = section + polygon([tuple(-r * w), tuple(r * w), tuple(r * w + r * u), tuple(-r * w + r * u)])
        else:
            top = max(np.dot(c, u) for c in corners)
            lifted = [tuple(np.array(c) + (top - np.dot(c, u)) * u) for c in corners]
            section = polygon(_hull(corners + lifted))
    return section.extrude(s1 - s0).move(z=-s1)


# The reagent kinds of the rubric. `size` is "M3" or 3 (metric), or "#6" or "1/4" (imperial).

@kind('machine_screw', STEEL)
def _screw_kind(size, length, head='socket', bit='hex', tip='flat', thread='coarse', thread_length='full',
                system='metric'):
    return screw(size, length, head, bit, tip, thread, thread_length, system)


@kind('hex_nut', STEEL)
def _hex_nut_kind(size, system='metric'):
    return hex_nut(size, system)


@kind('square_nut', STEEL)
def _square_nut_kind(size, system='metric'):
    return square_nut(size, system)


@kind('flat_washer', STEEL)
def _washer_kind(size, system='metric'):
    return washer(size, system)


@kind('heat_set_insert', BRASS)
def _insert_kind(size, system='metric'):
    return heat_set_insert(size, system)
