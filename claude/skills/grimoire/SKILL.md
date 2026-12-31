---
name: grimoire
description: Make 3D-printable parts with part-grimoire. Use for a chapter, rubric.toml, an incantation, a cast, a page, a spell, reagents, a sigil, or the part-grimoire command.
---

# part-grimoire

part-grimoire is a command (`part-grimoire`) that casts a chapter into a page. A chapter is a folder with a rubric (`rubric.toml`) and an incantation (a Python file with badcad code). A page is a folder of STL, STEP, DXF, pictures, Bambu Studio print files, a reagent list (BOM), and text. The spell is the page as one zip file.

Use the grimoire terms of the user. [references/glossary.md](references/glossary.md) gives the plain meaning of each term. For example, a talisman is a printed piece and a reagent is a hardware item. A rite is an assembly step, and the familiar is Bambu Studio.

## The MCP tools

The plugin starts the part-grimoire MCP server (`part-grimoire mcp`). If its tools are there, use them in place of the shell commands. They return JSON and small pictures:

| Tool | Does the same as |
| --- | --- |
| `augur` | `part-grimoire augur` |
| `inscribe` | `part-grimoire inscribe` |
| `scry` | `part-grimoire scry` |
| `cast` | `part-grimoire cast`. It also returns a summary of each page and a small sigil. |
| `divine` | `part-grimoire divine` |
| `lore` | `part-grimoire lore` |
| `read_page` | Reads `build.json`, `bom.json`, `README.md`, and the file list of a page. |
| `view` | Returns one picture of a page: `sigil`, `unveiling`, `talisman:<name>`, or `rite:<key>`. |
| `show_page` | Shows the page to the user in an interactive viewer: the pictures, a 3D view of the bound form, and the reagent list. Only a client with MCP Apps (for example Claude Desktop) shows the viewer. Claude Code shows only its text, so use `view` there. |

If the tools are not there, the MCP server did not start. The usual cause is an install without the `mcp` extra. Use the shell commands. If the user wants the tools, tell them to install `part-grimoire[mcp]`.

## The steps

Do the steps in this sequence. Each command reads the chapter in the current folder if you do not give a chapter.

