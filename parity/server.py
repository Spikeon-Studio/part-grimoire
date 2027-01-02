"""Send the same requests to the Python MCP server and to the Blood MCP server, and compare the answers. Then use the
MCP client of the Python package `mcp` with the Blood server.

    python parity/server.py <folder of the Python chapter> <folder of the Blood chapter>

The two folders must be copies of the demo chapter, or of the chapter `cables`, because the requests cast them. The
chapter `cables` has a guide, wires, and figures."""
import base64
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import anyio
import numpy as np
from mcp import Client, StdioServerParameters

from checks import Checks
from pictures import PIXELS, SPOT, TEXT_PIXELS, TEXT_SPOT, picture_difference

ROOT = Path(__file__).resolve().parents[1]
VIEWER = 'ui://part-grimoire/page.html'
# the tools whose text names Python in the Python version
OTHER_TEXT = {'inscribe', 'cast'}
# The Blood package `mcp` gives these answers, not the program. The Python package gives other texts for the same errors:
# for an unknown tool, Python gives a tool result with an error, and Blood gives the error of the protocol.
PROTOCOL = {
    'nothing': {'code': -32601, 'message': 'Method not found: nothing'},
    'tools/call nothing': {'code': -32602, 'message': 'unknown tool: nothing'},
}


def call(tool, **arguments):
    return {'method': 'tools/call', 'params': {'name': tool, 'arguments': arguments}}


def guide_requests(chapter):
    page = f'{chapter}/pages/cables'
    return [
        {'method': 'initialize', 'params': {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}}},
        call('cast', chapter=chapter, manifest=False), call('show_page', page=chapter), call('read_page', page=page, parts=['readme', 'files', 'colophon']),
        *(call('view', page=page, picture=p, max_px=900) for p in ('numbered', 'wiring:board-wires', 'figure:cut', 'figure:front', 'rite:close')),
        *(call('view', page=page, picture=p) for p in ('wiring:board', 'figure:x', 'numbered:x', 'figure:')), call('page_picture', page=page, picture='numbered'),
    ]


def requests(chapter):
    if chapter.endswith('/cables'):
        return guide_requests(chapter)
    page = f'{chapter}/pages/demo'
    return [
        {'method': 'initialize', 'params': {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}}},
        {'method': 'ping'}, {'method': 'tools/list'}, {'method': 'resources/list'}, {'method': 'resources/templates/list'}, {'method': 'prompts/list'},
        {'method': 'resources/read', 'params': {'uri': VIEWER}}, {'method': 'resources/read', 'params': {'uri': 'ui://x'}}, {'method': 'nothing'},
        call('scry', chapter=chapter), call('view', page=chapter), call('cast', chapter=chapter, manifest=False), call('cast', chapter=chapter, manifest='false', sigil_px=100),
        call('read_page', page=chapter), call('read_page', page=page, parts=['readme', 'files']), call('read_page', page=page, parts=['a']),
        call('view', page=page), call('view', page=f'{chapter}/rubric.toml', picture='rite:screws', max_px=200), call('view', page=page, picture='talisman:cap', max_px=300),
        call('view', page=page, picture='unveiling'), call('view', page=page, picture='rite:x'), call('view', page=page, picture='x'), call('view', page='/none'),
        call('show_page', page=chapter), call('page_picture', page=page, picture='sigil'), call('page_mesh', page=page),
        call('divine', chapter=chapter), call('divine', chapter=chapter, all=True), call('lore', kind='machine'), call('lore', kind='process', printer='Bambu Lab P1S 0.4 nozzle'),
        call('lore', kind='x'), call('inscribe', folder=chapter), call('inscribe', folder=f'{chapter}-new', name='my-box'), call('scry', chapter=f'{chapter}-new'),
        call('cast', chapter='/none'), call('cast', chapter=chapter, aspects={'size': '3'}), call('nothing'),
        call('view'), call('view', page=page, max_px='x'), call('read_page', page=page, parts='readme'), call('cast', chapter=chapter, aspects={'a': 1}), call('augur'),
    ]


