from collections import Counter


def _size(box):
    x0, y0, z0, x1, y1, z1 = box
    return f'{x1 - x0:.1f} × {y1 - y0:.1f} × {z1 - z0:.1f} mm'


def _bounds(solids):
    boxes = [s.bounding_box() for s in solids if not s.is_empty()]
    lo = [min(b[i] for b in boxes) for i in range(3)]
    hi = [max(b[i + 3] for b in boxes) for i in range(3)]
    return (*lo, *hi)


def readme(config, variant, assembly, bom, files, digest, slice_info=None):
    tag = config.variant_tag(variant)
    title = f'{config.title} {tag.strip("-").replace("--", ", ")}'.strip()
    out = [f'# {title}', '', f'Version {config.version}', '']
    if config.description:
        out += [config.description, '']
    if 'thumbnail' in files:
        out += [f'![{config.title}]({files["thumbnail"]})', '']

    out += ['## Specifications', '',
            '| Property | Value |', '| --- | --- |',
            f'| Overall size | {_size(_bounds([i.solid for i in assembly.items]))} |',
            f'| Printed pieces | {sum(line.qty for line in bom.lines if line.kind == "printed")} |',
            f'| Filament (solid volume, 100 % infill) | {bom.printed_grams:.1f} g |',
            f'| Cost of materials | ${bom.total:.2f} |']
    if variant:
        out += [f'| {axis} | {value} |' for axis, value in variant.items()]
    if slice_info:
        out += [f'| Print time ({config.printer}) | {slice_info["time"]} |',
                f'| Filament from the slicer | {slice_info["grams"]:.1f} g |']
    out.append('')
    if bom.unpriced:
        out += ['> These items have no price in the config: ' + ', '.join(bom.unpriced) + '.', '']

    out += ['## Printed pieces', '', '| Piece | Picture | Size | Filament | Files |', '| --- | --- | --- | --: | --- |']
    for name, entry in files['pieces'].items():
        line = next(line for line in bom.lines if line.name == name) if any(
            line.name == name for line in bom.lines) else None
        grams = f'{line.grams:.1f} g' if line and line.grams is not None else ''
        links = ' · '.join(f'[{fmt.upper()}]({path})' for fmt, path in entry.items() if fmt in ('stl', 'step'))
        picture = f'![{name}]({entry["png"]})' if 'png' in entry else ''
        out.append(f'| {name} | {picture} | {entry["size"]} | {grams} | {links} |')
    out.append('')

    out += ['## Bill of materials', '', bom.markdown(), 'Get the BOM as [CSV](bom.csv) or [JSON](bom.json).', '']

    if assembly.steps:
        out += ['## Assembly', '']
        for n, step in enumerate(assembly.steps, start=1):
            text = config.steps.get(step.key)
            heading = (text.title if text and text.title else step.title) or step.key
            out += [f'### Step {n}: {heading}', '']
            if step.key in files['exploded']:
                out += [f'![Step {n}]({files["exploded"][step.key]})', '']
            body = text.text if text and text.text else step.text
            if body:
                out += [body.strip(), '']
            parts = Counter(i.name for i in assembly.items if i.step == step.key and i.in_bom)
            if parts:
                out += ['You need:', ''] + [f'- {qty} × {name}' for name, qty in sorted(parts.items())] + ['']
        if 'overview' in files:
            out += ['### Exploded overview', '', f'![Exploded overview]({files["overview"]})', '']

    out += ['## Files', '', '| File | Contents |', '| --- | --- |']
    for path, what in files['list']:
        out.append(f'| [{path}]({path}) | {what} |')
    out += ['', f'Made by part-grimoire from input digest `{digest[:12]}`.', '']
    return '\n'.join(out)
