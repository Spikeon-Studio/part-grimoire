<p align="center"><img src="https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/main/docs/assets/banner.png" alt="part-grimoire: a terminal tool to materialize CAD from code grimoires" width="100%"></p>

# part-grimoire

[![Test](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/test.yml/badge.svg)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/Spikeon-Studio/part-grimoire)](https://github.com/Spikeon-Studio/part-grimoire/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/Spikeon-Studio/part-grimoire/blob/main/LICENSE)

**Write a part in code. Cast it. Get the print files, the assembly instructions, and the bill of materials.**

These pictures and the page text below come from one cast of the [cable clip example](https://github.com/Spikeon-Studio/part-grimoire/blob/main/examples/cable-clip/README.md). The chapter is 175 lines of [Blood](https://github.com/anomalyco/blood), tests included, and 61 lines of TOML. Nobody drew or edited the output.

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

You write a part as a config file and CAD code. The code is in the language [Blood](https://github.com/anomalyco/blood). part-grimoire makes a folder with all that you need to make the part. It operates in the terminal, on your own computer, one stage after the other.

You write a **chapter**: a **rubric** (`rubric.toml`) and an **incantation** (a Blood file that uses [badbloodcad](https://github.com/Spikeon-Studio/badbloodcad)). Then you **cast** it. The cast writes a **page** for each aspect (variant) of the part. It seals each page into a **spell** (a zip file). A page has:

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

Version 2 uses Blood for the chapters and for part-grimoire itself. Version 1 used Python. If you have a chapter from version 1, see [Chapters from version 1](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/blood.md#chapters-from-version-1).

## Install

You need:

- Linux with an x86-64 processor, and glibc 2.34 or later (for example Ubuntu 22.04)
- [Docker](https://docs.docker.com/engine/install/), and a user that can start `docker` without `sudo`
- about 3 GB on the disk

### With the archive of a release

```bash
curl -fLO https://github.com/Spikeon-Studio/part-grimoire/releases/latest/download/part-grimoire-linux-x86_64.tar.gz
```

```bash
tar -xzf part-grimoire-linux-x86_64.tar.gz
```

```bash
part-grimoire/install.sh
```

The installer does these steps:

1. It copies part-grimoire to `~/.local/share/part-grimoire/blood`.
2. It makes a Docker image with the Blood compiler. part-grimoire compiles each chapter in this image, without the network.
3. It gets the Blood packages.
4. It makes the command `~/.local/bin/part-grimoire`.

It installs no system packages, and it does not use `sudo`. `part-grimoire/install.sh --uninstall` removes the copy and the command.

### From the source

```bash
git clone https://github.com/Spikeon-Studio/part-grimoire.git
```

```bash
cd part-grimoire && ./install.sh
```

The installer then also downloads the compiled OpenCascade, and compiles part-grimoire. This takes some minutes. See [Development](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/development.md).

### The optional programs

| Program | What it adds | How to install it |
| --- | --- | --- |
| Bambu Studio (the familiar) | The print files, the print time, and the filament weight | `docker pull ghcr.io/spikeon/bambu-studio-mcp:latest`, or [the Flatpak app](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/familiar.md#install-the-slicer) |
| Anycubic Slicer Next | Print files for Anycubic printers and Makeronline | [The anycubic familiar](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/familiar.md#the-anycubic-familiar) |
| Chrome, Chromium, Microsoft Edge, or Brave | The PDF file of the assembly guide | The package of your Linux distribution |
| The font DejaVu Sans | The text in the pictures | `sudo apt install fonts-dejavu-core` |
| The scrying glass | A window to find the cameras by hand | [Install the glass](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/glass.md#install-the-glass) |

Without the familiar, use `part-grimoire cast --no-manifest`. To see what is missing, run:

```bash
part-grimoire augur
```

### The printers

part-grimoire makes print files for these printers. After each change of the code for the slicers, and each week, [a workflow](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) makes a print file for each printer with a 0.4 mm nozzle. It slices the file, and it opens the file in the window of the slicer. A badge says `passing` if the slicer shows no error and no dialog. The workflow does not print the file.

<!-- printers: scripts/check_slicers.py writes this table -->

| Bambu Studio | Status | Anycubic Slicer Next | Status |
| --- | --- | --- | --- |
| Bambu Lab A1 | [![Bambu Lab A1](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-a1.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 1 | [![Anycubic Kobra 1](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-1.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab A1 mini | [![Bambu Lab A1 mini](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-a1-mini.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 1 Max | [![Anycubic Kobra 1 Max](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-1-max.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab A2L | [![Bambu Lab A2L](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-a2l.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 1 Plus | [![Anycubic Kobra 1 Plus](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-1-plus.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab H2C | [![Bambu Lab H2C](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-h2c.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 2 | [![Anycubic Kobra 2](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-2.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab H2D | [![Bambu Lab H2D](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-h2d.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 2 Max | [![Anycubic Kobra 2 Max](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-2-max.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab H2D Pro | [![Bambu Lab H2D Pro](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-h2d-pro.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 2 Neo | [![Anycubic Kobra 2 Neo](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-2-neo.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab H2S | [![Bambu Lab H2S](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-h2s.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 2 Plus | [![Anycubic Kobra 2 Plus](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-2-plus.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab H3C | [![Bambu Lab H3C](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-h3c.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 2 Pro | [![Anycubic Kobra 2 Pro](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-2-pro.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab P1P | [![Bambu Lab P1P](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-p1p.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 3 | [![Anycubic Kobra 3](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-3.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab P1S | [![Bambu Lab P1S](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-p1s.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 3 Max | [![Anycubic Kobra 3 Max](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-3-max.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab P2S | [![Bambu Lab P2S](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-p2s.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 3 Max V2 | [![Anycubic Kobra 3 Max V2](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-3-max-v2.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab P3C | [![Bambu Lab P3C](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-p3c.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 3 V2 | [![Anycubic Kobra 3 V2](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-3-v2.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab X1 | [![Bambu Lab X1](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-x1.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra 4 | [![Anycubic Kobra 4](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-4.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab X1 Carbon | [![Bambu Lab X1 Carbon](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-x1-carbon.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra S1 | [![Anycubic Kobra S1](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-s1.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab X1E | [![Bambu Lab X1E](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-x1e.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra S1 Max | [![Anycubic Kobra S1 Max](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-s1-max.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |
| Bambu Lab X2D | [![Bambu Lab X2D](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/bambu-lab-x2d.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) | Anycubic Kobra X | [![Anycubic Kobra X](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges/anycubic-kobra-x.json)](https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml) |

<!-- end of the printers -->

## Quick start

Make a chapter with the example part, a box with four heat-set inserts and four screws:

```bash
part-grimoire inscribe my-box
```

```text
inscribed my-box/rubric.toml and my-box/my-box.blood
next: part-grimoire cast my-box
```

Cast it:

```bash
part-grimoire cast my-box
```

```text
compile the incantation — done
My Box v1.0 → my-box/pages/my-box
[1/11] talismans — 0.9 s  base, cap
[2/11] ritual — 1.1 s  10 items, 2 rites
[3/11] STL and STEP of each talisman — 0.0 s
[4/11] glyphs (DXF outlines) — 0.1 s
[5/11] the bound form — 0.4 s
[6/11] sigil and illuminations — 0.3 s  scrying soft
[7/11] rites (exploded views) — 0.8 s  2 rites
[8/11] manifestation with the familiar (Bambu Studio) — 3.0 s  docker, 0 h 21 min, 11.9 g
[9/11] reagents (BOM) — 0.0 s  $1.15
[10/11] page text and colophon — 0.2 s
[11/11] the spell (zip of the page) — 0.1 s  my-box.zip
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
incantation = "clip.blood"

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

Part of `clip.blood`:

```rust
pub fn talismans(aspect: Aspect) -> grimoire.Talismans needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    grimoire.Talismans.of([("base", base()?), ("latch", latch(aspect.cable.to_f64())?)])
}

pub fn ritual(parts: grimoire.Talismans, aspect: Aspect) -> grimoire.Ritual fails { grimoire.Error } {
    let top = BASE_H + aspect.cable.to_f64() + 2.0 * WALL
    let r = grimoire.Ritual.new()
    r.rite("magnet", camera: .Some((-35.0, -30.0)))?
    r.rite("latch")?
    r.talisman("base", parts.solid("base")?)?
    r.reagent("6x3 magnet", at: (0.0, 0.0, 0.0), axis: (0.0, 0.0, -1.0), rite: "magnet", explode: 2.5)?
    r.talisman("latch", parts.solid("latch")?, rite: "latch", explode: 0.8)?
    r.reagent("M3x12 screw", at: (SCREW_X, 0.0, top), rite: "latch", explode: 2.0)?
    r
}
```

The compiler examines the code before the cast. A chapter can also have tests in its files. [Blood for a chapter](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/blood.md) gives the rules of the language that a chapter uses.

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
| The MCP server | `part-grimoire mcp`. It gives Claude the tools `augur`, `inscribe`, `scry`, `cast`, `divine`, `lore`, `read_page`, `view`, and `show_page`. The tools return JSON and small pictures. |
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

The plugin is in [`claude/`](https://github.com/Spikeon-Studio/part-grimoire/tree/main/claude). Its references are copies of `docs/`. After a change in `docs/`, run `python3 claude/sync_references.py`.

## Documentation

| Page | Contents |
| --- | --- |
| [Get started](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/getting-started.md) | Install, inscribe, scry, cast, and divine |
| [The incantation](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/incantation.md) | `talismans()`, `ritual()`, and the methods of `Ritual` |
| [Blood for a chapter](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/blood.md) | The rules of the language, the tests, and the errors |
| [The scrying glass](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/glass.md) | The window of `part-grimoire gaze`: cameras, exploded views, steps, words, pictures, and reagents |
| [Scrying and cameras](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/scrying.md) | The pictures, the stored cameras, `divine`, and Jev |
| [Reagents](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/reagents.md) | Hardware items, prices, and the reagent list |
| [Fasteners](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/fasteners.md) | Screws, nuts, washers, and inserts, and the holes that install them |
| [Interfaces](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/interfaces.md) | Connection shapes from STEP remix files, for example the Multiboard rails, and plugins for your own |
| [The familiar](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/familiar.md) | Bambu Studio and Anycubic Slicer Next: backends, profiles, and print settings |
| [The prints](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/prints.md) | The function `prints()`: more filaments, modifiers, bodies, mixed filaments, and plates |
| [The guide](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/guide.md) | The assembly guide as a PDF file: part numbers, warnings, wires, figures, and more pages |
| [The page](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/page.md) | The outputs, the glyphs, the colophon, and the seal |
| [Rubric reference](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/rubric.md) | Each table and key, with its type and default |
| [Command reference](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/cli.md) | All commands and options |
| [Glossary](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/glossary.md) | The grimoire terms |
| [Troubleshooting](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/troubleshooting.md) | Errors and their causes |

## Development

[Development](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/development.md) tells you how to build part-grimoire and run its tests. [Releases](https://github.com/Spikeon-Studio/part-grimoire/blob/main/docs/releasing.md) tells you how a merge to `main` makes a release.

PyPI has version 1.3.0, the last version in Python. Version 2 is not on PyPI.
