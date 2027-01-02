<h1><img src="assets/headers/troubleshooting.png" alt="Troubleshooting" width="100%"></h1>

Start with `part-grimoire augur`. It checks each dependency and names the missing ones.

## Rubric errors

| Message | Cause and fix |
| --- | --- |
| `no rubric.toml or rubric.json found` | The folder is not a chapter. Give the chapter folder, or make one with `part-grimoire inscribe`. |
| `unknown table [x] (did you mean "y"?)` | The table name has a typing error. The [rubric reference](rubric.md) lists the tables. |
| `has an unknown key "x" (did you mean "y"?)` | The key name has a typing error, or the key is in the wrong table. |
| `x must be a number, not '…'` | The value has the wrong type. Write numbers with no quotes, and strings with quotes. |
| `[chapter] needs "version"` | A required key is missing. |
| `the incantation x.blood does not exist` | The path in `incantation` is relative to the rubric. |
| `the incantation x.py must be a Blood file (.blood)` | The chapter is for version 1 of part-grimoire. See [Chapters from version 1](blood.md#chapters-from-version-1). |
| `there is only the renderer 'soft'` | Remove `renderer` from `[scrying]`. |
| `has dimensions (…) but no "kind"` | A `[reagents]` table has dimensions. Add `kind`. |

![A typing error in a key name. The message gives the nearest name.](assets/figures/term-error-rubric.png)

*A typing error in a key name. The message gives the nearest name.*


## Incantation errors

The compiler reads the incantation before the cast. If the code has an error, the cast stops, and it shows the file, the line, and the cause.

![A word that is not correct in the incantation. The compiler shows its line.](assets/figures/term-error-compiler.png)

*A word that is not correct in the incantation. The compiler shows its line.*

The page [Blood for a chapter](blood.md) has the two lists of the errors:

- [Errors of the compiler](blood.md#errors-of-the-compiler)
- [Errors of the chapter](blood.md#errors-of-the-chapter), for example a rite that is not defined

![An item names a rite that ritual() did not add.](assets/figures/term-error-incantation.png)

*An item names a rite that ritual() did not add.*

If the program of the chapter does not stop, the cast stops it after 600 seconds. Use `--timeout` and `--memory` of `part-grimoire cast` to change the limits.

## Picture problems

| Problem | Cause and fix |
| --- | --- |
| `the computer does not have the font DejaVu Sans` | The pictures with text need this font. Install the package `fonts-dejavu-core`, or set `PART_GRIMOIRE_FONTS` to the folder of the font. |
| An item hides another item. | Store a better camera in the rubric, or use `part-grimoire divine`. |
| The items move too far or not far enough. | Set `explode` in `[scrying]`, in `[rites.<key>]`, or in `[scrying.unveiling]`. Or change the `explode` multiple of the item in `ritual()`. |
| `jev: … does not exist` | Jev is not installed. The fit camera stays. Set `PART_GRIMOIRE_JEV` to the Jev script, or do not use `--jev`. |

![An item that hides a different item (left), and the camera that the fit finds (right).](assets/figures/auto-fit.png)

*An item that hides a different item (left), and the camera that the fit finds (right).*


## Guide problems

| Problem | Cause and fix |
| --- | --- |
| There is no `guide/` folder. | The rubric has no `[guide]` table, or `guide` is not in `[page] outputs`. |
| There is an HTML file but no PDF file. | The cast found no browser, or the browser stopped with an error. The warning of the cast gives the cause. Install Chrome or Chromium, or set `PART_GRIMOIRE_BROWSER`. Then use `cast --force`. |
| `the numbered exploded view does not show …` | A different item hides the part. Change the camera in `[scrying.unveiling]`, or give the item a `place` in `ritual()`. |
| The guide has no plates and no print time. | The cast did not start the familiar, for example because of `--no-manifest`. |

## Familiar errors

| Message | Cause and fix |
| --- | --- |
| `the familiar (Bambu Studio) is not installed` | Run `docker pull ghcr.io/spikeon/bambu-studio-mcp:latest`, or use `--no-manifest`. |
| `the familiar (Anycubic Slicer Next) is not installed` | Install it. See [The anycubic familiar](familiar.md#the-anycubic-familiar). Or use `--no-manifest`. |
| `Anycubic Slicer Next has no machine profile …` | The rubric has a Bambu Studio profile. Set `printer`, `process`, and `filament` from `part-grimoire lore … --familiar anycubic`. |
| `[manifestation.settings] wall_generator = …: each print file uses 'arachne'` | Remove `wall_generator` from `[manifestation.settings]` in the rubric. |
| `… wrote a print file with wall_generator = …, not 'arachne'` | The slicer did not use the settings. Install the slicer again. See [Install the slicer](familiar.md#install-the-slicer). |
| `the Docker image … is not on this computer` | Run `docker pull ghcr.io/spikeon/bambu-studio-mcp:latest`. |
| `Bambu Studio has no machine profile 'x'` | The printer name is not correct. `part-grimoire lore machine` lists the names. |
| `no process profile like 'x' fits the printer` | Use a process for that printer. `part-grimoire lore process --printer "<printer>"` lists them. |
| `[[manifestation.plates]] has no position for …` | Each talisman must have one position. Add the talisman to a plate. |
| `x is not fully on plate 1` | The position is the center of the talisman. Move the talisman, or turn it with a third value. |
| `x and y are nearer than 1 mm on plate 1` | Move one of the two talismans, or change `gap` in `[manifestation]`. |
| `plate 1 has 2 filaments, and it has no free square of … mm for the prime tower` | Put fewer parts on the plate. See [The prime tower](prints.md#the-prime-tower). |
| `plate 1 has some filaments, and … have different layer heights` | Put the parts on different plates, or give them the same `layer_height`. |
| `the mixture … needs a printer with more than one nozzle` | Remove the mixture, or use a different printer. See [Mix two filaments](prints.md#mix-two-filaments). |
| `… because the slicer arranges only the main bodies` | Give the positions with `plates` in the function `prints`. |
| `the setting … is only for a complete part` | Put the setting in `settings` of the `PrintPart`, and not of a body or a modifier. |
| `Bambu Studio did not stop in 900 s` | Increase `[manifestation] timeout`. |
| The printer does not load the filament from the AMS at the start of the print | Version 2.2.0 and the earlier versions did not write the start G-code of the Bambu Lab printers. Read `part-grimoire` in `build.json` of the page. If it is 2.2.0 or earlier, update part-grimoire and cast the chapter again. |
| `permission denied` from Docker | Your user is not in the `docker` group. Do the steps of [Docker after the installation](https://docs.docker.com/engine/install/linux-postinstall/). |

## The spell is already cast

The seal did not change, so the cast did nothing. Use `--force`. A change of `~/.config/part-grimoire/settings.toml` does not change the seal.
