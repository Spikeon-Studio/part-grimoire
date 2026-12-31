import json

import pytest

from partgrimoire import rubric as rubric_mod
from partgrimoire.rubric import ViewSpec


def test_reads_the_fixture_rubric(chapter):
    r = rubric_mod.load(chapter)
    assert (r.name, r.version, r.engine, r.title) == ('test-box', '0.3', 'occt', 'Test Box')
    assert r.each_aspect() == [{'size': 10}, {'size': 20}]
    assert r.aspect_tag({'size': 10}) == '--size-10'
    assert r.tincture('lid') == '#336699'
    assert r.tincture('shell') == rubric_mod.DEFAULT_TINCTURE
    assert r.prices['M2 screw'].unit == pytest.approx(0.1)
    assert r.reagent_kinds['M2 screw'] == {'kind': 'screw', 'd': 2, 'length': 6}
    assert 'lid' in r.prices and 'lid' not in r.reagent_kinds
    assert 'washer A' in r.reagent_kinds and 'washer A' not in r.prices
    assert r.rites['lid'].title == 'Close the box'
    assert r.manifestation['enabled'] is False and not r.wants('manifestation')
    assert r.scrying['explode'] == 5 and r.scrying['sigil_size'] == 96
    assert r.materia['density'] == 1.0


def test_defaults_fill_every_schema_key(chapter):
    r = rubric_mod.load(chapter)
    for table in ('materia', 'scrying', 'page', 'glyphs', 'manifestation'):
        assert set(getattr(r, table)) == set(rubric_mod.SCHEMA[table])
    assert r.page['outputs'] == list(rubric_mod.OUTPUTS)
    assert r.default_view() == ViewSpec((-50.0, 30.0), 1.0, None, 5.0)


def test_json_rubric(chapter):
    (chapter / 'rubric.toml').unlink()
    (chapter / 'rubric.json').write_text(json.dumps({'chapter': {'name': 'j', 'version': '1', 'incantation': 'box.py'}}))
    r = rubric_mod.load(chapter)
    assert r.name == 'j' and r.each_aspect() == [{}] and r.manifestation['printer'].startswith('Bambu Lab')


HEAD = '[chapter]\nname = "x"\nversion = "1"\nincantation = "box.py"\n'


@pytest.mark.parametrize('text, message', [
    ('[chapter]\nname = "x"\nincantation = "box.py"\n', 'needs "version"'),
    ('[chapter]\nname = "x"\nversion = "1"\nincantation = "nope.py"\n', 'does not exist'),
    (HEAD + 'engine = "cgal"\n', "engine must be one of 'occt', 'manifold'"),
    (HEAD + 'titel = "y"\n', 'unknown key "titel" (did you mean "title"?)'),
    (HEAD + '[scryng]\n', 'unknown table [scryng] (did you mean "scrying"?)'),
    (HEAD + '[scrying]\nsize = "big"\n', 'size must be a whole number'),
    (HEAD + '[scrying]\nzoom = true\n', 'zoom must be a number'),
    (HEAD + '[scrying]\ncamera = [1]\n', 'camera must be [azimuth, elevation]'),
    (HEAD + '[scrying]\nauto = "magic"\n', 'auto must be one of'),
    (HEAD + '[scrying]\nedge_color = "red"\n', 'edge_color must be a colour'),
    (HEAD + '[scrying.sigil]\ncenter = [1, 2]\n', 'center must be [x, y, z]'),
    (HEAD + '[scrying.talismans.lid]\nangle = 3\n', 'unknown key "angle"'),
    (HEAD + '[page]\noutputs = ["stl", "gif"]\n', "has 'gif'"),
    (HEAD + '[aspects]\nsize = []\n', 'one or more'),
    (HEAD + '[tinctures]\nlid = "blue"\n', 'must be a colour'),
    (HEAD + '[reagents.a]\npack = 2\n', 'no "price"'),
    (HEAD + '[reagents.a]\nprice = 1\npack = 0\n', 'pack must be 1 or more'),
    (HEAD + '[reagents.a]\nd = 3\n', 'no "kind"'),
    (HEAD + '[reagents]\na = 3\n', 'must be a table'),
    (HEAD + '[rites.a]\ncamera = "front"\n', 'camera must be'),
    (HEAD + '[manifestation]\nsettings = 3\n', 'settings must be a table'),
    (HEAD + '[rites.a]\ncautions = "Stop."\n', 'cautions must be a list of strings'),
    (HEAD + '[reagents.a]\nrow = "left"\n', 'row must be one of'),
    (HEAD + '[[manifestation.plates]]\nlid = [1]\n', '1 "lid" must be [x, y] or [x, y, turn]'),
    (HEAD + '[[manifestation.plates]]\nlid = [1, 2]\n[[manifestation.plates]]\nlid = [1, 2]\n', '"lid" two times'),
    (HEAD + '[manifestation]\nplates = 3\n', 'plates must be a list of tables'),
    (HEAD + '[guide]\nfacts = [["a"]]\n', 'facts must be a list of rows with 2 strings'),
    (HEAD + '[guide]\nchecks = [["a", "b"]]\n', 'checks must be a list of rows with 3 strings'),
    (HEAD + '[guide]\npaper = "a5"\n', 'paper must be one of'),
    (HEAD + '[[guide.pages]]\nplace = "end"\n', 'needs "title"'),
    (HEAD + '[[guide.pages]]\ntitle = "a"\n[[guide.pages.blocks]]\nfigur = "b"\n', 'did you mean "figure"?'),
    ('name = "x"\n', 'unknown table [name]'),
    ('[chapter\n', 'rubric.toml'),
])
def test_bad_rubrics(chapter, text, message):
    (chapter / 'rubric.toml').write_text(text)
    with pytest.raises(rubric_mod.RubricError) as e:
        rubric_mod.load(chapter)
    assert message in str(e.value)


