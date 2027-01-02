"""Compare two print files of the slicer: a project, or a file with sliced plates.

The slicer gets two meshes that have different triangles. Thus the number of the triangles, the G-code, and the pictures
can have small differences. The settings, the pauses, and the places of the parts must be the same.
"""
import json
import re
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

from pictures import far, read

SETTINGS = 'Metadata/project_settings.config'
RESULTS = 5e-3       # the largest relative difference of the print time and of the filament
PLATE = 5e-3         # the largest part of the visible pixels of a plate picture that can be different
PLACE = 1e-3         # mm: the largest difference of the place of a part
# these values come from the triangles, or are a new number for each file
FREE = {'face_count', 'uuid', 'UUID', 'edges_fixed', 'degenerate_facets', 'facets_removed', 'facets_reversed', 'backwards_edges'}
DAYS = ('CreationDate', 'ModificationDate')
RESULT = ('prediction', 'weight', 'used_m', 'used_g', 'first_layer_time', 'area')


def tree(data):
    """The XML without the values in FREE. A name has no namespace, and a number has 6 digits."""
    def convert(e):
        own = {k.split('}')[-1]: number(v) for k, v in e.attrib.items() if k.split('}')[-1] not in FREE}
        if own.get('key') in RESULT:
            own.pop('value')
        for k in RESULT:
            own.pop(k, None)
        children = [convert(c) for c in e if c.tag.split('}')[-1] not in ('mesh',)]
        # the two files can be from two different days
        children = [c for c in children if c[1].get('name') not in DAYS]
        # the slicer does not always write the objects in the same order. Their numbers show which one is which
        objects = iter(sorted((c for c in children if c[0] == 'object'), key=lambda c: int(c[1].get('id') or c[1]['identify_id'])))
        children = [next(objects) if c[0] == 'object' else c for c in children]
        return e.tag.split('}')[-1], own, (e.text or '').strip() if e.tag.split('}')[-1] == 'metadata' else '', children
    return convert(ET.fromstring(data))


def number(text):
    """`-0` and `0` are the same number."""
    return re.sub(r'-?\d+\.\d+(e-?\d+)?|-0\b', lambda m: f'{round(float(m[0]), 3) + 0.0:g}', text)


def meshes(data):
    out = []
    for m in ET.fromstring(data).iter('{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}mesh'):
        points = np.array([[float(v.get(k)) for k in 'xyz'] for v in m[0]])
        triangles = np.array([[int(t.get(k)) for k in ('v1', 'v2', 'v3')] for t in m[1]])
        a, b, c = (points[triangles[:, k]] for k in range(3))
        out.append((float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6), [*points.min(0), *points.max(0)]))
    return out


def results(data):
    """The sums of the time and of the filament."""
    found = [e for e in ET.fromstring(data).iter('metadata') if e.get('key') in ('prediction', 'weight')]
    return {k: sum(float(e.get('value')) for e in found if e.get('key') == k) for k in ('prediction', 'weight')}


def check_print(r, python, blood):
    with zipfile.ZipFile(blood) as a, zipfile.ZipFile(python) as b:
        assert a.testzip() is None
        r.same('print: its files', sorted(a.namelist()), sorted(b.namelist()))
        settings = json.loads(a.read(SETTINGS))
        r.same('print: its walls', settings['wall_generator'], 'arachne')
        r.same('print: its settings', settings, json.loads(b.read(SETTINGS)))
        for name in sorted(set(a.namelist()) & set(b.namelist())):
            x, y = a.read(name), b.read(name)
            if name.endswith('.png'):
                check_plate(r, name, x, y)
            elif name.startswith('3D/Objects/'):
                for (size, box), (want, want_box) in zip(meshes(x), meshes(y), strict=True):
                    r.size('volume: print', size, want)
                    r.box('box: print', box, want_box)
            elif name == 'Metadata/slice_info.config':
                r.same('print: its plates', tree(x), tree(y))
                got, want = results(x), results(y)
                for k in want if any(want.values()) else ():
                    r.near(f'result: {k}', abs(got[k] - want[k]) / want[k], RESULTS)
            elif name.endswith(('.config', '.xml', '.model', '.rels')) and name != SETTINGS:
                r.same(f'print: {name}', tree(x), tree(y))
            elif name.endswith('.gcode'):
                r.same('print: the pauses of the G-code', pauses(x), pauses(y))


def pauses(gcode):
    """The height of the layer before each pause."""
    out, z = [], None
    for line in gcode.decode().splitlines():
        if line.startswith('; Z_HEIGHT:'):
            z = line.split(':')[1].strip()
        if line.startswith('; PAUSE_PRINT') or line.strip() == 'M400 U1':
            out.append(z)
    return out


def check_plate(r, name, a, b):
    import io
    a, b = read(io.BytesIO(a)), read(io.BytesIO(b))
    r.same(f'print: the size of {name}', a.shape, b.shape)
    if a.shape == b.shape:
        wrong = far(a, b) | far(b, a)
        r.near('plate', float(wrong.sum()) / max(int((b[..., 3] > 0).sum()), 1), PLATE)
