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


def test_empty_profiles(tmp_path):
    with pytest.raises(familiar.FamiliarError, match='no BBL profiles'):
        familiar.Presets(tmp_path)


def test_slice_info(tmp_path):
    path = tmp_path / 's.3mf'
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('Metadata/slice_info.config', '<config><plate><metadata key="prediction" value="3000"/>'
                   '<metadata key="weight" value="4.5"/></plate><plate><metadata key="prediction" value="900"/>'
                   '<metadata key="weight" value="1.25"/></plate></config>')
    assert familiar.slice_info(path) == {'seconds': 3900, 'time': '1 h 5 min', 'grams': 5.75, 'plates': 2}


def test_settings_file_and_env(tmp_path, monkeypatch):
    f = tmp_path / 'settings.toml'
    f.write_text('[familiar]\nbackend = "native"\ncommand = "/opt/bambu/bambu-studio"\nprofiles = "/p"\n')
    monkeypatch.setattr(familiar, 'SETTINGS', f)
    monkeypatch.delenv('PART_GRIMOIRE_FAMILIAR', raising=False)
    s = familiar.Familiar()
    assert (s.backend, s.command, str(s._profiles)) == ('native', '/opt/bambu/bambu-studio', '/p')
    monkeypatch.setenv('PART_GRIMOIRE_FAMILIAR', 'none')
    with pytest.raises(familiar.FamiliarError, match='install.sh'):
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


def test_the_anycubic_familiar_has_its_own_settings_table(tmp_path, monkeypatch):
    f = tmp_path / 'settings.toml'
    f.write_text('[familiar]\nbackend = "docker"\n\n[familiar.anycubic]\nbackend = "native"\n'
                 'command = "/usr/bin/AnycubicSlicerNext"\nprofiles = "/p"\n')
    monkeypatch.setattr(familiar, 'SETTINGS', f)
    monkeypatch.delenv('PART_GRIMOIRE_FAMILIAR', raising=False)
    assert familiar.settings() == {'backend': 'docker'}
    s = familiar.Familiar(slicer='anycubic')
    assert (s.label, s.backend, s.command, str(s._profiles)) == ('Anycubic Slicer Next', 'native',
                                                                 '/usr/bin/AnycubicSlicerNext', '/p')
    with pytest.raises(familiar.FamiliarError, match='no familiar'):
        familiar.Familiar(slicer='cura')


def test_the_anycubic_familiar_has_no_docker_backend(tmp_path, monkeypatch):
    monkeypatch.setattr(familiar, 'SETTINGS', tmp_path / 'none.toml')
    monkeypatch.setenv('PART_GRIMOIRE_FAMILIAR', 'docker')
    with pytest.raises(familiar.FamiliarError, match=r'install.sh --anycubic flatpak'):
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
