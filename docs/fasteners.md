<h1><img src="assets/headers/fasteners.png" alt="Fasteners" width="100%"></h1>

The `partgrimoire.fasteners` module has screws, nuts, washers, and heat-set inserts, in metric and imperial sizes. One call to `install()` gives a fastener. The fastener gives the cut for the talismans and the reagents for the ritual.

![The five ends of a fastener, in section.](assets/figures/fastener-ends.png)

*The five ends of a fastener, in section.*

## Install a fastener

Make the fasteners one time, at the top of the incantation. Subtract the cut of each fastener from each talisman that it goes through. Then add the fasteners to the ritual:

```python
from partgrimoire import Ritual
from partgrimoire.fasteners import HeatSetInsert, install

# Four M3x10 screws go down through the 3 mm cap into heat-set inserts in the base.
SCREWS = [install("M3", at=(x, y, 15), direction=(0, 0, -1), length=10, end=HeatSetInsert(grip=3))
          for x in (-15, 15) for y in (-15, 15)]


def base():
    body = ...
    for screw in SCREWS:
        body -= screw.cut()
    return body


def ritual(talismans):
    r = Ritual()
    r.rite("inserts")
    r.rite("screws")
    ...
    for screw in SCREWS:
        r.fastener(screw, rite="screws", end_rite="inserts")
    return r
```

The getting-started model (`part-grimoire inscribe`) uses this code.

## The arguments of `install()`

`install(size, at, direction, length, end=Threaded(), recess=0, head="socket", bit="hex", tip="flat", thread="coarse", thread_length="full", washer=False, spin=0, system="metric")`

