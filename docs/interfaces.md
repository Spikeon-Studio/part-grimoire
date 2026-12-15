<h1><img src="assets/headers/interfaces.png" alt="Interfaces" width="100%"></h1>

An interface is a connection shape from a STEP file: for example the rail of a [Multiboard](https://multibuild.io) accessory. An interface has a positive, a negative, or the two. The positive is the shape that you add to a part. The negative is the shape that you cut from a part. Each interface is a small plugin. part-grimoire has the Multiboard rails. You can add your own interfaces in Python or in a TOML file.

| Module | Contents |
| --- | --- |
| `partgrimoire.interfaces` | `Interface`, `Remix`, `get()`, `register()`, `load_toml()`, and the remix library |
| `partgrimoire.multiboard` | The Multiboard interfaces |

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

```python
from partgrimoire import interfaces

rail = interfaces.get("multiboard.lite_rail")
body = rail.cut(body, at=(0, 13, 78), face=(-1, 0, 0), up=(0, 0, 1), slots=3, run=16.5)
```

| Method | Returns |
| --- | --- |
| `cut(body, at, face, up, slots, run)` | `body` with the negative cut out |
| `add(body, at, face, up, slots, run)` | `body` with the positive added |
| `solid(role, at, face, up, slots, run)` | The positive or the negative (`role`), turned and moved into the part |
| `shape(role, slots, run)` | The shape in the frame of the file |
| `missing()` | The paths of the files that are not in the library |

The arguments:

| Argument | Meaning |
| --- | --- |
| `at` | The point of slot 0 on the mating face of the part |
| `face` | The direction out of the part, through the mating face. For a negative, this is the direction from the part to its mate. |
| `up` | The direction in which the mate slides out. It must be perpendicular to `face`. |
| `slots` | The number of slots. `None` gives the file as it is. |
| `run` | Only for a file that grows by `trim`: the length to keep after the last slot, in mm. Use it to let a channel go out at an edge of the part. |

Give `face` and `up` together. If you do not give them, the shape keeps the frame of the file and only moves to `at`.

The shapes stay exact on the `occt` engine, so the cast can write STEP files of the part.

## The Multiboard interfaces

| Name | Positive | Negative | Package |
| --- | --- | --- | --- |
| `multiboard.lite_rail` | `Lite Rail - Positive.step`, 2 slots | `Lite Rail - Negative.step`, 10 slots, trims to fewer | [Rails - STEP Remixing Files](https://thangs.com/designer/MultiBuild/3d-model/Rails%20-%20STEP%20Remixing%20Files-1145206) |
| `multiboard.rail` | `Rail - Positive.step`, 2 slots | `Rail Slot - Negative.step`, 2 slots | [Rails - STEP Remixing Files](https://thangs.com/designer/MultiBuild/3d-model/Rails%20-%20STEP%20Remixing%20Files-1145206) |

The slots are 25 mm apart: one Multiboard grid unit. The Lite Rail negative is a channel with a closed top end. Cut it into the back of an accessory. The accessory then slides down onto a vertical line of Lite Fix-Points (the previous name is Lite Multipoints) on a tile. The top Fix-Point stops at the closed end and holds the weight.

MultiBuild lists all the remix packages at [multibuild.io/parts/remixing-files](https://multibuild.io/parts/remixing-files). To use a package that part-grimoire does not know, add an interface for it: see the next section.

The [roll holder example](../examples/roll-holder/README.md) cuts a 3-slot Lite Rail into the back of a bracket.

## Add your own interface

An interface has these data:

| Field | Default | Meaning |
| --- | --- | --- |
| `name` | | The name for `get()`, for example `"mine.dovetail"` |
| `folder` | | The folder of the files: relative to the remix library, or absolute |
| `positive` | `None` | The file of the positive: a file name, or a `Remix` |
| `negative` | `None` | The file of the negative: a file name, or a `Remix` |
| `title` | `""` | A short description |
| `pitch` | `25.0` | The distance between two slots, in mm |
| `slots` | `1` | The number of slots in each file |
| `grow` | `"repeat"` | How to make more slots: `"repeat"` adds a copy of the file for each slot. `"trim"` cuts a long file to the slots that you ask for. |
| `up` | `(0, 1, 0)` | The slide-out direction in the files |
| `source` | `""` | The URL where users download the files |
| `package` | `""` | The name of the download at the source |
| `license` | `""` | The license of the files |

A `Remix` gives the data of one file when it is not the same as the default of the interface: `Remix(file, slots=None, grow=None, face=None)`. For example, the Lite Rail positive has 2 slots and grows by `repeat`. The Lite Rail negative has 10 slots and grows by `trim`.

### The frame of the files

part-grimoire uses this frame for each STEP file. Most remix files use it.

- z = 0 is the mating face.
- The positive is on the part below z = 0, and it goes up to +z. Its `face` is +z.
- The negative is cut into the part above z = 0. Its `face` is -z.
- +y is up: the direction in which the mate slides out.
- Slot 0 is at the origin. Slot k is at y = -k × `pitch`.

If your files use a different frame, set `up` in the interface and `face` in each `Remix`.

### In Python

Register the interface before you use it, for example at the top of the incantation:

```python
from partgrimoire.interfaces import Interface, Remix, get, register

register(Interface(
    name="mine.dovetail", folder="mine", title="My dovetail",
    positive="Dovetail - Positive.step",
    negative=Remix("Dovetail - Negative.step", slots=8, grow="trim"),
    pitch=20, source="https://example.com/dovetail",
))
dovetail = get("mine.dovetail")
```

A second interface with the same name is an error. Give `replace=True` to change an interface on purpose.

### In a TOML file

Put an `interfaces.toml` file in a folder of the remix library, next to the STEP files. Each table is one interface. The name is `<folder name>.<table name>`. A relative `folder` is relative to the TOML file, so you do not have to give it.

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

part-grimoire reads all the `interfaces.toml` files the first time that an incantation calls `get()`. `part-grimoire interfaces` also lists them. To read a TOML file in a different folder, call `interfaces.load_toml(path)`.

### Share an interface

Share the definition, not the STEP files: the Python code or the `interfaces.toml` file. Give the `source` URL, so that each user can download the files from the owner.
