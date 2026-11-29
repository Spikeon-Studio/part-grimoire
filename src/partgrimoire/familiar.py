import json
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
import zipfile
from pathlib import Path

DOCKER_IMAGE = 'ghcr.io/spikeon/bambu-studio-mcp:latest'
DOCKER_PROFILES = '/opt/bambu/squashfs-root/resources/profiles'
FLATPAK_APP = 'com.bambulab.BambuStudio'
SETTINGS = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'part-grimoire' / 'settings.toml'
CACHE = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache')) / 'part-grimoire'
TIMEOUT = 900


class FamiliarError(RuntimeError):
    pass


def settings():
    data = tomllib.loads(SETTINGS.read_text()) if SETTINGS.is_file() else {}
    out = dict(data.get('familiar', {}))
    if os.environ.get('PART_GRIMOIRE_FAMILIAR'):
        out['backend'] = os.environ['PART_GRIMOIRE_FAMILIAR']
    return out


class Familiar:
    def __init__(self, backend=None, command=None, profiles=None, image=None, timeout=TIMEOUT):
        s = settings()
        self.timeout = timeout
        self.backend = backend or s.get('backend') or detect()
        self.image = image or s.get('image', DOCKER_IMAGE)
        self.command = command or s.get('command')
        self._profiles = Path(profiles or s['profiles']) if (profiles or s.get('profiles')) else None
        if self.backend not in ('docker', 'flatpak', 'native'):
            raise FamiliarError(f'the familiar (Bambu Studio) is not installed (backend {self.backend!r}). Run ./install.sh, '
                             'or set [manifestation] enabled = false in the rubric.')
        if self.backend == 'native' and not self.command:
            raise FamiliarError(f'the native backend needs command = "<path to bambu-studio>" in {SETTINGS}')

    def run(self, args, workdir):
        workdir = Path(workdir).resolve()
        if self.backend == 'docker':
            cmd = ['docker', 'run', '--rm', '-u', f'{os.getuid()}:{os.getgid()}', '-v', f'{workdir}:/work',
                   '-w', '/work', self.image] + [a.replace(str(workdir), '/work') for a in args]
        elif self.backend == 'flatpak':
            cmd = _xvfb() + ['flatpak', 'run', f'--filesystem={workdir}', '--command=bambu-studio', FLATPAK_APP] + args
        else:
            cmd = _xvfb() + self.command.split() + args
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout, cwd=workdir)
        except subprocess.TimeoutExpired as e:
            raise FamiliarError(f'Bambu Studio did not stop in {self.timeout} s') from e
        except FileNotFoundError as e:
            raise FamiliarError(f'can not start Bambu Studio: {e}') from e

    def profiles(self):
        if self._profiles is None:
            self._profiles = self._find_profiles()
        return Presets(self._profiles)

    def _find_profiles(self):
        if self.backend == 'flatpak':
            r = subprocess.run(['flatpak', 'info', '--show-location', FLATPAK_APP], capture_output=True, text=True)
            path = Path(r.stdout.strip()) / 'files' / 'share' / 'BambuStudio' / 'profiles'
            if path.is_dir():
                return path
            raise FamiliarError(f'no Bambu Studio profiles in {path}')
        if self.backend == 'docker':
            r = subprocess.run(['docker', 'image', 'inspect', '-f', '{{.Id}}', self.image], capture_output=True, text=True)
            if r.returncode != 0:
                raise FamiliarError(f'the Docker image {self.image} is not on this computer: run ./install.sh')
            dest = CACHE / 'profiles' / r.stdout.strip().replace('sha256:', '')[:16]
            if not (dest / 'BBL').is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                tar = subprocess.run(['docker', 'run', '--rm', '--entrypoint', 'tar', self.image, '-C', DOCKER_PROFILES,
                                      '-c', 'BBL'], capture_output=True)
                if tar.returncode != 0:
                    raise FamiliarError('can not copy the profiles out of the Docker image: ' + tar.stderr.decode()[-400:])
                subprocess.run(['tar', '-x', '-C', str(dest)], input=tar.stdout, check=True)
            return dest
        raise FamiliarError(f'set profiles = "<the profiles folder of Bambu Studio>" in {SETTINGS}')


def detect():
    if shutil.which('docker'):
        r = subprocess.run(['docker', 'image', 'inspect', DOCKER_IMAGE], capture_output=True)
        if r.returncode == 0:
            return 'docker'
    if shutil.which('flatpak'):
        if subprocess.run(['flatpak', 'info', FLATPAK_APP], capture_output=True).returncode == 0:
            return 'flatpak'
    return 'none'