| Argument | Meaning |
| --- | --- |
| `size` | A size of the system: `"M3"` (or `3`) in metric, `"#6"` or `"1/4"` in imperial. |
| `at` | The point where the screw goes into the face of the part, in mm. |
| `direction` | The direction in which the screw moves when you turn it in. |
| `length` | A standard length of the system: mm in metric, inches in imperial (`"1/2"` or `0.5`). It is the length in the name of the screw. |
| `end` | The item that holds the screw at its tip. See [The ends](#the-ends). |
| `recess` | The depth of the seat below the face, in mm. `0` puts the head on the face. |
| `head`, `bit`, `tip`, `thread`, `thread_length` | The shape of the screw. See [The screw](#the-screw). |
| `washer` | `True` puts a washer under the head. |
| `spin` | A turn of the nut pocket about the axis, in degrees. |
| `system` | `"metric"` or `"imperial"`. |

`install()` checks the fastener. For example, it stops with an error if the screw is too short for its nut. It also stops if the length is not a standard length.

## Distances along the screw

All distances are in mm, from the face, along `direction`.

- The seat is at `recess`. A counterbore opens the face to the seat.
- A washer sits on the seat, and the head sits on the washer.
- The seat of a countersunk screw or a grub screw is the top of the screw. The other heads sit on the seat.
- The tip is at the seat plus `length`.

## The ends

| End | The screw holds in | The cut |
| --- | --- | --- |
| `Threaded(grip=0)` | Its own thread, in the plastic. | A clearance hole to `recess + grip`, then a pilot hole to the tip. |
| `HeatSetInsert(mount="front", grip=0)` | A heat-set insert. The insert goes in from the side of the head. Its top is at `recess + grip`. | A clearance hole to the insert, then the hole of the insert. |
| `HeatSetInsert(mount="back", recess=0)` | A heat-set insert. The insert goes in from the opposite face. Its end is at the tip. | A clearance hole to the insert, then the hole of the insert to the opposite face. |
| `HexNut(recess=0)` | A hex nut. The nut sits at the tip. | A clearance hole to the nut, then a hex pocket to the opposite face. |
| `SquareNut(recess=0)` | A square nut. The nut sits at the tip. | A clearance hole to the nut, then a square pocket to the opposite face. |

- `grip` is the thickness of the piece that the screw holds down, below the seat.
- The `recess` of an end is the depth of the nut or the insert below the opposite face.
- A back insert can not pull out when you tighten the screw. A front insert is easier to install.
- A nut pocket and a back insert open 1 mm out of the opposite face. Put the face at the tip plus the `recess` of the end.

## The screw

![The five heads.](assets/figures/screw-heads.png)

*The five heads.*

![The five bits, from above.](assets/figures/screw-bits.png)

*The five bits, from above.*

![The tip, the thread, and the thread length.](assets/figures/screw-shanks.png)

*The tip, the thread, and the thread length.*

| Argument | Values |
| --- | --- |
| `head` | `"socket"`, `"short_socket"`, `"button"`, `"countersunk"`, `"grub"` |
| `bit` | `"hex"`, `"phillips"`, `"flathead"`, `"torx"`, `"security_torx"` |
| `tip` | `"flat"` (a machine screw), `"self_tapping"` (a point, for plastic) |
| `thread` | `"coarse"`, `"fine"` |
| `thread_length` | `"full"`, or a standard length of the system that is less than `length` |

- A grub screw has no head. Its bit is in its top.
- A countersunk head is 90° in metric and 82° in imperial.
- A self-tapping screw must have `end=Threaded()`. Its pilot hole is 0.8 × the size.
- A thread with `thread="fine"` has a smaller pitch. Its pilot hole is larger.
- The pictures show the thread as rings at the pitch of the thread, not as a helix.

The words of the values are not case-sensitive, and a space is the same as `_`. Thus `"Short Socket"` and `"short_socket"` are the same.

## Systems, sizes, and lengths

| System | Sizes | Standard lengths |
| --- | --- | --- |
| `"metric"` | M2, M2.5, M3, M4, M5, M6, M8 | 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 90, 100 mm |
| `"imperial"` | #2, #4, #6, #8, #10, 1/4, 5/16 | 1/8, 3/16, 1/4, 5/16, 3/8, 7/16, 1/2, 5/8, 3/4, 7/8, 1, 1-1/4, 1-1/2, 1-3/4, 2, 2-1/4, 2-1/2, 3 inch |

`METRIC.sizes`, `METRIC.lengths`, `IMPERIAL.sizes`, and `IMPERIAL.lengths` give the same lists in Python. A metric thread is ISO 261. An imperial thread is UNC (`"coarse"`) or UNF (`"fine"`).

## Reagent names and prices

Each part of a fastener is a reagent with a name. Give the price of a name in the rubric:

```toml
[reagents."M3x10 socket head screw"]
price = 6.99
pack = 100

[reagents."M3 heat-set insert"]
price = 9.99
pack = 100
```

| Fastener | Reagent names |
| --- | --- |
| `install("M3", ..., 10, HexNut(), washer=True)` | `M3x10 socket head screw`, `M3 washer`, `M3 hex nut` |
| `install("M3", ..., 10, thread="fine", bit="torx")` | `M3x0.35x10 socket head screw, Torx` |
| `install("M4", ..., 20, head="countersunk", tip="self_tapping", thread_length=12)` | `M4x20 countersunk screw, self-tapping, 12 mm thread` |
| `install("#6", ..., "1/2", HeatSetInsert(), head="button", system="imperial")` | `#6-32 x 1/2" button head screw`, `#6-32 heat-set insert` |

The ritual puts the reagents in the reagent list. The rubric does not have to give a `kind` for them.

## `Ritual.fastener()`

`fastener(fastener, rite=None, explode=1.0, end_rite=None, end_explode=None)`

| Argument | Meaning |
| --- | --- |
| `fastener` | A fastener from `install()`. |
| `rite` | The rite in which the screw and the washer go on. |
| `explode` | The explode distance of the screw. The washer moves 0.6 × this distance. |
| `end_rite` | The rite in which the nut or the insert goes on. The default is `rite`. |
| `end_explode` | The explode distance of the nut or the insert. The default is `explode`. |

In the exploded view, the screw and the washer move out of the face. A front insert moves out of the face. A nut and a back insert move out of the opposite face.

## Rubric kinds

The rubric can also give these shapes to a reagent that you add with `r.reagent()`:

![The fastener kinds of the rubric.](assets/figures/fastener-kinds.png)

*The fastener kinds of the rubric.*

```toml
[reagents."M3x12 button head screw, Torx"]
kind = "machine_screw"
size = "M3"
length = 12
head = "button"
bit = "torx"
```

The [rubric reference](rubric.md#reagent-kinds) lists each kind with its keys.

## Change the dimensions

Each size is a `Size` record in `METRIC.sizes` or `IMPERIAL.sizes`, with all its dimensions in mm. The module constants give the clearances of the cut:

| Constant | Default | Meaning |
| --- | --- | --- |
| `HEAD_GAP` | `0.6` | Added to the diameter of a head or a washer seat. |
| `NUT_GAP` | `0.2` | Added to each side of a nut pocket. |
| `TIP_GAP` | `1.0` | The hole continues this far past the tip. |
| `AIR` | `1.0` | A cut continues this far out of the face. |

The insert dimensions are typical values. Compare them with the datasheet of your insert.
