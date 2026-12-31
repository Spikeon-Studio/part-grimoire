import difflib
import itertools
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

RUBRIC_NAMES = ('rubric.toml', 'rubric.json')
VISIONS = 'visions.toml'
DEFAULT_CAMERA = (-50.0, 30.0)
DEFAULT_TINCTURE = '#8f9296'
OUTPUTS = ('stl', 'step', 'glyphs', 'bound', 'sigil', 'illuminations', 'rites', 'unveiling', 'manifestation',
           'reagents', 'text', 'guide', 'spell')
AUTO = ('off', 'fit', 'jev')
RENDERERS = ('auto', 'gl', 'soft')


class RubricError(ValueError):
    pass


@dataclass(frozen=True)
class Key:
    kind: str
    default: object
    doc: str
    choices: tuple = ()


VIEW_KEYS = {
    'camera': Key('camera', None, 'The camera: `[azimuth, elevation]` in degrees. Azimuth 0 looks from the front '
                  '(-y), and 90 looks from the right (+x). Elevation 90 looks down from above.'),
    'zoom': Key('float', None, 'The zoom factor. 1 fits the whole view in the picture; 2 shows half the width.'),
    'center': Key('vec3', None, 'The point at the center of the picture, `[x, y, z]` in mm. If you do not set it, '
                  'the view is centered on its contents.'),
}

