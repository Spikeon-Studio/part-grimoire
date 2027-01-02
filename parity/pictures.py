"""Compare two pictures of the same scene.

The two versions make the same picture from two meshes that have different triangles. Thus some pixels on an edge are
different: the edge of a circle can be one pixel away. A pixel agrees if one of the 9 pixels around the same place in
the other picture has almost the same colour. The comparison examines the pixels of each picture.
"""
import numpy as np
from PIL import Image

NEAR = 24            # of 255: the largest difference of a colour that agrees
PIXELS = 2e-3        # the largest part of the visible pixels that can be different
SPOT = 30            # the largest number of different pixels in one square of 12 pixels
# the same limits for a picture with text: the two versions draw the edges of the letters with different programs
TEXT_PIXELS = 4e-3
TEXT_SPOT = 50


def read(path):
    """The colours of the picture on a white background, and the visible pixels."""
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.int16)
    alpha = a[..., 3:] / 255
    return np.dstack([a[..., :3] * alpha + 255 * (1 - alpha), a[..., 3]]).round().astype(np.int16)


def far(a, b):
    """The pixels of `a` that have no similar pixel near the same place in `b`."""
    h, w, _ = a.shape
    around = np.pad(b, ((1, 1), (1, 1), (0, 0)), mode='edge')
    best = np.full((h, w), 255, np.int16)
    for dy in range(3):
        for dx in range(3):
            best = np.minimum(best, np.abs(a - around[dy:dy + h, dx:dx + w]).max(axis=2))
    return best > NEAR


def picture_difference(path, want):
    """The part of the visible pixels that are different, and the largest number of them in one small square."""
    a, b = read(path), read(want)
    if a.shape != b.shape:
        raise ValueError(f'the size is {a.shape[1]} × {a.shape[0]}, not {b.shape[1]} × {b.shape[0]}')
    wrong = far(a, b) | far(b, a)
    seen = max(int((b[..., 3] > 0).sum()), 1)
    sums = np.pad(wrong.astype(int), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    n = min(12, *wrong.shape)
    spots = sums[n:, n:] - sums[:-n, n:] - sums[n:, :-n] + sums[:-n, :-n]
    return float(wrong.sum()) / seen, int(spots.max())
