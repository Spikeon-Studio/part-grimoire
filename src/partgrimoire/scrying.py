import atexit
import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw


class RenderError(RuntimeError):
    pass


@dataclass(frozen=True)
class Style:
    supersample: int = 2
    margin: float = 0.06
    background: str = 'transparent'
    edge_color: str = '#2b2b2b'
    crease_angle: float = 35.0
    lines: bool = True
    line_color: str = '#4a4a4a'
    line_width: float = 2.0
    dash: tuple = (14.0, 4.0, 2.0, 4.0)

    @classmethod
    def of(cls, scrying):
        return cls(scrying['supersample'], scrying['margin'], scrying['background'], scrying['edge_color'],
                   scrying['crease_angle'], scrying['lines'], scrying['line_color'], scrying['line_width'],
                   tuple(scrying['dash']))


def camera_axes(azimuth, elevation):
    az, el = math.radians(azimuth), math.radians(elevation)
    eye = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
    forward = -eye
    right = np.cross(forward, [0, 0, 1.0])
    if np.linalg.norm(right) < 1e-6:
        right = np.array([math.cos(az), math.sin(az), 0.0])
    right /= np.linalg.norm(right)
    return forward, right, np.cross(right, forward)


class View:
    def __init__(self, points, camera, size=1200, margin=0.06, square=False, zoom=1.0, center=None):
        self.camera = tuple(camera)
        self.forward, self.right, self.up = camera_axes(*camera)
        p = np.asarray(points, float)
        u, v = p @ self.right, p @ self.up
        if center is None:
            self.cu, self.cv = (u.max() + u.min()) / 2, (v.max() + v.min()) / 2
        else:
            c = np.asarray(center, float)
            self.cu, self.cv = float(c @ self.right), float(c @ self.up)
        w = max(2 * np.abs(u - self.cu).max(), 1e-3)
        h = max(2 * np.abs(v - self.cv).max(), 1e-3)
        if square:
            w = h = max(w, h)
        pad = 2 * margin * max(w, h)
        px = size / max(w + pad, h + pad)
        self.width = max(16, int(round((w + pad) * px)))
        self.height = max(16, int(round((h + pad) * px)))
        self.px = px * (zoom or 1.0)
        depth = p @ self.forward
        self.near, self.far = depth.min() - 1.0, depth.max() + 1.0

    def project(self, points):
        p = np.atleast_2d(np.asarray(points, float))
        x = (p @ self.right - self.cu) * self.px + self.width / 2
        y = self.height / 2 - (p @ self.up - self.cv) * self.px
        return np.column_stack([x, y])

    def matrix(self):
        sx, sy = 2 * self.px / self.width, 2 * self.px / self.height
        sz = 2 / (self.far - self.near)
        m = np.zeros((4, 4))
        m[0, :3], m[0, 3] = self.right * sx, -self.cu * sx
        m[1, :3], m[1, 3] = self.up * sy, -self.cv * sy
        m[2, :3], m[2, 3] = self.forward * sz, -(self.near + self.far) / 2 * sz
        m[3, 3] = 1
        return m


def scene_points(scenes):
    pts = []
    for scene in scenes:
        for obj in scene.objects:
            if not obj.solid.is_empty():
                pts.append(obj.solid.mesh_arrays()[0])
        pts += [np.array(line) for line in scene.lines]
    return np.vstack(pts)


def hex_rgb(color):
    c = color.lstrip('#')
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def triangles(objects):
    pos, nrm, col, oid = [], [], [], []
    for k, obj in enumerate(objects):
        if obj.solid.is_empty():
            continue
        v, t = obj.solid.mesh_arrays()
        tri = v[t]
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        length = np.linalg.norm(n, axis=1, keepdims=True)
        keep = length[:, 0] > 1e-12
        pos.append(tri[keep])
        nrm.append(n[keep] / length[keep])
        col.append(np.tile(hex_rgb(obj.tincture or '#8f9296'), (keep.sum(), 1)))
        oid.append(np.full(keep.sum(), k, float))
    if not pos:
        raise RenderError('the scene has no geometry')
    return np.concatenate(pos), np.concatenate(nrm), np.concatenate(col), np.concatenate(oid)


