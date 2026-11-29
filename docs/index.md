<p align="center"><img src="assets/logo.png" alt="part-grimoire logo" width="200"></p>

# part-grimoire documentation

part-grimoire turns a part, written as a config file and Python CAD code, into a folder with everything to make it. It operates in the terminal, on your own computer, one stage after the other.

## Start here

1. [Get started](getting-started.md): install part-grimoire, make your first chapter, and cast it.
2. [Glossary](glossary.md): the grimoire terms and their plain meaning.

## Guides

| Page | Contents |
| --- | --- |
| [The incantation](incantation.md) | The Python source: `talismans()`, `ritual()`, and the `Ritual` methods |
| [Scrying and cameras](scrying.md) | The pictures, the stored cameras, `visions.toml`, `divine`, and the optional Jev choice |
| [Reagents](reagents.md) | Hardware items, prices, the reagent list (BOM), and phantoms |
| [The familiar](familiar.md) | Bambu Studio: the backends, the profiles, and the print files |
| [The page](page.md) | The output folder, the spell, the colophon, and the seal |
| [Troubleshooting](troubleshooting.md) | Errors and their causes |

## Reference

| Page | Contents |
| --- | --- |
| [Rubric reference](rubric.md) | Each table and key of `rubric.toml`, with its type and default |
| [Command reference](cli.md) | All commands and options |

The two reference pages come from the code. Use `python -m partgrimoire.reference` to make them again after a change of the schema or the commands.
