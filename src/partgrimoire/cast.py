import hashlib
import importlib.util
import json
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
from badcad import cube

from . import __version__, exports, familiar, fasteners, glyphs, page, reagents, scrying, visions
from . import rubric as rubric_mod
from .ritual import Ritual, Scene, SceneObject, default
from .rubric import ViewSpec

SKIP_DIRS = {'pages', '.git', '__pycache__', '.venv', 'venv', 'node_modules'}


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


def seal(rubric, auto):
    h = hashlib.sha256(f'{__version__}|{auto}'.encode())
    h.update(rubric.file.read_bytes())
    extra = rubric.folder / rubric_mod.VISIONS
    if extra.is_file():
        h.update(extra.read_bytes())
    skip = SKIP_DIRS | {rubric.page['folder']}
    for path in sorted(rubric.folder.rglob('*.py')):
        if not skip.intersection(path.relative_to(rubric.folder).parts):
            h.update(str(path.relative_to(rubric.folder)).encode())
            h.update(path.read_bytes())
    return h.hexdigest()


def read_incantation(rubric):
    from badcad import set_engine
    set_engine(rubric.engine)
    folder = str(rubric.folder)
    if folder not in sys.path:
        sys.path.insert(0, folder)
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
    known = {rite.key for rite in r.rites}
    for key, words in rubric.rites.items():
        if words.after is not None and key not in known:
            r.add_free(key, words.title, words.text, words.after)
    for item in r.items:
        if item.tincture is None:
            if item.kind == 'talisman':
                item.tincture = rubric.tincture(item.name)
            elif item.name in rubric.reagent_tinctures:
                item.tincture = rubric.reagent_tinctures[item.name]
    return r.resolve(rubric.reagent_kinds)


def explode_distance(rubric, ritual):
    if rubric.scrying['explode'] is not None:
        return rubric.scrying['explode']
    boxes = [i.solid.bounding_box() for i in ritual.items]
    span = max(max(b[3 + k] for b in boxes) - min(b[k] for b in boxes) for k in range(3))
    return max(10.0, round(0.35 * span, 1))


def rite_explode(rubric, ritual, key):
    stored = rubric.stored_view(('rite', key)).explode
    return stored if stored is not None else explode_distance(rubric, ritual)


def rite_hidden(rubric):
    """The item names that the view of each rite does not show (the `hide` key)."""
    return lambda key: set(rubric.rites[key].hide) if key in rubric.rites else set()


def rite_factors(rubric):
    """The stored explode factors of the items of each rite (the `items` key)."""
    return lambda key: rubric.stored_view(('rite', key)).factors()


def unveiling_explode(rubric, ritual):
    stored = rubric.stored_view(('unveiling', None)).explode
    return stored if stored is not None else explode_distance(rubric, ritual)


def rite_text(rubric, ritual, key):
    words = rubric.rites.get(key)
    rite = next(r for r in ritual.rites if r.key == key)
    title = (words.title if words and words.title else rite.title) or key
    body = words.text if words and words.text else rite.text
    return f'{title}. {body}'.strip()


class Seer:
    def __init__(self, rubric, renderer, auto, log):
        self.rubric, self.renderer, self.auto, self.log = rubric, renderer, auto, log
        self.style = scrying.Style.of(rubric.scrying)
        self.used = {}

    def spec(self, scene, key, text=''):
        resolved = visions.resolve(self.rubric, key, scene.camera)
        spec = resolved.spec
        if not resolved.stored and self.auto != 'off':
            camera = visions.choose(scene, resolved, self.rubric, self.auto, text, self.renderer, self.style, self.log,
                                    _key_text(key))
            spec = ViewSpec(camera=camera).over(spec)
        self.used[_key_text(key)] = {'camera': list(spec.camera), 'zoom': spec.zoom,
                                     **({'center': list(spec.center)} if spec.center else {})}
        return spec

    def view(self, scenes, spec, size, square=False):
        return scrying.View(scrying.scene_points(scenes), spec.camera, size, self.style.margin, square,
                            spec.zoom or 1.0, spec.center)

    def render(self, scene, path, view):
        return scrying.render(scene, path, view, self.renderer, self.style)


