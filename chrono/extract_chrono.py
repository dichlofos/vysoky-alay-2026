"""Extract the timing sheet using only Python's standard library."""
from pathlib import Path
from datetime import datetime
import xml.etree.ElementTree as ET
import zipfile

BASE = Path(__file__).resolve().parent
NS = {
    't': 'urn:oasis:names:tc:opendocument:xmlns:table:1.0',
    'x': 'urn:oasis:names:tc:opendocument:xmlns:text:1.0',
}

def cell_text(cell):
    def render(node):
        if node.tag == '{' + NS['x'] + '}s':
            return ' ' * int(node.get('{' + NS['x'] + '}c', '1'))
        if node.tag == '{' + NS['x'] + '}tab':
            return '\t'
        if node.tag == '{' + NS['x'] + '}line-break':
            return '\n'
        return (node.text or '') + ''.join(render(c) + (c.tail or '') for c in node)
    return '\n'.join(render(p) for p in cell.findall('x:p', NS))

with zipfile.ZipFile(BASE / 'chrono_veltishchev_2026.ods') as archive:
    root = ET.fromstring(archive.read('content.xml'))
tables = root.findall('.//t:table', NS)
assert len(tables) == 1
sheet = tables[0]
assert sheet.get('{' + NS['t'] + '}name') == 'хронометраж'
days = []
nonempty = 0
for number, row in enumerate(sheet.findall('t:table-row', NS), 1):
    values = {}
    col = 0
    for cell in row:
        repeat = int(cell.get('{' + NS['t'] + '}number-columns-repeated', '1'))
        text = cell_text(cell)
        if text:
            for offset in range(repeat):
                values[col + offset] = text
        col += repeat
    if not values or number == 1:
        continue
    assert max(values) < 8, (number, values)
    assert int(row.get('{' + NS['t'] + '}number-rows-repeated', '1')) == 1
    if 0 in values:
        raw = values[0]
        date = datetime.strptime(raw, '%d.%m.%Y' if len(raw.split('.')[-1]) == 4 else '%d.%m.%y').date()
        days.append({'date': date.isoformat(), 'raw_date': raw, 'chv': values.get(1, ''), 'ghv': values.get(2, ''), 'rows': []})
    else:
        assert 1 not in values and 2 not in values
    assert days
    days[-1]['rows'].append((number, values))
    nonempty += 1

out = BASE / 'days'
out.mkdir(exist_ok=True)
index = ['# Хронометраж Высокого Алая, 2026', '',
         'Источник: `chrono_veltishchev_2026.ods`, единственный лист «хронометраж».',
         '20 дней, 305 событий. Для работы с конкретным участком достаточно открыть соответствующие дни.', '',
         '## Формат', '',
         'Один пункт списка — одна запись исходника: время, номер строки ODS, высота, местность, погода и примечание.',
         'Пустые поля опущены; значения не переносятся из предыдущих строк. `h` — метры; ЧХВ и ГХВ — часы:минуты из таблицы, без пересчёта. ГХВ обычно соответствует интервалу от выхода до окончания движения, а не всему времени бодрствования.',
         'Текст, опечатки и спорные формулировки сохранены. `⏎` обозначает перенос строки внутри ячейки. Время оставлено как в источнике, часовой пояс таблицей не задан. Номера `r` позволяют найти запись в ODS.',
         'Даты нормализованы в именах файлов; исходная запись даты приведена в каждом файле. Формулы, оформление и пустые строки не экспортируются; исходный ODS сохранён.', '',
         '## Дни', '', '| Дата | ЧХВ | ГХВ | Записей | Строки ODS |', '|---|---|---|---:|---|']
for day in days:
    rows = day['rows']
    header = [f"# {day['date']}", '', f"ЧХВ {day['chv']} · ГХВ {day['ghv']} · дата в ODS: {day['raw_date']} · строки {rows[0][0]}–{rows[-1][0]}", '']
    lines = []
    for number, values in rows:
        parts = [f"**{values.get(3, '—')}** · `r{number}`"]
        for col, prefix in [(4, 'Высота: '), (5, 'Местность: '), (6, 'Погода: '), (7, '')]:
            if col in values:
                parts.append(prefix + values[col].replace('\n', ' ⏎ '))
        lines.append('- ' + ' · '.join(parts) + '\n')
    (out / (day['date'] + '.md')).write_text('\n'.join(header + lines) + '\n')
    index.append(f"| [{day['date']}](days/{day['date']}.md) | {day['chv']} | {day['ghv']} | {len(rows)} | {rows[0][0]}–{rows[-1][0]} |")
assert len(days) == 20 and nonempty == 305
index += ['', '## Что уточнить при подготовке отчёта', '',
          '- 16 июля, r74–77: поиск переправы начался в 08:28, работы у разрушенного моста — в 08:55, закончены в 14:20. Это дольше приблизительных четырёх часов из мини-отчёта; границы учитываемого интервала нужно согласовать.',
          '- 21 июля, r154–155: хронометраж описывает станции на ледорубах и снежную точку, затем спуск «на лифте»; мини-отчёт упоминает мешок и старый крюк. Сохранены обе версии в соответствующих источниках.',
          '- 23 июля, r179: записан спуск около 30 м по верёвке со снежного карниза ЛИАП Южного; в мини-отчёте этот эпизод не описан.',
          '- 24 июля, r195: записаны 3 верёвки со станциями на ледорубах и ещё 4 на ледобурах; мини-отчёт говорит примерно о 10 верёвках и преимущественно проушинах. Требует уточнения.',
          '- Время и высоты не сверены с GPS. ЧХВ сохранено как авторский итог: в технические дни оно может включать работу на препятствиях. Из высот отдельных записей нельзя получить полный набор и сброс.', '',
          'Повторное извлечение: `python3 chrono/extract_chrono.py` из корня проекта. Скрипт также проверяет структуру, число дней и записей.', '']
(BASE / 'README.md').write_text('\n'.join(index))
print(f'Создано {len(days)} файлов дней; сохранено {nonempty} записей.')
print('Объём дней, UTF-8:', sum(p.stat().st_size for p in out.glob('*.md')), 'байт')
