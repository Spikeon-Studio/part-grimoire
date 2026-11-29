import json

import anyio
import pytest

pytest.importorskip('mcp')

from mcp import Client  # noqa: E402

from partgrimoire import cli  # noqa: E402
from partgrimoire.mcp import server  # noqa: E402


def call(name, **arguments):
    async def go():
        async with Client(server) as client:
            return await client.call_tool(name, arguments)
    return anyio.run(go)


def data(result):
    assert not result.is_error, text_of(result)
    return result.structured_content or json.loads(text_of(result)[0])


def text_of(result):
    return [c.text for c in result.content if c.type == 'text']


def test_the_server_has_the_tools_of_the_cli_and_two_more():
    async def go():
        async with Client(server) as client:
            return await client.list_tools()
    names = {t.name for t in anyio.run(go).tools}
    assert names == {'augur', 'inscribe', 'scry', 'cast', 'divine', 'read_page', 'view', 'lore'}


def test_scry_gives_the_talismans_rites_and_cost_of_each_aspect(chapter):
    seen = data(call('scry', chapter=str(chapter)))
    assert [a['tag'] for a in seen['aspects']] == ['--size-10', '--size-20']
    first = seen['aspects'][0]
    assert {t['name'] for t in first['talismans']} == {'shell', 'lid'}
    assert first['rites'][0]['key'] == 'lid' and first['unpriced'] == ['washer A']


def test_cast_gives_a_summary_and_a_sigil_then_read_page_and_view_read_the_page(chapter):
    result = call('cast', chapter=str(chapter), aspects={'size': '10'}, manifest=False, renderer='soft')
    assert not result.is_error, text_of(result)
    summary = json.loads(text_of(result)[0])
    [page] = summary['pages']
    assert page['page'].endswith('test-box--size-10') and page['warnings'] == []
    assert page['spell'].endswith('test-box--size-10.spell.zip')
    assert set(page['pictures']) == {'sigil', 'unveiling', 'talisman:shell', 'talisman:lid', 'rite:lid'}
    images = [c for c in result.content if c.type == 'image']
    assert len(images) == 1 and images[0].mime_type == 'image/png'

    read = data(call('read_page', page=str(chapter), parts=['colophon', 'reagents', 'files']))
    [entry] = read['pages']
    assert 'files' not in entry['colophon'] and entry['colophon']['aspect'] == {'size': 10}
    assert entry['reagents']['unpriced'] == ['washer A']
    assert 'illuminations/rites/01-lid.png' in entry['files']

    seen = call('view', page=page['page'], picture='rite:lid', max_px=64)
    assert text_of(seen)[0].endswith('illuminations/rites/01-lid.png')
    assert [c.type for c in seen.content] == ['text', 'image']

    missing = call('view', page=page['page'], picture='rite:nothing')
    assert missing.is_error and 'rite:lid' in text_of(missing)[0]


def test_view_and_read_page_refuse_a_chapter_with_no_pages(chapter):
    result = call('view', page=str(chapter))
    assert result.is_error and 'cast the chapter first' in text_of(result)[0]


def test_inscribe_makes_a_chapter_and_refuses_a_folder_that_is_not_empty(tmp_path):
    result = data(call('inscribe', folder=str(tmp_path / 'my-box')))
    assert result['rubric'].endswith('my-box/rubric.toml') and result['incantation'].endswith('my-box/my-box.py')
    again = call('inscribe', folder=str(tmp_path / 'my-box'))
    assert again.is_error and 'is not empty' in text_of(again)[0]


def test_the_cli_prints_scry_and_inscribe_as_before(chapter, tmp_path, capsys):
    assert cli.main(['scry', str(chapter)]) == 1
    out = capsys.readouterr().out
    assert 'aspect --size-10' in out and 'talisman shell: ' in out and 'no price in [reagents]: washer A' in out
    cli.main(['inscribe', str(tmp_path / 'part')])
    assert f'inscribed {tmp_path}/part/rubric.toml and {tmp_path}/part/part.py' in capsys.readouterr().out
