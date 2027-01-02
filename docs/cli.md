<h1><img src="assets/headers/cli.png" alt="Command reference" width="100%"></h1>

Each command reads the chapter in the current folder if you do not give a chapter. `part-grimoire <command> --help` shows the options of a command, and `part-grimoire --version` shows the version.

| Command | Function |
| --- | --- |
| [`cast`](#part-grimoire-cast) | Cast a chapter: make all the files of each aspect. |
| [`scry`](#part-grimoire-scry) | Show the talismans, the rites, and the reagent cost of a chapter, and write no files. |
| [`inscribe`](#part-grimoire-inscribe) | Write a new chapter with an example part. |
| [`augur`](#part-grimoire-augur) | Make sure that this computer has all the dependencies. |
| [`divine`](#part-grimoire-divine) | Find the cameras of the pictures, and keep them in `visions.toml`. |
| [`gaze`](#part-grimoire-gaze) | Open the scrying glass: a window to find the camera of each picture by hand. |
| [`lore`](#part-grimoire-lore) | List the slicer profiles that the familiar knows. |
| [`interfaces`](#part-grimoire-interfaces) | List the interfaces, and the remix files that you must download. |
| [`mcp`](#part-grimoire-mcp) | Serve the tools of part-grimoire to Claude. |
| [`oracle`](#part-grimoire-oracle) | The render server of the scrying glass. |

## part-grimoire cast

Cast the spell: make all the files of each aspect of a chapter. [The page](page.md) shows the files.

```text
part-grimoire cast [OPTIONS] [CHAPTER]
```

| Argument | Meaning |
| --- | --- |
| `CHAPTER` | The folder of the chapter, or its rubric. |
| `-o`, `--out OUT` | The folder for the pages. The default is `pages` in the folder of the chapter. |
| `-f`, `--force` | Cast again, also if nothing changed. |
| `--aspect AXIS=VALUE` | Cast only the aspects with this value. You can use the option more than one time. |
| `--renderer auto\|soft` | The renderer. The default is `renderer` of `[scrying]`. The two values use the CPU. |
| `--auto off\|fit\|jev` | The search for the cameras that the chapter does not give. The default is `auto` of `[scrying]`. |
| `--allow-mesh` | Skip the STEP file of a solid that is not exact, with a warning. |
| `--no-manifest` | Do not start the slicer, and make no print files. |
| `--timeout SECONDS` | The time limit of the program of the chapter. The default is 600. |
| `--memory GB` | The memory limit of the program of the chapter. The default is 8. |

## part-grimoire scry

Read the chapter and show its talismans, its rites, and the cost of its reagents. The command writes no files.

```text
part-grimoire scry [OPTIONS] [CHAPTER]
```

| Argument | Meaning |
| --- | --- |
| `CHAPTER` | The folder of the chapter, or its rubric. |
| `--timeout SECONDS` | The time limit of the program of the chapter. The default is 600. |
| `--memory GB` | The memory limit of the program of the chapter. The default is 8. |

If a reagent has no price, the exit code is 1.

## part-grimoire inscribe

Write a new chapter with an example part. [Getting started](getting-started.md) uses it.

```text
part-grimoire inscribe [OPTIONS] <FOLDER>
```

| Argument | Meaning |
| --- | --- |
| `FOLDER` | The folder of the new chapter. |
| `--name NAME` | The name of the part. The default is the name of the folder. |

## part-grimoire augur

Read the signs: make sure that this computer has all the dependencies. The command shows the correction for each dependency that is missing.

```text
part-grimoire augur
```

## part-grimoire divine

Find a camera for each picture, and keep the cameras in `visions.toml`. See [Let part-grimoire find the cameras](scrying.md#let-part-grimoire-find-the-cameras).

```text
part-grimoire divine [OPTIONS] [CHAPTER]
```

| Argument | Meaning |
| --- | --- |
| `CHAPTER` | The folder of the chapter, or its rubric. |
| `--jev` | Let Jev find from the best `fit` cameras. This sends the pictures to Jev. |
| `--all` | Also find a new camera for the pictures that have one. |
| `--aspect AXIS=VALUE` | The aspect for the pictures. The default is the first aspect. |
| `--renderer auto\|soft` | The renderer. The default is `renderer` of `[scrying]`. |
| `--timeout SECONDS` | The time limit of the program of the chapter. The default is 600. |
| `--memory GB` | The memory limit of the program of the chapter. The default is 8. |

## part-grimoire gaze

Open the scrying glass: a window to find the camera of each picture by hand. See [The scrying glass](glass.md).

```text
part-grimoire gaze [OPTIONS] [CHAPTER]
```

| Argument | Meaning |
| --- | --- |
| `CHAPTER` | The folder of the chapter, or its rubric. |
| `--aspect AXIS=VALUE` | The aspect for the pictures. The default is the first aspect. |
| `--renderer auto\|soft` | The renderer. The default is `renderer` of `[scrying]`. |

## part-grimoire lore

List the slicer profiles that the familiar knows. See [The familiar](familiar.md).

```text
part-grimoire lore [OPTIONS] <KIND>
```

| Argument | Meaning |
| --- | --- |
| `KIND` | `machine`, `process`, or `filament`. |
| `--printer PRINTER` | Show only the profiles that fit this printer. |
| `--familiar bambu\|anycubic` | The slicer: `bambu` is Bambu Studio, and `anycubic` is Anycubic Slicer Next. The default is `bambu`. |

## part-grimoire interfaces

List the interfaces, and the remix files that you must download. See [Interfaces](interfaces.md).

```text
part-grimoire interfaces
```

## part-grimoire mcp

Serve the tools of part-grimoire to Claude. This is a server for the Model Context Protocol (MCP) on the standard input and output. The Claude plugin starts it.

```text
part-grimoire mcp
```

## part-grimoire oracle

The render server of the scrying glass. The glass starts it.

```text
part-grimoire oracle [OPTIONS] [CHAPTER]
```

| Argument | Meaning |
| --- | --- |
| `CHAPTER` | The folder of the chapter, or its rubric. |
| `--aspect AXIS=VALUE` | The aspect for the pictures. The default is the first aspect. |
| `--renderer auto\|soft` | The renderer. The default is `renderer` of `[scrying]`. |
| `--timeout SECONDS` | The time limit of one request. The default is 600. |
| `--memory GB` | The memory limit of the program of the chapter. The default is 8. |

## Environment variables

| Variable | Function |
| --- | --- |
| `PART_GRIMOIRE_FAMILIAR` | The backend of the slicer: `docker`, `flatpak`, or `native`. It overrides the settings file. |
| `PARTGRIMOIRE_SLICER_MEMORY` | The memory limit of the slicer, for example `8g`. The default is `12g`. |
| `PART_GRIMOIRE_BROWSER` | The path of Chrome or Chromium, for the PDF file of the guide. |
| `PART_GRIMOIRE_FONTS` | The folder of the font DejaVu Sans, for the text in the pictures. |
| `PART_GRIMOIRE_GLASS` | The path of the program `scrying-glass`. |
| `PART_GRIMOIRE_JEV` | The path of the Jev script. |
| `PART_GRIMOIRE_REMIX` | The folder of the remix files. See [Interfaces](interfaces.md). |
| `TMPDIR` | The folder for the temporary files. Each cast compiles the chapter in it. |
