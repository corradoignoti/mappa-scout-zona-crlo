/* Mappa educativa – Zona AGESCI Cremona-Lodi.
 * Frontend statico: MapLibre GL JS + GeoJSON prodotti dalla pipeline Python (web_map/data).
 * Gli indici dinamici vengono ricalcolati nel browser a partire dai campi rank, con i pesi scelti dall'utente.
 */
"use strict";

// ---------------------------------------------------------------- configurazione

const SOGLIA_CLASSI = 60;

const WEIGHT_GROUPS = {
  scout: {
    title: "Bacino scout territoriale",
    items: [
      { key: "rank_bacino_scout", label: "Numero di ragazzi", def: 10 },
      { key: "rank_quota_scout", label: "Quota di ragazzi", def: 40 },
      { key: "rank_dens_scout", label: "Densità di ragazzi", def: 50 },
    ],
  },
  fragility: {
    title: "Fragilità educativa",
    items: [
      { key: "rank_stranieri_0_14", label: "Minori stranieri 0–14", def: 30 },
      { key: "rank_basso_titolo", label: "Basso titolo di studio", def: 30 },
      { key: "rank_fam_numerose", label: "Famiglie numerose", def: 20 },
      { key: "rank_residenti_per_abit", label: "Residenti per abitazione", def: 20 },
    ],
  },
  priority: {
    title: "Priorità finale",
    items: [
      { key: "scout", label: "Bacino scout", def: 50 },
      { key: "fragility", label: "Fragilità educativa", def: 50 },
    ],
  },
};

const CLASSES = [
  { value: "priorità educativa scout", label: "Priorità educativa scout", color: "#8e1b4f" },
  { value: "bacino scout alto", label: "Bacino scout alto", color: "#2b6cb0" },
  { value: "fragilità educativa alta", label: "Fragilità educativa alta", color: "#e07b24" },
  { value: "priorità ordinaria", label: "Priorità ordinaria", color: "#c9cdd6" },
  { value: "non significativa", label: "Non significativa (pochi residenti)", color: "#f1f2f5" },
];

const RAMP = ["#fff5eb", "#fdd0a2", "#fd8d3c", "#d94801", "#7f2704"];
const RAMP_BLUE = ["#f7fbff", "#c6dbef", "#6baed6", "#2171b5", "#08306b"];

// kind: "class" | "index" (0-100, solo celle significative) | "abs" (valore assoluto, classi per quantili)
const INDICATORS = [
  { field: "classe_dinamica", label: "Classi interpretative (dinamiche)", kind: "class", weights: ["scout", "fragility"],
    help: "Incrocio tra bacino scout e fragilità educativa: entrambi ≥ 60 → priorità educativa scout." },
  { field: "indice_priorita_dinamica", label: "Priorità educativa scout (dinamica)", kind: "index", weights: ["scout", "fragility", "priority"],
    help: "Media pesata degli indici dinamici di bacino scout e fragilità educativa." },
  { field: "indice_fragilita_dinamica", label: "Fragilità educativa (dinamica)", kind: "index", weights: ["fragility"],
    help: "Media pesata delle quattro componenti della fragilità (rank 0–100)." },
  { field: "indice_scout_dinamico", label: "Bacino scout (dinamico)", kind: "index", weights: ["scout"], ramp: RAMP_BLUE,
    help: "Media pesata di numero, quota e densità dei ragazzi tra 5 e 19 anni (rank 0–100)." },
  { field: "indice_priorita_educativa_scout", label: "Priorità educativa scout (originale)", kind: "index",
    help: "Modello originale con i pesi iniziali; non cambia con i cursori." },
  { field: "indice_fragilita_educativa", label: "Fragilità educativa (originale)", kind: "index" },
  { field: "indice_scout_territoriale", label: "Bacino scout (originale)", kind: "index", ramp: RAMP_BLUE },
  { field: "rank_quota_stranieri_0_14", label: "Quota minori stranieri 0–14 (rank)", kind: "index",
    help: "Mostrata solo dove il denominatore 0–14 è abbastanza ampio, per evitare falsi hotspot." },
  { field: "rank_quota_basso_titolo", label: "Basso titolo di studio (rank)", kind: "index" },
  { field: "rank_quota_fam_numerose", label: "Famiglie numerose (rank)", kind: "index" },
  { field: "rank_residenti_per_abitazione", label: "Residenti per abitazione (rank)", kind: "index" },
  { field: "stranieri_0_14_2023", label: "Minori stranieri 0–14, numero stimato", kind: "abs" },
  { field: "bacino_scout_proxy", label: "Ragazzi 5–19 anni, numero stimato", kind: "abs", ramp: RAMP_BLUE },
  { field: "pop_2023", label: "Popolazione residente stimata", kind: "abs", ramp: RAMP_BLUE },
  { field: "distanza_gruppo_scout_km", label: "Distanza dal gruppo AGESCI più vicino (km)", kind: "abs", breaks: [2, 4, 6, 8] },
];

