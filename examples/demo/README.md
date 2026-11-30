# Example: the demo box

The smallest useful chapter: a base, a cap, and four screws. It has one aspect and one rite. Start here if you write your first incantation.

The chapter is 33 lines of Python and 26 lines of TOML:

| File | Contents |
| --- | --- |
| [`rubric.toml`](rubric.toml) | The name, the tinctures, the screw, the rite text, and the printer |
| [`demo.py`](demo.py) | The incantation: the two talismans and the ritual |

## What one cast makes

The cast wrote this page. Nobody edited it.

| The sigil | Rite 1: Attach the cap | The unveiling |
| :-: | :-: | :-: |
| <img src="sample-page/illuminations/sigil.png" width="240" alt="The assembled box"> | <img src="sample-page/illuminations/rites/01-screws.png" width="240" alt="The cap and the four screws above the base"> | <img src="sample-page/illuminations/unveiling.png" width="240" alt="All the items, exploded"> |

The page text is [`sample-page/README.md`](sample-page/README.md). These tables come from it:

| Property | Value |
| --- | --- |
| Overall size | 40.0 × 40.0 × 18.0 mm |
| Talismans (printed pieces) | 2 |
| Filament (PLA, solid volume, 100 % infill) | 29.4 g |
| Cost of the reagents | $0.87 |
| Print time (Bambu Lab P1S 0.4 nozzle) | 0 h 19 min |
| Filament from the familiar | 12.3 g |

| Item | Type | Qty | Used in | Unit | Cost |
| --- | --- | --: | --- | --: | --: |
| base | talisman, 23.5 g | 1 | start | $0.47 | $0.47 |
| cap | talisman, 5.8 g | 1 | screws | $0.12 | $0.12 |
| M3x10 screw | reagent | 4 | screws | $0.07 | $0.28 |
| **Total** | | | | | **$0.87** |

The page also has an STL, a STEP, and a DXF file of each talisman. It also has the assembled part, a Bambu Studio project, and a sliced plate. The [cable clip example](../cable-clip/README.md#what-one-cast-makes) gives the contents of each folder.

## Cast it

```bash
cp -r examples/demo ~/demo
```

```bash
part-grimoire scry ~/demo
```

```text
Demo v1.0 (occt engine), incantation demo.py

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
Demo v1.0 → demo/pages/demo
[1/11] talismans — 0.4 s  base, cap
[2/11] ritual — 0.0 s  6 items, 1 rites
[3/11] STL and STEP of each talisman — 0.1 s
[4/11] glyphs (DXF outlines) — 0.6 s
[5/11] the bound form — 0.1 s
[6/11] sigil and illuminations — 0.6 s  scrying gl
[7/11] rites (exploded views) — 1.9 s  1 rites
[8/11] manifestation with the familiar (Bambu Studio) — 2.3 s  docker, 0 h 19 min, 12.3 g
[9/11] reagents (BOM) — 0.0 s  $0.87
[10/11] page text and colophon — 0.0 s
[11/11] the spell (zip of the page) — 0.0 s  demo.spell.zip
page: demo/pages/demo
spell: demo/pages/demo.spell.zip
```

If the computer has no familiar, add `--no-manifest`. The page then has no print time and no Bambu Studio files.

## What to read in the code

- `talismans()` gives the base and the cap. Each is a badcad solid.
- `r.rite("screws", camera=(-40, 35))` starts rite 1 and sets its camera.
- The `for` loop adds four `M3x10 screw` reagents. In the exploded view, each screw moves 1.8 times the explode distance. The cap moves 0.6 times.

See [The incantation](../../docs/incantation.md).
