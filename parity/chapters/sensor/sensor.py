from badcad import cube, cylinder

from partgrimoire import Ritual

POSTS = [(x, y) for x in (-26, 26) for y in (-16, 16)]


def box(vents):
    s = cube(64, 44, 22, center=True).move(z=11) - cube(60, 40, 22, center=True).move(z=13)
    for x, y in POSTS:
        s += cube(8, 8, 20.5, center=True).move(x, y, 11.75)
    s += cylinder(h=7, d=10).rotate(y=-90).move(-31, 0, 11)
    for x, y in POSTS:
        s -= cylinder(h=13, d=2.6).move(x, y, 10)
    s -= cylinder(h=4, d=7).rotate(y=90).move(29, 0, 12)
    s -= cylinder(h=10, d=3.4).rotate(y=-90).move(-29.5, 0, 11)
    for i in range(vents):
        s -= cube(2, 4, 10, center=True).move((i - (vents - 1) / 2) * 6, -21, 11)
    return s


def lid():
    s = cube(64, 44, 3, center=True).move(z=23.5) + cube(43, 39.6, 2.5, center=True).move(z=21.25)
    for x, y in POSTS:
        s -= cylinder(h=5, d=3.4).move(x, y, 21) + cylinder(h=3, d=6.4).move(x, y, 23.4)
    return s


def talismans(vents):
    return {'box': box(vents), 'lid': lid()}


def ritual(talismans, vents):
    r = Ritual()
    r.rite('close')
    r.rite('mount')
    r.talisman('box', talismans['box'])
    r.talisman('lid', talismans['lid'], rite='close')
    for x, y in POSTS:
        r.reagent('M3x10 screw', at=(x, y, 23.4), rite='close')
    r.reagent('M3x8 screw', at=(-38, 0, 11), axis=(-1, 0, 0), rite='mount')
    return r
