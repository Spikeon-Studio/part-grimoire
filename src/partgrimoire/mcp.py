"""The MCP server of part-grimoire: `part-grimoire mcp` serves these tools over stdio.

Each tool calls the Python API in this process. The tools take paths on this computer. The SDK runs each tool in
a worker thread, and it sends all other output on stdout to stderr while it serves.
"""
import json
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from . import __version__, api
from . import cast as cast_mod
from .pagefiles import PARTS, PageError, guarded, pages_of, picture_path, small_image, summary
from .viewer import apps

INSTRUCTIONS = """part-grimoire casts a chapter (a folder with rubric.toml and an incantation, a Python file of badcad
code) into a page: STL, STEP, DXF glyphs, pictures, slicer print files, a reagent list (BOM), and text.

Do the steps in this sequence: augur (check the dependencies), inscribe (a new chapter with an example part),
edit the rubric and the incantation, scry (fast, no files), cast, then read_page and view, or show_page
to show the user the page in an interactive viewer.
A cast can take minutes. Give manifest=false to skip the slicer while you change the part.
After a cast, tell the user the warnings of each page, and show the sigil and the unveiling.
The grimoire terms: a talisman is a printed piece, a reagent is a hardware item, a rite is an assembly step,
the familiar is the slicer (Bambu Studio, or Anycubic Slicer Next for Makeronline), the sigil is the thumbnail,
the unveiling is the exploded view of all the rites."""


server = MCPServer('part-grimoire', version=__version__, instructions=INSTRUCTIONS, extensions=[apps])


def tool(**options):
    """Register a tool on the server, with the error text kept."""
    return lambda fn: server.tool(**options)(guarded(fn))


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
    change. manifest=false: do not start the slicer (faster, no print files). renderer: auto, gl, or soft.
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
def lore(kind: str, printer: str | None = None, familiar: str = 'bambu') -> list[str]:
    """List the slicer profiles that the familiar knows, for [manifestation] in the rubric.
    kind: machine, process, or filament. printer: show only the profiles that fit this printer.
    familiar: bambu (Bambu Studio) or anycubic (Anycubic Slicer Next, for Anycubic printers and Makeronline)."""
    if kind not in ('machine', 'process', 'filament'):
        raise ValueError(f'kind {kind!r}: use machine, process, or filament')
    return api.lore(kind, printer, familiar)


def serve():
    server.run()
