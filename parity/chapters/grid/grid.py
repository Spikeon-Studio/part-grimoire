from badcad import cube

from partgrimoire import Ritual
from partgrimoire.fasteners import (BITS, HEADS, HeatSetInsert, HexNut, RailNut, SquareNut, Threaded, Through, install,
                                    install_magnet)

T = 20
PITCH = 20
SIZES = ('M2.5', 'M3', 'M4', 'M5', 'M6')
KINDS = ('bolt', 'extrusion', 'flat washer', 'heat-set insert', 'hex nut', 'insert', 'jack', 'machine screw', 'magnet',
         'nut', 'pad', 'rod', 'screw', 'square nut', 'strap button', 'T-nut', 'washer')
DOWN = (0, 0, -1)


def screws():
    """Each head with each bit."""
    out = []
    for i, head in enumerate(HEADS):
        for k, bit in enumerate(BITS):
            out.append(install(SIZES[i], at=(PITCH * k, PITCH * i, T), direction=DOWN, length=16, end=Threaded(grip=3),
                               recess=0.5 * k, head=head, bit=bit, tip='self_tapping' if k % 2 else 'flat',
                               thread='fine' if k == 2 else 'coarse', thread_length=10 if k == 4 else 'full'))
    return out


def ends():
    """Each end, with the sizes in inches."""
    y = PITCH * 5
    rows = [('#2', '1/2', Threaded(grip=3), 'socket'), ('#4', '1', Through(grip=T), 'button'),
            ('#6', '1/2', HeatSetInsert(grip=4), 'socket'), ('#8', '3/4', HeatSetInsert('back', grip=10), 'short_socket'),
            ('#10', '3/4', HexNut(recess=1), 'countersunk'), ('1/4', '3/4', SquareNut(), 'button')]
    return [install(size, at=(PITCH * k - 10, y, T), direction=DOWN, length=length, end=end, head=head, system='imperial',
                    washer=k in (0, 1, 5), spin=15 * k) for k, (size, length, end, head) in enumerate(rows)]


def side():
    """Horizontal screws: the rail nuts, and two nuts."""
    out = [install('M5' if k == 0 else 'M4', at=(-15, 20 * k + 10, 10), direction=(1, 0, 0), length=10,
                   end=RailNut(style, grip=5), head='button', washer=True, spin=90 * (k % 2))
           for k, style in enumerate(('slide_in', 'drop_in', 'rock_in'))]
    return out + [install('M3', at=(x, -10, 10), direction=(0, 1, 0), length=12, end=end, recess=2)
                  for x, end in ((30, HexNut()), (50, SquareNut()))]


def magnets():
    y = PITCH * 6
    return [install_magnet('6x3', at=(0, y, T), direction=DOWN), install_magnet('10x2', at=(20, y, T), direction=DOWN, flip=True, recess=1),
            install_magnet('1/4x1/8', at=(40, y, 0), direction=(0, 0, 1), system='imperial'),
            install_magnet('8x4', at=(60, y + 10, 10), direction=(0, -1, 0))]


FASTENERS = screws() + ends() + side()
MAGNETS = magnets()


def talismans():
    plate = cube(110, 140, T).move(-20, -10, 0)
    for f in FASTENERS + MAGNETS:
        plate -= f.cut()
    return {'plate': plate}


def ritual(talismans):
    r = Ritual()
    r.rite('screws')
    r.rite('ends')
    r.rite('magnets', camera=(-120, 35))
    r.rite('kinds')
    r.talisman('plate', talismans['plate'])
    for f in screws():
        r.fastener(f, rite='screws')
    for f in ends() + side():
        r.fastener(f, rite='ends', explode=0.8, end_explode=0.4)
    for m in MAGNETS:
        r.fastener(m, rite='magnets', explode=0.5)
    for k, name in enumerate(KINDS):
        r.reagent(name, at=(100 + 22 * (k % 3), 22 * (k // 3), T), axis=(0, 0, 1), rite='kinds', explode=0.2, spin=10 * k)
    return r
