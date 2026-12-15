"""Interfaces: connection shapes that come from STEP files, for example the Multiboard remix files.

An interface is a plugin. It has a name, the STEP file of the positive (the shape that you add to a part), the STEP
file of the negative (the shape that you cut from a part), the distance between its slots, and the URL where you
download the files. part-grimoire does not ship the STEP files: the license of a remix file usually does not let
others share it. You download the files of each interface that you use, one time, into the remix library.

    from partgrimoire import interfaces

    rail = interfaces.get('multiboard.lite_rail')
    body = rail.cut(body, at=(0, 0, 60), face=(-1, 0, 0), up=(0, 0, 1), slots=3)

The frame of the STEP files:

- z = 0 is the mating face. The positive is on the part below z = 0 and goes up to +z. The negative is cut into the
  part above z = 0. Thus `face` is +z for a positive and -z for a negative: the direction out of the part that
  carries the shape.
- +y is up: the direction in which the mate slides out. Slot 0 is at the origin, and slot k is at y = -k * pitch.

An interface with other directions sets `up`, and `face` in a `Remix`.

Add your own interface in one of two ways:

- In Python: `interfaces.register(Interface(...))`, for example at the top of an incantation.
- In TOML: put an `interfaces.toml` file next to the STEP files in a folder of the remix library. Each table of the
  file is one interface. part-grimoire reads these files the first time that you call `get()`.
"""
import os
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

ENV = 'PART_GRIMOIRE_REMIX'
ROLES = ('positive', 'negative')
GROW = ('repeat', 'trim')


class InterfaceError(ValueError):
    pass


class MissingFile(InterfaceError):
    """A STEP file of an interface is not in the remix library."""


def library():
    """The remix library: $PART_GRIMOIRE_REMIX, else $XDG_DATA_HOME/part-grimoire/remix
    (~/.local/share/part-grimoire/remix)."""
    if os.environ.get(ENV):
        return Path(os.environ[ENV]).expanduser()
    data = os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share'
    return Path(data) / 'part-grimoire' / 'remix'


@dataclass(frozen=True)
class Remix:
    """One STEP file of an interface. Give a field only if it is not the same as the default of the interface."""
    file: str
    slots: int | None = None            # the number of slots in the file
    grow: str | None = None             # how to make more slots: "repeat" the file, or "trim" a long file
    face: tuple | None = None           # the direction out of the part that carries the shape, in the file


