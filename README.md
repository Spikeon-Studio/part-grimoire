# part-grimoire

part-grimoire builds a 3D-printable part from a config file and Python sources. It operates in the terminal, one step after the other, and writes one folder for each part:

- an STL and a STEP file for each printed piece
- the assembled part as STL, 3MF, and STEP (one named, coloured solid for each item)
- a thumbnail, a picture of each piece, and an exploded view of each assembly step
- a Bambu Studio print project and a sliced plate, with the print time and the filament weight
- a bill of materials (BOM) as CSV, JSON, and Markdown
- a README with the specifications, the pieces, the BOM, and the assembly steps

part-grimoire is a terminal version of the model build pipeline of ExoWorks. part-grimoire has no cloud, no database, and no cache server.

## Install

Start the installer:

```bash
./install.sh
```

The installer does these steps:

1. It installs the system packages: Python, git, the OpenGL and EGL libraries, Xvfb, and the cairo headers. It uses `apt`, `dnf`, `pacman`, or `zypper`, and `sudo` prompts you for your password.
2. It makes a Python environment in `~/.local/share/part-grimoire/venv` and installs part-grimoire with its Python packages: badcad, manifold3d, OCP, numpy, scipy, shapely, Pillow, moderngl, matplotlib, and pycairo.
3. It puts the `part-grimoire` command in `~/.local/bin`.
4. It installs Bambu Studio. If Docker is on the computer, it gets the image `ghcr.io/spikeon/bambu-studio-mcp:latest`. If not, it installs `com.bambulab.BambuStudio` from Flathub.
5. It starts `part-grimoire doctor`, which checks each dependency.

Installer options:

| Option | Effect |
| --- | --- |
| `--bambu docker` | Use the Docker image of Bambu Studio. Install Docker if it is missing. |
| `--bambu flatpak` | Use Bambu Studio from Flathub. Install Flatpak if it is missing. |
| `--bambu skip` | Do not install Bambu Studio. The builds make no print files. |
| `--no-system` | Do not install system packages. |
| `--dev` | Make an editable install with the test tools. |
| `--uninstall` | Remove the environment, the command link, and the settings. |

To use a Bambu Studio that is on the computer before the install, write `~/.config/part-grimoire/settings.toml`:

```toml
[bambu]
backend = "native"
command = "/opt/bambu-studio/bambu-studio"
profiles = "/opt/bambu-studio/resources/profiles"
```

## Quick start

```bash
part-grimoire new my-part
```

```bash
part-grimoire build my-part
```

The output is in `my-part/build/my-part/`. Open `README.md` in that folder.

## Commands

| Command | Effect |
| --- | --- |
| `part-grimoire build [project]` | Build all the files of each variant. |
| `part-grimoire check [project]` | Load the config and the source. Show the pieces, the steps, and the BOM total. |
| `part-grimoire new <folder>` | Make a project with an example part. |
| `part-grimoire doctor` | Check that all the dependencies are installed. |
| `part-grimoire profiles <machine\|process\|filament> [--printer P]` | List the Bambu Studio profiles. |

Options of `build`:

| Option | Effect |
| --- | --- |
| `-o, --out DIR` | Write the output to DIR, not to `<project>/build`. |
| `-f, --force` | Build again, also if the inputs did not change. |
| `--variant AXIS=VALUE` | Build only the variants with this value. You can give this option more than one time. |
| `--renderer auto\|gl\|soft` | `gl` uses headless OpenGL. `soft` uses only the CPU and is slow. `auto` uses `gl` if it can. |
| `--allow-mesh` | Skip the STEP file of a solid that is not exact, and show a warning. |
| `--no-print` | Do not make the Bambu Studio files. |

If the inputs did not change, `build` does not build the part again. The inputs are the config file and all the `.py` files in the project folder. The digest of the inputs is in `manifest.json`. A build writes to a temporary folder. It replaces the output folder only at the end. Thus, if a build stops with an error, the previous output stays.

## The project

A project is a folder with `part.toml` (or `part.json`) and one or more Python files.

### The config file

