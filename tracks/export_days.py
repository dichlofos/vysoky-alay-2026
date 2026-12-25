"""Обновить миникарты, профили и статистику из рабочей группы RPL. Запуск из корня отчёта."""

import argparse
import json
import math
import subprocess
from pathlib import Path

import matplotlib
import minimaps

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator

RPL = Path.home() / "work/rpl"
GROUP = "cb316b4d-a740-44c5-a2a4-f416de65173f"
CARDS = Path("images/cards")

# Read geometry and saved totals in the same query. Never modify the RPL tracks.
READ_TRACKS = """
import django, json, os, sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rpl.settings')
django.setup()
from tracks.models import TrackGroup
from tracks.services import line_segments
group = TrackGroup.objects.get(public_id=sys.argv[1])
tracks = group.tracks.filter(deleted_at__isnull=True, points_count__gt=0)
print(json.dumps([dict(date=t.name[:10], id=str(t.public_id),
    distance_3d_m=t.distance_m, gain_m=t.elevation_gain_m, loss_m=t.elevation_loss_m,
    segments=line_segments(t.geojson['geometry'])) for t in tracks.order_by('name')]))
"""

PROFILES = """
import { buildElevationProfile } from './static/js/track-elevation.mjs';
import fs from 'node:fs';
const tracks = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log(JSON.stringify(tracks.map(({segments, ...track}) => {
  const {distance, runs, maxElevation} = buildElevationProfile(segments);
  return {...track, distance_2d_m: distance, max_elevation_m: maxElevation,
    runs: runs.map(run => run.map(p => [p.distance / 1000, p.elevation]))};
})));
"""


def save_profile(fig, ax, path):
    ax.grid(axis="y", color="#89ac84", lw=0.8)
    ax.tick_params(length=0, pad=6, labelsize=12)
    ax.spines[:].set_visible(False)
    ax.set_title("Высота, м", loc="left", fontsize=11, pad=9)
    ax.set_title("Расстояние, км", loc="right", fontsize=11, pad=9)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot(runs, length_km, path):
    fig, ax = plt.subplots(figsize=(9.23, 3))
    fig.subplots_adjust(left=0.085, right=0.965, bottom=0.155, top=0.885)
    for run in runs:
        ax.plot(
            *zip(*run), color="#942c32", lw=1, marker="." if len(run) == 1 else None
        )
    ax.set_xlim(0, length_km)
    ax.set_xticks([length_km * i / 4 for i in range(5)])
    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda x, _: f"{x:.1f}".replace(".", ","))
    )
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    ax.margins(y=0.1)
    save_profile(fig, ax, path)


def plot_route(days, path):
    """Суммируем расстояния дневных профилей без соединения разрывов GPS."""
    fig, ax = plt.subplots(figsize=(9.23, 4.65))
    fig.subplots_adjust(left=0.085, right=0.965, bottom=0.10, top=0.90)
    # Положение подписей в км. Сами пики берём из данных RPL.
    labels = {9: 45, 11: 71, 13: 92, 14: 114, 18: 137, 19: 161}
    offset = 0
    for day, row in enumerate(days, 1):
        for run in row["runs"]:
            ax.plot(
                [offset + x for x, _ in run],
                [y for _, y in run],
                color="#942c32",
                lw=1.1,
            )
        if day in minimaps.PASS_NAMES:
            x, y = max((p for run in row["runs"] for p in run), key=lambda p: p[1])
            peak = (offset + x, y)
            ax.scatter(*peak, s=32, color="#942c32", edgecolor="white", zorder=4)
            ax.annotate(
                minimaps.PASS_NAMES[day].replace(" ", "\n"),
                peak,
                xytext=(labels[day], 5000),
                ha="center",
                va="bottom",
                fontsize=10.5,
                color="#162734",
                fontweight="medium",
                arrowprops={
                    "arrowstyle": "-",
                    "color": "#647381",
                    "lw": 0.9,
                    "shrinkB": 4,
                },
            )
        offset += row["distance_2d_m"] / 1000
    ax.set_xlim(0, offset)
    ax.set_ylim(1400, 5550)
    ax.set_yticks(range(1500, 5000, 500))
    ax.set_xticks([*range(0, int(offset) - 10, 20), offset])
    ax.xaxis.set_major_formatter(
        FuncFormatter(
            lambda x, _: f"{x:.1f}".replace(".", ",") if x == offset else str(int(x))
        )
    )
    save_profile(fig, ax, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Не загружать недостающие тайлы OpenTopoMap",
    )
    args = parser.parse_args()
    raw = subprocess.check_output(
        [".venv/bin/python", "-B", "-c", READ_TRACKS, GROUP], cwd=RPL
    )
    days = json.loads(
        subprocess.check_output(
            ["node", "--input-type=module", "-e", PROFILES], input=raw, cwd=RPL
        )
    )
    if [d["date"] for d in days] != [f"2026-07-{i}" for i in range(11, 31)]:
        raise ValueError("Ожидается один трек на каждую дату с 11 по 30 июля")
    tracks = json.loads(raw)
    waypoints = json.loads(Path("tracks/waypoints.json").read_text())
    CARDS.mkdir(exist_ok=True)
    plot_route(days, CARDS / "elevation.png")
    maps = minimaps.overview_specs(tracks, waypoints)
    for day, row in enumerate(days, 1):
        path = CARDS / f"{day:02}_07{day + 10}_ele.png"
        runs = row.pop("runs")
        if not runs or not math.isfinite(row["distance_2d_m"]):
            raise ValueError(row["date"])
        plot(runs, row["distance_2d_m"] / 1000, path)
        row["profile"] = str(path)
        map_path = CARDS / f"{day:02}_07{day + 10}_map.jpg"
        maps[map_path.name] = minimaps.map_spec(
            day, tracks[day - 1]["segments"], waypoints
        )
        row["map"] = str(map_path)
    command = [
        ".venv/bin/python",
        "-B",
        "manage.py",
        "export_minimaps",
        "--input",
        "-",
        "--output",
        str(CARDS.resolve()),
    ]
    if args.offline:
        command.append("--offline")
    subprocess.run(command, cwd=RPL, input=json.dumps(maps).encode(), check=True)
    Path("tracks/days.json").write_text(
        json.dumps(days, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
