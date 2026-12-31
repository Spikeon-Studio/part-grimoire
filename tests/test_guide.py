import json
import re
import subprocess

import pytest

from partgrimoire import cast, familiar, guide, pagefiles
from partgrimoire.figures import FigureError


def quiet(*args, **kwargs):
    pass


INCANTATION = '''

_ritual = ritual


def ritual(talismans, size):
    r = _ritual(talismans, size)
    r.rite("wires", carries={"lid": (0, 0, 5)})
    pins = {n: (2.0 * n, 5.0, 5.0) for n in range(1, 5)}
    return r.wiring("wires", [Wire("VCC", 1, "3.3 V", "red", "#cf2a27"), Wire("GND", 3, "Ground", "black", "#26282c")],
                    pins, show=["shell"], marks=[Callout((0, 0, 5), "Corner", (1.05, 0.2))])


def figures(talismans, size):
    return {"front": Figure([("shell", talismans["shell"], "#336699")], (-30, 20), 300, caption="The front",
                            marks=[Dimension((0, 0, 0), (size, 0, 0), f"{size} mm", (0, 0.1))])}
'''

GUIDE = '''
[rites.wires]
title = "Connect the wires"
text = """
1. Push the **two** plugs onto the header.
2. Compare each plug with the table again.
"""
warnings = ["Disconnect the power first."]
cautions = ["Do not bend the pins."]

[guide]
subtitle = "A guide for the <tests>."
cover = "front"
facts = [["Size", "10 mm"]]
tools = ["Hex key"]
material = [["Tape", "10 mm wide"]]
checks = [["Thread", "2.0 or less", "Change HOLE"]]
notes = "### Threads\\n\\n- Turn the screw slowly."

[[guide.pages]]
title = "Use"
[[guide.pages.blocks]]
figure = "front"
beside = true
text = """
| Tilt | Height |
| --- | --: |
| 0 | 160 |
"""
'''


@pytest.fixture(autouse=True)
def small_pictures(monkeypatch):
    """The large pictures of a guide are slow with the software renderer."""
    monkeypatch.setattr(cast, 'NUMBERED_SIZE', 500)
    monkeypatch.setattr(cast, 'FIGURE_SIZE', 400)


@pytest.fixture
def guided(chapter):
    """The test chapter with a guide, wires, and a figure."""
    src = chapter / 'box.py'
    src.write_text(src.read_text().replace('import Ritual', 'import Callout, Dimension, Figure, Ritual, Wire') +
                   INCANTATION)
    file = chapter / 'rubric.toml'
    file.write_text(file.read_text().replace('kind = "screw"\n', 'kind = "screw"\nlabel = "Screw, M2 x 6"\n') + GUIDE)
    return chapter


def make(chapter, **options):
    return cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'}, **options)[0]


def plain(page):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<style>.*?</style>', '',
                                                               page.read_text(encoding='utf-8'), flags=re.S)))


def test_the_cast_makes_the_guide_with_one_source_for_each_fact(guided):
    page = make(guided)
    made = {str(p.relative_to(page)) for p in page.rglob('*') if p.is_file()}
    assert {'guide/assembly-guide.html', 'images/exploded-numbered.png', 'images/wiring/02-wires.png',
            'images/figures/front.png'} <= made
    assert 'guide/assembly-guide.pdf' not in made       # there is no browser in the tests
    record = json.loads((page / 'build.json').read_text())
    assert len(record['warnings']) == 1 and 'PART_GRIMOIRE_BROWSER' in record['warnings'][0]
    raw = (page / 'guide' / 'assembly-guide.html').read_text(encoding='utf-8')
    assert 'src="data:image/png;base64,' in raw and 'src="images' not in raw and 'http' not in raw
    text = plain(page / 'guide' / 'assembly-guide.html')
    for part in ('A guide for the &lt;tests&gt;.', 'The steps Close the box Connect the wires', 'Printed parts 2',
                 'Fasteners 2 Screw, M2 x 6, 1 washer A', '1 shell 1 2 lid 1 A Screw, M2 x 6 2 B washer A 1',
                 'Thread 2.0 or less Change HOLE', 'Turn the screw slowly.', '2 1 x lid A 2 x Screw, M2 x 6 B 1 x washer A',
                 'Warning. Disconnect the power first.', 'Caution. Do not bend the pins.', 'VCC Red Pin 1 3.3 V',
                 'GND Black Pin 3 Ground', 'Push the two plugs', '0 160'):
        assert part in text, part
    assert 'phantom rod' not in text and '<b>two</b>' in raw
    assert 'Open <b>' not in raw        # there is no print file in this cast


