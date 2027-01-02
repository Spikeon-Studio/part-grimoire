<h1><img src="assets/headers/rubric.png" alt="Rubric reference" width="100%"></h1>

The rubric is the file `rubric.toml` in the chapter folder. You can also write it as `rubric.json`, with the same tables and keys. This page lists each table and each key. If a table or a key is not on this page, part-grimoire stops with an error. It gives the nearest name.

A key that you do not set gets its default value. A key that says **Required** must be in its table. The rubric must have the table `[chapter]`.

## [chapter]

The identity of the part, and the incantation.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `name` | a string | — | The name of the part. The page and the files use it. **Required.** |
| `version` | a string | — | The version of the part, for example `"2.1"`. **Required.** |
| `incantation` | a file path string | — | The Blood file that has `talismans()`, relative to the rubric. **Required.** |
| `title` | a string | `""` | The name in the page text. The default is `name`. |
| `description` | a string | `""` | One paragraph about the part, at the top of the page text. |
| `author` | a string | `""` | The author, in the page text and the colophon. |
| `license` | a string | `""` | The license of the part, for example `"CC-BY-4.0"`. |
| `url` | a string | `""` | A link to the part, in the page text. |
| `engine` | `"occt"` \| `"manifold"` | `"occt"` | `occt` makes exact solids and exact STEP files. `manifold` makes meshes only, and the cast writes no STEP files. |

## [materia]

The filament, for the filament weight and the cost of the talismans.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `name` | a string | `"PLA"` | The name of the filament, in the page text. |
| `density` | a number | `1.24` | The density of the filament in g/cm³, for the filament weight. |
| `price_per_kg` | a number | `20` | The filament price in dollars per kg, for a talisman that has no price in `[reagents]`. |

## [scrying]

The pictures: the default camera, the automatic camera search, the dimensions, and the style.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `camera` | `[azimuth, elevation]` | `[-50.0, 30.0]` | The default camera of all views, `[azimuth, elevation]` in degrees. Azimuth 0 looks from the front (-y), and 90 looks from the right (+x). |
| `zoom` | a number | `1` | The default zoom of all views. |
| `center` | `[x, y, z]` | — | The point at the center of the picture, `[x, y, z]` in mm. If you do not set it, the view is centered on its contents. |
| `auto` | `"off"` \| `"fit"` \| `"jev"` | `"off"` | The camera search for a view that has no stored camera. `off` uses the default camera. `fit` finds the camera that shows the items best. `jev` does `fit`, then lets Jev find from the best cameras. |
| `candidates` | a whole number | `4` | The number of best `fit` cameras that Jev finds from. |
| `renderer` | `"auto"` \| `"soft"` | `"auto"` | The two values use the CPU. |
| `size` | a whole number | `1200` | The dimension in pixels of the long side of an exploded view. |
| `sigil_size` | a whole number | `600` | The dimension in pixels of the sigil and the illuminations (square pictures). |
| `margin` | a number | `0.06` | The empty border around the contents, as a fraction of the picture dimension. |
| `supersample` | a whole number | `2` | The scrying makes each picture this many times larger, then makes it smaller. A larger value gives smoother edges but takes more time. |
| `background` | a string | `"transparent"` | `transparent`, or a colour such as `"#ffffff"`. |
| `edge_color` | a colour "#rrggbb" | `"#2b2b2b"` | The colour of the edge lines. |
| `crease_angle` | a number | `35` | Two faces that meet at more than this angle (degrees) get an edge line. |
| `lines` | true or false | `true` | Draw the dash-dot lines from each reagent to its seat in the exploded views. |
| `line_color` | a colour "#rrggbb" | `"#4a4a4a"` | The colour of the dash-dot lines. |
| `line_width` | a number | `2` | The width of the dash-dot lines, in pixels. |
| `dash` | a list of numbers | `[14.0, 4.0, 2.0, 4.0]` | The dash-dot pattern in pixels: dash, gap, dot, gap. |
| `explode` | a number | — | The explode distance in mm. If you do not set it, it is 35 % of the part dimension (minimum 10 mm). |

### View tables

A view table stores the camera of one picture. A key that it does not set comes from `[scrying]`.

#### [scrying.sigil]

