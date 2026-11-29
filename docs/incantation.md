<h1><img src="assets/headers/incantation.png" alt="The incantation" width="100%"></h1>

The incantation is the Python file that makes the solids of a part. The `incantation` key of `[chapter]` names it. It is a [badcad](https://github.com/spikeon/badcad) script.

## The two functions

| Function | Required | Returns |
| --- | --- | --- |
| `talismans(**aspect)` | Yes | A dict of name to Solid, or one Solid. Each Solid is a talisman (a printed piece). |
| `ritual(talismans, **aspect)` | No | A `Ritual`: each item in its bound (assembled) location, and the rites (assembly steps). |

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

### `rite(key, title="", text="", camera=None)`

Add a rite (an assembly step). The rites show in the sequence that you add them.

| Argument | Meaning |
| --- | --- |
| `key` | The name of the rite. The items use it, and the rubric can have a `[rites.<key>]` table for it. |
| `title`, `text` | The heading and the instructions in the page text. `[rites.<key>]` in the rubric overrides them. |
| `camera` | `(azimuth, elevation)` for the exploded view. A stored camera overrides it. See [Scrying and cameras](scrying.md). |

### `talisman(name, solid, rite=None, direction=(0, 0, 1), explode=1.0, tincture=None, phantom=False)`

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

![The explode argument multiplies the move of one item. The screw stays the same.](assets/figures/explode-multiple.png)

*The explode argument multiplies the move of one item. The screw stays the same.*

![The direction argument sets the line along which the item moves out.](assets/figures/direction.png)

*The direction argument sets the line along which the item moves out.*

### `reagent(name, at, axis=(0, 0, 1), rite=None, explode=1.0, direction=None, spin=0, solid=None, tincture=None, phantom=False)`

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

A dash-dot line connects each reagent that moves to its seat.

### `fastener(fastener, rite=None, explode=1.0, end_rite=None, end_explode=None)`

Add the reagents of a fastener from `partgrimoire.fasteners.install()` or `install_magnet()`: the screw, the washer, and the nut or the insert, or a magnet. The screw and the washer go on in `rite`. The nut or the insert goes on in `end_rite`. An entrapped item goes in during the print, before the rites. See [Fasteners](fasteners.md).

## Engines: exact solids and meshes

`[chapter] engine` selects the badcad engine before the cast reads the incantation.

- `occt` (the default) makes exact solids. The STEP files are exact STEP files with exact surfaces.
- `manifold` makes meshes only. It is faster, but the cast writes no STEP files.

On the `occt` engine, some badcad operations give a mesh, for example `hull()`, `warp()`, and `smooth()`. A talisman that is a mesh stops the cast, because a STEP file from triangles is not a exact STEP file. Use `--allow-mesh` to skip the STEP file of that talisman and show a warning.

## More Python files

The cast adds the chapter folder to the Python path. Thus the incantation can import other Python files from the chapter. All `.py` files in the chapter are part of the seal: a change in one of them casts the spell again.

## Text in an incantation

badcad `text()` uses pycairo. The installer installs it if the cairo headers are on the computer. `part-grimoire augur` shows if the installer installed pycairo.
