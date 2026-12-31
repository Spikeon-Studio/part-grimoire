import json
import zipfile

import pytest

from partgrimoire import cast, familiar


def quiet(*args, **kwargs):
    pass


EXPECTED = {'parts/shell.stl', 'parts/shell.step', 'parts/lid.stl', 'parts/lid.step',
            'outlines/shell.dxf', 'outlines/lid.dxf',
            'assembly/test-box.stl', 'assembly/test-box.3mf', 'assembly/test-box.step',
            'images/thumbnail.png', 'images/parts/shell.png', 'images/parts/lid.png',
            'images/steps/01-lid.png', 'images/exploded.png',
            'bom.csv', 'bom.json', 'bom.md', 'README.md', 'build.json'}


def test_casts_every_aspect_into_a_complete_page_and_spell(chapter):
    pages = cast.cast(chapter, renderer='soft', log=quiet)
    assert [p.name for p in pages] == ['test-box--size-10', 'test-box--size-20']
    page = pages[0]
    assert {str(p.relative_to(page)) for p in page.rglob('*') if p.is_file()} == EXPECTED
    colophon = json.loads((page / 'build.json').read_text())
    assert colophon['variant'] == {'size': 10} and colophon['warnings'] == []
    assert set(colophon['files']) == EXPECTED - {'build.json'}
    needed = json.loads((page / 'bom.json').read_text())
    assert {line['name']: line['qty'] for line in needed['lines']} == {'shell': 1, 'lid': 1, 'M2 screw': 2, 'washer A': 1}
    assert needed['unpriced'] == ['washer A']
    text = (page / 'README.md').read_text()
    assert '# Test Box size-10' in text and '### Step 1: Close the box' in text
    assert '- 2 × M2 screw' in text and 'phantom rod' not in text
    assert 'washer A' in text.split('These parts have no price')[1].splitlines()[0]
    spell = cast.spell_path(page)
    assert spell.name == 'test-box--size-10.zip'
    with zipfile.ZipFile(spell) as z:
        assert set(z.namelist()) == {f'test-box--size-10/{rel}' for rel in EXPECTED}
    assert not list((chapter / 'pages').glob('.*partial'))


def test_step_files_are_true_step(chapter):
    page = cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'})[0]
    text = (page / 'assembly' / 'test-box.step').read_text()
    assert 'ISO-10303-21' in text and 'ADVANCED_FACE' in text and "'M2 screw'" in text
    with zipfile.ZipFile(page / 'assembly' / 'test-box.3mf') as z:
        assert 'name="lid"' in z.read('3D/3dmodel.model').decode()


def test_an_unchanged_seal_is_not_cast_again(chapter):
    lines = []
    cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'})
    cast.cast(chapter, renderer='soft', log=lambda *a, **k: lines.append(a[0]), aspect_filter={'size': '10'})
    assert any('already cast' in line for line in lines)
    (chapter / 'walls.py').write_text('WALL = 1.5\n')
    lines.clear()
    cast.cast(chapter, renderer='soft', log=lambda *a, **k: lines.append(a[0]), aspect_filter={'size': '10'})
    assert not any('already cast' in line for line in lines)


def test_a_mesh_solid_on_the_occt_engine_stops_the_cast(chapter):
    src = chapter / 'box.py'
    src.write_text(src.read_text().replace('return {"shell": shell,', 'return {"shell": shell.hull(),'))
    with pytest.raises(cast.CastError, match='--allow-mesh'):
        cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'})
    page = cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'}, allow_mesh=True)[0]
    assert not (page / 'parts' / 'shell.step').exists() and (page / 'parts' / 'lid.step').exists()
    assert json.loads((page / 'build.json').read_text())['warnings']


