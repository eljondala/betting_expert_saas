/* ================================================================
   Dashboard — état global
   ================================================================ */

const dashboardState = {
  summary: null,
  filters: {
    sport: "all",
    query: "",
  },
  predictionIndex: new Map(),
  refreshTimer: null,
  abortController: null,
};

/* ================================================================
   Utilitaires purs (sans effets de bord)
   ================================================================ */

function normalizeSportName(sport) {
  return String(sport || "").toLowerCase().trim();
}

function parseEdgePercent(value) {
  if (value == null) return 0;
  if (typeof value === "number") return Number.isFinite(value) ? value : 0;
  const match = String(value).match(/-?\d+(?:\.\d+)?/);
  return match ? Number.parseFloat(match[0]) : 0;
}

function normalizeConfidence(value) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return 0;
  return Math.max(0, Math.min(100, numeric));
}

function confidenceClass(score) {
  if (score >= 75) return "high";
  if (score >= 55) return "medium";
  return "low";
}

function isLive(match) {
  return (
    String(match.status || "").toLowerCase().includes("live") ||
    Boolean((match.live_payload || {}).current_score)
  );
}

function formatLiveMeta(match) {
  const payload = match.live_payload || {};
  const score = payload.current_score || "-:-";
  const timer = payload.match_time || payload.live_match_status || payload.current_set || "?";
  return `${score} (${timer})`;
}

function getImbalanceKey(match) {
  const externalId = match.external_id || match.match_id || match.id;
  const home = match.home_team || "";
  const away = match.away_team || "";
  return [externalId, home, away].filter(Boolean).join("::").toLowerCase();
}

function isImbalancedMatch(match, imbalanceList) {
  if (!Array.isArray(imbalanceList) || !imbalanceList.length) return false;
  const key = getImbalanceKey(match);
  if (!key) return false;
  return imbalanceList.some((item) => {
    const itemKey = [item.event_id, item.home_team, item.away_team]
      .filter(Boolean)
      .join("::")
      .toLowerCase();
    return itemKey === key;
  });
}

function getQuickEdge(match) {
  const odds = [match.home_odds, match.draw_odds, match.away_odds]
    .map(Number)
    .filter((n) => Number.isFinite(n) && n > 0)
    .sort((a, b) => a - b);
  const best = odds[0];
  return best ? Math.max(0, (1 / best - 0.5) * 100) : 0;
}

/* ================================================================
   Tri — déséquilibre > live > alphabétique
   ================================================================ */

function sortMatches(matches, imbalanceList) {
  return [...matches].sort((left, right) => {
    const leftImb = isImbalancedMatch(left, imbalanceList);
    const rightImb = isImbalancedMatch(right, imbalanceList);
    if (leftImb !== rightImb) return leftImb ? -1 : 1;

    const leftLive = isLive(left);
    const rightLive = isLive(right);
    if (leftLive !== rightLive) return leftLive ? -1 : 1;

    return String(left.home_team || "").localeCompare(String(right.home_team || ""));
  });
}

/* ================================================================
   Rendu — tableau des matchs
   ================================================================ */

