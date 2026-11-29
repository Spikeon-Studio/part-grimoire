from pathlib import Path

import ezdxf
from ezdxf import units

BED_LIFT = 0.05
LAYERS = {'SHADOW': 7, 'BED': 1}


def loops(shape):
    return [[(float(x), float(y)) for x, y in loop] for loop in shape.to_polygons() if len(loop) >= 3]


def draw(solid, path, bed_lift=BED_LIFT):
    doc = ezdxf.new('R2010', setup=False)
    doc.units = units.MM
    for name, color in LAYERS.items():
        doc.layers.add(name, color=color)
    msp = doc.modelspace()
    z0 = solid.bounding_box()[2]
    counts = {}
    for layer, shape in (('SHADOW', solid.project()), ('BED', solid.slice(z0 + bed_lift))):
        found = loops(shape)
        for loop in found:
            msp.add_lwpolyline(loop, close=True, dxfattribs={'layer': layer})
        counts[layer] = len(found)
    doc.saveas(str(path))
    return Path(path), counts
