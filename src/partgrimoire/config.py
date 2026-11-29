import itertools
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_NAMES = ('part.toml', 'part.json')
DEFAULT_CAMERA = (-50.0, 30.0)
DEFAULT_PIECE_COLOR = '#8f9296'
DEFAULT_PRINTER = 'Bambu Lab P1S 0.4 nozzle'
DEFAULT_PROCESS = '0.20mm Standard @BBL X1C'
DEFAULT_FILAMENT = 'Bambu PLA Basic @BBL X1C'


class ConfigError(ValueError):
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
class StepText:
    title: str = ''
    text: str = ''


@dataclass
class Config:
    file: Path
    name: str
    title: str
    version: str
    description: str
    source: Path
    engine: str = 'occt'
    axes: dict = field(default_factory=dict)
    colors: dict = field(default_factory=dict)
    hardware: dict = field(default_factory=dict)
    prices: dict = field(default_factory=dict)
    steps: dict = field(default_factory=dict)
    density: float = 1.24
    filament_price_per_kg: float = 20.0
    camera: tuple = DEFAULT_CAMERA
    size: int = 1200
    thumb_size: int = 600
    explode: float | None = None
    background: str = 'transparent'
    print_enabled: bool = True
    printer: str = DEFAULT_PRINTER
    process: str = DEFAULT_PROCESS
    filament: str = DEFAULT_FILAMENT
    filament_color: str = '#8f9296'
    slice: bool = True

    @property
    def root(self):
        return self.file.parent

    def variants(self):
        if not self.axes:
            return [{}]
        names = list(self.axes)
        return [dict(zip(names, combo)) for combo in itertools.product(*(self.axes[n] for n in names))]

    def variant_tag(self, variant):
        return ''.join(f'--{axis}-{value}' for axis, value in variant.items())

    def color(self, piece):
        return self.colors.get(piece, self.colors.get('default', DEFAULT_PIECE_COLOR))


def find(path):
    path = Path(path).resolve()
    if path.is_file():
        return path
    for name in CONFIG_NAMES:
        if (path / name).is_file():
            return path / name
    raise ConfigError(f'{path}: no {" or ".join(CONFIG_NAMES)} found')


def load(path):
    file = find(path)
    try:
        raw = tomllib.loads(file.read_text()) if file.suffix == '.toml' else json.loads(file.read_text())
    except (tomllib.TOMLDecodeError, json.JSONDecodeError) as e:
        raise ConfigError(f'{file}: {e}') from e
    return parse(raw, file)


def parse(raw, file):
    part = _table(raw, 'part', file, required=True)
    for key in ('name', 'version', 'source'):
        if not part.get(key):
            raise ConfigError(f'{file}: [part] needs "{key}"')
    source = (file.parent / part['source']).resolve()
    if not source.is_file():
        raise ConfigError(f'{file}: the source {part["source"]} does not exist')
    engine = part.get('engine', 'occt')
    if engine not in ('occt', 'manifold'):
        raise ConfigError(f'{file}: engine must be "occt" or "manifold", not {engine!r}')

    axes = _table(raw, 'variants', file)
    for axis, values in axes.items():
        if not isinstance(values, list) or not values:
            raise ConfigError(f'{file}: [variants] {axis} must be a list of one or more values')

    prices = {}
    for name, row in _table(raw, 'bom', file).items():
        if 'price' not in row:
            raise ConfigError(f'{file}: [bom."{name}"] needs "price"')
        pack = int(row.get('pack', 1))
        if pack < 1:
            raise ConfigError(f'{file}: [bom."{name}"] pack must be 1 or more')
        prices[name] = Price(float(row['price']), pack, row.get('url', ''), row.get('notes', ''))

    steps = {key: StepText(row.get('title', ''), row.get('text', '')) for key, row in _table(raw, 'steps', file).items()}
    material = _table(raw, 'material', file)
    views = _table(raw, 'views', file)
    printing = _table(raw, 'print', file)
    camera = tuple(float(v) for v in views.get('camera', DEFAULT_CAMERA))
    if len(camera) != 2:
        raise ConfigError(f'{file}: [views] camera must be [azimuth, elevation]')

    return Config(
        file=file,
        name=str(part['name']),
        title=str(part.get('title', part['name'])),
        version=str(part['version']),
        description=str(part.get('description', '')),
        source=source,
        engine=engine,
        axes=axes,
        colors=_table(raw, 'colors', file),
        hardware=_table(raw, 'hardware', file),
        prices=prices,
        steps=steps,
        density=float(material.get('density', 1.24)),
        filament_price_per_kg=float(material.get('price_per_kg', 20.0)),
        camera=camera,
        size=int(views.get('size', 1200)),
        thumb_size=int(views.get('thumb_size', 600)),
        explode=float(views['explode']) if 'explode' in views else None,
        background=str(views.get('background', 'transparent')),
        print_enabled=bool(printing.get('enabled', True)),
        printer=str(printing.get('printer', DEFAULT_PRINTER)),
        process=str(printing.get('process', DEFAULT_PROCESS)),
        filament=str(printing.get('filament', DEFAULT_FILAMENT)),
        filament_color=str(printing.get('color', DEFAULT_PIECE_COLOR)),
        slice=bool(printing.get('slice', True)),
    )


def _table(raw, key, file, required=False):
    value = raw.get(key)
    if value is None:
        if required:
            raise ConfigError(f'{file}: the [{key}] table is missing')
        return {}
    if not isinstance(value, dict):
        raise ConfigError(f'{file}: [{key}] must be a table')
    return value
