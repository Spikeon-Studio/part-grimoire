<h1><img src="assets/headers/guide.png" alt="The guide" width="100%"></h1>

The guide is an assembly guide for the person who builds the part. It is one PDF file that you can print. It has a cover, a parts list with a numbered exploded view, the print settings, and the steps.

![Four pages of the guide of the sensor-box example.](assets/figures/guide-pages.png)

*Four pages of the guide of the [sensor-box example](../examples/sensor-box/README.md).*

The facts come from the cast: the pictures, the counts, the part numbers, the print time, and the filament weight. The rubric gives only the words. Thus the guide stays correct after a change of the part.

## Make a guide

Add a `[guide]` table to the rubric. No key is necessary in it. Then cast the chapter:

```toml
[guide]
```

The cast writes two files:

| File | Contents |
| --- | --- |
| `guide/assembly-guide.html` | The guide as one HTML file. The pictures are in the file. |
| `guide/assembly-guide.pdf` | The same guide on paper pages. |

With no `[guide]` table, the cast makes no guide.

## The browser for the PDF file

The cast uses a browser on your computer to make the PDF file: Chrome, Chromium, Microsoft Edge, or Brave. `part-grimoire augur` shows the browser that it finds.

If there is no browser, the cast writes only the HTML file and shows a warning. To make a PDF file by hand, open the HTML file in a browser and print it. After you install a browser, cast again with `--force`, because the seal does not include the browser.

The environment variable `PART_GRIMOIRE_BROWSER` sets the path of the browser. The value `none` stops the PDF file.

Some browsers can not make the file:

- Chrome does not start as the `root` user, for example in a container.
- A browser from a snap package can not write to some folders.

If you have one of these problems, set `PART_GRIMOIRE_BROWSER` to a different browser.

## The pages

| Page | Contents | Where the contents come from |
| --- | --- | --- |
| Cover | The title, a picture, the facts, and the list of the steps | `[chapter]`, and `subtitle`, `cover`, and `facts` in `[guide]` |
| All the parts | The numbered exploded view and the parts list | The ritual and `[reagents]` |
| Before you start | The tools, other material, the dimensions to measure, the plates, and the print settings | `tools`, `material`, `checks`, and `notes` in `[guide]`, and the sliced file |
| The steps | One block for each rite: the picture, the parts that you need, the warnings, and the instructions | The ritual and `[rites.<key>]` |
| Your pages | Figures and text | `[[guide.pages]]` |

