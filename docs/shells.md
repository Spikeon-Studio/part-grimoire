<h1><img src="assets/headers/shells.png" alt="Shells and outlines" width="100%"></h1>

A large printed part is usually hollow: a skin at the front, walls along the outline, and a pocket that opens at the back. A back cover closes the pocket. The functions on this page make these parts from a 2D outline. The [Mantis example](../examples/mantis/README.md) uses all of them.

| Group | Contents |
| --- | --- |
| [Outlines](#outlines-from-a-dxf-file) | Read an outline from a DXF file. |
| [Points on the edge](#points-on-the-edge) | Find a point and a normal on the edge of an outline. |
| [Shells](#shells) | A hollow piece from an outline, with a back cover that screws on or clips in. |
| [Knockouts and panel holes](#knockouts-and-panel-holes) | Knockout caps, and holes for jacks and switches. |
| [Rails](fasteners.md#rails-and-t-nuts) | Aluminum rails (for example 2020) and the nuts for their slots. |

## Outlines from a DXF file

```rust
/// The layer `body` of the drawing, with a point each 2 mm.
priv fn body_plan() -> badbloodcad.Shape needs { badbloodcad.Kernel, grimoire.Files } fails { grimoire.Error, badbloodcad.Error } {
    let loops = grimoire.read_dxf(grimoire.Files.text("outline.dxf")?, layer: "body")?
    grimoire.plan([grimoire.resample(l, 2.0) for l in loops])?
}
```

`grimoire.Files.text()` gives the text of a file in the folder of the chapter. See [Files, shells, and rails](incantation.md#files-shells-and-rails).

| Function | Returns |
| --- | --- |
| `grimoire.read_dxf(text, layer: "")?` | The closed loops of the drawing, as lists of (x, y) points. `layer` keeps one layer. |
| `grimoire.dxf_layers(text)?` | The names of the layers in the drawing. |
| `grimoire.plan(loops)?` | A `badbloodcad.Shape`. A loop inside another loop is a hole. |
| `grimoire.resample(loop, step)` | The loop with its points `step` mm apart. The corners stay. |

`read_dxf()` reads the entities LWPOLYLINE, POLYLINE, LINE, ARC, CIRCLE, ELLIPSE, and SPLINE. It connects open lines end to end into loops. It ignores the other entities, for example text. It also reads a small DXF file that has only the section ENTITIES.

An outline from a CAD tool can have thousands of points. Each point makes the solids slower to build. Use `resample()` to make the number of points smaller. A step of 1 to 2 mm keeps the shape of a large outline.

## Points on the edge

```rust
/// The seat of a jack in the edge of the body, and the material behind it.
priv fn jack_place(body: badbloodcad.Shape) -> (grimoire.EdgePoint, badbloodcad.Shape) needs { badbloodcad.Kernel } fails { grimoire.Error, badbloodcad.Error } {
    // the edge point at y = 15 that is the nearest to x = 300
    let e = grimoire.edge_point(body, (300.0, 15.0), along: .X)?
    (e, e.block(width: 16.0, depth: 25.0)?)
}
```

`grimoire.edge_point(shape, near)` gives the point on the edge that is the nearest to `near`. With `along: .X` or `along: .Y`, it gives the point where the edge crosses the line through `near` along that axis.

The result is an `EdgePoint`. Its field `at` is the point. Its field `normal` is a direction with the length 1, and it points out of the shape.

| Method | Returns |
| --- | --- |
| `e.frame(z)` | The seat and the axis of an item in the edge at the height `z`. |
| `e.block(width: w, depth: d, out: 1.0)?` | A rectangle at the edge point, for the `keep` of a shell. |

Give the seat and the axis to `Ritual.reagent()` for an item that goes into the edge. Examples are a strap button and a jack. For a screw that goes into the edge, give the opposite direction to `grimoire.install()`.

## Shells

```toml
[chapter]
name = "shell"
version = "1.0"
incantation = "shell.blood"

[page]
outputs = ["stl"]
```

```rust
/// A hollow plate with a back cover and its screws.
namespace shell

priv fn plate() -> grimoire.Shell needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    let s = grimoire.shell(badbloodcad.square(160.0, 100.0, center: true)?, height: 30.0, wall: 7.0, skin: 3.0, round: 4.0,
        cover: .Some(grimoire.Cover { thickness: 3.0, recess: 3.0, reach: 2.0 }))?
    s.bosses = grimoire.boss_points(s.pocket, spacing: 90.0, inset: 4.0)?
    s
}

pub fn talismans() -> grimoire.Talismans needs { badbloodcad.Kernel } fails { grimoire.Error, badbloodcad.Error } {
    let s = plate()?
    let holes: Vec<badbloodcad.Solid> = []
    for (x, y) in s.bosses {
        let screw = grimoire.install("M3", at: (x, y, 0.0), direction: (0.0, 0.0, 1.0), length: 8.0, head: .Button, end: .HeatSetInsert { grip: 3.0 })?
        holes.push(screw.cut()?)
    }
    let cuts = badbloodcad.union(holes)?
    grimoire.Talismans.of([("piece", s.solid()?.cut(cuts)?), ("cover", s.cover_plate()?.cut(cuts)?)])
}
```

The back face is at z = 0 and the front face is at z = `height`. The pieces print with the front face down.

The first argument of `grimoire.shell()` is the outline of the piece, a `badbloodcad.Shape`. The other arguments have labels:

| Argument | Meaning |
| --- | --- |
| `height` | The thickness of the piece. |
| `wall` | The thickness of the walls along the outline. The default is 3.0. |
| `skin` | The thickness of the front face. The default is 2.0. |
| `keep` | Shapes that stay solid in the pocket, for example the material behind a screw in the edge. |
| `trim` | `.Some(shape)`: a shape where the pocket does not go, for example a flange along one edge. |
| `round` | The radius of the inner corners of the pocket. |
| `cover` | `.Some(grimoire.Cover { ... })`: the back cover. |
| `boss_d` | The diameter of the bosses. The default is 10.0. |

`grimoire.shell()` gives a `Shell`. Its field `pocket` is the 2D shape of the pocket. Its field `bosses` is a list of (x, y) points, and the chapter sets it. A boss goes from the cover to the front skin at each point.

| Method | Returns |
| --- | --- |
| `s.solid()?` | The piece. |
| `s.cover_plate()?` | The cover in its location. |
| `s.cover_outline()?` | The 2D shape of the cover. |
| `s.floor()` | The height of the inner side of the front skin. |

| Field of `Cover` | Meaning |
| --- | --- |
| `thickness` | The thickness of the cover. The default is 3.0. |
| `recess` | The depth of the recess in the back face. If it is equal to the thickness, the cover is flat with the back face. The default is 3.0. |
| `reach` | The distance that the cover goes past the edge of the pocket, onto the walls. The default is 2.0. |
| `gap` | The clearance around the cover. The default is 0.2. |
| `clip` | `.Some(grimoire.Clip { ... })`: a cover with no screws. See [Clip covers](#clip-covers). |

`grimoire.boss_points(pocket, spacing: 80.0, inset: 4.0, least: 3)?` gives points along the edge of the pocket, about `spacing` mm apart. Each part of the pocket gets `least` points or more. Use an inset that is smaller than the radius of the boss, so that the boss connects to the wall. Remove the points that are near other items before you give them to the shell.

`grimoire.slab(shape, z0, z1)?` gives the solid of a 2D shape between two heights.

## Clip covers

A clip cover has no screws. It has two hinge lugs at one edge and a latch at the opposite edge.

```rust
priv fn clip_shell(plan: badbloodcad.Shape) -> grimoire.Shell needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    let clip = grimoire.Clip { lugs: [(-30.0, 50.0), (30.0, 50.0)], latch: (0.0, -50.0) }
    grimoire.shell(plan, height: 30.0, wall: 7.0, cover: .Some(grimoire.Cover { clip: .Some(clip) }))?
}
```

| Field of `Clip` | Meaning |
| --- | --- |
| `lugs` | (x, y) points near the edge of the cover. A hinge lug goes out from the edge at each point, into a slot in the wall of the recess. |
| `latch` | An (x, y) point near the opposite edge. A tooth goes out from the edge and clicks into a notch. A slot behind the tooth makes the strip flexible. |
| `release` | (length, depth) of a notch next to the latch, for a small flat screwdriver. The default is (6.0, 1.5). |
| `slot` | (length, width) of the slot behind the tooth. The default is (50.0, 1.5). |

`Shell.solid()` cuts the lug slots, the notch, and the release notch. `Shell.cover_plate()` adds the lugs and the tooth.

To attach the cover, put the lugs into their slots and turn the cover down. Push the latch edge until the tooth clicks. To remove the cover, push the latch strip in with the screwdriver, then lift the latch edge.

## Knockouts and panel holes

```rust
priv const SPOT: (f64, f64, f64) = (20.0, 10.0, 30.0)
priv const UP: (f64, f64, f64) = (0.0, 0.0, 1.0)

/// The piece with the groove of a knockout, and with a hole for a jack.
priv fn with_holes(piece: badbloodcad.Solid, e: grimoire.EdgePoint) -> badbloodcad.Solid needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    let (seat, axis) = e.frame(15.0)
    piece.cut(grimoire.knockout(at: SPOT, axis: UP, d: 7.5, skin: 3.0)?)?
        .cut(grimoire.panel_hole(at: seat, axis: axis, d: 9.7, wall: 7.0, spot_d: 15.0, spot: 0.5)?)?
}

/// The cap that the user pushes out. It is a phantom item of the ritual.
priv fn cap() -> badbloodcad.Solid needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    grimoire.knockout_cap(at: SPOT, axis: UP, d: 7.5, skin: 3.0)?
}
```

| Function | Result |
| --- | --- |
| `grimoire.knockout(at:, axis:, d:, skin:, film: 0.6, ring: 0.8)?` | The cut of a ring groove from the inner side of the skin. It stops `film` mm below the outer face. The cap stays in the skin until the user pushes it out. |
| `grimoire.knockout_cap(at:, axis:, d:, skin:)?` | The cap, as a solid. This is not a cut. |
| `grimoire.panel_hole(at:, axis:, d:, wall:, spot_d: 0.0, spot: 0.0)?` | The cut of a hole through a wall for a jack, a switch, or a connector. `spot_d` and `spot` cut a flat spot face on the outer face. |

`at` is the point on the outer face, and `axis` points out of the part.

Two functions give the solid of an item that goes into such a hole:

| Function | Item |
| --- | --- |
| `grimoire.jack(d: 9.5, length: 30.0, thread: 10.0, nut: 14.0)?` | A panel jack with its nut. |
| `grimoire.strap_button(d: 14.0, h: 12.0, neck: 8.0, screw: 3.0)?` | A strap button of a guitar. |

The rubric also has the kinds `jack` and `strap_button`. See [Reagents](reagents.md).

## Speed

A large shell with many cuts is slow on the `occt` engine. Do these steps to make it faster:

1. Use `grimoire.resample()` on the outline.
2. Make a union of the cuts of one piece with `badbloodcad.union()`. Subtract the union one time.
3. Do not subtract a cut from a piece that it does not touch. Compare the results of `bounds()` first.
