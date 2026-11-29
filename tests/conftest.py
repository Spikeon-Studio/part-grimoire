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


@pytest.fixture
def chapter(tmp_path):
    dest = tmp_path / 'box'
    shutil.copytree(FIXTURES / 'box-chapter', dest)
    return dest
