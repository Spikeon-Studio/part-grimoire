# Example: the ExoGuitar Mantis wing set

The body wings of the Mantis, a headless ExoGuitar. The body is 378 mm wide. It has a long bass horn and a thin black treble horn that curls out from the treble edge. The wings attach to a core of two 2020 aluminum rails.

This example is a large part. It has seven printed pieces, eight assembly steps, and 26 hardware items. It uses these parts of part-grimoire:

- [Outlines](../../docs/shells.md#outlines-from-a-dxf-file): the body and the horn come from DXF drawings.
- [Shells](../../docs/shells.md#shells): each wing piece is hollow, with walls, a front skin, and a pocket at the back.
- [Clip covers](../../docs/shells.md#clip-covers): each pocket has a back cover with hinge lugs and a latch, and no screws.
- [Rails and T-nuts](../../docs/fasteners.md#rails-and-t-nuts): seven M5 screws go through the flanges into slide-in T-nuts in the rails.
- [Points on the edge](../../docs/shells.md#points-on-the-edge): the strap buttons, the horn screws, and the jack go into the curved edges.
- [Knockouts and panel holes](../../docs/shells.md#knockouts-and-panel-holes): three closed control positions and the jack hole.

| File | Contents |
| --- | --- |
| [`rubric.toml`](rubric.toml) | The name, the tinctures, the reagents, the step text, the material, and the printer |
| [`mantis.blood`](mantis.blood) | The incantation: the seven talismans and the ritual |
| [`body.blood`](body.blood) | The body outline, and its three pieces |
| [`wing.blood`](wing.blood) | The shells of the wing pieces, their covers, and their cuts |
| [`hardware.blood`](hardware.blood) | The screws, the T-nuts, the jack, and the control positions |
| [`outline.dxf`](outline.dxf) | The body outline: the `body` layer without the treble horn, and the `full` layer with it |
| [`horn.dxf`](horn.dxf) | The outline of the treble horn |
| [`package.blood`](package.blood) | Only for work on part-grimoire itself. A chapter does not need this file. |

## What one cast makes

The cast wrote this page. Nobody edited it.

| Thumbnail | Step 4: Attach the treble horn | Step 8: Attach the back covers | Exploded view |
| :-: | :-: | :-: | :-: |
| <img src="output/images/thumbnail.png" width="220" alt="The assembled wing set on its two rails"> | <img src="output/images/steps/04-horn.png" width="220" alt="The treble horn and its three screws next to the treble wing"> | <img src="output/images/steps/08-covers.png" width="220" alt="The three back covers below their pockets"> | <img src="output/images/exploded.png" width="220" alt="All the items, exploded"> |

The page text is [`output/README.md`](output/README.md). These tables come from it:

| Property | Value |
| --- | --- |
| Overall size | 378.0 × 371.2 × 50.0 mm |
| Printed parts | 7 |
| Filament (PLA, solid volume, 100 % infill) | 1233.2 g |
| Cost of the parts | $40.01 |
| Print time (Bambu Lab H2D 0.4 nozzle) | 11 h 34 min |
| Filament from the slicer | 596.7 g |

| Item | Type | Qty | Used in | Unit | Cost |
| --- | --- | --: | --- | --: | --: |
| M3x20 button head screw, self-tapping | hardware | 5 | straps, horn | $0.16 | $0.80 |
| M4 heat-set insert | hardware | 2 | inserts | $0.20 | $0.40 |
| M4x12 socket head screw | hardware | 2 | join | $0.14 | $0.28 |
| M5 slide-in T-nut, 2020 | hardware | 7 | rails | $0.18 | $1.26 |
| M5x10 button head screw | hardware | 7 | rails | $0.16 | $1.12 |
| Output jack | hardware | 1 | jack | $3.50 | $3.50 |

The repository does not have the largest files of the page: `assembly/mantis.stl`, `assembly/mantis.step`, and the STEP file of each part. Together they are about 80 MB. Cast the chapter to make them.

## Cast it

```bash
cp -r examples/mantis ~/mantis
```

```bash
part-grimoire cast ~/mantis
```

```text
compile the incantation — done
ExoGuitar Mantis Wing Set v1.6 → mantis/pages/mantis
[1/11] talismans — 12.3 s  upper-left, lower-left, right, treble-horn, upper-left-cover, lower-left-cover, right-cover
[2/11] ritual — 2.7 s  38 items, 8 rites
[3/11] STL and STEP of each talisman — 0.9 s
[4/11] glyphs (DXF outlines) — 1.1 s
[5/11] the bound form — 2.5 s
[6/11] sigil and illuminations — 0.2 s  scrying soft
[7/11] rites (exploded views) — 0.6 s  8 rites
[8/11] manifestation with the familiar (Bambu Studio) — 13.4 s  docker, 11 h 34 min, 596.7 g
[9/11] reagents (BOM) — 0.0 s  $40.01
[10/11] page text and colophon — 0.1 s
[11/11] the spell (zip of the page) — 0.5 s  mantis.zip
page: mantis/pages/mantis
spell: mantis/pages/mantis.zip
```

On a desktop computer, the cast ran for about 40 seconds. The slicer gets a memory limit of 12 GB. To change it, set `PARTGRIMOIRE_SLICER_MEMORY`, for example to `8g`.

## What to read in the code

- `drawing()` reads a DXF layer, moves the bass shoulder to fit the core, and resamples the outline to a point each 2 mm.
- `Wings.shell()` makes each wing piece. `keep` keeps solid material behind the strap screws and the horn screws. `trim` keeps the pocket away from the flange at the rail.
- `rail_screws()` uses `grimoire.install()` with the end `.RailNut { style: .SlideIn, grip: FLANGE }`. Each fastener adds its screw and its T-nut to the ritual.
- `clip_of()` gives the hinge lugs and the latch of each back cover.
- `cut_all()` subtracts one union of all the cuts that touch a piece. This makes the build faster.

See [Shells and outlines](../../docs/shells.md) and [Fasteners](../../docs/fasteners.md).

## License

The Mantis is a part of the [ExoGuitar](https://exoguitar.com) by Spikeon Studio. The [ExoGuitar / ExoBass Free Parts License](https://exoguitar.com/licenses/free) applies to the files of this example. The MIT license of part-grimoire does not apply to them. The text is in [`LICENSE`](LICENSE).

The license does not let you use the files for commercial purposes. To sell prints, get the Commercial License from ExoGuitar.com. If you share a remix, use the same license, start its title with "ExoGuitar", and link to ExoGuitar.com.

This example is a simpler version of the ExoGuitar Mantis v1.6:

- Two M4 screws and heat-set inserts connect the bass seam. The ExoGuitar Mantis uses a printed twist tube.
- The edges of the wings have no chamfer.
- The page has no wiring steps.
