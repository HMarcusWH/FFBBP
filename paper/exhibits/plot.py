"""Draw the five paper datasets as self-contained SVGs, using only the standard library."""

import argparse
import csv
import io
import math
import runpy
import xml.etree.ElementTree as ET
from collections import Counter
from fractions import Fraction
from pathlib import Path

BLUE, ORANGE = '#126390', '#b44918'
INK, GRAY = '#173548', '#48636f'
CELL_W, CELL_H = 408, 244


def text(parent, x, y, value, size=13, anchor='start', color=INK, bold=False):
    style = {'text-anchor': anchor, 'font-size': str(size),
             'font-weight': 'bold' if bold else 'normal'}
    ET.SubElement(parent, 'text', style, x=str(x), y=str(y), fill=color).text = value


def line(parent, x, y, xx, yy, color, weight=1):
    attrs = {'stroke-width': str(weight)}
    ET.SubElement(parent, 'line', attrs, x1=str(x), y1=str(y), x2=str(xx), y2=str(yy), stroke=color)


def marker(parent, x, y, color, label, faint=False):
    attrs = {'fill': color, 'opacity': '0.34' if faint else '0.87'}
    if color == BLUE:
        node = ET.SubElement(parent, 'rect', attrs, x=str(x-3), y=str(y-3), width='6', height='6')
    else:
        node = ET.SubElement(parent, 'circle', attrs, cx=str(x), cy=str(y), r='3.7')
    ET.SubElement(node, 'title').text = label


def figure(title, subtitle, series, columns=2, rows=1):
    width, height = CELL_W * columns + 36, CELL_H * rows + 125
    svg = ET.Element('svg', {'font-family': 'DejaVu Sans, sans-serif', 'role': 'img'},
                     xmlns='http://www.w3.org/2000/svg', viewBox=f'0 0 {width} {height}',
                     width=str(width), height=str(height))
    ET.SubElement(svg, 'title').text = title
    ET.SubElement(svg, 'desc').text = subtitle + ' Series include ' + ', '.join(series)
    ET.SubElement(svg, 'rect', width='100%', height='100%', fill='white')
    text(svg, 30, 34, title, size=21, bold=True)
    text(svg, 30, 60, subtitle, size=14, color=GRAY)
    for i, (color, name) in enumerate(zip((BLUE, ORANGE), series, strict=True)):
        x = 35 + i*265
        marker(svg, x, 86, color, name)
        text(svg, x+12, 91, name, size=14, bold=True, color=color)
    return svg


def limit(values):
    high = max(values)
    step = 10 ** (math.floor(math.log10(high)) - 1)
    return math.ceil(high / step) * step


