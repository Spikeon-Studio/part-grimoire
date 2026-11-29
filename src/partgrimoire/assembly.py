from dataclasses import dataclass, field

import numpy as np

from . import hardware as hw


class AssemblyError(ValueError):
    pass


@dataclass
class Step:
    key: str
    title: str = ''
    text: str = ''
    camera: tuple | None = None


@dataclass
class Item:
    name: str
    kind: str
    solid: object = None
    color: str | None = None
    step: str | None = None
    direction: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 1.0]))
    explode: float = 1.0
    seat: np.ndarray | None = None
    axis: np.ndarray | None = None
    spin: float = 0.0
    context: bool = False

    @property
    def in_bom(self):
        return not self.context


@dataclass
class SceneObject:
    label: str
    solid: object
    color: str


@dataclass
class Scene:
    key: str
    title: str
    camera: tuple
    objects: list
    lines: list


class Assembly:
    def __init__(self):
        self.steps = []
        self.items = []

    def step(self, key, title='', text='', camera=None):
        if any(s.key == key for s in self.steps):
            raise AssemblyError(f'step {key!r} is defined two times')
        self.steps.append(Step(str(key), title, text, tuple(camera) if camera else None))
        return self

    def piece(self, name, solid, step=None, direction=(0, 0, 1), explode=1.0, color=None, context=False):
        self.items.append(Item(name, 'piece', solid, color, step, _unit(direction), explode, context=context))
        return self

    def hardware(self, name, at, axis=(0, 0, 1), step=None, explode=1.0, direction=None, spin=0.0,
                 solid=None, color=None, context=False):
        axis = _unit(axis)
        self.items.append(Item(name, 'hardware', solid, color, step, axis if direction is None else _unit(direction),
                               explode, np.asarray(at, float), axis, spin, context))
        return self

    def resolve(self, specs):
        known = {s.key for s in self.steps}
        models = {}
        for item in self.items:
            if item.step is not None and item.step not in known:
                raise AssemblyError(f'{item.name}: step {item.step!r} is not defined; call step({item.step!r}) first')
            if item.kind != 'hardware':
                continue
            if item.solid is None:
                if item.name not in models:
                    if item.name not in specs:
                        raise AssemblyError(f'hardware "{item.name}" has no [hardware."{item.name}"] table in the config '
                                            'and no solid= in the source')
                    models[item.name] = hw.model(item.name, specs[item.name])
                local, color = models[item.name]
                item.color = item.color or color
            else:
                local = item.solid
                item.color = item.color or hw.STEEL
            if item.spin:
                local = local.rotate(z=item.spin)
            item.solid = local.orient(item.axis, origin=item.seat)
        return self

    def order(self, item):
        if item.step is None:
            return -1
        return [s.key for s in self.steps].index(item.step)

    def assembled(self, default_camera):
        return Scene('assembled', 'Assembled', default_camera, [self._object(i, 0.0) for i in self.items], [])

    def exploded(self, e, default_camera):
        scenes = []
        for k, step in enumerate(self.steps):
            objects, lines = [], []
            for item in self.items:
                n = self.order(item)
                if n > k:
                    continue
                move = e * item.explode if n == k else 0.0
                objects.append(self._object(item, move))
                if move > 0 and item.seat is not None:
                    lines.append((item.seat, item.seat + item.direction * move))
            scenes.append(Scene(step.key, step.title, step.camera or default_camera, objects, lines))
        return scenes

    def overview(self, e, default_camera):
        objects, lines = [], []
        for item in self.items:
            move = (self.order(item) + 1) * e * item.explode
            objects.append(self._object(item, move))
            if move > 0 and item.seat is not None:
                lines.append((item.seat, item.seat + item.direction * move))
        return Scene('overview', 'Exploded overview', default_camera, objects, lines)

    def _object(self, item, move):
        solid = item.solid.move(*(item.direction * move)) if move else item.solid
        return SceneObject(item.name, solid, item.color)


def default(pieces):
    a = Assembly()
    for name, solid in pieces.items():
        a.piece(name, solid)
    return a


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    if n < 1e-12:
        raise AssemblyError('a direction or axis can not be (0, 0, 0)')
    return v / n
