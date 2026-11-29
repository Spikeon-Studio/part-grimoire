import json
import zipfile

import pytest

from partgrimoire import bambu, build


def quiet(*args, **kwargs):
    pass


def test_builds_every_variant_into_a_complete_folder(box_project):
    dests = build.build(box_project, renderer='soft', log=quiet)
    assert [d.name for d in dests] == ['test-box--size-10', 'test-box--size-20']
    d = dests[0]
    expected = {'pieces/shell.stl', 'pieces/shell.step', 'pieces/lid.stl', 'pieces/lid.step',
                'assembly/test-box.stl', 'assembly/test-box.3mf', 'assembly/test-box.step',
                'images/thumbnail.png', 'images/pieces/shell.png', 'images/pieces/lid.png',
                'images/exploded/01-lid.png', 'images/exploded-overview.png',
                'bom.csv', 'bom.json', 'bom.md', 'README.md', 'manifest.json'}
    assert {str(p.relative_to(d)) for p in d.rglob('*') if p.is_file()} == expected
    manifest = json.loads((d / 'manifest.json').read_text())
    assert manifest['variant'] == {'size': 10} and manifest['warnings'] == []
    assert set(manifest['files']) == expected - {'manifest.json'}
    bom = json.loads((d / 'bom.json').read_text())
    assert {line['name']: line['qty'] for line in bom['lines']} == {'shell': 1, 'lid': 1, 'M2 screw': 2, 'washer A': 1}
    assert bom['unpriced'] == ['washer A']
    readme = (d / 'README.md').read_text()
    assert '# Test Box size-10' in readme and '### Step 1: Close the box' in readme
    assert '- 2 × M2 screw' in readme and 'context rod' not in readme
    assert 'washer A' in readme.split('These items have no price')[1].splitlines()[0]
    assert not list(box_project.glob('build/.*partial'))


def test_step_files_are_true_step(box_project):
    d = build.build(box_project, renderer='soft', log=quiet, variant_filter={'size': '10'})[0]
    text = (d / 'assembly' / 'test-box.step').read_text()
    assert 'ISO-10303-21' in text and 'ADVANCED_FACE' in text and "'M2 screw'" in text
    with zipfile.ZipFile(d / 'assembly' / 'test-box.3mf') as z:
        assert 'name="lid"' in z.read('3D/3dmodel.model').decode()


def test_unchanged_inputs_are_not_built_again(box_project):
    lines = []
    build.build(box_project, renderer='soft', log=quiet, variant_filter={'size': '10'})
    build.build(box_project, renderer='soft', log=lambda *a, **k: lines.append(a[0]), variant_filter={'size': '10'})
    assert any('up to date' in line for line in lines)
    (box_project / 'walls.py').write_text('WALL = 1.5\n')
    lines.clear()
    build.build(box_project, renderer='soft', log=lambda *a, **k: lines.append(a[0]), variant_filter={'size': '10'})
    assert not any('up to date' in line for line in lines)


def test_a_mesh_solid_on_the_occt_engine_stops_the_build(box_project):
    src = box_project / 'box.py'
    src.write_text(src.read_text().replace('return {"shell": shell,', 'return {"shell": shell.hull(),'))
    with pytest.raises(build.BuildError, match='--allow-mesh'):
        build.build(box_project, renderer='soft', log=quiet, variant_filter={'size': '10'})
    d = build.build(box_project, renderer='soft', log=quiet, variant_filter={'size': '10'}, allow_mesh=True)[0]
    assert not (d / 'pieces' / 'shell.step').exists() and (d / 'pieces' / 'lid.step').exists()
    assert json.loads((d / 'manifest.json').read_text())['warnings']


def test_source_errors(box_project):
    (box_project / 'box.py').write_text('def assembly(p):\n    return None\n')
    with pytest.raises(build.BuildError, match='pieces'):
        build.build(box_project, log=quiet)
    (box_project / 'box.py').write_text('def pieces(size):\n    return {}\n')
    with pytest.raises(build.BuildError, match='must return'):
        build.build(box_project, log=quiet)
    with pytest.raises(build.BuildError, match='no variant'):
        build.build(box_project, log=quiet, variant_filter={'size': '99'})


def test_print_stage_uses_the_slicer(box_project, monkeypatch):
    toml = box_project / 'part.toml'
    toml.write_text(toml.read_text().replace('enabled = false', 'printer = "P"\nprocess = "Q"\nfilament = "F"'))
    calls = []

    class FakeSlicer:
        backend = 'fake'

    def fake_print_files(slicer, stls, out_3mf, out_gcode, printer, process, filament, color):
        calls.append(([s.name for s in stls], printer, process, filament))
        out_3mf.write_bytes(b'3mf')
        out_gcode.write_bytes(b'gcode')
        return {'seconds': 3720, 'time': '1 h 2 min', 'grams': 7.5, 'plates': 1}

    monkeypatch.setattr(bambu, 'Slicer', FakeSlicer)
    monkeypatch.setattr(bambu, 'print_files', fake_print_files)
    d = build.build(box_project, renderer='soft', log=quiet, variant_filter={'size': '20'})[0]
    assert calls == [(['shell.stl', 'lid.stl'], 'P', 'Q', 'F')]
    assert (d / 'print' / 'test-box.3mf').is_file() and (d / 'print' / 'test-box.gcode.3mf').is_file()
    assert '| Print time (P) | 1 h 2 min |' in (d / 'README.md').read_text()
    no_print = build.build(box_project, renderer='soft', log=quiet, variant_filter={'size': '10'}, printing=False)[0]
    assert not (no_print / 'print').exists()
