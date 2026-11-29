import json

import pytest
from badcad import cube

from partgrimoire import bom as bom_mod
from partgrimoire import config as cfg
from partgrimoire.assembly import Assembly


def make(box_project):
    c = cfg.load(box_project)
    a = Assembly().step('s')
    a.piece('block', cube(10, 10, 10))
    a.piece('lid', cube(10, 10, 1), step='s')
    for x in range(51):
        a.hardware('M2 screw', at=(x, 0, 0), solid=cube(1, 1, 1), step='s')
    a.hardware('spacer', at=(0, 0, 0), solid=cube(1, 1, 1))
    a.hardware('jig', at=(0, 0, 0), solid=cube(1, 1, 1), context=True)
    return bom_mod.build(a.resolve({}), c)


def test_lines_quantities_and_costs(box_project):
    b = make(box_project)
    by = {line.name: line for line in b.lines}
    assert [line.name for line in b.lines] == ['block', 'lid', 'M2 screw', 'spacer']
    assert by['block'].grams == pytest.approx(1.0)
    assert by['block'].cost == pytest.approx(0.01)
    assert by['lid'].cost == pytest.approx(1.25)
    assert by['M2 screw'].qty == 51 and by['M2 screw'].packs == 2
    assert by['M2 screw'].cost == pytest.approx(5.1)
    assert by['M2 screw'].used_in == ['s'] and by['block'].used_in == ['start']
    assert b.unpriced == ['spacer']
    assert b.total == pytest.approx(0.01 + 1.25 + 5.1)
    assert b.printed_grams == pytest.approx(1.1)


def test_files(box_project, tmp_path):
    b = make(box_project)
    b.write_json(tmp_path / 'b.json')
    b.write_csv(tmp_path / 'b.csv')
    data = json.loads((tmp_path / 'b.json').read_text())
    assert data['total'] == pytest.approx(6.36) and data['unpriced'] == ['spacer']
    rows = (tmp_path / 'b.csv').read_text().splitlines()
    assert rows[0].startswith('name,kind,qty') and 'M2 screw,hardware,51,s,0.10,5.10,50,2' in rows[3]
    md = b.markdown()
    assert '| **Total** |' in md and '$6.36' in md and '| spacer | hardware | 1 | start | — | — |' in md
