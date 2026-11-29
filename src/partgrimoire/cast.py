import hashlib
import importlib.util
import json
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

from . import __version__, glyphs, exports, familiar, page, reagents, scrying
from . import rubric as rubric_mod
from .ritual import Ritual, default

SKIP_DIRS = {'pages', '.git', '__pycache__', '.venv', 'venv', 'node_modules'}
PAGES = 'pages'


class CastError(RuntimeError):
    pass


class Progress:
    def __init__(self, total, log):
        self.total, self.n, self.log = total, 0, log

    def stage(self, text):
        self.n += 1
        self.start = time.monotonic()
        self.log(f'[{self.n}/{self.total}] {text}', end='', flush=True)

    def done(self, note=''):
        self.log(f' — {time.monotonic() - self.start:.1f} s{"  " + note if note else ""}')


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'talisman'


def seal(rubric):
    h = hashlib.sha256(__version__.encode())
    h.update(rubric.file.read_bytes())
    for path in sorted(rubric.chapter.rglob('*.py')):
        if not SKIP_DIRS.intersection(path.relative_to(rubric.chapter).parts):
            h.update(str(path.relative_to(rubric.chapter)).encode())
            h.update(path.read_bytes())
    return h.hexdigest()


def read_incantation(rubric):
    from badcad import set_engine
    set_engine(rubric.engine)
    chapter = str(rubric.chapter)
    if chapter not in sys.path:
        sys.path.insert(0, chapter)
    name = f'partgrimoire_incantation_{slug(rubric.name).replace("-", "_")}'
    spec = importlib.util.spec_from_file_location(name, rubric.incantation)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, 'talismans', None)):
        raise CastError(f'{rubric.incantation}: the incantation must define talismans(**aspect)')
    return mod


def make_talismans(mod, rubric, aspect):
    talismans = mod.talismans(**aspect)
    if hasattr(talismans, 'is_empty'):
        talismans = {rubric.name: talismans}
    if not isinstance(talismans, dict) or not talismans:
        raise CastError(f'{rubric.incantation}: talismans() must return a Solid or a dict of name → Solid')
    for name, solid in talismans.items():
        if not hasattr(solid, 'is_empty') or solid.is_empty():
            raise CastError(f'{rubric.incantation}: talisman {name!r} is empty or is not a Solid')
    return talismans


def make_ritual(mod, rubric, talismans, aspect):
    r = mod.ritual(talismans, **aspect) if callable(getattr(mod, 'ritual', None)) else default(talismans)
    if not isinstance(r, Ritual):
        raise CastError(f'{rubric.incantation}: ritual() must return a partgrimoire.Ritual')
    for item in r.items:
        if item.kind == 'talisman' and item.tincture is None:
            item.tincture = rubric.tincture(item.name)
    return r.resolve(rubric.reagent_kinds)


def explode_distance(rubric, ritual):
    if rubric.explode is not None:
        return rubric.explode
    boxes = [i.solid.bounding_box() for i in ritual.items]
    span = max(max(b[3 + k] for b in boxes) - min(b[k] for b in boxes) for k in range(3))
    return max(10.0, round(0.35 * span, 1))


def cast(path, out=None, force=False, renderer='auto', allow_mesh=False, aspect_filter=None, manifest=True,
         log=print):
    rubric = rubric_mod.load(path)
    pages = Path(out).resolve() if out else rubric.chapter / PAGES
    key = seal(rubric)
    aspects = rubric.each_aspect()
    if aspect_filter:
        aspects = [a for a in aspects if all(str(a.get(k)) == str(v) for k, v in aspect_filter.items())]
        if not aspects:
            raise CastError(f'no aspect matches {aspect_filter}')
    mod = None
    results = []
    for aspect in aspects:
        dest = pages / (slug(rubric.name) + rubric.aspect_tag(aspect))
        colophon = dest / 'colophon.json'
        if not force and colophon.is_file() and json.loads(colophon.read_text()).get('seal') == key:
            log(f'{dest}: the spell is already cast (use --force to cast it again)')
            results.append(dest)
            continue
        mod = mod or read_incantation(rubric)
        log(f'{rubric.title}{rubric.aspect_tag(aspect)} v{rubric.version} → {dest}')
        results.append(cast_page(rubric, mod, aspect, dest, key, renderer, allow_mesh, manifest, log))
    return results


