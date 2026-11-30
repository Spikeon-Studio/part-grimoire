import math

from badcad import cylinder, polygon

STEEL = '#b8bcc2'
BRASS = '#c9a54a'
MAGNET = '#6f747c'
BLACK = '#3a3d42'

KINDS = {}


class ReagentError(ValueError):
    pass


def kind(name, color):
    def register(fn):
        KINDS[name] = (fn, color)
        return fn
    return register


def hexagon(across_flats, height):
    r = across_flats / math.sqrt(3)
    pts = [(r * math.cos(math.radians(30 + 60 * k)), r * math.sin(math.radians(30 + 60 * k))) for k in range(6)]
    return polygon(pts).extrude(height)


@kind('screw', STEEL)
def screw(d, length, head_d=None, head_h=None):
    head_d = head_d or 1.8 * d
    head_h = head_h or d
    head = cylinder(h=head_h, d=head_d) - hexagon(0.5 * head_d, 0.6 * head_h).move(z=0.4 * head_h + 0.01)
    return head + cylinder(h=length, d=d).move(z=-length)


@kind('bolt', STEEL)
def bolt(d, length, s=None, head_h=None):
    s = s or 1.6 * d
    head_h = head_h or 0.7 * d
    return hexagon(s, head_h) + cylinder(h=length, d=d).move(z=-length)


@kind('nut', STEEL)
def nut(d, s=None, h=None):
    s = s or 1.6 * d + 0.5
    h = h or 0.8 * d
    return (hexagon(s, h) - cylinder(h=h + 1, d=d).move(z=-0.5)).move(z=-h)


@kind('insert', BRASS)
def insert(d, length, bore=None):
    bore = bore or 0.65 * d
    return (cylinder(h=length, d=d) - cylinder(h=length + 1, d=bore).move(z=-0.5)).move(z=-length)


@kind('washer', STEEL)
def washer(d, od=None, t=None):
    od = od or 2.1 * d
    t = t or 0.18 * d
    return (cylinder(h=t, d=od) - cylinder(h=t + 1, d=d).move(z=-0.5)).move(z=-t)


@kind('magnet', MAGNET)
def magnet(d, h):
    return cylinder(h=h, d=d).move(z=-h)


@kind('rod', STEEL)
def rod(d, length):
    return cylinder(h=length, d=d).move(z=-length)


@kind('pad', BLACK)
def pad(d, t):
    return cylinder(h=t, d=d)


@kind('strap_button', BLACK)
def strap_button(d=14.0, h=12.0, neck=8.0, screw=3.0):
    """A guitar strap button. The base sits on the seat and the head is at the top."""
    base = cylinder(h=0.3 * h, d=d)
    stem = cylinder(h=0.4 * h, d=neck).move(z=0.3 * h)
    head = cylinder(h=0.3 * h, d=d).move(z=0.7 * h)
    return base + stem + head - cylinder(h=h + 2, d=screw + 2.5).move(z=h - 2.5)


@kind('jack', STEEL)
def jack(d=9.5, length=30.0, thread=10.0, nut=14.0):
    """A panel-mount jack. The thread and the nut are above the seat (the outer face) and the body is below."""
    body = cylinder(h=length - thread, d=1.6 * d).move(z=-(length - thread))
    sleeve = cylinder(h=thread, d=d) - cylinder(h=thread + 1, d=0.7 * d).move(z=0.5)
    return body + sleeve + hexagon(nut, 2.5).move(z=0.5)


def model(name, spec):
    if 'kind' not in spec:
        raise ReagentError(f'reagent "{name}": the rubric needs kind = one of {", ".join(sorted(KINDS))}')
    if spec['kind'] not in KINDS:
        raise ReagentError(f'reagent "{name}": unknown kind {spec["kind"]!r}; use one of {", ".join(sorted(KINDS))}')
    fn, color = KINDS[spec['kind']]
    sizes = {k: v if isinstance(v, str) else float(v) for k, v in spec.items() if k not in ('kind', 'tincture')}
    try:
        solid = fn(**sizes)
    except (TypeError, ValueError) as e:
        raise ReagentError(f'reagent "{name}": {e}') from e
    return solid, spec.get('tincture', color)


from . import extrusions, fasteners  # noqa: E402,F401 - registers the rail and the metric kinds
