<h1><img src="assets/headers/index.png" alt="part-grimoire documentation" width="100%"></h1>

You write a part as a config file and CAD code. The code is in the language [Blood](https://github.com/anomalyco/blood). part-grimoire makes a folder with all that you need to make the part. It operates in the terminal, on your own computer, one stage after the other.

![A chapter (left) and some of the files that the cast makes from it (right).](assets/figures/overview.png)

*A chapter (left) and some of the files that the cast makes from it (right).*

## Start here

1. [Get started](getting-started.md): install part-grimoire, make your first chapter, and cast it.
2. [Glossary](glossary.md): the grimoire terms and their plain meaning.

## Guides

| Page | Contents |
| --- | --- |
| [The incantation](incantation.md) | The Blood code: `talismans()`, `ritual()`, and the methods of `Ritual` |
| [Blood for a chapter](blood.md) | The rules of the language, the tests, the errors, and how to change a chapter from version 1 |
| [The scrying glass](glass.md) | The window of `part-grimoire gaze`: cameras, exploded views, steps, the page text, the pictures, the reagents, and the cast |
| [Scrying and cameras](scrying.md) | The pictures, the stored cameras, `visions.toml`, `divine`, and the optional Jev choice |
| [Reagents](reagents.md) | Hardware items, prices, the reagent list (BOM), and phantoms |
| [Fasteners](fasteners.md) | Metric and imperial screws, nuts, washers, and inserts, rails and T-nuts, and `install()` for their holes |
| [Shells and outlines](shells.md) | Hollow pieces from a DXF outline, back covers with screws or clips, knockouts, and panel holes |
| [Interfaces](interfaces.md) | Connection shapes from STEP remix files, for example the Multiboard rails. You download the files. Add your own interfaces as plugins. |
| [The familiar](familiar.md) | Bambu Studio: the backends, the profiles, and the print files |
| [The prints](prints.md) | The function `prints()`: more filaments, modifiers, bodies, mixed filaments, and plates |
| [The guide](guide.md) | The assembly guide as a PDF file: part numbers, warnings, wires, figures, and more pages |
| [The page](page.md) | The output folder, the spell, the colophon, and the seal |
| [Troubleshooting](troubleshooting.md) | Errors and their causes |

## Reference

| Page | Contents |
| --- | --- |
| [Rubric reference](rubric.md) | Each table and key of `rubric.toml`, with its type and default |
| [Command reference](cli.md) | All commands and options |
| [Part specs](specs.md) | The package `spec`: a part from a JSON file, for a program that writes parts |
| [Development](development.md) | How to build part-grimoire, its tests, and the comparison with version 1 |
| [Releases](releasing.md) | The version, the Release workflow, and how Jev sets the level |
