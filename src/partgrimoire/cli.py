import argparse
import importlib
import shutil
import sys
from pathlib import Path

from . import __version__

SCAFFOLD_TOML = '''[part]
name = "{name}"
title = "{title}"
version = "1.0"
description = "Describe the part here."
source = "{name}.py"

[colors]
default = "#8f9296"
cap = "#3d7ab8"

[hardware."M3x10 screw"]
kind = "screw"
d = 3
length = 10

[bom."M3x10 screw"]
price = 6.99
pack = 100

[steps.screws]
title = "Attach the cap"
text = "Put the cap on the base. Install the four screws."

[print]
printer = "Bambu Lab P1S 0.4 nozzle"
process = "0.20mm Standard @BBL X1C"
filament = "Bambu PLA Basic @BBL X1C"
'''

SCAFFOLD_PY = '''from badcad import cube, cylinder

from partgrimoire import Assembly

HOLES = [(x, y) for x in (-15, 15) for y in (-15, 15)]


def base():
    body = cube(40, 40, 12, center=True).move(z=6)
    for x, y in HOLES:
        body -= cylinder(h=12, d=2.6).move(x, y, 2)
    return body


def cap():
    plate = cube(40, 40, 3, center=True).move(z=13.5)
    for x, y in HOLES:
        plate -= cylinder(h=4, d=3.4).move(x, y, 11.5)
    return plate


def pieces():
    return {"base": base(), "cap": cap()}


def assembly(pieces):
    a = Assembly()
    a.step("screws", camera=(-40, 35))
    a.piece("base", pieces["base"])
    a.piece("cap", pieces["cap"], step="screws", explode=0.6)
    for x, y in HOLES:
        a.hardware("M3x10 screw", at=(x, y, 15), axis=(0, 0, 1), step="screws", explode=1.8)
    return a
'''


def main(argv=None):
    parser = argparse.ArgumentParser(prog='part-grimoire', description='Build a printable part from a config file and '
                                     'Python sources into a folder of STL, STEP, pictures, BOM, and documentation.')
    parser.add_argument('--version', action='version', version=f'part-grimoire {__version__}')
    sub = parser.add_subparsers(dest='command', required=True)

    b = sub.add_parser('build', help='build all the files of a part')
    b.add_argument('project', nargs='?', default='.', help='the project folder or its part.toml / part.json')
    b.add_argument('-o', '--out', help='the output folder (default: <project>/build)')
    b.add_argument('-f', '--force', action='store_true', help='build again, also if the inputs did not change')
    b.add_argument('--variant', action='append', default=[], metavar='AXIS=VALUE', help='build only these variants')
    b.add_argument('--renderer', choices=('auto', 'gl', 'soft'), default='auto',
                   help='gl: headless OpenGL; soft: CPU only (slow); auto: gl, else soft')
    b.add_argument('--allow-mesh', action='store_true', help='skip STEP for solids that are not exact, with a warning')
    b.add_argument('--no-print', action='store_true', help='do not make the Bambu Studio print files')

    c = sub.add_parser('check', help='load the config and the source, and show the pieces, steps, and BOM')
    c.add_argument('project', nargs='?', default='.')

    n = sub.add_parser('new', help='make a new project folder with an example part')
    n.add_argument('folder')
    n.add_argument('--name', help='the part name (default: the folder name)')

    sub.add_parser('doctor', help='check that all the dependencies are installed')

    pr = sub.add_parser('profiles', help='list the Bambu Studio profiles')
    pr.add_argument('kind', choices=('machine', 'process', 'filament'))
    pr.add_argument('--printer', help='show only the profiles that fit this printer')

    args = parser.parse_args(argv)
    try:
        return {'build': cmd_build, 'check': cmd_check, 'new': cmd_new, 'doctor': cmd_doctor,
                'profiles': cmd_profiles}[args.command](args) or 0
    except Exception as e:  # noqa: BLE001 - the CLI shows one line, not a traceback, for a known failure
        from .assembly import AssemblyError
        from .bambu import BambuError
        from .build import BuildError
        from .config import ConfigError
        from .hardware import HardwareError
        if isinstance(e, (AssemblyError, BambuError, BuildError, ConfigError, HardwareError)):
            print(f'\nERROR: {e}', file=sys.stderr)
            sys.exit(1)
        raise


