# The prints

The function `prints` of an incantation gives the print files. Write it if a print has one of these items:

- two or more filaments, or a mixture of two filaments
- a part with more than one body, each with its own filament or its own settings
- a modifier: a solid that changes the print settings of the part in it
- a filament for each triangle of a part
- settings for only one part, for example a brim
- two or more print projects for one page, for example one for each printer

If the incantation has no `prints`, or if `prints` gives an empty list, the table `[manifestation]` of the rubric makes one print project. See [The familiar](familiar.md).

Write `prints` in the file that the key `incantation` of the rubric names. part-grimoire does not find it in a different file, and it gives no warning.

Use `prints` only with Bambu Studio. With the familiar `anycubic`, the cast stops with an error.

## An example

This chapter prints a yellow box with a black inlay. A modifier gives the box ten walls near the screw.

```rust
namespace box

pub fn talismans() -> grimoire.Talismans needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    grimoire.Talismans.of([("box", badbloodcad.cube(40.0, 30.0, 10.0)?), ("foot", badbloodcad.cylinder(h: 4.0, d: 12.0)?)])
}

pub fn prints(parts: grimoire.Talismans) -> Vec<grimoire.Print> needs { badbloodcad.Kernel } fails { grimoire.Error, badbloodcad.Error } {
    let inlay = badbloodcad.cube(10.0, 10.0, 2.0)?.translate(x: 5.0, y: 10.0, z: 8.0)?
    let strong = badbloodcad.cylinder(h: 10.0, d: 12.0)?.translate(x: 30.0, y: 15.0)?
    [grimoire.Print {
        filaments: [
            grimoire.Filament { name: "yellow", color: "#ffd400" },
            grimoire.Filament { name: "black", profile: "Bambu PLA Matte @BBL X1C", color: "#101010" },
        ],
        parts: [
            grimoire.PrintPart {
                name: "box", solid: parts.solid("box")?,
                bodies: [grimoire.PrintBody { name: "inlay", solid: inlay, filament: "black" }],
                modifiers: [grimoire.PrintBody { name: "strong", solid: strong, settings: [("wall_loops", "10")] }],
            },
            grimoire.PrintPart { name: "foot", solid: parts.solid("foot")?, filament: "black", settings: [("brim_type", "outer_only")] },
        ],
    }]
}
```

If the rubric has `[aspects]`, write `prints(parts: grimoire.Talismans, aspect: Aspect)`.

The cast calls `prints` only if the page has the output `manifestation`.

## `Print`

One `grimoire.Print` makes one print project and its sliced file.

| Field | Default | Meaning |
| --- | --- | --- |
| `name` | `""` | A word for the file names: `print/<chapter>-<name>.3mf`. Each print must have a different name. |
| `printer`, `process`, `bed_type` | the rubric | The names of the profiles. |
| `settings` | `[]` | Process settings, for example `[("wall_loops", "3")]`. They replace the values of `[manifestation.settings]`. |
| `filaments` | the filament of the rubric | The filaments in their order. |
| `parts` | all the talismans | The parts of the print. |
| `plates` | `[]` | The position of each part. If the list is empty, the slicer puts the parts on the plates. |

Each value in `settings` is a text, as in the profile files of Bambu Studio: `"3"`, `"15%"`, or `"1"` for on.

`prints` also uses the keys `tincture`, `arrange`, `slice`, `timeout`, and `gap` of `[manifestation]`. It does not use `orient` and `plates`. The slicer does not turn the parts, so make each part in its print orientation.

## `Filament`

| Field | Default | Meaning |
| --- | --- | --- |
| `name` | | The name that the parts use. |
| `profile` | the filament of the rubric | The filament profile. `part-grimoire lore filament --printer "<printer>"` lists the names. |
| `color` | `tincture` of the rubric | The color `#rrggbb`. |
| `settings` | `[]` | Settings that replace the values of the profile, for example `[("nozzle_temperature", "235")]`. |
| `mix` | `[]` | Two other filaments with their quantities. |

The first filament in the list is the filament of each part that names no filament. In the print file, the filaments have the sequence of this list, with the mixtures after all other filaments.

### Mix two filaments

Bambu Studio can print two filaments in thin layers, one on the other. From a distance, you see one color between the two colors. Bambu Studio calls this "Mixed Filament".

```rust
priv fn shade() -> grimoire.Filament { grimoire.Filament { name: "shade", mix: [("black", 1.0), ("yellow", 2.0)] } }
```

