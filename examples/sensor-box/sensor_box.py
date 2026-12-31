from badcad import cube, cylinder, union

from partgrimoire import Callout, Dimension, Figure, Ritual, Wire

LENGTH, WIDTH, HEIGHT, WALL = 70, 50, 22, 2.4
LID = 3
POSTS = [(-24, 0), (24, 0)]                                 # the screws of the board
CORNERS = [(x, y) for x in (-30, 30) for y in (-20, 20)]    # the screws of the lid
BOARD_Z = WALL + 4
BOARD_T = 1.6
WIRES = [Wire("VCC", 1, "3.3 V", "red", "#cf2a27"), Wire("SDA", 3, "GPIO 2", "blue", "#2749b0"),
         Wire("SCL", 5, "GPIO 3", "yellow", "#efc51c"), Wire("GND", 6, "Ground", "black", "#26282c")]


def pin(n):
    """The point of the end of pin n: two rows of five pins."""
    column, row = divmod(n - 1, 2)
    return 2.54 * (column - 2), 14 - 2.54 * row, BOARD_Z + BOARD_T + 8.5


def base():
    body = cube(LENGTH, WIDTH, HEIGHT, center=True).move(z=HEIGHT / 2)
    body -= cube(LENGTH - 2 * WALL, WIDTH - 2 * WALL, HEIGHT, center=True).move(z=HEIGHT / 2 + WALL)
    for x, y in CORNERS:
        body += cube(8, 8, HEIGHT, center=True).move(x, y, HEIGHT / 2)
        body -= cylinder(h=12, d=2.6).move(x, y, HEIGHT - 11)
    for x, y in POSTS:
        body += cylinder(h=BOARD_Z, d=6).move(x, y, 0)
        body -= cylinder(h=BOARD_Z, d=1.6).move(x, y, 1)
    return body - cube(10, 6, 7, center=True).move(LENGTH / 2, 0, BOARD_Z + 5)


def lid():
    plate = cube(LENGTH, WIDTH, LID, center=True).move(z=HEIGHT + LID / 2)
    for x, y in CORNERS:
        plate -= cylinder(h=LID + 2, d=3.4).move(x, y, HEIGHT - 1)
    for k in range(-3, 4):
        plate -= cube(3, 20, LID + 2, center=True).move(6 * k, 0, HEIGHT + LID / 2)
    return plate


def board():
    plate = cube(54, 34, BOARD_T, center=True).move(z=BOARD_T / 2)
    for x, y in POSTS:
        plate -= cylinder(h=4, d=2.2).move(x, y, -1)
    return plate + cube(9, 9, 3, center=True).move(0, -5, BOARD_T + 1.5)


def header():
    x, y, z = pin(1)
    body = cube(12.7, 5.08, 2.5, center=True).move(0, y - 1.27, BOARD_T + 1.25)
    return body + union(*[cube(0.64, 0.64, 8.5, center=True).move(px, py, BOARD_T + 4.25)
                          for px, py, _ in map(pin, range(1, 11))])


def talismans():
    return {"base": base(), "lid": lid()}


def ritual(talismans):
    r = Ritual()
    r.rite("board")
    r.rite("wires")
    r.rite("lid")
    r.talisman("base", talismans["base"])
    r.reagent("Sensor board", at=(0, 0, BOARD_Z), solid=board(), tincture="#28703f", rite="board")
    r.reagent("header", at=(0, 0, BOARD_Z), solid=header(), tincture="#3a3d42", rite="board", phantom=True, line=False)
    for x, y in POSTS:
        r.reagent("M2x6 screw", at=(x, y, BOARD_Z + BOARD_T), rite="board", explode=1.7)
    r.wiring("wires", WIRES, {n: pin(n) for n in range(1, 11)}, show=["Sensor board", "header"],
             marks=[Callout((0, -5, BOARD_Z + BOARD_T + 3), "Sensor", (1.04, 0.62))])
    r.talisman("lid", talismans["lid"], rite="lid", explode=0.8)
    for x, y in CORNERS:
        r.reagent("M3x10 screw", at=(x, y, HEIGHT + LID), rite="lid", explode=1.5)
    return r


def figures(talismans):
    x, y, top = LENGTH / 2, WIDTH / 2, HEIGHT + LID
    box = [("base", talismans["base"], "#59636f"), ("lid", talismans["lid"], "#c77f2a")]
    return {"box": Figure(box, camera=(-35, 30), size=1200, text_size=44, marks=[
        Dimension((-x, -y, 0), (x, -y, 0), f"{LENGTH} mm", (0, 0.09)),
        Dimension((-x, y, 0), (-x, y, top), f"{top} mm", (-0.07, 0)),
        Callout((0, 0, top), "Keep these openings free", (0.45, -0.06))])}
