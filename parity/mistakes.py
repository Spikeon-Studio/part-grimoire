"""Put the same mistake in the demo chapter of each version, and show if `scry` finds it.

Use, from the folder of the repository: PYTHON=... BADCAD=... python3 parity/mistakes.py. First run parity/python.sh.
The times are not a comparison of the speed, because five chapters run at the same time.
"""
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
root = Path.cwd(); out = root / 'out/tmp/mistakes'; shutil.rmtree(out, ignore_errors=True)
src = {'blood': root / 'examples/demo', 'python': root / 'out/python-1.3.0/examples/demo'}
file = {'blood': 'demo.blood', 'python': 'demo.py'}
B, P = 'blood', 'python'
env = dict(os.environ, PYTHONPATH=f"{os.environ['BADCAD']}:{root}/out/python-1.3.0/src")
cmd = {B: ['bin/part-grimoire'], P: [os.environ['PYTHON'], '-m', 'partgrimoire']}
# the text to replace, and the new text
cases = {
 'no mistake': {B: ('namespace demo', 'namespace demo'), P: ('from badcad', 'from badcad')},
 'function name': {B: ('badbloodcad.cylinder(h: 12.0', 'badbloodcad.cylindr(h: 12.0'), P: ('cylinder(h=12', 'cylindr(h=12')},
 'option name': {B: ('explode: 0.6', 'explod: 0.6'), P: ('explode=0.6', 'explod=0.6')},
 'type of an option': {B: ('explode: 0.6', 'explode: "0.6"'), P: ('explode=0.6', 'explode="0.6"')},
 'name of a part': {B: ('parts.solid("cap")', 'parts.solid("capp")'), P: ('talismans["cap"]', 'talismans["capp"]')},
 'name of a step': {B: ('rite: "screws", explode: 0.6', 'rite: "screw", explode: 0.6'), P: ('rite="screws", explode=0.6', 'rite="screw", explode=0.6')},
 'name of a screw': {B: ('M3x10 screw', 'M3x12 screw'), P: ('M3x10 screw', 'M3x12 screw')},
 'no return': {B: ('    body\n}', '}'), P: ('    return body\n', '')},
 'result not used': {B: ('body = body.cut(', 'body.cut('), P: ('body -= cylinder', 'body - cylinder')},
 'mistake in a rare branch': {B: ('    body\n}', '    if holes().len() > 9 { body = bdy.translate(z: 1.0)? }\n    body\n}'), P: ('    return body\n', '    if len(HOLES) > 9:\n        body = bdy.move(z=1)\n    return body\n')},
 'option in a rare branch': {B: ('    body\n}', '    if holes().len() > 9 { body = body.translate(w: 1.0)? }\n    body\n}'), P: ('    return body\n', '    if len(HOLES) > 9:\n        body = body.move(w=1)\n    return body\n')},
 'unused function': {B: ('priv fn cap()', 'priv fn old() -> badbloodcad.Solid needs { badbloodcad.Kernel } fails { badbloodcad.Error } { badbloodcad.cube(1.0, 1.0, 1.0)?.turn(9.0)? }\n\npriv fn cap()'), P: ('def cap():', 'def old():\n    return cube(1, 1, 1).turn(9)\n\n\ndef cap():')},
 'hole misses the part': {B: ('y: y, z: 2.0', 'y: y, z: 20.0'), P: ('move(x, y, 2)', 'move(x, y, 20)')},
 'size and height changed': {B: ('h: 12.0, d: 2.6', 'h: 2.6, d: 12.0'), P: ('h=12, d=2.6', 'h=2.6, d=12')},
 'parts in one position': {B: ('translate(z: 13.5)', 'translate(z: 10.5)'), P: ('move(z=13.5)', 'move(z=10.5)')},
 'reads a private file': {B: ('    body\n}', '    let _ = std.sys.Fs.read_text("/etc/hostname")\n    body\n}'), P: ('    return body\n', '    open("/etc/hostname").read()\n    return body\n')},
 'starts a program': {B: ('    body\n}', '    let _ = std.sys.run(std.sys.command("true"))\n    body\n}'), P: ('    return body\n', '    __import__("subprocess").run("true")\n    return body\n')},
 'whole number': {B: ('40.0, 40.0, 12.0', '40, 40, 12'), P: ('40, 40, 12', '40.0, 40.0, 12.0')},
}
def one(job):
    name, v = job; old, new = cases[name][v]
    d = out / v / name.replace(' ', '-'); d.mkdir(parents=True)
    text = (src[v] / file[v]).read_text()
    if text.count(old) < 1: return name, v, f'NOT FOUND {old!r}', 0, ''
    (d / file[v]).write_text(text.replace(old, new, 1)); shutil.copy(src[v] / 'rubric.toml', d)
    t = time.time(); r = subprocess.run(cmd[v] + ['scry', str(d)], capture_output=True, text=True, env=env if v == P else None, stdin=subprocess.DEVNULL)
    msg = [l for l in (r.stderr + r.stdout).strip().splitlines() if l.strip()]
    msg = next((l for l in msg if re.search('error|Error|ERROR|rejected|warn', l)), msg[-1] if msg else '')
    return name, v, 'found' if r.returncode else 'NOT found', time.time() - t, msg[:170]
with ThreadPoolExecutor(5) as pool:
    for name, v, state, t, msg in pool.map(one, [(n, v) for n in cases for v in (B, P) if cases[n].get(v)]): print(f'{name:28}{v:7}{state:10}{t:5.1f} s  {msg}')
shutil.rmtree(out)
