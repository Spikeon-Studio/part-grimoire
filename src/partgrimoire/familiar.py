import io
import itertools
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import quoteattr, unescape

from . import beds

DOCKER_IMAGE = 'ghcr.io/spikeon/bambu-studio-mcp:latest'
DOCKER_PROFILES = '/opt/bambu/squashfs-root/resources/profiles'
FLATPAK_APP = 'com.bambulab.BambuStudio'
SETTINGS = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'part-grimoire' / 'settings.toml'
CACHE = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache')) / 'part-grimoire'
TIMEOUT = 900
PAUSE_GCODE = 'M400 U1'
WALLS = 'arachne'         # the wall generator of each print file
# The profiles folder relative to the folder of the binary or to its parent: Windows has it next to the .exe,
# macOS in Contents/Resources of the app.
PROFILE_DIRS = ('resources/profiles', 'Resources/profiles')


class Slicer:
    """One slicer that can be the familiar. All of them take the command line of Bambu Studio."""

    def __init__(self, key, label, vendor, flatpak, flatpak_command, linux, mac, windows, profile_dirs=(),
                 docker=False, env=None, url=''):
        self.key = key
        self.label = label
        self.vendor = vendor                    # the folder of the vendor profiles in the profiles folder
        self.flatpak = flatpak
        self.flatpak_command = flatpak_command
        self.linux = linux                      # the commands of a Linux install, found on the PATH
        self.mac = mac                          # (the app names, the binary in Contents/MacOS)
        self.windows = windows                  # (the folder names in Program Files, the .exe)
        self.profile_dirs = profile_dirs + PROFILE_DIRS
        self.docker = docker
        self.env = env or {}                    # the environment on Linux
        self.url = url


SLICERS = {
    'bambu': Slicer('bambu', 'Bambu Studio', 'BBL', FLATPAK_APP, 'bambu-studio', ('bambu-studio',),
                    (('BambuStudio.app',), 'BambuStudio'), (('Bambu Studio',), 'bambu-studio.exe'),
                    ('share/BambuStudio/profiles',), docker=True, url='https://bambulab.com/en/download/studio'),
    # Anycubic Slicer Next is the slicer of Anycubic printers and of Makeronline. On Linux, Anycubic publishes an
    # Ubuntu .deb, and the Flatpak is a repack of that .deb. The Linux binary needs a UTF-8 locale.
    'anycubic': Slicer('anycubic', 'Anycubic Slicer Next', 'Anycubic', 'com.anycubic.AnycubicSlicer',
                       'anycubic-slicer-wrapper', ('AnycubicSlicerNext',),
                       (('AnycubicSlicerNext.app', 'Anycubic Slicer Next.app'), 'AnycubicSlicerNext'),
                       (('AnycubicSlicerNext', 'Anycubic Slicer Next'), 'AnycubicSlicerNext.exe'),
                       ('share/AnycubicSlicerNext/resources/profiles',), env={'LC_ALL': 'C.UTF-8'},
                       url='https://www.anycubic.com/slicerNextDownload'),
}
DEFAULT = 'bambu'


class FamiliarError(RuntimeError):
    pass


def slicer(key=None):
    key = key or DEFAULT
    if key not in SLICERS:
        raise FamiliarError(f'there is no familiar {key!r}; use one of {", ".join(SLICERS)}')
    return SLICERS[key]


def settings(key=None):
    """The settings of one familiar. `[familiar]` is for Bambu Studio, `[familiar.<key>]` for the other familiars."""
    key = key or DEFAULT
    data = tomllib.loads(SETTINGS.read_text()) if SETTINGS.is_file() else {}
    table = data.get('familiar', {})
    if key == DEFAULT:
        out = {k: v for k, v in table.items() if not isinstance(v, dict)}
    else:
        out = dict(table.get(key, {}))
    if os.environ.get('PART_GRIMOIRE_FAMILIAR'):
        out['backend'] = os.environ['PART_GRIMOIRE_FAMILIAR']
    return out


