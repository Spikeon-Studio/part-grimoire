"""The oracle: the render server of the scrying glass (`part-grimoire gaze`).

The scrying glass is a GPUI window (the `scrying-glass` Rust program). It starts this server as a child
process and sends it one JSON request on each line of the standard input. The server writes one JSON answer
on each line of the standard output:

    {"id": 1, "op": "views"}                                          -> {"id": 1, "ok": true, "data": {...}}
    {"id": 2, "op": "render", "key": "rite:lid", "camera": [-50, 30], "explode": 5, "size": 900}
    {"id": 3, "op": "save", "key": "rite:lid", "camera": [-50, 30], "explode": 5}
    {"id": 4, "op": "divine", "key": "rite:lid", "explode": 5}
    {"id": 5, "op": "aspect", "aspect": {"size": "20"}}
    {"id": 6, "op": "reload"}
    {"id": 7, "op": "chapter"}                     -> the chapter text, the rites, the materia, and the reagents
    {"id": 8, "op": "edit", "changes": [{"path": ["rites", "lid", "title"], "value": "Close it"}]}
    {"id": 9, "op": "page"}                        -> a preview of the page text, and the pictures of the last cast
    {"id": 10, "op": "cast", "all": false, "manifest": false}

A cast sends progress lines before its answer: {"id": 10, "event": "log", "text": "..."}. An edit changes
rubric.toml (or rubric.json) and keeps its comments. If the changed rubric is not valid, the edit puts back the old
file and gives the error.

An error gives {"id": N, "ok": false, "error": "..."}. The render uses the renderer of the cast, so the
preview is the picture that `part-grimoire cast` makes. A save writes the camera (and the explode distance of a
rite or of the unveiling) to visions.toml, the same file that `part-grimoire divine` writes.
"""
import dataclasses
import json
import sys
import tempfile
import traceback
from pathlib import Path

from . import layout as L
from . import rubric as rubric_mod
from . import scrying, visions
from .cast import (_key_text, make_ritual, make_talismans, read_incantation, rite_explode, rite_factors, rite_hidden,
                   rite_text, select_aspects, slug, unveiling_explode)
from .rubric import ViewSpec

PREVIEW_SIZE = 900
KEEP_RENDERS = 6
DIVINE_COUNT = 6


class OracleError(RuntimeError):
    pass


def parse_key(text):
    kind, _, name = str(text).partition(':')
    if kind in ('sigil', 'unveiling') and not name:
        return (kind, None)
    if kind in ('rite', 'talisman') and name:
        return (kind, name)
    raise OracleError(f'{text!r} is not a view key (use sigil, unveiling, rite:NAME, or talisman:NAME)')


