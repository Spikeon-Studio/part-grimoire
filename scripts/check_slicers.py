#!/usr/bin/env python3
"""Open a print file for each printer in its slicer, and make a status badge for each printer.

For each printer that a slicer knows, `check` does these steps:
1. Cast the chapter examples/demo for the printer.
2. Slice the print file with the command line of the slicer. This finds incorrect values and incorrect G-code.
3. Open the print file in the window of the slicer, on a hidden display. Each dialog is an error.

Usage:
    python3 scripts/check_slicers.py check bambu|anycubic [--printer NAME]... [--out FOLDER]
    python3 scripts/check_slicers.py badges RESULTS BADGES    # put new results into the folder of the badges
    python3 scripts/check_slicers.py table                    # write the table of the printers to README.md

`check` and `table` need the Flatpak of the slicer and the command (see docs/development.md). `check` also needs Xvfb,
xwininfo, and import (ImageMagick). The script does not touch the settings or the windows of an installed slicer.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / 'README.md'
NOZZLE = ' 0.4 nozzle'
BADGES = 'https://raw.githubusercontent.com/Spikeon-Studio/part-grimoire/badges'
WORKFLOW = 'https://github.com/Spikeon-Studio/part-grimoire/actions/workflows/slicers.yml'
START, END = '<!-- printers: scripts/check_slicers.py writes this table -->', '<!-- end of the printers -->'
CAST_TIME = 900     # s: the limit for one cast
SLICE_TIME = 300    # s: the limit to slice the print file
WINDOW_TIME = 180   # s: the limit until the project is open
CALM_TIME = 10      # s: the project must be open for this time without a dialog


@dataclass(frozen=True)
class Slicer:
    label: str
    app: str            # the name of the Flatpak
    config: str         # the name of the settings file and its folder
    vendor: str         # the name of the manufacturer in the profiles
    filaments: tuple    # the filaments for the test, the best one first


SLICERS = {
    'bambu': Slicer('Bambu Studio', 'com.bambulab.BambuStudio', 'BambuStudio', 'BBL', ('Bambu PLA Basic', 'Generic PLA')),
    'anycubic': Slicer('Anycubic Slicer Next', 'com.anycubic.AnycubicSlicer', 'AnycubicSlicerNext', 'Anycubic', ('Anycubic PLA @', 'Generic PLA')),
}


class CheckError(Exception):
    """The print file is not correct for the slicer."""


# the badges

def model(printer):
    return printer.removesuffix(NOZZLE)


def slug(printer):
    return re.sub(r'[^a-z0-9]+', '-', model(printer).lower()).strip('-')


def badge(label, message, color):
    """The data of a badge for https://shields.io/badges/endpoint-badge."""
    return {'schemaVersion': 1, 'label': label, 'message': message, 'color': color}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def update_badges(results, badges):
    """Copy the new results. A badge without a new result must not show an old result."""
    new = {p.name for p in results.rglob('*.json')}
    for path in badges.glob('*.json'):
        if path.name not in new:
            write_json(path, badge(json.loads(path.read_text())['label'], 'no result', 'lightgrey'))
    for path in results.rglob('*.json'):
        shutil.copy(path, badges / path.name)


def cells(printer):
    if not printer:
        return ['', '']
    image = f'https://img.shields.io/endpoint?url={BADGES}/{slug(printer)}.json'
    return [model(printer), f'[![{model(printer)}]({image})]({WORKFLOW})']


def table(printers):
    """The table for README.md. Each slicer has two columns. `printers` gives the printers of each slicer."""
    rows = [[c for key in printers for c in (SLICERS[key].label, 'Status')], ['---'] * 2 * len(printers)]
    rows += [[c for printer in row for c in cells(printer)] for row in zip_longest(*printers.values())]
    return '\n'.join('| ' + ' | '.join(row) + ' |' for row in rows)


def with_table(text, new):
    before, rest = text.split(START)
    return f'{before}{START}\n\n{new}\n\n{END}{rest.split(END)[1]}'


# the slicer