The [rubric reference](rubric.md#guide) gives each key. This is the `[guide]` table of the example:

```toml
[guide]
subtitle = "Assembly guide for the box of the sensor board."
cover = "box"
facts = [
    ["Dimensions", "70 x 50 x 25 mm"],
    ["Supply", "3.3 V"],
]
tools = ["Hex key, 2 mm", "Hex key, 1.5 mm"]
material = [["Jumper wires", "4 pieces, with a female plug"]]
checks = [["Holes of the board, center to center", "48 mm", "Change `POSTS`"]]
```

### Text

The text of the guide is a small part of Markdown:

- Paragraphs, and `###` headings
- Lists with `-` or `1.`, with one level
- Tables
- `> ` for a box
- `**bold**`, `*italic*`, code in backticks, and links that start with `https://`

## The numbers of the parts

The numbered exploded view shows a number at each part. The parts list, the steps, and the bill of materials use the same numbers.

![The numbered exploded view of the sensor-box example.](assets/figures/guide-numbers.png)

*The numbered exploded view of the sensor-box example.*

- A black number is a talisman.
- A white number is a reagent.
- A letter in the colour of the reagent is a fastener: a screw, a nut, a washer, or an insert.

The numbers start at the first rite. To change how an item shows in the guide, add keys to its `[reagents."<name>"]` table. This also works for a talisman:

```toml
[reagents.lid]
label = "Lid"

[reagents."left clip"]
label = "Clip"

[reagents."right clip"]
same_as = "left clip"
```

| Key | Use |
| --- | --- |
| `label` | A better name for the reader. |
| `same_as` | Two items that are the same get one number. |
| `fastener` | `true` gives a letter, and `false` gives a number. |
| `row` | The side of the picture where the number goes. |

If the exploded view hides an item, the cast shows a warning with the number of the item. Then change the camera in `[scrying.unveiling]`, or move the item with `place` in the [incantation](incantation.md#control-the-pictures).

To make the numbered view without a guide, set `numbers = true` in `[page]`. The cast then writes `images/exploded-numbered.png`.

## Warnings and cautions

Put them in the table of the rite. The guide and the page text show them above the instructions:

```toml
[rites.wires]
title = "Connect the wires"
warnings = ["Disconnect the power before you connect a wire."]
cautions = ["Do not touch the sensor. Hold the board at its edges."]
```

Use a warning for a risk to the reader or to the parts. Use a caution for an error that is easy to make.

## Wires

A rite can have a wire table and a picture of the connector. Call `wiring()` in the ritual:

```text
priv fn wires() -> Vec<grimoire.Wire> {
    [
        grimoire.Wire { name: "VCC", pin: .Number(1), signal: "3.3 V", color_name: "red", color: "#cf2a27" },
        grimoire.Wire { name: "GND", pin: .Number(6), signal: "Ground", color_name: "black", color: "#26282c" },
    ]
}

/// The point of a pin of the connector. It has two rows.
priv fn pin(n: i64) -> (f64, f64, f64) { (2.54 * (((n - 1) / 2).to_f64() - 2.0), 14.0 - 2.54 * ((n - 1) % 2).to_f64(), 16.5) }

pub fn ritual(parts: grimoire.Talismans) -> grimoire.Ritual fails { grimoire.Error } {
    let r = grimoire.Ritual.new()
    r.rite("wires")?
    …
    r.wiring("wires", wires(), [(.Number(n), pin(n)) for n in 1..11i64], show: .Some(["Sensor board", "header"]),
        marks: [grimoire.callout((0.0, -5.0, 11.0), "Sensor", (1.04, 0.62))])?
    r
}
```

![The wiring of the sensor-box example. The connector below the board shows each pin and each wire.](assets/figures/guide-wiring.png)

*The wiring of the sensor-box example. The connector below the board shows each pin and each wire.*

| Argument | Meaning |
| --- | --- |
| `rite` | The key of the rite. |
| `wires` | A list of `grimoire.Wire { name, pin, signal, color_name, color, label }`. Only `name` and `pin` are necessary. `color_name` is the word for the reader, and `color` is the `"#rrggbb"` value. `label` is a short name for the picture. `pin` is the number of the pin, such as `.Number(17)`, or its name on the board, such as `.Name("3V3")`. |
| `pins` | A list of the pins of the connector. Each one is a pin and its point `(x, y, z)` in the bound form. Give all the pins, also the pins with no wire. |
| `show` | The names of the items in the picture: `.Some(["board"])`. The default is all the items that the rite does not move. |
| `camera` | `.Some((azimuth, elevation))`. The default looks from above. It must show the pins in one or two rows. |
| `marks` | Labels in the picture: a list of `grimoire.callout(…)`. |

The cast stops if two wires use one pin. It also stops if the connector does not have the pin of a wire. The page text and the guide get the same table.

In the guide, a step with wires shows the wire picture and not the exploded view. If you also install items, use a different rite for them.

## Figures

A figure is a picture with labels and dimensions. The incantation makes it. Add the function `figures()`:

```text
pub fn figures(parts: grimoire.Talismans) -> Vec<(str, grimoire.Figure)> fails { grimoire.Error } {
    let box = grimoire.Figure {
        objects: [("base", parts.solid("base")?, "#59636f"), ("lid", parts.solid("lid")?, "#c77f2a")],
        camera: (-35.0, 30.0), size: 1200, text_size: 44.0,
        marks: [
            grimoire.dimension((-35.0, -25.0, 0.0), (35.0, -25.0, 0.0), "70 mm", (0.0, 0.09)),
            grimoire.callout((0.0, 0.0, 25.0), "Keep these openings free", (0.45, -0.06)),
        ],
    }
    [("box", box)]
}
```

`figures()` gets the same arguments as `ritual()`. It gives a list of names, each with its `grimoire.Figure`. The cast makes only the figures that the guide shows.

![The figure "box" of the sensor-box example, with two dimensions and one callout.](assets/figures/guide-figure.png)

*The figure "box" of the sensor-box example, with two dimensions and one callout.*

| Object | Arguments |
| --- | --- |
| `grimoire.Figure` | `objects`: a list of `(name, solid, "#rrggbb")`. `camera`, `zoom`, `center`, and `margin` as in [Scrying](scrying.md). `size`: the long side in pixels. `text_size`: the height of the text in pixels. `marks`: a list of the two objects below. `caption`: the text below the figure. |
| `grimoire.callout(point, text, at, anchor: .Start)` | `point`: the point `(x, y, z)` in mm. `text`: the label. `at`: the position of the label. `anchor`: `.Start` or `.End`, the side of the text that is at `at`. |
| `grimoire.dimension(start, end, text, offset)` | `start` and `end`: the two points in mm. `text`: the value, for example `"70 mm"`. `offset`: moves the line away from the points. |

`at` and `offset` are fractions of the picture. `(0, 0)` is the top left corner, and `(1, 1)` is the bottom right corner. If a label is not in the picture, for example at `(1.1, 0.5)`, the picture becomes larger.

> **Caution:** Calculate the text of a dimension from the same constant as the solid, for example `"$LENGTH mm"`. For a size of type `f64`, the text has a decimal point. The cast does not measure the solid.

## More pages

Each `[[guide.pages]]` table adds a page. Each `[[guide.pages.blocks]]` table below it adds a figure, a text, or the two:

```toml
[[guide.pages]]
title = "Location"
place = "end"

[[guide.pages.blocks]]
figure = "box"
beside = true
text = """
### Where to put the box

- Put the box in the shade.
- Keep 20 mm or more of free space above the lid.
"""
```

`place = "start"` puts the page before the steps. `beside = true` puts the figure on the left side of the text.

## The plates

The page "Before you start" shows each plate of the print file, with its talismans, its time, and its filament. With no print file, the page does not have this table. To set the position of each talisman, use [`[[manifestation.plates]]`](familiar.md#the-position-of-each-talisman).
