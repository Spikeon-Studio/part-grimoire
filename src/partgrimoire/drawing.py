"""Labels, dimensions, part numbers, and pins on a picture of the renderer. The result is a PNG file."""
import functools
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .figures import Callout, Dimension, FigureError

INK = '#1f2730'
SOFT = '#5a6672'
PAPER = '#ffffff'
BOARD = '#26282c'       # the body of the connector in the pin picture
FREE = '#3d4248'        # a pin with no wire
NUMBER_MM = 3.4         # the radius of a part number on the page of the guide
PAGE_MM = (262, 105)    # the space for the numbered exploded view on that page
SCALE = 2               # the marks are drawn this many times larger, for smooth edges


@functools.lru_cache(maxsize=64)
def font(size, bold=False):
    import matplotlib
    name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    return ImageFont.truetype(str(Path(matplotlib.get_data_path()) / 'fonts' / 'ttf' / name), max(1, round(size)))


def text_color(fill):
    """Black or white: the colour that you can read on the fill colour."""
    r, g, b = (int(fill[i:i + 2], 16) for i in (1, 3, 5))
    return '#15171a' if 0.299 * r + 0.587 * g + 0.114 * b > 140 else '#ffffff'


class Drawing:
    """A picture with marks. The paper gets larger if a mark is outside the picture."""

    def __init__(self, picture):
        self.picture = picture.convert('RGBA')
        self.width, self.height = self.picture.size
        self.box = [0.0, 0.0, float(self.width), float(self.height)]
        self.marks = []

    def _add(self, draw, x0, y0, x1, y1):
        self.marks.append(draw)
        b = self.box
        self.box = [min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1)]

    def line(self, a, b, color=INK, width=2.0):
        def draw(d, _, t):
            d.line([t(a), t(b)], fill=color, width=max(1, round(width * SCALE)))
        self._add(draw, min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))

    def circle(self, c, r, fill=INK, stroke=None, width=0.0):
        def draw(d, _, t):
            (x, y), k = t(c), r * SCALE
            d.ellipse([x - k, y - k, x + k, y + k], fill=fill, outline=stroke, width=round(width * SCALE))
        self._add(draw, c[0] - r, c[1] - r, c[0] + r, c[1] + r)

    def rect(self, x0, y0, x1, y1, fill, radius=0.0):
        def draw(d, _, t):
            d.rounded_rectangle([t((x0, y0)), t((x1, y1))], radius * SCALE, fill=fill)
        self._add(draw, x0, y0, x1, y1)

    def text(self, at, text, size, color=INK, anchor='start', bold=False, halo=False, turn=False):
        """One line of text. `at` is the middle of its left side (start), of its right side (end), or its center
        (middle). `turn` writes the text from the bottom to the top, and `at` is then on the line of the text."""
        length = font(size * SCALE, bold).getlength(text) / SCALE
        ahead = {'start': 0.0, 'middle': length / 2, 'end': length}[anchor]
        half = 0.62 * size

        def draw(d, layer, t):
            face, edge = font(size * SCALE, bold), round(0.16 * size * SCALE) if halo else 0
            x, y = t(at)
            if not turn:
                d.text((x - ahead * SCALE, y), text, font=face, fill=color, anchor='lm', stroke_width=edge,
                       stroke_fill=PAPER)
                return
            tile = Image.new('RGBA', (round((length + size) * SCALE), round(2 * size * SCALE)), (0, 0, 0, 0))
            ImageDraw.Draw(tile).text((size * SCALE / 2, tile.height / 2), text, font=face, fill=color, anchor='lm',
                                      stroke_width=edge, stroke_fill=PAPER)
            tile = tile.rotate(90, expand=True)
            low = y + ahead * SCALE + size * SCALE / 2
            layer.alpha_composite(tile, (round(x - tile.width / 2), round(low - tile.height)))
        x, y = at
        if turn:
            self._add(draw, x - half, y - (length - ahead) - half, x + half, y + ahead + half)
        else:
            self._add(draw, x - ahead - 4, y - half, x - ahead + length + 4, y + half)

    def image(self):
        x0, y0, x1, y1 = (math.floor(self.box[0]), math.floor(self.box[1]), math.ceil(self.box[2]),
                          math.ceil(self.box[3]))
        paper = Image.new('RGBA', (x1 - x0, y1 - y0), PAPER)
        paper.alpha_composite(self.picture, (-x0, -y0))
        layer = Image.new('RGBA', (paper.width * SCALE, paper.height * SCALE), (0, 0, 0, 0))
        pen = ImageDraw.Draw(layer)
        for draw in self.marks:
            draw(pen, layer, lambda p: ((p[0] - x0) * SCALE, (p[1] - y0) * SCALE))
        paper.alpha_composite(layer.resize(paper.size, Image.LANCZOS))
        return paper.convert('RGB')

    def save(self, path):
        self.image().save(path, optimize=True)
        return Path(path)


