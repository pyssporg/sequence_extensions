"""CSV input and owned-output cleanup for the imaginary flow example."""

from __future__ import annotations

import csv
from pathlib import Path


def read_samples(raw_path: Path) -> list[dict[str, float]]:
    """Read the raw CSV and drop rows with non-numeric or missing fields."""
    samples: list[dict[str, float]] = []
    with raw_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            try:
                samples.append(
                    {
                        "time_s": float(row["time_s"]),
                        "command": float(row["command"]),
                        "measured": float(row["measured"]),
                    }
                )
            except (KeyError, TypeError, ValueError):
                continue
    return sorted(samples, key=lambda sample: sample["time_s"])


def remove_stale_simulations(out_dir: Path, simulations: int) -> None:
    """Remove owned files for retired branches; preserve unknown files and symlinks."""
    for candidate in out_dir.glob("simulation_*"):
        suffix = candidate.name.removeprefix("simulation_")
        try:
            run = int(suffix)
        except ValueError:
            continue
        if (
            run < simulations
            or candidate.name != f"simulation_{run}"
            or candidate.is_symlink()
            or not candidate.is_dir()
        ):
            continue
        for name in ("simulation.json", "report.json"):
            artifact = candidate / name
            if artifact.is_file() and not artifact.is_symlink():
                artifact.unlink()
        try:
            candidate.rmdir()
        except OSError:
            pass
