import io
import json

import numpy as np
import pytest
from PIL import Image

from partgrimoire import rubric as rubric_mod
from partgrimoire.oracle import Oracle, OracleError, parse_key, serve
from partgrimoire.rubric import RubricError


@pytest.fixture
def oracle(chapter):
    o = Oracle(chapter, renderer='soft')
    yield o
    o.close()


def test_parse_key_knows_the_four_kinds():
    assert parse_key('sigil') == ('sigil', None)
    assert parse_key('rite:lid') == ('rite', 'lid')
    assert parse_key('talisman:a:b') == ('talisman', 'a:b')
    with pytest.raises(OracleError):
        parse_key('rite')


def test_views_list_every_view_with_its_start_values(oracle):
    data = oracle.op_views({})
    keys = [v['key'] for v in data['views']]
    assert keys == ['sigil', 'talisman:shell', 'talisman:lid', 'rite:lid', 'unveiling']
    rite = data['views'][3]
    assert rite['explode'] == 5.0 and rite['explode_from'] == 'scrying'
    assert rite['camera_from'] == 'scrying'
    assert {i['name']: i['factor'] for i in rite['items']} == {'lid': 1.0, 'M2 screw': 2.0, 'washer A': 1.0}
    assert data['aspects'] == [{'size': '10'}, {'size': '20'}] and len(data['rules']) == 3


def test_render_of_a_rite_gives_an_id_map_of_the_moved_items(oracle):
    out = oracle.op_render({'key': 'rite:lid', 'camera': [-50, 30], 'explode': 5, 'size': 120})
    picture = Image.open(out['png'])
    ids = np.asarray(Image.open(out['ids']))
    assert picture.size == (out['width'], out['height']) == ids.shape[::-1]
    names = [g['name'] for g in out['groups']]
    assert names == ['shell', 'lid', 'M2 screw', 'washer A', 'phantom rod']
    assert [g['name'] for g in out['groups'] if g['moves']] == ['lid', 'M2 screw', 'washer A']
    assert set(np.unique(ids)) <= set(range(len(names) + 1)) and (ids == names.index('M2 screw') + 1).any()
    # The items move up (+z): on the picture, that is up (a negative y).
    assert out['groups'][names.index('M2 screw')]['vector'][1] < 0


def test_render_of_the_sigil_has_no_id_map(oracle):
    out = oracle.op_render({'key': 'sigil', 'camera': [0, 30], 'size': 96})
    assert out['ids'] is None and out['groups'] == []


def test_save_writes_the_camera_explode_and_changed_item_factors(oracle, chapter):
    out = oracle.op_save({'key': 'rite:lid', 'camera': [370, 120], 'explode': 7.25,
                          'items': {'M2 screw': 3.5, 'lid': 1.0}})
    text = (chapter / 'visions.toml').read_text()
    assert 'camera = [10, 89]' in text
    assert 'items = { "M2 screw" = 3.5 }' in text
    view = rubric_mod.load(chapter).visions[('rite', 'lid')]
    assert view.factors() == {'M2 screw': 3.5}
    assert out['overridden'] == [] and out['view']['explode_from'] == 'visions'
    # A factor back to its incantation value leaves visions.toml.
    oracle.op_save({'key': 'rite:lid', 'camera': [10, 89], 'explode': 7.25, 'items': {'M2 screw': 2.0}})
    assert 'items' not in (chapter / 'visions.toml').read_text()


def test_stored_item_factors_move_the_items_in_the_cast_scenes(chapter):
    from partgrimoire.cast import make_ritual, make_talismans, read_incantation, rite_factors
    (chapter / 'visions.toml').write_text('[rites."lid"]\nitems = { "M2 screw" = 4 }\n')
    rubric = rubric_mod.load(chapter)
    mod = read_incantation(rubric)
    aspect = rubric.each_aspect()[0]
    ritual = make_ritual(mod, rubric, make_talismans(mod, rubric, aspect), aspect)
    plain, = ritual.rite_scenes(lambda k: 5.0)
    stored, = ritual.rite_scenes(lambda k: 5.0, rite_factors(rubric))
    screw = next(i for i, o in enumerate(plain.objects) if o.label == 'M2 screw')
    lift = stored.objects[screw].solid.bounding_box()[5] - plain.objects[screw].solid.bounding_box()[5]
    assert lift == pytest.approx(10.0)


def test_a_negative_item_factor_is_an_error(chapter):
    (chapter / 'visions.toml').write_text('[rites."lid"]\nitems = { "M2 screw" = -1 }\n')
    with pytest.raises(RubricError, match='0 or more'):
        rubric_mod.load(chapter)


