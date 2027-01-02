<h1><img src="assets/headers/getting-started.png" alt="Get started" width="100%"></h1>

## 1. Install

You need a Linux computer with an x86-64 processor, and [Docker](https://docs.docker.com/engine/install/). Your user must be able to start `docker` without `sudo`.

1. Download the archive of the last release:

   ```bash
   curl -fLO https://github.com/Spikeon-Studio/part-grimoire/releases/latest/download/part-grimoire-linux-x86_64.tar.gz
   ```

2. Open the archive:

   ```bash
   tar -xzf part-grimoire-linux-x86_64.tar.gz
   ```

3. Start the installer:

   ```bash
   part-grimoire/install.sh
   ```

4. Get the slicer Bambu Studio as a Docker image. This step is optional. Without a slicer, a cast makes no print files.

   ```bash
   docker pull ghcr.io/spikeon/bambu-studio-mcp:latest
   ```

The installer copies part-grimoire to `~/.local/share/part-grimoire/blood`, and it makes the command `~/.local/bin/part-grimoire`. It also makes a Docker image with the Blood compiler, and it gets the Blood packages. The [README](../README.md#install) shows the other ways to install part-grimoire.

If `~/.local/bin` is not in your `PATH`, add it. Then make sure that the command works:

```bash
part-grimoire augur
```

Each line must say `ok` or `warn`. A `FAIL` line names a dependency that is missing.

![The output of augur on a computer that has all the dependencies.](assets/figures/term-augur.png)

*The output of augur on a computer that has all the dependencies.*


## 2. Inscribe a chapter

A chapter is a folder with a rubric (`rubric.toml`) and an incantation (a Blood file). Make one with the example part:

```bash
part-grimoire inscribe my-box
```

This makes `my-box/rubric.toml` and `my-box/my-box.blood`: a box with rounded edges and an empty space in the `base` talisman, and a cap. Four M3 screws hold the cap. They go into four heat-set inserts in the `base` talisman. `grimoire.install()` makes their holes and their reagents. See [Fasteners](fasteners.md).

If you do not know the language Blood, read [Blood for a chapter](blood.md).

![inscribe makes the two files of a new chapter.](assets/figures/term-inscribe.png)

*inscribe makes the two files of a new chapter.*


## 3. Scry the chapter

Read the chapter. This writes no files:

```bash
part-grimoire scry my-box
```

`scry` shows each talisman (printed piece), each rite (assembly step), and the cost of the reagents. It shows the reagents that have no price.

![scry reads the chapter and writes no files.](assets/figures/term-scry.png)

*scry reads the chapter and writes no files.*


## 4. Cast the spell

```bash
part-grimoire cast my-box
```

The cast first compiles the incantation. Then it shows one line for each stage. When it stops, the page is in `my-box/pages/my-box/` and the spell is `my-box/pages/my-box.zip`. Open `my-box/pages/my-box/README.md` to read the page text.

![The cast shows one line for each stage, with its time.](assets/figures/term-cast.png)

*The cast shows one line for each stage, with its time.*

![Four of the pictures that the cast makes for my-box, in its illuminations folder.](assets/figures/my-box-pictures.png)

*Four of the pictures that the cast makes for my-box, in its illuminations folder.*


If you cast again and nothing changed, the cast says that the spell is cast. Use `--force` to cast it again.

![A second cast with no changes does nothing.](assets/figures/term-recast.png)

*A second cast with no changes does nothing.*


## 5. Change the part

1. Edit `my-box/my-box.blood`. For example, change the dimensions in `base()` and `cap()`. Or change `.HeatSetInsert { grip: 3.0 }` in `screws()` to `.Nut { recess: 5.0 }`. The nut then sits in a pocket in the bottom of the `base` talisman.
2. Edit `my-box/rubric.toml`. For example, change the `[tinctures]` colour of `cap`, or add a `[rites.screws]` camera.
3. Cast again.

## 6. Find the cameras

The default camera is the same for all pictures. To let part-grimoire find a camera for each picture and store it:

```bash
part-grimoire divine my-box
```

This writes `my-box/visions.toml`. Each cast after that uses those cameras. See [Scrying and cameras](scrying.md).

To find the cameras by hand, open the scrying glass with `part-grimoire gaze my-box`. See [The scrying glass](glass.md).

![divine finds a camera for each view and stores it in visions.toml.](assets/figures/term-divine.png)

*divine finds a camera for each view and stores it in visions.toml.*


## Next steps

- [The incantation](incantation.md): write your own part.
- [Blood for a chapter](blood.md): the rules of the language, and the errors of the compiler.
- [Fasteners](fasteners.md): install screws, nuts, washers, and inserts.
- [Rubric reference](rubric.md): all the settings.
- [The familiar](familiar.md): set the printer and the print settings.