class Oracle:
    def __init__(self, chapter, aspect_filter=None, renderer=None):
        self.chapter = chapter
        self.aspect_filter = dict(aspect_filter or {})
        self.renderer_choice = renderer
        self.mod = None
        self.tmp = Path(tempfile.mkdtemp(prefix='part-grimoire-glass-'))
        self.renders = []
        self.count = 0
        self.load(reload_source=True)

    # ------------------------------------------------------------ the chapter

    def load(self, reload_source=False):
        self.rubric = rubric_mod.load(self.chapter)
        if reload_source or self.mod is None:
            self.mod = read_incantation(self.rubric)
        self.renderer = self.renderer_choice or self.rubric.scrying['renderer']
        self.style = scrying.Style.of(self.rubric.scrying)
        self.aspects = self.rubric.each_aspect()
        self.aspect = select_aspects(self.rubric, self.aspect_filter)[0]
        self.talismans = make_talismans(self.mod, self.rubric, self.aspect)
        self.ritual = make_ritual(self.mod, self.rubric, self.talismans, self.aspect)
        self.rite_keys = [r.key for r in self.ritual.rites]
        self.rite_cameras = {r.key: r.camera for r in self.ritual.rites}

    def keys(self):
        keys = [('sigil', None)] + [('talisman', name) for name in self.talismans]
        keys += [('rite', key) for key in self.rite_keys]
        if self.rite_keys:
            keys.append(('unveiling', None))
        return keys

    def check(self, key):
        if key not in self.keys():
            raise OracleError(f'the chapter has no view {_key_text(key)}')

    def has_explode(self, key):
        return key[0] in ('rite', 'unveiling')

    def default_explode(self, key):
        if key[0] == 'rite':
            return rite_explode(self.rubric, self.ritual, key[1])
        if key[0] == 'unveiling':
            return unveiling_explode(self.rubric, self.ritual)
        return None

    def factors(self, key, items=None):
        """The explode factors of the items of each rite. `items` replaces the stored factors of this rite."""
        stored = rite_factors(self.rubric)
        if items is None or key[0] != 'rite':
            return stored
        items = {str(k): max(0.0, float(v)) for k, v in items.items()}
        return lambda k: {**stored(k), **items} if k == key[1] else stored(k)

    def hidden(self, key, hide=None):
        """The hidden item names of each rite. `hide` replaces the stored names of this rite."""
        stored = rite_hidden(self.rubric)
        if hide is None or key[0] != 'rite':
            return stored
        names = {str(h) for h in hide}
        return lambda k: names if k == key[1] else stored(k)

    def rite(self, name):
        return next(r for r in self.ritual.rites if r.key == name)

    def scene(self, key, explode=None, items=None, hide=None):
        kind, name = key
        if kind == 'sigil':
            return self.ritual.bound()
        if kind == 'talisman':
            return scrying.one(name, self.talismans[name], self.rubric.tincture(name), None)
        e = self.default_explode(key) if explode is None else float(explode)
        factors = self.factors(key, items)
        if kind == 'unveiling':
            return self.ritual.unveiling(e, factors)
        scenes = self.ritual.rite_scenes(lambda k: e if k == name else rite_explode(self.rubric, self.ritual, k),
                                         factors, self.hidden(key, hide))
        return next(s for s in scenes if s.key == name)

    def groups(self, key, hide=None):
        """The items of a rite scene by name: [(name, [object index, ...], moves), ...]. `moves` is true if a pull
        can move the items: the items that the rite moves, or each item of a free rite."""
        groups = {}
        for index, (item, moves) in enumerate(self.ritual.scene_items(self.rite(key[1]), self.hidden(key, hide))):
            entry = groups.setdefault(item.name, [[], False])
            entry[0].append(index)
            entry[1] = entry[1] or moves
        return [(name, members, moves) for name, (members, moves) in groups.items()]

    def item_rows(self, key):
        stored = self.rubric.stored_view(key).factors()
        rubric = self.rubric.views.get(key, ViewSpec()).factors()
        free = self.rite(key[1]).free
        rows = []
        for name, _, moves in self.groups(key, ()):
            if not moves:
                continue
            default = 0.0 if free else next(i.explode for i in self.ritual.items if i.rite == key[1] and i.name == name)
            rows.append({'name': name, 'factor': float(stored.get(name, default)), 'default': float(default),
                         'from': 'rubric' if name in rubric else 'visions' if name in stored else 'incantation'})
        return rows

    def part_rows(self, key):
        """Each item name that the scene of the rite can show, and if it is hidden."""
        hidden = rite_hidden(self.rubric)(key[1])
        return [{'name': name, 'hidden': name in hidden} for name, _, _ in self.groups(key, ())]

    def text(self, key):
        if key[0] == 'rite':
            return rite_text(self.rubric, self.ritual, key[1])
        if key[0] == 'unveiling':
            return 'All the rites.'
        return ''

    def label(self, key):
        kind, name = key
        if kind == 'sigil':
            return 'The sigil'
        if kind == 'unveiling':
            return 'The unveiling'
        if kind == 'talisman':
            return f'Talisman: {name}'
        words = self.rubric.rites.get(name)
        rite = next(r for r in self.ritual.rites if r.key == name)
        title = (words.title if words and words.title else rite.title) or name
        return f'Rite {self.rite_keys.index(name) + 1}: {title}'

    def origin(self, key, field, incantation=None):
        """Where the start value of a camera or an explode distance comes from."""
        if getattr(self.rubric.views.get(key, ViewSpec()), field) is not None:
            return 'rubric'
        if getattr(self.rubric.visions.get(key, ViewSpec()), field) is not None:
            return 'visions'
        if incantation is not None:
            return 'incantation'
        return 'scrying'

    def picture(self, key):
        """The picture of the view in the page of the last cast, if it exists."""
        page = self.rubric.folder / self.rubric.page['folder'] / (slug(self.rubric.name) +
                                                                  self.rubric.aspect_tag(self.aspect))
        kind, name = key
        if kind == 'sigil':
            path = page / L.THUMBNAIL
        elif kind == 'talisman':
            path = page / L.PART_IMAGES / f'{slug(name)}.png'
        elif kind == 'unveiling':
            path = page / L.EXPLODED
        else:
            n = self.rite_keys.index(name) + 1
            path = page / L.STEP_IMAGES / f'{n:02d}-{slug(name)}.png'
        return str(path) if path.is_file() else None

    def view_row(self, key):
        incantation = self.rite_cameras.get(key[1]) if key[0] == 'rite' else None
        resolved = visions.resolve(self.rubric, key, incantation)
        row = {
            'key': _key_text(key),
            'kind': key[0],
            'label': self.label(key),
            'text': self.text(key),
            'camera': [float(resolved.camera[0]), float(resolved.camera[1])],
            'camera_from': self.origin(key, 'camera', incantation),
            'explode': None,
            'explode_from': None,
            'picture': self.picture(key),
            'items': self.item_rows(key) if key[0] == 'rite' else [],
            'parts': self.part_rows(key) if key[0] == 'rite' else [],
            'free': key[0] == 'rite' and self.rite(key[1]).free,
        }
        if self.has_explode(key):
            row['explode'] = float(self.default_explode(key))
            row['explode_from'] = self.origin(key, 'explode', None)
        return row

    # ------------------------------------------------------------ the requests

    def op_views(self, req):
        return {
            'title': self.rubric.title,
            'version': self.rubric.version,
            'chapter': str(self.rubric.folder),
            'visions': str(self.rubric.folder / rubric_mod.VISIONS),
            'aspect': {k: str(v) for k, v in self.aspect.items()},
            'aspects': [{k: str(v) for k, v in a.items()} for a in self.aspects],
            'rules': list(visions.JEV_RULES.values()),
            'views': [self.view_row(key) for key in self.keys()],
        }

    def op_render(self, req):
        key = parse_key(req.get('key'))
        self.check(key)
        camera = _camera(req.get('camera'))
        explode = req.get('explode') if self.has_explode(key) else None
        size = int(req.get('size') or PREVIEW_SIZE)
        if not 64 <= size <= 4096:
            raise OracleError(f'size {size}: use 64 to 4096 pixels')
        incantation = self.rite_cameras.get(key[1]) if key[0] == 'rite' else None
        spec = visions.resolve(self.rubric, key, incantation).spec
        items = req.get('items') if key[0] == 'rite' else None
        hide = req.get('hide') if key[0] == 'rite' else None
        scene = self.scene(key, explode, items, hide)
        square = key[0] in ('sigil', 'talisman')
        view = scrying.View(scrying.scene_points([scene]), camera, size, self.style.margin, square,
                            spec.zoom or 1.0, spec.center)
        self.count += 1
        path = self.tmp / f'view-{self.count:05d}.png'
        used = scrying.render(scene, path, view, self.renderer, self.style)
        self.renders.append(path)
        out = {'png': str(path), 'width': view.width, 'height': view.height, 'renderer': used, 'ids': None,
               'groups': []}
        if key[0] == 'rite':
            out.update(self.id_map(key, scene, view, hide))
        while len(self.renders) > KEEP_RENDERS:
            self.renders.pop(0).unlink(missing_ok=True)
        return out

    def id_map(self, key, scene, view, hide=None):
        """A grey PNG of the size of the picture: the value of a pixel is 1 + the group of the item, or 0."""
        import numpy as np
        from PIL import Image
        groups = self.groups(key, hide)
        lookup = np.zeros(len(scene.objects) + 1, np.uint8)
        rows = []
        for g, (name, members, moves) in enumerate(groups[:254]):
            lookup[[m + 1 for m in members]] = g + 1
            item = next(i for i in self.ritual.items if i.name == name)
            (x0, y0), (x1, y1) = view.project([(0.0, 0.0, 0.0), tuple(item.direction)])
            rows.append({'name': name, 'vector': [float(x1 - x0), float(y1 - y0)], 'moves': moves})
        ids, _ = scrying.object_ids(scene, view, self.renderer)
        grey = lookup[np.clip(ids, -1, len(scene.objects) - 1) + 1]
        path = self.tmp / f'ids-{self.count:05d}.png'
        Image.fromarray(grey, 'L').save(path)
        self.renders.append(path)
        return {'ids': str(path), 'groups': rows}

    def op_save(self, req):
        key = parse_key(req.get('key'))
        self.check(key)
        camera = _camera(req.get('camera'))
        explode = req.get('explode') if self.has_explode(key) else None
        if explode is not None:
            explode = round(float(explode), 2)
            if explode < 0:
                raise OracleError('the explode distance must be 0 mm or more')
        chosen = dict(self.rubric.visions)
        old = chosen.get(key, ViewSpec())
        items = old.items
        if key[0] == 'rite' and req.get('items') is not None:
            defaults = {row['name']: row['default'] for row in self.item_rows(key)}
            given = {str(k): round(max(0.0, float(v)), 3) for k, v in req['items'].items()}
            items = tuple(sorted((k, v) for k, v in given.items() if k in defaults and abs(v - defaults[k]) > 1e-9))
            items = items or None
        chosen[key] = dataclasses.replace(ViewSpec(camera=camera, explode=explode).over(old), items=items)
        if key[0] == 'rite' and req.get('hide') is not None:
            hide = sorted({str(h) for h in req['hide']})
            if hide != sorted(rite_hidden(self.rubric)(key[1])):
                self.write_rubric([{'path': ['rites', key[1], 'hide'], 'value': hide or None}])
        out = self.rubric.folder / rubric_mod.VISIONS
        rubric_mod.write_visions(out, chosen)
        self.load()
        row = self.view_row(key)
        overridden = [f for f in ('camera', 'explode') if row[f'{f}_from'] == 'rubric']
        overridden += [f'factor of {i["name"]}' for i in row['items'] if i['from'] == 'rubric']
        return {'visions': str(out), 'view': row, 'overridden': overridden}

    def op_divine(self, req):
        key = parse_key(req.get('key'))
        self.check(key)
        explode = req.get('explode') if self.has_explode(key) else None
        base = _camera(req.get('camera')) if req.get('camera') is not None else None
        incantation = self.rite_cameras.get(key[1]) if key[0] == 'rite' else None
        spec = visions.resolve(self.rubric, key, incantation).spec
        scene = self.scene(key, explode, req.get('items') if key[0] == 'rite' else None,
                           req.get('hide') if key[0] == 'rite' else None)
        below = key[0] == 'rite'
        ranked = visions.fit(scene, base or spec.camera, self.style.margin, self.renderer, spec.zoom or 1.0,
                             spec.center, below)
        return {'candidates': [{'camera': [float(c[0]), float(c[1])], 'score': round(float(v), 3), **d}
                               for v, c, d in ranked[:DIVINE_COUNT]]}

    def op_aspect(self, req):
        aspect = {str(k): str(v) for k, v in (req.get('aspect') or {}).items()}
        old = self.aspect_filter
        self.aspect_filter = aspect
        try:
            self.load()
        except Exception:
            self.aspect_filter = old
            self.load()
            raise
        return self.op_views(req)

    def op_reload(self, req):
        self.load(reload_source=True)
        return self.op_views(req)

    # ------------------------------------------------------------ the chapter, the page, and the reagents

    def page_dir(self, aspect=None):
        aspect = self.aspect if aspect is None else aspect
        return self.rubric.folder / self.rubric.page['folder'] / (slug(self.rubric.name) + self.rubric.aspect_tag(aspect))

    def op_chapter(self, req):
        from . import reagents
        c = self.rubric.chapter
        rites = []
        for rite in self.ritual.rites:
            words = self.rubric.rites.get(rite.key)
            rites.append({'key': rite.key, 'title': words.title if words else '', 'text': words.text if words else '',
                          'incantation_title': rite.title, 'incantation_text': rite.text})
        needed = reagents.gather(self.ritual, self.rubric)
        lines = []
        for line in needed.lines:
            price = self.rubric.prices.get(line.name)
            lines.append({
                'name': line.name, 'kind': line.kind, 'qty': line.qty, 'used_in': line.used_in,
                'unit_price': line.unit_price, 'cost': line.cost, 'packs': line.packs, 'grams': line.grams,
                'price': price.price if price else None, 'pack': price.pack if price else None,
                'url': price.url if price else '', 'notes': price.notes if price else '',
            })
        m = self.rubric.materia
        return {
            'file': str(self.rubric.file),
            'chapter': {k: str(c.get(k) or '') for k in ('name', 'title', 'version', 'description', 'author',
                                                         'license', 'url')},
            'materia': {'name': str(m['name']), 'density': float(m['density']),
                        'price_per_kg': float(m['price_per_kg'])},
            'rites': rites,
            'reagents': lines,
            'total': round(needed.total, 2),
            'grams': round(needed.talisman_grams, 1),
            'unpriced': needed.unpriced,
        }

    def op_edit(self, req):
        changes = req.get('changes') or []
        if not isinstance(changes, list) or not changes:
            raise OracleError('an edit needs a list of changes')
        self.write_rubric(changes)
        return self.op_chapter(req)

    def op_add_rite(self, req):
        """Add a free rite after a rite (or "start"), with all the items at their assembled positions."""
        after = str(req.get('after') or (self.rite_keys[-1] if self.rite_keys else 'start'))
        if after != 'start' and after not in self.rite_keys:
            raise OracleError(f'the chapter has no rite {after!r}')
        n = 1
        while f'step-{n}' in self.rite_keys or f'step-{n}' in self.rubric.rites:
            n += 1
        key = f'step-{n}'
        self.write_rubric([{'path': ['rites', key, 'title'], 'value': str(req.get('title') or f'Step {n}')},
                           {'path': ['rites', key, 'after'], 'value': after}])
        return {'key': f'rite:{key}', **self.op_views(req)}

    def op_remove_rite(self, req):
        key = parse_key(req.get('key'))
        self.check(key)
        if key[0] != 'rite' or not self.rite(key[1]).free:
            raise OracleError('the glass can remove only a rite that the glass added (a rite with "after")')
        self.write_rubric([{'path': ['rites', key[1]], 'value': None}])
        chosen = dict(self.rubric.visions)
        if chosen.pop(key, None) is not None:
            rubric_mod.write_visions(self.rubric.folder / rubric_mod.VISIONS, chosen)
            self.load()
        return self.op_views(req)

    def write_rubric(self, changes):
        file = self.rubric.file
        old = file.read_text()
        try:
            if file.suffix == '.json':
                doc = json.loads(old)
                for change in changes:
                    _apply(doc, change, dict)
                file.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + '\n')
            else:
                import tomlkit
                doc = tomlkit.parse(old)
                for change in changes:
                    _apply(doc, change, tomlkit.table)
                file.write_text(tomlkit.dumps(doc))
            self.load()
        except Exception:
            file.write_text(old)
            self.load()
            raise

    def op_page(self, req):
        """The page text as the next cast writes it, with the pictures of the last cast."""
        from . import page, reagents
        dest = self.page_dir()
        files = {'talismans': {}, 'rites': {}, 'list': []}
        readme = dest / 'README.md'
        if readme.is_file():
            # The file table of the last page text: the oracle does not know the contents of a page without a cast.
            import re
            part = readme.read_text().partition('## Contents of this page')[2]
            files['list'] = re.findall(r'^\| \[([^\]]+)\]\([^)]+\) \| (.*) \|$', part, re.M)
        for name, solid in self.talismans.items():
            entry = files['talismans'][name] = {'size': page.size(solid.bounding_box())}
            for kind, rel in (('stl', f'{L.PARTS}/{slug(name)}.stl'), ('step', f'{L.PARTS}/{slug(name)}.step'),
                              ('dxf', f'{L.OUTLINES}/{slug(name)}.dxf'), ('png', f'{L.PART_IMAGES}/{slug(name)}.png')):
                if (dest / rel).is_file():
                    entry[kind] = rel
        for n, key in enumerate(self.rite_keys, start=1):
            rel = f'{L.STEP_IMAGES}/{n:02d}-{slug(key)}.png'
            if (dest / rel).is_file():
                files['rites'][key] = rel
            rel = f'{L.WIRING_IMAGES}/{n:02d}-{slug(key)}.png'
            if (dest / rel).is_file():
                files.setdefault('wiring', {})[key] = rel
        for key, rel in (('sigil', L.THUMBNAIL), ('unveiling', L.EXPLODED), ('numbered', L.NUMBERED),
                         ('guide', L.GUIDE_HTML), ('guide', L.GUIDE_PDF)):
            if (dest / rel).is_file():
                files[key] = rel
        colophon = {}
        if (dest / L.RECORD).is_file():
            colophon = json.loads((dest / L.RECORD).read_text())
        needed = reagents.gather(self.ritual, self.rubric)
        from .cast import seal
        text = page.text(self.rubric, self.aspect, self.ritual, needed, files, colophon.get('build_hash', ''),
                         colophon.get('slice'))
        pictures = []
        if 'sigil' in files:
            pictures.append({'key': 'sigil', 'label': 'The sigil', 'path': str(dest / files['sigil'])})
        for name, entry in files['talismans'].items():
            if 'png' in entry:
                pictures.append({'key': f'talisman:{name}', 'label': f'Talisman: {name}', 'path': str(dest / entry['png'])})
        for key, rel in files['rites'].items():
            pictures.append({'key': f'rite:{key}', 'label': self.label(('rite', key)), 'path': str(dest / rel)})
        if 'unveiling' in files:
            pictures.append({'key': 'unveiling', 'label': 'The unveiling', 'path': str(dest / files['unveiling'])})
        if 'numbered' in files:
            pictures.append({'key': 'numbered', 'label': 'The unveiling with numbers',
                             'path': str(dest / files['numbered'])})
        for key, rel in files.get('wiring', {}).items():
            pictures.append({'key': f'wiring:{key}', 'label': f'Wiring: {key}', 'path': str(dest / rel)})
        current = bool(colophon) and colophon.get('build_hash') == seal(self.rubric, colophon.get('auto') or
                                                                   self.rubric.scrying['auto'])
        return {'folder': str(dest), 'text': text, 'pictures': pictures, 'cast': bool(colophon), 'current': current,
                'warnings': colophon.get('warnings', [])}

    def op_cast(self, req, emit=None):
        from .cast import cast
        buffer = []

        def log(*parts, end='\n', flush=False, **_):
            buffer.append(' '.join(str(p) for p in parts) + end)
            text = ''.join(buffer)
            *done, rest = text.split('\n')
            for line in done:
                if emit:
                    emit(line)
            buffer[:] = [rest]
            if rest and emit and flush:
                emit(rest)

        aspect = None if req.get('all') else self.aspect
        pages = cast(self.chapter, None, bool(req.get('force', True)), self.renderer_choice, False, aspect,
                     manifest=bool(req.get('manifest', False)), log=log)
        if buffer and buffer[0] and emit:
            emit(buffer[0])
        self.load()
        return {'pages': [str(p) for p in pages], **self.op_views(req)}

    def handle(self, req, emit=None):
        op = req.get('op')
        fn = getattr(self, f'op_{op}', None) if isinstance(op, str) else None
        if fn is None:
            raise OracleError(f'unknown op {op!r}')
        return fn(req, emit) if op == 'cast' else fn(req)

    def close(self):
        for path in self.renders:
            path.unlink(missing_ok=True)
        try:
            self.tmp.rmdir()
        except OSError:
            pass


