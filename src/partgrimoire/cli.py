import argparse
import sys

from . import __version__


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
    c.add_argument('--no-manifest', action='store_true', help='do not call the familiar (no print files)')

    d = sub.add_parser('divine', help='find the cameras of the views and store them in visions.toml')
    d.add_argument('chapter', nargs='?', default='.')
    d.add_argument('--jev', action='store_true', help='let Jev find from the best fit cameras')
    d.add_argument('--all', action='store_true', help='also find the views that have a stored camera')
    d.add_argument('--aspect', action='append', default=[], metavar='AXIS=VALUE',
                   help='the aspect to look at (default: the first aspect)')
    d.add_argument('--renderer', choices=('auto', 'gl', 'soft'))

    g = sub.add_parser('gaze', help='open the scrying glass: a window to find the camera of each view by hand')
    g.add_argument('chapter', nargs='?', default='.')
    g.add_argument('--aspect', action='append', default=[], metavar='AXIS=VALUE',
                   help='the aspect to look at (default: the first aspect)')
    g.add_argument('--renderer', choices=('auto', 'gl', 'soft'))

    o = sub.add_parser('oracle', help='the render server of the scrying glass (the glass starts it)')
    o.add_argument('chapter', nargs='?', default='.')
    o.add_argument('--aspect', action='append', default=[], metavar='AXIS=VALUE')
    o.add_argument('--renderer', choices=('auto', 'gl', 'soft'))

    s = sub.add_parser('scry', help='read the chapter and show the talismans, rites, and reagent cost, with no files')
    s.add_argument('chapter', nargs='?', default='.')

    i = sub.add_parser('inscribe', help='inscribe a new chapter with an example part')
    i.add_argument('folder')
    i.add_argument('--name', help='the part name (default: the folder name)')

    sub.add_parser('augur', help='read the signs: check that the computer has all the dependencies')

    lo = sub.add_parser('lore', help='list the slicer profiles that the familiar knows')
    lo.add_argument('kind', choices=('machine', 'process', 'filament'))
    lo.add_argument('--printer', help='show only the profiles that fit this printer')
    lo.add_argument('--familiar', choices=('bambu', 'anycubic'), default='bambu',
                    help='the slicer: bambu (Bambu Studio) or anycubic (Anycubic Slicer Next, for Makeronline)')

    sub.add_parser('mcp', help='start the MCP server for Claude (stdio)')

    sub.add_parser('interfaces', help='list the interface plugins, and the remix files that you must download')

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return {'cast': cmd_cast, 'divine': cmd_divine, 'gaze': cmd_gaze, 'oracle': cmd_oracle,
                'scry': cmd_scry, 'inscribe': cmd_inscribe, 'augur': cmd_augur,
                'lore': cmd_lore, 'mcp': cmd_mcp, 'interfaces': cmd_interfaces}[args.command](args) or 0
    except Exception as e:  # noqa: BLE001 - the CLI shows one line, not a traceback, for a known failure
        from .cast import CastError
        from .beds import BedError
        from .familiar import FamiliarError
        from .figures import FigureError
        from .hardware import ReagentError
        from .interfaces import InterfaceError
        from .ritual import RitualError
        from .rubric import RubricError
        if isinstance(e, (BedError, CastError, FamiliarError, FigureError, InterfaceError, ReagentError, RitualError,
                          RubricError)):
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



def cmd_gaze(args):
    import os

    from pathlib import Path

    from .api import GLASS, glass_path
    glass = glass_path()
    if glass is None or not glass.is_file():
        raise SystemExit(f'{GLASS} is not installed. Run ./install.sh, or build it with:\n'
                         f'  cargo install --path glass --root ~/.local')
    argv = [str(glass), str(Path(args.chapter).resolve())]
    for item in args.aspect:
        argv += ['--aspect', item]
    if args.renderer:
        argv += ['--renderer', args.renderer]
    os.environ['PART_GRIMOIRE_PYTHON'] = sys.executable
    os.execv(argv[0], argv)


def cmd_oracle(args):
    from .oracle import serve
    return serve(args.chapter, _aspects(args.aspect), args.renderer)


def cmd_scry(args):
    from .api import scry
    seen = scry(args.chapter)
    print(f'{seen["title"]} v{seen["version"]} ({seen["engine"]} engine), incantation {seen["incantation"]}')
    problems = 0
    for aspect in seen['aspects']:
        print(f'\naspect {aspect["tag"] or "(default)"}')
        for t in aspect['talismans']:
            print(f'  talisman {t["name"]}: {"exact" if t["exact"] else "mesh"}, {t["volume_cm3"]:.1f} cm³')
        for rite in aspect['rites']:
            print(f'  rite {rite["key"]}: {rite["items"]} items')
        print(f'  reagent cost ${aspect["reagent_cost"]:.2f}')
        if aspect['unpriced']:
            problems += 1
            print(f'  no price in [reagents]: {", ".join(aspect["unpriced"])}')
    return 1 if problems else 0


def cmd_inscribe(args):
    from .api import InscribeError, inscribe
    try:
        rubric, incantation = inscribe(args.folder, args.name)
    except InscribeError as e:
        raise SystemExit(str(e)) from None
    print(f'inscribed {rubric} and {incantation}\nnext: part-grimoire cast {args.folder}')


def cmd_augur(args):
    from .api import augur
    signs = augur()
    print('part-grimoire', signs['version'])
    for row in signs['rows']:
        mark = 'ok  ' if row['ok'] else ('FAIL' if row['required'] else 'warn')
        print(f'  [{mark}] {row["what"]}{": " + row["detail"] if row["detail"] else ""}')
    print('the signs are good: all required dependencies are installed' if not signs['failed']
          else f'{signs["failed"]} required dependencies are missing')
    return 1 if signs['failed'] else 0


def cmd_lore(args):
    from .api import lore
    for name in lore(args.kind, args.printer, args.familiar):
        print(name)


def cmd_interfaces(args):
    from .interfaces import all_interfaces, library
    print(f'remix library: {library()}')
    missing = 0
    for i in all_interfaces():
        gone = i.missing()
        missing += bool(gone)
        print(f'  [{"ok  " if not gone else "MISS"}] {i.name}{": " + i.title if i.title else ""}')
        for path in gone:
            print(f'         missing: {path}')
        if gone and i.source:
            print(f'         download "{i.package}" from {i.source}' if i.package else f'         download from {i.source}')
    if missing:
        print(f'{missing} interfaces need files. Download only the files of the interfaces that you use.')
    return 0


def cmd_mcp(args):
    try:
        from .mcp import serve
    except ImportError as e:
        raise SystemExit(f'the MCP server needs the mcp extra: pip install "part-grimoire[mcp]" ({e})') from None
    serve()
