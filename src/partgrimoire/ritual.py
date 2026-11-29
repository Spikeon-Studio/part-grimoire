from dataclasses import dataclass, field

import numpy as np

from . import hardware


class RitualError(ValueError):
    pass


@dataclass
class Rite:
    key: str
    title: str = ''
    text: str = ''
    camera: tuple | None = None


@dataclass
class Item:
    name: str
    kind: str
    solid: object = None
    tincture: str | None = None
    rite: str | None = None
    direction: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 1.0]))
    explode: float = 1.0
    seat: np.ndarray | None = None
    axis: np.ndarray | None = None
    spin: float = 0.0
    phantom: bool = False

    @property
    def in_reagent_list(self):
        return not self.phantom


@dataclass
class SceneObject:
    label: str
    solid: object
    tincture: str


@dataclass
class Scene:
    key: str
    title: str
    camera: tuple | None
    objects: list
    lines: list
    focus: list = field(default_factory=list)


class Ritual:
    def __init__(self):
        self.rites = []
        self.items = []

    def rite(self, key, title='', text='', camera=None):
        if any(r.key == key for r in self.rites):
            raise RitualError(f'rite {key!r} is defined two times')
        self.rites.append(Rite(str(key), title, text, tuple(camera) if camera else None))
        return self

    def talisman(self, name, solid, rite=None, direction=(0, 0, 1), explode=1.0, tincture=None, phantom=False):
        self.items.append(Item(name, 'talisman', solid, tincture, rite, _unit(direction), explode, phantom=phantom))
        return self

    def reagent(self, name, at, axis=(0, 0, 1), rite=None, explode=1.0, direction=None, spin=0.0,
                solid=None, tincture=None, phantom=False):
        axis = _unit(axis)
        self.items.append(Item(name, 'reagent', solid, tincture, rite, axis if direction is None else _unit(direction),
                               explode, np.asarray(at, float), axis, spin, phantom))
        return self

    def fastener(self, fastener, rite=None, explode=1.0, end_rite=None, end_explode=None):
        """Add the reagents of a fastener from fasteners.install(): the screw, the washer, and the nut or the insert.

        The screw and the washer go on in `rite`. The nut or the insert goes on in `end_rite` (default: `rite`).
        `end_explode` is the explode distance of the nut or the insert (default: `explode`)."""
        end_rite = rite if end_rite is None else end_rite
        end_explode = explode if end_explode is None else end_explode
        for part in fastener.parts():
            e = {'screw': explode, 'washer': 0.6 * explode}.get(part.role, end_explode)
            self.reagent(part.name, part.at, part.axis, end_rite if part.role == 'end' else rite, e, part.direction,
                         part.spin, part.solid, part.tincture)
        return self

    def resolve(self, kinds):
        known = {r.key for r in self.rites}
        models = {}
        for item in self.items:
            if item.rite is not None and item.rite not in known:
                raise RitualError(f'{item.name}: rite {item.rite!r} is not defined; call rite({item.rite!r}) first')
            if item.kind != 'reagent':
                continue
            if item.solid is None:
                if item.name not in models:
                    if item.name not in kinds:
                        raise RitualError(f'reagent "{item.name}" has no kind in [reagents."{item.name}"] of the rubric '
                                          'and no solid= in the incantation')
                    models[item.name] = hardware.model(item.name, kinds[item.name])
                local, tincture = models[item.name]
                item.tincture = item.tincture or tincture
            else:
                local = item.solid
                item.tincture = item.tincture or hardware.STEEL
            if item.spin:
                local = local.rotate(z=item.spin)
            item.solid = local.orient(item.axis, origin=item.seat)
        return self

    def order(self, item):
        if item.rite is None:
            return -1
        return [r.key for r in self.rites].index(item.rite)

    def bound(self):
        objects = [self._object(i, 0.0) for i in self.items]
        focus = [k for k, i in enumerate(self.items) if i.kind == 'talisman' and not i.phantom]
        return Scene('bound', 'Bound', None, objects, [], focus or list(range(len(objects))))

    def rite_scenes(self, explode):
        scenes = []
        for k, rite in enumerate(self.rites):
            e = explode(rite.key)
            objects, lines, focus = [], [], []
            for item in self.items:
                n = self.order(item)
                if n > k:
                    continue
                move = e * item.explode if n == k else 0.0
                if n == k:
                    focus.append(len(objects))
                objects.append(self._object(item, move))
                if move > 0 and item.seat is not None:
                    lines.append((item.seat, item.seat + item.direction * move))
            scenes.append(Scene(rite.key, rite.title, rite.camera, objects, lines, focus))
        return scenes

    def unveiling(self, e):
        objects, lines = [], []
        for item in self.items:
            move = (self.order(item) + 1) * e * item.explode
            objects.append(self._object(item, move))
            if move > 0 and item.seat is not None:
                lines.append((item.seat, item.seat + item.direction * move))
        return Scene('unveiling', 'The unveiling', None, objects, lines, list(range(len(objects))))

    def _object(self, item, move):
        solid = item.solid.move(*(item.direction * move)) if move else item.solid
        return SceneObject(item.name, solid, item.tincture)


def default(talismans):
    r = Ritual()
    for name, solid in talismans.items():
        r.talisman(name, solid)
    return r


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    if n < 1e-12:
        raise RitualError('a direction or axis can not be (0, 0, 0)')
    return v / n
