"""Read the supplied workbook without installing Excel libraries.

Writes a private, JSON seed outside the checkout. Never imported by build.py.
The seed preserves repeated first names as distinct entries and leaves blank
tiers blank. Import source keys make a backend seed idempotent.
"""
import argparse
import json
import os
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
SHEETS = {'sheet2.xml': 'ally', 'sheet3.xml': 'will', 'sheet4.xml': 'friends'}


def read_workbook(path):
    result = []
    with ZipFile(path) as book:
        shared = []
        if 'xl/sharedStrings.xml' in book.namelist():
            shared = [''.join(el.itertext()) for el in ET.fromstring(book.read('xl/sharedStrings.xml')).findall('s:si', NS)]
        for filename, section in SHEETS.items():
            doc = ET.fromstring(book.read('xl/worksheets/' + filename))
            for row in doc.findall('.//s:row', NS):
                number = int(row.attrib['r'])
                if number == 1:
                    continue
                cells = {}
                for cell in row:
                    column = ''.join(char for char in cell.attrib['r'] if char.isalpha())
                    value = cell.find('s:v', NS)
                    inline = cell.find('s:is', NS)
                    text = value.text if value is not None else ''.join(inline.itertext()) if inline is not None else ''
                    if cell.get('t') == 's':
                        text = shared[int(text)]
                    cells[column] = text or ''
                if not cells.get('A', '').strip():
                    continue
                people = int(cells.get('B') or '1')
                tier = cells.get('C', '').strip()
                if not 1 <= people <= 20 or tier not in ('', 'A', 'B', 'C'):
                    raise ValueError(f'Check people/tier on {section} row {number}.')
                result.append(dict(source_key=f'workbook:{section}:{number}', section=section,
                                   name=cells['A'].strip(), people=people, tier=tier,
                                   relationship=cells.get('D', ''), branch=cells.get('E', ''), notes=cells.get('F', '')))
    return result


def write_private_seed(source, destination):
    target = Path(destination).resolve()
    checkout = Path(__file__).resolve().parent
    if target.is_relative_to(checkout):
        raise ValueError('Write private guest records outside the public repository.')
    if not target.parent.is_dir():
        raise ValueError('Create the private destination directory first.')
    rows = read_workbook(source)
    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w') as output:
        json.dump(rows, output, ensure_ascii=False)
    print(f'Prepared {len(rows)} private entries; no guest names printed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('workbook', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    write_private_seed(args.workbook, args.output)
