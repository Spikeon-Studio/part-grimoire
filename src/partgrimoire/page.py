from collections import Counter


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

    out += ['## Specifications', '',
            '| Property | Value |', '| --- | --- |',
            f'| Overall size | {size(_bounds([i.solid for i in ritual.items]))} |',
            f'| Talismans (printed pieces) | {sum(line.qty for line in reagents.lines if line.kind == "talisman")} |',
            f'| Filament ({rubric.materia["name"]}, solid volume, 100 % infill) | {reagents.talisman_grams:.1f} g |',
            f'| Cost of the reagents | ${reagents.total:.2f} |']
    if aspect:
        out += [f'| {axis} | {value} |' for axis, value in aspect.items()]
    if slice_info and 'time' in slice_info:
        out += [f'| Print time ({rubric.manifestation["printer"]}) | {slice_info["time"]} |',
                f'| Filament from the familiar | {slice_info["grams"]:.1f} g |']
    out.append('')
    if reagents.unpriced:
        out += ['> These reagents have no price in the rubric: ' + ', '.join(reagents.unpriced) + '.', '']

    out += ['## Talismans', '', '| Talisman | Illumination | Size | Filament | Files |', '| --- | --- | --- | --: | --- |']
    by_name = {line.name: line for line in reagents.lines}
    for name, entry in files['talismans'].items():
        line = by_name.get(name)
        grams = f'{line.grams:.1f} g' if line and line.grams is not None else ''
        links = ' · '.join(f'[{fmt.upper()}]({path})' for fmt, path in entry.items() if fmt in ('stl', 'step', 'dxf'))
        picture = f'![{name}]({entry["png"]})' if 'png' in entry else ''
        out.append(f'| {name} | {picture} | {entry["size"]} | {grams} | {links} |')
    out.append('')

    out += ['## Reagents', '', reagents.markdown(),
            'Get the reagent list as [CSV](reagents.csv) or [JSON](reagents.json).', '']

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
        out += ['## The ritual', '']
        for n, rite in enumerate(ritual.rites, start=1):
            words = rubric.rites.get(rite.key)
            heading = (words.title if words and words.title else rite.title) or rite.key
            out += [f'### Rite {n}: {heading}', '']
            if rite.key in files['rites']:
                out += [f'![Rite {n}]({files["rites"][rite.key]})', '']
            body = words.text if words and words.text else rite.text
            if body:
                out += [body.strip(), '']
            needed = Counter(i.name for i in ritual.items if i.rite == rite.key and i.in_reagent_list)
            if needed:
                out += ['You need:', ''] + [f'- {qty} × {name}' for name, qty in sorted(needed.items())] + ['']
        if 'unveiling' in files:
            out += ['### The unveiling', '', f'![The unveiling]({files["unveiling"]})', '']

    out += ['## Contents of this page', '', '| File | Contents |', '| --- | --- |']
    for path, what in files['list']:
        out.append(f'| [{path}]({path}) | {what} |')
    out += ['', f'Cast by part-grimoire under the seal `{seal[:12]}`.', '']
    return '\n'.join(out)