def test_no_rubric(tmp_path):
    with pytest.raises(rubric_mod.RubricError, match='no rubric.toml'):
        rubric_mod.load(tmp_path)


def test_view_tables(chapter):
    (chapter / 'rubric.toml').write_text(HEAD + '''
[scrying.sigil]
camera = [10, 20]
zoom = 1.5
[scrying.unveiling]
explode = 30
[scrying.talismans.lid]
center = [1, 2, 3]
[rites.lid]
camera = [-90, 45]
explode = 7
[page]
outputs = ["stl", "text"]
[manifestation]
settings = { sparse_infill_density = "15%" }
''')
    r = rubric_mod.load(chapter)
    assert r.views[('sigil', None)] == ViewSpec((10.0, 20.0), 1.5)
    assert r.views[('unveiling', None)] == ViewSpec(explode=30.0)
    assert r.views[('talisman', 'lid')] == ViewSpec(center=(1.0, 2.0, 3.0))
    assert r.views[('rite', 'lid')] == ViewSpec((-90.0, 45.0), explode=7.0)
    assert r.wants('stl') and not r.wants('step')
    assert r.manifestation['settings'] == {'sparse_infill_density': '15%'}


def test_visions_round_trip_and_the_rubric_wins(chapter):
    views = {('sigil', None): ViewSpec((10.0, 20.0)), ('rite', 'lid'): ViewSpec((30.0, -40.0), 2.0),
             ('talisman', 'shell'): ViewSpec((5.0, 6.0), center=(1.0, 2.0, 3.0)), ('unveiling', None): ViewSpec()}
    rubric_mod.write_visions(chapter / 'visions.toml', views)
    r = rubric_mod.load(chapter)
    assert r.visions == {k: v for k, v in views.items() if not v.is_empty()}
    (chapter / 'rubric.toml').write_text((chapter / 'rubric.toml').read_text().replace(
        '[rites.lid]', '[rites.lid]\ncamera = [1, 2]'))
    r = rubric_mod.load(chapter)
    assert r.stored_view(('rite', 'lid')) == ViewSpec((1.0, 2.0), 2.0)
    assert r.stored_view(('sigil', None)) == ViewSpec((10.0, 20.0))
    assert r.stored_view(('talisman', 'lid')) == ViewSpec()


def test_bad_visions_file(chapter):
    (chapter / 'visions.toml').write_text('[mirror]\ncamera = [1, 2]\n')
    with pytest.raises(rubric_mod.RubricError, match=r'unknown table \[mirror\]'):
        rubric_mod.load(chapter)


def test_the_guide_is_off_without_its_table(chapter):
    r = rubric_mod.load(chapter)
    assert r.guide is None and not r.wants('guide') and not r.numbered
    file = chapter / 'rubric.toml'
    text = file.read_text()
    file.write_text(text + '\n[guide]\n')
    r = rubric_mod.load(chapter)
    assert r.wants('guide') and r.numbered and r.guide['paper'] == 'letter' and r.guide['pages'] == []
    file.write_text(text + '\n[guide]\nenabled = false\n[page]\nnumbers = true\n')
    r = rubric_mod.load(chapter)
    assert not r.wants('guide') and r.numbered


def test_the_guide_and_the_plates(chapter):
    file = chapter / 'rubric.toml'
    file.write_text(file.read_text() + '''
[[manifestation.plates]]
shell = [30, 40.5]
[[manifestation.plates]]
lid = [50, 60, 90]
[reagents.shell]
label = "Shell"
row = "top"
fastener = false
[guide]
facts = [["Size", "10 mm"]]
[[guide.pages]]
title = "Use"
[[guide.pages.blocks]]
figure = "front"
beside = true
''')
    r = rubric_mod.load(chapter)
    assert r.manifestation['plates'] == [{'shell': (30.0, 40.5, 0.0)}, {'lid': (50.0, 60.0, 90.0)}]
    assert r.part_words['shell'] == rubric_mod.PartWords('Shell', '', False, 'top')
    assert 'shell' not in r.reagent_kinds and r.guide['facts'] == [('Size', '10 mm')]
    assert r.guide['pages'] == [{'title': 'Use', 'place': 'end',
                                 'blocks': [{'figure': 'front', 'text': '', 'beside': True}]}]
