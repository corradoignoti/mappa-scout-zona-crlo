"""Controlli di coerenza sui dati esportati per la web map (da eseguire dopo la pipeline)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline import schema
from pipeline.s06_indicators import pct_rank

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web_map" / "data"
REF = ROOT / "reference" / "web_map" / "data"


def _props(path: Path) -> pd.DataFrame:
    with open(path, encoding="utf-8") as fh:
        return pd.DataFrame([f["properties"] for f in json.load(fh)["features"]])


@pytest.fixture(scope="module")
def hexes() -> pd.DataFrame:
    if not (OUT / "esagoni.geojson").exists():
        pytest.skip("esegui prima la pipeline")
    return _props(OUT / "esagoni.geojson")


@pytest.mark.parametrize("name,fields", [
    ("esagoni", schema.ESAGONI), ("top5", schema.TOP5),
    ("gruppi_scout", schema.GRUPPI), ("gruppi_scout_zone_vicine", schema.GRUPPI_VICINI),
])
def test_schema_matches_reference(name, fields):
    ref = REF / f"{name}.geojson"
    if not ref.exists():
        pytest.skip("dati di riferimento non disponibili")
    assert list(_props(ref).columns) == fields
    if (OUT / f"{name}.geojson").exists():
        assert list(_props(OUT / f"{name}.geojson").columns) == fields


def test_pct_rank_definition():
    v = pd.Series([3.0, 1.0, 2.0, 2.0, np.nan])
    m = pd.Series([True, True, True, True, False])
    r = pct_rank(v, m)
    assert r.tolist()[:4] == [100.0, 25.0, 62.5, 62.5]
    assert np.isnan(r.iloc[4])


def test_indices_recompute(hexes):
    s = 0.10 * hexes.rank_bacino_scout + 0.40 * hexes.rank_quota_scout + 0.50 * hexes.rank_dens_scout
    f = (0.30 * hexes.rank_stranieri_0_14 + 0.30 * hexes.rank_basso_titolo
         + 0.20 * hexes.rank_fam_numerose + 0.20 * hexes.rank_residenti_per_abit)
    sig = hexes.cella_significativa
    assert np.allclose(s[sig], hexes.indice_scout_territoriale[sig], atol=1e-3)
    assert np.allclose(f[sig], hexes.indice_fragilita_educativa[sig], atol=1e-3)
    assert hexes.loc[~sig, "indice_scout_territoriale"].isna().all()


def test_classes(hexes):
    sig = hexes.cella_significativa
    assert (hexes.loc[~sig, "classe_confronto_scout_fragilita"] == "non significativa").all()
    both = sig & (hexes.indice_scout_territoriale >= 60) & (hexes.indice_fragilita_educativa >= 60)
    assert (hexes.loc[both, "classe_confronto_scout_fragilita"] == "priorità educativa scout").all()


def test_validity_flag(hexes):
    v = hexes.valida_quota_stranieri_0_14
    assert not (v & ~hexes.cella_significativa).any()
    assert hexes.loc[~v, "rank_quota_stranieri_0_14"].isna().all()


def test_top5(hexes):
    t = _props(OUT / "top5.geojson")
    cand = hexes[hexes.classe_confronto_scout_fragilita == "priorità educativa scout"]
    exp = cand.sort_values(["indice_fragilita_educativa", "indice_priorita_educativa_scout"], ascending=False).head(5)
    assert t.hex_id.tolist() == exp.hex_id.tolist()


def test_every_hex_has_group_and_comune(hexes):
    assert hexes.gruppo_scout_piu_vicino.notna().all()
    assert hexes.comune_prevalente.notna().all()
