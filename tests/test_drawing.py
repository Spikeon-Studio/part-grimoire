import numpy as np
import pytest
from PIL import Image

from partgrimoire import drawing, scrying
from partgrimoire.figures import Callout, Dimension, FigureError, Wire, Wiring


def blank(w=400, h=200, color='#ffffff'):
    return drawing.Drawing(Image.new('RGB', (w, h), color))


def near(image, xy, color, tol=40):
    want = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return all(abs(a - b) <= tol for a, b in zip(image.getpixel(xy), want))


def test_a_mark_outside_the_picture_makes_the_paper_larger():
    d = blank()
    assert d.image().size == (400, 200)
    d.circle((-30, 100), 10, '#ff0000')
    im = d.image()
    assert im.size == (440, 200) and near(im, (10, 100), '#ff0000')
    d.text((390, 100), 'a long label', 20)
    assert d.image().width > 480


def test_turned_text_goes_up_from_its_point():
    d = blank()
    d.text((200, 150), 'HELLO', 20, '#000000', turn=True)
    ys, xs = np.nonzero(np.asarray(d.image().convert('L')) < 128)
    assert 190 <= xs.min() and xs.max() <= 210 and ys.max() <= 152 and ys.min() < 100


def test_the_text_colour_is_readable():
    assert drawing.text_color('#efc51c') == '#15171a' and drawing.text_color('#26282c') == '#ffffff'


def test_spread_keeps_the_sequence_and_the_gap():
    xs = drawing.spread([10, 11, 12, 100], 20)
    assert xs == sorted(xs) and min(np.diff(xs)) >= 20 - 0.01 and xs[3] == 100


def test_each_number_gets_a_line_to_its_part_and_a_hidden_part_is_reported():
    ids = np.full((200, 400), -1)
    ids[80:120, 20:60], ids[80:120, 300:380], ids[10:12, 10:12] = 0, 1, 2
    d = blank()
    badges = [drawing.Badge('1', ('a',), '#000000', 'top'), drawing.Badge('A', ('b', 'c'), '#e8590c', 'bottom'),
              drawing.Badge('2', ('hidden',))]
    lost = drawing.number_parts(d, ids, ['a', 'b', 'c', 'hidden'], badges)
    assert [b.number for b in lost] == ['2']
    im = d.image()
    assert im.height > 260
    red = np.all(np.abs(np.asarray(im).astype(int) - (0xe8, 0x59, 0x0c)) < 12, axis=2)
    ys, xs = np.nonzero(red)
    assert ys.min() > 200 and 280 < xs.mean() < 400     # the letter is below the picture and near "b"


def test_a_tall_picture_has_its_numbers_at_the_sides():
    ids = np.full((400, 200), -1)
    ids[20:60, 80:120], ids[300:380, 80:120] = 0, 1
    d = blank(200, 400)
    assert drawing.number_parts(d, ids, ['a', 'b'], [drawing.Badge('1', ('a',), '#cc0000', 'top'),
                                                     drawing.Badge('2', ('b',), '#0000cc', 'bottom')]) == []
    im = np.asarray(d.image()).astype(int)
    assert im.shape[0] == 400 and im.shape[1] > 260
    for color, side, low, high in (((204, 0, 0), 0, 0, 100), ((0, 0, 204), 1, 280, 400)):
        ys, xs = np.nonzero(np.all(np.abs(im - color) < 12, axis=2))
        assert (xs.mean() > im.shape[1] / 2) == side and low < ys.mean() < high


def view(w=400):
    return scrying.View(np.array([[0, 0, 0], [40, 20, 0]], float), (0, 90), w, 0.0, False)


def test_a_callout_and_a_dimension():
    v, d = view(), blank(400, 200)
    drawing.add_mark(d, v, Callout((20, 10, 0), 'Hole\nsecond line', (1.1, 0.5)), 16)
    drawing.add_mark(d, v, Dimension((0, 0, 0), (40, 0, 0), '40 mm', (0, 0.3)), 16)
    im = d.image()
    assert im.width > 500 and im.height > 230
    with pytest.raises(FigureError, match='must be a Callout'):
        drawing.add_mark(d, v, 'text', 16)
    with pytest.raises(FigureError, match='anchor'):
        Callout((0, 0, 0), 'x', (0, 0), 'middle')


def header(columns=20, rows=2):
    return {1 + rows * c + r: (2.54 * c, -2.54 * r, 0.0) for c in range(columns) for r in range(rows)}


def pin_view(pins):
    p = np.array([*pins.values(), (-10, 15, 0), (60, -15, 0)], float)
    v = scrying.View(p, (0, 90), 1500, 0.03, False)
    return v, blank(v.width, v.height)


def test_the_pin_picture_shows_the_used_pins_with_the_colour_of_the_wire():
    pins = header()
    v, d = pin_view(pins)
    drawing.draw_pins(d, v, Wiring([Wire('VCC', 1, tincture='#cf2a27'), Wire('GND', 40, tincture='#26282c')], pins))
    im = d.image()
    assert im.height > v.height + 100
    x, y = drawing.spot(v, pins[1])
    assert near(im, (round(x - min(0, d.box[0])), round(y)), '#cf2a27')


def test_a_long_pin_name_gets_a_high_mark():
    heights = []
    for names in (('1', '2'), ('3V3', 'D15')):
        pins = {n: (2.54 * k, 0, 0) for k, n in enumerate(names)}
        v, d = pin_view(pins)
        drawing.draw_pins(d, v, Wiring([Wire('VCC', names[0], tincture='#cf2a27')], pins))
        heights.append(d.image().height)
    assert heights[1] > heights[0]


def test_the_pin_picture_needs_a_camera_that_shows_one_or_two_rows():
    for pins, message in ((header(4, 3), '3 rows'), ({1: (0, 0, 0), 2: (0, 0, 5)}, 'one point')):
        v, d = pin_view(pins)
        with pytest.raises(FigureError, match=message):
            drawing.draw_pins(d, v, Wiring([Wire('VCC', 1)], pins))
    v, d = pin_view(header(6, 1))
    drawing.draw_pins(d, v, Wiring([Wire('VCC', 3)], header(6, 1)))
