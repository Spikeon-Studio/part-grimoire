import json

import pytest

from partgrimoire import rubric as rubric_mod


def test_reads_the_fixture_rubric(chapter):
    r = rubric_mod.load(chapter)
    assert (r.name, r.version, r.engine) == ('test-box', '0.3', 'occt')
    assert r.each_aspect() == [{'size': 10}, {'size': 20}]
    assert r.aspect_tag({'size': 10}) == '--size-10'
    assert r.tincture('lid') == '#336699'
    assert r.tincture('shell') == rubric_mod.DEFAULT_TINCTURE
    assert r.prices['M2 screw'].unit == pytest.approx(0.1)
    assert r.reagent_kinds['M2 screw'] == {'kind': 'screw', 'd': 2, 'length': 6}
    assert 'lid' in r.prices and 'lid' not in r.reagent_kinds
    assert 'washer A' in r.reagent_kinds and 'washer A' not in r.prices
    assert r.rites['lid'].title == 'Close the box'
    assert r.manifest is False
    assert r.explode == 5 and r.sigil_size == 96


def test_json_rubric(chapter):
    (chapter / 'rubric.toml').unlink()
    (chapter / 'rubric.json').write_text(json.dumps({'chapter': {'name': 'j', 'version': '1', 'incantation': 'box.py'}}))
    r = rubric_mod.load(chapter)
    assert r.name == 'j' and r.each_aspect() == [{}] and r.printer == rubric_mod.DEFAULT_PRINTER


HEAD = '[chapter]\nname = "x"\nversion = "1"\nincantation = "box.py"\n'


@pytest.mark.parametrize('text, message', [
    ('[chapter]\nname = "x"\nincantation = "box.py"\n', '"version"'),
    ('[chapter]\nname = "x"\nversion = "1"\nincantation = "nope.py"\n', 'does not exist'),
    (HEAD + 'engine = "cgal"\n', 'engine'),
    (HEAD + '[aspects]\nsize = []\n', 'one or more'),
    (HEAD + '[reagents.a]\npack = 2\n', 'no "price"'),
    (HEAD + '[reagents.a]\nprice = 1\npack = 0\n', 'pack'),
    (HEAD + '[reagents]\na = 3\n', 'must be a table'),
    (HEAD + '[scrying]\ncamera = [1]\n', 'camera'),
    ('name = "x"\n', '[chapter]'),
    ('[chapter\n', 'rubric.toml'),
])
def test_bad_rubrics(chapter, text, message):
    (chapter / 'rubric.toml').write_text(text)
    with pytest.raises(rubric_mod.RubricError, match=message.replace('[', r'\[')):
        rubric_mod.load(chapter)


def test_no_rubric(tmp_path):
    with pytest.raises(rubric_mod.RubricError, match='no rubric.toml'):
        rubric_mod.load(tmp_path)
