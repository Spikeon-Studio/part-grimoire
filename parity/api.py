"""Find what a chapter can use in the Python version, and can not use in the Blood version.

    BADCAD=<folder of badcad> <python of part-grimoire> parity/api.py

It compares three things, and the exit code is 0 if there is no open difference:
- The public functions, the classes, and their parameters. A name has its module before it.
- The keys of the rubric: their names, their kinds, and their choices.
- The kinds of reagents, and their dimensions.

`parity/api.txt` has one line for each name that is different in Blood, or that Blood does not have:
    module cast -  the reason                    a chapter does not use this module
    fasteners.screw = machine_screw              the name in Blood
    shell.Cover: t = thickness                   the name of a parameter in Blood
    ritual.Ritual.order -  the reason            Blood does not have the function
    *: tincture = color                          a parameter of all the functions
"""
import ast
import inspect
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'out/python-1.3.0'  # parity/python.sh makes it
SCRIPTS = ROOT / 'out/badbloodcad-parity'  # parity/badbloodcad.sh makes it
sys.path[:0] = [str(OLD / 'src'), os.environ['BADCAD'], str(SCRIPTS / 'tools')]
from api import table  # noqa: E402

SKIP = {'self', 'cls', 'args', 'kwargs'}
KINDS = {'str': 'Text', 'path': 'Text', 'int': 'Whole', 'float': 'Number', 'bool': 'Flag', 'color': 'Color', 'camera': 'Camera', 'vec3': 'Point',
         'list[str]': 'Texts', 'list[float]': 'Numbers', 'choice': 'Choice', 'list[choice]': 'Choices', 'table': 'Group', 'factors': 'Factors',
         'pairs': 'Pairs', 'triples': 'Triples', 'plates': 'Plates', 'guide_pages': 'GuidePages', 'guide_blocks': 'GuideBlocks'}


def parameters(f):
    a = f.args
    return [p.arg for p in [*a.posonlyargs, *a.args, *a.kwonlyargs] if p.arg not in SKIP]


def python_names(path):
    """{name: parameters} of a module. A class has the parameters that make a value of it."""
    out = {}
    for node in ast.parse(path.read_text()).body:
        if getattr(node, 'name', '_').startswith('_'):
            continue
        if isinstance(node, ast.FunctionDef):
            out[f'{path.stem}.{node.name}'] = parameters(node)
        if isinstance(node, ast.ClassDef):
            fields = [n.target.id for n in node.body if isinstance(n, ast.AnnAssign) and not n.target.id.startswith('_')]
            for f in [n for n in node.body if isinstance(n, ast.FunctionDef)]:
                if f.name == '__init__':
                    fields = parameters(f)
                elif not f.name.startswith('_'):
                    out[f'{path.stem}.{node.name}.{f.name}'] = parameters(f)
            out[f'{path.stem}.{node.name}'] = fields
    return out


def cut(text, at):
    """The parts of the list that starts at `at`, up to its closing bracket."""
    depth, part, parts = 0, '', []
    for i in range(at, len(text)):
        c = text[i]
        if c in ')]}' and not depth:
            break
        depth += (c in '(<[{') - (c in ')>]}' and text[i - 1] not in '-=')
        if c == ',' and not depth:
            parts.append(part)
            part = ''
        else:
            part += c
    return [p.strip() for p in [*parts, part] if p.strip()]


def blood_names(text):
    """{name: names} of the public functions, structs, enums, and services. A parameter that is a struct adds its fields.
    The fields of the receiver of a method do not count."""
    types = {m[1]: set(re.findall(r'^\s*pub (\w+):', m[2], re.M)) for m in re.finditer(r'^pub struct (\w+) \{\n(.*?)^\}', text, re.M | re.S)}
    out = dict(types)
    for m in re.finditer(r'^pub enum (\w+) \{(?:([^\n]+)\}$|\n(.*?)^\})', text, re.M | re.S):
        for case in re.split(r'\n' if m[3] else ',', re.sub(r'///.*', '', m[3] or m[2])):
            if case.strip():
                out[f'{m[1]}.{re.match(r"[ ]*(\w+)", case)[1]}'] = set(re.findall(r'(\w+):', case))
    for m in re.finditer(r'^pub service (\w+) \{\n(.*?)^\}', text, re.M | re.S):
        out.update({f'{m[1]}.{f[1]}': set(re.findall(r'(\w+):', f[2])) for f in re.finditer(r'^\s*fn (\w+)\((.*?)\)', m[2], re.M)})
    for m in re.finditer(r'^pub fn ([\w.]+)(?:<[^>]*>)?\(', text, re.M):
        names = set()
        for i, p in enumerate(cut(text, m.end())):
            name, kind = p.split('=')[0].split(':', 1)
            kind = kind.strip()
            if i == 0 and m[1].startswith(kind + '.'):
                continue
            names |= {re.sub(r'^(mut|move) ', '', name.strip())} | types.get(kind, set())
        out[m[1]] = names
    return out