function renderMatches(matches) {
  const tbody = document.getElementById("matches-table-body");
  if (!tbody) return;

  const imbalanceList = Array.isArray(dashboardState.summary?.imbalance_matches)
    ? dashboardState.summary.imbalance_matches
    : [];

  if (!matches.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="px-4 py-6 empty-state">Aucun match ne correspond aux filtres actifs.</td></tr>`;
    return;
  }

  const sorted = sortMatches(matches, imbalanceList);

  tbody.innerHTML = sorted
    .map((match) => {
      const payload = match.live_payload || {};
      const sport = match.sport || "N/A";
      const score = payload.current_score || "-:-";
      const timer = payload.match_time || payload.live_match_status || payload.current_set || "?";
      const live = isLive(match);
      const imbalanced = isImbalancedMatch(match, imbalanceList);

      return `
      <tr class="${imbalanced ? "imbalance-row" : ""}">
        <td class="px-4 py-3">
          <div class="flex flex-wrap items-center gap-2">
            <span class="text-foreground">${match.home_team} vs ${match.away_team}</span>
            ${imbalanced ? '<span class="imbalance-badge ml-2">⚠ Déséquilibré</span>' : ""}
          </div>
          <div class="meta-text">${sport}</div>
        </td>
        <td class="px-4 py-3">
          ${live
            ? '<span class="live-badge">LIVE</span>'
            : '<span class="status-pre">PRE</span>'}
          <span class="ml-2 score-text">${score}</span>
          <span class="meta-text">(${timer})</span>
        </td>
        <td class="px-4 py-3 odds-text">${match.home_odds ?? "-"}</td>
        <td class="px-4 py-3 odds-text">${match.draw_odds ?? "-"}</td>
        <td class="px-4 py-3 odds-text">${match.away_odds ?? "-"}</td>
        <td class="px-4 py-3 text-right">
          <div class="flex flex-col items-end gap-2">
            ${imbalanced
              ? '<span class="imbalance-alert-pill">Alerte</span>'
              : '<span class="alert-empty">-</span>'}
            <button class="btn-analyze" data-analyze="${match.id}">Analyser</button>
          </div>
        </td>
      </tr>`;
    })
    .join("");
}

/* ================================================================
   Rendu — liste des prédictions
   ================================================================ */

function renderPredictions(predictions) {
  const list = document.getElementById("predictions-list");
  if (!list) return;

  dashboardState.predictionIndex.clear();
  for (const prediction of predictions) {
    dashboardState.predictionIndex.set(String(prediction.id), prediction);
  }

  if (!predictions.length) {
    list.innerHTML = '<div class="empty-state">Aucune analyse disponible pour les filtres actifs.</div>';
    return;
  }

  list.innerHTML = predictions
    .map((prediction) => {
      const confidence = normalizeConfidence(prediction.confidence_score);
      const edge = parseEdgePercent(prediction.value_edge);
      const risk = prediction.risk_level || "Modéré";
      const args = Array.isArray(prediction.key_arguments) ? prediction.key_arguments.slice(0, 3) : [];
      const gauge = confidenceClass(confidence);
      const summary = prediction.summary || "Synthèse indisponible.";

      return `
      <article class="analysis-card card-glass">
        <div class="flex items-start justify-between gap-3">
          <div>
            <p class="font-medium text-foreground">${prediction.recommendation || "Recommandation indisponible"}</p>
            <p class="mt-1 meta-text uppercase">Risque ${risk}</p>
          </div>
          <span class="value-badge">Edge ${edge.toFixed(1)}%</span>
        </div>
        <div class="mt-3 confidence-track ${gauge}">
          <div class="confidence-fill" style="width:${confidence}%"></div>
        </div>
        <p class="mt-2 meta-text">Confiance ${confidence.toFixed(0)}%</p>
        <ul class="mt-3 list-disc space-y-1 pl-4 text-sm text-muted-foreground">
          ${args.map((arg) => `<li>${arg}</li>`).join("")}
        </ul>
        <p class="mt-3 line-clamp-2 text-sm text-muted-foreground">${summary}</p>
        <button class="btn-detail mt-3" data-detail="${prediction.id}">Voir le détail</button>
      </article>`;
    })
    .join("");
}

/* ================================================================
   Filtrage
   ================================================================ */

function applyFilters(summary) {
  const matches = Array.isArray(summary?.latest_matches) ? summary.latest_matches : [];
  const predictions = Array.isArray(summary?.latest_predictions) ? summary.latest_predictions : [];
  const { sport: selectedSport, query } = dashboardState.filters;
  const q = query.trim().toLowerCase();

  const filteredMatches = matches.filter((match) => {
    const sport = normalizeSportName(match.sport);
    if (selectedSport !== "all" && selectedSport !== "hot" && sport !== selectedSport) return false;

    if (q) {
      const blob = [match.home_team, match.away_team, match.competition, match.sport]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      if (!blob.includes(q)) return false;
    }

    if (selectedSport === "hot") return getQuickEdge(match) > 5;
    return true;
  });

  const filteredPredictions = predictions.filter((prediction) => {
    const sport = normalizeSportName(prediction.sport || prediction.match_sport);
    if (selectedSport !== "all" && selectedSport !== "hot" && sport && sport !== selectedSport) return false;
    if (selectedSport === "hot" && parseEdgePercent(prediction.value_edge) <= 5) return false;

    if (!q) return true;
    const blob = [prediction.recommendation, prediction.summary, ...(prediction.key_arguments || [])]
      .filter(Boolean)
      .join(" ")
      .toLowerCase();
    return blob.includes(q);
  });

  renderMatches(filteredMatches);
  renderPredictions(filteredPredictions);
}

/* ================================================================
   Événements — délégation au lieu de listeners individuels
   ================================================================ */

function bindFilterBar() {
  const filterBar = document.getElementById("sport-filter-bar");
  if (!filterBar) return;

  filterBar.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-filter]");
    if (!btn) return;

    dashboardState.filters.sport = btn.dataset.filter || "all";

    filterBar.querySelectorAll("button").forEach((node) => node.classList.remove("active"));
    btn.classList.add("active");

    if (dashboardState.summary) applyFilters(dashboardState.summary);
  });
}

function bindPredictionList() {
  const list = document.getElementById("predictions-list");
  if (!list) return;

  list.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-detail]");
    if (btn) openPredictionDetail(btn.dataset.detail);
  });
}

function bindMatchesTable() {
  const tbody = document.getElementById("matches-table-body");
  if (!tbody) return;

  tbody.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-analyze]");
    if (btn) analyzeMatch(btn.dataset.analyze);
  });
}

/* ================================================================
   Recherche — debounce pour éviter les re-rendus intempestifs
   ================================================================ */

function debounce(fn, ms) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), ms);
  };
}

function bindSearch() {
  const input = document.getElementById("team-search");
  if (!input) return;

  const onInput = debounce(() => {
    dashboardState.filters.query = input.value || "";
    if (dashboardState.summary) applyFilters(dashboardState.summary);
  }, 200);

  input.addEventListener("input", onInput);
}

/* ================================================================
   Modale — ouverture / fermeture (clic extérieur + Escape)
   ================================================================ */

function openPredictionDetail(predictionId) {
  const prediction = dashboardState.predictionIndex.get(String(predictionId));
  if (!prediction) return;

  const modal   = document.getElementById("analysis-modal");
  const title   = document.getElementById("modal-title");
  const summary = document.getElementById("modal-summary");
  const argsEl  = document.getElementById("modal-arguments");
  const snapEl  = document.getElementById("modal-snapshot");

  if (!modal || !title || !summary || !argsEl || !snapEl) return;

  title.textContent   = prediction.recommendation || "Détail de l'analyse";
  summary.textContent = prediction.summary || "Synthèse indisponible.";

  const args = Array.isArray(prediction.key_arguments) ? prediction.key_arguments : [];
  argsEl.innerHTML = args.map((arg) => `<li>${arg}</li>`).join("");

  const snapshot = prediction.input_snapshot || prediction.source_snapshot || {};
  snapEl.textContent = JSON.stringify(snapshot, null, 2);

  modal.classList.remove("hidden");
  modal.classList.add("flex");
  modal.setAttribute("aria-hidden", "false");

  document.addEventListener("keydown", closeOnEscape);
}

function closePredictionDetail() {
  const modal = document.getElementById("analysis-modal");
  if (!modal) return;

  modal.classList.add("hidden");
  modal.classList.remove("flex");
  modal.setAttribute("aria-hidden", "true");

  document.removeEventListener("keydown", closeOnEscape);
}

function closeOnEscape(e) {
  if (e.key === "Escape") closePredictionDetail();
}

/* ================================================================
   API — fetch avec AbortController
   ================================================================ */

async function refreshDashboard() {
  // Annule la requête précédente si elle est encore en cours
  dashboardState.abortController?.abort();
  const controller = new AbortController();
  dashboardState.abortController = controller;

  try {
    const response = await fetch("/api/dashboard/summary", {
      cache: "no-store",
      signal: controller.signal,
    });
    if (!response.ok) return;

    const data = await response.json();
    dashboardState.summary = data;

    const setText = (id, value) => {
      const el = document.getElementById(id);
      if (el) el.textContent = value ?? "0";
    };

    setText("sports-count", data.sports_count);
    setText("matches-count", data.matches_count);
    setText("live-count", data.live_match_count);

    applyFilters(data);
  } catch (error) {
    if (error.name !== "AbortError") {
      console.error("Dashboard refresh failed", error);
    }
  }
}

async function analyzeMatch(matchId) {
  try {
    const response = await fetch(`/api/analyze/${matchId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });

    if (!response.ok) {
      const payload = await response.json().catch(() => ({ error: "Analyse impossible" }));
      alert(payload.error || "Analyse impossible");
      return;
    }

    await refreshDashboard();
  } catch (error) {
    console.error("Analyze request failed", error);
    alert("Erreur réseau pendant l'analyse.");
  }
}

/* ================================================================
   Alpine.js — horloge de rafraîchissement (si Alpine est chargé)
   ================================================================ */

function registerRefreshClockComponent() {
  if (!window.Alpine) return;

  window.Alpine.data("refreshClock", () => ({
    now: "",
    init() {
      this.tick();
      this._timer = setInterval(() => this.tick(), 1000);
    },
    tick() {
      this.now = new Date().toLocaleTimeString();
    },
    destroy() {
      clearInterval(this._timer);
    },
  }));
}

if (window.Alpine) {
  registerRefreshClockComponent();
} else {
  document.addEventListener("alpine:init", registerRefreshClockComponent, { once: true });
}

/* ================================================================
   Initialisation
   ================================================================ */

document.addEventListener("DOMContentLoaded", () => {
  bindFilterBar();
  bindSearch();
  bindMatchesTable();
  bindPredictionList();
  refreshDashboard();

  // Rafraîchissement automatique toutes les 15 s
  dashboardState.refreshTimer = setInterval(refreshDashboard, 15000);

  // Fermeture modale au clic sur le fond
  const modal = document.getElementById("analysis-modal");
  if (modal) {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) closePredictionDetail();
    });
  }
});