def test_incantation_errors(chapter):
    (chapter / 'box.py').write_text('def ritual(t):\n    return None\n')
    with pytest.raises(cast.CastError, match='talismans'):
        cast.cast(chapter, log=quiet)
    (chapter / 'box.py').write_text('def talismans(size):\n    return {}\n')
    with pytest.raises(cast.CastError, match='must return'):
        cast.cast(chapter, log=quiet)
    with pytest.raises(cast.CastError, match='no aspect'):
        cast.cast(chapter, log=quiet, aspect_filter={'size': '99'})


def test_the_manifestation_calls_the_familiar(chapter, monkeypatch):
    rubric = chapter / 'rubric.toml'
    rubric.write_text(rubric.read_text().replace('enabled = false', 'printer = "P"\nprocess = "Q"\nfilament = "F"\n'
                                                  'timeout = 60\nfamiliar = "anycubic"\n'
                                                  'settings = { wall_loops = 3 }'))
    calls = []

    class FakeFamiliar:
        backend = 'fake'
        label = 'Fake Slicer'

        def __init__(self, timeout, slicer=None):
            calls.append(('timeout', timeout, slicer))

    def fake_manifest(helper, stls, out_3mf, out_gcode, cfg, pauses=None):
        calls.append(([s.name for s in stls], cfg['printer'], cfg['process'], cfg['filament'], cfg['settings']))
        with zipfile.ZipFile(out_3mf, 'w') as z:
            z.writestr('Metadata/project_settings.config', '{"wall_loops": "3"}')
        out_gcode.write_bytes(b'gcode')
        return {'seconds': 3720, 'time': '1 h 2 min', 'grams': 7.5, 'plates': 1}

    monkeypatch.setattr(familiar, 'Familiar', FakeFamiliar)
    monkeypatch.setattr(familiar, 'manifest', fake_manifest)
    page = cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '20'})[0]
    assert calls == [('timeout', 60, 'anycubic'), (['shell.stl', 'lid.stl'], 'P', 'Q', 'F', {'wall_loops': 3})]
    assert (page / 'print' / 'test-box.3mf').is_file()
    assert (page / 'print' / 'test-box.gcode.3mf').is_file()
    with zipfile.ZipFile(page / 'assembly' / 'test-box.3mf') as z:      # the assembly file has the settings too
        assert json.loads(z.read('Metadata/project_settings.config')) == {'wall_loops': '3'}
        assert 'name="lid"' in z.read('3D/3dmodel.model').decode()
    assert '| Print time (P) | 1 h 2 min |' in (page / 'README.md').read_text()
    plain = cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'}, manifest=False)[0]
    assert not (plain / 'print').exists()


def test_page_outputs_select_what_the_cast_makes(chapter):
    rubric = chapter / 'rubric.toml'
    rubric.write_text(rubric.read_text() + '\n[page]\noutputs = ["stl", "reagents", "text"]\nfolder = "leaves"\n')
    page = cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'})[0]
    assert page.parent == chapter / 'leaves'
    made = {str(p.relative_to(page)) for p in page.rglob('*') if p.is_file()}
    assert made == {'parts/shell.stl', 'parts/lid.stl', 'bom.csv', 'bom.json', 'bom.md',
                    'README.md', 'build.json'}
    assert not cast.spell_path(page).exists()


def test_cameras_come_from_the_rubric_then_visions_then_the_default(chapter):
    rubric = chapter / 'rubric.toml'
    rubric.write_text(rubric.read_text().replace('[rites.lid]', '[rites.lid]\ncamera = [-90, 45]') +
                      '\n[scrying.sigil]\ncamera = [10, 20]\nzoom = 1.5\n')
    (chapter / 'visions.toml').write_text('[sigil]\ncamera = [99, 9]\n[talismans."lid"]\ncamera = [30, 60]\n')
    page = cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'})[0]
    cams = json.loads((page / 'build.json').read_text())['cameras']
    assert cams['sigil'] == {'camera': [10.0, 20.0], 'zoom': 1.5}
    assert cams['talisman:lid']['camera'] == [30.0, 60.0]
    assert cams['talisman:shell']['camera'] == [-50.0, 30.0]
    assert cams['rite:lid']['camera'] == [-90.0, 45.0]


