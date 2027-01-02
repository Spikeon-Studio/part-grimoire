from badcad import cube

from partgrimoire import Ritual


def talismans():
    box = cube(30, 20, 16, center=True).move(z=8) - cube(24, 14, 16, center=True).move(z=10) - cube(8, 10, 6, center=True).move(0, 10, 9)
    return {'box': box}


def ritual(talismans):
    r = Ritual()
    r.rite('fill')
    r.talisman('box', talismans['box'])
    r.reagent('block', at=(4, 0, 2), rite='fill', solid=cube(6, 6, 5, center=True).move(z=2.5))
    r.reagent('foot', at=(-10, 0, 0), axis=(0, 0, -1), rite='fill', direction=(-1, 0, 0), solid=cube(5, 12, 3, center=True).move(z=1.5))
    return r
