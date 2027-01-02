"""Examine the pages that an agent made from brief.md. Use: check.py <reference pages> <agent pages>

The reference pages are a cast of parity/chapters/sensor. PYTHONPATH must have the same folders as in parity/run.sh, and
also the folder `parity`.
"""
import json
import sys
from pathlib import Path

from OCP.Message import Message

import pages
from compare import Report, attempt

Message.DefaultMessenger_s().ChangePrinters().Clear()
GEOMETRY = ('parts/box.stl', 'parts/box.step', 'parts/lid.stl', 'parts/lid.step', 'outlines/box.dxf', 'outlines/lid.dxf')


def facts(r, want, got):
    r.same('files', pages.files(got), pages.files(want))
    a, b = (json.loads((p / 'bom.json').read_text())['lines'] for p in (got, want))
    r.same('bom', sorted((x['name'], x['kind'], x['qty'], round(x['cost'], 4), x['pack'], x['used_in']) for x in a),
           sorted((x['name'], x['kind'], x['qty'], round(x['cost'], 4), x['pack'], x['used_in']) for x in b))
    a, b = (json.loads((p / 'build.json').read_text()) for p in (got, want))
    r.same('record', [a[k] for k in ('name', 'version', 'variant', 'license')], [b[k] for k in ('name', 'version', 'variant', 'license')])
    a, b = ([x for x in (p / 'README.md').read_text().splitlines() if x.startswith('#')] for p in (got, want))
    r.same('headings', a, b)


def assembly(r, want, got):
    from badcad import occt
    from compare import read_3mf, read_step
    a, b = (sorted(read_3mf(p / 'assembly/sensor-box.3mf'), key=lambda x: (x[0], [round(c, 2) for c in x[2].min(0)])) for p in (got, want))
    r.same('items', [(x[0], x[1]) for x in a], [(x[0], x[1]) for x in b])
    for x, y in zip(a, b):
        r.box(f'place: {x[0]}', [*x[2].min(0), *x[2].max(0)], [*y[2].min(0), *y[2].max(0)])
    r.box('box: assembly', *(occt.bounding_box(read_step(p / 'assembly/sensor-box.step')) for p in (got, want)))


def main():
    reference, agent = map(Path, sys.argv[1:3])
    bad = total = 0
    for page in ('sensor-box--vents-3', 'sensor-box--vents-5'):
        want, got = reference / page, agent / page
        reports = [attempt(Report('facts'), facts, want, got), attempt(Report('assembly'), assembly, want, got)]
        reports += [attempt(Report(n), pages.check_of(n), want / n, got / n) for n in GEOMETRY]
        for r in reports:
            total += 1
            bad += bool(r.bad)
            for text in r.bad:
                print(f'{page}: {r.name}: {text}')
    print(f'{total - bad} of {total} checks agree')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