def _key_text(key):
    kind, name = key
    return kind if name is None else f'{kind}:{name}'


PRINTING_CAMERA = (-35.0, 50.0)


def printing_steps(talismans, pauses, layer=None):
    """One step for each pause of the print: the talisman, the height of the pause, and the entrapped items.
    `layer` is (first, height) of the print layers; without it the height is the top of the pocket."""
    steps = []
    for name in talismans:
        groups = {}
        for height, label, item in pauses.get(name, []):
            z = familiar.pause_height(height, *layer) if layer else round(height, 2)
            groups.setdefault(z, []).append((height, label, item))
        for z, entries in sorted(groups.items()):
            steps.append({'talisman': name, 'z': z, 'pocket_top': round(max(h for h, _, _ in entries), 3),
                          'items': sorted(label for _, label, _ in entries),
                          'parts': [part for _, _, item in entries for part in item.parts() if part.entrapped]})
    return steps


def printing_scene(rubric, talismans, step, lift):
    """The talisman as the print is at the pause, with each entrapped item above its pocket."""
    solid = talismans[step['talisman']]
    box = solid.bounding_box()
    cut = box[2] + step['pocket_top'] - 0.001     # the pocket is open at the pause
    half = solid & cube(box[3] - box[0] + 2, box[4] - box[1] + 2, cut - box[2] + 1).move(box[0] - 1, box[1] - 1,
                                                                                          box[2] - 1)
    objects = [SceneObject(step['talisman'], half, rubric.tincture(step['talisman']))]
    lines = []
    up = np.array([0.0, 0.0, lift])
    for part in step['parts']:
        objects.append(SceneObject(part.name, part.placed().move(*up), part.tincture))
        if not part.phantom:
            seat = np.asarray(part.at, float)
            lines.append((seat, seat + up))
    return Scene(f'printing-{step["talisman"]}', '', PRINTING_CAMERA, objects, lines, list(range(len(objects))))


def cast(path, out=None, force=False, renderer=None, allow_mesh=False, aspect_filter=None, manifest=True,
         auto=None, log=print):
    rubric = rubric_mod.load(path)
    renderer = renderer or rubric.scrying['renderer']
    auto = auto or rubric.scrying['auto']
    pages = Path(out).resolve() if out else rubric.folder / rubric.page['folder']
    key = seal(rubric, auto)
    mod = None
    results = []
    for aspect in select_aspects(rubric, aspect_filter):
        dest = pages / (slug(rubric.name) + rubric.aspect_tag(aspect))
        colophon = dest / 'colophon.json'
        if not force and colophon.is_file() and json.loads(colophon.read_text()).get('seal') == key:
            log(f'{dest}: the spell is already cast (use --force to cast it again)')
            results.append(dest)
            continue
        mod = mod or read_incantation(rubric)
        log(f'{rubric.title}{rubric.aspect_tag(aspect)} v{rubric.version} → {dest}')
        results.append(cast_page(rubric, mod, aspect, dest, key, renderer, allow_mesh, manifest, auto, log))
    return results


def select_aspects(rubric, aspect_filter):
    aspects = rubric.each_aspect()
    if aspect_filter:
        aspects = [a for a in aspects if all(str(a.get(k)) == str(v) for k, v in aspect_filter.items())]
        if not aspects:
            raise CastError(f'no aspect matches {aspect_filter}')
    return aspects


STAGES = (('talismans', None), ('ritual', None), ('stl', 'STL and STEP of each talisman'),
          ('glyphs', 'glyphs (DXF outlines)'), ('bound', 'the bound form'),
          ('sigil', 'sigil and illuminations'), ('rites', 'rites (exploded views)'),
          ('manifestation', 'manifestation with the familiar'), ('reagents', 'reagents (BOM)'),
          ('text', 'page text and colophon'), ('spell', 'the spell (zip of the page)'))


