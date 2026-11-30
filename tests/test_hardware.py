import pytest

from partgrimoire import hardware as hw

SIZES = {'screw': {'d': 3, 'length': 8}, 'bolt': {'d': 3, 'length': 8}, 'nut': {'d': 3}, 'insert': {'d': 4, 'length': 5},
         'washer': {'d': 3}, 'magnet': {'d': 6, 'h': 2}, 'rod': {'d': 2, 'length': 30}, 'pad': {'d': 8, 't': 1},
         'machine_screw': {'size': 3, 'length': 8}, 'hex_nut': {'size': 3}, 'square_nut': {'size': 3},
         'flat_washer': {'size': 3}, 'heat_set_insert': {'size': 3}, 'strap_button': {}, 'jack': {},
         'extrusion': {'length': 40}, 't_nut': {'size': 'M4', 'style': 'drop_in'}}


def test_every_kind_has_sizes_here():
    assert set(SIZES) == set(hw.KINDS)


@pytest.mark.parametrize('kind', sorted(SIZES))
def test_each_kind_builds(kind):
    solid, color = hw.model('x', {'kind': kind, **SIZES[kind]})
    assert not solid.is_empty() and color.startswith('#')


def test_screw_seat_is_under_the_head():
    solid, _ = hw.model('s', {'kind': 'screw', 'd': 3, 'length': 8})
    box = solid.bounding_box()
    assert box[2] == pytest.approx(-8) and box[5] == pytest.approx(3)


def test_color_override():
    assert hw.model('x', {'kind': 'pad', 'd': 5, 't': 1, 'tincture': '#000000'})[1] == '#000000'


@pytest.mark.parametrize('spec, message', [({}, 'needs kind'), ({'kind': 'rivet'}, 'unknown kind'),
                                           ({'kind': 'magnet', 'd': 3}, 'magnet')])
def test_bad_specs(spec, message):
    with pytest.raises(hw.ReagentError, match=message):
        hw.model('x', spec)
