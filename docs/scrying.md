<h1><img src="assets/headers/scrying.png" alt="Scrying and cameras" width="100%"></h1>

Scrying makes the pictures of a page:

| Picture | View key | File |
| --- | --- | --- |
| The sigil (thumbnail) of the bound form | `sigil` | `illuminations/sigil.png` |
| The illumination of each talisman | `talisman:<name>` | `illuminations/talismans/<name>.png` |
| The exploded view of each rite | `rite:<key>` | `illuminations/rites/NN-<key>.png` |
| The unveiling: the exploded view of all rites | `unveiling` | `illuminations/unveiling.png` |

![The four kinds of picture of the cable-clip example.](assets/figures/views.png)

*The four kinds of picture of the cable-clip example.*


## The camera

The pictures use an orthographic camera. A camera has these values:

| Value | Meaning |
| --- | --- |
| `camera = [azimuth, elevation]` | The direction of view, in degrees. Azimuth 0 looks from the front (-y). Azimuth 90 looks from the right (+x). Elevation 0 looks level, 90 looks down from above, and a negative elevation looks up from below. |
| `zoom` | 1 fits the whole view in the picture. 2 shows half the width, around the center. |
| `center = [x, y, z]` | The point at the center of the picture, in mm. If you do not set it, the view is centered on its contents. |

![The azimuth turns the camera around the part. The elevation here is 28.](assets/figures/camera-azimuth.png)

*The azimuth turns the camera around the part. The elevation here is 28.*

![The elevation lifts the camera above the part, or puts it below the part.](assets/figures/camera-elevation.png)

*The elevation lifts the camera above the part, or puts it below the part.*

![zoom makes the view larger. center moves the center of the picture, here to the screw head.](assets/figures/zoom-center.png)

*zoom makes the view larger. center moves the center of the picture, here to the screw head.*


## Where a camera comes from

For each view, part-grimoire uses the first camera that it finds in this sequence:

1. **The rubric.** `[scrying.sigil]`, `[scrying.unveiling]`, `[scrying.talismans."<name>"]`, or `[rites.<key>]`.
2. **`visions.toml`.** The cameras that `part-grimoire divine` found and stored.
3. **The incantation.** The `camera` argument of `rite()`.
4. **The default.** `[scrying] camera`, unless `[scrying] auto` finds one (see below).

Each value comes from its own source. For example, the rubric can set only `zoom` for a view, and `visions.toml` can set its `camera`.

The colophon of each page (`colophon.json`) records the camera that each view used, in `cameras`.

## Store cameras in the rubric

```toml
[scrying]
camera = [-50, 30]            # the default of all views

[scrying.sigil]
camera = [-35, 20]
zoom = 1.1

[scrying.talismans."latch"]
camera = [120, 35]

[scrying.unveiling]
camera = [-45, 25]
explode = 30                  # the explode distance of the unveiling, in mm

[rites.magnet]
camera = [-35, -30]           # from below, into the pocket
center = [0, 0, 0]
explode = 12                  # the explode distance of this rite, in mm
```

## Let part-grimoire find the cameras

### `part-grimoire divine`

`divine` finds a camera for each view that has no stored camera, and writes the result to `visions.toml`:

```bash
part-grimoire divine my-part
```

- `--all` also finds the views that have a stored camera. At cast time, a camera in the rubric continues to override `visions.toml`.
- `--jev` lets Jev find from the best cameras (see below).
- `--aspect AXIS=VALUE` selects the aspect to look at. The default is the first aspect. All aspects use the same cameras.

After `divine`, each cast uses the stored cameras. A cast does not find again, so the pictures stay the same. You can edit `visions.toml` by hand, and you can put it in version control.

### The fit

The fit tries 72 cameras: 12 azimuths around the default camera, at the elevations 30, 15, 45, 60, -20, and -40 degrees. For each camera, it makes a small picture of object numbers and calculates a score:

- The part of each focus item that the camera can see. The fit compares it to the same item with nothing in front of it. The minimum of all focus items counts two times, and the mean counts one time.
- How much of the picture the view fills.
- A small penalty for the angle away from the default camera. Thus the default camera wins if the cameras are equal.