def _xvfb():
    if os.environ.get('DISPLAY') or not shutil.which('xvfb-run'):
        return []
    return ['xvfb-run', '-a']


class Presets:
    def __init__(self, root):
        self.index = {}
        for kind in ('machine', 'process', 'filament'):
            for f in sorted((Path(root) / 'BBL' / kind).rglob('*.json')):
                try:
                    d = json.loads(f.read_text())
                except (OSError, ValueError):
                    continue
                self.index[(kind, d.get('name', f.stem))] = d
        if not self.index:
            raise FamiliarError(f'{root}: no BBL profiles')

    def names(self, kind):
        return sorted(n for k, n in self.index if k == kind and self.index[(k, n)].get('instantiation') != 'false')

    def flat(self, kind, name):
        if (kind, name) not in self.index:
            raise FamiliarError(f'Bambu Studio has no {kind} profile {name!r}; `part-grimoire lore {kind}` lists them')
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


def write_settings(presets, printer, process, filament, color, workdir, overrides=None):
    process = presets.pick('process', process, printer)
    filament = presets.pick('filament', filament, printer)
    machine = presets.flat('machine', printer)
    machine['from'] = 'system'
    proc = presets.flat('process', process)
    proc.update({k: v if isinstance(v, list) else str(v) for k, v in (overrides or {}).items()})
    proc.update({'from': 'User', 'compatible_printers': [printer], 'compatible_printers_condition': ''})
    fil = presets.flat('filament', filament)
    fil.update({'from': 'system', 'compatible_printers': [printer], 'compatible_printers_condition': '',
                'filament_colour': [color], 'default_filament_colour': [color]})
    files = {}
    for key, data in (('machine', machine), ('process', proc), ('filament', fil)):
        files[key] = Path(workdir) / f'{key}.json'
        files[key].write_text(json.dumps(data, indent=1))
    return ['--load-settings', f'{files["machine"]};{files["process"]}', '--load-filaments', str(files['filament'])]


def manifest(familiar, stls, out_3mf, out_gcode, cfg):
    work = Path(tempfile.mkdtemp(prefix='part-grimoire-bambu-'))
    try:
        local = []
        for stl in stls:
            local.append(work / Path(stl).name)
            shutil.copyfile(stl, local[-1])
        args = write_settings(familiar.profiles(), cfg['printer'], cfg['process'], cfg['filament'], cfg['tincture'],
                              work, cfg.get('settings'))
        common = args + ['--arrange', '1' if cfg.get('arrange', True) else '0',
                         '--orient', '1' if cfg.get('orient', True) else '0']
        if cfg.get('bed_type'):
            common.append(f'--curr-bed-type={cfg["bed_type"]}')
        project = work / 'project.3mf'
        r = familiar.run(common + ['--export-3mf', str(project)] + [str(p) for p in local], work)
        if not project.is_file():
            raise FamiliarError('Bambu Studio did not make the print 3MF: ' + _errors(r))
        shutil.copyfile(project, out_3mf)
        info = None
        if out_gcode:
            sliced = work / 'sliced.3mf'
            r = familiar.run(common + ['--slice', '0', '--export-3mf', str(sliced)] + [str(p) for p in local], work)
            if not sliced.is_file():
                raise FamiliarError('Bambu Studio did not slice the talismans: ' + _errors(r))
            shutil.copyfile(sliced, out_gcode)
            info = slice_info(sliced)
        return info
    finally:
        shutil.rmtree(work, ignore_errors=True)


def slice_info(path):
    with zipfile.ZipFile(path) as z:
        if 'Metadata/slice_info.config' not in z.namelist():
            return None
        xml = z.read('Metadata/slice_info.config').decode()
    seconds = sum(float(v) for v in re.findall(r'key="prediction" value="([\d.]+)"', xml))
    grams = sum(float(v) for v in re.findall(r'key="weight" value="([\d.]+)"', xml))
    plates = len(re.findall(r'<plate>', xml))
    h, m = divmod(round(seconds / 60), 60)
    return {'seconds': seconds, 'time': f'{h} h {m} min', 'grams': grams, 'plates': plates}


def _errors(result):
    text = (result.stderr or '') + (result.stdout or '')
    lines = [ln for ln in text.splitlines() if re.search(r'error|fail|invalid', ln, re.I)]
    return '\n'.join(lines[-8:]) or text[-800:] or f'exit code {result.returncode}'
