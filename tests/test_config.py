import json

import pytest

from partgrimoire import config as cfg


def test_loads_the_fixture(box_project):
    c = cfg.load(box_project)
    assert (c.name, c.version, c.engine) == ('test-box', '0.3', 'occt')
    assert c.variants() == [{'size': 10}, {'size': 20}]
    assert c.variant_tag({'size': 10}) == '--size-10'
    assert c.color('lid') == '#336699'
    assert c.color('shell') == cfg.DEFAULT_PIECE_COLOR
    assert c.prices['M2 screw'].unit == pytest.approx(0.1)
    assert c.steps['lid'].title == 'Close the box'
    assert c.print_enabled is False
    assert c.explode == 5


def test_json_config(box_project):
    (box_project / 'part.toml').unlink()
    (box_project / 'part.json').write_text(json.dumps({'part': {'name': 'j', 'version': '1', 'source': 'box.py'}}))
    c = cfg.load(box_project)
    assert c.name == 'j' and c.variants() == [{}] and c.printer == cfg.DEFAULT_PRINTER


@pytest.mark.parametrize('text, message', [
    ('[part]\nname = "x"\nsource = "box.py"\n', '"version"'),
    ('[part]\nname = "x"\nversion = "1"\nsource = "nope.py"\n', 'does not exist'),
    ('[part]\nname = "x"\nversion = "1"\nsource = "box.py"\nengine = "cgal"\n', 'engine'),
    ('[part]\nname = "x"\nversion = "1"\nsource = "box.py"\n[variants]\nsize = []\n', 'one or more'),
    ('[part]\nname = "x"\nversion = "1"\nsource = "box.py"\n[bom.a]\npack = 2\n', '"price"'),
    ('[part]\nname = "x"\nversion = "1"\nsource = "box.py"\n[bom.a]\nprice = 1\npack = 0\n', 'pack'),
    ('[part]\nname = "x"\nversion = "1"\nsource = "box.py"\n[views]\ncamera = [1]\n', 'camera'),
    ('name = "x"\n', '[part]'),
    ('[part\n', 'part.toml'),
])
def test_bad_configs(box_project, text, message):
    (box_project / 'part.toml').write_text(text)
    with pytest.raises(cfg.ConfigError, match=message.replace('[', r'\[')):
        cfg.load(box_project)


def test_no_config(tmp_path):
    with pytest.raises(cfg.ConfigError, match='no part.toml'):
        cfg.load(tmp_path)
