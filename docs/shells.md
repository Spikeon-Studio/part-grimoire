<h1><img src="assets/headers/shells.png" alt="Shells and outlines" width="100%"></h1>

A large printed part is usually hollow: a skin at the front, walls along the outline, and a pocket that opens at the back. A back cover closes the pocket. The modules on this page make these parts from a 2D outline. The [Mantis example](../examples/mantis/README.md) uses all of them.

| Module | Contents |
| --- | --- |
| `partgrimoire.outline` | Read an outline from a DXF file. Find a point and a normal on the edge of an outline. |
| `partgrimoire.shell` | A hollow piece from an outline, with a back cover that screws on or clips in. |
| `partgrimoire.features` | Knockout caps and panel holes. |
| `partgrimoire.extrusions` | Aluminum rails (for example 2020) and the nuts for their slots. See [Fasteners](fasteners.md#rails-and-t-nuts). |

## Outlines from a DXF file

```python
from partgrimoire.outline import dxf_plan, read_dxf, plan, resample

body = dxf_plan("outline.dxf", layer="body")                      # a badcad Shape
loops = [resample(p, 2.0) for p in read_dxf("outline.dxf")]       # the loops, with a point each 2 mm
body = plan(loops)
```

| Function | Returns |
| --- | --- |
| `read_dxf(path, layer=None)` | The closed loops of the file, as arrays of (x, y) points. `layer` keeps one layer. |
| `dxf_layers(path)` | The names of the layers in the file. |
| `plan(loops)` | A badcad Shape. A loop inside another loop is a hole. |
| `dxf_plan(path, layer=None)` | `plan(read_dxf(path, layer))`. |
| `resample(loop, step)` | The loop with its points `step` mm apart. The corners stay. |

`read_dxf()` reads LWPOLYLINE, POLYLINE, LINE, ARC, CIRCLE, ELLIPSE, and SPLINE entities. It connects open chains end to end into loops. It also reads a minimal DXF file that has only an ENTITIES section.

An outline from a CAD tool can have thousands of points. Each point makes the solids slower to build. Use `resample()` to make the number of points smaller. A step of 1 to 2 mm keeps the shape of a large outline.

## Points on the edge

```python
from partgrimoire.outline import edge_point, edge_frame, edge_block

q, n = edge_point(body, (168, -100))              # the nearest edge point, and the outward normal
q, n = edge_point(body, (300, 15), along="x")     # the edge point at y = 15 that is nearest to x = 300
seat, axis = edge_frame(q, n, z=25)               # a 3D seat and axis for a reagent or a fastener
block = edge_block(q, n, width=16, depth=25)      # a rectangle that keeps material behind the edge
```

`edge_point()` gives a numpy point and a unit normal that points out of the shape. Give the normal to `Ritual.reagent()` as the axis of an item in the edge. Examples are a strap button and a jack. For a screw that goes into the edge, give the opposite direction to `fasteners.install()`.

## Shells

```python
from partgrimoire.shell import Cover, Shell, boss_points

shell = Shell(body, height=50, wall=7, skin=3, keep=[block], trim=flange_zone, round=4,
              cover=Cover(t=3, recess=3, reach=2))
shell.bosses = boss_points(shell.pocket(), spacing=90, inset=4)
piece = shell.solid()
cover = shell.cover_plate()
```

The back face is at z = 0 and the front face is at z = `height`. The pieces print with the front face down.

| Argument | Meaning |
| --- | --- |
| `plan` | The outline of the piece, a badcad Shape. |
| `height` | The thickness of the piece. |
| `wall` | The thickness of the walls along the outline. |
| `skin` | The thickness of the front face. |
| `keep` | Shapes that stay solid in the pocket, for example the material behind a screw in the edge. |
| `trim` | A Shape where the pocket does not go, for example a flange along one edge. |
| `round` | The radius of the inner corners of the pocket. |
| `cover` | A `Cover`: the back cover. |
| `bosses` | (x, y) points. A boss goes from the cover to the front skin at each point. |
| `boss_d` | The diameter of the bosses. |

| Method | Returns |
| --- | --- |
| `pocket()` | The 2D shape of the pocket. |
| `solid()` | The piece. |
| `cover_outline()` | The 2D shape of the cover. |
| `cover_plate()` | The cover in its location. |

`boss_points(pocket, spacing, inset)` gives points along the edge of the pocket, about `spacing` mm apart. Use an inset that is smaller than the radius of the boss, so that the boss connects to the wall. Remove the points that are near other items before you give them to the shell.

A cover with screws uses bosses and fasteners. Install the screws with their seat on the outer face of the cover:

```python
screws = [install("M3", at=(x, y, 0), direction=(0, 0, 1), length=8, end=HeatSetInsert(grip=3), head="button")
          for x, y in shell.bosses]
```

## Clip covers

A clip cover has no screws. It has two hinge lugs at one edge and a latch at the opposite edge.

```python
from partgrimoire.shell import Clip, Cover

cover = Cover(t=3, recess=3, reach=2, clip=Clip(lugs=((-65, 60), (-65, 100)), latch=(-110, 120)))
```

| `Clip` argument | Meaning |
| --- | --- |
| `lugs` | (x, y) points near the edge of the cover. A hinge lug goes out from the edge at each point, into a slot in the wall of the recess. |
| `latch` | An (x, y) point near the opposite edge. A tooth goes out from the edge and clicks into a notch. A slot behind the tooth makes the strip flexible. |
| `release` | (length, depth) of a notch next to the latch, for a small flat screwdriver. The default is (6, 1.5). |
| `slot` | (length, width) of the slot behind the tooth. The default is (50, 1.5). |

`Shell.solid()` cuts the lug slots, the notch, and the release notch. `Shell.cover_plate()` adds the lugs and the tooth.

To attach the cover, put the lugs into their slots and turn the cover down. Push the latch edge until the tooth clicks. To remove the cover, push the latch strip in with the screwdriver, then lift the latch edge.

## Knockouts and panel holes

```python
from partgrimoire.features import knockout, knockout_cap, panel_hole

piece -= knockout((86.5, -0.7, 50), (0, 0, 1), d=7.5, skin=3)
cap = knockout_cap((86.5, -0.7, 50), (0, 0, 1), d=7.5, skin=3)        # a phantom item for the ritual
piece -= panel_hole(seat, axis, d=9.7, wall=7, spot_d=15, spot=0.5)
```

| Function | Cut |
| --- | --- |
| `knockout(at, axis, d, skin, film=0.6, ring=0.8)` | A ring groove from the inner side of the skin. It stops `film` mm below the outer face. The cap stays in the skin until the user pushes it out. |
| `knockout_cap(at, axis, d, skin)` | Not a cut: the cap, as a solid. |
| `panel_hole(at, axis, d, wall, spot_d=None, spot=0)` | A hole through a wall for a jack, a switch, or a connector. `spot_d` and `spot` cut a flat spot face on the outer face. |

`at` is the point on the outer face, and `axis` points out of the part.

## Speed

A large shell with many cuts is slow on the occt engine. Do these steps to make it faster:

1. Use `resample()` on the outline.
2. Make a union of the cuts of one piece. Subtract the union one time.
3. Do not subtract a cut from a piece that it does not touch. Compare the bounding boxes first.

The Mantis example builds seven exact pieces in about 20 seconds.
