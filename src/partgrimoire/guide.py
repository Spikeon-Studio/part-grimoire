"""The assembly guide: one HTML file with all its pictures, and a PDF file of it.

The facts come from the ritual, the reagent list, and the sliced file. The rubric gives only the words. Chrome,
Chromium, or a browser that comes from it makes the PDF file. If there is no such browser, the HTML file stays."""
import base64
import html
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from PIL import Image

from .drawing import INK, PAPER, Badge, text_color
from .figures import FigureError, pin_text

ENV = 'PART_GRIMOIRE_BROWSER'       # the path of the browser, or "none"
TIMEOUT = 180
LINUX = ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'brave-browser')
MAC = ('Google Chrome', 'Chromium', 'Microsoft Edge', 'Brave Browser')
WINDOWS = (r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe',
           r'Chromium\Application\chrome.exe', r'BraveSoftware\Brave-Browser\Application\brave.exe')
PAPERS = {'letter': 'letter', 'a4': 'A4'}


# ---------------------------------------------------------------- the PDF file

def find_browser(platform=None):
    """The program that makes the PDF file, or None. The environment variable PART_GRIMOIRE_BROWSER overrides it."""
    platform = platform or sys.platform
    chosen = os.environ.get(ENV)
    if chosen:
        return None if chosen.lower() == 'none' else shutil.which(chosen) or chosen
    if platform == 'darwin':
        paths = [base / f'{name}.app' / 'Contents' / 'MacOS' / name
                 for base in (Path('/Applications'), Path.home() / 'Applications') for name in MAC]
    elif platform == 'win32':
        bases = [os.environ.get(v) for v in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA')]
        paths = [Path(base, *name.split('\\')) for base in bases if base for name in WINDOWS]
    else:
        return next(filter(None, map(shutil.which, LINUX)), None)
    return next((str(p) for p in paths if p.is_file()), None)


def to_pdf(source, target, browser):
    """Print an HTML file to a PDF file. Return None, or the text of the problem."""
    with tempfile.TemporaryDirectory(prefix='part-grimoire-guide-', ignore_cleanup_errors=True) as profile:
        cmd = [browser, '--headless', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
               '--disable-extensions', '--disable-background-networking', f'--user-data-dir={profile}',
               '--no-pdf-header-footer', f'--print-to-pdf={target}', Path(source).resolve().as_uri()]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=TIMEOUT)
        except (OSError, subprocess.TimeoutExpired) as e:
            Path(target).unlink(missing_ok=True)
            return str(e)
    if not Path(target).is_file() or not Path(target).read_bytes().startswith(b'%PDF'):
        Path(target).unlink(missing_ok=True)
        return ((r.stderr or r.stdout or '').strip().splitlines() or [f'exit code {r.returncode}'])[-1]
    return None


# ---------------------------------------------------------------- text

def esc(text):
    return html.escape(str(text))


def inline(text):
    """**bold**, *italic*, `code`, and [links](https://...) in one line of Markdown."""
    out = []
    for k, part in enumerate(re.split(r'`([^`]+)`', text)):
        if k % 2:
            out.append(f'<code>{esc(part)}</code>')
            continue
        part = esc(part)
        part = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', r'<a href="\2">\1</a>', part)
        part = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', part)
        out.append(re.sub(r'(?<!\*)\*([^*\s][^*]*)\*', r'<i>\1</i>', part))
    return ''.join(out)