class Server:
    def __init__(self, command, chapter):
        self.chapter = str(chapter)
        self.log = open(f'{chapter}.log', 'w')
        self.program = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log, text=True)

    def ask(self, number, request):
        self.program.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': number, **request}) + '\n')
        self.program.stdin.flush()
        answer = json.loads(self.program.stdout.readline())
        assert answer['id'] == number, answer
        if request['method'] == 'initialize':
            self.program.stdin.write('{"jsonrpc": "2.0", "method": "notifications/initialized"}\n')
        # Python writes `Numbered: ` with an empty name
        text = json.dumps(answer.get('result', answer.get('error'))).replace('"Numbered: "', '"Unveiling with numbers"')
        return json.loads(text.replace(self.chapter, '<chapter>'))

    def stop(self):
        self.program.stdin.close()
        return self.program.wait(20)


def plain(text):
    """A text with no names of the Python version."""
    text = re.sub(r'^(Error executing tool \w+: )\w+Error: ', r'\1', text)
    text = re.sub(r'Build hash: `[^`]*`', 'Build hash', text)
    return text.replace('no aspect matches {\'size\': \'3\'}', 'no aspect agrees with size=3').replace('.py', '.blood').replace('rubric.toml or rubric.json', 'rubric.toml')


def data_of(text):
    """The JSON data in a text, without the values that must be different."""
    try:
        data = json.loads(plain(text))
    except ValueError:
        return plain(text)
    if not isinstance(data, dict):
        return data
    data.pop('log', None)
    for page in data.get('pages', []):
        for key in ('build_hash', 'part-grimoire', 'renderer'):
            page.get('colophon', {}).pop(key, None)
    return data


def compare_picture(checks, name, want, got, has_text=False):
    with TemporaryDirectory() as folder:
        files = [Path(folder, f'{n}.png') for n in 'ab']
        for file, data in zip(files, (got, want)):
            file.write_bytes(base64.b64decode(data))
        part, spot = picture_difference(*files)
    limits = (TEXT_PIXELS, TEXT_SPOT) if has_text else (PIXELS, SPOT)
    checks.check(f'{name}: picture', part <= limits[0] and spot <= limits[1], f'{part:.2%} of the pixels are different, {spot} in one spot')


def size_of(mesh):
    """The limits and the volume of a mesh."""
    v = np.frombuffer(base64.b64decode(mesh['vertices']), '<f4').reshape(-1, 3).astype(float)
    a, b, c = v[np.frombuffer(base64.b64decode(mesh['triangles']), '<u4').reshape(-1, 3)].transpose(1, 0, 2)
    return [*v.min(0), *v.max(0), np.einsum('ij,ij->', a, np.cross(b, c)) / 6]


def difference(a, b, path=''):
    """The first difference between two JSON values. Two numbers can have a small difference."""
    if isinstance(a, dict) and isinstance(b, dict):
        if a.keys() != b.keys():
            return f'{path}: the names {sorted(a.keys() ^ b.keys())}'
        return next((d for k in a if (d := difference(a[k], b[k], f'{path}.{k}'))), '')
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return f'{path}: {len(b)} items, not {len(a)}'
        return next((d for i in range(len(a)) if (d := difference(a[i], b[i], f'{path}[{i}]'))), '')
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return '' if abs(a - b) <= 0.02 + abs(a) * 0.002 else f'{path}: {b}, not {a}'
    return '' if a == b else f'{path}: {b!r}, not {a!r}'


def compare_call(checks, name, tool, want, got, has_text):
    # a result with no `isError` is the same as `false`, and an answer with no `content` is an error of the protocol
    shown = got.get('isError', False if 'content' in got else got)
    checks.check(f'{name}: error', want['isError'] == shown, shown)
    texts = [[c['text'] for c in r['content'] if c['type'] == 'text'] for r in (want, got)]
    if tool == 'augur':
        rows = [json.loads(t[0])['rows'] for t in texts]
        for r in rows:
            r[:] = [x for x in r if 'familiar' in x['what']]
        checks.check(f'{name}: the slicers', rows[0] == rows[1], f'{len(rows[1])} rows')
        return
    if 'validation error' in ''.join(texts[0]):
        checks.check(f'{name}: text', len(texts[1]) == 1, texts[1][0])
        return
    wrong = next((d for a, b in zip(*texts) if (d := difference(data_of(a), data_of(b)))), '') or ('' if len(texts[0]) == len(texts[1]) else 'the number of texts')
    checks.check(f'{name}: text', not wrong, wrong or f'{sum(map(len, texts[1]))} characters')
    pictures = [[c['data'] for c in r['content'] if c['type'] == 'image'] for r in (want, got)]
    checks.check(f'{name}: pictures', len(pictures[0]) == len(pictures[1]), len(pictures[1]))
    for a, b in zip(*pictures):
        compare_picture(checks, name, a, b, has_text)
    data = [r.get('structuredContent', {}) for r in (want, got)]
    if tool == 'page_picture':
        compare_picture(checks, name, *[d.pop('png') for d in data], has_text)
    for a, b in zip(*[d.get('objects', []) for d in data]):
        sizes = [size_of(o) for o in (a, b)]
        checks.check(f'{name}: {a["name"]}', np.allclose(*sizes, atol=0.02, rtol=0.002), f'volume {sizes[1][6]:.1f}')
        for o in (a, b):
            del o['vertices'], o['triangles']
    wrong = difference(*data)
    checks.check(f'{name}: data', not wrong, wrong or f'{len(json.dumps(data[1]))} characters')