SLICER_MEMORY = '12g'     # the default memory limit of the slicer


def slicer_memory():
    """The memory limit of the slicer, for example "12g". The PARTGRIMOIRE_SLICER_MEMORY variable changes it."""
    value = os.environ.get('PARTGRIMOIRE_SLICER_MEMORY', SLICER_MEMORY).strip().lower()
    if not re.fullmatch(r'\d+(\.\d+)?[kmg]?', value):
        raise FamiliarError(f'PARTGRIMOIRE_SLICER_MEMORY={value!r}: use a size such as 8g or 12000m')
    return value


def _memory_scope():
    """A systemd scope with the memory limit, on Linux with systemd. Other systems run the slicer with no limit."""
    bus = Path(os.environ.get('XDG_RUNTIME_DIR', '/nonexistent')) / 'bus'
    if not sys.platform.startswith('linux') or not shutil.which('systemd-run') or not bus.exists():
        return []
    limit = slicer_memory().upper()
    return ['systemd-run', '--user', '--scope', '--quiet', '-p', f'MemoryMax={limit}', '-p', 'MemorySwapMax=0']


def split_command(command):
    """The words of a command. A path to a file that exists is one word, also with spaces in it, as in
    C:\\Program Files\\Bambu Studio\\bambu-studio.exe."""
    if os.path.isfile(command):
        return [command]
    return shlex.split(command, posix=os.name != 'nt')


class Familiar:
    def __init__(self, backend=None, command=None, profiles=None, image=None, timeout=TIMEOUT, slicer=None):
        self.slicer = _slicer(slicer)
        s = settings(self.slicer.key)
        self.timeout = timeout
        self.backend = backend or s.get('backend') or detect(self.slicer.key)
        self.image = image or s.get('image', DOCKER_IMAGE)
        self.command = command or s.get('command') or find_native(self.slicer)
        self._profiles = Path(profiles or s['profiles']) if (profiles or s.get('profiles')) else None
        backends = ('docker', 'flatpak', 'native') if self.slicer.docker else ('flatpak', 'native')
        if self.backend not in backends:
            raise FamiliarError(f'the familiar ({self.label}) is not installed (backend {self.backend!r}). '
                                f'{install_hint(self.slicer)}, or set [manifestation] enabled = false in the rubric.')
        if self.backend == 'native' and not self.command:
            raise FamiliarError(f'the native backend needs command = "<path to {self.label}>" in '
                                f'{_table(self.slicer)} of {SETTINGS}')

    @property
    def label(self):
        return self.slicer.label

    def run(self, args, workdir):
        """Run the slicer. A memory limit (see `slicer_memory()`) stops a slicer that uses too much memory, before
        the computer runs out of memory and the kernel stops other programs."""
        workdir = Path(workdir).resolve()
        env = {**os.environ, **self.slicer.env} if sys.platform.startswith('linux') else None
        if self.backend == 'docker':
            user = ['-u', f'{os.getuid()}:{os.getgid()}'] if hasattr(os, 'getuid') else []
            limit = slicer_memory()
            cmd = ['docker', 'run', '--rm', '--memory', limit, '--memory-swap', limit] + user + \
                ['-v', f'{workdir}:/work', '-w', '/work', self.image] + [_in_container(a, workdir) for a in args]
        elif self.backend == 'flatpak':
            cmd = _memory_scope() + _xvfb() + ['flatpak', 'run', f'--filesystem={workdir}', f'--command={self.slicer.flatpak_command}',
                             self.slicer.flatpak] + args
        else:
            cmd = _memory_scope() + _xvfb() + split_command(self.command) + args
        try:
            return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace',
                                  timeout=self.timeout, cwd=workdir, env=env)
        except subprocess.TimeoutExpired as e:
            raise FamiliarError(f'{self.label} did not stop in {self.timeout} s') from e
        except FileNotFoundError as e:
            raise FamiliarError(f'can not start {self.label}: {e}') from e

    def profiles(self):
        if self._profiles is None:
            self._profiles = self._find_profiles()
        return Presets(self._profiles, self.slicer.vendor, self.label, self.slicer.key)

    def _find_profiles(self):
        vendor = self.slicer.vendor
        if self.backend == 'flatpak':
            r = subprocess.run(['flatpak', 'info', '--show-location', self.slicer.flatpak], capture_output=True,
                               text=True)
            paths = [Path(r.stdout.strip()) / 'files' / d for d in self.slicer.profile_dirs]
            for path in paths:
                if (path / vendor).is_dir():
                    return path
            raise FamiliarError(f'no {self.label} profiles in {paths[0]}')
        if self.backend == 'docker':
            r = subprocess.run(['docker', 'image', 'inspect', '-f', '{{.Id}}', self.image], capture_output=True, text=True)
            if r.returncode != 0:
                raise FamiliarError(f'the Docker image {self.image} is not on this computer: run ./install.sh')
            dest = CACHE / 'profiles' / r.stdout.strip().replace('sha256:', '')[:16]
            if not (dest / vendor).is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                tar = subprocess.run(['docker', 'run', '--rm', '--entrypoint', 'tar', self.image, '-C', DOCKER_PROFILES,
                                      '-c', vendor], capture_output=True)
                if tar.returncode != 0:
                    raise FamiliarError('can not copy the profiles out of the Docker image: ' + tar.stderr.decode()[-400:])
                with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as t:
                    if hasattr(tarfile, 'data_filter'):   # Python 3.11.4 and later
                        t.extractall(dest, filter='data')
                    else:
                        t.extractall(dest)
            return dest
        found = native_profiles(self.slicer, split_command(self.command)[0])
        if found:
            return found
        raise FamiliarError(f'set profiles = "<the profiles folder of {self.label}>" in {_table(self.slicer)} of '
                            f'{SETTINGS}')


