"""The outline, shell, features, and extrusions modules, and the Through and RailNut fastener ends."""
import numpy as np
import pytest
from badcad import circle, square

from partgrimoire import Ritual, extrusions
from partgrimoire import fasteners as fx
from partgrimoire import familiar
from partgrimoire.features import knockout, knockout_cap, panel_hole
from partgrimoire.outline import (OutlineError, dxf_layers, dxf_plan, edge_block, edge_frame, edge_point, plan,
                                  read_dxf, resample)
from partgrimoire.shell import Cover, Shell, boss_points, slab

SQUARE = [(0, 0), (40, 0), (40, 30), (0, 30)]


def plain_dxf(path, loops):
    """A minimal DXF file: an ENTITIES section of closed LWPOLYLINE entities, as some tools write it."""
    out = ['0', 'SECTION', '2', 'ENTITIES']
    for layer, pts in loops:
        out += ['0', 'LWPOLYLINE', '8', layer, '90', str(len(pts)), '70', '1']
        for x, y in pts:
            out += ['10', str(x), '20', str(y)]
    out += ['0', 'ENDSEC', '0', 'EOF']
    path.write_text('\n'.join(out) + '\n')
    return path


def test_read_a_minimal_dxf_by_layer(tmp_path):
    path = plain_dxf(tmp_path / 'a.dxf', [('body', SQUARE), ('hole', [(10, 10), (20, 10), (20, 20), (10, 20)])])
    assert dxf_layers(path) == ['body', 'hole']
    assert len(read_dxf(path)) == 2
    assert dxf_plan(path, 'body').area() == pytest.approx(1200)
    assert dxf_plan(path).area() == pytest.approx(1100)       # the inner loop is a hole
    with pytest.raises(OutlineError, match='no closed loop'):
        read_dxf(path, 'nope')


def test_read_an_ezdxf_file_and_join_lines(tmp_path):
    import ezdxf
    doc = ezdxf.new()
    msp = doc.modelspace()
    for a, b in zip(SQUARE, SQUARE[1:] + SQUARE[:1]):
        msp.add_line(a, b, dxfattribs={'layer': 'edge'})
    msp.add_circle((100, 0), 5, dxfattribs={'layer': 'round'})
    doc.saveas(tmp_path / 'b.dxf')
    assert dxf_plan(tmp_path / 'b.dxf', 'edge').area() == pytest.approx(1200)
    assert dxf_plan(tmp_path / 'b.dxf', 'round').area() == pytest.approx(np.pi * 25, rel=0.02)


def test_resample_keeps_the_corners():
    p = resample(SQUARE, 7.0)
    assert len(p) > 4
    for corner in SQUARE:
        assert np.min(np.hypot(*(p - corner).T)) < 1e-9


def test_edge_point_and_normal():
    shape = plan([SQUARE])
    q, n = edge_point(shape, (50, 15))
    assert q == pytest.approx([40, 15]) and n == pytest.approx([1, 0])
    q, n = edge_point(shape, (20, -9))
    assert q == pytest.approx([20, 0]) and n == pytest.approx([0, -1])
    q, n = edge_point(shape, (-100, 12), along='x')
    assert q == pytest.approx([0, 12]) and n == pytest.approx([-1, 0])
    with pytest.raises(OutlineError):
        edge_point(shape, (0, 99), along='x')
    seat, axis = edge_frame(q, n, 5)
    assert seat == (0.0, 12.0, 5.0) and axis == (-1.0, 0.0, 0.0)
    block = edge_block(q, n, 10, 8)
    assert block.area() == pytest.approx(10 * 9)


def test_shell_pocket_cover_and_bosses():
    s = Shell(plan([SQUARE]), 20, wall=3, skin=2, cover=Cover(t=2, recess=2, reach=1), round=1)
    pocket = s.pocket()
    assert pocket.area() == pytest.approx(34 * 24, rel=0.02)
    s.bosses = boss_points(pocket, spacing=30, inset=3)
    assert len(s.bosses) >= 3
    solid = s.solid()
    box = solid.bounding_box()
    assert box[2] == pytest.approx(0) and box[5] == pytest.approx(20)
    open_ = 40 * 30 * 20 - solid.volume()
    assert 0 < open_ < 34 * 24 * 18
    plate = s.cover_plate()
    assert plate.bounding_box()[2] == pytest.approx(0) and plate.bounding_box()[5] == pytest.approx(2)
    assert (solid & plate).volume() == pytest.approx(0, abs=1e-3)


def test_trim_and_keep_reduce_the_pocket():
    s = Shell(plan([SQUARE]), 10, wall=2)
    full = s.pocket().area()
    trimmed = Shell(plan([SQUARE]), 10, wall=2, trim=square(5, 30), keep=[circle(d=6).move(20, 15)])
    assert trimmed.pocket().area() < full - 30
    assert slab(square(2, 3), 1, 5).volume() == pytest.approx(24)