def shade(normals, colors, view):
    key = 0.65 * view.right + 0.55 * view.up - 0.5 * view.forward
    fill = -0.6 * view.right + 0.2 * view.up - 0.7 * view.forward
    key, fill = key / np.linalg.norm(key), fill / np.linalg.norm(fill)
    n = np.where((normals @ view.forward)[:, None] > 0, -normals, normals)
    light = 0.42 + 0.55 * np.clip(n @ key, 0, 1) + 0.2 * np.clip(n @ fill, 0, 1)
    return np.clip(colors * light[:, None], 0, 1)


_VERTEX = """
#version 330
uniform mat4 mvp;
in vec3 pos; in vec3 nrm; in vec3 col; in float oid;
out vec3 v_col; out vec3 v_nrm; flat out float v_oid;
void main() { gl_Position = mvp * vec4(pos, 1.0); v_col = col; v_nrm = nrm; v_oid = oid; }
"""
_FRAGMENT = """
#version 330
in vec3 v_col; in vec3 v_nrm; flat in float v_oid;
layout(location=0) out vec4 o_col; layout(location=1) out vec4 o_aux;
void main() { o_col = vec4(v_col, 1.0); o_aux = vec4(normalize(v_nrm), v_oid); }
"""

_GL = {}


def _gl():
    if 'error' in _GL:
        raise RenderError(_GL['error'])
    if 'ctx' not in _GL:
        try:
            import moderngl
            ctx = moderngl.create_standalone_context(backend='egl')
        except Exception as e:  # noqa: BLE001 - any failure means no headless OpenGL
            _GL['error'] = f'no headless OpenGL (EGL) context: {e}'
            raise RenderError(_GL['error']) from e
        _GL['ctx'] = ctx
        _GL['prog'] = ctx.program(vertex_shader=_VERTEX, fragment_shader=_FRAGMENT)
        atexit.register(ctx.release)
    return _GL['ctx'], _GL['prog']


def _buffers_gl(pos, nrm, col, oid, view, w, h):
    import moderngl
    ctx, prog = _gl()
    prog['mvp'].write(view.matrix().T.astype('f4').tobytes())
    data = np.concatenate([pos.reshape(-1, 3), np.repeat(nrm, 3, 0), np.repeat(col, 3, 0),
                           np.repeat(oid, 3)[:, None]], axis=1).astype('f4')
    made = []
    try:
        buf = ctx.buffer(data.tobytes())
        vao = ctx.vertex_array(prog, [(buf, '3f 3f 3f 1f', 'pos', 'nrm', 'col', 'oid')])
        color = ctx.texture((w, h), 4, dtype='f4')
        aux = ctx.texture((w, h), 4, dtype='f4')
        depth = ctx.depth_texture((w, h))
        fbo = ctx.framebuffer([color, aux], depth)
        made += [buf, vao, color, aux, depth, fbo]
        fbo.use()
        fbo.clear(0, 0, 0, 0, depth=1.0)
        ctx.enable(moderngl.DEPTH_TEST)
        vao.render(moderngl.TRIANGLES)
        rgba = np.frombuffer(color.read(), 'f4').reshape(h, w, 4)[::-1]
        aux_px = np.frombuffer(aux.read(), 'f4').reshape(h, w, 4)[::-1]
        z = np.frombuffer(depth.read(), 'f4').reshape(h, w)[::-1]
    finally:
        for obj in reversed(made):
            obj.release()
    mask = z < 1.0
    oid_px = np.where(mask, aux_px[..., 3], -1)
    return rgba[..., :3], aux_px[..., :3], oid_px, np.where(mask, z, np.inf), mask


def _buffers_soft(pos, nrm, col, oid, view, w, h):
    rgb = np.zeros((h, w, 3))
    nbuf = np.zeros((h, w, 3))
    obuf = np.full((h, w), -1.0)
    zbuf = np.full((h, w), np.inf)
    flat = pos.reshape(-1, 3)
    xy = view.project(flat).reshape(-1, 3, 2) * np.array([w / view.width, h / view.height])
    z = ((flat @ view.forward - view.near) / (view.far - view.near)).reshape(-1, 3)
    for t in range(len(pos)):
        (x0, y0), (x1, y1), (x2, y2) = xy[t]
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-9:
            continue
        lo_x, hi_x = max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, w)
        lo_y, hi_y = max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, h)
        if lo_x >= hi_x or lo_y >= hi_y:
            continue
        gx, gy = np.meshgrid(np.arange(lo_x, hi_x) + 0.5, np.arange(lo_y, hi_y) + 0.5)
        b1 = ((gx - x0) * (y2 - y0) - (x2 - x0) * (gy - y0)) / area
        b2 = ((x1 - x0) * (gy - y0) - (gx - x0) * (y1 - y0)) / area
        b0 = 1 - b1 - b2
        inside = (b0 >= 0) & (b1 >= 0) & (b2 >= 0)
        depth = b0 * z[t, 0] + b1 * z[t, 1] + b2 * z[t, 2]
        sub = zbuf[lo_y:hi_y, lo_x:hi_x]
        win = inside & (depth < sub)
        sub[win] = depth[win]
        rgb[lo_y:hi_y, lo_x:hi_x][win] = col[t]
        nbuf[lo_y:hi_y, lo_x:hi_x][win] = nrm[t]
        obuf[lo_y:hi_y, lo_x:hi_x][win] = oid[t]
    return rgb, nbuf, obuf, zbuf, np.isfinite(zbuf)