EDIT_PATHS = {
    ('chapter',): {'title', 'version', 'description', 'author', 'license', 'url'},
    ('materia',): {'name', 'density', 'price_per_kg'},
    ('rites', '*'): {'title', 'text', 'hide', 'after'},
    ('rites',): {'*'},
    ('reagents', '*'): {'price', 'pack', 'url', 'notes'},
}


def _apply(doc, change, new_table):
    """Set (or remove, for a null value) one key of the rubric document. Only the keys of EDIT_PATHS can change."""
    path = change.get('path') if isinstance(change, dict) else None
    if not isinstance(path, list) or len(path) not in (2, 3) or not all(isinstance(p, str) and p for p in path):
        raise OracleError(f'{change!r}: a change needs a path of 2 or 3 names')
    *tables, key = path
    pattern = (tables[0],) if len(tables) == 1 else (tables[0], '*')
    allowed = EDIT_PATHS.get(pattern, ())
    if key not in allowed and not ('*' in allowed and change.get('value') is None):
        raise OracleError(f'the glass cannot change {".".join(path)}')
    value = change.get('value')
    node = doc
    for name in tables:
        if name not in node:
            if value is None:
                return
            node[name] = new_table()
        node = node[name]
    if value is None or value == '':
        if key in node:
            del node[key]
    else:
        node[key] = value


