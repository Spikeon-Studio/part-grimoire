from badcad import cube, cylinder

from partgrimoire import Ritual


def talismans(size, end):
    box = cube(size, size, 10) - cube(size - 4, size - 4, 10).move(2, 2, 2)
    lid = cylinder(h=2, d=size) if end == 'round' else cube(size, size, 2, center=True).move(z=1)
    return {'box': box + cube(6, 6, 10).move(2, 2, 0), 'Big Lid': lid.move(size / 2, size / 2, 10)}


def ritual(talismans, size, end):
    r = Ritual()
    r.rite('place', title='Place the box', text='Put the box on the table.')
    r.rite('close', title='Close the box')
    r.talisman('box', talismans['box'], rite='place')
    r.talisman('table', cube(100, 100, 5, center=True).move(z=-2.5), rite='place', phantom=True)
    r.talisman('Big Lid', talismans['Big Lid'], rite='close', tincture='#abcdef')
    for x in (5, size - 5):
        r.reagent('M4x12 screw', at=(x, 5, 12), rite='close', spin=30)
    r.reagent('M4x12 screw', at=(size, 5, 5), axis=(1, 0, 0), rite='close')
    r.reagent('Glue', at=(0, 0, 0), solid=cube(1, 2, 3), rite='close')
    return r
