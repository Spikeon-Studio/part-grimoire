"""Send the same requests to the Python oracle and to the Blood oracle, and compare the answers.

    python parity/oracle.py <folder of the Python chapter> <folder of the Blood chapter> <demo|sizes|cables>

The two folders must be copies, because the requests change the rubric and the file with the cameras."""
import json
import re
import shutil
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image

from checks import Checks
from pictures import PIXELS, SPOT, picture_difference

ROOT = Path(__file__).resolve().parents[1]
LID = 'rite:screws'
DEMO = [
    {'op': 'views'},
    {'op': 'render', 'key': 'sigil', 'camera': [-50, 30], 'size': 400},
    {'op': 'render', 'key': LID, 'camera': [-40, 35], 'size': 400},
    {'op': 'render', 'key': LID, 'camera': [20, 50], 'explode': 12, 'items': {'cap': 2, 'M3x10 screw': 1}, 'size': 400},
    {'op': 'render', 'key': LID, 'camera': [20, 50], 'explode': 12, 'items': {}, 'hide': ['M3x10 screw'], 'size': 300},
    {'op': 'render', 'key': 'unveiling', 'camera': [-50, 20], 'explode': 30, 'size': 400},
    {'op': 'render', 'key': 'talisman:cap', 'camera': [-50, 20], 'size': 300},
    {'op': 'divine', 'key': LID, 'camera': [-40, 35]},
    {'op': 'divine', 'key': 'sigil', 'camera': [-40, 35]},
    {'op': 'save', 'key': 'sigil', 'camera': [-30, 25]},
    {'op': 'save', 'key': LID, 'camera': [-41, 36], 'explode': 14, 'items': {'cap': 0.75}, 'hide': ['base']},
    {'op': 'save', 'key': 'unveiling', 'camera': [10, 20], 'explode': 25},
    {'op': 'save', 'key': 'talisman:base', 'camera': [10, 20]},
    {'op': 'views'},
    {'op': 'chapter'},
    {'op': 'edit', 'changes': [{'path': ['chapter', 'title'], 'value': 'A "new" title'},
                               {'path': ['chapter', 'author'], 'value': 'A person'},
                               {'path': ['materia', 'density'], 'value': 1.27},
                               {'path': ['rites', 'screws', 'title'], 'value': ''},
                               {'path': ['reagents', 'M3x10 screw', 'price'], 'value': 8.5},
                               {'path': ['reagents', 'M3x10 screw', 'notes'], 'value': 'Steel.'}]},
    {'op': 'edit', 'changes': [{'path': ['reagents', 'M3x10 screw', 'pack'], 'value': 0}]},
    {'op': 'edit', 'changes': [{'path': ['chapter', 'incantation'], 'value': 'x'}]},
    {'op': 'edit', 'changes': []},
    {'op': 'edit', 'changes': [{'path': ['chapter'], 'value': 'x'}]},
    {'op': 'add_rite', 'after': 'start'},
    {'op': 'add_rite', 'title': 'Look at it'},
    {'op': 'add_rite', 'after': 'none'},
    {'op': 'save', 'key': 'rite:step-1', 'camera': [5, 6], 'hide': ['cap']},
    {'op': 'render', 'key': 'rite:step-1', 'camera': [35, 30], 'size': 300},
    {'op': 'page'},
    {'op': 'remove_rite', 'key': LID},
    {'op': 'remove_rite', 'key': 'rite:step-1'},
    {'op': 'reload'},
    {'op': 'aspect', 'aspect': {}},
    {'op': 'aspect', 'aspect': {'size': '3'}},
    {'op': 'render', 'key': 'nothing', 'camera': [0, 0]},
    {'op': 'render', 'key': 'rite:nothing', 'camera': [0, 0]},
    {'op': 'render', 'key': 'sigil', 'camera': [0]},
    {'op': 'render', 'key': 'sigil', 'camera': [0, 0], 'size': 5},
    {'op': 'save', 'key': LID, 'camera': [0, 0], 'explode': -1},
    {'op': 'save', 'key': LID, 'camera': [0, 0], 'explode': 'x'},
    {'op': 'nothing'},
    {},
    {'op': 'cast', 'all': False, 'manifest': False},
    {'op': 'page'},
]
# A chapter with two aspects. The oracle starts with the first one.
SIZES = [
    {'op': 'views'},
    {'op': 'chapter'},
    {'op': 'aspect', 'aspect': {'size': 45.5, 'end': 'flat'}},
    {'op': 'chapter'},
    {'op': 'aspect', 'aspect': {'size': 5}},
    {'op': 'views'},
    {'op': 'reload'},
    {'op': 'page'},
]
# A chapter with sub-assemblies, wires, and a guide.
CABLES = [
    {'op': 'views'},
    *({'op': 'render', 'key': f'rite:{key}', 'camera': [-40, 30], 'size': 400} for key in ('board', 'board-wires', 'glass', 'close', 'knobs', 'hang')),
    {'op': 'render', 'key': 'unveiling', 'camera': [-40, 20], 'explode': 30, 'size': 400},
    {'op': 'chapter'},
    {'op': 'page'},
    {'op': 'cast', 'all': False, 'manifest': False},
    {'op': 'page'},
]
LISTS = {'demo': DEMO, 'sizes': SIZES, 'cables': CABLES}


# The words of these errors are different.
SAME_ERRORS = {'no aspect matches': 'wrong aspect', 'no aspect agrees with': 'wrong aspect',
               "could not convert string to float: 'x'": 'wrong number', "explode 'x': use a number": 'wrong number'}


