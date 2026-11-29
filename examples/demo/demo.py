from badcad import cube, cylinder

from partgrimoire import Ritual

HOLES = [(x, y) for x in (-15, 15) for y in (-15, 15)]


def base():
    body = cube(40, 40, 12, center=True).move(z=6)
    for x, y in HOLES:
        body -= cylinder(h=12, d=2.6).move(x, y, 2)
    return body


def cap():
    plate = cube(40, 40, 3, center=True).move(z=13.5)
    for x, y in HOLES:
        plate -= cylinder(h=4, d=3.4).move(x, y, 11.5)
    return plate


def talismans():
    return {"base": base(), "cap": cap()}


def ritual(talismans):
    r = Ritual()
    r.rite("screws", camera=(-40, 35))
    r.talisman("base", talismans["base"])
    r.talisman("cap", talismans["cap"], rite="screws", explode=0.6)
    for x, y in HOLES:
        r.reagent("M3x10 screw", at=(x, y, 15), axis=(0, 0, 1), rite="screws", explode=1.8)
    return r
