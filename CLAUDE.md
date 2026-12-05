# Mappa scout – Zona AGESCI Cremona-Lodi

Mappa web a esagoni dei gruppi scout AGESCI e di indicatori territoriali per la Zona AGESCI Cremona-Lodi
(Provincia di Cremona 019 + Provincia di Lodi 098), sul modello della mappa della Zona AGESCI Varese:
https://lbiella.github.io/mappa-agesci-zona-varese/web_map/ (repo: https://github.com/lbiella/mappa-agesci-zona-varese).
Il repo di Varese non ha licenza: il suo frontend NON viene riusato. `web_map/` è il nostro frontend in MapLibre GL JS;
`reference/` è una copia in sola lettura tenuta solo per lo schema e la metodologia (guida in `reference/web_map/docs`).

## Convenzioni
- Il pubblico è italiano: commenti nel codice, docstring, output dei log, messaggi e interfaccia utente sono in italiano
  (solo per questo progetto). Gli identificatori nel codice e i nomi dei campi restano come sono.
- Python + geopandas per la pipeline; si lavora in EPSG:32632 e si esporta GeoJSON in EPSG:4326 (CRS84).
- I nomi dei campi in uscita restano identici a quelli di `esagoni.geojson` di Varese (`pipeline/schema.py`, verificati da `tests/`).
- Esecuzione: `uv run python -m pipeline` (tutti gli step) oppure `uv run python -m pipeline --da indicatori`;
  test: `uv run --group dev pytest`. Step: scarica, area, griglia, edifici, dasimetria, indicatori, indici, gruppi, comuni, esporta.
- I parametri (area di studio, dimensione esagoni, soglie di significatività, pesi) sono in `config.yaml`.
- Prova locale del frontend: `cd web_map && python3 -m http.server`.
- Pubblicazione: `.github/workflows/pages.yml` pubblica `web_map/` su GitHub Pages a ogni push su `main`
  (Source = "GitHub Actions"). `reference/`, `data/raw/` e `data/interim/` sono esclusi da git; `web_map/data/` va committato.
- Licenza: codice MIT (`LICENSE`); i dati derivati citano ISTAT (CC BY 4.0) e OpenStreetMap (ODbL) nel README e nella mappa.

## Fonti dati
- Sezioni di censimento ISTAT 2023 (`Dati_regionali_2023.zip` → `R03_Lombardia_2023_sezioni.xlsx`, tracciato in `TRACCIATO FILE REGIONALI.xlsx`).
- Basi territoriali ISTAT 2021 `R03_21.zip` (confini delle sezioni, POP21/FAM21/ABI21/EDI21); i comuni sono le sezioni
  aggregate per PRO_COM, con i nomi presi da `Elenco-comuni-italiani.csv`.
- Edifici OSM dall'estratto Geofabrik `nord-ovest-latest.osm.pbf` (letto con pyosmium).
- Gruppi scout: `data/manual/gruppi_scout_crlo.csv` (10 gruppi; indirizzi da lombardia.agesci.it/zona-cremona-lodi, pagina del 2016;
  coordinate dal feed nazionale `https://www.agesci.it/wp-content/themes/agesci/gruppi.xml.php`). I gruppi delle zone vicine
  vengono dallo stesso feed entro 15 km; la loro `zona` è stimata dalla provincia (eccezioni in `s08_groups.py`, es. Ostiano 1 → Mantova).

## Metodologia (verificata sui dati di Varese)
- Quote: basso_titolo = P86+P87+P88 su P83; laureati P90/P83; fam_numerose PF7+PF8 su PF1; residenti_per_abit P1/A2; abit_vuote A3/A8.
- Rank = 100 · rango medio / n, solo sulle celle significative (NaN altrove).
- S = .10 bacino + .40 quota + .50 densità; F = .30 stranieri_0_14 + .30 basso_titolo + .20 fam_numerose + .20 residenti_per_abit; P = .5 S + .5 F.
- Classi: S ≥ 60 e/o F ≥ 60. Top 5 = classe "priorità educativa scout" ordinata per F e poi per P.
- Significatività (nostra): pop ≥ 100 e bacino_scout_proxy ≥ 10; valida_quota_stranieri_0_14 richiede anche giovani 0–14 ≥ 10.
  La regola esatta di Varese non si ricostruisce (19 eccezioni a pop ≥ 100).

## Attenzione a
- ~2.550 km², 7.430 celle della griglia, ~4.100 con residenti ma solo ~930 significative (≈92% dei residenti): area molto rurale.
- Gli sfondi Carto ora richiedono una API key: il frontend usa tile OSM / OSM HOT / OpenTopoMap senza chiave.
- L'evento `load` di MapLibre attende tutte le tile dello sfondo: i dati si agganciano a `style.load` (vedi `app.js`).
- La pagina di zona AGESCI del 2016 può essere superata: confermare l'elenco gruppi con la zona (zonacremonalodi@lombardia.agesci.it).
- I confini delle zone AGESCI non seguono esattamente le province (Ostiano, CR, appartiene alla Zona Mantova).