const BASEMAPS = {
  // Solo servizi raster senza chiave (gli sfondi Carto ora richiedono una API key)
  osm: { label: "OpenStreetMap", tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
    attribution: "© contributori OpenStreetMap" },
  hot: { label: "OSM Humanitarian", tiles: ["a", "b", "c"].map(s => `https://${s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png`),
    attribution: "© contributori OpenStreetMap, tile HOT / OSM France" },
  topo: { label: "OpenTopoMap", tiles: ["a", "b", "c"].map(s => `https://${s}.tile.opentopomap.org/{z}/{x}/{y}.png`),
    attribution: "© contributori OpenStreetMap, SRTM | © OpenTopoMap (CC-BY-SA)", maxzoom: 17 },
};

// ---------------------------------------------------------------- stato

const state = {
  indicator: INDICATORS[0],
  weights: Object.fromEntries(Object.entries(WEIGHT_GROUPS).map(([g, def]) =>
    [g, Object.fromEntries(def.items.map(i => [i.key, i.def]))])),
  hiddenClasses: new Set(),
  overlays: { top5: true, groups: true, neighbours: true, hexes: true },
  hexes: null,
  selected: null,
};

// ---------------------------------------------------------------- funzioni di supporto

const $ = sel => document.querySelector(sel);
const fmt = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v)) ? "–"
  : Number(v).toLocaleString("it-IT", { maximumFractionDigits: d, minimumFractionDigits: 0 });
const escapeHtml = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** Pesi di un gruppo riscalati a somma 1. */
function normalised(group) {
  const w = state.weights[group];
  const tot = Object.values(w).reduce((a, b) => a + b, 0) || 1;
  return Object.fromEntries(Object.entries(w).map(([k, v]) => [k, v / tot]));
}

function weightedSum(p, w) {
  let s = 0;
  for (const [k, wt] of Object.entries(w)) {
    if (p[k] === null || p[k] === undefined) return null;
    s += wt * p[k];
  }
  return s;
}

/** Ricalcola indici dinamici, classi e top 5 dinamica su ogni esagono. */
function recompute() {
  const ws = normalised("scout"), wf = normalised("fragility"), wp = normalised("priority");
  const candidates = [];
  for (const f of state.hexes.features) {
    const p = f.properties;
    if (!p.cella_significativa) {
      p.indice_scout_dinamico = p.indice_fragilita_dinamica = p.indice_priorita_dinamica = null;
      p.classe_dinamica = "non significativa";
    } else {
      const s = weightedSum(p, ws), fr = weightedSum(p, wf);
      p.indice_scout_dinamico = s;
      p.indice_fragilita_dinamica = fr;
      p.indice_priorita_dinamica = (s === null || fr === null) ? null : wp.scout * s + wp.fragility * fr;
      const sAlto = s !== null && s >= SOGLIA_CLASSI, fAlta = fr !== null && fr >= SOGLIA_CLASSI;
      p.classe_dinamica = sAlto && fAlta ? "priorità educativa scout" : sAlto ? "bacino scout alto"
        : fAlta ? "fragilità educativa alta" : "priorità ordinaria";
      if (sAlto && fAlta) candidates.push(f);
    }
    p.top5 = 0;
  }
  // Top 5: fragilità dinamica decrescente, poi priorità dinamica decrescente
  candidates.sort((a, b) => (b.properties.indice_fragilita_dinamica - a.properties.indice_fragilita_dinamica)
    || (b.properties.indice_priorita_dinamica - a.properties.indice_priorita_dinamica));
  candidates.slice(0, 5).forEach((f, i) => { f.properties.top5 = i + 1; });
}

