"""The page viewer: an MCP App that shows a page in the chat of Claude Desktop and claude.ai.

`show_page` is the tool that Claude calls. The host shows `viewer.html` in a sandboxed frame and gives it the
result of the tool. The viewer then calls the two app tools, `page_picture` and `page_mesh`, to get the pictures
and the 3D form. Claude does not see the app tools. Thus the large data does not go into the context of Claude.

A client with no MCP Apps support (for example Claude Code) gets only the text of `show_page`.
"""
import base64
import io
import json
import xml.etree.ElementTree as ET
import zipfile
from importlib.resources import files

from mcp.server.apps import Apps, ResourceCsp
from mcp_types import CallToolResult, TextContent

from . import layout as L
from .pagefiles import PageError, guarded, list_pictures, pages_of, picture_path, summary

URI = 'ui://part-grimoire/page.html'
MESH_LIMIT = 40_000_000
NS = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}

apps = Apps()


def label(picture):
    """The heading of a picture in the viewer."""
    kind, _, name = picture.partition(':')
    return {'sigil': 'Sigil', 'unveiling': 'Unveiling'}.get(kind) or f'{kind.title()}: {name}'


def page_entry(page):
    """The data of one page that the viewer shows. It has no pictures: the viewer gets them with page_picture."""
    entry = summary(page)
    entry['name'] = page.name
    entry['pictures'] = [{'key': key, 'label': label(key)} for key in list_pictures(page)]
    reagents = page / L.BOM_JSON
    entry['reagents'] = json.loads(reagents.read_text()).get('lines', []) if reagents.is_file() else []
    entry['mesh'] = bound_form(page) is not None
    return entry


def bound_form(page):
    """The 3MF file of the bound form, if the page has one."""
    found = sorted((page / L.ASSEMBLY).glob('*.3mf'))
    return found[0] if found else None


def text_of(entries):
    """The text of show_page for Claude and for a client with no viewer."""
    lines = []
    for e in entries:
        lines.append(f'page {e["page"]}')
        lines.append(f'  pictures: {", ".join(p["key"] for p in e["pictures"]) or "none"}')
        if e['reagent_total'] is not None:
            lines.append(f'  reagent total: ${e["reagent_total"]:.2f}')
        for w in e['warnings']:
            lines.append(f'  warning: {w}')
    lines.append('A client with MCP Apps shows these pages to the user in a viewer. '
                 'In other clients, use the view tool to get a picture.')
    return '\n'.join(lines)


@apps.tool(resource_uri=URI, name='show_page')
@guarded
def show_page(page: str) -> CallToolResult:
    """Show a page, or all the cast pages of a chapter, to the user in an interactive viewer: the pictures (the
    sigil, the unveiling, each rite, and each talisman), a 3D view of the bound form, the reagent list, and the
    warnings. Use it after a cast. In a client with no viewer, you get only a text summary."""
    entries = [page_entry(p) for p in pages_of(page)]
    return CallToolResult(content=[TextContent(type='text', text=text_of(entries))],
                          structured_content={'pages': entries})


@apps.tool(resource_uri=URI, name='page_picture', visibility=['app'])
@guarded
def page_picture(page: str, picture: str, max_px: int = 1600) -> CallToolResult:
    """The viewer calls this tool. It returns one picture of a page as base64 PNG data."""
    from PIL import Image as PILImage
    [folder] = pages_of(page)
    path = picture_path(folder, picture)
    with PILImage.open(path) as im:
        im.thumbnail((max_px, max_px))
        out = io.BytesIO()
        im.save(out, format='PNG', optimize=True)
        width, height = im.size
    return CallToolResult(content=[TextContent(type='text', text=str(path))],
                          structured_content={'png': base64.b64encode(out.getvalue()).decode(),
                                              'width': width, 'height': height, 'path': str(path)})


def read_3mf(path):
    """The objects of a 3MF file: name, colour, vertices (float32 x, y, z), and triangles (uint32 indices)."""
    import numpy as np
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('3D/3dmodel.model'))
    colours = {}
    for group in root.iterfind('m:resources/m:basematerials', NS):
        colours[group.get('id')] = [b.get('displaycolor', '#8f9296')[:7] for b in group.iterfind('m:base', NS)]
    objects = []
    for obj in root.iterfind('m:resources/m:object', NS):
        mesh = obj.find('m:mesh', NS)
        if mesh is None:
            continue
        v = np.array([(float(e.get('x')), float(e.get('y')), float(e.get('z')))
                      for e in mesh.iterfind('m:vertices/m:vertex', NS)], dtype='<f4')
        t = np.array([(int(e.get('v1')), int(e.get('v2')), int(e.get('v3')))
                      for e in mesh.iterfind('m:triangles/m:triangle', NS)], dtype='<u4')
        if not len(v) or not len(t):
            continue
        palette = colours.get(obj.get('pid'), [])
        index = int(obj.get('pindex') or 0)
        objects.append({'name': obj.get('name') or f'object {obj.get("id")}',
                        'color': palette[index] if index < len(palette) else '#8f9296',
                        'vertices': base64.b64encode(v.tobytes()).decode(),
                        'triangles': base64.b64encode(t.tobytes()).decode()})
    return objects


@apps.tool(resource_uri=URI, name='page_mesh', visibility=['app'])
@guarded
def page_mesh(page: str) -> CallToolResult:
    """The viewer calls this tool. It returns the bound form of a page as coloured meshes in base64."""
    [folder] = pages_of(page)
    path = bound_form(folder)
    if path is None:
        raise PageError(f'{folder} has no bound form ({L.ASSEMBLY}/*.3mf)')
    if path.stat().st_size > MESH_LIMIT:
        raise PageError(f'{path} is too large for the viewer ({path.stat().st_size // 1_000_000} MB)')
    objects = read_3mf(path)
    return CallToolResult(content=[TextContent(type='text', text=f'{len(objects)} objects from {path}')],
                          structured_content={'objects': objects, 'path': str(path)})


def html():
    return files('partgrimoire').joinpath('viewer.html').read_text()


apps.add_html_resource(URI, html(), name='page viewer', title='part-grimoire page',
                       description='The pictures, the 3D form, and the reagents of a part-grimoire page.',
                       csp=ResourceCsp(), prefers_border=True)

