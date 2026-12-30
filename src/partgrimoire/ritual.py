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
    free: bool = False
    direction: np.ndarray | None = None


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
    printing: bool = False      # an entrapped item: it goes in during the print, before the rites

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
        self.fasteners = []

    def rite(self, key, title='', text='', camera=None, free=False, direction=None):
        """Add a rite. A free rite has no items of its own: it shows all the items at their assembled positions, and
        the `items` of the rubric move them. Use it for a step that moves parts that are already together, such as
        an assembly that slides onto the wall. `direction` makes each item of the rite move along that line, not
        along its own line."""
        if any(r.key == key for r in self.rites):
            raise RitualError(f'rite {key!r} is defined two times')
        self.rites.append(Rite(str(key), title, text, tuple(camera) if camera else None, bool(free),
                               None if direction is None else _unit(direction)))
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
        """Add the reagents of a fastener from fasteners.install() or fasteners.install_magnet(): the screw, the
        washer, and the nut or the insert, or the two halves of a magnet.

        The screw and the washer go on in `rite`. The nut or the insert goes on in `end_rite` (default: `rite`).
        `end_explode` is the explode distance of the nut or the insert (default: `explode`)."""
        end_rite = rite if end_rite is None else end_rite
        end_explode = explode if end_explode is None else end_explode
        self.fasteners.append(fastener)
        for part in fastener.parts():
            if part.entrapped:      # it is in its talisman from the print: it is in no rite, and it does not move
                self.reagent(part.name, part.at, part.axis, None, 0.0, part.direction, part.spin, part.solid,
                             part.tincture, part.phantom)
                self.items[-1].printing = True
                continue
            e = {'screw': explode, 'washer': 0.6 * explode, 'magnet': explode}.get(part.role, end_explode)
            self.reagent(part.name, part.at, part.axis, end_rite if part.role == 'end' else rite, e, part.direction,
                         part.spin, part.solid, part.tincture, part.phantom)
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

    def add_free(self, key, title='', text='', after=None):
        """Add a free rite: a step of the rubric that shows all the items at their assembled positions. It comes after
        the rite `after` ("start": the first rite; no value or an unknown rite: the last rite)."""
        if any(r.key == key for r in self.rites):
            raise RitualError(f'rite {key!r} is defined two times')
        keys = [r.key for r in self.rites]
        at = 0 if after == 'start' else keys.index(after) + 1 if after in keys else len(keys)
        self.rites.insert(at, Rite(str(key), title, text, None, True))
        return self

    def order(self, item):
        if item.rite is None:
            return -1
        return [r.key for r in self.rites if not r.free].index(item.rite)

    def bound(self):
        objects = [self._object(i, 0.0) for i in self.items]
        focus = [k for k, i in enumerate(self.items) if i.kind == 'talisman' and not i.phantom]
        return Scene('bound', 'Bound', None, objects, [], focus or list(range(len(objects))))

    def factor(self, item, factors=None):
        """The explode factor of an item: the stored factor of its name in its rite, else its explode=."""
        if factors is None or item.rite is None:
            return item.explode
        return factors(item.rite).get(item.name, item.explode)

    def scene_items(self, rite, hidden=None):
        """The items of the scene of a rite, in scene order: [(item, moves), ...]. `moves` is true for an item that
        the rite moves: the items of the rite, or each item of a free rite."""
        hide = set(hidden(rite.key)) if hidden else set()
        if rite.free:
            return [(i, True) for i in self.items if i.name not in hide]
        k = [r.key for r in self.rites if not r.free].index(rite.key)
        out = []
        for item in self.items:
            n = self.order(item)
            if n <= k and item.name not in hide:
                out.append((item, n == k))
        return out

    def rite_scenes(self, explode, factors=None, hidden=None):
        scenes = []
        for rite in self.rites:
            e = explode(rite.key)
            objects, lines, focus = [], [], []
            for item, moves in self.scene_items(rite, hidden):
                if rite.free:
                    move = e * (factors(rite.key).get(item.name, 0.0) if factors else 0.0)
                    focused = move > 0
                else:
                    move = e * self.factor(item, factors) if moves else 0.0
                    focused = moves
                if focused:
                    focus.append(len(objects))
                line = item.direction if rite.direction is None else rite.direction
                objects.append(self._object(item, move, line))
                if move > 0 and item.seat is not None:
                    lines.append((item.seat, item.seat + line * move))
            scenes.append(Scene(rite.key, rite.title, rite.camera, objects, lines, focus))
        return scenes

    def unveiling(self, e, factors=None):
        objects, lines = [], []
        for item in self.items:
            move = (self.order(item) + 1) * e * self.factor(item, factors)
            objects.append(self._object(item, move))
            if move > 0 and item.seat is not None:
                lines.append((item.seat, item.seat + item.direction * move))
        return Scene('unveiling', 'The unveiling', None, objects, lines, list(range(len(objects))))

    def _object(self, item, move, line=None):
        line = item.direction if line is None else line
        solid = item.solid.move(*(line * move)) if move else item.solid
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
