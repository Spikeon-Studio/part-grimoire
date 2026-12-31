from collections import Counter

from . import layout as L
from .figures import pin_text


def size(box):
    x0, y0, z0, x1, y1, z1 = box
    return f'{x1 - x0:.1f} × {y1 - y0:.1f} × {z1 - z0:.1f} mm'


def _bounds(solids):
    boxes = [s.bounding_box() for s in solids if not s.is_empty()]
    lo = [min(b[i] for b in boxes) for i in range(3)]
    hi = [max(b[i + 3] for b in boxes) for i in range(3)]
    return (*lo, *hi)


def text(rubric, aspect, ritual, reagents, files, seal, slice_info=None):
    tag = rubric.aspect_tag(aspect)
    title = f'{rubric.title} {tag.strip("-").replace("--", ", ")}'.strip()
    c = rubric.chapter
    byline = [f'Version {rubric.version}'] + ([f'by {c["author"]}'] if c['author'] else []) + (
        [f'license {c["license"]}'] if c['license'] else [])
    out = [f'# {title}', '', ' · '.join(byline), '']
    if c['url']:
        out += [f'<{c["url"]}>', '']
    if c['description']:
        out += [c['description'], '']
    if 'sigil' in files:
        out += [f'![{rubric.title}]({files["sigil"]})', '']

    if 'guide' in files:
        out += [f'Get the [assembly guide]({files["guide"]}) to print.', '']

    out += ['## Specifications', '',
            '| Property | Value |', '| --- | --- |',
            f'| Overall size | {size(_bounds([i.solid for i in ritual.items]))} |',
            f'| Printed parts | {sum(line.qty for line in reagents.lines if line.kind == "talisman")} |',
            f'| Filament ({rubric.materia["name"]}, solid volume, 100 % infill) | {reagents.talisman_grams:.1f} g |',
            f'| Cost of the parts | ${reagents.total:.2f} |']
    if aspect:
        out += [f'| {axis} | {value} |' for axis, value in aspect.items()]
    if slice_info and 'time' in slice_info:
        out += [f'| Print time ({rubric.manifestation["printer"]}) | {slice_info["time"]} |',
                f'| Filament from the slicer | {slice_info["grams"]:.1f} g |']
    out.append('')
    if reagents.unpriced:
        out += ['> These parts have no price: ' + ', '.join(reagents.unpriced) + '.', '']

    out += ['## Printed parts', '', '| Part | Picture | Size | Filament | Files |', '| --- | --- | --- | --: | --- |']
    by_name = {line.name: line for line in reagents.lines}
    for name, entry in files['talismans'].items():
        line = by_name.get(name)
        grams = f'{line.grams:.1f} g' if line and line.grams is not None else ''
        links = ' · '.join(f'[{fmt.upper()}]({path})' for fmt, path in entry.items() if fmt in ('stl', 'step', 'dxf'))
        picture = f'![{name}]({entry["png"]})' if 'png' in entry else ''
        out.append(f'| {name} | {picture} | {entry["size"]} | {grams} | {links} |')
    out.append('')

    out += ['## Bill of materials', '', reagents.markdown(),
            f'Get the bill of materials as [CSV]({L.BOM_CSV}) or [JSON]({L.BOM_JSON}).', '']

    if files.get('printing'):
        out += ['## During the print', '',
                'Each entrapped item goes into a closed pocket. The print stops before the layer that covers the '
                'pocket. Put in the items, then continue the print.', '']
        for n, step in enumerate(files['printing'], start=1):
            out += [f'### Pause {n}: {step["talisman"]} at {step["z"]:g} mm', '']
            if step.get('png'):
                out += [f'![Pause {n}]({step["png"]})', '']
            out += ['Put in:', ''] + [f'- {qty} × {name}' for name, qty in sorted(Counter(step['items']).items())]
            out.append('')

    if ritual.rites:
        out += ['## Assembly', '']
        for n, rite in enumerate(ritual.rites, start=1):
            words = rubric.rites.get(rite.key)
            heading = (words.title if words and words.title else rite.title) or rite.key
            out += [f'### Step {n}: {heading}', '']
            if rite.key in files['rites']:
                out += [f'![Step {n}]({files["rites"][rite.key]})', '']
            for word, texts in (('Warning', words.warnings if words else ()), ('Caution', words.cautions if words else ())):
                for t in texts:
                    out += [f'> **{word}.** {t}', '']
            body = words.text if words and words.text else rite.text
            if body:
                out += [body.strip(), '']
            if rite.key in ritual.wirings:
                if rite.key in files.get('wiring', {}):
                    out += [f'![The pins and the wires of step {n}]({files["wiring"][rite.key]})', '']
                out += [f'| Wire | Color | {ritual.wirings[rite.key].column} | Signal |', '| --- | --- | --- | --- |']
                out += [f'| {name} | {color} | {pin_text(pin)} | {signal} |'
                        for name, color, pin, signal, _ in ritual.wirings[rite.key].rows()] + ['']
            needed = Counter(i.name for i in ritual.items if i.rite == rite.key and i.in_reagent_list)
            if needed:
                out += ['You need:', ''] + [f'- {qty} × {name}' for name, qty in sorted(needed.items())] + ['']
        if 'unveiling' in files or 'numbered' in files:
            out += ['### Exploded view', '', f'![Exploded view]({files.get("numbered") or files["unveiling"]})', '']
            if 'numbered' in files:
                out += ['The numbers are in the bill of materials.', '']

    out += ['## Contents of this page', '', '| File | Contents |', '| --- | --- |']
    for path, what in files['list']:
        out.append(f'| [{path}]({path}) | {what} |')
    out += ['', f'Made by part-grimoire. Build hash: `{seal[:12]}`.', '']
    return '\n'.join(out)
