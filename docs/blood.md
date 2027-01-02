# Blood for a chapter

Blood is a small typed language. This page has only the rules that a chapter needs. The [repository of Blood](https://github.com/anomalyco/blood) has the full language.

## The rules

- A file starts with `namespace <name>`. A comment starts with `//`, and `///` before a definition is its description.
- A number has one type. Sizes are `f64`, so write `3.0`. In a list or a `for` loop, give the type one time: `[-15.0f64, 15.0]`.
- `let x = …` makes a variable. You can give it a new value: `x = x.cut(hole)?`.
- The last expression of a function is its result. There is no `;` and usually no `return`.
- A function names its services after `needs`, and its errors after `fails`. `?` after a call gives the error to the caller.
- Text has double quotes. `"$name"` and `"${a + 1}"` put a value in the text. For a dollar sign, write `$$`.
- A function without `pub` or with `priv` is only for the chapter. The cast needs `pub` for `talismans`, `ritual`, `figures`, `prints`, and `Aspect`.

If you know Python, this table helps you:

| Python | Blood |
| --- | --- |
| `if x: … else: …` | `if x { … } else { … }`. It also gives a value: `let d = if big { 5.0 } else { 3.0 }`. |
| `for k in range(4):` | `for k in 0u64..4 { … }`. To calculate with it, write `k.to_f64()`. |
| `for x, y in points:` | `for (x, y) in points { … }` |
| `[f(p) for p in points if p > 0]` | `[f(p) for p in points if p > 0.0]` |
| `math.pi`, `math.sin(a)` | `std.f64.PI`, `std.f64.sin(a)` (the angle is in radians) |
| `abs(x)`, `math.sqrt(x)` | `std.f64.abs(x)`, `std.f64.sqrt(x)` |
| `None`, a value | `.None`, `.Some(value)` |
| `a and b`, `a or b`, `not a` | `a && b`, `a \|\| b`, `!a` |
| `body -= hole` | `body = body.cut(hole)?` |

Give the type of a list that a loop fills. Also give the type of a list of tuples:

```rust
priv fn pins() -> badbloodcad.Solid needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    let places: Vec<(f64, f64, f64)> = [(0.0, 0.0, 5.0), (12.0, 0.0, 8.0)]
    let list: Vec<badbloodcad.Solid> = []
    for (x, y, h) in places { list.push(badbloodcad.cylinder(h: h, d: 4.0)?.translate(x: x, y: y)?) }
    for k in 0u64..6 {
        let a = k.to_f64() * std.f64.PI / 3.0
        list.push(badbloodcad.sphere(d: 3.0)?.translate(x: 20.0 * std.f64.cos(a), y: 20.0 * std.f64.sin(a))?)
    }
    badbloodcad.union(list)?
}
```

A structure keeps values together:

```rust
priv struct Post { priv x: f64, priv y: f64, priv height: f64 = 10.0 }

priv fn posts() -> Vec<Post> { [Post { x: 1.0, y: 2.0 }, Post { x: 3.0, y: 4.0, height: 12.0 }] }
```

## Tests

A `test` block is in the same file as the functions that it tests. `provide` gives the kernel to the block:

```rust
priv fn wall(height: f64) -> badbloodcad.Solid needs { badbloodcad.Kernel } fails { badbloodcad.Error } { badbloodcad.cube(20.0, 2.0, height)? }

test "the wall has its height" {
    provide { badbloodcad.Kernel.Exact } { assert wall(16.0)?.bounds()?.z1 == 16.0 }
}
```

The example of `inscribe` has a test. The compiler examines each test, so change the test when you change its functions. `scry` and `cast` do not run the tests.

## Errors of the compiler

The cast shows the file, the line, and frequently a hint. The usual causes:

| Error | Cause and correction |
| --- | --- |
| An error in `page/main.blood` | The type of a field in `Aspect` is not the type of the values in the rubric. See [The functions](incantation.md#the-functions). |
| `service_wiring` | The function calls a function that needs a service. Add `needs { badbloodcad.Kernel }`. Also add `grimoire.Files` or `grimoire.Remixes` if you use them. |
| `unhandled_failure … is not handled here` | A call that can fail has no `?`, or `fails` does not name its error. Add `?`, and add `badbloodcad.Error` or `grimoire.Error` to `fails`. |
| `type_mismatch: expected f64, found u64` | A number has no decimal point, or a counter needs `.to_f64()`. |
| ``type_mismatch: `?` needs a call that can fail`` | The function that you call has no `fails`. Remove the `?`, or add `fails` to that function. |
| `argument_arity_mismatch` | An option has no label. Write `translate(z: 3.0)`, not `translate(0.0, 0.0, 3.0)`. |
| `invalid_operator` | Solids have no `+` and `-`. Use `add` and `cut`. |
| `unbound_name` | There is no function with this name. See [The solids](incantation.md#the-solids). |
| `duplicate_definition` | Two functions of one namespace have the same name, also in two files. |
| `syntax_error … is a keyword` | Use a different name, for example in place of `region`, `test`, `layer`, or `service`. |
| `convention_mismatch`, `view_escapes` | The code puts a value into a list or into a different value, and also uses it again. Add `.clone()`. A solid does not need it. |

## Errors of the chapter

| Message | Cause and correction |
| --- | --- |
| `the incantation must have the function pub fn talismans()` | The function is not there, or it has no `pub`. |
| `the incantation x.py must be a Blood file` | The chapter is for version 1 of part-grimoire, which used Python. See [Chapters from version 1](#chapters-from-version-1). |
| `the talisman "x" is empty` | A cut removed all the material. |
| `rite "x" is not defined` | Add `r.rite("x")?` before the items. |
| `absent has the rite "x", but the ritual has no such rite` | `absent`, `shows`, or `carries` names a rite that the ritual did not add. |
| `the wires "x" and "y" use the same pin` | Correct the pin of one of the two wires. |
| `the camera of the wiring shows the pins in 3 rows` | Look at the connector from the side where the plugs go on: change `camera` of `wiring`. |
| `the guide shows the figure 'x', but figures() … makes …` | `cover` or `figure` in the rubric has a name that `figures` does not give. |
| `[[manifestation.plates]] has no position for x` | Give each talisman one position, or remove all the `[[manifestation.plates]]` tables. |
| `x is not fully on plate 1`, `x and y are nearer than 1 mm on plate 1` | Change the position in the rubric. See [The position of each talisman](familiar.md#the-position-of-each-talisman). |
| `there is no Chrome or Chromium` (a warning) | The page has the guide as an HTML file, but no PDF file. Show the message to the user. |
| `the computer does not have the font DejaVu Sans` | A picture with text needs it. Show the message to the user. |
| `the numbered exploded view does not show x` (a warning) | A different item hides the part. Change the camera of the unveiling, or use `place`. See [Control the pictures](incantation.md#control-the-pictures). |
| `reagent "x" has no kind` | Add `[reagents."x"]` with `kind` to the rubric, or give `solid`. |
| `not exact solids …, so no STEP file` | An operation gave a mesh. See [The incantation](incantation.md#exact-solids-and-meshes). |
| `the negative file is missing` | The user must download a file. See [Interfaces](interfaces.md#download-the-files-that-you-use). |
| `the spell is already cast` | The inputs did not change. Use `--force`. |

## Chapters from version 1

Version 1 of part-grimoire used Python. Version 2 can not cast a chapter with a `.py` incantation. To move a chapter to version 2:

1. Write the incantation again in Blood. The names of the functions are the same: `talismans`, `ritual`, and `figures`.
2. Set `incantation` in the rubric to the `.blood` file.
3. Remove `jev` from `[scrying]`. If `renderer` is `"gl"`, set it to `"auto"`.
4. Cast the chapter. Compare the volumes that `part-grimoire scry` shows with the volumes of version 1.

All the other tables of the rubric, `visions.toml`, and the pages are the same.

To cast a chapter of version 1 without a change, use the last Python version: `pip install part-grimoire==1.3.0`.
