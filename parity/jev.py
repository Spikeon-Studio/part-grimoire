"""Find the cameras of a chapter with the search "jev" in the Python version and in the Blood version, and compare the
requests, the messages, and the cameras.

    python parity/jev.py <folder of the Python chapter> <folder of the Blood chapter>

A small script takes the place of Jev, so this check sends no picture to the outside service. It keeps each request and
gives a good answer, an error, and an answer without scores. Thus the chapter must have three views that use Jev."""
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from checks import Checks
from pictures import PIXELS, SPOT, picture_difference

ROOT = Path(__file__).resolve().parents[1]
FAKE = '''
import json, os, sys
from pathlib import Path
from shutil import copy
words = dict(zip(sys.argv[2::2], sys.argv[3::2]))
keep = Path(os.environ['JEV_KEEP'])
number = len(list(keep.iterdir()))
folder = keep / f'{number:02}'
folder.mkdir()
states = json.loads(Path(words['--states'][1:]).read_text())
for s in states:
    for p in s['images']:
        copy(p, folder)
    s['images'] = [Path(p).name for p in s['images']]
questions = json.loads(Path(words['--questions'][1:]).read_text())
(folder / 'request.json').write_text(json.dumps([sys.argv[1], sorted(words), states, questions]))
if number % 3 == 1:
    sys.exit('the fake Jev is not ready')
with open(words['--out'], 'w') as f:
    for i in range(len(states)):
        p = [0.9, 0.4, 0.95, 0.2][(i + number) % 4]
        answers = {} if number % 3 == 2 else {k: {'noul': p} for k in questions}
        print(json.dumps({'index': i, 'answers': answers}), file=f)
'''


def run(program, chapter, folder):
    keep = folder / 'requests'
    keep.mkdir()
    script = folder / 'fake.py'
    script.write_text(FAKE)
    r = subprocess.run([*program, 'divine', str(chapter), '--jev', '--all', '--renderer', 'soft'], capture_output=True, text=True,
                       env={**os.environ, 'PART_GRIMOIRE_JEV': str(script), 'JEV_KEEP': str(keep)}, timeout=600)
    assert r.returncode == 0, r.stderr[-2000:] + r.stdout[-2000:]
    return r.stdout.replace(str(chapter), 'CHAPTER'), sorted(keep.iterdir())


def main():
    checks = Checks()
    python, blood = map(Path, sys.argv[1:3])
    with TemporaryDirectory(dir=ROOT / 'out') as tmp:
        sides = []
        for name, source, program in (('python', python, [sys.executable, str(ROOT / 'parity/python_cast.py')]), ('blood', blood, [str(ROOT / 'bin/part-grimoire')])):
            folder = Path(tmp) / name
            folder.mkdir()
            shutil.copytree(source, folder / 'chapter', ignore=shutil.ignore_patterns('pages', 'output'))
            if name == 'python':
                rubric = subprocess.run([sys.executable, ROOT / 'parity/rubric.py', python / 'rubric.toml', blood / 'rubric.toml'],
                                        check=True, capture_output=True, text=True).stdout
                (folder / 'chapter/rubric.toml').write_text(rubric)
            sides.append((*run(program, folder / 'chapter', folder), folder / 'chapter/visions.toml'))
        (text, requests, cameras), (got_text, got, got_cameras) = sides

        def same(name, a, b):
            checks.check(name, a == b, 'the same' if a == b else f'Blood {a}, Python {b}')
        same('the number of the requests', len(got), len(requests))
        for a, b in zip(got, requests):
            same(f'request {b.name}', json.loads((a / 'request.json').read_text()), json.loads((b / 'request.json').read_text()))
            for want in sorted(b.glob('*.png')):
                part, spot = picture_difference(a / want.name, want)
                checks.check(f'request {b.name}: {want.name}', part <= PIXELS and spot <= SPOT, f'{part:.1e} of the pixels, {spot} in one place')
        lines = [[re.sub(r'\s+', ' ', x) for x in t.splitlines() if not re.match(r'\[\d|compile', x)] for t in (got_text, text)]
        same('the messages', *lines)
        same('the cameras', *(tomllib.loads(p.read_text()) for p in (got_cameras, cameras)))
    return checks.end()


if __name__ == '__main__':
    sys.exit(main())
