"""Makes the sample pages of the examples (examples/<chapter>/output/) from real casts.

Each sample page is one complete page, as the cast writes it. The script also writes the terminal
output of `scry` and `cast` to examples/<chapter>/output/terminal/, so the example READMEs can
show real output.

Run: python scripts/make_samples.py [chapter ...]
The familiar (Bambu Studio) must be available, else the pages have no manifestation.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The chapter folder in examples/, and the page of the aspect to keep.
SAMPLES = {
    'cable-clip': 'cable-clip--cable-6',
    'demo': 'demo',
    'mantis': 'mantis',
    'sensor-box': 'sensor-box',
}


def run(args, cwd):
    """Run part-grimoire in cwd and return its terminal output. Stop if the command fails."""
    env = {**os.environ, 'PYTHONPATH': str(ROOT / 'src')}
    proc = subprocess.run([sys.executable, '-m', 'partgrimoire', *args], cwd=cwd, env=env, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if proc.returncode:
        sys.exit(f'part-grimoire {" ".join(args)} failed:\n{proc.stdout}')
    return proc.stdout


def make(chapter, page):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copytree(ROOT / 'examples' / chapter, tmp / chapter,
                        ignore=shutil.ignore_patterns('output', 'pages', '__pycache__', 'README.md'))
        # The cast prints absolute paths. Remove the temporary folder from them.
        scry = run(['scry', chapter], tmp).replace(f'{tmp.resolve()}/', '')
        cast = run(['cast', chapter], tmp).replace(f'{tmp.resolve()}/', '')
        out = ROOT / 'examples' / chapter / 'output'
        shutil.rmtree(out, ignore_errors=True)
        shutil.copytree(tmp / chapter / 'pages' / page, out)
    terminal = out / 'terminal'
    terminal.mkdir()
    (terminal / 'scry.txt').write_text(f'$ part-grimoire scry {chapter}\n{scry}')
    (terminal / 'cast.txt').write_text(f'$ part-grimoire cast {chapter}\n{cast}')
    print(f'{chapter}: {out.relative_to(ROOT)}')


def main(names):
    for name in names or SAMPLES:
        if name not in SAMPLES:
            sys.exit(f'unknown chapter {name}: use one of {", ".join(SAMPLES)}')
        make(name, SAMPLES[name])


if __name__ == '__main__':
    main(sys.argv[1:])