function quantileBreaks(field) {
  const v = state.hexes.features.map(f => f.properties[field]).filter(x => x !== null && x > 0).sort((a, b) => a - b);
  if (!v.length) return [1, 2, 3, 4];
  return [0.2, 0.4, 0.6, 0.8].map(q => v[Math.floor(q * (v.length - 1))]);
}

function breaksFor(ind) {
  if (ind.kind === "index") return [20, 40, 60, 80];
  return ind.breaks || quantileBreaks(ind.field);
}

// ---------------------------------------------------------------- stile della mappa

function fillColorExpression() {
  const ind = state.indicator;
  if (ind.kind === "class") {
    const expr = ["match", ["get", "classe_dinamica"]];
    for (const c of CLASSES) expr.push(c.value, c.color);
    expr.push("#cccccc");
    return expr;
  }
  const ramp = ind.ramp || RAMP;
  const b = breaksFor(ind);
  const value = ["to-number", ["coalesce", ["get", ind.field], -1]];
  return ["case", ["<", value, 0], "rgba(0,0,0,0)",
    ["step", value, ramp[0], b[0], ramp[1], b[1], ramp[2], b[2], ramp[3], b[3], ramp[4]]];
}

function fillOpacityExpression() {
  const ind = state.indicator;
  if (ind.kind === "class") {
    const hidden = [...state.hiddenClasses];
    return ["case", ["in", ["get", "classe_dinamica"], ["literal", hidden]], 0,
      ["==", ["get", "classe_dinamica"], "non significativa"], 0.45, 0.78];
  }
  return ["case", ["==", ["get", ind.field], null], 0, 0.8];
}

function applyStyle() {
  if (!map.getLayer("hex-fill")) return;
  map.setPaintProperty("hex-fill", "fill-color", fillColorExpression());
  map.setPaintProperty("hex-fill", "fill-opacity", fillOpacityExpression());
  const vis = v => (v ? "visible" : "none");
  map.setLayoutProperty("hex-fill", "visibility", vis(state.overlays.hexes));
  map.setLayoutProperty("hex-line", "visibility", vis(state.overlays.hexes));
  map.setLayoutProperty("top5-fill", "visibility", vis(state.overlays.top5));
  map.setLayoutProperty("top5-line", "visibility", vis(state.overlays.top5));
  map.setLayoutProperty("groups", "visibility", vis(state.overlays.groups));
  map.setLayoutProperty("groups-label", "visibility", vis(state.overlays.groups));
  map.setLayoutProperty("neighbours", "visibility", vis(state.overlays.neighbours));
}

function refreshData() {
  recompute();
  map.getSource("hexes").setData(state.hexes);
  applyStyle();
  renderLegend();
  if (state.selected) renderDetails(state.selected);
}

// ---------------------------------------------------------------- interfaccia: controlli

function renderIndicatorSelect() {
  const sel = $("#indicator");
  sel.innerHTML = INDICATORS.map((ind, i) => `<option value="${i}">${escapeHtml(ind.label)}</option>`).join("");
  sel.addEventListener("change", () => {
    state.indicator = INDICATORS[Number(sel.value)];
    $("#indicator-help").textContent = state.indicator.help || "";
    renderWeights();
    applyStyle();
    renderLegend();
  });
  $("#indicator-help").textContent = state.indicator.help || "";
}

