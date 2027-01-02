"""Compare a page that Blood made with the page that Python made from the same chapter.

Use: python pages.py <page of Python> <page of Blood> [<folder of the wrong pictures>]

Python reads all the files of the two pages. The texts must be the same, except the version, the build hash, and the
checksums. The solids, the meshes, the outlines, and the pictures must agree. For the demo chapter, the last check makes
wrong pages, and stops if the comparison accepts one of them. `rubric.py --wrong` makes the rubrics of the wrong pictures.
"""
import base64
import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import ezdxf
import numpy as np
from badcad import occt
from ezdxf.math import area
from PIL import Image
from OCP.Message import Message

from pictures import PIXELS, SPOT, TEXT_PIXELS, TEXT_SPOT, picture_difference
from prints import RESULTS, SETTINGS, check_print

from compare import Report, attempt, difference, is_closed, mesh_area, mesh_volume, read_3mf, read_assembly, read_step, read_stl

OUTLINE = 1e-3       # the largest relative difference of the area of a loop
# mm: the largest mean distance between two surfaces. A hole that is 0.1 mm away gives more. OCCT can make other
# triangles from the same swept surface, and this gives less.
SURFACE = 5e-4
MASS = 1e-5          # mm: the largest distance between two centers of mass
NUMBER = 1e-9        # the largest relative difference of a number in a JSON file


def files(page):
    return sorted(str(p.relative_to(page)) for p in page.rglob('*') if p.is_file())


def check_files(r, python, blood):
    r.same('files', files(blood), files(python))
    r.same('zip', *(p.with_name(p.name + '.zip').is_file() for p in (blood, python)))
    path = blood.with_name(blood.name + '.zip')
    if path.is_file():
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None
            packed = {name: z.read(name) for name in z.namelist()}
        r.same('zip: its files', sorted(packed), [f'{blood.name}/{f}' for f in files(blood)])
        r.same('zip: its bytes', [n for n, data in packed.items() if (blood.parent / n).read_bytes() != data], [])


def check_text(r, python, blood):
    """The page text has the first 12 digits of the build hash. The record check examines the time and the filament.
    Python 1.3.0 writes a wrong build hash for a chapter with wires, or with a setting that the slicer does not know."""
    def lines(page):
        text = re.sub(r'Build hash: `[^`]*`', 'Build hash', page.read_text())
        text = re.sub(r'(\| Print time \([^|]*\) \| )\d+ h \d+ min', r'\1TIME', text)
        return re.sub(r'(\| Filament from the slicer \| )[\d.]+ g', r'\1GRAMS', text).splitlines()
    if blood.name == 'README.md':
        seal = json.loads((blood.parent / 'build.json').read_text())['build_hash']
        r.same('text: the build hash', re.findall(r'Build hash: `([0-9a-f]{12})`', blood.read_text()), [seal[:12]])
    a, b = lines(blood), lines(python)
    r.same('text', [x for x in a if x not in b], [x for x in b if x not in a])
    r.same('text: its lines', len(a), len(b))
    r.same('text: its order', a == b, True)


