import argparse
import importlib
import shutil
import sys
from pathlib import Path

from . import __version__

RUBRIC = '''[chapter]
name = "{name}"
title = "{title}"
version = "1.0"
description = "Describe the part here."
incantation = "{name}.py"

[tinctures]
default = "#8f9296"
cap = "#3d7ab8"

[reagents."M3x10 screw"]
kind = "screw"
d = 3
length = 10
price = 6.99
pack = 100

[rites.screws]
title = "Attach the cap"
text = "Put the cap on the base. Install the four screws."

[manifestation]
printer = "Bambu Lab P1S 0.4 nozzle"
process = "0.20mm Standard @BBL X1C"
filament = "Bambu PLA Basic @BBL X1C"
'''

INCANTATION = '''from badcad import cube, cylinder, square

from partgrimoire import Ritual

HOLES = [(x, y) for x in (-15, 15) for y in (-15, 15)]


def rounded(x, y, h, r):
    return square(x - 2 * r, y - 2 * r, center=True).offset(r, join_type="round").extrude(h)


def block():
    body = rounded(40, 40, 15, 4)
    return body.fillet(1.5, body.edges(kind="convex"))


def base():
    body = block() & cube(50, 50, 12, center=True).move(z=6)
    body -= rounded(22, 22, 10, 3).move(z=3)
    for x, y in HOLES:
        body -= cylinder(h=12, d=2.6).move(x, y, 2)
    return body


def cap():
    plate = block() & cube(50, 50, 3, center=True).move(z=13.5)
    for x, y in HOLES:
        plate -= cylinder(h=4, d=3.4).move(x, y, 11.5)
    return plate


def talismans():
    return {"base": base(), "cap": cap()}


def ritual(talismans):
    r = Ritual()
    r.rite("screws", camera=(-40, 35))
    r.talisman("base", talismans["base"])
    r.talisman("cap", talismans["cap"], rite="screws", explode=1.4)
    for x, y in HOLES:
        r.reagent("M3x10 screw", at=(x, y, 15), axis=(0, 0, 1), rite="screws", explode=2.4)
    return r
'''


def build_parser():
    parser = argparse.ArgumentParser(
        prog='part-grimoire',
        description='Cast a chapter (a rubric and an incantation) into a page of STL, STEP, illuminations, '
                    'reagents, and documentation.')
    parser.add_argument('--version', action='version', version=f'part-grimoire {__version__}')
    sub = parser.add_subparsers(dest='command', required=True)

    c = sub.add_parser('cast', help='cast the spell: make all the files of each aspect of a chapter')
    c.add_argument('chapter', nargs='?', default='.', help='the chapter folder, or its rubric.toml / rubric.json')
    c.add_argument('-o', '--out', help='the folder for the pages (default: <chapter>/pages)')
    c.add_argument('-f', '--force', action='store_true', help='cast again, also if the seal did not change')
    c.add_argument('--aspect', action='append', default=[], metavar='AXIS=VALUE', help='cast only these aspects')
    c.add_argument('--renderer', choices=('auto', 'gl', 'soft'),
                   help='gl: headless OpenGL; soft: CPU only (slow); auto: gl, else soft (default: [scrying] renderer)')
    c.add_argument('--auto', choices=('off', 'fit', 'jev'),
                   help='the camera search for views with no stored camera (default: [scrying] auto)')
    c.add_argument('--allow-mesh', action='store_true', help='skip STEP for solids that are not exact, with a warning')
    c.add_argument('--no-manifest', action='store_true', help='do not call the familiar (no Bambu Studio files)')

    d = sub.add_parser('divine', help='find the cameras of the views and store them in visions.toml')
    d.add_argument('chapter', nargs='?', default='.')
    d.add_argument('--jev', action='store_true', help='let Jev find from the best fit cameras')
    d.add_argument('--all', action='store_true', help='also find the views that have a stored camera')
    d.add_argument('--aspect', action='append', default=[], metavar='AXIS=VALUE',
                   help='the aspect to look at (default: the first aspect)')
    d.add_argument('--renderer', choices=('auto', 'gl', 'soft'))

    s = sub.add_parser('scry', help='read the chapter and show the talismans, rites, and reagent cost, with no files')
    s.add_argument('chapter', nargs='?', default='.')

    i = sub.add_parser('inscribe', help='inscribe a new chapter with an example part')
    i.add_argument('folder')
    i.add_argument('--name', help='the part name (default: the folder name)')

    sub.add_parser('augur', help='read the signs: check that the computer has all the dependencies')

    lo = sub.add_parser('lore', help='list the Bambu Studio profiles that the familiar knows')
    lo.add_argument('kind', choices=('machine', 'process', 'filament'))
    lo.add_argument('--printer', help='show only the profiles that fit this printer')

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return {'cast': cmd_cast, 'divine': cmd_divine, 'scry': cmd_scry, 'inscribe': cmd_inscribe, 'augur': cmd_augur,
                'lore': cmd_lore}[args.command](args) or 0
    except Exception as e:  # noqa: BLE001 - the CLI shows one line, not a traceback, for a known failure
        from .cast import CastError
        from .familiar import FamiliarError
        from .hardware import ReagentError
        from .ritual import RitualError
        from .rubric import RubricError
        if isinstance(e, (CastError, FamiliarError, ReagentError, RitualError, RubricError)):
            print(f'\nERROR: {e}', file=sys.stderr)
            sys.exit(1)
        raise