@dataclass(frozen=True)
class Interface:
    """One interface plugin. All lengths are in mm. `positive` and `negative` are a file name or a `Remix`."""
    name: str                           # the key for get(), for example "multiboard.lite_rail"
    folder: str                         # the folder of the files: relative to the remix library, or absolute
    positive: str | Remix | None = None
    negative: str | Remix | None = None
    title: str = ''
    pitch: float = 25.0                 # the distance between two slots
    slots: int = 1                      # the default number of slots in each file
    grow: str = 'repeat'                # the default way to make more slots
    up: tuple = (0.0, 1.0, 0.0)         # the slide-out direction of the mate, in the files
    source: str = ''                    # the URL where you download the files
    package: str = ''                   # the name of the download at the source
    license: str = ''

    def __post_init__(self):
        if not (self.positive or self.negative):
            raise InterfaceError(f'interface {self.name!r}: give a positive file, a negative file, or both')
        if self.pitch <= 0:
            raise InterfaceError(f'interface {self.name!r}: pitch must be more than 0')
        object.__setattr__(self, 'up', tuple(float(c) for c in self.up))
        for role in ROLES:
            spec = getattr(self, role)
            if isinstance(spec, dict):
                spec = Remix(**spec)
            if isinstance(spec, str):
                spec = Remix(spec)
            if spec is not None:
                face = spec.face or ((0.0, 0.0, 1.0) if role == 'positive' else (0.0, 0.0, -1.0))
                spec = Remix(spec.file, int(spec.slots or self.slots), spec.grow or self.grow,
                             tuple(float(c) for c in face))
                if spec.grow not in GROW:
                    raise InterfaceError(f'interface {self.name!r}: grow {spec.grow!r}: use one of {", ".join(GROW)}')
                if spec.slots < 1:
                    raise InterfaceError(f'interface {self.name!r}: slots must be at least 1')
                if abs(np.dot(spec.face, self.up)) > 1e-6:
                    raise InterfaceError(f'interface {self.name!r}: up must be perpendicular to the {role} face')
            object.__setattr__(self, role, spec)

    def remix(self, role):
        if role not in ROLES:
            raise InterfaceError(f'role {role!r}: use positive or negative')
        spec = getattr(self, role)
        if spec is None:
            raise InterfaceError(f'interface {self.name!r} has no {role} file')
        return spec

    # --- the files ---

    def directory(self):
        p = Path(self.folder).expanduser()
        return p if p.is_absolute() else library() / p

    def path(self, role):
        return self.directory() / self.remix(role).file

    def missing(self):
        """The paths of the files that are not in the library."""
        return [self.path(r) for r in ROLES if getattr(self, r) is not None and not self.path(r).is_file()]

    def raw(self, role):
        """The shape of the file, as it is, in the frame of the file."""
        path = self.path(role)
        if not path.is_file():
            where = f'Download "{self.package}" from {self.source}' if self.source else 'Get the file'
            raise MissingFile(
                f'interface {self.name!r}: the {role} file is missing: {path}\n'
                f'{where}, and put "{path.name}" in {path.parent}. part-grimoire does not include the remix '
                f'files: you download the files of each interface that you use.')
        from badcad import get_engine
        return _read_step(str(path), path.stat().st_mtime_ns, get_engine())

    # --- the shapes ---

    def shape(self, role, slots=None, run=0.0):
        """The shape with `slots` slots, in the frame of the file. `slots=None` gives the file as it is.
        `run` (grow = "trim" only) keeps `run` mm more of the long file after the last slot, for example to let a
        channel go out at the edge of the part."""
        spec = self.remix(role)
        base = self.raw(role)
        slots = spec.slots if slots is None else int(slots)
        if slots < 1:
            raise InterfaceError(f'interface {self.name!r}: slots must be at least 1')
        up = np.array(self.up)
        if spec.grow == 'repeat':
            if run:
                raise InterfaceError(f'interface {self.name!r}: run needs grow = "trim"')
            if slots < spec.slots:
                raise InterfaceError(f'interface {self.name!r}: the {role} file has {spec.slots} slots; '
                                     f'give {spec.slots} or more')
            out = base
            for k in range(1, slots - spec.slots + 1):
                out = out + base.move(*(-k * self.pitch * up))
            return out
        if slots > spec.slots:
            raise InterfaceError(f'interface {self.name!r}: the {role} file has {spec.slots} slots; '
                                 f'give at most {spec.slots}')
        keep = (slots - 1) * self.pitch + self.pitch / 2 + run   # from slot 0 down to here
        return base & _half_space(up, -keep, base)

    def solid(self, role, at=(0, 0, 0), face=None, up=None, slots=None, run=0.0):
        """The shape, turned and moved into the part. `at` is the point of slot 0 on the mating face. `face` is the
        direction out of the part that carries the shape. `up` is the slide-out direction of the mate."""
        s = self.shape(role, slots, run)
        if face is None and up is None:
            return s.move(*at)
        m = _frame_matrix(np.array(self.remix(role).face), np.array(self.up), face, up, self.name)
        return s.transform(np.column_stack([m, np.asarray(at, float)]))

    def add(self, body, at=(0, 0, 0), face=None, up=None, slots=None, run=0.0):
        """`body` with the positive added."""
        return body + self.solid('positive', at, face, up, slots, run)

    def cut(self, body, at=(0, 0, 0), face=None, up=None, slots=None, run=0.0):
        """`body` with the negative cut out."""
        return body - self.solid('negative', at, face, up, slots, run)