def compare_names(modules):
    """The differences of the functions and the parameters, the number of names, and the number of reasons."""
    lines = (ROOT / 'parity/api.txt').read_text().splitlines()
    skipped = dict(re.match(r'module (\w+) - +(.+)', x).groups() for x in lines if x.startswith('module '))
    rest = ROOT / 'out/api.txt'
    rest.parent.mkdir(exist_ok=True)
    rest.write_text('\n'.join(x for x in lines if not x.startswith('module ')))
    names, params, reasons = table(rest)
    blood = blood_names('\n'.join(p.read_text() for p in sorted((ROOT / 'grimoire').glob('**/*.blood'))))
    bad, used, count = [f'parity/api.txt: there is no module {m}' for m in skipped if m not in {p.stem for p in modules}], set(), 0
    for path in modules:
        if path.stem in skipped or path.stem.startswith('__'):
            continue
        for name, args in python_names(path).items():
            count += 1
            used.add(name)
            there = names.get(name, name.partition('.')[2])
            if there is None:
                continue
            if there not in blood:
                bad.append(f'{name}({", ".join(args)}): no {there}')
                continue
            for a in args:
                if (name, a) not in params and a in blood[there]:
                    continue
                key = (name, a) if (name, a) in params else ('*', a)
                used.add(key)
                want = params.get(key, a)
                if want is not None and want not in blood[there]:
                    bad.append(f'{name}: {a} is not in {there}({", ".join(sorted(blood[there]))})')
    bad += [f'parity/api.txt: {name} has no use' for name in names if name not in used]
    bad += [f'parity/api.txt: "{": ".join(key)}" has no use' for key in params if key not in used]
    return bad, count, len(reasons)


def blood_keys(text):
    """{function: {key: (kind, choices, needed)}} of `rubric/keys.blood`."""
    lists = {m[1]: re.findall(r'"([^"]*)"', m[2]) for m in re.finditer(r'priv const (\w+): \[str; \d+\] = \[(.*?)\]', text, re.S)}
    body = {m[1]: m[2] for m in re.finditer(r'^priv fn (\w+_keys)\(\) -> Vec<Key> \{(.*?)(?=^priv fn|^test)', text, re.M | re.S)}

    def of(name):
        out = {}
        for other in re.findall(r'(\w+_keys)\(\)', body[name]):
            out.update(of(other))
        for m in re.finditer(r'\("(\w+)", \.(\w+)\)', body[name]):
            out[m[1]] = (m[2], (), False)
        for m in re.finditer(r'Key \{ name: "(\w+)", kind: \.(\w+)(.*?)\}', body[name]):
            choices = re.search(r'choices: \[(.*?)\]', m[3])
            choices = choices and (lists.get((re.search(r'for \w+ in (\w+)', choices[1]) or ['', ''])[1]) or re.findall(r'"(\w+)"', choices[1]))
            out[m[1]] = (m[2], tuple(choices or ()), 'needed: true' in m[3])
        return out
    return {name: of(name) for name in body}


def compare_keys():
    from partgrimoire import rubric
    text = (ROOT / 'grimoire/rubric/keys.blood').read_text()
    blood = blood_keys(text)
    needed = {('chapter_keys', 'name'), ('chapter_keys', 'version'), ('chapter_keys', 'incantation'), ('guide_page_keys', 'title')}
    python = {**{f'{t.rstrip("s") if t == "glyphs" else t}_keys': k for t, k in rubric.SCHEMA.items()}, 'view_keys': rubric.VIEW_KEYS,
              'rite_keys': rubric.RITE_KEYS, 'guide_page_keys': rubric.GUIDE_PAGE_KEYS, 'guide_block_keys': rubric.GUIDE_BLOCK_KEYS,
              'part_keys': {k: rubric.REAGENT_KEYS[k] for k in ('label', 'same_as', 'fastener', 'row')}, 'unveiling_keys': rubric.SCRYING_VIEWS['unveiling'][1]}
    bad, count = [], 0
    for name, keys in python.items():
        want = {k: (KINDS[v.kind], tuple(v.choices), (name, k) in needed) for k, v in keys.items()}
        got = blood.pop(name, {})
        count += len(want)
        bad += [f'rubric {name} "{k}": Python {want.get(k)}, Blood {got.get(k)}' for k in sorted({*want, *got}) if want.get(k) != got.get(k)]
    bad += [f'rubric: Python has no {name}' for name in blood]
    tables = set(re.findall(r'"(\w+)"', re.search(r'fn table_names.*?\{(.*?)\}', text, re.S)[1]))
    want = {*rubric.SCHEMA, *rubric.DYNAMIC}
    bad += [f'rubric: the table {t} is only in one version' for t in tables ^ want]
    return bad, count


def compare_kinds():
    """The kinds of reagents, with the dimensions that each kind needs and can have."""
    from partgrimoire import extrusions, fasteners, hardware  # noqa: F401
    text = (ROOT / 'grimoire/hardware/kinds.blood').read_text()
    body = re.search(r'fn reagent_kinds\(\).*?^\}', text, re.M | re.S)[0]
    known = {k: re.search(rf'let {k} = (dimensions\(.*\))$', body, re.M)[1] for k in ('screw_keys', 'standard')}
    blood = {}
    for m in re.finditer(r'^\s*new_kind\("(\w+)", \w+, (.*)\),$', body, re.M):
        dims = known.get(m[2], m[2])
        needed, optional = (re.findall(r'\("(\w+)"|(?<![\w."])(d|size|system)\b', p) for p in cut(dims, len('dimensions(')))
        blood[m[1]] = tuple({a or b for a, b in part} for part in (needed, optional))
    python = {}
    for name, (fn, _) in hardware.KINDS.items():
        p = inspect.signature(fn).parameters
        python[name] = ({k for k in p if p[k].default is p[k].empty}, {k for k in p if p[k].default is not p[k].empty})
    return [f'reagent kind {k}: Python {python.get(k)}, Blood {blood.get(k)}' for k in sorted({*python, *blood}) if python.get(k) != blood.get(k)], len(python)


def main():
    bad, count, reasons = compare_names(sorted((OLD / 'src/partgrimoire').glob('*.py')))
    keys, key_count = compare_keys()
    kinds, kind_count = compare_kinds()
    bad += keys + kinds
    print('\n'.join(bad))
    print(f'{count} names for a chapter, {reasons} of them with a reason; {key_count} keys of the rubric; {kind_count} kinds of reagents: '
          f'{len(bad)} open differences')
    sys.exit(bool(bad))


if __name__ == '__main__':
    main()