def cast_page(rubric, mod, aspect, dest, key, renderer, allow_mesh, manifest, log):
    do_manifest = manifest and rubric.manifest
    p = Progress(11 if do_manifest else 10, log)
    tmp = dest.with_name(f'.{dest.name}.partial')
    shutil.rmtree(tmp, ignore_errors=True)
    for sub in ('talismans', 'glyphs', 'ritual', 'illuminations/talismans', 'illuminations/rites'):
        (tmp / sub).mkdir(parents=True)
    files = {'talismans': {}, 'rites': {}, 'list': []}
    warnings = []

    def note(path, what):
        path = Path(path)
        files['list'].append((str(path.relative_to(tmp) if path.is_absolute() else path), what))

    def no_step(err):
        if rubric.engine == 'manifold':
            return
        if not allow_mesh:
            raise CastError(f'{err}. Make them on the occt engine, or use --allow-mesh to skip STEP.')
        warnings.append(str(err))

    p.stage('talismans')
    talismans = make_talismans(mod, rubric, aspect)
    p.done(', '.join(talismans))

    p.stage('ritual')
    ritual = make_ritual(mod, rubric, talismans, aspect)
    p.done(f'{len(ritual.items)} items, {len(ritual.rites)} rites')

    p.stage('STL and STEP of each talisman')
    for name, solid in talismans.items():
        entry = files['talismans'][name] = {'size': page.size(solid.bounding_box())}
        entry['stl'] = str(exports.stl(solid, tmp / 'talismans' / f'{slug(name)}.stl').relative_to(tmp))
        note(entry['stl'], f'{name}: mesh for printing')
        try:
            entry['step'] = str(exports.step(solid, tmp / 'talismans' / f'{slug(name)}.step').relative_to(tmp))
            note(entry['step'], f'{name}: exact solid')
        except exports.NotExact as e:
            no_step(e)
    p.done()

    p.stage('glyphs (DXF outlines)')
    for name, solid in talismans.items():
        path, counts = glyphs.draw(solid, tmp / 'glyphs' / f'{slug(name)}.dxf')
        files['talismans'][name]['dxf'] = str(path.relative_to(tmp))
        note(path, f'{name}: glyph (DXF): SHADOW outline from above, BED first-layer outline')
    p.done()

    p.stage('the bound form')
    bound = ritual.bound(rubric.camera)
    base = tmp / 'ritual' / slug(rubric.name)
    note(exports.stl_many(bound.objects, base.with_suffix('.stl')), 'the bound form (assembled part) as one mesh')
    note(exports.threemf(bound.objects, base.with_suffix('.3mf')), 'the bound form, one named object for each item')
    try:
        note(exports.assembly_step(bound.objects, base.with_suffix('.step'), rubric.name),
             'the bound form, one named and coloured solid for each item')
    except exports.NotExact as e:
        no_step(e)
    p.done()

    p.stage('sigil and illuminations')
    used = set()
    sigil = tmp / 'illuminations' / 'sigil.png'
    view = scrying.View(scrying.scene_points([bound]), rubric.camera, rubric.sigil_size, square=True)
    used.add(scrying.render(bound, sigil, view, renderer, rubric.background))
    files['sigil'] = 'illuminations/sigil.png'
    note(sigil, 'the sigil (thumbnail) of the bound form')
    for name, solid in talismans.items():
        scene = scrying.one(name, solid, rubric.tincture(name), rubric.camera)
        png = tmp / 'illuminations' / 'talismans' / f'{slug(name)}.png'
        view = scrying.View(scrying.scene_points([scene]), rubric.camera, rubric.sigil_size, square=True)
        used.add(scrying.render(scene, png, view, renderer, rubric.background))
        files['talismans'][name]['png'] = str(png.relative_to(tmp))
        note(png, f'{name}: illumination')
    p.done(f'scrying {"/".join(sorted(used))}')

    p.stage('rites (exploded views)')
    e = explode_distance(rubric, ritual)
    scenes = ritual.rite_scenes(e, rubric.camera)
    by_camera = {}
    for s in scenes:
        by_camera.setdefault(s.camera, []).append(s)
    frames = {cam: scrying.View(scrying.scene_points(group), cam, rubric.size) for cam, group in by_camera.items()}
    for n, s in enumerate(scenes, start=1):
        png = tmp / 'illuminations' / 'rites' / f'{n:02d}-{slug(s.key)}.png'
        scrying.render(s, png, frames[s.camera], renderer, rubric.background)
        files['rites'][s.key] = str(png.relative_to(tmp))
        note(png, f'exploded view of rite {n}')
    if scenes:
        unveiling = ritual.unveiling(e, rubric.camera)
        png = tmp / 'illuminations' / 'unveiling.png'
        scrying.render(unveiling, png, scrying.View(scrying.scene_points([unveiling]), rubric.camera, rubric.size),
                       renderer, rubric.background)
        files['unveiling'] = 'illuminations/unveiling.png'
        note(png, 'the unveiling: exploded view of all rites')
    p.done(f'{len(scenes)} rites, explode {e} mm')

    slice_info = None
    if do_manifest:
        p.stage('manifestation with the familiar (Bambu Studio)')
        (tmp / 'manifestation').mkdir()
        stls = [tmp / files['talismans'][name]['stl'] for name in talismans]
        project = tmp / 'manifestation' / f'{slug(rubric.name)}.3mf'
        gcode = tmp / 'manifestation' / f'{slug(rubric.name)}.gcode.3mf' if rubric.slice else None
        helper = familiar.Familiar()
        slice_info = familiar.manifest(helper, stls, project, gcode, rubric.printer, rubric.process,
                                       rubric.filament, rubric.filament_tincture)
        note(project, f'Bambu Studio project for {rubric.printer}')
        if gcode:
            note(gcode, 'sliced plate (G-code 3MF), ready to print')
        p.done(f'{helper.backend}' + (f', {slice_info["time"]}, {slice_info["grams"]:.1f} g' if slice_info else ''))

    p.stage('reagents (BOM)')
    needed = reagents.gather(ritual, rubric)
    needed.write_csv(tmp / 'reagents.csv')
    needed.write_json(tmp / 'reagents.json')
    (tmp / 'reagents.md').write_text(f'# Reagents: {rubric.title}\n\n' + needed.markdown())
    for name, what in (('reagents.csv', 'reagent list (BOM) as CSV'), ('reagents.json', 'reagent list as JSON'),
                       ('reagents.md', 'reagent list as Markdown')):
        note(tmp / name, what)
    p.done(f'${needed.total:.2f}' + (f', no price: {", ".join(needed.unpriced)}' if needed.unpriced else ''))

    p.stage('page text and colophon')
    note(tmp / 'README.md', 'the page text (documentation)')
    note(tmp / 'colophon.json', 'the colophon: seal, warnings, and file checksums')
    (tmp / 'README.md').write_text(page.text(rubric, aspect, ritual, needed, files, key, slice_info))
    colophon = {
        'name': rubric.name, 'version': rubric.version, 'aspect': aspect, 'seal': key,
        'part-grimoire': __version__, 'warnings': warnings, 'slice': slice_info,
        'files': {rel: hashlib.md5((tmp / rel).read_bytes()).hexdigest()
                  for rel, _ in files['list'] if rel != 'colophon.json'},
    }
    (tmp / 'colophon.json').write_text(json.dumps(colophon, indent=2) + '\n')
    p.done()

    p.stage('the spell (zip of the page)')
    shutil.rmtree(dest, ignore_errors=True)
    tmp.rename(dest)
    spell = spell_path(dest)
    write_spell(dest, spell)
    p.done(spell.name)
    for w in warnings:
        log(f'WARNING: {w}')
    return dest


def spell_path(page_dir):
    return page_dir.with_name(page_dir.name + '.spell.zip')


def write_spell(page_dir, spell):
    tmp = spell.with_name('.' + spell.name + '.partial')
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(page_dir.rglob('*')):
            if path.is_file():
                z.write(path, Path(page_dir.name) / path.relative_to(page_dir))
    tmp.replace(spell)
    return spell
