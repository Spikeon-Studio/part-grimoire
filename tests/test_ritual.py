import numpy as np
import pytest
from badcad import cube

from partgrimoire.figures import FigureError, Wire, Wiring, pin_text
from partgrimoire.ritual import Ritual, RitualError

SPECS = {'pin': {'kind': 'rod', 'd': 1, 'length': 4}}


def two_rites():
    r = Ritual()
    r.rite('one').rite('two', camera=(10, 20))
    r.talisman('base', cube(10, 10, 2), tincture='#111111')
    r.talisman('top', cube(10, 10, 2).move(z=2), rite='one', tincture='#222222')
    r.reagent('pin', at=(5, 5, 4), axis=(1, 0, 0), rite='two', explode=2.0)
    return r.resolve(SPECS)


def labels(scene):
    return [o.label for o in scene.objects]


def test_a_reagent_is_placed_on_its_seat_along_its_axis():
    a = two_rites()
    x0, y0, z0, x1, y1, z1 = a.items[2].solid.bounding_box()
    assert (x0, x1) == pytest.approx((1, 5))
    assert (y0 + y1) / 2 == pytest.approx(5) and (z0 + z1) / 2 == pytest.approx(4)


def test_rite_scenes_show_earlier_rites_and_move_the_current_rite():
    a = two_rites()
    one, two = a.rite_scenes(lambda key: 3.0)
    assert [o.label for o in one.objects] == ['base', 'top']
    assert one.objects[1].solid.bounding_box()[2] == pytest.approx(5)
    assert one.lines == [] and one.camera is None and one.focus == [1]
    assert [o.label for o in two.objects] == ['base', 'top', 'pin']
    assert two.objects[1].solid.bounding_box()[2] == pytest.approx(2)
    assert two.camera == (10, 20) and two.focus == [2]
    (start, end), = two.lines
    assert np.allclose(start, (5, 5, 4)) and np.allclose(end, (11, 5, 4))


def test_the_unveiling_moves_each_rite_farther():
    over = two_rites().unveiling(3.0)
    z = {o.label: o.solid.bounding_box()[2] for o in over.objects}
    assert z == pytest.approx({'base': 0, 'top': 5, 'pin': 3.5})


def test_unknown_rite():
    r = Ritual().rite('a')
    r.talisman('p', cube(1, 1, 1), rite='b')
    with pytest.raises(RitualError, match="'b' is not defined"):
        r.resolve({})


def test_reagent_without_kind_or_solid():
    r = Ritual()
    r.reagent('mystery', at=(0, 0, 0))
    with pytest.raises(RitualError, match='mystery'):
        r.resolve({})


def test_duplicate_rite_and_zero_axis():
    r = Ritual().rite('a')
    with pytest.raises(RitualError, match='two times'):
        r.rite('a')
    with pytest.raises(RitualError, match='0, 0, 0'):
        r.reagent('x', at=(0, 0, 0), axis=(0, 0, 0))


def test_rites_can_have_their_own_explode():
    one, two = two_rites().rite_scenes(lambda key: {'one': 1.0, 'two': 4.0}[key])
    assert one.objects[1].solid.bounding_box()[2] == pytest.approx(3)
    (start, end), = two.lines
    assert np.allclose(end, (13, 5, 4))


def test_the_bound_form_focuses_on_the_talismans():
    a = two_rites()
    a.talisman('ghost', cube(1, 1, 1), phantom=True)
    assert a.bound().focus == [0, 1]


def sub_assemblies():
    """Two sub-assemblies: "front" and "back" go together in the last rite."""
    r = Ritual()
    r.rite('front', shows=[])
    r.rite('back', shows=[])
    r.rite('join', shows=['front', 'back'], carries={'back': (0, 0, 50)})
    r.talisman('base', cube(4, 4, 1))
    r.talisman('panel', cube(2, 2, 1), rite='front')
    r.reagent('cable', at=(0, 0, 0), solid=cube(1, 1, 1), rite='front', absent=['join'], place=False)
    r.talisman('cover', cube(3, 3, 1), rite='back', place=((0, 0, 100), (0, 0, 5)))
    r.reagent('rod', at=(1, 1, 1), solid=cube(1, 1, 2), rite='join', place=((0, 0, 200), (0, 0, 7)))
    r.reagent('pin', at=(0, 0, 0), solid=cube(1, 1, 1), rite='join', line='rites')
    r.reagent('clip', at=(0, 0, 0), solid=cube(1, 1, 1), rite='join', line=False)
    return r.resolve({})


def test_shows_selects_the_earlier_rites_of_a_picture():
    front, back, join = sub_assemblies().rite_scenes(lambda key: 10)
    assert labels(front) == ['base', 'panel', 'cable']
    assert labels(back) == ['base', 'cover']
    assert labels(join) == ['base', 'panel', 'cover', 'rod', 'pin', 'clip']     # "absent" removes the cable


