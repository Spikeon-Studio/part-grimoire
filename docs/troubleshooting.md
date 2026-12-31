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
| `the incantation x.py does not exist` | The path in `incantation` is relative to the rubric. |
| `has dimensions (…) but no "kind"` | A `[reagents]` table has dimensions. Add `kind`. |

![A typing error in a key name. The message gives the nearest name.](assets/figures/term-error-rubric.png)

*A typing error in a key name. The message gives the nearest name.*


## Incantation errors

| Message | Cause and fix |
| --- | --- |
| `the incantation must define talismans(**aspect)` | Add the function `talismans()`. |
| `talismans() must return a Solid or a dict of name → Solid` | Return a dict such as `{"base": base()}`. |
| `talisman 'x' is empty` | A boolean removed all the material. |
| `rite 'x' is not defined` | An item names a rite that `ritual()` did not add with `rite()`. Add the rite before the items. |
| `reagent "x" has no kind` | Add `[reagents."x"]` with `kind` to the rubric, or give `solid=` to `reagent()`. |
| `not exact solids …, so no STEP file` | A talisman is a mesh on the `occt` engine. Use exact operations, or `--allow-mesh`. |
| `unexpected keyword argument 'x'` | The function does not take the axis `x` of `[aspects]`. Add the argument. |

| `x: absent has the rite 'y', but the ritual has no such rite` | `absent`, `shows`, or `carries` names a rite that `ritual()` did not add. |
| `the wires 'x' and 'y' use the same pin` | Two `Wire` objects have the same pin number. Correct one of them. |
| `the camera of the wiring shows the pins in 3 rows` | The camera of `wiring()` is not in line with the pins. Look at the connector from the side where the plugs go on. |
| `the guide shows the figure 'x', but figures() … makes …` | `[guide] cover` or `[[guide.pages.blocks]] figure` has a name that `figures()` does not return. |

![An item names a rite that ritual() did not add.](assets/figures/term-error-incantation.png)

*An item names a rite that ritual() did not add.*


## Picture problems

| Problem | Cause and fix |
| --- | --- |
| The cast is slow at the picture stages. | Headless OpenGL does not work, so the soft renderer makes the pictures. `augur` shows the cause. On a server, install Mesa (`libegl-mesa0`). |
| An item hides another item. | Store a better camera in the rubric, or use `part-grimoire divine`. |
| The items move too far or not far enough. | Set `explode` in `[scrying]`, in `[rites.<key>]`, or in `[scrying.unveiling]`. Or change the `explode` multiple of the item in `ritual()`. |
| `jev: … does not exist` | Jev is not installed. The fit camera stays. Set `[scrying] jev` or `PART_GRIMOIRE_JEV` to the Jev script, or do not use `--jev`. |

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
| `the familiar (Bambu Studio) is not installed` | Run `./install.sh`, or use `--no-manifest`. |
| `the familiar (Anycubic Slicer Next) is not installed` | On Linux, run `./install.sh --anycubic flatpak`. On macOS and Windows, install Anycubic Slicer Next in its default folder. Or use `--no-manifest`. |
| `Anycubic Slicer Next has no machine profile …` | The rubric has a Bambu Studio profile. Set `printer`, `process`, and `filament` from `part-grimoire lore … --familiar anycubic`. |
| `[manifestation.settings] wall_generator = …: each print file uses 'arachne'` | Remove `wall_generator` from `[manifestation.settings]` in the rubric. |
| `… wrote a print file with wall_generator = …, not 'arachne'` | The slicer did not use the settings. Install the version of the slicer that `./install.sh` gives you. |
| `the Docker image … is not on this computer` | Run `docker pull ghcr.io/spikeon/bambu-studio-mcp:latest`, or `./install.sh --familiar docker`. |
| `Bambu Studio has no machine profile 'x'` | The printer name is not correct. `part-grimoire lore machine` lists the names. |
| `no process profile like 'x' fits the printer` | Use a process for that printer. `part-grimoire lore process --printer "<printer>"` lists them. |
| `[[manifestation.plates]] has no position for …` | Each talisman must have one position. Add the talisman to a plate. |
| `x is not fully on plate 1` | The position is the center of the talisman. Move the talisman, or turn it with a third value. |
| `x and y are nearer than 1 mm on plate 1` | Move one of the two talismans, or change `gap` in `[manifestation]`. |
| `Bambu Studio did not stop in 900 s` | Increase `[manifestation] timeout`. |
| `permission denied` from Docker | Your user is not in the `docker` group. Log out and log in after the installer adds you. |

## The spell is already cast

The seal did not change, so the cast did nothing. Use `--force`. A change of `~/.config/part-grimoire/settings.toml` does not change the seal.