SCHEMA = {
    'chapter': {
        'name': Key('str', None, 'The name of the part. The page and the files use it. **Required.**'),
        'version': Key('str', None, 'The version of the part, for example `"2.1"`. **Required.**'),
        'incantation': Key('path', None, 'The Python file that has `talismans()`, relative to the rubric. '
                           '**Required.**'),
        'title': Key('str', '', 'The name in the page text. The default is `name`.'),
        'description': Key('str', '', 'One paragraph about the part, at the top of the page text.'),
        'author': Key('str', '', 'The author, in the page text and the colophon.'),
        'license': Key('str', '', 'The license of the part, for example `"CC-BY-4.0"`.'),
        'url': Key('str', '', 'A link to the part, in the page text.'),
        'engine': Key('choice', 'occt', '`occt` makes exact solids and exact STEP files. `manifold` makes meshes '
                      'only, and the cast writes no STEP files.', ('occt', 'manifold')),
    },
    'materia': {
        'name': Key('str', 'PLA', 'The name of the filament, in the page text.'),
        'density': Key('float', 1.24, 'The density of the filament in g/cm³, for the filament weight.'),
        'price_per_kg': Key('float', 20.0, 'The filament price in dollars per kg, for a talisman that has no price '
                            'in `[reagents]`.'),
    },
    'scrying': {
        **VIEW_KEYS,
        'camera': Key('camera', DEFAULT_CAMERA, 'The default camera of all views, `[azimuth, elevation]` in '
                      'degrees. Azimuth 0 looks from the front (-y), and 90 looks from the right (+x).'),
        'zoom': Key('float', 1.0, 'The default zoom of all views.'),
        'auto': Key('choice', 'off', 'The camera search for a view that has no stored camera. `off` uses the '
                    'default camera. `fit` finds the camera that shows the items best. `jev` does `fit`, then '
                    'lets Jev find from the best cameras.', AUTO),
        'jev': Key('str', '~/.claude/skills/jev/scripts/jev.py', 'The path of the Jev script, for `auto = "jev"` '
                   'and `divine --jev`. The environment variable `PART_GRIMOIRE_JEV` overrides it.'),
        'candidates': Key('int', 4, 'The number of best `fit` cameras that Jev finds from.'),
        'renderer': Key('choice', 'auto', '`gl` uses headless OpenGL. `soft` uses only the CPU and is slow. `auto` '
                        'uses `gl` if it can. The `--renderer` option overrides it.', RENDERERS),
        'size': Key('int', 1200, 'The dimension in pixels of the long side of an exploded view.'),
        'sigil_size': Key('int', 600, 'The dimension in pixels of the sigil and the illuminations (square pictures).'),
        'margin': Key('float', 0.06, 'The empty border around the contents, as a fraction of the picture dimension.'),
        'supersample': Key('int', 2, 'The scrying makes each picture this many times larger, then makes it '
                           'smaller. A larger value gives smoother edges but takes more time.'),
        'background': Key('str', 'transparent', '`transparent`, or a colour such as `"#ffffff"`.'),
        'edge_color': Key('color', '#2b2b2b', 'The colour of the edge lines.'),
        'crease_angle': Key('float', 35.0, 'Two faces that meet at more than this angle (degrees) get an edge '
                            'line.'),
        'lines': Key('bool', True, 'Draw the dash-dot lines from each reagent to its seat in the exploded views.'),
        'line_color': Key('color', '#4a4a4a', 'The colour of the dash-dot lines.'),
        'line_width': Key('float', 2.0, 'The width of the dash-dot lines, in pixels.'),
        'dash': Key('list[float]', [14.0, 4.0, 2.0, 4.0], 'The dash-dot pattern in pixels: dash, gap, dot, gap.'),
        'explode': Key('float', None, 'The explode distance in mm. If you do not set it, it is 35 % of the part '
                       'dimension (minimum 10 mm).'),
    },
    'page': {
        'outputs': Key('list[choice]', list(OUTPUTS), 'The outputs that the cast makes. Remove an output from the '
                       'list to skip it. ' + ', '.join(f'`{o}`' for o in OUTPUTS) + '.', OUTPUTS),
        'folder': Key('str', 'pages', 'The folder for the pages, relative to the chapter. The `--out` option '
                      'overrides it.'),
        'numbers': Key('bool', False, 'Also make the exploded view with a number at each part. The bill of materials '
                       'shows the same numbers. If the cast makes the guide, it always does this.'),
    },
    'guide': {
        'enabled': Key('bool', True, 'Make the guide. If the rubric has no `[guide]` table, the cast makes no guide.'),
        'subtitle': Key('str', '', 'One or two sentences below the title on the cover. The default is the '
                        '`description` of the chapter.'),
        'cover': Key('str', '', 'The name of the figure on the cover, from `figures()` of the incantation. The '
                     'default is the picture of the assembled part.'),
        'paper': Key('choice', 'letter', 'The paper of the PDF file.', ('letter', 'a4')),
        'facts': Key('pairs', [], 'The table on the cover: `[["Tilt", "0 to 30 degrees"], ...]`.'),
        'tools': Key('list[str]', [], 'The tools that the reader must have.'),
        'material': Key('pairs', [], 'Other material that is not in the bill of materials: '
                        '`[["Foam tape", "1 mm thick, 500 mm long"], ...]`.'),
        'checks': Key('triples', [], 'The dimensions that the reader must measure before the print: '
                      '`[["Thread of the button", "16.0 or less", "Change BUTTON_HOLE"], ...]`. The columns are the '
                      'dimension, the correct value, and the action for a different value.'),
        'checks_text': Key('str', '', 'The text above the table of the dimensions to measure (Markdown).'),
        'notes': Key('str', '', 'More text at the end of the page "Before you start" (Markdown).'),
        'pages': Key('guide_pages', [], 'More pages. See `[[guide.pages]]` below.'),
    },
    'glyphs': {
        'bed_lift': Key('float', 0.05, 'The height in mm above the bottom of a talisman of the cut for the `BED` '
                        'layer.'),
    },
    'manifestation': {
        'enabled': Key('bool', True, 'Call the familiar. `false` is the same as removing `manifestation` from '
                       '`[page] outputs`.'),
        'familiar': Key('choice', 'bambu', 'The slicer: `bambu` is Bambu Studio. `anycubic` is Anycubic Slicer Next, '
                        'for Anycubic printers and for Makeronline. The profile names are different in each slicer.',
                        ('bambu', 'anycubic')),
        'printer': Key('str', 'Bambu Lab P1S 0.4 nozzle', 'The machine profile. `part-grimoire lore machine` lists '
                       'them.'),
        'process': Key('str', '0.20mm Standard @BBL X1C', 'The process profile. If it does not fit the printer, the '
                       'familiar uses the same profile for that printer.'),
        'filament': Key('str', 'Bambu PLA Basic @BBL X1C', 'The filament profile. If it does not fit the printer, '
                        'the familiar uses the same profile for that printer.'),
        'tincture': Key('color', DEFAULT_TINCTURE, 'The filament colour in the print project.'),
        'bed_type': Key('str', '', 'The bed plate, for example `"Textured PEI Plate"`. Empty uses the default of the '
                        'printer.'),
        'arrange': Key('bool', True, 'Let the familiar arrange the talismans on the plates.'),
        'orient': Key('bool', True, 'Let the familiar turn each talisman to its best print orientation.'),
        'slice': Key('bool', True, 'Also slice the plates into a G-code 3MF, with the print time and filament.'),
        'timeout': Key('int', 900, 'The maximum time in seconds for one call of the familiar.'),
        'settings': Key('table', {}, 'Process settings that replace the values of the process profile, with the '
                        'names that the slicer uses, for example `sparse_infill_density = "15%"`.'),
        'plates': Key('plates', [], 'The position of each talisman, with one `[[manifestation.plates]]` table for '
                      'each plate: `lid = [128, 90]` is the center of the talisman on the plate in mm, and '
                      '`lid = [128, 90, 45]` also turns it by 45 degrees. Then the familiar does not arrange or '
                      'orient the talismans.'),
        'gap': Key('float', 1.0, 'The smallest gap in mm between two talismans on a plate of `plates`.'),
    },
}

