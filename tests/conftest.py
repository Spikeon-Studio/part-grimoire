import shutil
from pathlib import Path

import pytest
from badcad import set_engine

FIXTURES = Path(__file__).parent / 'fixtures'


@pytest.fixture(autouse=True)
def manifold_engine():
    set_engine('manifold')
    yield
    set_engine('manifold')


@pytest.fixture(autouse=True)
def no_browser(monkeypatch):
    """A test must not start a browser for the PDF file of a guide."""
    monkeypatch.setenv('PART_GRIMOIRE_BROWSER', 'none')


@pytest.fixture
def few_cameras(monkeypatch):
    from partgrimoire import visions
    monkeypatch.setattr(visions, 'AZ_STEPS', (0, 90, 180))
    monkeypatch.setattr(visions, 'ELEVATIONS', (30, -40))


@pytest.fixture
def chapter(tmp_path):
    dest = tmp_path / 'box'
    shutil.copytree(FIXTURES / 'box-chapter', dest)
    return dest
