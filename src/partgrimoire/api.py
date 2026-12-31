"""The functions that the CLI and the MCP server share. Each function returns data and prints nothing."""
import importlib
import shutil
import sys
from pathlib import Path

from . import __version__


class InscribeError(ValueError):
    """The folder for a new chapter is not empty."""


RUBRIC = '''[chapter]
name = "{name}"
title = "{title}"
version = "1.0"
description = "Describe the part here."
incantation = "{name}.py"

[tinctures]
default = "#8f9296"
cap = "#3d7ab8"

[reagents."M3x10 socket head screw"]
price = 6.99
pack = 100

[reagents."M3 heat-set insert"]
price = 9.99
pack = 100

[rites.inserts]
title = "Press in the inserts"
text = "Use a soldering iron to press the four heat-set inserts into the base."

[rites.screws]
title = "Attach the cap"
text = "Put the cap on the base. Install the four screws."

[manifestation]
printer = "Bambu Lab P1S 0.4 nozzle"
process = "0.20mm Standard @BBL X1C"
filament = "Bambu PLA Basic @BBL X1C"
'''

INCANTATION = '''from badcad import cube, square

from partgrimoire import Ritual
from partgrimoire.fasteners import HeatSetInsert, install

# Four M3x10 screws go down through the 3 mm cap into heat-set inserts in the base.
SCREWS = [install(3, at=(x, y, 15), direction=(0, 0, -1), length=10, end=HeatSetInsert(grip=3))
          for x in (-15, 15) for y in (-15, 15)]


def rounded(x, y, h, r):
    return square(x - 2 * r, y - 2 * r, center=True).offset(r, join_type="round").extrude(h)


def block():
    body = rounded(40, 40, 15, 4)
    return body.fillet(1.5, body.edges(kind="convex"))


def base():
    body = block() & cube(50, 50, 12, center=True).move(z=6)
    body -= rounded(22, 22, 10, 3).move(z=3)
    for screw in SCREWS:
        body -= screw.cut()
    return body


def cap():
    plate = block() & cube(50, 50, 3, center=True).move(z=13.5)
    for screw in SCREWS:
        plate -= screw.cut()
    return plate


def talismans():
    return {"base": base(), "cap": cap()}


def ritual(talismans):
    r = Ritual()
    r.rite("inserts", camera=(-40, 35))
    r.rite("screws", camera=(-40, 35))
    r.talisman("base", talismans["base"])
    r.talisman("cap", talismans["cap"], rite="screws", explode=1.4)
    for screw in SCREWS:
        r.fastener(screw, rite="screws", explode=2.4, end_rite="inserts", end_explode=1.0)
    return r
'''


def inscribe(folder, name=None):
    """Write a new chapter with the example part. Return the paths of the rubric and the incantation."""
    folder = Path(folder)
    name = name or folder.resolve().name
    if folder.exists() and any(folder.iterdir()):
        raise InscribeError(f'{folder} is not empty')
    folder.mkdir(parents=True, exist_ok=True)
    rubric = folder / 'rubric.toml'
    incantation = folder / f'{name}.py'
    rubric.write_text(RUBRIC.format(name=name, title=name.replace('-', ' ').title()))
    incantation.write_text(INCANTATION)
    return rubric, incantation


def scry(path):
    """Read a chapter with no files: the talismans, the rites, and the reagent cost of each aspect."""
    from . import reagents
    from . import rubric as rubric_mod
    from .cast import make_ritual, make_talismans, read_incantation
    rubric = rubric_mod.load(path)
    mod = read_incantation(rubric)
    aspects = []
    for aspect in rubric.each_aspect():
        talismans = make_talismans(mod, rubric, aspect)
        ritual = make_ritual(mod, rubric, talismans, aspect)
        needed = reagents.gather(ritual, rubric)
        aspects.append({
            'aspect': dict(aspect),
            'tag': rubric.aspect_tag(aspect),
            'talismans': [{'name': name, 'exact': solid.is_exact(), 'volume_cm3': round(solid.volume() / 1000, 2)}
                          for name, solid in talismans.items()],
            'rites': [{'key': rite.key, 'items': sum(1 for i in ritual.items if i.rite == rite.key)}
                      for rite in ritual.rites],
            'reagent_cost': round(needed.total, 2),
            'unpriced': list(needed.unpriced),
        })
    return {'title': rubric.title, 'version': rubric.version, 'engine': rubric.engine,
            'incantation': rubric.incantation.name, 'aspects': aspects}


