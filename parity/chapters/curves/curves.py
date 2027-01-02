from math import cos, pi, sin
from pathlib import Path

from badcad import circle, cube, hull_points, loft, polygons, square, sweep
from badcad.svg import svg2polygons


def leaf():
    loops = svg2polygons((Path(__file__).parent / 'leaf.svg').read_bytes(), fn=24)
    return polygons([[(0.3 * (x - 40), -0.3 * (y - 40)) for x, y in loop] for loop in loops])


def badge():
    body = square(24, 24, center=True).offset(4, join_type='round').extrude(5)
    return body.fillet(1, body.edges(kind='convex')) - leaf().extrude(2).move(z=4)


def handle():
    path = [(30 + 12 * (1 - cos(pi * k / 12)), 0, 5 + 14 * sin(pi * k / 12)) for k in range(13)]
    return sweep(circle(d=6), path)


def foot():
    body = loft([square(12, 10, center=True), circle(d=8, fn=32)], [0, 9]).move(y=30)
    block = cube(12, 10, 4, center=True).move(y=30, z=-2)
    return body + block.chamfer(1, [e for e in block.edges() if e.points()[:, 2].max() < -3.9])


def talismans():
    gem = hull_points([(0, 0, 0), (9, 0, 1), (0, 8, 2), (3, 3, 9), (3, 3, 3), (8, 9, 4)]).rotate(z=90).move(x=40, y=25)
    return {'badge': badge(), 'handle': handle(), 'foot': foot(), 'gem': gem}
