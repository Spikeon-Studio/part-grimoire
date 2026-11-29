import hashlib
import importlib.util
import json
import re
import shutil
import sys
import time
from pathlib import Path

from . import __version__, bambu, bom as bom_mod, docs, exports, render
from . import config as cfg
from .assembly import Assembly, default

SKIP_DIRS = {'build', '.git', '__pycache__', '.venv', 'venv', 'node_modules'}


class BuildError(RuntimeError):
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
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'piece'


def digest(config):
    h = hashlib.sha256(__version__.encode())
    h.update(config.file.read_bytes())
    for path in sorted(config.root.rglob('*.py')):
        if not SKIP_DIRS.intersection(path.relative_to(config.root).parts):
            h.update(str(path.relative_to(config.root)).encode())
            h.update(path.read_bytes())
    return h.hexdigest()


def load_source(config):
    from badcad import set_engine
    set_engine(config.engine)
    root = str(config.root)
    if root not in sys.path:
        sys.path.insert(0, root)
    name = f'partgrimoire_source_{slug(config.name).replace("-", "_")}'
    spec = importlib.util.spec_from_file_location(name, config.source)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, 'pieces', None)):
        raise BuildError(f'{config.source}: the source must define pieces(**variant)')
    return mod


def make_pieces(mod, config, variant):
    pieces = mod.pieces(**variant)
    if hasattr(pieces, 'is_empty'):
        pieces = {config.name: pieces}
    if not isinstance(pieces, dict) or not pieces:
        raise BuildError(f'{config.source}: pieces() must return a Solid or a dict of name → Solid')
    for name, solid in pieces.items():
        if not hasattr(solid, 'is_empty') or solid.is_empty():
            raise BuildError(f'{config.source}: piece {name!r} is empty or is not a Solid')
    return pieces


def make_assembly(mod, config, pieces, variant):
    a = mod.assembly(pieces, **variant) if callable(getattr(mod, 'assembly', None)) else default(pieces)
    if not isinstance(a, Assembly):
        raise BuildError(f'{config.source}: assembly() must return a partgrimoire.Assembly')
    for item in a.items:
        if item.kind == 'piece' and item.color is None:
            item.color = config.color(item.name)
    return a.resolve(config.hardware)


def explode_distance(config, assembly):
    if config.explode is not None:
        return config.explode
    boxes = [i.solid.bounding_box() for i in assembly.items]
    span = max(max(b[3 + k] for b in boxes) - min(b[k] for b in boxes) for k in range(3))
    return max(10.0, round(0.35 * span, 1))


def build(path, out=None, force=False, renderer='auto', allow_mesh=False, variant_filter=None, printing=True,
          log=print):
    config = cfg.load(path)
    out_root = Path(out).resolve() if out else config.root / 'build'
    key = digest(config)
    variants = config.variants()
    if variant_filter:
        variants = [v for v in variants if all(str(v.get(a)) == str(x) for a, x in variant_filter.items())]
        if not variants:
            raise BuildError(f'no variant matches {variant_filter}')
    mod = None
    results = []
    for variant in variants:
        dest = out_root / (slug(config.name) + config.variant_tag(variant))
        manifest = dest / 'manifest.json'
        if not force and manifest.is_file() and json.loads(manifest.read_text()).get('digest') == key:
            log(f'{dest}: up to date (use --force to build again)')
            results.append(dest)
            continue
        mod = mod or load_source(config)
        log(f'{config.title}{config.variant_tag(variant)} v{config.version} → {dest}')
        results.append(build_variant(config, mod, variant, dest, key, renderer, allow_mesh, printing, log))
    return results