function renderWeights() {
  const box = $("#weights");
  const groups = state.indicator.weights || [];
  box.hidden = groups.length === 0;
  if (!groups.length) { box.innerHTML = ""; return; }
  box.innerHTML = `<h2>Pesi</h2>` + groups.map(g => {
    const def = WEIGHT_GROUPS[g], w = normalised(g);
    return `<div class="weight-group"><h3>${def.title}</h3>` + def.items.map(it => `
      <div class="weight-row">
        <span>${it.label}</span>
        <input type="range" min="0" max="100" step="5" value="${state.weights[g][it.key]}" data-group="${g}" data-key="${it.key}">
        <output>${Math.round(w[it.key] * 100)}%</output>
      </div>`).join("") + `</div>`;
  }).join("") + `<button class="reset" type="button">Ripristina pesi iniziali</button>
    <p class="help">I pesi di ogni gruppo vengono riscalati al 100%. Le classi dipendono solo dagli indici di bacino scout e di fragilità.</p>`;

  box.querySelectorAll("input[type=range]").forEach(inp => inp.addEventListener("input", () => {
    state.weights[inp.dataset.group][inp.dataset.key] = Number(inp.value);
    const w = normalised(inp.dataset.group);
    box.querySelectorAll(`input[data-group="${inp.dataset.group}"]`).forEach(o => {
      o.nextElementSibling.textContent = `${Math.round(w[o.dataset.key] * 100)}%`;
    });
    scheduleRefresh();
  }));
  box.querySelector(".reset").addEventListener("click", () => {
    for (const [g, def] of Object.entries(WEIGHT_GROUPS)) for (const it of def.items) state.weights[g][it.key] = it.def;
    renderWeights();
    refreshData();
  });
}

let refreshTimer = null;
function scheduleRefresh() {
  clearTimeout(refreshTimer);
  refreshTimer = setTimeout(refreshData, 60);
}

function renderLegend() {
  const ind = state.indicator;
  const box = $("#legend");
  if (ind.kind === "class") {
    const counts = {};
    for (const f of state.hexes.features) counts[f.properties.classe_dinamica] = (counts[f.properties.classe_dinamica] || 0) + 1;
    box.innerHTML = CLASSES.map(c => `
      <label class="legend-row"><input type="checkbox" data-class="${c.value}" ${state.hiddenClasses.has(c.value) ? "" : "checked"}>
      <span class="swatch" style="background:${c.color}"></span>${c.label} <span class="help">(${counts[c.value] || 0})</span></label>`).join("");
    box.querySelectorAll("input").forEach(inp => inp.addEventListener("change", () => {
      inp.checked ? state.hiddenClasses.delete(inp.dataset.class) : state.hiddenClasses.add(inp.dataset.class);
      applyStyle();
    }));
  } else {
    const ramp = ind.ramp || RAMP, b = breaksFor(ind);
    const d = ind.kind === "index" ? 0 : (b[3] < 10 ? 1 : 0);
    box.innerHTML = `
      <label class="legend-row"><input type="checkbox" data-overlay="hexes" ${state.overlays.hexes ? "checked" : ""}>Esagoni</label>
      <div class="ramp">${ramp.map(c => `<span style="background:${c}"></span>`).join("")}</div>
      <div class="ramp-labels"><span>${ind.kind === "index" ? 0 : "basso"}</span>${b.map(x => `<span>${fmt(x, d)}</span>`).join("")}<span>${ind.kind === "index" ? 100 : "alto"}</span></div>
      <p class="help">${ind.kind === "index" ? "Posizione relativa (0–100) tra gli esagoni significativi, non una percentuale." : "Classi per quintili del valore stimato."}</p>`;
    box.querySelector("input").addEventListener("change", e => { state.overlays.hexes = e.target.checked; applyStyle(); });
  }
}

