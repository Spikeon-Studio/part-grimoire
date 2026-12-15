"""The Multiboard (MultiBuild) remix interfaces.

Multiboard is a modular wall system on a 25 mm grid. Its remix files are STEP files of the connections: a positive
to add to a part and a negative to cut from a part. MultiBuild lists them at https://multibuild.io/parts/remixing-files.

part-grimoire does not include the files. Their license does not let anyone share the original files. Download each
package that you use from Thangs, and put its STEP files in <remix library>/multiboard/. See docs/interfaces.md.

These interfaces are in part-grimoire:

- `multiboard.lite_rail`: the rail that slides down onto Lite Fix-Points (Lite Multipoints) on a tile. The negative is
  a channel with a closed top. Cut it into the back of a part. The file has 10 slots; `slots` trims it. The
  positive has two slots.
- `multiboard.rail`: the regular rail. The positive is a rail with two slots; the negative is the rail slot.
"""
from .interfaces import Interface, Remix

PITCH = 25.0        # mm: one Multiboard unit
RAILS = 'https://thangs.com/designer/MultiBuild/3d-model/Rails%20-%20STEP%20Remixing%20Files-1145206'
PACKAGE = 'Rails - STEP Remixing Files'
LICENSE = 'MultiBuild licence: personal use; do not share the original files'

INTERFACES = (
    Interface(
        name='multiboard.lite_rail', folder='multiboard', title='Multiboard Lite Rail',
        positive='Lite Rail - Positive.step',
        negative=Remix('Lite Rail - Negative.step', slots=10, grow='trim'),
        pitch=PITCH, slots=2, source=RAILS, package=PACKAGE, license=LICENSE,
    ),
    Interface(
        name='multiboard.rail', folder='multiboard', title='Multiboard Rail',
        positive='Rail - Positive.step', negative='Rail Slot - Negative.step',
        pitch=PITCH, slots=2, source=RAILS, package=PACKAGE, license=LICENSE,
    ),
)
