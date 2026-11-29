import numpy as np
import pytest
from badcad import cube

from partgrimoire.assembly import Assembly, AssemblyError

SPECS = {'pin': {'kind': 'rod', 'd': 1, 'length': 4}}


def two_step():
    a = Assembly()
    a.step('one').step('two', camera=(10, 20))
    a.piece('base', cube(10, 10, 2), color='#111111')
    a.piece('top', cube(10, 10, 2).move(z=2), step='one', color='#222222')
    a.hardware('pin', at=(5, 5, 4), axis=(1, 0, 0), step='two', explode=2.0)
    return a.resolve(SPECS)


def test_hardware_is_placed_on_its_seat_along_its_axis():
    a = two_step()
    x0, y0, z0, x1, y1, z1 = a.items[2].solid.bounding_box()
    assert (x0, x1) == pytest.approx((1, 5))
    assert (y0 + y1) / 2 == pytest.approx(5) and (z0 + z1) / 2 == pytest.approx(4)


def test_exploded_views_show_earlier_steps_and_move_the_current_step():
    a = two_step()
    one, two = a.exploded(3.0, (0, 0))
    assert [o.label for o in one.objects] == ['base', 'top']
    assert one.objects[1].solid.bounding_box()[2] == pytest.approx(5)
    assert one.lines == [] and one.camera == (0, 0)
    assert [o.label for o in two.objects] == ['base', 'top', 'pin']
    assert two.objects[1].solid.bounding_box()[2] == pytest.approx(2)
    assert two.camera == (10, 20)
    (start, end), = two.lines
    assert np.allclose(start, (5, 5, 4)) and np.allclose(end, (11, 5, 4))


def test_overview_moves_each_step_farther():
    over = two_step().overview(3.0, (0, 0))
    z = {o.label: o.solid.bounding_box()[2] for o in over.objects}
    assert z == pytest.approx({'base': 0, 'top': 5, 'pin': 3.5})


def test_unknown_step():
    a = Assembly().step('a')
    a.piece('p', cube(1, 1, 1), step='b')
    with pytest.raises(AssemblyError, match="'b' is not defined"):
        a.resolve({})


def test_hardware_without_spec_or_solid():
    a = Assembly()
    a.hardware('mystery', at=(0, 0, 0))
    with pytest.raises(AssemblyError, match='mystery'):
        a.resolve({})


def test_duplicate_step_and_zero_axis():
    a = Assembly().step('a')
    with pytest.raises(AssemblyError, match='two times'):
        a.step('a')
    with pytest.raises(AssemblyError, match='0, 0, 0'):
        a.hardware('x', at=(0, 0, 0), axis=(0, 0, 0))
