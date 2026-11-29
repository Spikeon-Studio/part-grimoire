import numpy as np
from badcad import cube
from PIL import Image

from partgrimoire import scrying
from partgrimoire.ritual import Scene, SceneObject


def scene(lines=()):
    return Scene('k', 't', (-50, 30), [SceneObject('a', cube(10, 10, 10), '#ff0000'),
                                        SceneObject('b', cube(4, 4, 4).move(20, 0, 0), '#00ff00')], list(lines))


def test_view_fits_the_points_with_a_margin():
    v = scrying.View(np.array([[0, 0, 0], [10, 0, 0], [0, 0, 10]]), (0, 0), size=100, margin=0)
    xy = v.project([[0, 0, 0], [10, 0, 10]])
    assert np.allclose(xy, [[0, 100], [100, 0]])
    assert (v.width, v.height) == (100, 100)


def test_square_view():
    v = scrying.View(np.array([[0, 0, 0], [40, 0, 10]]), (0, 0), size=100, square=True)
    assert v.width == v.height


def test_soft_render_draws_the_objects_edges_and_lines(tmp_path):
    s = scene([((25, 0, 0), (25, 0, 30))])
    v = scrying.View(scrying.scene_points([s]), s.camera, size=120)
    out = tmp_path / 'x.png'
    assert scrying.render(s, out, v, renderer='soft') == 'soft'
    img = np.asarray(Image.open(out))
    assert img.shape[2] == 4 and img[0, 0, 3] == 0
    covered = img[..., 3] > 0
    reds = covered & (img[..., 0] > 120) & (img[..., 1] < 60)
    greens = covered & (img[..., 1] > 120) & (img[..., 0] < 60)
    dark = covered & (img[..., :3].max(axis=2) < 90)
    assert reds.sum() > 500 and greens.sum() > 50 and dark.sum() > 50


def test_auto_renderer_gives_a_picture(tmp_path):
    s = scene()
    v = scrying.View(scrying.scene_points([s]), s.camera, size=80)
    out = tmp_path / 'y.png'
    assert scrying.render(s, out, v, renderer='auto', background='#ffffff') in ('gl', 'soft')
    assert Image.open(out).mode == 'RGB'


def test_edges_finds_borders_creases_and_depth_jumps():
    oid = np.zeros((6, 6))
    oid[:, 5] = 1
    normals = np.zeros((6, 6, 3))
    normals[..., 2] = 1
    normals[0, :] = (1, 0, 0)
    z = np.zeros((6, 6))
    z[5, :] = 1.0
    e = scrying.edges(normals, oid, z, 0.1)
    assert not e[2, 2]
    assert e[2, 4] and e[2, 5]
    assert e[0, 2] and e[1, 2]
    assert e[4, 2] and e[5, 2]
