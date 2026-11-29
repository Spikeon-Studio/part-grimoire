import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / 'claude'


def test_references_match_docs():
    run = subprocess.run([sys.executable, str(PLUGIN / 'sync_references.py'), '--check'], capture_output=True, text=True)
    assert run.returncode == 0, run.stderr


def test_skill_frontmatter_works_on_claude_ai():
    text = (PLUGIN / 'skills' / 'grimoire' / 'SKILL.md').read_text()
    front = text.split('---')[1]
    keys = re.findall(r'^(\w[\w-]*):', front, re.M)
    assert keys == ['name', 'description']
    assert re.search(r'^name: grimoire$', front, re.M)
    assert len(re.search(r'^description: (.*)$', front, re.M).group(1)) <= 200


def test_skill_links_exist():
    skill = PLUGIN / 'skills' / 'grimoire'
    for link in re.findall(r'\]\((references/[^)#]+)', (skill / 'SKILL.md').read_text()):
        assert (skill / link).is_file(), link


def test_marketplace_points_at_plugin():
    market = json.loads((ROOT / '.claude-plugin' / 'marketplace.json').read_text())
    plugin = json.loads((PLUGIN / '.claude-plugin' / 'plugin.json').read_text())
    [entry] = market['plugins']
    assert entry['name'] == plugin['name'] == 'part-grimoire'
    assert (ROOT / entry['source']).resolve() == PLUGIN
