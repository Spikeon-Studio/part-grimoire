"""Plate pictures for a Bambu Studio 3MF.

The Bambu Studio CLI draws the plate pictures with OpenGL. If it can not open an OpenGL window, it writes the links to
Metadata/plate_1.png and the other pictures, but not the pictures. Bambu Studio opens such a file, but MakerWorld
refuses it: "An exception occurred when reading information from the 3mf file". This module draws the missing
pictures with the part-grimoire renderer and adds them to the 3MF.
"""
import io
import json
import re
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

from . import scrying
from .ritual import Scene, SceneObject

NS = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
P_PATH = '{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path'
SIZE = 512
SMALL = 128
CAMERA = (25.0, 30.0)       # azimuth, elevation: a view from the front right, above the plate
TOP = (0.0, 90.0)
PICTURES = {    # the key in the <plate> of model_settings.config, and the file name for plate n
    'thumbnail_file': 'plate_{n}.png',
    'thumbnail_no_light_file': 'plate_no_light_{n}.png',
    'top_file': 'top_{n}.png',
    'pick_file': 'pick_{n}.png',
}


class Mesh:
    """A triangle mesh with the interface that the renderer reads from a solid."""

    def __init__(self, vertices, triangles):
        self.v = np.asarray(vertices, float)
        self.t = np.asarray(triangles, int)

    def mesh_arrays(self):
        return self.v, self.t

    def is_empty(self):
        return len(self.t) == 0


def _matrix(text):
    """The 4×4 matrix of a 3MF transform. 3MF gives 12 numbers, row by row, for row vectors: p' = [x y z 1] · M."""
    if not text:
        return np.eye(4)
    n = [float(x) for x in text.split()]
    m = np.eye(4)
    m[:3, :3] = np.array(n[:9]).reshape(3, 3)
    m[3, :3] = n[9:12]
    return m


def _apply(m, v):
    return np.c_[v, np.ones(len(v))] @ m[:, :3]


def _mesh_of(element):
    mesh = element.find('m:mesh', NS)
    if mesh is None:
        return None
    v = np.array([[float(x.get(k)) for k in 'xyz'] for x in mesh.iterfind('m:vertices/m:vertex', NS)])
    t = np.array([[int(x.get(k)) for k in ('v1', 'v2', 'v3')] for x in mesh.iterfind('m:triangles/m:triangle', NS)])
    return v.reshape(-1, 3), t.reshape(-1, 3)


def object_meshes(z):
    """The meshes of each object of the build, in plate coordinates: {object id: Mesh}."""
    docs = {}

    def doc(path):
        path = path.lstrip('/')
        if path not in docs:
            docs[path] = ET.fromstring(z.read(path))
        return docs[path]

    def parts(path, oid, m):
        obj = doc(path).find(f"m:resources/m:object[@id='{oid}']", NS)
        if obj is None:
            return []
        out = []
        found = _mesh_of(obj)
        if found is not None:
            out.append((_apply(m, found[0]), found[1]))
        for c in obj.iterfind('m:components/m:component', NS):
            out += parts(c.get(P_PATH) or path, c.get('objectid'), _matrix(c.get('transform')) @ m)
        return out

    meshes = {}
    for item in doc('3D/3dmodel.model').iterfind('m:build/m:item', NS):
        pieces = parts('3D/3dmodel.model', item.get('objectid'), _matrix(item.get('transform')))
        if pieces:
            base, tris = 0, []
            for v, t in pieces:
                tris.append(t + base)
                base += len(v)
            meshes[item.get('objectid')] = Mesh(np.vstack([v for v, _ in pieces]), np.vstack(tris))
    return meshes


def _color(z):
    try:
        c = json.loads(z.read('Metadata/project_settings.config')).get('filament_colour') or []
        c = c[0] if c else ''
    except (KeyError, ValueError):
        c = ''
    return c[:7] if re.fullmatch(r'#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?', c or '') else '#8f9296'


def _render(objects, camera, size, style):
    scene = Scene('plate', 'Plate', camera, objects, [], list(range(len(objects))))
    view = scrying.View(scrying.scene_points([scene]), camera, size=size, square=True, margin=0.08)
    with tempfile.TemporaryDirectory(prefix='part-grimoire-plate-') as d:
        png = Path(d) / 'plate.png'
        scrying.render(scene, png, view, style=style)
        img = Image.open(png).convert('RGBA')
        img.load()
    if img.size != (size, size):
        img = img.resize((size, size), Image.LANCZOS)
    return img, view, scene


def _png(img):
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return buf.getvalue()


def pictures(meshes, color):
    """The plate pictures for the meshes of one plate: {kind: PNG bytes}."""
    objects = [SceneObject(str(i), m, color) for i, m in enumerate(meshes)]
    style = scrying.Style(lines=False)
    plate, view, scene = _render(objects, CAMERA, SIZE, style)
    flat = scrying.Style(lines=False, edge_color=color)
    no_light, _, _ = _render(objects, CAMERA, SIZE, flat)
    top, _, _ = _render(objects, TOP, SIZE, style)
    ids, _ = scrying.object_ids(scene, view)
    pick = np.zeros(ids.shape + (4,), np.uint8)
    for k in range(len(objects)):   # Bambu Studio gives each object one flat color in the pick picture
        pick[ids == k] = [(k + 1) & 255, ((k + 1) >> 8) & 255, 0, 255]
    pick = Image.fromarray(pick, 'RGBA').resize((SIZE, SIZE), Image.NEAREST)
    return {
        'thumbnail_file': _png(plate),
        'small': _png(plate.resize((SMALL, SMALL), Image.LANCZOS)),
        'thumbnail_no_light_file': _png(no_light),
        'top_file': _png(top),
        'pick_file': _png(pick),
    }