def _in_container(arg, workdir):
    """A path in the work folder as the container sees it: /work, with forward slashes also on Windows."""
    if str(workdir) not in arg:
        return arg
    return arg.replace(str(workdir), '/work').replace('\\', '/')


def native_profiles(s, command):
    """The profiles folder of an install, next to the binary or above it: /usr/bin -> /usr/share/..., the folder of
    the .exe on Windows, Contents/MacOS -> Contents/Resources on macOS."""
    exe = Path(os.path.realpath(shutil.which(command) or command))
    for root in (exe.parent, exe.parent.parent):
        for d in s.profile_dirs:
            if (root / d / s.vendor).is_dir():
                return root / d
    return None


def find_native(s, platform=None):
    """The binary of the slicer in the default install place of this OS, or None."""
    platform = platform or sys.platform
    if platform == 'darwin':
        apps, exe = s.mac
        for base in (Path('/Applications'), Path.home() / 'Applications'):
            for app in apps:
                folder = base / app / 'Contents' / 'MacOS'
                if (folder / exe).is_file():
                    return str(folder / exe)
        return None
    if platform == 'win32':
        folders, exe = s.windows
        bases = [os.environ.get(v) for v in ('ProgramFiles', 'ProgramW6432', 'ProgramFiles(x86)')]
        bases.append(os.path.join(os.environ['LOCALAPPDATA'], 'Programs') if os.environ.get('LOCALAPPDATA') else None)
        for base in filter(None, bases):
            for folder in folders:
                path = Path(base) / folder / exe
                if path.is_file():
                    return str(path)
        return shutil.which(exe)
    return next(filter(None, (shutil.which(c) for c in s.linux)), None)


def _slicer(value):
    return value if isinstance(value, Slicer) else slicer(value)


def _table(s):
    return '[familiar]' if s.key == DEFAULT else f'[familiar.{s.key}]'


def install_hint(s, platform=None):
    platform = platform or sys.platform
    if not platform.startswith('linux'):
        return f'Install {s.label} from {s.url}'
    return 'Run ./install.sh' if s.key == DEFAULT else f'Run ./install.sh --{s.key} flatpak'