def same_json(a, b):
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= NUMBER * max(abs(a), abs(b))
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return list(a) == list(b) and all(same_json(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(map(same_json, a, b))
    return a == b


def check_json(r, python, blood):
    a, b = (json.loads(p.read_text()) for p in (blood, python))
    r.same('json', same_json(a, b) or a, True if same_json(a, b) else b)


def with_floats(cameras):
    """Python writes a number of the rubric or of the incantation as it is there: 30 or 30.0."""
    def convert(v):
        return [float(x) for x in v] if isinstance(v, list) else float(v)
    return {key: {k: convert(v) for k, v in view.items()} for key, view in cameras.items()}


def check_record(r, python, blood):
    a, b = (json.loads(p.read_text()) for p in (blood, python))
    r.same('record: the numbers of the cameras', json.dumps(a['cameras']), json.dumps(with_floats(a['cameras'])))
    b['cameras'] = with_floats(b['cameras'])
    # the warning of two magnets shows the argument that corrects it, in the form of the language
    a['warnings'] = [re.sub(r'\b(flip|repel): true', r'\1=True', w) for w in a['warnings']]
    r.same('record: its fields', list(a), list(b))
    r.same('record: its files', list(a['files']), list(b['files']))
    r.same('record: the checksums', a['files'], {f: hashlib.md5((blood.parent / f).read_bytes()).hexdigest() for f in a['files']})
    for key in ('build_hash', 'part-grimoire', 'files'):
        a.pop(key), b.pop(key)
    times = [[s, *s.get('each', ())] if s and s.get('seconds') else [] for s in (a['slice'], b['slice'])]
    r.same('record: the plates with a time', len(times[0]), len(times[1]))
    for got, want in zip(*times):
        for key in ('seconds', 'grams'):
            x, y = got.pop(key), want.pop(key)
            r.near(f'result: {key}', abs(x - y) / y, RESULTS)
            if key == 'seconds':
                minutes = round(x / 60)
                r.same('record: the print time', got.pop('time'), f'{minutes // 60} h {minutes % 60} min')
                want.pop('time')
        # the slicer does not always write the parts of a plate in the same order
        for s in (got, want):
            s['files'] = sorted(s.get('files', []))
    r.same('record', a, b)


def check_mesh(r, python, blood):
    (points, triangles), want = read_stl(blood), read_stl(python)
    r.size('volume: STL', mesh_volume(points, triangles), mesh_volume(*want))
    r.box('box: STL', [*points.min(0), *points.max(0)], [*want[0].min(0), *want[0].max(0)])
    r.same('closed mesh', is_closed(triangles), True)
    if blood.parent.name == 'parts':
        r.near('surface', difference((points, triangles), want) / mesh_area(*want), SURFACE)


def center_of_mass(shape):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    found = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, found)
    p = found.CentreOfMass()
    return np.array([p.X(), p.Y(), p.Z()])


def check_center(r, a, b):
    r.near('center of mass', float(np.linalg.norm(center_of_mass(a) - center_of_mass(b))), MASS)


def check_solid(r, python, blood):
    a, b = read_step(blood), read_step(python)
    check_center(r, a, b)
    r.same('solids', len(occt.solids(a)), len(occt.solids(b)))
    r.size('volume: STEP', occt.volume(a), occt.volume(b))
    r.box('box: STEP', occt.bounding_box(a), occt.bounding_box(b))


def check_assembly(r, python, blood):
    (title, a), (want, b) = read_assembly(blood), read_assembly(python)
    r.same('name of the assembly', title, want)
    r.same('names', [x[0] for x in a], [x[0] for x in b])
    r.same('colours', [x[1] for x in a], [x[1] for x in b])
    for x, y in zip(a, b):
        r.size(f'volume: {x[0]}', x[2], y[2])
    shapes = [read_step(p) for p in (blood, python)]
    check_center(r, *shapes)
    r.box('box: STEP', *map(occt.bounding_box, shapes))


def read_settings(path):
    """The settings of the print in the 3MF file of the assembly, and the same file without them."""
    rest = io.BytesIO()
    with zipfile.ZipFile(path) as z, zipfile.ZipFile(rest, 'w') as out:
        for n in z.namelist():
            if n != SETTINGS:
                out.writestr(n, z.read(n))
        return json.loads(z.read(SETTINGS)) if SETTINGS in z.namelist() else None, rest


def check_3mf(r, python, blood):
    (settings, a), (want, b) = read_settings(blood), read_settings(python)
    r.same('settings', settings, want)
    if settings:
        r.same('walls', settings['wall_generator'], 'arachne')
    a, b = read_3mf(a), read_3mf(b)
    r.same('names', [x[0] for x in a], [x[0] for x in b])
    r.same('colours', [x[1] for x in a], [x[1] for x in b])
    for x, y in zip(a, b):
        r.size(f'volume: {x[0]}', mesh_volume(*x[2:]), mesh_volume(*y[2:]))
        r.box(f'box: {x[0]}', [*x[2].min(0), *x[2].max(0)], [*y[2].min(0), *y[2].max(0)])
        r.same(f'closed mesh of {x[0]}', is_closed(x[3]), True)


def read_dxf(path):
    """The unit, the layers with their colours, and the area and the box of each loop."""
    doc = ezdxf.readfile(path)
    audit = doc.audit()
    assert not audit.errors and not audit.fixes, f'{path}: {[e.message for e in (*audit.errors, *audit.fixes)]}'
    loops = {}
    for e in doc.modelspace():
        assert e.dxftype() == 'LWPOLYLINE' and e.closed, f'{path}: {e}'
        points = [(p[0], p[1]) for p in e.get_points()]
        box = [f(p[k] for p in points) for f in (min, max) for k in (0, 1)]
        loops.setdefault(e.dxf.layer, []).append((box, abs(area(ezdxf.math.Vec2.list(points)))))
    layers = {la.dxf.name: la.dxf.color for la in doc.layers if la.dxf.name != 'Defpoints'}
    return doc.units, layers, {k: sorted(v, key=lambda x: [round(c, 2) for c in x[0]]) for k, v in loops.items()}


def check_dxf(r, python, blood):
    (unit, layers, a), (want_unit, want_layers, b) = read_dxf(blood), read_dxf(python)
    r.same('unit', unit, want_unit)
    r.same('layers', layers, want_layers)
    r.same('loops', {k: len(v) for k, v in a.items()}, {k: len(v) for k, v in b.items()})
    for layer in a:
        for (box, size), (want_box, want_size) in zip(a[layer], b.get(layer, [])):
            r.size('area', size, want_size, OUTLINE)
            r.box('box: DXF', box, want_box)


def check_picture(r, python, blood):
    part, spot = picture_difference(blood, python)
    r.near('pixels', part, PIXELS)
    r.near('spot', spot, SPOT)


def check_labels(r, python, blood):
    """A picture with text. The two versions draw the letters with different programs, so an edge of a letter can be different."""
    r.same('channels', *(Image.open(p).mode for p in (blood, python)))
    part, spot = picture_difference(blood, python)
    r.near('pixels', part, TEXT_PIXELS)
    r.near('spot', spot, TEXT_SPOT)


def check_guide(r, python, blood):
    """The text and the style of the guide must be the same. Its pictures are in the file. The record check examines the
    print times: two meshes of the same solid can give a different minute."""
    uri = re.compile(r'data:image/png;base64,([A-Za-z0-9+/=]+)')
    a, b = (re.sub(r'\d+ h \d+ min', 'TIME', p.read_text()) for p in (blood, python))
    r.same('guide', [x for x in uri.sub('PICTURE', a).splitlines() if x not in uri.sub('PICTURE', b).splitlines()], [])
    r.same('guide: its order', uri.sub('PICTURE', a) == uri.sub('PICTURE', b), True)
    r.same('guide: its data', 'data:' in uri.sub('', a), 'data:' in uri.sub('', b))
    r.same('guide: its pictures', len(uri.findall(a)), len(uri.findall(b)))
    for x, y in zip(uri.findall(a), uri.findall(b)):
        check_labels(r, *(io.BytesIO(base64.b64decode(t)) for t in (y, x)))


def check_pdf(r, python, blood):
    """The browser makes the two files from the same text. Thus the number and the size of the sheets must be the same."""
    def sheets(path):
        data = path.read_bytes()
        assert data.startswith(b'%PDF-'), f'{path} is not a PDF file'
        return len(re.findall(rb'/Type\s*/Page\b', data)), sorted(set(re.findall(rb'/MediaBox\s*\[[^\]]*\]', data)))
    r.same('PDF: its sheets', sheets(blood), sheets(python))


def check_of(name):
    if name == 'README.md' or name.endswith(('.csv', '.md')):
        return check_text
    if name == 'build.json':
        return check_record
    folder = name.split('/')[0]
    if folder == 'print':
        return check_print
    if name == 'images/exploded-numbered.png' or name.startswith(('images/wiring/', 'images/figures/')):
        return check_labels
    return {'.json': check_json, '.html': check_guide, '.pdf': check_pdf, '.stl': check_mesh, '.dxf': check_dxf, '.3mf': check_3mf, '.png': check_picture,
            '.step': check_assembly if folder == 'assembly' else check_solid}[Path(name).suffix]


def check_file(python, blood, name):
    if name == 'the page':
        return attempt(Report(name), check_files, python, blood)
    return attempt(Report(name), check_of(name), python / name, blood / name)


def compare(python, blood):
    return [check_file(python, blood, name) for name in ('the page', *files(python)) if name == 'the page' or (blood / name).is_file()]


def edit(name, old, new, count=1):
    def change(page):
        path = page / name
        data = path.read_bytes()
        assert old.encode() in data, f'{name} has no {old!r}'
        path.write_bytes(data.replace(old.encode(), new.encode(), count))
    return change


def swap(name, start):
    """Put the line that starts with this text after the next line."""
    def change(page):
        lines = (page / name).read_text().split('\n')
        first = next(i for i, line in enumerate(lines) if line.startswith(start))
        second = first + 1
        assert lines[first] != lines[second]
        lines[first], lines[second] = lines[second], lines[first]
        (page / name).write_text('\n'.join(lines))
    return change


def recolour_step(page):
    path = next(page.glob('assembly/*.step'))
    text, count = re.subn(r"COLOUR_RGB\('',[0-9.E-]+,", "COLOUR_RGB('',0.9,", path.read_text(), count=1)
    assert count == 1
    path.write_text(text)


def edit_3mf(old, new):
    def change(page):
        path = next(page.glob('assembly/*.3mf'))
        with zipfile.ZipFile(path) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        model = parts['3D/3dmodel.model']
        assert old.encode() in model, f'the 3MF file has no {old!r}'
        parts['3D/3dmodel.model'] = model.replace(old.encode(), new.encode(), 1)
        with zipfile.ZipFile(path, 'w') as z:
            for n, data in parts.items():
                z.writestr(n, data)
    return change


def edit_settings(name, old, new):
    def change(page):
        with zipfile.ZipFile(page / name) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        assert old.encode() in parts[SETTINGS], f'{name} has no {old!r}'
        parts[SETTINGS] = parts[SETTINGS].replace(old.encode(), new.encode())
        with zipfile.ZipFile(page / name, 'w') as z:
            for n, data in parts.items():
                z.writestr(n, data)
    return change


def edit_print(suffix, path, old, new):
    def change(page):
        name = next(p for p in page.glob('print/*' + suffix) if suffix != '.3mf' or not p.name.endswith('.gcode.3mf'))
        with zipfile.ZipFile(name) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        text = parts[path].decode()
        assert re.search(old, text), f'{path} has no {old!r}'
        parts[path] = re.sub(old, new, text, count=1).encode()
        with zipfile.ZipFile(name, 'w') as z:
            for n, data in parts.items():
                z.writestr(n, data)
    return change


def edit_dxf(name, change):
    def run(page):
        doc = ezdxf.readfile(page / name)
        change(doc)
        doc.saveas(page / name)
    return run


def copy(source, target):
    return lambda page: shutil.copyfile(page / source, page / target)


def move_hole(page):
    """Move one hole of the cap 0.1 mm. The volume and the box do not change."""
    path = page / 'parts/cap.stl'
    data = bytearray(path.read_bytes())
    rows = np.frombuffer(data, np.dtype([('n', '<f4', 3), ('p', '<f4', (3, 3)), ('a', '<u2')]), offset=84)
    at = (np.abs(rows['p'][..., 0] - 15) < 2) & (np.abs(rows['p'][..., 1] - 15) < 2)
    assert at.any()
    rows['p'][..., 0][at] += 0.1
    path.write_bytes(data)


def without_last_loop(doc):
    space = doc.modelspace()
    space.delete_entity(list(space)[-1])


def larger_loop(doc):
    e = doc.modelspace()[-1]
    x = [p[0] for p in e.get_points()]
    e.scale(1.001, 1.001, 1).translate(-sum(x) / len(x) * 0.001, 0, 0)


def move_to_layer(doc):
    doc.modelspace()[-1].dxf.layer = 'SHADOW'


def move_label(page):
    """Move the number of one part 6 pixels in the exploded view."""
    path = page / 'images/exploded-numbered.png'
    a = np.array(Image.open(path))
    ink = np.argwhere(a[..., :3].min(axis=2) < 200)
    x = ink[:, 1].min()  # the circle that is nearest to the left edge
    y = int(ink[ink[:, 1] == x][:, 0].mean())
    box = a[y - 60:y + 60, x:x + 110].copy()
    a[y - 60:y + 60, x:x + 110] = 255
    a[y - 54:y + 66, x:x + 110] = box
    Image.fromarray(a).save(path)


def without_picture(page):
    path = page / 'guide/assembly-guide.html'
    text, count = re.subn(r'<img [^>]*>', '', path.read_text(), count=1)
    assert count == 1
    path.write_text(text)


# the wrong pages of the sensor box, which has a guide and the positions of its parts
WRONG_GUIDES = [
    ('a different word in the guide', 'guide/assembly-guide.html', 'guide', edit('guide/assembly-guide.html', 'Close the box', 'Close the lid')),
    ('a guide with one picture less', 'guide/assembly-guide.html', 'guide: its pictures', without_picture),
    ('a PDF file with one page less', 'guide/assembly-guide.pdf', 'PDF', edit('guide/assembly-guide.pdf', '/Type /Page\n', '/Type /Pages\n')),
    ('a number that is 6 pixels away', 'images/exploded-numbered.png', 'spot', move_label),
    ('the picture of the wires without its labels', 'images/wiring/02-wires.png', '', copy('images/steps/02-wires.png', 'images/wiring/02-wires.png')),
    ('a part that is 1 mm from its position', 'print/sensor-box.3mf', 'print: 3D/3dmodel',
     edit_print('.3mf', '3D/3dmodel.model', r'(<item [^>]*transform="(?:\S+ ){9})(\d+)', lambda m: f'{m[1]}{int(m[2]) + 1}')),
    ('a different wall generator in the assembly', 'assembly/sensor-box.3mf', 'walls', edit_settings('assembly/sensor-box.3mf', '"arachne"', '"classic"')),
    ('a sliced file with the parts in a different place', 'print/sensor-box.gcode.3mf', 'print: 3D/3dmodel',
     edit_print('.gcode.3mf', '3D/3dmodel.model', r'(<item [^>]*transform="(?:\S+ ){9})(\d+)', lambda m: f'{m[1]}{int(m[2]) + 1}')),
]


def wrong_pages(python, blood):
    """Make wrong pages from the demo page, or from the page with a guide. Each one must fail in the check that must find it."""
    cases = WRONG_GUIDES if blood.name == 'sensor-box' else [
        ('a missing file', 'the page', 'files', lambda p: (p / 'bom.csv').unlink()),
        ('a page with one more file', 'the page', 'files', lambda p: (p / 'note.txt').write_text('x')),
        ('a zip file that is not equal to the page', 'the page', 'zip: its bytes', edit('README.md', 'Demo', 'Memo')),
        ('a different title', 'README.md', 'text', edit('README.md', '# Demo', '# Memo')),
        ('two lines in the wrong order', 'README.md', 'text: its order', swap('README.md', '| Overall size')),
        ('a different quantity', 'bom.csv', 'text', edit('bom.csv', 'M3x10 screw,hardware,4', 'M3x10 screw,hardware,5')),
        ('a different price', 'bom.md', 'text', edit('bom.md', '$0.87', '$0.88')),
        ('a different number in the BOM', 'bom.json', 'json', edit('bom.json', '"pack": 100', '"pack": 101')),
        ('a different license', 'build.json', 'record', edit('build.json', '"license": ""', '"license": "MIT"')),
        ('a wrong checksum', 'build.json', 'record: the checksums', edit('bom.csv', 'M3x10', 'M3x11')),
        ('the mesh of a different part', 'parts/cap.stl', 'volume: STL', copy('parts/base.stl', 'parts/cap.stl')),
        ('the solid of a different part', 'parts/cap.step', 'volume: STEP', copy('parts/base.step', 'parts/cap.step')),
        ('a hole that is 0.1 mm away', 'parts/cap.stl', 'surface', move_hole),
        ('an assembly that has only one part', 'assembly/demo.stl', 'volume: STL', copy('parts/base.stl', 'assembly/demo.stl')),
        ('a different name in the 3MF file', 'assembly/demo.3mf', 'names', edit_3mf('name="cap"', 'name="cup"')),
        ('a different colour in the 3MF file', 'assembly/demo.3mf', 'colours', edit_3mf('displaycolor="#3D7AB8', 'displaycolor="#3D7AB9')),
        ('a different name in the assembly', 'assembly/demo.step', 'names', edit('assembly/demo.step', "PRODUCT('cap','cap'", "PRODUCT('cup','cup'")),
        ('a different colour in the assembly', 'assembly/demo.step', 'colours', recolour_step),
        ('a different layer', 'outlines/cap.dxf', 'loops', edit_dxf('outlines/cap.dxf', move_to_layer)),
        ('a missing loop', 'outlines/cap.dxf', 'loops', edit_dxf('outlines/cap.dxf', without_last_loop)),
        ('a loop that is 0.1 % larger', 'outlines/cap.dxf', 'area', edit_dxf('outlines/cap.dxf', larger_loop)),
        ('the outline of a different part', 'outlines/base.dxf', 'loops', copy('outlines/cap.dxf', 'outlines/base.dxf')),
        ('a different wall generator', 'print/demo.3mf', 'print: its walls', edit_print('.3mf', SETTINGS, '"arachne"', '"classic"')),
        ('a different wall generator in the sliced file', 'print/demo.gcode.3mf', 'print: its walls', edit_print('.gcode.3mf', SETTINGS, '"arachne"', '"classic"')),
        ('a different setting', 'print/demo.3mf', 'print: its settings', edit_print('.3mf', SETTINGS, '"layer_height": "0.2"', '"layer_height": "0.3"')),
        ('a different name of a part', 'print/demo.3mf', 'print: Metadata/model', edit_print('.3mf', 'Metadata/model_settings.config', 'cap.stl', 'cup.stl')),
        ('a part that is 2 mm away', 'print/demo.3mf', 'print: 3D/3dmodel', edit_print('.3mf', '3D/3dmodel.model', r'(<item [^>]*transform="(?:\S+ ){9})(\d)', r'\g<1>9\2')),
        ('a different print time in the page text', 'build.json', 'record: the print time', edit('build.json', '"time": "0 h', '"time": "1 h')),
        ('a different print time', 'print/demo.gcode.3mf', 'result', edit_print('.gcode.3mf', 'Metadata/slice_info.config', 'key="prediction" value="', 'key="prediction" value="1')),
    ]
    for text, name, check, change in cases:
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / blood.name
            shutil.copytree(blood, page)
            shutil.copyfile(blood.with_name(blood.name + '.zip'), page.with_name(page.name + '.zip'))
            change(page)
            found = check_file(python, page, name)
        if not any(b.startswith(check) for b in found.bad):
            raise SystemExit(f'the comparison is not correct: the check "{check}" accepted {text}: {found.bad}')
    return len(cases)


WRONG_PICTURES = {
    'views': {'thumbnail': 'a camera that is 5 degrees away', 'parts/cap': 'a picture that is 1 % larger',
              'steps/01-screws': 'one item that is about 1 mm away', 'exploded': 'one item that is about 1 mm away'},
    'style': {'parts/cap': 'a picture with no edge lines', 'parts/base': 'a picture with no edge lines'},
    'colour': {'parts/cap': 'a different colour'},
    'lines': {'steps/01-screws': 'a picture with no dash lines', 'exploded': 'a picture with no dash lines'},
}


def wrong_pictures(python, folder):
    """Blood made these pictures from a different rubric. The comparison must not accept them."""
    count = 0
    for name, cases in WRONG_PICTURES.items():
        for picture, text in cases.items():
            path = f'images/{picture}.png'
            found = attempt(Report(path), check_picture, python / path, folder / name / 'demo' / path)
            # an error of a different type, for example a file that is missing, does not show that the comparison is good
            if not found.bad or not all(b.startswith(('pixels:', 'spot:')) for b in found.bad):
                raise SystemExit(f'the comparison is not correct for {text}: {path} {found.worst} {found.bad}')
            print(f'  found {text}: {path}, {found.worst["pixels"]:.1e} of the pixels, spot {found.worst["spot"]:.0f}')
            count += 1
    return count


def main():
    python, blood = (Path(a).resolve() for a in sys.argv[1:3])
    Message.DefaultMessenger_s().ChangePrinters().Clear()  # no reports of OCCT about each STEP file
    reports = compare(python, blood)
    groups = ('volume', 'box', 'surface', 'center of mass', 'area', 'pixels', 'spot', 'result', 'plate')
    print(f'{"":36}' + ''.join(f'{g:>15}' for g in groups))
    for r in reports:
        cells = ''.join(f'{r.worst[g]:15.1e}' if g in r.worst else f'{"":15}' for g in groups)
        print(f'{r.name:36}{cells}  {"ok" if not r.bad else "FAILED"}')
        for b in r.bad:
            print(f'    {b}')
    failed = sum(bool(r.bad) for r in reports)
    wrong = wrong_pages(python, blood) if blood.name in ('demo', 'sensor-box') and not failed else 0
    if wrong and blood.name == 'demo' and len(sys.argv) > 3:
        wrong += wrong_pictures(python, Path(sys.argv[3]))
    print(f'{len(reports) - failed} of {len(reports)} checks agree.' + (f' {wrong} of {wrong} wrong pages were found.' if wrong else ''))
    sys.exit(bool(failed))


if __name__ == '__main__':
    main()
