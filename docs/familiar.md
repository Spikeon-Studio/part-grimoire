<h1><img src="assets/headers/familiar.png" alt="The familiar" width="100%"></h1>

The familiar is the slicer. The cast calls it to make the manifestation. The manifestation is a print project with all the talismans on the plates, and a sliced plate.

part-grimoire has two familiars:

| Familiar | Slicer | Use it for |
| --- | --- | --- |
| `bambu` | Bambu Studio | Bambu Lab printers. This is the default. |
| `anycubic` | Anycubic Slicer Next | Anycubic printers, and the print files for Makeronline. |

Set the familiar of a chapter in the rubric:

```toml
[manifestation]
familiar = "anycubic"
```

The two slicers use the same command line and the same project format. Thus the other keys of `[manifestation]` are the same. Only the profile names are different. The sections below are about Bambu Studio. [The anycubic familiar](#the-anycubic-familiar) gives the differences.

## Backends

part-grimoire can call Bambu Studio with one of three backends:

| Backend | How it runs Bambu Studio |
| --- | --- |
| `docker` | The Docker image `ghcr.io/spikeon/bambu-studio-mcp:latest`. The image has a headless display. |
| `flatpak` | `com.bambulab.BambuStudio` from Flathub, through `xvfb-run` if the computer has no display. Linux only. |
| `native` | Bambu Studio as installed on the computer, or a Bambu Studio command that you give. |

## Operating systems

The familiars work on Linux, macOS, and Windows:

| OS | Backends | Where part-grimoire looks for the slicer |
| --- | --- | --- |
| Linux | `docker`, `flatpak`, `native` | The Docker image, then the Flatpak, then the command on the `PATH`. |
| macOS | `docker`, `native` | `/Applications` and `~/Applications`. |
| Windows | `docker`, `native` | The `Program Files` folders and `%LOCALAPPDATA%\Programs`, then the `PATH`. |

On macOS and Windows, install the slicer from the website of its maker. part-grimoire finds it in the default install folder, and it finds the profiles in that install. A settings file is not necessary:

| Slicer | macOS | Windows |
| --- | --- | --- |
| Bambu Studio | `BambuStudio.app` | `Bambu Studio\bambu-studio.exe` |
| Anycubic Slicer Next | `AnycubicSlicerNext.app` | `AnycubicSlicerNext\AnycubicSlicerNext.exe` |

The `docker` backend also works on macOS and Windows with Docker Desktop. It is for Bambu Studio only.

`install.sh` is for Linux and macOS. On Windows, install part-grimoire with pip, and install the slicer from the website of its maker. On all OSes, the settings file is `.config/part-grimoire/settings.toml` in your home folder.

On Linux, the installer installs the `docker` backend if Docker is on the computer, else the `flatpak` backend. It writes the backend to `~/.config/part-grimoire/settings.toml`:

```toml
[familiar]
backend = "docker"
image = "ghcr.io/spikeon/bambu-studio-mcp:latest"
```

If the slicer is not in its default install folder, use the `native` backend. Give the command and the profiles folder:

```toml
[familiar]
backend = "native"
command = "/opt/bambu-studio/bambu-studio"
profiles = "/opt/bambu-studio/resources/profiles"
```

The environment variable `PART_GRIMOIRE_FAMILIAR` overrides the backend. With no settings file, part-grimoire looks for the Docker image, then for the Flatpak app, then for the installed slicer.

## Profiles (lore)

Bambu Studio has profiles for machines (printers), processes (print settings), and filaments. `part-grimoire lore` lists them:

```bash
part-grimoire lore machine
```

```bash
part-grimoire lore process --printer "Bambu Lab A1 0.4 nozzle"
```

The `docker` backend copies the profiles out of the image one time, into `~/.cache/part-grimoire/profiles/`.

![The start of the list of machine profiles.](assets/figures/term-lore.png)

*The start of the list of machine profiles.*


## The manifestation settings

The `[manifestation]` table of the rubric controls the print files:

```toml
[manifestation]
printer = "Bambu Lab P1S 0.4 nozzle"
process = "0.20mm Standard @BBL X1C"
filament = "Bambu PLA Basic @BBL X1C"
tincture = "#2b2b2b"
bed_type = "Textured PEI Plate"
arrange = true
orient = true
slice = true
timeout = 900

[manifestation.settings]
sparse_infill_density = "15%"
wall_loops = 3
wall_generator = "arachne"
```

If a profile does not fit the printer, part-grimoire uses the profile with the same first name for that printer. The first name is the text before `@`. The `settings` table replaces values of the process profile. Use the names that Bambu Studio uses in its profile files. For a key that is on or off, such as `enable_support`, use `true` or `false`. The profile files have `1` and `0` for these values, and you can also use them.

Bambu Studio shows these settings as changed settings, and it keeps them if you select the profile again. If the print file does not have a value of the `settings` table, the cast shows a warning. An incorrect name is a possible cause. The same settings are also in `assembly/<name>.3mf`.

![One layer of the sliced plate with three values of sparse_infill_density. Each colour is a type of tool path.](assets/figures/infill.png)

*One layer of the sliced plate with three values of sparse_infill_density. Each colour is a type of tool path.*

![The same layer with three values of wall_loops.](assets/figures/walls.png)

*The same layer with three values of wall_loops.*

![The colour of each type of tool path.](assets/figures/toolpath-legend.png)

*The colour of each type of tool path.*

The [rubric reference](rubric.md#manifestation) gives each key.

### The wall generator

Each print file uses the wall generator Arachne (`wall_generator = "arachne"`), also if the process profile has a different value. This applies to the two familiars and to all printers.

You can not change this value in the rubric. If `[manifestation.settings]` has a different `wall_generator`, the cast stops at the manifestation stage with a message.

part-grimoire writes the name of each changed key of the process profile to `different_settings_to_system` in the print file. The slicer uses this key to know which settings are not the same as in the system profile.

After the slicer writes a print file, part-grimoire reads the settings from the file. If the wall generator is not Arachne, the cast stops with a message, and part-grimoire does not keep that file.

## The position of each talisman

The familiar puts the talismans on the plates automatically. To set the positions, add one `[[manifestation.plates]]` table for each plate:

```toml
[[manifestation.plates]]
base = [128, 100]
lid = [128, 160]

[[manifestation.plates]]
latch = [60, 128, 90]
```

The first two values are the center of the talisman, in mm from the front left corner of the bed. A third value turns the talisman about the vertical axis, in degrees. The bottom of the talisman in the incantation goes on the bed, so make each talisman in its print orientation.

The cast stops with an error if:

- a talisman has no position,
- a talisman is not fully on the bed,
- two talismans are nearer than `gap` (default 1 mm).

The cast knows the dimensions of the bed from the profile of the printer. It does not know the areas that a printer can not use, for example a corner with a cutter. Look at the plates in Bambu Studio before the first print. With `[[manifestation.plates]]`, the cast ignores `arrange` and `orient`.

## The files

| File | Contents |
| --- | --- |
| `print/<name>.3mf` | The Bambu Studio project: the talismans on the plates, with the profiles. Open it in Bambu Studio to check it or to change it. |
| `print/<name>.gcode.3mf` | The sliced plates, ready to send to the printer. Only if `slice = true`. |

![The tool paths of the sliced plate of the cable-clip example.](assets/figures/plate.png)

*The tool paths of the sliced plate of the cable-clip example.*

The page text gives the print time and the filament weight from the slicer.

## The anycubic familiar

Anycubic Slicer Next is the slicer of Anycubic printers and of Makeronline. It has two backends:

| Backend | How it runs Anycubic Slicer Next |
| --- | --- |
| `flatpak` | `com.anycubic.AnycubicSlicer`, through `xvfb-run` if the computer has no display. |
| `native` | The `AnycubicSlicerNext` command of the Anycubic `.deb`, or a command that you give. |

There is no Docker backend. Anycubic publishes the slicer only as a `.deb` for Ubuntu 24.04. The Flatpak is an unofficial package of that `.deb`.

The installer installs the anycubic familiar only if you use this option:

```bash
./install.sh --anycubic flatpak
```

The installer writes the backend to a table of its own in `~/.config/part-grimoire/settings.toml`:

```toml
[familiar.anycubic]
backend = "flatpak"
```

For the `native` backend, part-grimoire finds `AnycubicSlicerNext` on the `PATH`, and the profiles in `/usr/share/AnycubicSlicerNext/resources/profiles`. To use a different install, give the command and the profiles folder:

```toml
[familiar.anycubic]
backend = "native"
command = "/opt/anycubic/AnycubicSlicerNext"
profiles = "/opt/anycubic/resources/profiles"
```

Use `--familiar anycubic` to list the profiles:

```bash
part-grimoire lore machine --familiar anycubic
```

Then set the profiles in the rubric. The defaults are Bambu Studio profiles, so you must set `printer`, `process`, and `filament`:

```toml
[manifestation]
familiar = "anycubic"
printer = "<a name from part-grimoire lore machine --familiar anycubic>"
process = "<a name from part-grimoire lore process --familiar anycubic>"
filament = "<a name from part-grimoire lore filament --familiar anycubic>"
```

For the pauses of the entrapped items, part-grimoire uses the pause G-code of the machine profile. If the profile has no pause G-code, it uses `M400 U1`.

## Skip the familiar

Use one of these:

- `cast --no-manifest` for one cast.
- `[manifestation] enabled = false` in the rubric.
- Remove `manifestation` from `[page] outputs`.

If the familiar is not installed, the cast stops at the manifestation stage with a message.