```toml
[part]
name = "cable-clip"            # the folder name and the file names
title = "Cable Clip"           # the name in the documentation
version = "2.1"
description = "A clip that holds one cable under a desk."
source = "clip.py"             # the Python file with pieces() and assembly()
engine = "occt"                # occt: exact solids and STEP files; manifold: meshes only

[variants]                     # optional: one build for each combination
cable = [4, 6, 8]

[colors]                       # the colour of each piece
default = "#8f9296"
latch = "#d2691e"

[hardware."M3x12 screw"]       # a hardware item that the assembly uses
kind = "screw"
d = 3
length = 12

[bom."M3x12 screw"]            # the price of an item, for the BOM
price = 7.49
pack = 100
url = "https://example.com/m3-screws"

[steps.latch]                  # the text of an assembly step
title = "Attach the latch"
text = "Put the latch on the base. Install the screw."

[material]
density = 1.24                 # g/cm³, for the filament weight
price_per_kg = 20.0            # the price of a printed piece that has no [bom] price

[views]
camera = [-50, 30]             # azimuth and elevation, in degrees
size = 1200                    # pixels, exploded views
thumb_size = 600               # pixels, thumbnail and piece pictures
explode = 20                   # mm; if you do not set it, it is 35 % of the part size
background = "transparent"     # or a colour such as "#ffffff"

[print]
enabled = true
printer = "Bambu Lab P1S 0.4 nozzle"
process = "0.20mm Standard @BBL X1C"
filament = "Bambu PLA Basic @BBL X1C"
color = "#8f9296"
slice = true                   # also make the sliced plate
```

If a process or filament profile does not fit the printer, part-grimoire uses the same profile for that printer. `part-grimoire profiles process --printer "Bambu Lab A1"` lists the profiles that fit.

### Hardware types

Each type (`kind`) has its seat at the origin and its axis along +z. The axis points out of the part.

| `kind` | Sizes (mm) | Shape |
| --- | --- | --- |
| `screw` | `d`, `length`, `head_d`, `head_h` | Socket head above the seat, shank below |
| `bolt` | `d`, `length`, `s`, `head_h` | Hex head above the seat, shank below |
| `nut` | `d`, `s`, `h` | Below the seat |
| `insert` | `d`, `length`, `bore` | Heat-set insert, below the seat |
| `washer` | `d`, `od`, `t` | Below the seat |
| `magnet` | `d`, `h` | Below the seat |
| `rod` | `d`, `length` | Below the seat |
| `pad` | `d`, `t` | Above the seat |

Add `color = "#rrggbb"` to change the colour of an item. For a shape that is not in the table, give the solid in the source: `a.hardware("Bracket", at=..., solid=my_solid)`.

### The source

The source is a badcad script. It must have the function `pieces()`. It can also have the function `assembly()`. Each function gets the variant values as keyword arguments. The source can import other Python files from the project folder.

```python
from badcad import cube, cylinder

from partgrimoire import Assembly


def pieces(cable):
    return {"base": base(), "latch": latch(cable)}


def assembly(pieces, cable):
    a = Assembly()
    a.step("magnet", camera=(-35, -30))
    a.step("latch")
    a.piece("base", pieces["base"])
    a.hardware("6x3 magnet", at=(0, 0, 0), axis=(0, 0, -1), step="magnet", explode=2.5)
    a.piece("latch", pieces["latch"], step="latch", explode=0.8)
    a.hardware("M3x12 screw", at=(-9, 0, 20), axis=(0, 0, 1), step="latch", explode=2.0)
    return a
```

`pieces()` gives a dict of name to Solid, or one Solid. Each piece is a printed piece: it gets an STL, a STEP file, a picture, and a BOM line.

The `Assembly` methods:

| Method | Effect |
| --- | --- |
| `step(key, title="", text="", camera=None)` | Add an assembly step. The steps show in the order that you add them. |
| `piece(name, solid, step=None, direction=(0, 0, 1), explode=1.0, color=None, context=False)` | Add a printed piece in its assembled position. |
| `hardware(name, at, axis=(0, 0, 1), step=None, explode=1.0, direction=None, spin=0, solid=None, color=None, context=False)` | Add a hardware item with its seat at `at` and its +z along `axis`. |

An item with no step is there from the start. The exploded view of a step shows the items of that step and of the steps before it. The items of that step move out along their direction by `explode` × the explode distance. A dash-dot line connects each hardware item to its seat. An item with `context=True` shows in the pictures, but it is not in the BOM.

If the source has no `assembly()`, the assembly is all the pieces in their positions, with no steps.

## The output folder

```
build/cable-clip--cable-8/
├── README.md                     documentation
├── manifest.json                 input digest, warnings, slice data, file checksums
├── bom.csv  bom.json  bom.md
├── pieces/        base.stl  base.step  latch.stl  latch.step
├── assembly/      cable-clip.stl  cable-clip.3mf  cable-clip.step
├── images/        thumbnail.png  exploded-overview.png
│   ├── pieces/    base.png  latch.png
│   └── exploded/  01-magnet.png  02-latch.png
└── print/         cable-clip.3mf  cable-clip.gcode.3mf
```

## Examples

- `examples/demo`: a box with a cap and four screws (`part-grimoire new` makes the same project).
- `examples/cable-clip`: three variants, two steps, a magnet, and a helper module.

## Tests

```bash
./install.sh --dev
```

```bash
~/.local/share/part-grimoire/venv/bin/python -m pytest
```

The tests use only the fixture data in `tests/fixtures`. They do not start Bambu Studio.
