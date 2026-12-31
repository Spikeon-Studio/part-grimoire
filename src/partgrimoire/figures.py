"""The data of the pictures that a guide adds: figures with labels and dimensions, and the wires of a rite.

The incantation makes these objects. A point is (x, y, z) in mm in the bound form. The position of a label is a
fraction of the picture: (0, 0) is the top left corner, and (1, 1) is the bottom right corner. A label can be outside
the picture, for example at (1.1, 0.5). Then the picture gets more space."""
from dataclasses import dataclass, field


class FigureError(ValueError):
    pass


@dataclass
class Callout:
    """A label with a line to a point. A new line in the text starts a new line of the label."""
    point: tuple
    text: str
    at: tuple
    anchor: str = 'start'       # the side of the text at `at`: start (left) or end (right)

    def __post_init__(self):
        if self.anchor not in ('start', 'end'):
            raise FigureError(f'the callout {self.text!r}: anchor must be "start" or "end", not {self.anchor!r}')


@dataclass
class Dimension:
    """A dimension line from one point to a second point. `offset` moves the line away from the two points, as
    fractions of the picture."""
    start: tuple
    end: tuple
    text: str
    offset: tuple = (0.0, 0.0)


@dataclass
class Figure:
    """A picture of the guide. `objects` is a list of (name, solid, colour)."""
    objects: list
    camera: tuple = (-50.0, 30.0)
    size: int = 1500            # the long side of the picture, in pixels
    zoom: float = 1.0
    center: tuple | None = None
    margin: float = 0.04
    marks: list = field(default_factory=list)       # Callout and Dimension objects
    text_size: int = 36         # the height of the text, in pixels of the picture
    caption: str = ''


@dataclass
class Wire:
    """One wire of a rite. `color` is the name of the colour for the reader, and `tincture` is the "#rrggbb" value."""
    name: str
    pin: int | str              # the number of the pin, or its name on the board
    signal: str = ''
    color: str = ''
    tincture: str = '#8f9296'
    label: str = ''             # a short name for the picture; the default is the name


def pin_text(pin):
    """The pin in the wire table: `Pin 17` for a number, and the name itself for a name."""
    return f'Pin {pin}' if isinstance(pin, int) else pin


@dataclass
class Wiring:
    wires: list
    pins: dict
    show: tuple | None = None
    camera: tuple | None = None
    marks: list = field(default_factory=list)

    def check(self, rite, names):
        """Stop if two wires use one pin, or if a wire or the picture uses something that is not there."""
        if not self.wires:
            raise FigureError(f'the wiring of the rite {rite!r} has no wires')
        used = {}
        for wire in self.wires:
            if wire.pin not in self.pins:
                raise FigureError(f'the wire {wire.name!r} uses pin {wire.pin}, but the connector has no such pin')
            if wire.pin in used:
                raise FigureError(f'the wires {used[wire.pin]!r} and {wire.name!r} use the same pin {wire.pin}')
            used[wire.pin] = wire.name
        for name in self.show or ():
            if name not in names:
                raise FigureError(f'the wiring of the rite {rite!r} shows {name!r}, but the ritual has no such item')

    @property
    def column(self):
        """The title of the pin column in the wire table."""
        return 'Header' if all(isinstance(w.pin, int) for w in self.wires) else 'Pin'

    def rows(self):
        """The wire table: (wire, colour, pin, signal, tincture) for each wire."""
        return [(w.name, w.color[:1].upper() + w.color[1:], w.pin, w.signal, w.tincture) for w in self.wires]
