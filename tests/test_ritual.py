import numpy as np
import pytest
from badcad import cube

from partgrimoire.ritual import Ritual, RitualError

SPECS = {'pin': {'kind': 'rod', 'd': 1, 'length': 4}}


def two_rites():
    r = Ritual()
    r.rite('one').rite('two', camera=(10, 20))
    r.talisman('base', cube(10, 10, 2), tincture='#111111')
    r.talisman('top', cube(10, 10, 2).move(z=2), rite='one', tincture='#222222')
    r.reagent('pin', at=(5, 5, 4), axis=(1, 0, 0), rite='two', explode=2.0)
    return r.resolve(SPECS)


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
