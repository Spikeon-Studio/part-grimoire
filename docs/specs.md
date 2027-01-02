# Part specs

A part spec is a JSON file that has the parameters, the functions, and the outputs of a part. The package `spec` reads the file and makes the solids with badbloodcad. Use a spec if a program or a database writes the part. Use an [incantation](incantation.md) if a person writes it.

The expressions in a spec look like Python, and they give the same results. The package reads them itself, so you do not need Python. A spec can not run a command, and it can not write a file.

## Example

```json
{
  "format": 1,
  "name": "label",
  "engine": "occt",
  "params": { "WIDTH": 40, "HEIGHT": "=WIDTH / 4", "HOLES": [6, "=WIDTH - 6"] },
  "defs": {
    "hole": {
      "args": ["x", "size"],
      "defaults": { "size": 3 },
      "do": [{ "return": "badcad.cylinder(h=10, d=size).move(x, HEIGHT / 2, -1)" }]
    }
  },
  "make": [
    { "do": [{ "part": "badcad.cube(WIDTH, HEIGHT, 3)" }] },
    { "do": [{ "for": "x", "in": "HOLES", "do": [{ "cut": "hole(x)" }] }] }
  ],
  "outputs": { "{NAME}.step": "make()" }
}
```

A Blood program loads the file and makes its outputs:

```rust
provide { std.sys.Host, badbloodcad.Kernel.Exact, spec.Library.None } {
    let machine = spec.Machine.new()
    let label = machine.load("label__spec.json", [])?
    for (name, value) in machine.outputs(label)? {
        for part in machine.solids(value)? { std.sys.Fs.write(name, part.step()?)? }
    }
}
```

To change a parameter, give its name and its value to `load`, for example `[("WIDTH", .Whole(60))]`.

## The keys of the file

| Key | Contents |
| --- | --- |
| `name` | The name of the part. The expressions get it as `NAME`. This key is necessary. |
| `engine` | `occt` for an exact solid, or `manifold` for a mesh. |
| `params` | The parameters. Text that starts with `=` is an expression. All other values stay as they are. |
| `text` | More parameters that are only text. An `=` at the start has no effect. |
| `defs` | The functions. Each function has `args`, `defaults`, `kwargs`, and its statements in `do`. |
| `files` | Short names for files adjacent to the spec. |
| `include` | More JSON files. The spec gets their functions, parameters, texts, and files. |
| `make` | The steps of the part. Each step gets the variable `part` of the step before it. |
| `outputs` | The name of each output and the expression of its solid. With no outputs, the spec has one: `make()`. |
| `exports` | Names that a different spec can use. |

## Statements

Each statement is an object with one of these keys:

| Key | Effect |
| --- | --- |
| `let` | Set variables: `{"let": {"a, b": "(1, 2)"}}` |
| `part` | Start the part with this solid. |
| `add`, `cut` | Add a solid to the part, or cut a solid from it. |
| `for`, `in`, `do` | Repeat the statements for each item. `break` and `continue` also operate. |
| `if`, `then`, `else` | Do the statements if the condition is true. |
| `return` | Give the result of a function. |
| `call` | Calculate an expression, and ignore its result. |
| `engine`, `do` | Use a different engine for the statements. |
| `try`, `as`, `except` | Continue after an error. |
| `stop` | Stop with an error that has this text. |
| `emit`, `make`, `once` | Add one output. Use it in the list `outputs`. |

## Names in the expressions

| Group | Names |
| --- | --- |
| Python | `len`, `range`, `zip`, `enumerate`, `sorted`, `min`, `max`, `sum`, `round`, and the other usual functions |
| Numbers | `sin`, `cos`, `sqrt`, `hypot`, `atan2`, `radians`, and more |
| badcad | `badcad.cube`, `badcad.cylinder`, `badcad.loft`, `badcad.hull`, and more. badbloodcad makes each of them. |
| Short shapes | `box2`, `rounded_rect`, `polygon`, `z_slab`, `both_sides`, and more |
| Edges | `round_edges` and `draft_cylinders` |
| Files | `dxf`, `read_json`, `exists`, `here`, and `sibling` |

If a spec uses a name that the package does not have, the error is `spec.Error.Missing` with the name. An unused function with such a name causes no error.

## Add your own functions

The service `spec.Library` gives more functions to the specs. Write a layer with two functions:

- `find` tells if the library has a name.
- `call` gets the arguments and makes the value. `Arguments.bind` gives each argument its name.

Your program selects the layer in `provide`. Thus a spec can use only the functions that the program gives.

## Limits

- `round_edges` rounds a curved line of edges only if OCCT can make the full round. If OCCT can not, a straight line of edges gets its round from a cutting tool. A curved line then gives an error.
- The names `set_field`, `get_field`, `write_models`, `print_job`, `dxf_chains`, and `chains_plan` are not there.
- A spec is not a chapter. `part-grimoire cast` does not read it.

[Documentation](index.md)
