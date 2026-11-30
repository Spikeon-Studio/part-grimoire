# Example: the cable clip

A clip that holds one cable below a desk. It has two printed pieces, one screw, and one magnet. The chapter has three aspects, one for each cable diameter: 4, 6, and 8 mm.

The chapter is 56 lines of Python and 61 lines of TOML:

| File | Contents |
| --- | --- |
| [`rubric.toml`](rubric.toml) | The name, the aspects, the tinctures, the reagents, the rite text, the material, and the printer |
| [`clip.py`](clip.py) | The incantation: the two talismans and the ritual |
| [`profiles.py`](profiles.py) | The shapes that the two talismans share |
| [`visions.toml`](visions.toml) | The cameras that `part-grimoire divine` found |

## What one cast makes

This is the page of the 6 mm aspect. The cast wrote all of it. Nobody edited it.

| The sigil | Rite 1: Install the magnet | Rite 2: Attach the latch | The unveiling |
| :-: | :-: | :-: | :-: |
| <img src="sample-page/illuminations/sigil.png" width="220" alt="The assembled cable clip"> | <img src="sample-page/illuminations/rites/01-magnet.png" width="180" alt="The magnet goes into the bottom of the base"> | <img src="sample-page/illuminations/rites/02-latch.png" width="170" alt="The latch and the screw go on the base"> | <img src="sample-page/illuminations/unveiling.png" width="110" alt="All the items, exploded"> |

The page text is a complete set of instructions: [`sample-page/README.md`](sample-page/README.md). It has the specifications, the talismans, the reagent list with costs, and one section for each rite. These tables come from it:

| Property | Value |
| --- | --- |
| Overall size | 26.0 × 14.0 × 19.8 mm |
| Talismans (printed pieces) | 2 |
| Filament (PETG, solid volume, 100 % infill) | 6.8 g |
| Cost of the reagents | $0.42 |
| cable | 6 |
| Print time (Bambu Lab P1S 0.4 nozzle) | 0 h 14 min |
| Filament from the familiar | 4.1 g |

| Item | Type | Qty | Used in | Unit | Cost |
| --- | --- | --: | --- | --: | --: |
| base | talisman, 2.6 g | 1 | start | $0.06 | $0.06 |
| latch | talisman, 4.2 g | 1 | latch | $0.09 | $0.09 |
| 6x3 magnet | reagent | 1 | magnet | $0.20 | $0.20 |
| M3x12 screw | reagent | 1 | latch | $0.07 | $0.07 |
| **Total** | | | | | **$0.42** |

The page also has the files to make the part:

| Folder | Files |
| --- | --- |
| [`talismans/`](sample-page/talismans) | An STL and a STEP file of each printed piece |
| [`glyphs/`](sample-page/glyphs) | A DXF outline of each printed piece |
| [`ritual/`](sample-page/ritual) | The assembled part as STL, 3MF, and STEP, with one named, coloured solid for each item |
| [`manifestation/`](sample-page/manifestation) | A Bambu Studio project and a sliced plate, ready to print |
| [`reagents.csv`](sample-page/reagents.csv), [`.json`](sample-page/reagents.json), [`.md`](sample-page/reagents.md) | The reagent list |
| [`colophon.json`](sample-page/colophon.json) | The build record: the seal, the cameras, the warnings, and the file checksums |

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
Cable Clip v2.1 (occt engine), incantation clip.py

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
[1/11] talismans — 0.3 s  base, latch
[2/11] ritual — 0.0 s  4 items, 2 rites
[3/11] STL and STEP of each talisman — 0.0 s
[4/11] glyphs (DXF outlines) — 0.0 s
[5/11] the bound form — 0.0 s
[6/11] sigil and illuminations — 0.5 s  scrying gl
[7/11] rites (exploded views) — 1.1 s  2 rites
[8/11] manifestation with the familiar (Bambu Studio) — 2.8 s  docker, 0 h 14 min, 4.1 g
[9/11] reagents (BOM) — 0.0 s  $0.42
[10/11] page text and colophon — 0.0 s
[11/11] the spell (zip of the page) — 0.0 s  cable-clip--cable-6.spell.zip
```

The full output of the three aspects is in [`sample-page/terminal/cast.txt`](sample-page/terminal/cast.txt). The three casts took 19 seconds on a desktop computer, the familiar included.

## What to read in the code

- `talismans(cable)` gives the two printed pieces. The `cable` argument comes from `[aspects]` in the rubric.
- `ritual()` puts each item in a rite. The `explode` value sets how far the item moves in the exploded view.
- `r.reagent("6x3 magnet", ...)` adds a magnet from `[reagents."6x3 magnet"]`. part-grimoire makes the shape of the magnet and adds it to the reagent list.
- `[rites.magnet]` gives the title and the text of rite 1 on the page.

See [The incantation](../../docs/incantation.md) and the [rubric reference](../../docs/rubric.md).
