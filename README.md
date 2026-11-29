# part-grimoire

part-grimoire is a grimoire for 3D-printable parts. You write a **chapter**: a **rubric** (the config file) and an **incantation** (the Python source). Then you **cast** it. The cast writes a **page** for each aspect of the part. It seals each page into a **spell** (a zip file):

- an STL and a STEP file for each **talisman** (printed piece)
- a **glyph** (a DXF outline) of each talisman
- the **bound form** (the assembled part) as STL, 3MF, and STEP, with one named, coloured solid for each item
- the **sigil** (thumbnail) and an **illumination** (picture) of each talisman
- an exploded view of each **rite** (assembly step), and **the unveiling** (an exploded view of all the rites)
- the **manifestation**: a Bambu Studio print project and a sliced plate, with the print time and the filament weight
- the **reagents** (the bill of materials) as CSV, JSON, and Markdown
- the page text (a README) and the **colophon** (the build record)

part-grimoire operates in the terminal, one stage after the other. It is a terminal version of the model build pipeline of ExoWorks. It has no cloud, no database, and no cache server.

## Glossary

| Term | Meaning | In part-grimoire |
| --- | --- | --- |
| Grimoire | A book of magic | This tool, and your collection of chapters |
| Chapter | A section of a book | The folder of one part: the rubric and the incantation |
| Rubric | The instructions in a manuscript, written in red ink | `rubric.toml`: the config file of the chapter |
| Incantation | The words of a spell | The Python source that makes the solids |
| Aspect | One of the forms of a thing | A variant: one value for each axis in `[aspects]` |
| Talisman | An object that a ritual makes | A printed piece |
| Reagent | A material that a spell uses | A hardware item, or a line of the bill of materials |
| Ritual | The full procedure of a spell | The assembly: all the items in their places |
| Rite | One part of a ritual | One assembly step |
| Phantom | A thing that shows but is not there | An item that shows in the pictures but is not in the reagent list |
| Bound form | The result of the binding | The assembled part |
| Tincture | A colour, in heraldry and alchemy | The colour of a talisman or a reagent |
| Materia | The materials of the work | The filament density and price |
| Scrying | The view of things in a mirror | The camera, the picture sizes, and the renderer |
| Sigil | The symbol of a spirit | The thumbnail |
| Illumination | A picture in a manuscript | A picture of a talisman |
| The unveiling | The moment when all is shown | The exploded view of all the rites |
| Familiar | A spirit that helps a magician | Bambu Studio |
| Lore | The knowledge of the familiar | The Bambu Studio profiles |
| Manifestation | The spell made real | The print files from the familiar |
| Page | A leaf of the grimoire | The output folder of one aspect |
| Spell | The finished work | The zip file of a page |
| Seal | The wax seal on a document | The digest of the inputs |
| Colophon | The record at the end of a book: who made it, and how | `colophon.json` |
| Glyph | A drawn magic symbol | The DXF outline of a talisman: layer `SHADOW` (the outline from above) and layer `BED` (the first printed layer) |

## Install

Start the installer:

```bash
./install.sh
```

The installer does these steps:

1. It installs the system packages: Python, git, the OpenGL and EGL libraries, Xvfb, and the cairo headers. It uses `apt`, `dnf`, `pacman`, or `zypper`, and `sudo` prompts you for your password.
2. It makes a Python environment in `~/.local/share/part-grimoire/venv` and installs part-grimoire with its Python packages: badcad, manifold3d, OCP, numpy, scipy, shapely, Pillow, moderngl, matplotlib, ezdxf, and pycairo.
3. It puts the `part-grimoire` command in `~/.local/bin`.
4. It installs the familiar (Bambu Studio). If Docker is on the computer, it gets the image `ghcr.io/spikeon/bambu-studio-mcp:latest`. If not, it installs `com.bambulab.BambuStudio` from Flathub.
5. It starts `part-grimoire augur`, which checks each dependency.

Installer options:

