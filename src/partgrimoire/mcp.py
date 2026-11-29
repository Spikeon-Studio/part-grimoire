"""The MCP server of part-grimoire: `part-grimoire mcp` serves these tools over stdio.

Each tool calls the Python API in this process. The tools take paths on this computer. The SDK runs each tool in
a worker thread, and it sends all other output on stdout to stderr while it serves.
"""
import functools
import io
import json
from pathlib import Path

from mcp.server.mcpserver import Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import __version__, api
from . import cast as cast_mod

INSTRUCTIONS = """part-grimoire casts a chapter (a folder with rubric.toml and an incantation, a Python file of badcad
code) into a page: STL, STEP, DXF glyphs, pictures, Bambu Studio print files, a reagent list (BOM), and text.

Do the steps in this sequence: augur (check the dependencies), inscribe (a new chapter with an example part),
edit the rubric and the incantation, scry (fast, no files), cast, then read_page and view.
A cast can take minutes. Give manifest=false to skip Bambu Studio while you change the part.
After a cast, tell the user the warnings of each page, and show the sigil and the unveiling.
The grimoire terms: a talisman is a printed piece, a reagent is a hardware item, a rite is an assembly step,
the familiar is Bambu Studio, the sigil is the thumbnail, the unveiling is the exploded view of all the rites."""

PICTURES = 'sigil, unveiling, talisman:<name>, or rite:<key>'
PARTS = ('colophon', 'reagents', 'readme', 'files')

server = MCPServer('part-grimoire', version=__version__, instructions=INSTRUCTIONS)


