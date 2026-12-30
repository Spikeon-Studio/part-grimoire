"""A Multiboard holder for a row of toilet paper rolls on two 3/4 in wooden dowels.

One end bracket, printed two times: one for each end of the dowels. The back of each bracket has a 3-slot Lite
Rail channel. The bracket slides down onto three Lite Fix-Points on a Multiboard tile. The rolls lie on the two
dowels, with their axes along the wall, and they stay CLEAR mm away from the back of the bracket.

The Lite Rail channel comes from the Multiboard remix files. Download them before you cast: see
docs/interfaces.md.
"""
import math

from badcad import circle, cylinder, polygon

from partgrimoire import Ritual, interfaces

INCH = 25.4
ROLL_D = 5 * INCH               # the rolls
ROLL_W = 4.25 * INCH
ROLL_CORE = 1.65 * INCH
DOWEL_D = 0.75 * INCH           # the dowels
HOLE_D = DOWEL_D + 0.5          # a sliding fit for a wooden dowel
CLEAR = 15.0                    # the gap from the back of the bracket to the rolls
SPREAD = 60.0                   # the distance between the dowel centers
SLOTS = 3                       # the slots of the rail
GRID = 25.0                     # the Multiboard grid
PITCH = 22                      # the grid units from one bracket to the other
OVERHANG = 5.0                  # the dowel length out of each bracket

T = 26.0                        # the thickness of the bracket, along the dowels
H = 90.0                        # the height of the back of the bracket
CHAMFER = 1.5                   # the chamfer at each end of a dowel hole, to start the dowel
BOSS = HOLE_D / 2 + 5.0         # the radius of the material around a dowel hole
ROLL_X = ROLL_D / 2 + CLEAR     # the roll axis, from the back of the bracket
DOWEL_Z = H - BOSS
DOWELS = (ROLL_X - SPREAD / 2, ROLL_X + SPREAD / 2)
ROLL_Z = DOWEL_Z + math.sqrt(((ROLL_D + DOWEL_D) / 2) ** 2 - (SPREAD / 2) ** 2)
FOOT = 14.0                     # the width of the bottom of the bracket
BACK = 10.0                     # the width of the back column, which has the rail channel
RIB = 5.0                       # the width of each rib of the frame
BRACE = 22.0                    # the height where the brace meets the back column
CORNER = 4.0                    # the radius of the corners of the windows
EDGE = 2.0                      # the radius of the round corners of the outline
SLOT0 = H - 12.0                # the top slot of the rail
RUN = SLOT0 - (SLOTS - 1) * GRID - GRID / 2 + 1.0   # the channel goes out at the bottom of the bracket
SPAN = PITCH * GRID             # from the center of one bracket to the center of the other
DOWEL_L = SPAN + T + 2 * OVERHANG


def strip(a, b, w):
    """A straight rib of width w from point a to point b, with round ends."""
    (ax, ay), (bx, by) = a, b
    length, angle = math.hypot(bx - ax, by - ay), math.degrees(math.atan2(by - ay, bx - ax))
    bar = polygon([(0, -w / 2), (length, -w / 2), (length, w / 2), (0, w / 2)])
    return (bar + circle(r=w / 2) + circle(r=w / 2).move(length, 0)).rotate(angle).move(ax, ay)


def outline():
    """The outer side shape of the bracket: x out from the wall, y up. The back is at x = 0."""
    front = DOWELS[1]
    body = polygon([(0, 0), (FOOT, 0), (front, DOWEL_Z - BOSS), (front, H), (0, H)])
    return body + circle(r=BOSS).move(front, DOWEL_Z)


def profile():
    """The side shape: a frame of ribs, RIB mm wide, with windows between them. Solid walls are stronger than
    infill, and the windows use less filament."""
    # round the corners of the outline: these edges are vertical on the bed. The faces on the bed and on top stay
    # flat, with sharp edges.
    body = outline().offset(EDGE, 'round').offset(-2 * EDGE, 'round').offset(EDGE, 'round')
    ribs = polygon([(0, 0), (BACK, 0), (BACK, H), (0, H)])               # the back column, with the rail
    for x in DOWELS:
        ribs += circle(r=BOSS).move(x, DOWEL_Z)                          # a ring around each dowel hole
    ribs += strip((BACK, BRACE), (DOWELS[0], DOWEL_Z), RIB)              # a brace from the column to the back dowel
    ribs += strip((DOWELS[0], DOWEL_Z), (DOWELS[0], 0), RIB)             # a post from the back dowel to the strut
    windows = body.offset(-RIB, 'round') - ribs
    windows = windows.offset(-CORNER, 'round').offset(CORNER, 'round')   # round the corners of the windows
    return body - windows


