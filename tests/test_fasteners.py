import numpy as np
import pytest
from badcad import cube

from partgrimoire import Ritual
from partgrimoire import fasteners as fx
from partgrimoire import hardware

DOWN = (0, 0, -1)
ENDS = [fx.Threaded(grip=3), fx.HeatSetInsert(grip=3), fx.HeatSetInsert('back', recess=1), fx.HexNut(recess=2),
        fx.SquareNut(recess=1)]


def items(fastener):
    r = Ritual()
    r.fastener(fastener, rite=None)
    return r.resolve({}).items


def z_range(solid):
    box = solid.bounding_box()
    return pytest.approx(box[2], abs=1e-6), pytest.approx(box[5], abs=1e-6)


@pytest.mark.parametrize('system', ['metric', 'imperial'])
def test_each_size_of_each_system_builds(system):
    sys_ = fx.SYSTEMS[system]
    length = sys_.lengths[-8]
    for name in sys_.sizes:
        for head in fx.HEADS:
            assert not fx.screw(name, length, head=head, system=system).is_empty()
        for build in (fx.hex_nut, fx.square_nut, fx.washer, fx.heat_set_insert):
            solid = build(name, system)
            assert not solid.is_empty() and solid.bounding_box()[5] == pytest.approx(0, abs=1e-6)


@pytest.mark.parametrize('head', fx.HEADS)
def test_each_bit_cuts_a_different_recess(head):
    volumes = {bit: round(fx.screw('M5', 20, head=head, bit=bit).volume(), 2) for bit in fx.BITS}
    assert len(set(volumes.values())) == len(fx.BITS), volumes


def test_a_security_torx_has_a_pin_in_the_recess():
    assert fx.screw('M5', 20, bit='security_torx').volume() > fx.screw('M5', 20, bit='torx').volume()


def test_a_self_tapping_tip_is_a_point():
    flat = fx.screw('M3', 10, tip='flat')
    point = fx.screw('M3', 10, tip='self_tapping')
    assert point.volume() < flat.volume()
    assert z_range(point) == z_range(flat)


def test_the_head_heights():
    assert z_range(fx.screw('M3', 10)) == (-10, 3)
    assert z_range(fx.screw('M3', 10, head='short_socket')) == (-10, 2)
    assert z_range(fx.screw('M3', 10, head='button')) == (-10, 1.65)
    assert z_range(fx.screw('M3', 10, head='countersunk')) == (-10, 0)
    assert z_range(fx.screw('M3', 10, head='grub')) == (-10, 0)


def test_a_fine_thread_has_a_smaller_pitch_and_a_larger_pilot():
    m3 = fx.METRIC.size('M3')
    assert m3.pitch('fine') < m3.pitch('coarse')
    assert fx.pilot(m3, thread='fine') > fx.pilot(m3, thread='coarse') > fx.pilot(m3, tip='self_tapping')


def test_a_partial_thread_leaves_a_plain_shank():
    full = fx.screw('M4', 30)
    partial = fx.screw('M4', 30, thread_length=12)
    assert partial.volume() > full.volume()


def test_the_thread_length_is_less_than_the_length():
    with pytest.raises(fx.FastenerError, match='thread length'):
        fx.screw('M3', 10, thread_length=10)


@pytest.mark.parametrize('kw, name', [
    (dict(size='M3', length=10), 'M3x10 socket head screw'),
    (dict(size=3, length=10, thread='fine', bit='torx'), 'M3x0.35x10 socket head screw, Torx'),
    (dict(size='M4', length=20, head='countersunk', tip='self_tapping', thread_length=12),
     'M4x20 countersunk screw, self-tapping, 12 mm thread'),
    (dict(size='#6', length='1/2', system='imperial', head='button'), '#6-32 x 1/2" button head screw'),
    (dict(size='1/4', length=1.25, system='imperial', thread='fine', bit='phillips'),
     '1/4-28 x 1-1/4" socket head screw, Phillips'),
    (dict(size='M3', length=8, head='grub', bit='flathead'), 'M3x8 grub screw, flathead'),
])
def test_screw_names(kw, name):
    f = fx.install(at=(0, 0, 0), direction=DOWN, end=fx.Threaded(), **kw)
    assert f.screw == name


