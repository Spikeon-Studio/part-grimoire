"""Find and read the files of a page: the folders, the pictures, and the summary. The MCP tools use these."""
import functools
import io
import json
from pathlib import Path

from mcp.server.mcpserver import Image
from mcp.server.mcpserver.exceptions import ToolError

from . import cast as cast_mod
from . import layout as L

PICTURES = 'sigil, unveiling, numbered, talisman:<name>, rite:<key>, wiring:<key>, or figure:<name>'
PARTS = ('colophon', 'reagents', 'readme', 'files')


def guarded(fn):
    """Keep the text of an error, because Claude needs it to fix a rubric or an incantation.

    The SDK hides the text of an unexpected error. This server runs on the computer of the user, with the files of
    the user, so the text is safe to show."""
    @functools.wraps(fn)
    def run(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ToolError:
            raise
        except Exception as e:  # noqa: BLE001 - give Claude the message of each failure
            raise ToolError(f'{type(e).__name__}: {e}') from e
    return run


class PageError(ValueError):
    """The path is not a page, and not a chapter with pages."""


def pages_of(path):
    """The page folders at a path: the page itself, or the cast pages of a chapter."""
    path = Path(path).expanduser().resolve()
    if (path / L.RECORD).is_file():
        return [path]
    if path.is_file():
        path = path.parent
    found = [*path.glob(f'*/{L.RECORD}'), *path.glob(f'*/*/{L.RECORD}')]
    pages = sorted(p.parent for p in found if not p.parent.name.startswith('.'))
    if not pages:
        raise PageError(f'{path} is not a page and has no cast pages: cast the chapter first')
    return pages


def picture_path(page, picture):
    """The file of one picture of a page."""
    page = Path(page)
    kind, _, name = picture.partition(':')
    if kind == 'sigil' and not name:
        path = page / L.THUMBNAIL
    elif kind == 'unveiling' and not name:
        path = page / L.EXPLODED
    elif kind == 'numbered' and not name:
        path = page / L.NUMBERED
    elif kind == 'figure' and name:
        path = page / L.FIGURES / f'{name}.png'
    elif kind == 'talisman' and name:
        path = page / L.PART_IMAGES / f'{name}.png'
    elif kind in ('rite', 'wiring') and name:
        folder = page / (L.STEP_IMAGES if kind == 'rite' else L.WIRING_IMAGES)
        found = sorted(folder.glob(f'[0-9]*-{name}.png'))
        path = found[0] if found else folder / f'NN-{name}.png'
    else:
        raise PageError(f'picture {picture!r}: use {PICTURES}')
    if not path.is_file():
        raise PageError(f'{page} has no {picture} picture. It has: {", ".join(list_pictures(page)) or "none"}')
    return path


def list_pictures(page):
    """The names of all the pictures of a page, in the form that `view` takes."""
    page = Path(page)
    names = [k for k, rel in (('sigil', L.THUMBNAIL), ('unveiling', L.EXPLODED),
                                 ('numbered', L.NUMBERED)) if (page / rel).is_file()]
    names += [f'talisman:{p.stem}' for p in sorted((page / L.PART_IMAGES).glob('*.png'))]
    for kind, folder in (('rite', L.STEP_IMAGES), ('wiring', L.WIRING_IMAGES)):
        names += [f'{kind}:{p.stem.split("-", 1)[1]}' for p in sorted((page / folder).glob('*.png')) if '-' in p.stem]
    names += [f'figure:{p.stem}' for p in sorted((page / L.FIGURES).glob('*.png'))]
    return names


def small_image(path, max_px):
    """A copy of a picture with its long side at most max_px pixels, as an MCP image."""
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        im.thumbnail((max_px, max_px))
        out = io.BytesIO()
        im.save(out, format='PNG', optimize=True)
    return Image(data=out.getvalue(), format='png')


def summary(page):
    """The important facts of a page, from its colophon and reagent list."""
    colophon = json.loads((page / L.RECORD).read_text())
    reagents_file = page / L.BOM_JSON
    reagents = json.loads(reagents_file.read_text()) if reagents_file.is_file() else {}
    spell = cast_mod.spell_path(page)
    return {'page': str(page), 'spell': str(spell) if spell.exists() else None, 'aspect': colophon.get('variant'),
            'warnings': colophon.get('warnings', []), 'slice': colophon.get('slice'),
            'reagent_total': reagents.get('total'), 'unpriced': reagents.get('unpriced', []),
            'guide': next((str(page / g) for g in (L.GUIDE_PDF, L.GUIDE_HTML) if (page / g).is_file()), None),
            'pictures': list_pictures(page)}