The sigil: the thumbnail of the bound form.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `camera` | `[azimuth, elevation]` | — | The camera: `[azimuth, elevation]` in degrees. Azimuth 0 looks from the front (-y), and 90 looks from the right (+x). Elevation 90 looks down from above. |
| `zoom` | a number | — | The zoom factor. 1 fits the whole view in the picture; 2 shows half the width. |
| `center` | `[x, y, z]` | — | The point at the center of the picture, `[x, y, z]` in mm. If you do not set it, the view is centered on its contents. |

#### [scrying.unveiling]

The unveiling: the exploded view of all rites.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `camera` | `[azimuth, elevation]` | — | The camera: `[azimuth, elevation]` in degrees. Azimuth 0 looks from the front (-y), and 90 looks from the right (+x). Elevation 90 looks down from above. |
| `zoom` | a number | — | The zoom factor. 1 fits the whole view in the picture; 2 shows half the width. |
| `center` | `[x, y, z]` | — | The point at the center of the picture, `[x, y, z]` in mm. If you do not set it, the view is centered on its contents. |
| `explode` | a number | — | The explode distance of the unveiling in mm. |

#### [scrying.talismans."<talisman>"]

One table for each talisman name: the camera of its illumination.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `camera` | `[azimuth, elevation]` | — | The camera: `[azimuth, elevation]` in degrees. Azimuth 0 looks from the front (-y), and 90 looks from the right (+x). Elevation 90 looks down from above. |
| `zoom` | a number | — | The zoom factor. 1 fits the whole view in the picture; 2 shows half the width. |
| `center` | `[x, y, z]` | — | The point at the center of the picture, `[x, y, z]` in mm. If you do not set it, the view is centered on its contents. |

## [page]

What the cast makes, and where.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `outputs` | list of strings | `["stl", "step", "glyphs", "bound", "sigil", "illuminations", "rites", "unveiling", "manifestation", "reagents", "text", "guide", "spell"]` | The outputs that the cast makes. Remove an output from the list to skip it. `stl`, `step`, `glyphs`, `bound`, `sigil`, `illuminations`, `rites`, `unveiling`, `manifestation`, `reagents`, `text`, `guide`, `spell`. |
| `folder` | a string | `"pages"` | The folder for the pages, relative to the chapter. The `--out` option overrides it. |
| `numbers` | true or false | `false` | Also make the exploded view with a number at each part. The bill of materials shows the same numbers. If the cast makes the guide, it always does this. |

## [guide]

The assembly guide: an HTML file and a PDF file. The page [The guide](guide.md) shows how to use it.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `enabled` | true or false | `true` | Make the guide. If the rubric has no `[guide]` table, the cast makes no guide. |
| `subtitle` | a string | `""` | One or two sentences below the title on the cover. The default is the `description` of the chapter. |
| `cover` | a string | `""` | The name of the figure on the cover, from `figures()` of the incantation. The default is the picture of the assembled part. |
| `paper` | `"letter"` \| `"a4"` | `"letter"` | The paper of the PDF file. |
| `facts` | a list of rows with 2 strings | `[]` | The table on the cover: `[["Tilt", "0 to 30 degrees"], ...]`. |
| `tools` | a list of strings | `[]` | The tools that the reader must have. |
| `material` | a list of rows with 2 strings | `[]` | Other material that is not in the bill of materials: `[["Foam tape", "1 mm thick, 500 mm long"], ...]`. |
| `checks` | a list of rows with 3 strings | `[]` | The dimensions that the reader must measure before the print: `[["Thread of the button", "16.0 or less", "Change BUTTON_HOLE"], ...]`. The columns are the dimension, the correct value, and the action for a different value. |
| `checks_text` | a string | `""` | The text above the table of the dimensions to measure (Markdown). |
| `notes` | a string | `""` | More text at the end of the page "Before you start" (Markdown). |
| `pages` | a list of tables | `[]` | More pages. See `[[guide.pages]]` below. |

### [[guide.pages]]

One table for each page that you add to the guide. The pages stay in the sequence of the tables.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `title` | a string | — | The heading of the page. **Required.** |
| `place` | `"start"` \| `"end"` | `"end"` | `start` puts the page before the steps, and `end` puts it after the steps. |
| `blocks` | a list of tables | `[]` | The contents: one `[[guide.pages.blocks]]` table for each block. |

### [[guide.pages.blocks]]