DYNAMIC = {
    'aspects': 'One key for each axis. The value is the list of values of that axis.',
    'tinctures': 'One key for each talisman name, and `default`. The value is a colour.',
    'reagents': 'One table for each reagent or talisman name.',
    'rites': 'One table for each rite key.',
}

REAGENT_KEYS = {
    'kind': Key('choice', None, 'The shape of the reagent. See the reagent kinds.'),
    'price': Key('float', None, 'The price in dollars of one pack.'),
    'pack': Key('int', 1, 'The number of items in one pack.'),
    'url': Key('str', '', 'A link to buy the item. The reagent list links it.'),
    'notes': Key('str', '', 'A note for the reagent list.'),
    'tincture': Key('color', None, 'The colour of the reagent in the pictures.'),
    'label': Key('str', '', 'The name of the item in the parts list of the guide. The default is the name of the '
                 'item.'),
    'same_as': Key('str', '', 'The name of an item that is the same. The two items get one number and one line in '
                   'the parts list of the guide.'),
    'fastener': Key('bool', None, 'A fastener gets a letter in the numbered exploded view, and other items get a '
                    'number. The default comes from `kind`: screws, nuts, washers, and inserts are fasteners.'),
    'row': Key('choice', None, 'The row of the number in the numbered exploded view: above or below. In a tall '
               'picture, `top` is the left side and `bottom` is the right side. The default is automatic.',
               ('top', 'bottom')),
}

RITE_KEYS = {
    'title': Key('str', '', 'The heading of the rite in the page text.'),
    'text': Key('str', '', 'The instructions of the rite, below its exploded view.'),
    'warnings': Key('list[str]', [], 'Warnings above the instructions: a danger for the reader or for the parts.'),
    'cautions': Key('list[str]', [], 'Cautions above the instructions: an error that is easy to make.'),
    **VIEW_KEYS,
    'explode': Key('float', None, 'The explode distance of this rite in mm.'),
    'after': Key('str', None, 'Makes this rite a free rite of the rubric, after the rite with this key (`"start"`: '
                 'before all rites). A free rite shows all the items at their assembled positions, and `items` moves '
                 'them. Use it for a rite that the incantation does not define. The scrying glass writes it.'),
    'hide': Key('list[str]', None, 'The item names that the exploded view of this rite does not show.'),
    'items': Key('factors', None, 'The explode factor of each item of this rite, by item name: '
                 '`{"M3x10 screw" = 1.8}`. It replaces the `explode=` of the item in the incantation. An item moves '
                 'its factor times the explode distance along its line. The scrying glass writes it.'),
}

SCRYING_VIEWS = {
    'sigil': ('The sigil: the thumbnail of the bound form.', VIEW_KEYS),
    'unveiling': ('The unveiling: the exploded view of all rites.',
                  {**VIEW_KEYS, 'explode': Key('float', None, 'The explode distance of the unveiling in mm.')}),
    'talismans': ('One table for each talisman name: the camera of its illumination.', VIEW_KEYS),
}

GUIDE_PAGE_KEYS = {
    'title': Key('str', None, 'The heading of the page. **Required.**'),
    'place': Key('choice', 'end', '`start` puts the page before the steps, and `end` puts it after the steps.',
                 ('start', 'end')),
    'blocks': Key('guide_blocks', [], 'The contents: one `[[guide.pages.blocks]]` table for each block.'),
}

