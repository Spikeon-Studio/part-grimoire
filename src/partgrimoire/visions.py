import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from . import scrying
from .rubric import ViewSpec

FIT_PX = 160
AZ_STEPS = (0, 20, -20, 45, -45, 70, -70, 90, -90, 135, -135, 180)
ELEVATIONS = (30, 15, 45, 60, -20, -40)
JEV_PX = 480
JEV_RULES = {
    'objects': 'Every part and every hardware item that the step moves is clearly visible, and no part is fully '
               'covered by another part.',
    'destination': 'The hole, slot or face where each moved item goes is visible from the side where the item '
                   'goes in.',
    'lines': 'Each dash-dot line runs from its item to the place where the item goes, and no two lines lie on one '
             'another.',
}


class Resolved:
    def __init__(self, spec, stored):
        self.spec = spec
        self.stored = stored

    @property
    def camera(self):
        return self.spec.camera


def resolve(rubric, key, incantation_camera=None):
    stored = rubric.stored_view(key)
    if incantation_camera is not None:
        stored = stored.over(ViewSpec(camera=tuple(incantation_camera)))
    return Resolved(stored.over(rubric.default_view()), stored.camera is not None)


def candidates(base, below=True):
    az0, el0 = base
    out = []
    for el in ELEVATIONS:
        if el < 0 and not below:
            continue
        for da in AZ_STEPS:
            cam = ((az0 + da + 180) % 360 - 180, float(el))
            if cam not in out:
                out.append(cam)
    return out


def _angle(a, b):
    fa, fb = scrying.camera_axes(*a)[0], scrying.camera_axes(*b)[0]
    return float(np.degrees(np.arccos(np.clip(fa @ fb, -1, 1))))


def score(scene, camera, margin, renderer, zoom=1.0, center=None, base=None):
    points = scrying.scene_points([scene])
    view = scrying.View(points, camera, FIT_PX, margin, zoom=zoom, center=center)
    ids, _ = scrying.object_ids(scene, view, renderer)
    full = np.bincount(ids[ids >= 0], minlength=len(scene.objects))
    focus = scene.focus or list(range(len(scene.objects)))
    seen = []
    for i in focus:
        alone = type(scene)(scene.key, scene.title, camera, [scene.objects[i]], [], [0])
        alone_ids, _ = scrying.object_ids(alone, view, renderer)
        area = int((alone_ids >= 0).sum())
        seen.append(full[i] / area if area else 0.0)
    fill = float((ids >= 0).mean())
    value = 2.0 * min(seen) + float(np.mean(seen)) + 0.5 * min(fill / 0.25, 1.0)
    if base is not None:
        value -= 0.003 * _angle(camera, base)
    return value, {'min_visible': round(float(min(seen)), 3), 'mean_visible': round(float(np.mean(seen)), 3),
                   'fill': round(fill, 3)}


def fit(scene, base, margin, renderer='auto', zoom=1.0, center=None, below=True):
    ranked = []
    for cam in candidates(base, below):
        value, detail = score(scene, cam, margin, renderer, zoom, center, base)
        ranked.append((value, cam, detail))
    ranked.sort(key=lambda r: -r[0])
    return ranked


def jev_path(rubric):
    return Path(os.path.expanduser(os.environ.get('PART_GRIMOIRE_JEV') or rubric.scrying['jev']))


def jev_choose(scene, ranked, rubric, text, renderer, style, log=print):
    script = jev_path(rubric)
    count = max(2, rubric.scrying['candidates'])
    top = ranked[:count]
    if not script.is_file():
        log(f'  jev: {script} does not exist; the best fit camera stays')
        return None
    with tempfile.TemporaryDirectory(prefix='part-grimoire-jev-') as tmp:
        files = []
        points = scrying.scene_points([scene])
        for k, (_, cam, _) in enumerate(top):
            f = Path(tmp) / f'view-{k + 1}.png'
            scrying.render(scene, f, scrying.View(points, cam, JEV_PX, style.margin), renderer, style)
            files.append(str(f))
        questions = {key: {'type': 'noul', 'instructions': value} for key, value in JEV_RULES.items()}
        states = [{'text': f'Assembly step: {text}', 'images': [f]} for f in files]
        sp, qp, op = (Path(tmp) / n for n in ('states.json', 'questions.json', 'out.jsonl'))
        sp.write_text(json.dumps(states))
        qp.write_text(json.dumps(questions))
        res = subprocess.run([sys.executable if script.suffix == '.py' else str(script)] +
                             ([str(script)] if script.suffix == '.py' else []) +
                             ['batch', '--states', f'@{sp}', '--questions', f'@{qp}', '--out', str(op)],
                             capture_output=True, text=True)
        if res.returncode != 0 or not op.is_file():
            log(f'  jev: no answer ({(res.stderr or res.stdout).strip()[-200:]}); the best fit camera stays')
            return None
        best = None
        for line in op.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            try:
                value = float(np.prod([float(row['answers'][k]['noul']) for k in JEV_RULES]))
            except (KeyError, TypeError, ValueError):
                continue
            if best is None or value > best[0]:
                best = (value, int(row['index']))
    if best is None:
        log('  jev: no usable answer; the best fit camera stays')
        return None
    log(f'  jev: view {best[1] + 1} of {len(top)} (score {best[0]:.2f})')
    return top[best[1]][1]


def choose(scene, resolved, rubric, mode, text, renderer, style, log=print, label=None):
    spec = resolved.spec
    below = (label or '').startswith('rite:')
    ranked = fit(scene, spec.camera, style.margin, renderer, spec.zoom or 1.0, spec.center, below)
    camera = ranked[0][1]
    d = ranked[0][2]
    log(f'  {label or scene.key}: fit camera [{camera[0]:g}, {camera[1]:g}], every focus item at least '
        f'{d["min_visible"]:.0%} visible, {d["fill"]:.0%} of the picture filled')
    if mode == 'jev' and (label or '').startswith(('rite:', 'unveiling')):
        camera = jev_choose(scene, ranked, rubric, text, renderer, style, log) or camera
    return camera
