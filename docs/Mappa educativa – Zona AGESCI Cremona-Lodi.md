# Mappa educativa – Zona AGESCI Cremona-Lodi

Dec 5, 2026 · @Corrado Ignoti

## Scopo del progetto

La mappa educativa è una web map a esagoni che aiuta capi e comunità capi della Zona AGESCI Cremona-Lodi a leggere il territorio: dove vivono bambini e ragazzi in età scout, dove ci sono segnali di fragilità educativa e quanto è lontano il gruppo AGESCI più vicino.

Il progetto usa indicatori, pesi e classi interpretative fissati in partenza e descritti nella sezione Metodologia; il codice è scritto da zero.

La mappa è uno strumento esplorativo, non una diagnosi sociale:

- lavora solo su dati aggregati e non dice nulla di singole persone o famiglie;
- gli indici da 0 a 100 indicano una posizione relativa tra gli esagoni, non una percentuale;
- un esagono ad alta fragilità educativa non è un luogo "problematico": segnala dove una proposta educativa accessibile potrebbe essere più utile;
- i risultati vanno sempre letti insieme alla conoscenza locale di capi, parrocchie e comunità.

## Area di studio

L'area di studio è la Zona AGESCI Cremona-Lodi, approssimata con l'unione delle province di Cremona (codice ISTAT 019) e Lodi (098). È un territorio in gran parte rurale: solo un esagono su otto ha abbastanza residenti per un confronto affidabile, ma quegli esagoni contengono il 92% della popolazione.

| Grandezza | Valore |
| --- | --- |
| Comuni | 173 |
| Sezioni di censimento | 10.078 |
| Superficie | 2.553 km² |
| Residenti (censimento 2023) | 582.438 |
| Esagoni della griglia | 7.430 |
| Esagoni con residenti (pubblicati in mappa) | 4.125 |
| Esagoni significativi | 926 |
| Gruppi AGESCI della zona | 10 |
| Gruppi delle zone vicine (entro 15 km) | 50 |

## Fonti dati

Tutti i dati sono pubblici e scaricati automaticamente dalla pipeline, tranne l'elenco dei gruppi della zona, compilato a mano da due fonti AGESCI.

