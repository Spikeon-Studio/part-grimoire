# Example: the cable clip

A clip that holds one cable below a desk. It has two printed pieces, one screw, and one magnet. The chapter has three aspects, one for each cable diameter: 4, 6, and 8 mm.

The chapter is 175 lines of Blood, tests included, and 61 lines of TOML:

| File | Contents |
| --- | --- |
| [`rubric.toml`](rubric.toml) | The name, the aspects, the tinctures, the reagents, the rite text, the material, and the printer |
| [`clip.blood`](clip.blood) | The incantation: the two talismans, the ritual, and their tests |
| [`profiles.blood`](profiles.blood) | The shapes that the two talismans share |
| [`visions.toml`](visions.toml) | The cameras that `part-grimoire divine` found |
| [`package.blood`](package.blood) | Only for work on part-grimoire itself. A chapter does not need this file. |

## What one cast makes

This is the page of the 6 mm aspect. The cast wrote all of it. Nobody edited it.

| Thumbnail | Step 1: Install the magnet | Step 2: Attach the latch | Exploded view |
| :-: | :-: | :-: | :-: |
| <img src="output/images/thumbnail.png" width="220" alt="The assembled cable clip"> | <img src="output/images/steps/01-magnet.png" width="180" alt="The magnet goes into the bottom of the base"> | <img src="output/images/steps/02-latch.png" width="170" alt="The latch and the screw go on the base"> | <img src="output/images/exploded.png" width="110" alt="All the items, exploded"> |

The page text is a complete set of instructions: [`output/README.md`](output/README.md). It has the specifications, the printed parts, the bill of materials with costs, and one section for each assembly step. These tables come from it:

| Property | Value |
| --- | --- |
| Overall size | 26.0 × 14.0 × 19.8 mm |
| Printed parts | 2 |
| Filament (PETG, solid volume, 100 % infill) | 6.8 g |
| Cost of the parts | $0.42 |
| cable | 6 |
| Print time (Bambu Lab P1S 0.4 nozzle) | 0 h 14 min |
| Filament from the slicer | 4.0 g |

| Item | Type | Qty | Used in | Unit | Cost |
| --- | --- | --: | --- | --: | --: |
| base | printed, 2.6 g | 1 | start | $0.06 | $0.06 |
| latch | printed, 4.2 g | 1 | latch | $0.09 | $0.09 |
| 6x3 magnet | hardware | 1 | magnet | $0.20 | $0.20 |
| M3x12 screw | hardware | 1 | latch | $0.07 | $0.07 |
| **Total** | | | | | **$0.42** |

The page also has the files to make the part:

| Folder | Files |
| --- | --- |
| [`parts/`](output/parts) | An STL and a STEP file of each printed piece |
| [`outlines/`](output/outlines) | A DXF outline of each printed piece |
| [`assembly/`](output/assembly) | The assembled part as STL, 3MF, and STEP, with one named, coloured solid for each item |
| [`print/`](output/print) | A Bambu Studio project and a sliced plate, ready to print |
| [`bom.csv`](output/bom.csv), [`.json`](output/bom.json), [`.md`](output/bom.md) | The bill of materials |
| [`build.json`](output/build.json) | The build record: the build hash, the cameras, the warnings, and the file checksums |

## Cast it

Copy the chapter to a folder of your own, then scry it:

```bash
cp -r examples/cable-clip ~/cable-clip
```

```bash
part-grimoire scry ~/cable-clip
```

The scry reads the chapter and writes nothing. It shows each aspect:

```text
compile the incantation — done
[1/2] talismans — 0.3 s  base, latch
[2/2] ritual — 0.0 s  4 items, 2 rites
[1/2] talismans — 0.2 s  base, latch
[2/2] ritual — 0.0 s  4 items, 2 rites
[1/2] talismans — 0.2 s  base, latch
[2/2] ritual — 0.0 s  4 items, 2 rites
Cable Clip v2.1 (occt engine), incantation clip.blood

aspect --cable-4
  talisman base: exact, 2.0 cm³
  talisman latch: exact, 2.9 cm³
  rite magnet: 1 items
  rite latch: 2 items
  reagent cost $0.41

aspect --cable-6
  talisman base: exact, 2.0 cm³
  talisman latch: exact, 3.4 cm³
  rite magnet: 1 items
  rite latch: 2 items
  reagent cost $0.42

aspect --cable-8
  talisman base: exact, 2.0 cm³
  talisman latch: exact, 3.7 cm³
  rite magnet: 1 items
  rite latch: 2 items
  reagent cost $0.44
```

Then cast it:

```bash
part-grimoire cast ~/cable-clip
```

The cast makes one page for each aspect. Each stage shows its time and its result. This is the output of the 6 mm aspect:

```text
Cable Clip--cable-6 v2.1 → cable-clip/pages/cable-clip--cable-6
[1/11] talismans — 0.2 s  base, latch
[2/11] ritual — 0.0 s  4 items, 2 rites
[3/11] STL and STEP of each talisman — 0.0 s
[4/11] glyphs (DXF outlines) — 0.0 s
[5/11] the bound form — 0.0 s
[6/11] sigil and illuminations — 0.1 s  scrying soft
[7/11] rites (exploded views) — 0.1 s  2 rites
[8/11] manifestation with the familiar (Bambu Studio) — 2.5 s  docker, 0 h 14 min, 4.0 g
[9/11] reagents (BOM) — 0.0 s  $0.42
[10/11] page text and colophon — 0.0 s
[11/11] the spell (zip of the page) — 0.0 s  cable-clip--cable-6.zip
```

The full output of the three aspects is in [`output/terminal/cast.txt`](output/terminal/cast.txt). The full command took about 20 seconds on a desktop computer, with the compiler and the familiar.

## What to read in the code

- `talismans(aspect)` gives the two printed pieces. `pub struct Aspect` has the field `cable`, and its value comes from `[aspects]` in the rubric.
- `ritual()` puts each item in a rite. The `explode` value sets how far the item moves in the exploded view.
- `r.reagent("6x3 magnet", …)` adds a magnet from `[reagents."6x3 magnet"]`. part-grimoire makes the shape of the magnet and adds it to the reagent list.
- `[rites.magnet]` gives the title and the text of rite 1 on the page.
- Each `test` block examines one property of the clip. See [Tests](../../docs/blood.md#tests).

See [The incantation](../../docs/incantation.md) and the [rubric reference](../../docs/rubric.md).