def _aspects(items):
    aspect = {}
    for item in items:
        if '=' not in item:
            raise SystemExit(f'--aspect {item!r}: use AXIS=VALUE')
        axis, value = item.split('=', 1)
        aspect[axis] = value
    return aspect


def cmd_cast(args):
    from .cast import cast, spell_path
    for dest in cast(args.chapter, args.out, args.force, args.renderer, args.allow_mesh, _aspects(args.aspect),
                     manifest=not args.no_manifest, auto=args.auto):
        spell = spell_path(dest)
        print(f'page: {dest}' + (f'\nspell: {spell}' if spell.exists() else ''))


def cmd_divine(args):
    from .cast import divine
    divine(args.chapter, args.jev, args.all, _aspects(args.aspect), args.renderer)


def cmd_scry(args):
    from . import reagents
    from . import rubric as rubric_mod
    from .cast import make_ritual, make_talismans, read_incantation
    rubric = rubric_mod.load(args.chapter)
    mod = read_incantation(rubric)
    print(f'{rubric.title} v{rubric.version} ({rubric.engine} engine), incantation {rubric.incantation.name}')
    problems = 0
    for aspect in rubric.each_aspect():
        talismans = make_talismans(mod, rubric, aspect)
        ritual = make_ritual(mod, rubric, talismans, aspect)
        needed = reagents.gather(ritual, rubric)
        print(f'\naspect {rubric.aspect_tag(aspect) or "(default)"}')
        for name, solid in talismans.items():
            print(f'  talisman {name}: {"exact" if solid.is_exact() else "mesh"}, {solid.volume() / 1000:.1f} cm³')
        for rite in ritual.rites:
            count = sum(1 for i in ritual.items if i.rite == rite.key)
            print(f'  rite {rite.key}: {count} items')
        print(f'  reagent cost ${needed.total:.2f}')
        if needed.unpriced:
            problems += 1
            print(f'  no price in [reagents]: {", ".join(needed.unpriced)}')
    return 1 if problems else 0


def cmd_inscribe(args):
    folder = Path(args.folder)
    name = args.name or folder.resolve().name
    if folder.exists() and any(folder.iterdir()):
        raise SystemExit(f'{folder} is not empty')
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'rubric.toml').write_text(RUBRIC.format(name=name, title=name.replace('-', ' ').title()))
    (folder / f'{name}.py').write_text(INCANTATION)
    print(f'inscribed {folder}/rubric.toml and {folder}/{name}.py\nnext: part-grimoire cast {folder}')


def cmd_augur(args):
    failed = 0

    def row(ok, what, detail='', required=True):
        nonlocal failed
        if not ok and required:
            failed += 1
        mark = 'ok  ' if ok else ('FAIL' if required else 'warn')
        print(f'  [{mark}] {what}{": " + detail if detail else ""}')

    print('part-grimoire', __version__)
    row(sys.version_info >= (3, 11), 'Python 3.11 or later', sys.version.split()[0])
    for module, what, required in (('badcad', 'badcad (CSG)', True), ('manifold3d', 'manifold3d (meshes)', True),
                                   ('OCP', 'OCP (exact solids, STEP)', True), ('scipy', 'scipy (meshes of exact solids)', True),
                                   ('numpy', 'numpy', True), ('cairo', 'pycairo (text() in incantations)', False),
                                   ('PIL', 'Pillow (illuminations)', True), ('ezdxf', 'ezdxf (glyphs)', True), ('moderngl', 'moderngl (fast scrying)', False)):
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

    from . import familiar
    backend = familiar.settings().get('backend') or familiar.detect()
    row(backend != 'none', 'the familiar (Bambu Studio)', backend if backend != 'none' else 'not found: run ./install.sh')
    if backend == 'flatpak':
        row(bool(shutil.which('xvfb-run')), 'xvfb-run (headless Bambu Studio)', '' if shutil.which('xvfb-run') else
            'install the xvfb package')
    if backend != 'none':
        try:
            presets = familiar.Familiar(backend).profiles()
            row(True, 'the lore of the familiar (Bambu Studio profiles)', f'{len(presets.names("machine"))} printers')
        except familiar.FamiliarError as e:
            row(False, 'the lore of the familiar (Bambu Studio profiles)', str(e))
    print('the signs are good: all required dependencies are installed' if not failed
          else f'{failed} required dependencies are missing')
    return 1 if failed else 0


def cmd_lore(args):
    from . import familiar
    presets = familiar.Familiar().profiles()
    for name in presets.names(args.kind):
        if args.printer is None or args.kind == 'machine' or presets.compatible(args.kind, name, args.printer):
            print(name)
