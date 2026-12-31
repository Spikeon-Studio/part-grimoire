"""The names of the files and folders in a page.

The reader of a page sees these names, so they use plain words, not the words of the grimoire theme."""
PARTS = 'parts'                          # the STL and STEP file of each printed part
OUTLINES = 'outlines'                    # the DXF outline of each printed part
ASSEMBLY = 'assembly'                    # the assembled part as STL, 3MF, and STEP
IMAGES = 'images'
THUMBNAIL = f'{IMAGES}/thumbnail.png'    # the thumbnail of the assembled part
PART_IMAGES = f'{IMAGES}/parts'          # the picture of each printed part
STEP_IMAGES = f'{IMAGES}/steps'          # the exploded view of each assembly step
EXPLODED = f'{IMAGES}/exploded.png'      # the exploded view of all the steps
NUMBERED = f'{IMAGES}/exploded-numbered.png'     # the same view, with a number at each part
WIRING_IMAGES = f'{IMAGES}/wiring'       # the pins and the wires of an assembly step
FIGURES = f'{IMAGES}/figures'            # the figures of the incantation, for the guide
PAUSE_IMAGES = f'{IMAGES}/pauses'        # the picture of each pause of the print
PRINT = 'print'                          # the slicer project and the sliced plate
GUIDE = 'guide'                          # the assembly guide
GUIDE_PDF = f'{GUIDE}/assembly-guide.pdf'
GUIDE_HTML = f'{GUIDE}/assembly-guide.html'      # the same guide for a browser, in one file
BOM_CSV, BOM_JSON, BOM_MD = 'bom.csv', 'bom.json', 'bom.md'
RECORD = 'build.json'                    # the build record
ZIP = '.zip'                             # the suffix of the zip file of a page