def axes(svg, index, columns, label, x_ticks, y_high, wide=False, margin=0):
    """Return a path/point drawer whose arguments remain in data coordinates."""
    left = 107 if wide else 87 + CELL_W*(index % columns)
    top = 151 + CELL_H*(index // columns)
    width, height = (656 if wide else 302), 161
    xlo, xhi = min(x_ticks) - margin, max(x_ticks) + margin
    text(svg, left, top-17, label, size=14, bold=True)
    for i in range(5):
        y = top + height*(1-i/4)
        line(svg, left, y, left+width, y, '#d7e3e7')
        text(svg, left-9, y+4, f'{y_high*i/4:.5g}', anchor='end', color=GRAY)
    for value, name in x_ticks.items():
        x = left + width*(value-xlo)/(xhi-xlo)
        line(svg, x, top+height, x, top+height+4, GRAY)
        text(svg, x, top+height+20, name, anchor='middle', color=GRAY)
    line(svg, left, top, left, top+height, GRAY)
    line(svg, left, top+height, left+width, top+height, GRAY)

    def draw(values, color, kind='line'):
        path = []
        for x, y, description in values:
            px = round(left + width*(x-xlo)/(xhi-xlo), 3)
            py = round(top + height*(1-float(Fraction(y))/y_high), 3)
            if kind == 'step' and path:
                path.append((px, path[-1][1]))
            path.append((px, py))
            if kind in ('scatter', 'highlight', 'faint'):
                marker(svg, px, py, color, description, kind == 'faint')
        if kind in ('line', 'step', 'highlight'):
            attrs = {'stroke-width': '2.4', 'stroke-dasharray': '7 4' if color == ORANGE else 'none'}
            coords = ' '.join(f'{x},{y}' for x, y in path)
            ET.SubElement(svg, 'polyline', attrs, points=coords, fill='none', stroke=color)

    return draw


def refinement(rows, precision):
    title = 'F1b   Outward precision' if precision else 'F1a   Certified interval width'
    x_axis = 'The horizontal axis counts complete cell evaluations. '
    note = 'Precision is in bits.' if precision else 'Six early steps lack a width.'
    svg = figure(title, x_axis + note, ['Uniform', 'Uncertainty refinement'], rows=3)
    key = 'precision_bits' if precision else 'maximum_width'
    for i, case in enumerate(dict.fromkeys(r['case'] for r in rows)):
        panel = [r for r in rows if r['case'] == case]
        high = 16 if precision else limit(float(Fraction(r[key])) for r in panel)
        draw = axes(svg, i, 2, case.replace('_', ' ').capitalize(),
                    {k: str(k) for k in (0, 16, 32, 48, 64)}, high)
        for policy, color in [('uniform', BLUE), ('uncertainty', ORANGE)]:
            points = [(int(r['physical_evaluations']), r[key], policy)
                      for r in panel if r['strategy'] == policy]
            draw(points, color, 'step' if precision else 'line')
    return svg


def continuous(rows):
    svg = figure('F2   Total variation on cell labels', 'Each epoch has its own partition.',
                 ['Actual cell TV', 'Certified upper bound'])
    draw = axes(svg, 0, 1, 'Variation distance', {1: 'Birth/update/prune', 2: 'Death/missing',
                3: 'Rebirth/update'}, 0.6, wide=True, margin=0.15)
    for field, color in [('actual_cell_tv', BLUE), ('certified_cell_tv_upper', ORANGE)]:
        draw([(int(r['epoch']), r[field], r[field]) for r in rows], color, 'highlight')
    return svg


def resources(rows):
    svg = figure('F3   Solve time and cardinality error',
                 'Seconds on the horizontal axis, maximum coordinate error on the vertical axis. '
                 'Each panel has its own scales. Two deadline failures remain unscored.',
                 ['B · Bootstrap', 'G · Graph'], columns=3, rows=3)
    names = [('evaluations', 'evaluations'), ('wall_time', 'deadline'), ('memory', 'memory')]
    for i, case in enumerate(dict.fromkeys(r['case'] for r in rows)):
        for j, (axis, caption) in enumerate(names):
            group = [r for r in rows if r['case'] == case and r['axis'] == axis]
            ok = [r for r in group if r['status'] == 'OK']
            xhi = limit(float(r['solver_seconds']) for r in ok)
            yhi = limit(float(r['cardinality_error']) for r in ok)
            done = Counter(r['algorithm'] for r in ok)
            total = Counter(r['algorithm'] for r in group)
            label = f"{case.capitalize()} / {caption}"
            for algorithm in ('bootstrap', 'graph'):
                label += f' · {algorithm[0].upper()} {done[algorithm]}/{total[algorithm]}'
            draw = axes(svg, i*3+j, 3, label, {v: f'{v:.4g}' for v in (0, xhi/2, xhi)}, yhi)
            for algorithm, color in [('bootstrap', BLUE), ('graph', ORANGE)]:
                draw([(float(r['solver_seconds']), r['cardinality_error'],
                       f"{algorithm}, trial {r['trial']}, ceiling {r['ceiling']}")
                      for r in ok if r['algorithm'] == algorithm], color, 'scatter')
    return svg


def allocation(rows):
    svg = figure('F4   Weighted certified interval width',
                 'The budget counts logical callback units. Faint points show six portfolios. Lines show medians.',
                 ['Fixed', 'Adaptive'])
    draw = axes(svg, 0, 1, 'Weighted width', {k: str(k) for k in (8, 16, 32, 64)},
                limit(float(Fraction(r[f])) for r in rows for f in ('fixed_width', 'adaptive_width')),
                wide=True, margin=2)
    for field, color in [('fixed_width', BLUE), ('adaptive_width', ORANGE)]:
        for med, kind in [(False, 'faint'), (True, 'highlight')]:
            draw([(int(r['budget']), r[field], r['seed'] + ' · ' + r[field])
                  for r in rows if (r['seed'] == 'median') == med], color, kind)
    return svg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path, help='new directory for SVG figures')
    args = parser.parse_args()
    outputs = runpy.run_path(str(Path(__file__).with_name('reproduce.py')))['reproduce']()
    charts = {
        'f01_polynomial_width': lambda rows: refinement(rows, False),
        'f01_polynomial_precision': lambda rows: refinement(rows, True),
        'f02_continuous_cell_tv': continuous,
        'f03_resource_tradeoffs': resources,
        'f04_allocation': allocation,
    }
    args.out.mkdir(exist_ok=False)
    for name, plot in charts.items():
        rows = list(csv.DictReader(io.StringIO(outputs[name + '.csv'].decode())))
        svg = plot(rows)
        ET.ElementTree(svg).write(args.out / (name + '.svg'), encoding='utf-8', xml_declaration=True)
    print('Drew five SVGs from the verified figure data.')


if __name__ == '__main__':
    main()
