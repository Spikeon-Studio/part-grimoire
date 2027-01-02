<h1><img src="assets/headers/reagents.png" alt="Reagents" width="100%"></h1>

A reagent is a hardware item that the ritual uses: a screw, a nut, a magnet, an insert. The reagent list is the bill of materials (BOM) of the page. It has a line for each talisman and each reagent.

## Describe a reagent

Give the shape of a reagent in the rubric, with its kind and its dimensions in mm:

```toml
[reagents."M3x12 screw"]
kind = "screw"
d = 3
length = 12
```

Then use it in the ritual by its name:

```text
r.reagent("M3x12 screw", at: (-9.0, 0.0, 20.0), axis: (0.0, 0.0, 1.0), rite: "latch")?
```

The [rubric reference](rubric.md#reagent-kinds) lists each kind with its dimensions. Each kind has its seat at the origin and its axis along +z. The axis points out of the part. A screw has its head above the seat and its shank below. A magnet, an insert, a nut, a washer, and a rod are below the seat.

![The eight basic reagent kinds, with the dimensions that the rubric gives them.](assets/figures/kinds.png)

*The eight basic reagent kinds, with the dimensions that the rubric gives them. The [fastener kinds](fasteners.md#rubric-kinds) have standard sizes.*

![The dimensions change the shape. Here, three screws with d = 3.](assets/figures/screw-length.png)

*The dimensions change the shape. Here, three screws with d = 3.*

![The seat and the axis of the two reagents of the cable-clip example.](assets/figures/seat-axis.png)

*The seat and the axis of the two reagents of the cable-clip example.*


## Screws, nuts, washers, and inserts

For screws, use `grimoire.install`. One call gives the holes in the talismans. It also gives the reagents: the screw, the washer, and the nut or the insert. It has metric and imperial sizes. See [Fasteners](fasteners.md).

## Other shapes

For a shape that is not a kind, give the solid in the incantation. Build it with its seat at the origin and its axis along +z:

```text
r.reagent("Bracket", at: (0.0, 0.0, 5.0), axis: (1.0, 0.0, 0.0), solid: .Some(bracket()?))?
```

## Prices

Give the price of a pack, and the number of items in the pack:

```toml
[reagents."M3x12 screw"]
kind = "screw"
d = 3
length = 12
price = 7.49
pack = 100
url = "https://example.com/m3-screws"
```

The reagent list gives each line:

| Column | Meaning |
| --- | --- |
| `qty` | The number of items in the ritual. |
| `used_in` | The rites that use the item. `start` means that the item is there from the start. |
| `unit_price` | `price / pack`. |
| `cost` | `qty × unit_price`. |
| `packs` | The number of packs to buy. |
| `grams` | The filament weight of a talisman: its volume × `[materia] density`. |

![The reagent list of the cable-clip example.](assets/figures/reagent-table.png)

*The reagent list of the cable-clip example.*


A talisman with no price costs its filament: `grams / 1000 × [materia] price_per_kg`. To set the price of a talisman, add a table with only a price:

```toml
[reagents.latch]
price = 0.35
```

A reagent with no price has no cost. The page text, `scry`, and the cast log name each reagent that has no price.

## Numbers

If the chapter makes a [guide](guide.md), or if `[page] numbers` is `true`, each line has a number. The numbered exploded view and the steps of the guide use the same numbers. A fastener has a letter. See [The numbers of the parts](guide.md#the-numbers-of-the-parts).

## Phantoms

A phantom is an item that shows in the pictures but is not a part of the product. An example is a rail that the part attaches to. Give `phantom: true` to `talisman` or `reagent`. A phantom is not in the reagent list.

![A cable as a phantom shows how to use the part. The cable is not in the reagent list.](assets/figures/phantom.png)

*A cable as a phantom shows how to use the part. The cable is not in the reagent list.*


## The reagent files

| File | Contents |
| --- | --- |
| `bom.csv` | One row for each line. |
| `bom.json` | The lines, the total, the filament weight, and the names with no price. |
| `bom.md` | The table in Markdown. The page text has the same table. |

All money is in dollars.
