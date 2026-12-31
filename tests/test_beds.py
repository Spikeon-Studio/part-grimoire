import json
import re
import zipfile

import numpy as np
import pytest
from badcad import cube, cylinder

from partgrimoire import beds, familiar

BED = (0.0, 0.0, 200.0, 100.0)
NAMESPACES = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
              'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"')
TRIANGLES = '<triangles><triangle v1="0" v2="2" v3="6"/><triangle v1="1" v2="5" v3="7"/></triangles>'
VERTICES = [(x, y, z) for x in (0, 10) for y in (0, 20) for z in (0, 5)]     # a box of 10 x 20 x 5 mm


def write_project(path, names, settings=None):
    """A print project as Bambu Studio writes it: all the objects on plate 1, with the mesh in a component."""
    mesh = ''.join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in VERTICES)
    objects = items = config = instances = ''
    with zipfile.ZipFile(path, 'w') as z:
        for k, name in enumerate(names):
            oid = 2 * k + 2
            z.writestr(f'3D/Objects/object_{k + 1}.model',
                       f'<model {NAMESPACES}><resources><object id="{oid - 1}" type="model"><mesh><vertices>{mesh}'
                       f'</vertices>{TRIANGLES}</mesh>'
                       '</object></resources></model>')
            objects += (f'<object id="{oid}" type="model"><components><component p:path="/3D/Objects/object_{k + 1}.model" '
                        f'objectid="{oid - 1}" transform="1 0 0 0 1 0 0 0 1 -5 -10 -2.5"/></components></object>\n')
            items += f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {50 + 20 * k} 50 2.5" printable="1"/>\n'
            config += f'  <object id="{oid}">\n    <metadata key="name" value="{name}"/>\n  </object>\n'
            instances += (f'    <model_instance>\n      <metadata key="object_id" value="{oid}"/>\n'
                          '    </model_instance>\n')
        z.writestr(beds.MODEL, f'<model {NAMESPACES}><resources>\n{objects}</resources>\n'
                               f'<build>\n{items}</build></model>')
        z.writestr(beds.CONFIG, f'<config>\n{config}  <plate>\n    <metadata key="plater_id" value="1"/>\n{instances}'
                                '  </plate>\n  <assemble>\n  </assemble>\n</config>\n')
        z.writestr(beds.PROJECT, json.dumps(settings or {}))


def positions(path):
    """{name: (plate, x0, y0, z0, x1, y1, z1)} from a print project, with the transforms of each object."""
    with zipfile.ZipFile(path) as z:
        model, config = z.read(beds.MODEL).decode(), z.read(beds.CONFIG).decode()
    names = dict(re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]*)"', config))
    out = {}
    for block in re.findall(r'<plate>.*?</plate>', config, re.S):
        plate = int(re.search(r'plater_id" value="(\d+)"', block).group(1))
        for oid in re.findall(r'object_id" value="(\d+)"', block):
            m = np.array([float(v) for v in re.search(rf'<item objectid="{oid}" transform="([^"]+)"', model).group(1)
                          .split()]).reshape(4, 3)
            v = (np.array(VERTICES, float) + (-5, -10, -2.5)) @ m[:3] + m[3]
            out[names[oid]] = plate, *np.round([*v.min(0), *v.max(0)], 3)
    return out


def test_lay_out_puts_each_object_on_its_plate(tmp_path):
    project = tmp_path / 'p.3mf'
    write_project(project, ['a.stl', 'b.stl', 'c.stl'])
    beds.lay_out(project, [{'c.stl': (30, 40, 0)}, {'a.stl': (100, 50, 90)}, {'b.stl': (20, 30, 0)}], BED)
    assert positions(project) == {'c.stl': (1, 25, 30, 0, 35, 50, 5),
                                  'a.stl': (2, 240 + 90, 45, 0, 240 + 110, 55, 5),      # turned by 90 degrees
                                  'b.stl': (3, 15, -120 + 20, 0, 25, -120 + 40, 5)}     # the second row of plates
    with zipfile.ZipFile(project) as z:
        assert z.testzip() is None and '<assemble>' in z.read(beds.CONFIG).decode()


