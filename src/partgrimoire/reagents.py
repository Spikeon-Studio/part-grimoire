import csv
import json
import math
from dataclasses import asdict, dataclass, field

# The words that the output files show for the kinds of items. The kind names inside the code stay.
KIND_WORDS = {'talisman': 'printed', 'reagent': 'hardware'}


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

    def rows(self):
        return [dict(asdict(line), kind=kind_word(line.kind), cost=line.cost, packs=line.packs) for line in self.lines]

    def write_json(self, path):
        path.write_text(json.dumps({'lines': self.rows(), 'total': round(self.total, 2),
                                    'printed_grams': round(self.talisman_grams, 1), 'unpriced': self.unpriced},
                                   indent=2) + '\n')

    def write_csv(self, path):
        with path.open('w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['name', 'kind', 'qty', 'used_in', 'unit_price', 'cost', 'pack', 'packs', 'grams', 'url'])
            for line in self.lines:
                w.writerow([line.name, kind_word(line.kind), line.qty, ' '.join(line.used_in), _money(line.unit_price),
                            _money(line.cost), line.pack, line.packs,
                            '' if line.grams is None else round(line.grams, 1), line.url])

    def markdown(self):
        out = ['| Item | Type | Qty | Used in | Unit | Cost |', '| --- | --- | --: | --- | --: | --: |']
        for line in self.lines:
            name = f'[{line.name}]({line.url})' if line.url else line.name
            kind = f'printed, {line.grams:.1f} g' if line.grams is not None else kind_word(line.kind)
            out.append(f'| {name} | {kind} | {line.qty} | {", ".join(line.used_in) or "start"} | '
                       f'{_dollars(line.unit_price)} | {_dollars(line.cost)} |')
        out.append(f'| **Total** | | | | | **{_dollars(self.total)}** |')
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
    return ReagentList(sorted(lines.values(), key=lambda line: (line.kind != 'talisman', line.name)))


def _money(value):
    return '' if value is None else f'{value:.2f}'


def _dollars(value):
    return '—' if value is None else f'${value:.2f}'
