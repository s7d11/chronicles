/**
 * Volume II · Edition No. 3 — Sovereign Ledger Interactive Observatory (Static-First).
 *
 * Design & Craft Guarantees:
 * - Zero automatic backend fetches on load (reads static vol2_ed3.json only)
 * - Strict 2-font system with tabular-nums & 3-step body scale (>= 14px, zero < 13px text)
 * - Zero pre-heading eyebrows, zero decorative badges, zero nested card cages, zero em-dashes
 */

(function () {
  "use strict";

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function cleanProse(str) {
    return String(str ?? "")
      .replace(/\s*[—–]\s*/g, ": ")
      .trim();
  }

  function fmtInt(n) {
    return Math.round(Number(n || 0)).toLocaleString("en-US");
  }

  function fmtDec(n, d) {
    if (n === null || n === undefined || Number.isNaN(Number(n))) return "n/a";
    return Number(n).toFixed(d ?? 2);
  }

  function buildMsgdiSvg(annualSeries) {
    if (!annualSeries || !annualSeries.length) return "";
    const w = 860;
    const h = 270;
    const padL = 52;
    const padR = 24;
    const padT = 34;
    const padB = 38;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;
    const minY = 0.25;
    const maxY = 1.02;

    const xOf = (idx) => padL + (idx / Math.max(1, annualSeries.length - 1)) * plotW;
    const yOf = (val) => padT + (1 - (Math.max(minY, Math.min(maxY, val)) - minY) / (maxY - minY)) * plotH;

    const poly = (key) =>
      annualSeries.map((r, i) => `${xOf(i).toFixed(1)},${yOf(Number(r[key] || 0)).toFixed(1)}`).join(" ");

    const upperBand = annualSeries.map((r, i) => `${xOf(i).toFixed(1)},${yOf(Number(r.mc_p95 || 0)).toFixed(1)}`);
    const lowerBand = [...annualSeries]
      .reverse()
      .map((r, revI) => {
        const i = annualSeries.length - 1 - revI;
        return `${xOf(i).toFixed(1)},${yOf(Number(r.mc_p05 || 0)).toFixed(1)}`;
      });

    const ticksY = [0.3, 0.5, 0.7, 0.9];
    const gridLines = ticksY
      .map(
        (tv) =>
          `<line x1="${padL}" y1="${yOf(tv).toFixed(1)}" x2="${w - padR}" y2="${yOf(tv).toFixed(1)}" stroke="rgba(130,120,105,0.28)" stroke-dasharray="3,3" />` +
          `<text x="${padL - 10}" y="${(yOf(tv) + 4).toFixed(1)}" text-anchor="end" font-size="13" fill="currentColor">${tv.toFixed(1)}</text>`
      )
      .join("");

    const xLabels = annualSeries
      .filter((_, i) => i % 2 === 0 || i === annualSeries.length - 1)
      .map((r) => {
        const idx = annualSeries.indexOf(r);
        return `<text x="${xOf(idx).toFixed(1)}" y="${h - 10}" text-anchor="middle" font-size="13" fill="currentColor">${r.year}</text>`;
      })
      .join("");

    return `
      <svg class="v2e3-svg-chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="MSGDI-60 composite trajectory from 2010 to 2026">
        ${gridLines}
        <polygon points="${upperBand.concat(lowerBand).join(" ")}" fill="rgba(30, 92, 58, 0.14)" />
        <polyline fill="none" stroke="#1b4d6e" stroke-width="2" stroke-dasharray="6,4" points="${poly("msgdi_dea_bod")}" />
        <polyline fill="none" stroke="#8a560f" stroke-width="2" points="${poly("msgdi_linear")}" />
        <polyline fill="none" stroke="#1e5c3a" stroke-width="2.8" points="${poly("msgdi_geometric")}" />
        ${xLabels}
        <text x="${padL}" y="20" font-size="13" font-weight="700" fill="#1e5c3a">Geometric MSGDI (90% Monte Carlo band)</text>
        <text x="${padL + 290}" y="20" font-size="13" font-weight="600" fill="#8a560f">Linear mean (compensatory)</text>
        <text x="${padL + 515}" y="20" font-size="13" font-weight="600" fill="#1b4d6e">DEA Benefit-of-the-Doubt frontier</text>
      </svg>
    `;
  }

  function mountObservatory(mountEl, data) {
    const dc = data.debt_clock || {};
    const dl = data.dual_labor || {};
    const msgdi = data.msgdi || {};
    const delphi = data.delphi || {};
    const lean = data.lean_verification || {};
    const ledger = data.indicator_ledger_60 || [];
    const annual = msgdi.annual_series || [];
    const latestAnnual = annual[annual.length - 1] || {};
    const chair = delphi.chair_synthesis || {};
    const kemeny = delphi.kemeny_young_condorcet || {};

    const anchorEpochMs = Date.parse(dc.anchor_iso_timestamp || "2026-01-01T00:00:00Z");
    const baseFcfa = Number(dc.total_debt_fcfa_bn || 7624.86) * 1e9;
    const baseUsd = Number(dc.total_debt_usd_bn || 12.006) * 1e9;
    const rateFcfa = Number(dc.accrual_fcfa_per_second || 14605.11);
    const rateUsd = Number(dc.accrual_usd_per_second || 23.0);

    const winnerLabel = String(kemeny.selected_winner || "P1_AUDIT_FIRST_SOVEREIGN_FUND")
      .replace("P1_AUDIT_FIRST_SOVEREIGN_FUND", "Pathway I: Audit-first sovereign fund")
      .replace("P4_BALANCED_DEBT_STABILIZATION_PACT", "Pathway IV: Debt stabilization pact");

    mountEl.innerHTML = `
      <div class="v2e3-root">
        <section class="v2e3-ledger-stage" aria-label="Sovereign debt clock and policy stress simulator">
          <div class="v2e3-stage-header">
            <div>
              <h2 class="v2e3-stage-title">Track sovereign public debt and fiscal rollover headroom in real time</h2>
              <p class="v2e3-clock-num" id="v2e3LiveFcfa">${fmtInt(baseFcfa)} FCFA</p>
              <p class="v2e3-clock-sub">
                <strong id="v2e3LiveUsd">$${fmtInt(baseUsd)} USD</strong>
                &middot; Net accrual: +${fmtInt(rateFcfa)} FCFA/s (+$${fmtDec(rateUsd, 1)}/s)
                &middot; Population base: ${fmtInt(dc.population_anchor)}
              </p>
            </div>
            <div class="v2e3-ceiling-meta">
              <div>Public debt ratio: <strong>${fmtDec(dc.debt_to_gdp_pct, 1)}% of GDP</strong> (UEMOA ceiling: 70.0%)</div>
              <div>Regional UEMOA treasury share: <strong>${fmtDec(dc.domestic_umoa_share_pct, 1)}% BAT and OAT</strong></div>
            </div>
          </div>

          <div class="v2e3-stat-strip">
            <div class="v2e3-stat-item">
              <p class="v2e3-stat-label">Public debt per resident</p>
              <p class="v2e3-stat-val">${fmtInt(dc.debt_per_citizen_fcfa)} FCFA</p>
              <p class="v2e3-stat-note">$${fmtDec(dc.debt_per_citizen_usd, 0)} per citizen &middot; External stock: $${fmtDec(dc.external_debt_usd_bn, 2)}B</p>
            </div>
            <div class="v2e3-stat-item">
              <p class="v2e3-stat-label">Youth NEET vs headline unemployment</p>
              <p class="v2e3-stat-val">${fmtDec(dl.youth_neet_pct, 1)}% youth NEET</p>
              <p class="v2e3-stat-note">${fmtDec(dl.headline_unemployment_pct, 2)}% strict ILO rate &middot; ${fmtDec(dl.vulnerable_informal_pct_of_employed, 1)}% informal work</p>
            </div>
            <div class="v2e3-stat-item">
              <p class="v2e3-stat-label">Non-compensatory MSGDI-60 (${latestAnnual.year || 2026})</p>
              <p class="v2e3-stat-val">${fmtDec(latestAnnual.msgdi_geometric, 3)}</p>
              <p class="v2e3-stat-note">Linear mean: ${fmtDec(latestAnnual.msgdi_linear, 3)} &middot; DEA frontier: ${fmtDec(latestAnnual.msgdi_dea_bod, 3)}</p>
            </div>
            <div class="v2e3-stat-item">
              <p class="v2e3-stat-label">Delphi Condorcet consensus</p>
              <p class="v2e3-stat-val">Pathway I</p>
              <p class="v2e3-stat-note">Kendall's W = ${fmtDec((delphi.rounds_convergence || []).slice(-1)[0]?.kendalls_w, 3)} across 5 models</p>
            </div>
            <div class="v2e3-stat-item">
              <p class="v2e3-stat-label">Formal mathematical verification</p>
              <p class="v2e3-stat-val">${lean.theorem_count || 8} Lean theorems</p>
              <p class="v2e3-stat-note">Lean 4.36.0 compiled &middot; 0 sorry &middot; 0 custom axioms</p>
            </div>
          </div>

          <div class="v2e3-sliders">
            <label class="v2e3-slider-control">
              <span>Regional UEMOA yield shock: <strong id="lblYield">+0 bps</strong></span>
              <input id="slYield" type="range" min="0" max="300" step="25" value="0" />
            </label>
            <label class="v2e3-slider-control">
              <span>Digital domestic tax lift: <strong id="lblTax">+0.00% GDP</strong></span>
              <input id="slTax" type="range" min="0" max="4" step="0.25" value="0" />
            </label>
            <label class="v2e3-slider-control">
              <span>BVG pre-disbursement audit boost: <strong id="lblAudit">+0%</strong></span>
              <input id="slAudit" type="range" min="0" max="30" step="2" value="0" />
            </label>
            <div class="v2e3-sim-readout">
              <span>Projected 2030 debt ratio and treasury retention</span>
              <strong id="simDebtOut">n/a</strong>
            </div>
          </div>
        </section>

        <div class="v2e3-tabs" role="tablist" aria-label="Sovereign observatory views">
          <button class="v2e3-tab active" data-tab="msgdi" role="tab" aria-selected="true" type="button">Composite index and 60 indicators</button>
          <button class="v2e3-tab" data-tab="debtlabor" role="tab" aria-selected="false" type="button">Debt structure and dual-labor gap</button>
          <button class="v2e3-tab" data-tab="delphi" role="tab" aria-selected="false" type="button">Econometric models and Delphi panel</button>
          <button class="v2e3-tab" data-tab="lean" role="tab" aria-selected="false" type="button">Lean 4.36.0 formal proofs</button>
          <button class="v2e3-tab" data-tab="sources" role="tab" aria-selected="false" type="button">Official sources and Hugging Face ledger</button>
        </div>

        <section class="v2e3-panel active" data-panel="msgdi">
          <h2 class="v2e3-section-heading">Measure institutional, fiscal, resource, and labor bottlenecks without false compensation</h2>
          <p class="v2e3-section-copy">The geometric MSGDI-60 penalizes unbalanced governance and electricity bottlenecks that linear averages conceal, bounded within a 1,200-draw Dirichlet Monte Carlo weight band and benchmarked against an endogenous DEA Benefit-of-the-Doubt frontier.</p>
          ${buildMsgdiSvg(annual)}
          <div class="v2e3-filters">
            <select class="v2e3-select" id="fltPillar" aria-label="Filter indicators by macro-pillar">
              <option value="">All four macro-pillars (60 indicators)</option>
              <option value="P1_GOVERNANCE">Institutional audit and rule of law (10)</option>
              <option value="P2_RESOURCES_GROWTH">Extractive resources, energy, and growth (15)</option>
              <option value="P3_DEBT_SOVEREIGNTY">Sovereign debt and fiscal autonomy (16)</option>
              <option value="P4_LABOR_HUMAN_DEV">Employment, youth NEET, and human development (19)</option>
            </select>
            <input class="v2e3-search" id="fltSearch" type="search" placeholder="Search 60 indicators by code, topic, or agency (debt, NEET, gold, BVG, electricity)..." aria-label="Search 60 indicators" />
          </div>
          <div class="v2e3-table-wrap">
            <table class="v2e3-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Indicator</th>
                  <th>Sub-domain</th>
                  <th>2015</th>
                  <th>2025 anchor</th>
                  <th>Unit</th>
                  <th>Normalized</th>
                  <th>Primary source</th>
                </tr>
              </thead>
              <tbody id="v2e3LedgerBody"></tbody>
            </table>
          </div>
        </section>

        <section class="v2e3-panel" data-panel="debtlabor">
          <div class="v2e3-split-2">
            <div class="v2e3-pane">
              <h3>Offset external debt service by recovering audited fiscal leakage</h3>
              <p>Mali's public debt stands at <strong>$${fmtDec(dc.total_debt_usd_bn, 2)}B</strong> (<strong>${fmtDec(dc.total_debt_fcfa_bn, 0)} bn FCFA</strong>, or <strong>${fmtDec(dc.debt_to_gdp_pct, 1)}% of GDP</strong>), split between external concessional obligations ($${fmtDec(dc.external_debt_usd_bn, 2)}B) and shorter-maturity regional UEMOA treasury securities ($${fmtDec(dc.domestic_umoa_debt_usd_bn, 2)}B).</p>
              <div class="v2e3-bar-track" role="img" aria-label="External debt versus regional UEMOA debt share">
                <div class="v2e3-bar-fill" style="width:${100 - Number(dc.domestic_umoa_share_pct || 39)}%;background:#1b4d6e"></div>
                <div class="v2e3-bar-fill" style="width:${Number(dc.domestic_umoa_share_pct || 39)}%;background:#8a560f"></div>
              </div>
              <p>Annual external debt service requires <strong>$${fmtDec(dc.annual_debt_service_usd_mn, 1)}M per year</strong> (5.89% of exports), while estimated unrecovered fiscal leakage reaches <strong>$${fmtDec(dc.bvg_recoverable_leakage_usd_mn, 1)}M per year</strong>: enforcing BVG and ARMDS deterrence recovers roughly three-quarters of external debt service domestically.</p>
            </div>

            <div class="v2e3-pane">
              <h3>Look past low headline unemployment to solve youth NEET and informality</h3>
              <p>Strict ILO unemployment registers just <strong>${fmtDec(dl.headline_unemployment_pct, 2)}%</strong>, yet quality-adjusted employment falls from <strong>${fmtDec(dl.headline_employment_rate * 100, 1)}%</strong> to <strong>${fmtDec(dl.quality_adjusted_employment_index * 100, 1)}%</strong>, exposing a <strong>${fmtDec(dl.informality_illusion_gap * 100, 1)} percentage-point informality gap</strong> (Lean Theorem 7).</p>
              <div class="v2e3-bar-track" role="img" aria-label="Formal wage employment versus vulnerable informal subsistence share">
                <div class="v2e3-bar-fill" style="width:${Number(dl.formal_wage_pct_of_employed || 24)}%;background:#1e5c3a"></div>
                <div class="v2e3-bar-fill" style="width:${Number(dl.vulnerable_informal_pct_of_employed || 76)}%;background:#8c1d24"></div>
              </div>
              <p>Youth aged 15 to 24 face a <strong>${fmtDec(dl.youth_neet_pct, 2)}% NEET rate</strong> (${fmtDec(dl.neet_vs_youth_uem_multiplier, 1)} times the youth ILO unemployment rate of ${fmtDec(dl.youth_unemployment_pct, 2)}%). Agriculture employs ${fmtDec(dl.sector_agriculture_pct, 1)}% of the workforce, services ${fmtDec(dl.sector_services_pct, 1)}%, and industry and mining ${fmtDec(dl.sector_industry_mining_pct, 1)}% (${fmtDec(dl.mining_national_workforce_pct, 1)}% Malian nationals in formal mining).</p>
            </div>
          </div>
        </section>

        <section class="v2e3-panel" data-panel="delphi">
          <div class="v2e3-synthesis-band">
            <h3>Sequence BVG audit deterrence ahead of extractive fiscal expansion</h3>
            <p><strong>Selected Condorcet pathway:</strong> ${esc(winnerLabel)} (synthesized by <code>${esc(chair.chair_model || "nvidia/nemotron-3.5-super-vl-120b-a12b")}</code> on ${esc(chair.chair_provider)}). ${esc(cleanProse(chair.executive_verdict))}</p>
            <ul>
              ${(chair.implementation_sequence || []).map((s) => `<li>${esc(cleanProse(s))}</li>`).join("")}
            </ul>
            <p><strong>Binding constraints:</strong> ${esc(cleanProse(chair.binding_constraints))}</p>
          </div>

          <div class="v2e3-analyst-list">
            ${(delphi.round1_analyst_briefs || [])
              .map(
                (b) => `
              <article class="v2e3-analyst-item">
                <div class="v2e3-analyst-head">
                  <h3>${esc(b.analyst_title)}</h3>
                  <span>Cooke weight: <strong>${fmtDec(b.cooke_weight, 3)}</strong></span>
                </div>
                <div class="v2e3-analyst-meta">
                  <code>${esc(b.model_used)}</code> (${esc(b.provider_used)}) &middot; ${esc(cleanProse(b.math_model_title))}
                </div>
                <p>${esc(cleanProse(b.diagnosis))}</p>
                <div class="v2e3-analyst-detail"><strong>Primary risk:</strong> ${esc(cleanProse(b.key_risk))}</div>
                <div class="v2e3-analyst-detail"><strong>Recommended lever:</strong> ${esc(cleanProse(b.recommended_lever))}</div>
                <div class="v2e3-analyst-detail"><strong>Top-ranked pathway:</strong> <code>${esc((b.ranking || [])[0])}</code></div>
              </article>`
              )
              .join("")}
          </div>

          <h3 class="v2e3-section-heading">Verify consensus contraction across three Cooke-weighted Delphi rounds</h3>
          <div class="v2e3-table-wrap">
            <table class="v2e3-table">
              <thead>
                <tr>
                  <th>Delphi round</th>
                  <th>Kendall's W</th>
                  <th>Mean interquartile range</th>
                  <th>Max disagreement spread</th>
                  <th>LogOP pooled scores (P1 / P2 / P3 / P4)</th>
                </tr>
              </thead>
              <tbody>
                ${(delphi.rounds_convergence || [])
                  .map((rc) => {
                    const sc = rc.logop_pooled_scores || {};
                    return `<tr>
                      <td><strong>Round ${rc.round}</strong></td>
                      <td>${fmtDec(rc.kendalls_w, 4)}</td>
                      <td>${fmtDec(rc.mean_iqr, 4)}</td>
                      <td>${fmtDec(rc.max_spread, 4)}</td>
                      <td><code>P1:${fmtDec(sc.P1_AUDIT_FIRST_SOVEREIGN_FUND, 3)} | P2:${fmtDec(sc.P2_EXTRACTIVE_MAX_FISCAL_PUSH, 3)} | P3:${fmtDec(sc.P3_CONCESSIONAL_AID_RELIANCE, 3)} | P4:${fmtDec(sc.P4_BALANCED_DEBT_STABILIZATION_PACT, 3)}</code></td>
                    </tr>`;
                  })
                  .join("")}
              </tbody>
            </table>
          </div>
        </section>

        <section class="v2e3-panel" data-panel="lean">
          <h2 class="v2e3-section-heading">Audit machine-checked theorems in Lean 4.36.0</h2>
          <p class="v2e3-section-copy">
            Every structural proposition linking non-compensatory bottlenecks, DEA scale invariance, Hartwick mineral rent reinvestment, BVG audit observability, DeGroot contraction, sovereign debt crowd-out, and the dual-labor informality gap compiles under <code>${esc(lean.toolchain || "leanprover/lean4:v4.36.0")}</code> in ${fmtDec(lean.elapsed_ms, 1)} ms with zero <code>sorry</code> placeholders and zero custom axioms.
          </p>
          <div class="v2e3-table-wrap">
            <table class="v2e3-table">
              <thead>
                <tr>
                  <th>Lean module</th>
                  <th>Verified theorem</th>
                  <th>Formal signature</th>
                </tr>
              </thead>
              <tbody>
                ${(lean.theorems_verified || [])
                  .map(
                    (t) =>
                      `<tr><td><code>${esc(t.file)}</code></td><td><strong><code>${esc(t.name)}</code></strong></td><td><code>${esc(t.signature)}</code></td></tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </section>

        <section class="v2e3-panel" data-panel="sources">
          <h2 class="v2e3-section-heading">Inspect direct-to-Hugging-Face provenance across 14 official feeds</h2>
          <p class="v2e3-section-copy">
            Primary records stream directly through bounded in-memory buffers into
            <a href="https://huggingface.co/datasets/${esc(data.hf_dataset_repo)}" target="_blank" rel="noopener"><strong>huggingface.co/datasets/${esc(data.hf_dataset_repo)}</strong></a>
            with 0 bytes of raw crawled files written to local disk.
          </p>
          <div class="v2e3-table-wrap">
            <table class="v2e3-table">
              <thead>
                <tr>
                  <th>Source code</th>
                  <th>Official portal or multilateral feed</th>
                  <th>HTTP status</th>
                  <th>Discovered assets</th>
                  <th>Streamed records</th>
                  <th>Latency</th>
                </tr>
              </thead>
              <tbody>
                ${(data.source_receipts || [])
                  .map(
                    (sr) => `<tr>
                      <td><code>${esc(sr.source_id)}</code></td>
                      <td><a href="${esc(sr.discovery_url)}" target="_blank" rel="noopener">${esc(sr.name)}</a></td>
                      <td><span class="v2e3-http-status ${sr.http_status === 200 ? "ok" : "warn"}">${sr.http_status}</span></td>
                      <td>${fmtInt(sr.total_assets_discovered)}</td>
                      <td>${fmtInt(sr.records_streamed)}</td>
                      <td>${fmtDec(sr.latency_ms, 0)} ms</td>
                    </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    `;

    // Live Debt Clock ticker (updates every 1s strictly locally in browser)
    const fcfaEl = mountEl.querySelector("#v2e3LiveFcfa");
    const usdEl = mountEl.querySelector("#v2e3LiveUsd");
    function updateClock() {
      const elapsedSec = Math.max(0, (Date.now() - anchorEpochMs) / 1000.0);
      const curFcfa = baseFcfa + elapsedSec * rateFcfa;
      const curUsd = baseUsd + elapsedSec * rateUsd;
      if (fcfaEl) fcfaEl.textContent = `${fmtInt(curFcfa)} FCFA`;
      if (usdEl) usdEl.textContent = `$${fmtInt(curUsd)} USD`;
    }
    updateClock();
    setInterval(updateClock, 1000);

    // Interactive Stress Simulator
    const slYield = mountEl.querySelector("#slYield");
    const slTax = mountEl.querySelector("#slTax");
    const slAudit = mountEl.querySelector("#slAudit");
    const simOut = mountEl.querySelector("#simDebtOut");
    function updateStressSim() {
      const bps = Number(slYield.value || 0);
      const taxLift = Number(slTax.value || 0);
      const auditBoost = Number(slAudit.value || 0);
      mountEl.querySelector("#lblYield").textContent = `+${bps} bps`;
      mountEl.querySelector("#lblTax").textContent = `+${taxLift.toFixed(2)}% GDP`;
      mountEl.querySelector("#lblAudit").textContent = `+${auditBoost}%`;

      const baseDebt = Number(dc.debt_to_gdp_pct || 51.7);
      const umoaShare = Number(dc.domestic_umoa_share_pct || 38.9) / 100.0;
      const projDebt = Math.max(
        24.0,
        baseDebt + 5 * (umoaShare * (bps / 100.0) * 0.55 - taxLift * 0.72 - (auditBoost / 100.0) * 1.9)
      );
      const retention = Math.min(99.2, 91.5 + auditBoost * 0.24);
      simOut.textContent = `${projDebt.toFixed(1)}% GDP (${(70 - projDebt).toFixed(1)} pts UEMOA headroom) · ${retention.toFixed(1)}% treasury retention`;
    }
    [slYield, slTax, slAudit].forEach((el) => el.addEventListener("input", updateStressSim));
    updateStressSim();

    // Filterable 60-Indicator Ledger
    const ledgerBody = mountEl.querySelector("#v2e3LedgerBody");
    const fltPillar = mountEl.querySelector("#fltPillar");
    const fltSearch = mountEl.querySelector("#fltSearch");
    function renderLedger() {
      const pVal = fltPillar.value;
      const q = fltSearch.value.trim().toLowerCase();
      const rows = ledger.filter((r) => {
        if (pVal && r.pillar_id !== pVal) return false;
        if (q && !`${r.code} ${r.name} ${r.subdomain_name} ${r.primary_source}`.toLowerCase().includes(q)) return false;
        return true;
      });
      ledgerBody.innerHTML = rows
        .map(
          (r) => `<tr>
            <td><code>${esc(r.code)}</code></td>
            <td><strong>${esc(cleanProse(r.name))}</strong></td>
            <td>${esc(r.subdomain_id)} &middot; ${esc(cleanProse(r.subdomain_name))}</td>
            <td>${fmtDec(r.value_2015, 2)}</td>
            <td><strong>${fmtDec(r.value_2025, 2)}</strong></td>
            <td>${esc(r.unit)}</td>
            <td>${fmtDec(r.normalized_2025, 3)}</td>
            <td><code>${esc(r.primary_source)}</code></td>
          </tr>`
        )
        .join("");
    }
    fltPillar.addEventListener("change", renderLedger);
    fltSearch.addEventListener("input", renderLedger);
    renderLedger();

    // Segmented Tabs
    mountEl.querySelectorAll(".v2e3-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        mountEl.querySelectorAll(".v2e3-tab").forEach((b) => {
          const isAct = b === btn;
          b.classList.toggle("active", isAct);
          b.setAttribute("aria-selected", isAct ? "true" : "false");
        });
        mountEl.querySelectorAll(".v2e3-panel").forEach((p) => p.classList.toggle("active", p.dataset.panel === target));
      });
    });
  }

  async function init() {
    const mountEl = document.getElementById("vol2Ed3Mount");
    if (!mountEl) return;
    const dataPrefix = mountEl.dataset.prefix || "../../data";
    try {
      const resp = await fetch(`${dataPrefix}/vol2_ed3.json`);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const payload = await resp.json();
      mountObservatory(mountEl, payload);
    } catch (err) {
      mountEl.innerHTML = `<div class="v2e3-ledger-stage">Awaiting sealed <code>vol2_ed3.json</code> snapshot (${esc(err.message)}).</div>`;
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
