/**
 * Edition No. 5 Interactive Bolmo Byte-Level vs. Subword Observatory.
 * - Strictly Light Newsprint by default (honoring Evening Edition via CSS vars)
 * - Static-First on GitHub Pages (loads ../../data/edition5.json with zero Cloud Run calls)
 * - Scoped strictly to the 5 locked Edition No. 5 models:
 *   allenai/Bolmo-1B (dolma2), Gemma-4, GLM-5.3-Flash, Qwen3.8-27B, Nemotron-3-Ultra-550B
 */

(function () {
  "use strict";

  const esc = (s) => (window.Chronicle ? window.Chronicle.esc(s) : String(s ?? ""));

  const ALL_14_LANGS = [
    "bam", "bmq", "boz", "dtm", "ful", "hsy", "mku",
    "mlq", "myk", "seq", "ses", "snk", "taq", "bbo",
  ];

  const LOCKED_PEERS = [
    { key: "gemma_4", label: "google/gemma-4-31b-it (SentencePiece 262k)" },
    { key: "glm_5_3_flash", label: "zai-org/GLM-5.3-Flash" },
    { key: "qwen3_8_27b", label: "Qwen/Qwen3.8-27B (BPE 248k)" },
    { key: "nemotron_3_ultra", label: "nvidia/NVIDIA-Nemotron-3-Ultra-550B" },
    { key: "dolma2", label: "allenai/Bolmo-1B (dolma2-tokenizer 100k)" },
  ];

  const NFC_PRESETS = [
    { label: "taq (dăɣ)", text: "dăɣ-ăddunya-ta-dăɣ" },
    { label: "bam (bɛ̀ɛ̀)", text: "bɛ̀ɛ̀ bɛ se ka taama" },
    { label: "ful (suɓaaɓe)", text: "suɓaaɓe ɓe ngoni e jaŋde" },
    { label: "hsy (VAṢL)", text: "VAṢL ⁿꜜ" },
  ];

  function toUtf8Bytes(text) {
    return Array.from(new TextEncoder().encode(String(text || "")));
  }

  function countCombiningMarks(text) {
    let count = 0;
    for (const ch of String(text || "")) {
      if (/[\u0300-\u036f]/.test(ch)) count += 1;
    }
    return count;
  }

  function formatBytesHex(bytes) {
    return bytes.map((b) => b.toString(16).padStart(2, "0").toUpperCase()).join(" ");
  }

  function fmtPct(val, digits = 1) {
    if (val == null || Number.isNaN(Number(val))) return "-";
    return `${Number(val).toFixed(digits)}%`;
  }

  function fmtRatePct(rate, digits = 1) {
    if (rate == null || Number.isNaN(Number(rate))) return "-";
    const num = Number(rate);
    const pct = num <= 1.0 ? num * 100 : num;
    return `${pct.toFixed(digits)}%`;
  }

  function fmtNum(val, digits = 2) {
    if (val == null || Number.isNaN(Number(val))) return "-";
    return Number(val).toFixed(digits);
  }

  function verdictClass(status) {
    const s = String(status || "").toLowerCase();
    if (s === "go") return "go";
    if (s === "conditional") return "conditional";
    if (s === "no-go") return "no-go";
    return "";
  }

  class BolmoObservatory {
    constructor(mountEl) {
      this.mount = mountEl;
      this.prefix = (mountEl.dataset.prefix || "../../data").replace(/\/$/, "");
      this.isFullscreen = mountEl.dataset.fullscreen === "1";
      this.data = null;
      this.selectedLang = "bam";
      this.selectedPeer = "gemma_4";
      this.selectedSentenceIdx = 0;
      this.patchRegime = "c66";
      this.targetCompression = 4.4;
      this.showAllBytes = false;
      this.stressInput = "dăɣ-ăddunya-ta-dăɣ · bɛ̀ɛ̀ · suɓaaɓe · VAṢL";
      this._renderShell();
      this._load();
    }

    _getPeerRegimeKey() {
      return this.selectedPeer === "dolma2" ? "bolmo_stage1" : this.selectedPeer;
    }

    _renderShell() {
      const extraFullscreenPanels = this.isFullscreen
        ? `
          <div class="ed5-panel">
            <h4>
              <span>14-Language Empirical Verdict Matrix (Click Row to Focus)</span>
              <span class="tag sebeni">Go / Conditional / No-Go</span>
            </h4>
            <div class="table-wrap" style="margin-bottom:0">
              <table>
                <thead>
                  <tr>
                    <th>Code &amp; Language</th>
                    <th>Regime</th>
                    <th class="num">Bytes/Char</th>
                    <th class="num">Bytes/Word</th>
                    <th class="num">Subword Fert</th>
                    <th class="num">Stage-2 B/Patch</th>
                    <th class="num">DabaX Bound F1</th>
                    <th class="num">Shatter %</th>
                    <th class="num">Diac Pen.</th>
                    <th>Verdict</th>
                  </tr>
                </thead>
                <tbody id="ed5VerdictTableBody">
                  <tr><td colspan="10">Loading 14-language empirical verdict matrix...</td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <div class="ed5-panel">
            <h4>
              <span>Analytical Embedding &amp; LM-Head Budget Ledger</span>
              <span class="tag api">bf16 / fp32 Closed-Form</span>
            </h4>
            <div class="table-wrap" style="margin-bottom:0">
              <table>
                <thead>
                  <tr>
                    <th>Architecture / Regime</th>
                    <th>Scale &amp; <code>d_model</code></th>
                    <th class="num"><code>V_in</code> / <code>V_head</code></th>
                    <th class="num">Input Params</th>
                    <th class="num">LM-Head Params</th>
                    <th class="num">Total (bf16 MB)</th>
                    <th class="num">Total (fp32 MB)</th>
                    <th class="num">Head Savings</th>
                  </tr>
                </thead>
                <tbody id="ed5BudgetTableBody">
                  <tr><td colspan="8">Loading analytical budgets...</td></tr>
                </tbody>
              </table>
            </div>
          </div>
        `
        : "";

      this.mount.innerHTML = `
        <div class="ed5-ribbon" id="ed5Ribbon">
          <strong>14 CODES (MALI13 + BBO OOD):</strong>
          <span style="color:var(--ink-soft)">Loading static telemetry from <code>edition5.json</code>...</span>
        </div>

        <div class="ed5-toolbar">
          <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center">
            <label>Language <select id="ed5LangSel"></select></label>
            <label>Sample <select id="ed5SampleSel"></select></label>
            <label>Subword Peer
              <select id="ed5ModelSel">
                ${LOCKED_PEERS.map((m) => `<option value="${esc(m.key)}">${esc(m.label)}</option>`).join("")}
              </select>
            </label>
          </div>
          <div style="font-family:var(--mono);font-size:0.78rem;color:var(--ink-muted)" id="ed5CorpusStamp">
            Static-first JSON replay &bull; 0 remote requests
          </div>
        </div>

        <div id="ed5StatusBanner"></div>
        <div class="ed5-kpi-grid" id="ed5Kpis"></div>

        <div class="ed5-split">
          <div class="ed5-panel">
            <h4>
              <span>(a) Byte-vs-SentencePiece-vs-Morpheme Alignment Microscope</span>
              <span id="ed5LangTag" class="tag sebeni">BAM</span>
            </h4>
            <div id="ed5MicroscopeBody">
              <p style="color:var(--ink-muted);font-size:0.875rem">Awaiting <code>edition5.json</code> alignment samples...</p>
            </div>
          </div>

          <div class="ed5-panel">
            <h4>
              <span>(b) Embedding Footprint, Trie Utilization &amp; Context Slider</span>
              <span class="tag api">2.2&ndash;7.0 B/patch</span>
            </h4>
            <div class="ed5-slider-wrap">
              <div class="ed5-slider-row">
                <label for="ed5CompSlider"><strong>Target Compression (C):</strong></label>
                <input id="ed5CompSlider" type="range" min="2.2" max="7.0" step="0.1" value="4.4" />
                <span id="ed5CompVal" style="font-family:var(--mono);font-weight:700">4.4 B/patch</span>
              </div>
              <div class="ed5-context-grid" id="ed5ContextStats"></div>
            </div>
            <div id="ed5TrieMeters"></div>
          </div>
        </div>

        <div class="ed5-panel">
          <h4>
            <span>(c) NFC vs. NFD Diacritic Stress Inspector</span>
            <span class="tag slm">UTF-8 + Combining Marks</span>
          </h4>
          <div id="ed5CorpusNfcBox"></div>
          <div class="ed5-toolbar" style="margin-bottom:8px;margin-top:8px">
            <label style="flex:1;display:flex;gap:8px;align-items:center">
              <span>Live Probe</span>
              <input id="ed5NfcInput" type="text" value="${esc(this.stressInput)}" style="flex:1;min-width:220px" />
            </label>
            <div style="display:flex;flex-wrap:wrap;gap:4px">
              ${NFC_PRESETS.map((p, idx) => `<button type="button" class="ed5-preset-btn" data-idx="${idx}">${esc(p.label)}</button>`).join("")}
            </div>
          </div>
          <div id="ed5NfcBody"></div>
        </div>

        ${extraFullscreenPanels}
      `;

      const langSel = this.mount.querySelector("#ed5LangSel");
      if (langSel) {
        langSel.innerHTML = ALL_14_LANGS.map((l) => `<option value="${l}">${l.toUpperCase()}</option>`).join("");
        langSel.value = this.selectedLang;
        langSel.addEventListener("change", () => {
          this.selectedLang = langSel.value;
          this.selectedSentenceIdx = 0;
          this.showAllBytes = false;
          this.renderAll();
        });
      }

      const sampleSel = this.mount.querySelector("#ed5SampleSel");
      if (sampleSel) {
        sampleSel.addEventListener("change", () => {
          this.selectedSentenceIdx = Number(sampleSel.value) || 0;
          this.showAllBytes = false;
          this.renderMicroscope();
        });
      }

      const modelSel = this.mount.querySelector("#ed5ModelSel");
      if (modelSel) {
        modelSel.value = this.selectedPeer;
        modelSel.addEventListener("change", () => {
          this.selectedPeer = modelSel.value;
          this.renderAll();
        });
      }

      const slider = this.mount.querySelector("#ed5CompSlider");
      if (slider) {
        slider.addEventListener("input", () => {
          this.targetCompression = Number(slider.value) || 4.4;
          this.renderSliderAndTrie();
        });
      }

      const nfcInput = this.mount.querySelector("#ed5NfcInput");
      if (nfcInput) {
        nfcInput.addEventListener("input", () => {
          this.stressInput = nfcInput.value;
          this.renderNfcInspector();
        });
      }

      this.mount.querySelectorAll(".ed5-preset-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const preset = NFC_PRESETS[Number(btn.dataset.idx)];
          if (!preset) return;
          this.stressInput = preset.text;
          if (nfcInput) nfcInput.value = preset.text;
          this.renderNfcInspector();
        });
      });
    }

    async _load() {
      const url = `${this.prefix}/edition5.json`;
      try {
        const res = await fetch(url, { cache: "no-store" });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const payload = await res.json();
        this.data = payload && typeof payload === "object" ? payload : null;
        const stamp = this.mount.querySelector("#ed5CorpusStamp");
        if (stamp && this.data && this.data.generated_at) {
          stamp.textContent = `Static JSON (${this.data.generated_at}) • 0 remote requests`;
        }
      } catch (err) {
        this.data = null;
        const banner = this.mount.querySelector("#ed5StatusBanner");
        if (banner) {
          banner.innerHTML = `
            <div class="ed5-empty-banner">
              <strong>Awaiting Static Dataset (<code>${esc(url)}</code>):</strong>
              ${esc(err.message)}. Interactive NFC/NFD Diacritic Inspector and Effective-Context Slider remain live below while corpus aggregation completes.
            </div>
          `;
        }
      }
      this.renderAll();
    }

    renderAll() {
      this.renderRibbon();
      this.renderKpis();
      this.renderMicroscope();
      this.renderSliderAndTrie();
      this.renderNfcInspector();
      this.renderBroadsheetTables();
    }

    renderRibbon() {
      const ribbon = this.mount.querySelector("#ed5Ribbon");
      if (!ribbon) return;
      const langsObj = (this.data && this.data.languages) || {};
      const pills = ALL_14_LANGS.map((code) => {
        const entry = langsObj[code] || {};
        const verdict = verdictClass(entry.verdict && entry.verdict.status);
        const vCls = verdict ? `verdict-${verdict}` : "";
        const oodCls = entry.is_ood || code === "bbo" ? "ood" : "";
        const selCls = code === this.selectedLang ? "selected" : "";
        return `<button type="button" class="ed5-lang-pill ${vCls} ${oodCls} ${selCls}" data-lang="${code}">${code.toUpperCase()}${entry.verdict && entry.verdict.status ? ` · ${esc(entry.verdict.status)}` : ""}</button>`;
      }).join("");
      ribbon.innerHTML = `<strong>14 CODES (MALI13 + BBO OOD):</strong> ${pills}`;
      ribbon.querySelectorAll(".ed5-lang-pill").forEach((btn) => {
        btn.addEventListener("click", () => {
          this.selectedLang = btn.dataset.lang;
          this.selectedSentenceIdx = 0;
          this.showAllBytes = false;
          const sel = this.mount.querySelector("#ed5LangSel");
          if (sel) sel.value = this.selectedLang;
          this.renderAll();
        });
      });
    }

    renderKpis() {
      const box = this.mount.querySelector("#ed5Kpis");
      if (!box) return;
      const totals = (this.data && this.data.corpus_totals) || {};
      const d300 = totals.dataset_300 || {};
      const raw = totals.raw_corpora || {};
      const devMini = totals.dev_mini || {};
      const anchor = totals.prior_bpb_anchor || {};
      const langsObj = (this.data && this.data.languages) || {};
      const langData = langsObj[this.selectedLang] || {};
      const regimes = langData.regimes || {};
      const peerKey = this._getPeerRegimeKey();
      const peerRegime = regimes[peerKey] || regimes.gemma_4 || {};
      const s2c66 = regimes.bolmo_stage2_c66 || {};
      const vmCounts = (this.data && this.data.verdict_matrix && this.data.verdict_matrix.counts) || {};
      const vStatus = (langData.verdict && langData.verdict.status) || "Pending";

      box.innerHTML = `
        <div class="ed5-kpi good">
          <div class="k">Corpus &amp; BPB Anchor</div>
          <div class="v">${d300.total_rows != null ? Number(d300.total_rows).toLocaleString() : "4,200"} rows</div>
          <div class="s">${raw.total_lines != null ? Number(raw.total_lines).toLocaleString() + " raw lines" : "14 codes"} &bull; Anchor BPB ${anchor.bpb != null ? fmtNum(anchor.bpb, 4) : "3.3373"}</div>
        </div>
        <div class="ed5-kpi">
          <div class="k">${esc(this.selectedLang.toUpperCase())}${langData.name ? ` (${esc(langData.name)})` : ""}</div>
          <div class="v">${langData.bytes_per_word != null ? fmtNum(langData.bytes_per_word, 2) + " B/w" : "Awaiting JSON"}</div>
          <div class="s">${langData.bytes_per_char != null ? fmtNum(langData.bytes_per_char, 3) + " B/ch" : "UTF-8 expansion"} &bull; Diac ${fmtPct(langData.diacritic_word_pct, 1)}</div>
        </div>
        <div class="ed5-kpi warn">
          <div class="k">Peer Fert vs. Stage-2 (C=6.6)</div>
          <div class="v">${peerRegime.tokens_per_word != null ? fmtNum(peerRegime.tokens_per_word, 2) + " tok/w" : "-"} &rarr; ${s2c66.bytes_per_patch != null ? fmtNum(s2c66.bytes_per_patch, 2) + " B/p" : "-"}</div>
          <div class="s">Shatter ${fmtPct(peerRegime.shatter_pct, 2)} &bull; Stage-2 F1 ${fmtNum(s2c66.boundary_f1, 2)}</div>
        </div>
        <div class="ed5-kpi ${verdictClass(vStatus) === "go" ? "good" : verdictClass(vStatus) === "no-go" ? "bad" : "warn"}">
          <div class="k">Verdict (${esc(this.selectedLang.toUpperCase())}: ${esc(vStatus)})</div>
          <div class="v">Go ${vmCounts.Go ?? "-"} / Cond ${vmCounts.Conditional ?? "-"} / No ${vmCounts["No-Go"] ?? "-"}</div>
          <div class="s">${devMini.flagged_rows != null ? devMini.flagged_rows + " noisy dev-mini rows flagged" : "520-class byte LM head"}</div>
        </div>
      `;
    }

    renderMicroscope() {
      const body = this.mount.querySelector("#ed5MicroscopeBody");
      const tag = this.mount.querySelector("#ed5LangTag");
      if (tag) tag.textContent = this.selectedLang.toUpperCase();
      if (!body) return;

      const allAlign = Array.isArray(this.data && this.data.alignments) ? this.data.alignments : [];
      const alignments = allAlign.filter((a) => !a.lang || a.lang === this.selectedLang);
      const sampleSel = this.mount.querySelector("#ed5SampleSel");
      if (sampleSel) {
        sampleSel.innerHTML = alignments.length
          ? alignments.map((a, idx) => `<option value="${idx}">${esc(a.id || `Sample ${idx + 1}`)}</option>`).join("")
          : `<option value="0">Awaiting edition5.json</option>`;
        sampleSel.value = String(Math.min(this.selectedSentenceIdx, Math.max(0, alignments.length - 1)));
      }

      if (!alignments.length) {
        body.innerHTML = `<div class="ed5-sentence-box">Awaiting <code>edition5.json</code> alignments for <code>${esc(this.selectedLang)}</code>.</div>`;
        return;
      }

      const item = alignments[Math.min(this.selectedSentenceIdx, alignments.length - 1)];
      const byteRows = Array.isArray(item.bolmo_byte_ids) ? item.bolmo_byte_ids : [];
      const byteLimit = this.showAllBytes ? byteRows.length : 84;
      const shownBytes = byteRows.slice(0, byteLimit);

      const cutsMap = item.subword_cuts || {};
      const cutKey = cutsMap[this.selectedPeer]
        ? this.selectedPeer
        : Object.keys(cutsMap)[0] || "gemma_4";
      const subwordCuts = Array.isArray(cutsMap[cutKey]) ? cutsMap[cutKey] : [];
      const s1Patches = Array.isArray(item.bolmo_stage1_patches) ? item.bolmo_stage1_patches : [];
      const s2Patches44 = Array.isArray(item.bolmo_stage2_c44_patches) ? item.bolmo_stage2_c44_patches : [];
      const s2Patches66 = Array.isArray(item.bolmo_stage2_c66_patches) ? item.bolmo_stage2_c66_patches : [];
      const activePatches = this.patchRegime === "stage1"
        ? s1Patches
        : this.patchRegime === "c44"
          ? (s2Patches44.length ? s2Patches44 : s1Patches)
          : (s2Patches66.length ? s2Patches66 : s2Patches44.length ? s2Patches44 : s1Patches);
      const morphs = Array.isArray(item.dabax_morphemes) ? item.dabax_morphemes : [];
      const shatteredCount = subwordCuts.filter((c) => c.shattered).length;
      const langData = (this.data && this.data.languages && this.data.languages[this.selectedLang]) || {};
      const verdictObj = langData.verdict || null;

      body.innerHTML = `
        <div class="ed5-sentence-box">
          <div style="font-family:var(--sans);font-size:0.75rem;color:var(--ink-soft);margin-bottom:4px">
            <code>${esc(item.id || "")}</code> &bull; ${esc(item.source || "corpus")} &bull; ${item.utf8_bytes ?? "-"} UTF-8 B / ${item.n_chars ?? "-"} chars / ${item.n_words ?? "-"} words
          </div>
          <strong>${esc(item.text || "")}</strong>
        </div>

        ${verdictObj ? `
          <div class="flow-card ${verdictClass(verdictObj.status) === "go" ? "good" : "note"}" style="margin-bottom:10px;font-size:0.8125rem">
            <span class="ed5-verdict-badge ${verdictClass(verdictObj.status)}">${esc(verdictObj.status)}</span>
            <strong>Recommended: ${esc(verdictObj.recommended_regime || "-")}</strong> &mdash; ${esc(verdictObj.rationale || "")}
          </div>
        ` : ""}

        <div class="ed5-track-block">
          <div class="ed5-track-label">
            <span>1. Bolmo 520-ID Byte+Boundary Stream (${byteRows.length} bytes)</span>
            <span>Red border = Stage-1 boundary end (<code>id &ge; 264</code>)</span>
          </div>
          <div class="ed5-chip-row">
            ${shownBytes.map((b) => {
              const cls = [
                "ed5-chip",
                b.stage1_is_end ? "byte-end" : "",
                (b.trie_match_len || 0) > 1 ? "multibyte" : "",
              ].filter(Boolean).join(" ");
              const chLbl = b.char === " " ? "␠" : (b.char || "·");
              return `<span class="${cls}" title="byte #${b.byte_idx}: 0x${esc(b.byte_hex)} | id=${b.stage1_id} | trie=${b.trie_match_len ?? 1}B"><span>${esc(chLbl)}</span><span class="sub">${b.stage1_id}·0x${esc(b.byte_hex)}</span></span>`;
            }).join("")}
            ${byteRows.length > byteLimit ? `<button type="button" id="ed5ShowAllBytesBtn">+${byteRows.length - byteLimit} more bytes</button>` : ""}
          </div>
        </div>

        <div class="ed5-track-block">
          <div class="ed5-track-label">
            <span>2. Subword Tokenizer Cuts (<code>${esc(cutKey)}</code>: ${subwordCuts.length} tokens)</span>
            <span>${shatteredCount ? `<strong style="color:var(--crimson)">${shatteredCount} shattered (\\ufffd)</strong>` : "0 shattered"}</span>
          </div>
          <div class="ed5-chip-row">
            ${subwordCuts.map((c) => `
              <span class="ed5-chip ${c.shattered ? "shatter" : ""}" title="bytes [${c.byte_start}..${c.byte_end}) id=${c.id}">
                <span>${esc(c.token)}</span>
                <span class="sub">${c.byte_len}B${c.shattered ? " · shatter" : ""}</span>
              </span>
            `).join("")}
          </div>
        </div>

        <div class="ed5-track-block">
          <div class="ed5-track-label">
            <span>3. Bolmo Patching: Stage-1 (<code>${s1Patches.length}p</code>) &bull; Stage-2 C=4.4 (<code>${s2Patches44.length}p</code>) &bull; Stage-2 C=6.6 (<code>${s2Patches66.length}p</code>)</span>
            <span class="btn-group">
              <button type="button" class="ed5-patch-btn ${this.patchRegime === "stage1" ? "active" : ""}" data-patch="stage1">Stage-1</button>
              <button type="button" class="ed5-patch-btn ${this.patchRegime === "c44" ? "active" : ""}" data-patch="c44">C=4.4</button>
              <button type="button" class="ed5-patch-btn ${this.patchRegime === "c66" ? "active" : ""}" data-patch="c66">C=6.6</button>
            </span>
          </div>
          <div class="ed5-chip-row">
            ${activePatches.map((p) => `
              <span class="ed5-chip ${this.patchRegime === "stage1" ? "patch-s1" : "patch-s2"}" title="bytes [${p.byte_start}..${p.byte_end})">
                <span>${esc(p.text)}</span>
                <span class="sub">[${p.byte_start}..${p.byte_end}) ${p.byte_len}B</span>
              </span>
            `).join("")}
          </div>
        </div>

        <div class="ed5-track-block" style="margin-bottom:0">
          <div class="ed5-track-label">
            <span>4. DabaX(strict_parse=True) Morpheme Oracle (${morphs.length} words)</span>
            <span>Gold morphological spans</span>
          </div>
          <div class="ed5-chip-row">
            ${morphs.map((m) => `
              <span class="ed5-chip morph-span" title="stage=${esc(m.stage)} bytes [${m.byte_start}..${m.byte_end})">
                <span>${esc((m.morphemes && m.morphemes.length ? m.morphemes.join(" + ") : m.surface) || "")}</span>
                <span class="sub">${esc(m.surface || "")} (${esc(String(m.stage ?? "-"))})</span>
              </span>
            `).join("")}
          </div>
        </div>
      `;

      body.querySelectorAll(".ed5-patch-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          this.patchRegime = btn.dataset.patch;
          this.renderMicroscope();
        });
      });

      const showMoreBtn = body.querySelector("#ed5ShowAllBytesBtn");
      if (showMoreBtn) {
        showMoreBtn.addEventListener("click", () => {
          this.showAllBytes = true;
          this.renderMicroscope();
        });
      }
    }

    renderSliderAndTrie() {
      const valEl = this.mount.querySelector("#ed5CompVal");
      const statsEl = this.mount.querySelector("#ed5ContextStats");
      const metersEl = this.mount.querySelector("#ed5TrieMeters");
      const c = this.targetCompression;
      if (valEl) valEl.textContent = `${c.toFixed(1)} B/patch`;

      const langData = (this.data && this.data.languages && this.data.languages[this.selectedLang]) || {};
      const peerKey = this._getPeerRegimeKey();
      const peerBase = (langData.regimes && langData.regimes[peerKey]) || {};
      const baseBpp = Number(peerBase.bytes_per_patch || 2.2);

      if (statsEl) {
        const eff1b = Math.round(4096 * c);
        const eff7b = Math.round(65536 * c);
        const attnRatio = Math.pow(baseBpp / c, 2);
        const crossover = c >= 6.6
          ? "Above 6.6 crossover (Fast)"
          : c >= 4.4
            ? "Stage-2 Coarsening Zone"
            : "Subword Collapse Zone";
        statsEl.innerHTML = `
          <div class="ed5-mini-stat">
            <div class="k">Bolmo-1B Ctx (4,096)</div>
            <div class="v">${eff1b.toLocaleString()} B</div>
          </div>
          <div class="ed5-mini-stat">
            <div class="k">Bolmo-7B Ctx (65,536)</div>
            <div class="v">${eff7b.toLocaleString()} B</div>
          </div>
          <div class="ed5-mini-stat">
            <div class="k">O(P&sup2;) vs ${baseBpp.toFixed(2)} B/tok</div>
            <div class="v">${(attnRatio * 100).toFixed(1)}%</div>
          </div>
          <div class="ed5-mini-stat">
            <div class="k">Throughput Regime</div>
            <div class="v" style="font-size:0.84rem">${esc(crossover)}</div>
          </div>
        `;
      }

      if (metersEl) {
        const trieObj = (this.data && this.data.trie_utilization) || {};
        const entries = Object.entries(trieObj);
        if (!entries.length) {
          metersEl.innerHTML = `<p style="font-size:0.8125rem;color:var(--ink-muted)">Awaiting reversed-byte-trie utilization metrics in <code>edition5.json</code>.</p>`;
        } else {
          metersEl.innerHTML = `
            <div style="font-family:var(--sans);font-size:0.78rem;color:var(--ink-soft);margin-bottom:8px">
              Active Vocab Utilization (Global vs. <code>${esc(this.selectedLang.toUpperCase())}</code>)
            </div>
            ${entries.map(([key, info]) => {
              const langStats = (info.per_lang && info.per_lang[this.selectedLang]) || {};
              const activePct = Number(langStats.active_vocab_utilization_pct ?? info.active_vocab_utilization_pct ?? 0);
              const globalPct = Number(info.active_vocab_utilization_pct ?? 0);
              const matched = Number(langStats.matched_unique_ids ?? info.matched_unique_ids ?? 0);
              const vocab = Number(info.vocab_size || 0);
              const fbRate = langStats.one_byte_fallback_rate ?? info.one_byte_fallback_rate;
              return `
                <div class="ed5-meter-row">
                  <div class="ed5-meter-head">
                    <strong>${esc(info.tokenizer_key || key)}</strong>
                    <span>${activePct.toFixed(2)}% (${matched.toLocaleString()}/${vocab.toLocaleString()}) &bull; Global ${globalPct.toFixed(2)}% &bull; 1B fallback ${fmtRatePct(fbRate, 1)}</span>
                  </div>
                  <div class="ed5-bar-track"><div class="ed5-bar-fill active" style="width:${Math.min(100, Math.max(1.5, activePct))}%"></div></div>
                </div>
              `;
            }).join("")}
          `;
        }
      }
    }

    renderNfcInspector() {
      const corpusBox = this.mount.querySelector("#ed5CorpusNfcBox");
      const box = this.mount.querySelector("#ed5NfcBody");
      const langData = (this.data && this.data.languages && this.data.languages[this.selectedLang]) || {};
      const nfcObj = langData.nfc_vs_nfd || null;

      if (corpusBox) {
        if (!nfcObj) {
          corpusBox.innerHTML = "";
        } else {
          const tokRows = [
            ["Gemma-4", "gemma4"],
            ["GLM-5.3", "glm"],
            ["Qwen3.8", "qwen"],
            ["Nemotron-3", "nemotron"],
          ].map(([label, pfx]) => {
            const tNfc = nfcObj[`${pfx}_tok_nfc`];
            const tNfd = nfcObj[`${pfx}_tok_nfd`];
            const tDelta = nfcObj[`${pfx}_tok_delta_pct`];
            const shNfd = nfcObj[`${pfx}_shatter_nfd_pct`];
            if (tNfc == null && tNfd == null) return "";
            return `<tr>
              <td><strong>${esc(label)}</strong></td>
              <td class="num">${tNfc ?? "-"}</td>
              <td class="num">${tNfd ?? "-"}</td>
              <td class="num">${tDelta != null ? (Number(tDelta) >= 0 ? "+" : "") + Number(tDelta).toFixed(2) + "%" : "-"}</td>
              <td class="num">${shNfd != null ? fmtPct(shNfd, 2) : "-"}</td>
            </tr>`;
          }).filter(Boolean).join("");

          corpusBox.innerHTML = `
            <div class="ed5-sentence-box" style="margin-bottom:8px;font-size:0.84rem">
              <strong>Corpus NFC vs. NFD Stress (<code>${esc(this.selectedLang.toUpperCase())}</code>, ${nfcObj.sample_sentences ?? "-"} sentences):</strong>
              NFC ${Number(nfcObj.nfc_bytes || 0).toLocaleString()} B &rarr; NFD ${Number(nfcObj.nfd_bytes || 0).toLocaleString()} B
              (UTF-8 byte &Delta;: <strong>${nfcObj.byte_delta_pct != null ? "+" + fmtPct(nfcObj.byte_delta_pct, 2) : "-"}</strong>,
              Bolmo byte &Delta;: <strong>${nfcObj.bolmo_byte_delta_pct != null ? "+" + fmtPct(nfcObj.bolmo_byte_delta_pct, 2) : "-"}</strong>)
            </div>
            ${tokRows ? `
              <div class="table-wrap" style="margin-bottom:6px">
                <table>
                  <thead>
                    <tr>
                      <th>Subword Peer</th>
                      <th class="num">NFC Tokens</th>
                      <th class="num">NFD Tokens</th>
                      <th class="num">Token &Delta;%</th>
                      <th class="num">NFD Shatter %</th>
                    </tr>
                  </thead>
                  <tbody>${tokRows}</tbody>
                </table>
              </div>
            ` : ""}
          `;
        }
      }

      if (!box) return;
      const raw = this.stressInput || "";
      const nfc = raw.normalize("NFC");
      const nfd = raw.normalize("NFD");
      const nfcBytes = toUtf8Bytes(nfc);
      const nfdBytes = toUtf8Bytes(nfd);
      const nfcMarks = countCombiningMarks(nfc);
      const nfdMarks = countCombiningMarks(nfd);
      const deltaB = nfdBytes.length - nfcBytes.length;

      box.innerHTML = `
        <div class="ed5-nfc-grid">
          <div class="ed5-nfc-box">
            <h5>NFC Canonical (${nfc.length} chars &bull; ${nfcBytes.length} UTF-8 B &bull; ${nfcMarks} combining)</h5>
            <pre class="snippet">${esc(formatBytesHex(nfcBytes))}</pre>
            <div style="font-size:0.78rem;color:var(--ink-muted)">Bolmo 520-ID byte stream: ${nfcBytes.length} tokens (0 <code>\ufffd</code> shatter)</div>
          </div>
          <div class="ed5-nfc-box">
            <h5>NFD Decomposed (${nfd.length} chars &bull; ${nfdBytes.length} UTF-8 B &bull; ${nfdMarks} combining &bull; &Delta;=${deltaB >= 0 ? "+" : ""}${deltaB} B)</h5>
            <pre class="snippet">${esc(formatBytesHex(nfdBytes))}</pre>
            <div style="font-size:0.78rem;color:var(--ink-muted)">Combining marks tracked via <code>\\u0300-\\u036f</code> + <code>unicodedata.combining</code></div>
          </div>
        </div>
      `;
    }

    renderBroadsheetTables() {
      const budgetBody = document.getElementById("ed5BudgetTableBody");
      if (budgetBody) {
        const budgets = Array.isArray(this.data && this.data.analytical_budgets) ? this.data.analytical_budgets : [];
        if (budgets.length) {
          budgetBody.innerHTML = budgets.map((b) => {
            const pleNote = b.cpu_ple_mb ? ` (+${Number(b.cpu_ple_mb).toFixed(0)} MB CPU PLE)` : "";
            const totalBf16 = b.total_footprint_bf16_mb ?? b.bf16_mb;
            const redDolma = b.lm_head_reduction_pct_vs_dolma2;
            const redGemma = b.lm_head_reduction_pct_vs_gemma4;
            const savingsStr = redDolma != null
              ? `${Number(redDolma).toFixed(2)}% vs Dolma2${redGemma != null ? ` (${Number(redGemma).toFixed(2)}% vs Gemma4)` : ""}`
              : "-";
            return `
              <tr>
                <td><strong>${esc(b.label || b.id)}</strong><div style="font-size:0.75rem;color:var(--ink-soft)">${esc(b.notes || b.regime || "")}</div></td>
                <td>${esc(b.model_ref || "-")} (<code>d=${b.d_model ?? "-"}</code>)</td>
                <td class="num">${Number(b.vocab_size || 0).toLocaleString()} / ${b.tied ? "tied" : Number(b.subword_vocab_size || b.vocab_size || 0).toLocaleString()}</td>
                <td class="num">${Number(b.input_params || 0).toLocaleString()}</td>
                <td class="num">${Number(b.lm_head_params || 0).toLocaleString()}</td>
                <td class="num"><strong>${totalBf16 != null ? Number(totalBf16).toLocaleString(undefined, { maximumFractionDigits: 1 }) : "-"}</strong>${esc(pleNote)}</td>
                <td class="num">${b.fp32_mb != null ? Number(b.fp32_mb).toLocaleString(undefined, { maximumFractionDigits: 1 }) : "-"}</td>
                <td class="num">${esc(savingsStr)}</td>
              </tr>
            `;
          }).join("");
        }
      }

      const trieBody = document.getElementById("ed5TrieTableBody");
      if (trieBody) {
        const trieObj = (this.data && this.data.trie_utilization) || {};
        const entries = Object.entries(trieObj);
        if (entries.length) {
          trieBody.innerHTML = entries.map(([key, info]) => `
            <tr>
              <td><strong>${esc(info.tokenizer_key || key)}</strong></td>
              <td class="num">${Number(info.vocab_size || 0).toLocaleString()}</td>
              <td class="num">${Number(info.matched_unique_ids || 0).toLocaleString()}</td>
              <td class="num"><strong>${fmtPct(info.active_vocab_utilization_pct, 2)}</strong></td>
              <td class="num">${fmtPct(info.dead_weight_pct, 2)}</td>
              <td class="num">${fmtRatePct(info.one_byte_fallback_rate, 2)}</td>
              <td class="num">${fmtNum(info.mean_longest_match_bytes, 2)}</td>
            </tr>
          `).join("");
        }
      }

      const verdictBody = document.getElementById("ed5VerdictTableBody");
      if (verdictBody) {
        const langsObj = (this.data && this.data.languages) || {};
        const peerKey = this._getPeerRegimeKey();
        const rows = ALL_14_LANGS.filter((c) => langsObj[c]).map((c) => langsObj[c]);
        if (rows.length) {
          verdictBody.innerHTML = rows.map((entry) => {
            const rPeer = (entry.regimes && (entry.regimes[peerKey] || entry.regimes.gemma_4)) || {};
            const rS2 = (entry.regimes && (entry.regimes.bolmo_stage2_c44 || entry.regimes.bolmo_stage2_c66)) || {};
            const rS2_66 = (entry.regimes && entry.regimes.bolmo_stage2_c66) || {};
            const vStatus = (entry.verdict && entry.verdict.status) || "-";
            const vCls = verdictClass(vStatus);
            const selCls = entry.code === this.selectedLang ? "selected" : "";
            return `
              <tr class="ed5-row-clickable ${selCls}" data-lang="${esc(entry.code)}">
                <td><strong><code>${esc(entry.code)}</code> &middot; ${esc(entry.name || "")}</strong>${entry.is_ood ? ` <span class="tag slm">OOD</span>` : ""}</td>
                <td>${esc(entry.family || "-")} &bull; ${esc((entry.verdict && entry.verdict.recommended_regime) || "-")}</td>
                <td class="num">${fmtNum(entry.bytes_per_char, 3)}</td>
                <td class="num">${fmtNum(entry.bytes_per_word, 2)}</td>
                <td class="num">${fmtNum(rPeer.tokens_per_word, 2)}</td>
                <td class="num">${fmtNum(rS2.bytes_per_patch, 2)} / ${fmtNum(rS2_66.bytes_per_patch, 2)}</td>
                <td class="num">${fmtNum(rS2.boundary_f1, 2)}</td>
                <td class="num">${fmtPct(rPeer.shatter_pct, 2)}</td>
                <td class="num">${rPeer.diacritic_penalty != null ? fmtNum(rPeer.diacritic_penalty, 2) + "&times;" : "-"}</td>
                <td><span class="ed5-verdict-badge ${vCls}">${esc(vStatus)}</span></td>
              </tr>
            `;
          }).join("");

          verdictBody.querySelectorAll("tr[data-lang]").forEach((tr) => {
            tr.addEventListener("click", () => {
              this.selectedLang = tr.dataset.lang;
              this.selectedSentenceIdx = 0;
              this.showAllBytes = false;
              const sel = this.mount.querySelector("#ed5LangSel");
              if (sel) sel.value = this.selectedLang;
              this.renderAll();
              this.mount.scrollIntoView({ behavior: "smooth", block: "nearest" });
            });
          });
        }
      }
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const mount = document.getElementById("ed5ObservatoryMount");
    if (mount) {
      new BolmoObservatory(mount);
    }
  });
})();