The focus items of a rite are the items of that rite. The focus items of the sigil are the talismans. Reagents in the bound form do not count, because the bound form hides them. Only rites can use a camera from below.

![The fit makes a picture of object numbers. Each colour is one item. From [-35, -30], the latch hides a part of the screw.](assets/figures/fit-ids.png)

*The fit makes a picture of object numbers. Each colour is one item. From [-35, -30], the latch hides a part of the screw.*

![Some of the 72 cameras of the fit for the latch rite, with their scores. The gold frame is the best camera.](assets/figures/fit-candidates.png)

*Some of the 72 cameras of the fit for the latch rite, with their scores. The gold frame is the best camera.*


### Jev (optional)

Jev is a decision model that reads images. With `--jev` or `auto = "jev"`, part-grimoire makes a picture with each of the best cameras of the fit. `[scrying] candidates` sets the number (default 4). Jev gets three questions about each picture of a rite or the unveiling:

- Can you clearly see all the moved items?
- Can you see the location where each item goes, from the side where the item goes in?
- Does each dash-dot line go from its item to its location? Are the lines apart?

Jev scores each picture, and part-grimoire uses the camera with the best score. The sigil and the illuminations use the fit only, because the questions are about assembly steps.

part-grimoire finds the Jev script at `[scrying] jev` (default `~/.claude/skills/jev/scripts/jev.py`). The environment variable `PART_GRIMOIRE_JEV` overrides it. If the script is not there or does not answer, the best fit camera stays, and the log says so. Jev is not necessary: the fit works alone.

### `[scrying] auto`

`auto` controls the cast when a view has no stored camera:

| Value | Effect |
| --- | --- |
| `"off"` (default) | The view uses `[scrying] camera`. |
| `"fit"` | The cast does the fit for that view. |
| `"jev"` | The cast does the fit, then sends the pictures to Jev. |

The `--auto` option of `cast` overrides it. A cast with `auto` does not store the cameras. To store them, use `divine`.

![The same rite with the default camera [-35, -30], and with the camera that the fit finds.](assets/figures/auto-fit.png)

*The same rite with the default camera [-35, -30], and with the camera that the fit finds.*


## Explode distances

The explode distance is the unit distance in mm of the moves in an exploded view. Each item moves by its own `explode` multiple of it.

1. `[rites.<key>] explode` or `[scrying.unveiling] explode` for one view.
2. `visions.toml` for one view.
3. `[scrying] explode` for all views.
4. If none is set: 35 % of the largest dimension of the bound form, minimum 10 mm.

![The unveiling with three explode distances.](assets/figures/explode.png)

*The unveiling with three explode distances.*

The `explode=` of an item in the incantation is its factor. The `items` key of a rite replaces the factor of each item with that name in the rite. All the items with one name move together, for example the four screws of a rite:

```toml
[rites.screws]
explode = 12
items = { "M3x10 screw" = 2.5, "cap" = 0.8 }
```

If the rubric and `visions.toml` give a factor for the same item name, the rubric wins. The unveiling uses the same factors.

A rite table with `after` is a step of the rubric: the incantation does not define it. It shows all the items at their assembled positions. Its `items` factors start at 0, and `hide` drops items from it:

```toml
[rites.step-1]
title = "Put the screws in the lid"
after = "lid"
hide = ["shell"]
items = { "M3x10 screw" = 2 }
```

## The scrying glass: a window for the whole chapter

`part-grimoire gaze` opens the scrying glass. In this window, you find the cameras, set the exploded views, edit the words and the prices, and cast:

```bash
part-grimoire gaze my-box
```

The glass has four tabs:

| Tab | What you do there |
| --- | --- |
| **Visions** | Find the camera and the explode distances of each view. Add and remove steps. Hide parts in a step. |
| **Illuminations** | See all the pictures of the last cast. Click a picture to see it large. **Edit the camera** opens the view in Visions. |
| **Page** | Edit the title, the version, the author, the license, the link, the description, and the title and text of each rite. The preview at the right shows the page text as the next cast writes it. |
| **Reagents** | See the bill of materials with the quantities, the unit prices, and the total. Edit the pack price, the pack, the link, and the notes of each reagent, and the filament. |