def test_lay_out_needs_each_object_one_time(tmp_path):
    project = tmp_path / 'p.3mf'
    write_project(project, ['a.stl'])
    with pytest.raises(beds.BedError, match='did not put b.stl'):
        beds.lay_out(project, [{'a.stl': (20, 20, 0), 'b.stl': (50, 50, 0)}], BED)


def test_check_finds_a_bad_position():
    parts = {'a': cube(10, 20, 5), 'b': cube(10, 20, 5)}
    beds.check([{'a': (10, 20, 0), 'b': (30, 20, 0)}], parts, BED)
    for plates, message in (([{'a': (10, 20, 0)}], 'no position for b'),
                            ([{'a': (10, 20, 0), 'b': (30, 20, 0), 'c': (50, 50, 0)}], "has 'c'"),
                            ([{'a': (4, 20, 0), 'b': (30, 20, 0)}], 'a is not fully on plate 1'),
                            ([{'a': (10, 20, 0)}, {'b': (30, 5, 0)}], 'b is not fully on plate 2'),
                            ([{'a': (10, 20, 0), 'b': (20.5, 20, 0)}], 'b and a are nearer than 1 mm on plate 1')):
        with pytest.raises(beds.BedError, match=message):
            beds.check(plates, parts, BED)
    beds.check([{'a': (10, 20, 0), 'b': (20.5, 20, 0)}], parts, BED, gap=0.4)


def test_check_uses_the_shape_and_not_only_the_box():
    ring = cylinder(h=5, r=40) - cylinder(h=9, r=30).move(z=-1)
    parts = {'ring': ring, 'a': cube(10, 20, 5)}
    beds.check([{'ring': (50, 50, 0), 'a': (50, 50, 0)}], parts, BED)       # the box is in the hole of the ring
    with pytest.raises(beds.BedError, match='nearer'):
        beds.check([{'ring': (50, 50, 0), 'a': (75, 50, 0)}], parts, BED)


def test_a_position_starts_at_the_corner_of_the_bed():
    parts = {'a': cube(10, 10, 5)}
    beds.check([{'a': (5, 5, 0)}], parts, (-50, -50, 50, 50))
    beds.check([{'a': (95, 95, 0)}], parts, (-50, -50, 50, 50))
    with pytest.raises(beds.BedError, match='not fully on plate 1'):
        beds.check([{'a': (-10, 5, 0)}], parts, (-50, -50, 50, 50))


def test_the_bed_comes_from_the_machine_profile():
    class Profiles:
        def flat(self, kind, printer):
            return {'printable_area': ['0x0', '340x0', '340x320', '0x320']} if printer == 'P' else {}
    assert beds.bed_of(Profiles(), 'P') == (0, 0, 340, 320)
    with pytest.raises(beds.BedError, match='no printable area'):
        beds.bed_of(Profiles(), 'Q')


def test_the_settings_that_the_print_file_does_not_have(tmp_path):
    project = tmp_path / 'p.3mf'
    write_project(project, ['a.stl'], {'wall_loops': '4', 'brim': '1', 'layer_height': '0.2', 'speed': ['200', '200']})
    assert beds.ignored(project, {'wall_loops': 4, 'brim': True, 'layer_height': 0.20, 'speed': '200'}) == {}
    assert beds.ignored(project, {'wall_loop': 4, 'speed': 9}) == {'wall_loop': None, 'speed': ['200', '200']}
    assert beds.ignored(project, None) == {}


def test_lay_out_removes_the_pictures_of_the_old_positions(tmp_path):
    project = tmp_path / 'p.3mf'
    write_project(project, ['a.stl'])
    pictures = {f'Metadata/{n}.png' for n in ('plate_1', 'plate_1_small', 'plate_no_light_1', 'top_1', 'pick_1')}
    with zipfile.ZipFile(project, 'a') as z:
        for name in pictures:
            z.writestr(name, 'old')
        z.writestr('Metadata/logo.png', 'keep')
    beds.lay_out(project, [{'a.stl': (20, 20, 0)}], BED)
    with zipfile.ZipFile(project) as z:
        assert not pictures & set(z.namelist()) and 'Metadata/logo.png' in z.namelist()


