<p align="center"><img src="docs/assets/banner.png" alt="part-grimoire: a terminal tool to materialize CAD from code grimoires" width="100%"></p>

# part-grimoire

[![Test](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/test.yml/badge.svg)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/test.yml)

part-grimoire turns a part, written as a config file and Python CAD code, into a folder with everything to make it. It operates in the terminal, on your own computer, one stage after the other.

You write a **chapter**: a **rubric** (`rubric.toml`) and an **incantation** (a [badcad](https://github.com/spikeon/badcad) Python file). Then you **cast** it. The cast writes a **page** for each aspect (variant) of the part. It seals each page into a **spell** (a zip file). A page has:

- an STL and a STEP file for each **talisman** (printed piece)
- a **glyph** (a DXF outline) of each talisman
- the **bound form** (the assembled part) as STL, 3MF, and STEP, with one named, coloured solid for each item
- the **sigil** (thumbnail) and an **illumination** (picture) of each talisman
- an exploded view of each **rite** (assembly step), and **the unveiling** (an exploded view of all the rites)
- the **manifestation**: a Bambu Studio print project and a sliced plate, with the print time and the filament weight
- the **reagents** (the bill of materials) as CSV, JSON, and Markdown
- the page text (a README) and the **colophon** (the build record)

The [glossary](docs/glossary.md) gives the plain meaning of each term. part-grimoire is a terminal version of the model build pipeline of ExoWorks.

## Install

```bash
git clone https://github.com/Spikeon-Studio/part-grimoire.git
```

```bash
cd part-grimoire && ./install.sh
```

The installer installs:

1. The system packages: Python, git, the OpenGL and EGL libraries, Xvfb, and the cairo headers. It uses `apt`, `dnf`, `pacman`, or `zypper`, and `sudo` prompts you for your password.
2. A Python environment in `~/.local/share/part-grimoire/venv` with badcad, build123d, manifold3d, OCP, numpy, scipy, shapely, Pillow, moderngl, matplotlib, ezdxf, and pycairo.
3. The `part-grimoire` command in `~/.local/bin`.
4. The familiar (Bambu Studio): the Docker image `ghcr.io/spikeon/bambu-studio-mcp:latest` if Docker is on the computer, else `com.bambulab.BambuStudio` from Flathub.

Then it starts `part-grimoire augur`, which checks each dependency.

| Installer option | Effect |
| --- | --- |
| `--familiar docker` | Use the Docker image of Bambu Studio. Install Docker if it is missing. |
| `--familiar flatpak` | Use Bambu Studio from Flathub. Install Flatpak if it is missing. |
| `--familiar skip` | Do not install Bambu Studio. The casts make no manifestation. |
| `--no-system` | Do not install system packages. |
| `--dev` | Make an editable install with the test tools. |
| `--uninstall` | Remove the environment, the command link, and the settings. |

## Quick start

```bash
part-grimoire inscribe my-box
```

```bash
part-grimoire cast my-box
```

The page is in `my-box/pages/my-box/`, and the spell is `my-box/pages/my-box.spell.zip`. To find and store a good camera for each picture:

```bash
part-grimoire divine my-box
```

## Commands

| Command | Effect |
| --- | --- |
| `part-grimoire cast [chapter]` | Cast the spell: make the page and the spell of each aspect. |
| `part-grimoire divine [chapter]` | Find the cameras of the views and store them in `visions.toml`. `--jev` lets Jev find. |
| `part-grimoire scry [chapter]` | Read the chapter. Show the talismans, the rites, and the reagent cost. Write nothing. |
| `part-grimoire inscribe <folder>` | Make a chapter with an example part. |
| `part-grimoire augur` | Check that the computer has all the dependencies. |
| `part-grimoire lore <machine\|process\|filament>` | List the Bambu Studio profiles. |

The [command reference](docs/cli.md) gives all the options.

## A chapter

`rubric.toml`:

```toml
[chapter]
name = "cable-clip"
title = "Cable Clip"
version = "2.1"
incantation = "clip.py"

[aspects]
cable = [4, 6, 8]

[tinctures]
latch = "#d2691e"

[reagents."M3x12 screw"]
kind = "screw"
d = 3
length = 12
price = 7.49
pack = 100

[rites.latch]
title = "Attach the latch"
text = "Put the latch on the base. Install the screw."
camera = [-35, 15]

[manifestation]
printer = "Bambu Lab P1S 0.4 nozzle"
```

`clip.py`:

```python
from partgrimoire import Ritual


def talismans(cable):
    return {"base": base(), "latch": latch(cable)}


def ritual(talismans, cable):
    r = Ritual()
    r.rite("latch")
    r.talisman("base", talismans["base"])
    r.talisman("latch", talismans["latch"], rite="latch", explode=0.8)
    r.reagent("M3x12 screw", at=(-9, 0, 6 + cable + 4.8), axis=(0, 0, 1), rite="latch", explode=2.0)
    return r
```

The full example is in [`examples/cable-clip`](examples/cable-clip).

## Cameras

Each picture can store its own camera (`camera`, `zoom`, `center`) in the rubric. `part-grimoire divine` finds cameras that show the items best, and stores them in `visions.toml`. With `--jev`, the Jev decision model finds from the best cameras. Jev is optional, and a stored camera always wins. See [Scrying and cameras](docs/scrying.md).

## Documentation

| Page | Contents |
| --- | --- |
| [Get started](docs/getting-started.md) | Install, inscribe, scry, cast, and divine |
| [The incantation](docs/incantation.md) | `talismans()`, `ritual()`, and the `Ritual` methods |
| [Scrying and cameras](docs/scrying.md) | The pictures, the stored cameras, `divine`, and Jev |
| [Reagents](docs/reagents.md) | Hardware items, prices, and the reagent list |
| [The familiar](docs/familiar.md) | Bambu Studio: backends, profiles, and print settings |
| [The page](docs/page.md) | The outputs, the glyphs, the colophon, and the seal |
| [Rubric reference](docs/rubric.md) | Each table and key, with its type and default |
| [Command reference](docs/cli.md) | All commands and options |
| [Glossary](docs/glossary.md) | The grimoire terms |
| [Troubleshooting](docs/troubleshooting.md) | Errors and their causes |

## Tests

```bash
./install.sh --dev
```

```bash
~/.local/share/part-grimoire/venv/bin/python -m pytest
```

The tests use only the fixture chapter in `tests/fixtures`. They do not start the familiar or Jev. GitHub Actions does the tests on Python 3.12 and 3.14 for each push to `main` and each pull request.
