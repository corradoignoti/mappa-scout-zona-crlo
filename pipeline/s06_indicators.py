"""Step 6 - conteggi derivati, quote, densità, celle significative e rank 0-100."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from . import config, io


def _share(num: pd.Series, den: pd.Series, scale: float = 100.0) -> pd.Series:
    return (scale * num / den.where(den > 0)).astype(float)


def pct_rank(values: pd.Series, mask: pd.Series) -> pd.Series:
    """Rank 0-100 = 100 * rango medio / n, calcolato solo sulle celle di `mask` (NaN altrove).

    Stessa definizione dei dati di riferimento di Varese (verificata sul loro esagoni.geojson).
    """
    out = pd.Series(np.nan, index=values.index)
    sel = mask & values.notna()
    n = int(sel.sum())
    if n:
        out[sel] = 100.0 * rankdata(values[sel], method="average") / n
    return out


def compute(h: pd.DataFrame, sig_cfg: dict) -> pd.DataFrame:
    h = h.copy()
    h["pop_2023"] = h["P1"]
    h["giovani_0_14_2023"] = h["P14"] + h["P15"] + h["P16"]
    h["bacino_scout_proxy"] = h["P15"] + h["P16"] + h["P17"]  # fasce 5-9, 10-14, 15-19 anni
    h["stranieri_2023"] = h["ST1"]
    h["stranieri_0_14_2023"] = h["ST22"]
    h["basso_titolo"] = h["P86"] + h["P87"] + h["P88"]
    h["famiglie_2023"] = h["PF1"]
    h["fam_numerose"] = h["PF7"] + h["PF8"]

    h["quota_0_14_2023"] = _share(h["giovani_0_14_2023"], h["pop_2023"])
    h["quota_scout_proxy"] = _share(h["bacino_scout_proxy"], h["pop_2023"])
    h["quota_stranieri"] = _share(h["stranieri_2023"], h["pop_2023"])
    h["quota_stranieri_0_14"] = _share(h["stranieri_0_14_2023"], h["giovani_0_14_2023"])
    h["quota_basso_titolo"] = _share(h["basso_titolo"], h["P83"])
    h["quota_laureati"] = _share(h["P90"], h["P83"])
    h["quota_fam_numerose"] = _share(h["fam_numerose"], h["famiglie_2023"])
    h["residenti_per_abit"] = _share(h["P1"], h["A2"], scale=1.0)
    h["quota_abit_vuote"] = _share(h["A3"], h["A8"])
    h["dens_pop_2023"] = h["pop_2023"] / h["area_kmq"]
    h["dens_scout_kmq"] = h["bacino_scout_proxy"] / h["area_kmq"]

    sig = (h["pop_2023"] >= sig_cfg["min_pop"]) & (h["bacino_scout_proxy"] >= sig_cfg["min_scout_proxy"])
    h["cella_significativa"] = sig
    h["valida_quota_stranieri_0_14"] = sig & (h["giovani_0_14_2023"] >= sig_cfg["min_children_0_14"])

    h["rank_bacino_scout"] = pct_rank(h["bacino_scout_proxy"], sig)
    h["rank_quota_scout"] = pct_rank(h["quota_scout_proxy"], sig)
    h["rank_dens_scout"] = pct_rank(h["dens_scout_kmq"], sig)
    h["rank_stranieri_0_14"] = pct_rank(h["quota_stranieri_0_14"], sig)
    h["rank_basso_titolo"] = pct_rank(h["quota_basso_titolo"], sig)
    h["rank_fam_numerose"] = pct_rank(h["quota_fam_numerose"], sig)
    h["rank_residenti_per_abit"] = pct_rank(h["residenti_per_abit"], sig)

    # Versioni per la visualizzazione nella web map. La quota di minori stranieri è mostrata solo
    # dove il denominatore 0-14 è abbastanza ampio, per evitare falsi hotspot nelle celle quasi vuote.
    h["rank_quota_stranieri_0_14"] = pct_rank(h["quota_stranieri_0_14"], h["valida_quota_stranieri_0_14"])
    h["rank_quota_basso_titolo"] = h["rank_basso_titolo"]
    h["rank_quota_fam_numerose"] = h["rank_fam_numerose"]
    h["rank_residenti_per_abitazione"] = h["rank_residenti_per_abit"]
    return h


def sensitivity_report(h: pd.DataFrame) -> None:
    """Stampa quante celle sarebbero significative con soglie alternative."""
    print("  sensibilità delle soglie (pop minima x ragazzi 5-19 minimi -> celle significative, quota di residenti):")
    tot = h["pop_2023"].sum()
    for mp in (50, 100, 150, 200):
        cells = []
        for ms in (5, 10, 20):
            m = (h["pop_2023"] >= mp) & (h["bacino_scout_proxy"] >= ms)
            cells.append(f"{ms:>2}: {io.it(int(m.sum()), '>5,')} ({io.it(100 * h.loc[m, 'pop_2023'].sum() / tot, '4.1f')}%)")
        print(f"    pop>={mp:<4} " + "  ".join(cells))


def run() -> None:
    cfg = config.load()
    h = io.load("hex_counts")
    h = compute(h, cfg["significance"])
    sensitivity_report(h)
    print(f"  celle significative: {io.it(int(h['cella_significativa'].sum()), ',')} / {io.it(len(h), ',')}")
    io.save(h, "hex_indicators")
