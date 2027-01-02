from badcad import conic, cylinder


def talismans():
    return {'ring': conic(h=4, d1=20, d2=30, fn=48) - cylinder(h=10, d=10, fn=48).move(z=-1)}
