"""The interface plugins: STEP remix files, the registry, the TOML plugins, and the Multiboard interfaces."""
from pathlib import Path

import numpy as np
import pytest
from badcad import cube, set_engine

from partgrimoire import exports, interfaces
from partgrimoire.interfaces import Interface, InterfaceError, MissingFile, Remix


@pytest.fixture(autouse=True)
def clean_registry(monkeypatch, tmp_path):
    monkeypatch.setattr(interfaces, '_REGISTRY', dict(interfaces._REGISTRY))
    monkeypatch.setattr(interfaces, '_LOADED', set())
    monkeypatch.setenv(interfaces.ENV, str(tmp_path / 'remix'))


def write_step(path, solid):
    """Write a STEP file with the occt engine. `solid` is a function that makes the shape."""
    set_engine('occt')
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        exports.step(solid(), path)
    finally:
        set_engine('manifold')
    return path


def tab():
    """A positive with one slot: 10 x 10 mm at the origin, 2 mm high."""
    return cube(10, 10, 2).move(-5, -5, 0)


def channel():
    """A negative with four slots, 25 mm apart, along -y from the origin. 2 mm deep."""
    return cube(10, 90, 2.1).move(-5, -85, -0.1)


def bounds(solid):
    return np.round(np.asarray(solid.bounding_box(), float), 2).tolist()


@pytest.fixture
def library(tmp_path):
    root = tmp_path / 'remix'
    write_step(root / 'test' / 'Tab.step', tab)
    write_step(root / 'test' / 'Channel.step', channel)
    return root


@pytest.fixture
def plug(library):
    return interfaces.register(Interface('test.plug', 'test', positive='Tab.step',
                                         negative=Remix('Channel.step', slots=4, grow='trim')))


def test_the_library_comes_from_the_environment(tmp_path):
    assert interfaces.library() == tmp_path / 'remix'


def test_repeat_adds_one_copy_for_each_slot(plug):
    assert bounds(plug.shape('positive')) == [-5, -5, 0, 5, 5, 2]
    assert bounds(plug.shape('positive', slots=3)) == [-5, -55, 0, 5, 5, 2]


def test_trim_keeps_the_slots_and_the_run(plug):
    assert bounds(plug.shape('negative', slots=2)) == [-5, -37.5, -0.1, 5, 5, 2]
    assert bounds(plug.shape('negative', slots=2, run=10)) == [-5, -47.5, -0.1, 5, 5, 2]
    with pytest.raises(InterfaceError, match='at most 4'):
        plug.shape('negative', slots=5)
    with pytest.raises(InterfaceError, match='run needs grow'):
        plug.shape('positive', slots=2, run=5)


def test_place_turns_the_file_frame_into_the_part(plug):
    # the part is at x > 0, its back face is x = 0, and the mate slides out along +z
    cut = plug.solid('negative', at=(0, 0, 50), face=(-1, 0, 0), up=(0, 0, 1), slots=2)
    assert bounds(cut) == [-0.1, -5, 12.5, 2, 5, 55]
    tab_ = plug.solid('positive', at=(0, 0, 50), face=(-1, 0, 0), up=(0, 0, 1))
    assert bounds(tab_) == [-2, -5, 45, 0, 5, 55]
    with pytest.raises(InterfaceError, match='not perpendicular'):
        plug.solid('negative', face=(1, 0, 0), up=(1, 1, 0))


def test_add_and_cut_change_the_body(plug):
    body = cube(20, 20, 80)
    assert plug.cut(body, at=(0, 10, 70), face=(-1, 0, 0), up=(0, 0, 1), slots=2).volume() < body.volume()
    assert plug.add(body, at=(0, 10, 70), face=(-1, 0, 0), up=(0, 0, 1)).volume() > body.volume()


def test_a_missing_file_says_where_to_download_it(tmp_path):
    iface = interfaces.register(Interface('test.gone', 'gone', negative='Gone.step',
                                          source='https://example.com/gone', package='Gone pack'))
    assert iface.missing() == [tmp_path / 'remix' / 'gone' / 'Gone.step']
    with pytest.raises(MissingFile, match='Download "Gone pack" from https://example.com/gone'):
        iface.shape('negative')


def test_register_does_not_replace_by_accident(plug):
    with pytest.raises(InterfaceError, match='exists'):
        interfaces.register(Interface('test.plug', 'test', positive='Other.step'))
    interfaces.register(Interface('test.plug', 'test', positive='Other.step'), replace=True)
    assert interfaces.get('test.plug').positive.file == 'Other.step'


def test_bad_definitions_are_errors():
    with pytest.raises(InterfaceError, match='positive file, a negative file'):
        Interface('x.none', 'x')
    with pytest.raises(InterfaceError, match='grow'):
        Interface('x.grow', 'x', positive=Remix('a.step', grow='stretch'))
    with pytest.raises(InterfaceError, match='perpendicular'):
        Interface('x.up', 'x', positive='a.step', up=(0, 0, 1))


def test_a_toml_file_in_the_library_is_a_plugin(library):
    (library / 'test' / 'interfaces.toml').write_text(
        '[latch]\n'
        'title = "Test latch"\n'
        'positive = "Tab.step"\n'
        'pitch = 20\n'
        'source = "https://example.com/latch"\n'
        '\n'
        '[latch.negative]\n'
        'file = "Channel.step"\n'
        'slots = 4\n'
        'grow = "trim"\n')
    latch = interfaces.get('test.latch')
    assert latch.title == 'Test latch' and latch.pitch == 20
    assert latch.negative == Remix('Channel.step', 4, 'trim', (0.0, 0.0, -1.0))
    assert bounds(latch.shape('positive', slots=2)) == [-5, -25, 0, 5, 5, 2]
    assert 'test.latch' in [i.name for i in interfaces.all_interfaces()]


def test_a_bad_toml_table_names_the_file(library):
    (library / 'test' / 'interfaces.toml').write_text('[latch]\npositive = "Tab.step"\ncolour = "red"\n')
    with pytest.raises(InterfaceError, match=r'interfaces.toml: \[latch\]'):
        interfaces.get('test.latch')


def test_get_names_the_interfaces_that_exist():
    with pytest.raises(InterfaceError, match='multiboard.lite_rail'):
        interfaces.get('nope')


def test_the_multiboard_interfaces_are_built_in():
    rail = interfaces.get('multiboard.lite_rail')
    assert rail.pitch == 25 and rail.negative.slots == 10 and rail.negative.grow == 'trim'
    assert rail.source.startswith('https://thangs.com/')
    assert interfaces.get('multiboard.rail').positive.file == 'Rail - Positive.step'


MULTIBOARD = Path.home() / '.local' / 'share' / 'part-grimoire' / 'remix'


@pytest.mark.skipif(not (MULTIBOARD / 'multiboard' / 'Lite Rail - Negative.step').is_file(),
                    reason='the Multiboard remix files are not downloaded')
def test_the_real_multiboard_lite_rail(monkeypatch):
    monkeypatch.setenv(interfaces.ENV, str(MULTIBOARD))
    rail = interfaces.get('multiboard.lite_rail')
    assert bounds(rail.shape('negative', slots=3)) == [-9.3, -62.5, -0.1, 9.3, 8.5, 2.2]
    assert bounds(rail.shape('positive', slots=3)) == [-7.6, -58.0, -0.0, 7.6, 8.0, 2.0]
