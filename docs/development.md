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

The Python files of this repository are tools for the release and for the documentation. They have their own tests:

```bash
python3 -m pytest tests
```

To run the tests of an example chapter, give the name of its package. The file `package.blood` in its folder gives this name, and `workspace.blood` lists the folder:

```bash
container/run.sh 'blood test demo'
```

### Find code without a test

badbloodcad has a tool that puts small errors in copies of the code. It lists the errors that no test finds:

```bash
TEST_SECONDS=100 WORKERS=5 ROOT=. PACKAGES=grimoire,cli python3 ../badbloodcad/tools/gaps.py errors 60
```

The same tool lists the parameters that no test examines. The last argument selects a folder:

```bash
NEAR=1 ROOT=. PACKAGES=grimoire,cli python3 ../badbloodcad/tools/gaps.py parameters 9999 grimoire/bom/
```

## Open the print files in the slicers

`scripts/check_slicers.py` makes a print file for each printer, slices it with the command line of the slicer, and opens it in the window of the slicer. The window is on a hidden display, with an empty home folder and without a network. A dialog is an error. The script needs the Flatpak of the slicer, and the packages `xvfb`, `x11-utils`, and `imagemagick`:

```bash
python3 scripts/check_slicers.py check bambu --printer "Bambu Lab P1S 0.4 nozzle"
```

Without `--printer`, the script examines all the printers with a 0.4 mm nozzle. The pictures of the windows and the print files go to `out/slicers`. For the other slicer, write `anycubic`.

The Slicers workflow runs this script after a change of the code for the slicers, and each week. On `main`, it writes the result of each printer to the branch `badges`. The table in `README.md` shows these results. If a slicer gets a new printer, the workflow shows a warning. Then write the table again:

```bash
python3 scripts/check_slicers.py table
```

## The comparison with version 1

Version 1 was a Python program. Version 1.3.0 is its last release. These scripts compare this version with it. They get version 1.3.0 from the history of this repository.

`PYTHON` is a Python that has the packages of version 1.3.0, and `BADCAD` is the folder of the [badcad](https://github.com/spikeon/badcad) repository:

```bash
PYTHON=python3 BADCAD=../badcad parity/run.sh
```

The script compares the functions, and then the pages of fourteen chapters. It also makes incorrect pages, and it stops if the comparison accepts one of them. The first run takes about 5 minutes.

To compare your own chapters, give the folder of each Python chapter and of its Blood chapter:

```bash
PYTHON=python3 BADCAD=../badcad parity/run.sh <folder of the Python chapter> <folder of the Blood chapter>
```

The other checks:

| Script | What it examines |
| --- | --- |
| `parity/api.py` | The functions, the rubric keys, and the kinds of reagents. `parity/api.txt` has a reason for each difference |
| `parity/server.py` | The answers of the two MCP servers, for the chapter `demo` or `cables` |
| `parity/oracle.py` | The answers of the two oracles, for the chapter `demo`, `sizes`, or `cables` |
| `parity/jev.py` | The requests to Jev, with a script that takes its position |
| `parity/mistakes.py` | The mistakes that each version finds |
| `parity/plugin.py` | The Claude plugin and the documentation: the links, the tools, the options, and each code example |
| `parity/glass` | The Rust library of the scrying glass with the command |

`parity/plugin.py` needs no Python packages. Run it after a change in `docs/`.

## Change the documentation

The Claude plugin has a copy of the pages in `docs/`. After a change in a page, make the copy again:

```bash
python3 claude/sync_references.py
```

The pictures come from two scripts. `scripts/make_samples.py` casts the examples again. `scripts/make_figures.py` makes the pictures of the terminal.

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
| `parity` | The comparison with version 1 |
| `scripts` | The release, the archive, the pictures, and the check of the slicers |

## How a cast runs a chapter

1. The command reads the rubric and the `.blood` files. It refuses a file with an incorrect namespace.
2. It copies the files to a temporary workspace, and writes a manifest with no capabilities for the chapter. Thus the compiler refuses a chapter that reads files or calls native code. The program gives the chapter only the drawings, the fonts, and the solids of its folder.
3. It writes a small program that calls the chapter, and builds it.
4. It runs the program with a time limit and a memory limit. The program writes the page.
5. The program can not start a different program. It asks the command, and the command starts the slicer and the browser. After the slicer, the command examines `wall_generator` in the print file.
