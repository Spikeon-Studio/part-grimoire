<h1><img src="assets/headers/fasteners.png" alt="Fasteners" width="100%"></h1>

part-grimoire has screws, nuts, washers, heat-set inserts, and magnets, in metric and imperial sizes. One call to `grimoire.install` or `grimoire.install_magnet` gives an item. The item gives the cut for the talismans and the reagents for the ritual. The rubric does not have to give a `kind` for these reagents, only their prices.

![The five ends of a fastener, in section.](assets/figures/fastener-ends.png)

*The five ends of a fastener, in section.*

## Install a fastener

Write a function that gives all the fasteners. Cut each fastener from each talisman that it goes through. Then add the fasteners to the ritual:

```rust
/// Four M3x10 screws go down through the 3 mm lid into heat-set inserts in the base.
priv fn screws() -> Vec<grimoire.Fastener> fails { grimoire.Error } {
    let out: Vec<grimoire.Fastener> = []
    for x in [-15.0f64, 15.0] {
        for y in [-15.0f64, 15.0] {
            out.push(grimoire.install("M3", at: (x, y, 15.0), direction: (0.0, 0.0, -1.0), length: 10.0, end: .HeatSetInsert { grip: 3.0 })?)
        }
    }
    out
}

/// The body without the holes of the screws. Use it for each talisman that a screw goes through.
priv fn with_holes(body: badbloodcad.Solid) -> badbloodcad.Solid needs { badbloodcad.Kernel } fails { grimoire.Error, badbloodcad.Error } {
    let out = body
    for s in screws()? { out = out.cut(s.cut()?)? }
    out
}

pub fn assembly(base: badbloodcad.Solid, lid: badbloodcad.Solid) -> grimoire.Ritual needs { badbloodcad.Kernel } fails { grimoire.Error, badbloodcad.Error } {
    let r = grimoire.Ritual.new()
    r.rite("inserts")?
    r.rite("close")?
    r.talisman("base", with_holes(base)?)?
    r.talisman("lid", with_holes(lid)?, rite: "close")?
    for s in screws()? { r.fastener(s, rite: "close", end_rite: .Some("inserts"))? }
    let magnet = grimoire.install_magnet("6x3", at: (0.0, 0.0, 0.0), direction: (0.0, 0.0, 1.0))?
    r.magnet(magnet, rite: "inserts")?
    r
}
```

Cut the magnet from its talisman in the same way: `body.cut(magnet.cut()?)?`.

The part that `part-grimoire inscribe` makes uses this code.

`grimoire.install` gives a `grimoire.Fastener`, and `grimoire.install_magnet` gives a `grimoire.Magnet`. The two calls have `fails { grimoire.Error }`. `cut()` also has `needs { badbloodcad.Kernel }` and `fails { grimoire.Error, badbloodcad.Error }`.

## The options of `install`

`grimoire.install(size, at:, direction:, length:, …)?`

