"""Avvio della pipeline: `uv run python -m pipeline [step ...]` (senza argomenti: tutti gli step)."""
from __future__ import annotations

import argparse
import importlib
import time

from pipeline import io

STEPS = [
    ("scarica", "s01_fetch"),
    ("area", "s02_study_area"),
    ("griglia", "s03_grid"),
    ("edifici", "s04_buildings"),
    ("dasimetria", "s05_dasymetric"),
    ("indicatori", "s06_indicators"),
    ("indici", "s07_indices"),
    ("gruppi", "s08_groups"),
    ("comuni", "s09_comuni"),
    ("esporta", "s10_export"),
]


def main() -> None:
    names = [s[0] for s in STEPS]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("steps", nargs="*", choices=names + ["tutti"], default="tutti",
                    help="step da eseguire (predefinito: tutti)")
    ap.add_argument("--da", dest="start", choices=names, help="esegui da questo step fino alla fine")
    args = ap.parse_args()

    if args.start:
        todo = names[names.index(args.start):]
    elif "tutti" in args.steps:
        todo = names
    else:
        todo = [n for n in names if n in args.steps]

    for name, module in STEPS:
        if name not in todo:
            continue
        t0 = time.time()
        print(f"[{name}]")
        importlib.import_module(f"pipeline.{module}").run()
        print(f"  completato in {io.it(time.time() - t0, '.1f')}s")


if __name__ == "__main__":
    main()
