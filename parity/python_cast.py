"""Cast a chapter with the Python version for a comparison. The parameters are those of `python -m partgrimoire`.

This program changes three things:
- The Python version fills a flat face with the color of the edge lines if the camera sees it almost from the side. The
  Blood version does not have this fault. Here Python also gives the face its correct color.
- The Python version does not read the key `include` of a profile of the slicer, so its print files do not have the start
  G-code of the printer. Here Python also reads it.
- Python makes each picture in its own process, because one after the other needs many minutes.
"""
import math
import os
import sys
import traceback
import warnings

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')

import numpy as np
from badcad import Solid
from partgrimoire import cast, cli, familiar, guide, scrying

PROCESSES = int(os.environ.get('PARITY_PROCESSES', 6))      # for each chapter
# the points of a Python mesh have an error of about 0.00001 mm
SAME_PLANE = 1e-4       # mm: the largest distance between the planes of two triangles of one flat face
SAME_DIRECTION = 1e-7   # the largest difference between 1 and the cosine of the angle between them
jobs = []
picture = {}


def remember_triangles(buffers):
    """Keep the triangle of each pixel for `edges`."""
    def run(pos, nrm, col, oid, view, w, h, renderer):
        (rgb, normals, shows, z, mask), used = buffers(pos, nrm, col, np.arange(len(pos), dtype=float), view, w, h, renderer)
        picture.update(shows=np.maximum(shows, 0).astype(int), corner=pos[:, 0], normal=nrm)
        return (rgb, normals, np.where(mask, oid[picture['shows']], -1.0), z, mask), used
    return run


def edges(normals, oid, z, depth_step, crease_angle=35.0):
    """The same as `scrying.edges`, but two pixels of one flat face have no edge between them. See `edges.blood`."""
    shows, corner, normal = picture['shows'], picture['corner'], picture['normal']
    e = np.zeros(oid.shape, bool)
    cos_crease = math.cos(math.radians(crease_angle))
    for a, b in (((slice(None), slice(1, None)), (slice(None), slice(None, -1))),
                 ((slice(1, None), slice(None)), (slice(None, -1), slice(None)))):
        s, t = shows[a], shows[b]
        both = (oid[a] >= 0) & (oid[b] >= 0)
        cosine = np.sum(normal[s] * normal[t], axis=-1)
        apart = np.abs(np.sum(normal[s] * (corner[t] - corner[s]), axis=-1))
        flat = (s == t) | (cosine > 1 - SAME_DIRECTION) & (apart < SAME_PLANE)
        with np.errstate(invalid='ignore'):
            jump = both & (np.abs(z[a] - z[b]) > depth_step) & ~flat
        hit = (oid[a] != oid[b]) | jump | both & (cosine < cos_crease)
        e[a] |= hit
        e[b] |= hit
    return e


def with_templates(flat):
    """The same as `Presets.flat`, but with the values of the profiles that `include` names. See `presets.blood`."""
    def run(presets, kind, name):
        profile = presets.index.get((kind, name), {})
        if not profile.get('include'):
            return flat(presets, kind, name)
        out = run(presets, kind, profile['inherits']) if profile.get('inherits') else {}
        for template in profile['include']:
            out.update(flat(presets, kind, template))
        out.update(profile)
        for key in ('include', 'inherits'):
            out.pop(key, None)
        return out
    return run


def wait(most=0):
    while len(jobs) > most:
        pid, status = os.waitpid(jobs.pop(0), 0)
        if status:
            sys.exit(f'the process {pid} did not make its picture')


def keep_mesh(arrays):
    """A solid makes its mesh with threads. A new process does not have them, so it must find the mesh of the first process."""
    def run(solid):
        if not hasattr(solid, 'kept_mesh'):
            solid.kept_mesh = arrays(solid)
        return solid.kept_mesh
    return run


def in_process(draw, solids, result=None):
    """Run a function that only writes a picture in a different process. `solids` gives the solids that the picture shows."""
    def run(*args):
        for solid in solids(*args):
            if not solid.is_empty():
                solid.mesh_arrays()
        wait(PROCESSES - 1)
        sys.stdout.flush()
        pid = os.fork()
        if pid:
            jobs.append(pid)
            return result
        code = 1
        try:
            draw(*args)
            code = 0
        except BaseException:
            traceback.print_exc()
        finally:
            sys.stderr.flush()
            os._exit(code)
    return run


def after_the_pictures(function):
    def run(*args, **options):
        wait()
        return function(*args, **options)
    return run


if __name__ == '__main__':
    scrying._buffers = remember_triangles(scrying._buffers)
    scrying.edges = edges
    familiar.Presets.flat = with_templates(familiar.Presets.flat)
    Solid.mesh_arrays = keep_mesh(Solid.mesh_arrays)
    cast.Seer.render = in_process(cast.Seer.render, lambda seer, scene, *_: [o.solid for o in scene.objects], 'soft')
    cast.draw_figure = in_process(cast.draw_figure, lambda seer, name, figure, path: [solid for _, solid, _ in figure.objects])
    cast.Progress.stage = after_the_pictures(cast.Progress.stage)
    guide.Guide.html = after_the_pictures(guide.Guide.html)
    # the new processes do not start threads (see `keep_mesh`)
    warnings.filterwarnings('ignore', message='.*use of fork', category=DeprecationWarning)
    sys.exit(cli.main())