def cast_page(rubric, mod, aspect, dest, key, renderer, allow_mesh, manifest, auto, log):
    wants = {name: rubric.wants(name) for name in rubric_mod.OUTPUTS}
    wants['manifestation'] = wants['manifestation'] and manifest
    wants['stl'] = wants['stl'] or wants['step'] or wants['manifestation']
    wants['sigil'] = wants['sigil'] or wants['illuminations']
    wants['rites'] = wants['rites'] or wants['unveiling']
    stages = [s for s in STAGES if s[1] is None or wants.get(s[0])]
    p = Progress(len(stages), log)
    tmp = dest.with_name(f'.{dest.name}.partial')
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    files = {'talismans': {}, 'rites': {}, 'list': []}
    warnings = []
    seer = Seer(rubric, renderer, auto, log)

    def note(path, what):
        path = Path(path)
        files['list'].append((str(path.relative_to(tmp) if path.is_absolute() else path), what))

    def no_step(err):
        if rubric.engine == 'manifold':
            return
        if not allow_mesh:
            raise CastError(f'{err}. Make them on the occt engine, or use --allow-mesh to skip STEP.')
        warnings.append(str(err))

    def folder(rel):
        (tmp / rel).mkdir(parents=True, exist_ok=True)
        return tmp / rel

    p.stage('talismans')
    talismans = make_talismans(mod, rubric, aspect)
    p.done(', '.join(talismans))

    p.stage('ritual')
    ritual = make_ritual(mod, rubric, talismans, aspect)
    warnings += fasteners.magnet_warnings(ritual.fasteners)
    pauses, lost = fasteners.pause_plan(talismans, ritual.fasteners)
    warnings += [f'the pocket of the entrapped {label} is not inside a talisman, so the print has no pause for it'
                 for label in lost]
    p.done(f'{len(ritual.items)} items, {len(ritual.rites)} rites'
           + (f', {sum(len(v) for v in pauses.values())} entrapped' if pauses else ''))

    for name, solid in talismans.items():
        files['talismans'][name] = {'size': page.size(solid.bounding_box())}

    if wants['stl']:
        p.stage('STL and STEP of each talisman')
        for name, solid in talismans.items():
            entry = files['talismans'][name]
            entry['stl'] = str(exports.stl(solid, folder('talismans') / f'{slug(name)}.stl').relative_to(tmp))
            note(entry['stl'], f'{name}: mesh for printing')
            if wants['step']:
                try:
                    entry['step'] = str(exports.step(solid, folder('talismans') / f'{slug(name)}.step').relative_to(tmp))
                    note(entry['step'], f'{name}: exact solid')
                except exports.NotExact as e:
                    no_step(e)
        p.done()

    if wants['glyphs']:
        p.stage('glyphs (DXF outlines)')
        for name, solid in talismans.items():
            path, _ = glyphs.draw(solid, folder('glyphs') / f'{slug(name)}.dxf', rubric.glyphs['bed_lift'])
            files['talismans'][name]['dxf'] = str(path.relative_to(tmp))
            note(path, f'{name}: glyph (DXF): SHADOW outline from above, BED first-layer outline')
        p.done()

    bound = ritual.bound()
    if wants['bound']:
        p.stage('the bound form')
        base = folder('ritual') / slug(rubric.name)
        note(exports.stl_many(bound.objects, base.with_suffix('.stl')), 'the bound form (assembled part) as one mesh')
        note(exports.threemf(bound.objects, base.with_suffix('.3mf')), 'the bound form, one named object for each item')
        try:
            note(exports.assembly_step(bound.objects, base.with_suffix('.step'), rubric.name),
                 'the bound form, one named and coloured solid for each item')
        except exports.NotExact as e:
            no_step(e)
        p.done()

    used = set()
    size = rubric.scrying['size']
    sigil_size = rubric.scrying['sigil_size']
    if wants['sigil']:
        p.stage('sigil and illuminations')
        if rubric.wants('sigil'):
            sigil = folder('illuminations') / 'sigil.png'
            used.add(seer.render(bound, sigil, seer.view([bound], seer.spec(bound, ('sigil', None)), sigil_size, True)))
            files['sigil'] = 'illuminations/sigil.png'
            note(sigil, 'the sigil (thumbnail) of the bound form')
        if rubric.wants('illuminations'):
            for name, solid in talismans.items():
                scene = scrying.one(name, solid, rubric.tincture(name), None)
                png = folder('illuminations/talismans') / f'{slug(name)}.png'
                spec = seer.spec(scene, ('talisman', name))
                used.add(seer.render(scene, png, seer.view([scene], spec, sigil_size, True)))
                files['talismans'][name]['png'] = str(png.relative_to(tmp))
                note(png, f'{name}: illumination')
        p.done(f'scrying {"/".join(sorted(used)) or "-"}')

    if wants['rites']:
        p.stage('rites (exploded views)')
        scenes = ritual.rite_scenes(lambda k: rite_explode(rubric, ritual, k), rite_factors(rubric), rite_hidden(rubric))
        specs = {s.key: seer.spec(s, ('rite', s.key), rite_text(rubric, ritual, s.key)) for s in scenes}
        groups = {}
        for s in scenes:
            spec = specs[s.key]
            groups.setdefault((spec.camera, spec.zoom, spec.center), []).append(s)
        frames = {k: seer.view(group, specs[group[0].key], size) for k, group in groups.items()}
        if rubric.wants('rites'):
            for n, s in enumerate(scenes, start=1):
                spec = specs[s.key]
                png = folder('illuminations/rites') / f'{n:02d}-{slug(s.key)}.png'
                seer.render(s, png, frames[(spec.camera, spec.zoom, spec.center)])
                files['rites'][s.key] = str(png.relative_to(tmp))
                note(png, f'exploded view of rite {n}')
        if scenes and rubric.wants('unveiling'):
            unveiling = ritual.unveiling(unveiling_explode(rubric, ritual), rite_factors(rubric))
            png = folder('illuminations') / 'unveiling.png'
            spec = seer.spec(unveiling, ('unveiling', None))
            seer.render(unveiling, png, seer.view([unveiling], spec, size))
            files['unveiling'] = 'illuminations/unveiling.png'
            note(png, 'the unveiling: exploded view of all rites')
        p.done(f'{len(scenes)} rites')

    slice_info, layer = None, None
    if wants['manifestation']:
        m = dict(rubric.manifestation)
        helper = familiar.Familiar(timeout=m['timeout'], slicer=m['familiar'])
        p.stage(f'manifestation with the familiar ({helper.label})')
        if pauses and m['orient']:
            m['orient'] = False
            warnings.append('the familiar did not turn the talismans to a print orientation, because the pauses for '
                            'the entrapped items need the orientation of the model')
        stls = [tmp / files['talismans'][name]['stl'] for name in talismans]
        stops = {Path(files['talismans'][name]['stl']).name: [(h, label) for h, label, _ in items]
                 for name, items in pauses.items()}
        project = folder('manifestation') / f'{slug(rubric.name)}.3mf'
        gcode = folder('manifestation') / f'{slug(rubric.name)}.gcode.3mf' if m['slice'] else None
        slice_info = familiar.manifest(helper, stls, project, gcode, m, stops)
        note(project, f'{helper.label} project for {m["printer"]}')
        if gcode:
            note(gcode, 'sliced plate (G-code 3MF), ready to print')
        done = [helper.backend]
        if slice_info and 'time' in slice_info:
            done.append(f'{slice_info["time"]}, {slice_info["grams"]:.1f} g')
        if slice_info and slice_info.get('pauses'):
            done.append('pauses at ' + ', '.join(f'{s["z"]:g} mm' for s in slice_info['pauses']))
        p.done(', '.join(done))
        if pauses:
            layer = familiar.layers(helper.profiles(), m)
    elif pauses:
        warnings.append('the entrapped items need a pause in the print, but the cast made no print file; '
                        'turn on [manifestation]')

    if pauses:
        p_files = files['printing'] = []
        lift = 0.6 * explode_distance(rubric, ritual)
        for n, step in enumerate(printing_steps(talismans, pauses, layer), start=1):
            png = folder('illuminations/printing') / f'{n:02d}-{slug(step["talisman"])}.png'
            if rubric.wants('rites'):
                scene = printing_scene(rubric, talismans, step, lift)
                spec = ViewSpec(camera=PRINTING_CAMERA).over(rubric.default_view())
                seer.render(scene, png, seer.view([scene], spec, size))
                note(png, f'pause {n} of the print')
                step['png'] = str(png.relative_to(tmp))
            p_files.append({k: v for k, v in step.items() if k != 'parts'})

    needed = reagents.gather(ritual, rubric)
    if wants['reagents']:
        p.stage('reagents (BOM)')
        needed.write_csv(tmp / 'reagents.csv')
        needed.write_json(tmp / 'reagents.json')
        (tmp / 'reagents.md').write_text(f'# Reagents: {rubric.title}\n\n' + needed.markdown())
        for name, what in (('reagents.csv', 'reagent list (BOM) as CSV'), ('reagents.json', 'reagent list as JSON'),
                           ('reagents.md', 'reagent list as Markdown')):
            note(tmp / name, what)
        p.done(f'${needed.total:.2f}' + (f', no price: {", ".join(needed.unpriced)}' if needed.unpriced else ''))

    if wants['text']:
        p.stage('page text and colophon')
        note(tmp / 'README.md', 'the page text (documentation)')
    note(tmp / 'colophon.json', 'the colophon: seal, cameras, warnings, and file checksums')
    if wants['text']:
        (tmp / 'README.md').write_text(page.text(rubric, aspect, ritual, needed, files, key, slice_info))
    colophon = {
        'name': rubric.name, 'version': rubric.version, 'aspect': aspect, 'seal': key,
        'author': rubric.chapter['author'], 'license': rubric.chapter['license'],
        'part-grimoire': __version__, 'auto': auto, 'cameras': seer.used, 'warnings': warnings, 'slice': slice_info,
        'files': {rel: hashlib.md5((tmp / rel).read_bytes()).hexdigest()
                  for rel, _ in files['list'] if rel != 'colophon.json'},
    }
    (tmp / 'colophon.json').write_text(json.dumps(colophon, indent=2) + '\n')
    if wants['text']:
        p.done()

    shutil.rmtree(dest, ignore_errors=True)
    tmp.rename(dest)
    spell = spell_path(dest)
    if wants['spell']:
        p.stage('the spell (zip of the page)')
        write_spell(dest, spell)
        p.done(spell.name)
    elif spell.exists():
        spell.unlink()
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