One table for each block of the page above it. A block has a figure, a text, or the two.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `figure` | a string | `""` | The name of a figure from `figures()` of the incantation. |
| `text` | a string | `""` | The text (Markdown): paragraphs, `###` headings, lists, tables, and `**bold**` text. |
| `beside` | true or false | `false` | Put the figure on the left side of the text, not above it. |

## [glyphs]

The DXF outlines of the talismans.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `bed_lift` | a number | `0.05` | The height in mm above the bottom of a talisman of the cut for the `BED` layer. |

## [manifestation]

The print files from the familiar (the slicer). If the incantation has the function `prints`, these values are the default values of its prints. See [The prints](prints.md).

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `enabled` | true or false | `true` | Call the familiar. `false` is the same as removing `manifestation` from `[page] outputs`. |
| `familiar` | `"bambu"` \| `"anycubic"` | `"bambu"` | The slicer: `bambu` is Bambu Studio. `anycubic` is Anycubic Slicer Next, for Anycubic printers and for Makeronline. The profile names are different in each slicer. |
| `printer` | a string | `"Bambu Lab P1S 0.4 nozzle"` | The machine profile. `part-grimoire lore machine` lists them. |
| `process` | a string | `"0.20mm Standard @BBL X1C"` | The process profile. If it does not fit the printer, the familiar uses the same profile for that printer. |
| `filament` | a string | `"Bambu PLA Basic @BBL X1C"` | The filament profile. If it does not fit the printer, the familiar uses the same profile for that printer. |
| `tincture` | a colour "#rrggbb" | `"#8f9296"` | The filament colour in the print project. |
| `bed_type` | a string | `""` | The bed plate, for example `"Textured PEI Plate"`. Empty uses the default of the printer. |
| `arrange` | true or false | `true` | Let the familiar arrange the talismans on the plates. |
| `orient` | true or false | `true` | Let the familiar turn each talisman to its best print orientation. |
| `slice` | true or false | `true` | Also slice the plates into a G-code 3MF, with the print time and filament. |
| `timeout` | a whole number | `900` | The maximum time in seconds for one call of the familiar. |
| `settings` | a table | `{}` | Process settings that replace the values of the process profile, with the names that the slicer uses, for example `sparse_infill_density = "15%"`. |
| `plates` | a list of tables of talisman name = position | `[]` | The position of each talisman, with one `[[manifestation.plates]]` table for each plate: `lid = [128, 90]` is the center of the talisman on the plate in mm, and `lid = [128, 90, 45]` also turns it by 45 degrees. Then the familiar does not arrange or orient the talismans. |
| `gap` | a number | `1` | The smallest gap in mm between two talismans on a plate of `plates`. |

### [[manifestation.plates]]

One table for each plate, with the position of each talisman on it. If you use it, each talisman must have one position. The cast stops if a talisman is not fully on the bed, or if two talismans are nearer than `gap`.

```toml
[[manifestation.plates]]
base = [128, 90]
lid = [128, 170, 45]

[[manifestation.plates]]
latch = [128, 128]
```

## [aspects]

One key for each axis. The value is the list of values of that axis. The cast makes one page for each combination of values.

```toml
[aspects]
cable = [4, 6, 8]
finish = ["matte", "silk"]
```