@pytest.fixture
def slicer(tmp_path):
    """A familiar that makes a print project from the STL files, and "slices" it."""
    root = tmp_path / 'profiles' / 'BBL'
    for rel, data in {'machine/p.json': {'name': 'P', 'printable_area': ['0x0', '200x0', '200x100', '0x100']},
                      'process/q.json': {'name': 'Q', 'wall_loops': '2', 'layer_height': '0.2', 'enable_support': '0',
                                         'compatible_printers': ['P']},
                      'filament/f.json': {'name': 'F', 'compatible_printers': ['P']}}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(json.dumps(data))

    class Fake:
        label, calls, lose = 'Fake', [], None

        def profiles(self):
            return familiar.Presets(tmp_path / 'profiles')

        def run(self, args, work):
            self.calls.append(args)
            target = work / args[args.index('--export-3mf') + 1]
            names = [a.replace('\\', '/').split('/')[-1] for a in args if a.endswith('.stl')]
            process = json.loads((work / 'process.json').read_text())
            kept = {k: process[k] for k in ('wall_loops', 'wall_generator', 'different_settings_to_system')}
            if '--slice' not in args:
                write_project(target, names, kept)
                return None
            source = next(a for a in args if a.endswith('project.3mf'))
            plates = {}
            for name, (plate, *_) in positions(source).items():
                if name != self.lose:
                    plates.setdefault(plate, []).append(name)
            write_project(target, [], kept)
            with zipfile.ZipFile(target, 'a') as z:
                z.writestr('Metadata/slice_info.config', '<config>' + ''.join(
                    '<plate><metadata key="prediction" value="60"/><metadata key="weight" value="1"/>' +
                    ''.join(f'<object identify_id="1" name="{n}" />' for n in names) + '</plate>'
                    for _, names in sorted(plates.items())) + '</config>')
            return None
    Fake.calls = []
    return Fake()


def settings(path):
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read(beds.PROJECT))


def test_the_manifest_keeps_the_plates_and_records_the_settings(slicer, tmp_path):
    stls = [tmp_path / 'a.stl', tmp_path / 'b.stl']
    for stl in stls:
        stl.write_text('solid')
    cfg = {'printer': 'P', 'process': 'Q', 'filament': 'F', 'tincture': '#111111', 'settings': {'wall_loops': 3},
           'plates': [{'b.stl': (20, 30, 0)}, {'a.stl': (50, 60, 0)}]}
    project, gcode = tmp_path / 'out.3mf', tmp_path / 'out.gcode.3mf'
    info = familiar.manifest(slicer, stls, project, gcode, cfg)
    assert {name: spot[0] for name, spot in positions(project).items()} == {'b.stl': 1, 'a.stl': 2}
    assert [p['files'] for p in info['each']] == [['b.stl'], ['a.stl']] and info['plates'] == 2 and 'ignored' not in info
    for path in (project, gcode):
        assert settings(path)['different_settings_to_system'][0] == 'wall_generator;wall_loops'
    with zipfile.ZipFile(project) as z:
        assert {'Metadata/plate_1.png', 'Metadata/plate_2.png'} <= set(z.namelist())
    second = slicer.calls[1]
    assert second[second.index('--arrange') + 1] == '0' and second[second.index('--orient') + 1] == '0'

    slicer.lose = 'a.stl'
    with pytest.raises(familiar.FamiliarError, match='did not keep the parts of plate 2'):
        familiar.manifest(slicer, stls, project, gcode, cfg)


def test_the_manifest_tells_which_settings_the_slicer_did_not_use(slicer, tmp_path):
    stl = tmp_path / 'a.stl'
    stl.write_text('solid')
    cfg = {'printer': 'P', 'process': 'Q', 'filament': 'F', 'tincture': '#111111', 'settings': {'wal_loops': 3}}
    assert familiar.manifest(slicer, [stl], tmp_path / 'o.3mf', None, cfg) == {'ignored': {'wal_loops': None}}


def test_the_print_text(slicer):
    cfg = {'printer': 'P', 'process': 'Q', 'settings': {'wall_loops': 4, 'sparse_infill_density': '20%',
                                                        'sparse_infill_pattern': 'gyroid', 'wall_generator': 'arachne'}}
    assert familiar.print_text(slicer.profiles(), cfg) == \
        '0.2 mm layers, 4 walls, 20% infill (gyroid), wall generator Arachne, no supports'