def test_the_page_text_has_the_same_numbers_wires_and_cautions(guided):
    page = make(guided)
    text = (page / 'README.md').read_text()
    assert '[assembly guide](guide/assembly-guide.html)' in text and '![Exploded view](images/exploded-numbered.png)' in text
    assert '> **Warning.** Disconnect the power first.' in text and '> **Caution.** Do not bend the pins.' in text
    assert '| VCC | Red | Pin 1 | 3.3 V |' in text and '| A | [' not in text and '| A | M2 screw |' in text
    assert '![The pins and the wires of step 2](images/wiring/02-wires.png)' in text
    names = pagefiles.list_pictures(page)
    assert {'numbered', 'wiring:wires', 'figure:front'} <= set(names)
    for name in ('numbered', 'wiring:wires', 'figure:front'):
        assert pagefiles.picture_path(page, name).is_file()
    assert pagefiles.summary(page)['guide'].endswith('assembly-guide.html')


def test_a_browser_makes_the_pdf_file(guided, monkeypatch):
    calls = []

    def run(cmd, **options):
        calls.append(cmd)
        target = next(a for a in cmd if a.startswith('--print-to-pdf=')).split('=', 1)[1]
        with open(target, 'wb') as f:
            f.write(b'%PDF-1.4')
        return subprocess.CompletedProcess(cmd, 0, '', '')
    monkeypatch.setenv(guide.ENV, 'my-browser')
    monkeypatch.setattr(guide.subprocess, 'run', run)
    page = make(guided)
    assert (page / 'guide' / 'assembly-guide.pdf').is_file() and calls[0][0] == 'my-browser'
    assert json.loads((page / 'build.json').read_text())['warnings'] == []
    assert '[assembly guide](guide/assembly-guide.pdf)' in (page / 'README.md').read_text()


@pytest.mark.parametrize('result', [OSError('no such program'), subprocess.TimeoutExpired('b', 1),
                                    subprocess.CompletedProcess([], 1, '', 'first line\nit failed')])
def test_a_browser_failure_is_text_and_leaves_no_file(tmp_path, monkeypatch, result):
    def run(cmd, **options):
        (tmp_path / 'g.pdf').write_text('')
        if isinstance(result, Exception):
            raise result
        return result
    monkeypatch.setattr(guide.subprocess, 'run', run)
    (tmp_path / 'g.html').write_text('x')
    problem = guide.to_pdf(tmp_path / 'g.html', tmp_path / 'g.pdf', 'b')
    assert problem and not (tmp_path / 'g.pdf').exists()
    if not isinstance(result, Exception):
        assert problem == 'it failed'


def test_find_the_browser(tmp_path, monkeypatch):
    assert guide.find_browser() is None     # "none" from the shared fixture
    monkeypatch.setenv(guide.ENV, '/opt/my browser/chrome')
    assert guide.find_browser() == '/opt/my browser/chrome'
    monkeypatch.delenv(guide.ENV)
    monkeypatch.setattr(guide.shutil, 'which', lambda name: f'/usr/bin/{name}' if name == 'chromium' else None)
    assert guide.find_browser('linux') == '/usr/bin/chromium'
    for v in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
        monkeypatch.delenv(v, raising=False)
    assert guide.find_browser('win32') is None
    edge = tmp_path.joinpath('Microsoft', 'Edge', 'Application', 'msedge.exe')
    edge.parent.mkdir(parents=True)
    edge.write_text('')
    monkeypatch.setenv('ProgramFiles', str(tmp_path))
    assert guide.find_browser('win32') == str(edge)
    monkeypatch.setattr(guide.Path, 'home', lambda: tmp_path)
    mac = tmp_path / 'Applications' / 'Brave Browser.app' / 'Contents' / 'MacOS' / 'Brave Browser'
    mac.parent.mkdir(parents=True)
    mac.write_text('')
    monkeypatch.setattr(guide, 'MAC', ('Brave Browser',))
    assert guide.find_browser('darwin').endswith('Brave Browser')