def test_carries_moves_the_items_of_an_earlier_rite():
    r = sub_assemblies()
    join = r.rite_scenes(lambda key: 10)[2]
    assert join.objects[labels(join).index('cover')].solid.bounding_box()[2] == pytest.approx(50)
    assert join.objects[labels(join).index('panel')].solid.bounding_box()[2] == pytest.approx(0)
    r.rites[2].carries = {'back': lambda solid: solid.rotate(x=180)}
    join = r.rite_scenes(lambda key: 10)[2]
    assert join.objects[labels(join).index('cover')].solid.bounding_box()[2] == pytest.approx(-1)


def test_place_and_line_control_the_unveiling():
    r = sub_assemblies()
    scene = r.unveiling(10)
    assert labels(scene) == ['base', 'panel', 'cover', 'rod', 'pin', 'clip']
    assert scene.objects[labels(scene).index('cover')].solid.bounding_box()[2] == pytest.approx(105)
    assert scene.objects[labels(scene).index('rod')].solid.bounding_box()[2] == pytest.approx(208)
    assert len(scene.lines) == 1        # the rod: the pin has a line only in its rite, and the clip has no line
    start, end = scene.lines[0]
    assert start == pytest.approx([1, 1, 201]) and end == pytest.approx([1, 1, 208])
    assert len(r.rite_scenes(lambda key: 10)[2].lines) == 2     # the rod and the pin


def test_the_picture_options_must_name_known_rites():
    for change in (lambda r: r.rite('b', shows=['nope']), lambda r: r.rite('b', carries={'nope': (0, 0, 1)}),
                   lambda r: r.talisman('x', cube(1, 1, 1), absent='nope'),
                   lambda r: r.wiring('nope', [Wire('VCC', 1)], {1: (0, 0, 0)})):
        r = Ritual().rite('a')
        change(r)
        with pytest.raises(RitualError, match="'nope'"):
            r.resolve({})
    with pytest.raises(RitualError, match='place must be'):
        Ritual().talisman('x', cube(1, 1, 1), place=(1, 2))
    with pytest.raises(RitualError, match='line must be'):
        Ritual().reagent('x', at=(0, 0, 0), line='no')


def test_a_wiring_must_agree_with_the_connector():
    pins = {1: (0, 0, 0), 2: (2.54, 0, 0)}

    def wired(wires, show=None):
        r = Ritual().rite('wires').talisman('board', cube(5, 5, 1))
        return r.wiring('wires', wires, pins, show=show).resolve({})
    rows = wired([Wire('VCC', 1, '3.3 V', 'red', '#ff0000'), Wire('GND', 2)], ['board']).wirings['wires'].rows()
    assert rows == [('VCC', 'Red', 1, '3.3 V', '#ff0000'), ('GND', '', 2, '', '#8f9296')]
    assert Wiring([Wire('VCC', 1)], pins).column == 'Header' and pin_text(1) == 'Pin 1'
    assert Wiring([Wire('VCC', '3V3')], {'3V3': (0, 0, 0)}).column == 'Pin' and pin_text('3V3') == '3V3'
    for wires, message in (([], 'no wires'), ([Wire('VCC', 3)], 'no such pin'),
                           ([Wire('VCC', 1), Wire('GND', 1)], 'the same pin 1')):
        with pytest.raises(FigureError, match=message):
            wired(wires)
    with pytest.raises(FigureError, match='no such item'):
        wired([Wire('VCC', 1)], ['nope'])
    with pytest.raises(RitualError, match='two wirings'):
        Ritual().rite('a').wiring('a', [], {}).wiring('a', [], {})


def test_a_free_rite_shows_all_the_items():
    for more in ({'shows': []}, {'carries': {'start': (0, 0, 9)}}):
        with pytest.raises(RitualError, match='a free rite shows all the items'):
            Ritual().rite('hang', free=True, **more)


def test_the_direction_of_a_rite_and_a_carried_item():
    r = Ritual().rite('one').rite('two', direction=(0, 1, 0), carries={'one': (0, 0, 50)})
    r.talisman('a', cube(10, 10, 10), rite='one').talisman('b', cube(10, 10, 10), rite='two', explode=1.0)
    r.resolve({})
    scene = r.rite_scenes(lambda key: 20.0)[1]
    boxes = {o.label: o.solid.bounding_box() for o in scene.objects}
    assert boxes['a'][2] == pytest.approx(50) and boxes['a'][1] == pytest.approx(0)     # carried up
    assert boxes['b'][1] == pytest.approx(20) and boxes['b'][2] == pytest.approx(0)     # moves along the rite