def _buffers(pos, nrm, col, oid, view, w, h, renderer):
    if renderer in ('auto', 'gl'):
        try:
            return _buffers_gl(pos, nrm, col, oid, view, w, h), 'gl'
        except (RenderError, ImportError):
            if renderer == 'gl':
                raise
    return _buffers_soft(pos, nrm, col, oid, view, w, h), 'soft'


def edges(normals, oid, z, depth_step, crease_angle=35.0):
    e = np.zeros(oid.shape, bool)
    cos_crease = math.cos(math.radians(crease_angle))
    for a, b in (((slice(None), slice(1, None)), (slice(None), slice(None, -1))),
                 ((slice(1, None), slice(None)), (slice(None, -1), slice(None)))):
        diff = oid[a] != oid[b]
        both = (oid[a] >= 0) & (oid[b] >= 0)
        with np.errstate(invalid='ignore'):
            jump = both & (np.abs(z[a] - z[b]) > depth_step)
        crease = both & (np.sum(normals[a] * normals[b], axis=-1) < cos_crease)
        hit = diff | jump | crease
        e[a] |= hit
        e[b] |= hit
    return e


def render(scene, path, view, renderer='auto', style=Style()):
    ss = max(1, style.supersample)
    w, h = view.width * ss, view.height * ss
    pos, nrm, col, oid = triangles(scene.objects)
    col = shade(nrm, col, view)
    (rgb, normals, oid_px, z, mask), used = _buffers(pos, nrm, col, oid, view, w, h, renderer)
    depth_px = 1.5 / (view.px * ss) / (view.far - view.near)
    edge = edges(normals, oid_px, z, max(depth_px * 6, 1e-5), style.crease_angle)
    img = np.zeros((h, w, 4), np.uint8)
    img[..., :3] = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    img[..., 3] = np.where(mask, 255, 0)
    img[edge, :3] = [round(c * 255) for c in hex_rgb(style.edge_color)]
    img[edge, 3] = 255
    out = Image.fromarray(img, 'RGBA')
    if style.lines:
        _draw_lines(out, scene.lines, view, ss, style)
    out = out.resize((view.width, view.height), Image.LANCZOS)
    if style.background != 'transparent':
        base = Image.new('RGBA', out.size, style.background)
        base.alpha_composite(out)
        out = base.convert('RGB')
    out.save(path)
    return used


def object_ids(scene, view, renderer='auto'):
    pos, nrm, col, oid = triangles(scene.objects)
    (_, _, oid_px, _, _), used = _buffers(pos, nrm, col, oid, view, view.width, view.height, renderer)
    return oid_px.astype(int), used


def _draw_lines(img, lines, view, ss, style):
    if not lines:
        return
    draw = ImageDraw.Draw(img)
    width = max(1, round(style.line_width * ss))
    pattern = [d * ss for d in style.dash]
    fill = tuple(round(c * 255) for c in hex_rgb(style.line_color)) + (255,)
    for start, end in lines:
        (x0, y0), (x1, y1) = view.project([start, end]) * ss
        length = math.hypot(x1 - x0, y1 - y0)
        if length < 1:
            continue
        ux, uy = (x1 - x0) / length, (y1 - y0) / length
        t, k = 0.0, 0
        while t < length:
            seg = pattern[k % len(pattern)]
            if k % 2 == 0:
                t1 = min(t + seg, length)
                draw.line([(x0 + ux * t, y0 + uy * t), (x0 + ux * t1, y0 + uy * t1)], fill=fill, width=width)
            t += seg
            k += 1


def one(name, solid, tincture, camera):
    from .ritual import Scene, SceneObject
    return Scene(name, name, camera, [SceneObject(name, solid, tincture)], [], [0])
