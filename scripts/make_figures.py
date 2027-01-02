"""Makes the figures of the docs that show the terminal, the files of a page, and the pictures of the first part.

The output comes from real commands. Run: python3 scripts/make_figures.py [figure ...]
First build the command: container/run.sh 'blood build grimoire_cli.main -o out/grimoire --release'
COMMAND selects a different part-grimoire. It needs Pillow, the font DejaVu Sans Mono, and the familiar (Bambu Studio).

The other figures show parts. They do not change with the version, so the repository keeps only the pictures.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
COMMAND = os.environ.get('COMMAND', ROOT / 'bin/part-grimoire')
FONTS = Path(os.environ.get('PART_GRIMOIRE_FONTS', '/usr/share/fonts/truetype/dejavu'))
OUT = ROOT / 'docs/assets/figures'
CARD, INK, RIM = (247, 243, 234), (59, 42, 23), (170, 116, 40)
TERM_BG, TERM_FG = (30, 31, 34), (214, 214, 214)
WIDTH = 960
WORK = Path(tempfile.mkdtemp(prefix='grimoire-figures-'))
BOX = WORK / 'my-box'
FIGURES = {}


def figure(fn):
    FIGURES[fn.__name__.replace('_', '-')] = fn
    return fn


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / f'DejaVuSansMono{"-Bold" if bold else ""}.ttf'), size)


def save(img, name):
    img.convert('RGB').quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(OUT / f'{name}.png', optimize=True)
    print(f'  {name}.png  {img.width}x{img.height}')


def terminal(name, text, title='part-grimoire', max_lines=34, width=100):
    """A picture of a terminal window with this text."""
    lines = text.rstrip('\n').split('\n')
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1] + ['…']
    lines = [ln if len(ln) <= width else ln[:width - 1] + '…' for ln in lines]
    f, fb = font(15), font(15, True)
    lh, pad, bar = 21, 18, 34
    img = Image.new('RGB', (WIDTH, bar + 2 * pad + lh * len(lines)), TERM_BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, WIDTH, bar], fill=(46, 47, 51))
    for k, color in enumerate(((237, 106, 94), (245, 191, 79), (98, 197, 84))):
        d.ellipse([14 + k * 20, 11, 26 + k * 20, 23], fill=color)
    d.text(((WIDTH - d.textlength(title, font=f)) / 2, 8), title, font=f, fill=(170, 170, 170))
    tags = {'ok': (98, 197, 84), 'warn': (245, 191, 79), 'FAIL': (237, 106, 94)}
    for n, line in enumerate(lines):
        y = bar + pad + n * lh
        if line.startswith('$ '):
            d.text((pad, y), '$', font=fb, fill=RIM)
            d.text((pad + 2 * d.textlength(' ', font=f), y), line[2:], font=fb, fill=(240, 220, 170))
            continue
        m = re.match(r'^(\s*\[)(ok|warn|FAIL)(\s*\])(.*)$', line)
        if m:
            x = pad
            for part, color in ((m[1], TERM_FG), (m[2], tags[m[2]]), (m[3], TERM_FG), (m[4], TERM_FG)):
                d.text((x, y), part, font=f, fill=color)
                x += d.textlength(part, font=f)
            continue
        d.text((pad, y), line, font=f, fill=(237, 140, 130) if line.startswith('ERROR') else TERM_FG)
    save(img, name)


def row(name, cells, cell_h):
    """Pictures in one row, each with its name below it."""
    cw = (WIDTH - 20) // len(cells)
    sheet = Image.new('RGB', (WIDTH, cell_h + 48), CARD)
    d = ImageDraw.Draw(sheet)
    for k, (img, label) in enumerate(cells):
        img = img.convert('RGBA')
        img.thumbnail((cw - 12, cell_h - 12), Image.LANCZOS)
        x = 10 + k * cw
        sheet.paste(img, (x + (cw - img.width) // 2, 10 + (cell_h - img.height) // 2), img)
        d.text((x + (cw - d.textlength(label, font=font(13))) / 2, cell_h + 16), label, font=font(13), fill=INK)
    save(sheet, name)


def run(*args):
    """The command and its output. The paths of this computer are not in the text."""
    p = subprocess.run([COMMAND, *args], cwd=WORK, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.stdout.replace(f'{WORK}/', '').replace(f'{ROOT}/', '').replace(str(Path.home()), '~')
    return f'$ part-grimoire {" ".join(args)}\n{out}'


def box_page():
    if not (BOX / 'pages').is_dir():
        shutil.rmtree(BOX, ignore_errors=True)
        run('inscribe', 'my-box')
        run('cast', 'my-box')
    return BOX / 'pages/my-box'


@figure
def getting_started():
    terminal('term-augur', run('augur'), 'part-grimoire augur')
    terminal('term-inscribe', run('inscribe', 'my-box') + '$ ls my-box\n' + '  '.join(sorted(x.name for x in BOX.iterdir())), 'part-grimoire inscribe')
    terminal('term-scry', run('scry', 'my-box'), 'part-grimoire scry')
    terminal('term-cast', run('cast', 'my-box'), 'part-grimoire cast')
    terminal('term-recast', run('cast', 'my-box'), 'part-grimoire cast')
    images = box_page() / 'images'
    cells = [(Image.open(images / 'thumbnail.png'), 'thumbnail.png')]
    cells += [(Image.open(f), f'steps/{f.name}') for f in sorted((images / 'steps').glob('*.png'))]
    row('my-box-pictures', cells + [(Image.open(images / 'exploded.png'), 'exploded.png')], 300)
    terminal('term-divine', run('divine', 'my-box') + '$ cat my-box/visions.toml\n' + (BOX / 'visions.toml').read_text(), 'part-grimoire divine')


def tree(folder, prefix=''):
    entries = sorted(folder.iterdir(), key=lambda x: (x.is_file(), x.name))
    out = []
    for x in entries:
        last = x == entries[-1]
        out.append(f'{prefix}{"└── " if last else "├── "}{x.name}{"/" if x.is_dir() else ""}')
        if x.is_dir():
            out += tree(x, prefix + ('    ' if last else '│   '))
    return out


@figure
def page_files():
    page = box_page()
    terminal('term-page-tree', 'my-box/pages/\n' + '\n'.join(tree(page.parent)), 'the page folder', max_lines=40)
    record = json.loads((page / 'build.json').read_text())
    record['files'] = dict(list(record['files'].items())[:4]) | {'…': '…'}
    terminal('term-colophon', '$ cat my-box/pages/my-box/build.json\n' + json.dumps(record, indent=2), 'build.json', max_lines=40)
    with zipfile.ZipFile(page.parent / 'my-box.zip') as z:
        names = [f'{i.file_size:>9}  {i.filename}' for i in z.infolist()]
    terminal('term-spell', '$ unzip -l my-box/pages/my-box.zip\n   Length  Name\n' + '\n'.join(names), 'the spell', max_lines=40)


@figure
def errors():
    bad = WORK / 'typo'
    shutil.copytree(ROOT / 'examples/demo', bad, ignore=shutil.ignore_patterns('pages', 'output', 'package.blood'))
    rubric, code = (bad / 'rubric.toml').read_text(), (bad / 'demo.blood').read_text()
    (bad / 'rubric.toml').write_text(rubric + '\n[scrying]\ncamra = [-35, 20]\n')
    terminal('term-error-rubric', run('scry', 'typo'), 'a rubric error')
    (bad / 'rubric.toml').write_text(rubric)
    rite = '    r.rite("screws", camera: .Some((-40.0, 35.0)))?\n'
    assert rite in code
    (bad / 'demo.blood').write_text(code.replace(rite, ''))
    terminal('term-error-incantation', run('scry', 'typo'), 'an incantation error')
    (bad / 'demo.blood').write_text(code.replace('badbloodcad.cube(40.0, 40.0, 3.0', 'badbloodcad.cube(40.0, 40.0, 3u64'))
    terminal('term-error-compiler', run('scry', 'typo'), 'an error of the compiler')


@figure
def lore():
    terminal('term-lore', run('lore', 'machine'), 'part-grimoire lore', max_lines=18)


def main(names):
    unknown = [n for n in names if n not in FIGURES]
    if unknown:
        sys.exit(f'unknown figure: {", ".join(unknown)}. Figures: {", ".join(FIGURES)}')
    try:
        for name in names or FIGURES:
            print(name)
            FIGURES[name]()
    finally:
        shutil.rmtree(WORK, ignore_errors=True)


if __name__ == '__main__':
    main(sys.argv[1:])
