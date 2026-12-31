import json
import zipfile

import pytest

from partgrimoire import familiar


@pytest.fixture
def profiles(tmp_path):
    root = tmp_path / 'profiles'
    files = {
        'machine/base.json': {'name': 'fdm_machine_common', 'instantiation': 'false', 'nozzle': '0.4', 'bed': 'x'},
        'machine/p1s.json': {'name': 'Printer A', 'inherits': 'fdm_machine_common', 'bed': '256'},
        'process/q.json': {'name': '0.20mm Standard @A', 'layer_height': '0.2', 'compatible_printers': ['Printer A']},
        'process/q2.json': {'name': '0.20mm Standard @B', 'layer_height': '0.2', 'compatible_printers': ['Printer B']},
        'filament/base.json': {'name': 'PLA base', 'instantiation': 'false', 'filament_type': ['PLA']},
        'filament/pla.json': {'name': 'Brand PLA @B', 'inherits': 'PLA base', 'compatible_printers': ['Printer B']},
        'filament/pla_a.json': {'name': 'Brand PLA @A', 'inherits': 'PLA base', 'compatible_printers': ['Printer A']},
    }
    for rel, data in files.items():
        path = root / 'BBL' / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
    return root


def test_flat_follows_inherits(profiles):
    p = familiar.Presets(profiles)
    assert p.flat('machine', 'Printer A') == {'name': 'Printer A', 'instantiation': 'false', 'nozzle': '0.4', 'bed': '256'}
    assert p.names('machine') == ['Printer A']


def test_pick_finds_the_profile_for_the_printer(profiles):
    p = familiar.Presets(profiles)
    assert p.pick('process', '0.20mm Standard @B', 'Printer A') == '0.20mm Standard @A'
    assert p.pick('filament', 'Brand PLA @B', 'Printer A') == 'Brand PLA @A'
    with pytest.raises(familiar.FamiliarError, match='fits'):
        p.pick('process', '0.20mm Standard @B', 'Printer C')
    with pytest.raises(familiar.FamiliarError, match='no machine profile'):
        p.flat('machine', 'Nope')


def test_write_settings(profiles, tmp_path):
    args = familiar.write_settings(familiar.Presets(profiles), 'Printer A', '0.20mm Standard @B', 'Brand PLA @B', '#123456',
                                tmp_path)
    assert args[0] == '--load-settings' and args[2] == '--load-filaments'
    fil = json.loads((tmp_path / 'filament.json').read_text())
    assert fil['name'] == 'Brand PLA @A' and fil['filament_colour'] == ['#123456'] and fil['filament_type'] == ['PLA']
    proc = json.loads((tmp_path / 'process.json').read_text())
    assert proc['compatible_printers'] == ['Printer A'] and proc['from'] == 'User'


def _process(profiles, workdir, overrides=None, **preset):
    """The process settings that `write_settings` writes, with more keys in the system preset."""
    path = profiles / 'BBL' / 'process' / 'q.json'
    path.write_text(json.dumps({**json.loads(path.read_text()), **preset}))
    familiar.write_settings(familiar.Presets(profiles), 'Printer A', '0.20mm Standard @A', 'Brand PLA @A', '#123456',
                            workdir, overrides)
    return json.loads((workdir / 'process.json').read_text())


@pytest.mark.parametrize('preset, named', [({'wall_generator': 'classic'}, 'wall_generator'),
                                           ({}, 'wall_generator'), ({'wall_generator': 'arachne'}, '')])
def test_the_wall_generator_is_arachne(profiles, tmp_path, preset, named):
    proc = _process(profiles, tmp_path, **preset)
    assert proc['wall_generator'] == 'arachne'
    assert proc['different_settings_to_system'] == [named, '', '']


def test_the_settings_name_each_change_to_the_system_preset(profiles, tmp_path):
    proc = _process(profiles, tmp_path, {'wall_loops': 3, 'layer_height': 0.2, 'brim_width': '5'},
                    wall_generator='classic', wall_loops='2', brim_width='0')
    assert (proc['wall_loops'], proc['layer_height'], proc['brim_width']) == ('3', '0.2', '5')
    assert proc['different_settings_to_system'] == ['brim_width;wall_generator;wall_loops', '', '']


