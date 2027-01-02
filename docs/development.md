# Development

This page is for work on part-grimoire itself. To make a part, read [Get started](getting-started.md).

The code of part-grimoire is in the language [Blood](https://github.com/anomalyco/blood). The library [badbloodcad](https://github.com/Spikeon-Studio/badbloodcad) makes the solids with OpenCascade and Manifold. All the Blood tools run in a Docker container.

## Set up

You need Linux with an x86-64 processor, Docker, and git. Run this script one time:

```bash
container/setup.sh
```

The script gets these items, and it does nothing for an item that is already there:

1. The repository of badbloodcad, at the commit in `container/badbloodcad.commit`. The folder is `out/badbloodcad`. If a folder `badbloodcad` is adjacent to this repository, the script uses that folder. `BADBLOODCAD` selects a different folder.
2. The Docker image with the Blood compiler.
3. The native libraries: OpenCascade, Manifold, and FreeType. The script of badbloodcad downloads them as one compiled file, and makes sure that its checksum is correct.
4. The Blood packages.

After that, only a change of the packages needs the network.

## Build the command

```bash
container/run.sh 'blood build grimoire_cli.main -o out/grimoire --release'
```

```bash
bin/part-grimoire cast examples/demo
```

`bin/part-grimoire` starts the command of this checkout. `./install.sh` copies the command to `~/.local/share/part-grimoire/blood`. A later change in the checkout has no effect on the copy.

## Run the tests

Each test is in the same file as its code. It examines one behavior, and its name says what the code must do. While you change a file, run only the tests of that file and of its direct callers:

```bash
container/run.sh 'blood test grimoire/slicer/trim.blood'
```

When the work is complete, run all the checks one time. The tests that start the compiler need the longer time limit:

```bash
container/run.sh 'blood check && blood lint && blood test --all-reaching --timeout=200'
```

The tools for the releases, the documentation, and the pictures are a different program, in `tools/`. They have their own tests:

```bash
container/run.sh 'cd tools && blood check && blood lint && blood test --all-reaching'
```

To run the tests of an example chapter, give the name of its package. The file `package.blood` in its folder gives this name, and `workspace.blood` lists the folder:

```bash
container/run.sh 'blood test demo'
```

### Test the window of the glass

`glass/check` sends each request of the glass to the oracle. It uses the Rust code of the glass, but it opens no window. Give it a new copy of the chapter `demo`, without the folder `pages`:

```bash
git archive HEAD examples/demo | tar -x -C out && PATH="$PWD/bin:$PATH" cargo run --release --manifest-path glass/check/Cargo.toml -- out/examples/demo
```

## Open the print files in the slicers

`scripts/tools.sh slicers` makes a print file for each printer, slices it with the command line of the slicer, and opens it in the window of the slicer. The window is on a hidden display, with an empty home folder and without a network. A dialog is an error. Before you start the tool, install the Flatpak of the slicer, and the packages `xvfb`, `x11-utils`, and `imagemagick`:

```bash
scripts/tools.sh slicers bambu --printer "Bambu Lab P1S 0.4 nozzle"
```

Without `--printer`, the tool examines all the printers with a 0.4 mm nozzle. The pictures of the windows and the print files go to `out/slicers`. For the other slicer, write `anycubic`.

The Slicers workflow starts this tool after a change of the code for the slicers, and each week. On `main`, it writes the result of each printer to the branch `badges`. The table in `README.md` shows these results.

The workflow has four jobs for each slicer, and each job examines some of the printers. To examine one part on your computer, write `--part 2/4`. The job `Build` puts the compiler and the compiled code into a cache, and the other jobs use this cache. The slicer also has a cache. A new version of the slicer gets a new cache.

If a slicer gets a new printer, the workflow shows a warning. Then write the table again:

```bash
scripts/tools.sh printers
```

## Change the documentation

`scripts/tools.sh` builds the tools in `tools/` and starts one of them. The Claude plugin has a copy of the pages in `docs/`. After a change in a page, make the copy again:

```bash
scripts/tools.sh references
```

Then examine the pages: the links, the code, the options, and the copy. The second command also compares them with the command of this checkout, and it casts each code example:

```bash
scripts/tools.sh check
```

```bash
scripts/tools.sh check --with "$PWD/bin/part-grimoire"
```

These commands make the pictures again. Each one also takes names, for example `scripts/tools.sh samples demo`:

| Command | What it makes |
| --- | --- |
| `scripts/tools.sh samples` | The folder `output` of each example, from a new cast |
| `scripts/tools.sh figures` | The figures of the terminal and of the first part, from real commands |
| `scripts/tools.sh headers` | The title picture of each page |

To test a change of the plugin, start Claude Code with the folders of this checkout:

```bash
PATH="$PWD/bin:$PATH" claude --plugin-dir claude
```

## Folders

| Folder | Contents |
| --- | --- |
| `grimoire` | The library: the rubric, the ritual, the hardware, the interfaces, the pictures, the print files, the bill of materials, the DXF files, and the page |
| `cli` | The command `part-grimoire`, the slicers, the MCP server, and the oracle |
| `bin` | The start of the command and of the compiler |
| `claude` | The Claude plugin |
| `container` | The scripts for the Docker container |
| `docs` | The documentation |
| `examples` | The example chapters. `roll-holder` needs the STEP files of Multiboard, which are not in this repository |
| `glass` | The scrying glass, a window in Rust |
| `scripts` | The start of the tools, and the script that makes the archive of a release |
| `tools` | The tools for the releases, the documentation, and the pictures, and the check of the slicers |

## How a cast runs a chapter

1. The command reads the rubric and the `.blood` files. It refuses a file with an incorrect namespace.
2. It copies the files to a temporary workspace, and writes a manifest with no capabilities for the chapter. Thus the compiler refuses a chapter that reads files or calls native code. The program gives the chapter only the drawings, the fonts, and the solids of its folder.
3. It writes a small program that calls the chapter, and builds it.
4. It runs the program with a time limit and a memory limit. The program writes the page.
5. The program can not start a different program. It asks the command, and the command starts the slicer and the browser. After the slicer, the command examines `wall_generator` in the print file.
