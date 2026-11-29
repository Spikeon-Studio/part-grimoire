from badcad import cube

from partgrimoire import Ritual
from walls import WALL


def talismans(size):
    size = float(size)
    shell = cube(size, size, size) - cube(size - 2 * WALL, size - 2 * WALL, size).move(WALL, WALL, WALL)
    return {"shell": shell, "lid": cube(size, size, WALL).move(z=size)}


def ritual(talismans, size):
    size = float(size)
    r = Ritual()
    r.rite("lid")
    r.talisman("shell", talismans["shell"])
    r.talisman("lid", talismans["lid"], rite="lid", explode=1.0)
    for x in (1.5, size - 1.5):
        r.reagent("M2 screw", at=(x, 1.5, size + WALL), rite="lid", explode=2.0)
    r.reagent("washer A", at=(size / 2, size / 2, size + WALL), rite="lid")
    r.reagent("phantom rod", at=(0, 0, 0), solid=cube(1, 1, 1), phantom=True)
    return r
