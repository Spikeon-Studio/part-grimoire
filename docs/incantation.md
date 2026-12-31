<h1><img src="assets/headers/incantation.png" alt="The incantation" width="100%"></h1>

The incantation is the Python file that makes the solids of a part. The `incantation` key of `[chapter]` names it. It is a [badcad](https://github.com/spikeon/badcad) script.

## The functions

| Function | Required | Returns |
| --- | --- | --- |
| `talismans(**aspect)` | Yes | A dict of name to Solid, or one Solid. Each Solid is a talisman (a printed piece). |
| `ritual(talismans, **aspect)` | No | A `Ritual`: each item in its bound (assembled) location, and the rites (assembly steps). |
| `figures(talismans, **aspect)` | No | A dict of name to `Figure`: more pictures for [the guide](guide.md#figures). |

![The two talismans that talismans() of the example below gives.](assets/figures/talismans.png)

*The two talismans that talismans() of the example below gives.*


Each function gets the values of one aspect as keyword arguments. If the rubric has `[aspects] cable = [4, 6, 8]`, the cast calls `talismans(cable=4)`, then `talismans(cable=6)`, and so on. With no aspects, the cast calls `talismans()`.

![The cable-clip example has three aspects. The cast writes one page for each.](assets/figures/aspects.png)

*The cable-clip example has three aspects. The cast writes one page for each.*


If `talismans()` gives one Solid, the talisman gets the name of the chapter.

If the incantation has no `ritual()`, the ritual is all the talismans in their locations, with no rites. Then the page has no exploded views.

## An example

```python
from badcad import cube, cylinder

from partgrimoire import Ritual
from profiles import WALL          # a different Python file in the chapter folder


def base():
    return cube(40, 40, 12, center=True).move(z=6)


def cap():
    return cube(40, 40, 3, center=True).move(z=13.5)


def talismans():
    return {"base": base(), "cap": cap()}


def ritual(talismans):
    r = Ritual()
    r.rite("screws", camera=(-40, 35))
    r.talisman("base", talismans["base"])
    r.talisman("cap", talismans["cap"], rite="screws", explode=0.6)
    for x in (-15, 15):
        for y in (-15, 15):
            r.reagent("M3x10 screw", at=(x, y, 15), axis=(0, 0, 1), rite="screws", explode=1.8)
    return r
```

![The ritual of the example: the bound form, and the exploded view of the rite "screws".](assets/figures/demo-ritual.png)

*The ritual of the example: the bound form, and the exploded view of the rite "screws".*

## The Ritual methods

### `rite(key, title="", text="", camera=None, free=False, direction=None, shows=None, carries=None)`

Add a rite (an assembly step). The rites show in the sequence that you add them.

| Argument | Meaning |
| --- | --- |
| `key` | The name of the rite. The items use it, and the rubric can have a `[rites.<key>]` table for it. |
| `title`, `text` | The heading and the instructions in the page text. `[rites.<key>]` in the rubric overrides them. |
| `camera` | `(azimuth, elevation)` for the exploded view. A stored camera overrides it. See [Scrying and cameras](scrying.md). |
| `free` | `True` makes a rite with no items of its own. The picture shows all the items at their assembled positions, and `items` in the rubric moves them. A free rite can not have `shows` or `carries`. |
| `direction` | Each item of the rite moves along this line in the picture, and not along its own line. |
| `shows` | The earlier rites that the picture shows. The default is all of them. See [Control the pictures](#control-the-pictures). |
| `carries` | A move of the items of an earlier rite in the picture. See [Control the pictures](#control-the-pictures). |

### `talisman(name, solid, rite=None, direction=(0, 0, 1), explode=1.0, tincture=None, phantom=False, absent=(), place=None)`

Add a talisman in its bound location.

| Argument | Meaning |
| --- | --- |
| `name` | The name of the talisman. Use the name that `talismans()` gives it, so that the prices and the tinctures apply. |
| `solid` | The Solid, in its bound location. |
| `rite` | The rite in which the talisman goes on. `None` means that it is there from the start. |
| `direction` | The direction in which the talisman moves out in the exploded view of its rite. |
| `explode` | The distance of the move, as a multiple of the explode distance. |
| `tincture` | The colour. The default comes from `[tinctures]`. |
| `phantom` | `True` shows the item in the pictures, but it is not in the reagent list. |
| `absent`, `place` | See [Control the pictures](#control-the-pictures). |

![The explode argument multiplies the move of one item. The screw stays the same.](assets/figures/explode-multiple.png)

*The explode argument multiplies the move of one item. The screw stays the same.*

![The direction argument sets the line along which the item moves out.](assets/figures/direction.png)

*The direction argument sets the line along which the item moves out.*

### `reagent(name, at, axis=(0, 0, 1), rite=None, explode=1.0, direction=None, spin=0, solid=None, tincture=None, phantom=False, absent=(), place=None, line=True)`

Add a reagent (a hardware item).

| Argument | Meaning |
| --- | --- |
| `name` | The name of the reagent. The rubric gives its shape in `[reagents."<name>"]` (`kind` and dimensions), unless you give `solid`. |
| `at` | The seat: the point where the reagent sits on the part, in mm. |
| `axis` | The direction of the +z axis of the reagent. It points out of the part. |
| `rite` | The rite in which the reagent goes on. |
| `explode` | The distance of the move, as a multiple of the explode distance. |
| `direction` | The direction of the move. The default is `axis`. |
| `spin` | A turn about the axis, in degrees. |
| `solid` | A Solid for the reagent, built with its seat at the origin and its axis along +z. |
| `tincture` | The colour. The default comes from the rubric, then from the kind. |
| `phantom` | `True` shows the item in the pictures, but it is not in the reagent list. |
| `absent`, `place`, `line` | See [Control the pictures](#control-the-pictures). |

A dash-dot line connects each reagent that moves to its seat.

### `fastener(fastener, rite=None, explode=1.0, end_rite=None, end_explode=None)`

Add the reagents of a fastener from `partgrimoire.fasteners.install()` or `install_magnet()`: the screw, the washer, and the nut or the insert, or a magnet. The screw and the washer go on in `rite`. The nut or the insert goes on in `end_rite`. An entrapped item goes in during the print, before the rites. See [Fasteners](fasteners.md).

### `wiring(rite, wires, pins, show=None, camera=None, marks=())`

Add a wire table and a picture of the connector to a rite. See [Wires](guide.md#wires).

## Control the pictures

Without these arguments, the picture of a rite shows all the items of the earlier rites in their bound locations. That is correct for most parts. Use the arguments for a part with sub-assemblies or cables:

| Argument | Where | Use it for |
| --- | --- | --- |
| `shows=["board"]` | `rite()` | A sub-assembly. The picture shows only the items of these rites, the items of this rite, and the items that are there from the start. An empty list shows no earlier rites. |
| `carries={"board": (0, 0, 40)}` | `rite()` | A sub-assembly that moves as one piece. The picture moves all the items of the rite `board` by this distance in mm. The key `"start"` moves the items that are there from the start. The value can also be a function that gets a solid and returns the moved solid, for example to turn it. |
| `absent=["close"]` | `talisman()`, `reagent()` | An item that the picture of a rite must not show. An example is a cable that has a different shape after the rite. |
| `place=(0, 0, 90)` | `talisman()`, `reagent()` | The move of the item in the unveiling, in mm. The default is automatic. `False` removes the item from the unveiling. |
| `place=((0, 0, 60), (0, 0, 20))` | `reagent()` | Two moves. The dash-dot line shows only the second move: from the hole to the screw. |
| `line=False` | `reagent()` | No dash-dot line. `"rites"` removes the line only from the unveiling. |

```python
r.rite("board", shows=[])                              # a sub-assembly: no items of the earlier rites
r.rite("close", carries={"board": (0, 0, 40)})         # the board goes into the box as one piece
r.reagent("Cable", at=(0, 0, 8), solid=flat_cable(), rite="board", absent=["close"], place=False)
```

These arguments change only the pictures. The bound form, the STEP file, and the bill of materials stay the same.

## Engines: exact solids and meshes

`[chapter] engine` selects the badcad engine before the cast reads the incantation.

- `occt` (the default) makes exact solids. The STEP files are exact STEP files with exact surfaces.
- `manifold` makes meshes only. It is faster, but the cast writes no STEP files.

On the `occt` engine, some badcad operations give a mesh, for example `hull()`, `warp()`, and `smooth()`. A talisman that is a mesh stops the cast, because a STEP file from triangles is not an exact STEP file. Use `--allow-mesh` to skip the STEP file of that talisman and show a warning.

## More Python files

The cast adds the chapter folder to the Python path. Thus the incantation can import other Python files from the chapter. All `.py` files in the chapter are part of the seal: a change in one of them casts the spell again.

## Text in an incantation

badcad `text()` uses pycairo. The installer installs it if the cairo headers are on the computer. `part-grimoire augur` shows if the installer installed pycairo.
