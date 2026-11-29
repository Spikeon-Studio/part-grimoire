#!/usr/bin/env python3
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'docs' / 'assets'
SCROLL = ASSETS / 'scroll.png'
FONT = ASSETS / 'fonts' / 'UncialAntiqua-Regular.ttf'
OUT = ASSETS / 'headers'
WIDTH = 1600
GOLD = ((238, 196, 104), (186, 128, 46), (98, 60, 20))
STEEL = ((196, 198, 198), (118, 120, 124), (56, 58, 62))
RIM = (170, 116, 40)
OUTLINE = (30, 19, 10)
SHADOW = (30, 18, 6, 120)
TEXT_BOX = (0.065, 0.80)
TEXT_HEIGHT = 0.36

TITLES = {
    'index': 'Part Grimoire',
    'getting-started': 'Get Started',
    'incantation': 'The Incantation',
    'scrying': 'Scrying & Cameras',
    'reagents': 'Reagents',
    'familiar': 'The Familiar',
    'page': 'The Page',
    'glossary': 'Glossary',
    'troubleshooting': 'Troubleshooting',
    'rubric': 'Rubric Reference',
    'cli': 'Command Reference',
}


def _mask(size, at, text, font, stroke=0):
    mask = Image.new('L', size, 0)
    ImageDraw.Draw(mask).text(at, text, font=font, fill=255, stroke_width=stroke, stroke_fill=255)
    return mask


def _gradient(height, top, bottom, stops):
    rows = np.linspace(0, 1, height)[:, None]
    t = np.clip((rows - top) / max(bottom - top, 1e-6), 0, 1)
    a, b, c = (np.array(x, float) for x in stops)
    return np.where(t < 0.5, a + (b - a) * (t / 0.5), b + (c - b) * ((t - 0.5) / 0.5))


def _metal(size, words, font, y, fsize):
    w, h = size
    face = np.zeros((h, w, 3))
    cover = np.zeros((h, w))
    for text, at, stops in words:
        m = np.asarray(_mask(size, at, text, font), float) / 255
        x0, y0, x1, y1 = font.getbbox(text)
        grad = _gradient(h, (at[1] + y0) / h, (at[1] + y1) / h, stops)
        face += m[..., None] * np.repeat(grad[:, None, :], w, axis=1)
        cover += m
    return face, np.clip(cover, 0, 1)


def header(title):
    scroll = Image.open(SCROLL).convert('RGBA')
    scroll = scroll.resize((WIDTH, round(WIDTH * scroll.height / scroll.width)), Image.LANCZOS)
    w, h = scroll.size
    left, right = (round(f * w) for f in TEXT_BOX)
    size = round(h * TEXT_HEIGHT)
    font = ImageFont.truetype(str(FONT), size)
    while font.getlength(title) > right - left and size > 10:
        size -= 2
        font = ImageFont.truetype(str(FONT), size)
    x0, y0, x1, y1 = font.getbbox(title)
    x, y = left - x0, h / 2 - (y0 + y1) / 2
    first, _, rest = title.partition(' ')
    words = [(first, (x, y), GOLD)]
    if rest:
        words.append((rest, (x + font.getlength(first + ' '), y), STEEL))

    outline_w, rim_w = max(2, round(size * 0.055)), max(1, round(size * 0.03))
    outer = _mask(scroll.size, (x, y), title, font, outline_w)
    shadow = Image.new('RGBA', scroll.size, SHADOW[:3] + (0,))
    shadow.putalpha(ImageChops.offset(outer, round(size * 0.04), round(size * 0.06))
                    .filter(ImageFilter.GaussianBlur(size * 0.05)).point(lambda v: v * SHADOW[3] // 255))
    scroll.alpha_composite(shadow)
    dark = Image.new('RGBA', scroll.size, OUTLINE + (0,))
    dark.putalpha(outer)
    scroll.alpha_composite(dark)

    face, cover = _metal(scroll.size, words, font, y, size)
    inner = np.asarray(Image.fromarray((cover * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * rim_w + 1)),
                       float) / 255
    rim = np.clip(cover - inner, 0, 1)
    height = np.asarray(Image.fromarray((cover * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(size * 0.045)), float) / 255
    gy, gx = np.gradient(height)
    light = np.clip(-(gx + gy) * size * 0.6, -1, 1)
    noise = np.random.default_rng(7).normal(0, 6, face.shape[:2])[..., None]
    color = face + rim[..., None] * (np.array(RIM, float) - face) * 0.85
    color = color + np.where(light[..., None] > 0, (255 - color) * light[..., None] * 0.35,
                             color * light[..., None] * 0.6) + noise * cover[..., None]
    metal = np.dstack([np.clip(color, 0, 255), cover * 255]).astype(np.uint8)
    scroll.alpha_composite(Image.fromarray(metal, 'RGBA'))
    return scroll


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, title in TITLES.items():
        path = OUT / f'{name}.png'
        header(title).quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG).save(
            path, optimize=True)
        print(path.relative_to(ROOT), path.stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