GUIDE_BLOCK_KEYS = {
    'figure': Key('str', '', 'The name of a figure from `figures()` of the incantation.'),
    'text': Key('str', '', 'The text (Markdown): paragraphs, `###` headings, lists, tables, and `**bold**` text.'),
    'beside': Key('bool', False, 'Put the figure on the left side of the text, not above it.'),
}

PRICE_KEYS = ('price', 'pack', 'url', 'notes')
PART_KEYS = ('label', 'same_as', 'fastener', 'row')


@dataclass(frozen=True)
class Price:
    price: float
    pack: int = 1
    url: str = ''
    notes: str = ''

    @property
    def unit(self):
        return self.price / self.pack


@dataclass(frozen=True)
class PartWords:
    """How the guide shows an item of the bill of materials."""
    label: str = ''
    same_as: str = ''
    fastener: bool | None = None
    row: str | None = None


@dataclass(frozen=True)
class ViewSpec:
    camera: tuple | None = None
    zoom: float | None = None
    center: tuple | None = None
    explode: float | None = None
    items: tuple | None = None

    def over(self, other):
        items = None
        if self.items is not None or other.items is not None:
            items = tuple(sorted({**dict(other.items or ()), **dict(self.items or ())}.items()))
        return ViewSpec(*(a if a is not None else b for a, b in zip(
            (self.camera, self.zoom, self.center, self.explode),
            (other.camera, other.zoom, other.center, other.explode))), items)

    def factors(self):
        return dict(self.items or ())

    def is_empty(self):
        return self == ViewSpec()


@dataclass(frozen=True)
class RiteText:
    title: str = ''
    text: str = ''
    after: str | None = None
    hide: tuple = ()
    warnings: tuple = ()
    cautions: tuple = ()


@dataclass
class Rubric:
    file: Path
    chapter: dict
    incantation: Path
    aspects: dict = field(default_factory=dict)
    tinctures: dict = field(default_factory=dict)
    reagent_kinds: dict = field(default_factory=dict)
    reagent_tinctures: dict = field(default_factory=dict)
    prices: dict = field(default_factory=dict)
    rites: dict = field(default_factory=dict)
    views: dict = field(default_factory=dict)
    visions: dict = field(default_factory=dict)
    materia: dict = field(default_factory=dict)
    scrying: dict = field(default_factory=dict)
    page: dict = field(default_factory=dict)
    glyphs: dict = field(default_factory=dict)
    manifestation: dict = field(default_factory=dict)
    guide: dict | None = None
    part_words: dict = field(default_factory=dict)

    @property
    def folder(self):
        return self.file.parent

    @property
    def name(self):
        return self.chapter['name']

    @property
    def title(self):
        return self.chapter['title'] or self.chapter['name']

    @property
    def version(self):
        return self.chapter['version']

    @property
    def engine(self):
        return self.chapter['engine']

    def each_aspect(self):
        if not self.aspects:
            return [{}]
        names = list(self.aspects)
        return [dict(zip(names, combo)) for combo in itertools.product(*(self.aspects[n] for n in names))]

    def aspect_tag(self, aspect):
        return ''.join(f'--{axis}-{value}' for axis, value in aspect.items())

    def tincture(self, talisman):
        return self.tinctures.get(talisman, self.tinctures.get('default', DEFAULT_TINCTURE))

    def wants(self, output):
        if output == 'manifestation' and not self.manifestation['enabled']:
            return False
        if output == 'guide' and not (self.guide and self.guide['enabled']):
            return False
        return output in self.page['outputs']

    @property
    def numbered(self):
        """True if the parts get numbers: in the numbered exploded view and in the bill of materials."""
        return self.page['numbers'] or self.wants('guide')

    def default_view(self):
        s = self.scrying
        return ViewSpec(s['camera'], s['zoom'], s['center'], s['explode'])

    def stored_view(self, key):
        return self.views.get(key, ViewSpec()).over(self.visions.get(key, ViewSpec()))


def find(path):
    path = Path(path).resolve()
    if path.is_file():
        return path
    for name in RUBRIC_NAMES:
        if (path / name).is_file():
            return path / name
    raise RubricError(f'{path}: no {" or ".join(RUBRIC_NAMES)} found')


