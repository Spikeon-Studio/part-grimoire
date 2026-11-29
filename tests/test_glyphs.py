import ezdxf
import pytest
from badcad import conic, cube, cylinder, set_engine

from partgrimoire import glyphs


def read(path):
    doc = ezdxf.readfile(path)
    out = {}
    for e in doc.modelspace().query('LWPOLYLINE'):
        assert e.closed
        out.setdefault(e.dxf.layer, []).append([tuple(p[:2]) for p in e.get_points()])
    return doc, out


def extent(loops):
    xs = [x for loop in loops for x, _ in loop]
    ys = [y for loop in loops for _, y in loop]
    return min(xs), min(ys), max(xs), max(ys)


@pytest.mark.parametrize('engine', ['manifold', 'occt'])
def test_a_plate_with_a_hole_has_two_loops_on_each_layer(tmp_path, engine):
    set_engine(engine)
    plate = cube(30, 20, 4).move(z=7) - cylinder(h=4, d=6).move(15, 10, 7)
    path, counts = glyphs.draw(plate, tmp_path / 'plate.dxf')
    doc, layers = read(path)
    assert counts == {'SHADOW': 2, 'BED': 2}
    assert set(layers) == {'SHADOW', 'BED'}
    assert extent(layers['SHADOW']) == pytest.approx((0, 0, 30, 20), abs=1e-6)
    assert extent(layers['BED']) == pytest.approx((0, 0, 30, 20), abs=1e-6)
    assert doc.units == ezdxf.units.MM


def test_the_bed_layer_is_the_first_layer_not_the_shadow(tmp_path):
    cone = conic(h=10, d1=10, d2=30)
    _, layers = read(glyphs.draw(cone, tmp_path / 'cone.dxf')[0])
    s = extent(layers['SHADOW'])
    b = extent(layers['BED'])
    assert s[2] - s[0] == pytest.approx(30, abs=0.2)
    assert b[2] - b[0] == pytest.approx(10 + 20 * glyphs.BED_LIFT / 10, abs=0.2)
