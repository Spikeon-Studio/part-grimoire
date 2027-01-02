from math import cos, sin

import numpy as np
from badcad import cube, level_set, polygons, square


def letters():
    """The letters O and D of the font `marks.ttf`. The left side is at x = 2, and the top is at y = -2, as in `text()`."""
    curve = [(2 * t * (1 - t) * 12, 7 * (1 - t) ** 2 + 2 * t * (1 - t) * 3.5) for t in (i / 8 for i in range(1, 8))]
    d = [(0, 0), (0, 7), *curve]
    loops = [[(0, 0), (0, 7), (6, 7), (6, 0)], [(1, 1), (5, 1), (5, 6), (1, 6)], [(8 + x, y) for x, y in d]]
    return polygons([[(2 + x, y - 9) for x, y in loop] for loop in loops], fill_rule='nonzero')


def bend(p):
    return np.column_stack([p[:, 0], p[:, 1] + 0.02 * p[:, 0] ** 2, p[:, 2]])


def wave(x, y, z):
    return sin(x) * cos(y) + sin(y) * cos(z) + sin(z) * cos(x)


def talismans():
    sign = square(22, 11).move(y=-11).extrude(3) - letters().extrude(1).move(z=2)
    bar = cube(20, 4, 4).as_original().refine_to_length(2).warp_batch(bend)
    # turned, because Python makes a face black if the camera sees it almost from the side
    return {'sign': sign, 'bar': bar.move(y=5).rotate(z=90), 'cell': level_set(wave, [0, 0, 0, 6, 6, 6], 0.5).move(x=30)}