| Option | Effect |
| --- | --- |
| `--familiar docker` | Use the Docker image of Bambu Studio. Install Docker if it is missing. |
| `--familiar flatpak` | Use Bambu Studio from Flathub. Install Flatpak if it is missing. |
| `--familiar skip` | Do not install Bambu Studio. The casts make no manifestation. |
| `--no-system` | Do not install system packages. |
| `--dev` | Make an editable install with the test tools. |
| `--uninstall` | Remove the environment, the command link, and the settings. |

To use a Bambu Studio that is on the computer before the install, write `~/.config/part-grimoire/settings.toml`:

```toml
[familiar]
backend = "native"
command = "/opt/bambu-studio/bambu-studio"
profiles = "/opt/bambu-studio/resources/profiles"
```

## Quick start

```bash
part-grimoire inscribe my-part
```

```bash
part-grimoire cast my-part
```

The page is in `my-part/pages/my-part/`, and the spell is `my-part/pages/my-part.spell.zip`. Open `README.md` in the page.

## Commands

| Command | Effect |
| --- | --- |
| `part-grimoire cast [chapter]` | Cast the spell: make the page and the spell of each aspect. |
| `part-grimoire scry [chapter]` | Read the chapter. Show the talismans, the rites, and the reagent cost. Write nothing. |
| `part-grimoire inscribe <folder>` | Make a chapter with an example part. |
| `part-grimoire augur` | Read the signs: check that all the dependencies are installed. |
| `part-grimoire lore <machine\|process\|filament> [--printer P]` | List the Bambu Studio profiles. |

Options of `cast`:

| Option | Effect |
| --- | --- |
| `-o, --out DIR` | Write the pages to DIR, not to `<chapter>/pages`. |
| `-f, --force` | Cast again, also if the seal did not change. |
| `--aspect AXIS=VALUE` | Cast only the aspects with this value. You can give this option more than one time. |
| `--renderer auto\|gl\|soft` | `gl` uses headless OpenGL. `soft` uses only the CPU and is slow. `auto` uses `gl` if it can. |
| `--allow-mesh` | Skip the STEP file of a solid that is not exact, and show a warning. |
| `--no-manifest` | Do not call the familiar. |

If the seal did not change, `cast` does not cast the page again. The seal is the digest of the rubric and of all the `.py` files in the chapter. A cast writes to a temporary folder. It replaces the page only at the end. Thus, if a cast stops with an error, the previous page stays.

## The chapter

A chapter is a folder with `rubric.toml` (or `rubric.json`) and one or more Python files.

### The rubric

```toml
[chapter]
name = "cable-clip"            # the page name and the file names
title = "Cable Clip"           # the name in the page text
version = "2.1"
description = "A clip that holds one cable under a desk."
incantation = "clip.py"        # the Python file with talismans() and ritual()
engine = "occt"                # occt: exact solids and STEP files; manifold: meshes only

[aspects]                      # optional: one page for each combination
cable = [4, 6, 8]

[tinctures]                    # the colour of each talisman
default = "#8f9296"
latch = "#d2691e"

[reagents."M3x12 screw"]       # a hardware item: its kind, its sizes, and its price
kind = "screw"
d = 3
length = 12
price = 7.49
pack = 100
url = "https://example.com/m3-screws"

[reagents.latch]               # a talisman can have a price too
price = 0.35

[rites.latch]                  # the words of a rite
title = "Attach the latch"
text = "Put the latch on the base. Install the screw."

[materia]
density = 1.24                 # g/cm³, for the filament weight
price_per_kg = 20.0            # the price of a talisman that has no price in [reagents]

[scrying]
camera = [-50, 30]             # azimuth and elevation, in degrees
size = 1200                    # pixels, exploded views
sigil_size = 600               # pixels, sigil and illuminations
explode = 20                   # mm; if you do not set it, it is 35 % of the part size
background = "transparent"     # or a colour such as "#ffffff"

[manifestation]
enabled = true
printer = "Bambu Lab P1S 0.4 nozzle"
process = "0.20mm Standard @BBL X1C"
filament = "Bambu PLA Basic @BBL X1C"
tincture = "#8f9296"
slice = true                   # also make the sliced plate
```

