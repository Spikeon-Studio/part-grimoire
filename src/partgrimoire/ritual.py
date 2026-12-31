from dataclasses import dataclass, field

import numpy as np

from . import hardware
from .figures import Wiring

START = 'start'     # the name of the items that are there before the first rite


class RitualError(ValueError):
    pass


@dataclass
class Rite:
    key: str
    title: str = ''
    text: str = ''
    camera: tuple | None = None
    free: bool = False
    shows: tuple | None = None                      # the earlier rites in the picture; None = all of them
    carries: dict = field(default_factory=dict)     # earlier rite: the move of its items in the picture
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
    absent: tuple = ()          # the rites whose pictures do not show the item
    place: object = None        # the move in the unveiling: None = automatic, False = not in the picture
    line: object = True         # the dash-dot line: True, False, or 'rites' (not in the unveiling)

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
        self.wirings = {}

    def rite(self, key, title='', text='', camera=None, free=False, direction=None, shows=None, carries=None):
        """Add a rite: a step of the assembly.

        A free rite has no items of its own: it shows all the items at their assembled positions, and the `items` of
        the rubric move them. Use it for a step that moves parts that are already together, such as an assembly that
        slides onto the wall. `direction` makes each item of the rite move along that line, not along its own line.

        Without `shows`, the picture of the rite shows the items of all the earlier rites. `shows` is a list of rite
        keys: then the picture shows only the items of these rites, the items of this rite, and the items that are
        there from the start. Use it for sub-assemblies. `carries` moves the items of an earlier rite in the picture:
        {rite key: (x, y, z) in mm, or a function that gets a solid and returns the moved solid}. The key "start"
        moves the items that are there from the start. A free rite can not have `shows` or `carries`."""
        if any(r.key == key for r in self.rites):
            raise RitualError(f'rite {key!r} is defined two times')
        if free and (shows is not None or carries):
            raise RitualError(f'rite {key!r}: a free rite shows all the items, so it can not have shows or carries')
        self.rites.append(Rite(str(key), title, text, tuple(camera) if camera else None, bool(free),
                               None if shows is None else tuple(shows), dict(carries or {}),
                               None if direction is None else _unit(direction)))
        return self

    def talisman(self, name, solid, rite=None, direction=(0, 0, 1), explode=1.0, tincture=None, phantom=False,
                 absent=(), place=None):
        """Add a talisman. `absent` and `place` control the pictures, see `reagent()`."""
        self.items.append(Item(name, 'talisman', solid, tincture, rite, _unit(direction), explode, phantom=phantom,
                               absent=_keys(absent), place=_place(place)))
        return self

    def reagent(self, name, at, axis=(0, 0, 1), rite=None, explode=1.0, direction=None, spin=0.0,
                solid=None, tincture=None, phantom=False, absent=(), place=None, line=True):
        """Add a reagent.

        `absent` is a list of rites: their pictures do not show the item. Use it for a cable that has a different
        shape in a later rite.
        `place` is the move of the item in the unveiling, in mm: (x, y, z), or two moves ((x, y, z), (x, y, z)) with
        the line along the second move. False: the unveiling does not show the item. None: the automatic move.
        `line` is False for an item with no dash-dot line, or "rites" for an item with no line in the unveiling."""
        if line not in (True, False, 'rites'):
            raise RitualError(f'{name}: line must be True, False, or "rites", not {line!r}')
        axis = _unit(axis)
        self.items.append(Item(name, 'reagent', solid, tincture, rite, axis if direction is None else _unit(direction),
                               explode, np.asarray(at, float), axis, spin, phantom, absent=_keys(absent),
                               place=_place(place), line=line))
        return self

    def wiring(self, rite, wires, pins, show=None, camera=None, marks=()):
        """Add the wire table and the pin picture to a rite.

        `wires` is a list of figures.Wire. `pins` maps the number of each pin of the connector to its point (x, y, z)
        in the bound form, also for the pins with no wire. `show` is a list of item names: the picture shows only
        these items. `camera` must show the pins in one or two rows. `marks` is a list of figures.Callout."""
        if rite in self.wirings:
            raise RitualError(f'the rite {rite!r} has two wirings')
        self.wirings[rite] = Wiring(list(wires), dict(pins), None if show is None else tuple(show),
                                    tuple(camera) if camera else None, list(marks))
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
            self._check_keys(item.name, 'absent', item.absent, known)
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
        for rite in self.rites:
            self._check_keys(f'rite {rite.key}', 'shows', rite.shows or (), known | {START})
            self._check_keys(f'rite {rite.key}', 'carries', rite.carries, known | {START})
        names = {i.name for i in self.items}
        for key, wiring in self.wirings.items():
            self._check_keys('wiring()', 'rite', (key,), known)
            wiring.check(key, names)
        return self

    @staticmethod
    def _check_keys(who, what, keys, known):
        for key in keys:
            if key not in known:
                raise RitualError(f'{who}: {what} has the rite {key!r}, but the ritual has no such rite')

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
        seen = [i for i in self.items if i.name not in hide and rite.key not in i.absent]
        if rite.free:
            return [(i, True) for i in seen]
        k = [r.key for r in self.rites if not r.free].index(rite.key)
        out = []
        for item in seen:
            n = self.order(item)
            early = n < k if rite.shows is None else item.rite is None or item.rite in rite.shows
            if n == k or early:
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
                carry = None if moves else rite.carries.get(item.rite or START)
                line = item.direction if rite.direction is None else rite.direction
                objects.append(self._object(item, move, line) if carry is None else self._carried(item, carry))
                if move > 0 and item.seat is not None and item.line:
                    lines.append((item.seat, item.seat + line * move))
            scenes.append(Scene(rite.key, rite.title, rite.camera, objects, lines, focus))
        return scenes

    def wiring_scene(self, key, hidden=None):
        """The scene of the pin picture of a rite: the items of `show`, or the items that the rite does not move."""
        rite = next(r for r in self.rites if r.key == key)
        show = self.wirings[key].show
        objects = []
        for item, moves in self.scene_items(rite, hidden):
            if item.name not in show if show is not None else moves:
                continue
            carry = None if moves else rite.carries.get(item.rite or START)
            objects.append(self._object(item, 0.0) if carry is None else self._carried(item, carry))
        if not objects:
            raise RitualError(f'the picture of the wiring of the rite {key!r} shows no items')
        return Scene(key, rite.title, None, objects, [], list(range(len(objects))))

    def unveiling(self, e, factors=None):
        objects, lines = [], []
        for item in self.items:
            if item.place is False:
                continue
            if item.place is not None:
                base, out = item.place
                objects.append(self._carried(item, base + out))
                if item.seat is not None and item.line is True and np.any(out):
                    lines.append((item.seat + base, item.seat + base + out))
                continue
            move = (self.order(item) + 1) * e * self.factor(item, factors)
            objects.append(self._object(item, move))
            if move > 0 and item.seat is not None and item.line is True:
                lines.append((item.seat, item.seat + item.direction * move))
        return Scene('unveiling', 'The unveiling', None, objects, lines, list(range(len(objects))))

    def _object(self, item, move, line=None):
        line = item.direction if line is None else line
        solid = item.solid.move(*(line * move)) if move else item.solid
        return SceneObject(item.name, solid, item.tincture)

    @staticmethod
    def _carried(item, carry):
        """The item after a move that is not along its own line: a vector in mm, or a function of the solid."""
        if callable(carry):
            solid = carry(item.solid)
        else:
            solid = item.solid.move(*(float(v) for v in carry)) if np.any(carry) else item.solid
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


def _keys(value):
    return (value,) if isinstance(value, str) else tuple(value)


def _place(value):
    """The two moves of an item in the unveiling, or None (automatic), or False (not in the picture)."""
    if value is None or value is False:
        return value
    moves = np.asarray(value, float)
    if moves.shape == (3,):
        return moves, np.zeros(3)
    if moves.shape == (2, 3):
        return moves[0], moves[1]
    raise RitualError(f'place must be (x, y, z), or two of them, or False, not {value!r}')
