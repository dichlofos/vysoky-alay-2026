"""Дневные блоки отчёта. При сборке используются локальные данные без доступа к RPL."""

import json
import re
from datetime import date, time, timedelta
from pathlib import Path

MEAL_THRESHOLD_MIN = 20


def minutes(value):
    t = time.fromisoformat(value.zfill(5))
    return t.hour * 60 + t.minute


def duration(value, estimated=False):
    hours, mins = divmod(value, 60)
    return ("около~" if estimated else "") + f"{hours}:{mins:02d}"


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
        result[day] = (start, end, net, gross, net_estimated, gross_estimated)
    return result


def distances(track):
    return [
        f"{track[key] / 1000:.1f}".replace(".", ",")
        for key in ("distance_2d_m", "distance_3d_m")
    ]


def schedule(tracks, times, first):
    stages = Path("source/actual.md").read_text().splitlines()[2:]
    rows = [
        "|Дата|День|Участок маршрута|2D|3D|H+|H−|H-макс|Н-сон|ЧХВ|ГХВ|",
        "|------|----:|--------------------------------------------|----:|----:|-----:|-----:|--------:|------:|--------:|--------:|",
    ]
    walking_days = []
    for line in stages:
        number, route, sleep = (
            v.strip() for v in line.removeprefix("|").removesuffix("|").split("|")
        )
        day = int(number)
        stamp = (first + timedelta(days=day - 1)).strftime("%d.%m")
        if route.endswith("(авто)"):
            rows.append(f"|{stamp}|{day}|{route}|||||||||")
            continue
        walking_days.append(day)
        track = tracks[day - 1]
        km, spatial = distances(track)
        maximum = round(track["max_elevation_m"] / 10) * 10
        net, gross = map(duration, times[day][2:4])
        rows.append(
            f"|{stamp}|{day}|{route}|{km}|{spatial}|{track['gain_m']:.0f}|"
            f"{track['loss_m']:.0f}|{maximum}|{sleep}|{net}|{gross}|"
        )
    if walking_days != list(range(1, len(tracks) + 1)):
        raise ValueError("Проверьте порядок ходовых дней в source/actual.md")
    totals = {
        key: sum(t[key] for t in tracks)
        for key in ("distance_2d_m", "distance_3d_m", "gain_m", "loss_m")
    }
    km, spatial = distances(totals)
    net, gross = (duration(sum(t[i] for t in times.values())) for i in (2, 3))
    rows.append(
        f"|||**Итого пешком**|{km}|{spatial}|{totals['gain_m']:.0f}|"
        f"{totals['loss_m']:.0f}|||{net}|{gross}|"
    )
    return "\n".join(rows)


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
        start, end, net_min, gross_min, net_est, gross_est = times[day]
        net = duration(net_min, net_est)
        gross = duration(gross_min, gross_est)
        km = distances(track)
        return (
            f'![]({profile} "День {day}: Высотный профиль")\n\n'
            f'![]({minimap} "День {day}: Миникарта")\n\n'
            "| Выход | Финиш | ЧХВ | ГХВ | 2D, км | 3D, км | Набор, м | Сброс, м |\n"
            "|------:|------:|----------:|----------:|-------:|-------:|---------:|---------:|\n"
            f"| {start} | {end} | {net} | {gross} | {km[0]} | {km[1]} | "
            f"{track['gain_m']:.0f} | {track['loss_m']:.0f} |"
        )

    text = re.sub(pattern, block, text)
    return text.replace("$schedule", schedule(tracks, times, first))
