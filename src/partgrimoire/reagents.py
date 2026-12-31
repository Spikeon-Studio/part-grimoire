import csv
import json
import math
from dataclasses import asdict, dataclass, field

from .hardware import ReagentError

# The words that the output files show for the kinds of items. The kind names inside the code stay.
KIND_WORDS = {'talisman': 'printed', 'reagent': 'hardware'}
FASTENERS = {'bolt', 'flat_washer', 'heat_set_insert', 'hex_nut', 'insert', 'machine_screw', 'nut', 'screw',
             'square_nut', 't_nut', 'washer'}


def kind_word(kind):
    return KIND_WORDS.get(kind, kind)


@dataclass
class Line:
    name: str
    kind: str
    qty: int = 0
    used_in: list = field(default_factory=list)
    unit_price: float | None = None
    pack: int = 1
    url: str = ''
    grams: float | None = None
    number: str = ''            # the number in the numbered exploded view, or a letter for a fastener

    @property
    def cost(self):
        return None if self.unit_price is None else self.qty * self.unit_price

    @property
    def packs(self):
        return math.ceil(self.qty / self.pack)


@dataclass
class ReagentList:
    lines: list

    @property
    def total(self):
        return sum(line.cost for line in self.lines if line.cost is not None)

    @property
    def unpriced(self):
        return [line.name for line in self.lines if line.cost is None]

    @property
    def talisman_grams(self):
        return sum(line.grams * line.qty for line in self.lines if line.grams is not None)

    @property
    def numbered(self):
        return any(line.number for line in self.lines)

    def rows(self):
        rows = [dict(asdict(line), kind=kind_word(line.kind), cost=line.cost, packs=line.packs) for line in self.lines]
        if not self.numbered:
            for row in rows:
                del row['number']
        return rows

    def write_json(self, path):
        path.write_text(json.dumps({'lines': self.rows(), 'total': round(self.total, 2),
                                    'printed_grams': round(self.talisman_grams, 1), 'unpriced': self.unpriced},
                                   indent=2) + '\n')

    def write_csv(self, path):
        with path.open('w', newline='') as f:
            w = csv.writer(f)
            more = ['number'] if self.numbered else []
            w.writerow(['name', 'kind', 'qty', 'used_in', 'unit_price', 'cost', 'pack', 'packs', 'grams', 'url'] + more)
            for line in self.lines:
                w.writerow([line.name, kind_word(line.kind), line.qty, ' '.join(line.used_in), _money(line.unit_price),
                            _money(line.cost), line.pack, line.packs,
                            '' if line.grams is None else round(line.grams, 1), line.url] +
                           [line.number for _ in more])

    def markdown(self):
        out = ['| Item | Type | Qty | Used in | Unit | Cost |', '| --- | --- | --: | --- | --: | --: |']
        if self.numbered:
            out = ['| No. ' + out[0], '| --- ' + out[1]]
        for line in self.lines:
            name = f'[{line.name}]({line.url})' if line.url else line.name
            kind = f'printed, {line.grams:.1f} g' if line.grams is not None else kind_word(line.kind)
            number = f'| {line.number} ' if self.numbered else ''
            out.append(f'{number}| {name} | {kind} | {line.qty} | {", ".join(line.used_in) or "start"} | '
                       f'{_dollars(line.unit_price)} | {_dollars(line.cost)} |')
        out.append(('| ' if self.numbered else '') + f'| **Total** | | | | | **{_dollars(self.total)}** |')
        return '\n'.join(out) + '\n'


def gather(ritual, rubric):
    lines = {}
    for item in ritual.items:
        if not item.in_reagent_list:
            continue
        line = lines.get(item.name)
        if line is None:
            line = lines[item.name] = Line(item.name, item.kind)
            price = rubric.prices.get(item.name)
            if price is not None:
                line.unit_price, line.pack, line.url = price.unit, price.pack, price.url
            if item.kind == 'talisman':
                line.grams = item.solid.volume() / 1000 * rubric.materia['density']
                if price is None:
                    line.unit_price = line.grams / 1000 * rubric.materia['price_per_kg']
        line.qty += 1
        rite = 'print' if getattr(item, 'printing', False) else (item.rite or 'start')
        if rite not in line.used_in:
            line.used_in.append(rite)
    if rubric.numbered:
        number(lines, ritual, rubric)
    return ReagentList(sorted(lines.values(), key=lambda line: (line.kind != 'talisman', line.name)))


def is_fastener(name, ritual, rubric):
    words = rubric.part_words.get(name)
    if words and words.fastener is not None:
        return words.fastener
    installed = {part.name for f in ritual.fasteners for part in f.parts()}
    return name in installed or rubric.reagent_kinds.get(name, {}).get('kind') in FASTENERS


def number(lines, ritual, rubric):
    """Give each item a number, in the sequence of the rites. A fastener gets a letter. An item with `same_as` gets
    the number of the other item."""
    def twin(name):
        words = rubric.part_words.get(name)
        other = words.same_as if words else ''
        if other and (other not in lines or lines[other].kind != lines[name].kind or twin_of(other)):
            raise ReagentError(f'[reagents."{name}"] same_as = "{other}": the bill of materials has no such item of its '
                               'own and of the same type')
        return other or name

    def twin_of(name):
        words = rubric.part_words.get(name)
        return words.same_as if words else ''
    sequence = sorted((i for i in ritual.items if i.name in lines), key=lambda i: ritual.order(i))
    given, numbers, letters = {}, 0, 0
    for item in sequence:
        name = twin(item.name)
        if name in given:
            continue
        if lines[name].kind == 'reagent' and is_fastener(name, ritual, rubric):
            given[name] = _letters(letters)
            letters += 1
        else:
            numbers += 1
            given[name] = str(numbers)
    for name, line in lines.items():
        line.number = given[twin(name)]


def _letters(n):
    """A, B, ... Z, AA, AB, ..."""
    out = ''
    n += 1
    while n:
        n, rest = divmod(n - 1, 26)
        out = chr(65 + rest) + out
    return out


def _money(value):
    return '' if value is None else f'{value:.2f}'


def _dollars(value):
    return '—' if value is None else f'${value:.2f}'