def load(path):
    file = find(path)
    try:
        raw = tomllib.loads(file.read_text()) if file.suffix == '.toml' else json.loads(file.read_text())
    except (tomllib.TOMLDecodeError, json.JSONDecodeError) as e:
        raise RubricError(f'{file}: {e}') from e
    rubric = parse(raw, file)
    visions = file.parent / VISIONS
    if visions.is_file():
        try:
            rubric.visions = parse_views(tomllib.loads(visions.read_text()), visions)
        except tomllib.TOMLDecodeError as e:
            raise RubricError(f'{visions}: {e}') from e
    return rubric


def parse(raw, file):
    known = set(SCHEMA) | set(DYNAMIC)
    for key in raw:
        if key not in known:
            raise RubricError(f'{file}: unknown table [{key}]{_hint(key, known)}')
    chapter = _fields(_table(raw, 'chapter', file, required=True), SCHEMA['chapter'], file, '[chapter]', required=(
        'name', 'version', 'incantation'))
    incantation = (file.parent / chapter['incantation']).resolve()
    if not incantation.is_file():
        raise RubricError(f'{file}: the incantation {chapter["incantation"]} does not exist')

    aspects = _table(raw, 'aspects', file)
    for axis, values in aspects.items():
        if not isinstance(values, list) or not values:
            raise RubricError(f'{file}: [aspects] {axis} must be a list of one or more values')

    tinctures = {k: _convert('color', v, file, f'[tinctures] {k}') for k, v in _table(raw, 'tinctures', file).items()}

    prices, kinds, reagent_tinctures, part_words = {}, {}, {}, {}
    for name, row in _table(raw, 'reagents', file).items():
        where = f'[reagents."{name}"]'
        if not isinstance(row, dict):
            raise RubricError(f'{file}: {where} must be a table')
        if 'pack' in row and 'price' not in row:
            raise RubricError(f'{file}: {where} has a pack but no "price"')
        if 'price' in row:
            pack = _convert('int', row.get('pack', 1), file, f'{where} pack')
            if pack < 1:
                raise RubricError(f'{file}: {where} pack must be 1 or more')
            prices[name] = Price(_convert('float', row['price'], file, f'{where} price'), pack,
                                 str(row.get('url', '')), str(row.get('notes', '')))
        if 'tincture' in row:
            reagent_tinctures[name] = _convert('color', row['tincture'], file, f'{where} tincture')
        words = {k: _convert(REAGENT_KEYS[k].kind, row[k], file, f'{where} {k}', REAGENT_KEYS[k].choices)
                 for k in PART_KEYS if k in row}
        if words:
            part_words[name] = PartWords(**words)
        spec = {k: v for k, v in row.items() if k not in PRICE_KEYS + PART_KEYS and k != 'tincture'}
        if spec:
            if 'kind' not in spec:
                raise RubricError(f'{file}: {where} has dimensions ({", ".join(spec)}) but no "kind"')
            kinds[name] = spec

    rites, views = {}, {}
    for key, row in _table(raw, 'rites', file).items():
        if not isinstance(row, dict):
            raise RubricError(f'{file}: [rites.{key}] must be a table')
        values = _fields(row, RITE_KEYS, file, f'[rites.{key}]')
        rites[key] = RiteText(values['title'], values['text'], values['after'], tuple(values['hide'] or ()),
                              tuple(values['warnings']), tuple(values['cautions']))
        views[('rite', key)] = _view(values)

    scrying_raw = dict(_table(raw, 'scrying', file))
    for name, (_, keys) in SCRYING_VIEWS.items():
        sub = scrying_raw.pop(name, None)
        if sub is None:
            continue
        if not isinstance(sub, dict):
            raise RubricError(f'{file}: [scrying.{name}] must be a table')
        if name == 'talismans':
            for talisman, row in sub.items():
                views[('talisman', talisman)] = _view(_fields(row, keys, file, f'[scrying.talismans."{talisman}"]'))
        else:
            views[(name, None)] = _view(_fields(sub, keys, file, f'[scrying.{name}]'))

    return Rubric(
        file=file,
        chapter=chapter,
        incantation=incantation,
        aspects=aspects,
        tinctures=tinctures,
        reagent_kinds=kinds,
        reagent_tinctures=reagent_tinctures,
        prices=prices,
        rites=rites,
        views=views,
        materia=_fields(_table(raw, 'materia', file), SCHEMA['materia'], file, '[materia]'),
        scrying=_fields(scrying_raw, SCHEMA['scrying'], file, '[scrying]'),
        page=_fields(_table(raw, 'page', file), SCHEMA['page'], file, '[page]'),
        glyphs=_fields(_table(raw, 'glyphs', file), SCHEMA['glyphs'], file, '[glyphs]'),
        manifestation=_fields(_table(raw, 'manifestation', file), SCHEMA['manifestation'], file, '[manifestation]'),
        guide=_fields(_table(raw, 'guide', file), SCHEMA['guide'], file, '[guide]') if 'guide' in raw else None,
        part_words=part_words,
    )