def test_imperial_dimensions_are_in_mm():
    f = fx.install('#6', (0, 0, 0), DOWN, '1/2', fx.HexNut(), system='imperial')
    assert f.length == pytest.approx(12.7)
    screw, nut = items(f)
    assert nut.name == '#6-32 hex nut'
    box = screw.solid.bounding_box()
    assert box[2] == pytest.approx(-12.7) and box[5] == pytest.approx(0.138 * 25.4, abs=0.01)


def test_the_countersink_angle_of_the_system():
    metric = fx.screw('M3', 10, head='countersunk')
    imperial = fx.screw('#6', '1/2', head='countersunk', system='imperial')
    assert metric.bounding_box()[3] == pytest.approx(6.72 / 2, abs=0.05)
    assert imperial.bounding_box()[3] == pytest.approx(0.279 * 25.4 / 2, abs=0.05)


def test_the_kinds_are_in_the_rubric_kinds():
    for name in ('machine_screw', 'hex_nut', 'square_nut', 'flat_washer', 'heat_set_insert'):
        assert name in hardware.KINDS
    solid, color = hardware.model('x', {'kind': 'machine_screw', 'size': 'M3', 'length': 10, 'bit': 'torx'})
    assert z_range(solid) == (-10, 3) and color == hardware.STEEL
    solid, _ = hardware.model('x', {'kind': 'machine_screw', 'size': '#8', 'length': '3/4', 'system': 'imperial'})
    assert solid.bounding_box()[2] == pytest.approx(-19.05)


@pytest.mark.parametrize('spec, message', [
    ({'kind': 'hex_nut', 'size': 7}, '"M7" is not a metric size'),
    ({'kind': 'hex_nut', 'size': '#6'}, 'system="imperial"'),
    ({'kind': 'machine_screw', 'size': 3, 'length': 11}, 'the nearest are 8, 10, 12'),
    ({'kind': 'machine_screw', 'size': 3, 'length': 10, 'bit': 'pozi'}, 'bit must be'),
])
def test_bad_kinds_are_reagent_errors(spec, message):
    with pytest.raises(hardware.ReagentError, match=message):
        hardware.model('x', spec)


@pytest.mark.parametrize('end', ENDS, ids=lambda e: type(e).__name__)
@pytest.mark.parametrize('head', fx.HEADS)
def test_every_end_and_head_installs(end, head):
    f = fx.install(3, (1, 2, 15), DOWN, 12, end, recess=2, head=head)
    cut = f.cut()
    assert cut.volume() > 0
    assert cut.bounding_box()[5] == pytest.approx(16)  # the cut opens 1 mm out of the face
    assert items(f)[0].name == fx.screw_name(fx.METRIC.size(3), '12', head)


def test_the_recess_puts_the_head_below_the_face():
    screw, = items(fx.install(3, (0, 0, 15), DOWN, 10, fx.Threaded(grip=3), recess=4))
    assert z_range(screw.solid) == (1, 14)


def test_a_washer_goes_under_the_head():
    screw, washer = items(fx.install(3, (0, 0, 15), DOWN, 10, fx.Threaded(grip=3), recess=2, washer=True))
    assert washer.name == 'M3 washer' and z_range(washer.solid) == (13, 13.5)
    assert z_range(screw.solid) == (3.5, 16.5)


def test_a_front_insert_starts_at_the_grip():
    _, insert = items(fx.install(3, (0, 0, 15), DOWN, 10, fx.HeatSetInsert(grip=3)))
    assert insert.name == 'M3 heat-set insert' and z_range(insert.solid) == (12 - 5.7, 12)
    assert insert.tincture == hardware.BRASS