@pytest.mark.parametrize('value, written', [
    (True, '1'), (False, '0'), (3, '3'), (0.2, '0.2'), ('15%', '15%'),
    ([True, False, 2, 0.5, '15%'], ['1', '0', '2', '0.5', '15%']),
])
def test_the_slicer_gets_each_override_as_text(profiles, tmp_path, value, written):
    assert _process(profiles, tmp_path, {'key': value})['key'] == written


@pytest.mark.parametrize('value, preset, named', [
    (True, '1', False), (True, '0', True), (False, '0', False), (False, '1', True),
    ([True, False], ['1', '0'], False), ([True, False], ['1', '1'], True),
])
def test_a_boolean_is_a_change_only_if_the_system_preset_is_different(profiles, tmp_path, value, preset, named):
    proc = _process(profiles, tmp_path, {'enable_support': value}, enable_support=preset, wall_generator='arachne')
    assert proc['different_settings_to_system'] == ['enable_support' if named else '', '', '']


def test_the_rubric_can_not_change_the_wall_generator(profiles, tmp_path):
    assert _process(profiles, tmp_path, {'wall_generator': 'arachne'})['wall_generator'] == 'arachne'
    with pytest.raises(familiar.FamiliarError, match="wall_generator = 'classic'.*remove the key from the rubric"):
        _process(profiles, tmp_path, {'wall_generator': 'classic'})


class FakeSlicer:
    """A slicer that copies the process settings into the print file, with `changes`. It changes only the files whose
    name is in `files`."""
    label = 'Fake Slicer'

    def __init__(self, profiles, changes=None, files=('project.3mf', 'sliced.3mf')):
        self.presets, self.changes, self.files = familiar.Presets(profiles), changes or {}, files

    def profiles(self):
        return self.presets

    def run(self, args, workdir):
        out = familiar.Path(args[args.index('--export-3mf') + 1])
        config = json.loads((workdir / 'process.json').read_text())
        if out.name in self.files:
            config.update(self.changes)
        with zipfile.ZipFile(out, 'w') as z:
            z.writestr('Metadata/model_settings.config', MODEL_SETTINGS)
            if config.get('wall_generator') != 'no config':
                z.writestr('Metadata/project_settings.config', json.dumps(config))
        return familiar.subprocess.CompletedProcess(args, 0, '', '')


def _manifest(slicer, tmp_path, pauses=None):
    stl = tmp_path / 'base.stl'
    stl.write_text('solid')
    project, gcode = tmp_path / 'p.3mf', tmp_path / 'p.gcode.3mf'
    cfg = {'printer': 'Printer A', 'process': '0.20mm Standard @A', 'filament': 'Brand PLA @A', 'tincture': '#123456'}
    familiar.manifest(slicer, [stl], project, gcode, cfg, pauses)
    return project, gcode


@pytest.mark.parametrize('pauses', [None, {'base.stl': [(1.0, 'magnet')]}])
def test_the_print_files_use_arachne(profiles, tmp_path, pauses):
    for path in _manifest(FakeSlicer(profiles), tmp_path, pauses):
        with zipfile.ZipFile(path) as z:
            config = json.loads(z.read('Metadata/project_settings.config'))
        assert config['wall_generator'] == 'arachne'
        assert config['different_settings_to_system'] == ['wall_generator', '', '']


@pytest.mark.parametrize('changes, message', [
    ({'wall_generator': 'classic'}, "Fake Slicer wrote a print file with wall_generator = 'classic', not 'arachne'"),
    ({'wall_generator': None}, 'wall_generator = None'),
    ({'wall_generator': 'no config'}, 'can not read the settings in the print file'),
    ({'different_settings_to_system': ['', '', '']}, 'does not name wall_generator'),
    ({'different_settings_to_system': None}, 'does not name wall_generator'),
])
@pytest.mark.parametrize('file, made', [('project.3mf', []), ('sliced.3mf', ['p.3mf'])])
def test_a_print_file_with_a_different_wall_generator_stops_the_cast(profiles, tmp_path, changes, message, file, made):
    with pytest.raises(familiar.FamiliarError, match=message):
        _manifest(FakeSlicer(profiles, changes, (file,)), tmp_path)
    assert sorted(p.name for p in tmp_path.glob('*.3mf')) == made