If a process or filament profile does not fit the printer, part-grimoire uses the same profile for that printer. `part-grimoire lore process --printer "Bambu Lab A1"` lists the profiles that fit.

### Reagent kinds

Each kind has its seat at the origin and its axis along +z. The axis points out of the part.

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

Add `tincture = "#rrggbb"` to change the colour of a reagent. For a shape that is not in the table, give the solid in the incantation: `r.reagent("Bracket", at=..., solid=my_solid)`.

### The incantation

The incantation is a badcad script. It must have the function `talismans()`. It can also have the function `ritual()`. Each function gets the aspect values as keyword arguments. The incantation can import other Python files from the chapter.

```python
from badcad import cube, cylinder

from partgrimoire import Ritual


def talismans(cable):
    return {"base": base(), "latch": latch(cable)}


def ritual(talismans, cable):
    r = Ritual()
    r.rite("magnet", camera=(-35, -30))
    r.rite("latch")
    r.talisman("base", talismans["base"])
    r.reagent("6x3 magnet", at=(0, 0, 0), axis=(0, 0, -1), rite="magnet", explode=2.5)
    r.talisman("latch", talismans["latch"], rite="latch", explode=0.8)
    r.reagent("M3x12 screw", at=(-9, 0, 20), axis=(0, 0, 1), rite="latch", explode=2.0)
    return r
```

`talismans()` gives a dict of name to Solid, or one Solid. Each talisman gets an STL, a STEP file, a glyph, an illumination, and a reagent line.

The `Ritual` methods:

| Method | Effect |
| --- | --- |
| `rite(key, title="", text="", camera=None)` | Add a rite. The rites show in the order that you add them. |
| `talisman(name, solid, rite=None, direction=(0, 0, 1), explode=1.0, tincture=None, phantom=False)` | Add a talisman in its bound position. |
| `reagent(name, at, axis=(0, 0, 1), rite=None, explode=1.0, direction=None, spin=0, solid=None, tincture=None, phantom=False)` | Add a reagent with its seat at `at` and its +z along `axis`. |

An item with no rite is there from the start. The exploded view of a rite shows the items of that rite and of the rites before it. The items of that rite move out along their direction by `explode` × the explode distance. A dash-dot line connects each reagent to its seat. A phantom item (`phantom=True`) shows in the pictures, but it is not in the reagent list.

If the incantation has no `ritual()`, the ritual is all the talismans in their positions, with no rites.

## The glyphs

The glyph of a talisman is a DXF file in millimetres, in the x-y frame of the talisman. It has two layers of closed polylines:

| Layer | Contents |
| --- | --- |
| `SHADOW` | The outline of the talisman seen from above (+z): all the material, at all heights |
| `BED` | The cut 0.05 mm above the bottom of the talisman: the shape of the first printed layer |

Use the glyphs for laser templates, drill templates, or a check of the bed contact area.

## The page

```
pages/
├── cable-clip--cable-8.spell.zip     the spell: the page as one zip file
└── cable-clip--cable-8/              the page
    ├── README.md                     the page text
    ├── colophon.json                 the seal, warnings, slice data, file checksums
    ├── reagents.csv  reagents.json  reagents.md
    ├── talismans/       base.stl  base.step  latch.stl  latch.step
    ├── glyphs/          base.dxf  latch.dxf
    ├── ritual/          cable-clip.stl  cable-clip.3mf  cable-clip.step
    ├── illuminations/   sigil.png  unveiling.png
    │   ├── talismans/   base.png  latch.png
    │   └── rites/       01-magnet.png  02-latch.png
    └── manifestation/   cable-clip.3mf  cable-clip.gcode.3mf
```

## Examples

- `examples/demo`: a box with a cap and four screws (`part-grimoire inscribe` makes the same chapter).
- `examples/cable-clip`: three aspects, two rites, a magnet, and a helper module.

## Tests

```bash
./install.sh --dev
```

```bash
~/.local/share/part-grimoire/venv/bin/python -m pytest
```

The tests use only the fixture chapter in `tests/fixtures`. They do not start the familiar.