def test_serve_answers_one_line_for_each_request(chapter):
    requests = io.StringIO('{"id": 1, "op": "views"}\n{"id": 2, "op": "nothing"}\n')
    out = io.StringIO()
    assert serve(chapter, renderer='soft', stdin=requests, stdout=out) == 0
    lines = [json.loads(line) for line in out.getvalue().splitlines()]
    assert [(a['id'], a['ok']) for a in lines] == [(0, True), (1, True), (2, False)]
    assert 'unknown op' in lines[2]['error']


def test_edit_changes_the_rubric_and_keeps_its_comments(oracle, chapter):
    (chapter / 'rubric.toml').write_text('# my notes\n' + (chapter / 'rubric.toml').read_text())
    data = oracle.op_edit({'changes': [{'path': ['rites', 'lid', 'title'], 'value': 'Shut it'},
                                       {'path': ['reagents', 'washer A', 'price'], 'value': 2.0},
                                       {'path': ['chapter', 'author'], 'value': 'A. Maker'}]})
    text = (chapter / 'rubric.toml').read_text()
    assert text.startswith('# my notes\n') and 'author = "A. Maker"' in text
    assert data['rites'][0]['title'] == 'Shut it' and data['unpriced'] == []


def test_an_edit_that_breaks_the_rubric_puts_back_the_old_file(oracle, chapter):
    before = (chapter / 'rubric.toml').read_text()
    with pytest.raises(RubricError):
        oracle.op_edit({'changes': [{'path': ['reagents', 'M2 screw', 'pack'], 'value': 0}]})
    assert (chapter / 'rubric.toml').read_text() == before


def test_an_edit_can_change_only_the_known_keys(oracle):
    with pytest.raises(OracleError, match='cannot change'):
        oracle.op_edit({'changes': [{'path': ['chapter', 'incantation'], 'value': 'evil.py'}]})


def test_page_gives_the_page_text_with_the_new_words(oracle):
    oracle.op_edit({'changes': [{'path': ['chapter', 'description'], 'value': 'A new paragraph.'}]})
    page = oracle.op_page({})
    assert 'A new paragraph.' in page['text'] and page['cast'] is False and page['pictures'] == []


def test_a_new_step_shows_all_items_assembled_and_can_hide_and_move_them(oracle, chapter):
    added = oracle.op_add_rite({'after': 'start'})
    assert added['key'] == 'rite:step-1'
    rite = next(v for v in added['views'] if v['key'] == 'rite:step-1')
    assert rite['free'] and rite['label'] == 'Rite 1: Step 1'
    assert {i['name']: i['factor'] for i in rite['items']} == dict.fromkeys(
        ['shell', 'lid', 'M2 screw', 'washer A', 'phantom rod'], 0.0)
    out = oracle.op_render({'key': 'rite:step-1', 'camera': [-50, 30], 'explode': 5, 'size': 120,
                            'items': {'lid': 2}, 'hide': ['shell']})
    assert 'shell' not in [g['name'] for g in out['groups']]
    oracle.op_save({'key': 'rite:step-1', 'camera': [-50, 30], 'explode': 5, 'items': {'lid': 2}, 'hide': ['shell']})
    text = (chapter / 'rubric.toml').read_text()
    assert 'after = "start"' in text and 'hide = ["shell"]' in text
    scene = oracle.scene(('rite', 'step-1'))
    assert [o.label for o in scene.objects] == ['lid', 'M2 screw', 'M2 screw', 'washer A', 'phantom rod']
    assert scene.objects[0].solid.bounding_box()[2] == pytest.approx(10.0 + 10.0)  # lifted 2 × 5 mm
    oracle.op_remove_rite({'key': 'rite:step-1'})
    assert 'step-1' not in (chapter / 'rubric.toml').read_text()
    with pytest.raises(OracleError, match='only a rite that the glass added'):
        oracle.op_remove_rite({'key': 'rite:lid'})


def test_hide_in_a_rite_of_the_incantation_drops_the_items_from_its_scene(chapter):
    from partgrimoire.cast import make_ritual, make_talismans, read_incantation, rite_hidden
    text = (chapter / 'rubric.toml').read_text().replace('[rites.lid]\n', '[rites.lid]\nhide = ["shell"]\n')
    (chapter / 'rubric.toml').write_text(text)
    rubric = rubric_mod.load(chapter)
    mod = read_incantation(rubric)
    aspect = rubric.each_aspect()[0]
    ritual = make_ritual(mod, rubric, make_talismans(mod, rubric, aspect), aspect)
    scene, = ritual.rite_scenes(lambda k: 5.0, None, rite_hidden(rubric))
    assert 'shell' not in [o.label for o in scene.objects]
