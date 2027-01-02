"""Tests for scripts/check_slicers.py. They do not start a slicer."""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('check_slicers', ROOT / 'scripts/check_slicers.py')
check_slicers = importlib.util.module_from_spec(spec)
sys.modules['check_slicers'] = check_slicers
spec.loader.exec_module(check_slicers)

TREE = '''
  Root window id: 0x50e (the root window) (has no name)
     4 children:
     0x2005ad "Setup Wizard": ("bambu-studio" "BambuStudio")  820x660+390+170  +390+170
     0x200030 "* demo": ("bambu-studio" "BambuStudio")  1200x800+200+100  +200+100
        0x2000db "a part of the window": ()  689x729+511+71  +711+171
     0x200031 (has no name): ("bambu-studio" "BambuStudio")  10x10+0+0  +0+0
     0x200027 "bambu-studio": ("bambu-studio" "BambuStudio")  200x200+0+0  +0+0
'''


def test_the_name_of_a_badge_file_has_no_spaces():
    assert check_slicers.slug('Bambu Lab A1 mini 0.4 nozzle') == 'bambu-lab-a1-mini'


def test_the_titles_are_those_of_the_windows_of_the_slicer():
    assert check_slicers.titles_of(TREE) == ['Setup Wizard', '* demo']


@pytest.mark.parametrize('title', ['demo', '* demo', 'demo（Personal Mode）'])
def test_a_window_with_the_name_of_the_project_is_open(title):
    assert check_slicers.window_error([title], 'demo') == ''


def test_a_dialog_is_an_error():
    assert check_slicers.window_error(['demo', 'Warning'], 'demo') == 'the slicer shows a dialog: Warning'


def test_no_window_is_an_error():
    assert check_slicers.window_error([], 'demo') == 'the slicer did not open the project'


def test_the_selected_profile_is_the_first_one_with_the_preferred_name():
    assert check_slicers.select(['Generic PLA', 'Bambu PLA Basic @A', 'Bambu PLA Basic @B'], ['Bambu PLA', 'Generic']) == 'Bambu PLA Basic @A'


def test_without_a_preferred_name_the_selected_profile_is_the_first_one():
    assert check_slicers.select(['', 'PETG', 'ABS'], ['PLA']) == 'PETG'


@pytest.fixture
def folders(tmp_path):
    for name in ('results/results-bambu', 'badges'):
        (tmp_path / name).mkdir(parents=True)
    return tmp_path / 'results', tmp_path / 'badges'


def test_a_new_result_replaces_the_badge(folders):
    results, badges = folders
    check_slicers.write_json(badges / 'a.json', check_slicers.badge('Slicer 1', 'passing', 'brightgreen'))
    check_slicers.write_json(results / 'results-bambu/a.json', check_slicers.badge('Slicer 2', 'failing', 'red'))
    check_slicers.update_badges(results, badges)
    assert json.loads((badges / 'a.json').read_text()) == check_slicers.badge('Slicer 2', 'failing', 'red')


def test_a_badge_without_a_new_result_does_not_keep_the_old_result(folders):
    results, badges = folders
    check_slicers.write_json(badges / 'a.json', check_slicers.badge('Slicer 1', 'passing', 'brightgreen'))
    check_slicers.update_badges(results, badges)
    assert json.loads((badges / 'a.json').read_text())['message'] == 'no result'


def test_a_slicer_with_fewer_printers_has_empty_cells():
    last = check_slicers.table({'bambu': ['A 0.4 nozzle', 'B 0.4 nozzle'], 'anycubic': ['C 0.4 nozzle']}).split('\n')[-1]
    assert last.startswith('| B |') and last.endswith('|  |  |')


def test_the_new_table_replaces_the_old_table():
    text = f'a\n{check_slicers.START}\nold\n{check_slicers.END}\nb\n'
    assert check_slicers.with_table(text, 'new') == f'a\n{check_slicers.START}\n\nnew\n\n{check_slicers.END}\nb\n'


def test_each_badge_in_the_readme_is_the_badge_of_its_printer():
    table = check_slicers.README.read_text().split(check_slicers.START)[1].split(check_slicers.END)[0]
    badges = re.findall(r'\| ([^|]+) \| \[!\[([^]]+)\]\(\S+/badges/([a-z0-9-]+)\.json\)\]', table)
    assert badges and all(name == text and check_slicers.slug(name) == file for name, text, file in badges)
