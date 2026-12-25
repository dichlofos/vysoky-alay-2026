"""Дневные блоки отчёта. При сборке используются локальные данные без доступа к RPL."""

import json
import re
from datetime import date, time, timedelta
from pathlib import Path

MEAL_THRESHOLD_MIN = 20


def minutes(value):
    t = time.fromisoformat(value.zfill(5))
    return t.hour * 60 + t.minute


def duration(value):
    hours, mins = divmod(value, 60)
    return f"{hours}:{mins:02d}"


def read_times():
    result = {}
    for line in Path("chrono/intervals.txt").read_text().splitlines():
        fields = line.partition("#")[0].split()
        if not fields:
            continue
        number, start, end, *breaks = fields
        day = int(number)
        previous = minutes(start)
        gross = minutes(end) - previous
        net = gross
        net_estimated = gross_estimated = False
        for pause in breaks:
            kind, _, interval = pause.rpartition("=")
            if kind not in ("", "ЕДА", "ПОСТ"):
                raise ValueError(f"День {day}, неизвестный тип остановки {kind}")
            estimated = interval.startswith("~")
            if estimated:
                length = int(interval[1:])
                if length <= 0:
                    raise ValueError(line)
                net_estimated = True
            else:
                a, b = map(minutes, interval.split("-"))
                if not previous <= a < b <= minutes(end):
                    raise ValueError(f"День {day}, ошибка в границах остановки {pause}")
                length = b - a
                previous = b
            net -= length
            if kind == "ПОСТ" or (kind == "ЕДА" and length >= MEAL_THRESHOLD_MIN):
                gross -= length
                gross_estimated |= estimated
        if day in result or not 0 < net <= gross:
            raise ValueError(line)
        result[day] = (
            start,
            end,
            ("около~" if net_estimated else "") + duration(net),
            ("около~" if gross_estimated else "") + duration(gross),
        )
    return result


def insert_days(text, start_date, count):
    day, month, year = map(int, start_date.split("."))
    first = date(year, month, day)
    times = read_times()
    tracks = json.loads(Path("tracks/days.json").read_text())
    numbers = list(range(1, count + 1))
    pattern = r"(?m)^\$day[ \t]+(\d+)[ \t]*$"
    if (
        list(map(int, re.findall(pattern, text))) != numbers
        or sorted(times) != numbers
        or len(tracks) != count
    ):
        raise ValueError("Проверьте номера дневных блоков, интервалы и число треков")

    def block(match):
        day = int(match[1])
        track = tracks[day - 1]
        profile = Path(track["profile"])
        minimap = Path(track["map"])
        if (
            date.fromisoformat(track["date"]) != first + timedelta(days=day - 1)
            or not profile.is_file()
            or not minimap.is_file()
        ):
            raise ValueError(
                f"День {day}, проверьте дату трека и файлы профиля и миникарты"
            )
        start, end, net, gross = times[day]
        km = [
            f"{track[key] / 1000:.1f}".replace(".", ",")
            for key in ("distance_2d_m", "distance_3d_m")
        ]
        return (
            f'![]({profile} "День {day}: Высотный профиль")\n\n'
            f'![]({minimap} "День {day}: Миникарта")\n\n'
            "| Выход | Финиш | ЧХВ | ГХВ | 2D, км | 3D, км | Набор, м | Сброс, м |\n"
            "|------:|------:|----------:|----------:|-------:|-------:|---------:|---------:|\n"
            f"| {start} | {end} | {net} | {gross} | {km[0]} | {km[1]} | "
            f"{track['gain_m']:.0f} | {track['loss_m']:.0f} |"
        )

    return re.sub(pattern, block, text)
