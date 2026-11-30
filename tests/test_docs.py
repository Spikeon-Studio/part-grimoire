import re
import subprocess
from pathlib import Path

import pytest

from partgrimoire import reference, rubric

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
PAGES = sorted([ROOT / 'README.md', *DOCS.glob('*.md'), *ROOT.glob('examples/**/README.md')])


@pytest.mark.parametrize('name', sorted(reference.PAGES))
def test_generated_reference_pages_match_the_code(name):
    assert (DOCS / name).read_text() == reference.PAGES[name](), \
        f'docs/{name} is out of date: run python -m partgrimoire.reference'


def test_the_rubric_reference_names_every_key():
    text = (DOCS / 'rubric.md').read_text()
    for table, keys in rubric.SCHEMA.items():
        assert f'## [{table}]' in text
        for key in keys:
            assert f'| `{key}` |' in text


@pytest.mark.parametrize('page', PAGES, ids=lambda p: str(p.relative_to(ROOT)))
def test_relative_links_point_to_files(page):
    for target in re.findall(r'\]\(([^)]+)\)|src="([^"]+)"', page.read_text()):
        link = next(t for t in target if t)
        if link.startswith(('http://', 'https://', '#', 'mailto:')):
            continue
        path = (page.parent / link.split('#')[0]).resolve()
        if git_ignores(path):
            continue        # a large output file that git does not keep, for example the STEP files of the Mantis
        assert path.exists(), f'{page.name}: {link}'


def git_ignores(path):
    r = subprocess.run(['git', 'check-ignore', '-q', str(path)], cwd=ROOT, capture_output=True)
    return r.returncode == 0
