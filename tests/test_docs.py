import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
PAGES = sorted([ROOT / 'README.md', *DOCS.glob('*.md'), *ROOT.glob('examples/**/README.md')])
OWN = 'https://github.com/Spikeon-Studio/part-grimoire/blob/main/'


def anchors(page):
    return {re.sub(r'[^\w\- ]', '', t.lower()).replace(' ', '-') for t in re.findall(r'^#+ (.*)$', page.read_text(), re.M)}


@pytest.mark.parametrize('page', PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_links_point_to_files_and_titles(page):
    for target in re.findall(r'\]\(([^)]+)\)|src="([^"]+)"', page.read_text()):
        link = next(t for t in target if t)
        base = page.parent
        if link.startswith(OWN):
            link, base = link.removeprefix(OWN), ROOT
        if link.startswith(('http://', 'https://', 'mailto:')):
            continue
        name, _, title = link.partition('#')
        path = (base / name).resolve() if name else page
        if git_ignores(path):
            continue        # a large output file that git does not keep, for example the STEP files of the Mantis
        assert path.exists(), f'{page.name}: {link}'
        if title and path.suffix == '.md':
            assert title in anchors(path), f'{page.name}: {link}'


def git_ignores(path):
    return subprocess.run(['git', 'check-ignore', '-q', str(path)], cwd=ROOT, capture_output=True).returncode == 0


def test_the_index_names_each_page():
    text = (DOCS / 'index.md').read_text()
    missing = [p.name for p in DOCS.glob('*.md') if p.name != 'index.md' and f']({p.name})' not in text]
    assert not missing


def test_the_rubric_reference_names_each_table():
    code = (ROOT / 'grimoire/rubric/keys.blood').read_text()
    tables = re.findall(r'"(\w+)"', re.search(r'fn table_names.*?\[(.*?)\]\n', code, re.S)[1])
    text = (DOCS / 'rubric.md').read_text()
    assert len(tables) == 11
    assert not [t for t in tables if not re.search(rf'^## \[{t}', text, re.M)]


def test_the_rubric_reference_names_each_key():
    code = (ROOT / 'grimoire/rubric/keys.blood').read_text().split('\ntest "')[0]
    keys = set(re.findall(r'name: "(\w+)"|\("(\w+)", \.', code))
    keys = {a or b for a, b in keys}
    text = (DOCS / 'rubric.md').read_text()
    assert len(keys) > 60
    # the code has `jev` only to refuse it with a clear message
    assert not [k for k in sorted(keys - {'jev'}) if f'| `{k}` |' not in text]
