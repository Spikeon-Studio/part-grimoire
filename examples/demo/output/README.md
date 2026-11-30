# Demo

Version 1.0

Describe the part here.

![Demo](images/thumbnail.png)

## Specifications

| Property | Value |
| --- | --- |
| Overall size | 40.0 × 40.0 × 18.0 mm |
| Printed parts | 2 |
| Filament (PLA, solid volume, 100 % infill) | 29.4 g |
| Cost of the parts | $0.87 |
| Print time (Bambu Lab P1S 0.4 nozzle) | 0 h 19 min |
| Filament from the slicer | 12.3 g |

## Printed parts

| Part | Picture | Size | Filament | Files |
| --- | --- | --- | --: | --- |
| base | ![base](images/parts/base.png) | 40.0 × 40.0 × 12.0 mm | 23.5 g | [STL](parts/base.stl) · [STEP](parts/base.step) · [DXF](outlines/base.dxf) |
| cap | ![cap](images/parts/cap.png) | 40.0 × 40.0 × 3.0 mm | 5.8 g | [STL](parts/cap.stl) · [STEP](parts/cap.step) · [DXF](outlines/cap.dxf) |

## Bill of materials

| Item | Type | Qty | Used in | Unit | Cost |
| --- | --- | --: | --- | --: | --: |
| base | printed, 23.5 g | 1 | start | $0.47 | $0.47 |
| cap | printed, 5.8 g | 1 | screws | $0.12 | $0.12 |
| M3x10 screw | hardware | 4 | screws | $0.07 | $0.28 |
| **Total** | | | | | **$0.87** |

Get the bill of materials as [CSV](bom.csv) or [JSON](bom.json).

## Assembly

### Step 1: Attach the cap

![Step 1](images/steps/01-screws.png)

Put the cap on the base. Install the four screws.

You need:

- 4 × M3x10 screw
- 1 × cap

### Exploded view

![Exploded view](images/exploded.png)

## Contents of this page

| File | Contents |
| --- | --- |
| [parts/base.stl](parts/base.stl) | base: mesh for printing |
| [parts/base.step](parts/base.step) | base: exact solid |
| [parts/cap.stl](parts/cap.stl) | cap: mesh for printing |
| [parts/cap.step](parts/cap.step) | cap: exact solid |
| [outlines/base.dxf](outlines/base.dxf) | base: DXF outline: SHADOW outline from above, BED first-layer outline |
| [outlines/cap.dxf](outlines/cap.dxf) | cap: DXF outline: SHADOW outline from above, BED first-layer outline |
| [assembly/demo.stl](assembly/demo.stl) | the assembled part as one mesh |
| [assembly/demo.3mf](assembly/demo.3mf) | the assembled part, one named object for each item |
| [assembly/demo.step](assembly/demo.step) | the assembled part, one named and coloured solid for each item |
| [images/thumbnail.png](images/thumbnail.png) | thumbnail of the assembled part |
| [images/parts/base.png](images/parts/base.png) | base: picture |
| [images/parts/cap.png](images/parts/cap.png) | cap: picture |
| [images/steps/01-screws.png](images/steps/01-screws.png) | exploded view of step 1 |
| [images/exploded.png](images/exploded.png) | exploded view of all the steps |
| [print/demo.3mf](print/demo.3mf) | Bambu Studio project for Bambu Lab P1S 0.4 nozzle |
| [print/demo.gcode.3mf](print/demo.gcode.3mf) | sliced plate (G-code 3MF), ready to print |
| [bom.csv](bom.csv) | bill of materials as CSV |
| [bom.json](bom.json) | bill of materials as JSON |
| [bom.md](bom.md) | bill of materials as Markdown |
| [README.md](README.md) | the page text (documentation) |
| [build.json](build.json) | the build record: build hash, cameras, warnings, and file checksums |

Made by part-grimoire. Build hash: `39492b885076`.