def parse_views(raw, file):
    views = {}
    for name, sub in raw.items():
        if name == 'rites':
            for key, row in sub.items():
                views[('rite', key)] = _view(_fields(row, {**VIEW_KEYS, 'explode': RITE_KEYS['explode'],
                                                           'items': RITE_KEYS['items']}, file,
                                                     f'[rites.{key}]'))
        elif name == 'talismans':
            for key, row in sub.items():
                views[('talisman', key)] = _view(_fields(row, VIEW_KEYS, file, f'[talismans."{key}"]'))
        elif name in ('sigil', 'unveiling'):
            views[(name, None)] = _view(_fields(sub, SCRYING_VIEWS[name][1], file, f'[{name}]'))
        else:
            raise RubricError(f'{file}: unknown table [{name}]')
    return views


def _view(values):
    items = values.get('items')
    return ViewSpec(values.get('camera'), values.get('zoom'), values.get('center'), values.get('explode'),
                    tuple(sorted(items.items())) if items else None)


def _fields(table, keys, file, where, required=()):
    for key in table:
        if key not in keys:
            raise RubricError(f'{file}: {where} has an unknown key "{key}"{_hint(key, keys)}')
    out = {}
    for key, spec in keys.items():
        if key in table:
            out[key] = _convert(spec.kind, table[key], file, f'{where} {key}', spec.choices)
        elif key in required:
            raise RubricError(f'{file}: {where} needs "{key}"')
        else:
            out[key] = spec.default
    return out


def _convert(kind, value, file, where, choices=()):
    try:
        if kind in ('str', 'path'):
            if not isinstance(value, str):
                raise TypeError
            return value
        if kind == 'int':
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError
            return value
        if kind == 'float':
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError
            return float(value)
        if kind == 'bool':
            if not isinstance(value, bool):
                raise TypeError
            return value
        if kind == 'color':
            if not (isinstance(value, str) and value.startswith('#') and len(value) == 7):
                raise TypeError
            int(value[1:], 16)
            return value.lower()
        if kind == 'camera':
            if not (isinstance(value, list) and len(value) == 2):
                raise TypeError
            return tuple(_convert('float', v, file, where) for v in value)
        if kind == 'vec3':
            if not (isinstance(value, list) and len(value) == 3):
                raise TypeError
            return tuple(_convert('float', v, file, where) for v in value)
        if kind == 'list[str]':
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                raise TypeError
            return list(value)
        if kind == 'list[float]':
            if not isinstance(value, list) or not value:
                raise TypeError
            return [_convert('float', v, file, where) for v in value]
        if kind == 'choice':
            if value not in choices:
                raise RubricError(f'{file}: {where} must be one of {", ".join(map(repr, choices))}, not {value!r}')
            return value
        if kind == 'list[choice]':
            if not isinstance(value, list):
                raise TypeError
            for v in value:
                if v not in choices:
                    raise RubricError(f'{file}: {where} has {v!r}; use only {", ".join(choices)}')
            return list(value)
        if kind == 'table':
            if not isinstance(value, dict):
                raise TypeError
            return dict(value)
        if kind in ('pairs', 'triples'):
            n = 2 if kind == 'pairs' else 3
            if not isinstance(value, list) or not all(isinstance(r, list) and len(r) == n and
                                                      all(isinstance(v, str) for v in r) for r in value):
                raise TypeError
            return [tuple(r) for r in value]
        if kind == 'plates':
            if not isinstance(value, list) or not all(isinstance(p, dict) and p for p in value):
                raise TypeError
            plates, seen = [], set()
            for k, plate in enumerate(value, start=1):
                plates.append({})
                for name, spot in plate.items():
                    if not isinstance(spot, list) or len(spot) not in (2, 3):
                        raise RubricError(f'{file}: {where} {k} "{name}" must be [x, y] or [x, y, turn], not {spot!r}')
                    if name in seen:
                        raise RubricError(f'{file}: {where} has "{name}" two times')
                    seen.add(name)
                    plates[-1][name] = tuple(_convert('float', v, file, f'{where} {k} "{name}"')
                                             for v in [*spot, 0.0][:3])
            return plates
        if kind in ('guide_pages', 'guide_blocks'):
            if not isinstance(value, list) or not all(isinstance(r, dict) for r in value):
                raise TypeError
            if kind == 'guide_pages':
                return [_fields(r, GUIDE_PAGE_KEYS, file, '[[guide.pages]]', required=('title',)) for r in value]
            return [_fields(r, GUIDE_BLOCK_KEYS, file, '[[guide.pages.blocks]]') for r in value]
        if kind == 'factors':
            if not isinstance(value, dict):
                raise TypeError
            out = {str(k): _convert('float', v, file, f'{where}.{k}') for k, v in value.items()}
            if any(v < 0 for v in out.values()):
                raise RubricError(f'{file}: {where}: an explode factor must be 0 or more')
            return out
    except RubricError:
        raise
    except (TypeError, ValueError):
        raise RubricError(f'{file}: {where} must be {_KIND_TEXT[kind]}, not {value!r}') from None
    raise AssertionError(kind)