| Option | Default | Meaning |
| --- | --- | --- |
| `size` | | A size of the system: `"M3"` in metric, `"#6"` or `"1/4"` in imperial |
| `at` | | The point where the screw goes into the face of the part, in mm |
| `direction` | | The direction in which the screw moves when a person drives it in |
| `length` | | A standard length of the system: mm in metric, and inches in imperial (`0.5`). It is the length in the name of the screw. |
| `end` | `.Threaded { grip: 0.0 }` | The item that holds the screw at its tip. See [The ends](#the-ends). |
| `recess` | `0.0` | The depth of the seat below the face, in mm. `0.0` puts the head on the face. |
| `head`, `bit`, `tip`, `thread`, `thread_length` | | The shape of the screw. See [The screw](#the-screw). |
| `washer` | `false` | `true` puts a washer under the head. |
| `spin` | `0.0` | A turn of the nut and its pocket about the axis, in degrees |
| `system` | `.Metric` | `.Metric` or `.Imperial` |
| `gaps` | `grimoire.Gaps {}` | The clearances of the hole. See [Change the clearances](#change-the-clearances). |

`install` examines the fastener. For example, a screw that is too short for its nut is an error. A length that is not a standard length is also an error, and the message lists the nearest lengths.

## Distances along the screw

All distances are in mm, from the face, along `direction`.

- The seat is at `recess`. A counterbore opens the face to the seat.
- A washer sits on the seat, and the head sits on the washer.
- The seat of a countersunk screw or a grub screw is the top of the screw. The other heads sit on the seat.
- The tip is at the seat plus `length`.

## The ends

| End | The screw holds in | The cut |
| --- | --- | --- |
| `.Threaded { grip: 0.0 }` | Its own thread in the plastic | A clearance hole to `recess + grip`, then a pilot hole to the tip |
| `.HeatSetInsert { mount: .Front, grip: 0.0 }` | A heat-set insert that goes in from the side of the head. Its top is at `recess + grip`. | A clearance hole to the insert, then the hole of the insert |
| `.HeatSetInsert { mount: .Back, recess: 0.0 }` | A heat-set insert that goes in from the opposite face. Its end is at the tip. | A clearance hole to the insert, then the hole of the insert to the opposite face |
| `.Through { grip: 0.0 }` | An item outside the model, for example a threaded hole in a metal part. There is no end reagent. | A clearance hole to the tip |
| `.RailNut { style: .SlideIn, grip: 0.0, series: "2020" }` | A T-nut in the slot of an aluminum rail. See [Rails and T-nuts](#rails-and-t-nuts). | A clearance hole to the tip |
| `.Nut { shape: .Hex, recess: 0.0 }` | A nut at the tip. `shape` is `.Hex` or `.Square`. | A clearance hole to the nut, then a pocket to the opposite face |
| `.Nut { shape: .Hex, entrapped: true }` | A nut at the tip, in a closed pocket | A clearance hole through the nut, and a closed pocket. See [Entrapped items](#entrapped-items). |

- `grip` is the thickness of the piece that the screw holds down, below the seat.
- The `recess` of an end is the depth of the nut or the insert below the opposite face.
- A back insert can not pull out when you tighten the screw. A front insert is easier to install.
- A nut pocket and a back insert open 1 mm out of the opposite face. Put the face at the tip plus the `recess` of the end.

## The screw

![The five heads.](assets/figures/screw-heads.png)

*The five heads.*

![The five bits, from above.](assets/figures/screw-bits.png)

*The five bits, from above.*

![The tip, the thread, and the thread length.](assets/figures/screw-shanks.png)

*The tip, the thread, and the thread length.*

| Option | Values, the default first |
| --- | --- |
| `head` | `.Socket`, `.ShortSocket`, `.Button`, `.Countersunk`, `.Grub` |
| `bit` | `.Hex`, `.Phillips`, `.Flathead`, `.Torx`, `.SecurityTorx` |
| `tip` | `.Flat` (a machine screw), `.SelfTapping` (a point, for plastic) |
| `thread` | `.Coarse`, `.Fine` |
| `thread_length` | `.None` (a full thread), or `.Some(8.0)`: a standard length of the system that is less than `length` |

- A grub screw has no head. Its bit is in its top.
- A countersunk head is 90° in metric and 82° in imperial. It is a part of the length.
- A self-tapping screw must have the end `.Threaded`. Its pilot hole is 0.8 × the size.
- A thread with `thread: .Fine` has a smaller pitch. Its pilot hole is larger.
- The pictures show the thread as rings at the pitch of the thread, not as a helix.

## Systems, sizes, and lengths

| System | Sizes | Standard lengths |
| --- | --- | --- |
| `.Metric` | M2, M2.5, M3, M4, M5, M6, M8 | 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 90, 100 mm |
| `.Imperial` | #2, #4, #6, #8, #10, 1/4, 5/16 | 1/8, 3/16, 1/4, 5/16, 3/8, 7/16, 1/2, 5/8, 3/4, 7/8, 1, 1-1/4, 1-1/2, 1-3/4, 2, 2-1/4, 2-1/2, 3 inch |

`grimoire.System.Metric.sizes()` and `grimoire.System.Metric.lengths()` give the same lists in Blood. A metric thread is ISO 261. An imperial thread is UNC (`.Coarse`) or UNF (`.Fine`).

### The sizes of the holes

Make sure that there is sufficient material around a hole. For metric sizes, in millimetres:

| Size | Clearance hole | Hole for an insert | Length of the insert | Diameter of a button head |
| --- | --- | --- | --- | --- |
| M2 | 2.4 | 3.2 | 3.0 | 3.5 |
| M2.5 | 2.9 | 4.0 | 4.0 | 4.7 |
| M3 | 3.4 | 4.0 | 5.7 | 5.7 |
| M4 | 4.5 | 5.6 | 8.1 | 7.6 |
| M5 | 5.5 | 6.4 | 9.5 | 9.5 |
| M6 | 6.6 | 8.0 | 12.7 | 10.5 |
| M8 | 9.0 | 9.7 | 12.7 | 14.0 |

The hole for an insert is 0.5 mm deeper than the insert. The hole for a magnet is 0.05 mm deeper than the magnet.

The dimensions of the inserts are typical values. Compare them with the datasheet of your insert.

## Names and prices

Each part of a fastener is a reagent with a name. Give the price of a name in the rubric. `part-grimoire scry` lists the names without a price.

```toml
[reagents."M3x10 socket head screw"]
price = 6.99
pack = 100

[reagents."M3 heat-set insert"]
price = 9.99
pack = 100
```

| Fastener | Names |
| --- | --- |
| `"M3"`, `length: 10.0`, `end: .Nut {}`, `washer: true` | `M3x10 socket head screw`, `M3 washer`, `M3 hex nut` |
| `"M3"`, `length: 10.0`, `thread: .Fine`, `bit: .Torx` | `M3x0.35x10 socket head screw, Torx` |
| `"M4"`, `length: 20.0`, `head: .Countersunk`, `tip: .SelfTapping`, `thread_length: .Some(12.0)` | `M4x20 countersunk screw, self-tapping, 12 mm thread` |
| `"#6"`, `length: 0.5`, `end: .HeatSetInsert {}`, `head: .Button`, `system: .Imperial` | `#6-32 x 1/2" button head screw`, `#6-32 heat-set insert` |
| `grimoire.install_magnet("6x3", …)` | `6x3 mm magnet` |

## `r.fastener` and `r.magnet`

`r.fastener(fastener, …)?`

| Option | Default | Meaning |
| --- | --- | --- |
| `rite` | `""` | The rite in which the screw and the washer go on |
| `explode` | `1.0` | The explode distance of the screw. The washer moves 0.6 × this distance. |
| `end_rite` | `.None` | `.Some("inserts")`: the rite in which the nut or the insert goes on. The default is `rite`. |
| `end_explode` | `.None` | `.Some(1.5)`: the explode distance of the nut or the insert. The default is `explode`. |

`r.magnet(magnet, …)?` has the options `rite` and `explode`.

In the exploded view, the screw and the washer move out of the face. A front insert moves out of the face. A nut and a back insert move out of the opposite face. A press-fit magnet moves out of the face.

An entrapped item goes in during the print, so it is in no rite. It stays in its pocket in the exploded views.

## Entrapped items

![Entrapped items and magnets, in section.](assets/figures/entrapped.png)

*Entrapped items and magnets, in section.*

An entrapped item is in a closed pocket in a talisman. The pocket is the size of the item plus 0.4 mm of clearance, in width and in height. The print stops before the first layer that closes the pocket. Then you put in the item, and you continue the print.

- `.Nut { entrapped: true }` closes the nut pocket. The screw hole continues through the nut, past the tip.
- `mount: .Entrapped` closes a magnet pocket. The `recess` is the thickness of the cover above the magnet.
- An entrapped item must be vertical or horizontal in the model.
- If the item is on its side, the pocket continues straight up to one flat roof. Thus the item can drop in. The roof is a bridge in the print.
- The print uses the orientation of the model. If a chapter has an entrapped item, the familiar does not turn the talismans, and the cast shows a warning.

### The pauses of the print

The cast finds the talisman around each closed pocket. It writes a pause into the print project before the first layer above the pocket. The pause is in `print/<name>.3mf` and in the sliced `.gcode.3mf`. Bambu Studio shows the pause on its layer.

![The page shows one step for each pause, before rite 1.](assets/figures/pause-step.png)

*The page shows one step for each pause, before rite 1.*

The page text has a "During the print" section before the ritual. It has one step for each pause. Each step has a picture of the talisman at the pause, and the items to put in. In the reagent list, the "used in" column of an entrapped item says `print`.

If the cast makes no print file, it shows a warning, because the print has no pause.

## Rails and T-nuts

part-grimoire has aluminum T-slot rails and the nuts for their slots. The 2020 series has M3, M4, and M5 nuts.

![A 2020 rail with the three nut styles above its slot: slide-in (gold), drop-in (blue), and rock-in (red).](assets/figures/rail-nuts.png)

*A 2020 rail with the three nut styles above its slot: slide-in (gold), drop-in (blue), and rock-in (red).*

| Style | Name | Installation |
| --- | --- | --- |
| `.SlideIn` | `M5 slide-in T-nut, 2020` | Slide it into the slot from the end of the rail. |
| `.DropIn` | `M5 drop-in T-nut, 2020` | Put it into the slot from the front at any point. It turns into place, and a spring ball holds it. |
| `.RockIn` | `M5 rock-in T-nut, 2020` | Put it into the slot from the front. It turns 90 degrees when you tighten the screw. |

To hold a printed part on a rail, use the end `.RailNut`. `grip` is the thickness of the part. The outer face of the rail is at `recess + grip` from the seat. The rail itself is usually not a printed part. Add it to the ritual as a phantom item, or as a reagent with a price:

```rust
/// An M5x10 screw through a flange of 7 mm into a slide-in nut. The rail is at x = 50.
priv fn rail_screw() -> grimoire.Fastener fails { grimoire.Error } {
    grimoire.install("M5", at: (67.0, 0.0, 10.0), direction: (-1.0, 0.0, 0.0), length: 10.0, head: .Button,
        end: .RailNut { style: .SlideIn, grip: 7.0 })?
}

pub fn rail_ritual(flange: badbloodcad.Solid) -> grimoire.Ritual needs { badbloodcad.Kernel } fails { grimoire.Error, badbloodcad.Error } {
    let r = grimoire.Ritual.new()
    r.rite("rail")?
    r.talisman("flange", flange.cut(rail_screw()?.cut()?)?)?
    r.fastener(rail_screw()?, rite: "rail")?
    let rail = grimoire.rail(250.0, "2020")?
    r.reagent(grimoire.rail_name(250.0, "2020")?, at: (50.0, 125.0, 10.0), axis: (0.0, 1.0, 0.0), solid: .Some(rail), phantom: true)?
    r
}
```

The screw must go past the lips of the slot, and must not touch the bottom of the slot. `install` gives an error if the screw is too short or too long. For a horizontal screw, the long side of the nut is horizontal, along a horizontal rail. For a rail in a different direction, give `spin: 90.0`.

The rubric can also give the shape of a rail:

```toml
[reagents."2020 rail, 250 mm"]
kind = "extrusion"
length = 250
series = "2020"
```

The rubric kinds are `extrusion` (`length`, `series`) and `t_nut` (`size`, `style`, `series`). The functions `grimoire.rail(length, series)?` and `grimoire.t_nut(style, size, series)?` give the solids.

## Magnets

`grimoire.install_magnet(size, at:, direction:, …)?`

| Option | Default | Meaning |
| --- | --- | --- |
| `size` | | A disc magnet, diameter x height: `"6x3"` (mm) in metric, `"1/4x1/8"` (inches) in imperial |
| `at` | | The point on the face of the part, in mm |
| `direction` | | The direction in which the magnet goes into the part. The positive pole points along it. |
| `mount` | `.PressFit` | `.PressFit`: a hole that opens at the face. `.Entrapped`: a closed pocket. |
| `recess` | `0.0` | The depth of the magnet below the face, in mm. An entrapped magnet must have a recess more than 0. |
| `flip` | `false` | `true` turns the magnet, so that the positive pole points against `direction`. |
| `repel` | `false` | `true` stops the warning for two magnets that push each other away. |
| `system` | `.Metric` | `.Metric` or `.Imperial` |
| `gaps` | `grimoire.Gaps {}` | The clearances of the hole. See [Change the clearances](#change-the-clearances). |

- The pictures show the positive half of a magnet in red, with a "+" mark.
- The pictures show the negative half of a magnet in blue, with a "−" mark.

![Press-fit magnet holes: flat, and on its side.](assets/figures/magnet-holes.png)

*Press-fit magnet holes: flat, and on its side.*

- A press-fit hole is 0.2 mm larger than the magnet. Eight crush ribs go into the hole and hold the magnet tightly. It is not necessary to use adhesive.
- A press-fit hole is 0.05 mm deeper than the magnet. A 45° chamfer at the mouth helps you push the magnet in.
- If a press-fit hole is on its side, its top comes to a point. Thus the print does not have to have a support.
- The reagent list has one line for each magnet.

### Magnets that push apart

If two magnets on one axis have like poles face to face (+ to + or − to −), they push each other away. The cast shows a warning for the pair, but it continues. Two magnets at one joint, each with `direction` into its own talisman, push apart. Give `flip: true` to one of them, so that they pull together.

You can make a pair that pushes apart on purpose, for example as a magnetic spring. To stop the warning, give `repel: true` to one of the two magnets.

| Metric sizes (mm) | Imperial sizes (inch) |
| --- | --- |
| 2x1, 3x1, 3x2, 4x2, 5x1, 5x2, 5x3, 6x1, 6x2, 6x3, 8x2, 8x3, 8x4, 10x1, 10x2, 10x3, 10x5, 12x2, 12x3, 12x5, 15x3, 15x5, 20x2, 20x3, 20x5 | 1/8x1/16, 1/8x1/8, 3/16x1/16, 3/16x1/8, 1/4x1/16, 1/4x1/8, 1/4x1/4, 3/8x1/16, 3/8x1/8, 1/2x1/16, 1/2x1/8, 1/2x1/4, 3/4x1/8, 1x1/8 |

## Rubric kinds

The rubric can also give these shapes to a reagent that you add with `r.reagent`:

![The fastener kinds of the rubric.](assets/figures/fastener-kinds.png)

*The fastener kinds of the rubric.*

```toml
[reagents."M3x12 button head screw, Torx"]
kind = "machine_screw"
size = "M3"
length = 12
head = "button"
bit = "torx"
```

The [rubric reference](rubric.md#reagent-kinds) lists each kind with its keys.

## Change the clearances

The correct clearance changes with the printer and the filament. Print a test part. If a hole is too small or too large, give `gaps` to `install` or `install_magnet`:

```rust
/// A magnet in a part from PETG.
priv fn petg_magnet() -> grimoire.Magnet fails { grimoire.Error } {
    grimoire.install_magnet("6x3", at: (0.0, 0.0, 0.0), direction: (0.0, 0.0, 1.0), gaps: grimoire.Gaps { magnet: 0.3 })?
}
```

| Field of `grimoire.Gaps` | Default | Meaning, in mm |
| --- | --- | --- |
| `head` | `0.6` | Added to the diameter of a head or a washer seat |
| `nut` | `0.2` | Added to each side of a nut pocket |
| `tip` | `1.0` | The hole continues this far past the tip. |
| `pocket` | `0.4` | Added to the width and the height of an entrapped pocket |
| `magnet` | `0.2` | Added to the diameter of a press-fit magnet hole. Use 0.2 for PLA and about 0.3 for PETG. |
| `depth` | `0.05` | Added to the depth of a press-fit magnet hole |
| `ribs` | `0.1` | The crush ribs go in to the diameter of the magnet less this value. |
