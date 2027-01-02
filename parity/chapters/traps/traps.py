from badcad import cube

from partgrimoire import Ritual
from partgrimoire.fasteners import HexNut, SquareNut, install, install_magnet

DOWN = (0, 0, -1)
ITEMS = [install('M3', at=(-18, 0, 20), direction=DOWN, length=16, end=HexNut(entrapped=True)),
         install('M4', at=(-6, 0, 20), direction=DOWN, length=16, end=SquareNut(entrapped=True), washer=True),
         install('M3', at=(-18, 8, 20), direction=DOWN, length=16, end=HexNut(entrapped=True), spin=30),
         install_magnet('6x3', at=(8, 0, 16), direction=DOWN),
         install_magnet('6x3', at=(8, 0, 16), direction=(0, 0, 1)),
         install_magnet('8x3', at=(20, 0, 16), direction=DOWN, mount='entrapped', recess=2, flip=True),
         install_magnet('8x3', at=(60, 0, 16), direction=DOWN, mount='entrapped', recess=2)]


def talismans():
    base = cube(60, 30, 16, center=True).move(z=8)
    lid = cube(60, 30, 4, center=True).move(z=18)
    for item in ITEMS:
        base -= item.cut()
        lid -= item.cut()
    return {'base': base, 'lid': lid}


def ritual(talismans):
    r = Ritual()
    r.rite('lid', title='Close it')
    r.talisman('base', talismans['base'])
    r.talisman('lid', talismans['lid'], rite='lid')
    for item in ITEMS:
        r.fastener(item, rite='lid')
    return r