_KIND_TEXT = {
    'str': 'a string', 'path': 'a file path string', 'int': 'a whole number', 'float': 'a number',
    'bool': 'true or false', 'color': 'a colour "#rrggbb"', 'camera': '[azimuth, elevation]',
    'vec3': '[x, y, z]', 'list[float]': 'a list of numbers', 'list[str]': 'a list of strings', 'choice': 'one of the permitted values',
    'list[choice]': 'a list', 'table': 'a table', 'factors': 'a table of item name = number',
    'pairs': 'a list of rows with 2 strings', 'triples': 'a list of rows with 3 strings',
    'plates': 'a list of tables of talisman name = position', 'guide_pages': 'a list of tables',
    'guide_blocks': 'a list of tables',
}


def kind_text(kind):
    return _KIND_TEXT[kind]


def _hint(key, known):
    near = difflib.get_close_matches(key, list(known), n=1)
    return f' (did you mean "{near[0]}"?)' if near else ''


def _table(raw, key, file, required=False):
    value = raw.get(key)
    if value is None:
        if required:
            raise RubricError(f'{file}: the [{key}] table is missing')
        return {}
    if not isinstance(value, dict):
        raise RubricError(f'{file}: [{key}] must be a table')
    return value


def write_visions(path, views):
    lines = ['# Cameras that `part-grimoire divine` found. The rubric overrides them.', '']

    def block(header, spec):
        lines.append(f'[{header}]')
        if spec.camera is not None:
            lines.append(f'camera = [{spec.camera[0]:g}, {spec.camera[1]:g}]')
        if spec.zoom is not None:
            lines.append(f'zoom = {spec.zoom:g}')
        if spec.center is not None:
            lines.append('center = [' + ', '.join(f'{v:g}' for v in spec.center) + ']')
        if spec.explode is not None:
            lines.append(f'explode = {spec.explode:g}')
        if spec.items:
            lines.append('items = { ' + ', '.join(f'{json.dumps(k)} = {v:g}' for k, v in spec.items) + ' }')
        lines.append('')

    order = {'sigil': 0, 'talisman': 1, 'rite': 2, 'unveiling': 3}
    for (kind, name), spec in sorted(views.items(), key=lambda kv: (order[kv[0][0]], str(kv[0][1]))):
        if spec.is_empty():
            continue
        if kind == 'rite':
            block(f'rites.{json.dumps(name)}', spec)
        elif kind == 'talisman':
            block(f'talismans.{json.dumps(name)}', spec)
        else:
            block(kind, spec)
    Path(path).write_text('\n'.join(lines))
