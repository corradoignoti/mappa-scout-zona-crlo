"""Caricamento di config.yaml e percorsi del progetto."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Paths:
    raw: Path
    interim: Path
    manual: Path
    out: Path


@lru_cache(maxsize=1)
def load() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def paths() -> Paths:
    p = load()["paths"]
    out = Paths(**{k: ROOT / v for k, v in p.items()})
    for d in (out.raw, out.interim, out.out):
        d.mkdir(parents=True, exist_ok=True)
    return out