def compare_tools(checks, want, got):
    texts = [{t['name']: ' '.join(t.pop('description').split()) for t in r['tools']} for r in (want, got)]
    checks.check('tools/list', want == got, f'{len(got["tools"])} tools')
    other = {n for n in texts[0] if texts[0][n] != texts[1].get(n)}
    checks.check('tools/list: texts', other == OTHER_TEXT, f'different: {", ".join(sorted(other))}')


def compare(checks, python, blood):
    for n, (a, b) in enumerate(zip(requests(python.chapter), requests(blood.chapter)), 1):
        want, got = python.ask(n, a), blood.ask(n, b)
        name = f'{n} {a["method"]}'
        own = PROTOCOL.get(' '.join([a['method'], *([a['params']['name']] if a['method'] == 'tools/call' else [])]))
        if own:
            checks.check(f'{name}: the error of the protocol', ('code' in want or want['isError']) and got == own, got)
            continue
        if a['method'] == 'tools/call':
            shown = a['params']['arguments'].get('picture', '')
            has_text = shown.partition(':')[0] in ('numbered', 'wiring', 'figure')
            compare_call(checks, f'{n} {a["params"]["name"]} {shown}'.strip(), a['params']['name'], want, got, has_text)
        elif a['method'] == 'tools/list':
            compare_tools(checks, want, got)
        else:
            if a['method'] == 'initialize':
                for r in (want, got):
                    del r['serverInfo']['version']
                    # a capability that is not in the answer is the same as `false`
                    r['capabilities'] = {k: {n: v for n, v in c.items() if v is not False} for k, c in r['capabilities'].items()}
                    r['instructions'] = r['instructions'].replace('a Python file of badcad\ncode', 'a Blood file of badbloodcad\ncode')
            wrong = difference(want, got)
            checks.check(name, not wrong, wrong)


async def use_client(checks, command, chapter):
    """The client of the package `mcp` reads each answer, and refuses an answer with a wrong form."""
    async with Client(StdioServerParameters(command=command[0], args=command[1:], env=dict(os.environ))) as client:
        tools = (await client.list_tools()).tools
        checks.check('client: tools', len(tools) == 11, client.protocol_version if hasattr(client, 'protocol_version') else '')
        shown = await client.call_tool('show_page', {'page': str(chapter)})
        checks.check('client: show_page', not shown.is_error and shown.structured_content['pages'][0]['mesh'], '')
        seen = await client.call_tool('view', {'page': str(chapter)})
        checks.check('client: view', [c.type for c in seen.content] == ['text', 'image'], seen.content[1].mime_type)
        lore = await client.call_tool('lore', {'kind': 'machine'})
        checks.check('client: lore', len(lore.structured_content['result']) == len(lore.content), f'{len(lore.content)} names')
        wrong = await client.call_tool('view', {'page': '/none'})
        checks.check('client: error', wrong.is_error and 'cast the chapter first' in wrong.content[0].text, wrong.content[0].text)
        [html] = (await client.read_resource(VIEWER)).contents
        checks.check('client: viewer', "request('ui/initialize'" in html.text, html.mime_type)


def main():
    python, blood = map(Path, sys.argv[1:3])
    checks = Checks()
    command = [str(ROOT / 'bin' / 'part-grimoire'), 'mcp']
    servers = Server([sys.executable, '-m', 'partgrimoire', 'mcp'], python), Server(command, blood)
    compare(checks, *servers)
    for s in servers:
        checks.check(f'{Path(s.chapter).parent.name} stops', s.stop() == 0)
    if blood.name == 'demo':
        anyio.run(use_client, checks, command, blood)
    return checks.end()


if __name__ == '__main__':
    sys.exit(main())
