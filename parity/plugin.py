"""Examine the Claude plugin and the documentation: the files, the links, the options, and each code example.

    python parity/plugin.py

The references of the plugin are copies of the pages in docs/, so the check reads the plugin.
A block of Blood code with a namespace is a full chapter, and the block of TOML with [chapter] before it is its rubric.
The check puts a different block of Blood code into a small chapter. It casts all the chapters without print files."""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from checks import Checks

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'claude'
SKILL = PLUGIN / 'skills/grimoire'
COMMAND = ROOT / 'bin/part-grimoire'
LINK = re.compile(r'\]\(([^)#]*)(?:#([^)]*))?\)')
BLOCK = re.compile(r'^```(\w+)\n(.*?)^```$', re.M | re.S)
RUBRIC = '[chapter]\nname = "example"\nversion = "1"\nincantation = "example.blood"\n[page]\noutputs = ["stl"]\n'
FRAME = '''namespace example

%s
pub fn talismans() -> grimoire.Talismans needs { badbloodcad.Kernel } fails { badbloodcad.Error } {
    grimoire.Talismans.of([("a", badbloodcad.cube(1.0, 1.0, 1.0)?)])
}
'''


def anchor(title):
    return re.sub(r'[^\w\- ]', '', title.lower()).replace(' ', '-')


def check_links(checks):
    for page in sorted(PLUGIN.rglob('*.md')):
        bad = []
        for target, part in LINK.findall(page.read_text()):
            if target.startswith('http'):
                continue
            file = page.parent / target if target else page
            titles = [anchor(t) for t in re.findall(r'^#+ (.*)$', file.read_text(), re.M)] if file.is_file() else []
            if not file.is_file() or part and part not in titles:
                bad.append(f'{target}#{part}')
        checks.check(f'the links of {page.relative_to(PLUGIN)}', not bad, ', '.join(bad))


def check_manifest(checks):
    plugin = json.loads((PLUGIN / '.claude-plugin/plugin.json').read_text())
    server = json.loads((PLUGIN / '.mcp.json').read_text())['mcpServers']['part-grimoire']
    checks.check('the server of the plugin', server == {'command': 'part-grimoire', 'args': ['mcp']})
    head = (SKILL / 'SKILL.md').read_text().split('---\n')[1]
    keys = dict(line.split(': ', 1) for line in head.splitlines())
    checks.check('the name and the description of the skill', set(keys) == {'name', 'description'} and len(keys['description']) <= 200)
    tools = {t for p in (PLUGIN / 'commands').glob('*.md') for t in re.findall(r'mcp__\S*?__(\w+)(?=[,\n])', p.read_text())}
    prefix = f'mcp__plugin_{plugin["name"]}_part-grimoire__'
    checks.check('the tools of the commands', all(prefix + t in p for t in tools for p in [''.join(q.read_text() for q in (PLUGIN / 'commands').glob('*.md'))]))
    request = [{'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'check', 'version': '1'}}},
               {'jsonrpc': '2.0', 'method': 'notifications/initialized'}, {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'}]
    r = subprocess.run([COMMAND, 'mcp'], input=''.join(json.dumps(x) + '\n' for x in request), capture_output=True, text=True, timeout=30)
    every = json.loads(r.stdout.splitlines()[-1])['result']['tools']
    # the viewer uses the other tools
    have = {t['name'] for t in every if t.get('_meta', {}).get('ui', {}).get('visibility') != ['app']}
    listed = set(re.findall(r'^\| `(\w+)` \|', (SKILL / 'SKILL.md').read_text(), re.M))
    checks.check('the tools of the server', tools <= have and listed == have, f'{sorted(listed ^ have)}')
    sync = subprocess.run([sys.executable, PLUGIN / 'sync_references.py', '--check'], capture_output=True, text=True)
    checks.check('the references are the same as the docs', sync.returncode == 0, sync.stderr.strip())


def check_options(checks):
    """Each command and each option of `--help` is in the command page, and the page has no other option."""
    text = (SKILL / 'references/cli.md').read_text()
    sections = dict(re.findall(r'^## (?:The command )?`?(?:part-grimoire )?([\w-]+)`?\n(.*?)(?=^## |\Z)', text, re.M | re.S))
    run = lambda *a: subprocess.run([COMMAND, *a, '--help'], capture_output=True, text=True, timeout=30).stdout
    names = re.findall(r'^  (\w+) ', run().split('Commands:')[1].split('Options:')[0], re.M)
    for name in names:
        # a description can name an option of a different command, so read only the start of each line
        want = set(re.findall(r'^ +(?:-\w, )?--([\w-]+)', run(name), re.M)) - {'help'}
        have = set(re.findall(r'^\| (?:`-\w[^`|]*`, )?`(?:-\w, )?--([\w-]+)', sections.get(name, ''), re.M)) - {'help'}
        checks.check(f'the options of {name} in the command page', name in sections and want == have, f'{sorted(want ^ have)}')


def examples(folder):
    """A chapter for each block of Blood code: the name of the check, and the folder."""
    for page in sorted(PLUGIN.rglob('*.md')):
        rubric = RUBRIC
        for k, (language, text) in enumerate(BLOCK.findall(page.read_text())):
            if language == 'toml' and '[chapter]' in text:
                rubric = text
            if language != 'rust':
                continue
            chapter = folder / f'{page.stem}-{k}'
            chapter.mkdir()
            is_full = re.search(r'^namespace ', text, re.M)
            (chapter / 'rubric.toml').write_text(rubric if is_full else RUBRIC)
            name = re.search(r'incantation = "(.*)"', rubric)[1] if is_full else 'example.blood'
            (chapter / name).write_text(text if is_full else FRAME % text)
            yield f'example {k} of {page.name}', chapter


def check_code(checks, folder):
    cast = lambda chapter: subprocess.run([COMMAND, 'cast', chapter, '--no-manifest'], capture_output=True, text=True, timeout=300)
    names, chapters = zip(*examples(folder))
    with ThreadPoolExecutor(4) as pool:
        for name, r in zip(names, pool.map(cast, chapters)):
            checks.check(name, r.returncode == 0, r.stderr[-1500:])


def main():
    checks = Checks()
    check_manifest(checks)
    check_links(checks)
    check_options(checks)
    with TemporaryDirectory(dir=ROOT / 'out') as folder:
        check_code(checks, Path(folder))
    return checks.end()


if __name__ == '__main__':
    sys.exit(main())
