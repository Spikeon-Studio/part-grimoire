<h1><img src="assets/headers/interfaces.png" alt="Interfaces" width="100%"></h1>

An interface is a connection shape from a STEP file: for example the rail of a [Multiboard](https://multibuild.io) accessory. An interface has a positive, a negative, or the two. The positive is the shape that you add to a part. The negative is the shape that you cut from a part. part-grimoire has the Multiboard rails. You can add your own interfaces in a TOML file or in the incantation.

## Download the files that you use

part-grimoire does not include the STEP files of the interfaces. The license of the Multiboard remix files does not let anyone share the files from MultiBuild, so part-grimoire cannot ship them. **You must download the files of each interface that you use**, one time, into the remix library on your computer.

1. Find the remix library. It is `~/.local/share/part-grimoire/remix` (or `$XDG_DATA_HOME/part-grimoire/remix`). To use a different folder, set `PART_GRIMOIRE_REMIX`.
2. Run `part-grimoire interfaces`. It lists each interface, the files that are missing, and the URL of the download.
3. Download the package from the URL. If the site shows a sign-in page, sign in.
4. Put the STEP files in the folder of the interface, for example `<remix library>/multiboard/`. Keep the file names.
5. Run `part-grimoire interfaces` again. Each interface that you use shows `ok`.

```text
$ part-grimoire interfaces
remix library: /home/you/.local/share/part-grimoire/remix
  [MISS] multiboard.lite_rail: Multiboard Lite Rail
         missing: /home/you/.local/share/part-grimoire/remix/multiboard/Lite Rail - Positive.step
         missing: /home/you/.local/share/part-grimoire/remix/multiboard/Lite Rail - Negative.step
         download "Rails - STEP Remixing Files" from https://thangs.com/designer/MultiBuild/3d-model/...
```

Download only the packages of the interfaces that you use. An interface with missing files causes no problem until an incantation uses it. Then the cast stops, and the error gives the missing file, the folder, and the URL.

Obey the license of each package. For the Multiboard files, read the MultiBuild licence on the download page. Do not put the STEP files in a repository or in a spell that you share.

## Use an interface

```rust
/// A bracket with a channel for three Fix-Points in its back. The back is the plane x = 0.
priv fn bracket(body: badbloodcad.Solid) -> badbloodcad.Solid needs { badbloodcad.Kernel, grimoire.Remixes } fails { grimoire.Error, badbloodcad.Error } {
    let rail = grimoire.Interface.find("multiboard.lite_rail")?
    rail.cut(body, at: (0.0, 13.0, 78.0), face: (-1.0, 0.0, 0.0), up: (0.0, 0.0, 1.0), slots: 3, run: 16.5)?
}
```

The function needs the service `grimoire.Remixes`, and also each function that calls it, up to `talismans`.

| Method | Result |
| --- | --- |
| `i.cut(body, …)?` | `body` with the negative cut out |
| `i.add(body, …)?` | `body` with the positive added |
| `i.solid(role, …)?` | The positive or the negative in the part. `role` is `.Positive` or `.Negative`. |
| `i.shape(role, slots: 0, run: 0.0)?` | The shape in the frame of the file |

| Option | Default | Meaning |
| --- | --- | --- |
| `at` | The origin | The point of slot 0 on the mating face of the part |
| `face` | The frame of the file | The direction out of the part, through the mating face. For a negative, this is the direction from the part to its mate. |
| `up` | The frame of the file | The direction in which the mate slides out. It must be perpendicular to `face`. |
| `slots` | `0` | The number of slots. 0 gives the file as it is. |
| `run` | `0.0` | Only for a file that `slots` makes shorter: the length to keep after the last slot, in mm. Use it to let a channel go out at an edge of the part. |

Give `face` and `up` together. If you do not give them, the shape keeps the frame of the file and only moves to `at`.

The shapes stay exact, so the cast can write STEP files of the part.

## The Multiboard interfaces

| Name | Positive | Negative | Package |
| --- | --- | --- | --- |
| `multiboard.lite_rail` | `Lite Rail - Positive.step`, 2 slots | `Lite Rail - Negative.step`, 10 slots, and `slots` makes it shorter | [Rails - STEP Remixing Files](https://thangs.com/designer/MultiBuild/3d-model/Rails%20-%20STEP%20Remixing%20Files-1145206) |
| `multiboard.rail` | `Rail - Positive.step`, 2 slots | `Rail Slot - Negative.step`, 2 slots | [Rails - STEP Remixing Files](https://thangs.com/designer/MultiBuild/3d-model/Rails%20-%20STEP%20Remixing%20Files-1145206) |

The slots are 25 mm apart: one Multiboard grid unit. The Lite Rail negative is a channel with a closed top end. Cut it into the back of an accessory. The accessory then slides down onto a vertical line of Lite Fix-Points (the previous name is Lite Multipoints) on a tile. The top Fix-Point stops at the closed end and holds the weight.

MultiBuild lists all the remix packages at [multibuild.io/parts/remixing-files](https://multibuild.io/parts/remixing-files). To use a package that part-grimoire does not know, add an interface for it: see the next section.

The [roll holder example](../examples/roll-holder/README.md) cuts a 3-slot Lite Rail into the back of a bracket.

## Add your own interface

An interface has these fields:

| Field | Default | Meaning |
| --- | --- | --- |
| `name` | | The name for `Interface.find`, for example `"mine.dovetail"` |
| `folder` | | The folder of the files: relative to the remix library, or absolute |
| `positive`, `negative` | `.None` | The file of the positive and of the negative: `.Some(grimoire.Remix { file: "…" })` |
| `title` | `""` | A short description |
| `pitch` | `25.0` | The distance between two slots, in mm |
| `slots` | `1` | The number of slots in each file |
| `grow` | `.Repeat` | How to make more slots. `.Repeat` adds a copy of the file for each slot. `.Trim` cuts a long file to the slots that you ask for. |
| `up` | `(0.0, 1.0, 0.0)` | The direction in the files in which the mate slides out |
| `source` | `""` | The URL where users download the files |
| `package` | `""` | The name of the download at the source |
| `license` | `""` | The license of the files |

A `grimoire.Remix` gives the data of one file. Its fields `slots`, `grow`, and `face` are necessary only if they are not the same as in the interface. For example, the positive of the Lite Rail has 2 slots and repeats. The negative of the Lite Rail has 10 slots, and `slots` cuts it.

### The frame of the files

part-grimoire uses this frame for each STEP file. Most remix files use it.

- z = 0 is the mating face.
- The positive is on the part below z = 0, and it goes up to +z. Its `face` is +z.
- The negative is cut into the part above z = 0. Its `face` is -z.
- +y is up: the direction in which the mate slides out.
- Slot 0 is at the origin. Slot k is at y = -k × `pitch`.

If your files use a different frame, set `up` in the interface and `face` in each `Remix`.

### In a TOML file

Put an `interfaces.toml` file in a folder of the remix library, next to the STEP files. Each table is one interface. The name is `<folder name>.<table name>`. The keys are the fields of the table above, and `grow` is `"repeat"` or `"trim"`. A relative `folder` is relative to the TOML file, so you do not have to give it.

```toml
# <remix library>/mine/interfaces.toml
[dovetail]
title = "My dovetail"
positive = "Dovetail - Positive.step"
pitch = 20
source = "https://example.com/dovetail"

[dovetail.negative]
file = "Dovetail - Negative.step"
slots = 8
grow = "trim"
```

`part-grimoire interfaces` also lists these interfaces.

### In the incantation

A chapter can make its own interface. It can use only files of the remix library, and it does not go into the list of `part-grimoire interfaces`:

```rust
priv fn dovetail() -> grimoire.Interface {
    grimoire.Interface {
        name: "mine.dovetail", folder: "mine", pitch: 20.0,
        negative: .Some(grimoire.Remix { file: "Dovetail - Negative.step", slots: .Some(8), grow: .Some(.Trim) }),
    }
}
```

### Share an interface

Share the definition, not the STEP files: the code or the `interfaces.toml` file. Give the `source` URL, so that each user can download the files from the owner.