def test_a_system_preset_with_arachne_needs_no_name_in_the_print_file(profiles, tmp_path):
    path = profiles / 'BBL' / 'process' / 'q.json'
    path.write_text(json.dumps({**json.loads(path.read_text()), 'wall_generator': 'arachne'}))
    slicer = FakeSlicer(profiles, {'different_settings_to_system': ['', '', '']})
    assert all(p.is_file() for p in _manifest(slicer, tmp_path))


def test_empty_profiles(tmp_path):
    with pytest.raises(familiar.FamiliarError, match='no BBL profiles'):
        familiar.Presets(tmp_path)


def test_slice_info(tmp_path):
    path = tmp_path / 's.3mf'
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('Metadata/slice_info.config', '<config><plate><metadata key="prediction" value="3000"/>'
                   '<metadata key="weight" value="4.5"/><object identify_id="7" name="lid.stl" skipped="false" />'
                   '<object identify_id="8" name="A &amp; B.stl" skipped="false" /></plate><plate><metadata key="prediction" value="900"/>'
                   '<metadata key="weight" value="1.25"/></plate></config>')
    each = [{'files': ['lid.stl', 'A & B.stl'], 'seconds': 3000, 'time': '0 h 50 min', 'grams': 4.5},
            {'files': [], 'seconds': 900, 'time': '0 h 15 min', 'grams': 1.25}]
    assert familiar.slice_info(path) == {'seconds': 3900, 'time': '1 h 5 min', 'grams': 5.75, 'plates': 2, 'each': each}


def test_settings_file_and_env(tmp_path, monkeypatch):
    f = tmp_path / 'settings.toml'
    f.write_text('[familiar]\nbackend = "native"\ncommand = "/opt/bambu/bambu-studio"\nprofiles = "/p"\n')
    monkeypatch.setattr(familiar, 'SETTINGS', f)
    monkeypatch.delenv('PART_GRIMOIRE_FAMILIAR', raising=False)
    s = familiar.Familiar()
    assert (s.backend, s.command, s._profiles) == ('native', '/opt/bambu/bambu-studio', familiar.Path('/p'))
    monkeypatch.setenv('PART_GRIMOIRE_FAMILIAR', 'none')
    with pytest.raises(familiar.FamiliarError, match='is not installed'):
        familiar.Familiar()


@pytest.mark.parametrize('top, first, height, z', [(7.0, 0.2, 0.2, 7.2), (7.1, 0.2, 0.2, 7.2), (7.19, 0.2, 0.2, 7.4),
                                                    (5.6, 0.2, 0.28, 5.8), (2.0, 0.3, 0.12, 2.1)])
def test_the_pause_is_before_the_first_layer_over_the_pocket(top, first, height, z):
    assert familiar.pause_height(top, first, height) == pytest.approx(z)


MODEL_SETTINGS = '''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="2"><metadata key="name" value="base.stl"/></object>
  <object id="4"><metadata key="name" value="lid.stl"/></object>
  <plate><metadata key="plater_id" value="1"/>
    <model_instance><metadata key="object_id" value="2"/></model_instance></plate>
  <plate><metadata key="plater_id" value="2"/>
    <model_instance><metadata key="object_id" value="4"/></model_instance></plate>
</config>
'''


