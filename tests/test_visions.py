import json
import stat

import pytest
from badcad import cube

from partgrimoire import rubric as rubric_mod
from partgrimoire import scrying, visions
from partgrimoire.ritual import Ritual
from partgrimoire.rubric import ViewSpec


def pocket_ritual():
    r = Ritual().rite('plug')
    block = cube(20, 20, 10) - cube(6, 6, 4).move(7, 7, -0.01)
    r.talisman('block', block, tincture='#888888')
    r.reagent('plug', at=(10, 10, 0), axis=(0, 0, -1), rite='plug', explode=1.0,
              solid=cube(5.5, 5.5, 3.9).move(-2.75, -2.75, -3.9), tincture='#ff0000')
    return r.resolve({})


def test_candidates():
    cams = visions.candidates((-50, 30))
    assert cams[0] == (-50, 30.0)
    assert len(cams) == len(set(cams)) == len(visions.AZ_STEPS) * len(visions.ELEVATIONS)
    assert all(el > 0 for _, el in visions.candidates((-50, 30), below=False))
    assert all(-180 <= az < 180 for az, _ in cams)


def test_fit_looks_from_below_into_a_pocket(few_cameras):
    scene, = pocket_ritual().rite_scenes(lambda key: 12.0)
    ranked = visions.fit(scene, (-50, 30), 0.06, 'soft')
    best_value, best_camera, detail = ranked[0]
    assert best_camera[1] < 0
    assert detail['min_visible'] > 0.9
    above = next(r for r in ranked if r[1] == (-50, 30.0))
    assert above[0] < best_value


def test_fit_prefers_the_base_camera_when_all_cameras_are_clear(few_cameras):
    r = Ritual()
    r.talisman('cube', cube(10, 10, 10))
    ranked = visions.fit(r.resolve({}).bound(), (-50, 30), 0.06, 'soft', below=False)
    assert ranked[0][1] == (-50, 30.0)


def test_resolve_order(chapter):
    rubric = rubric_mod.load(chapter)
    rubric.visions = {('rite', 'lid'): ViewSpec((1.0, 2.0)), ('sigil', None): ViewSpec(zoom=3.0)}
    rubric.views[('rite', 'lid')] = ViewSpec(center=(0.0, 0.0, 0.0))
    got = visions.resolve(rubric, ('rite', 'lid'), incantation_camera=(9, 9))
    assert got.stored and got.spec == ViewSpec((1.0, 2.0), 1.0, (0.0, 0.0, 0.0), 5.0)
    got = visions.resolve(rubric, ('talisman', 'shell'), incantation_camera=(9, 9))
    assert got.stored and got.camera == (9, 9)
    got = visions.resolve(rubric, ('sigil', None))
    assert not got.stored and got.spec == ViewSpec((-50.0, 30.0), 3.0, None, 5.0)


FAKE_JEV = '''#!/usr/bin/env python3
import json, sys
args = sys.argv[1:]
states = json.load(open(args[args.index("--states") + 1][1:]))
out = args[args.index("--out") + 1]
with open(out, "w") as f:
    for i, s in enumerate(states):
        good = 0.9 if i == 2 else 0.2
        f.write(json.dumps({"index": i, "answers": {k: {"noul": good} for k in ("objects", "destination", "lines")}}) + "\\n")
'''


def test_jev_chooses_among_the_best_cameras(chapter, tmp_path, monkeypatch):
    script = tmp_path / 'jev'
    script.write_text(FAKE_JEV)
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv('PART_GRIMOIRE_JEV', str(script))
    rubric = rubric_mod.load(chapter)
    scene, = pocket_ritual().rite_scenes(lambda key: 12.0)
    ranked = [(1.0, (0.0, 30.0), {}), (0.9, (45.0, 30.0), {}), (0.8, (90.0, 30.0), {}), (0.7, (135.0, 30.0), {})]
    logs = []
    got = visions.jev_choose(scene, ranked, rubric, 'Put in the plug.', 'soft', scrying.Style(supersample=1),
                             logs.append)
    assert got == (90.0, 30.0) and logs == ['  jev: view 3 of 4 (score 0.73)']


def test_no_jev_keeps_the_fit_camera(chapter, tmp_path, monkeypatch):
    monkeypatch.setenv('PART_GRIMOIRE_JEV', str(tmp_path / 'missing.py'))
    rubric = rubric_mod.load(chapter)
    scene, = pocket_ritual().rite_scenes(lambda key: 12.0)
    logs = []
    assert visions.jev_choose(scene, [(1.0, (0.0, 30.0), {})] * 2, rubric, 't', 'soft', scrying.Style(), logs.append) is None
    assert 'does not exist' in logs[0]
