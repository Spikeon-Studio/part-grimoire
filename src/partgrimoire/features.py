"""Cuts for common features in a wall or a skin: knockout caps and panel holes.

Each function builds the cut along +z at the origin, then turns it to `axis` at `at`. The axis points out of the
part, as for a reagent: `at` is the point on the outer face, and the cut goes into the part against the axis.
"""
from badcad import cylinder

FILM = 0.6      # mm of skin that holds a knockout cap
RING = 0.8      # mm: the width of the groove around a knockout cap


def knockout(at, axis, d, skin, film=FILM, ring=RING):
    """The cut of a knockout cap: a closed position for a control, a switch, or a jack.

    The cut is a ring groove of diameter `d` from the inner side of the skin. It stops `film` mm below the outer
    face. The cap stays in the skin until the user pushes it out. `skin` is the thickness of the skin at `at`."""
    depth = skin - film
    groove = cylinder(h=depth + 1.0, d=d + ring) - cylinder(h=depth + 3.0, d=d).move(z=-1.0)
    return groove.move(z=-skin - 1.0).orient(axis, origin=at)


def knockout_cap(at, axis, d, skin):
    """The cap that a knockout leaves, in its location. Use it as a phantom item in the ritual."""
    return cylinder(h=skin, d=d).move(z=-skin).orient(axis, origin=at)


def panel_hole(at, axis, d, wall, spot_d=None, spot=0.0):
    """The cut of a hole through a wall for a panel-mount item, for example a jack, a switch, or a connector.

    `wall` is the thickness of the wall. `spot_d` and `spot` cut a flat spot face of that diameter and depth on the
    outer face, so that the washer and the nut sit flat on a curved wall."""
    cut = cylinder(h=wall + 2.0, d=d).move(z=-wall - 1.0)
    if spot_d:
        cut = cut + cylinder(h=spot + 20.0, d=spot_d).move(z=-spot)
    return cut.orient(axis, origin=at)