def test_add_pauses_writes_the_custom_gcode_of_each_plate(tmp_path):
    project = tmp_path / 'project.3mf'
    with zipfile.ZipFile(project, 'w') as z:
        z.writestr('Metadata/model_settings.config', MODEL_SETTINGS)
        z.writestr('3D/3dmodel.model', 'model')
    stops = familiar.add_pauses(project, {'base.stl': [(6.6, 'M3 hex nut'), (6.6, 'M3 hex nut'), (4.4, 'magnet')],
                                          'lid.stl': [(1.0, 'magnet')]}, (0.2, 0.2))
    assert stops == [{'plate': 1, 'z': 4.6, 'items': ['magnet']},
                     {'plate': 1, 'z': 6.8, 'items': ['M3 hex nut', 'M3 hex nut']},
                     {'plate': 2, 'z': 1.2, 'items': ['magnet']}]
    with zipfile.ZipFile(project) as z:
        xml = z.read('Metadata/custom_gcode_per_layer.xml').decode()
        assert z.read('3D/3dmodel.model') == b'model'
    assert xml.count('<plate>') == 2 and xml.count('gcode="M400 U1"') == 3
    assert 'top_z="6.8"' in xml and 'Put in: 2 x M3 hex nut' in xml


def test_add_pauses_needs_the_talisman_on_a_plate(tmp_path):
    project = tmp_path / 'project.3mf'
    with zipfile.ZipFile(project, 'w') as z:
        z.writestr('Metadata/model_settings.config', MODEL_SETTINGS)
    with pytest.raises(familiar.FamiliarError, match='other.stl'):
        familiar.add_pauses(project, {'other.stl': [(1.0, 'nut')]}, (0.2, 0.2))


def test_layers_come_from_the_process_and_its_overrides(profiles):
    presets = familiar.Presets(profiles)
    cfg = {'printer': 'Printer A', 'process': '0.20mm Standard @A'}
    assert familiar.layers(presets, cfg) == (0.2, 0.2)
    cfg['settings'] = {'layer_height': 0.12, 'initial_layer_print_height': '0.3'}
    assert familiar.layers(presets, cfg) == (0.3, 0.12)
    cfg['settings'] = {'enable_support': True, 'layer_height': [0.12], 'initial_layer_print_height': ['0.3']}
    assert familiar.layers(presets, cfg) == (0.3, 0.12)


def test_the_anycubic_familiar_has_its_own_settings_table(tmp_path, monkeypatch):
    f = tmp_path / 'settings.toml'
    f.write_text('[familiar]\nbackend = "docker"\n\n[familiar.anycubic]\nbackend = "native"\n'
                 'command = "/usr/bin/AnycubicSlicerNext"\nprofiles = "/p"\n')
    monkeypatch.setattr(familiar, 'SETTINGS', f)
    monkeypatch.delenv('PART_GRIMOIRE_FAMILIAR', raising=False)
    assert familiar.settings() == {'backend': 'docker'}
    s = familiar.Familiar(slicer='anycubic')
    assert (s.label, s.backend, s.command, s._profiles) == ('Anycubic Slicer Next', 'native',
                                                            '/usr/bin/AnycubicSlicerNext', familiar.Path('/p'))
    with pytest.raises(familiar.FamiliarError, match='no familiar'):
        familiar.Familiar(slicer='cura')


def test_the_anycubic_familiar_has_no_docker_backend(tmp_path, monkeypatch):
    monkeypatch.setattr(familiar, 'SETTINGS', tmp_path / 'none.toml')
    monkeypatch.setenv('PART_GRIMOIRE_FAMILIAR', 'docker')
    with pytest.raises(familiar.FamiliarError, match=r"not installed \(backend 'docker'\)"):
        familiar.Familiar(slicer='anycubic')


def test_the_anycubic_presets_and_the_pause_gcode(tmp_path):
    root = tmp_path / 'profiles'
    files = {
        'machine/base.json': {'name': 'fdm_machine_common', 'instantiation': 'false', 'machine_pause_gcode': 'M601'},
        'machine/s1.json': {'name': 'Anycubic Kobra S1 0.4 nozzle', 'inherits': 'fdm_machine_common'},
        'process/q.json': {'name': '0.20mm Standard @Anycubic Kobra S1', 'layer_height': '0.2'},
    }
    for rel, data in files.items():
        path = root / 'Anycubic' / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
    p = familiar.Presets(root, 'Anycubic', 'Anycubic Slicer Next', 'anycubic')
    assert p.names('machine') == ['Anycubic Kobra S1 0.4 nozzle']
    assert p.pause_gcode('Anycubic Kobra S1 0.4 nozzle') == 'M601'
    with pytest.raises(familiar.FamiliarError, match='lore machine --familiar anycubic'):
        p.flat('machine', 'Bambu Lab P1S 0.4 nozzle')
    with pytest.raises(familiar.FamiliarError, match='no Elegoo profiles'):
        familiar.Presets(root, 'Elegoo')


