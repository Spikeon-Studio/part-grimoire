"""Two sub-assemblies with cables: the options of the pictures, the wires, and the plates that the other chapters do not use."""
from badcad import cube, cylinder

from partgrimoire import Callout, Dimension, Figure, Ritual, Wire

PINS = {"GND": (-12.0, 6.0, 7.0), "3V3": (-6.0, 6.0, 7.0), "A": (0.0, 6.0, 7.0), "B": (6.0, 6.0, 7.0)}


def turn(solid):
    """Turn the cover on its back, and put it at the side of the tray."""
    return solid.rotate(y=180).move(80, 0, 12)


def talismans():
    tray = cube(60, 40, 10, center=True).move(z=5) - cube(54, 34, 10, center=True).move(z=7) + cube(20, 10, 4).move(30, -20, 0)
    cover = cube(60, 40, 3, center=True).move(z=11.5) - cylinder(h=5, d=20).move(z=9)
    knob = cylinder(h=8, d=10)
    return {"tray": tray, "cover": cover, "knob left": knob.move(-20, -10, 13), "knob right": knob.move(20, -10, 13)}


def ritual(talismans):
    r = Ritual()
    r.rite("board", shows=[])
    r.rite("board-wires", camera=(0, 80))
    r.rite("glass", shows=[], direction=(0, 0, 1))
    r.rite("close", carries={"start": (0, 0, -6), "glass": turn, "board": (0, 0, -6)}, shows=["board", "glass"])
    r.rite("knobs")
    r.rite("hang", free=True)
    r.talisman("tray", talismans["tray"], absent=["glass"])
    r.reagent("board", at=(0, 0, 4), solid=cube(40, 20, 2, center=True).move(z=1), tincture="#28703f", rite="board", place=(0, 0, 14))
    r.reagent("chip", at=(4, -3, 6), solid=cube(6, 6, 2, center=True).move(z=1), tincture="#222222", rite="board", phantom=True, line=False,
              place=(0, 0, 14))
    r.reagent("cable", at=(-6, 6, 7), solid=cylinder(h=14, d=2), tincture="#cf2a27", rite="board-wires", absent=["close", "knobs"],
              explode=0.5, place=False)
    r.reagent("bent cable", at=(-6, 6, 7), solid=cube(12, 2, 2).move(-1, -1, 0), tincture="#cf2a27", rite="close", phantom=True, line="rites")
    r.talisman("cover", talismans["cover"], rite="glass", absent=["board"], place=(0, 0, 30))
    r.reagent("glass", at=(0, 0, 10), axis=(0, 0, -1), solid=cylinder(h=1, d=24), tincture="#9fc5e8", rite="glass", direction=(0, 0, 1),
              place=((0, 0, 30), (0, 0, -8)))
    r.talisman("knob left", talismans["knob left"], rite="knobs", explode=0.6)
    r.talisman("knob right", talismans["knob right"], rite="knobs", explode=0.9, place=(10, 0, 40))
    r.reagent("clip", at=(25, 15, 13), solid=cube(6, 6, 2, center=True).move(z=1), tincture="#7048e8", rite="knobs", line="rites")
    r.reagent("M3x8 screw", at=(-25, 15, 13), rite="knobs", place=((0, 0, 30), (0, 0, 12)))
    r.wiring("board-wires", [Wire("Ground", "GND", "0 V", "black", "#26282c"), Wire("Power", "3V3", "3.3 V", "light red", "#e06666", "PWR"),
                             Wire("Data", "B")], PINS, camera=(0, 90),
             marks=[Callout((4, -3, 8), "The chip\nis here", (-0.05, 0.6), "end"), Callout((0, 0, 6), "Board", (1.02, 0.3))])
    return r


def figures(talismans):
    front = cube(200, 200, 200, center=True).move(y=100)
    cut = [(name, talismans[name] & front, color) for name, color in (("tray", "#59636f"), ("cover", "#c77f2a"))]
    return {
        "cut": Figure(cut, camera=(0, 0), size=700, zoom=1.1, center=(5, 0, 6), margin=0.1, text_size=20, caption="A cut & its parts", marks=[
            Dimension((-30, 0, 0), (30, 0, 0), "60 mm", (0, 0.12)), Callout((0, 0, 3), "Room for\nthe board", (0.2, 0.05), "end")]),
        "front": Figure([(n, s, "#3d7ab8") for n, s in talismans.items()], size=600),
        "not in the guide": Figure([]),
    }