This mixture has one part of black and two parts of yellow. It has the profiles and the settings of its two filaments. If you give no `color`, part-grimoire calculates a color for the pictures.

Use a mixture only on a printer with more than one nozzle for its filaments, for example the P3C. On a different printer, the cast stops with an error.

## `PrintPart`

One `grimoire.PrintPart` is one object in Bambu Studio. All its solids have the same origin.

| Field | Default | Meaning |
| --- | --- | --- |
| `name` | | The name of the part. |
| `solid` | | The first body. |
| `filament` | the first filament | The name of the filament. |
| `settings` | `[]` | The settings of the part with all its bodies. |
| `bodies` | `[]` | More bodies that print, as a list of `grimoire.PrintBody`. |
| `modifiers` | `[]` | Solids that do not print, as a list of `grimoire.PrintBody`. |
| `paint` | `.None` | A filament for each triangle of the first body. |

A `grimoire.PrintBody` has the fields `name`, `solid`, `filament`, and `settings`.

- A body can go through a different body. The last body in the list prints there, so you do not have to cut a hole.
- A body without a `filament` has the filament of the part.
- A modifier must have `settings`, and it can not have a `filament`.
- Some settings are only for a complete part: the layer height, the brim, the supports, the raft, and the seam. If a body or a modifier has one of them, the cast stops with an error.

### Paint the triangles

`paint` gives a filament to each triangle of the first body (`solid`). Get the mesh from the solid, then make a list with one name for each triangle:

```rust
priv fn painted(cone: badbloodcad.Solid) -> grimoire.PrintPart needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    let mesh = cone.mesh()?
    let names: Vec<str> = []
    for t in 0..mesh.triangle_count() {
        // the x of the first corner of the triangle
        let x = mesh.points[3 * mesh.triangles[3 * t]]
        names.push(if x < 0.0 { "black" } else { "" })
    }
    grimoire.PrintPart { name: "cone", solid: cone, paint: .Some(grimoire.Paint { mesh, filaments: names }) }
}
```

An empty name is the filament of the part. A paint can have only the first 18 filaments of the print.

## `PrintPlate`

Use `plates` to put the parts on different plates, for example the parts of each color:

```rust
priv fn plates() -> Vec<grimoire.PrintPlate> {
    [
        grimoire.PrintPlate { name: "body", spots: [grimoire.PlateSpot { name: "box", x: 128.0, y: 100.0 }] },
        grimoire.PrintPlate { name: "black parts", spots: [grimoire.PlateSpot { name: "foot", x: 128.0, y: 128.0, turn: 90.0 }] },
    ]
}
```

`x` and `y` are the center of the part on the plate, in mm from the front left corner. The center is the center of the box around all the bodies of the part. `turn` turns the part about the vertical axis, in degrees. If you use `plates`, each part must have one position.

If you do not use `plates`, the slicer finds the positions from only the first body of each part. If a different body then touches a different part, the cast stops with an error. Then give the positions with `plates`.

### The prime tower

The printer makes a prime tower on each plate with two or more filaments. part-grimoire puts the tower in the largest free area of the plate. If there is no free area, the cast stops with an error. Put fewer parts on the plate.

All the parts on a plate with a prime tower must have the same layer height. Put a part with a different `layer_height` on a different plate.

## The files and the record

| File | Contents |
| --- | --- |
| `print/<chapter>-<name>.3mf` | The project for Bambu Studio. |
| `print/<chapter>-<name>.gcode.3mf` | The sliced plates. |

A print without a name has the name of the chapter only.

`build.json` has the key `prints`. For each project, it gives the time and the plates. It also gives the mass of each filament in grams and the number of filament changes. The key `slice` has the data of the first print.

If the page has an entrapped item, each print with that talisman has the pause. The page text shows the pauses of the first print. A part with an entrapped item can not have its own `layer_height`.

## The printer P3C

The profile of the Bambu Lab P3C is in Bambu Studio 2.9. The Docker image has an older version. If the first backend does not have the printer, part-grimoire uses the next backend that has it. Thus install the Flatpak app to make print files for the P3C.

The P3C has one tool head with seven nozzles: six standard nozzles and one nozzle for soft filament. part-grimoire reads the kind of the nozzle from the filament profile, for example `Bambu TPU 75A(2.85mm) @BBL P3C`. After the slicer made the file, part-grimoire makes sure that each filament has the correct nozzle.