class Oracle:
    """A program that answers the requests on its standard input."""

    def __init__(self, command, chapter):
        self.chapter = str(chapter)
        self.log = open(f'{chapter}.log', 'w')
        self.program = subprocess.Popen([*command, 'oracle', self.chapter], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=self.log, text=True)
        self.ready = json.loads(self.program.stdout.readline())

    def ask(self, number, request):
        """The answer, the text of the progress lines, and the time in seconds."""
        start = time.time()
        self.program.stdin.write(json.dumps({'id': number, **request}) + '\n')
        self.program.stdin.flush()
        events = []
        while True:
            line = self.program.stdout.readline()
            answer = json.loads(line) if line else {'error': 'the program stopped'}
            if 'event' not in answer:
                return answer, events, time.time() - start
            events.append(answer['text'])

    def close(self):
        self.program.stdin.close()
        code = self.program.wait(30)
        self.log.close()
        return code


def plain(value, chapter):
    """The answer without the folder of the chapter and without the words that are different by design."""
    text = json.dumps(value).replace(str(Path(chapter).resolve()), '<chapter>').replace(chapter, '<chapter>')
    text = re.sub(r'Build hash: `[^`]*`', 'Build hash', text)
    value = json.loads(text)
    if 'error' in value:
        # Python writes the class of the error, and it writes a wrong change as a Python value
        value['error'] = re.sub(r'^\w+Error: |^\{.*\}: ', '', value['error'])
        for start, same in SAME_ERRORS.items():
            if value['error'].startswith(start):
                value['error'] = same
    if (value.get('data') or {}).get('renderer') == 'gl':
        # Blood has only the renderer `soft`
        value['data']['renderer'] = 'soft'
    return value


def differences(a, b, place=''):
    """The places where two answers are different. Numbers can have a small difference."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = [f'{place}: the keys {sorted(set(a) ^ set(b))}'] if set(a) != set(b) else []
        return out + [d for k in a if k in b for d in differences(a[k], b[k], f'{place}.{k}')]
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f'{place}: {len(a)} and {len(b)} items']
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in differences(x, y, f'{place}[{i}]')]
    numbers = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b))
    if numbers and abs(a - b) <= 1e-3 + limit_of(place):
        return []
    return [] if a == b else [f'{place}: {a!r} and {b!r}']


def limit_of(place):
    """The renderers of the two versions make the pixels of an edge a little differently."""
    for name, limit in (('.vector', 0.02), ('.min_visible', 0.02), ('.fill', 0.01)):
        if name in place:
            return limit
    return 0


def check_render(r, name, python, blood):
    """Compare the pictures and the maps of the items."""
    a, b = Path(python.pop('png')), Path(blood.pop('png'))
    part, most = picture_difference(b, a)
    if part >= PIXELS or most >= SPOT:
        for path, version in ((a, 'python'), (b, 'blood')):
            shutil.copy(path, ROOT / 'out' / f'bad-{name.split()[0]}-{version}.png')
    r.check(name, part < PIXELS and most < SPOT, f'picture: {part:.2%} of the pixels are different, at most {most} in a square')
    ids = [x.pop('ids', None) for x in (python, blood)]
    if any(ids):
        maps = [np.asarray(Image.open(i)) for i in ids]
        wrong = np.mean(maps[0] != maps[1])
        r.check(name, maps[0].shape == maps[1].shape and wrong < 0.01, f'map of the items: {wrong:.2%} of the pixels are different')


def main():
    folders = [Path(p).resolve() for p in sys.argv[1:3]]
    requests = LISTS[sys.argv[3]]
    r = Checks()
    python = Oracle([sys.executable, '-m', 'partgrimoire'], folders[0])
    blood = Oracle([str(ROOT / 'bin/part-grimoire')], folders[1])
    r.check('start', python.ready == blood.ready, f'{python.ready} {blood.ready}')
    for number, request in enumerate(requests, 1):
        name = f'{number} {request.get("op")} {request.get("key", "")}'.strip()
        (a, log_a, time_a), (b, log_b, time_b) = python.ask(number, request), blood.ask(number, request)
        a, b = plain(a, str(folders[0])), plain(b, str(folders[1]))
        if request.get('op') == 'render' and a.get('ok') and b.get('ok'):
            for x, folder in ((a, folders[0]), (b, folders[1])):
                for key in ('png', 'ids'):
                    if x['data'].get(key):
                        x['data'][key] = x['data'][key].replace('<chapter>', str(folder))
            check_render(r, name, a['data'], b['data'])
        if request.get('op') == 'page' and sys.argv[3] == 'cables' and b['data']['cast']:
            # Python 1.3.0 writes a wrong build hash for a chapter with wires, so its page is never current
            r.check(name, (a['data'].pop('current'), b['data'].pop('current')) == (False, True), 'the page of Blood is current')
        found = differences(a, b)
        r.check(name, not found, f'{time_a:.2f} s, {time_b:.2f} s  ' + '; '.join(found[:6]))
        if log_a or log_b:
            print('\n'.join(['Python:', *log_a, 'Blood:', *log_b]))
    for name in ('rubric.toml', 'visions.toml'):
        tables = [tomllib.loads((f / name).read_text()) if (f / name).is_file() else {} for f in folders]
        tables[0].get('chapter', {}).pop('incantation', None), tables[1].get('chapter', {}).pop('incantation', None)
        r.check(name, tables[0] == tables[1], '; '.join(differences(*tables)))
    r.check('stop', (python.close(), blood.close()) == (0, 0), 'the exit codes')
    return r.end()


if __name__ == '__main__':
    sys.exit(main())
