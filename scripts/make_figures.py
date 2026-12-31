"""Makes the figures of the docs (docs/assets/figures/) from real casts of the example chapters.

Run: python scripts/make_figures.py [figure ...]
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from partgrimoire import cast as C  # noqa: E402
from partgrimoire import familiar, glyphs, hardware, reagents, visions  # noqa: E402
from partgrimoire import rubric as R  # noqa: E402
from partgrimoire import scrying as S  # noqa: E402
from partgrimoire.ritual import Scene, SceneObject  # noqa: E402

OUT = ROOT / 'docs' / 'assets' / 'figures'
CLIP = ROOT / 'examples' / 'cable-clip'
DEMO = ROOT / 'examples' / 'demo'
FONTS = Path(matplotlib.get_data_path()) / 'fonts' / 'ttf'
MONO = str(FONTS / 'DejaVuSansMono.ttf')
MONO_BOLD = str(FONTS / 'DejaVuSansMono-Bold.ttf')
CARD = (247, 243, 234)
INK = (59, 42, 23)
RIM = (170, 116, 40)
TERM_BG = (30, 31, 34)
TERM_FG = (214, 214, 214)
WIDTH = 960
WORK = Path(tempfile.mkdtemp(prefix='grimoire-figures-'))
FIGURES = {}


def figure(fn):
    FIGURES[fn.__name__.replace('_', '-')] = fn
    return fn


def font(size, bold=False):
    return ImageFont.truetype(MONO_BOLD if bold else MONO, size)


def save(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    img = img.convert('RGB')
    img.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(
        OUT / f'{name}.png', optimize=True)
    print(f'  {name}.png  {img.width}x{img.height}')


def checker(size, step=12):
    img = Image.new('RGB', size, (255, 255, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, size[1], step):
        for x in range(0, size[0], step):
            if (x // step + y // step) % 2:
                d.rectangle([x, y, x + step - 1, y + step - 1], fill=(226, 226, 226))
    return img


def panels(name, cells, cols=None, cell_h=None, label_size=15, frame=False):
    cols = cols or len(cells)
    rows = math.ceil(len(cells) / cols)
    pad, gap, label_h = 14, 10, label_size + 14
    cw = (WIDTH - 2 * pad - (cols - 1) * gap) // cols
    fitted = []
    for img, _ in cells:
        k = min((cw - 8) / img.width, (cell_h or 10 ** 6) / img.height)
        fitted.append(img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS))
    ch = cell_h or max(f.height for f in fitted)
    lines = max(len(label.split('\n')) for _, label in cells)
    height = 2 * pad + rows * (ch + label_h * lines) + (rows - 1) * gap
    sheet = Image.new('RGB', (WIDTH, height), CARD)
    d = ImageDraw.Draw(sheet)
    f = font(label_size)
    for k, (img, (_, label)) in enumerate(zip(fitted, cells)):
        r, c = divmod(k, cols)
        x0 = pad + c * (cw + gap)
        y0 = pad + r * (ch + label_h * lines + gap)
        x = x0 + (cw - img.width) // 2
        y = y0 + (ch - img.height) // 2
        if frame:
            d.rectangle([x - 1, y - 1, x + img.width, y + img.height], outline=(190, 180, 160))
        sheet.paste(img, (x, y), img if img.mode == 'RGBA' else None)
        for n, line in enumerate(label.split('\n')):
            tw = d.textlength(line, font=f)
            d.text((x0 + (cw - tw) / 2, y0 + ch + 6 + n * label_h), line, font=f, fill=INK if n == 0 else RIM)
    save(sheet, name)
    return sheet


def terminal(name, text, title='part-grimoire', max_lines=34, width=100):
    lines = text.rstrip('\n').split('\n')
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1] + ['…']
    lines = [ln if len(ln) <= width else ln[:width - 1] + '…' for ln in lines]
    f, fb = font(15), font(15, True)
    lh, pad, bar = 21, 18, 34
    w = WIDTH
    h = bar + 2 * pad + lh * len(lines)
    img = Image.new('RGB', (w, h), TERM_BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, bar], fill=(46, 47, 51))
    for k, color in enumerate(((237, 106, 94), (245, 191, 79), (98, 197, 84))):
        d.ellipse([14 + k * 20, 11, 26 + k * 20, 23], fill=color)
    tw = d.textlength(title, font=f)
    d.text(((w - tw) / 2, 8), title, font=f, fill=(170, 170, 170))
    tags = {'ok': (98, 197, 84), 'warn': (245, 191, 79), 'FAIL': (237, 106, 94)}
    for n, line in enumerate(lines):
        y = bar + pad + n * lh
        if line.startswith('$ '):
            d.text((pad, y), '$', font=fb, fill=RIM)
            d.text((pad + 2 * d.textlength(' ', font=f), y), line[2:], font=fb, fill=(240, 220, 170))
            continue
        m = re.match(r'^(\s*\[)(ok|warn|FAIL)(\s*\])(.*)$', line)
        if m:
            x = pad
            for part, color in ((m[1], TERM_FG), (m[2], tags[m[2]]), (m[3], TERM_FG), (m[4], TERM_FG)):
                d.text((x, y), part, font=f, fill=color)
                x += d.textlength(part, font=f)
            continue
        bad = re.search(r'error|Error|cannot|unknown|must|FAIL', line)
        d.text((pad, y), line, font=f, fill=(237, 140, 130) if bad else TERM_FG)
    save(img, name)


def run(*args, cwd=WORK, show=None):
    env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'), COLUMNS='88')
    p = subprocess.run([sys.executable, '-m', 'partgrimoire', *args], cwd=cwd, env=env, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.stdout.replace(str(WORK) + '/', '').replace(str(WORK), '.').replace(str(ROOT) + '/', '')
    out = out.replace(str(Path.home()), '~')
    return f'$ part-grimoire {" ".join(show or args)}\n{out}'


def load(path, aspect=None):
    rb = R.load(path)
    mod = C.read_incantation(rb)
    aspect = aspect if aspect is not None else rb.each_aspect()[0]
    talismans = C.make_talismans(mod, rb, aspect)
    return rb, mod, talismans, C.make_ritual(mod, rb, talismans, aspect)


def shot(scene, camera, size=700, style=None, zoom=1.0, center=None, frame=None, renderer='auto', square=False):
    style = style or S.Style()
    view = S.View(S.scene_points(frame or [scene]), camera, size, style.margin, square, zoom, center)
    path = WORK / 'shot.png'
    S.render(scene, path, view, renderer, style)
    return Image.open(path).copy()


def clip(cable=8):
    return load(CLIP, {'cable': cable})


def rites(ritual, e):
    return {s.key: s for s in ritual.rite_scenes(lambda key: e)}


def recolor(scene, colors):
    objs = [SceneObject(o.label, o.solid, colors.get(o.label, o.tincture)) for o in scene.objects]
    return Scene(scene.key, scene.title, scene.camera, objs, scene.lines, scene.focus)


CAM = (-35, 28)
LOW = (-35, -30)


@figure
def camera_azimuth():
    _, _, _, r = clip()
    bound = r.bound()
    cells = [(shot(bound, (az, 28), 500), f'camera = [{az}, 28]') for az in (-90, -35, 0, 35, 90, 180)]
    panels('camera-azimuth', cells, cols=3, cell_h=250)


@figure
def camera_elevation():
    _, _, _, r = clip()
    bound = r.bound()
    cells = [(shot(bound, (-35, el), 500), f'camera = [-35, {el}]') for el in (80, 28, 0, -40)]
    panels('camera-elevation', cells, cols=4)


@figure
def zoom_center():
    rb, _, _, r = clip()
    latch = rites(r, C.explode_distance(rb, r))['latch']
    screw = next(i for i in r.items if i.kind == 'reagent' and 'screw' in i.name)
    head = [round(float(v), 1) for v in screw.seat + screw.direction * 2.0 * C.explode_distance(rb, r)]
    cells = [(shot(latch, CAM, 600), 'zoom = 1'),
             (shot(latch, CAM, 600, zoom=2), 'zoom = 2'),
             (shot(latch, CAM, 600, zoom=2.5, center=head), f'zoom = 2.5\ncenter = {head}')]
    panels('zoom-center', cells, cell_h=300)


@figure
def explode():
    _, _, _, r = clip()
    frame = [r.unveiling(32)]
    cells = [(shot(r.unveiling(e), CAM, 600, frame=frame), f'explode = {e}') for e in (8, 16, 32)]
    panels('explode', cells, cell_h=520)


@figure
def margin():
    _, _, _, r = clip()
    bound = r.bound()
    cells = [(shot(bound, CAM, 400, S.Style(margin=m, background='#ffffff'), square=True), f'margin = {m}')
             for m in (0.0, 0.06, 0.2)]
    panels('margin', cells, frame=True)


@figure
def supersample():
    cells = []
    for ss in (1, 2, 4):
        img = head_close(S.Style(supersample=ss, background='#ffffff'), size=220)
        cells.append((img.resize((img.width * 3, img.height * 3), Image.NEAREST), f'supersample = {ss}'))
    panels('supersample', cells, frame=True, cell_h=300)


@figure
def background():
    _, _, _, r = clip()
    bound = r.bound()
    clear = shot(bound, CAM, 400)
    shown = checker(clear.size)
    shown.paste(clear, (0, 0), clear)
    cells = [(shown, 'background = "transparent"'),
             (shot(bound, CAM, 400, S.Style(background='#ffffff')), 'background = "#ffffff"'),
             (shot(bound, CAM, 400, S.Style(background='#20242b', edge_color='#0e0f12')),
              'background = "#20242b"')]
    panels('background', cells, frame=True)


@figure
def edge_color():
    _, _, _, r = clip()
    bound = r.bound()
    cells = [(shot(bound, CAM, 400, S.Style(edge_color=c)), f'edge_color = "{c}"')
             for c in ('#2b2b2b', '#8a4b12', '#d8d8d8')]
    panels('edge-color', cells)


@figure
def crease_angle():
    cells = [(head_close(S.Style(crease_angle=a)), f'crease_angle = {a:g}') for a in (1, 35, 95)]
    panels('crease-angle', cells, cell_h=300)


def head_close(style, size=700):
    _, _, _, r = clip()
    screw = next(i for i in r.items if i.kind == 'reagent' and 'screw' in i.name)
    return shot(r.bound(), CAM, size, style, zoom=4.0, center=list(screw.seat + np.array([0, 0, 1.0])))


def latch_close(style):
    rb, _, _, r = clip()
    latch = rites(r, 30.0)['latch']
    screw = next(i for i in r.items if i.kind == 'reagent' and 'screw' in i.name)
    return shot(latch, CAM, 700, style, zoom=1.6, center=list(screw.seat + np.array([0, 0, 36.0])))


@figure
def lines():
    cells = [(latch_close(S.Style(lines=True)), 'lines = true'), (latch_close(S.Style(lines=False)), 'lines = false')]
    panels('lines', cells, cell_h=330)


@figure
def line_style():
    cells = [(latch_close(S.Style(line_width=1)), 'line_width = 1'),
             (latch_close(S.Style(line_width=4)), 'line_width = 4'),
             (latch_close(S.Style(line_width=4, line_color='#b0412e')), 'line_width = 4\nline_color = "#b0412e"')]
    panels('line-style', cells, cell_h=300)


@figure
def dash():
    cells = [(latch_close(S.Style(line_width=3, dash=d)), f'dash = {json.dumps(list(d))}')
             for d in ((14.0, 4.0, 2.0, 4.0), (8.0, 8.0), (3.0, 5.0))]
    panels('dash', cells, cell_h=300)


@figure
def renderer():
    _, _, _, r = clip()
    bound = r.bound()
    cells = []
    for name in ('gl', 'soft'):
        t = time.perf_counter()
        img = shot(bound, CAM, 500, renderer=name)
        cells.append((img, f'renderer = "{name}"\n{time.perf_counter() - t:.2f} s'))
    panels('renderer', cells, cell_h=330)


@figure
def auto_fit():
    rb, _, _, r = clip()
    latch = rites(r, C.explode_distance(rb, r))['latch']
    best = visions.fit(latch, LOW, 0.06)[0][1]
    cells = [(shot(latch, LOW, 600), f'auto = "off"\ncamera = {list(LOW)}'),
             (shot(latch, best, 600), f'auto = "fit"\ncamera = {[round(v) for v in best]}')]
    panels('auto-fit', cells, cell_h=360)


@figure
def fit_candidates():
    rb, _, _, r = clip()
    latch = rites(r, C.explode_distance(rb, r))['latch']
    ranked = visions.fit(latch, LOW, 0.06)
    picks = ranked[:4] + ranked[len(ranked) // 2:len(ranked) // 2 + 2] + ranked[-2:]
    cells = []
    for k, (value, cam, detail) in enumerate(picks):
        img = shot(latch, cam, 360, S.Style(background='#ffffff'), square=True)
        if k == 0:
            ImageDraw.Draw(img).rectangle([0, 0, img.width - 1, img.height - 1], outline=RIM, width=8)
        cells.append((img, f'{[round(v) for v in cam]}\nscore {value:.2f}'))
    panels('fit-candidates', cells, cols=4)


@figure
def fit_ids():
    rb, _, _, r = clip()
    latch = rites(r, C.explode_distance(rb, r))['latch']
    palette = np.array([(200, 200, 200), (210, 105, 30), (74, 125, 196), (98, 160, 80), (170, 80, 160)], np.uint8)
    cells = []
    best = visions.fit(latch, LOW, 0.06)[0][1]
    for cam, label in ((LOW, f'camera = {list(LOW)}'), (best, f'camera = {[round(v) for v in best]}')):
        view = S.View(S.scene_points([latch]), cam, 420, 0.06)
        ids, _ = S.object_ids(latch, view)
        rgb = np.full(ids.shape + (3,), 255, np.uint8)
        rgb[ids >= 0] = palette[ids[ids >= 0] % len(palette)]
        cells.append((Image.fromarray(rgb), label))
    panels('fit-ids', cells, frame=True, cell_h=320)


@figure
def views():
    rb, _, talismans, r = clip()
    e = C.explode_distance(rb, r)
    latch = S.one('latch', talismans['latch'], rb.tincture('latch'), None)
    cells = [(shot(r.bound(), (-35, 15), 420, square=True), 'sigil\nthumbnail.png'),
             (shot(latch, (-35, 30), 420, square=True), 'illumination\nparts/latch.png'),
             (shot(rites(r, e)['latch'], (-35, 15), 420), 'rite\nrites/02-latch.png'),
             (shot(r.unveiling(e), (-35, 30), 420), 'unveiling\nexploded.png')]
    panels('views', cells, cols=4, label_size=13, cell_h=300)


@figure
def tinctures():
    _, _, _, r = clip()
    bound = r.bound()
    sets = [({}, 'default = "#8f9296"\nlatch = "#d2691e"'),
            ({'base': '#3d6fa8', 'latch': '#3d6fa8'}, 'default = "#3d6fa8"'),
            ({'base': '#ece6d6', 'latch': '#5a9e4b'}, 'default = "#ece6d6"\nlatch = "#5a9e4b"')]
    cells = [(shot(recolor(bound, colors), CAM, 400), label) for colors, label in sets]
    panels('tinctures', cells)


def screw_item(r):
    return next(i for i in r.items if i.kind == 'reagent' and 'screw' in i.name)


@figure
def aspects():
    cells = []
    for cable in (4, 6, 8):
        _, _, _, r = clip(cable)
        cells.append((shot(r.bound(), (-20, 15), 420, square=True), f'cable = {cable}\ncable-clip--cable-{cable}'))
    panels('aspects', cells)


@figure
def talismans():
    rb, _, t, r = load(DEMO)
    cells = [(shot(S.one(n, s, rb.tincture(n), None), CAM, 420, square=True), f'talismans()["{n}"]')
             for n, s in t.items()]
    panels('talismans', cells, cell_h=300)


@figure
def demo_ritual():
    rb, _, _, r = load(DEMO)
    e = C.explode_distance(rb, r)
    cells = [(shot(r.bound(), (-40, 35), 420, square=True), 'the bound form'),
             (shot(rites(r, e)['screws'], (-40, 35), 420), 'rite "screws"')]
    panels('demo-ritual', cells, cell_h=360)


@figure
def explode_multiple():
    scenes = {}
    for k in (0.4, 0.8, 1.6):
        rb, _, _, r = clip()
        next(i for i in r.items if i.name == 'latch').explode = k
        scenes[k] = rites(r, 10.0)['latch']
    cells = [(shot(sc, CAM, 500, frame=[scenes[1.6]]), f'talisman("latch", ..., explode={k})')
             for k, sc in scenes.items()]
    panels('explode-multiple', cells, cell_h=380, label_size=13)


@figure
def direction():
    cells = []
    for d in ((0, 0, 1), (0, -1, 1), (1, 0, 0)):
        rb, _, _, r = clip()
        item = next(i for i in r.items if i.name == 'latch')
        item.direction = np.array(d, float) / np.linalg.norm(d)
        cells.append((shot(rites(r, 14.0)['latch'], CAM, 500), f'direction={d}'))
    panels('direction', cells, cell_h=340)


@figure
def phantom():
    from partgrimoire import Ritual
    from badcad import cylinder
    rb = R.load(CLIP)
    mod = C.read_incantation(rb)
    cable = 8
    t = C.make_talismans(mod, rb, {'cable': cable})
    z = mod.BASE_H + cable / 2 + 0.2
    wire = cylinder(h=50, d=cable).rotate(x=90).move(y=25, z=z)
    cells = []
    for ghost in (False, True):
        r = mod.ritual(t, cable=cable)
        if ghost:
            r.talisman('cable', wire, tincture='#2f3338', phantom=True)
        r = C.make_ritual(type('M', (), {'ritual': staticmethod(lambda talismans, **a: r)}), rb, t, {'cable': cable})
        cells.append((shot(r.bound(), (-60, 20), 460, square=True),
                      'phantom=True: the cable' if ghost else 'no phantom'))
    panels('phantom', cells, cell_h=340)


@figure
def kinds():
    specs = {'screw': {'d': 3, 'length': 12}, 'bolt': {'d': 3, 'length': 12}, 'nut': {'d': 3},
             'insert': {'d': 4, 'length': 5}, 'washer': {'d': 3}, 'magnet': {'d': 6, 'h': 3},
             'rod': {'d': 3, 'length': 24}, 'pad': {'d': 10, 't': 2}}
    cells = []
    for name, spec in specs.items():
        solid, color = hardware.model(name, {'kind': name, **spec})
        dims = ', '.join(f'{k} = {v}' for k, v in spec.items())
        cells.append((shot(S.one(name, solid, color, None), (-35, 25), 360, square=True),
                      f'kind = "{name}"\n{dims}'))
    panels('kinds', cells, cols=4, label_size=13)


@figure
def fastener_kinds():
    specs = {'machine_screw': {'size': '"M3"', 'length': 12}, 'hex_nut': {'size': '"M3"'},
             'square_nut': {'size': '"M3"'}, 'flat_washer': {'size': '"M3"'}, 'heat_set_insert': {'size': '"M3"'}}
    cells = []
    for name, spec in specs.items():
        solid, color = hardware.model(name, {'kind': name, **{k: str(v).strip('"') if k == 'size' else v
                                                               for k, v in spec.items()}})
        dims = ', '.join(f'{k} = {v}' for k, v in spec.items())
        cells.append((shot(S.one(name, solid, color, None), (-35, 25), 360, square=True),
                      f'kind = "{name}"\n{dims}'))
    panels('fastener-kinds', cells, cols=5, label_size=12)


def _screw_cells(options, camera=(-35, 25), size=300):
    from partgrimoire import fasteners as fx
    solids = [fx.screw('M5', 16, **kw) for kw, _ in options]
    frame = [S.one('f', s, hardware.STEEL, None) for s in solids]
    return [(shot(S.one('s', s, hardware.STEEL, None), camera, size, frame=frame), label)
            for s, (_, label) in zip(solids, options)]


@figure
def screw_heads():
    panels('screw-heads', _screw_cells([({'head': h}, f'head="{h}"') for h in
                                        ('socket', 'short_socket', 'button', 'countersunk', 'grub')]),
           cols=5, label_size=12)


@figure
def screw_bits():
    from badcad import cube
    from partgrimoire import fasteners as fx
    cells = []
    for bit in fx.BITS:
        top = fx.screw('M5', 10, head='button', bit=bit) & cube(30, 30, 30, center=True).move(z=15)
        cells.append((shot(S.one('s', top, hardware.STEEL, None), (0, 89), 300, square=True), f'bit="{bit}"'))
    panels('screw-bits', cells, cols=5, label_size=12)


@figure
def screw_shanks():
    panels('screw-shanks', _screw_cells([
        ({}, 'tip="flat"\nthread="coarse"'), ({'tip': 'self_tapping'}, 'tip="self_tapping"\n '),
        ({'thread': 'fine'}, 'thread="fine"\n '), ({'thread_length': 8}, 'thread_length=8\n ')], camera=(-35, 5)),
        cols=4, label_size=12)


def fastener_section(fastener, pieces, trapped_only=False):
    """The pieces cut by the fasteners and cut in half at y = 0, with the reagents of the fasteners."""
    from badcad import cube
    from partgrimoire import Ritual
    items = fastener if isinstance(fastener, list) else [fastener]
    half = cube(100, 50, 100, center=True).move(y=25)
    objects = []
    for k, (solid, color) in enumerate(pieces):
        for item in items:
            solid -= item.cut()
        objects.append(SceneObject(f'piece{k}', solid & half, color))
    r = Ritual()
    for item in items:
        r.fastener(item)
    objects += [SceneObject(i.name, i.solid, i.tincture) for i in r.resolve({}).items
                if i.printing or not trapped_only]
    return Scene('section', '', None, objects, [], list(range(len(objects))))


@figure
def entrapped():
    from badcad import cube
    from partgrimoire import fasteners as fx
    top_c, low_c = '#3d7ab8', '#8f9296'
    block = [(cube(16, 16, 12, center=True).move(z=6), low_c)]
    cases = [
        (fx.install(3, (0, 0, 12), (0, 0, -1), 10, fx.SquareNut(entrapped=True)), block,
         'SquareNut(entrapped=True)\nflat'),
        (fx.install(3, (0, -11, 6), (0, 1, 0), 12, fx.HexNut(entrapped=True), spin=30), block,
         'HexNut(entrapped=True)\non its side: a flat roof'),
        (fx.install_magnet('6x3', (0, 0, 12), (0, 0, -1), mount='entrapped', recess=1.5), block,
         'install_magnet(mount=\n"entrapped", recess=1.5)'),
        ([fx.install_magnet('6x3', (0, 0, 8), (0, 0, -1)), fx.install_magnet('6x3', (0, 0, 8), (0, 0, 1), flip=True)],
         [(cube(16, 16, 4, center=True).move(z=10), top_c), (cube(16, 16, 8, center=True).move(z=4), low_c)],
         'two press-fit magnets\nflip=True on the top one'),
    ]
    scenes = [fastener_section(f, pieces, trapped_only=k < 2) for k, (f, pieces, _) in enumerate(cases)]
    cells = [(shot(scene, (-15, 12), 420, frame=scenes), label) for scene, (_, _, label) in zip(scenes, cases)]
    panels('entrapped', cells, cols=4, label_size=12)


@figure
def magnet_holes():
    from badcad import cube
    from partgrimoire import fasteners as fx
    flat = cube(20, 20, 6, center=True).move(z=3) - fx.install_magnet('10x3', (0, 0, 6), (0, 0, -1)).cut()
    side = cube(20, 6, 20, center=True).move(y=3, z=10) - fx.install_magnet('10x3', (0, 0, 10), (0, 1, 0)).cut()
    color = '#8f9296'
    cells = [(shot(S.one('flat', flat, color, None), (0, 89), 420, square=True),
              'press_fit, flat\ncrush ribs and a chamfer'),
             (shot(S.one('side', side, color, None), (0, 0), 420, square=True),
              'press_fit, on its side\na pointed top: no support')]
    panels('magnet-holes', cells, cols=2, label_size=13)


@figure
def pause_step():
    from badcad import cube
    from partgrimoire import fasteners as fx
    items = [fx.install(3, (-8, 0, 16), (0, 0, -1), 12, fx.HexNut(entrapped=True)),
             fx.install_magnet('6x3', (8, 0, 0), (0, 0, 1), mount='entrapped', recess=1)]
    base = cube(30, 20, 16, center=True).move(z=8)
    for item in items:
        base -= item.cut()
    talismans = {'base': base}
    plan, _ = fx.pause_plan(talismans, items)
    colors = type('Colors', (), {'tincture': staticmethod(lambda name: '#8f9296')})
    cells = [(shot(C.printing_scene(colors, talismans, step, 10.0), C.PRINTING_CAMERA, 460),
              f'Pause {n}: base at {step["z"]:g} mm\nPut in: {", ".join(step["items"])}')
             for n, step in enumerate(C.printing_steps(talismans, plan, (0.2, 0.2)), start=1)]
    panels('pause-step', cells, cols=2, label_size=13)


@figure
def fastener_ends():
    from badcad import cube
    from partgrimoire import fasteners as fx
    top_c, low_c = '#3d7ab8', '#8f9296'

    def plates(top, low):
        return [(cube(16, 16, top, center=True).move(z=15 - top / 2), top_c),
                (cube(16, 16, low, center=True).move(z=15 - top - low / 2), low_c)]
    cases = [
        (fx.install(3, (0, 0, 15), (0, 0, -1), 12, fx.Threaded(grip=4), recess=2), plates(6, 10),
         'Threaded(grip=4)\nrecess=2'),
        (fx.install(3, (0, 0, 15), (0, 0, -1), 10, fx.HeatSetInsert(grip=3), washer=True), plates(3, 10),
         'HeatSetInsert(grip=3)\nwasher=True'),
        (fx.install(3, (0, 0, 15), (0, 0, -1), 12, fx.HeatSetInsert('back', recess=0)), plates(4, 8),
         'HeatSetInsert("back")\n '),
        (fx.install(3, (0, 0, 15), (0, 0, -1), 12, fx.HexNut(recess=2), head='countersunk'), plates(4, 10),
         'HexNut(recess=2)\nhead="countersunk"'),
        (fx.install(3, (0, 0, 15), (0, 0, -1), 12, fx.SquareNut(recess=1), head='button'), plates(4, 9),
         'SquareNut(recess=1)\nhead="button"'),
    ]
    scenes = [fastener_section(f, pieces) for f, pieces, _ in cases]
    cells = [(shot(scene, (-15, 12), 420, frame=scenes), label) for scene, (_, _, label) in zip(scenes, cases)]
    panels('fastener-ends', cells, cols=5, label_size=12)


@figure
def screw_length():
    cells = []
    frame = None
    for length in (8, 12, 20):
        solid, color = hardware.model('s', {'kind': 'screw', 'd': 3, 'length': length})
        scene = S.one('s', solid, color, None)
        frame = frame or [S.one('f', hardware.model('f', {'kind': 'screw', 'd': 3, 'length': 20})[0], color, None)]
        cells.append((shot(scene, (-35, 10), 400, frame=frame), f'length = {length}'))
    panels('screw-length', cells, cell_h=320)


@figure
def seat_axis():
    _, _, _, r = clip()
    bound = r.bound()
    cam = (-35, 8)
    view = S.View(S.scene_points([bound]), cam, 700, 0.3)
    path = WORK / 'shot.png'
    S.render(bound, path, view)
    img = Image.open(path).convert('RGBA')
    d = ImageDraw.Draw(img)
    f = font(16)
    for item in (i for i in r.items if i.kind == 'reagent'):
        a = view.project([item.seat])[0]
        b = view.project([item.seat + item.axis * 10])[0]
        d.line([tuple(a), tuple(b)], fill=RIM, width=4)
        ux, uy = (b - a) / max(np.linalg.norm(b - a), 1e-6)
        for s_ in (1, -1):
            d.line([tuple(b), (b[0] - 14 * ux + s_ * 8 * uy, b[1] - 14 * uy - s_ * 8 * ux)], fill=RIM, width=4)
        d.ellipse([a[0] - 7, a[1] - 7, a[0] + 7, a[1] + 7], fill=(178, 34, 34), outline=(255, 255, 255), width=2)
        at = tuple(round(float(v), 1) for v in item.seat)
        ax = tuple(int(v) for v in item.axis)
        ty = a[1] - 70 if ax[2] > 0 else a[1] + 12
        d.text((a[0] + 44, ty), f'{item.name}\nat={at}\naxis={ax}', font=f, fill=INK)
    panels('seat-axis', [(img, 'the seat (red dot) and the axis (arrow) of each reagent')], cell_h=520)


@figure
def reagent_table():
    rb, _, _, r = clip()
    needed = reagents.gather(r, rb)
    rows = [ln for ln in needed.markdown().splitlines() if ln.startswith('|') and not set(ln) <= set('|- :')]
    cells = [[c.strip() for c in ln.strip('|').split('|')] for ln in rows]
    f, fb = font(15), font(15, True)
    cells = [[re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', c) for c in row] for row in cells]
    widths = [max(ImageDraw.Draw(Image.new('RGB', (1, 1))).textlength(row[k], font=fb) for row in cells) + 24
              for k in range(len(cells[0]))]
    scale = min(1.0, (WIDTH - 40) / sum(widths))
    if scale < 1:
        f, fb = font(round(15 * scale)), font(round(15 * scale), True)
        widths = [w * scale for w in widths]
    rh = 34
    img = Image.new('RGB', (WIDTH, 40 + rh * len(cells)), CARD)
    d = ImageDraw.Draw(img)
    x0 = (WIDTH - sum(widths)) / 2
    for n, row in enumerate(cells):
        y = 20 + n * rh
        d.rectangle([x0, y, x0 + sum(widths), y + rh], fill=(234, 224, 204) if n == 0 else
                    ((252, 250, 245) if n % 2 else CARD), outline=(205, 192, 168))
        x = x0
        for k, text in enumerate(row):
            d.text((x + 12, y + 8), re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text).replace('**', ''), font=fb if n == 0 or '**' in text else f, fill=INK)
            x += widths[k]
    save(img, 'reagent-table')


def draw_glyph(path, size=380, pad=24):
    import ezdxf
    doc = ezdxf.readfile(str(path))
    loops = {'SHADOW': [], 'BED': []}
    for e in doc.modelspace().query('LWPOLYLINE'):
        loops[e.dxf.layer].append([(p[0], p[1]) for p in e.get_points()])
    pts = np.array([p for ls in loops.values() for loop in ls for p in loop])
    lo, hi = pts.min(0), pts.max(0)
    k = (size - 2 * pad) / max(hi - lo)
    img = Image.new('RGB', (size, size), (255, 255, 255))
    d = ImageDraw.Draw(img, 'RGBA')

    def xy(loop):
        return [(pad + (x - lo[0]) * k + (size - 2 * pad - (hi - lo)[0] * k) / 2,
                 size - pad - (y - lo[1]) * k - (size - 2 * pad - (hi - lo)[1] * k) / 2) for x, y in loop]
    for loop in loops['BED']:
        d.polygon(xy(loop), fill=(170, 116, 40, 90), outline=RIM, width=3)
    for loop in loops['SHADOW']:
        d.line(xy(loop) + xy(loop)[:1], fill=(30, 30, 30), width=2)
    return img


@figure
def glyph_layers():
    rb, _, t, _ = clip()
    cells = []
    for name, solid in t.items():
        path, _ = glyphs.draw(solid, WORK / f'{name}.dxf')
        cells.append((draw_glyph(path), f'outlines/{name}.dxf'))
    panels('glyph-layers', cells, frame=True, cell_h=320)


@figure
def bed_lift():
    from badcad import cube
    from badcad import set_engine
    set_engine('occt')
    solid = cube(20, 20, 1.5, center=True).move(z=0.75) + cube(30, 30, 6, center=True).move(z=4.5)
    cells = [(shot(S.one('step', solid, '#8f9296', None), (-35, -20), 360, square=True),
              'the talisman, from below')]
    for lift in (0.05, 2.0):
        path, _ = glyphs.draw(solid, WORK / 'step.dxf', lift)
        cells.append((draw_glyph(path), f'bed_lift = {lift:g}'))
    panels('bed-lift', cells, frame=True, cell_h=300)


def montage(name, items, cols):
    panels(name, items, cols=cols, label_size=15, cell_h=250)


@figure
def anatomy():
    rb, _, t, r = clip()
    e = C.explode_distance(rb, r)
    path, _ = glyphs.draw(t['latch'], WORK / 'latch.dxf')
    screw = screw_item(r)
    cells = [(shot(r.bound(), (-35, 15), 360, square=True), 'sigil\nthe bound form'),
             (shot(S.one('latch', t['latch'], rb.tincture('latch'), None), (-35, 30), 360, square=True),
              'talisman\na printed piece'),
             (shot(S.one('s', screw.solid, screw.tincture, None), (-35, 15), 360, square=True),
              'reagent\na hardware item'),
             (shot(rites(r, e)['latch'], (-35, 15), 360), 'rite\nan assembly step'),
             (shot(r.unveiling(e), (-35, 30), 360), 'unveiling\nall the rites'),
             (draw_glyph(path, 360), 'glyph\nthe DXF outline')]
    montage('anatomy', cells, 3)


BOX = WORK / 'my-box'


def box_cast():
    if not (BOX / 'pages').is_dir():
        run('inscribe', 'my-box')
        box_cast.log = run('cast', 'my-box')
    return BOX / 'pages' / 'my-box'


@figure
def getting_started():
    terminal('term-augur', run('augur'), 'part-grimoire augur')
    shutil.rmtree(BOX, ignore_errors=True)
    terminal('term-inscribe', run('inscribe', 'my-box') + '$ ls my-box\n' +
             '  '.join(sorted(x.name for x in BOX.iterdir())), 'part-grimoire inscribe')
    terminal('term-scry', run('scry', 'my-box'), 'part-grimoire scry')
    box_cast.log = run('cast', 'my-box')
    terminal('term-cast', box_cast.log, 'part-grimoire cast')
    terminal('term-recast', run('cast', 'my-box'), 'part-grimoire cast')
    page = box_cast()
    ill = page / 'images'
    cells = [(Image.open(ill / 'thumbnail.png'), 'thumbnail.png')]
    cells += [(Image.open(f), f'steps/{f.name}') for f in sorted((ill / 'steps').glob('*.png'))]
    cells += [(Image.open(ill / 'exploded.png'), 'exploded.png')]
    panels('my-box-pictures', cells, cell_h=300, label_size=13)
    terminal('term-divine', run('divine', 'my-box') + '$ cat my-box/visions.toml\n' +
             (BOX / 'visions.toml').read_text(), 'part-grimoire divine')


@figure
def page_files():
    page = box_cast()

    def tree(folder, prefix=''):
        entries = sorted(folder.iterdir(), key=lambda x: (x.is_file(), x.name))
        out = []
        for k, x in enumerate(entries):
            last = k == len(entries) - 1
            out.append(f'{prefix}{"└── " if last else "├── "}{x.name}{"/" if x.is_dir() else ""}')
            if x.is_dir():
                out += tree(x, prefix + ('    ' if last else '│   '))
        return out
    terminal('term-page-tree', 'my-box/pages/\n' + '\n'.join(tree(page.parent)), 'the page folder', max_lines=40)
    colophon = json.loads((page / 'build.json').read_text())
    colophon['files'] = dict(list(colophon['files'].items())[:4]) | {'…': '…'}
    terminal('term-colophon', '$ cat my-box/pages/my-box/build.json\n' + json.dumps(colophon, indent=2),
             'build.json', max_lines=40)
    with zipfile.ZipFile(page.parent / 'my-box.zip') as z:
        names = [f'{i.file_size:>9}  {i.filename}' for i in z.infolist()]
    terminal('term-spell', '$ unzip -l my-box/pages/my-box.zip\n   Length  Name\n' + '\n'.join(names),
             'the spell', max_lines=40)


@figure
def errors():
    bad = WORK / 'typo'
    shutil.rmtree(bad, ignore_errors=True)
    shutil.copytree(DEMO, bad, ignore=shutil.ignore_patterns('pages'))
    rubric = (bad / 'rubric.toml').read_text()
    (bad / 'rubric.toml').write_text(rubric + '\n[scrying]\ncamra = [-35, 20]\n' if '[scrying]' not in rubric
                                     else rubric.replace('[scrying]', '[scrying]\ncamra = [-35, 20]', 1))
    terminal('term-error-rubric', run('scry', 'typo'), 'a rubric error')
    (bad / 'rubric.toml').write_text(rubric)
    src = (bad / 'demo.py').read_text()
    (bad / 'demo.py').write_text(src.replace('r.rite("screws", camera=(-40, 35))', ''))
    terminal('term-error-incantation', run('scry', 'typo'), 'an incantation error')


@figure
def lore():
    text = run('lore', 'machine')
    terminal('term-lore', text, 'part-grimoire lore', max_lines=18)


FEATURES = {'Outer wall': (210, 105, 30), 'Inner wall': (232, 170, 60), 'Overhang wall': (190, 60, 50),
            'Sparse infill': (74, 125, 196), 'Internal solid infill': (130, 80, 170), 'Top surface': (200, 60, 90),
            'Bottom surface': (98, 160, 80), 'Bridge': (60, 160, 160), 'Gap infill': (240, 240, 240),
            'Floating vertical shell': (150, 150, 150)}


def toolpaths(gcode):
    with zipfile.ZipFile(gcode) as z:
        name = next(n for n in z.namelist() if n.endswith('plate_1.gcode'))
        text = z.read(name).decode()
    segs, x, y, z_, feature, started = [], 0.0, 0.0, 0.0, '', False
    for line in text.splitlines():
        if line.startswith('; CHANGE_LAYER'):
            started = True
        elif line.startswith('; FEATURE: '):
            feature = line[11:].strip()
        elif line.startswith('; Z_HEIGHT: '):
            z_ = float(line[12:])
        elif started and line[:3] in ('G1 ', 'G0 ', 'G2 ', 'G3 '):
            words = dict((w[0], float(w[1:])) for w in line.split(';')[0].split()[1:]
                         if len(w) > 1 and w[0] in 'XYZEIJ')
            nx, ny = words.get('X', x), words.get('Y', y)
            if words.get('E', 0) > 0 and feature in FEATURES:
                if line[:3] in ('G2 ', 'G3 '):
                    for (ax, ay), (bx, by) in arc(x, y, nx, ny, words.get('I', 0), words.get('J', 0), line[:2] == 'G2'):
                        segs.append((z_, feature, ax, ay, bx, by))
                elif (nx, ny) != (x, y):
                    segs.append((z_, feature, x, y, nx, ny))
            x, y = nx, ny
    return segs


def arc(x0, y0, x1, y1, i, j, clockwise):
    cx, cy = x0 + i, y0 + j
    r = math.hypot(i, j)
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    if clockwise:
        while a1 >= a0:
            a1 -= 2 * math.pi
    else:
        while a1 <= a0:
            a1 += 2 * math.pi
    n = max(2, int(abs(a1 - a0) * r / 0.3))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    return list(zip(pts, pts[1:]))


def layer_view(segs, size=300, at=4.0):
    zs = sorted({s[0] for s in segs})
    target = min(zs, key=lambda z: abs(z - at))
    layer = [s for s in segs if s[0] == target]
    pts = np.array([(s[2], s[3]) for s in layer] + [(s[4], s[5]) for s in layer])
    lo, hi = pts.min(0), pts.max(0)
    k = (size - 20) / max(hi - lo)
    img = Image.new('RGB', (size, size), (24, 26, 30))
    d = ImageDraw.Draw(img)
    ox, oy = (size - (hi - lo)[0] * k) / 2, (size - (hi - lo)[1] * k) / 2
    for _, f, x0, y0, x1, y1 in layer:
        d.line([(ox + (x0 - lo[0]) * k, size - oy - (y0 - lo[1]) * k),
                (ox + (x1 - lo[0]) * k, size - oy - (y1 - lo[1]) * k)], fill=FEATURES[f], width=2)
    return img, target


def plate_view(segs, size=420, camera=(-35, 40)):
    _, right, up = S.camera_axes(*camera)
    fwd = S.camera_axes(*camera)[0]
    a = np.array([(s[2], s[3], s[0]) for s in segs])
    b = np.array([(s[4], s[5], s[0]) for s in segs])
    allp = np.vstack([a, b])
    u, v = allp @ right, allp @ up
    k = (size - 20) / max(u.max() - u.min(), v.max() - v.min())
    cu, cv = (u.max() + u.min()) / 2, (v.max() + v.min()) / 2
    order = np.argsort(-(((a + b) / 2) @ fwd))
    img = Image.new('RGB', (size, size), (24, 26, 30))
    d = ImageDraw.Draw(img)
    for i in order:
        p0, p1 = a[i], b[i]
        d.line([(size / 2 + (p0 @ right - cu) * k, size / 2 - (p0 @ up - cv) * k),
                (size / 2 + (p1 @ right - cu) * k, size / 2 - (p1 @ up - cv) * k)], fill=FEATURES[segs[i][1]], width=1)
    return img


def sliced(rb, stls, tag, **change):
    cfg = dict(rb.manifestation)
    cfg['settings'] = {**cfg.get('settings', {}), **change.pop('settings', {})}
    cfg.update(change)
    out = WORK / f'plate-{tag}'
    out.mkdir(exist_ok=True)
    info = familiar.manifest(familiar.Familiar(timeout=cfg['timeout']), stls, out / 'p.3mf', out / 'p.gcode.3mf', cfg)
    return toolpaths(out / 'p.gcode.3mf'), info


@figure
def plates():
    from partgrimoire import exports
    rb, _, t, _ = clip()
    stls = [exports.stl(solid, WORK / f'{name}.stl') for name, solid in t.items()]
    segs, info = sliced(rb, stls, 'default')
    panels('plate', [(plate_view(segs, 640), f'print/cable-clip.gcode.3mf\n{info["time"]}, '
                                              f'{info["grams"]:.1f} g')], cell_h=460)
    cells = []
    for density in ('10%', '20%', '50%'):
        segs, info = sliced(rb, stls, density.rstrip('%'), settings={'sparse_infill_density': density})
        img, z = layer_view(segs)
        cells.append((img, f'sparse_infill_density = "{density}"\nlayer z = {z:g} mm, {info["grams"]:.1f} g'))
    panels('infill', cells, cell_h=300, label_size=13)
    cells = []
    for loops in (1, 3, 5):
        segs, info = sliced(rb, stls, f'w{loops}', settings={'wall_loops': loops})
        img, z = layer_view(segs)
        cells.append((img, f'wall_loops = {loops}\n{info["time"]}, {info["grams"]:.1f} g'))
    panels('walls', cells, cell_h=300, label_size=13)
    legend = Image.new('RGB', (WIDTH, 60), CARD)
    d = ImageDraw.Draw(legend)
    x = 14
    for name, color in FEATURES.items():
        w = d.textlength(name, font=font(13))
        if x + w + 30 > WIDTH:
            break
        d.rectangle([x, 22, x + 14, 36], fill=color, outline=(80, 80, 80))
        d.text((x + 20, 21), name, font=font(13), fill=INK)
        x += w + 40
    save(legend, 'toolpath-legend')


@figure
def overview():
    rb, _, t, r = clip()
    e = C.explode_distance(rb, r)
    code = (CLIP / 'clip.py').read_text().split('\n')
    start = next(k for k, ln in enumerate(code) if ln.startswith('def ritual'))
    left = ['rubric.toml', ''] + (CLIP / 'rubric.toml').read_text().split('\n')[:9] + \
        ['', 'clip.py', ''] + code[start:start + 9]
    f = font(13)
    card = Image.new('RGB', (420, 21 * len(left) + 24), TERM_BG)
    d = ImageDraw.Draw(card)
    for n, ln in enumerate(left):
        d.text((14, 12 + 21 * n), ln if len(ln) <= 50 else ln[:49] + '…', font=font(13, True) if ln in ('rubric.toml', 'clip.py') else f,
               fill=RIM if ln in ('rubric.toml', 'clip.py') else TERM_FG)
    path, _ = glyphs.draw(t['latch'], WORK / 'latch.dxf')
    outs = [shot(r.bound(), (-35, 15), 300, square=True), shot(rites(r, e)['latch'], (-35, 15), 300),
            shot(r.unveiling(e), (-35, 30), 300), draw_glyph(path, 300)]
    names = ['sigil', 'rites', 'unveiling', 'glyphs']
    sheet = Image.new('RGB', (WIDTH, max(card.height, 560) + 28), CARD)
    sheet.paste(card, (14, 14))
    dd = ImageDraw.Draw(sheet)
    ax = 14 + card.width + 16
    dd.text((ax, sheet.height / 2 - 30), 'cast', font=font(18, True), fill=RIM)
    dd.line([(ax, sheet.height / 2), (ax + 50, sheet.height / 2)], fill=RIM, width=4)
    dd.polygon([(ax + 58, sheet.height / 2), (ax + 44, sheet.height / 2 - 9), (ax + 44, sheet.height / 2 + 9)],
               fill=RIM)
    gx, cw = ax + 70, (WIDTH - ax - 70 - 14) // 2
    ch = (sheet.height - 28 - 2 * 24) // 2
    for k, (img, label) in enumerate(zip(outs, names)):
        img.thumbnail((cw - 10, ch - 6))
        x0, y0 = gx + (k % 2) * cw, 14 + (k // 2) * (ch + 24)
        sheet.paste(img, (int(x0 + (cw - img.width) / 2), int(y0 + (ch - img.height) / 2)),
                    img if img.mode == 'RGBA' else None)
        tw = dd.textlength(label, font=font(14))
        dd.text((x0 + (cw - tw) / 2, y0 + ch + 2), label, font=font(14), fill=INK)
    save(sheet, 'overview')


SENSOR = WORK / 'sensor-box'


def sensor_cast():
    """The page of the sensor-box example."""
    if not SENSOR.is_dir():
        shutil.copytree(ROOT / 'examples' / 'sensor-box', SENSOR, ignore=shutil.ignore_patterns('output', 'pages'))
        run('cast', 'sensor-box')
    return SENSOR / 'pages' / 'sensor-box'


@figure
def guide_pages():
    pdf = sensor_cast() / 'guide' / 'assembly-guide.pdf'
    subprocess.run(['pdftoppm', '-r', '110', '-png', str(pdf), str(WORK / 'guide')], check=True)
    pages = sorted(WORK.glob('guide-*.png'))
    names = ['the cover', 'all the parts', 'before you start', 'the steps']
    panels('guide-pages', [(Image.open(p), n) for p, n in zip(pages, names)], cols=2, cell_h=420, frame=True)


@figure
def guide_pictures():
    images = sensor_cast() / 'images'
    for name, file, height in (('guide-numbers', 'exploded-numbered.png', 700), ('guide-figure', 'figures/box.png', 520),
                               ('guide-wiring', 'wiring/02-wires.png', 560)):
        img = Image.open(images / file).convert('RGBA')
        img = img.crop(img.getchannel('A').getbbox())
        img.thumbnail((WIDTH - 60, height), Image.LANCZOS)
        sheet = Image.new('RGB', (WIDTH, img.height + 40), CARD)
        sheet.paste(img, ((WIDTH - img.width) // 2, 20), img)
        save(sheet, name)


def main(names):
    unknown = [n for n in names if n not in FIGURES]
    if unknown:
        sys.exit(f'unknown figure: {", ".join(unknown)}. Figures: {", ".join(FIGURES)}')
    try:
        for name in names or FIGURES:
            print(name)
            FIGURES[name]()
    finally:
        shutil.rmtree(WORK, ignore_errors=True)


if __name__ == '__main__':
    main(sys.argv[1:])