def test_the_pause_gcode_is_m400_u1_if_the_machine_has_none(profiles, tmp_path):
    assert familiar.Presets(profiles).pause_gcode('Printer A') == 'M400 U1'
    project = tmp_path / 'project.3mf'
    with zipfile.ZipFile(project, 'w') as z:
        z.writestr('Metadata/model_settings.config', MODEL_SETTINGS)
    familiar.add_pauses(project, {'base.stl': [(1.0, 'magnet')]}, (0.2, 0.2), 'M601')
    with zipfile.ZipFile(project) as z:
        assert 'gcode="M601"' in z.read('Metadata/custom_gcode_per_layer.xml').decode()


def _exe(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('')
    path.chmod(0o755)
    return path


def _vendor(profiles, vendor):
    (profiles / vendor / 'machine').mkdir(parents=True)
    (profiles / vendor / 'machine' / 'm.json').write_text(json.dumps({'name': f'{vendor} printer'}))


@pytest.mark.parametrize('key, app, exe', [('bambu', 'BambuStudio.app', 'BambuStudio'),
                                           ('anycubic', 'Anycubic Slicer Next.app', 'AnycubicSlicerNext')])
def test_find_the_slicer_and_its_profiles_on_macos(tmp_path, monkeypatch, key, app, exe):
    monkeypatch.setattr(familiar.Path, 'home', lambda: tmp_path)
    s = familiar.slicer(key)
    assert familiar.find_native(s, 'darwin') is None
    binary = _exe(tmp_path / 'Applications' / app / 'Contents' / 'MacOS' / exe)
    assert familiar.find_native(s, 'darwin') == str(binary)
    _vendor(binary.parent.parent / 'Resources' / 'profiles', s.vendor)
    # macOS ignores the case of names (resources is Resources), and /var is a link to /private/var
    assert familiar.native_profiles(s, str(binary)).samefile(binary.parent.parent / 'Resources' / 'profiles')


@pytest.mark.parametrize('key, folder, exe', [('bambu', 'Bambu Studio', 'bambu-studio.exe'),
                                              ('anycubic', 'AnycubicSlicerNext', 'AnycubicSlicerNext.exe')])
def test_find_the_slicer_and_its_profiles_on_windows(tmp_path, monkeypatch, key, folder, exe):
    for var in ('ProgramFiles', 'ProgramW6432', 'ProgramFiles(x86)', 'LOCALAPPDATA', 'PATH'):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv('ProgramFiles', str(tmp_path / 'Program Files'))
    s = familiar.slicer(key)
    assert familiar.find_native(s, 'win32') is None
    binary = _exe(tmp_path / 'Program Files' / folder / exe)
    assert familiar.find_native(s, 'win32') == str(binary)
    _vendor(binary.parent / 'resources' / 'profiles', s.vendor)
    assert familiar.native_profiles(s, str(binary)).samefile(binary.parent / 'resources' / 'profiles')


@pytest.mark.skipif(familiar.sys.platform == 'win32', reason='a Linux binary has no .exe for the PATH search')
def test_find_the_slicer_and_its_profiles_on_linux(tmp_path, monkeypatch):
    s = familiar.slicer('anycubic')
    binary = _exe(tmp_path / 'usr' / 'bin' / 'AnycubicSlicerNext')
    monkeypatch.setenv('PATH', str(binary.parent))
    assert familiar.find_native(s, 'linux') == str(binary)
    _vendor(tmp_path / 'usr' / 'share' / 'AnycubicSlicerNext' / 'resources' / 'profiles', 'Anycubic')
    assert familiar.native_profiles(s, 'AnycubicSlicerNext').samefile(
        tmp_path / 'usr' / 'share' / 'AnycubicSlicerNext' / 'resources' / 'profiles')


def test_a_command_with_spaces_in_its_path_is_one_word(tmp_path):
    binary = _exe(tmp_path / 'Program Files' / 'Bambu Studio' / 'bambu-studio.exe')
    assert familiar.split_command(str(binary)) == [str(binary)]
    assert familiar.split_command('flatpak run app') == ['flatpak', 'run', 'app']


def test_the_install_hint_of_each_os():
    bambu, anycubic = familiar.slicer('bambu'), familiar.slicer('anycubic')
    assert familiar.install_hint(bambu, 'linux') == 'Run ./install.sh'
    assert familiar.install_hint(anycubic, 'linux') == 'Run ./install.sh --anycubic flatpak'
    assert familiar.install_hint(anycubic, 'darwin') == f'Install Anycubic Slicer Next from {anycubic.url}'
    assert familiar.install_hint(bambu, 'win32') == f'Install Bambu Studio from {bambu.url}'


def test_docker_sees_the_work_folder_as_work_with_forward_slashes():
    work = familiar.Path('C:\\Users\\me\\AppData\\Local\\Temp\\part-grimoire-bambu-x')
    arg = f'{work}\\machine.json;{work}\\process.json'
    assert familiar._in_container(arg, work) == '/work/machine.json;/work/process.json'
    assert familiar._in_container('--arrange', work) == '--arrange'


def test_the_native_backend_runs_the_command_with_spaces(tmp_path, monkeypatch):
    binary = _exe(tmp_path / 'Program Files' / 'Slicer' / 'slicer.exe')
    seen = {}

    def fake_run(cmd, **kw):
        seen['cmd'], seen['encoding'] = cmd, kw.get('encoding')
        return familiar.subprocess.CompletedProcess(cmd, 0, '', '')
    monkeypatch.setattr(familiar.subprocess, 'run', fake_run)
    monkeypatch.setattr(familiar, '_xvfb', lambda: [])
    monkeypatch.setattr(familiar, '_memory_scope', lambda: [])
    f = familiar.Familiar(backend='native', command=str(binary), profiles=tmp_path, slicer='anycubic')
    f.run(['--slice', '0'], tmp_path)
    assert seen == {'cmd': [str(binary), '--slice', '0'], 'encoding': 'utf-8'}


def test_repair_xml_escapes_the_quote_marks_that_the_cli_writes(tmp_path):
    import xml.etree.ElementTree as ET
    import zipfile
    from partgrimoire.familiar import repair_xml
    bad = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <object id="2">\n'
           '    <metadata key="name" value="end-bracket.stl"/>\n'
           '    <metadata key="compatible_printers" value=""Bambu Lab P1S 0.4 nozzle""/>\n'
           '    <metadata key="note" value="a & b"/>\n  </object>\n</config>\n')
    src, dst = tmp_path / 'bad.3mf', tmp_path / 'good.3mf'
    with zipfile.ZipFile(src, 'w') as z:
        z.writestr('Metadata/model_settings.config', bad)
        z.writestr('3D/Objects/object_1.model', '<model><v x="1"/></model>')
    repair_xml(src, dst)
    with zipfile.ZipFile(dst) as z:
        root = ET.fromstring(z.read('Metadata/model_settings.config'))
        assert z.read('3D/Objects/object_1.model') == b'<model><v x="1"/></model>'
    values = {m.get('key'): m.get('value') for m in root.iter('metadata')}
    assert values == {'name': 'end-bracket.stl', 'compatible_printers': '"Bambu Lab P1S 0.4 nozzle"', 'note': 'a & b'}


