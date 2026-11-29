import itertools
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

RUBRIC_NAMES = ('rubric.toml', 'rubric.json')
DEFAULT_CAMERA = (-50.0, 30.0)
DEFAULT_TINCTURE = '#8f9296'
DEFAULT_PRINTER = 'Bambu Lab P1S 0.4 nozzle'
DEFAULT_PROCESS = '0.20mm Standard @BBL X1C'
DEFAULT_FILAMENT = 'Bambu PLA Basic @BBL X1C'
PRICE_KEYS = ('price', 'pack', 'url', 'notes')


class RubricError(ValueError):
    pass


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
class RiteText:
    title: str = ''
    text: str = ''


@dataclass
class Rubric:
    file: Path
    name: str
    title: str
    version: str
    description: str
    incantation: Path
    engine: str = 'occt'
    aspects: dict = field(default_factory=dict)
    tinctures: dict = field(default_factory=dict)
    reagent_kinds: dict = field(default_factory=dict)
    prices: dict = field(default_factory=dict)
    rites: dict = field(default_factory=dict)
    density: float = 1.24
    filament_price_per_kg: float = 20.0
    camera: tuple = DEFAULT_CAMERA
    size: int = 1200
    sigil_size: int = 600
    explode: float | None = None
    background: str = 'transparent'
    manifest: bool = True
    printer: str = DEFAULT_PRINTER
    process: str = DEFAULT_PROCESS
    filament: str = DEFAULT_FILAMENT
    filament_tincture: str = DEFAULT_TINCTURE
    slice: bool = True

    @property
    def chapter(self):
        return self.file.parent

    def each_aspect(self):
        if not self.aspects:
            return [{}]
        names = list(self.aspects)
        return [dict(zip(names, combo)) for combo in itertools.product(*(self.aspects[n] for n in names))]

    def aspect_tag(self, aspect):
        return ''.join(f'--{axis}-{value}' for axis, value in aspect.items())

    def tincture(self, talisman):
        return self.tinctures.get(talisman, self.tinctures.get('default', DEFAULT_TINCTURE))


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
    return parse(raw, file)


def parse(raw, file):
    chapter = _table(raw, 'chapter', file, required=True)
    for key in ('name', 'version', 'incantation'):
        if not chapter.get(key):
            raise RubricError(f'{file}: [chapter] needs "{key}"')
    incantation = (file.parent / chapter['incantation']).resolve()
    if not incantation.is_file():
        raise RubricError(f'{file}: the incantation {chapter["incantation"]} does not exist')
    engine = chapter.get('engine', 'occt')
    if engine not in ('occt', 'manifold'):
        raise RubricError(f'{file}: engine must be "occt" or "manifold", not {engine!r}')

    aspects = _table(raw, 'aspects', file)
    for axis, values in aspects.items():
        if not isinstance(values, list) or not values:
            raise RubricError(f'{file}: [aspects] {axis} must be a list of one or more values')

    prices, kinds = {}, {}
    for name, row in _table(raw, 'reagents', file).items():
        if not isinstance(row, dict):
            raise RubricError(f'{file}: [reagents."{name}"] must be a table')
        if 'pack' in row and 'price' not in row:
            raise RubricError(f'{file}: [reagents."{name}"] has a pack but no "price"')
        if 'price' in row:
            pack = int(row.get('pack', 1))
            if pack < 1:
                raise RubricError(f'{file}: [reagents."{name}"] pack must be 1 or more')
            prices[name] = Price(float(row['price']), pack, row.get('url', ''), row.get('notes', ''))
        spec = {k: v for k, v in row.items() if k not in PRICE_KEYS}
        if spec:
            kinds[name] = spec

    rites = {key: RiteText(row.get('title', ''), row.get('text', '')) for key, row in _table(raw, 'rites', file).items()}
    materia = _table(raw, 'materia', file)
    scrying = _table(raw, 'scrying', file)
    manifestation = _table(raw, 'manifestation', file)
    camera = tuple(float(v) for v in scrying.get('camera', DEFAULT_CAMERA))
    if len(camera) != 2:
        raise RubricError(f'{file}: [scrying] camera must be [azimuth, elevation]')

    return Rubric(
        file=file,
        name=str(chapter['name']),
        title=str(chapter.get('title', chapter['name'])),
        version=str(chapter['version']),
        description=str(chapter.get('description', '')),
        incantation=incantation,
        engine=engine,
        aspects=aspects,
        tinctures=_table(raw, 'tinctures', file),
        reagent_kinds=kinds,
        prices=prices,
        rites=rites,
        density=float(materia.get('density', 1.24)),
        filament_price_per_kg=float(materia.get('price_per_kg', 20.0)),
        camera=camera,
        size=int(scrying.get('size', 1200)),
        sigil_size=int(scrying.get('sigil_size', 600)),
        explode=float(scrying['explode']) if 'explode' in scrying else None,
        background=str(scrying.get('background', 'transparent')),
        manifest=bool(manifestation.get('enabled', True)),
        printer=str(manifestation.get('printer', DEFAULT_PRINTER)),
        process=str(manifestation.get('process', DEFAULT_PROCESS)),
        filament=str(manifestation.get('filament', DEFAULT_FILAMENT)),
        filament_tincture=str(manifestation.get('tincture', DEFAULT_TINCTURE)),
        slice=bool(manifestation.get('slice', True)),
    )


def _table(raw, key, file, required=False):
    value = raw.get(key)
    if value is None:
        if required:
            raise RubricError(f'{file}: the [{key}] table is missing')
        return {}
    if not isinstance(value, dict):
        raise RubricError(f'{file}: [{key}] must be a table')
    return value
