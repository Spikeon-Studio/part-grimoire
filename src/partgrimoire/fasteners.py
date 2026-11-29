"""Screws, nuts, washers, and heat-set inserts, metric and imperial, and the holes that install them.

A system (`METRIC` or `IMPERIAL`) has its sizes and its standard screw lengths. Each `Size` has the dimensions of
its heads, nuts, washers, and inserts, in mm. Edit the tables to change a size for all parts. `install()` gives a
`Fastener`: the cut for the talismans, and the reagents for the ritual.
"""
import math
from dataclasses import dataclass
from fractions import Fraction

import numpy as np
from badcad import Solid, conic, cylinder, polygon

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
    """A hex nut in a pocket that opens to the opposite face. `recess` is the depth of the nut below that face."""
    recess: float = 0.0


@dataclass(frozen=True)
class SquareNut:
    """A square nut in a pocket that opens to the opposite face. `recess` is the depth of the nut below that face."""
    recess: float = 0.0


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
        if isinstance(end, Threaded):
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
        else:
            s, m = sz.hex_nut if isinstance(end, HexNut) else sz.square_nut
            pocket = _hexagon if isinstance(end, HexNut) else _square
            top = tip - m - NUT_GAP
            tool += _bore(clear, -AIR, top + 0.001)
            tool += pocket(s + 2 * NUT_GAP, tip + end.recess + AIR - top, -(tip + end.recess + AIR)).rotate(z=self.spin)
        return tool.orient(_out(self.direction), origin=self.at, x_axis=_x_axis(self.direction))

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
        elif isinstance(end, (HexNut, SquareNut)):
            shape, build = ('hex', hex_nut) if isinstance(end, HexNut) else ('square', square_nut)
            m = (sz.hex_nut if shape == 'hex' else sz.square_nut)[1]
            parts.append(Part(nut_name(sz, shape, self.thread), build(sz.name, self.system), self.point(self.tip - m),
                              out, into, STEEL, 'end', self.spin))
        return parts

    def check(self):
        sz, end, name = self.size, self.end, self.screw
        if not isinstance(end, (Threaded, HeatSetInsert, HexNut, SquareNut)):
            raise FastenerError(f'{name}: end must be Threaded, HeatSetInsert, HexNut, or SquareNut, not {end!r}')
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


def _bore(d, s0, s1):
    """A hole from distance s0 to distance s1 below the face, in the local frame (the face at z = 0, +z out)."""
    return cylinder(h=s1 - s0, d=d, fn=FN).move(z=-s1)


def _out(direction):
    return -np.asarray(direction, float)


def _x_axis(direction):
    """The roll that Ritual.reagent() gives a reagent, so that the cut and the reagent agree."""
    return (1, 0, 0) if abs(_out(direction)[2]) > 0.9 else (0, 0, 1)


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