def _cli_3mf(path):
    """A 3MF like the one that the Bambu Studio CLI writes without OpenGL: links to plate pictures, but no pictures."""
    import zipfile
    cube = [(0, 0, 0), (10, 0, 0), (10, 10, 0), (0, 10, 0), (0, 0, 10), (10, 0, 10), (10, 10, 10), (0, 10, 10)]
    tris = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
            (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    ns = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" ' \
         'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"'
    obj = (f'<model {ns}><resources><object id="1" type="model"><mesh><vertices>'
           + ''.join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in cube)
           + '</vertices><triangles>' + ''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
           + '</triangles></mesh></object></resources></model>')
    main = (f'<model {ns}><resources><object id="2" type="model"><components>'
            '<component p:path="/3D/Objects/object_1.model" objectid="1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'
            '</components></object></resources><build>'
            '<item objectid="2" transform="1 0 0 0 1 0 0 0 1 128 128 0"/></build></model>')
    settings = ('<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="2"/><plate>'
                '<metadata key="plater_id" value="1"/><metadata key="gcode_file" value=""/>'
                '<model_instance><metadata key="object_id" value="2"/></model_instance></plate></config>')
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('3D/3dmodel.model', main)
        z.writestr('3D/Objects/object_1.model', obj)
        z.writestr('Metadata/model_settings.config', settings)
        z.writestr('Metadata/project_settings.config', json.dumps({'filament_colour': ['#1E1E1E']}))
        z.writestr('_rels/.rels', '<Relationships><Relationship Target="/Metadata/plate_1.png"/></Relationships>')


