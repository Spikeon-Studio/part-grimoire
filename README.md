<p align="center"><img src="https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/main/docs/assets/banner.png" alt="part-grimoire: a terminal tool to materialize CAD from code grimoires" width="100%"></p>

# part-grimoire

[![Test](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/test.yml/badge.svg)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/test.yml)
[![PyPI](https://img.shields.io/pypi/v/part-grimoire)](https://pypi.org/project/part-grimoire/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/Spikeon-Studio/part-grimoire/blob/main/LICENSE)

**Write a part in Python. Cast it. Get the print files, the assembly instructions, and the bill of materials.**

These pictures and the page text below come from one cast of the [cable clip example](https://github.com/Spikeon-Studio/part-grimoire/blob/main/examples/cable-clip/README.md). The chapter is 56 lines of Python and 61 lines of TOML. Nobody drew or edited the output.

<table>
<tr>
<td align="center"><img src="https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/main/examples/cable-clip/output/images/thumbnail.png" width="200" alt="The assembled cable clip"><br><sub>Thumbnail</sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/main/examples/cable-clip/output/images/steps/01-magnet.png" width="160" alt="Step 1: the magnet goes into the bottom of the base"><br><sub>Step 1: Install the magnet</sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/main/examples/cable-clip/output/images/steps/02-latch.png" width="150" alt="Step 2: the latch and the screw go on the base"><br><sub>Step 2: Attach the latch</sub></td>
<td align="center"><img src="https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/main/examples/cable-clip/output/images/exploded.png" width="95" alt="Exploded view: all the items"><br><sub>Exploded view</sub></td>
</tr>
</table>

The cast also writes the instructions. This is part of the page text that it wrote:

> **Specifications**
>
> | Property | Value |
> | --- | --- |
> | Overall size | 26.0 × 14.0 × 19.8 mm |
> | Print time (Bambu Lab P1S 0.4 nozzle) | 0 h 14 min |
> | Filament from the slicer | 4.0 g |
> | Cost of the parts | $0.42 |
>
> **Bill of materials**
>
> | Item | Type | Qty | Used in | Unit | Cost |
> | --- | --- | --: | --- | --: | --: |
> | base | printed, 2.6 g | 1 | start | $0.06 | $0.06 |
> | latch | printed, 4.2 g | 1 | latch | $0.09 | $0.09 |
> | 6x3 magnet | hardware | 1 | magnet | $0.20 | $0.20 |
> | M3x12 screw | hardware | 1 | latch | $0.07 | $0.07 |
> | **Total** | | | | | **$0.42** |
>
> **Step 1: Install the magnet**
>
> Push the magnet into the pocket in the bottom of the base. Use a drop of glue.
>
> You need: 1 × 6x3 magnet

Read [the full page](https://github.com/Spikeon-Studio/part-grimoire/blob/main/examples/cable-clip/output/README.md) as the cast wrote it. The [demo example](https://github.com/Spikeon-Studio/part-grimoire/blob/main/examples/demo/README.md) shows a smaller part. The [Mantis example](https://github.com/Spikeon-Studio/part-grimoire/blob/main/examples/mantis/README.md) shows a large part: the body wings of a guitar, with seven printed pieces, clip covers, and 2020 rails. The [roll holder example](https://github.com/Spikeon-Studio/part-grimoire/blob/main/examples/roll-holder/README.md) attaches to a Multiboard wall with a rail from the Multiboard remix files.

## What a cast makes

part-grimoire turns a part, written as a config file and Python CAD code, into a folder with everything to make it. It operates in the terminal, on your own computer, one stage after the other.

You write a **chapter**: a **rubric** (`rubric.toml`) and an **incantation** (a [badcad](https://github.com/spikeon/badcad) Python file). Then you **cast** it. The cast writes a **page** for each aspect (variant) of the part. It seals each page into a **spell** (a zip file). A page has:

- the page text (a README): the specifications, the reagent list, and one illustrated section for each assembly step
- an STL and a STEP file for each **talisman** (printed piece)
- a **glyph** (a DXF outline) of each talisman
- the **bound form** (the assembled part) as STL, 3MF, and STEP, with one named, coloured solid for each item
- the **sigil** (thumbnail) and an **illumination** (picture) of each talisman
- an exploded view of each **rite** (assembly step), and **the unveiling** (an exploded view of all the rites)
- the **manifestation**: a print project and a sliced plate from Bambu Studio or Anycubic Slicer Next (for Makeronline), with the print time and the filament weight
- the **reagents** (the bill of materials) as CSV, JSON, and Markdown
- the **guide**, if the rubric has a `[guide]` table: an assembly guide (PDF) with part numbers, warnings, wire tables, and figures
- the **colophon** (the build record)

If you change the part, cast it again. The pictures, the instructions, the costs, and the print time change with it.

The [glossary](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/glossary.md) gives the plain meaning of each term. part-grimoire is a terminal version of the model build pipeline of ExoWorks.

## Install

### With pip

```bash
pip install part-grimoire
```

For the MCP server for Claude, add the `mcp` extra: `pip install "part-grimoire[mcp]"`. The installer adds it.

pip installs part-grimoire and its Python packages. It does not install the system libraries or the familiar (Bambu Studio). Without the familiar, use `cast --no-manifest`. `part-grimoire augur` shows what is missing.

### With the installer

The installer installs everything, the familiar included:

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
| `--anycubic flatpak` | Also install Anycubic Slicer Next, the familiar for Anycubic printers and Makeronline. |
| `--no-system` | Do not install system packages. |
| `--dev` | Make an editable install with the test tools. |
| `--uninstall` | Remove the environment, the command link, and the settings. |

## Quick start

Make a chapter with the example part, a box with four heat-set inserts and four screws:

```bash
part-grimoire inscribe my-box
```

```text
inscribed my-box/rubric.toml and my-box/my-box.py
next: part-grimoire cast my-box
```

Cast it:

```bash
part-grimoire cast my-box
```

```text
My Box v1.0 → my-box/pages/my-box
[1/11] talismans — 2.2 s  base, cap
[2/11] ritual — 2.5 s  10 items, 2 rites
[3/11] STL and STEP of each talisman — 0.2 s
[4/11] glyphs (DXF outlines) — 0.7 s
[5/11] the bound form — 1.2 s
[6/11] sigil and illuminations — 0.6 s  scrying gl
[7/11] rites (exploded views) — 3.2 s  2 rites
[8/11] manifestation with the familiar (Bambu Studio) — 2.3 s  docker, 0 h 20 min, 12.1 g
[9/11] reagents (BOM) — 0.0 s  $1.15
[10/11] page text and colophon — 0.1 s
[11/11] the spell (zip of the page) — 0.2 s  my-box.zip
page: my-box/pages/my-box
spell: my-box/pages/my-box.zip
```

Open `my-box/pages/my-box/README.md` to read the instructions. These are the pictures in it:

<p align="center"><img src="https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/main/docs/assets/figures/my-box-pictures.png" alt="The pictures of the my-box page: the sigil, the rite of the inserts, the rite of the screws, and the unveiling" width="100%"></p>

To find and store a good camera for each picture:

```bash
part-grimoire divine my-box
```

[Get started](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/getting-started.md) goes through each step.

## Commands

| Command | Effect |
| --- | --- |
| `part-grimoire cast [chapter]` | Cast the spell: make the page and the spell of each aspect. |
| `part-grimoire divine [chapter]` | Find the cameras of the views and store them in `visions.toml`. `--jev` lets Jev find. |
| `part-grimoire gaze [chapter]` | Open the scrying glass: a window to find the camera and the explode distances of each view by hand. |
| `part-grimoire scry [chapter]` | Read the chapter. Show the talismans, the rites, and the reagent cost. Write nothing. |
| `part-grimoire inscribe <folder>` | Make a chapter with an example part. |
| `part-grimoire augur` | Check that the computer has all the dependencies. |
| `part-grimoire lore <machine\|process\|filament>` | List the Bambu Studio profiles. |
| `part-grimoire interfaces` | List the interface plugins, and the remix files that you must download. |

The [command reference](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/cli.md) gives all the options.

## A chapter

This is the chapter of the cable clip at the top of this page. Part of `rubric.toml`:

```toml
[chapter]
name = "cable-clip"
title = "Cable Clip"
version = "2.1"
description = "A clip that holds one cable under a desk. It attaches with one screw and has a magnet in the base."
incantation = "clip.py"

[aspects]
cable = [4, 6, 8]

[tinctures]
default = "#8f9296"
latch = "#d2691e"

[reagents."M3x12 screw"]
kind = "screw"
d = 3
length = 12
price = 7.49
pack = 100

[reagents."6x3 magnet"]
kind = "magnet"
d = 6
h = 3
price = 9.99
pack = 50

[rites.magnet]
title = "Install the magnet"
text = "Push the magnet into the pocket in the bottom of the base. Use a drop of glue."

[rites.latch]
title = "Attach the latch"
text = "Put the latch on the base. Install the screw through the latch into the base."

[manifestation]
printer = "Bambu Lab P1S 0.4 nozzle"
filament = "Bambu PETG Basic @BBL X1C"
```

Part of `clip.py`:

```python
def talismans(cable):
    return {"base": base(), "latch": latch(cable)}


def ritual(talismans, cable):
    top = BASE_H + cable + 2 * WALL
    r = Ritual()
    r.rite("magnet", camera=(-35, -30))
    r.rite("latch")
    r.talisman("base", talismans["base"])
    r.reagent("6x3 magnet", at=(0, 0, 0), axis=(0, 0, -1), rite="magnet", explode=2.5)
    r.talisman("latch", talismans["latch"], rite="latch", explode=0.8)
    r.reagent("M3x12 screw", at=(SCREW_X, 0, top), axis=(0, 0, 1), rite="latch", explode=2.0)
    return r
```

Each `[rites.*]` table becomes one illustrated section of the page text. Each `[reagents.*]` table becomes one line of the reagent list, with its cost. Each aspect value becomes one page.

| Example | Contents |
| --- | --- |
| [`examples/cable-clip`](https://github.com/Spikeon-Studio/part-grimoire/tree/main/examples/cable-clip) | Two talismans, a screw, a magnet, and three aspects. It has a sample page and the terminal output. |
| [`examples/demo`](https://github.com/Spikeon-Studio/part-grimoire/tree/main/examples/demo) | The smallest useful chapter: a base, a cap, and four screws. It has a sample page and the terminal output. |
| [`examples/sensor-box`](https://github.com/Spikeon-Studio/part-grimoire/tree/main/examples/sensor-box) | A box for a sensor board, with an assembly guide (PDF): part numbers, wires, a figure, and the position of each piece on the plate. |

## Cameras

Each picture can store its own camera (`camera`, `zoom`, `center`) in the rubric. `part-grimoire divine` finds cameras that show the items best, and stores them in `visions.toml`. `part-grimoire gaze` opens the scrying glass, where you turn the camera and pull the items by hand. See [The scrying glass](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/glass.md). With `--jev`, the Jev decision model finds from the best cameras. Jev is optional, and a stored camera always wins. See [Scrying and cameras](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/scrying.md).

## Claude Code plugin

The `part-grimoire` plugin lets Claude Code inscribe, scry, cast, and read a chapter, and show you its pictures. Install part-grimoire first. Then type this line in Claude Code:

```text
/plugin install part-grimoire --marketplace Spikeon-Studio/part-grimoire
```

Type `y` to add the marketplace, then select a scope. On Claude Code before 2.1.275, use two lines:

```text
/plugin marketplace add Spikeon-Studio/part-grimoire
```

```text
/plugin install part-grimoire@spikeon-studio
```

The plugin has:

| Part | Use |
| --- | --- |
| The `grimoire` skill | Claude uses it when you talk about a chapter, a rubric, an incantation, or a cast. It knows the commands, the page layout, and the grimoire terms. |
| `/part-grimoire:cast [chapter] [options]` | Scry and cast the chapter. Then show the sigil, the unveiling, the reagent cost, the print time, and the warnings. |
| `/part-grimoire:show [page] [picture]` | Show a picture of a page: `sigil`, `unveiling`, `talisman:<name>`, or `rite:<key>`. |
| The MCP server | `part-grimoire mcp`. It gives Claude the tools `augur`, `inscribe`, `scry`, `cast`, `divine`, `lore`, `read_page`, `view`, and `show_page`. The tools return JSON and small pictures. It needs the `mcp` extra. |
| The page viewer | `show_page` opens an interactive viewer in the chat: the pictures, a 3D view of the bound form that you can turn, and the reagent list. Claude Desktop and claude.ai show it. Claude Code does not show MCP Apps. |

### Claude Desktop and other MCP clients

The MCP server works without the plugin. Add it to the MCP configuration of the client, for example `claude_desktop_config.json` for Claude Desktop:

```json
{
  "mcpServers": {
    "part-grimoire": { "command": "part-grimoire", "args": ["mcp"] }
  }
}
```

If `part-grimoire` is not in the `PATH` of the client, give the full path, for example `/home/<user>/.local/bin/part-grimoire`. The client does not expand `~`.

The plugin is in [`claude/`](https://github.com/Spikeon-Studio/part-grimoire/tree/main/claude). Its references are copies of `docs/`. After a change in `docs/`, run `python claude/sync_references.py`.

## Documentation

| Page | Contents |
| --- | --- |
| [Get started](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/getting-started.md) | Install, inscribe, scry, cast, and divine |
| [The incantation](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/incantation.md) | `talismans()`, `ritual()`, and the `Ritual` methods |
| [The scrying glass](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/glass.md) | The window of `part-grimoire gaze`: cameras, exploded views, steps, words, pictures, and reagents |
| [Scrying and cameras](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/scrying.md) | The pictures, the stored cameras, `divine`, and Jev |
| [Reagents](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/reagents.md) | Hardware items, prices, and the reagent list |
| [Fasteners](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/fasteners.md) | Screws, nuts, washers, and inserts, and the holes that install them |
| [Interfaces](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/interfaces.md) | Connection shapes from STEP remix files, for example the Multiboard rails, and plugins for your own |
| [The familiar](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/familiar.md) | Bambu Studio and Anycubic Slicer Next: backends, profiles, and print settings |
| [The guide](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/guide.md) | The assembly guide as a PDF file: part numbers, warnings, wires, figures, and more pages |
| [The page](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/page.md) | The outputs, the glyphs, the colophon, and the seal |
| [Rubric reference](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/rubric.md) | Each table and key, with its type and default |
| [Command reference](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/cli.md) | All commands and options |
| [Glossary](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/glossary.md) | The grimoire terms |
| [Troubleshooting](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/troubleshooting.md) | Errors and their causes |

## Tests

```bash
./install.sh --dev
```

```bash
~/.local/share/part-grimoire/venv/bin/python -m pytest
```

The tests use only the fixture chapter in `tests/fixtures`. They do not start the familiar or Jev. GitHub Actions does the tests on Python 3.12 and 3.14 for each push to `main` and each pull request.