MODULES = (('badcad', 'badcad (CSG)', True), ('manifold3d', 'manifold3d (meshes)', True),
           ('OCP', 'OCP (exact solids, STEP)', True), ('scipy', 'scipy (meshes of exact solids)', True),
           ('numpy', 'numpy', True), ('cairo', 'pycairo (text() in incantations)', False),
           ('PIL', 'Pillow (illuminations)', True), ('ezdxf', 'ezdxf (glyphs)', True),
           ('moderngl', 'moderngl (fast scrying)', False))


def augur():
    """Check the dependencies. Return the version, one row for each check, and the number of failed checks."""
    rows = []

    def row(ok, what, detail='', required=True):
        rows.append({'ok': bool(ok), 'what': what, 'detail': detail, 'required': required})

    row(sys.version_info >= (3, 11), 'Python 3.11 or later', sys.version.split()[0])
    for module, what, required in MODULES:
        try:
            importlib.import_module(module)
            row(True, what)
        except Exception as e:  # noqa: BLE001 - any import failure is a missing dependency
            row(False, what, str(e).splitlines()[0], required)
    try:
        import moderngl
        ctx = moderngl.create_standalone_context(backend='egl')
        row(True, 'headless OpenGL (EGL)', ctx.info['GL_RENDERER'])
        ctx.release()
    except Exception as e:  # noqa: BLE001
        row(False, 'headless OpenGL (EGL)', f'{str(e).splitlines()[0]} — scrying uses the slow CPU renderer', False)

    from .guide import find_browser
    browser = find_browser()
    row(browser is not None, 'a browser (the PDF file of the guide)', browser if browser else
        'not found: install Chrome or Chromium, or set PART_GRIMOIRE_BROWSER', False)

    glass = glass_path()
    row(glass is not None, 'the scrying glass (part-grimoire gaze)', str(glass) if glass else
        'not built: run ./install.sh, or cargo install --path glass --root ~/.local', False)

    from . import familiar
    xvfb = False
    for key, s in familiar.SLICERS.items():
        required = key == familiar.DEFAULT
        backend = familiar.settings(key).get('backend') or familiar.detect(key)
        hint = familiar.install_hint(s)
        hint = hint[0].lower() + hint[1:] if required else f'optional: {hint[0].lower() + hint[1:]}'
        row(backend != 'none', f'the familiar {key} ({s.label})', backend if backend != 'none' else
            f'not found: {hint}', required)
        if backend in ('flatpak', 'native') and not xvfb and sys.platform.startswith('linux'):
            xvfb = True
            row(bool(shutil.which('xvfb-run')), 'xvfb-run (a headless slicer)', '' if shutil.which('xvfb-run') else
                'install the xvfb package')
        if backend != 'none':
            try:
                presets = familiar.Familiar(backend, slicer=key).profiles()
                row(True, f'the lore of the familiar {key} ({s.label} profiles)',
                    f'{len(presets.names("machine"))} printers', required)
            except familiar.FamiliarError as e:
                row(False, f'the lore of the familiar {key} ({s.label} profiles)', str(e), required)
    failed = sum(1 for r in rows if not r['ok'] and r['required'])
    return {'version': __version__, 'rows': rows, 'failed': failed}


def lore(kind, printer=None, slicer=None):
    """List the slicer profiles of one kind that the familiar knows. `slicer` is `bambu` (default) or `anycubic`."""
    from . import familiar
    presets = familiar.Familiar(slicer=slicer).profiles()
    return [name for name in presets.names(kind)
            if printer is None or kind == 'machine' or presets.compatible(kind, name, printer)]

GLASS = 'scrying-glass'


def glass_path():
    """The scrying-glass program: $PART_GRIMOIRE_GLASS, then the PATH, then the build in this checkout."""
    import os
    if os.environ.get('PART_GRIMOIRE_GLASS'):
        return Path(os.environ['PART_GRIMOIRE_GLASS']).expanduser()
    found = shutil.which(GLASS)
    if found:
        return Path(found)
    root = Path(__file__).resolve().parents[2] / 'glass' / 'target'
    for build in ('release', 'debug'):
        if (root / build / GLASS).is_file():
            return root / build / GLASS
    return None
