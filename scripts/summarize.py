#!/usr/bin/env python3
"""Print per-run and mean gem5 statistics for the three test mechanisms."""

import argparse
import statistics
from pathlib import Path

MECHANISMS = ("int", "sysenter", "syscall")
METRICS = ("simTicks", "simSeconds", "hostSeconds")


def read_stats(path: Path) -> dict:
    values = {}
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            parts = line.split()
            if len(parts) < 2 or parts[0] not in METRICS:
                continue
            try:
                values[parts[0]] = float(parts[1])
            except ValueError:
                continue
    return values


def fmt(value):
    return "-" if value is None else f"{value:.6g}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Aggregate gem5 stats.txt files")
    parser.add_argument("--results", required=True, type=Path)
    args = parser.parse_args()

    root = args.results.expanduser().resolve()
    rows = {mechanism: [] for mechanism in MECHANISMS}

    print(f"Results directory: {root}")
    print(f"{'mechanism':<12} {'run':>5} {'simTicks':>16} {'simSeconds':>14} {'hostSeconds':>14}")
    print("-" * 66)

    for mechanism in MECHANISMS:
        run_dirs = sorted(
            (root / mechanism).glob("run*"),
            key=lambda p: (0, int(p.name[3:])) if p.name[3:].isdigit() else (1, p.name),
        )
        for run_dir in run_dirs:
            stats_file = run_dir / "stats.txt"
            if not stats_file.is_file():
                continue
            values = read_stats(stats_file)
            if not values:
                continue
            rows[mechanism].append(values)
            print(
                f"{mechanism:<12} {run_dir.name[3:]:>5} "
                f"{fmt(values.get('simTicks')):>16} "
                f"{fmt(values.get('simSeconds')):>14} "
                f"{fmt(values.get('hostSeconds')):>14}"
            )

    print("\nСредние значения по имеющимся прогонам:")
    print(f"{'mechanism':<12} {'runs':>5} {'simTicks':>16} {'simSeconds':>14} {'hostSeconds':>14}")
    print("-" * 66)
    found = False
    for mechanism in MECHANISMS:
        samples = rows[mechanism]
        if not samples:
            continue
        found = True
        means = {
            metric: (
                statistics.mean(sample[metric] for sample in samples if metric in sample)
                if any(metric in sample for sample in samples)
                else None
            )
            for metric in METRICS
        }
        print(
            f"{mechanism:<12} {len(samples):>5} "
            f"{fmt(means['simTicks']):>16} "
            f"{fmt(means['simSeconds']):>14} "
            f"{fmt(means['hostSeconds']):>14}"
        )

    if not found:
        print("Статистика не найдена. Сначала выполните make sim-int / sim-sysenter / sim-syscall.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
