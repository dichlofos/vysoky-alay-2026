#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path

from day_info import insert_days


_PHOTOS_DESC_NAME = Path("images/photos.json")
_PHOTO_MAP = "https://nakarte.me/#m=14/{point}&l=Co/C/Wp&r={point}/{number}"

_YEAR = "2026"
_TRIP_NAME = f"vysoky_alay_{_YEAR}"

# input (master) source
_REPORT_NAME = f"source_report_{_TRIP_NAME}.md"
# output source
_REPORT_NAME_CH = f"source_report_{_TRIP_NAME}_ch.md"

# Output files:
# Markdown, for github/view
_OUTPUT_REPORT_NAME_MD = f"report_{_TRIP_NAME}.md"
# PDF, for site/upload
_OUTPUT_REPORT_NAME_PDF = f"report_{_TRIP_NAME}_pdf.md"
# PDF, for champ
_OUTPUT_REPORT_NAME_CH = f"report_{_TRIP_NAME}_ch.md"

def _read_file(file_name, stack=()):
    path = Path(file_name).resolve()
    if path in stack:
        chain = " -> ".join(str(p) for p in (*stack, path))
        raise ValueError(f"Include cycle: {chain}")

    result = []
    fence = None
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(keepends=True), 1):
        # Examples inside Markdown fenced code blocks must remain literal.
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line.rstrip("\r\n"))
        if fence is not None:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            result.append(line)
            continue
        if marker:
            fence = marker[1]
            result.append(line)
            continue

        directive = re.fullmatch(r"\$include[ \t]+([^\r\n]+)", line.rstrip("\r\n"))
        if directive:
            name = directive[1].strip()
            if len(name) >= 2 and name[0] == name[-1] and name[0] in "\"'":
                name = name[1:-1]
            try:
                included = _read_file(path.parent / name, (*stack, path))
            except (OSError, ValueError) as error:
                raise ValueError(f"{path}:{number}: {error}") from error
            # Keep the following source line separate even without a final newline.
            if included and not included.endswith("\n"):
                included += "\n"
            result.append(included)
        else:
            result.append(line)
    return "".join(result)


# Заявленные параметры взяты из маршрутной книжки 2026 года.
# Фактические показатели заполняются отдельно после проверки.
_DATA = {
    'YEAR': '2026',
    'COVER_KEY': '4854fcab',
    'TRIP_NAME': 'vysoky_alay_2026',
    'CATEGORY_WORD': 'IV',
    'PEOPLE_COUNT': '9',
    'LEADER': 'Вельтищев Михаил Николаевич',
    'LEADER_SHORT': 'Вельтищев М.Н.',
    'LEADER_EMAIL': 'dichlofos-mv@yandex.ru',
    'CLUB': 'Горный Турклуб МГУ, Москва',
    'REGION': 'Памиро-Алай (Высокий Алай)',
    'DATE_START_PLAN': '11.07.2026',
    'DATE_END_PLAN': '02.08.2026',
    'DURATION_PLAN': '23',
    'DISTANCE_PLAN': '175',
    'DISTANCE_PLAN_ALL': '161,5',
    'DISTANCE_PLAN_RATED': '157,5',
    'MARSH_CIPHER': '11/3-403',
    'DATE_START': '11.07.2026',
    'DATE_END': '31.07.2026',
    'DATE_ACTIVE_START': '11.07.2026',
    'DATE_ACTIVE_END': '30.07.2026',
    'DURATION_ACTIVE': '20',
    'ACTIVE_DAYS': '20',
    'DISTANCE_ALL': '177,5',
    'DISTANCE_RATED': '172',
    'MAX_HEIGHT': '4620',
    'MAX_SLEEP': '4270',
    'VERSION': '0.1',
    'LAST_UPDATE': '29.11.2026',
    'REPO_NAME': 'vysoky-alay-2026',
    'REPO_URL': 'https://github.com/dichlofos/vysoky-alay-2026/blob/main',
    'MARSH_LINK': 'https://github.com/dichlofos/vysoky-alay-2026/tree/main/marshrutka',
    'FOOD_PER_DAY_PLAN': '550',
    'FOOD_TOTAL_PLAN': '106',
    'GROUP_GEAR_PLAN': '36',
    'PACK_MEN_PLAN': '30',
    'PACK_WOMEN_PLAN': '22',
}

