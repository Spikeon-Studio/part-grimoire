"""The plates of a print project: the position of each talisman, and the list of the changed settings.

Bambu Studio puts the plates of a project in a grid. The distance between two plates is 1.2 times the size of the bed.
The transform of a <build> item in 3D/3dmodel.model gives the position of an object in this grid, and the <plate>
blocks in Metadata/model_settings.config tell which object is on which plate."""
import json
import math
import re
import zipfile

import numpy as np

MODEL, CONFIG = '3D/3dmodel.model', 'Metadata/model_settings.config'
PROJECT = 'Metadata/project_settings.config'
STRIDE = 1.2
_OBJECT = re.compile(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]*)"')
_PLATE = re.compile(r'[ \t]*<plate>.*?</plate>[ \t]*\n?', re.S)
_INSTANCE = re.compile(r'[ \t]*<model_instance>.*?</model_instance>[ \t]*\n?', re.S)


class BedError(ValueError):
    pass


def rewrite(path, changes):
    """Write a zip file again, with new contents for the files in `changes`: {name: text or bytes}."""
    tmp = path.with_name(path.name + '.tmp')
    left = dict(changes)
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            zout.writestr(item, left.pop(item.filename) if item.filename in left else zin.read(item.filename))
        for name, data in left.items():
            zout.writestr(name, data)
    tmp.replace(path)


def bed_of(presets, printer):
    """The bed of a printer from its machine profile: (x0, y0, x1, y1) in mm."""
    corners = presets.flat('machine', printer).get('printable_area') or []
    points = [tuple(float(v) for v in c.split('x')) for c in corners]
    if len(points) < 3:
        raise BedError(f'the profile of {printer} has no printable area, so [[manifestation.plates]] can not work')
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def check(plates, talismans, bed, gap=1.0):
    """Stop if a talisman is not on a plate, is not fully on the bed, or is too near to another talisman. A position
    starts at the front left corner of the bed, also if that corner is not (0, 0)."""
    placed = {name for plate in plates for name in plate}
    for name in placed - set(talismans):
        raise BedError(f'[[manifestation.plates]] has {name!r}, but the incantation makes no such talisman')
    missing = [name for name in talismans if name not in placed]
    if missing:
        raise BedError(f'[[manifestation.plates]] has no position for {", ".join(missing)}')
    for k, plate in enumerate(plates, start=1):
        shadows = {}
        for name, (x, y, turn) in plate.items():
            solid = talismans[name].rotate(z=turn) if turn else talismans[name]
            b = solid.bounding_box()
            move = bed[0] + x - (b[0] + b[3]) / 2, bed[1] + y - (b[1] + b[4]) / 2
            if (b[0] + move[0] < bed[0] - 1e-3 or b[1] + move[1] < bed[1] - 1e-3
                    or b[3] + move[0] > bed[2] + 1e-3 or b[4] + move[1] > bed[3] + 1e-3):
                raise BedError(f'{name} is not fully on plate {k}: the bed is {bed[2] - bed[0]:g} x '
                               f'{bed[3] - bed[1]:g} mm')
            shadow = solid.project().move(*move)
            box = (b[0] + move[0], b[1] + move[1], b[3] + move[0], b[4] + move[1])
            for other, (its_box, its_shadow) in shadows.items():
                near = (box[0] - gap < its_box[2] and its_box[0] - gap < box[2]
                        and box[1] - gap < its_box[3] and its_box[1] - gap < box[3])
                if near and not (shadow.offset(gap, join_type='round') & its_shadow).is_empty():
                    raise BedError(f'{name} and {other} are nearer than {gap:g} mm on plate {k}')
            shadows[name] = box, shadow