def _plates(settings):
    """Each <plate> of model_settings.config, with its id and the ids of its objects."""
    out = []
    for plate in settings.iterfind('plate'):
        meta = {m.get('key'): m for m in plate.findall('metadata')}
        pid = meta.get('plater_id')
        objs = [m.get('value') for i in plate.iterfind('model_instance')
                for m in i.findall('metadata') if m.get('key') == 'object_id']
        out.append((plate, meta, int(pid.get('value')) if pid is not None else len(out) + 1, objs))
    return out


def _meta_after(plate, before_key, key, value):
    """Put <metadata key value> in the plate, after the metadata `before_key`, as Bambu Studio orders it."""
    el = ET.Element('metadata', {'key': key, 'value': value})
    children = list(plate)
    at = next((i + 1 for i, c in enumerate(children) if c.tag == 'metadata' and c.get('key') == before_key), None)
    if at is None:
        at = sum(1 for c in children if c.tag == 'metadata')
    plate.insert(at, el)
    return el


def add(path):
    """Add the missing plate pictures to the 3MF at `path`, in place. Return the names of the files that it added."""
    path = Path(path)
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if 'Metadata/model_settings.config' not in names or '3D/3dmodel.model' not in names:
            return []
        settings = ET.fromstring(z.read('Metadata/model_settings.config'))
        plates = _plates(settings)
        if not plates:
            return []
        wanted = {}
        for plate, meta, n, objs in plates:
            files = {k: f'Metadata/{v.format(n=n)}' for k, v in PICTURES.items()}
            files['small'] = f'Metadata/plate_{n}_small.png'
            if all(f in names for f in files.values()) and all(k in meta for k in PICTURES):
                continue
            wanted[n] = (plate, meta, objs, files)
        if not wanted:
            return []
        meshes = object_meshes(z)
        color = _color(z)
        added, extra = [], {}
        for n, (plate, meta, objs, files) in wanted.items():
            chosen = [meshes[o] for o in objs if o in meshes] or list(meshes.values())
            if not chosen:
                continue
            made = pictures(chosen, color)
            for kind, name in files.items():
                if name not in names:
                    extra[name] = made[kind]
                    added.append(name)
            before = 'gcode_file'
            for key in PICTURES:
                if key in meta:
                    meta[key].set('value', files[key])
                else:
                    meta[key] = _meta_after(plate, before, key, files[key])
                before = key
        ET.indent(settings, space='  ')
        new_settings = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(settings, encoding='utf-8')
        tmp = path.with_suffix(path.suffix + '.tmp')
        with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as out:
            for item in z.infolist():
                data = new_settings if item.filename == 'Metadata/model_settings.config' else z.read(item.filename)
                out.writestr(item, data)
            for name, data in extra.items():
                out.writestr(name, data)
    tmp.replace(path)
    return added


_NOT_PER_OBJECT = {'compatible_printers', 'compatible_printers_condition', 'inherits', 'from', 'version'}


def _flat(value):
    """A settings value as one string, for a comparison: a list from the JSON or a "a";"b" list from the XML."""
    if isinstance(value, list):
        return ','.join(str(v) for v in value)
    value = str(value)
    if len(value) > 1 and value.startswith('"') and value.endswith('"'):
        return ','.join(v.strip('"') for v in value.split(';'))
    return value


def trim_object_settings(path):
    """Remove the object settings that only repeat the project settings, in place. Return the removed keys.

    The Bambu Studio CLI copies the whole process profile into each object of model_settings.config, with keys such
    as compatible_printers that are not object settings. Bambu Studio opens such a file, but MakerWorld can not read
    it. The Bambu Studio window writes only the name, the extruder, and the settings that the object changes."""
    path = Path(path)
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if not {'Metadata/model_settings.config', 'Metadata/project_settings.config'} <= names:
            return []
        try:
            project = json.loads(z.read('Metadata/project_settings.config'))
        except ValueError:
            return []
        settings = ET.fromstring(z.read('Metadata/model_settings.config'))
        removed = []
        for obj in settings.iterfind('object'):
            keys = set()
            for m in list(obj.findall('metadata')):
                key = m.get('key')
                if key is None or key == 'name':
                    keys.add(key)
                    continue
                if key in _NOT_PER_OBJECT or (key in project and _flat(project[key]) == _flat(m.get('value', ''))):
                    obj.remove(m)
                    removed.append(key)
                else:
                    keys.add(key)
            if 'extruder' not in keys:
                at = next((i + 1 for i, c in enumerate(obj) if c.tag == 'metadata' and c.get('key') == 'name'), 0)
                obj.insert(at, ET.Element('metadata', {'key': 'extruder', 'value': '1'}))
        if not removed:
            return []
        ET.indent(settings, space='  ')
        data = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(settings, encoding='utf-8')
        tmp = path.with_suffix(path.suffix + '.tmp')
        with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as out:
            for item in z.infolist():
                out.writestr(item, data if item.filename == 'Metadata/model_settings.config' else z.read(item.filename))
    tmp.replace(path)
    return removed