def test_knockout_leaves_a_film_and_a_cap():
    cut = knockout((0, 0, 10), (0, 0, 1), 8, skin=3, film=0.6)
    box = cut.bounding_box()
    assert box[5] == pytest.approx(10 - 0.6) and box[2] < 7
    cap = knockout_cap((0, 0, 10), (0, 0, 1), 8, 3)
    assert cap.bounding_box()[5] == pytest.approx(10)
    hole = panel_hole((5, 0, 0), (1, 0, 0), 9.7, wall=4, spot_d=14, spot=0.5)
    assert hole.bounding_box()[0] == pytest.approx(5 - 5)


@pytest.mark.parametrize('style', sorted(extrusions.STYLES))
def test_each_nut_fits_the_slot(style):
    s = extrusions.series('2020')
    nut = extrusions.t_nut(style, 'M5')
    box = nut.bounding_box()
    assert box[5] <= 0 and -box[2] <= s.depth
    assert box[3] - box[0] <= s.cavity
    rail = extrusions.extrusion(50)
    placed = nut.orient((0, 1, 0), origin=(0, 10, -20), x_axis=(1, 0, 0))     # the long side along the rail (z)
    assert (rail & placed).volume() == pytest.approx(0, abs=0.5)


def test_rail_names_and_errors():
    assert extrusions.nut_name('rock_in', 'M4') == 'M4 rock-in T-nut, 2020'
    assert extrusions.rail_name(250) == '2020 rail, 250 mm'
    with pytest.raises(extrusions.ExtrusionError, match='style'):
        extrusions.t_nut('glue_in', 'M5')
    with pytest.raises(extrusions.ExtrusionError, match='M8'):
        extrusions.t_nut('slide_in', 'M8')
    with pytest.raises(extrusions.ExtrusionError, match='series'):
        extrusions.series('3030')


def test_rail_nut_end_adds_the_nut():
    f = fx.install('M5', at=(7, 0, 10), direction=(-1, 0, 0), length=10, end=fx.RailNut('drop_in', grip=7),
                   head='button')
    names = [p.name for p in f.parts()]
    assert names == ['M5x10 button head screw', 'M5 drop-in T-nut, 2020']
    nut = [p for p in f.parts() if p.role == 'end'][0]
    assert nut.at == pytest.approx((0, 0, 10))
    assert f.cut().bounding_box()[0] < 0          # the clearance hole goes to the tip
    r = Ritual()
    r.fastener(f, rite=None)
    assert len(r.resolve({}).items) == 2
    with pytest.raises(fx.FastenerError, match='reach the nut'):
        fx.install('M5', at=(7, 0, 10), direction=(-1, 0, 0), length=6, end=fx.RailNut(grip=7), head='button')
    with pytest.raises(fx.FastenerError, match='bottom of the slot'):
        fx.install('M5', at=(7, 0, 10), direction=(-1, 0, 0), length=16, end=fx.RailNut(grip=7), head='button')


def test_through_end_has_no_end_part():
    f = fx.install('M4', at=(0, 0, 5), direction=(0, 0, -1), length=12, end=fx.Through(grip=5))
    assert [p.role for p in f.parts()] == ['screw']
    with pytest.raises(fx.FastenerError, match='does not go through'):
        fx.install('M4', at=(0, 0, 5), direction=(0, 0, -1), length=4, end=fx.Through(grip=5))


def test_slicer_memory_limit(monkeypatch):
    monkeypatch.delenv('PARTGRIMOIRE_SLICER_MEMORY', raising=False)
    assert familiar.slicer_memory() == familiar.SLICER_MEMORY
    monkeypatch.setenv('PARTGRIMOIRE_SLICER_MEMORY', '8G')
    assert familiar.slicer_memory() == '8g'
    monkeypatch.setenv('PARTGRIMOIRE_SLICER_MEMORY', 'lots')
    with pytest.raises(familiar.FamiliarError, match='PARTGRIMOIRE_SLICER_MEMORY'):
        familiar.slicer_memory()


def test_clip_cover_fits_its_recess():
    from partgrimoire.shell import Clip
    clip = Clip(lugs=((3, 10), (3, 20)), latch=(37, 15))
    plain = Shell(plan([SQUARE]), 20, wall=3, skin=2, cover=Cover(t=3, recess=3, reach=1))
    clipped = Shell(plan([SQUARE]), 20, wall=3, skin=2, cover=Cover(t=3, recess=3, reach=1, clip=clip))
    piece, cover = clipped.solid(), clipped.cover_plate()
    assert piece.volume() < plain.solid().volume()               # the lug slots and the notch
    assert cover.volume() != pytest.approx(plain.cover_plate().volume())
    assert (piece & cover).volume() == pytest.approx(0, abs=1e-3)