def test_the_print_table_comes_from_the_sliced_file(guided, monkeypatch):
    file = guided / 'rubric.toml'
    file.write_text(file.read_text().replace('enabled = false', 'printer = "P"\nprocess = "Q"\nfilament = "F"\n'
                                             'plates = [{ shell = [20, 20] }, { lid = [20, 20] }]')
                    + '\n[reagents.shell]\nlabel = "The shell"\n')
    seen = {}

    class Fake:
        backend = label = 'Fake Slicer'

        def __init__(self, timeout, slicer=None):
            pass

        def profiles(self):
            class P:
                def flat(self, kind, name):
                    return {'printable_area': ['0x0', '50x0', '50x50', '0x50'], 'layer_height': '0.2', 'wall_loops': '3'}

                def pick(self, kind, name, printer):
                    return name
            return P()

    def manifest(helper, stls, project, gcode, cfg, pauses=None):
        seen.update(cfg)
        project.write_bytes(b'')
        gcode.write_bytes(b'')
        each = [{'files': ['shell.stl'], 'seconds': 60, 'time': '0 h 1 min', 'grams': 4.6},
                {'files': ['lid.stl'], 'seconds': 120, 'time': '0 h 2 min', 'grams': 2.0}]
        return {'seconds': 180, 'time': '0 h 3 min', 'grams': 6.6, 'plates': 2, 'each': each}
    monkeypatch.setattr(familiar, 'Familiar', Fake)
    monkeypatch.setattr(familiar, 'manifest', manifest)
    text = plain(make(guided) / 'guide' / 'assembly-guide.html')
    assert seen['plates'] == [{'shell.stl': (20, 20, 0)}, {'lid.stl': (20, 20, 0)}]
    assert 'Printed parts 2, on 2 plates' in text and '0 h 3 min, 7 g of PLA' in text
    assert '1 The shell 0 h 1 min 5 g 2 lid 0 h 2 min 2 g' in text
    assert 'Settings: 0.2 mm layers, 3 walls, wall generator Arachne.' in text
    assert 'in Fake Slicer. The file has the 2 plates' in text


def test_a_figure_must_exist(guided):
    src = guided / 'box.py'
    text = src.read_text()
    src.write_text(text.replace('{"front": Figure', '{"rear": Figure'))
    with pytest.raises(FigureError, match="shows the figure 'front'.*makes 'rear'"):
        make(guided)
    src.write_text(text + '\n\ndef figures(talismans, size):\n    return [1]\n')
    with pytest.raises(cast.CastError, match='figures'):
        make(guided)


def test_the_numbers_without_a_guide(chapter):
    file = chapter / 'rubric.toml'
    file.write_text(file.read_text() + '\n[page]\nnumbers = true\n')
    page = make(chapter)
    assert (page / 'images' / 'exploded-numbered.png').is_file() and not (page / 'guide').exists()
    assert json.loads((page / 'build.json').read_text())['warnings'] == []
    assert '| No. | Item |' in (page / 'bom.md').read_text()


def test_the_guide_has_its_pictures_with_no_other_output(guided):
    """The cast makes the pictures of the guide, also if [page] outputs does not have them."""
    file = guided / 'rubric.toml'
    file.write_text(file.read_text().replace('cover = "front"\n', '') + '\n[page]\noutputs = ["guide"]\n')
    page = make(guided)
    made = {str(p.relative_to(page)) for p in page.rglob('*') if p.is_file()}
    assert made == {'build.json', 'guide/assembly-guide.html', 'images/thumbnail.png', 'images/exploded-numbered.png',
                    'images/steps/01-lid.png', 'images/steps/02-wires.png', 'images/wiring/02-wires.png',
                    'images/figures/front.png'}
    assert (page / 'guide' / 'assembly-guide.html').read_text(encoding='utf-8').count('src="data:image/png') == 5


def test_a_guide_without_a_ritual(chapter):
    """The default ritual has no rites, so the guide has no steps and no exploded view."""
    src = chapter / 'box.py'
    src.write_text(src.read_text().split('def ritual')[0])
    file = chapter / 'rubric.toml'
    file.write_text(file.read_text().replace('[rites.lid]\ntitle = "Close the box"\ntext = "Put the lid on."\n', '')
                    + '\n[guide]\ntools = ["Knife"]\n')
    text = plain(make(chapter) / 'guide' / 'assembly-guide.html')
    assert 'Knife' in text and 'The steps' not in text


def test_markdown():
    md = guide.markdown
    assert md('A line\nand more.\n\nNew `a < b` *x* [link](https://example.com/a)') == (
        '<p>A line and more.</p><p>New <code>a &lt; b</code> <i>x</i> <a href="https://example.com/a">link</a></p>')
    assert md('Before:\n- one\n  more\n- **two**\n\n### Head\n1. a\n2) b') == (
        '<p>Before:</p><ul><li>one more</li><li><b>two</b></li></ul><h3>Head</h3><ol><li>a</li><li>b</li></ol>')
    assert md('| a | b |\n| --- | --: |\n| <1 | 2 |') == (
        '<table><tr><th>a</th><th class=n>b</th></tr><tr><td>&lt;1</td><td class=n>2</td></tr></table>')
    assert md('> **Caution.** Stop\n> here.') == '<div class="box"><p><b>Caution.</b> Stop here.</p></div>'
    assert md('2 * 3 * 4 and [x](javascript:alert)') == '<p>2 * 3 * 4 and [x](javascript:alert)</p>'
    assert md('') == md(None) == ''
