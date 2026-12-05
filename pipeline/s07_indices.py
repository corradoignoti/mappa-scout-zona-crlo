"""Step 7 - indici compositi e classi interpretative."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, io
from .schema import CLASSES


def compute(h: pd.DataFrame, w: dict) -> pd.DataFrame:
    h = h.copy()
    h["indice_scout_territoriale"] = sum(wt * h[col] for col, wt in w["scout"].items())
    h["indice_fragilita_educativa"] = sum(wt * h[col] for col, wt in w["fragility"].items())
    h["indice_priorita_educativa_scout"] = (
        w["priority"]["scout"] * h["indice_scout_territoriale"]
        + w["priority"]["fragility"] * h["indice_fragilita_educativa"]
    )
    t = w["class_threshold"]
    sig = h["cella_significativa"]
    s_hi = sig & (h["indice_scout_territoriale"] >= t)
    f_hi = sig & (h["indice_fragilita_educativa"] >= t)
    h["bacino_scout_alto"] = s_hi
    h["fragilita_educativa_alta"] = f_hi
    h["classe_confronto_scout_fragilita"] = np.select(
        [~sig, s_hi & f_hi, s_hi, f_hi],
        [CLASSES["nonsig"], CLASSES["both"], CLASSES["scout"], CLASSES["frag"]],
        default=CLASSES["none"],
    )
    return h


def top5(h: pd.DataFrame) -> pd.DataFrame:
    """Le 5 celle "priorità educativa scout" con fragilità più alta, poi priorità (come nella guida di Varese)."""
    t = h[h["classe_confronto_scout_fragilita"] == CLASSES["both"]]
    t = t.sort_values(["indice_fragilita_educativa", "indice_priorita_educativa_scout"], ascending=False).head(5).copy()
    t["rank_top5"] = range(1, len(t) + 1)
    return t


def run() -> None:
    cfg = config.load()
    h = compute(io.load("hex_indicators"), cfg["weights"])
    print("  classi:")
    for k, v in h["classe_confronto_scout_fragilita"].value_counts().items():
        print(f"    {k:<28} {v:>5}")
    io.save(h, "hex_indices")
