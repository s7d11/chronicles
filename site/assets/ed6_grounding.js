/**
 * Vol. I · Edition No. 6 — Live Forward Linguistic Grounding Workbench.
 * Talks directly in real time to https://chronicles-api.vercel.app/api/vol1-ed6/*
 * across 9 overlapping Malian sebeni x YazoPi/bible-pairs languages:
 *   bam, bmq, dts (dtm), ffm (ful), kao, mwk (mku), myk, spp, taq.
 */
(function () {
  "use strict";

  const esc = (s) =>
    window.Chronicle
      ? window.Chronicle.esc(s)
      : String(s ?? "")
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;");

  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

  const CANONICAL_LANGS = [
    { lang: "bam", sebeni: "bam", name: "Bambara" },
    { lang: "bmq", sebeni: "bmq", name: "Bomu" },
    { lang: "dts", sebeni: "dtm", name: "Toro So Dogon" },
    { lang: "ffm", sebeni: "ful", name: "Maasina Fulfulde" },
    { lang: "kao", sebeni: "kao", name: "Khassonke" },
    { lang: "mwk", sebeni: "mku", name: "Kita Maninkakan" },
    { lang: "myk", sebeni: "myk", name: "Mamara Senufo" },
    { lang: "spp", sebeni: "spp", name: "Supyire Senufo" },
    { lang: "taq", sebeni: "taq", name: "Tamasheq" },
  ];

  const STEP_META = [
    { id: "baseline_a", label: "1. Baseline 1-5", desc: "Zero-shot verses 1..5" },
    { id: "baseline_b", label: "2. Baseline 6-10", desc: "Verses 6..10 + Pre metrics" },
    { id: "induce_draft", label: "3. Draft Rules", desc: "Agent 1 (Adaption) 1..18" },
    { id: "induce_critique", label: "4. Critique", desc: "Agent 2 (NVIDIA) 19..36" },
    { id: "induce_signoff", label: "5. Sign-Off", desc: "Mutual READY gate + HF" },
    { id: "post_rule_a", label: "6. Post-Rule 1-5", desc: "With rules verses 1..5" },
    { id: "post_rule_b", label: "7. Post-Rule 6-10", desc: "Deltas + HF commit" },
  ];

  const METRIC_SPECS = [
    { key: "bleu_4", label: "BLEU-4", lowerBetter: false },
    { key: "smoothed_bleu_4", label: "Smoothed BLEU", lowerBetter: false },
    { key: "bleu_1", label: "BLEU-1", lowerBetter: false },
    { key: "chrf", label: "chrF", lowerBetter: false },
    { key: "chrf_pp", label: "chrF++", lowerBetter: false },
    { key: "ter", label: "TER", lowerBetter: true },
  ];

  function fmtScore(val, digits = 2) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "--";
    return Number(val).toFixed(digits);
  }

  function fmtDelta(val, lowerBetter = false, digits = 2) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) {
      return { text: "--", cls: "neutral" };
    }
    const num = Number(val);
    const sign = num > 0 ? "+" : "";
    let cls = "neutral";
    if (Math.abs(num) >= 0.005) {
      const improved = lowerBetter ? num < 0 : num > 0;
      cls = improved ? "pos" : "neg";
    }
    return { text: `${sign}${num.toFixed(digits)}`, cls };
  }

  function pickVal(obj, keys, fallback = null) {
    if (!obj || typeof obj !== "object") return fallback;
    for (const k of keys) {
      if (obj[k] !== undefined && obj[k] !== null && obj[k] !== "") return obj[k];
    }
    return fallback;
  }

  function extractRuleList(source) {
    if (!source) return [];
    if (Array.isArray(source)) return source;
    if (typeof source === "object") {
      if (Array.isArray(source.rules)) return source.rules;
      if (Array.isArray(source.items)) return source.items;
      if (Array.isArray(source.amended_rules)) return source.amended_rules;
      if (Array.isArray(source.draft_rules)) return source.draft_rules;
    }
    return [];
  }

  function cleanDialogueText(raw) {
    let s = String(raw ?? "").trim();
    if (!s) return "";
    if (s.startsWith("```")) {
      const stripped = s.replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/i, "").trim();
      try {
        const parsed = JSON.parse(stripped);
        if (parsed && typeof parsed === "object") {
          return pickVal(parsed, ["summary", "statement", "critique", "rationale"], stripped);
        }
      } catch (_e) {
        const m = stripped.match(/"summary"\s*:\s*"([^"]+)"/);
        if (m) return m[1];
      }
      return stripped;
    }
    return s;
  }

  function formatRuleText(rule) {
    if (typeof rule === "string") return rule;
    if (!rule || typeof rule !== "object") return String(rule ?? "");
    const title = pickVal(rule, ["title", "name", "category", "rule_id", "id"], "");
    const body = pickVal(rule, ["rule", "description", "text", "instruction", "statement", "pattern"], "");
    const ex = pickVal(rule, ["example", "examples"], "");
    const parts = [];
    if (title) parts.push(`[${title}]`);
    if (body) parts.push(body);
    if (ex && typeof ex === "string") parts.push(`(e.g. ${ex})`);
    return parts.join(" ") || JSON.stringify(rule);
  }

  class Ed6GroundingWorkbench {
    constructor(mountEl) {
      this.mount = mountEl;
      this.liveOrigin = (mountEl.dataset.liveOrigin || "https://chronicles-api.vercel.app").replace(/\/+$/, "");
      this.hfRepo = mountEl.dataset.hfRepo || "s7d11/chronicles-vol1-ed6-rules";
      this.isFullscreen = mountEl.dataset.fullscreen === "1";

      this.selectedLang = "bam";
      this.masterState = null;
      this.langState = null;
      this.streamEvents = [];
      this.streamSince = 0;

      this.backendStatus = "connecting"; // connecting | online | offline | static
      this.backendError = "";
      this.statusMessage = "Connecting to Vercel live telemetry...";
      this.replayingSteps = false;
      this.replayTimer = null;
      this.observingStream = false;
      this.eventSource = null;
      this.pollTimer = null;
      this.previewStep = null;
      this.villageMotion = true;
      this.villageStage = null;

      this._renderShell();
      this._initVillageStage();
      this._bindEvents();
      this._initialLoad();
    }

    _renderShell() {
      this.mount.innerHTML = `
        <div class="ed6-workbench${this.isFullscreen ? " fullscreen" : ""}">
          <div class="ed6-lang-ribbon" id="ed6LangRibbon" role="tablist" aria-label="9 Overlapping Malian Languages"></div>

          <section class="ed6-village-frame" aria-label="3D Sahelian Grounding Village and Live Two-Agent Dialogue">
            <div class="ed6-village-toolbar">
              <div class="ed6-btn-row">
                <button type="button" class="ed6-btn primary" id="ed6ReplayBtn">Replay Steps (BAM)</button>
                <button type="button" class="ed6-btn" id="ed6StreamBtn" aria-pressed="false">Observe Live Stream</button>
                <button type="button" class="ed6-btn" id="ed6RefreshBtn">Refresh Telemetry</button>
                <span class="tag api" id="ed6LockBadge">LIVE OBSERVER / SEALED REPLAY</span>
              </div>
              <div class="ed6-village-controls">
                <select id="ed6CamSel" aria-label="Village camera preset">
                  <option value="overview">View: Full Grounding Village</option>
                  <option value="palaver_grounding">Hub: Grounding Palaver (Rules)</option>
                  <option value="adaption_scriptorium">Hub: Adaption Labs (Agent 1)</option>
                  <option value="nvidia_scriptorium">Hub: NVIDIA Build (Agent 2)</option>
                  <option value="split_archive">Hub: Held-Out Vault &amp; HF</option>
                  <option value="selected_lang">Station: Selected Language</option>
                  <option value="follow">Follow Active Agent</option>
                </select>
                <button type="button" id="ed6VillageMotionBtn" class="active-btn">Agents Walk</button>
                <div class="ed6-conn-pill">
                  <span class="ed6-conn-dot" id="ed6ConnDot"></span>
                  <span id="ed6StatusText">Connecting to live Vercel backend...</span>
                </div>
              </div>
            </div>

            <div class="ed6-step-rail" id="ed6StepRail" style="grid-column:1 / -1" aria-label="Granular Serverless Step Progress"></div>

            <div class="ed6-village-stage-col">
              <div class="ed6-village-stage" id="ed6VillageStage">
                <canvas id="ed6VillageCanvas"></canvas>
                <div class="ed6-village-labels" id="ed6VillageLabels"></div>
                <div class="ed6-speech-bubble" id="ed6SpeechBubble">Initializing Sahelian Grounding Village...</div>
              </div>
            </div>

            <aside class="ed6-village-side" aria-label="Two-Agent Rulebook Dialogue and Sign-Off Gate">
              <div class="ed6-panel-head">
                <h4>Two-Agent Village Dialogue &amp; Gate</h4>
                <span class="tag api" id="ed6GateTag">Pending Induction</span>
              </div>
              <div class="ed6-gate-banner" id="ed6GateBanner"></div>
              <div class="ed6-dialogue-feed" id="ed6DialogueFeed" style="max-height:none;flex:1"></div>
            </aside>
          </section>

          <div id="ed6OfflineSlot"></div>

          <section class="ed6-scorecard-wrap" aria-label="Before vs After Metric Delta Scorecard">
            <div class="ed6-panel-head">
              <h3 id="ed6ScorecardTitle">Before vs. After Grounding Scorecard</h3>
              <span class="tag api" id="ed6ScorecardBadge">Awaiting Baseline &amp; Post-Rule</span>
            </div>
            <div class="ed6-metric-grid" id="ed6MetricGrid"></div>
            <div class="table-wrap" style="margin-bottom:0">
              <table>
                <thead>
                  <tr>
                    <th>Metric</th>
                    <th class="num">Pre-Rule (Baseline)</th>
                    <th class="num">Post-Rule (Grounded)</th>
                    <th class="num">Delta</th>
                    <th>Direction</th>
                  </tr>
                </thead>
                <tbody id="ed6ScoreTableBody"></tbody>
              </table>
            </div>
          </section>

          <div class="ed6-main-grid">
            <section class="ed6-panel" aria-label="Held-Out Verses 1 to 10">
              <div class="ed6-panel-head">
                <h4>Held-Out Test Verses (1&ndash;10) &bull; Forward Grounding (<code>fra_v1 + eng_v1 &rarr; target</code>)</h4>
                <span class="tag sebeni" id="ed6VersesProgress">0 / 10 Baseline &bull; 0 / 10 Post-Rule</span>
              </div>
              <div class="ed6-verse-list" id="ed6VerseList"></div>
            </section>

            <section class="ed6-panel" aria-label="Consolidated Rulebook Diff and Markdown">
              <div class="ed6-panel-head">
                <h4>Consolidated Rulebook Diff &amp; Rules</h4>
                <span id="ed6RuleCountTag" style="font-size:0.75rem;color:var(--ink-muted)">0 rules</span>
              </div>
              <div class="ed6-diff-list" id="ed6DiffList"></div>
              <details id="ed6RulesMdWrap">
                <summary style="cursor:pointer;font-size:0.8125rem;font-weight:700;margin-bottom:6px">Inspect Raw <code>rules.md</code> / <code>rules.json</code></summary>
                <pre class="ed6-rule-md" id="ed6RulesMdPre">No signed rulebook generated yet for this language.</pre>
              </details>
            </section>
          </div>

          <div class="ed6-bottom-grid">
            <section class="ed6-panel" aria-label="Hugging Face Upload Receipt">
              <div class="ed6-panel-head">
                <h4>Hugging Face Dataset Receipt (<code>${esc(this.hfRepo)}</code>)</h4>
                <a class="ed6-hf-badge" href="https://huggingface.co/datasets/${esc(this.hfRepo)}" target="_blank" rel="noopener">Open HF Dataset &rarr;</a>
              </div>
              <div class="ed6-receipt-list" id="ed6HfReceipt"></div>
            </section>

            <section class="ed6-panel" aria-label="Live Event Stream Log">
              <div class="ed6-panel-head">
                <h4>Live Vercel SSE / Step Event Stream</h4>
                <span style="font-size:0.75rem;color:var(--ink-muted);font-variant-numeric:tabular-nums" id="ed6StreamCount">0 events</span>
              </div>
              <div class="ed6-stream-log" id="ed6StreamLog"></div>
            </section>
          </div>
        </div>
      `;

      this.$ribbon = this.mount.querySelector("#ed6LangRibbon");
      this.$replayBtn = this.mount.querySelector("#ed6ReplayBtn");
      this.$streamBtn = this.mount.querySelector("#ed6StreamBtn");
      this.$refreshBtn = this.mount.querySelector("#ed6RefreshBtn");
      this.$lockBadge = this.mount.querySelector("#ed6LockBadge");
      this.$camSel = this.mount.querySelector("#ed6CamSel");
      this.$motionBtn = this.mount.querySelector("#ed6VillageMotionBtn");
      this.$villageStage = this.mount.querySelector("#ed6VillageStage");
      this.$villageCanvas = this.mount.querySelector("#ed6VillageCanvas");
      this.$villageLabels = this.mount.querySelector("#ed6VillageLabels");
      this.$speechBubble = this.mount.querySelector("#ed6SpeechBubble");
      this.$connDot = this.mount.querySelector("#ed6ConnDot");
      this.$statusText = this.mount.querySelector("#ed6StatusText");
      this.$stepRail = this.mount.querySelector("#ed6StepRail");
      this.$offlineSlot = this.mount.querySelector("#ed6OfflineSlot");
      this.$scoreTitle = this.mount.querySelector("#ed6ScorecardTitle");
      this.$scoreBadge = this.mount.querySelector("#ed6ScorecardBadge");
      this.$metricGrid = this.mount.querySelector("#ed6MetricGrid");
      this.$scoreTableBody = this.mount.querySelector("#ed6ScoreTableBody");
      this.$versesProgress = this.mount.querySelector("#ed6VersesProgress");
      this.$verseList = this.mount.querySelector("#ed6VerseList");
      this.$gateTag = this.mount.querySelector("#ed6GateTag");
      this.$gateBanner = this.mount.querySelector("#ed6GateBanner");
      this.$dialogueFeed = this.mount.querySelector("#ed6DialogueFeed");
      this.$ruleCountTag = this.mount.querySelector("#ed6RuleCountTag");
      this.$diffList = this.mount.querySelector("#ed6DiffList");
      this.$rulesMdPre = this.mount.querySelector("#ed6RulesMdPre");
      this.$hfReceipt = this.mount.querySelector("#ed6HfReceipt");
      this.$streamCount = this.mount.querySelector("#ed6StreamCount");
      this.$streamLog = this.mount.querySelector("#ed6StreamLog");
    }

    _initVillageStage() {
      if (typeof window.Ed6VillageStage !== "function" || !this.$villageStage || !this.$villageCanvas) {
        return;
      }
      this.villageStage = new window.Ed6VillageStage({
        stageBox: this.$villageStage,
        canvas: this.$villageCanvas,
        labelsLayer: this.$villageLabels,
        speechBubble: this.$speechBubble,
        onSelectLang: (lang) => this.selectLang(lang),
        onSelectAgent: (agentId) => {
          this.statusMessage = `Focused ${agentId} in Grounding Village (${this.selectedLang.toUpperCase()})`;
          this._renderStatusBar();
        },
      });
    }

    _bindEvents() {
      this.$replayBtn.addEventListener("click", () => this._toggleStepReplay());
      this.$streamBtn.addEventListener("click", () => this._toggleObserveStream());
      this.$refreshBtn.addEventListener("click", () => this._refreshAll(true));
      if (this.$camSel) {
        this.$camSel.addEventListener("change", () => {
          if (this.villageStage) this.villageStage.setCameraPreset(this.$camSel.value);
        });
      }
      if (this.$motionBtn) {
        this.$motionBtn.addEventListener("click", () => {
          this.villageMotion = !this.villageMotion;
          this.$motionBtn.classList.toggle("active-btn", this.villageMotion);
          this.$motionBtn.textContent = this.villageMotion ? "Agents Walk" : "Agents Paused";
          if (this.villageStage) this.villageStage.setMotionEnabled(this.villageMotion);
        });
      }
    }

    async _apiJson(path, options = {}) {
      const ac = new AbortController();
      const tid = setTimeout(() => ac.abort(), options.timeoutMs || 32000);
      try {
        const res = await fetch(`${this.liveOrigin}${path}`, {
          cache: "no-store",
          signal: ac.signal,
          ...options,
        });
        const text = await res.text();
        let data = null;
        try {
          data = text ? JSON.parse(text) : {};
        } catch (_e) {
          data = { raw: text };
        }
        if (!res.ok) {
          const msg = (data && (data.error || data.message)) || `HTTP ${res.status}`;
          const err = new Error(msg);
          err.status = res.status;
          err.data = data;
          throw err;
        }
        return data;
      } finally {
        clearTimeout(tid);
      }
    }

    async _initialLoad() {
      const qs = new URLSearchParams(window.location.search);
      const qLang = (qs.get("lang") || "").trim().toLowerCase();
      if (CANONICAL_LANGS.some((l) => l.lang === qLang)) {
        this.selectedLang = qLang;
      }
      await this._refreshAll(false);
      await this._fetchStreamHistory();
      const isLive = Boolean(this.masterState && this.masterState.run_mode === "live_running" && !this.masterState.run_sealed);
      if (isLive || ((qs.get("stream") === "1" || qs.get("live") === "1") && !this.masterState?.run_sealed)) {
        this._startObserveStream();
      }
    }

    async _fetchStreamHistory() {
      try {
        const res = await fetch(`${this.liveOrigin}/api/vol1-ed6/stream?lang=${encodeURIComponent(this.selectedLang)}&fresh=1`, { cache: "no-store" });
        if (!res.ok) return;
        const txt = await res.text();
        const events = [];
        for (const chunk of txt.split(/\n\n+/)) {
          const dataLine = chunk.split("\n").find((l) => l.startsWith("data: "));
          if (!dataLine) continue;
          try {
            const ev = JSON.parse(dataLine.slice(6));
            if (ev && (ev.step || ev.event_id)) events.push(ev);
          } catch (_e) {}
        }
        if (events.length) {
          this.streamEvents = events.slice(-80);
          this.streamSince = Number(events[events.length - 1]?.seq || events.length);
          this._renderStreamLog();
        }
      } catch (_e) {}
    }

    async _refreshAll(showStatus = true) {
      if (showStatus) {
        this.statusMessage = `Syncing ${this.selectedLang.toUpperCase()} telemetry from ${this.liveOrigin}...`;
        this._renderStatusBar();
      }
      try {
        const [st, lg] = await Promise.all([
          this._apiJson("/api/vol1-ed6/state?fresh=1", { timeoutMs: 14000 }),
          this._apiJson(`/api/vol1-ed6/lang?lang=${encodeURIComponent(this.selectedLang)}&fresh=1`, { timeoutMs: 14000 }),
        ]);
        this.masterState = st;
        this.langState = lg;
        this.backendStatus = "online";
        this.backendError = "";
        const concAgents = Number(st?.concurrent_agents || 0);
        if (st?.run_sealed) {
          this.statusMessage = `Sealed Completed Run — Replay Mode (${this.selectedLang.toUpperCase()})`;
          if (this.observingStream) this._stopObserveStream(true);
        } else if (concAgents > 0) {
          this.statusMessage = `Live Concurrent Session: ${concAgents} Agents Active (${this.selectedLang.toUpperCase()})`;
        } else {
          this.statusMessage = `Live Telemetry Sync OK (${this.selectedLang.toUpperCase()})`;
        }
      } catch (err) {
        // Attempt static backup snapshot if available when API unreachable
        try {
          const snapRes = await fetch("../../data/vol1_ed6.json", { cache: "no-store" });
          if (snapRes.ok) {
            const snap = await snapRes.json();
            this.masterState = snap.state || snap;
            this.langState = (snap.langs && snap.langs[this.selectedLang]) || this.masterState?.languages?.[this.selectedLang] || null;
            this.backendStatus = "static";
            this.backendError = "";
            this.statusMessage = `Archived Sealed Snapshot Replay (${this.selectedLang.toUpperCase()})`;
            this._renderAll();
            return;
          }
        } catch (_e) {}
        this.backendStatus = "offline";
        this.backendError = err.message || "Backend unreachable";
        this.statusMessage = `Live API offline (${this.backendError})`;
      }
      this._renderAll();
    }

    async selectLang(lang) {
      if (!CANONICAL_LANGS.some((l) => l.lang === lang)) return;
      this.selectedLang = lang;
      this.previewStep = null;
      this.streamEvents = [];
      this.streamSince = 0;
      if (this.observingStream) {
        this._restartEventSource();
      }
      try {
        const lg = await this._apiJson(`/api/vol1-ed6/lang?lang=${encodeURIComponent(lang)}&fresh=1`, { timeoutMs: 14000 });
        this.langState = lg;
        this.backendStatus = "online";
        this.backendError = "";
        this.statusMessage = this.masterState?.run_sealed
          ? `Replay Mode (${lang.toUpperCase()} · Sealed)`
          : `Loaded ${lang.toUpperCase()} live telemetry`;
        await this._fetchStreamHistory();
      } catch (err) {
        this.langState = null;
        this.backendStatus = "offline";
        this.backendError = err.message || "Unable to load language";
        this.statusMessage = `${lang.toUpperCase()}: ${this.backendError}`;
      }
      this._renderAll();
    }

    _toggleStepReplay() {
      if (this.replayingSteps) {
        this._stopStepReplay();
        return;
      }
      this.replayingSteps = true;
      let idx = 0;
      const runTick = () => {
        if (!this.replayingSteps) return;
        const stepObj = STEP_META[idx];
        this.previewStep = stepObj.id;
        this.statusMessage = `Replaying ${this.selectedLang.toUpperCase()} · ${stepObj.label}`;
        this._renderStepRail();
        this._renderStatusBar();
        this._syncVillageStage();
        idx = (idx + 1) % STEP_META.length;
      };
      runTick();
      this.replayTimer = setInterval(runTick, 2200);
      this._renderControls();
    }

    _stopStepReplay() {
      this.replayingSteps = false;
      if (this.replayTimer) {
        clearInterval(this.replayTimer);
        this.replayTimer = null;
      }
      this.previewStep = null;
      this.statusMessage = this.masterState?.run_sealed
        ? `Sealed Completed Run — Replay Mode (${this.selectedLang.toUpperCase()})`
        : `Live Telemetry Sync OK (${this.selectedLang.toUpperCase()})`;
      this._renderControls();
      this._renderStepRail();
      this._renderStatusBar();
      this._syncVillageStage();
    }

    _toggleObserveStream() {
      if (this.masterState?.run_sealed) {
        this.statusMessage = "Run is sealed (9/9 completed); live session cannot restart — use Replay Steps.";
        this._renderStatusBar();
        return;
      }
      if (this.observingStream) {
        this._stopObserveStream(false);
      } else {
        this._startObserveStream();
      }
    }

    _startObserveStream() {
      if (this.masterState?.run_sealed) return;
      this.observingStream = true;
      this._restartEventSource();
      if (this.pollTimer) clearInterval(this.pollTimer);
      this.pollTimer = setInterval(() => {
        if (!this.observingStream) return;
        this._refreshAll(false);
      }, 4000);
      this._renderControls();
      this._renderStatusBar();
    }

    _stopObserveStream(sealedAutoStop = false) {
      this.observingStream = false;
      if (this.eventSource) {
        this.eventSource.close();
        this.eventSource = null;
      }
      if (this.pollTimer) {
        clearInterval(this.pollTimer);
        this.pollTimer = null;
      }
      if (!sealedAutoStop) {
        this.statusMessage = `Stream observer paused (${this.selectedLang.toUpperCase()})`;
      }
      this._renderControls();
      this._renderStatusBar();
    }

    _restartEventSource() {
      if (this.eventSource) {
        this.eventSource.close();
        this.eventSource = null;
      }
      if (!this.observingStream || typeof EventSource === "undefined") return;
      const url = `${this.liveOrigin}/api/vol1-ed6/stream?lang=${encodeURIComponent(this.selectedLang)}&since=${this.streamSince}`;
      try {
        const es = new EventSource(url);
        es.onmessage = (ev) => {
          try {
            const parsed = JSON.parse(ev.data);
            this._appendStreamEvents([parsed]);
            this._renderStreamLog();
          } catch (_e) {}
        };
        es.addEventListener("ed6_checkpoint", () => {
          es.close();
          if (this.eventSource === es) this.eventSource = null;
        });
        es.onerror = () => {
          es.close();
          if (this.eventSource === es) this.eventSource = null;
        };
        this.eventSource = es;
      } catch (_e) {}
    }

    _appendStreamEvents(events) {
      for (const ev of events) {
        if (!ev) continue;
        this.streamEvents.push(ev);
        this.streamSince += 1;
      }
      if (this.streamEvents.length > 80) {
        this.streamEvents = this.streamEvents.slice(-80);
      }
    }

    _getLangSummary(lang) {
      const fromMaster =
        this.masterState && this.masterState.languages && this.masterState.languages[lang]
          ? this.masterState.languages[lang]
          : {};
      if (lang === this.selectedLang && this.langState) {
        return { ...fromMaster, ...this.langState };
      }
      return fromMaster;
    }

    _renderAll() {
      this._renderRibbon();
      this._renderControls();
      this._renderStatusBar();
      this._renderStepRail();
      this._renderOfflineCard();
      this._renderScorecard();
      this._renderVerses();
      this._renderDialogueAndRules();
      this._renderHfReceipt();
      this._renderStreamLog();
      this._updateTopBanner();
      this._syncVillageStage();
    }

    _renderRibbon() {
      this.$ribbon.innerHTML = CANONICAL_LANGS.map((meta) => {
        const s = this._getLangSummary(meta.lang);
        const completedSteps = Array.isArray(s.completed_steps) ? s.completed_steps : [];
        const isDone = s.status === "completed" || completedSteps.length >= STEP_META.length;
        const isRunning = !isDone && (s.status === "running" || (this.masterState?.active_langs || []).includes(meta.lang));
        const isPartial = !isDone && completedSteps.length > 0;

        let cardCls = "ed6-lang-card";
        if (meta.lang === this.selectedLang) cardCls += " selected";
        if (isDone) cardCls += " status-completed";
        else if (isRunning) cardCls += " status-running";
        else if (isPartial) cardCls += " status-partial";

        const badgeCls = isDone ? "done" : isRunning ? "live" : isPartial ? "partial" : "";
        const badgeText = isDone
          ? "7/7"
          : isRunning
            ? (completedSteps.length > 0 ? `LIVE ${completedSteps.length}/7` : "LIVE")
            : completedSteps.length > 0
              ? `${completedSteps.length}/7`
              : "READY";

        const deltas = s.deltas || (s.scorecard && s.scorecard.deltas) || {};
        const dBleu = fmtDelta(pickVal(deltas, ["smoothed_bleu_4", "bleu_4", "chrf_pp"], null), false, 1);
        const hasRules = Boolean(s.rules_ready || s.mutual_ready || isDone || (s.hf_receipt && s.hf_receipt.commit_url));
        const hfUrl = hasRules
          ? `https://huggingface.co/datasets/${this.hfRepo}/blob/main/rules/${meta.lang}/rules.md`
          : `https://huggingface.co/datasets/${this.hfRepo}/tree/main/splits`;
        const crossRef = meta.sebeni !== meta.lang ? ` &rarr; ${meta.sebeni}` : "";

        return `
          <div class="${cardCls}" role="tab" tabindex="0" aria-selected="${meta.lang === this.selectedLang ? "true" : "false"}" data-ed6-lang="${esc(meta.lang)}">
            <div class="ed6-lang-top">
              <span class="ed6-lang-code">${esc(meta.lang)}${crossRef}</span>
              <span class="ed6-lang-status ${badgeCls}">${esc(badgeText)}</span>
            </div>
            <div class="ed6-lang-name" title="${esc(meta.name)}">${esc(meta.name)}</div>
            <div class="ed6-lang-meta">
              <span class="ed6-delta-pill ${dBleu.cls}">${dBleu.text === "--" ? "&Delta; --" : `${dBleu.text}`}</span>
              <a class="ed6-hf-badge ${hasRules ? "" : "muted"}" href="${esc(hfUrl)}" target="_blank" rel="noopener" data-hf-stop="1">${hasRules ? "HF rules" : "HF split"}</a>
            </div>
          </div>
        `;
      }).join("");

      this.$ribbon.querySelectorAll("[data-ed6-lang]").forEach((el) => {
        el.addEventListener("click", (ev) => {
          if (ev.target && ev.target.closest("[data-hf-stop]")) {
            ev.stopPropagation();
            return;
          }
          this.selectLang(el.getAttribute("data-ed6-lang"));
        });
        el.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            this.selectLang(el.getAttribute("data-ed6-lang"));
          }
        });
      });
    }

    _renderControls() {
      const codeUp = this.selectedLang.toUpperCase();
      const sealed = Boolean(this.masterState?.run_sealed);
      const liveRunning = this.masterState?.run_mode === "live_running" && !sealed;
      const concAgents = Number(this.masterState?.concurrent_agents || 0);

      this.$replayBtn.textContent = this.replayingSteps
        ? `Stop Replay (${codeUp})`
        : `Replay Steps (${codeUp})`;
      this.$streamBtn.classList.toggle("active-stream", this.observingStream);
      this.$streamBtn.setAttribute("aria-pressed", this.observingStream ? "true" : "false");
      this.$streamBtn.disabled = sealed;
      this.$streamBtn.textContent = sealed
        ? "Live Session Sealed"
        : this.observingStream
          ? "Streaming Live (SSE)"
          : "Observe Live Stream";

      if (this.$lockBadge) {
        if (sealed) {
          this.$lockBadge.className = "tag sebeni";
          this.$lockBadge.textContent = "SEALED · REPLAY ONLY";
        } else if (liveRunning) {
          this.$lockBadge.className = "tag api";
          this.$lockBadge.textContent = `LIVE CONCURRENT · ${concAgents || 18} AGENTS`;
        } else {
          this.$lockBadge.className = "tag";
          this.$lockBadge.textContent = "SINGLE-RUN OBSERVER";
        }
      }
    }

    _renderStatusBar() {
      this.$connDot.className = "ed6-conn-dot";
      if (this.observingStream || this.masterState?.run_mode === "live_running") {
        this.$connDot.classList.add("busy");
      } else if (this.backendStatus === "online" || this.backendStatus === "static") {
        this.$connDot.classList.add("online");
      } else if (this.backendStatus === "offline") {
        this.$connDot.classList.add("offline");
      }
      this.$statusText.textContent = this.statusMessage;
    }

    _renderStepRail() {
      const s = this._getLangSummary(this.selectedLang);
      const done = new Set(Array.isArray(s.completed_steps) ? s.completed_steps : []);
      const activeStep = s.current_step || "";
      const nextStep = s.next_step || "";

      this.$stepRail.innerHTML = STEP_META.map((st) => {
        let cls = "ed6-step-node";
        if (done.has(st.id)) cls += " done";
        else if (activeStep === st.id && s.status === "running") cls += " active";
        else if (nextStep === st.id) cls += " next";
        if (this.previewStep === st.id) cls += " previewed";
        const mark = done.has(st.id) ? "OK" : nextStep === st.id ? "NEXT" : "WAIT";
        return `
          <button type="button" class="${cls}" data-step-preview="${esc(st.id)}" title="Inspect this step in the 3D Sahelian Village">
            <span class="s-name">${esc(st.label)} &middot; ${mark}</span>
            <span class="s-desc">${esc(st.desc)}</span>
          </button>
        `;
      }).join("");

      this.$stepRail.querySelectorAll("[data-step-preview]").forEach((btn) => {
        btn.addEventListener("click", () => {
          if (this.replayingSteps) this._stopStepReplay();
          const sid = btn.getAttribute("data-step-preview");
          this.previewStep = this.previewStep === sid ? null : sid;
          this._renderStepRail();
          this._syncVillageStage();
        });
      });
    }

    _syncVillageStage() {
      if (!this.villageStage) return;
      const lg = this.langState || {};
      const s = this._getLangSummary(this.selectedLang);
      const completedSteps = Array.isArray(s.completed_steps) ? s.completed_steps : [];
      const activeStep = s.current_step || completedSteps[completedSteps.length - 1] || s.next_step || "idle";
      const stepToShow = this.previewStep || activeStep;
      const ind = lg.induction || {};
      const dialogue = Array.isArray(ind.dialogue) ? ind.dialogue : [];
      const matchedTurn = dialogue.find((t) => t && t.step === stepToShow) || dialogue[dialogue.length - 1];
      let excerpt = "";
      if (matchedTurn) {
        excerpt = pickVal(matchedTurn, ["message", "summary", "text", "critique"], "");
      } else if (stepToShow === "baseline_a" || stepToShow === "baseline_b") {
        const bVerses = Array.isArray(lg.baseline?.verses) ? lg.baseline.verses : [];
        if (bVerses.length) {
          const v = bVerses[bVerses.length - 1];
          excerpt = `Pre-Rule Verse ${v.verse_index || bVerses.length}: "${v.prediction || v.hypothesis || ""}"`;
        } else {
          excerpt = `Agent 1 zero-shot evaluation (${stepToShow}) on held-out ${this.selectedLang.toUpperCase()} verses.`;
        }
      } else if (stepToShow === "post_rule_a" || stepToShow === "post_rule_b") {
        const pVerses = Array.isArray(lg.post_rule?.verses) ? lg.post_rule.verses : [];
        if (pVerses.length) {
          const v = pVerses[pVerses.length - 1];
          excerpt = `Post-Rule Verse ${v.verse_index || pVerses.length}: "${v.prediction || v.hypothesis || ""}"`;
        } else {
          excerpt = `Re-translating held-out ${this.selectedLang.toUpperCase()} verses using signed rulebook.`;
        }
      } else {
        excerpt = this.statusMessage;
      }

      const sc = s.scorecard || {};
      const d = sc.deltas || s.deltas || {};
      if (d.smoothed_bleu_4 != null && !this.previewStep) {
        const dTxt = fmtDelta(d.smoothed_bleu_4).text;
        excerpt = `${excerpt} (sBLEU Δ ${dTxt}, chrF++ Δ ${fmtDelta(d.chrf_pp).text})`;
      }

      const activeLangs = Array.isArray(this.masterState?.active_langs)
        ? this.masterState.active_langs
        : [];

      this.villageStage.update({
        selectedLang: this.selectedLang,
        languages: (this.masterState && this.masterState.languages) || {},
        activeLangs,
        runSealed: Boolean(this.masterState?.run_sealed),
        activeStep,
        previewStep: this.previewStep,
        running: s.status === "running" || activeLangs.length > 0,
        completed: s.status === "completed" || completedSteps.length >= STEP_META.length,
        mutualReady: Boolean(lg.mutual_ready || (ind.signoff && (ind.signoff.mutual_ready || ind.signoff.ready_for_assessment))),
        speechExcerpt: cleanDialogueText(excerpt).slice(0, 220),
      });
    }

    _renderOfflineCard() {
      const m = this.masterState || {};
      const sealed = Boolean(m.run_sealed);
      const activeLangs = Array.isArray(m.active_langs) ? m.active_langs : [];
      const completedCount = Array.isArray(m.completed_langs) ? m.completed_langs.length : 0;

      if (this.backendStatus === "offline") {
        this.$offlineSlot.innerHTML = `
          <div class="ed6-offline-card">
            <h4>Live Vercel Backend Unreachable (${esc(this.liveOrigin)})</h4>
            <p style="margin:0 0 8px">This observatory streams strictly from real server executions on <code>/api/vol1-ed6/*</code> and Hugging Face <code>${esc(this.hfRepo)}</code>. Detail: <code>${esc(this.backendError || "offline")}</code>.</p>
            <div style="display:flex;flex-wrap:wrap;gap:8px">
              <button type="button" class="ed6-btn" id="ed6RetryOfflineBtn">Retry Connection</button>
              <a class="btn-link" href="https://huggingface.co/datasets/${esc(this.hfRepo)}" target="_blank" rel="noopener">Inspect HF Dataset Repo &rarr;</a>
            </div>
          </div>
        `;
        const retryBtn = this.$offlineSlot.querySelector("#ed6RetryOfflineBtn");
        if (retryBtn) retryBtn.addEventListener("click", () => this._refreshAll(true));
        return;
      }

      if (sealed) {
        this.$offlineSlot.innerHTML = `
          <div class="ed6-offline-card" style="border-left-color:var(--forest)">
            <h4>SEALED &middot; Single Live Session Completed (${completedCount} / 9 Languages · Replay-Only)</h4>
            <p style="margin:0">The one-time concurrent 9-language (2 agents/language = 18 agents) live run completed at <code>${esc(m.sealed_at || m.updated_at || "")}</code> and is permanently sealed. Missed live sessions cannot be restarted; use <strong>Replay Steps</strong>, click any step node, switch between all 9 language pavilions, and inspect all rules and Hugging Face receipts.</p>
          </div>
        `;
        return;
      }

      if (m.run_mode === "live_running" || activeLangs.length > 0) {
        this.$offlineSlot.innerHTML = `
          <div class="ed6-offline-card" style="border-left-color:var(--crimson)">
            <h4>LIVE CONCURRENT SESSION IN PROGRESS &middot; ${Math.max(2, activeLangs.length * 2)} Agents Active (${completedCount}/9 Completed)</h4>
            <p style="margin:0">Two dedicated agents per language are executing concurrently across all remaining <code>sebeni &times; bible-pairs</code> pavilions (<code>${esc(activeLangs.join(", ") || this.selectedLang)}</code>). Once 9/9 finish, this session will permanently seal into read-only replay.</p>
          </div>
        `;
        return;
      }

      this.$offlineSlot.innerHTML = "";
    }

    _renderScorecard() {
      const s = this._getLangSummary(this.selectedLang);
      const sc = s.scorecard || {};
      const pre = sc.pre_rule || s.pre_rule_scores || {};
      const post = sc.post_rule || s.post_rule_scores || {};
      const deltas = sc.deltas || s.deltas || {};
      const meta = CANONICAL_LANGS.find((l) => l.lang === this.selectedLang) || { name: this.selectedLang };

      this.$scoreTitle.textContent = `Before vs. After Grounding Scorecard — ${meta.name} (${this.selectedLang.toUpperCase()})`;
      const hasPre = pre && pre.bleu_4 !== undefined && pre.bleu_4 !== null;
      const hasPost = post && post.bleu_4 !== undefined && post.bleu_4 !== null;
      this.$scoreBadge.textContent = hasPost
        ? "Pre & Post Evaluated"
        : hasPre
          ? "Baseline Evaluated (Awaiting Post-Rule)"
          : "Awaiting Baseline";

      this.$metricGrid.innerHTML = METRIC_SPECS.map((m) => {
        const beforeVal = pre[m.key];
        const afterVal = post[m.key];
        const rawDelta =
          deltas[m.key] !== undefined && deltas[m.key] !== null
            ? deltas[m.key]
            : beforeVal != null && afterVal != null
              ? Number(afterVal) - Number(beforeVal)
              : null;
        const d = fmtDelta(rawDelta, m.lowerBetter, 2);
        const cardCls =
          d.cls === "pos"
            ? "ed6-metric-card improved"
            : d.cls === "neg"
              ? "ed6-metric-card regressed"
              : "ed6-metric-card";
        return `
          <div class="${cardCls}">
            <div class="ed6-metric-lbl">${esc(m.label)}</div>
            <div class="ed6-metric-pair">
              <span class="ed6-metric-after">${fmtScore(hasPost ? afterVal : beforeVal)}</span>
              <span class="ed6-delta-pill ${d.cls}">${d.text}</span>
            </div>
            <div class="ed6-metric-before">Pre: ${fmtScore(beforeVal)} &rarr; Post: ${fmtScore(afterVal)}</div>
          </div>
        `;
      }).join("");

      const extraRows = [
        ...METRIC_SPECS,
        { key: "bleu_2", label: "BLEU-2", lowerBetter: false },
        { key: "bleu_3", label: "BLEU-3", lowerBetter: false },
        { key: "length_ratio", label: "Length Ratio", lowerBetter: false },
      ];

      this.$scoreTableBody.innerHTML = extraRows
        .map((m) => {
          const b = pre[m.key];
          const a = post[m.key];
          const rawDelta =
            deltas[m.key] !== undefined && deltas[m.key] !== null
              ? deltas[m.key]
              : b != null && a != null
                ? Number(a) - Number(b)
                : null;
          const d = fmtDelta(rawDelta, m.lowerBetter, m.key === "length_ratio" ? 3 : 2);
          const digits = m.key === "length_ratio" ? 3 : 2;
          return `
            <tr>
              <td><strong>${esc(m.label)}</strong></td>
              <td class="num">${fmtScore(b, digits)}</td>
              <td class="num"><strong>${fmtScore(a, digits)}</strong></td>
              <td class="num"><span class="${d.cls}">${d.text}</span></td>
              <td>${m.lowerBetter ? "Lower is better" : m.key === "length_ratio" ? "Closer to 1.000" : "Higher is better"}</td>
            </tr>
          `;
        })
        .join("");
    }

    _renderVerses() {
      const lg = this.langState || {};
      const baseVerses = Array.isArray(lg.baseline?.verses) ? lg.baseline.verses : [];
      const postVerses = Array.isArray(lg.post_rule?.verses) ? lg.post_rule.verses : [];
      const baseByIdx = new Map();
      const postByIdx = new Map();

      baseVerses.forEach((v, i) => baseByIdx.set(Number(v.verse_index || i + 1), v));
      postVerses.forEach((v, i) => postByIdx.set(Number(v.verse_index || i + 1), v));

      this.$versesProgress.textContent = `${baseVerses.length} / 10 Baseline • ${postVerses.length} / 10 Post-Rule`;

      const indices = Array.from({ length: 10 }, (_, i) => i + 1);
      const anyData = baseVerses.length > 0 || postVerses.length > 0;
      if (!anyData) {
        this.$verseList.innerHTML = `
          <div class="ed6-verse-card">
            <div class="ed6-verse-head">
              <span>Held-Out Verses 1&ndash;10</span>
              <span class="tag">Pending baseline_a</span>
            </div>
            <div style="font-size:0.83rem;color:var(--ink-muted)">Run <code>baseline_a</code> (verses 1&ndash;5) and <code>baseline_b</code> (verses 6&ndash;10) to stream live zero-shot translations alongside French (<code>fra_v1</code>) and English (<code>eng_v1</code>) bridge verses.</div>
          </div>
        `;
        return;
      }

      this.$verseList.innerHTML = indices
        .map((idx) => {
          const b = baseByIdx.get(idx);
          const p = postByIdx.get(idx);
          const src = p || b;
          if (!src) {
            return `
              <div class="ed6-verse-card" style="opacity:0.7">
                <div class="ed6-verse-head">
                  <span>Verse ${idx} / 10</span>
                  <span style="color:var(--ink-soft)">Awaiting step execution</span>
                </div>
              </div>
            `;
          }
          const fra = pickVal(src, ["fra_v1", "fra", "french"], "--");
          const eng = pickVal(src, ["eng_v1", "eng", "english"], "--");
          const ref = pickVal(src, ["text", "reference", "target"], "--");
          const prePred = b ? pickVal(b, ["prediction", "hypothesis", "output", "translation"], "--") : null;
          const postPred = p ? pickVal(p, ["prediction", "hypothesis", "output", "translation"], "--") : null;
          const preScore = b && b.smoothed_bleu_4 != null ? `sBLEU ${fmtScore(b.smoothed_bleu_4, 1)}` : "";
          const postScore = p && p.smoothed_bleu_4 != null ? `sBLEU ${fmtScore(p.smoothed_bleu_4, 1)}` : "";
          const vid = src.id ? ` (${esc(src.id)})` : "";

          return `
            <div class="ed6-verse-card">
              <div class="ed6-verse-head">
                <span>Verse ${idx} / 10${vid}</span>
                <span>${prePred ? "Baseline OK" : "Pending Baseline"} &bull; ${postPred ? "Post-Rule OK" : "Pending Post-Rule"}</span>
              </div>
              <div class="ed6-verse-sources">
                <div class="ed6-verse-box">
                  <div class="ed6-box-lbl"><span>French Bridge (<code>fra_v1</code>)</span></div>
                  <div>${esc(fra)}</div>
                </div>
                <div class="ed6-verse-box">
                  <div class="ed6-box-lbl"><span>English Bridge (<code>eng_v1</code>)</span></div>
                  <div>${esc(eng)}</div>
                </div>
              </div>
              <div class="ed6-verse-box ref">
                <div class="ed6-box-lbl"><span>Held-Out Ground Truth (<code>${esc(this.selectedLang)}</code>)</span></div>
                <div><strong>${esc(ref)}</strong></div>
              </div>
              <div class="ed6-verse-sources">
                <div class="ed6-verse-box pre">
                  <div class="ed6-box-lbl"><span>Pre-Rule Baseline</span><span>${esc(preScore)}</span></div>
                  <div>${prePred !== null ? esc(prePred) : '<span style="color:var(--ink-soft)">Pending baseline...</span>'}</div>
                </div>
                <div class="ed6-verse-box post">
                  <div class="ed6-box-lbl"><span>Post-Rule Grounded</span><span>${esc(postScore)}</span></div>
                  <div>${postPred !== null ? esc(postPred) : '<span style="color:var(--ink-soft)">Pending post-rule...</span>'}</div>
                </div>
              </div>
            </div>
          `;
        })
        .join("");
    }

    _renderDialogueAndRules() {
      const lg = this.langState || {};
      const ind = lg.induction || {};
      const signoff = ind.signoff || {};
      const mutualReady = Boolean(lg.mutual_ready || signoff.mutual_ready || signoff.ready_for_assessment);

      const agent1Ready = Boolean(signoff.agent1_ready ?? ind.draft);
      const agent2Ready = Boolean(signoff.agent2_ready ?? ind.critique);

      this.$gateTag.textContent = mutualReady ? "READY FOR ASSESSMENT" : "Pending Sign-Off";
      this.$gateTag.className = `tag ${mutualReady ? "sebeni" : "api"}`;

      this.$gateBanner.className = `ed6-gate-banner${mutualReady ? " ready" : ""}`;
      this.$gateBanner.innerHTML = `
        <div>
          <strong>Mutual Sign-Off Gate:</strong>
          Agent 1 (Adaption Labs · <code>train_ref 1..18</code>): <strong>${agent1Ready ? "READY" : "Pending"}</strong> &bull;
          Agent 2 (NVIDIA Build · <code>train_ref 19..36</code>): <strong>${agent2Ready ? "READY" : "Pending"}</strong>
        </div>
        <span class="tag ${mutualReady ? "sebeni" : "slm"}">${mutualReady ? "READY FOR ASSESSMENT" : "AWAITING CONSENSUS"}</span>
      `;

      // Two-agent dialogue
      const dialogue = Array.isArray(ind.dialogue) ? ind.dialogue : [];
      const fallbackTurns = [];
      if (!dialogue.length) {
        if (ind.draft) {
          fallbackTurns.push({
            agent: "Agent 1 (Adaption Labs)",
            step: "induce_draft",
            provider: ind.draft.provider || "adaption",
            model: ind.draft.model_id || ind.draft.model || "gemma-4-31b-it",
            message: ind.draft.summary || ind.draft.rationale || `Drafted ${extractRuleList(ind.draft).length} grounding rules from train_ref 1..18.`,
          });
        }
        if (ind.critique) {
          fallbackTurns.push({
            agent: "Agent 2 (NVIDIA Build)",
            step: "induce_critique",
            provider: ind.critique.provider || "nvidia",
            model: ind.critique.model_id || ind.critique.model || "mistral-large-4-1t-a52b",
            message: ind.critique.summary || ind.critique.critique || `Audited train_ref 19..36 and proposed rule amendments.`,
          });
        }
        if (ind.signoff) {
          fallbackTurns.push({
            agent: "Joint Council Sign-Off",
            step: "induce_signoff",
            provider: "adaption + nvidia",
            model: "consolidated",
            message: ind.signoff.statement || ind.signoff.summary || "Mutual READY FOR ASSESSMENT gate signed.",
            ready_for_assessment: mutualReady,
          });
        }
      }

      const turns = dialogue.length ? dialogue : fallbackTurns;
      if (!turns.length) {
        this.$dialogueFeed.innerHTML = `<div class="ed6-turn-card">No two-agent rulebook dialogue yet. Execute <code>induce_draft</code>, <code>induce_critique</code>, and <code>induce_signoff</code> to inspect Agent 1 (Adaption Labs) and Agent 2 (NVIDIA Build) exchanges live.</div>`;
      } else {
        this.$dialogueFeed.innerHTML = turns
          .map((t) => {
            if (typeof t === "string") {
              return `<div class="ed6-turn-card">${esc(t)}</div>`;
            }
            const step = String(t.step || "");
            const isSignoff = step === "induce_signoff" || t.ready_for_assessment;
            const isA2 = step === "induce_critique" || /agent\s*2|nvidia|critic/i.test(String(t.agent || t.role || ""));
            const cls = isSignoff ? "ed6-turn-card signoff" : isA2 ? "ed6-turn-card agent-2" : "ed6-turn-card agent-1";
            const msg = cleanDialogueText(pickVal(t, ["message", "summary", "text", "critique", "rationale"], ""));
            const model = pickVal(t, ["model", "model_id"], "");
            const provider = pickVal(t, ["provider"], "");
            return `
              <div class="${cls}">
                <div class="ed6-turn-head">
                  <span>${esc(t.agent || t.role || step || "Agent")}</span>
                  <span style="color:var(--ink-muted)"><code>${esc(provider)}</code>${model ? ` · <code>${esc(model)}</code>` : ""}</span>
                </div>
                <div>${esc(msg)}</div>
              </div>
            `;
          })
          .join("");
      }

      // Rulebook diff & rules
      const draftRules = extractRuleList(ind.draft);
      const finalRules = extractRuleList(lg.rules_json).length
        ? extractRuleList(lg.rules_json)
        : extractRuleList(ind.rules).length
          ? extractRuleList(ind.rules)
          : extractRuleList(ind.signoff).length
            ? extractRuleList(ind.signoff)
            : draftRules;

      const amendments = extractRuleList(ind.critique?.amendments || ind.critique?.diff || ind.critique);
      this.$ruleCountTag.textContent = `${finalRules.length} rule${finalRules.length === 1 ? "" : "s"}`;

      if (!finalRules.length && !amendments.length) {
        this.$diffList.innerHTML = `<div class="ed6-diff-row">No induced rules yet for <code>${esc(this.selectedLang)}</code>.</div>`;
      } else {
        const draftTexts = new Set(draftRules.map((r) => formatRuleText(r).toLowerCase()));
        const rows = [];
        finalRules.forEach((r, idx) => {
          const txt = formatRuleText(r);
          const status = draftTexts.size === 0 ? "kept" : draftTexts.has(txt.toLowerCase()) ? "kept" : "added";
          const tag = status === "added" ? "+ AMENDED / ADDED" : "RETAINED";
          rows.push(`<div class="ed6-diff-row ${status}"><strong>R${idx + 1} (${tag}):</strong> ${esc(txt)}</div>`);
        });
        if (!finalRules.length && amendments.length) {
          amendments.forEach((r, idx) => {
            rows.push(`<div class="ed6-diff-row amended"><strong>Critique ${idx + 1}:</strong> ${esc(formatRuleText(r))}</div>`);
          });
        }
        this.$diffList.innerHTML = rows.join("");
      }

      if (lg.rules_md) {
        this.$rulesMdPre.textContent = String(lg.rules_md);
      } else if (lg.rules_json) {
        this.$rulesMdPre.textContent = JSON.stringify(lg.rules_json, null, 2);
      } else {
        this.$rulesMdPre.textContent = "No signed rulebook generated yet for this language.";
      }
    }

    _renderHfReceipt() {
      const s = this._getLangSummary(this.selectedLang);
      const receipt = s.hf_receipt || {};
      const lang = this.selectedLang;
      const commitUrl = pickVal(receipt, ["commit_url", "commitUrl", "url"], "");
      const commitOid = pickVal(receipt, ["commit_oid", "commitOid", "oid", "sha"], "");
      const uploadedAt = pickVal(receipt, ["committed_at", "updated_at", "timestamp"], s.updated_at || "");
      const files = Array.isArray(receipt.files) && receipt.files.length
        ? receipt.files
        : [
            `splits/${lang}.json`,
            `rules/${lang}/rules.json`,
            `rules/${lang}/rules.md`,
            `scores/${lang}.json`,
            "state.json",
            "events.jsonl",
          ];

      const hasCommit = Boolean(commitUrl || commitOid || s.post_rule_ready || s.rules_ready);
      this.$hfReceipt.innerHTML = `
        <div class="ed6-receipt-row">
          <span><strong>Status:</strong> ${hasCommit ? "Committed to HF Dataset" : "Staged (Pending Post-Rule Commit)"}</span>
          <span>${uploadedAt ? esc(uploadedAt) : "Awaiting commit"}</span>
        </div>
        ${commitUrl || commitOid ? `
          <div class="ed6-receipt-row">
            <span><strong>Commit:</strong> <code>${esc(commitOid || "main")}</code></span>
            ${commitUrl ? `<a href="${esc(commitUrl)}" target="_blank" rel="noopener">View HF Commit &rarr;</a>` : ""}
          </div>
        ` : ""}
        ${files
          .map((f) => {
            const clean = String(f).replace(/^\/+/, "");
            const url = `https://huggingface.co/datasets/${this.hfRepo}/blob/main/${clean}`;
            return `
              <div class="ed6-receipt-row">
                <code>${esc(clean)}</code>
                <a href="${esc(url)}" target="_blank" rel="noopener">Inspect on HF &rarr;</a>
              </div>
            `;
          })
          .join("")}
      `;
    }

    _renderStreamLog() {
      const evs = this.streamEvents;
      this.$streamCount.textContent = `${evs.length} event${evs.length === 1 ? "" : "s"}`;
      if (!evs.length) {
        const sealed = Boolean(this.masterState?.run_sealed);
        this.$streamLog.innerHTML = `<div class="ed6-stream-item">${sealed ? "No SSE events recorded in this view. Use <strong>Replay Steps</strong> or switch languages to inspect archived steps." : "Awaiting live SSE/step events. Telemetry updates automatically while the concurrent session is live, or click <strong>Observe Live Stream</strong>."}</div>`;
        return;
      }
      this.$streamLog.innerHTML = evs
        .slice(-30)
        .reverse()
        .map((ev) => {
          const ts = ev.ts || ev.timestamp || "";
          const step = ev.step || ev.type || "event";
          const lang = ev.lang || this.selectedLang;
          const msg = ev.message || ev.summary || JSON.stringify(ev);
          return `<div class="ed6-stream-item">[${esc(lang)}${step ? ` · ${esc(step)}` : ""}${ts ? ` · ${esc(ts)}` : ""}] ${esc(msg)}</div>`;
        })
        .join("");
    }

    _updateTopBanner() {
      const banner = document.getElementById("ed6MetaBanner");
      if (!banner || !this.masterState || !this.masterState.languages) return;
      const langs = this.masterState.languages;
      const completedCount = CANONICAL_LANGS.filter((m) => langs[m.lang]?.status === "completed").length;
      const cur = this._getLangSummary(this.selectedLang);
      const d = cur.deltas || {};
      const deltaTxt = d.smoothed_bleu_4 != null ? ` · ${this.selectedLang.toUpperCase()} ΔsBLEU ${fmtDelta(d.smoothed_bleu_4).text}` : "";
      const sealTxt = this.masterState.run_sealed
        ? " · SEALED REPLAY-ONLY"
        : this.masterState.concurrent_agents
          ? ` · ${this.masterState.concurrent_agents} AGENTS CONCURRENT`
          : "";
      banner.textContent = `THE SEBENI CHRONICLE • VOL. I, NO. 6 • ${completedCount}/9 LANGUAGES COMPLETED${sealTxt}${deltaTxt} • HF: ${this.hfRepo}`;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const mount = document.getElementById("ed6GroundingMount");
    if (!mount) return;
    window.Ed6Workbench = new Ed6GroundingWorkbench(mount);
  });
})();