def markdown(text):
    """A small part of Markdown as HTML: paragraphs, headings, lists, tables, quotes, and the marks of `inline()`."""
    out, lines, k = [], [ln.rstrip() for ln in (text or '').strip().splitlines()], 0
    marks = (('ol', re.compile(r'\d+[.)]\s+')), ('ul', re.compile(r'[-*]\s+')))

    def starts_block(line):
        return not line or line.startswith(('#', '|', '>')) or any(m.match(line) for _, m in marks)
    while k < len(lines):
        line = lines[k]
        kind = next((tag for tag, m in marks if m.match(line)), None)
        if not line:
            k += 1
        elif line.startswith('#'):
            out.append(f'<h3>{inline(line.lstrip("#").strip())}</h3>')
            k += 1
        elif line.startswith('|'):
            block = []
            while k < len(lines) and lines[k].startswith('|'):
                block.append([c.strip() for c in lines[k].strip('|').split('|')])
                k += 1
            out.append(_table(block))
        elif line.startswith('>'):
            block = []
            while k < len(lines) and lines[k].startswith('>'):
                block.append(lines[k].lstrip('> '))
                k += 1
            out.append(f'<div class="box"><p>{inline(" ".join(block))}</p></div>')
        elif kind:
            mark, items = dict(marks)[kind], []
            while k < len(lines) and lines[k] and (mark.match(lines[k]) or not starts_block(lines[k].strip())):
                if mark.match(lines[k]):
                    items.append(mark.sub('', lines[k], count=1))
                else:
                    items[-1] += ' ' + lines[k].strip()
                k += 1
            out.append(f'<{kind}>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + f'</{kind}>')
        else:
            block = [line]
            k += 1
            while k < len(lines) and not starts_block(lines[k]):
                block.append(lines[k])
                k += 1
            out.append(f'<p>{inline(" ".join(block))}</p>')
    return ''.join(out)


def _table(block):
    rule = len(block) > 1 and all(re.fullmatch(r':?-+:?', c) for c in block[1])
    right = [rule and c.endswith(':') and not c.startswith(':') for c in block[1]] if rule else []

    def row(cells, tag):
        return '<tr>' + ''.join(f'<{tag}{" class=n" if k < len(right) and right[k] else ""}>{inline(c)}</{tag}>'
                                for k, c in enumerate(cells)) + '</tr>'
    if not rule:
        return '<table>' + ''.join(row(r, 'td') for r in block) + '</table>'
    return '<table>' + row(block[0], 'th') + ''.join(row(r, 'td') for r in block[2:]) + '</table>'


def picture(path, alt):
    """An <img> with the picture in it, without its empty border."""
    im = Image.open(path).convert('RGBA')
    im = im.crop(im.getchannel('A').getbbox() or (0, 0, *im.size))
    back = Image.new('RGB', im.size, PAPER)
    back.paste(im, mask=im.getchannel('A'))
    data = io.BytesIO()
    back.save(data, 'PNG', optimize=True)
    return f'<img alt="{esc(alt)}" src="data:image/png;base64,{base64.b64encode(data.getvalue()).decode()}">'


# ---------------------------------------------------------------- the parts

class Part:
    """One line of the parts list: an item, or some items that are the same."""

    def __init__(self, number):
        self.number, self.names, self.qty = number, [], 0
        self.label, self.fill, self.printed, self.row = '', PAPER, False, None

    @property
    def fastener(self):
        return not self.number.isdigit()

    def badge(self):
        return Badge(self.number, tuple(self.names), self.fill, self.row)

    def mark(self):
        if self.printed or self.fill == PAPER:
            return f'<span class="badge{" printed" if self.printed else ""}">{esc(self.number)}</span>'
        return (f'<span class="badge" style="background:{self.fill};border-color:{self.fill};'
                f'color:{text_color(self.fill)}">{esc(self.number)}</span>')


def parts(needed, ritual, rubric):
    """The parts list, from the numbers of the reagent list."""
    out = {}
    for line in needed.lines:
        part = out.setdefault(line.number, Part(line.number))
        words = rubric.part_words.get(line.name)
        part.names.append(line.name)
        part.qty += line.qty
        part.label = (words.label if words else '') or part.label
        part.row = (words.row if words else None) or part.row
        if line.kind == 'talisman':
            part.printed, part.fill = True, INK
        elif part.fastener:
            part.fill = next(i.tincture for i in ritual.items if i.name == line.name) or PAPER
    for part in out.values():
        part.label = part.label or part.names[0]
    return sorted(out.values(), key=lambda p: (p.fastener, len(p.number), int(p.number) if not p.fastener else 0,
                                               p.number))


# ---------------------------------------------------------------- the pages

def used_figures(rubric):
    """The names of the figures that the guide shows."""
    g = rubric.guide
    names = [g['cover']] + [b['figure'] for p in g['pages'] for b in p['blocks']]
    return list(dict.fromkeys(n for n in names if n))


def boxes(warnings, cautions):
    def box(texts, word, cls):
        return f'<div class="box {cls}">' + ''.join(f'<p><b class="word">{word}.</b> {inline(t)}</p>'
                                                    for t in texts) + '</div>' if texts else ''
    return box(warnings, 'Warning', 'stop') + box(cautions, 'Caution', 'stop')


def pairs(rows):
    return '<table>' + ''.join(f'<tr><td>{inline(a)}</td><td class="n">{inline(b)}</td></tr>'
                               for a, b in rows) + '</table>' if rows else ''


def printed_text(rubric, count, slice_info):
    """The facts of the print for the cover."""
    rows = [('Printed parts', f'{count}' + (f', on {slice_info["plates"]} plates'
                                            if slice_info and slice_info.get('plates', 1) > 1 else ''))]
    if slice_info and 'time' in slice_info:
        rows.append(('Print time and filament', f'{slice_info["time"]}, {slice_info["grams"]:.0f} g of '
                                                f'{rubric.materia["name"]}'))
    return rows


class Guide:
    def __init__(self, rubric, aspect, ritual, needed, files, slice_info, root, figures, print_notes=''):
        self.rubric, self.ritual, self.files, self.slice_info = rubric, ritual, files, slice_info
        self.words, self.root, self.figures, self.print_notes = rubric.guide, Path(root), figures, print_notes
        self.tag = rubric.aspect_tag(aspect).strip('-').replace('--', ', ')
        self.needed, self.parts = needed, parts(needed, ritual, rubric)
        self.by_name = {name: part for part in self.parts for name in part.names}

    def figure(self, name):
        figure, path = self.figures[name]
        caption = f'<figcaption>{inline(figure.caption)}</figcaption>' if figure.caption else ''
        return f'<figure>{picture(path, figure.caption or name)}{caption}</figure>'

    def heading(self, rite):
        words = self.rubric.rites.get(rite.key)
        return (words.title if words and words.title else rite.title) or rite.key

    def cover(self):
        g, r = self.words, self.rubric
        front = self.figure(g['cover']) if g['cover'] else \
            picture(self.root / self.files['sigil'], r.title) if 'sigil' in self.files else ''
        count = sum(line.qty for line in self.needed.lines if line.kind == 'talisman')
        facts = printed_text(r, count, self.slice_info)
        fasteners = [p for p in self.parts if p.fastener]
        if fasteners:
            facts.append(('Fasteners', ', '.join(f'{p.qty} {p.label}' for p in fasteners) if len(fasteners) < 3 else
                          f'{sum(p.qty for p in fasteners)}, {len(fasteners)} types'))
        own = pairs(g['facts'])
        steps = ''.join(f'<li>{esc(self.heading(rite))}</li>' for rite in self.ritual.rites)
        return (f'<section class="cover"><h1>{esc(r.title)}</h1>'
                f'<p class="sub">{inline(g["subtitle"] or r.chapter["description"] or "Assembly guide")}</p>'
                + (f'<p>{esc(self.tag)}</p>' if self.tag else '') + f'<div class="front">{front}</div>'
                + (f'<div class="pair">{own}{pairs(facts)}</div>' if own else pairs(facts))
                + (f'<h3>The steps</h3><ol class="order">{steps}</ol>' if steps else '') + '</section>')

    def all_parts(self):
        if 'numbered' not in self.files:
            return ''
        legend = ['A black number is a printed part.']
        if any(not p.printed and not p.fastener for p in self.parts):
            legend.append('A white number is a part that you buy.')
        if any(p.fastener for p in self.parts):
            legend.append('A letter is a fastener.')
        if self.ritual.rites:
            legend.append('The steps use the same numbers and letters.')
        keys = ''.join(f'<div>{p.mark()}<span>{esc(p.label)}</span><span class="q">{p.qty}</span></div>'
                       for p in self.parts)
        view = picture(self.root / self.files['numbered'], 'Exploded view with the number of each part')
        return (f'<section class="wide"><h2>All the parts</h2><p>{" ".join(legend)}</p>{view}'
                f'<div class="keys">{keys}</div></section>')

    def before(self):
        g = self.words
        out = []
        tools = '<div><h3>Tools</h3><ul>' + ''.join(f'<li>{inline(t)}</li>' for t in g['tools']) + '</ul></div>' \
            if g['tools'] else ''
        material = '<div><h3>Other material</h3><table>' + ''.join(
            f'<tr><td><b>{inline(a)}</b></td><td>{inline(b)}</td></tr>' for a, b in g['material']) + '</table></div>' \
            if g['material'] else ''
        if tools and material:
            out.append(f'<div class="pair">{tools}{material}</div>')
        else:
            out.append(tools + material)
        if g['checks']:
            out.append('<h3>Measure these dimensions before you print</h3>' + markdown(g['checks_text'])
                       + '<table><tr><th>Dimension</th><th class="n">Correct value</th><th>If the value is different'
                       '</th></tr>' + ''.join(f'<tr><td>{inline(a)}</td><td class="n">{inline(b)}</td>'
                                              f'<td>{inline(c)}</td></tr>' for a, b, c in g['checks']) + '</table>')
        out.append(self.print_table())
        out.append(markdown(g['notes']))
        text = ''.join(out)
        return f'<section><h2>Before you start</h2>{text}</section>' if text else ''

    def print_table(self):
        info = self.slice_info or {}
        if 'print' not in self.files:
            return ''
        m = self.rubric.manifestation
        names = {Path(e['stl']).name: n for n, e in self.files['talismans'].items() if 'stl' in e}

        def label(file):
            part = self.by_name.get(names.get(file))
            return part.label if part else file
        count = info.get('plates', 1)
        out = (f'<h3>Print</h3><p>Open <b>{esc(self.files["print"])}</b> in {esc(self.files["slicer"])}. The file has '
               f'{"the plate" if count == 1 else f"the {count} plates"} and all the settings for the printer '
               f'{esc(m["printer"])}.</p>')
        rows = ''
        for k, plate in enumerate(info.get('each', []), start=1):
            held = Counter(label(f) for f in plate['files'])
            text = ', '.join(n if q == 1 else f'{q} x {n}' for n, q in held.items())
            rows += (f'<tr><td>{k}</td><td>{esc(text)}</td><td class="n">{plate["time"]}</td>'
                     f'<td class="n">{plate["grams"]:.0f} g</td></tr>')
        if rows:
            out += ('<table><tr><th>Plate</th><th>Parts</th><th class="n">Time</th><th class="n">Filament</th></tr>'
                    f'{rows}</table>')
        return out + (f'<p>Settings: {esc(self.print_notes)}.</p>' if self.print_notes else '')

    def pages(self, place):
        out = ''
        for page in self.words['pages']:
            if page['place'] != place:
                continue
            out += f'<section><h2>{esc(page["title"])}</h2>'
            for block in page['blocks']:
                view = self.figure(block['figure']) if block['figure'] else ''
                text = markdown(block['text'])
                out += f'<div class="block beside">{view}<div>{text}</div></div>' if block['beside'] and view else \
                    f'<div class="block">{view}{text}</div>'
            out += '</section>'
        return out

    def chips(self, names):
        held = {}
        for name in names:
            part = self.by_name[name]
            held[part.number] = held.get(part.number, 0) + 1
        chips = ''.join(f'<span class="chip">{p.mark()}{held[p.number]} x {esc(p.label)}</span>'
                        for p in self.parts if p.number in held)
        return f'<div class="chips">{chips}</div>' if chips else ''

    def pauses(self):
        """The steps of the pauses of the print, for the entrapped items."""
        out = ''
        for n, step in enumerate(self.files.get('printing', []), start=1):
            view = picture(self.root / step['png'], f'Pause {n}') if step.get('png') else ''
            out += (f'<div class="step"><h2>Pause {n} of the print: {esc(step["talisman"])} at {step["z"]:g} mm</h2>'
                    f'<div class="grid"><div class="pic">{view}</div><div>{self.chips(step["items"])}'
                    '<p>The print stops here. Put in the items, and then continue the print.</p></div></div></div>')
        return f'<section><h2>During the print</h2>{out}</section>' if out else ''

    def step(self, n, rite):
        words = self.rubric.rites.get(rite.key)
        body = markdown(words.text if words and words.text else rite.text)
        stop = boxes(words.warnings, words.cautions) if words else ''
        chips = self.chips(i.name for i in self.ritual.items if i.rite == rite.key and i.in_reagent_list)
        head = f'<h2><span>{n}</span>{esc(self.heading(rite))}</h2>'
        wiring = self.ritual.wirings.get(rite.key)
        if wiring:
            view = self.files.get('wiring', {}).get(rite.key)
            view = picture(self.root / view, 'The pins and the wires') if view else ''
            return (f'<div class="step">{head}{chips}{stop}<div class="grid wires"><div class="pic">{view}</div>'
                    f'{wire_table(wiring)}</div>{body}</div>')
        view = self.files['rites'].get(rite.key)
        if not view:
            return f'<div class="step">{head}{chips}{stop}{body}</div>'
        return (f'<div class="step">{head}<div class="grid"><div class="pic">'
                f'{picture(self.root / view, f"Step {n}")}</div><div>{chips}{stop}{body}</div></div></div>')

    def html(self):
        css = (Path(__file__).with_name('guide.css')).read_text(encoding='utf-8')
        paper = PAPERS[self.words['paper']]
        rules = f'@page {{ size: {paper}; margin: 14mm 15mm 15mm; }}\n@page wide {{ size: {paper} landscape; margin: 12mm 14mm; }}\n'
        steps = ''.join(self.step(n, rite) for n, rite in enumerate(self.ritual.rites, start=1))
        body = (self.cover() + self.all_parts() + self.before() + self.pages('start') + self.pauses()
                + (f'<section>{steps}</section>' if steps else '') + self.pages('end'))
        return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>{esc(self.rubric.title)}: assembly '
                f'guide</title><style>{rules}{css}</style></head><body>{body}</body></html>\n')


def wire_table(wiring):
    rows = ''.join(f'<tr><td>{esc(name)}</td><td><span class="swatch" style="background:{tincture}"></span>'
                   f'{esc(color)}</td><td class="pin">{esc(pin_text(pin))}</td><td>{esc(signal)}</td></tr>'
                   for name, color, pin, signal, tincture in wiring.rows())
    return f'<table><tr><th>Wire</th><th>Color</th><th>{wiring.column}</th><th>Signal</th></tr>{rows}</table>'


def check_figures(rubric, figures):
    """Stop if the rubric names a figure that the incantation does not make."""
    for name in used_figures(rubric):
        if name not in figures:
            raise FigureError(f'the guide shows the figure {name!r}, but figures() of the incantation makes '
                              f'{", ".join(map(repr, figures)) or "no figures"}')