def cmd_build(args):
    from .build import build
    variant = {}
    for item in args.variant:
        if '=' not in item:
            raise SystemExit(f'--variant {item!r}: use AXIS=VALUE')
        axis, value = item.split('=', 1)
        variant[axis] = value
    for dest in build(args.project, args.out, args.force, args.renderer, args.allow_mesh, variant,
                      printing=not args.no_print):
        print(f'done: {dest}')


def cmd_check(args):
    from . import bom as bom_mod
    from . import config as cfg
    from .build import load_source, make_assembly, make_pieces
    config = cfg.load(args.project)
    mod = load_source(config)
    print(f'{config.title} v{config.version} ({config.engine} engine), source {config.source.name}')
    problems = 0
    for variant in config.variants():
        pieces = make_pieces(mod, config, variant)
        assembly = make_assembly(mod, config, pieces, variant)
        bom = bom_mod.build(assembly, config)
        print(f'\nvariant {config.variant_tag(variant) or "(default)"}')
        for name, solid in pieces.items():
            print(f'  piece {name}: {"exact" if solid.is_exact() else "mesh"}, {solid.volume() / 1000:.1f} cm³')
        for step in assembly.steps:
            count = sum(1 for i in assembly.items if i.step == step.key)
            print(f'  step {step.key}: {count} items')
        print(f'  BOM total ${bom.total:.2f}')
        if bom.unpriced:
            problems += 1
            print(f'  no price in [bom]: {", ".join(bom.unpriced)}')
    return 1 if problems else 0


def cmd_new(args):
    folder = Path(args.folder)
    name = args.name or folder.resolve().name
    if folder.exists() and any(folder.iterdir()):
        raise SystemExit(f'{folder} is not empty')
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'part.toml').write_text(SCAFFOLD_TOML.format(name=name, title=name.replace('-', ' ').title()))
    (folder / f'{name}.py').write_text(SCAFFOLD_PY)
    print(f'made {folder}/part.toml and {folder}/{name}.py\nnext: part-grimoire build {folder}')


def cmd_doctor(args):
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
                                   ('numpy', 'numpy', True), ('cairo', 'pycairo (text() in sources)', False),
                                   ('PIL', 'Pillow (images)', True), ('moderngl', 'moderngl (fast pictures)', False)):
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
        row(False, 'headless OpenGL (EGL)', f'{str(e).splitlines()[0]} — pictures use the slow CPU renderer', False)

    from . import bambu
    backend = bambu.settings().get('backend') or bambu.detect()
    row(backend != 'none', 'Bambu Studio', backend if backend != 'none' else 'not found: run ./install.sh')
    if backend == 'flatpak':
        row(bool(shutil.which('xvfb-run')), 'xvfb-run (headless Bambu Studio)', '' if shutil.which('xvfb-run') else
            'install the xvfb package')
    if backend != 'none':
        try:
            presets = bambu.Slicer(backend).profiles()
            row(True, 'Bambu Studio profiles', f'{len(presets.names("machine"))} printers')
        except bambu.BambuError as e:
            row(False, 'Bambu Studio profiles', str(e))
    print('all required dependencies are installed' if not failed else f'{failed} required dependencies are missing')
    return 1 if failed else 0


def cmd_profiles(args):
    from . import bambu
    presets = bambu.Slicer().profiles()
    for name in presets.names(args.kind):
        if args.printer is None or args.kind == 'machine' or presets.compatible(args.kind, name, args.printer):
            print(name)