function renderOverlays() {
  const items = [
    { key: "top5", label: "5 aree prioritarie (dinamiche)", swatch: `<span class="swatch outline"></span>` },
    { key: "groups", label: "Gruppi AGESCI – Zona Cremona-Lodi", swatch: `<span class="swatch point" style="background:#5b2a86"></span>` },
    { key: "neighbours", label: "Gruppi AGESCI – zone vicine", swatch: `<span class="swatch point" style="background:#b794d4"></span>` },
  ];
  $("#overlays").innerHTML = items.map(it => `
    <label class="legend-row"><input type="checkbox" data-overlay="${it.key}" ${state.overlays[it.key] ? "checked" : ""}>${it.swatch}${it.label}</label>`).join("");
  $("#overlays").querySelectorAll("input").forEach(inp => inp.addEventListener("change", () => {
    state.overlays[inp.dataset.overlay] = inp.checked;
    applyStyle();
  }));
}

function renderBasemapSelect() {
  const sel = $("#basemap");
  sel.innerHTML = Object.entries(BASEMAPS).map(([k, b]) => `<option value="${k}">${b.label}</option>`).join("");
  sel.addEventListener("change", () => {
    for (const k of Object.keys(BASEMAPS)) map.setLayoutProperty(`base-${k}`, "visibility", k === sel.value ? "visible" : "none");
  });
}

// ---------------------------------------------------------------- interfaccia: scheda di dettaglio

function renderDetails(hexId) {
  const f = state.hexes.features.find(x => x.properties.hex_id === hexId);
  if (!f) return;
  state.selected = hexId;
  const p = f.properties;
  const cls = CLASSES.find(c => c.value === p.classe_dinamica);
  const row = (label, v, d = 1, unit = "") => `<tr><td>${label}</td><td>${fmt(v, d)}${v === null || v === undefined ? "" : unit}</td></tr>`;
  const title = t => `<tr><td colspan="2" class="group-title">${t}</td></tr>`;
  const testoScuro = cls.value === "non significativa" || cls.value === "priorità ordinaria";
  $("#details-body").innerHTML = `
    <span class="class-badge" style="background:${cls.color};color:${testoScuro ? "#1f2430" : "#fff"}">${cls.label}</span>
    <div><strong>${escapeHtml(p.comune_prevalente)}</strong>${p.comuni_esagoni && p.comuni_esagoni !== p.comune_prevalente ? ` <span class="help">(${escapeHtml(p.comuni_esagoni)})</span>` : ""}</div>
    ${p.top5 ? `<p class="help">Area prioritaria n. ${p.top5} con i pesi attuali.</p>` : ""}
    <table>
      ${title("Indici (dinamico / originale)")}
      <tr><td>Priorità educativa scout</td><td>${fmt(p.indice_priorita_dinamica, 0)} / ${fmt(p.indice_priorita_educativa_scout, 0)}</td></tr>
      <tr><td>Bacino scout</td><td>${fmt(p.indice_scout_dinamico, 0)} / ${fmt(p.indice_scout_territoriale, 0)}</td></tr>
      <tr><td>Fragilità educativa</td><td>${fmt(p.indice_fragilita_dinamica, 0)} / ${fmt(p.indice_fragilita_educativa, 0)}</td></tr>
      ${title("Componenti del bacino scout (rank 0–100)")}
      ${row("Numero di ragazzi 5–19 anni", p.rank_bacino_scout, 0)}
      ${row("Quota di ragazzi 5–19 anni", p.rank_quota_scout, 0)}
      ${row("Densità di ragazzi 5–19 anni", p.rank_dens_scout, 0)}
      ${title("Componenti della fragilità (rank 0–100)")}
      ${row("Minori stranieri 0–14", p.valida_quota_stranieri_0_14 ? p.rank_quota_stranieri_0_14 : null, 0)}
      ${row("Basso titolo di studio", p.rank_basso_titolo, 0)}
      ${row("Famiglie numerose", p.rank_fam_numerose, 0)}
      ${row("Residenti per abitazione", p.rank_residenti_per_abit, 0)}
      ${title("Valori stimati")}
      ${row("Residenti", p.pop_2023, 0)}
      ${row("Bambini 0–14 anni", p.giovani_0_14_2023, 0)}
      ${row("Ragazzi 5–19 anni", p.bacino_scout_proxy, 0)}
      ${row("Minori stranieri 0–14", p.stranieri_0_14_2023, 0)}
      ${row("Quota stranieri sui 0–14", p.valida_quota_stranieri_0_14 ? p.quota_stranieri_0_14 : null, 1, "%")}
      ${row("Basso titolo, quota sui 9+ anni", p.quota_basso_titolo, 1, "%")}
      ${row("Famiglie con 5+ componenti", p.quota_fam_numerose, 1, "%")}
      ${row("Residenti per abitazione occupata", p.residenti_per_abit, 2)}
      ${row("Densità di popolazione", p.dens_pop_2023, 0, " ab./km²")}
      ${title("Gruppo AGESCI più vicino")}
      <tr><td>${escapeHtml(p.gruppo_scout_piu_vicino)}</td><td>${fmt(p.distanza_gruppo_scout_km, 1)} km</td></tr>
    </table>
    ${p.cella_significativa ? "" : `<p class="help">Troppo pochi residenti per un confronto affidabile: rank e indici non sono calcolati.</p>`}`;
  $("#details").hidden = false;
  map.getSource("selected").setData({ type: "FeatureCollection", features: [f] });
}

