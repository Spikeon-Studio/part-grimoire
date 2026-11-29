from badcad import cylinder

from partgrimoire import Ritual
from profiles import BASE_H, WALL, channel, rounded_block

LENGTH = 14.0
SCREW_X = -9.0
MAGNET = (6.3, 3.2)
WIDTH = 2 * (abs(SCREW_X) + 4)


def base():
    body = rounded_block(WIDTH, LENGTH, BASE_H).move(z=BASE_H / 2)
    body -= cylinder(h=BASE_H, d=2.5).move(SCREW_X, 0, 1.5)
    body -= cylinder(h=MAGNET[1], d=MAGNET[0]).move(z=-0.01)
    return body


def latch(cable):
    h = cable + 2 * WALL
    body = rounded_block(WIDTH, LENGTH, h, r=2).move(z=BASE_H + h / 2)
    body -= channel(cable, LENGTH + 2).move(z=BASE_H + cable / 2 + 0.2)
    body -= cylinder(h=h + 2, d=3.4).move(SCREW_X, 0, BASE_H - 1)
    return body


def talismans(cable):
    return {"base": base(), "latch": latch(cable)}


def ritual(talismans, cable):
    top = BASE_H + cable + 2 * WALL
    r = Ritual()
    r.rite("magnet", camera=(-35, -30))
    r.rite("latch")
    r.talisman("base", talismans["base"])
    r.reagent("6x3 magnet", at=(0, 0, 0), axis=(0, 0, -1), rite="magnet", explode=2.5)
    r.talisman("latch", talismans["latch"], rite="latch", explode=0.8)
    r.reagent("M3x12 screw", at=(SCREW_X, 0, top), axis=(0, 0, 1), rite="latch", explode=2.0)
    return r
