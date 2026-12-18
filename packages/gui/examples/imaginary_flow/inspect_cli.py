"""CLI entry point for the imaginary flow's selective resolution demo."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from inspection import override_and_resolve, selective_expansion


def main(argv=None):
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-path", type=Path, default=base / "data" / "raw_measurements.csv")
    parser.add_argument("--out-dir", type=Path, default=base / "_out")
    parser.add_argument("--simulations", type=int, default=2)
    parser.add_argument("--expanded-simulations", type=int, default=3)
    parser.add_argument("--gain", type=float, default=0.5)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args(argv)

    result = {
        "selective_expansion": selective_expansion(
            raw_path=args.raw_path,
            out_dir=args.out_dir,
            simulations=args.simulations,
            workers=args.workers,
        ),
        "override_and_resolve": override_and_resolve(
            raw_path=args.raw_path,
            out_dir=args.out_dir,
            simulations=args.simulations,
            expanded_simulations=args.expanded_simulations,
            branch_gain=args.gain,
            workers=args.workers,
        ),
    }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
