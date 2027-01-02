---
name: grimoire
description: Make 3D-printable parts with part-grimoire. Use for a chapter with .blood files, rubric.toml, an incantation, a cast, a page, or the part-grimoire command.
---

# part-grimoire

part-grimoire is a command (`part-grimoire`) that casts a chapter into a page. A chapter is a folder with a rubric (`rubric.toml`) and an incantation (one or more `.blood` files). A page is a folder of STL, STEP, DXF, pictures, Bambu Studio print files, a reagent list, and text. The spell is the page as one zip file.

An incantation is code in the language Blood. If a chapter has a `.py` incantation, it is for version 1 of part-grimoire. Change it as [references/blood.md](references/blood.md#chapters-from-version-1) tells you.

Use the grimoire terms of the user. [references/glossary.md](references/glossary.md) gives the plain meaning of each term. For example, a talisman is a printed piece and a reagent is a hardware item. A rite is an assembly step, and the familiar is Bambu Studio.

## The MCP tools

The plugin starts the MCP server (`part-grimoire mcp`). If its tools are there, use them in place of the shell commands. They return JSON and small pictures:

| Tool | Function |
| --- | --- |
| `augur` | Check the dependencies. |
| `inscribe` | Make a new chapter with an example part. |
| `scry` | Read the chapter and show the talismans, the rites, and the cost. No files. |
| `cast` | Make the pages. It also returns a summary of each page and a small sigil. |
| `divine` | Find a camera for each picture and store it in `visions.toml`. |
| `lore` | List the profiles of the slicer. |
| `read_page` | Read `build.json`, `bom.json`, `README.md`, and the file list of a page. |
| `view` | Get one picture of a page: `sigil`, `unveiling`, `numbered`, `talisman:<name>`, `rite:<key>`, `wiring:<key>`, or `figure:<name>`. |
| `show_page` | Show the page to the user in a viewer. Only a client with MCP Apps shows it. In Claude Code, use `view`. |

The server does one request at a time. A cast can take a minute, and the server gives no answer to a different request in that time.

## The steps

Do the steps in this sequence. Each command reads the chapter in the current folder if you do not give a chapter.

1. **Augur.** If you did not run `part-grimoire augur` in this session, run it first. Each line must say `ok` or `warn`. A `FAIL` line names a missing dependency. Show the line to the user. Do not install it yourself.
2. **Inscribe.** For a new part, run `part-grimoire inscribe <folder>`. It writes `rubric.toml` and `<name>.blood` with an example part. Then change the example. Do not write a chapter from nothing.
3. **Edit.** Write the solids in the incantation and the settings in the rubric. Before you write an incantation, read [references/incantation.md](references/incantation.md) and [references/blood.md](references/blood.md). Before you add a table or a key to a rubric, read [references/rubric.md](references/rubric.md). The rubric refuses an unknown table or key.
4. **Scry.** Run `part-grimoire scry <chapter>`. It takes some seconds and writes no files. It shows each talisman (exact or mesh, and the volume) and each rite. It also shows the cost of the reagents and the filament. Correct each error before you cast. Exit code 1 without an error means that a reagent has no price.
5. **Cast.** Run `part-grimoire cast <chapter>`. Each page path is on a line `page: <path>`, and each spell on a line `spell: <path>`.
6. **Read the page.** See [Read a page](#read-a-page).
7. **Show the pictures.** See [Show the pictures](#show-the-pictures).

If the user asks only for one step, do only that step.

## The commands

`part-grimoire <command> --help` shows all the options.

| Command | Use it to |
| --- | --- |
| `part-grimoire augur` | Check the dependencies. |
| `part-grimoire inscribe <folder> [--name NAME]` | Make a new chapter. The folder must be empty or new. |
| `part-grimoire scry [chapter]` | Examine the chapter. No files. |
| `part-grimoire cast [chapter]` | Make the pages and the spells. |
| `part-grimoire divine [chapter]` | Find a camera for each picture. |
| `part-grimoire gaze [chapter]` | Open a window in which the user finds the cameras by hand. See [references/glass.md](references/glass.md). |
| `part-grimoire lore machine\|process\|filament [--printer P]` | List the profiles of the slicer, for `[manifestation]` in the rubric. |
| `part-grimoire interfaces` | List the interfaces, and the remix files that the user must download. Do not download them yourself: their license is for the user. |

Useful `cast` options:

- `--force`: cast again. Without it, a cast with no change of the inputs does nothing. If you cast with `--no-manifest`, the next cast must have `--force` to make the print files.
- `--aspect AXIS=VALUE`: cast only one aspect. Write the value as the rubric has it: `height=16.0` for `16.0`, not `height=16`.
- `--no-manifest`: do not start the slicer. The cast is faster, but the page has no print files. Use it while you change the part. Do the last cast without it.
- `--allow-mesh`: write no STEP file for a talisman that is a mesh, and show a warning.
- `--timeout SECONDS` and `--memory GB`: the limits of the program of the chapter. The default values are 600 and 8.

## Read a page

A page is in `<chapter>/pages/<name>[--<aspect>]/`, for example `pages/box--size-40.0/`. [references/page.md](references/page.md) gives the full layout. The important files are:

| File | Contents |
| --- | --- |
| `build.json` | The seal, the cameras, the `warnings`, the `slice` data (print time, filament weight, plates), and the checksum of each file. With the function `prints`, `prints` has the data of each print file. |
| `bom.json` | The reagent list: each talisman and reagent, the count, and the price. |
| `README.md` | The page text: the description, the reagents, and the rites. |
| `images/thumbnail.png`, `images/exploded.png` | The assembled part, and the exploded view of all the rites. |
| `images/steps/NN-<key>.png`, `images/parts/<name>.png` | The picture of each rite and of each talisman. |
| `parts/<name>.stl`, `.step` | The files of each talisman. |
| `print/<name>.gcode.3mf` | The sliced print file. |
| `guide/assembly-guide.pdf` | The assembly guide, only if the rubric has a `[guide]` table. If there is no browser, there is only the `.html` file. |

After a cast, read `build.json`. Tell the user each item in `warnings`. Give the print time and the filament weight from `slice`, and the total from `bom.json`.

## Show the pictures

Look at the pictures after each cast: open `thumbnail.png` and `exploded.png` with your file reader. Make sure that the part looks correct and that no item hides a different item. If an item hides a different item, use `part-grimoire divine` or store a camera (see [references/scrying.md](references/scrying.md)).

Show each picture that you open to the user. If you have a tool that sends a file to the user, send the picture with it. If not, give the absolute path.

## Write an incantation

The incantation has two public functions. It can also have `figures(parts)` for the pictures of a guide, and `prints(parts)` for the print files. [references/incantation.md](references/incantation.md) gives all the details.

- `talismans()` gives the printed parts in their assembled positions. Each incantation must have it.
- `ritual(parts)` puts each talisman and each reagent in its assembled position and adds the rites. It is optional. Without it, the page has no exploded views.

If the rubric has `[aspects]`, each function also gets the values of one aspect.

Rules:

- Use millimetres. Each size is a number with a decimal point (`3.0`, not `3`).
- Write `?` after each call that can fail. All the calls that make a solid can fail.
- Add a rite with `r.rite(key)?` before the items that name it.
- Give each talisman in `ritual` the same name as in `talismans`.
- A reagent needs a `[reagents."<name>"]` table with a `kind` in the rubric, or a `solid`. [references/reagents.md](references/reagents.md) lists the kinds.
- For screws, nuts, inserts, and magnets, use `grimoire.install` and `grimoire.install_magnet`. They make the holes and the reagents. See [references/fasteners.md](references/fasteners.md).
- For a connection from a STEP file, for example a Multiboard rail, use `grimoire.Interface`. See [references/interfaces.md](references/interfaces.md).
- For a hollow part, an outline from a DXF file, or a cover with clips, see [references/shells.md](references/shells.md).
- For two or more filaments, a modifier, settings for one part, or two print files, write the function `prints`. Do not change the `.3mf` file with a different tool. See [references/prints.md](references/prints.md).
- For assembly instructions, a PDF guide, a wire table, or a picture with labels, use the `[guide]` table, `r.wiring`, and `figures`. Do not write a different document. See [references/guide.md](references/guide.md).
- For an assembly with sub-assemblies or cables, see [references/incantation.md](references/incantation.md#control-the-pictures).
- A chapter can not read files, start programs, or use the network. The compiler refuses such a chapter.

## When a command fails

Read the `ERROR:` text. For an error of the compiler, it shows the file, the line, and frequently a hint. [references/blood.md](references/blood.md#errors-of-the-compiler) gives the cause and the correction of the usual errors. For the familiar and the print settings, read [references/familiar.md](references/familiar.md). For all the other messages, read [references/troubleshooting.md](references/troubleshooting.md).

[references/getting-started.md](references/getting-started.md) has the installation, and [references/cli.md](references/cli.md) has all the options and the environment variables.