def test_a_back_insert_ends_at_the_tip_and_moves_out_of_the_back():
    f = fx.install(3, (0, 0, 15), DOWN, 10, fx.HeatSetInsert('back', recess=1))
    _, insert = items(f)
    assert z_range(insert.solid) == (5, 10.7)
    assert np.allclose(insert.direction, DOWN)
    assert f.cut().bounding_box()[2] == pytest.approx(3)  # the back face at z = 4, then 1 mm out


@pytest.mark.parametrize('end, name, m', [(fx.HexNut(recess=2), 'M3 hex nut', 2.4),
                                          (fx.SquareNut(recess=2), 'M3 square nut', 1.8)])
def test_a_nut_sits_at_the_tip_and_its_pocket_reaches_the_back_face(end, name, m):
    f = fx.install(3, (0, 0, 15), DOWN, 10, end)
    _, nut = items(f)
    assert nut.name == name and z_range(nut.solid) == (5, 5 + m)
    assert f.cut().bounding_box()[2] == pytest.approx(2)


def test_a_fine_thread_names_the_nut_and_the_insert():
    _, nut = items(fx.install(3, (0, 0, 15), DOWN, 10, fx.HexNut(), thread='fine'))
    _, insert = items(fx.install(3, (0, 0, 15), DOWN, 10, fx.HeatSetInsert(grip=3), thread='fine'))
    assert (nut.name, insert.name) == ('M3x0.35 hex nut', 'M3x0.35 heat-set insert')


def test_a_countersunk_head_cuts_a_countersink():
    f = fx.install(3, (0, 0, 10), DOWN, 10, fx.Threaded(grip=2), head='countersunk')
    screw, = items(f)
    assert z_range(screw.solid) == (0, 10)
    assert f.cut().bounding_box()[3] == pytest.approx((6.72 + fx.HEAD_GAP) / 2, abs=0.05)


def test_a_grub_screw_sits_below_the_face():
    screw, = items(fx.install(3, (0, 0, 10), DOWN, 6, fx.Threaded(), recess=1, head='grub'))
    assert z_range(screw.solid) == (3, 9)


def test_a_fastener_in_any_direction_lines_up_with_its_cut():
    f = fx.install(4, (0, 0, 0), (1, 0, 0), 16, fx.HexNut(), washer=True, spin=10)
    nut = items(f)[-1]
    assert (nut.solid - f.cut()).volume() < 1e-3  # the nut fits in its pocket, at the same turn
    assert nut.solid.bounding_box()[0] == pytest.approx(12.0) and nut.solid.bounding_box()[3] == pytest.approx(15.2)


def test_the_parts_go_in_their_rites():
    r = Ritual().rite('inserts').rite('screws')
    r.fastener(fx.install(3, (0, 0, 15), DOWN, 10, fx.HeatSetInsert(grip=3)), rite='screws', end_rite='inserts')
    assert [(i.name, i.rite) for i in r.items] == [('M3x10 socket head screw', 'screws'),
                                                    ('M3 heat-set insert', 'inserts')]


@pytest.mark.parametrize('kw, message', [
    (dict(size=7), 'not a metric size'),
    (dict(size='#6'), 'system="imperial"'),
    (dict(length=11), 'not a standard metric screw length'),
    (dict(size='#6', length=10, system='imperial'), 'not a standard imperial screw length'),
    (dict(system='roman'), 'system must be'),
    (dict(head='hex'), 'head must be'),
    (dict(tip='round'), 'tip must be'),
    (dict(thread='extra fine'), 'thread must be'),
    (dict(direction=(0, 0, 0)), 'can not be'),
    (dict(head='countersunk', washer=True), 'no washer'),
    (dict(head='grub', washer=True), 'no washer'),
    (dict(length=4), 'past the grip'),
    (dict(recess=-1), 'recess can not'),
    (dict(end=fx.HeatSetInsert(grip=3), length=5), 'far enough into the insert'),
    (dict(end=fx.HeatSetInsert('back'), length=4), 'shorter than the insert'),
    (dict(end=fx.HexNut(), length=2), 'shorter than the nut'),
    (dict(end=fx.HexNut(), tip='self_tapping'), 'self-tapping'),
    (dict(end='nut'), 'end must be'),
])
def test_bad_fasteners(kw, message):
    args = dict(size=3, at=(0, 0, 0), direction=DOWN, length=10, end=fx.Threaded(grip=3)) | kw
    with pytest.raises(fx.FastenerError, match=message):
        fx.install(**args)