**Cast** at the top casts the chapter: the current aspect, or all aspects with **All aspects**. **Bambu Studio** also makes the manifestation. The progress shows at the bottom right.

### Find a camera

1. In Visions, select a view in the list at the left.
2. Pull the background of the picture to turn the camera. The arrow keys turn it 5°, and 1° with Shift.
3. Use the mouse wheel, or + and −, to change the explode distance.
4. Optional: click **Divine the best cameras**, then click a camera in the list to use it.
5. Click **Save**, or push Ctrl+S.

### Set an exploded view

1. In the exploded view of a rite, pull an item. It moves only along its line. All the items with the same name move together.
2. Right-click an item to hide it. All the items with the same name hide together.
3. To show a hidden item again, click **Parts**, then click the item in the list.
4. Click **Save**.

### Add a step

1. Click **+ Add a step**. The new step comes after the selected rite, or after the last rite.
2. The new step shows all the parts at their assembled positions. Right-click each part that you do not want in the step.
3. Pull each part that the step shows out along its line.
4. Click **Save**. Give the step its title and text in the Page tab.

To remove a step that you added, select it and click **Remove this step**.

### Where the glass writes

- **Save** in Visions writes the camera, the explode distance, and the item factors of the view to `visions.toml`. It writes the hidden items to `hide` of the rite in the rubric.
- **+ Add a step** writes a rite table with `after` to the rubric.
- **Save** in Page and in Reagents writes the rubric. The comments and the layout of `rubric.toml` stay. If the changed rubric is not correct, the glass shows the error. It also puts back the rubric from before the edit.

If the rubric sets the same camera or explode distance as `visions.toml`, the rubric wins, and the glass shows a warning.

The `scrying-glass` command (in Rust) makes the window. `./install.sh` builds it. The pictures come from the oracle (`part-grimoire oracle`), which uses the renderer of the cast. Thus the preview is the picture that the cast makes.

## Style

The `[scrying]` table also sets the picture dimensions, the margin, the supersampling, the background, the edge lines, and the dash-dot lines. See the [rubric reference](rubric.md#scrying).

![[tinctures] sets the colour of each talisman. default applies to each talisman with no colour of its own.](assets/figures/tinctures.png)

*[tinctures] sets the colour of each talisman. default applies to each talisman with no colour of its own.*

![margin is the empty border around the contents. The frame shows the edge of the picture.](assets/figures/margin.png)

*margin is the empty border around the contents. The frame shows the edge of the picture.*

![background is transparent by default. The squares show the transparent area.](assets/figures/background.png)

*background is transparent by default. The squares show the transparent area.*

![edge_color sets the colour of the edge lines.](assets/figures/edge-color.png)

*edge_color sets the colour of the edge lines.*

![crease_angle: a low value puts an edge line on each small face of a curve.](assets/figures/crease-angle.png)

*crease_angle: a low value puts an edge line on each small face of a curve.*

![supersample smooths the edges. The crops show the screw head, three times larger.](assets/figures/supersample.png)

*supersample smooths the edges. The crops show the screw head, three times larger.*

![lines puts a dash-dot line from each moved reagent to its seat.](assets/figures/lines.png)

*lines puts a dash-dot line from each moved reagent to its seat.*

![line_width and line_color change the dash-dot lines.](assets/figures/line-style.png)

*line_width and line_color change the dash-dot lines.*

![dash sets the pattern of the lines in pixels: a dash, a space, a dot, and a space.](assets/figures/dash.png)

*dash sets the pattern of the lines in pixels: a dash, a space, a dot, and a space.*


## Renderers

| Renderer | Effect |
| --- | --- |
| `gl` | Headless OpenGL (EGL). Fast. Needs a GPU driver or Mesa. |
| `soft` | Only the CPU. Slow for large meshes, but works on all computers. |
| `auto` | `gl` if it can, else `soft`. |

Set the renderer with `[scrying] renderer` or the `--renderer` option. `part-grimoire augur` shows if headless OpenGL works.

![The two renderers make the same picture. The times are from one computer.](assets/figures/renderer.png)

*The two renderers make the same picture. The times are from one computer.*