def test_repair_xml_adds_the_plate_pictures_that_the_cli_leaves_out(tmp_path):
    import io
    import xml.etree.ElementTree as ET
    from PIL import Image
    from partgrimoire.familiar import repair_xml
    src, dst = tmp_path / 'cli.3mf', tmp_path / 'out.3mf'
    _cli_3mf(src)
    repair_xml(src, dst)
    with zipfile.ZipFile(dst) as z:
        names = set(z.namelist())
        sizes = {n: Image.open(io.BytesIO(z.read(n))).size for n in names if n.endswith('.png')}
        plate = ET.fromstring(z.read('Metadata/model_settings.config')).find('plate')
    assert sizes == {'Metadata/plate_1.png': (512, 512), 'Metadata/plate_1_small.png': (128, 128),
                     'Metadata/plate_no_light_1.png': (512, 512), 'Metadata/top_1.png': (512, 512),
                     'Metadata/pick_1.png': (512, 512)}
    meta = {m.get('key'): m.get('value') for m in plate.findall('metadata')}
    assert meta['thumbnail_file'] == 'Metadata/plate_1.png'
    assert meta['top_file'] == 'Metadata/top_1.png'
    assert meta['pick_file'] == 'Metadata/pick_1.png'


def test_plate_pictures_are_not_added_twice(tmp_path):
    from partgrimoire import plates
    path = tmp_path / 'cli.3mf'
    _cli_3mf(path)
    assert len(plates.add(path)) == 5
    assert plates.add(path) == []


def test_trim_object_settings_keeps_only_the_changes(tmp_path):
    import xml.etree.ElementTree as ET
    from partgrimoire import plates
    path = tmp_path / 'cli.3mf'
    _cli_3mf(path)
    with zipfile.ZipFile(path) as z:
        files = {n: z.read(n) for n in z.namelist()}
    files['Metadata/project_settings.config'] = json.dumps(
        {'filament_colour': ['#1E1E1E'], 'wall_loops': '3', 'bridge_speed': ['50', '50'], 'pre_start_fan_time': '2'})
    files['Metadata/model_settings.config'] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config><object id="2"><metadata key="name" value="a.stl"/>'
        '<metadata key="wall_loops" value="3"/><metadata key="bridge_speed" value="50,50"/>'
        '<metadata key="compatible_printers" value="&quot;Bambu Lab P1S 0.4 nozzle&quot;"/>'
        '<metadata key="pre_start_fan_time" value="0"/></object><plate><metadata key="plater_id" value="1"/>'
        '<model_instance><metadata key="object_id" value="2"/></model_instance></plate></config>')
    with zipfile.ZipFile(path, 'w') as z:
        for n, d in files.items():
            z.writestr(n, d)
    assert sorted(plates.trim_object_settings(path)) == ['bridge_speed', 'compatible_printers', 'wall_loops']
    with zipfile.ZipFile(path) as z:
        obj = ET.fromstring(z.read('Metadata/model_settings.config')).find('object')
    assert {m.get('key'): m.get('value') for m in obj.findall('metadata')} == \
        {'name': 'a.stl', 'extruder': '1', 'pre_start_fan_time': '0'}
    assert plates.trim_object_settings(path) == []
