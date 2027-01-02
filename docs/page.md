<h1><img src="assets/headers/page.png" alt="The page" width="100%"></h1>

A cast writes one page for each aspect. A page is a folder in `<chapter>/pages/` (`[page] folder` changes the name, and `--out` changes the location). The name of a page is the name of the chapter and the tag of the aspect, for example `cable-clip--cable-8`.

## The contents

```
pages/
├── cable-clip--cable-8.zip           the spell: the page as one zip file
└── cable-clip--cable-8/              the page
    ├── README.md                     the page text
    ├── build.json                    the build hash, cameras, warnings, slice data, file checksums
    ├── bom.csv  bom.json  bom.md     the bill of materials
    ├── parts/       base.stl  base.step  latch.stl  latch.step
    ├── outlines/    base.dxf  latch.dxf
    ├── assembly/    cable-clip.stl  cable-clip.3mf  cable-clip.step
    ├── images/      thumbnail.png  exploded.png  exploded-numbered.png
    │   ├── parts/   base.png  latch.png
    │   ├── pauses/  01-base.png        (pauses of the print, with entrapped items)
    │   ├── wiring/  02-wires.png       (rites with wires)
    │   ├── figures/ box.png            (figures of the guide)
    │   └── steps/   01-magnet.png  02-latch.png
    ├── print/       cable-clip.3mf  cable-clip.gcode.3mf
    └── guide/       assembly-guide.html  assembly-guide.pdf
```

`exploded-numbered.png`, `wiring/`, `figures/`, and `guide/` are there only if the chapter uses them. See [The guide](guide.md).

![The page of the my-box chapter.](assets/figures/term-page-tree.png)

*The page of the my-box chapter.*

## The outputs

`[page] outputs` selects the outputs. The default is all of them.

| Output | Files |
| --- | --- |
| `stl` | `parts/<name>.stl` |
| `step` | `parts/<name>.step` (exact solids only) |
| `glyphs` | `outlines/<name>.dxf` |
| `bound` | `assembly/<name>.stl`, `.3mf`, `.step`: the bound form (assembled part) |
| `sigil` | `images/thumbnail.png` |
| `illuminations` | `images/parts/<name>.png` |
| `rites` | `images/steps/NN-<key>.png`, `images/wiring/NN-<key>.png` for each rite with wires, and `images/pauses/NN-<talisman>.png` for each pause of the print |
| `unveiling` | `images/exploded.png` |
| `manifestation` | `print/<name>.3mf` and `.gcode.3mf`. With [the function `prints`](prints.md), these two files for each print. |
| `reagents` | `bom.csv`, `bom.json`, `bom.md` |
| `text` | `README.md` |
| `guide` | `guide/assembly-guide.html` and `.pdf`, only if the rubric has a `[guide]` table |
| `spell` | `<page>.zip` next to the page |

The page always has `build.json`. The manifestation uses the STL files. Thus the cast makes them for the familiar, also if `stl` is not in the list. The cast also makes the pictures that the guide shows, if they are not in the list.

The key `[page] numbers` makes `images/exploded-numbered.png`: the exploded view with the numbers of the bill of materials. The cast always makes it for the guide.

## The glyphs

The glyph of a talisman is a DXF file in millimetres, in the x-y frame of the talisman. It has two layers of closed polylines:

| Layer | Contents |
| --- | --- |
| `SHADOW` | The outline of the talisman seen from above (+z): all the material, at all heights |
| `BED` | The cut `[glyphs] bed_lift` mm (default 0.05) above the bottom of the talisman: the shape of the first printed layer |

![The glyphs of the cable-clip example. Black is SHADOW, and gold is BED.](assets/figures/glyph-layers.png)

*The glyphs of the cable-clip example. Black is SHADOW, and gold is BED.*

![A talisman with a step at its bottom. bed_lift sets the height of the BED cut.](assets/figures/bed-lift.png)

*A talisman with a step at its bottom. bed_lift sets the height of the BED cut.*


## The colophon

`build.json` records how the cast made the page:

| Key | Meaning |
| --- | --- |
| `name`, `version`, `variant` | The part, its version, and the aspect values of this page. |
| `author`, `license` | From `[chapter]`. |
| `build_hash` | The seal: the digest of the inputs (see below). |
| `part-grimoire` | The version of part-grimoire. |
| `auto` | The `auto` mode of the cast. |
| `cameras` | The camera, zoom, and center that each view used. |
| `warnings` | The warnings of the cast, for example the talismans with no STEP file. |
| `slice` | The print time, the filament weight, and the number of plates from the familiar. `each` gives the time and the filament of each plate. |
| `prints` | Only with [the function `prints`](prints.md): the same data for each print project, the mass of each filament, and the number of filament changes. |
| `files` | The MD5 checksum of each file of the page. |

![The colophon of the my-box page. The picture shows only the first files of the list.](assets/figures/term-colophon.png)

*The colophon of the my-box page. The picture shows only the first files of the list.*


![The spell holds all the files of the page.](assets/figures/term-spell.png)

*The spell holds all the files of the page.*

## The seal

The seal is a digest of:

- the version of part-grimoire,
- the `auto` mode,
- the rubric,
- `visions.toml`,
- each file in the chapter (not in the pages folder) that is a `.blood` file or that the incantation can use: a drawing, a font, or a solid.

If the seal of the inputs did not change, the cast does not cast the page again. Use `--force` to cast it again. For example, use it after a change of `~/.config/part-grimoire/settings.toml`, because the seal does not include that file.

## A safe write

The cast writes each page to a temporary folder next to the page (`.<page>.partial`). It replaces the page only after the last stage. Thus, if a cast stops with an error, the previous page stays.
