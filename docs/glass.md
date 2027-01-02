<h1><img src="assets/headers/glass.png" alt="The scrying glass" width="100%"></h1>

The scrying glass is a window for all of a chapter. In the glass, you find the cameras and set the exploded views. You also add steps, edit the words and the prices, and cast. It writes the same files that you edit by hand: `visions.toml` and the rubric.

## Install the glass

The archive of part-grimoire does not have the glass. Install it with Rust. First install [Rust](https://rustup.rs/) and the libraries for a window:

```bash
sudo apt install build-essential pkg-config libxkbcommon-dev libxkbcommon-x11-dev libwayland-dev libvulkan-dev mesa-vulkan-drivers libfontconfig-dev libfreetype-dev libxcb1-dev
```

```bash
cargo install --locked --root ~/.local --git https://github.com/Spikeon-Studio/part-grimoire scrying-glass
```

## Open the glass

```bash
part-grimoire gaze my-box
```

| Option | Effect |
| --- | --- |
| `chapter` | The chapter folder, or its rubric. The default is the current folder. |
| `--aspect AXIS=VALUE` | The aspect to show first. The default is the first aspect. |

The first pictures come after some seconds, because the glass first reads the chapter and casts the incantation.

## The window

The top bar of the window has these controls:

| Control | Effect |
| --- | --- |
| The aspect buttons | Show another aspect. They show only if the chapter has more than one aspect. |
| **Read the incantation again** | Read the rubric and the incantation again, after you change them in an editor. |
| **All aspects** | When it is on, **Cast** casts all the aspects. When it is off, **Cast** casts only the aspect that the window shows. |
| **Bambu Studio** | When it is on, the cast also makes the manifestation (the Bambu Studio files). |
| **Cast** | Cast the chapter. The progress shows at the bottom right of the window. |
| **Close** | Close the glass. |

Below the top bar are four tabs: **Visions**, **Illuminations**, **Page**, and **Reagents**.

A view or a tab can have a change that you did not keep. Then the glass shows a question before it goes to a different view. Click **Discard the change** to go without the change, or **Keep editing** to stay.

## Visions: the cameras and the exploded views

![The Visions tab. The pull of the screws moves them along their line, and the readout shows the distance.](assets/glass/visions.png)

*The Visions tab. The pull of the screws moves them along their line, and the readout shows the distance.*

The list at the left shows each view of the chapter: the sigil, each talisman, each rite, and the unveiling. Each view shows the picture of the last cast and badges:

| Badge | Meaning |
| --- | --- |
| Saved | The camera comes from `visions.toml`. |
| Camera in incantation | The camera comes from `rite(camera=...)` in the incantation. |
| Default camera | The camera comes from `[scrying] camera`. |
| Rubric decides | The rubric sets the camera or the explode distance. The rubric wins against `visions.toml`. |

### Find a camera

1. Select a view in the list.
2. Pull the background of the picture to turn the camera. A pull to the right turns the part to the right. A pull down lifts the camera.
3. To turn the camera by a set angle, use the buttons below **Azimuth** and **Elevation**, or the arrow keys.
4. To look from a standard direction, click **Front**, **Right**, **Top**, or **Iso**.
5. Optional: click **Divine the best cameras**. Click a camera in the list to use it. The list shows how much of the items you can see, and how much of the picture the part fills.
6. Click **Save**, or push Ctrl+S.

**Reset** puts back the values that you kept last.

### Set an exploded view

In the view of a rite, the **Explode** buttons and the mouse wheel change the explode distance of the rite.

1. Put the pointer on an item. The name of the item becomes gold in the **Items** list.
2. Pull the item. It moves only along its line, and the readout shows its distance.
3. To move an item by a set step, use the buttons below its name in **Items**. **Incantation** puts back the factor of the incantation.
4. Click **Save**.

All the items with one name move together, for example all the screws of a rite. The glass stores a factor for each item name: the distance of the item is its factor times the explode distance.

The **Check the picture** list has the three rules of a good exploded view. Use it to check each view. The glass does not keep the checks.

### Hide parts

1. Right-click a part in the picture. All the parts with that name hide.
2. To show a part again, click **Parts** at the top right of the picture.
3. In the Parts window, click a part to show or hide it. **Show all** shows all the parts.
4. Click **Save**.

### Add a step

![A new step. A right-click hid the screws, a pull lifted the cap, and the Parts window shows the screws as hidden.](assets/glass/step.png)

*A new step. A right-click hid the screws, a pull lifted the cap, and the Parts window shows the screws as hidden.*

A step that you add shows all the parts at their assembled positions. Use it for a step that the incantation does not have. For example, show the parts before the assembly.

1. Select the rite that comes before the new step. If you select no rite, the new step comes after the last rite.
2. Click **+ Add a step**.
3. Right-click each part that you do not want in the step.
4. Pull each part out along its line. In a new step, all the parts start at 0 mm.
5. Click **Save**.
6. In the Page tab, give the step its title and text.

To remove a step that you added, select it and click **Remove this step**. You cannot remove a rite of the incantation.

## Illuminations: the pictures of the last cast

![The Illuminations tab.](assets/glass/illuminations.png)

*The Illuminations tab.*

The tab shows all the pictures of the last cast of the aspect: the sigil, the talismans, the rites, and the unveiling. A line at the top tells you if the page of the last cast is current. If the chapter changed after the cast, the line tells you that.

- Click a picture to see it large. Click again, or push Esc, to close it.
- Click **Edit the camera** to open that view in Visions.

## Page: the words of the page

![The Page tab. The words are at the left, and the preview of the page text is at the right.](assets/glass/page.png)

*The Page tab. The words are at the left, and the preview of the page text is at the right.*

At the left, edit the words of the chapter:

- The title, the version, the author, the license, the link, and the description of the chapter.
- The title and the text of each rite. An empty field uses the title or the text of the incantation.

The preview at the right shows the page text (README.md) as the next cast writes it. It shows the pictures of the last cast. The preview follows the fields while you type.

Click **Save** to write the words to the rubric. **Reset** puts back the words of the rubric.

## Reagents: the bill of materials

![The Reagents tab.](assets/glass/reagents.png)

*The Reagents tab.*

The tab shows the reagent list of the aspect: each talisman and each hardware item, with its quantity, the rites that use it, its unit price, and its cost. The total and the filament weight are at the bottom. A reagent with no price shows in amber.

You can edit these values:

| Field | Rubric key |
| --- | --- |
| Name, Density, Price for each kg of the filament | `[materia] name`, `density`, `price_per_kg` |
| Pack price | `[reagents."<name>"] price`: the price of one pack |
| Pack | `[reagents."<name>"] pack`: the number of items in one pack |
| Link | `[reagents."<name>"] url` |
| Notes | `[reagents."<name>"] notes` |

An empty field removes the key from the rubric. A talisman with no pack price costs its filament.

Click **Save** to write the values to the rubric. The table then shows the new costs.

## Keys

| Key | Effect |
| --- | --- |
| Arrow keys | Turn the camera 5°, as a pull does. |
| Shift + arrow keys | Turn the camera 1°. |
| + and − | Change the explode distance 10 %. |
| Page Up, Page Down | Select the previous or the next view. |
| Ctrl+S | Click **Save** of the view. |
| R | Reset the view. |
| D | Divine the best cameras. |
| Esc | Close a window in the glass, or leave a text field. If nothing is open, close the glass. |
| Ctrl+Q | Close the glass. |

The keys of the camera work only in the Visions tab, and not while a text field has the cursor.

## Where the glass writes

| Action | File | Keys |
| --- | --- | --- |
| **Save** in Visions | `visions.toml` | `camera`, `explode`, and `items` of the view |
| **Save** in Visions, with hidden parts | the rubric | `hide` of the rite |
| **+ Add a step** | the rubric | a `[rites.step-N]` table with `title` and `after` |
| **Remove this step** | the rubric and `visions.toml` | the table of the step |
| **Save** in Page | the rubric | `[chapter]` and `[rites.<key>] title`, `text` |
| **Save** in Reagents | the rubric | `[materia]` and `[reagents."<name>"]` |

The glass keeps the comments and the layout of `rubric.toml`. If a change makes the rubric not correct, the glass shows the error. It also puts back the rubric from before the change.

If the rubric sets the same camera, explode distance, or item factor as `visions.toml`, the rubric wins. The glass then shows a warning when you click **Save**.

[Scrying and cameras](scrying.md) tells how a cast uses `camera`, `explode`, `items`, `hide`, and `after`. The [rubric reference](rubric.md) lists the keys.

## How the glass works

The `scrying-glass` command (in Rust, with the GPUI toolkit) makes the window. It starts `part-grimoire oracle`, which reads the chapter and makes the pictures with the renderer of the cast. Thus each preview is the picture that the cast makes.

The glass uses `part-grimoire` from the `PATH`. `$PART_GRIMOIRE_GLASS` sets the path of the `scrying-glass` command for `gaze`.