def test_a_changed_visions_file_breaks_the_seal(chapter):
    lines = []
    cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'})
    (chapter / 'visions.toml').write_text('[sigil]\ncamera = [0, 10]\n')
    cast.cast(chapter, renderer='soft', log=lambda *a, **k: lines.append(a[0]), aspect_filter={'size': '10'})
    assert not any('already cast' in line for line in lines)


def test_divine_writes_visions_and_keeps_stored_cameras(chapter, few_cameras):
    rubric = chapter / 'rubric.toml'
    rubric.write_text(rubric.read_text().replace('[rites.lid]', '[rites.lid]\ncamera = [-90, 45]'))
    lines = []
    out = cast.divine(chapter, renderer='soft', log=lambda *a, **k: lines.append(a[0]))
    text = out.read_text()
    assert out == chapter / 'visions.toml'
    assert '[sigil]' in text and '[talismans."shell"]' in text and '[unveiling]' in text
    assert '[rites."lid"]' not in text
    assert any('rite:lid: stored camera [-90, 45] stays' in line for line in lines)
    cast.divine(chapter, everything=True, renderer='soft', log=quiet)
    assert '[rites."lid"]' in out.read_text()


def test_auto_fit_at_cast_time(chapter, few_cameras):
    rubric = chapter / 'rubric.toml'
    rubric.write_text(rubric.read_text() + '\n[page]\noutputs = ["rites", "text"]\n')
    page = cast.cast(chapter, renderer='soft', log=quiet, aspect_filter={'size': '10'}, auto='fit')[0]
    colophon = json.loads((page / 'build.json').read_text())
    assert colophon['auto'] == 'fit' and 'rite:lid' in colophon['cameras']


TRAP_INCANTATION = '''from badcad import cube

from partgrimoire import Ritual
from partgrimoire.fasteners import HexNut, install, install_magnet

ITEMS = [install("M3", at=(-8, 0, 20), direction=(0, 0, -1), length=16, end=HexNut(entrapped=True)),
         install_magnet("6x3", at=(8, 0, 16), direction=(0, 0, -1)),
         install_magnet("6x3", at=(8, 0, 16), direction=(0, 0, 1))]


def talismans():
    base = cube(30, 20, 16, center=True).move(z=8)
    lid = cube(30, 20, 4, center=True).move(z=18)
    for item in ITEMS:
        base -= item.cut()
        lid -= item.cut()
    return {"base": base, "lid": lid}


def ritual(talismans):
    r = Ritual()
    r.rite("lid")
    r.talisman("base", talismans["base"])
    r.talisman("lid", talismans["lid"], rite="lid")
    for item in ITEMS:
        r.fastener(item, rite="lid")
    return r
'''


def test_entrapped_items_get_a_pause_step_before_the_rites(tmp_path):
    chapter = tmp_path / 'trap'
    chapter.mkdir()
    (chapter / 'rubric.toml').write_text('[chapter]\nname = "trap"\ntitle = "Trap"\nversion = "1"\n'
                                         'incantation = "trap.py"\n')
    (chapter / 'trap.py').write_text(TRAP_INCANTATION)
    page = cast.cast(chapter, renderer='soft', log=quiet, manifest=False)[0]
    colophon = json.loads((page / 'build.json').read_text())
    assert any('push each other away' in w for w in colophon['warnings'])
    assert any('made no print file' in w for w in colophon['warnings'])
    text = (page / 'README.md').read_text()
    assert text.index('## During the print') < text.index('## Assembly')
    assert '### Pause 1: base at 6.6 mm' in text and '- 1 × M3 hex nut' in text
    assert (page / 'images' / 'pauses' / '01-base.png').is_file()
    lines = {line['name']: line for line in json.loads((page / 'bom.json').read_text())['lines']}
    assert lines['M3 hex nut']['used_in'] == ['print'] and lines['6x3 mm magnet']['qty'] == 2