def detect(key=None):
    s = slicer(key)
    if s.docker and shutil.which('docker'):
        r = subprocess.run(['docker', 'image', 'inspect', DOCKER_IMAGE], capture_output=True)
        if r.returncode == 0:
            return 'docker'
    if shutil.which('flatpak'):
        if subprocess.run(['flatpak', 'info', s.flatpak], capture_output=True).returncode == 0:
            return 'flatpak'
    if find_native(s):
        return 'native'
    return 'none'


def _xvfb():
    if not sys.platform.startswith('linux') or os.environ.get('DISPLAY') or not shutil.which('xvfb-run'):
        return []
    return ['xvfb-run', '-a']


class Presets:
    def __init__(self, root, vendor='BBL', label='Bambu Studio', key=DEFAULT):
        self.label = label
        self.lore = '' if key == DEFAULT else f' --familiar {key}'
        self.index = {}
        for kind in ('machine', 'process', 'filament'):
            for f in sorted((Path(root) / vendor / kind).rglob('*.json')):
                try:
                    d = json.loads(f.read_text())
                except (OSError, ValueError):
                    continue
                self.index[(kind, d.get('name', f.stem))] = d
        if not self.index:
            raise FamiliarError(f'{root}: no {vendor} profiles')

    def names(self, kind):
        return sorted(n for k, n in self.index if k == kind and self.index[(k, n)].get('instantiation') != 'false')

    def flat(self, kind, name):
        if (kind, name) not in self.index:
            raise FamiliarError(f'{self.label} has no {kind} profile {name!r}; `part-grimoire lore {kind}{self.lore}` lists them')
        d = self.index[(kind, name)]
        out = dict(self.flat(kind, d['inherits'])) if d.get('inherits') else {}
        out.update(d)
        out.pop('inherits', None)
        return out

    def compatible(self, kind, name, printer):
        allowed = self.flat(kind, name).get('compatible_printers') or []
        return not allowed or printer in allowed

    def pick(self, kind, wanted, printer):
        if self.compatible(kind, wanted, printer):
            return wanted
        base = wanted.split(' @')[0]
        for name in self.names(kind):
            if name.split(' @')[0] == base and self.compatible(kind, name, printer):
                return name
        raise FamiliarError(f'no {kind} profile like {wanted!r} fits the printer {printer!r}')

    def pause_gcode(self, printer):
        """The G-code that stops the print on this printer, from its machine profile."""
        v = self.flat('machine', printer).get('machine_pause_gcode') or PAUSE_GCODE
        return (v[0] if isinstance(v, list) else v).strip() or PAUSE_GCODE


def setting_text(value):
    """An override from the rubric in the form of the profile files: text, with `1` and `0` for a boolean. The slicer
    reads the text `True` as `0`. In a list, this changes only the booleans and the numbers."""
    if isinstance(value, list):
        return [setting_text(v) if isinstance(v, (bool, int, float)) else v for v in value]
    return str(int(value)) if isinstance(value, bool) else str(value)


def write_settings(presets, printer, process, filament, color, workdir, overrides=None):
    """Write the settings files for the slicer, and return the arguments that load them. The wall generator is always
    Arachne. `different_settings_to_system` names the process settings that are not the same as in the system preset,
    in the form that the slicer uses in a project: one string for the process, the filament, and the machine."""
    changes = {k: setting_text(v) for k, v in (overrides or {}).items()}
    if changes.setdefault('wall_generator', WALLS) != WALLS:
        raise FamiliarError(f'[manifestation.settings] wall_generator = {changes["wall_generator"]!r}: each print file '
                            f'uses {WALLS!r}; remove the key from the rubric')
    process = presets.pick('process', process, printer)
    filament = presets.pick('filament', filament, printer)
    machine = presets.flat('machine', printer)
    machine['from'] = 'system'
    proc = presets.flat('process', process)
    changed = sorted(k for k, v in changes.items() if proc.get(k) != v)
    proc.update(changes)
    proc.update({'from': 'User', 'compatible_printers': [printer], 'compatible_printers_condition': '',
                 'different_settings_to_system': [';'.join(changed), '', '']})
    fil = presets.flat('filament', filament)
    fil.update({'from': 'system', 'compatible_printers': [printer], 'compatible_printers_condition': '',
                'filament_colour': [color], 'default_filament_colour': [color]})
    files = {}
    for key, data in (('machine', machine), ('process', proc), ('filament', fil)):
        files[key] = Path(workdir) / f'{key}.json'
        files[key].write_text(json.dumps(data, indent=1))
    return ['--load-settings', f'{files["machine"]};{files["process"]}', '--load-filaments', str(files['filament'])]