def spot(view, point):
    return tuple(float(v) for v in view.project([point])[0])


def add_mark(drawing, view, mark, size):
    """Draw a Callout or a Dimension."""
    w, h = view.width, view.height
    if isinstance(mark, Callout):
        tip, (x, y) = spot(view, mark.point), (mark.at[0] * w, mark.at[1] * h)
        side = -1 if mark.anchor == 'start' else 1
        drawing.line((x + side * 0.3 * size, y), tip, PAPER, 6)     # the edge makes the line visible on a dark part
        drawing.line((x + side * 0.3 * size, y), tip)
        drawing.circle(tip, 0.18 * size, INK, PAPER, 2)
        for k, line in enumerate(mark.text.split('\n')):
            drawing.text((x, y + 1.2 * k * size), line, size, anchor=mark.anchor, bold=k == 0, halo=True)
    elif isinstance(mark, Dimension):
        move = np.array([mark.offset[0] * w, mark.offset[1] * h])
        a, b = np.array(spot(view, mark.start)), np.array(spot(view, mark.end))
        p, q = a + move, b + move
        drawing.line(a, p, SOFT, 1.5)
        drawing.line(b, q, SOFT, 1.5)
        drawing.line(p, q, INK, 3)
        long = q - p
        across = np.array([-long[1], long[0]]) / max(np.linalg.norm(long), 1e-9) * 0.25 * size
        for end in (p, q):
            drawing.line(end - across, end + across, INK, 3)
        mid, half = (p + q) / 2, font(size, True).getlength(mark.text) / 2 + 0.3 * size
        drawing.rect(mid[0] - half, mid[1] - 0.65 * size, mid[0] + half, mid[1] + 0.65 * size, PAPER)
        drawing.text(mid, mark.text, size, anchor='middle', bold=True)
    else:
        raise FigureError(f'a mark must be a Callout or a Dimension, not {type(mark).__name__}')


@dataclass(frozen=True)
class Badge:
    """The number of a part in the numbered exploded view. `names` are the items that have this number."""
    number: str
    names: tuple
    fill: str = PAPER
    row: str | None = None      # 'top', 'bottom', or None = automatic


def visible_points(ids, labels):
    """The largest visible area of each name in the object ID picture: {name: (area, xs, ys)}."""
    found = {}
    order = np.argsort(ids, axis=None, kind='stable')
    values = ids.ravel()[order]
    starts = np.flatnonzero(np.r_[True, values[1:] != values[:-1]]) if len(values) else []
    for a, b in zip(starts, [*starts[1:], len(values)]):
        k = int(values[a])
        if not 0 <= k < len(labels):
            continue
        if b - a > found.get(labels[k], (0,))[0]:
            ys, xs = np.unravel_index(order[a:b], ids.shape)
            found[labels[k]] = (int(b - a), xs, ys)
    return found


def spread(xs, gap):
    """Move sorted positions apart, so that there is `gap` or more between two of them. Keep their sequence."""
    xs = list(xs)
    for _ in range(400):
        moved = False
        for i in range(len(xs) - 1):
            lack = gap - (xs[i + 1] - xs[i])
            if lack > 1e-3:
                xs[i], xs[i + 1] = xs[i] - lack / 2, xs[i + 1] + lack / 2
                moved = True
        if not moved:
            break
    return xs


def number_parts(drawing, ids, labels, badges):
    """Put the part numbers in a row above and a row below the picture, and join each one to a visible point of its
    part. If the picture is taller than wide, the rows are columns: "top" is on the left, and "bottom" is on the
    right. Return the badges whose parts the picture does not show."""
    found = visible_points(ids, labels)
    tall = drawing.height > drawing.width
    if tall:        # swap x and y here, and swap them back in at()
        found = {name: (area, ys, xs) for name, (area, xs, ys) in found.items()}
    w, h = (drawing.height, drawing.width) if tall else (drawing.width, drawing.height)

    def at(x, y):
        return (y, x) if tall else (x, y)
    r = max(12.0, NUMBER_MM * max(drawing.width / PAGE_MM[0], drawing.height / PAGE_MM[1]))
    rows, lost, automatic = {'top': [], 'bottom': []}, [], []
    for badge in badges:
        seen = [found[n] for n in badge.names if n in found]
        if not seen:
            lost.append(badge)
            continue
        _, xs, ys = max(seen, key=lambda q: q[0])
        if badge.row:
            rows[badge.row].append((badge, xs, ys))
        else:
            automatic.append((badge, xs, ys))
    automatic.sort(key=lambda q: float(np.median(q[2])))
    half = (len(automatic) + len(rows['bottom']) - len(rows['top']) + 1) // 2
    half = min(max(half, 0), len(automatic))
    rows['top'] += automatic[:half]
    rows['bottom'] += automatic[half:]
    for row, items in rows.items():
        aimed = []
        for badge, xs, ys in items:
            near = ys <= np.percentile(ys, 25) if row == 'top' else ys >= np.percentile(ys, 60)
            cx, cy = np.median(xs[near]), np.median(ys[near])
            k = int(np.argmin((xs - cx) ** 2 + (ys - cy) ** 2))
            aimed.append((float(xs[k]), float(ys[k]), badge))
        aimed.sort(key=lambda q: q[0])
        y = -2.2 * r if row == 'top' else h + 2.2 * r
        for (tx, ty, badge), bx in zip(aimed, spread([q[0] for q in aimed], 2.5 * r)):
            drawing.line(at(bx, y + (r if row == 'top' else -r)), at(tx, ty), INK, r / 17)
            drawing.circle(at(tx, ty), r / 5, INK, PAPER, r / 17)
            drawing.circle(at(bx, y), r, badge.fill, INK if badge.fill == PAPER else badge.fill, r / 11)
            drawing.text(at(bx, y), badge.number, 1.12 * r if len(badge.number) < 3 else 0.8 * r,
                         text_color(badge.fill), 'middle', bold=True)
    return lost


