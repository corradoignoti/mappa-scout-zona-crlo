"""Elenchi dei campi in uscita, identici alla web map di riferimento di Varese (reference/web_map/data)."""

# Variabili ISTAT per sezione di censimento ridistribuite sugli esagoni (sommate)
SECTION_VARS = [
    "P1", "P14", "P15", "P16", "P17", "P83", "P86", "P87", "P88", "P90",
    "ST1", "ST22", "PF1", "PF7", "PF8", "A2", "A3", "A8",
]
# Attributi delle basi territoriali 2021 (file dei confini), anch'essi sommati
BASE21_VARS = ["POP21", "FAM21", "ABI21", "EDI21"]

ESAGONI = [
    "hex_id", "area_kmq", *SECTION_VARS, *BASE21_VARS, "n_sezioni_contribuenti",
    "pop_2023", "giovani_0_14_2023", "bacino_scout_proxy", "stranieri_2023",
    "stranieri_0_14_2023", "basso_titolo", "famiglie_2023", "fam_numerose",
    "quota_0_14_2023", "quota_scout_proxy", "quota_stranieri", "quota_stranieri_0_14",
    "quota_basso_titolo", "quota_laureati", "quota_fam_numerose", "residenti_per_abit",
    "quota_abit_vuote", "dens_pop_2023", "dens_scout_kmq", "cella_significativa",
    "rank_bacino_scout", "rank_quota_scout", "rank_dens_scout", "rank_stranieri_0_14",
    "rank_basso_titolo", "rank_fam_numerose", "rank_residenti_per_abit",
    "indice_scout_territoriale", "indice_fragilita_educativa", "indice_priorita_educativa_scout",
    "bacino_scout_alto", "fragilita_educativa_alta", "classe_confronto_scout_fragilita",
    "gruppo_scout_piu_vicino", "distanza_gruppo_scout_km", "centroide_lon", "centroide_lat",
    "rank_quota_stranieri_0_14", "rank_quota_basso_titolo", "rank_quota_fam_numerose",
    "rank_residenti_per_abitazione", "valida_quota_stranieri_0_14",
    "comune_prevalente", "comuni_esagoni",
]

TOP5 = [f for f in ESAGONI[: ESAGONI.index("gruppo_scout_piu_vicino")]] + [
    "rank_top5", "gruppo_scout_piu_vicino", "distanza_gruppo_scout_km", "centroide_lon", "centroide_lat",
]

GRUPPI = [
    "nome", "indirizzo", "cap", "citta", "provincia", "email", "sito_web", "indirizzo_completo",
    "fonte", "tipo", "query_geocoding_usata", "latitudine", "longitudine", "url", "comune",
]

GRUPPI_VICINI = [
    "nome", "indirizzo", "cap", "citta", "provincia", "zona", "email", "sito_web",
    "indirizzo_completo", "fonte", "tipo", "query_geocoding_usata", "latitudine", "longitudine",
]

CLASSES = {
    "both": "priorità educativa scout",
    "scout": "bacino scout alto",
    "frag": "fragilità educativa alta",
    "none": "priorità ordinaria",
    "nonsig": "non significativa",
}