def check_walls(path, label, process):
    """Make sure that a print file from the slicer uses Arachne. `process` is the process settings file that the
    slicer read. If it names `wall_generator` as a change to the system preset, the print file must name it too."""
    try:
        with zipfile.ZipFile(path) as z:
            written = json.loads(z.read('Metadata/project_settings.config'))
    except (KeyError, ValueError, zipfile.BadZipFile) as e:
        raise FamiliarError(f'can not read the settings in the print file from {label}: {e}') from e
    walls = written.get('wall_generator')
    if walls != WALLS:
        raise FamiliarError(f'{label} wrote a print file with wall_generator = {walls!r}, not {WALLS!r}')

    def names(settings):
        return (settings.get('different_settings_to_system') or [''])[0].split(';')
    if 'wall_generator' in names(json.loads(Path(process).read_text())) and 'wall_generator' not in names(written):
        raise FamiliarError(f'{label} wrote a print file that does not name wall_generator in '
                            'different_settings_to_system')


def manifest(familiar, stls, out_3mf, out_gcode, cfg, pauses=None):
    """Make the print project, and slice it if out_gcode is given. `pauses` maps the file name of an STL to a list of
    (height, label): the print stops before the first layer above each height, so that you can put in an item.
    `cfg["plates"]` gives the position of each STL on its plate: [{file name: (x, y, turn)}, ...]."""
    work = Path(tempfile.mkdtemp(prefix='part-grimoire-bambu-'))
    try:
        local = []
        for stl in stls:
            local.append(work / Path(stl).name)
            shutil.copyfile(stl, local[-1])
        presets = familiar.profiles()
        args = write_settings(presets, cfg['printer'], cfg['process'], cfg['filament'], cfg['tincture'],
                              work, cfg.get('settings'))
        bed = [f'--curr-bed-type={cfg["bed_type"]}'] if cfg.get('bed_type') else []
        plates = cfg.get('plates') or []
        # with [[manifestation.plates]], the slicer arranges the parts only to make a valid project
        common = args + ['--arrange', '1' if plates or cfg.get('arrange', True) else '0',
                         '--orient', '1' if cfg.get('orient', True) and not plates else '0'] + bed
        project = work / 'project.3mf'
        r = familiar.run(common + ['--export-3mf', str(project)] + [str(p) for p in local], work)
        if not project.is_file():
            raise FamiliarError(f'{familiar.label} did not make the print 3MF: ' + _errors(r))
        if plates:
            beds.lay_out(project, plates, beds.bed_of(presets, cfg['printer']))
        stops = []
        if pauses:
            stops = add_pauses(project, pauses, layers(presets, cfg), presets.pause_gcode(cfg['printer']),
                               familiar.label)
        check_walls(project, familiar.label, work / 'process.json')
        repair_xml(project, out_3mf)
        info = None
        if out_gcode:
            sliced = work / 'sliced.3mf'
            if stops or plates:   # slice the project itself, so that the G-code has the pauses and the positions
                keep = ['--arrange', '0', '--orient', '0'] if plates else []
                r = familiar.run(args + bed + keep + ['--slice', '0', '--export-3mf', str(sliced), str(project)], work)
            else:
                r = familiar.run(common + ['--slice', '0', '--export-3mf', str(sliced)] + [str(p) for p in local], work)
            if not sliced.is_file():
                raise FamiliarError(f'{familiar.label} did not slice the talismans: ' + _errors(r))
            check_walls(sliced, familiar.label, work / 'process.json')
            repair_xml(sliced, out_gcode)
            info = slice_info(sliced)
            if plates and info is not None:
                for k, (want, got) in enumerate(itertools.zip_longest(plates, info['each']), start=1):
                    if set(want or ()) != set(got['files'] if got else ()):
                        raise FamiliarError(f'{familiar.label} did not keep the parts of plate {k}')
            if info is not None and stops:
                info['pauses'] = stops
        elif stops:
            info = {'pauses': stops}
        lost = beds.ignored(project, cfg.get('settings'))
        if lost:
            info = {**(info or {}), 'ignored': lost}
        return info
    finally:
        shutil.rmtree(work, ignore_errors=True)