1. **Augur.** If you did not run `part-grimoire augur` in this session, run it first. Each line must say `ok` or `warn`. A `FAIL` line names a missing dependency. If the command does not exist, tell the user to install part-grimoire (see [Install](#install)). Do not install it yourself.
2. **Inscribe.** For a new part, run `part-grimoire inscribe <folder>`. It writes `rubric.toml` and `<name>.py` with an example part (a box, a cap, and four screws). Then change the example. Do not write a chapter from nothing.
3. **Edit.** Write the solids in the incantation and the settings in the rubric. Read [references/incantation.md](references/incantation.md) before you write an incantation. Read [references/rubric.md](references/rubric.md) before you add a table or a key to a rubric. The rubric refuses an unknown table or key.
4. **Scry.** Run `part-grimoire scry <chapter>`. It is fast and writes no files. It shows each talisman (exact or mesh, and the volume), each rite, and the reagent cost. Fix each error before you cast. Exit code 1 means that a reagent has no price.
5. **Cast.** Run `part-grimoire cast <chapter>`. A cast can take minutes, because it makes pictures and starts Bambu Studio. Each page path is on a line `page: <path>`, and each spell on a line `spell: <path>`.
6. **Read the page.** See [Read a page](#read-a-page).
7. **Show the pictures.** See [Show the pictures](#show-the-pictures).

If the user asks only for one step, do only that step.

## The commands

| Command | Use it to |
| --- | --- |
| `part-grimoire augur` | Check the dependencies. |
| `part-grimoire inscribe <folder> [--name NAME]` | Make a new chapter with an example part. The folder must be empty or new. |
| `part-grimoire scry [chapter]` | Read the chapter and show the talismans, the rites, and the reagent cost. No files. |
| `part-grimoire cast [chapter]` | Make the pages and the spells. |
| `part-grimoire divine [chapter]` | Find a camera for each picture and store it in `visions.toml`. |
| `part-grimoire lore machine\|process\|filament [--printer P]` | List the Bambu Studio profiles, for `[manifestation]` in the rubric. |

Useful `cast` options:

- `--force`: cast again. Without it, a cast with no change of the inputs (the same seal) does nothing.
- `--aspect AXIS=VALUE`: cast only one aspect (variant).
- `--no-manifest`: do not start Bambu Studio. The cast is faster, but the page has no print files. Use it while you change the part. Do the last cast without it.
- `--renderer soft`: use the CPU if headless OpenGL does not work.
- `--allow-mesh`: write no STEP file for a talisman that is a mesh, and show a warning.

[references/cli.md](references/cli.md) has all the options.

## Read a page

A page is in `<chapter>/pages/<name>[--<aspect>]/`. [references/page.md](references/page.md) gives the full layout. The important files are:

| File | Contents |
| --- | --- |
| `build.json` | The seal, the cameras, the `warnings`, the `slice` data (print time, filament weight, plates), and the checksum of each file. |
| `bom.json` | The reagent list (BOM): each talisman and reagent, the count, and the price. Also `bom.md` and `bom.csv`. |
| `README.md` | The page text: the description, the reagents, and the rites. |
| `images/thumbnail.png` | The thumbnail of the bound form (assembled part). |
| `images/exploded.png` | The exploded view of all the rites. |
| `images/steps/NN-<key>.png` | The exploded view of each rite. |
| `images/parts/<name>.png` | The picture of each talisman. |
| `parts/<name>.stl`, `.step` | The files of each talisman. |
| `print/<name>.gcode.3mf` | The sliced print file from Bambu Studio. |
| `guide/assembly-guide.pdf` | The assembly guide, only if the rubric has a `[guide]` table. If there is no browser, there is only the `.html` file. |

After a cast, read `build.json`. Tell the user each item in `warnings`. Give the print time and the filament weight from `slice`, and the total from `bom.json`.

## Show the pictures

Look at the pictures after each cast: open `thumbnail.png` and `exploded.png` with your file reader. Make sure that the part looks correct and that no item hides another item. If an item hides another item, use `part-grimoire divine` or store a camera (see [references/scrying.md](references/scrying.md)). The user can also find the cameras by hand with `part-grimoire gaze`, a window on their own computer (see [references/glass.md](references/glass.md)).

Show each picture that you open to the user:

- If you have a tool that sends a file to the user, send the picture with it.
- If not, give the absolute path of the picture.

## Write an incantation

The incantation has two functions. [references/incantation.md](references/incantation.md) gives all the details.

- `talismans(**aspect)` returns a dict of name to badcad Solid. Each incantation must have it.
- `ritual(talismans, **aspect)` returns a `Ritual` (`from partgrimoire import Ritual`). It puts each talisman and each reagent in its assembled location and adds the rites. It is optional. Without it, the page has no exploded views.

Rules:

- Use millimetres.
- Add a rite with `r.rite(key)` before the items that name it.
- Give each talisman in `ritual()` the same name as in `talismans()`.
- A reagent needs a `[reagents."<name>"]` table with a `kind` in the rubric, or a `solid=` argument. [references/reagents.md](references/reagents.md) lists the kinds and the prices.
- For screws, nuts, washers, and inserts, use `install()` from `partgrimoire.fasteners`. It makes the holes and the reagents. [references/fasteners.md](references/fasteners.md) gives the arguments.
- For a connection from a STEP remix file, for example a Multiboard rail, use `partgrimoire.interfaces`. The user must download the remix files: run `part-grimoire interfaces` to list the missing files and their URLs. [references/interfaces.md](references/interfaces.md) shows how to use an interface and how to add one.
- On the `occt` engine, `hull()`, `warp()`, and `smooth()` give a mesh. A mesh stops the cast unless you use `--allow-mesh`.
- The incantation can import other `.py` files from the chapter folder.
- For assembly instructions, a PDF guide, a wire table, or a labelled picture, use the `[guide]` table, `wiring()`, and `figures()`. Do not write a different document. [references/guide.md](references/guide.md) shows how.

## When a command fails

Read the one `ERROR:` line. [references/troubleshooting.md](references/troubleshooting.md) gives the cause and the fix for each message. For the familiar and the print settings, read [references/familiar.md](references/familiar.md).

## Install

part-grimoire runs on Linux with Python 3.11 or later. The user installs it with the installer, which also installs Bambu Studio:

```bash
git clone https://github.com/Spikeon-Studio/part-grimoire.git && cd part-grimoire && ./install.sh
```

[references/getting-started.md](references/getting-started.md) gives the full steps.
