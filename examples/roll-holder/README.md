# Example: a Multiboard roll holder

A holder for a row of 5 in toilet paper rolls on a [Multiboard](https://multibuild.io) wall. Two 3/4 in wooden dowels go through two end brackets. The rolls lie on the dowels, with their holes along the wall. Print the bracket two times: one for each end.

This example shows the [interfaces](../../docs/interfaces.md). The back of each bracket has a 3-slot Lite Rail channel from the Multiboard remix files. The bracket slides down onto three Lite Fix-Points on a tile.

| File | Contents |
| --- | --- |
| [`rubric.toml`](rubric.toml) | The name, the dowel, the step text, the material, and the printer |
| [`holder.blood`](holder.blood) | The incantation: the ritual with the Fix-Points, the dowels, and the rolls |
| [`bracket.blood`](bracket.blood) | The bracket with its rail channel |
| [`wall.blood`](wall.blood) | The Fix-Points, the wall, and the rolls for the pictures |
| [`sizes.blood`](sizes.blood) | The dimensions |
| [`package.blood`](package.blood) | Only for work on part-grimoire itself. A chapter does not need this file. |

## Download the remix files first

This chapter does not cast until you download the Multiboard rail files. Their license does not let part-grimoire include them.

1. Run `part-grimoire interfaces`. It gives the folder and the download URL.
2. Download "Rails - STEP Remixing Files" from Thangs.
3. Put the four STEP files in `<remix library>/multiboard/`.

See [Download the files that you use](../../docs/interfaces.md#download-the-files-that-you-use).

## The design

| Value | | Why |
| --- | --- | --- |
| Rolls | 5 in (127 mm) diameter | |
| Dowels | 3/4 in (19.05 mm), holes 19.55 mm | A sliding fit for a wooden dowel. A 1.5 mm chamfer at each end of a hole helps you start the dowel. |
| Dowel centers | 48.5 mm and 108.5 mm from the back of the bracket, 60 mm apart | A roll touches the two dowels. Its axis is 78.5 mm from the back. |
| Gap from the back of the bracket to a roll | 15 mm | The rolls do not touch the wall. The Fix-Points add more gap. |
| Rail | 3 slots of the Lite Rail, 25 mm apart | The top of the channel is closed. The bottom is open. |
| Bracket distance | 22 grid units (550 mm), center to center | The two lines of Fix-Points must be on the 25 mm grid |
| Dowel length | 586 mm | 5 mm comes out at each end |
| Bracket | 123 × 26 × 90 mm, PETG | The slicer lays it on its side, so the layers are along the arm |
| Frame | Ribs 5 mm wide, with windows between them | Solid walls are stronger than infill, and the bracket uses less filament |
| Edges | 2 mm round corners on the outline | The faces on the bed and on top stay flat, with sharp edges |
| Supports | Tree supports, slim style, on the build plate only | No support goes into the rail channel |

To change the size of the rolls or the gap, change the constants in `sizes.blood`. The rolls in the pictures are phantoms: they are not in the reagent list. The Fix-Points in the pictures are simple stand-in shapes.

## Cast it

```bash
part-grimoire cast examples/roll-holder
```

The cast writes the page to `examples/roll-holder/pages/`. The bracket contains Multiboard geometry. Share the page only as the MultiBuild licence permits for a remix. For this reason, the repository does not keep the page of this example.
