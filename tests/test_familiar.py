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
