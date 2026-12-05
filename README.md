# Mappa educativa – Zona AGESCI Cremona-Lodi

Mappa web a esagoni che aiuta capi e comunità capi della Zona AGESCI Cremona-Lodi a leggere il territorio:
dove vivono bambini e ragazzi in età scout, dove ci sono segnali di fragilità educativa e quanto è lontano
il gruppo AGESCI più vicino.

**Mappa online:** https://corradoignoti.github.io/mappa-scout-zona-crlo/  
**Documentazione:** https://corradoignoti.github.io/mappa-scout-zona-crlo/documentazione/

> La mappa è uno strumento esplorativo: lavora su dati aggregati, non descrive singole persone o famiglie.
> Gli indici 0–100 indicano una posizione relativa tra gli esagoni, non una percentuale.

## Contenuto del repository

| Percorso | Contenuto |
| --- | --- |
| `pipeline/` | Pipeline Python che scarica le fonti e produce i dati della mappa (step s01–s10) |
| `config.yaml` | Parametri: area di studio, lato degli esagoni, soglie di significatività, pesi degli indici |
| `data/manual/gruppi_scout_crlo.csv` | Elenco dei gruppi AGESCI della zona (indirizzi e coordinate) |
| `web_map/` | Sito statico (MapLibre GL JS) pubblicato su GitHub Pages |
| `web_map/data/` | GeoJSON prodotti dalla pipeline e letti dalla mappa |
| `tests/` | Controlli di coerenza su schema, indici, classi e top 5 |
| `docs/` | Documento descrittivo del progetto (Markdown), pubblicato come pagina HTML |
| `scripts/build_docs.py` | Genera la pagina HTML della documentazione in `web_map/documentazione/` |

## Aggiornare i dati

Serve [uv](https://docs.astral.sh/uv/). Il primo avvio scarica circa 1 GB di dati (ISTAT e OpenStreetMap) in `data/raw/`.

```
uv sync
uv run python -m pipeline                  # tutti gli step
uv run python -m pipeline --da indicatori  # dopo aver cambiato soglie o pesi in config.yaml
uv run --group dev pytest                  # controlli di coerenza
```

Step disponibili: scarica, area, griglia, edifici, dasimetria, indicatori, indici, gruppi, comuni, esporta.

## Provare la mappa in locale

```
cd web_map && python3 -m http.server
```

e aprire http://localhost:8000.

Per vedere anche la documentazione in locale, generarla prima con:

```
uv run --no-project --with markdown python scripts/build_docs.py
```

## Pubblicazione su GitHub Pages

Il workflow `.github/workflows/pages.yml` genera la documentazione HTML da `docs/` e pubblica la cartella
`web_map/` a ogni push sul ramo `main` che modifica la mappa, i suoi dati o la documentazione.

1. Creare il repository su GitHub (pubblico, per usare Pages con un account gratuito) e fare il push.
2. In **Settings → Pages → Build and deployment → Source** scegliere **GitHub Actions**.
3. Dopo il primo workflow la mappa è su https://corradoignoti.github.io/mappa-scout-zona-crlo/.

Per aggiornare la mappa: eseguire la pipeline in locale, poi commit e push di `web_map/data/`.

## Metodo in breve

1. Griglia di esagoni regolari con lato di 375 m sulle province di Cremona e Lodi.
2. Ripartizione dasimetrica dei dati delle sezioni di censimento sugli esagoni, pesata con la superficie degli edifici residenziali OSM.
3. Indicatori: bacino scout (5–19 anni), minori stranieri 0–14, basso titolo di studio, famiglie numerose, residenti per abitazione.
4. Rank 0–100 sulle celle significative (almeno 100 residenti e 10 ragazzi di 5–19 anni).
5. Indici compositi di bacino scout (S), fragilità educativa (F) e priorità (P = 0,5 S + 0,5 F), classi interpretative con soglia 60, 5 aree prioritarie.
6. Gruppo AGESCI più vicino e distanza in linea d'aria.

Indicatori, pesi e classi seguono il modello della mappa della Zona AGESCI Varese; il codice è scritto da zero.
I dettagli sono nella [documentazione](https://corradoignoti.github.io/mappa-scout-zona-crlo/documentazione/).

## Fonti dati e licenze

| Fonte | Licenza | Uso |
| --- | --- | --- |
| [ISTAT – Dati per sezioni di censimento 2023](https://www.istat.it/notizia/dati-per-sezioni-di-censimento) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.it) | Popolazione, età, cittadinanza, istruzione, famiglie, abitazioni |
| [ISTAT – Basi territoriali 2021](https://www.istat.it/notizia/basi-territoriali-e-variabili-censuarie/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.it) | Confini delle sezioni e dei comuni |
| [ISTAT – Elenco dei comuni italiani](https://www.istat.it/classificazione/codici-dei-comuni-delle-province-e-delle-regioni/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.it) | Nomi dei comuni |
| [OpenStreetMap](https://www.openstreetmap.org/copyright), estratto [Geofabrik](https://download.geofabrik.de/europe/italy/nord-ovest.html) | [ODbL](https://opendatacommons.org/licenses/odbl/) | Edifici usati come pesi della ripartizione |
| [AGESCI – gruppi](https://www.agesci.it/) e [Zona Cremona-Lodi](https://lombardia.agesci.it/zona-cremona-lodi/) | dati pubblicati da AGESCI | Posizione, indirizzi e contatti dei gruppi |

Sfondi della mappa: © contributori OpenStreetMap; OSM Humanitarian (HOT / OSM France); OpenTopoMap (CC BY-SA).

I GeoJSON in `web_map/data/` sono opere derivate: elaborazione su dati ISTAT (CC BY 4.0) e
© contributori OpenStreetMap (ODbL).

## Licenza

Codice: [MIT](LICENSE). Dati: secondo le licenze delle fonti indicate sopra.