def _bands(values, gap):
    """The number of the band of each value: values that are nearer than `gap` are in the same band."""
    order = np.argsort(values)
    band, bands = 0, np.zeros(len(values), int)
    for a, b in zip(order, order[1:]):
        band += values[b] - values[a] > gap
        bands[b] = band
    return bands


def draw_pins(drawing, view, wiring):
    """Mark the pins with a wire in the picture. Then draw the connector again, larger, below the picture."""
    names = list(wiring.pins)
    at = view.project([wiring.pins[n] for n in names])
    if len(names) > 1:
        apart = np.linalg.norm(at[:, None] - at[None], axis=2) + np.eye(len(names)) * 1e9
        pitch = float(apart.min())
    else:
        pitch = 0.05 * drawing.width
    if pitch < 1:
        raise FigureError('two pins of the wiring are at one point in the picture: change the camera of the wiring')
    rows, columns = _bands(at[:, 1], 0.5 * pitch), _bands(at[:, 0], 0.5 * pitch)
    if rows.max() > 1:
        raise FigureError(f'the camera of the wiring shows the pins in {rows.max() + 1} rows, and it must show 1 or 2')
    wires = {w.pin: w for w in wiring.wires}
    for n, p in zip(names, at):
        if n in wires:
            drawing.circle(p, 0.27 * pitch, wires[n].tincture, PAPER, 0.07 * pitch)
    count = int(columns.max()) + 1
    step = min(max(pitch, 0.06 * drawing.width), 0.8 * drawing.width / count)
    r, size = 0.45 * step, 0.72 * step
    middle = float(at[:, 0].min() + at[:, 0].max()) / 2
    middle = min(max(middle, count * step / 2), drawing.width - count * step / 2)
    left = middle - (count - 1) * step / 2
    longest = max(font(size, True).getlength(wires[n].label or wires[n].name)
                  for n in wires if rows[names.index(n)] == 0) if any(rows[names.index(n)] == 0 for n in wires) else 0
    # a pin with a long name gets a high mark with turned text, because the name is too wide for a circle
    turned = max(font(0.52 * step, True).getlength(str(n)) for n in names) > 1.7 * r
    text = (0.62 if turned else 0.52) * step
    half = max(font(text, True).getlength(str(n)) for n in names) / 2 + 0.3 * step if turned else r
    top = drawing.height + longest + half + 1.15 * step
    y = [top, top + 2 * half + 0.18 * step][:int(rows.max()) + 1]
    drawing.rect(left - 0.7 * step, y[0] - half - 0.25 * step, left + (count - 0.3) * step, y[-1] + half + 0.25 * step, BOARD,
                 0.18 * step)
    for n, row, column in zip(names, rows, columns):
        x, wire = left + column * step, wires.get(n)
        fill = wire.tincture if wire else FREE
        if turned:
            for inset, color in ((0, PAPER), (0.07 * step, fill)) if wire else ((0, fill),):
                k = r - inset
                drawing.rect(x - k, y[row] - half + inset, x + k, y[row] + half - inset, color, 0.6 * k)
        else:
            drawing.circle((x, y[row]), r, fill, PAPER if wire else None, 0.07 * step if wire else 0)
        drawing.text((x, y[row]), str(n), text, text_color(fill) if wire else '#9aa0a6', 'middle', bold=True, turn=turned)
        if wire:
            up = row == 0
            drawing.text((x, y[0] - half - 0.5 * step if up else y[-1] + half + 0.5 * step), wire.label or wire.name, size,
                         anchor='start' if up else 'end', bold=True, turn=True)
