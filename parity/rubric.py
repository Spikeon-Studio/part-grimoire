"""Make the rubric of the Python chapter for a comparison.

Use: python rubric.py <rubric of Python> <rubric of Blood>
     python rubric.py --wrong <name> <rubric of Blood>

The two rubrics must be the same, except the incantation, the table [page], `enabled` in [manifestation], and
`checks_text` in [guide], which names the source files. The result is the rubric of Blood with the incantation of Python,
so that the two versions make the same outputs. A chapter of `parity/chapters` has one rubric for the two versions. Its
Python file has the same name as its Blood file.

With `--wrong` the result is the rubric of the demo chapter with changes that make wrong pictures (see `pages.py`).
"""
import sys
import tomllib
from pathlib import Path


PICTURES = '[page]\noutputs = ["sigil", "illuminations", "rites", "unveiling"]\n'
WRONG = {
    'views': PICTURES + '[scrying.sigil]\ncamera = [-45, 30]\n[scrying.talismans.cap]\nzoom = 1.01\n',
    'style': PICTURES + '[scrying]\ncrease_angle = 180\n',
    'lines': PICTURES + '[scrying]\nlines = false\n',
    'colour': PICTURES,
}
CHANGES = {
    'views': ('[rites.screws]\n', '[rites.screws]\nitems = { cap = 0.65 }\n'),
    'style': ('', ''),
    'lines': ('', ''),
    'colour': ('cap = "#3d7ab8"', 'cap = "#5d7ab8"'),
}


def wrong_rubric(name, blood):
    old, new = CHANGES[name]
    assert old in blood
    return blood.replace(old, new, 1) + '\n' + WRONG[name]


def same_rubric(python, blood):
    a, b = (tomllib.loads(t) for t in (python, blood))
    incantation = a['chapter'].pop('incantation'), b['chapter'].pop('incantation')
    for t in (a, b):
        t.pop('page', None)
        t.get('manifestation', {}).pop('enabled', None)
        t.get('guide', {}).pop('checks_text', None)
    if a != b:
        raise SystemExit(f'the two rubrics are not the same:\n{a}\n{b}')
    return blood.replace(f'"{incantation[1]}"', f'"{Path(incantation[0]).stem}.py"')


if __name__ == '__main__':
    if sys.argv[1] == '--wrong':
        print(wrong_rubric(sys.argv[2], Path(sys.argv[3]).read_text()), end='')
        sys.exit()
    print(same_rubric(*(Path(p).read_text() for p in sys.argv[1:3])), end='')
