from badcad import cube, cylinder

WALL = 2.4
BASE_H = 6.0


def channel(d, length):
    return cylinder(h=length, d=d + 0.4).rotate(x=90).move(y=length / 2)


def rounded_block(x, y, z, r=3.0):
    core = cube(x - 2 * r, y, z, center=True) + cube(x, y - 2 * r, z, center=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            core += cylinder(h=z, r=r, center=True).move(sx * (x / 2 - r), sy * (y / 2 - r))
    return core