def build_variant(config, mod, variant, dest, key, renderer, allow_mesh, printing, log):
    do_print = printing and config.print_enabled
    p = Progress(9 if do_print else 8, log)
    tmp = dest.with_name(f'.{dest.name}.partial')
    shutil.rmtree(tmp, ignore_errors=True)
    for sub in ('pieces', 'assembly', 'images/pieces', 'images/exploded'):
        (tmp / sub).mkdir(parents=True)
    files = {'pieces': {}, 'exploded': {}, 'list': []}
    warnings = []

    def note(path, what):
        path = Path(path)
        files['list'].append((str(path.relative_to(tmp) if path.is_absolute() else path), what))

    def no_step(err):
        if config.engine == 'manifold':
            return
        if not allow_mesh:
            raise BuildError(f'{err}. Make them on the occt engine, or use --allow-mesh to skip STEP.')
        warnings.append(str(err))

    p.stage('pieces')
    pieces = make_pieces(mod, config, variant)
    p.done(', '.join(pieces))

    p.stage('assembly')
    assembly = make_assembly(mod, config, pieces, variant)
    p.done(f'{len(assembly.items)} items, {len(assembly.steps)} steps')

    p.stage('STL and STEP of each piece')
    for name, solid in pieces.items():
        entry = files['pieces'][name] = {'size': docs._size(solid.bounding_box())}
        entry['stl'] = str(exports.stl(solid, tmp / 'pieces' / f'{slug(name)}.stl').relative_to(tmp))
        note(entry['stl'], f'{name}: mesh for printing')
        try:
            entry['step'] = str(exports.step(solid, tmp / 'pieces' / f'{slug(name)}.step').relative_to(tmp))
            note(entry['step'], f'{name}: exact solid')
        except exports.NotExact as e:
            no_step(e)
    p.done()

    p.stage('assembly files')
    assembled = assembly.assembled(config.camera)
    base = tmp / 'assembly' / slug(config.name)
    note(exports.stl_many(assembled.objects, base.with_suffix('.stl')), 'the assembled part as one mesh')
    note(exports.threemf(assembled.objects, base.with_suffix('.3mf')), 'the assembled part, one named object for each item')
    try:
        note(exports.assembly_step(assembled.objects, base.with_suffix('.step'), config.name),
             'the assembled part, one named and coloured solid for each item')
    except exports.NotExact as e:
        no_step(e)
    p.done()

    p.stage('thumbnail and piece pictures')
    used = set()
    thumb = tmp / 'images' / 'thumbnail.png'
    view = render.View(render.scene_points([assembled]), config.camera, config.thumb_size, square=True)
    used.add(render.render(assembled, thumb, view, renderer, config.background))
    files['thumbnail'] = 'images/thumbnail.png'
    note(thumb, 'the thumbnail of the assembled part')
    for name, solid in pieces.items():
        scene = render.SceneOfOne(name, solid, config.color(name), config.camera)
        png = tmp / 'images' / 'pieces' / f'{slug(name)}.png'
        view = render.View(render.scene_points([scene]), config.camera, config.thumb_size, square=True)
        used.add(render.render(scene, png, view, renderer, config.background))
        files['pieces'][name]['png'] = str(png.relative_to(tmp))
        note(png, f'{name}: picture')
    p.done(f'renderer {"/".join(sorted(used))}')

    p.stage('exploded views')
    e = explode_distance(config, assembly)
    scenes = assembly.exploded(e, config.camera)
    by_camera = {}
    for s in scenes:
        by_camera.setdefault(s.camera, []).append(s)
    frames = {cam: render.View(render.scene_points(group), cam, config.size) for cam, group in by_camera.items()}
    for n, s in enumerate(scenes, start=1):
        png = tmp / 'images' / 'exploded' / f'{n:02d}-{slug(s.key)}.png'
        render.render(s, png, frames[s.camera], renderer, config.background)
        files['exploded'][s.key] = str(png.relative_to(tmp))
        note(png, f'exploded view of step {n}')
    if scenes:
        overview = assembly.overview(e, config.camera)
        png = tmp / 'images' / 'exploded-overview.png'
        render.render(overview, png, render.View(render.scene_points([overview]), config.camera, config.size),
                      renderer, config.background)
        files['overview'] = 'images/exploded-overview.png'
        note(png, 'exploded view of all steps')
    p.done(f'{len(scenes)} steps, explode {e} mm')

    slice_info = None
    if do_print:
        p.stage('print 3MF with Bambu Studio')
        (tmp / 'print').mkdir()
        printed = [tmp / files['pieces'][name]['stl'] for name in pieces]
        project = tmp / 'print' / f'{slug(config.name)}.3mf'
        gcode = tmp / 'print' / f'{slug(config.name)}.gcode.3mf' if config.slice else None
        slicer = bambu.Slicer()
        slice_info = bambu.print_files(slicer, printed, project, gcode, config.printer, config.process,
                                       config.filament, config.filament_color)
        note(project, f'Bambu Studio project for {config.printer}')
        if gcode:
            note(gcode, 'sliced plate (G-code 3MF), ready to print')
        p.done(f'{slicer.backend}' + (f', {slice_info["time"]}, {slice_info["grams"]:.1f} g' if slice_info else ''))

    p.stage('BOM')
    bom = bom_mod.build(assembly, config)
    bom.write_csv(tmp / 'bom.csv')
    bom.write_json(tmp / 'bom.json')
    (tmp / 'bom.md').write_text(f'# Bill of materials: {config.title}\n\n' + bom.markdown())
    for name, what in (('bom.csv', 'BOM as CSV'), ('bom.json', 'BOM as JSON'), ('bom.md', 'BOM as Markdown')):
        note(tmp / name, what)
    p.done(f'${bom.total:.2f}' + (f', no price: {", ".join(bom.unpriced)}' if bom.unpriced else ''))

    p.stage('documentation')
    note(tmp / 'README.md', 'this documentation')
    note(tmp / 'manifest.json', 'build record: input digest and file checksums')
    (tmp / 'README.md').write_text(docs.readme(config, variant, assembly, bom, files, key, slice_info))
    manifest = {
        'name': config.name, 'version': config.version, 'variant': variant, 'digest': key,
        'part-grimoire': __version__, 'warnings': warnings, 'slice': slice_info,
        'files': {rel: hashlib.md5((tmp / rel).read_bytes()).hexdigest()
                  for rel, _ in files['list'] if rel != 'manifest.json'},
    }
    (tmp / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    p.done()

    shutil.rmtree(dest, ignore_errors=True)
    tmp.rename(dest)
    for w in warnings:
        log(f'WARNING: {w}')
    return dest