def print_text(presets, cfg):
    """The most important print settings as text, from the process profile and its overrides."""
    proc = presets.flat('process', presets.pick('process', cfg['process'], cfg['printer']))
    proc['wall_generator'] = WALLS
    proc.update({k: setting_text(v) for k, v in (cfg.get('settings') or {}).items()})

    def value(key):
        v = proc.get(key)
        v = v[0] if isinstance(v, list) and v else v
        return '' if v is None else str(v)
    out = []
    if value('layer_height'):
        out.append(f'{float(value("layer_height")):g} mm layers')
    if value('wall_loops'):
        out.append(f'{value("wall_loops")} walls')
    if value('sparse_infill_density'):
        out.append(f'{value("sparse_infill_density")} infill ({value("sparse_infill_pattern")})')
    if value('wall_generator'):
        out.append(f'wall generator {value("wall_generator").title()}')
    if value('enable_support'):
        out.append('supports' if value('enable_support') == '1' else 'no supports')
    return ', '.join(out)


_METADATA = re.compile(r'^(\s*<metadata key="[^"]*" value=")(.*)("\s*/>\s*)$')
_AMP = re.compile(r'&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)')


def _escape_values(text):
    """Escape the quote marks and the ampersands in the values of the <metadata> lines. The Bambu Studio CLI writes a
    list value such as compatible_printers with raw quote marks, and the Bambu Studio window then refuses the file."""
    def fix(m):
        value = _AMP.sub('&amp;', m.group(2)).replace('"', '&quot;').replace('<', '&lt;')
        return m.group(1) + value + m.group(3)
    return ''.join(_METADATA.sub(fix, line) for line in text.splitlines(keepends=True))


def repair_xml(src, dst):
    """Copy the 3MF `src` to `dst`, with valid XML in each settings file that does not parse."""
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith(('.config', '.model', '.xml', '.rels')) and data.lstrip().startswith(b'<'):
                try:
                    ET.fromstring(data)
                except ET.ParseError:
                    fixed = _escape_values(data.decode('utf-8')).encode('utf-8')
                    ET.fromstring(fixed)    # a file that is still not valid is an error, not a silent copy
                    data = fixed
            zout.writestr(item, data)
    from . import plates
    plates.trim_object_settings(dst)    # MakerWorld can not read the full profile that the CLI puts in each object
    plates.add(dst)     # the CLI writes no plate pictures without OpenGL, and MakerWorld then refuses the file
    return Path(dst)


def layers(presets, cfg):
    """The height of the first layer and of the other layers, in mm, from the process profile and its overrides."""
    proc = presets.flat('process', presets.pick('process', cfg['process'], cfg['printer']))
    proc.update(cfg.get('settings') or {})

    def value(key, default):
        v = proc.get(key, default)
        return float(v[0] if isinstance(v, list) else v)
    return value('initial_layer_print_height', 0.2), value('layer_height', 0.2)