def divine(path, use_jev=False, everything=False, aspect_filter=None, renderer=None, log=print):
    rubric = rubric_mod.load(path)
    renderer = renderer or rubric.scrying['renderer']
    mode = 'jev' if use_jev else 'fit'
    aspect = select_aspects(rubric, aspect_filter)[0]
    mod = read_incantation(rubric)
    talismans = make_talismans(mod, rubric, aspect)
    ritual = make_ritual(mod, rubric, talismans, aspect)
    style = scrying.Style.of(rubric.scrying)
    scenes = [(('sigil', None), ritual.bound(), '')]
    scenes += [(('talisman', name), scrying.one(name, solid, rubric.tincture(name), None), '')
               for name, solid in talismans.items()]
    rites = ritual.rite_scenes(lambda k: rite_explode(rubric, ritual, k), rite_factors(rubric), rite_hidden(rubric))
    scenes += [(('rite', s.key), s, rite_text(rubric, ritual, s.key)) for s in rites]
    if rites:
        scenes.append((('unveiling', None), ritual.unveiling(unveiling_explode(rubric, ritual), rite_factors(rubric)),
                       'All the rites.'))
    chosen = dict(rubric.visions)
    log(f'{rubric.title}{rubric.aspect_tag(aspect)}: divining with {mode}')
    for key, scene, text in scenes:
        resolved = visions.resolve(rubric, key, scene.camera)
        if resolved.stored and not everything:
            log(f'  {_key_text(key)}: stored camera [{resolved.camera[0]:g}, {resolved.camera[1]:g}] stays')
            continue
        if everything:
            resolved = visions.Resolved(ViewSpec(camera=resolved.camera).over(rubric.default_view()), False)
        camera = visions.choose(scene, resolved, rubric, mode, text, renderer, style, log, _key_text(key))
        chosen[key] = ViewSpec(camera=camera).over(chosen.get(key, ViewSpec()))
    out = rubric.folder / rubric_mod.VISIONS
    rubric_mod.write_visions(out, chosen)
    log(f'wrote {out}')
    return out