function clearDetails() {
  state.selected = null;
  $("#details").hidden = true;
  map.getSource("selected").setData({ type: "FeatureCollection", features: [] });
}

// ---------------------------------------------------------------- mappa

const map = new maplibregl.Map({
  container: "map",
  style: {
    version: 8,
    glyphs: "https://demotiles.maplibre.org/font/{fontstack}/{range}.pbf",
    sources: Object.fromEntries(Object.entries(BASEMAPS).map(([k, b]) =>
      [`base-${k}`, { type: "raster", tiles: b.tiles, tileSize: 256, attribution: b.attribution, maxzoom: b.maxzoom || 19 }])),
    layers: Object.keys(BASEMAPS).map((k, i) => ({
      id: `base-${k}`, type: "raster", source: `base-${k}`, layout: { visibility: i === 0 ? "visible" : "none" },
    })),
  },
  center: [9.85, 45.2],
  zoom: 8.6,
  locale: {
    "NavigationControl.ZoomIn": "Ingrandisci",
    "NavigationControl.ZoomOut": "Riduci",
    "AttributionControl.ToggleAttribution": "Mostra/nascondi attribuzioni",
  },
});
map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
map.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-right");

async function loadJson(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`impossibile caricare ${path} (HTTP ${r.status})`);
  return r.json();
}

// Scarica subito i dati senza aspettare le tile dello sfondo (l'evento "load" le attende tutte)
const dataPromise = Promise.all([
  loadJson("data/esagoni.geojson"),
  loadJson("data/gruppi_scout.geojson"),
  loadJson("data/gruppi_scout_zone_vicine.geojson"),
  loadJson("data/area_studio.geojson"),
]);
const stylePromise = new Promise(resolve => {
  if (map.isStyleLoaded()) resolve();
  else map.once("style.load", resolve);
});

