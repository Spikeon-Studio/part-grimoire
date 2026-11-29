from badcad import cylinder

from partgrimoire import Assembly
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


def pieces(cable):
    return {"base": base(), "latch": latch(cable)}


def assembly(pieces, cable):
    top = BASE_H + cable + 2 * WALL
    a = Assembly()
    a.step("magnet", camera=(-35, -30))
    a.step("latch")
    a.piece("base", pieces["base"])
    a.hardware("6x3 magnet", at=(0, 0, 0), axis=(0, 0, -1), step="magnet", explode=2.5)
    a.piece("latch", pieces["latch"], step="latch", explode=0.8)
    a.hardware("M3x12 screw", at=(SCREW_X, 0, top), axis=(0, 0, 1), step="latch", explode=2.0)
    return a