def test_the_user_words_for_the_choices_work():
    f = fx.install('M3', (0, 0, 0), DOWN, 10, head='Short Socket', bit='Security Torx', tip='Self Tapping',
                   thread='Course')
    assert (f.head, f.bit, f.tip_shape, f.thread) == ('short_socket', 'security_torx', 'self_tapping', 'coarse')


def test_the_mount_of_an_insert_is_front_or_back():
    with pytest.raises(fx.FastenerError, match='front'):
        fx.HeatSetInsert('side')


# Entrapped nuts, magnets, and the pauses of the print.

@pytest.mark.parametrize('direction', [DOWN, (0, 1, 0), (1, 0, 0)])
@pytest.mark.parametrize('end', [fx.HexNut(entrapped=True), fx.SquareNut(entrapped=True)], ids=['hex', 'square'])
def test_an_entrapped_nut_fits_its_closed_pocket(end, direction):
    f = fx.install(3, (0, 0, 15), direction, 12, end)
    trap, = f.traps()
    nut = items(f)[-1]
    assert (nut.solid - trap.pocket).volume() < 1e-3
    assert (nut.solid - f.cut()).volume() < 1e-3
    assert trap.skin.volume() > 0


def test_an_entrapped_pocket_is_closed_and_the_screw_hole_continues():
    f = fx.install(3, (0, 0, 15), DOWN, 12, fx.HexNut(entrapped=True))
    box = f.cut().bounding_box()
    assert box[2] == pytest.approx(15 - 12 - fx.TIP_GAP)  # only the screw hole goes past the nut
    pocket = f.traps()[0].pocket.bounding_box()
    assert pocket[5] - pocket[2] == pytest.approx(2.4 + fx.ENTRAP_GAP)
    assert pocket[3] - pocket[0] == pytest.approx(5.5 + fx.ENTRAP_GAP)  # across flats
    assert pocket[4] - pocket[1] == pytest.approx((5.5 + fx.ENTRAP_GAP) * 2 / 3 ** 0.5)  # across corners


def test_an_entrapped_item_on_its_side_has_one_flat_roof():
    f = fx.install(3, (0, -15, 8), (0, 1, 0), 12, fx.HexNut(entrapped=True), spin=30)  # a corner of the hex is up
    pocket = f.traps()[0].pocket
    box = pocket.bounding_box()
    top = pocket & cube(40, 40, 0.01, center=True).move(z=box[5] - 0.02)
    assert top.volume() / 0.01 == pytest.approx((box[3] - box[0]) * (box[4] - box[1]), rel=0.02)
    m = fx.install_magnet('6x3', (0, -10, 8), (0, 1, 0), mount='entrapped', recess=1)
    box = m.traps()[0].pocket.bounding_box()
    assert box[5] - 8 == pytest.approx(8 - box[2])  # a flat roof at the top of the circle


def test_an_entrapped_item_can_not_tilt():
    with pytest.raises(fx.FastenerError, match='vertical or horizontal'):
        fx.install(3, (0, 0, 15), (0, 1, -1), 12, fx.HexNut(entrapped=True))
    with pytest.raises(fx.FastenerError, match='vertical or horizontal'):
        fx.install_magnet('6x3', (0, 0, 0), (1, 0, 1), mount='entrapped', recess=1)


def test_an_entrapped_nut_has_no_recess():
    with pytest.raises(fx.FastenerError, match='no recess'):
        fx.install(3, (0, 0, 15), DOWN, 12, fx.HexNut(recess=1, entrapped=True))


