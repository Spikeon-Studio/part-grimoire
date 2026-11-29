from badcad import cube

from partgrimoire import Assembly
from walls import WALL


def pieces(size):
    size = float(size)
    shell = cube(size, size, size) - cube(size - 2 * WALL, size - 2 * WALL, size).move(WALL, WALL, WALL)
    return {"shell": shell, "lid": cube(size, size, WALL).move(z=size)}


def assembly(pieces, size):
    size = float(size)
    a = Assembly()
    a.step("lid")
    a.piece("shell", pieces["shell"])
    a.piece("lid", pieces["lid"], step="lid", explode=1.0)
    for x in (1.5, size - 1.5):
        a.hardware("M2 screw", at=(x, 1.5, size + WALL), step="lid", explode=2.0)
    a.hardware("washer A", at=(size / 2, size / 2, size + WALL), step="lid")
    a.hardware("context rod", at=(0, 0, 0), solid=cube(1, 1, 1), context=True)
    return a
