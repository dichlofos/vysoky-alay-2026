"""Параметры дневных миникарт для команды RPL export_minimaps."""

ZOOM = [13, 13, 13, 13, 13, 13, 13, 14, 14, 14, 14, 14, 14, 14, 12, 13, 13, 14, 13, 12]
PASS_NAMES = {
    9: "Тильбе Центральный",
    11: "Иолису Западный",
    13: "ЛИАП Южный",
    14: "Янгидаван Западный",
    18: "Снежный Горб",
    19: "Бокбаш Северный",
}

# Подписи располагаем относительно точек с учётом направления трека.
# Отрицательное смещение по x означает выравнивание по правому краю.
SPECIAL = {
    7: ("ZABROSKA-1", "Заброска 1", 11, 6),
    8: ("ZABROSKA-1", "Заброска 1", -10, 26),
    9: ("TUR-TILBE-CENTRAL", "Тур", -10, 15),
    11: ("TUR-IOLISU-ZAP", "Тур", -10, -9),
    13: ("SEDLO-LIAP-YUZH", "Седловина", -8, -16),
    14: ("TUR-YANGIDAVAN-ZAP", "Тур", -10, 5),
    15: ("ZABROSKA-2", "Заброска 2", -10, 6),
    18: ("SEDLO-SNEZHNY-GORB", "Седловина", 18, 5),
    19: ("SEDLO-BOKBASH-SEV", "Седловина", -11, 6),
}
OFFSETS = {
    1: ((11, 5), (11, 6)),
    2: ((11, -9),),
    3: ((11, -10), (-11, 29)),
    4: ((-11, -9), (-10, -9), (9, 23)),
    5: ((-11, 5), (11, 6), (11, 6)),
    6: ((11, 5), (-11, 6), (11, 6)),
    7: ((11, 5), (-11, 6)),
    8: ((-11, 6), (11, 13), (11, -14)),
    9: ((-11, -8), (11, 5)),
    10: ((16, 2), (-11, -9), (11, 18)),
    11: ((11, 23), (-11, -11), (11, 23)),
    12: ((-11, -9), (-11, 23)),
    13: ((11, 23), (11, 6), (-10, 23)),
    14: ((11, 15), (11, 6), (-11, 6)),
    15: ((11, 6), (11, 5)),
    16: ((11, 12), (-11, 23)),
    17: ((-11, 5), (11, 6), (11, 6)),
    18: ((11, -10), (-11, 23)),
    19: ((11, -10), (11, 7), (-11, 4)),
    20: ((11, -10), (-11, 28), (-12, 21)),
}


def markers(day, segments, waypoints):
    start = segments[0][0][:2][::-1] if day == 1 else waypoints[f"MN-{day - 1}"]
    end = waypoints[f"MN-{day}"]
    lunch = waypoints.get(f"OBED-{day}")
    points = [(start, "Старт" if day == 1 else f"MN-{day - 1}"), (end, f"MN-{day}")]
    if start == end:
        points = [(end, f"MN-{day - 1}, MN-{day}")]
    if lunch and lunch != end:
        points.append((lunch, "Обед"))
    for (point, name), (dx, dy) in zip(points, OFFSETS[day], strict=True):
        yield point, name, dx, dy
    if day in SPECIAL:
        key, name, dx, dy = SPECIAL[day]
        yield waypoints[key], name, dx, dy


def map_spec(day, segments, waypoints):
    spec = {
        "segments": segments,
        "zoom": ZOOM[day - 1],
        "markers": [
            {
                "point": point[::-1],
                "label": name,
                "offset": [dx, dy],
                "color": "14375a" if name.startswith(("MN", "Старт")) else "a53218",
            }
            for point, name, dx, dy in markers(day, segments, waypoints)
        ],
    }
    # Сохраняем кадрирование двух согласованных образцов в пикселях Web Mercator.
    if day == 4:
        spec["bounds"] = [1462336, 796616, 704, 398]
    if day == 9:
        spec["bounds"] = [2926124, 1594880, 710, 444]
    return spec


def overview_specs(tracks, waypoints):
    """Два листа одного масштаба. День 12 виден на обоих."""

    def marker(key, label, dx, dy):
        if key == "start":
            point = tracks[0]["segments"][0][0][:2]
        elif key == "finish":
            point = tracks[-1]["segments"][-1][-1][:2]
        else:
            point = waypoints[key][::-1]
        return {
            "point": point,
            "label": label,
            "offset": [dx, dy],
            "color": "a53218" if key.startswith(("TUR-", "SEDLO-")) else "14375a",
        }

    def sheet(days, left, markers):
        return {
            "segments": [s for day in days for s in day["segments"]],
            "zoom": 11,
            "bounds": [left, 199006, 880, 490],
            "markers": markers,
        }

    return {
        "overview_1.jpg": sheet(
            tracks[:12],
            365312,
            [
                marker("start", "Старт", 11, 5),
                marker("TUR-TILBE-CENTRAL", PASS_NAMES[9], -9, 29),
                marker("TUR-IOLISU-ZAP", PASS_NAMES[11], 9, 25),
                marker("MN-11", "MN-11", -3, -13),
                marker("MN-12", "MN-12", 11, 6),
            ],
        ),
        "overview_2.jpg": sheet(
            tracks[11:],
            365870,
            [
                marker("MN-11", "MN-11", -10, -10),
                marker("MN-12", "MN-12", -10, 30),
                marker("SEDLO-LIAP-YUZH", PASS_NAMES[13], 8, 29),
                marker("TUR-YANGIDAVAN-ZAP", PASS_NAMES[14], 12, 22),
                marker("SEDLO-SNEZHNY-GORB", PASS_NAMES[18], 11, -14),
                marker("SEDLO-BOKBASH-SEV", PASS_NAMES[19], 14, -8),
                marker("finish", "Финиш", -5, -15),
            ],
        ),
    }
