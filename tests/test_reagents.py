import json

import pytest
from badcad import cube

from partgrimoire import reagents
from partgrimoire import rubric as rubric_mod
from partgrimoire.hardware import ReagentError
from partgrimoire.ritual import Ritual


def gather(chapter):
    r = Ritual().rite('s')
    r.talisman('block', cube(10, 10, 10))
    r.talisman('lid', cube(10, 10, 1), rite='s')
    for x in range(51):
        r.reagent('M2 screw', at=(x, 0, 0), solid=cube(1, 1, 1), rite='s')
    r.reagent('spacer', at=(0, 0, 0), solid=cube(1, 1, 1))
    r.reagent('jig', at=(0, 0, 0), solid=cube(1, 1, 1), phantom=True)
    return reagents.gather(r.resolve({}), rubric_mod.load(chapter))


def test_lines_quantities_and_costs(chapter):
    needed = gather(chapter)
    by = {line.name: line for line in needed.lines}
    assert [line.name for line in needed.lines] == ['block', 'lid', 'M2 screw', 'spacer']
    assert by['block'].kind == 'talisman' and by['spacer'].kind == 'reagent'
    assert by['block'].grams == pytest.approx(1.0)
    assert by['block'].cost == pytest.approx(0.01)
    assert by['lid'].cost == pytest.approx(1.25)
    assert by['M2 screw'].qty == 51 and by['M2 screw'].packs == 2
    assert by['M2 screw'].cost == pytest.approx(5.1)
    assert by['M2 screw'].used_in == ['s'] and by['block'].used_in == ['start']
    assert needed.unpriced == ['spacer']
    assert needed.total == pytest.approx(0.01 + 1.25 + 5.1)
    assert needed.talisman_grams == pytest.approx(1.1)


def test_files(chapter, tmp_path):
    needed = gather(chapter)
    needed.write_json(tmp_path / 'r.json')
    needed.write_csv(tmp_path / 'r.csv')
    data = json.loads((tmp_path / 'r.json').read_text())
    assert data['total'] == pytest.approx(6.36) and data['unpriced'] == ['spacer']
    rows = (tmp_path / 'r.csv').read_text().splitlines()
    assert rows[0].startswith('name,kind,qty') and 'M2 screw,hardware,51,s,0.10,5.10,50,2' in rows[3]
    md = needed.markdown()
    assert '| **Total** |' in md and '$6.36' in md and '| spacer | hardware | 1 | start | — | — |' in md


def numbered(chapter, more=''):
    file = chapter / 'rubric.toml'
    file.write_text(file.read_text() + '\n[page]\nnumbers = true\n' + more)
    return gather(chapter)


def test_the_numbers_follow_the_rites_and_a_fastener_gets_a_letter(chapter, tmp_path):
    assert not gather(chapter).numbered and 'number' not in gather(chapter).rows()[0]
    needed = numbered(chapter)
    assert {line.name: line.number for line in needed.lines} == {'block': '1', 'spacer': '2', 'lid': '3', 'M2 screw': 'A'}
    assert needed.rows()[0]['number'] == '1'
    needed.write_csv(tmp_path / 'r.csv')
    rows = (tmp_path / 'r.csv').read_text().splitlines()
    assert rows[0].endswith(',url,number') and rows[1].endswith(',1')
    table = needed.markdown().splitlines()
    assert table[0].startswith('| No. | Item |') and '| A | M2 screw |' in needed.markdown()
    assert len({line.count('|') for line in table}) == 1


def test_items_that_are_the_same_have_one_number(chapter):
    more = '[reagents.block]\nsame_as = "lid"\n[reagents.spacer]\nfastener = true\n'
    needed = numbered(chapter, more)
    assert {line.name: line.number for line in needed.lines} == {'block': '1', 'spacer': 'A', 'lid': '1', 'M2 screw': 'B'}


@pytest.mark.parametrize('more', ['[reagents.block]\nsame_as = "nope"\n', '[reagents.block]\nsame_as = "spacer"\n',
                                  '[reagents.block]\nsame_as = "block"\n'])
def test_same_as_needs_an_item_of_the_same_type(chapter, more):
    with pytest.raises(ReagentError, match='same_as'):
        numbered(chapter, more)


def test_letters_after_z():
    assert [reagents._letters(n) for n in (0, 25, 26, 27, 701, 702)] == ['A', 'Z', 'AA', 'AB', 'ZZ', 'AAA']