def tool(**options):
    """Register a tool. An error keeps its text, because Claude needs it to fix a rubric or an incantation.

    The SDK hides the text of an unexpected error. This server runs on the computer of the user, with the files of
    the user, so the text is safe to show."""
    def register(fn):
        @functools.wraps(fn)
        def run(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except ToolError:
                raise
            except Exception as e:  # noqa: BLE001 - give Claude the message of each failure
                raise ToolError(f'{type(e).__name__}: {e}') from e
        return server.tool(**options)(run)
    return register


class PageError(ValueError):
    """The path is not a page, and not a chapter with pages."""


def pages_of(path):
    """The page folders at a path: the page itself, or the cast pages of a chapter."""
    path = Path(path).expanduser().resolve()
    if (path / 'colophon.json').is_file():
        return [path]
    if path.is_file():
        path = path.parent
    found = [*path.glob('*/colophon.json'), *path.glob('*/*/colophon.json')]
    pages = sorted(p.parent for p in found if not p.parent.name.startswith('.'))
    if not pages:
        raise PageError(f'{path} is not a page and has no cast pages: cast the chapter first')
    return pages


def picture_path(page, picture):
    """The file of one picture of a page."""
    folder = Path(page) / 'illuminations'
    kind, _, name = picture.partition(':')
    if kind in ('sigil', 'unveiling') and not name:
        path = folder / f'{kind}.png'
    elif kind == 'talisman' and name:
        path = folder / 'talismans' / f'{name}.png'
    elif kind == 'rite' and name:
        found = sorted((folder / 'rites').glob(f'[0-9]*-{name}.png'))
        path = found[0] if found else folder / 'rites' / f'NN-{name}.png'
    else:
        raise PageError(f'picture {picture!r}: use {PICTURES}')
    if not path.is_file():
        raise PageError(f'{page} has no {picture} picture. It has: {", ".join(list_pictures(page)) or "none"}')
    return path


def list_pictures(page):
    """The names of all the pictures of a page, in the form that `view` takes."""
    folder = Path(page) / 'illuminations'
    names = [k for k in ('sigil', 'unveiling') if (folder / f'{k}.png').is_file()]
    names += [f'talisman:{p.stem}' for p in sorted((folder / 'talismans').glob('*.png'))]
    names += [f'rite:{p.stem.split("-", 1)[1]}' for p in sorted((folder / 'rites').glob('*.png')) if '-' in p.stem]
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
    colophon = json.loads((page / 'colophon.json').read_text())
    reagents_file = page / 'reagents.json'
    reagents = json.loads(reagents_file.read_text()) if reagents_file.is_file() else {}
    spell = cast_mod.spell_path(page)
    return {'page': str(page), 'spell': str(spell) if spell.exists() else None, 'aspect': colophon.get('aspect'),
            'warnings': colophon.get('warnings', []), 'slice': colophon.get('slice'),
            'reagent_total': reagents.get('total'), 'unpriced': reagents.get('unpriced', []),
            'pictures': list_pictures(page)}


@tool()
def augur() -> dict:
    """Check that this computer has all the dependencies of part-grimoire. A row with ok=false and required=true
    is a missing dependency. Do this first."""
    return api.augur()


@tool()
def inscribe(folder: str, name: str | None = None) -> dict:
    """Make a new chapter in an empty or new folder: rubric.toml and <name>.py with an example part (a box, a cap,
    and four screws). Change the example after this. The name is the folder name if you do not give one."""
    rubric, incantation = api.inscribe(Path(folder).expanduser(), name)
    return {'rubric': str(rubric.resolve()), 'incantation': str(incantation.resolve())}


@tool()
def scry(chapter: str) -> dict:
    """Read a chapter with no files. For each aspect: the talismans (exact or mesh, volume), the rites (item count),
    the reagent cost, and the reagents with no price. It is fast: do it before each cast."""
    return api.scry(Path(chapter).expanduser())


@tool(structured_output=False)
def cast(chapter: str, aspects: dict[str, str] | None = None, force: bool = False, manifest: bool = True,
         renderer: str | None = None, auto: str | None = None, allow_mesh: bool = False, sigil_px: int = 384) -> list:
    """Cast a chapter: make the page and the spell (zip) of each aspect. It can take minutes.

    aspects: cast only these aspects, for example {"cable": "8"}. force: cast again, also if the inputs did not
    change. manifest=false: do not start Bambu Studio (faster, no print files). renderer: auto, gl, or soft.
    auto: off, fit, or jev (the camera search). allow_mesh: skip STEP for a talisman that is a mesh.
    Returns a summary of each page (path, warnings, slice data, reagent total, pictures), the last lines of the
    log, and a small sigil of each page."""
    log = []
    pages = cast_mod.cast(Path(chapter).expanduser(), None, force, renderer, allow_mesh, aspects or {},
                          manifest=manifest, auto=auto, log=lambda *a, **k: log.append(' '.join(map(str, a))))
    result = {'pages': [summary(page) for page in pages], 'log': log[-40:]}
    content = [json.dumps(result, indent=1)]
    for page in pages:
        sigil = page / 'illuminations' / 'sigil.png'
        if sigil.is_file():
            content += [f'sigil of {page.name}:', small_image(sigil, sigil_px)]
    return content


@tool()
def divine(chapter: str, jev: bool = False, all: bool = False, aspect: dict[str, str] | None = None,  # noqa: A002
           renderer: str | None = None) -> dict:
    """Find a camera for each picture that has no stored camera, and store the cameras in visions.toml.
    all: also find the pictures that have a stored camera. jev: let Jev find from the best fit cameras.
    aspect: the aspect to look at (default: the first). Cast again after this to make the new pictures."""
    log = []
    out = cast_mod.divine(Path(chapter).expanduser(), jev, all, aspect or {}, renderer,
                          log=lambda *a, **k: log.append(' '.join(map(str, a))))
    return {'visions': str(out), 'text': out.read_text(), 'log': log}


@tool()
def read_page(page: str, parts: list[str] | None = None) -> dict:
    """Read a page, or all the cast pages of a chapter. parts: colophon (the seal, cameras, warnings, slice data),
    reagents (the reagent list), readme (the page text), files (the paths of all the files). The default is
    colophon and reagents."""
    parts = parts or ['colophon', 'reagents']
    unknown = sorted(set(parts) - set(PARTS))
    if unknown:
        raise PageError(f'unknown parts {unknown}: use {", ".join(PARTS)}')
    out = []
    for folder in pages_of(page):
        entry = {'page': str(folder)}
        if 'colophon' in parts:
            entry['colophon'] = json.loads((folder / 'colophon.json').read_text())
            entry['colophon'].pop('files', None)
        if 'reagents' in parts and (folder / 'reagents.json').is_file():
            entry['reagents'] = json.loads((folder / 'reagents.json').read_text())
        if 'readme' in parts and (folder / 'README.md').is_file():
            entry['readme'] = (folder / 'README.md').read_text()
        if 'files' in parts:
            entry['files'] = sorted(str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file())
        out.append(entry)
    return {'pages': out}


@tool(structured_output=False)
def view(page: str, picture: str = 'sigil', max_px: int = 512) -> list:
    """Show one picture of a page: sigil (the thumbnail), unveiling (the exploded view of all the rites),
    talisman:<name>, or rite:<key>. For a chapter with more than one page, give the page folder.
    Returns the file path and a copy with its long side at most max_px pixels."""
    pages = pages_of(page)
    if len(pages) > 1:
        raise PageError(f'{page} has {len(pages)} pages. Give one: ' + ', '.join(str(p) for p in pages))
    path = picture_path(pages[0], picture)
    return [f'{picture} of {pages[0].name}: {path}', small_image(path, max_px)]


@tool()
def lore(kind: str, printer: str | None = None) -> list[str]:
    """List the Bambu Studio profiles that the familiar knows, for [manifestation] in the rubric.
    kind: machine, process, or filament. printer: show only the profiles that fit this printer."""
    if kind not in ('machine', 'process', 'filament'):
        raise ValueError(f'kind {kind!r}: use machine, process, or filament')
    return api.lore(kind, printer)


def serve():
    server.run()
