# Plan: a Blood version of part-grimoire

Status: complete. The Blood version is part-grimoire since version 2.0.0. The Python version stays in the history of the repository, and its last release is version 1.3.0. After version 2.0.0, a later change removed the scripts in `parity/` and all the other Python files. The history of the repository has them. See [the decision](#the-decision) and [the results of step 5](#the-results-of-step-5).

This page is the record of the work. Until step 5 of phase 6, the code of the Blood version was in the folder `blood/`, and the paths in the earlier sections show that. Nobody tested the window of the glass with the Blood version: see [the checks that did not run](#the-checks-that-did-not-run).

## The recommendation before phase 0

Write a Blood version of part-grimoire and keep the Python version. Write a Blood version of badcad first, because Blood has no exact CAD library. Its name is `badbloodcad`. Its first name was `bloodcad`, but a different project already had that name.

- **The language:** [anomalyco/blood](https://github.com/anomalyco/blood), the language that Anomaly released in December 2026. A different project, `jkindrix/blood`, has the same name.
- **The Python version stays the product.** The [decision](#the-decision) of phase 5 changed this. Other projects use part-grimoire and badcad. This plan does not change them.
- **The geometry kernels stay.** Blood calls OpenCascade (OCCT) and Manifold through C functions. Nobody writes a new kernel.
- **Each phase has a gate.** If a gate fails, stop and keep the Python version.

## Why Blood is a good test here

| Property of Blood | Effect on part-grimoire |
| --- | --- |
| A package lists the services that it can use. | An incantation from an AI can make solids, but it can not read files or use the network. Python has no such limit. Phase 0 proved this, but `cast` must write the manifest of the chapter. |
| The compiler finds type and ownership errors before the program runs. | An agent gets an error in less time than a failed cast takes. |
| `blood test` does not run a test again if its inputs did not change. | The agent loop can be shorter. The Python suite takes 40 seconds for 308 tests. In phase 0, only the tests without native code had this effect. |
| A build gives one program. | A user does not need the Python environment, which is 1.2 GB on this computer. |

The cost is also clear. Blood is "early pre-alpha", and a new version can break old code until 1.0. It had five releases from 2026-12-24 to 2026-12-28.

## What changes for the person who writes a part

This is the largest change in the plan. The incantation becomes a Blood file, because a Blood program can not load a Python file. Blood also has no operators for solids, so `body -= hole` becomes a method call.

Python:

```python
def base():
    body = cube(40, 40, 12, center=True).move(z=6)
    for x, y in HOLES:
        body -= cylinder(h=12, d=2.6).move(x, y, 2)
    return body
```

Blood, from the chapter that phase 0 compiled and cast:

```rust
pub fn base() -> cad.Solid needs { cad.Kernel } fails { cad.Error } {
    let body = cad.cube(40.0, 40.0, 12.0, center: true)?.translate(z: 6.0)?
    for (x, y) in HOLES {
        body = body.cut(cad.cylinder(h: 12.0, d: 2.6)?.translate(x: x, y: y, z: 2.0)?)?
    }
    body
}
```

- Blood uses the word `move` for ownership, so the method gets the name `translate`.
- Each `?` marks an operation that can fail.
- A person who casts a chapter needs the Blood compiler and Clang 16 or a newer version. The Blood archive for Linux is 144 MB.
- `rubric.toml` and `visions.toml` do not change, but the `incantation` key names a `.blood` file.

## The design

### Location

badbloodcad has its own repository, [Spikeon-Studio/badbloodcad](https://github.com/Spikeon-Studio/badbloodcad), which is public.

Put the other packages in a Blood workspace in the `blood/` folder of this repository, on the branch `blood-port`. Do not merge the branch before the gate of phase 2. A merge to `main` starts the release workflow, and that workflow makes a Python release.

| Package | Contents | Access |
| --- | --- | --- |
| `badbloodcad` | The `badbloodcad.Kernel` service, the `Solid` and `Shape` types, the operations, the C++ shim, and the two kernels | Native code |
| `grimoire` | The ritual, the rubric, the fasteners, the pictures, the BOM, and the page text | None |
| `grimoire_cli` | The commands, the files, the slicer, the MCP server, and the oracle | Files, processes, standard input and output |

Put the trailer `Release-Level: none` in each commit of this work.

Pin the compiler with `toolchain: "0.0.28"`. Change the version only between two phases.

### The kernel

- **OCCT:** a small C++ shim with `extern "C"` functions. Ship it compiled, because Blood compiles a C++ source again in each build. OCCT has no C interface. The shim catches each C++ exception and returns an error code, because an exception must not go into Blood code.
- **Manifold:** it has a C interface. That interface has the functions that badcad uses, for example the boolean and the offset.
- **The mesh check stays.** badcad compares the volume of each exact boolean with the volume of the mesh boolean. This check finds incorrect OCCT results. badbloodcad has the same check.
- **The kernel uses bytes, not paths.** `step` and `stl` return the contents of the file, and the program writes it. Thus a chapter can not write a file through the kernel.
- **The engine is a layer.** `set_engine()` changes a global value, and Blood has no global values that change. A program gives `badbloodcad.Kernel.Exact` or `badbloodcad.Kernel.Mesh` with `provide`.

### The life of a solid

A Python solid can have many owners. Blood has no hidden reference count, and its documents show no destructor for a native handle. Thus a `Solid` is a small number, and a program can copy it. The number is an index into a table in the kernel layer. The layer releases the full table at the end of the cast of one aspect.

Each solid stays until the end, but phase 0 showed that the memory is small: about 25 KB for each simple boolean.

### The incantation

A chapter is a Blood package with `caps: []`. The author of a chapter also writes its `package.blood`, and Blood gives all access to a local package that has no `caps`. Thus `cast` must not use that file. `cast` does these steps:

1. It makes sure that each `.blood` file has the namespace of the chapter. A file with the namespace `grimoire` could add functions to that package.
2. It copies only the `.blood` files of the chapter to a build folder. It writes its own `package.blood` there, with `caps: []`, `test_caps: []`, and no `ffi` block.
3. It writes a small program that calls `talismans()` and `ritual()` of the chapter. The function that makes these calls has only `needs { badbloodcad.Kernel }`. If it also has `std.sys.Fs`, the chapter can read files.
4. It starts `blood build` for that program.
5. It starts the program with a time limit and a memory limit. The program makes the page.

A chapter can not open a file. If it needs a DXF file, `grimoire` gives the contents through a service.

## The size of the work

The Python source of part-grimoire has 5,796 lines, and the tests have 2,075 lines. badcad has 4,746 lines, but part-grimoire uses only a small part of it:

- **Primitives:** `cube`, `cylinder`, `conic`, `sphere`, `circle`, `square`, `polygon`, `polygons`
- **Booleans:** `+`, `-`, `&`, `union`, `compose`
- **Placement:** `move`, `rotate`, `orient`
- **2D to 3D:** `extrude`, `revolve`, `offset`
- **Queries:** `bounding_box`, `volume`, `area`, `is_empty`, `is_exact`, `decompose`, `project`, `slice`, `to_polygons`, `mesh_arrays`
- **Files:** `stl`, `step`, `save_3mf`

The other functions, for example `loft`, `sweep`, `evolve`, `warp_poly`, and `text`, are not in this plan. A large enclosure outside this repository also uses `fillet`, `chamfer`, `edges`, `min_gap`, and `transform`. Add them only if that enclosure must move to Blood.

**This limit was a mistake.** I examined only the examples of this repository when I selected the functions. The real parts need more, so a test with a real part was not possible. After phase 5, I added all the other functions: see [All the functions of badcad](#all-the-functions-of-badcad).

### The Python packages and their replacements

| Python package | Replacement in Blood | State |
| --- | --- | --- |
| `badcad-occt`, `OCP`, `manifold3d` | `badbloodcad` and its shim | Write it |
| `moderngl` | A CPU renderer from the present `soft` renderer | Write it. This removes OpenGL. |
| `pillow` | `image` | It has a PNG reader, a PNG writer, and the Lanczos filter. The line drawing has no package. |
| `numpy` | `math`, and loops | It has `f64` vectors and matrices. |
| `ezdxf` | A DXF reader and writer | Write it. `tedin7/calco` (MIT) is a reference. |
| `tomllib`, `tomlkit` | `toml` | It keeps the comments when it edits a file. |
| `zipfile`, `tarfile`, `xml` | `zip`, `tar`, `xml` | Available |
| `csv` | `csv` | Available |
| `argparse`, `json`, `hashlib` | `std.cli`, `std.json`, `std.crypto` | Available. `std.crypto` has MD5 and SHA-256, and part-grimoire uses them only as checksums. |
| `mcp` | `mcp`, `mcp.stdio` | The server uses them. The MCP App viewer has no package. |
| `matplotlib` | None | Only the figures of the documents use it. That script stays in Python. |

The `glass/` window stays in Rust. It sends JSON lines to `part-grimoire gaze`, so the Blood program must only give the same answers.

### Other CAD projects in Blood

- `jamesward/blood-solid` makes meshes only, so it can not write an exact STEP file.
- [TechHQUSA/bloodcad](https://github.com/TechHQUSA/bloodcad) is a CAD program with a window. It had the same name as our package, so ours is now `badbloodcad`. It has its own geometry kernel and the GPL 3.0 license. Do not copy its code into an MIT package.
- [server-elo/hainbuch-cad-blood](https://github.com/server-elo/hainbuch-cad-blood) connects Blood to OCCT 7.9.3 on macOS. GitHub finds no standard license for it, so do not copy its code.

## The phases

### Phase 0: prove the base

Make a throwaway project and answer these questions. Do not write product code.

Do this phase in a container that starts from the local `ubuntu:26.04` image. Install Blood, Clang, and the OCCT headers only in that container. On the computer itself, the headers add 183 packages, and VTK and MPI are part of them. If the plan stops, delete the container image.

| Question | Pass |
| --- | --- |
| Does the compiler work here? | `blood test` passes on a new project. |
| Does the OCCT shim work? | A box minus a cylinder has the correct volume, and Python can read its STEP file. |
| Does Manifold work through its C interface? | The same boolean gives the same volume in the mesh tolerance. |
| Does a C++ exception stay in the shim? | A bad fillet gives a `cad.Error`, and the program continues. |
| Is the table of solids good? | 10,000 booleans use less than 4 GB of memory, and the release returns it. |
| Does the limit on a chapter work? | `cast` stops for each of these chapters: one that reads a file, one with `caps: [.Fs]`, one with no `caps`, and one with an `ffi` block. |
| How long is the edit loop? | A change of one line in a chapter gives a new STL in less time than Python uses. `blood test` does not run the tests again if nothing changed. |
| How does a user get OCCT? | One method works in a second, clean Ubuntu container. |

Use the Ubuntu `-dev` packages of OCCT (7.9.2) for the other questions. Build 8.0.1 from its source only for the archive.

The last question had four known limits:

- Blood refuses `$ORIGIN` in the library path on Linux, so a program can not find a library in its own folder.
- `blood test` can stop at the start if a package uses its own library folder ([issue 2149](https://github.com/anomalyco/blood/issues/2149)).
- Blood compiles the C++ files of a package again in each build ([issue 9233](https://github.com/anomalyco/blood/issues/9233)).
- Ubuntu has OCCT 7.9.2, but the Python wheel has 8.0.1.

The best method is an archive with OCCT 8.0.1 and the compiled shim. OCCT has the LGPL 2.1 license with an exception, so read the license conditions before a static link.

**Gate:** all the questions pass. If the shim or the limit on a chapter fails, stop.

#### The results of phase 0

The gate passes. Two answers have a condition.

| Question | Result |
| --- | --- |
| The compiler | Pass. A new project and its first test take 0.5 seconds. |
| The OCCT shim | Pass. The two parts of `demo` have the same volume and bounding box as the Python parts. Python reads the STEP files, and the solids are valid. |
| Manifold | Pass, and it needs no shim. In one program, its volumes differ from OCCT by less than 0.0003 %. |
| The C++ exceptions | Pass. A bad fillet, a cube with no size, and an unknown solid each give a `cad.Error`. The tests also pass with the address sanitizer. |
| The table of solids | Pass. 10,000 booleans use 268 MB. After the release, the program uses 28 MB. |
| The limit on a chapter | Pass, if `cast` writes the manifest and the program calls the chapter correctly. |
| The edit loop | Pass, if the shim is compiled before. The cache of `blood test` works only for tests without native code. |
| The OCCT for a user | Pass. One archive of 43 MB works in a container that has only Blood and Clang, without a network. |

**The limit on a chapter.** I wrote 15 hostile chapters. They tried to read a file, to start native code, or to use memory directly.

- With the manifest from `cast`, the compiler refused twelve of them.
- Two chapters had a C file. The compiler did not put it in the program.
- One chapter read the file, because the test program gave it `std.sys.Fs`. Thus step 2 of `cast` is necessary.
- With the manifest of the author, a test in a chapter also read the file.

This limit is not a full sandbox. The security policy of Blood says that the ownership checker has known gaps. Phase 0 did not test a chapter that does not stop or that fills the memory.

**The edit loop.** The time is from a change of one line to new STL and STEP files of the two parts.

| Method | Time |
| --- | --- |
| Blood, compiled shim, shared OCCT libraries from Ubuntu | 0.33 seconds |
| Blood, compiled shim, static OCCT archive | 1.1 seconds |
| Python | 1.8 seconds |
| Blood, C++ shim compiled in each build | 2.2 seconds |

The Python time includes the mesh check of each boolean, and the Blood time does not. A type error in a chapter shows in 0.03 seconds.

**What phase 0 changed in this plan:**

- Blood 0.0.26 can not download an archive of libraries. Only its `dev` branch has `Ffi.archives`. Until then, `grimoire` must download the archive and check its SHA-256.
- A program links the native libraries of all its packages. Thus a mesh-only program needs its own package list.
- A program that Ubuntu 26.04 compiled does not start on Ubuntu 24.04. Make the archive on the oldest system that you want to support.
- Argument labels work only for one options struct. Thus `cylinder` and `translate` take a struct.
- The Ubuntu packages also work, but they add 150 packages and 363 MB, and they have OCCT 7.9.2.

The container image `blood-phase0:proof` has the test code (690 lines), the archive, and the Dockerfiles in `/phase0`. This command builds the chapter and casts it again:

```bash
docker run --rm --network none blood-phase0:proof
```

### Phase 1: badbloodcad

1. Write the `cad.Kernel` service and the operations in the list above. Start from the test code of phase 0.
2. Port the checks in `boolean()`: the shape check, the size check, and the mesh volume check.
3. Write the STL, 3MF, and STEP files. The STEP assembly keeps the names and the colours.
4. Make a parity test: Python and Blood make the same 30 shapes, and a script compares them.
5. Write a script that makes the archive of OCCT 8.0.1, Manifold, and the shim. The OCCT build takes about 6 minutes.

Each phase also ports the Python tests of the modules that it ports. Some of the 308 tests examine only Python behavior, so write the cause for each test that you do not port.

**Gate:** all the shapes agree in the tolerance below.

#### The results of phase 1

The gate passes. The code is in the [badbloodcad](https://github.com/Spikeon-Studio/badbloodcad) repository, but nobody committed it. The reference is badcad 0.2.1, with the shapes of part-grimoire.

| Check | Result |
| --- | --- |
| The shapes | 39 solids and 7 flat shapes agree with Python in the exact kernel and in the mesh kernel |
| The largest difference of a volume | 0.000015 % (the limit is 0.01 %) |
| The largest difference of a side | 0.0000073 mm (the limit is 0.01 mm) |
| The STEP files | Python reads each file, with the same solids, names, and colours |
| Incorrect inputs | I gave the comparison 12 incorrect inputs for the exact kernel and 6 for the mesh kernel. They had a different size, place, shape, name, or colour. The comparison found each one |
| The Blood tests | 134 in badbloodcad and 18 in the comparison. All pass. The tests of badbloodcad also pass in a release build |
| The memory checker | It finds no error in the tests. The shim hides one object of 8 bytes, which OCCT makes one time and does not release |

The Python script and the Blood tests take about one minute together.

**The tests.** Each function has a test in the same file. Blood has no tool that measures this, so I used two methods:

- `tools/gaps.py reach` follows the calls from the tests by name. A test reaches each function except `main` of the comparison, and `parity/run.sh` runs that one.
- `tools/gaps.py errors` puts small errors in the code. The first full run put 696 small errors in copies of the code, one at a time. The tests did not find 116 of them. New tests now find 33 of these. I examined the other 83. Most can not change a result, and the rest move a limit or a tolerance by a small distance.

**The difficult booleans.** badcad tries a boolean in up to 10 ways if OCCT gives a wrong result. A search with random shapes found pairs that need 2 to 10 tries, and pairs that become a mesh. Five of these pairs are in the comparison.

**What phase 1 changed in this plan:**

- One package has all of badbloodcad. The first design had a second package for the native code. With that design, a test in the file of `cube` could not use a kernel. I tried 6 hostile chapters with the new package, and the compiler refused each one.
- Thus a program that uses only the mesh kernel also links OCCT. The program of the comparison has 40 MB.
- Ubuntu 24.04 makes the native libraries. The OCCT build keeps its range checks, so a wrong index is an error with a message.
- All the calls to one kernel go through a lock, because OCCT changes a shape when it makes a mesh. Thus parallel tasks are safe, but they do not run faster.

**The STEP file can differ from the solid.** One of the difficult pairs needs a boolean with a tolerance. The volume in its STEP file differs by 0.012 % from the solid in memory, which is more than the limit. Python has the same difference, because the STEP format causes it. Thus the comparison uses the solid that Python reads from its own STEP file.

**The differences from Python:**

- If Manifold refuses a mesh, badbloodcad gives an error.
- The points in a 3MF file have 6 decimals.
- At the end of phase 1, badbloodcad had no `fillet`, `chamfer`, `loft`, `sweep`, `text`, tags, or general `transform`. It has them now.

**What the tests do not show:** two paths of the boolean have only direct tests. One path repairs an invalid result, and the other cuts with each body of a tool alone. The search found no shapes that need them.

badcad has 4 tests, and badbloodcad has all of them. Phase 1 ported no module of part-grimoire, so it ported none of the 308 tests.

### Phase 2: one chapter from start to end

Write the tests in Blood `test` blocks, in the same file as the code. Give each function a test, and keep each file small. This rule also applies to the later phases. After phase 5, each test got only one behavior: see [One behavior in each test](#one-behavior-in-each-test).

Cast `examples/demo` with STL, STEP, DXF, the assembly, and the BOM. Write only the parts that this chapter needs: the rubric, the ritual, the M3 screw, and the build of the incantation.

**Gate:** the page agrees with the Python page. Then compare the two versions on the same task: give an agent a new part to make, and record the number of errors, the time, and the tokens. This result answers the question "is Blood better for AI work?".

#### The results of phase 2

The gate passes. The code is in the `blood/` folder, but nobody committed it. [The development page](../development.md) shows how to use it. The reference is part-grimoire 1.2.0 with badcad 0.2.1.

| Check | Result |
| --- | --- |
| The page of `demo` | 15 of 15 checks agree. `bom.csv`, `bom.md`, `bom.json`, and the page text are identical, except the build hash |
| The geometry | The volumes, the sides, the centers of mass, and the loops of the DXF files have no difference. The 3MF file differs by 0.0000006 %, because its points have 6 decimals |
| Three more chapters | A chapter with two axes (4 pages), a chapter of the mesh engine, and the reference part of the agents (2 pages). All the checks agree |
| Incorrect pages | I gave the comparison 22 incorrect pages. It found each one |
| The time of a cast after an edit | 4.2 s in Blood with the start of the container, and 5.4 s in Python. This is the median of 5 casts of a chapter with 2 pages |
| The Blood tests | 295 with the tests of badbloodcad. All pass in the development build, the release build, and with the memory checker |

`blood/parity/run.sh` makes these comparisons again.

**The access of a chapter.** The tests cast hostile chapters with the real compiler. The compiler or the command refused each of these:

- a chapter that asks for the file service, or provides it
- a chapter that calls a C function
- a chapter that selects its own kernel
- a file with the namespace of a different package

If a chapter has its own manifest that gives it access, the cast does not read that manifest. The limits stopped a chapter with an endless loop and a chapter that filled the memory. No page stayed after these errors.

**The same task for two agents.** Two new agents of the same model got the same description of a new part. The part is a sensor box with a lid, two aspects, two types of screw, and two steps of assembly. One agent used Python and one used Blood. Each one had the guide of its version. The Blood agent also had the language guide of Blood. I first made the same part in the two languages. Then a script compared the pages of the agents with my pages.

| Measure | Python | Blood |
| --- | --- | --- |
| Casts that failed | 0 | 0 |
| Checks that agree | 16 of 16 | 16 of 16 |
| Time to the first page, which was correct | 2 min 47 s | 3 min 24 s |
| Time to the end, with the checks of the agent | 4 min 32 s | 6 min 6 s |
| Tokens in the context at the end. The start text has 100,000 of them | 172,000 | 193,000 |
| Tokens that the agent wrote | 10,800 | 15,100 |
| Calls to the model | 8 | 13 |
| Size of the incantation | 78 lines, 461 words | 83 lines, 705 words |

**Is Blood better for AI work?** This test shows no advantage. The two agents made a correct part at the first cast. The Blood agent used more time and more tokens. The test has three limits:

- It has only one run for each version, so a small difference in time or tokens has no meaning.
- No agent made an error. Thus the test does not show if the Blood compiler finds errors that Python does not find. A more difficult part or a change of an old part can show this.
- I wrote the Blood guide and the task. The example in the guide is near the task, and this can help the Blood agent.

`blood/parity/agents` has the task and the checker for more runs.

The measured advantage of Blood is the safety: a chapter from a different person can not read files or start programs. Python has no such limit.

**What the search for missed errors found.** I put 456 small errors in copies of the two new packages, with one error in each copy. The tests did not find 48 of them. New tests now find 28 of these. I examined the other 20. One changes only a message, and the rest can not change a result. This work and the lint also found two defects, which I corrected:

- A cast stopped with no page if the reader of its output closed, for example `grimoire cast | head`.
- If the cast could not remove an old zip file, it did not say so.

**What phase 2 changed in this plan:**

- The package of the commands has the name `grimoire_cli`. The compiler put `grimoire.cli` and `grimoire` together.
- Each package that leads to badbloodcad needs `allow_ffi: true` in its manifest. The manifest of a chapter does not have it.
- Each cast builds in its own temporary folder, because two builds in the same folder stop with an error.

**The differences from Python:**

- The build hash is different, because it includes the source and the version of the tool. Thus each version casts a page of the other version again.
- The writer refuses to replace a folder that has files but no `build.json`.
- A rubric must be `rubric.toml`. `rubric.json` gives an error.
- An output that phase 3 or phase 4 adds gives an error. A stored camera has no effect.

**The Python tests.** Six Python files test the modules that phase 2 ported: `test_rubric.py`, `test_ritual.py`, `test_reagents.py`, `test_glyphs.py`, `test_hardware.py`, and `test_cast.py`. They have 37 test functions. The Blood tests have the cases of 24 of them. The tests of `test_hardware.py` have only the screw. The other 13 are:

- 10 for pictures, cameras, and exploded views (phase 3)
- 1 for fasteners that go in during the print (phase 3)
- 1 for the slicer (phase 4)
- 1 for `rubric.json`, which the Blood version does not read

### Phase 3: the full page

1. Port the CPU renderer, the exploded views, and the camera search.
2. Port the fasteners, the rails, the shells, and the DXF outlines.
3. Port the page text and the build record.

**Gate:** the pages of `demo`, `cable-clip`, and `mantis` agree with the Python pages.

#### The decisions before the code

- **The drawings of a chapter.** A chapter has no file access. The service `grimoire.Drawings` (now `grimoire.Files`) gives the text of a drawing by its name. The command `grimoire cast` reads the `.dxf` files of the chapter folder, and does not follow links. (Phase 4 changed the test for a file: it now follows a symbolic link, as in Python. The incantation is the exception.) The page program gives only these texts to the chapter. The build hash includes them and `visions.toml`. The Python version does not put the drawings in its build hash.
- **The pictures.** The Blood version has only the CPU renderer. `renderer = "gl"` is an error. Each item has its mesh only one time, and an exploded view moves the points of the mesh.
- **The comparison of the pictures.** A pixel agrees if it is near one of the 9 reference pixels around it. The comparison must find each of these errors: an incorrect camera, no edge lines, a missing line, an item at an incorrect position, and an incorrect color.
- **The camera search.** `fit`, `visions.toml`, and the command `grimoire divine` are in this phase. `auto = "jev"` starts an external program. It came with the other external programs in phase 4.
- **The DXF reader.** It reads LWPOLYLINE, LINE, ARC, and CIRCLE. A SPLINE, an ELLIPSE, a POLYLINE, or a polyline with a bulge is an error.
- **The order.** First the parts that the three chapters use, then the other parts. Python gives the reference numbers for the other parts: small chapters in `blood/parity/chapters`, and a table of volumes and boxes.

#### The results of phase 3

The gate passes. The code is in the `blood/` folder, but nobody committed it.

| Check | Result |
| --- | --- |
| The page of `demo` | 20 of 20 checks agree |
| The three pages of `cable-clip` | 63 of 63 checks agree |
| The page of `mantis` | 47 of 47 checks agree. The bill of materials is $40.01 in the two versions |
| Six more chapters | 10 pages, 141 of 141 checks agree. They have each head, bit, and end of a fastener, the sizes in inches, the magnets, the entrapped items, each kind of reagent, and the camera search |
| Incorrect pages | I gave the comparison 31 incorrect pages, and it found each one. In 9 of them only a picture is incorrect, and the comparison found these by their pixels |
| The pictures | The comparison uses the CPU renderer of Python. The largest difference is in the thumbnail of `mantis`: 11 pixels on one edge line, which is 0.016 % of the visible pixels. Python usually uses the graphics card. With those pictures, the largest difference for `mantis` is 0.030 % |
| The camera search | `divine` gives the same cameras and the same percentages as Python for the chapter `fit`. The one search that Python completed for `traps` also agrees |
| The Blood tests | 517 with the tests of badbloodcad. All pass in the development build, the release build, and with the memory checker |

`blood/parity/run.sh` makes these comparisons again.

**The time.** These are single runs on the same computer. Blood includes the build of the chapter. The two versions use the CPU renderer, except in the last column.

| Chapter | Blood | Python, CPU | Python, graphics card |
| --- | --- | --- | --- |
| `mantis` | 30 s | 2 min 58 s | 57 s |
| `cable-clip`, 3 pages | 8.5 s | 22 s | not measured |

The difference is mostly in the pictures: 0.8 s in Blood and 134 s in Python with the CPU renderer. The Blood version does not use a graphics card.

**What the search for missed errors found.** I put 126 small errors in copies of the new files, in two runs. The tests found 97. New tests now find 21 of the other 29. I examined the last 8, and they can not change a useful result. This is a sample: the tool can make 2,272 different errors in the 70 files of the second run. Thus some errors that no test finds are possible.

**What the comparison found.** The outline of one `mantis` part had three more loops than in Python. Their area is almost zero. I corrected badbloodcad: it removes a loop that is narrower than 0.000001 mm from the view of a mesh. I do not know why Python does not get these loops, because it makes the same calls to Manifold.

**The differences from Python:**

- The build hash includes the drawings and `visions.toml`. Python does not include the drawings.
- The warning about two magnets shows the Blood form of the option: `flip: true`.
- The rubric color of a reagent also applies if the ritual gives its solid. Python then uses the color of steel.
- `renderer = "gl"` is an error.
- At the end of phase 3, `divine --jev`, `auto = "jev"`, and the print files were also errors. Phase 4 added them.

**The Python tests.** Six Python files test the modules that phase 3 ported: `test_cast.py`, `test_fasteners.py`, `test_shapes.py`, `test_hardware.py`, `test_scrying.py`, and `test_visions.py`. They have 84 test functions. In phase 3, the Blood tests had the cases of 80 of them. The other 4 were for phase 4: 2 for the slicer and 2 for Jev. Some Python tests give an incorrect name of an option, for example of a head. In Blood these names are values of a type, so the compiler finds the error, and there is no test.

**What this plan did not include.** Version 1.2.0 of the Python package has two new modules, `interfaces.py` and `multiboard.py`. They read connection shapes from STEP files. No phase of this plan had them. I propose phase 4 for them.

### Phase 4: the slicer and the interfaces

1. Port the slicer. Set `wall_generator` to `arachne` in each print file, then read the file again and check the value.
2. Port the oracle, so that the Rust glass works with the Blood program.
3. Port the MCP server and its viewer.
4. Write a Claude skill that teaches the Blood incantation.
5. Port the camera search with Jev (`auto = "jev"`).
6. Port the interfaces of version 1.2.0 (`interfaces.py` and `multiboard.py`). badbloodcad must read STEP files for this.

**Gate:** the glass and the Claude plugin work with the Blood program.

#### The decisions of phase 4

- **Where the programs run.** The command and the program of the chapter run on the computer, because the slicer, the window, and Claude are there. Only the compiler runs in the container. The Blood version operates only on Linux.
- **The slicer.** The program of the chapter can not start a program. It asks the command for the print files, and the command starts the slicer. The command writes `wall_generator = arachne`, then reads each print file again. A file with a different value stops the cast.
- **The oracle.** The command starts the program of the chapter and keeps it open for all the requests. After a change of the chapter, it builds the program again.
- **The MCP server.** In this phase I wrote the protocol by hand. The server uses the package `mcp` now: see [The rules of the Blood skill](#the-rules-of-the-blood-skill). The server does one request at a time, so it gives no answer during a cast.
- **Jev.** The rubric can not give the path of the Jev script, because a chapter from another person could then start a program. The environment variable `PART_GRIMOIRE_JEV` gives it.
- **The interfaces.** A chapter gets the shapes through the service `grimoire.Remixes`. It can read only the files of the remix library. There is no `register()` for a chapter: use an `interfaces.toml` file in the library.
- **The Claude plugin.** It is in `blood/claude`. A script copies seven references from `docs/` and changes the text that is not correct for Blood. The other four references are only for Blood.

#### The results of phase 4

| Check | Result |
| --- | --- |
| The pages of ten chapters | 16 pages, 306 of 306 checks agree. The comparison found 38 of 38 incorrect pages. The print files come from the real slicer |
| The wall generator | Each print file has `arachne`, and its settings name the change to the system preset |
| The MCP server | 153 of 153 answers agree with the Python server |
| The oracle | 56 of 56 answers for `demo` and 12 of 12 for `sizes` agree |
| The glass | Its Rust library used each answer of the Blood program: the views, the pictures, an incorrect change, and a cast |
| Jev | 18 of 18 and 13 of 13 checks agree. A script took the position of Jev |
| The interfaces | `roll-holder` with the STEP files of Multiboard: 21 of 21 checks agree |
| The Claude plugin | Claude Code loads it and connects to its server. All the code examples of the skill cast. 28 of 28 checks agree |
| The skill | A new agent got only the skill and a task: a case with a lid, four screws, four inserts, and a magnet. Its first incantation compiled and was correct. The agent found gaps in the text, and I corrected them |
| The Blood tests | 718 with the tests of badbloodcad. All pass in the development build, the release build, and with the memory checker |

**What the search for missed errors found.** I put 176 small errors in copies of the files of this phase, and the tests found 157. I then wrote new tests, and searched again only in the files with new tests. I read each error that stayed. Some are in a test, and the others can not change a result for the files that a slicer writes. In the copies of the command files, a test that is too late also counts as a found error, so that number can be too high.

**How to run the tests.** In this phase I ran a full package after each change, and all the tests in three builds. Blood has a better method: `blood test <file>` runs the tests of that file and of its direct callers. For `grimoire/slicer/trim.blood` it runs 6 tests in 2.8 seconds. The package needs 8 seconds, and all 718 tests need 63 seconds. Use the file in the edit loop, and run all the tests one time at the end.

**The Python tests.** `test_familiar.py`, `test_interfaces.py`, `test_mcp.py`, and `test_oracle.py` have 68 test functions. I compared their names with the Blood tests, but not each assert. These have no Blood test: the slicer on macOS and on Windows, and `register()`.

#### The checks that did not run

- **The window of the glass.** I tested only its library. A person must open the window with `part-grimoire gaze`.
- **A conversation with the plugin.** The sign-in of the `claude` command expired, so Claude did not call the tools itself.
- **The real Jev.** It sends pictures to an outside service, so I did not call it.

#### The differences from Python

- The largest cone of `roll-holder` is exact. Python makes it as a B-spline surface that is 0.01 % too small. The comparison uses a Python chapter with an exact cone.
- The order of the objects in a sliced file can be different, and the print time of one chapter differs by 5 seconds.
- The oracle starts in about 5 seconds, because it builds the program first.
- A chapter can not use a symbolic link as its incantation.
- The STEP reader of OCCT loses 260 bytes of memory for each file that is not valid.
- The MCP server gives the errors of the Blood package `mcp`. For an unknown tool, Blood gives the error -32602 of the protocol. Python gives a tool result with an error. For an unknown method, only the text is different. `parity/server.py` examines the exact answers.
- The MCP server knows the protocol versions 2025-06-18, 2025-11-25, and 2026-07-28. If a client asks for an older version, the server offers 2025-11-25. The Python server accepts 2024-11-05.

**What I found in the Python version.** I did not correct these:

- After a cast with `--no-manifest`, a usual cast says "the spell is already cast" and makes no print files. Use `--force`. The Blood version does the same.
- `claude/commands/show.md` names the folder `rites/`, but a page has `images/steps/`.

### Phase 5: decide

Compare the two versions and select one of these results:

- Release the Blood version as a second product, with its own version and its own tag prefix.
- Replace the Python version. Then a tool must change the Python incantations to Blood, or a person must write them again.
- Stop, and keep the result as a report.

#### The decision

**Blood replaces Python.** The owner of the project decided this on 2026-12-31. The recommendation before the decision was different: keep the Python version as the released product until Blood is stable.

This decision has these effects:

- **The Blood version is version 2.0.0.** A change of the programming language is a major change: each chapter must be written again in Blood. Before the release, the version is `2.0.0-dev.1`.
- New features go into the Blood version. Before phase 6, the Python version is the reference for the comparison.
- The two enclosures outside this repository move to Blood after the guide does.
- The reasons against a replacement below are risks now. They do not stop the work.

The first text of this section said "stop". Its most important reason was that badbloodcad has no `loft`, `fillet`, and other functions. That reason was not correct: I left these functions out. badbloodcad has them now, so a function is no longer a reason against Blood.

**What a real part shows.** One real part is a chapter outside this repository. Its Blood version uses `loft`, `chamfer`, `transform`, and `edges`. The page of the Blood version agrees with the page of the Python version in 19 of 19 checks.

**The limits of this port, which work can remove:**

- The use of Docker, and only Linux. Blood itself has releases for macOS and Windows. The port needs OCCT, Manifold, and FreeType for each system.
- The assembly guide, with `Callout`, `Wire`, `Figure`, and `Dimension`. The two enclosures outside this repository use them. The Python version has the guide since version 1.3.0 (2026-12-31), and the Blood version has the functions of version 1.2.0.
- The files that call OCCT directly. Other projects of the owner have such files, and a Blood chapter can not call native code. Each of these needs a function in badbloodcad.

**The risks of the replacement:**

1. **The language is not stable.** Its authors call it "early pre-alpha", with no compatibility before version 1.0. It had ten releases from 2026-12-22 to 2026-12-30.
2. **A person or an agent must write each part again.** The folder of the largest chapter has 1,856 lines of Python.
3. **There is no measured advantage for AI models.** The agent of phase 2 used more time and more tokens with Blood. That test had only one run for each version.

**The reasons for Blood:**

- A chapter can not read the disk or start programs.
- A large chapter casts in half the time.
- The compiler finds more mistakes.
- badbloodcad gives a correct result in 15 cases where badcad does not: see [All the functions of badcad](#all-the-functions-of-badcad).

#### All the functions of badcad

`tools/api.py` of badbloodcad reads each public function and each parameter of badcad, and searches for them in badbloodcad. Of 205 functions, none is missing without a reason. The file `tools/api.txt` gives the reason for each difference. Most are different names or options.

These functions have no version in badbloodcad:

- **Jupyter:** the four functions of `display`. `Solid.png` makes a picture.
- **The settings for all circles:** `set_circular_segments`, `get_circular_segments`, `set_min_circular_angle`, and `set_min_circular_edge_length`. Each function that makes a circle has the option `segments`.
- **The selection of the engine:** `set_engine` and `get_engine`. A program selects the kernel with `provide`.
- **The extra values of the mesh points:** `set_properties`, `num_prop`, and `num_prop_vert`. A mesh of badbloodcad has only its points and its triangles.
- **`Solid.status`:** an operation that fails gives an error.
- **The objects of Manifold and OCCT:** `Solid.manifold`, `Shape.cross_section`, and five functions of `occt`.
- **Internal steps:** three functions of `loft`, two of `GCode`, and `Engraver.gcode`. Other functions do these steps.

| Check | Result |
| --- | --- |
| The files of the exact kernel, compared with Python | 99 of 99 agree. The comparison found 15 of 15 incorrect inputs |
| The files of the mesh kernel, compared with Python | 84 of 84 agree. The comparison found 9 of 9 incorrect inputs |
| The Blood tests of badbloodcad | 2,269. All pass in the development build and in the release build. The memory checker finds no error |
| All the Blood tests, with part-grimoire | 6,150. All pass in the two builds and with the memory checker |
| The pages of twelve chapters | 18 pages, 351 of 351 checks agree. The comparison found 38 of 38 incorrect pages |
| The real part outside this repository | 19 of 19 checks agree |
| The MCP server, the oracle, and the plugin | 150 of 150, 56 of 56, 12 of 12, and 28 of 28 checks agree. The checks of the server changed with the package `mcp`: see [The differences from Python](#the-differences-from-python) |

**A chapter can use files.** The service `grimoire.Files` gives a chapter the drawings, the fonts, and the solids of its folder. It replaces `grimoire.Drawings`, which gave only the text of DXF files. The chapter still can not read the disk. A change of one of these files starts a new cast.

**A chapter needs no new code in part-grimoire for these functions.** It calls badbloodcad directly. See [All the functions of part-grimoire](#all-the-functions-of-part-grimoire).

**The new chapter `curves`** in `parity/chapters` uses `fillet`, `chamfer`, `loft`, `sweep`, `hull_points`, and an SVG file. It showed two differences, and I examined both:

- Python draws a full face in the color of the edge lines if the camera sees it almost from the side, here at 4 degrees. Blood gives it the correct light. I turned the part in the chapter, so that the comparison did not show this known difference. In step 3 of phase 6, `parity/python_cast.py` corrected the color in the Python pages.
- OCCT made 17,756 triangles from the swept handle in Python, and 17,752 in Blood. The mean distance between the two surfaces is 0.0003 mm. I changed the limit of the comparison from 0.0001 mm to 0.0005 mm for all the chapters. The comparison still finds a hole that is 0.1 mm away.

**What I found in badcad for Python.** I did not correct these. badbloodcad gives a correct result for each of them:

1. An exact `extrude` with `scale_top=(0, 0)` gives a broken solid.
2. An exact `extrude` with a different top fills the holes of the shape.
3. `threads()` with the exact engine gives a post with no thread between its ends.
4. `minkowski_sum` with a mesh that is away from the origin is wrong.
5. An exact polygon with loops that cross has a wrong area.
6. `hull_points` with flat points gives a solid with no volume in the mesh engine.
7. An exact `minkowski_sum` of the result of a boolean gives an open shell.
8. `ball_sweep` of a full circle gives only a flat disc.
9. An exact `sweep(closed=True)` gives a shell and fills the hole.
10. `round_top_variable` uses the smallest radius at each arc.
11. `evolve(join='miter')` always fails.
12. `inset_loft` refuses a correct cone if there are few levels.
13. An SVG file with a quadratic curve or an arc fails.
14. `shape2svg` puts the shape outside the picture.
15. `svg2polygons` also draws the paths in `clipPath`, `mask`, `marker`, and `pattern`. `smooth_normals` does not work, and its own comment says so.

#### The measurements

**The time.** The median of three runs, without print files. Python used its default renderer, which uses the graphics card. Blood used the CPU.

| Chapter | `scry`, Blood | `scry`, Python | `cast`, Blood | `cast`, Python |
| --- | --- | --- | --- | --- |
| `demo` | 4.0 s | 1.8 s | 5.3 s | 5.2 s |
| `cable-clip`, 3 pages | 4.7 s | 2.7 s | 6.4 s | 8.8 s |
| `mantis` | 18.7 s | 27.8 s | 24.8 s | 52.0 s |

Blood is faster for a large chapter. Python gives the first answer earlier for a small chapter.

**The mistakes.** `parity/mistakes.py` puts the same mistake in `demo` in the two languages, and starts `scry`. I selected the mistakes, and used one chapter, so this is not a statistic.

| Mistake | Blood | Python |
| --- | --- | --- |
| An incorrect name: a function, an option, a part, a step, or a screw (5 mistakes) | Found | Found |
| A function with no return value | Found | Found |
| An option with an incorrect type | Found | Found only by `cast` |
| A mistake in a branch that does not run (2 mistakes) | Found | Not found. `pyflakes` finds an unknown name |
| A mistake in a function that nothing calls | Not found | Not found |
| The result of a cut that nothing uses | Not found | Not found |
| A hole that misses the part, two sizes in the wrong order, or two parts in one position (3 mistakes) | Not found | Not found |

Of these 14 mistakes, Blood found 9. Python found 6 with `scry` and 7 with `cast`. A chapter that reads a private file or starts a program does not compile in Blood. Python runs it. Blood also refuses `40` in place of `40.0`, which is correct in Python.

**The upgrade of the language.** The two workspaces use Blood 0.0.28 now. I changed the version number and the lock file, and no code had to change. This is better than I expected, but it is only one upgrade.

**The size of the code**, with the tests:

| Version | Lines |
| --- | --- |
| Python: part-grimoire | 8,986 |
| Python: badcad | 4,746 |
| Blood: part-grimoire | 32,929, of which 14,472 are in `test` blocks |
| Blood: badbloodcad, with its C++ shim | 21,378, of which 8,618 are in `test` blocks |

Before the division of the tests, these numbers were 17,527 and 12,537.

**The four reasons to try Blood.** The section [Why Blood is a good test here](#why-blood-is-a-good-test-here) gives them:

| Reason | Result |
| --- | --- |
| A chapter can not read files or use the network. | Correct. This is the best result of the experiment. |
| The compiler finds errors before the program runs. | Partly correct. See the table of the mistakes. |
| `blood test` does not run a test again if nothing changed. | I did not see this. Each run did all its tests again. But `blood test <file>` runs only the tests of one file and its callers. |
| A build gives one program. | Not correct for this tool. Each cast needs the compiler, and thus the container. |

#### All the functions of part-grimoire

`blood/parity/api.py` makes the same comparison for part-grimoire. It reads the Python code of version 1.2.0, and searches for each name in the Blood version. `blood/parity/api.txt` gives the reason for each difference.

| What a chapter can use | Result |
| --- | --- |
| Functions, classes, and their parameters | 133 names. No difference without a reason |
| Keys of the rubric, with their kinds and choices | 62 of 62 agree |
| Kinds of reagents, with their dimensions | 17 of 17 agree |
| Mistakes that I put in the Blood code, to examine the comparison | It found 13 of 13 |

- **One function was missing:** `Shell.cover_outline()`, the flat shape of a back cover. The Blood version has it now.
- **The new chapter `bent`** in `parity/chapters` has a bent bar and a `level_set`, which are only meshes, and letters from a font file. The two versions refuse the chapter with the same reason. With `--allow-mesh`, 19 of 19 checks agree.
- **One copy is gone:** part-grimoire now uses `hull_loop` of badbloodcad. Its DXF code stays, because it knows the layers of a drawing.

#### The rules of the Blood skill

I read the [skill of Blood](https://github.com/anomalyco/blood/blob/dev/skills/blood/SKILL.md) before I wrote code, but I did not install it, and I did not obey two of its rules. The skill is now in `~/.claude/skills/blood`. I compared the two projects with it, and corrected these gaps:

- **"Already Exists".** The skill tells you to search the packages and `std` before you write a function. These parts now use them:

| Part | Before | Now |
| --- | --- | --- |
| The PNG reader, the PNG writer, and the smaller pictures | Three files of this port | The package `image`. Its Lanczos filter gives the same bytes as Pillow |
| The protocol of the MCP server | A loop with its own JSON-RPC messages | The packages `mcp` and `mcp.stdio` |
| The CSV file of the reagents | Its own quotes | The package `csv` |
| Hexadecimal numbers, little-endian and big-endian numbers, clean paths | Small functions | `std.enc`, `std.bytes`, and `std.path` |

- **`pub` or `priv` on each definition.** 325 definitions and fields had neither of the two words. In Blood, such a definition is public. All have one of the words now.

These functions stay, because no package gives the same result:

- **The grey map of the oracle.** The glass reads only a grey PNG file, and `image` writes only colors.
- **The texts that must agree with Python:** the nearest word for an incorrect key, the numbers with `%g`, and the texts with `repr`.
- **The vectors as pairs and triples.** The package `math` has its own types. The conversion is longer than these functions of one line.
- **The median of an arc.** `std.perf` has one for measurements, and its digits do not agree with Python.
- **The letters.** The outlines must agree with Python, and Python uses FreeType. I did not compare the package `text.font` with it.
- **The search for files, and the division of a command into words.** The package `walk` obeys `.gitignore`, and no package divides a command.

**The lock file of a chapter.** The package `mcp.stdio` can use the standard input and output. Blood refuses a lock file with such a package if no manifest approves it. So the workspace of a chapter gets the lock file without the packages that can use the operating system.

#### One behavior in each test

A test had many claims before, for example five incorrect DXF files in one test. Each test examines one behavior, and its name tells the behavior. After a failure, the name of the test is sufficient to know what is incorrect.

| Project | Tests before | Tests now |
| --- | --- | --- |
| badbloodcad | 334 | 2,269 |
| part-grimoire | 579 | 3,964 |

The tests of badbloodcad include 83 tests of its comparison with Python. The workspace of part-grimoire does not have these 83 tests, so it runs 6,150 tests.

All the tests together take about 3 minutes. The tests that start the compiler keep some claims together, because each of them takes 5 to 30 seconds.

**Each parameter has a test.** badbloodcad has a new command: `tools/gaps.py parameters`. It gives a constant value to each parameter, and to each field of an options structure. Then it runs the tests of the file and of its direct callers. If all the tests pass, no test examines the parameter.

| Measurement | badbloodcad | part-grimoire |
| --- | --- | --- |
| Changes of parameters that the tests find | 1,432 of 1,440 | 2,340 of 2,351 |
| Parameters that the tool can not change, for example a solid | 391 | 372 |
| Small errors in the code that the tests find, before | 797 of 1,055 | 946 of 1,115 |
| Small errors in the code that the tests find, now | 865 of 1,090 | 959 of 1,123 |

I examined the parameters that the tool can not change by hand, so for them there is no measurement. The last two rows use one third of the possible errors, and they do not include the folder `cli`. They showed 17 errors that only the earlier tests found. I added tests for 15 of them. The other two can not show a mistake: one changes a constant of a test, and one changes the volume of a pocket by 0.00002 mm³. I read these 17 errors, but not each error that the earlier tests also did not find.

These parameters have no test:

| Parameter | Reason |
| --- | --- |
| `corner_arc`: the z of two points | The function uses only x and y |
| `shape_sweep` and its function in the kernel: three numbers of the start matrix | They multiply z, and a flat shape has z = 0 |
| `candidates`: the elevation of the first camera | The function uses only the angle around the part. The Python version is the same |
| `roll`: the x and the y of the direction | The function uses only z |
| `heat_set_insert`: the third size of the insert | Only the function that cuts the hole uses it |
| `draw`: the near side and the far side of the view | The two change all the depths equally, so the picture is the same |
| `is_tty`: the number of the file | The service sets this parameter, and the answer is always `false` |
| `image_profiles`: the name of the Docker image | The function starts the real `docker`, and the container does not have it |
| `Oracle.page_folder`, `Oracle.page`, and `Oracle.views`: the aspect | The tool can not make this change. Each of them has a test with a different aspect |

I found two more parameters by hand: the vendor of the slicer in `image_profiles`, and its Flatpak name in `find_profiles`. Their tests must have the real `docker` and the real `flatpak`.

**The tests of errors examine the message.** 118 tests accepted each error, so an incorrect cause also passed. In this version, 117 of them examine the text. The other one starts `docker`, and its text is different on each computer.

**What this work found:**

- The repair of a solid could give an open surface, and badbloodcad accepted it. In this version, it is an error. The repair in badcad has the same weak point.
- The function `fused` had a parameter with no effect. I removed it.
- Three comments were not correct: `slices` of `extrude`, the ring of a text in a panel, and the direction at the edge of a hole. The Python version has the last two.
- The message for an incorrect `interfaces.toml` file showed the internal structure of the error. In this version, it gives the line and the column.

#### What the Python version can use

The experiment found problems of the Python version that need no Blood. No work on them started:

- A warning if a cut changes nothing, or if two parts have the same space. This is the most useful one, because no compiler finds these mistakes.
- A check with `pyflakes` in `scry`.
- The two errors in [The differences from Python](#the-differences-from-python).

### Phase 6: Blood becomes the product

A new part already works. I made one with `inscribe` in a folder outside this repository, and cast it. It had all its files 12 seconds later, and the print file has `arachne`. These steps stay:

1. **Commit the work, and merge version 1.3.0.** Complete (2026-12-31), on the local branch `blood-port`. The merge had no conflict. See [After the merge](#after-the-merge).
2. **Port version 1.3.0.** Complete (2026-12-31). See [The results of step 2](#the-results-of-step-2). Version 1.3.0 changed 1,585 lines of the Python source and 817 lines of the tests:
   - the rubric: `[guide]`, `[[manifestation.plates]]`, `numbers`, and the words for each part
   - the ritual: `shows`, `carries`, `absent`, `place`, `line`, `wiring()`, and `figures()`
   - the pictures with labels, dimensions, part numbers, and pins
   - the guide as an HTML file and a PDF file
   - the position of each part on its plate
   - the tools of the MCP server and the oracle that show these files
3. **Move the two enclosures outside this repository.** Complete (2026-12-31). See [The results of step 3](#the-results-of-step-3). They have 1,856 and 1,808 lines of Python.
4. **Install the Blood version.** Complete (2027-01-01). The command `part-grimoire` and the Claude plugin start the Blood version. See [The results of step 4](#the-results-of-step-4).
5. **Release version 2.0.0.** Complete. The README, the documentation, and the releases show the Blood version as the product. See [the results of step 5](#the-results-of-step-5).

**Gate for each step:** the comparison with Python agrees, and all the tests pass.

#### After the merge

The 419 Python tests pass. The Blood code did not change in the merge. These comparisons use the Python version, so they show what step 2 had to add:

| Check | Result after the merge |
| --- | --- |
| `parity/api.py` | It stops, because it does not know the new kinds of keys in the rubric |
| `claude/sync_references.py --check` | Six references are different from `docs/`. Do not copy them before the functions are in the Blood version |
| `slice.each` in `build.json` | Missing in Blood: the parts, the time, and the weight of each plate |
| `Metadata/project_settings.config` in the assembly file | Missing in Blood: the print settings of `[manifestation.settings]` |

All the other files of the twelve chapters agree. The comparison of `cable-clip` stopped after its first page.

#### The decisions before the code of phase 6

- **The PDF file.** Chrome makes it, and a chapter can not start a program. So the command starts Chrome, as it does for the slicer.
- **The text in the pictures.** Python uses DejaVu Sans from `matplotlib`, and this repository can not have a font file. The Blood version reads the font of the computer with the letters of badbloodcad.
- **The comparison of the pictures with text.** First compare the position, the text, and the color of each mark as numbers. Then compare the pixels, as for the other pictures.
- **The print files.** The position of a part and the settings of the assembly file change `.3mf` files. After each change, the command reads the file again and makes sure that `wall_generator` is `arachne`.
- **The packages.** Before I write a function, I compare `md` (Markdown), `html` (special characters), and `text.font` with the Python result.

#### The results of step 2

The Blood version has all the functions of version 1.3.0. The two versions agree in each check:

| Check | Result |
| --- | --- |
| The pages of fourteen chapters, with `parity/run.sh` | 409 of 409 |
| Incorrect pages that the comparison must find | 46 of 46 |
| The names, the keys of the rubric, and the kinds of reagents, with `parity/api.py` | 0 open differences |
| The answers of the MCP server for `demo` and `cables` | 150 of 150, and 62 of 62 |
| The answers of the oracle for `demo`, `sizes`, and `cables` | 56 of 56, 12 of 12, and 30 of 30 |
| The examples and the links of the plugin, with `parity/plugin.py` | 30 of 30 |
| The tests, in the dev build, the release build, and the build with the address sanitizer | 6,795 of 6,795 |

- **The new chapters.** `sensor-box` is an example with a guide. `parity/chapters/cables` uses each new option.
- **The guide.** The HTML file has the same text as the Python file. The two PDF files have the same number of pages.
- **The pictures with text.** The position and the size of each mark agree. A small number of pixels at the edges of the letters is different, so these pictures have their own limit: 0.4 % of the pixels.
- **The style of the guide.** `style.blood` is a copy of `guide.css`. `claude/sync_references.py --check` finds a difference between them.
- **The parameters.** I gave each new parameter an incorrect value, 622 in all, and the tests found 615 of them. The other seven are not gaps:
  - Three are the move in a matrix, and a move can not make a mirror image.
  - Two are the near side and the far side of the view in `draw`. The depth and its limit have the same scale, so the picture stays the same.
  - Blood refuses the last two. The test "a bold letter is wider" examines this parameter.

**What this work found:**

- The Python version calculates an incorrect `build_hash` for a chapter with wires or with a setting that the slicer ignores. A loop in `cast.py` uses the name `key` again. Each cast then makes the page again. The Blood version is correct.
- The Python page viewer shows the heading `Numbered: ` without a name.
- A key without `:` stopped the MCP server of the Blood version. I corrected this error, and it has a test.

#### The results of step 3

The two enclosures are the largest chapters: nine printed parts, 126 items, and an assembly guide with 13 steps. Their Blood versions are in the repository of the enclosures. The Python files did not change.

| Check | Result |
| --- | --- |
| The page of the first enclosure | 70 of 70 |
| The page of the second enclosure | 70 of 70 |
| The tests of the two chapters | 325 of 325, and 311 of 311 |
| The pages of fourteen chapters again, because the library and the comparison changed | 409 of 409, and 46 of 46 incorrect pages found |
| The real part again | 19 of 19 checks, and 11 of 11 tests |
| The MCP server, the oracle, and the plugin again | 150 and 62, 56, 12, and 30, and 30. All agree |
| The tests of part-grimoire and badbloodcad in the dev build | 6,797 of 6,797 |
| The tests of badbloodcad in the release build, and with the memory checker | 2,263 of 2,263 in each |
| The files of badbloodcad, compared with Python | 99 of 99, and 84 of 84. The comparison found 24 of 24 incorrect inputs |

- **The fit checks are now tests.** The Python enclosures have two programs, `check.py` and `corners.py`. They examine the fit, the screws, the assembly paths, the tilt, and the corners. In Blood these are tests in the chapter.
- **The checks find mistakes.** I made ten copies with one incorrect dimension in each. The Blood tests found a mistake in each copy. I also started the Python checks on four of the copies. The Blood tests found the same mistakes.
- **A correction in badbloodcad.** `curves_shape` started an outline at an edge that depended on rounding. `loft_faces` with `same_edges` then connected the incorrect edges. The function now keeps the first edge, and it has two new tests.
- **The Python cast of the comparison.** `parity/python_cast.py` starts the Python version with two changes. It gives a flat face its correct color when the camera sees it almost from the side. It also makes the pictures in parallel, because one enclosure needed more than 15 minutes.
- **The print times.** Two meshes of one solid have different triangles, so a print time in the guide can be different by one minute. The comparison of the guide ignores the times. The check of the slicer record examines them.
- **The pictures with text.** The spot limit is 50 pixels, not 45, because large letters have longer edges. The comparison still finds all the incorrect pages.
- **A difference in the corner check.** Each plane is 0.001 mm above the middle of its layer. Python puts the last plane of the tray exactly in its top face, and the outline in that plane is not defined. If the last layer of a part is not more than half full, the Blood check does not examine it.

#### The results of step 4

`blood/install.sh` builds the command and installs it for one user. The Python version 0.4.0 was the installed version before.

- **The installation is a copy.** The first plan was a start from the main checkout. But that checkout is on `main`, which has no Blood code. A link to a worktree stops when the worktree goes away. The copy is in `~/.local/share/part-grimoire/blood`, and it has all its files.
- **The Python version stays on the computer.** Its environment is in `~/.local/share/part-grimoire/venv`. Only the link `~/.local/bin/part-grimoire` changed. The checks of the Python enclosures also use this environment.
- **The plugin has the name `part-grimoire`.** It starts `part-grimoire` from the `PATH`. Before, it started a file of the checkout.
- **The Python chapters do not cast with this command.** It shows the error `the incantation box.py must be a Blood file (.blood)`. Each Python chapter in use has a Blood chapter.

| Check | Result |
| --- | --- |
| A new part with `inscribe` and `cast`, in a clean environment outside the repository | All its files. The print files have `arachne` |
| The real part and the first enclosure, with the installed command | All their files. The print files have `arachne` |
| The MCP server of the installed plugin: `augur`, `inscribe`, `scry`, `cast`, `read_page`, and `view` | 6 of 6 |
| A new session of Claude Code | The plugin is on, and its server is connected. No model used the tools |
| `parity/plugin.py` | 30 of 30 |
| The installer: a second run, the removal, and five incorrect uses | All correct |

This item stays for step 5:

- `part-grimoire gaze` needs the scrying glass, and the glass is not built on this computer. It was not built for the Python version either.

#### The results of step 5

The Blood version moved from the folder `blood/` to the root of the repository. The Python source, its tests, and its package files are not in the repository now.

- **The installation.** `install.sh` builds the command in the container and installs it for one user. The Python package is not necessary, and PyPI stays at version 1.3.0.
- **The releases.** The Publish workflow builds the command, makes the archive `part-grimoire-linux-x86_64.tar.gz`, installs it, and casts an example. Then it makes the release on GitHub.
- **The tests in the workflows.** They build the native libraries one time and keep them in the cache of GitHub. The jobs `Python 3.12` and `Python 3.14` test the scripts of the repository, and the job `Installer` tests the installation.
- **The documentation.** Each page shows the Blood code. `parity/plugin.py` compiles each example of the pages, and compares the options of the command line page with `--help`.
- **Gaps of the port that this step closed.** The command reads `rubric.json` again. The drawings accept `POLYLINE`, `ELLIPSE`, `SPLINE`, and the bulge of an arc. The fasteners have the option `gaps`.

| Check | Result |
| --- | --- |
| The tests of part-grimoire and badbloodcad in the dev build | 6,879 of 6,879 |
| The pages of fourteen chapters, with `parity/run.sh` | 409 of 409 |
| Incorrect pages that the comparison must find | 46 of 46 |
| The MCP server, the oracle, and the requests to Jev | 150 and 62, 56, 12, and 30, and 13, 18, and 38. All agree |
| The mistakes in a chapter, with `parity/mistakes.py` | The Blood version finds 12 of 18, and the Python version finds 6 of 18 |
| The examples and the links of the documentation, with `parity/plugin.py` | 51 of 51 |
| The code of the glass that talks to the command, with `parity/glass` | Each answer is correct |

## How to compare the two versions

Make the reference pages again with the current Python release and one pinned environment. An older version made some of the pages in `examples/`. For example, the page of `demo` comes from version 0.6.0.

| Output | Rule |
| --- | --- |
| STL, STEP, assembly | The volume differs by less than 0.01 %, and each side of the bounding box by less than 0.01 mm |
| STEP | Python reads the file, and it has the same solids, names, and colours |
| DXF | The same layers and loops, and the area of each loop differs by less than 0.1 % |
| BOM, page text | The same text, except the version, the hash, and the file checksums |
| Pictures | The same camera and dimensions. A pixel agrees if it is near one of the 9 reference pixels around it. A maximum of 0.2 % of the visible pixels can disagree, and a maximum of 30 pixels in a square of 12 by 12 pixels |

Do not compare the bytes of the CAD files. The two versions can have different triangles.

## The risks

| Risk | Action |
| --- | --- |
| A new Blood release breaks the code. | Pin the compiler. Use `blood rewrite` between two phases. |
| The ownership checker accepts some unsafe programs. Its security policy says this. | Keep native code in badbloodcad. Run its tests with the address sanitizer. |
| A compiler error stops the work. | Make a small example and report it. If there is no other method in one day, stop at the gate. |
| AI models know little Blood, because the language is new. | Load the Blood skill in each session. Phase 2 measured the effect. |
| Two versions of the same tool need twice the work. | Make no new feature in the Blood version before phase 5. |
| macOS and Windows need their own OCCT builds. | Support only Linux x86-64 until phase 5. |

## Sources

- [Blood README](https://github.com/anomalyco/blood) and [security policy](https://github.com/anomalyco/blood/blob/dev/.github/SECURITY.md)
- [C interface guide](https://github.com/anomalyco/blood/blob/dev/docs/guide/ffi.md), [packages guide](https://github.com/anomalyco/blood/blob/dev/docs/guide/packages.md), and [ownership guide](https://github.com/anomalyco/blood/blob/dev/docs/guide/ownership.md)
- [The list of Blood packages](https://github.com/anomalyco/blood/blob/dev/pkg/README.md)
- [The C interface of Manifold](https://github.com/elalish/manifold/tree/master/bindings/c)