def pause_height(top, first, height):
    """The top of the layer that covers a pocket whose top is at `top`: the first layer whose middle is above it.
    The print stops before this layer."""
    k = max(1, math.ceil((top + height / 2 - 1e-3 - first) / height - 1e-9))
    return round(first + k * height, 3)


def add_pauses(project, pauses, layer, gcode=PAUSE_GCODE, label='Bambu Studio'):
    """Write the pauses into the custom G-code of the plates of a print project. `gcode` stops the printer.
    Return one entry for each pause: the plate, the height, and the items to put in."""
    with zipfile.ZipFile(project) as z:
        config = ET.fromstring(z.read('Metadata/model_settings.config'))
    names = {o.get('id'): next((m.get('value') for m in o.findall('metadata') if m.get('key') == 'name'), '')
             for o in config.findall('object')}
    plates = {}
    for plate in config.findall('plate'):
        pid = next(m.get('value') for m in plate.findall('metadata') if m.get('key') == 'plater_id')
        for inst in plate.findall('model_instance'):
            oid = next(m.get('value') for m in inst.findall('metadata') if m.get('key') == 'object_id')
            plates[names.get(oid, '')] = int(pid)
    stops = {}
    for stl, items in pauses.items():
        if stl not in plates:
            raise FamiliarError(f'{label} did not put {stl} on a plate, so the print has no pause for it')
        for top, item in items:
            stops.setdefault((plates[stl], pause_height(top, *layer)), []).append(item)
    out = []
    xml = ['<?xml version="1.0" encoding="utf-8"?>', '<custom_gcodes_per_layer>']
    for pid in sorted({p for p, _ in stops}):
        xml += ['<plate>', f'<plate_info id="{pid}"/>']
        for (p, z), labels in sorted(stops.items()):
            if p != pid:
                continue
            text = 'Put in: ' + ', '.join(sorted(set(f'{labels.count(n)} x {n}' for n in labels)))
            xml.append(f'<layer top_z="{z:g}" type="1" extruder="1" color="" extra={quoteattr(text)} '
                       f'gcode={quoteattr(gcode)}/>')
            out.append({'plate': pid, 'z': z, 'items': sorted(labels)})
        xml += ['<mode value="SingleExtruder"/>', '</plate>']
    xml.append('</custom_gcodes_per_layer>')
    tmp = project.with_suffix('.tmp')
    with zipfile.ZipFile(project) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename != 'Metadata/custom_gcode_per_layer.xml':
                zout.writestr(item, zin.read(item.filename))
        zout.writestr('Metadata/custom_gcode_per_layer.xml', '\n'.join(xml) + '\n')
    tmp.replace(project)
    return out


def slice_info(path):
    with zipfile.ZipFile(path) as z:
        if 'Metadata/slice_info.config' not in z.namelist():
            return None
        xml = z.read('Metadata/slice_info.config').decode()
    each = []
    for plate in xml.split('<plate>')[1:]:
        plate = plate.split('</plate>')[0]
        seconds = sum(float(v) for v in re.findall(r'key="prediction" value="([\d.]+)"', plate))
        each.append({'files': [unescape(n) for n in re.findall(r'<object [^>]*name="([^"]*)"', plate)],
                     'seconds': seconds, 'time': clock(seconds),
                     'grams': sum(float(v) for v in re.findall(r'key="weight" value="([\d.]+)"', plate))})
    seconds = sum(p['seconds'] for p in each)
    return {'seconds': seconds, 'time': clock(seconds), 'grams': sum(p['grams'] for p in each), 'plates': len(each),
            'each': each}


def clock(seconds):
    h, m = divmod(round(seconds / 60), 60)
    return f'{h} h {m} min'


def _errors(result):
    text = (result.stderr or '') + (result.stdout or '')
    lines = [ln for ln in text.splitlines() if re.search(r'error|fail|invalid', ln, re.I)]
    return '\n'.join(lines[-8:]) or text[-800:] or f'exit code {result.returncode}'