| Fonte | Ente | Riferimento | Cosa contiene | Uso nel progetto |
| --- | --- | --- | --- | --- |
| [Dati per sezioni di censimento 2023](https://www.istat.it/notizia/dati-per-sezioni-di-censimento) (`Dati_regionali_2023.zip`, file Lombardia) | ISTAT | 31/12/2023 | Popolazione per età, cittadinanza, titolo di studio; famiglie per numero di componenti; abitazioni | Tutte le variabili degli indicatori (P1, P14–P17, P83, P86–P88, P90, ST1, ST22, PF1, PF7, PF8, A2, A3, A8) |
| [Basi territoriali 2021](https://www.istat.it/notizia/basi-territoriali-e-variabili-censuarie/) (`R03_21.zip`) | ISTAT | 2021 | Confini delle sezioni di censimento della Lombardia e attributi POP21, FAM21, ABI21, EDI21 | Geometria delle sezioni; confini comunali (sezioni aggregate per comune); area di studio |
| [Elenco dei comuni italiani](https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv) | ISTAT | versione corrente | Codici, nomi e sigle provinciali dei comuni | Nomi dei comuni in `comune_prevalente` e `comuni_esagoni` |
| [Estratto OpenStreetMap Italia nord-ovest](https://download.geofabrik.de/europe/italy/nord-ovest.html) | Geofabrik / contributori OSM | dicembre 2026 | Impronte degli edifici (`building=*`) | Pesi della ripartizione dasimetrica (168.000 edifici residenziali usati) |
| [Feed nazionale dei gruppi AGESCI](https://www.agesci.it/wp-content/themes/agesci/gruppi.xml.php) | AGESCI | dicembre 2026 | Nome e coordinate di 2.042 gruppi in Italia | Posizione dei 10 gruppi della zona e dei 50 gruppi delle zone vicine |
| [Pagina della Zona Cremona-Lodi](https://lombardia.agesci.it/zona-cremona-lodi/) | AGESCI Lombardia | pagina del 2016 | Elenco dei gruppi della zona con indirizzo, email e sito | Indirizzi e contatti dei gruppi (`data/manual/gruppi_scout_crlo.csv`) |
| [Pagina della Zona Mantova](https://lombardia.agesci.it/zona-mantova/) | AGESCI Lombardia | pagina del 2016 | Elenco dei gruppi della zona | Attribuzione di Ostiano 1 alla Zona Mantova |

Gli sfondi della web map sono tile raster pubbliche di [OpenStreetMap](https://www.openstreetmap.org/copyright), OSM Humanitarian e [OpenTopoMap](https://opentopomap.org/about), usate con le rispettive attribuzioni.

## Metodologia

I dati ISTAT arrivano per sezione di censimento; la pipeline li riporta su una griglia regolare di esagoni e ne ricava indicatori confrontabili. I passaggi sono:

1. **Griglia esagonale.** Esagoni regolari con lato di 375 m (circa 0,37 km²), ritagliati sul confine dell'area di studio.
2. **Ripartizione dasimetrica.** I valori di ogni sezione vengono distribuiti sugli esagoni in proporzione alla superficie degli edifici OSM che la sezione ha in ciascun esagono. Sono esclusi gli edifici sotto i 30 m² e quelli di tipo non residenziale (capannoni, chiese, scuole, ecc.). Le 2.941 sezioni senza edifici utilizzabili (2.692 residenti in tutto) ricadono sull'esagono del loro punto rappresentativo. I totali delle sezioni si conservano esattamente.
3. **Indicatori.** Bacino scout = residenti di 5–19 anni (P15+P16+P17); basso titolo di studio = (P86+P87+P88)/P83; famiglie numerose = (PF7+PF8)/PF1; residenti per abitazione = P1/A2; quota di minori stranieri = ST22/(P14+P15+P16). Si calcolano anche le densità per km².
4. **Celle significative.** Un esagono è significativo se ha almeno 100 residenti e almeno 10 ragazzi di 5–19 anni. La quota di minori stranieri richiede in più almeno 10 bambini di 0–14 anni, per evitare falsi hotspot.
5. **Rank 0–100.** Ogni indicatore viene trasformato in rank: 100 × posizione media / numero di celle significative.
6. **Indici compositi.** Medie pesate dei rank, con i pesi delle formule sotto.
7. **Classi interpretative.** Bacino scout alto se S ≥ 60, fragilità educativa alta se F ≥ 60, priorità educativa scout se valgono entrambe, altrimenti priorità ordinaria; non significativa se l'esagono ha troppo pochi residenti.
8. **Cinque aree prioritarie.** Tra gli esagoni in classe "priorità educativa scout", i cinque con fragilità più alta (a parità, priorità più alta).
9. **Gruppo più vicino.** Distanza in linea d'aria dal centro dell'esagono al gruppo AGESCI più vicino, includendo i gruppi delle zone confinanti. La mediana è 7,1 km, il massimo 16,8 km.
10. **Comuni.** Comune prevalente (maggiore superficie in comune con l'esagono) ed elenco dei comuni toccati.

```latex
\begin{aligned}
S &= 0{,}10\cdot R_{\text{numero ragazzi}} + 0{,}40\cdot R_{\text{quota ragazzi}} + 0{,}50\cdot R_{\text{densità ragazzi}}\\
F &= 0{,}30\cdot R_{\text{minori stranieri}} + 0{,}30\cdot R_{\text{basso titolo}} + 0{,}20\cdot R_{\text{famiglie numerose}} + 0{,}20\cdot R_{\text{residenti per abitazione}}\\
P &= 0{,}5\cdot S + 0{,}5\cdot F
\end{aligned}
```

### Come si calcolano gli indici

Ogni indice è una media pesata di rank da 0 a 100, calcolati sugli esagoni significativi. Un rank di 80 vuol dire che l'esagono supera circa l'80% degli altri su quella variabile; quindi anche S, F e P vanno da 0 a 100.

| Indice | Cosa misura | Componenti (peso) |
| --- | --- | --- |
| Bacino scout (S) | Quanti ragazzi in età scout vivono nell'esagono | Numero di ragazzi 5–19 anni (10%), quota sui residenti (40%), densità per km² (50%) |
| Fragilità educativa (F) | Segnali di svantaggio educativo e sociale | Quota di minori stranieri (30%), basso titolo di studio (30%), famiglie numerose (20%), residenti per abitazione (20%) |
| Priorità (P) | Sintesi dei due indici | S (50%), F (50%) |

### Come si assegnano le classi

Le classi della mappa confrontano S e F con la soglia 60. Con i dati 2023, sui 4.125 esagoni con residenti:

| Classe | Condizione | Esagoni |
| --- | --- | --- |
| Priorità educativa scout | S ≥ 60 e F ≥ 60 | 116 |
| Bacino scout alto | S ≥ 60 e F < 60 | 245 |
| Fragilità educativa alta | F ≥ 60 e S < 60 | 168 |
| Priorità ordinaria | S < 60 e F < 60 | 397 |
| Non significativa | Meno di 100 residenti o meno di 10 ragazzi di 5–19 anni | 3.199 |

Per esempio, un esagono con S = 72 e F = 65 è in priorità educativa scout; con S = 45 e F = 65 è in fragilità educativa alta.

## La web map

La web map è una pagina statica: si apre nel browser senza server, si può pubblicare gratuitamente su GitHub Pages e funziona anche da telefono.

- **Visualizza indicatore.** 15 mappe: classi interpretative, priorità, fragilità e bacino scout (in versione dinamica e originale), le quattro componenti della fragilità, i numeri stimati di residenti, ragazzi 5–19 anni e minori stranieri, la distanza dal gruppo più vicino.
- **Cursori dei pesi.** Permettono di cambiare il peso di ogni componente e vedere come cambia la lettura del territorio. I pesi di ogni gruppo vengono riscalati al 100%; con i pesi iniziali la mappa coincide con il modello originale.
- **Legenda.** Ogni classe si accende o spegne con una casella; si possono nascondere anche le 5 aree prioritarie, i gruppi della zona e quelli delle zone vicine.
- **Scheda di dettaglio.** Un clic su un esagono mostra comune, classe, indici dinamici e originali, componenti, valori stimati e gruppo AGESCI più vicino con la distanza.
- **Gruppi AGESCI.** Punti viola scuro per la zona, viola chiaro per le zone vicine; un clic mostra nome, indirizzo, zona e sito.
- **Sfondi.** OpenStreetMap, OSM Humanitarian e OpenTopoMap.

## Struttura del software

Il progetto ha due parti: una pipeline Python (geopandas) che produce i dati e un frontend in [MapLibre GL JS](https://maplibre.org/) che li mostra. La pipeline lavora in coordinate EPSG:32632 ed esporta GeoJSON in WGS84; i parametri (area di studio, lato degli esagoni, soglie, pesi) stanno in `config.yaml`.

| Step | Modulo | Cosa fa |
| --- | --- | --- |
| scarica | `s01_fetch.py` | Scarica le fonti ISTAT, OSM e AGESCI in `data/raw/` |
| area | `s02_study_area.py` | Sezioni, comuni e area di studio |
| griglia | `s03_grid.py` | Griglia di esagoni da 375 m |
| edifici | `s04_buildings.py` | Estrae gli edifici OSM residenziali |
| dasimetria | `s05_dasymetric.py` | Ripartisce i dati delle sezioni sugli esagoni e verifica i totali |
| indicatori | `s06_indicators.py` | Quote, densità, celle significative, rank |
| indici | `s07_indices.py` | Indici compositi e classi |
| gruppi | `s08_groups.py` | Gruppi della zona e vicini, gruppo più vicino |
| comuni | `s09_comuni.py` | Comune prevalente e comuni toccati |
| esporta | `s10_export.py` | Scrive i GeoJSON della web map |

Comandi principali:

```
uv run python -m pipeline                  # tutti gli step
uv run python -m pipeline --da indicatori  # dopo aver cambiato soglie o pesi
uv run --group dev pytest                  # controlli di coerenza
cd web_map && python3 -m http.server       # prova locale della mappa
```

File prodotti in `web_map/data/`: `esagoni.geojson` (4.125 esagoni, 7,6 MB), `top5.geojson`, `gruppi_scout.geojson`, `gruppi_scout_zone_vicine.geojson`, `area_studio.geojson`. I test verificano schema, indici, classi e top 5.

## Limiti noti e punti aperti

- [ ] **Elenco dei gruppi da confermare.** La pagina della Zona Cremona-Lodi è del 2016. Il feed nazionale riporta gli stessi 10 gruppi, ma conviene una conferma dalla zona (zonacremonalodi@lombardia.agesci.it) su gruppi nuovi o chiusi e sui CAP mancanti.
- [ ] **Zone dei gruppi vicini stimate.** La zona dei 50 gruppi confinanti è dedotta dalla provincia; per l'Emilia-Romagna è indicata solo la regione. Ostiano 1 è stato corretto a mano (Zona Mantova).
- [ ] **Soglia di significatività da validare.** Con 100 residenti e 10 ragazzi restano 926 esagoni (92% dei residenti); la pipeline stampa una tabella di sensibilità per valutare soglie diverse.
- [ ] **Confini di zona e province.** L'area di studio usa i confini provinciali; se i confini di zona AGESCI differiscono in altri punti, vanno corretti in `config.yaml`.

* **Anni diversi.** I dati demografici sono al 2023, i confini delle sezioni al 2021, gli edifici OSM e i gruppi a dicembre 2026.
* **Distanze in linea d'aria.** La distanza dal gruppo più vicino non tiene conto di strade, fiumi o ponti: sul Po e sull'Adda può sottostimare il percorso reale.
