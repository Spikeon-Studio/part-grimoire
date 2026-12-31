# Example: the sensor box

A box for a small sensor board, with an assembly guide. Use it to learn the guide: the part numbers, the wires, the figures, and the position of each talisman on the plate. It has one aspect and three rites.

The chapter is 84 lines of Python and 98 lines of TOML:

| File | Contents |
| --- | --- |
| [`rubric.toml`](rubric.toml) | The names, the tinctures, the hardware, the words of the rites, the plate, and the guide |
| [`sensor_box.py`](sensor_box.py) | The incantation: the two talismans, the ritual with its wires, and one figure |

No shop has this board. Its dimensions are only for the example.

## What one cast makes

The cast wrote this guide. Nobody edited it: [`output/guide/assembly-guide.pdf`](output/guide/assembly-guide.pdf).

![Four pages of the guide](../../docs/assets/figures/guide-pages.png)

The page text is [`output/README.md`](output/README.md). It has the same numbers, warnings, and wires as the guide.

## Cast it

```bash
cp -r examples/sensor-box ~/sensor-box
```

```bash
part-grimoire cast ~/sensor-box
```

```text
Sensor Box v1.0 → sensor-box/pages/sensor-box
[1/12] talismans — 1.4 s  base, lid
[2/12] ritual — 0.3 s  10 items, 3 rites
[3/12] STL and STEP of each talisman — 0.1 s
[4/12] glyphs (DXF outlines) — 0.6 s
[5/12] the bound form — 0.2 s
[6/12] sigil and illuminations — 0.7 s  scrying gl
[7/12] rites (exploded views) — 6.5 s  3 rites
[8/12] manifestation with the familiar (Bambu Studio) — 3.2 s  docker, 0 h 49 min, 31.3 g
[9/12] reagents (BOM) — 0.0 s  $1.06, no price: M2x6 screw, Sensor board
[10/12] the guide — 2.4 s  HTML and PDF
[11/12] page text and colophon — 0.0 s
[12/12] the spell (zip of the page) — 0.1 s  sensor-box.zip
page: sensor-box/pages/sensor-box
spell: sensor-box/pages/sensor-box.zip
```

Chrome, Chromium, Microsoft Edge, or Brave is necessary for the PDF file. Without a browser, the cast makes only the HTML file.

## What to read in the code

- `WIRES` and `pin()` give the wires and the pins. `r.wiring("wires", …)` adds them to the rite.
- The reagent `header` is a phantom, so it is not in the bill of materials. The board and its header are one item that you buy.
- `figures()` gives the figure on the cover. The text of each dimension comes from the same values as the solids.
- `[[manifestation.plates]]` in the rubric puts the base and the lid at their positions on the plate.

See [The guide](../../docs/guide.md).