@pytest.mark.parametrize('flip, positive_z', [(False, (7, 8.5)), (True, (8.5, 10))])
def test_the_positive_pole_points_along_the_direction(flip, positive_z):
    m = fx.install_magnet('6x3', (0, 0, 10), DOWN, flip=flip)
    plus, minus = items(m)
    assert plus.tincture == fx.POSITIVE and minus.tincture == fx.NEGATIVE
    assert not plus.phantom and minus.phantom  # one line in the reagent list
    assert z_range(plus.solid) == positive_z
    assert plus.name == '6x3 mm magnet'


def test_a_press_fit_magnet_hole_has_crush_ribs_and_a_lead_in():
    m = fx.install_magnet('6x3', (0, 0, 10), DOWN, recess=0.5)
    cut = m.cut()
    box = cut.bounding_box()
    assert box[5] == pytest.approx(11) and box[2] == pytest.approx(10 - 0.5 - 3 - fx.PRESS_DEPTH)
    plus, _ = items(m)
    grip = (plus.solid & cut).volume() / plus.solid.volume()
    assert 0.97 < grip < 1.0  # the ribs reach into the magnet, so the hole does not hold all of it
    deep = cut & cube(20, 20, 1, center=True).move(z=8)
    assert deep.volume() < np.pi * ((6 + fx.PRESS_FIT) / 2) ** 2  # less than a round hole: the ribs


def test_a_press_fit_magnet_hole_on_its_side_has_a_pointed_top():
    m = fx.install_magnet('6x3', (0, 0, 10), (0, 1, 0))
    box = (m.cut() & cube(20, 1, 20, center=True).move(y=2, z=10)).bounding_box()  # past the lead-in
    r = (6 + fx.PRESS_FIT) / 2
    assert box[5] - 10 == pytest.approx(r * 2 ** 0.5, abs=0.01) and 10 - box[2] == pytest.approx(r, abs=0.01)


def test_an_entrapped_magnet_needs_a_cover():
    with pytest.raises(fx.FastenerError, match='needs a recess'):
        fx.install_magnet('6x3', (0, 0, 0), DOWN, mount='entrapped')


def test_magnet_sizes():
    assert fx.install_magnet('1/4x1/8', (0, 0, 0), DOWN, system='imperial').name == '1/4" x 1/8" magnet'
    with pytest.raises(fx.FastenerError, match='not a metric magnet size'):
        fx.install_magnet('7x3', (0, 0, 0), DOWN)


def pair(flip=False, repel=False, gap=0.0, offset=0.0):
    return [fx.install_magnet('6x3', (0, 0, 10), DOWN),
            fx.install_magnet('6x3', (offset, 0, 10 + gap), (0, 0, 1), flip=flip, repel=repel)]


def test_magnets_with_like_poles_face_to_face_warn():
    warning, = fx.magnet_warnings(pair())
    assert 'face - to -' in warning and 'repel=True' in warning


@pytest.mark.parametrize('kw', [dict(flip=True), dict(repel=True), dict(gap=20), dict(offset=10)])
def test_magnets_that_attract_or_are_far_or_silenced_do_not_warn(kw):
    assert fx.magnet_warnings(pair(**kw)) == []


def test_the_pause_plan_finds_the_talisman_around_each_pocket():
    nut = fx.install(3, (0, 0, 20), DOWN, 16, fx.HexNut(entrapped=True))
    magnet = fx.install_magnet('6x3', (12, 0, 0), (0, 0, 1), mount='entrapped', recess=1)
    loose = fx.install_magnet('6x3', (100, 0, 0), (0, 0, 1), mount='entrapped', recess=1)
    base = cube(40, 30, 16, center=True).move(z=8) - nut.cut() - magnet.cut()
    lid = cube(40, 30, 4, center=True).move(z=18) - nut.cut()
    plan, lost = fx.pause_plan({'base': base, 'lid': lid}, [nut, magnet, loose])
    assert sorted((h, label) for h, label, _ in plan['base']) == [(pytest.approx(4.4), '6x3 mm magnet'),
                                                              (pytest.approx(6.6), 'M3 hex nut')]
    assert 'lid' not in plan and lost == ['6x3 mm magnet']
