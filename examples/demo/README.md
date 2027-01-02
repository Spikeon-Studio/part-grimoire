# Example: the demo box

The smallest useful chapter: a base, a cap, and four screws. It has one aspect and one rite. Start here if you write your first incantation.

The chapter is 81 lines of Blood, tests included, and 26 lines of TOML:

| File | Contents |
| --- | --- |
| [`rubric.toml`](rubric.toml) | The name, the tinctures, the screw, the rite text, and the printer |
| [`demo.blood`](demo.blood) | The incantation: the two talismans, the ritual, and their tests |
| [`package.blood`](package.blood) | Only for work on part-grimoire itself. A chapter does not need this file. |

## What one cast makes

The cast wrote this page. Nobody edited it.

| Thumbnail | Step 1: Attach the cap | Exploded view |
| :-: | :-: | :-: |
| <img src="output/images/thumbnail.png" width="240" alt="The assembled box"> | <img src="output/images/steps/01-screws.png" width="240" alt="The cap and the four screws above the base"> | <img src="output/images/exploded.png" width="240" alt="All the items, exploded"> |

The page text is [`output/README.md`](output/README.md). These tables come from it:

| Property | Value |
| --- | --- |
| Overall size | 40.0 × 40.0 × 18.0 mm |
| Printed parts | 2 |
| Filament (PLA, solid volume, 100 % infill) | 29.4 g |
| Cost of the parts | $0.87 |
| Print time (Bambu Lab P1S 0.4 nozzle) | 0 h 20 min |
| Filament from the slicer | 12.2 g |

| Item | Type | Qty | Used in | Unit | Cost |
| --- | --- | --: | --- | --: | --: |
| base | printed, 23.5 g | 1 | start | $0.47 | $0.47 |
| cap | printed, 5.8 g | 1 | screws | $0.12 | $0.12 |
| M3x10 screw | hardware | 4 | screws | $0.07 | $0.28 |
| **Total** | | | | | **$0.87** |

The page also has an STL, a STEP, and a DXF file of each printed part. It also has the assembled part, a Bambu Studio project, and a sliced plate. The [cable clip example](../cable-clip/README.md#what-one-cast-makes) gives the contents of each folder.

## Cast it

```bash
cp -r examples/demo ~/demo
```

```bash
part-grimoire scry ~/demo
```

```text
compile the incantation — done
[1/2] talismans — 0.1 s  base, cap
[2/2] ritual — 0.0 s  6 items, 1 rites
Demo v1.0 (occt engine), incantation demo.blood

aspect (default)
  talisman base: exact, 19.0 cm³
  talisman cap: exact, 4.7 cm³
  rite screws: 5 items
  reagent cost $0.87
```

```bash
part-grimoire cast ~/demo
```

```text
compile the incantation — done
Demo v1.0 → demo/pages/demo
[1/11] talismans — 0.2 s  base, cap
[2/11] ritual — 0.0 s  6 items, 1 rites
[3/11] STL and STEP of each talisman — 0.0 s
[4/11] glyphs (DXF outlines) — 0.0 s
[5/11] the bound form — 0.0 s
[6/11] sigil and illuminations — 0.2 s  scrying soft
[7/11] rites (exploded views) — 0.7 s  1 rites
[8/11] manifestation with the familiar (Bambu Studio) — 2.6 s  docker, 0 h 20 min, 12.2 g
[9/11] reagents (BOM) — 0.0 s  $0.87
[10/11] page text and colophon — 0.0 s
[11/11] the spell (zip of the page) — 0.0 s  demo.zip
page: demo/pages/demo
spell: demo/pages/demo.zip
```

If the computer has no familiar, add `--no-manifest`. The page then has no print time and no Bambu Studio files.

## What to read in the code

- `talismans()` gives the base and the cap. Each is a badbloodcad solid.
- `r.rite("screws", camera: .Some((-40.0, 35.0)))?` starts rite 1 and sets its camera.
- The `for` loop adds four `M3x10 screw` reagents. In the exploded view, each screw moves 1.8 times the explode distance. The cap moves 0.6 times.
- Each `test` block examines one property of the box. See [Tests](../../docs/blood.md#tests).

See [The incantation](../../docs/incantation.md).