def origin(k, count, bed):
    """The corner of plate k (0 is the first plate) in the grid of the project."""
    columns = math.ceil(math.sqrt(count))
    return STRIDE * (bed[2] - bed[0]) * (k % columns), -STRIDE * (bed[3] - bed[1]) * (k // columns)


def _matrix(text):
    """The 4x3 matrix of a 3MF transform, for row vectors: p' = p @ m[:3] + m[3]."""
    return np.array([float(v) for v in text.split()]).reshape(4, 3) if text else np.vstack([np.eye(3), np.zeros(3)])


def _points(z, model, oid):
    """The vertices of an object, with the transforms of its components."""
    body = re.search(rf'<object id="{oid}"[ >].*?</object>', model, re.S)
    if not body:
        raise BedError(f'the print project has no object {oid}')
    out = []
    for part in re.findall(r'<component [^>]*>', body.group(0)):
        file = re.search(r'p:path="([^"]+)"', part)
        inner = re.search(r'objectid="(\d+)"', part).group(1)
        m = _matrix((re.search(r'transform="([^"]+)"', part) or [None, ''])[1])
        v = _points(z, z.read(file.group(1).lstrip('/')).decode() if file else model, inner)
        out.append(v @ m[:3] + m[3])
    vertices = re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', body.group(0))
    if vertices:
        out.append(np.array(vertices, float))
    return np.vstack(out)


def lay_out(project, plates, bed):
    """Move the objects of a print project to their positions. `plates` maps the names of the objects to
    (x, y, turn), one table for each plate."""
    with zipfile.ZipFile(project) as z:
        model, config = z.read(MODEL).decode(), z.read(CONFIG).decode()
        ids = {name: oid for oid, name in _OBJECT.findall(config)}
        for k, plate in enumerate(plates):
            ox, oy = origin(k, len(plates), bed)
            for name, (x, y, turn) in plate.items():
                if name not in ids:
                    raise BedError(f'the slicer did not put {name} in the print project')
                a = math.radians(turn)
                turned = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])
                v = _points(z, model, ids[name]) @ turned
                low, high = v.min(0), v.max(0)
                move = [ox + bed[0] + x - (low[0] + high[0]) / 2, oy + bed[1] + y - (low[1] + high[1]) / 2, -low[2]]
                text = ' '.join(f'{n:.6g}' for n in turned.ravel()) + ' ' + ' '.join(f'{n:.4f}' for n in move)
                model, n = re.subn(rf'(<item objectid="{ids[name]}"[^>]*? transform=")[^"]*"', rf'\g<1>{text}"', model)
                if n != 1:
                    raise BedError(f'the print project has {n} copies of {name}, and it must have 1')
    old = _PLATE.findall(config)
    where = {re.search(r'key="object_id" value="(\d+)"', b).group(1): b for p in old for b in _INSTANCE.findall(p)}
    if not old or any(ids[name] not in where for plate in plates for name in plate):
        raise BedError('the print project does not have the plates that part-grimoire knows')
    empty = _INSTANCE.sub('', old[0])
    new = []
    for k, plate in enumerate(plates, start=1):
        block = re.sub(r'(key="plater_id" value=")\d+', rf'\g<1>{k}', empty)
        inside = ''.join(where[ids[name]] for name in plate)
        new.append(re.sub(r'([ \t]*</plate>)', lambda m: inside + m.group(1), block, count=1))
    start = config.index(old[0])
    config = config[:start] + ''.join(new) + _PLATE.sub('', config[start:])
    rewrite(project, {MODEL: model, CONFIG: config})


def _plain(value):
    """A setting as a list of texts, so that 3, "3", and ["3"] are the same."""
    out = []
    for v in value if isinstance(value, list) else [value]:
        text = str(int(v) if isinstance(v, bool) else v).strip()
        try:
            text = f'{float(text):g}'
        except ValueError:
            pass
        out.append(text)
    return out


def _agree(a, b):
    a, b = _plain(a), _plain(b)
    return a == b or len(set(a)) == len(set(b)) == 1 and a[0] == b[0]


def changed(system, wanted):
    """The names of the settings whose value is not the value of the system profile."""
    return sorted(k for k, v in (wanted or {}).items() if k not in system or not _agree(system[k], v))


def record_changes(path, keys):
    """Write the names of the changed process settings into a print project. Bambu Studio shows these settings as
    changed, and keeps them when the user selects the profile again."""
    with zipfile.ZipFile(path) as z:
        config = json.loads(z.read(PROJECT))
    old = config.get('different_settings_to_system') or ['', '', '']
    names = sorted({k for k in old[0].split(';') if k} | set(keys))
    if names and names != old[0].split(';'):
        config['different_settings_to_system'] = [';'.join(names), *old[1:]]
        rewrite(path, {PROJECT: json.dumps(config, indent=4)})


def ignored(path, wanted):
    """The settings of the rubric that the print file does not have, as {name: the value in the file}."""
    with zipfile.ZipFile(path) as z:
        config = json.loads(z.read(PROJECT))
    return {k: config.get(k) for k, v in (wanted or {}).items() if k not in config or not _agree(config[k], v)}


def copy_settings(project, target):
    """Put the settings of the print project in another 3MF file, so that the slicer uses them for that file too."""
    with zipfile.ZipFile(project) as z:
        data = z.read(PROJECT)
    rewrite(target, {PROJECT: data})