def _frame_matrix(f_file, u_file, face, up, name):
    if face is None or up is None:
        raise InterfaceError(f'interface {name!r}: give both face and up, or neither')
    f, u = _unit(face), _unit(up)
    if abs(f @ u) > 1e-6:
        raise InterfaceError(f'interface {name!r}: face {tuple(face)} and up {tuple(up)} are not perpendicular')
    a = np.column_stack([f_file, u_file, np.cross(f_file, u_file)])
    b = np.column_stack([f, u, np.cross(f, u)])
    return b @ a.T


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _half_space(up, offset, solid):
    """A large box of all points p with p . up >= offset, around `solid`."""
    from badcad import cube
    b = np.asarray(solid.bounding_box(), float)
    lo, hi = b[:3], b[3:]
    size = float(np.max(hi - lo)) * 4 + 10
    box = cube(size, size, size).move(-size / 2, 0, -size / 2)          # y from 0 to size
    m = _frame_matrix(np.array([0.0, 0, 1]), np.array([0.0, 1, 0]), _any_perp(up), up, 'trim')
    return box.transform(np.column_stack([m, np.asarray(up, float) * offset]))


def _any_perp(v):
    v = _unit(v)
    a = np.array([1.0, 0, 0]) if abs(v[0]) < 0.9 else np.array([0.0, 0, 1])
    return np.cross(v, a)


@lru_cache(maxsize=64)
def _read_step(path, _mtime, engine):
    from badcad import Solid
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_Reader
    reader = STEPControl_Reader()
    if reader.ReadFile(path) != IFSelect_RetDone:
        raise InterfaceError(f'cannot read the STEP file {path}')
    reader.TransferRoots()
    solid = Solid(occ=reader.OneShape())
    return solid if engine == 'occt' else Solid(solid.manifold)


# --- the registry ---

_REGISTRY = {}
_LOADED = set()


def register(interface, replace=False):
    """Add an interface plugin. A second interface with the same name is an error, unless `replace`."""
    if interface.name in _REGISTRY and not replace and _REGISTRY[interface.name] != interface:
        raise InterfaceError(f'interface {interface.name!r} exists: give replace=True to change it')
    _REGISTRY[interface.name] = interface
    return interface


def load_toml(path, prefix=None):
    """Register each table of a TOML file as an interface. The name is "<prefix>.<table>"; the prefix is the
    name of the folder of the file. A relative `folder` is relative to the file."""
    path = Path(path)
    prefix = prefix or path.parent.name
    with open(path, 'rb') as f:
        data = tomllib.load(f)
    out = []
    for key, spec in data.items():
        if not isinstance(spec, dict):
            raise InterfaceError(f'{path}: {key!r} must be a table')
        spec = dict(spec)
        folder = Path(spec.pop('folder', '.'))
        spec['folder'] = str(folder if folder.is_absolute() else (path.parent / folder).resolve())
        try:
            out.append(register(Interface(name=f'{prefix}.{key}', **spec), replace=True))
        except TypeError as e:
            raise InterfaceError(f'{path}: [{key}]: {e}') from None
    return out


def _load_library():
    root = library()
    if root in _LOADED:
        return
    _LOADED.add(root)
    if root.is_dir():
        for p in sorted(root.glob('*/interfaces.toml')):
            load_toml(p)


def get(name):
    """The interface with this name."""
    _builtins()
    _load_library()
    if name not in _REGISTRY:
        raise InterfaceError(f'no interface {name!r}: use one of {", ".join(sorted(_REGISTRY))}')
    return _REGISTRY[name]


def all_interfaces():
    _builtins()
    _load_library()
    return [_REGISTRY[k] for k in sorted(_REGISTRY)]


def _builtins():
    from . import multiboard
    for interface in multiboard.INTERFACES:
        _REGISTRY.setdefault(interface.name, interface)