The incantation gets the values of one combination in its structure `Aspect`: `talismans(aspect)` and `ritual(parts, aspect)`. See [The incantation](incantation.md#the-functions).

## [tinctures]

One key for each talisman name, and `default`. The value is a colour. A talisman with no tincture gets `default`, and the default of `default` is `"#8f9296"`.

```toml
[tinctures]
default = "#8f9296"
latch = "#d2691e"
```

## [reagents."<name>"]

One table for each reagent or talisman name. A table with `kind` gives a reagent shape. A table with `price` gives the price of a reagent or a talisman. A table can have the two.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `kind` | one of the permitted values | — | The shape of the reagent. See the reagent kinds. |
| `price` | a number | — | The price in dollars of one pack. |
| `pack` | a whole number | `1` | The number of items in one pack. |
| `url` | a string | `""` | A link to buy the item. The reagent list links it. |
| `notes` | a string | `""` | A note for the reagent list. |
| `tincture` | a colour "#rrggbb" | — | The colour of the reagent in the pictures. |
| `label` | a string | `""` | The name of the item in the parts list of the guide. The default is the name of the item. |
| `same_as` | a string | `""` | The name of an item that is the same. The two items get one number and one line in the parts list of the guide. |
| `fastener` | true or false | — | A fastener gets a letter in the numbered exploded view, and other items get a number. The default comes from `kind`: screws, nuts, washers, and inserts are fasteners. |
| `row` | `"top"` \| `"bottom"` | — | The row of the number in the numbered exploded view: above or below. In a tall picture, `top` is the left side and `bottom` is the right side. The default is automatic. |

The keys `label`, `same_as`, `fastener`, and `row` also work for a talisman: use its name.

All other keys of a reagent table are the dimensions of its kind, in mm.

### Reagent kinds

Each kind has its seat at the origin and its axis along +z. The axis points out of the part.

| `kind` | Dimensions (mm) | Colour |
| --- | --- | --- |
| `bolt` | `d`, `length`, `s` (automatic), `head_h` (automatic) | `#b8bcc2` |
| `extrusion` | `length`, `series` (default `"2020"`) | `#9ea3a8` |
| `flat_washer` | `size`, `system` (default `"metric"`) | `#b8bcc2` |
| `heat_set_insert` | `size`, `system` (default `"metric"`) | `#c9a54a` |
| `hex_nut` | `size`, `system` (default `"metric"`) | `#b8bcc2` |
| `insert` | `d`, `length`, `bore` (automatic) | `#c9a54a` |
| `jack` | `d` (automatic), `length` (automatic), `thread` (automatic), `nut` (automatic) | `#b8bcc2` |
| `machine_screw` | `size`, `length`, `head` (default `"socket"`), `bit` (default `"hex"`), `tip` (default `"flat"`), `thread` (default `"coarse"`), `thread_length` (default `"full"`), `system` (default `"metric"`) | `#b8bcc2` |
| `magnet` | `d`, `h` | `#6f747c` |
| `nut` | `d`, `s` (automatic), `h` (automatic) | `#b8bcc2` |
| `pad` | `d`, `t` | `#3a3d42` |
| `rod` | `d`, `length` | `#b8bcc2` |
| `screw` | `d`, `length`, `head_d` (automatic), `head_h` (automatic) | `#b8bcc2` |
| `square_nut` | `size`, `system` (default `"metric"`) | `#b8bcc2` |
| `strap_button` | `d` (automatic), `h` (automatic), `neck` (automatic), `screw` (automatic) | `#3a3d42` |
| `t_nut` | `size` (default `"M5"`), `style` (default `"slide_in"`), `series` (default `"2020"`) | `#b8bcc2` |
| `washer` | `d`, `od` (automatic), `t` (automatic) | `#b8bcc2` |

## [rites.<key>]

One table for each rite key. The key is the key that the incantation gives to `rite()`.

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `title` | a string | `""` | The heading of the rite in the page text. |
| `text` | a string | `""` | The instructions of the rite, below its exploded view. |
| `warnings` | a list of strings | `[]` | Warnings above the instructions: a danger for the reader or for the parts. |
| `cautions` | a list of strings | `[]` | Cautions above the instructions: an error that is easy to make. |
| `camera` | `[azimuth, elevation]` | — | The camera: `[azimuth, elevation]` in degrees. Azimuth 0 looks from the front (-y), and 90 looks from the right (+x). Elevation 90 looks down from above. |
| `zoom` | a number | — | The zoom factor. 1 fits the whole view in the picture; 2 shows half the width. |
| `center` | `[x, y, z]` | — | The point at the center of the picture, `[x, y, z]` in mm. If you do not set it, the view is centered on its contents. |
| `explode` | a number | — | The explode distance of this rite in mm. |
| `after` | a string | — | Makes this rite a free rite of the rubric, after the rite with this key (`"start"`: before all rites). A free rite shows all the items at their assembled positions, and `items` moves them. Use it for a rite that the incantation does not define. The scrying glass writes it. |
| `hide` | a list of strings | — | The item names that the exploded view of this rite does not show. |
| `items` | a table of item name = number | — | The explode factor of each item of this rite, by item name: `{"M3x10 screw" = 1.8}`. It replaces the `explode=` of the item in the incantation. An item moves its factor times the explode distance along its line. The scrying glass writes it. |

## visions.toml

`part-grimoire divine` writes the cameras that it finds to `visions.toml` in the chapter folder. The file has the tables `[sigil]`, `[unveiling]`, `[talismans."<talisman>"]`, and `[rites."<key>"]`, with the keys of the view tables. You can edit the file by hand. A value in the rubric overrides the same value in `visions.toml`.