Promise.all([dataPromise, stylePromise]).then(([[hexes, groups, neighbours, area]]) => {
  state.hexes = hexes;
  recompute();

  map.addSource("area", { type: "geojson", data: area });
  map.addSource("hexes", { type: "geojson", data: state.hexes, promoteId: "hex_id" });
  map.addSource("selected", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
  map.addSource("groups", { type: "geojson", data: groups });
  map.addSource("neighbours", { type: "geojson", data: neighbours });

  map.addLayer({ id: "hex-fill", type: "fill", source: "hexes", paint: { "fill-color": "#ccc", "fill-opacity": 0.75 } });
  map.addLayer({ id: "hex-line", type: "line", source: "hexes", paint: { "line-color": "#ffffff", "line-width": 0.4, "line-opacity": 0.7 } });
  map.addLayer({ id: "area-line", type: "line", source: "area", paint: { "line-color": "#5b2a86", "line-width": 2, "line-dasharray": [3, 2] } });
  map.addLayer({ id: "top5-fill", type: "fill", source: "hexes", filter: [">", ["get", "top5"], 0], paint: { "fill-color": "#ffdd00", "fill-opacity": 0.35 } });
  map.addLayer({ id: "top5-line", type: "line", source: "hexes", filter: [">", ["get", "top5"], 0], paint: { "line-color": "#111", "line-width": 2.2 } });
  map.addLayer({ id: "selected-line", type: "line", source: "selected", paint: { "line-color": "#00b3a4", "line-width": 3 } });
  map.addLayer({ id: "neighbours", type: "circle", source: "neighbours",
    paint: { "circle-radius": 5, "circle-color": "#b794d4", "circle-stroke-color": "#fff", "circle-stroke-width": 1.5 } });
  map.addLayer({ id: "groups", type: "circle", source: "groups",
    paint: { "circle-radius": 7, "circle-color": "#5b2a86", "circle-stroke-color": "#fff", "circle-stroke-width": 2 } });
  map.addLayer({ id: "groups-label", type: "symbol", source: "groups", minzoom: 9.5,
    layout: { "text-field": ["get", "nome"], "text-font": ["Open Sans Semibold"], "text-size": 12, "text-offset": [0, 1.2], "text-anchor": "top" },
    paint: { "text-color": "#3b1a5a", "text-halo-color": "#fff", "text-halo-width": 1.5 } });

  const b = new maplibregl.LngLatBounds();
  for (const f of hexes.features) b.extend([f.properties.centroide_lon, f.properties.centroide_lat]);
  map.fitBounds(b, { padding: 30, duration: 0 });

  renderIndicatorSelect();
  renderWeights();
  renderOverlays();
  renderBasemapSelect();
  applyStyle();
  renderLegend();

  map.on("click", "hex-fill", e => {
    if (map.queryRenderedFeatures(e.point, { layers: ["groups", "neighbours"] }).length) return;
    renderDetails(e.features[0].properties.hex_id);
  });
  $("#details-close").addEventListener("click", clearDetails);

  for (const layer of ["groups", "neighbours"]) {
    map.on("click", layer, e => {
      const p = e.features[0].properties;
      const site = p.sito_web ? `<br><a href="${encodeURI(p.sito_web)}" target="_blank" rel="noopener noreferrer">Sito web</a>` : "";
      const addr = [p.indirizzo, p.citta].filter(Boolean).map(escapeHtml).join(", ");
      const zone = p.zona ? `<br><span class="help">Zona: ${escapeHtml(p.zona)}</span>` : "";
      new maplibregl.Popup({ offset: 8 }).setLngLat(e.lngLat)
        .setHTML(`<strong>${escapeHtml(p.nome)}</strong>${addr ? `<br>${addr}` : ""}${zone}${site}`).addTo(map);
    });
    map.on("mouseenter", layer, () => { map.getCanvas().style.cursor = "pointer"; });
    map.on("mouseleave", layer, () => { map.getCanvas().style.cursor = ""; });
  }
  map.on("mouseenter", "hex-fill", () => { map.getCanvas().style.cursor = "pointer"; });
  map.on("mouseleave", "hex-fill", () => { map.getCanvas().style.cursor = ""; });
}).catch(err => {
  console.error(err);
  $("#indicator-help").textContent = `Impossibile caricare i dati della mappa: ${err.message}`;
});
