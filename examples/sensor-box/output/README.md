# Sensor Box

Version 1.0

A box for a small sensor board, with openings for the air.

![Sensor Box](images/thumbnail.png)

Get the [assembly guide](guide/assembly-guide.pdf) to print.

## Specifications

| Property | Value |
| --- | --- |
| Overall size | 70.0 × 50.0 × 28.0 mm |
| Printed parts | 2 |
| Filament (PLA, solid volume, 100 % infill) | 39.3 g |
| Cost of the parts | $1.06 |
| Print time (Bambu Lab P1S 0.4 nozzle) | 0 h 49 min |
| Filament from the slicer | 31.3 g |

> These parts have no price: M2x6 screw, Sensor board.

## Printed parts

| Part | Picture | Size | Filament | Files |
| --- | --- | --- | --: | --- |
| base | ![base](images/parts/base.png) | 70.0 × 50.0 × 22.0 mm | 27.9 g | [STL](parts/base.stl) · [STEP](parts/base.step) · [DXF](outlines/base.dxf) |
| lid | ![lid](images/parts/lid.png) | 70.0 × 50.0 × 3.0 mm | 11.3 g | [STL](parts/lid.stl) · [STEP](parts/lid.step) · [DXF](outlines/lid.dxf) |

## Bill of materials

| No. | Item | Type | Qty | Used in | Unit | Cost |
| --- | --- | --- | --: | --- | --: | --: |
| 1 | base | printed, 27.9 g | 1 | start | $0.56 | $0.56 |
| 3 | lid | printed, 11.3 g | 1 | lid | $0.23 | $0.23 |
| A | M2x6 screw | hardware | 2 | board | — | — |
| B | M3x10 screw | hardware | 4 | lid | $0.07 | $0.28 |
| 2 | Sensor board | hardware | 1 | board | — | — |
| | **Total** | | | | | **$1.06** |

Get the bill of materials as [CSV](bom.csv) or [JSON](bom.json).

## Assembly

### Step 1: Install the board

![Step 1](images/steps/01-board.png)

> **Caution.** Do not touch the sensor. Hold the board at its edges.

1. Put the board on the two posts of the base. The header is at the side that is opposite to the opening for the cable.
2. Install the two M2x6 screws. Stop when the heads touch the board.

You need:

- 2 × M2x6 screw
- 1 × Sensor board

### Step 2: Connect the wires

![Step 2](images/steps/02-wires.png)

> **Warning.** Disconnect the power before you connect a wire.

1. Push the four plugs onto the header.
2. Compare each plug with the table again.

![The pins and the wires of step 2](images/wiring/02-wires.png)

| Wire | Color | Header | Signal |
| --- | --- | --- | --- |
| VCC | Red | Pin 1 | 3.3 V |
| SDA | Blue | Pin 3 | GPIO 2 |
| SCL | Yellow | Pin 5 | GPIO 3 |
| GND | Black | Pin 6 | Ground |

### Step 3: Close the box

![Step 3](images/steps/03-lid.png)

1. Put the lid on the base.
2. Install the four M3x10 screws.

You need:

- 4 × M3x10 screw
- 1 × lid

### Exploded view

![Exploded view](images/exploded-numbered.png)

The numbers are in the bill of materials.

## Contents of this page

| File | Contents |
| --- | --- |
| [parts/base.stl](parts/base.stl) | base: mesh for printing |
| [parts/base.step](parts/base.step) | base: exact solid |
| [parts/lid.stl](parts/lid.stl) | lid: mesh for printing |
| [parts/lid.step](parts/lid.step) | lid: exact solid |
| [outlines/base.dxf](outlines/base.dxf) | base: DXF outline: SHADOW outline from above, BED first-layer outline |
| [outlines/lid.dxf](outlines/lid.dxf) | lid: DXF outline: SHADOW outline from above, BED first-layer outline |
| [assembly/sensor-box.stl](assembly/sensor-box.stl) | the assembled part as one mesh |
| [assembly/sensor-box.3mf](assembly/sensor-box.3mf) | the assembled part, one named object for each item |
| [assembly/sensor-box.step](assembly/sensor-box.step) | the assembled part, one named and coloured solid for each item |
| [images/thumbnail.png](images/thumbnail.png) | thumbnail of the assembled part |
| [images/parts/base.png](images/parts/base.png) | base: picture |
| [images/parts/lid.png](images/parts/lid.png) | lid: picture |
| [images/steps/01-board.png](images/steps/01-board.png) | exploded view of step 1 |
| [images/steps/02-wires.png](images/steps/02-wires.png) | exploded view of step 2 |
| [images/steps/03-lid.png](images/steps/03-lid.png) | exploded view of step 3 |
| [images/exploded.png](images/exploded.png) | exploded view of all the steps |
| [images/exploded-numbered.png](images/exploded-numbered.png) | exploded view with the number of each part |
| [images/wiring/02-wires.png](images/wiring/02-wires.png) | the pins and the wires of step 2 |
| [print/sensor-box.3mf](print/sensor-box.3mf) | Bambu Studio project for Bambu Lab P1S 0.4 nozzle |
| [print/sensor-box.gcode.3mf](print/sensor-box.gcode.3mf) | sliced plate (G-code 3MF), ready to print |
| [bom.csv](bom.csv) | bill of materials as CSV |
| [bom.json](bom.json) | bill of materials as JSON |
| [bom.md](bom.md) | bill of materials as Markdown |
| [images/figures/box.png](images/figures/box.png) | figure of the guide: box |
| [guide/assembly-guide.pdf](guide/assembly-guide.pdf) | the assembly guide, ready to print |
| [guide/assembly-guide.html](guide/assembly-guide.html) | the assembly guide for a browser, in one file |
| [README.md](README.md) | the page text (documentation) |
| [build.json](build.json) | the build record: build hash, cameras, warnings, and file checksums |

Made by part-grimoire. Build hash: `2450309bb4ba`.