def _camera(value):
    try:
        az, el = (float(v) for v in value)
    except (TypeError, ValueError) as e:
        raise OracleError(f'camera {value!r}: use [azimuth, elevation]') from e
    az = (az + 180) % 360 - 180
    el = max(-89.0, min(89.0, el))
    return (round(az, 2), round(el, 2))


def serve(chapter, aspect_filter=None, renderer=None, stdin=None, stdout=None):
    """Answer the requests on stdin until it closes. Each print of an incantation goes to stderr."""
    stdin = stdin or sys.stdin
    out = stdout or sys.stdout
    sys.stdout = sys.stderr

    def answer(value):
        out.write(json.dumps(value) + '\n')
        out.flush()

    try:
        oracle = Oracle(chapter, aspect_filter, renderer)
    except Exception as e:  # noqa: BLE001 - the glass shows the first error and stops
        traceback.print_exc()
        answer({'id': 0, 'ok': False, 'error': f'{type(e).__name__}: {e}'})
        return 1
    answer({'id': 0, 'ok': True, 'data': {'ready': True}})
    try:
        for line in stdin:
            if not line.strip():
                continue
            rid = None
            try:
                req = json.loads(line)
                rid = req.get('id')

                def emit(text, rid=rid):
                    answer({'id': rid, 'event': 'log', 'text': text})

                answer({'id': rid, 'ok': True, 'data': oracle.handle(req, emit)})
            except Exception as e:  # noqa: BLE001 - one bad request must not stop the server
                if not isinstance(e, OracleError):
                    traceback.print_exc()
                answer({'id': rid, 'ok': False, 'error': f'{e}' if isinstance(e, OracleError) else
                        f'{type(e).__name__}: {e}'})
    finally:
        oracle.close()
    return 0
