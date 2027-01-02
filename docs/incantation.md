<h1><img src="assets/headers/incantation.png" alt="The incantation" width="100%"></h1>

The incantation is the Blood code that makes the solids of a part. The key `incantation` of `[chapter]` in the rubric names its file. The code uses [badbloodcad](https://github.com/Spikeon-Studio/badbloodcad) for the solids. [Blood for a chapter](blood.md) gives the rules of the language.

## An example

The rubric `rubric.toml`:

```toml
[chapter]
name = "box"
title = "Box with a lid"
version = "1.0"
description = "A box with a lid. One screw holds the lid."
incantation = "box.blood"

[aspects]
size = [40.0, 60.0]

[reagents."M3x10 screw"]
kind = "screw"
d = 3
length = 10
price = 6.99
pack = 100
```

The incantation `box.blood`:

```rust
/// Two plates and a screw.
namespace box

priv const THICKNESS: f64 = 3.0

pub struct Aspect { pub size: f64 }

priv fn plate(size: f64, z: f64) -> badbloodcad.Solid needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    let hole = badbloodcad.cylinder(h: THICKNESS + 2.0, d: 3.4)?.translate(z: -1.0)?
    badbloodcad.cube(size, size, THICKNESS, center: true)?.translate(z: THICKNESS / 2.0)?.cut(hole)?.translate(z: z)?
}

pub fn talismans(aspect: Aspect) -> grimoire.Talismans needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    grimoire.Talismans.of([("base", plate(aspect.size, 0.0)?), ("lid", plate(aspect.size, THICKNESS)?)])
}

pub fn ritual(parts: grimoire.Talismans, aspect: Aspect) -> grimoire.Ritual fails { grimoire.Error } {
    let r = grimoire.Ritual.new()
    r.rite("close", title: "Attach the lid", camera: .Some((-40.0, 35.0)))?
    r.talisman("base", parts.solid("base")?)?
    r.talisman("lid", parts.solid("lid")?, rite: "close", explode: 0.6)?
    r.reagent("M3x10 screw", at: (0.0, 0.0, 2.0 * THICKNESS), rite: "close")?
    r
}
```

The demo example has the same structure, with four screws:

![The two talismans that `talismans()` of the demo example gives.](assets/figures/talismans.png)

*The two talismans that `talismans()` of the demo example gives.*

![The ritual of the demo example: the bound form, and the exploded view of the rite "screws".](assets/figures/demo-ritual.png)

*The ritual of the demo example: the bound form, and the exploded view of the rite "screws".*

## The functions

| Function | Necessary | Result |
| --- | --- | --- |
| `talismans([aspect])` | Yes | The printed parts, each with its name, in their assembled positions |
| `ritual(parts[, aspect])` | No | Each item in its assembled position, and the rites |
| `figures(parts[, aspect])` | No | Pictures with labels for [the guide](guide.md#figures), each with its name. The cast calls it only if the rubric has a `[guide]` table. |
| `prints(parts[, aspect])` | No | [The print files](prints.md) with two or more filaments, modifiers, or settings for one part. Without it, the rubric makes the print file. |

- If the rubric has `[aspects]`, write a `pub struct Aspect` with one field for each axis. The cast makes one page for each value. The rubric sets the type of the field: `[16.0, 22.0]` and `[16, 22.5]` give `f64`, `[16, 22]` gives `i64`, `["a", "b"]` gives `str`, and `[true, false]` gives `bool`. For a dimension, write a decimal point in the rubric and use `f64`.

![The cable-clip example has three aspects. The cast writes one page for each.](assets/figures/aspects.png)

*The cable-clip example has three aspects. The cast writes one page for each.*

- If the rubric has no `[aspects]`, the functions are `talismans()`, `ritual(parts)`, `figures(parts)`, and `prints(parts)`.
- Write `needs` and `fails` as the functions use them. A function that makes a solid has `needs { badbloodcad.Kernel }` and `fails { badbloodcad.Error }`. A function that uses `grimoire` has `fails { grimoire.Error }`. If it does the two, write `fails { grimoire.Error, badbloodcad.Error }`.
- If there is no `ritual`, the assembly is all the talismans, with no rites.

## The files of a chapter

- The namespace of the chapter is the namespace of the file that `incantation` names. For a hyphen in the name, write `_` (`sensor_box`).
- Each other `.blood` file has the same namespace, or a namespace in it (`box` or `box.parts`). There is no `import`: a function in the same namespace has its short name. A function in a different namespace has its full name, for example `box.parts.wall(…)`, and it must be `pub`.
- A chapter can use only `badbloodcad`, `grimoire`, and the functions of `std` that need no service.

## The ritual

`grimoire.Ritual.new()` starts a ritual. Each call below can fail, so write `?` after it. The options have labels, and you can omit them.

| Call | Options and their default values |
| --- | --- |
| `r.rite(key, …)?` | `title: ""`, `text: ""`, `camera: .None`, `free: false`, `direction: .None`, `shows: .None`, `carries: []` |
| `r.talisman(name, solid, …)?` | `rite: ""`, `direction: (0.0, 0.0, 1.0)`, `explode: 1.0`, `color: ""`, `phantom: false`, `absent: []`, `place: .Automatic` |
| `r.reagent(name, at: (x, y, z), …)?` | `axis: (0.0, 0.0, 1.0)`, `rite: ""`, `explode: 1.0`, `direction: .None`, `spin: 0.0`, `solid: .None`, `color: ""`, `phantom: false`, `absent: []`, `place: .Automatic`, `line: .Always` |
| `r.fastener(s, …)?`, `r.magnet(m, …)?` | See [Fasteners](fasteners.md). |
| `r.wiring(rite, wires, pins, …)?` | `show: .None`, `camera: .None`, `marks: []`. See [Wires](guide.md#wires). |

### `rite`

Add a rite (an assembly step). The rites show in the sequence that you add them. Add a rite before the items that name it.

| Argument | Meaning |
| --- | --- |
| `key` | The name of the rite. The items use it, and the rubric can have a `[rites.<key>]` table for it. |
| `title`, `text` | The heading and the instructions in the page text. `[rites.<key>]` in the rubric overrides them. |
| `camera` | `.Some((azimuth, elevation))` for the exploded view. A stored camera overrides it. See [Scrying and cameras](scrying.md). |
| `free` | `true` makes a rite with no items of its own. Its picture shows all the items, and `items` in the rubric moves them. It can not have `shows` or `carries`. |
| `direction` | `.Some((x, y, z))`: each item of the rite moves along this line in the picture, and not along its own line. |
| `shows`, `carries` | See [Control the pictures](#control-the-pictures). |

### `talisman`

Add a talisman in its assembled position.

| Argument | Meaning |
| --- | --- |
| `name` | The name of the talisman. Use the name that `talismans` gives it, so that the prices and the colors of the rubric apply. |
| `solid` | The solid in its assembled position, for example `parts.solid("base")?`. |
| `rite` | The rite in which the talisman goes on. Without it, the talisman is there from the start. |
| `direction` | The direction in which the talisman moves out in the exploded view. |
| `explode` | The distance of the move, as a multiple of the explode distance. |
| `color` | The color, such as `"#3d7ab8"`. The default comes from `[tinctures]`. |
| `phantom` | `true` shows the item in the pictures, but it is not in the reagent list. |
| `absent`, `place` | See [Control the pictures](#control-the-pictures). |

![`explode` multiplies the move of one item. The screw stays the same.](assets/figures/explode-multiple.png)

*`explode` multiplies the move of one item. The screw stays the same.*

![`direction` sets the line along which the item moves out.](assets/figures/direction.png)

*`direction` sets the line along which the item moves out.*

### `reagent`

Add a reagent (a hardware item).

| Argument | Meaning |
| --- | --- |
| `name` | The name of the reagent. The rubric gives its shape in `[reagents."<name>"]` (`kind` and dimensions), unless you give `solid`. |
| `at` | The seat: the point where the reagent sits on the part, in mm. |
| `axis` | The direction of the +z axis of the reagent. It points out of the part, to the head of a screw. |
| `rite`, `explode`, `phantom` | The same as for `talisman` |
| `direction` | `.Some((x, y, z))`: the direction of the move. The default is `axis`. |
| `spin` | A turn about the axis, in degrees |
| `solid` | `.Some(solid)`: a solid for the reagent, with its seat at the origin and its axis along +z |
| `color` | The color. The default comes from the rubric, then from the kind. |
| `absent`, `place`, `line` | See [Control the pictures](#control-the-pictures). |

A dash-dot line connects each reagent that moves to its seat.

## Control the pictures

The picture of a rite shows all the items of the earlier rites in their assembled positions. That is correct for most parts. For a part with sub-assemblies or cables, change this with these options. They change only the pictures, not the assembly files or the reagent list.

| Option | Where | Use |
| --- | --- | --- |
| `shows: .Some(["board"])` | `rite` | Show only the items of these rites, the items of this rite, and the items that are there from the start. `.Some([])` shows no earlier rites. |
| `carries: [("board", .By((0.0, 0.0, 40.0)))]` | `rite` | Move all the items of an earlier rite in the picture, in mm. The key `"start"` is for the items that are there from the start. |
| `carries: [("board", .Turn([matrix]))]` | `rite` | Turn them. A matrix has 12 numbers, in 3 rows of 4. The last number of each row is the move. More matrices operate one after the other. |
| `direction: .Some((0.0, 0.0, 1.0))` | `rite` | Move each item of the rite along this line. |
| `absent: ["close"]` | `talisman`, `reagent` | Do not show the item in the pictures of these rites. Use it for a cable that has a different shape later. |
| `place: .At((0.0, 0.0, 90.0))` | `talisman`, `reagent` | The move of the item in the unveiling, in mm. `.Hidden` removes the item from the unveiling. |
| `place: .Out((0.0, 0.0, 60.0), (0.0, 0.0, 20.0))` | `reagent` | Two moves. The dash-dot line shows only the second move: from the hole to the screw. |
| `line: .Never` | `reagent` | No dash-dot line. `.Rites` removes the line only from the unveiling. |

```rust
pub fn ritual(parts: grimoire.Talismans) -> grimoire.Ritual needs { badbloodcad.Kernel } fails { grimoire.Error, badbloodcad.Error } {
    let r = grimoire.Ritual.new()
    r.rite("board", shows: .Some([]))?
    r.rite("wires")?
    r.rite("close", carries: [("board", .By((0.0, 0.0, 40.0)))])?
    r.talisman("a", parts.solid("a")?, rite: "close")?
    r.reagent("Board", at: (0.0, 0.0, 2.0), solid: .Some(badbloodcad.cube(20.0, 10.0, 2.0, center: true)?), rite: "board")?
    r.reagent("Cable", at: (0.0, 0.0, 3.0), solid: .Some(badbloodcad.cylinder(h: 20.0, d: 2.0)?), rite: "wires", absent: ["close"], place: .Hidden)?
    let red = grimoire.Wire { name: "Supply", pin: .Name("3V3"), signal: "3.3 V", color_name: "red", color: "#cf2a27" }
    let pins: Vec<(grimoire.Pin, (f64, f64, f64))> = [(.Name("3V3"), (0.0, 0.0, 3.0)), (.Name("GND"), (2.54, 0.0, 3.0))]
    r.wiring("wires", [red], pins, show: .Some(["Board"]), marks: [grimoire.callout((5.0, 0.0, 3.0), "Board", (1.04, 0.6))])?
    r
}

pub fn figures(parts: grimoire.Talismans) -> Vec<(str, grimoire.Figure)> fails { grimoire.Error } {
    let size = grimoire.dimension((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), "1 mm", (0.0, 0.09))
    [("part", grimoire.Figure { objects: [("a", parts.solid("a")?, "#59636f")], camera: (0.0, 90.0), marks: [size] })]
}
```

[The guide](guide.md) gives all the options of the wires and the figures.

## The solids

All angles are in degrees. Each call can fail, so write `?` after it. The option names have labels.

| Call | Result |
| --- | --- |
| `badbloodcad.cube(x, y, z, center: false)` | A block. It starts at the origin, or its center is at the origin. |
| `badbloodcad.cylinder(h:, d:, center: false, segments: 0)` | A cylinder on the plane z = 0. You can give `r` in place of `d`. |
| `badbloodcad.conic(h:, d1:, d2:, center: false, segments: 0)` | A cone. `d1` is at the bottom. You can give `r1` and `r2`. |
| `badbloodcad.sphere(d:, segments: 0)` | A ball |
| `badbloodcad.circle(d:)`, `badbloodcad.square(x, y, center: false)`, `badbloodcad.polygon([(x, y), …])`, `badbloodcad.polygons([loop, …])` | A flat shape |
| `shape.extrude(h)`, `shape.revolve(z: 360.0)` | A solid from a flat shape |
| `shape.offset(delta, join: .Miter)` | A larger or a smaller shape. `join` can be `.Miter` or `.Round`. |
| `a.add(b)`, `a.cut(b)`, `a.common(b)` | The union, the difference, and the intersection of two solids or shapes |
| `badbloodcad.union([a, b, …])`, `badbloodcad.union_shapes([a, b, …])` | The union of a list |
| `badbloodcad.empty()`, `badbloodcad.empty_shape()` | Nothing, for the start of a loop |
| `a.translate(x: 0.0, y: 0.0, z: 0.0)`, `a.rotate(x: 0.0, y: 0.0, z: 0.0)` | A moved or a turned solid. A shape has `translate(x:, y:)` and `rotate(degrees)`. |
| `a.orient((x, y, z), origin: (x, y, z))` | A solid that points along +z goes to `origin` and points along the direction. |
| `a.volume()`, `a.bounds()`, `a.is_empty()`, `shape.area()` | Numbers. `bounds` has the fields `x0`, `y0`, `z0`, `x1`, `y1`, `z1`. |

These are the other functions that parts use frequently. The README of [badbloodcad](https://github.com/Spikeon-Studio/badbloodcad) lists all of them.

| Call | Result |
| --- | --- |
| `a.edges(kind: .Any, between: ("x", "y"))` | The edges of an exact solid. `kind` can be `.Convex` or `.Concave`. |
| `a.fillet(radius, edges)`, `a.chamfer(distance, edges)` | Round edges, or flat cuts at the edges |
| `a.tag("x")` | A name for all the faces of the solid. After `add` or `cut`, `between` finds the edges where two names meet. |
| `edge.length()`, `edge.points()` | The length, and points on the edge. Use them to select edges. |
| `badbloodcad.loft(shapes, heights)` | A solid through flat shapes, each at its height |
| `badbloodcad.sweep(shape, path, twist: 0.0, closed: false)` | A flat shape that moves along points |
| `badbloodcad.hull([a, b])`, `badbloodcad.hull2d([a, b])` | The smallest solid or shape without a concave place. `hull` gives a mesh. |
| `badbloodcad.text("A", font, size: 10.0)` | A text as a flat shape. See [Files](#files-shells-and-rails) for the font. |
| `shape.round_top(r, height: h)` | A solid with round top edges |
| `shape.extrude(h, twist: 0.0, scale_top: (1.0, 1.0))` | A solid with a turn or a different top |
| `a.mirror(x: 1.0)`, `a.scale(x: 2.0)` | A mirror image, or a different size |
| `a.align(xmin: .Some(0.0), y: .Some(5.0))` | A move that puts a side (`xmin`, `xmax`) or the center (`x`) of the solid at a position. The other axes do not move. |
| `a.min_gap(b)`, `a.contains((x, y, z))`, `a.slice(z)` | The distance to a different solid, a check of a point, and the section at a height |

```rust
/// A plate with round corners, round top edges, and a flat cut at its bottom edges.
priv fn round_plate(x: f64, y: f64, h: f64, r: f64) -> badbloodcad.Solid needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    let body = badbloodcad.square(x - 2.0 * r, y - 2.0 * r, center: true)?.offset(r, join: .Round)?.extrude(h)?
    let top = [e for e in body.edges()? if e.points()?.all({ p => p.2 > h - 0.001 })]
    let rounded = body.fillet(1.0, top)?
    let bottom = [e for e in rounded.edges()? if e.points()?.all({ p => p.2 < 0.001 })]
    rounded.chamfer(0.5, bottom)?
}

/// A hole along x at the height `z`, with a chamfer of 1 mm at its end x = 0.
priv fn side_hole(d: f64, depth: f64, z: f64) -> badbloodcad.Solid needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    let hole = badbloodcad.cylinder(h: depth, d: d)?
    let chamfer = badbloodcad.conic(h: 1.5, d1: d + 3.0, d2: d)?.translate(z: -0.5)?
    hole.add(chamfer)?.orient((1.0, 0.0, 0.0), origin: (0.0, 0.0, z))?
}
```

Make a cut longer than the material. Then no face of the tool is on a face of the part. When you add a solid, let it go into the other solid. If two solids touch only along a line, a slicer can not read that edge correctly. The cast gives no warning.

## Files, shells, and rails

[Shells and outlines](shells.md) gives the details of the shells, the drawings, and the cuts for a panel.

A chapter can not read the disk. The service `grimoire.Files` gives it the files of its folder that have one of these types: `.dxf`, `.svg`, `.ttf`, `.otf`, `.stl`, `.step`, `.stp`. A function that uses a file needs `grimoire.Files`.

| Call | Result |
| --- | --- |
| `grimoire.Files.text("a.dxf")?` | The text of a file |
| `grimoire.Files.bytes("fonts/a.ttf")?` | The bytes of a file, for `badbloodcad.text`, `badbloodcad.svg_polygons`, `badbloodcad.load_stl`, and `badbloodcad.read_step` |
| `grimoire.read_dxf(text, layer: "")?`, `grimoire.plan(loops)?` | The loops of a drawing, and a flat shape from them |
| `grimoire.edge_point(shape, (x, y), along: .Any)?` | The nearest point on the edge, and its normal |
| `grimoire.shell(plan, height:, …)?` | A part with a pocket, bosses, and a cover: `solid()`, `cover_plate()`, `cover_outline()` |
| `grimoire.knockout(…)?`, `grimoire.panel_hole(…)?` | The cuts for a control and for a hole in a wall |
| `grimoire.rail(length, "2020")?`, `grimoire.t_nut(.SlideIn, "M5", "2020")?` | An aluminum rail, and a nut for its slot |

```rust
/// A plate from the drawing `outline.dxf` in the chapter folder.
priv fn drawn_plate() -> badbloodcad.Solid needs { badbloodcad.Kernel, grimoire.Files } fails { grimoire.Error, badbloodcad.Error } {
    let loops = grimoire.read_dxf(grimoire.Files.text("outline.dxf")?, layer: "OUTLINE")?
    grimoire.plan(loops)?.extrude(5.0)?
}
```

## Exact solids and meshes

With the default `engine = "occt"`, the solids are exact, and the page has STEP files. If OCCT gives no correct result for an operation, the solid becomes a mesh and the cast stops. Make a small change to the shape: for example, make a cut longer. `--allow-mesh` skips the STEP file of that talisman. With `engine = "manifold"`, all the solids are meshes, and the page has no STEP files.

## A change casts again

The seal of a page covers all the files of the chapter that the incantation can use. Thus a change in one of them makes the next cast do its work again. See [The page](page.md).