def _write_file(file_name, contents):
    with open(file_name, 'w', encoding='utf-8') as f:
        f.write(contents)
    print(f"Written {file_name}")


def _load_waypoints():
    path = Path("tracks/waypoints.json")
    waypoints = json.loads(path.read_text(encoding="utf-8"))
    return {
        name.replace("-", "_"): f"N {lat:.5f} E {lon:.5f}"
        for name, (lat, lon) in waypoints.items()
    }


def _replace_metadata(file_name: str, metadata) -> str:
    text = _read_file(file_name)
    for key, value in metadata.items():
        sub = "{" + key + "}"
        # print(sub)
        text = text.replace(sub, value)

    fail = False
    for line in text.split("\n"):
        if re.search(r"\{[A-Z_][A-Z_0-9]*\}", line):
            print(f"NOT REPLACED: {line}")
            fail = True
    if fail:
        sys.exit(1)

    return text


def _tex_preprocess(text: str):
    assert "~---" not in text
    text = text.replace("\\т", "&nbsp;&ndash;")
    text = text.replace("\\г", "&deg;")
    text = text.replace("~--", "&nbsp;&ndash;")
    text = text.replace("~", "&nbsp;")
    text = text.replace("<<", "&laquo;")
    text = text.replace(">>", "&raquo;")
    return text


def _load_photos():
    days = {}
    keys = set()
    for photo in json.loads(_PHOTOS_DESC_NAME.read_text(encoding="utf-8")):
        day = photo["logical_day"]
        key = photo["photo_key"]
        path = _PHOTOS_DESC_NAME.parent / photo["filename"]
        if not isinstance(day, int) or day < 1:
            sys.exit(f"Не задан день фотографии {key}")
        if key in keys:
            sys.exit(f"Повторный ключ фотографии {key}")
        if not path.is_file():
            sys.exit(f"Не найдена фотография {path}")
        keys.add(key)
        lat, lon = photo["latitude"], photo["longitude"]
        coords = None
        if lat is not None and lon is not None:
            number = "_".join(path.stem.split("_")[:2])
            url = _PHOTO_MAP.format(point=f"{lat:.5f}/{lon:.5f}", number=number)
            coords = f"N {lat:.5f} E {lon:.5f} &nbsp; [nakarte.me]({url})"
        days.setdefault(day, []).append((key, path.as_posix(), coords))
    return days


def _insert_photos(text, days, *, pdf):
    used = set()

    def block(match):
        day = int(match[1])
        if day in used:
            sys.exit(f"Повторный блок фотографий за день {day}")
        if day not in days:
            sys.exit(f"Нет фотографий за день {day}")
        used.add(day)
        images = []
        for key, path, coords in days[day]:
            if pdf:
                image = (
                    r'\noindent\Begin{minipage}{\linewidth}\centering '
                    + f'![]({path} ""){{width=16cm}}'
                )
                if coords:
                    image += rf'\par\small {coords}'
                image += r'\par\End{minipage}'
            else:
                image = f'<a id="photo-{key}"></a>\n\n![]({path})'
                if coords:
                    image += f'\n\n{coords}'
            images.append(image)
        return "\n\n".join(images)

    result = re.sub(r"(?m)^\$photos[ \t]+(\d+)[ \t]*$", block, text)
    missing = days.keys() - used
    if missing:
        sys.exit(f"Пропущены блоки фотографий за дни {sorted(missing)}")
    return result


def _pass_links(report):
    links = []
    for heading, name in re.findall(r"^## (3\.\d+\. Перевал (.+))$", report, re.MULTILINE):
        # GitHub drops punctuation and replaces spaces with hyphens.
        anchor = re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
        links.append(f"{len(links) + 1}. [{name}]({_OUTPUT_REPORT_NAME_MD}#{anchor})")
    if not links:
        sys.exit("Не найдены заголовки перевалов для README")
    return "\n".join(links)