def lead_in():
    """A 45 degree cone, CHAMFER mm deep, that cuts a chamfer at the end of a dowel hole. The cone starts 0.5 mm
    outside the face and goes along +z."""
    wide = HOLE_D + 2 * (CHAMFER + 0.5)
    return circle(d=wide).extrude(CHAMFER + 0.5, scale_top=(HOLE_D / wide, HOLE_D / wide))


def bracket():
    solid = profile().extrude(T).rotate(x=90).move(y=T)          # the side in the xz plane, y from 0 to T
    for x in DOWELS:
        solid -= cylinder(h=T + 2, d=HOLE_D).rotate(x=-90).move(x, -1, DOWEL_Z)
        solid -= lead_in().rotate(x=-90).move(x, -0.5, DOWEL_Z)       # on the side at y = 0
        solid -= lead_in().rotate(x=90).move(x, T + 0.5, DOWEL_Z)     # on the side at y = T
    rail = interfaces.get('multiboard.lite_rail')
    return rail.cut(solid, at=(0, T / 2, SLOT0), face=(-1, 0, 0), up=(0, 0, 1), slots=SLOTS, run=RUN)


def fix_point():
    """A stand-in shape for a Lite Fix-Point, to show where it goes. The seat is the face of the tile."""
    return cylinder(h=4.0, d=6.0) + cylinder(h=2.0, d=15.0).move(z=4.0)


TILE = 6.4                      # the thickness of a Multiboard tile


def octagon(across):
    """A regular octagon, `across` mm across the flats."""
    r = across / 2 / math.cos(math.pi / 8)
    return polygon([(r * math.cos(math.pi / 8 + k * math.pi / 4), r * math.sin(math.pi / 8 + k * math.pi / 4))
                    for k in range(8)])


def wall():
    """A stand-in for the Multiboard wall: a tile with a large hole at each grid point and a small hole between
    four large holes. It shows the wall in the pictures. The front face is at x = 0, so the camera must look from +x."""
    y0, z0 = T / 2 - 2 * GRID, SLOT0 - 4 * GRID
    cols, rows = PITCH + 5, 6
    plate = polygon([(y0 - GRID / 2, z0 - GRID / 2), (y0 + (cols - 0.5) * GRID, z0 - GRID / 2),
                     (y0 + (cols - 0.5) * GRID, z0 + (rows - 0.5) * GRID), (y0 - GRID / 2, z0 + (rows - 0.5) * GRID)])
    big, small = octagon(19.0), octagon(7.0)
    column = big.move(y0, z0)
    for j in range(1, rows):
        column += big.move(y0, z0 + j * GRID)
    between = small.move(y0 + GRID / 2, z0 + GRID / 2)
    for j in range(1, rows - 1):
        between += small.move(y0 + GRID / 2, z0 + (j + 0.5) * GRID)
    holes = column
    for i in range(1, cols):
        holes += column.move(i * GRID, 0)
    for i in range(cols - 1):
        holes += between.move(i * GRID, 0)
    plate -= holes
    return plate.extrude(TILE).rotate(x=90).rotate(z=90).move(x=-TILE)


def roll():
    """A roll of toilet paper, along -z from the seat."""
    return (cylinder(h=ROLL_W, d=ROLL_D) - cylinder(h=ROLL_W + 2, d=ROLL_CORE).move(z=-1)).move(z=-ROLL_W)


def talismans():
    return {'end bracket': bracket()}


def ritual(talismans):
    end = talismans['end bracket']
    r = Ritual()
    r.rite('dowels')
    r.rite('points')
    r.rite('hang', free=True, direction=(0, 0, 1))
    r.rite('rolls')
    for side, y in (('left', 0.0), ('right', SPAN)):
        r.talisman('end bracket', end.move(y=y), rite='dowels', direction=(0, 0, 1), explode=0.0)
        for k in range(SLOTS):
            r.reagent('Lite Fix-Point', at=(0, y + T / 2, SLOT0 - k * GRID), axis=(1, 0, 0), rite='points',
                      solid=fix_point(), tincture='#2f6db3', explode=0.5)
    r.reagent('Multiboard wall', at=(0, 0, 0), rite='points', solid=wall(), tincture='#d9d4c7', explode=0.0,
              phantom=True)
    for x in DOWELS:
        r.reagent('3/4 in wooden dowel', at=(x, -OVERHANG, DOWEL_Z), axis=(0, -1, 0), rite='dowels', explode=0.25)
    width = SPAN - T
    count = int(width // (ROLL_W + 5))
    gap = (width - count * ROLL_W) / (count + 1)
    for k in range(count):
        y0 = T + gap + k * (ROLL_W + gap)
        r.reagent('roll of toilet paper', at=(ROLL_X, y0, ROLL_Z), axis=(0, -1, 0), rite='rolls', solid=roll(),
                  tincture='#f4f1ea', direction=(0, 0, 1), explode=0.4, phantom=True)
    return r
