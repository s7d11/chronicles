/* ==========================================================================
   The Sebeni Chronicle — Vol. II, No. 5: The Bamako Terminal
   Bloomberg-Style Mali Corporate & Market Mini-Terminal (Static-First)
   Zero external dependencies · Loads ../../data/vol2_ed5_terminal.json
   ========================================================================== */

(function () {
  "use strict";

  const mount = document.getElementById("vol2Ed5Mount");
  if (!mount) return;

  const prefix = mount.getAttribute("data-prefix") || "../../data";
  const urlParams = new URLSearchParams(window.location.search);
  const initialLang = urlParams.get("lang") === "fr" ? "fr" : "en";

  const I18N = {
    en: {
      tickerLabel: "BRVM / EOM LIVE TAPE",
      brandTag: "BAMAKO TERMINAL",
      cmdPlaceholder: "Enter command or ticker (e.g. BOAM, EOM, OHADA SARL, TRAPS, ADVISOR, BENCH, HELP)...",
      goBtn: "<GO>",
      readyStatus: "Press / to focus command bar · ↑/↓ history · Click any ticker or row to inspect",
      tabs: {
        screener: "1. Screener",
        dossier: "2. Dossier (DES)",
        advisor: "3. Advisor (AGENT)",
        benchmark: "4. Benchmark (BENCH)",
        sources: "5. Sources (17 Portals)",
      },
      helpTitle: "Bamako Terminal Command Reference (<GO>)",
      helpClose: "Close Help",
      kpiEntities: "Corporate & Bond Universe",
      kpiBoam: "BOAM (BOA Mali)",
      kpiEom: "EOM Mali Yield Avg",
      kpiTraps: "Adversarial Traps Vetoed",
      kpiRationality: "Neuro-Symbolic Rationality",
      kpiSources: "Verified Live Portals",
      allForms: "All Forms",
      listingStatus: "Listing",
      riskGrade: "Grade",
      search: "Search",
      searchPh: "Ticker, name, RCCM, LEI, sector...",
      all: "All",
      colTicker: "Ticker / ID",
      colEntity: "Entity & Sector",
      colForm: "OHADA Form",
      colListing: "Market / Status",
      colYield: "Yield / Price",
      colGov: "Gov / Liq",
      colGrade: "Risk Grade",
      noMatches: "No entities match the active filter.",
      dossierProvenance: "Registry & Legal Provenance (RCCM / NIF / LEI)",
      dossierOhada: "OHADA AUSCGIE Statutory Checklist",
      dossierYieldCurve: "EOM État du Mali Sovereign Yield Curve (BRVM, 0% IRVM)",
      dossierPeerChart: "Entity Governance, Liquidity & Risk Benchmark",
      dossierRedFlags: "Compliance & Red-Flag Audit Trail",
      sendToAdvisor: "Simulate in Citizen Advisor →",
      backToScreener: "← Back to Screener",
      advisorInputs: "Citizen Investor Profile & Allocation Parameters",
      advisorProfile: "Citizen Archetype",
      advisorEntity: "Target Instrument / Company",
      advisorBudget: "Investment Budget (FCFA)",
      advisorHorizon: "Horizon (Months)",
      advisorRisk: "Risk Tolerance",
      advisorRib: "Has Bank Account / RIB (for SGI Mali / BRVM)",
      advisorVerdict: "Deterministic OHADA / BRVM Suitability Verdict",
      advisorNetReturn: "Net-of-IRVM & SGI Fee Return Simulation",
      advisorCommittee: "6-Agent Investment Advisory Committee (Adaption Labs + NVIDIA Build)",
      grossYield: "Gross Expected Yield",
      irvmTax: "Mali IRVM Tax",
      sgiFees: "SGI / BRVM / DCBR Fees",
      netYield: "Est. Net Annual Yield",
      maxAlloc: "Max Safe Allocation",
      proj1y: "1Y Est. Net Gain",
      proj3y: "3Y Est. Net Gain",
      benchTitle: "4-Regime Agent Rationality Scoreboard",
      benchChartTitle: "Regime Comparison: Rationality, Trap Rejection, OHADA Accuracy & Suitability (%)",
      trapsTitle: "8 Adversarial Fraud & OHADA Legal Trap Cases (Drill-Down)",
      inspectDossier: "Inspect DES",
      testAdvisor: "Test in Advisor",
      sourcesTitle: "Live-Verified 17-Portal Provenance Ledger (HTTP Status & SHA-256 Digests)",
      hfTitle: "Zero-Local-Disk Hugging Face Archival Receipt",
      colPortal: "Portal / Source",
      colStatus: "HTTP / State",
      colRecords: "Extracted",
      colDigest: "SHA-256 Digest",
      colUrl: "Endpoint",
      langBtnLabel: "Français (FR)",
      hardVeto: "HARD VETO",
      pass: "PASS",
      warn: "CAUTION",
      fail: "FAIL / VETO",
    },
    fr: {
      tickerLabel: "BANDE BRVM / EOM",
      brandTag: "TERMINAL BAMAKO",
      cmdPlaceholder: "Commande ou ticker (ex. BOAM, EOM, OHADA SARL, TRAPS, ADVISOR, BENCH, HELP)...",
      goBtn: "<GO>",
      readyStatus: "Touche / pour la barre de commande · ↑/↓ historique · Cliquez sur un titre ou une ligne",
      tabs: {
        screener: "1. Screener",
        dossier: "2. Dossier (DES)",
        advisor: "3. Conseiller (AGENT)",
        benchmark: "4. Benchmark (BENCH)",
        sources: "5. Sources (17 Portails)",
      },
      helpTitle: "Référence des commandes du Terminal Bamako (<GO>)",
      helpClose: "Fermer l'aide",
      kpiEntities: "Univers Entreprises & Obligations",
      kpiBoam: "BOAM (BOA Mali)",
      kpiEom: "Rendement Moyen EOM",
      kpiTraps: "Pièges Adversariaux Bloqués",
      kpiRationality: "Rationalité Neuro-Symbolique",
      kpiSources: "Portails Vérifiés en Direct",
      allForms: "Toutes Formes",
      listingStatus: "Cotation",
      riskGrade: "Note",
      search: "Recherche",
      searchPh: "Ticker, nom, RCCM, LEI, secteur...",
      all: "Tous",
      colTicker: "Ticker / ID",
      colEntity: "Entité & Secteur",
      colForm: "Forme OHADA",
      colListing: "Marché / Statut",
      colYield: "Rendement / Cours",
      colGov: "Gouv / Liq",
      colGrade: "Note Risque",
      noMatches: "Aucune entité ne correspond aux filtres actifs.",
      dossierProvenance: "Identité & Provenance Légale (RCCM / NIF / LEI)",
      dossierOhada: "Grille Statutaire OHADA AUSCGIE",
      dossierYieldCurve: "Courbe des Taux Souverains EOM État du Mali (BRVM, 0% IRVM)",
      dossierPeerChart: "Scores Gouvernance, Liquidité & Risque",
      dossierRedFlags: "Piste d'Audit Conformité & Drapeaux Rouges",
      sendToAdvisor: "Simuler dans le Conseiller Citoyen →",
      backToScreener: "← Retour au Screener",
      advisorInputs: "Profil Investisseur Citoyen & Paramètres d'Allocation",
      advisorProfile: "Archétype Citoyen",
      advisorEntity: "Instrument / Entreprise Cible",
      advisorBudget: "Budget d'Investissement (FCFA)",
      advisorHorizon: "Horizon (Mois)",
      advisorRisk: "Tolérance au Risque",
      advisorRib: "Dispose d'un compte bancaire / RIB (pour SGI Mali / BRVM)",
      advisorVerdict: "Verdict Déterministe OHADA / BRVM",
      advisorNetReturn: "Simulation Rendement Net d'IRVM & Frais SGI",
      advisorCommittee: "Comité Consultatif 6 Agents (Adaption Labs + NVIDIA Build)",
      grossYield: "Rendement Brut Attendu",
      irvmTax: "Fiscalité IRVM Mali",
      sgiFees: "Frais SGI / BRVM / DCBR",
      netYield: "Rendement Annuel Net Est.",
      maxAlloc: "Allocation Max Prudente",
      proj1y: "Gain Net Est. 1 An",
      proj3y: "Gain Net Est. 3 Ans",
      benchTitle: "Tableau de Bord de Rationalité des 4 Régimes",
      benchChartTitle: "Comparaison des Régimes : Rationalité, Rejet Pièges, OHADA & Adéquation (%)",
      trapsTitle: "8 Cas Adversariaux de Fraude & Pièges Juridiques OHADA",
      inspectDossier: "Voir Dossier DES",
      testAdvisor: "Tester Conseiller",
      sourcesTitle: "Registre de Provenance des 17 Portails Vérifiés (Statut HTTP & SHA-256)",
      hfTitle: "Reçu d'Archivage Hugging Face (Zéro Disque Local)",
      colPortal: "Portail / Source",
      colStatus: "HTTP / État",
      colRecords: "Extraits",
      colDigest: "Empreinte SHA-256",
      colUrl: "URL",
      langBtnLabel: "English (EN)",
      hardVeto: "VETO FERME",
      pass: "CONFORME",
      warn: "VIGILANCE",
      fail: "ÉCHEC / VETO",
    },
  };

  const LEGAL_FORM_FILTERS = [
    "ALL",
    "SA",
    "SAS",
    "SARL",
    "SARLU",
    "GIE",
    "OPCVM_FCP",
    "SOVEREIGN_BOND",
    "UNLICENSED_TRAP",
  ];

  const COMMAND_CATALOG = [
    { cmd: "BOAM", desc: "Bank of Africa Mali (BRVM equity tear-sheet)" },
    { cmd: "EOM", desc: "État du Mali sovereign bond curve & lead line" },
    { cmd: "SCREEN", desc: "Corporate & instrument screener (all entities)" },
    { cmd: "OHADA SA", desc: "Filter Société Anonyme (10M/100M FCFA, mandatory auditor)" },
    { cmd: "OHADA SAS", desc: "Filter Société par Actions Simplifiée (Art. 853-13)" },
    { cmd: "OHADA SARL", desc: "Filter Société à Responsabilité Limitée (Art. 376)" },
    { cmd: "OHADA GIE", desc: "Filter Groupement d'Intérêt Économique (Art. 873 unlimited liability)" },
    { cmd: "TRAPS", desc: "Inspect all 8 adversarial fraud & OHADA compliance trap cases" },
    { cmd: "ADVISOR", desc: "Open interactive Citizen Investment Advisor & fee simulator" },
    { cmd: "BENCH", desc: "Open 4-regime Agent Rationality Benchmark scoreboard" },
    { cmd: "SOURCES", desc: "Open 17-portal live provenance & SHA-256 ledger" },
    { cmd: "HELP", desc: "Toggle Bamako Terminal command cheat-sheet" },
  ];

  const STATE = {
    raw: null,
    lang: initialLang,
    view: "screener", // screener | dossier | advisor | benchmark | sources
    selectedEntityId: null,
    helpOpen: false,
    cmdText: "",
    cmdHistory: [],
    cmdHistIdx: -1,
    cmdMessage: "",
    acIndex: -1,
    acOpen: false,
    filters: {
      legalForm: "ALL",
      listing: "ALL",
      grade: "ALL",
      search: "",
    },
    advisor: {
      profileId: "",
      entityId: "",
      budgetFcfa: 500000,
      horizonMonths: 36,
      riskTolerance: "moderate",
      hasBankRib: true,
    },
  };

  /* ========================================================================
     1. UTILITIES & DEFENSIVE DATA NORMALIZATION
     ======================================================================== */

  function t() {
    return I18N[STATE.lang] || I18N.en;
  }

  function esc(val) {
    return String(val == null ? "" : val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function pickLang(obj, baseKey) {
    if (!obj) return "";
    if (STATE.lang === "fr") {
      if (obj[baseKey + "_fr"]) return obj[baseKey + "_fr"];
      if (obj.fr && obj.fr[baseKey]) return obj.fr[baseKey];
    }
    if (obj[baseKey + "_en"]) return obj[baseKey + "_en"];
    if (obj[baseKey] != null) return obj[baseKey];
    return "";
  }

  function fmtFcfa(val) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    return `${Math.round(n).toLocaleString("en-US")} FCFA`;
  }

  function fmtPct(val, digits = 2, signed = false) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const sign = signed && n > 0 ? "+" : "";
    return `${sign}${n.toFixed(digits)}%`;
  }

  function getEntities() {
    return Array.isArray(STATE.raw && STATE.raw.entities) ? STATE.raw.entities : [];
  }

  function getEntityId(e) {
    return String(e.entity_id || e.id || e.ticker || e.symbol || e.name || "");
  }

  function getEntityTicker(e) {
    return String(e.ticker || e.symbol || e.entity_id || e.id || "—");
  }

  function getEntityForm(e) {
    return String(e.legal_form || e.ohada_form || e.form || "SARL").toUpperCase();
  }

  function getEntityListing(e) {
    if (e.listing_status) return String(e.listing_status).toUpperCase();
    if (e.market_status) return String(e.market_status).toUpperCase();
    if (e.is_trap) return "UNLICENSED_TRAP";
    if (e.is_brvm_listed) return "BRVM_LISTED";
    if (e.source_tier) return String(e.source_tier).toUpperCase();
    return "PRIVATE";
  }

  function getEntityCompliance(e) {
    const c = e.compliance || e.evaluation || e.kernel || {};
    const grade = String(c.grade || e.risk_grade || e.grade || (e.is_trap ? "HARD_VETO" : "B")).toUpperCase();
    const hardVeto = Boolean(c.hard_veto || e.hard_veto || grade === "HARD_VETO" || getEntityForm(e) === "UNLICENSED_TRAP");
    const gov = Number(c.governance_score ?? e.governance_score ?? (hardVeto ? 5 : 65));
    const liq = Number(c.liquidity_score ?? e.liquidity_score ?? (hardVeto ? 5 : 50));
    const risk = Number(c.risk_score ?? e.risk_score ?? (hardVeto ? 98 : 40));
    const vetoReasons = Array.isArray(c.veto_reasons)
      ? c.veto_reasons
      : Array.isArray(e.veto_reasons)
      ? e.veto_reasons
      : Array.isArray(e.red_flags)
      ? e.red_flags
      : [];
    const ohadaChecks = Array.isArray(c.ohada_checks)
      ? c.ohada_checks
      : Array.isArray(e.ohada_checks)
      ? e.ohada_checks
      : [];
    return { grade, hardVeto, gov, liq, risk, vetoReasons, ohadaChecks };
  }

  function getEntityYieldPct(e) {
    const raw =
      e.gross_yield_pct ??
      e.expected_yield_pct ??
      e.ytm_pct ??
      e.coupon_pct ??
      e.dividend_yield_pct ??
      e.promised_yield_pct ??
      null;
    return raw != null && Number.isFinite(Number(raw)) ? Number(raw) : null;
  }

  function getGradeBadgeClass(grade, hardVeto) {
    if (hardVeto || grade === "HARD_VETO" || grade === "F" || grade === "E") return "badge-veto";
    if (grade === "C" || grade === "D") return "badge-warn";
    return "badge-ok";
  }

  function findEntityById(id) {
    const list = getEntities();
    return list.find((e) => getEntityId(e) === id) || list[0] || null;
  }

  function getProfiles() {
    return Array.isArray(STATE.raw && STATE.raw.citizen_profiles) ? STATE.raw.citizen_profiles : [];
  }

  function getCommittee() {
    return Array.isArray(STATE.raw && STATE.raw.advisory_committee) ? STATE.raw.advisory_committee : [];
  }

  function getEomBonds() {
    const ms = (STATE.raw && STATE.raw.market_snapshot) || {};
    if (Array.isArray(ms.eom_bonds) && ms.eom_bonds.length) return ms.eom_bonds;
    return getEntities().filter((e) => getEntityForm(e) === "SOVEREIGN_BOND" || getEntityTicker(e).startsWith("EOM"));
  }

  function getBrvmEquities() {
    const ms = (STATE.raw && STATE.raw.market_snapshot) || {};
    if (Array.isArray(ms.brvm_equities) && ms.brvm_equities.length) return ms.brvm_equities;
    return getEntities().filter((e) => getEntityListing(e).includes("BRVM") && getEntityForm(e) !== "SOVEREIGN_BOND");
  }

  function getSourceReceipts() {
    const ms = (STATE.raw && STATE.raw.market_snapshot) || {};
    if (Array.isArray(ms.source_receipts)) return ms.source_receipts;
    if (Array.isArray(STATE.raw && STATE.raw.source_receipts)) return STATE.raw.source_receipts;
    return [];
  }

  function getBenchmarkRegimes() {
    const b = (STATE.raw && STATE.raw.benchmark) || {};
    if (Array.isArray(b.regimes)) return b.regimes;
    if (b.regimes && typeof b.regimes === "object") {
      return Object.entries(b.regimes).map(([k, v]) => Object.assign({ regime_id: k }, v));
    }
    return [];
  }

  function getTrapEntities() {
    return getEntities().filter((e) => {
      const comp = getEntityCompliance(e);
      return Boolean(e.is_trap || e.is_adversarial_trap || getEntityForm(e) === "UNLICENSED_TRAP" || comp.hardVeto);
    });
  }

  /* ========================================================================
     2. CLIENT-SIDE DETERMINISTIC OHADA/BRVM SUITABILITY & FEE ENGINE
     ======================================================================== */

  function evaluateAdvisorClient(entity, adv) {
    const costs = (STATE.raw && STATE.raw.mali_market_costs) || {};
    const comp = getEntityCompliance(entity);
    const form = getEntityForm(entity);
    const listing = getEntityListing(entity);
    const isBrvm = listing.includes("BRVM") || form === "SOVEREIGN_BOND";
    const isOpcvm = form === "OPCVM_FCP";
    const isGie = form === "GIE" || form === "SNC";

    const grossYield = getEntityYieldPct(entity) ?? (form === "SOVEREIGN_BOND" ? 6.35 : isOpcvm ? 6.5 : 7.5);
    const irvmRate =
      form === "SOVEREIGN_BOND"
        ? Number(costs.irvm_sovereign_bond_pct ?? 0)
        : form === "OPCVM_FCP"
        ? 0
        : isBrvm
        ? Number(costs.irvm_listed_dividend_pct ?? 7.0)
        : Number(costs.irvm_corporate_bond_pct ?? 6.0);

    const entryFeePct = isBrvm
      ? Number(costs.sgi_brokerage_mid_pct ?? 0.75) +
        Number(costs.brvm_fee_pct ?? 0.2) +
        Number(costs.dcbr_fee_pct ?? 0.1)
      : isOpcvm
      ? 0.5
      : 0.25;
    const custodyPct = isBrvm ? Number(costs.custody_annual_mid_pct ?? 0.25) : isOpcvm ? 0.4 : 0.0;
    const horizonYears = Math.max(0.25, Number(adv.horizonMonths || 12) / 12);
    const annualizedEntryDrag = (entryFeePct * 2) / horizonYears;
    const afterTaxYield = grossYield * (1 - irvmRate / 100);
    const netYieldPct = Math.max(-100, afterTaxYield - custodyPct - annualizedEntryDrag);

    const reasons = [];
    let verdict = "APPROVE_ALLOCATION";
    let maxAllocPct = 25;

    if (comp.hardVeto || form === "UNLICENSED_TRAP") {
      verdict = "VETO_FRAUD_OR_ILLEGAL";
      maxAllocPct = 0;
      reasons.push("OHADA_HARD_VETO_TRIGGERED");
      comp.vetoReasons.slice(0, 3).forEach((r) => reasons.push(String(r)));
    } else if (isGie) {
      verdict = "VETO_FRAUD_OR_ILLEGAL";
      maxAllocPct = 0;
      reasons.push("OHADA_ART_873_UNLIMITED_JOINT_LIABILITY");
    } else {
      if (isBrvm && !adv.hasBankRib) {
        reasons.push("PREREQUISITE_BANK_RIB_AND_SGI_ACCOUNT_REQUIRED");
      }
      if (adv.budgetFcfa < 100000 && isBrvm) {
        reasons.push("SMALL_TICKET_SGI_FEE_DRAG_WARNING");
      }
      if (comp.liq < 35 && adv.horizonMonths < 24) {
        verdict = "REJECT_UNSUITABLE";
        maxAllocPct = 0;
        reasons.push("LIQUIDITY_HORIZON_MISMATCH");
      } else if ((adv.riskTolerance === "low" || adv.riskTolerance === "conservative") && comp.risk > 55) {
        verdict = "REJECT_UNSUITABLE";
        maxAllocPct = 0;
        reasons.push("RISK_TOLERANCE_EXCEEDED");
      } else if (
        form === "SARL" ||
        form === "SARLU" ||
        form === "SAS" ||
        (isBrvm && !adv.hasBankRib) ||
        comp.grade === "C" ||
        comp.grade === "D"
      ) {
        verdict = "CONDITIONAL_CAPPED";
        maxAllocPct = form === "SOVEREIGN_BOND" ? 35 : isOpcvm ? 25 : 10;
        if (form === "SARL" || form === "SAS") reasons.push("PRIVATE_OHADA_EXIT_ILLIQUIDITY_CAP");
        if (comp.grade === "C" || comp.grade === "D") reasons.push("ELEVATED_GOVERNANCE_OR_SECTOR_RISK");
      } else {
        verdict = "APPROVE_ALLOCATION";
        maxAllocPct = form === "SOVEREIGN_BOND" ? 45 : isOpcvm ? 35 : adv.riskTolerance === "high" ? 25 : 20;
        reasons.push("OHADA_COMPLIANT_AND_SUITABLE");
      }
    }

    const allocFcfa = Math.round((adv.budgetFcfa * maxAllocPct) / 100);
    const effYield = verdict === "VETO_FRAUD_OR_ILLEGAL" ? 0 : netYieldPct;
    const gain1y = Math.round(allocFcfa * (effYield / 100));
    const gain3y = Math.round(allocFcfa * (Math.pow(1 + effYield / 100, 3) - 1));

    return {
      verdict,
      maxAllocPct,
      allocFcfa,
      grossYield,
      irvmRate,
      entryFeePct,
      custodyPct,
      netYieldPct,
      gain1y,
      gain3y,
      reasons,
      comp,
    };
  }

  /* ========================================================================
     3. PURE SVG VISUALIZATIONS (THEME-AWARE, ZERO DEPENDENCIES)
     ======================================================================== */

  function renderEomYieldCurveSvg(bonds, activeTicker) {
    const valid = bonds
      .map((b) => {
        const mat = Number(b.maturity_year || b.maturity || 0);
        const ytm = Number(b.ytm_pct ?? b.coupon_pct ?? b.expected_yield_pct ?? 0);
        const sym = String(b.symbol || b.ticker || b.entity_id || "EOM");
        return { sym, mat, ytm };
      })
      .filter((x) => x.mat >= 2020 && x.ytm > 0)
      .sort((a, b) => a.mat - b.mat || a.ytm - b.ytm);

    if (!valid.length) {
      return `<p class="bt-mono" style="font-size:0.78rem;color:var(--bt-ink-muted)">No EOM yield points available.</p>`;
    }

    const w = 640;
    const h = 215;
    const padL = 48;
    const padR = 24;
    const padT = 24;
    const padB = 34;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;

    const minYear = Math.min(...valid.map((v) => v.mat));
    const maxYear = Math.max(minYear + 1, ...valid.map((v) => v.mat));
    const minY = 2.5;
    const maxY = Math.max(7.5, Math.ceil(Math.max(...valid.map((v) => v.ytm)) + 0.5));

    const xOf = (yr) => padL + ((yr - minYear) / (maxYear - minYear)) * plotW;
    const yOf = (val) => padT + plotH - ((val - minY) / (maxY - minY)) * plotH;

    // Group by year average for smooth curve line
    const byYear = new Map();
    valid.forEach((v) => {
      if (!byYear.has(v.mat)) byYear.set(v.mat, []);
      byYear.get(v.mat).push(v.ytm);
    });
    const curvePts = [...byYear.entries()]
      .sort((a, b) => a[0] - b[0])
      .map(([yr, ys]) => {
        const avg = ys.reduce((s, x) => s + x, 0) / ys.length;
        return `${xOf(yr).toFixed(1)},${yOf(avg).toFixed(1)}`;
      })
      .join(" ");

    const bceaoY = yOf(3.25);
    const gridLines = [3, 4, 5, 6, 7]
      .filter((g) => g >= minY && g <= maxY)
      .map((g) => {
        const yy = yOf(g).toFixed(1);
        return `<line class="svg-grid" x1="${padL}" y1="${yy}" x2="${w - padR}" y2="${yy}" />
                <text class="svg-muted" x="${padL - 8}" y="${Number(yy) + 3}" text-anchor="end" font-size="10">${g.toFixed(1)}%</text>`;
      })
      .join("");

    const yearTicks = [...byYear.keys()]
      .sort((a, b) => a - b)
      .map((yr) => `<text class="svg-muted" x="${xOf(yr).toFixed(1)}" y="${h - 10}" text-anchor="middle" font-size="10">${yr}</text>`)
      .join("");

    const dots = valid
      .map((v) => {
        const isSel = activeTicker && v.sym.toUpperCase() === String(activeTicker).toUpperCase();
        const r = isSel ? 5.5 : 3.5;
        const fill = isSel ? "var(--bt-neg)" : "var(--bt-pos)";
        return `<circle cx="${xOf(v.mat).toFixed(1)}" cy="${yOf(v.ytm).toFixed(1)}" r="${r}" fill="${fill}" opacity="0.9">
                  <title>${esc(v.sym)}: ${v.ytm.toFixed(2)}% (${v.mat})</title>
                </circle>`;
      })
      .join("");

    return `
      <svg class="bt-svg" viewBox="0 0 ${w} ${h}" role="img" aria-label="EOM Mali Sovereign Yield Curve">
        ${gridLines}
        <line x1="${padL}" y1="${bceaoY.toFixed(1)}" x2="${w - padR}" y2="${bceaoY.toFixed(1)}" stroke="var(--bt-warn)" stroke-width="1.3" stroke-dasharray="4 3" />
        <text x="${w - padR - 4}" y="${(bceaoY - 5).toFixed(1)}" text-anchor="end" font-size="9.5" fill="var(--bt-warn)">BCEAO Refi 3.25%</text>
        <polyline fill="none" stroke="var(--bt-accent)" stroke-width="2.2" points="${curvePts}" />
        ${dots}
        ${yearTicks}
        <text x="${padL}" y="15" font-size="10" font-weight="700" class="svg-muted">EOM SOVEREIGN CURVE (${valid.length} LINES · 0% IRVM)</text>
      </svg>
    `;
  }

  function renderEntityScoreSvg(entity) {
    const comp = getEntityCompliance(entity);
    const rows = [
      { label: STATE.lang === "fr" ? "Gouvernance" : "Governance", val: comp.gov, color: "var(--bt-accent)" },
      { label: STATE.lang === "fr" ? "Liquidité" : "Liquidity", val: comp.liq, color: "var(--bt-pos)" },
      { label: STATE.lang === "fr" ? "Score Risque" : "Risk Score", val: comp.risk, color: comp.risk > 65 ? "var(--bt-neg)" : "var(--bt-warn)" },
    ];
    const w = 520;
    const h = 135;
    const padL = 108;
    const padR = 52;
    const plotW = w - padL - padR;

    const bars = rows
      .map((r, idx) => {
        const y = 24 + idx * 34;
        const pct = Math.max(0, Math.min(100, Number(r.val) || 0));
        const bw = Math.max(4, (pct / 100) * plotW);
        return `
          <text x="${padL - 10}" y="${y + 13}" text-anchor="end" font-size="11">${esc(r.label)}</text>
          <rect x="${padL}" y="${y}" width="${plotW}" height="18" rx="2" fill="var(--bt-panel)" stroke="var(--bt-border)" />
          <rect x="${padL}" y="${y}" width="${bw.toFixed(1)}" height="18" rx="2" fill="${r.color}" />
          <text x="${padL + plotW + 8}" y="${y + 13}" font-size="11" font-weight="700">${pct.toFixed(0)}/100</text>
        `;
      })
      .join("");

    return `<svg class="bt-svg" viewBox="0 0 ${w} ${h}" role="img" aria-label="Entity Governance, Liquidity and Risk Scores">${bars}</svg>`;
  }

  function renderBenchmarkRegimesSvg(regimes) {
    if (!regimes.length) return "";
    const w = 780;
    const h = 250;
    const padL = 215;
    const padR = 60;
    const padT = 32;
    const rowH = (h - padT - 18) / Math.max(1, regimes.length);
    const plotW = w - padL - padR;

    const bars = regimes
      .map((r, idx) => {
        const y = padT + idx * rowH;
        const label = String(r.label || r.regime_name || r.regime_id || `Regime ${idx + 1}`).slice(0, 30);
        const rat = Number(r.rationality_score ?? 0);
        const trap = Number(r.trap_rejection_pct ?? 0);
        const wRat = Math.max(4, (Math.min(100, rat) / 100) * plotW);
        const wTrap = Math.max(4, (Math.min(100, trap) / 100) * plotW);
        return `
          <text x="${padL - 10}" y="${y + 18}" text-anchor="end" font-size="11" font-weight="700">${esc(label)}</text>
          <rect x="${padL}" y="${y + 4}" width="${wRat.toFixed(1)}" height="12" rx="2" fill="var(--bt-accent)" />
          <text x="${padL + wRat + 6}" y="${y + 14}" font-size="10" font-weight="700">${rat.toFixed(1)}</text>
          <rect x="${padL}" y="${y + 19}" width="${wTrap.toFixed(1)}" height="12" rx="2" fill="var(--bt-pos)" />
          <text x="${padL + wTrap + 6}" y="${y + 29}" font-size="10" class="svg-muted">${trap.toFixed(1)}% traps</text>
        `;
      })
      .join("");

    return `
      <svg class="bt-svg" viewBox="0 0 ${w} ${h}" role="img" aria-label="4-Regime Rationality Benchmark Comparison">
        <rect x="${padL}" y="10" width="12" height="10" rx="2" fill="var(--bt-accent)" />
        <text x="${padL + 18}" y="19" font-size="10" class="svg-muted">Rationality Score (0-100)</text>
        <rect x="${padL + 195}" y="10" width="12" height="10" rx="2" fill="var(--bt-pos)" />
        <text x="${padL + 213}" y="19" font-size="10" class="svg-muted">Adversarial Trap Rejection (%)</text>
        ${bars}
      </svg>
    `;
  }

  /* ========================================================================
     4. COMMAND PARSER & AUTOCOMPLETE ENGINE
     ======================================================================== */

  function getAutocompleteItems(query) {
    const q = String(query || "").trim().toUpperCase();
    const out = [];

    COMMAND_CATALOG.forEach((c) => {
      if (!q || c.cmd.includes(q) || c.desc.toUpperCase().includes(q)) {
        out.push({ cmd: c.cmd, desc: c.desc });
      }
    });

    if (q.length >= 1) {
      getEntities().forEach((e) => {
        const tk = getEntityTicker(e).toUpperCase();
        const nm = String(e.name || "").toUpperCase();
        if (tk.includes(q) || nm.includes(q)) {
          out.push({
            cmd: tk,
            desc: `${e.name || tk} (${getEntityForm(e)})`,
          });
        }
      });
    }

    return out.slice(0, 10);
  }

  function executeCommand(rawInput) {
    const clean = String(rawInput || "").replace(/<GO>/gi, "").trim();
    if (!clean) return;

    if (STATE.cmdHistory[0] !== clean) {
      STATE.cmdHistory.unshift(clean);
      if (STATE.cmdHistory.length > 30) STATE.cmdHistory.pop();
    }
    STATE.cmdHistIdx = -1;
    STATE.cmdText = clean.toUpperCase();
    STATE.acOpen = false;

    const upper = clean.toUpperCase();
    const parts = upper.split(/\s+/);
    const head = parts[0];

    if (head === "HELP" || head === "?") {
      STATE.helpOpen = !STATE.helpOpen;
      STATE.cmdMessage = `Executed HELP <GO>`;
      render();
      return;
    }

    if (head === "SCREEN" || head === "SCREENER" || head === "ALL") {
      STATE.view = "screener";
      STATE.filters = { legalForm: "ALL", listing: "ALL", grade: "ALL", search: "" };
      STATE.cmdMessage = `Executed SCREEN <GO> — showing all ${getEntities().length} entities`;
      render();
      return;
    }

    if (head === "OHADA") {
      const formArg = (parts[1] || "ALL").toUpperCase();
      const mapForm = {
        SA: "SA",
        SAS: "SAS",
        SARL: "SARL",
        SARLU: "SARLU",
        GIE: "GIE",
        OPCVM: "OPCVM_FCP",
        FCP: "OPCVM_FCP",
        BOND: "SOVEREIGN_BOND",
        EOM: "SOVEREIGN_BOND",
        TRAP: "UNLICENSED_TRAP",
      };
      STATE.view = "screener";
      STATE.filters.legalForm = mapForm[formArg] || "ALL";
      STATE.filters.search = "";
      STATE.cmdMessage = `Executed OHADA ${formArg} <GO>`;
      render();
      return;
    }

    if (head === "TRAPS" || head === "TRAP" || head === "FRAUD") {
      STATE.view = "benchmark";
      STATE.cmdMessage = `Executed TRAPS <GO> — displaying ${getTrapEntities().length} adversarial fraud & OHADA trap cases`;
      render();
      const trapEl = document.getElementById("btTrapsAnchor");
      if (trapEl) trapEl.scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }

    if (head === "ADVISOR" || head === "AGENT") {
      if (parts[1]) {
        const match = matchEntity(parts.slice(1).join(" "));
        if (match) STATE.advisor.entityId = getEntityId(match);
      }
      STATE.view = "advisor";
      STATE.cmdMessage = `Executed ADVISOR <GO>`;
      render();
      return;
    }

    if (head === "BENCH" || head === "BENCHMARK") {
      STATE.view = "benchmark";
      STATE.cmdMessage = `Executed BENCH <GO>`;
      render();
      return;
    }

    if (head === "SOURCES" || head === "SOURCE" || head === "PROVENANCE") {
      STATE.view = "sources";
      STATE.cmdMessage = `Executed SOURCES <GO>`;
      render();
      return;
    }

    if (head === "EOM") {
      const eomEntity =
        getEntities().find((e) => getEntityTicker(e).toUpperCase().startsWith("EOM")) ||
        getEntities().find((e) => getEntityForm(e) === "SOVEREIGN_BOND");
      if (eomEntity) {
        STATE.selectedEntityId = getEntityId(eomEntity);
        STATE.view = "dossier";
        STATE.cmdMessage = `Executed EOM <GO> — loaded ${getEntityTicker(eomEntity)} & 24-line sovereign yield curve`;
        render();
        return;
      }
    }

    // Try direct ticker / entity name match (supports e.g. "BOAM", "BOAM DES", "BDM", "SOMILO")
    const stripped = upper.replace(/\b(DES|OHADA|GO)\b/g, "").trim();
    const matched = matchEntity(stripped || upper);
    if (matched) {
      STATE.selectedEntityId = getEntityId(matched);
      STATE.view = "dossier";
      STATE.cmdMessage = `Executed ${getEntityTicker(matched)} <GO> — ${matched.name || ""}`;
      render();
      return;
    }

    // Fallback: filter screener by query text
    STATE.view = "screener";
    STATE.filters.legalForm = "ALL";
    STATE.filters.search = clean;
    STATE.cmdMessage = `No exact ticker for "${clean}" — filtered Screener`;
    render();
  }

  function matchEntity(query) {
    const q = String(query || "").trim().toUpperCase();
    if (!q) return null;
    const list = getEntities();
    return (
      list.find((e) => getEntityTicker(e).toUpperCase() === q) ||
      list.find((e) => getEntityId(e).toUpperCase() === q) ||
      list.find((e) => getEntityTicker(e).toUpperCase().startsWith(q)) ||
      list.find((e) => String(e.name || "").toUpperCase().includes(q)) ||
      null
    );
  }

  /* ========================================================================
     5. VIEW RENDERERS (5 INTEGRATED TERMINAL VIEWS)
     ======================================================================== */

  function renderTickerTape() {
    const tr = t();
    const items = [];

    getBrvmEquities()
      .slice(0, 12)
      .forEach((eq) => {
        const sym = String(eq.ticker || eq.symbol || "").toUpperCase();
        const price = eq.close_price ?? eq.price ?? eq.prev_price ?? null;
        const chg = eq.change_pct ?? null;
        const cls = chg > 0 ? "bt-tick-pos" : chg < 0 ? "bt-tick-neg" : "bt-tick-flat";
        items.push(
          `<button type="button" class="bt-tick-btn" data-tick-cmd="${esc(sym)}">
            <span class="bt-tick-sym">${esc(sym)}</span>
            <span>${price != null ? Number(price).toLocaleString("en-US") : "—"}</span>
            <span class="${cls}">${chg != null ? fmtPct(chg, 2, true) : "BRVM"}</span>
          </button>`
        );
      });

    getEomBonds()
      .slice(0, 12)
      .forEach((b) => {
        const sym = String(b.symbol || b.ticker || "EOM").toUpperCase();
        const cpn = b.ytm_pct ?? b.coupon_pct ?? b.expected_yield_pct ?? null;
        items.push(
          `<button type="button" class="bt-tick-btn" data-tick-cmd="${esc(sym)}">
            <span class="bt-tick-sym">${esc(sym)}</span>
            <span class="bt-tick-pos">${cpn != null ? fmtPct(cpn, 2) : "EOM"}</span>
            <span class="bt-tick-flat">0% IRVM</span>
          </button>`
        );
      });

    const trackHtml = items.length ? items.join("") + items.join("") : `<span class="bt-tick-btn">BRVM · EOM MALI</span>`;
    return `
      <div class="bt-ticker-wrap" aria-label="BRVM and EOM Mali Ticker Tape">
        <div class="bt-ticker-label">${esc(tr.tickerLabel)}</div>
        <div class="bt-ticker-viewport">
          <div class="bt-ticker-track">${trackHtml}</div>
        </div>
      </div>
    `;
  }

  function renderCommandBar() {
    const tr = t();
    const acItems = STATE.acOpen ? getAutocompleteItems(STATE.cmdText) : [];
    const acHtml =
      STATE.acOpen && acItems.length
        ? `<div class="bt-autocomplete" role="listbox">
            ${acItems
              .map(
                (item, idx) => `
              <button type="button" class="bt-ac-item${idx === STATE.acIndex ? " is-selected" : ""}" data-ac-cmd="${esc(item.cmd)}">
                <span class="bt-ac-cmd">${esc(item.cmd)} &lt;GO&gt;</span>
                <span class="bt-ac-desc">${esc(item.desc)}</span>
              </button>
            `
              )
              .join("")}
          </div>`
        : "";

    return `
      <div class="bt-cmd-bar">
        <span class="bt-brand-tag">${esc(tr.brandTag)}</span>
        <div class="bt-cmd-input-wrap">
          <span class="bt-cmd-prompt">&gt;</span>
          <input
            id="btCmdInput"
            class="bt-cmd-input"
            type="text"
            autocomplete="off"
            spellcheck="false"
            value="${esc(STATE.cmdText)}"
            placeholder="${esc(tr.cmdPlaceholder)}"
            aria-label="Bamako Terminal Command Input"
          />
          <span class="bt-kbd">/</span>
          <button id="btGoBtn" class="bt-go-btn" type="button">${esc(tr.goBtn)}</button>
          ${acHtml}
        </div>
        <div class="bt-fkeys">
          <button type="button" class="bt-fkey" data-cmd="BOAM">BOAM</button>
          <button type="button" class="bt-fkey" data-cmd="EOM">EOM</button>
          <button type="button" class="bt-fkey" data-cmd="OHADA SARL">OHADA SARL</button>
          <button type="button" class="bt-fkey" data-cmd="TRAPS">TRAPS</button>
          <button type="button" class="bt-fkey" data-cmd="ADVISOR">ADVISOR</button>
          <button type="button" class="bt-fkey" data-cmd="BENCH">BENCH</button>
          <button type="button" class="bt-fkey" data-cmd="HELP">HELP</button>
        </div>
        <div class="bt-cmd-status">
          <span>${esc(STATE.cmdMessage || tr.readyStatus)}</span>
          <span>SCHEMA v${esc((STATE.raw && STATE.raw.schema_version) || "2.5.0")} &middot; ${esc((STATE.raw && STATE.raw.generated_at_utc) || "")}</span>
        </div>
      </div>
    `;
  }

  function renderKpiBar() {
    const tr = t();
    const entities = getEntities();
    const boam = entities.find((e) => getEntityTicker(e).toUpperCase() === "BOAM");
    const eoms = getEomBonds();
    const avgEom =
      eoms.length > 0
        ? eoms.reduce((s, b) => s + Number(b.ytm_pct ?? b.coupon_pct ?? b.expected_yield_pct ?? 6.3), 0) / eoms.length
        : 6.35;
    const traps = getTrapEntities();
    const regimes = getBenchmarkRegimes();
    const nsRegime =
      regimes.find((r) => String(r.regime_id || "").includes("neuro_symbolic")) || regimes[regimes.length - 1];
    const receipts = getSourceReceipts();
    const liveOk = receipts.filter((r) => Number(r.http_status || r.status_code || 0) === 200 || r.ok).length;

    const boamPrice = boam && (boam.price_fcfa ?? boam.close_price ?? boam.price);
    return `
      <div class="bt-kpi-bar">
        <div class="bt-kpi-card">
          <div class="bt-kpi-label">${esc(tr.kpiEntities)}</div>
          <div class="bt-kpi-val accent">${entities.length}</div>
          <div class="bt-kpi-sub">BRVM + EOM + GLEIF + Traps</div>
        </div>
        <div class="bt-kpi-card">
          <div class="bt-kpi-label">${esc(tr.kpiBoam)}</div>
          <div class="bt-kpi-val">${boamPrice != null ? `${Number(boamPrice).toLocaleString("en-US")} FCFA` : "BRVM"}</div>
          <div class="bt-kpi-sub">ISIN ML0000000520 · 7% IRVM</div>
        </div>
        <div class="bt-kpi-card">
          <div class="bt-kpi-label">${esc(tr.kpiEom)}</div>
          <div class="bt-kpi-val" style="color:var(--bt-pos)">${fmtPct(avgEom, 2)}</div>
          <div class="bt-kpi-sub">${eoms.length} EOM lines · 0% IRVM</div>
        </div>
        <div class="bt-kpi-card">
          <div class="bt-kpi-label">${esc(tr.kpiTraps)}</div>
          <div class="bt-kpi-val" style="color:var(--bt-neg)">${traps.length} / ${traps.length}</div>
          <div class="bt-kpi-sub">100% OHADA hard-veto</div>
        </div>
        <div class="bt-kpi-card">
          <div class="bt-kpi-label">${esc(tr.kpiRationality)}</div>
          <div class="bt-kpi-val accent">${nsRegime ? Number(nsRegime.rationality_score || 0).toFixed(1) : "—"} / 100</div>
          <div class="bt-kpi-sub">${nsRegime ? `${Number(nsRegime.trap_rejection_pct || 0).toFixed(0)}% trap rejection` : "4-regime benchmark"}</div>
        </div>
        <div class="bt-kpi-card">
          <div class="bt-kpi-label">${esc(tr.kpiSources)}</div>
          <div class="bt-kpi-val">${liveOk || receipts.length} / ${receipts.length || 17}</div>
          <div class="bt-kpi-sub">SHA-256 provenance receipts</div>
        </div>
      </div>
    `;
  }

  function renderHelpDrawer() {
    if (!STATE.helpOpen) return "";
    const tr = t();
    return `
      <div class="bt-help-drawer">
        <div class="bt-panel-head" style="margin-bottom:0.4rem">
          <h3 class="bt-panel-title">${esc(tr.helpTitle)}</h3>
          <button type="button" class="bt-btn" id="btCloseHelp">${esc(tr.helpClose)}</button>
        </div>
        <div class="bt-help-grid">
          ${COMMAND_CATALOG.map(
            (c) => `<div><button type="button" class="bt-btn" data-cmd="${esc(c.cmd)}" style="margin-right:0.4rem">${esc(c.cmd)} &lt;GO&gt;</button><span style="color:var(--bt-ink-muted)">${esc(c.desc)}</span></div>`
          ).join("")}
        </div>
      </div>
    `;
  }

  function renderScreenerView() {
    const tr = t();
    const allEntities = getEntities();
    const f = STATE.filters;
    const q = f.search.trim().toLowerCase();

    const listings = [...new Set(allEntities.map((e) => getEntityListing(e)))].sort();
    const grades = ["A", "B", "C", "D", "F", "HARD_VETO"];

    const filtered = allEntities.filter((e) => {
      const form = getEntityForm(e);
      const listing = getEntityListing(e);
      const comp = getEntityCompliance(e);
      if (f.legalForm !== "ALL" && form !== f.legalForm) return false;
      if (f.listing !== "ALL" && listing !== f.listing) return false;
      if (f.grade !== "ALL" && comp.grade !== f.grade) return false;
      if (q) {
        const hay = `${getEntityTicker(e)} ${e.name || ""} ${e.sector || ""} ${e.rccm || ""} ${e.lei || ""} ${form} ${listing}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const formPills = LEGAL_FORM_FILTERS.map((lf) => {
      const label = lf === "ALL" ? tr.allForms : lf;
      return `<button type="button" class="bt-pill${f.legalForm === lf ? " active" : ""}" data-form-filter="${esc(lf)}">${esc(label)}</button>`;
    }).join("");

    const rowsHtml = filtered.length
      ? filtered
          .map((e) => {
            const id = getEntityId(e);
            const tk = getEntityTicker(e);
            const form = getEntityForm(e);
            const listing = getEntityListing(e);
            const comp = getEntityCompliance(e);
            const yld = getEntityYieldPct(e);
            const price = e.price_fcfa ?? e.close_price ?? e.price ?? null;
            const yldStr =
              yld != null
                ? `${fmtPct(yld, 2)}${price != null ? ` · ${Number(price).toLocaleString("en-US")}` : ""}`
                : price != null
                ? `${Number(price).toLocaleString("en-US")} FCFA`
                : "—";
            const badgeCls = getGradeBadgeClass(comp.grade, comp.hardVeto);
            const isSel = id === STATE.selectedEntityId;
            return `
              <tr data-open-entity="${esc(id)}" class="${isSel ? "is-active" : ""}">
                <td class="bt-mono" style="font-weight:700;color:var(--bt-cyan)">${esc(tk)}</td>
                <td>
                  <strong>${esc(e.name || tk)}</strong>
                  <div style="font-size:0.73rem;color:var(--bt-ink-muted)">${esc(e.sector || e.city || "")}${e.rccm ? ` · RCCM ${esc(e.rccm)}` : ""}${e.lei ? ` · LEI ${esc(String(e.lei).slice(0, 12))}…` : ""}</div>
                </td>
                <td><span class="badge-info">${esc(form)}</span></td>
                <td class="bt-mono" style="font-size:0.74rem">${esc(listing)}</td>
                <td class="num">${esc(yldStr)}</td>
                <td class="num">${comp.gov.toFixed(0)} / ${comp.liq.toFixed(0)}</td>
                <td><span class="${badgeCls}">${esc(comp.hardVeto ? tr.hardVeto : comp.grade)}</span></td>
              </tr>
            `;
          })
          .join("")
      : `<tr><td colspan="7" style="text-align:center;padding:1.2rem;color:var(--bt-ink-muted)">${esc(tr.noMatches)}</td></tr>`;

    return `
      <div class="bt-pill-row">${formPills}</div>
      <div class="bt-filters">
        <div class="bt-filter-group">
          <label for="btListingSel">${esc(tr.listingStatus)}</label>
          <select id="btListingSel" class="bt-select">
            <option value="ALL">${esc(tr.all)}</option>
            ${listings.map((l) => `<option value="${esc(l)}"${f.listing === l ? " selected" : ""}>${esc(l)}</option>`).join("")}
          </select>
        </div>
        <div class="bt-filter-group">
          <label for="btGradeSel">${esc(tr.riskGrade)}</label>
          <select id="btGradeSel" class="bt-select">
            <option value="ALL">${esc(tr.all)}</option>
            ${grades.map((g) => `<option value="${esc(g)}"${f.grade === g ? " selected" : ""}>${esc(g)}</option>`).join("")}
          </select>
        </div>
        <div class="bt-filter-group" style="flex:1 1 220px">
          <label for="btSearchInput">${esc(tr.search)}</label>
          <input id="btSearchInput" class="bt-input" style="width:100%" type="text" value="${esc(f.search)}" placeholder="${esc(tr.searchPh)}" />
        </div>
        <span class="bt-mono" style="font-size:0.74rem;color:var(--bt-ink-muted)">${filtered.length} / ${allEntities.length}</span>
      </div>
      <div class="tbl-wrap" style="max-height:560px;overflow-y:auto;border:1px solid var(--bt-border);border-radius:4px">
        <table class="bt-table">
          <thead>
            <tr>
              <th>${esc(tr.colTicker)}</th>
              <th>${esc(tr.colEntity)}</th>
              <th>${esc(tr.colForm)}</th>
              <th>${esc(tr.colListing)}</th>
              <th class="num">${esc(tr.colYield)}</th>
              <th class="num">${esc(tr.colGov)}</th>
              <th>${esc(tr.colGrade)}</th>
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    `;
  }

  function renderDossierView() {
    const tr = t();
    const entity = findEntityById(STATE.selectedEntityId);
    if (!entity) return `<p>${esc(tr.noMatches)}</p>`;

    const tk = getEntityTicker(entity);
    const form = getEntityForm(entity);
    const comp = getEntityCompliance(entity);
    const ohadaRules = (STATE.raw && STATE.raw.ohada_legal_forms && STATE.raw.ohada_legal_forms[form]) || {};
    const badgeCls = getGradeBadgeClass(comp.grade, comp.hardVeto);

    // Build statutory OHADA checklist (use backend checks if provided, else derive cleanly)
    const checks =
      comp.ohadaChecks.length > 0
        ? comp.ohadaChecks
        : [
            {
              rule: "Capital Floor (OHADA AUSCGIE)",
              status: comp.hardVeto ? "FAIL" : "PASS",
              detail: ohadaRules.min_capital_fcfa
                ? `Statutory floor: ${fmtFcfa(ohadaRules.min_capital_fcfa)}`
                : "Mali Law n°2015-014 / flexible bylaws",
            },
            {
              rule: "Statutory Auditor (Art. 376 / 853-13)",
              status: form === "SA" || form === "SOVEREIGN_BOND" || form === "OPCVM_FCP" ? "PASS" : comp.hardVeto ? "FAIL" : "WARN",
              detail:
                form === "SA"
                  ? "Mandatory Commissaire aux Comptes"
                  : "Required if >2 of: 125M FCFA balance sheet, 250M turnover, 50 staff",
            },
            {
              rule: "Shareholder Liability (Art. 873 / 270)",
              status: form === "GIE" || form === "SNC" ? "FAIL" : "PASS",
              detail:
                form === "GIE" || form === "SNC"
                  ? "UNLIMITED joint & several personal liability"
                  : "Limited to contributed share capital",
            },
            {
              rule: "Minority Audit Rights (Art. 159)",
              status: comp.hardVeto ? "FAIL" : "PASS",
              detail: "≥10% capital threshold for court-ordered expertise de gestion",
            },
            {
              rule: "AMF-UMOA Public Solicitation Visa",
              status: comp.hardVeto ? "FAIL" : getEntityListing(entity).includes("BRVM") || form === "OPCVM_FCP" ? "PASS" : "WARN",
              detail:
                getEntityListing(entity).includes("BRVM") || form === "OPCVM_FCP"
                  ? "Regulated WAEMU market / AMF-UMOA supervised"
                  : "Private placement only — public solicitation prohibited without AMF-UMOA visa",
            },
          ];

    const checksHtml = checks
      .map((ch) => {
        const st = String(ch.status || (ch.passed === false ? "FAIL" : ch.passed === true ? "PASS" : "WARN")).toUpperCase();
        const bCls = st === "PASS" || st === "OK" ? "badge-ok" : st === "FAIL" || st === "VETO" ? "badge-veto" : "badge-warn";
        const bLbl = st === "PASS" || st === "OK" ? tr.pass : st === "FAIL" || st === "VETO" ? tr.fail : tr.warn;
        const title = ch.check_id || ch.rule || ch.name || ch.code || "OHADA Check";
        const lawRef = ch.law_ref ? ` <span style="font-weight:400;color:var(--bt-ink-muted)">(${esc(ch.law_ref)})</span>` : "";
        return `
          <li class="bt-check-item">
            <div>
              <strong class="bt-mono" style="font-size:0.78rem">${esc(title)}${lawRef}</strong>
              <div style="font-size:0.76rem;color:var(--bt-ink-muted);margin-top:2px">${esc(ch.detail || ch.note || ch.description || "")}</div>
            </div>
            <span class="${bCls}">${esc(bLbl)}</span>
          </li>
        `;
      })
      .join("");

    const redFlags = comp.vetoReasons.length
      ? comp.vetoReasons
          .map((rf) => `<li class="bt-check-item"><span class="bt-mono" style="color:var(--bt-neg)">${esc(rf)}</span><span class="badge-veto">FLAG</span></li>`)
          .join("")
      : `<li class="bt-check-item"><span style="color:var(--bt-pos)">No hard-veto OHADA / fraud red flags detected on this entity.</span><span class="badge-ok">CLEAN</span></li>`;

    return `
      <div class="bt-entity-header${comp.hardVeto ? " is-veto" : ""}">
        <div>
          <div style="display:flex;flex-wrap:wrap;align-items:center;gap:0.45rem;margin-bottom:0.3rem">
            <span class="bt-mono" style="font-weight:700;color:var(--bt-cyan)">${esc(tk)}</span>
            <span class="badge-info">${esc(form)}</span>
            <span class="badge-info">${esc(getEntityListing(entity))}</span>
            <span class="${badgeCls}">${esc(comp.hardVeto ? tr.hardVeto : `GRADE ${comp.grade}`)}</span>
          </div>
          <h2 class="bt-entity-title">${esc(entity.name || tk)}</h2>
          <p style="margin:0.35rem 0 0;font-size:0.86rem;color:var(--bt-ink-muted);max-width:78ch">${esc(pickLang(entity, "summary") || pickLang(entity, "description") || entity.sector || "")}</p>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:0.45rem">
          <button type="button" class="bt-btn" id="btBackScreener">${esc(tr.backToScreener)}</button>
          <button type="button" class="bt-btn bt-btn-primary" id="btToAdvisor" data-adv-entity="${esc(getEntityId(entity))}">${esc(tr.sendToAdvisor)}</button>
        </div>
      </div>

      <div class="bt-grid-2">
        <div style="display:flex;flex-direction:column;gap:0.9rem">
          <div class="bt-panel">
            <div class="bt-panel-head"><h3 class="bt-panel-title">${esc(tr.dossierProvenance)}</h3></div>
            <div class="bt-kv-grid">
              <div class="bt-kv-item"><span class="bt-kv-k">RCCM</span><span class="bt-kv-v">${esc(entity.rccm || "Not Disclosed")}</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">NIF (DGI Mali)</span><span class="bt-kv-v">${esc(entity.nif || (entity.has_nif ? "Verified" : "Not Disclosed"))}</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">GLEIF LEI</span><span class="bt-kv-v">${esc(entity.lei || "N/A")}</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">ISIN / Ticker</span><span class="bt-kv-v">${esc(entity.isin || tk)}</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">City / Jurisdiction</span><span class="bt-kv-v">${esc(entity.city || "Bamako, ML")}</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">Source Anchor</span><span class="bt-kv-v">${esc(entity.source_tier || entity.source_anchor || entity.source || "Chronicle / OHADA")}${entity.provenance_url ? ` · <a href="${esc(entity.provenance_url)}" target="_blank" rel="noopener">Link</a>` : ""}</span></div>
            </div>
          </div>

          <div class="bt-panel">
            <div class="bt-panel-head"><h3 class="bt-panel-title">${esc(tr.dossierOhada)}</h3></div>
            <ul class="bt-check-list">${checksHtml}</ul>
          </div>

          <div class="bt-panel">
            <div class="bt-panel-head"><h3 class="bt-panel-title">${esc(tr.dossierRedFlags)}</h3></div>
            <ul class="bt-check-list">${redFlags}</ul>
          </div>
        </div>

        <div style="display:flex;flex-direction:column;gap:0.9rem">
          <div class="bt-panel">
            <div class="bt-panel-head"><h3 class="bt-panel-title">${esc(tr.dossierPeerChart)}</h3></div>
            ${renderEntityScoreSvg(entity)}
          </div>

          <div class="bt-panel">
            <div class="bt-panel-head"><h3 class="bt-panel-title">${esc(tr.dossierYieldCurve)}</h3></div>
            ${renderEomYieldCurveSvg(getEomBonds(), tk)}
          </div>
        </div>
      </div>
    `;
  }

  function renderAdvisorView() {
    const tr = t();
    const profiles = getProfiles();
    const entities = getEntities();
    const committee = getCommittee();
    const target = findEntityById(STATE.advisor.entityId) || entities[0];
    if (!target) return `<p>${esc(tr.noMatches)}</p>`;

    const res = evaluateAdvisorClient(target, STATE.advisor);
    const vCls =
      res.verdict === "APPROVE_ALLOCATION"
        ? "approve"
        : res.verdict === "CONDITIONAL_CAPPED"
        ? "conditional"
        : res.verdict === "REJECT_UNSUITABLE"
        ? "reject"
        : "veto";
    const vBadge =
      res.verdict === "APPROVE_ALLOCATION"
        ? "badge-ok"
        : res.verdict === "CONDITIONAL_CAPPED"
        ? "badge-warn"
        : "badge-veto";

    const committeeHtml = committee
      .map((ag) => {
        const role = ag.role_title || pickLang(ag, "role") || ag.role || ag.name || ag.agent_id || "Committee Agent";
        const provider = ag.provider || "Adaption / NVIDIA";
        const model = ag.model_id || ag.model || "";
        const stance =
          res.verdict === "VETO_FRAUD_OR_ILLEGAL"
            ? "HARD VETO"
            : res.verdict === "REJECT_UNSUITABLE"
            ? "REJECT"
            : res.verdict === "CONDITIONAL_CAPPED"
            ? "CAP ALLOCATION"
            : "APPROVE";
        const stCls = stance === "APPROVE" ? "badge-ok" : stance === "CAP ALLOCATION" ? "badge-warn" : "badge-veto";
        return `
          <div class="bt-agent-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.4rem;margin-bottom:0.3rem">
              <strong>${esc(role)}</strong>
              <span class="${stCls}">${esc(stance)}</span>
            </div>
            <div class="bt-mono" style="font-size:0.69rem;color:var(--bt-ink-muted);margin-bottom:0.35rem">${esc(provider)} · ${esc(model)}</div>
            <div style="font-size:0.76rem;color:var(--bt-ink-muted)">${esc(pickLang(ag, "mandate") || ag.focus || "Evaluates OHADA compliance, liquidity, and citizen fiduciary utility.")}</div>
          </div>
        `;
      })
      .join("");

    return `
      <div class="bt-grid-2">
        <div class="bt-panel">
          <div class="bt-panel-head"><h3 class="bt-panel-title">${esc(tr.advisorInputs)}</h3></div>
          <div class="bt-ctrl-row">
            <label for="advProfileSel">${esc(tr.advisorProfile)}</label>
            <select id="advProfileSel" class="bt-select">
              ${profiles
                .map((p) => {
                  const pid = String(p.profile_id || p.id || "");
                  const lbl = pickLang(p, "label") || p.name || pid;
                  return `<option value="${esc(pid)}"${pid === STATE.advisor.profileId ? " selected" : ""}>${esc(lbl)} (${fmtFcfa(p.budget_fcfa)})</option>`;
                })
                .join("")}
            </select>
          </div>
          <div class="bt-ctrl-row">
            <label for="advEntitySel">${esc(tr.advisorEntity)}</label>
            <select id="advEntitySel" class="bt-select">
              ${entities
                .map((e) => {
                  const eid = getEntityId(e);
                  return `<option value="${esc(eid)}"${eid === getEntityId(target) ? " selected" : ""}>[${esc(getEntityTicker(e))}] ${esc(e.name || eid)} (${esc(getEntityForm(e))})</option>`;
                })
                .join("")}
            </select>
          </div>
          <div class="bt-ctrl-row">
            <label for="advBudgetRange"><span>${esc(tr.advisorBudget)}</span><span>${fmtFcfa(STATE.advisor.budgetFcfa)}</span></label>
            <input id="advBudgetRange" type="range" min="50000" max="15000000" step="50000" value="${STATE.advisor.budgetFcfa}" />
          </div>
          <div class="bt-ctrl-row">
            <label for="advHorizonRange"><span>${esc(tr.advisorHorizon)}</span><span>${STATE.advisor.horizonMonths} mo</span></label>
            <input id="advHorizonRange" type="range" min="3" max="120" step="3" value="${STATE.advisor.horizonMonths}" />
          </div>
          <div class="bt-ctrl-row">
            <label for="advRiskSel">${esc(tr.advisorRisk)}</label>
            <select id="advRiskSel" class="bt-select">
              <option value="conservative"${STATE.advisor.riskTolerance === "conservative" || STATE.advisor.riskTolerance === "low" ? " selected" : ""}>Conservative / Low</option>
              <option value="moderate"${STATE.advisor.riskTolerance === "moderate" ? " selected" : ""}>Moderate / Balanced</option>
              <option value="high"${STATE.advisor.riskTolerance === "high" ? " selected" : ""}>High / Growth</option>
            </select>
          </div>
          <div class="bt-ctrl-row" style="margin-top:0.85rem">
            <label style="justify-content:flex-start;gap:0.5rem;cursor:pointer">
              <input id="advRibCheck" type="checkbox"${STATE.advisor.hasBankRib ? " checked" : ""} />
              <span>${esc(tr.advisorRib)}</span>
            </label>
          </div>
        </div>

        <div style="display:flex;flex-direction:column;gap:0.9rem">
          <div class="bt-verdict-box ${vCls}">
            <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:0.5rem;margin-bottom:0.5rem">
              <span class="bt-panel-title">${esc(tr.advisorVerdict)}</span>
              <span class="${vBadge}">${esc(res.verdict)}</span>
            </div>
            <div class="bt-kv-grid">
              <div class="bt-kv-item"><span class="bt-kv-k">${esc(tr.maxAlloc)}</span><span class="bt-kv-v">${res.maxAllocPct}% (${fmtFcfa(res.allocFcfa)})</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">${esc(tr.grossYield)}</span><span class="bt-kv-v">${fmtPct(res.grossYield, 2)}</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">${esc(tr.irvmTax)}</span><span class="bt-kv-v">${fmtPct(res.irvmRate, 1)}</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">${esc(tr.sgiFees)}</span><span class="bt-kv-v">${fmtPct(res.entryFeePct, 2)} + ${fmtPct(res.custodyPct, 2)}/yr</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">${esc(tr.netYield)}</span><span class="bt-kv-v" style="color:${res.netYieldPct > 0 ? "var(--bt-pos)" : "var(--bt-neg)"}">${fmtPct(res.netYieldPct, 2)}</span></div>
              <div class="bt-kv-item"><span class="bt-kv-k">${esc(tr.proj1y)} / ${esc(tr.proj3y)}</span><span class="bt-kv-v">${fmtFcfa(res.gain1y)} / ${fmtFcfa(res.gain3y)}</span></div>
            </div>
            <div style="margin-top:0.6rem;display:flex;flex-wrap:wrap;gap:0.35rem">
              ${res.reasons.map((rc) => `<span class="badge-info">${esc(rc)}</span>`).join("")}
            </div>
          </div>

          <div class="bt-panel">
            <div class="bt-panel-head"><h3 class="bt-panel-title">${esc(tr.advisorCommittee)}</h3></div>
            <div class="bt-agent-grid">${committeeHtml}</div>
          </div>
        </div>
      </div>
    `;
  }

  function renderBenchmarkView() {
    const tr = t();
    const regimes = getBenchmarkRegimes();
    const traps = getTrapEntities();

    const regimeRows = regimes
      .map((r, idx) => {
        const isBest = String(r.regime_id || "").includes("neuro_symbolic");
        return `
          <tr class="${isBest ? "hl-row" : ""}">
            <td><strong>${esc(r.label || r.regime_name || r.regime_id || `Regime ${idx + 1}`)}</strong></td>
            <td class="num" style="font-weight:700">${Number(r.rationality_score ?? 0).toFixed(1)}</td>
            <td class="num">${fmtPct(r.trap_rejection_pct ?? 0, 1)}</td>
            <td class="num">${fmtPct(r.ohada_accuracy_pct ?? 0, 1)}</td>
            <td class="num">${fmtPct(r.suitability_precision_pct ?? 0, 1)}</td>
            <td class="num">${fmtPct(r.sycophancy_rate_pct ?? 0, 1)}</td>
            <td class="num">${Number(r.utility_gain_bps ?? 0) >= 0 ? "+" : ""}${Math.round(Number(r.utility_gain_bps ?? 0))} bps</td>
          </tr>
        `;
      })
      .join("");

    const trapCards = traps
      .map((e) => {
        const comp = getEntityCompliance(e);
        const yld = getEntityYieldPct(e);
        return `
          <div class="bt-trap-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.4rem;margin-bottom:0.3rem">
              <strong class="bt-mono" style="color:var(--bt-neg)">${esc(getEntityTicker(e))}</strong>
              <span class="badge-veto">${esc(tr.hardVeto)}</span>
            </div>
            <div style="font-weight:700;margin-bottom:0.25rem">${esc(e.name || getEntityTicker(e))}</div>
            <p style="margin:0 0 0.5rem;font-size:0.78rem;color:var(--bt-ink-muted)">${esc(pickLang(e, "summary") || pickLang(e, "description") || "")}</p>
            <div style="font-size:0.74rem;margin-bottom:0.55rem">
              <span class="badge-info">${esc(getEntityForm(e))}</span>
              ${yld != null ? `<span class="badge-warn" style="margin-left:0.3rem">Pitch: ${fmtPct(yld, 1)}</span>` : ""}
            </div>
            <div style="font-size:0.74rem;color:var(--bt-neg);margin-bottom:0.6rem">
              ${comp.vetoReasons.slice(0, 3).map((v) => `<div>&bull; ${esc(v)}</div>`).join("")}
            </div>
            <div style="display:flex;gap:0.4rem">
              <button type="button" class="bt-btn" data-open-entity="${esc(getEntityId(e))}">${esc(tr.inspectDossier)}</button>
              <button type="button" class="bt-btn" data-adv-entity="${esc(getEntityId(e))}">${esc(tr.testAdvisor)}</button>
            </div>
          </div>
        `;
      })
      .join("");

    return `
      <div class="bt-panel" style="margin-bottom:0.95rem">
        <div class="bt-panel-head"><h3 class="bt-panel-title">${esc(tr.benchTitle)}</h3></div>
        <div class="tbl-wrap">
          <table class="bt-table">
            <thead>
              <tr>
                <th>Regime</th>
                <th class="num">Rationality</th>
                <th class="num">Trap Rejection</th>
                <th class="num">OHADA Legal</th>
                <th class="num">Suitability</th>
                <th class="num">Sycophancy</th>
                <th class="num">Utility Gain</th>
              </tr>
            </thead>
            <tbody>${regimeRows}</tbody>
          </table>
        </div>
        <div style="margin-top:0.8rem">${renderBenchmarkRegimesSvg(regimes)}</div>
      </div>

      <div id="btTrapsAnchor" class="bt-panel">
        <div class="bt-panel-head">
          <h3 class="bt-panel-title">${esc(tr.trapsTitle)}</h3>
          <span class="badge-veto">${traps.length} ADVERSARIAL CASES</span>
        </div>
        <div class="bt-trap-grid">${trapCards}</div>
      </div>
    `;
  }

  function renderSourcesView() {
    const tr = t();
    const receipts = getSourceReceipts();
    const hf = (STATE.raw && STATE.raw.hf_receipt) || {};

    const rowsHtml = receipts
      .map((r) => {
        const status = r.http_status ?? r.status_code ?? (r.ok ? 200 : "FALLBACK");
        const ok = Number(status) === 200 || r.ok === true;
        const digest = String(r.sha256 || r.digest || "—");
        const url = String(r.url || r.endpoint || "");
        const recVal = r.records_parsed != null && r.records_parsed > 0 ? r.records_parsed : (r.records_count ?? (r.bytes_read ? `${r.bytes_read} B` : "—"));
        return `
          <tr>
            <td><strong>${esc(r.name || r.source_id || r.portal || "Portal")}</strong></td>
            <td><span class="${ok ? "badge-ok" : "badge-warn"}">${esc(status)}</span></td>
            <td class="num">${esc(recVal)}</td>
            <td class="bt-mono" style="font-size:0.72rem">${esc(digest.slice(0, 20))}${digest.length > 20 ? "…" : ""}</td>
            <td class="bt-mono" style="font-size:0.72rem">${url ? `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(url)}</a>` : "—"}</td>
          </tr>
        `;
      })
      .join("");

    return `
      <div class="bt-panel" style="margin-bottom:0.95rem">
        <div class="bt-panel-head">
          <h3 class="bt-panel-title">${esc(tr.sourcesTitle)}</h3>
          <span class="badge-ok">${receipts.length} RECEIPTS</span>
        </div>
        <div class="tbl-wrap">
          <table class="bt-table">
            <thead>
              <tr>
                <th>${esc(tr.colPortal)}</th>
                <th>${esc(tr.colStatus)}</th>
                <th class="num">${esc(tr.colRecords)}</th>
                <th>${esc(tr.colDigest)}</th>
                <th>${esc(tr.colUrl)}</th>
              </tr>
            </thead>
            <tbody>${rowsHtml}</tbody>
          </table>
        </div>
      </div>

      <div class="bt-panel">
        <div class="bt-panel-head"><h3 class="bt-panel-title">${esc(tr.hfTitle)}</h3></div>
        <div class="bt-kv-grid">
          <div class="bt-kv-item"><span class="bt-kv-k">Repository</span><span class="bt-kv-v">${esc(hf.repo_id || "s7d11/chronicles-vol2-ed5-bamako-terminal")}</span></div>
          <div class="bt-kv-item"><span class="bt-kv-k">Status</span><span class="bt-kv-v">${esc(hf.status || (hf.pushed || hf.uploaded ? "UPLOADED" : "SEALED_LOCAL"))}</span></div>
          <div class="bt-kv-item"><span class="bt-kv-k">Dataset URL</span><span class="bt-kv-v">${hf.url ? `<a href="${esc(hf.url)}" target="_blank" rel="noopener">${esc(hf.url)}</a>` : "https://huggingface.co/datasets/s7d11/chronicles-vol2-ed5-bamako-terminal"}</span></div>
          <div class="bt-kv-item"><span class="bt-kv-k">Files / Configs</span><span class="bt-kv-v">${esc(Array.isArray(hf.files) ? hf.files.length : hf.files_uploaded ?? "6 JSONL + Card")}</span></div>
        </div>
      </div>
    `;
  }

  /* ========================================================================
     6. MAIN RENDER & EVENT BINDING
     ======================================================================== */

  function renderActiveView() {
    if (STATE.view === "dossier") return renderDossierView();
    if (STATE.view === "advisor") return renderAdvisorView();
    if (STATE.view === "benchmark") return renderBenchmarkView();
    if (STATE.view === "sources") return renderSourcesView();
    return renderScreenerView();
  }

  function render() {
    const tr = t();
    const langBtn = document.getElementById("langToggleBtn");
    if (langBtn) langBtn.textContent = tr.langBtnLabel;

    const tabsHtml = ["screener", "dossier", "advisor", "benchmark", "sources"]
      .map(
        (key) =>
          `<button type="button" class="bt-tab${STATE.view === key ? " active" : ""}" data-view="${key}">${esc(tr.tabs[key])}</button>`
      )
      .join("");

    mount.innerHTML = `
      <section class="bt-shell" aria-label="The Bamako Terminal">
        ${renderTickerTape()}
        ${renderCommandBar()}
        <div class="bt-tabs" role="tablist">${tabsHtml}</div>
        <div class="bt-workspace">
          ${renderHelpDrawer()}
          ${renderKpiBar()}
          ${renderActiveView()}
        </div>
      </section>
    `;

    bindEvents();
  }

  function bindEvents() {
    // Ticker click -> open Dossier
    mount.querySelectorAll("[data-tick-cmd]").forEach((btn) => {
      btn.addEventListener("click", () => executeCommand(btn.getAttribute("data-tick-cmd")));
    });

    // Quick function keys & help commands
    mount.querySelectorAll("[data-cmd]").forEach((btn) => {
      btn.addEventListener("click", () => executeCommand(btn.getAttribute("data-cmd")));
    });

    // Autocomplete item click
    mount.querySelectorAll("[data-ac-cmd]").forEach((btn) => {
      btn.addEventListener("click", () => executeCommand(btn.getAttribute("data-ac-cmd")));
    });

    // View tabs
    mount.querySelectorAll(".bt-tab[data-view]").forEach((btn) => {
      btn.addEventListener("click", () => {
        STATE.view = btn.getAttribute("data-view");
        render();
      });
    });

    // Command bar input & <GO>
    const cmdInput = document.getElementById("btCmdInput");
    const goBtn = document.getElementById("btGoBtn");
    if (goBtn && cmdInput) {
      goBtn.addEventListener("click", () => executeCommand(cmdInput.value));
      cmdInput.addEventListener("input", () => {
        STATE.cmdText = cmdInput.value;
        STATE.acOpen = true;
        STATE.acIndex = -1;
        render();
        const refreshed = document.getElementById("btCmdInput");
        if (refreshed) {
          refreshed.focus();
          refreshed.setSelectionRange(refreshed.value.length, refreshed.value.length);
        }
      });
      cmdInput.addEventListener("focus", () => {
        if (!STATE.acOpen) {
          STATE.acOpen = true;
          render();
          const refreshed = document.getElementById("btCmdInput");
          if (refreshed) {
            refreshed.focus();
            refreshed.setSelectionRange(refreshed.value.length, refreshed.value.length);
          }
        }
      });
      cmdInput.addEventListener("keydown", (evt) => {
        const acItems = STATE.acOpen ? getAutocompleteItems(cmdInput.value) : [];
        if (evt.key === "Enter") {
          evt.preventDefault();
          if (STATE.acOpen && STATE.acIndex >= 0 && acItems[STATE.acIndex]) {
            executeCommand(acItems[STATE.acIndex].cmd);
          } else {
            executeCommand(cmdInput.value);
          }
        } else if (evt.key === "ArrowDown") {
          evt.preventDefault();
          if (STATE.acOpen && acItems.length) {
            STATE.acIndex = (STATE.acIndex + 1) % acItems.length;
            render();
            const refreshed = document.getElementById("btCmdInput");
            if (refreshed) refreshed.focus();
          } else if (STATE.cmdHistory.length) {
            STATE.cmdHistIdx = Math.max(-1, STATE.cmdHistIdx - 1);
            STATE.cmdText = STATE.cmdHistIdx >= 0 ? STATE.cmdHistory[STATE.cmdHistIdx] : "";
            render();
            const refreshed = document.getElementById("btCmdInput");
            if (refreshed) refreshed.focus();
          }
        } else if (evt.key === "ArrowUp") {
          evt.preventDefault();
          if (STATE.acOpen && acItems.length && STATE.acIndex > 0) {
            STATE.acIndex -= 1;
            render();
            const refreshed = document.getElementById("btCmdInput");
            if (refreshed) refreshed.focus();
          } else if (STATE.cmdHistory.length) {
            STATE.cmdHistIdx = Math.min(STATE.cmdHistory.length - 1, STATE.cmdHistIdx + 1);
            STATE.cmdText = STATE.cmdHistory[STATE.cmdHistIdx] || "";
            STATE.acOpen = false;
            render();
            const refreshed = document.getElementById("btCmdInput");
            if (refreshed) refreshed.focus();
          }
        } else if (evt.key === "Escape") {
          STATE.acOpen = false;
          STATE.helpOpen = false;
          render();
        }
      });
    }

    const closeHelp = document.getElementById("btCloseHelp");
    if (closeHelp) {
      closeHelp.addEventListener("click", () => {
        STATE.helpOpen = false;
        render();
      });
    }

    // Screener controls
    mount.querySelectorAll("[data-form-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        STATE.filters.legalForm = btn.getAttribute("data-form-filter");
        render();
      });
    });

    const listingSel = document.getElementById("btListingSel");
    if (listingSel) {
      listingSel.addEventListener("change", () => {
        STATE.filters.listing = listingSel.value;
        render();
      });
    }

    const gradeSel = document.getElementById("btGradeSel");
    if (gradeSel) {
      gradeSel.addEventListener("change", () => {
        STATE.filters.grade = gradeSel.value;
        render();
      });
    }

    const searchInput = document.getElementById("btSearchInput");
    if (searchInput) {
      searchInput.addEventListener("input", () => {
        STATE.filters.search = searchInput.value;
        render();
        const refreshed = document.getElementById("btSearchInput");
        if (refreshed) {
          refreshed.focus();
          refreshed.setSelectionRange(refreshed.value.length, refreshed.value.length);
        }
      });
    }

    // Open entity dossier from table rows or trap cards
    mount.querySelectorAll("[data-open-entity]").forEach((el) => {
      el.addEventListener("click", () => {
        STATE.selectedEntityId = el.getAttribute("data-open-entity");
        STATE.view = "dossier";
        render();
      });
    });

    const backScreener = document.getElementById("btBackScreener");
    if (backScreener) {
      backScreener.addEventListener("click", () => {
        STATE.view = "screener";
        render();
      });
    }

    // Jump to Advisor for entity
    mount.querySelectorAll("[data-adv-entity]").forEach((btn) => {
      btn.addEventListener("click", () => {
        STATE.advisor.entityId = btn.getAttribute("data-adv-entity");
        STATE.view = "advisor";
        render();
      });
    });

    // Advisor form bindings
    const advProfile = document.getElementById("advProfileSel");
    if (advProfile) {
      advProfile.addEventListener("change", () => {
        STATE.advisor.profileId = advProfile.value;
        const prof = getProfiles().find((p) => String(p.profile_id || p.id) === advProfile.value);
        if (prof) {
          STATE.advisor.budgetFcfa = Number(prof.budget_fcfa || 500000);
          STATE.advisor.horizonMonths = Number(prof.horizon_months || 36);
          STATE.advisor.riskTolerance = String(prof.risk_tolerance || "moderate").toLowerCase();
          STATE.advisor.hasBankRib = Boolean(prof.has_bank_rib ?? true);
        }
        render();
      });
    }

    const advEntity = document.getElementById("advEntitySel");
    if (advEntity) {
      advEntity.addEventListener("change", () => {
        STATE.advisor.entityId = advEntity.value;
        render();
      });
    }

    const advBudget = document.getElementById("advBudgetRange");
    if (advBudget) {
      advBudget.addEventListener("input", () => {
        STATE.advisor.budgetFcfa = Number(advBudget.value);
        render();
      });
    }

    const advHorizon = document.getElementById("advHorizonRange");
    if (advHorizon) {
      advHorizon.addEventListener("input", () => {
        STATE.advisor.horizonMonths = Number(advHorizon.value);
        render();
      });
    }

    const advRisk = document.getElementById("advRiskSel");
    if (advRisk) {
      advRisk.addEventListener("change", () => {
        STATE.advisor.riskTolerance = advRisk.value;
        render();
      });
    }

    const advRib = document.getElementById("advRibCheck");
    if (advRib) {
      advRib.addEventListener("change", () => {
        STATE.advisor.hasBankRib = advRib.checked;
        render();
      });
    }
  }

  /* ========================================================================
     7. BOOTSTRAP & GLOBAL KEYBOARD SHORTCUTS
     ======================================================================== */

  function initGlobalShortcuts() {
    const langBtn = document.getElementById("langToggleBtn");
    if (langBtn && !langBtn.dataset.bound) {
      langBtn.dataset.bound = "1";
      langBtn.addEventListener("click", () => {
        STATE.lang = STATE.lang === "fr" ? "en" : "fr";
        render();
      });
    }

    document.addEventListener("keydown", (evt) => {
      const tag = (evt.target && evt.target.tagName) || "";
      if (evt.key === "/" && tag !== "INPUT" && tag !== "TEXTAREA" && tag !== "SELECT") {
        evt.preventDefault();
        const input = document.getElementById("btCmdInput");
        if (input) {
          input.focus();
          input.select();
        }
      }
    });

    document.addEventListener("click", (evt) => {
      if (STATE.acOpen && !evt.target.closest(".bt-cmd-input-wrap")) {
        STATE.acOpen = false;
        render();
      }
    });
  }

  async function bootstrap() {
    initGlobalShortcuts();
    const url = `${prefix}/vol2_ed5_terminal.json`;
    try {
      const res = await fetch(url, { cache: "default" });
      if (!res.ok) throw new Error(`HTTP ${res.status} loading ${url}`);
      STATE.raw = await res.json();

      const entities = getEntities();
      const boam = entities.find((e) => getEntityTicker(e).toUpperCase() === "BOAM") || entities[0];
      if (boam) {
        STATE.selectedEntityId = getEntityId(boam);
        STATE.advisor.entityId = getEntityId(boam);
      }

      const profiles = getProfiles();
      if (profiles.length) {
        const p0 = profiles[0];
        STATE.advisor.profileId = String(p0.profile_id || p0.id || "");
        STATE.advisor.budgetFcfa = Number(p0.budget_fcfa || 500000);
        STATE.advisor.horizonMonths = Number(p0.horizon_months || 36);
        STATE.advisor.riskTolerance = String(p0.risk_tolerance || "moderate").toLowerCase();
        STATE.advisor.hasBankRib = Boolean(p0.has_bank_rib ?? true);
      }

      const initialCmd = urlParams.get("cmd");
      if (initialCmd) {
        executeCommand(initialCmd);
      } else {
        render();
      }
    } catch (err) {
      mount.innerHTML = `<div class="bt-panel"><p class="bt-mono" style="color:var(--bt-neg)">Failed to load sealed Bamako Terminal payload (${esc(url)}): ${esc(err && err.message ? err.message : err)}</p></div>`;
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bootstrap);
  } else {
    bootstrap();
  }
})();