def main():
    metadata = {**_DATA, **_load_waypoints()}
    source_report_text = _replace_metadata(_REPORT_NAME, metadata)
    assert source_report_text
    source_report_text = insert_days(source_report_text, metadata["DATE_ACTIVE_START"], int(metadata["DURATION_ACTIVE"]))

    photos_by_day = _load_photos()
    photo_paths = {key: path for photos in photos_by_day.values() for key, path, _ in photos}
    cover_key = metadata["COVER_KEY"]
    if cover_key not in photo_paths:
        sys.exit(f"Не найдена фотография обложки {cover_key}")
    readme = _replace_metadata("source_readme.md", {
        **metadata,
        "COVER_PATH": photo_paths[cover_key],
        "PASS_LINKS": _pass_links(source_report_text),
    })
    _write_file("README.md", _tex_preprocess(readme))

    # fix times in tables
    source_lines = source_report_text.split('\n')
    fixed_source_lines = []
    kosher_source_lines = []
    in_segment_table = False


    for line in source_lines:

        kosher_line = line

        if '|' in line:
            new_line = re.sub(r'([0-9]+)ч ([0-9]+)м', r'\1:\2', line)
            if line != new_line:
                print("Fixed times in:", new_line)
                line = new_line
                kosher_line = new_line
            if 'ЧХВ' in line:
                in_segment_table = True

            """
            if in_segment_table:
                if '-|-' in line:
                    line = "-----|-|-|-|-----"

                cols = line.split('|')
                assert len(cols) == 5, str(len(cols))
                cols[2] = cols[2].replace('ЧХВ группы', 'ЧХВ')
                # remove unnecessary info for champ
                kosher_line = '|'.join(cols[0:3] + [cols[4]])
                print(kosher_line)
            """
        else:
            if in_segment_table:
                in_segment_table = False
                print()

        fixed_source_lines.append(line)
        kosher_source_lines.append(kosher_line)

    source_report_text = '\n'.join(fixed_source_lines)
    ch_report_text = '\n'.join(kosher_source_lines)

    md_report_text = source_report_text.replace('<!--@@BEGIN(MD)-->', '').replace('<!--@@END(MD)-->', '')
    md_report_text = re.sub(r'<!--@@BEGIN.TEX.-->.*?<!--@@END.TEX.-->', '', md_report_text, flags=re.DOTALL)
    assert "@@BEGIN" not in md_report_text
    assert "@@END" not in md_report_text

    pdf_report_text = source_report_text.replace('<!--@@BEGIN(TEX)-->', '').replace('<!--@@END(TEX)-->', '')
    pdf_report_text = re.sub(r'<!--@@BEGIN.MD.-->.*<!--@@END.MD.-->', '', pdf_report_text, flags=re.DOTALL)
    assert "@@BEGIN" not in pdf_report_text
    assert "@@END" not in pdf_report_text

    md_report_text = _tex_preprocess(md_report_text)
    pdf_report_text = _tex_preprocess(pdf_report_text)
    ch_report_text = _tex_preprocess(ch_report_text)

    for name, text, pdf in (
        (_OUTPUT_REPORT_NAME_MD, md_report_text, False),
        (_OUTPUT_REPORT_NAME_PDF, pdf_report_text, True),
        (_OUTPUT_REPORT_NAME_CH, ch_report_text, True),
    ):
        if pdf:
            # Start each chapter before Pandoc places its PDF bookmark.
            text = re.sub(
                r"(?m)^(?:(<!-- same-page -->)\n+|\\newpage\n\n+)?# ",
                lambda match: "# " if match[1] else "\\newpage\n\n# ",
                text,
            )
            # Keep each stop label and its coordinates on one line.
            text = re.sub(
                r"(?:MN-\d+&nbsp;)?\(`N \d+\.\d{5} E \d+\.\d{5}`\)",
                lambda m: r"`\mbox{`{=latex}" + m[0] + "`}`{=latex}",
                text,
            )
        _write_file(name, _insert_photos(text, photos_by_day, pdf=pdf))


if __name__ == "__main__":
    main()