def run(words, env=None, seconds=120):
    return subprocess.run(words, cwd=ROOT, env=env, text=True, timeout=seconds, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def command(out, *words, seconds=120):
    """Run part-grimoire with its own settings. It uses the Flatpak of each slicer."""
    settings = out / 'config' / 'part-grimoire' / 'settings.toml'
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text('[familiar]\nbackend = "flatpak"\n\n[familiar.anycubic]\nbackend = "flatpak"\n')
    done = run([ROOT / 'bin/part-grimoire', *words], dict(os.environ, XDG_CONFIG_HOME=str(out / 'config')), seconds)
    if done.returncode:
        raise CheckError(f'part-grimoire {words[0]} failed: {done.stdout[-1500:]}')
    return done.stdout


def profiles(out, key, kind, printer=''):
    return command(out, 'lore', kind, '--familiar', key, '--printer', printer).split('\n')


def printers_of(out, key):
    return [n for n in profiles(out, key, 'machine') if n.endswith(NOZZLE)]


def select(names, starts):
    """The first name with one of these starts. If there is none, the first name."""
    names = [n for n in names if n]
    return next((n for start in starts for n in names if n.startswith(start)), names[0])


def version_of(slicer):
    found = re.search(r'Version: *([\d.]+)', run(['flatpak', 'info', slicer.app], dict(os.environ, LC_ALL='C')).stdout)
    return found.group(1) if found else ''


def make_chapter(out, key, printer):
    """Copy the chapter examples/demo, and change its printer."""
    chapter = out / slug(printer) / 'demo'
    shutil.rmtree(chapter.parent, ignore_errors=True)
    shutil.copytree(ROOT / 'examples/demo', chapter, ignore=shutil.ignore_patterns('output', 'pages', 'package.blood'))
    rubric = (chapter / 'rubric.toml').read_text().split('[manifestation]')[0]
    process = select(profiles(out, key, 'process', printer), ['0.20mm Standard'])
    filament = select(profiles(out, key, 'filament', printer), SLICERS[key].filaments)
    (chapter / 'rubric.toml').write_text(
        f'{rubric}[manifestation]\nfamiliar = "{key}"\nprinter = "{printer}"\nprocess = "{process}"\nfilament = "{filament}"\n'
        '\n[page]\noutputs = ["stl", "manifestation"]\n')
    return chapter


def check_settings(project, printer):
    """Make sure that the print file is for this printer, and that it has the wall generator Arachne."""
    try:
        settings = json.loads(zipfile.ZipFile(project).read('Metadata/project_settings.config'))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as error:
        raise CheckError(f'the print file has no settings: {error}') from error
    for key, value in (('printer_settings_id', printer), ('wall_generator', 'arachne')):
        if settings.get(key) != value:
            raise CheckError(f'{key} is {settings.get(key)!r}, not {value!r}')


# the window

@contextmanager
def hidden_display():
    read, write = os.pipe()
    server = subprocess.Popen(['Xvfb', '-displayfd', str(write), '-screen', '0', '1600x1000x24', '-nolisten', 'tcp'],
                              pass_fds=[write], stderr=subprocess.DEVNULL)
    os.close(write)
    try:
        with os.fdopen(read) as number:
            yield ':' + number.readline().strip()
    finally:
        server.terminate()
        server.wait()


def titles_of(tree):
    """The titles of the windows in the output of `xwininfo -root -tree`. A slicer also has a small window with the name of its program."""
    found = re.findall(r'^     0x\w+ "(.*)": \("(.*?)" ', tree, re.M)
    return [title for title, program in found if title != program]


def window_error(titles, project):
    """Why the project is not open. An empty text means that it is open and that there is no dialog."""
    dialogs = [t for t in titles if project not in t]
    if dialogs:
        return f'the slicer shows a dialog: {", ".join(dialogs)}'
    return '' if titles else 'the slicer did not open the project'


def first_start(home, slicer, printer):
    """Write a settings file, because without one the slicer shows its setup dialog."""
    path = home / '.var/app' / slicer.app / 'config' / slicer.config / f'{slicer.config}.conf'
    path.parent.mkdir(parents=True)
    write_json(path, {
        'app': {'language': 'en', 'region': 'North America'},
        'firstguide': {'finish': '1', 'privacyuse': False},
        'models': [{'vendor': slicer.vendor, 'model': model(printer), 'nozzle_diameter': '0.4'}],
    })


@contextmanager
def new_install(slicer, printer, folder):
    """The command and the environment of the slicer, with a hidden display, an empty home folder, and no network."""
    data = os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home, hidden_display() as display:
        first_start(Path(home), slicer, printer)
        env = dict(os.environ, HOME=home, DISPLAY=display, FLATPAK_USER_DIR=os.environ.get('FLATPAK_USER_DIR', f'{data}/flatpak'))
        env.pop('WAYLAND_DISPLAY', None)
        yield ['flatpak', 'run', '--unshare=network', '--nosocket=wayland', '--socket=x11', f'--filesystem={folder}',
               '--env=LIBGL_ALWAYS_SOFTWARE=1', '--env=LC_ALL=C.UTF-8', slicer.app], env


def slice_project(slicer, printer, project, folder):
    """Slice the project with its own settings. The slicer gives a different exit code if it finds an error."""
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    shutil.copy(project, folder)
    with new_install(slicer, printer, folder) as (words, env):
        done = run([*words, '--slice', '0', '--outputdir', folder, '--export-3mf', 'sliced.gcode.3mf', folder / project.name], env, SLICE_TIME)
    if done.returncode or not (folder / 'sliced.gcode.3mf').exists():
        raise CheckError(f'the slicer did not slice the print file (exit code {done.returncode}): {done.stdout[-800:]}')


def open_project(slicer, printer, project, picture):
    """Open the project in the window of the slicer."""
    with new_install(slicer, printer, project.parent) as (words, env):
        window = subprocess.Popen([*words, project], env=env, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            error = wait_for_project(window, env, project.stem)
            run(['import', '-window', 'root', picture], env)
        finally:
            if window.poll() is None:
                os.killpg(window.pid, signal.SIGTERM)
            window.wait()
    if error:
        raise CheckError(error)


def wait_for_project(window, env, project):
    """Wait until the project is open for CALM_TIME without a dialog. The result is the error, or an empty text."""
    end, open_since = time.monotonic() + WINDOW_TIME, None
    error = ''
    while time.monotonic() < end:
        time.sleep(1)
        if window.poll() is not None:
            return f'the slicer stopped with the exit code {window.returncode}'
        error = window_error(titles_of(run(['xwininfo', '-root', '-tree'], env).stdout), project)
        open_since = None if error else open_since or time.monotonic()
        if open_since and time.monotonic() - open_since > CALM_TIME:
            return ''
    return error or 'the window of the slicer did not stay open'


# the commands

def check_printer(out, key, printer):
    chapter = make_chapter(out, key, printer)
    (chapter.parent / 'cast.log').write_text(command(out, 'cast', str(chapter), seconds=CAST_TIME))
    project = chapter / 'pages/demo/print/demo.3mf'
    check_settings(project, printer)
    slice_project(SLICERS[key], printer, project, chapter.parent / 'sliced')
    open_project(SLICERS[key], printer, project, chapter.parent / 'window.png')


def check(key, only, out):
    slicer = SLICERS[key]
    label = f'{slicer.label} {version_of(slicer)}'.strip()
    results = out / 'results'
    results.mkdir(parents=True, exist_ok=True)
    readme = README.read_text()
    failed = []
    for printer in only or printers_of(out, key):
        if f'/{slug(printer)}.json' not in readme:
            print(f'::warning::README.md has no badge for the {model(printer)}. Run `python3 scripts/check_slicers.py table`.')
        start = time.monotonic()
        try:
            check_printer(out, key, printer)
            new = badge(label, 'passing', 'brightgreen')
            print(f'ok    {printer} ({time.monotonic() - start:.0f} s)', flush=True)
        except (CheckError, subprocess.TimeoutExpired) as error:
            new = badge(label, 'failing', 'red')
            failed.append(printer)
            print(f'FAIL  {printer}: {error}', flush=True)
        write_json(results / f'{slug(printer)}.json', new)
    print(f'{label}: {len(failed)} printers failed')
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('check')
    p.add_argument('slicer', choices=SLICERS)
    p.add_argument('--printer', action='append', help='the full name of a printer profile. The default is all printers')
    p.add_argument('--out', type=Path, default=ROOT / 'out/slicers')
    p = commands.add_parser('badges')
    p.add_argument('results', type=Path)
    p.add_argument('badges', type=Path)
    commands.add_parser('table')
    args = parser.parse_args()
    if args.command == 'check':
        return check(args.slicer, args.printer, args.out.resolve())
    if args.command == 'badges':
        return update_badges(args.results, args.badges)
    printers = {key: printers_of(ROOT / 'out/slicers', key) for key in SLICERS}
    README.write_text(with_table(README.read_text(), table(printers)))


if __name__ == '__main__':
    sys.exit(main())
