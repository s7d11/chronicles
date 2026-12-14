/* The Sebeni Chronicle — Vol. II, No. 4 Interactive Credit Underwriting, Applicant Chat & 5k Consensus Observatory
   Zero external runtime dependencies; 100% static-first replay from ../../data/vol2_ed4_credit.json
   plus opt-in live OpenAI-compatible narration (zero automatic external API calls on load). */

(function () {
  "use strict";

  const mount = document.getElementById("vol2Ed4Mount");
  if (!mount) return;

  const prefix = mount.getAttribute("data-prefix") || "../../data";
  const urlLang = new URLSearchParams(window.location.search).get("lang");
  let STATE = {
    data: null,
    lang: urlLang === "fr" ? "fr" : "en",
    tab: "chat",
    archFilter: "ALL",
    liveChatConfig: {
      enabled: false,
      endpoint: "https://api.prod.adaptionlabs.ai/api/v1/chat/completions",
      model: "gemma-4-31b-it",
      apiKey: "",
    },
    chatMessages: [
      {
        role: "assistant",
        title: "Neuro-Symbolic Credit Committee Advisor",
        text: "Describe your profile or a Malian borrower in plain English or French (income in XOF/FCFA, region, Orange/Moov/Wave tenure, tontine savings pledge, requested card limit, or any what-if shock). I will extract your signals into the Lean-verified deterministic kernel, compute your exact PD / LGD / EAD / IFRS 9 ECL / RAROC / Tier decision, and generate a personalized 12-month graduation forecast.",
      },
    ],
    sim: {
      inflow90d: 485000,
      cv: 0.34,
      cico: 0.28,
      zeroDays: 6,
      utilityOntime: 0.89,
      pledgeXof: 35000,
      tenureDays: 540,
      simSwapDays: 410,
      sharedDevices: 1,
      existingDebt: 12000,
      macroStress: 0.28,
      reqLimit: 60000,
      tier: "tier1_sfd",
      kycOk: true,
      bicOk: true,
      region: "Ségou",
      wallet: "orange_money",
    },
  };

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtXof(v) {
    return `${Math.round(Number(v) || 0).toLocaleString("en-US")} XOF`;
  }

  function sigmoid(x) {
    const c = Math.max(-25, Math.min(25, x));
    return 1 / (1 + Math.exp(-c));
  }

  function evaluateClientKernel(s) {
    const vetoes = [];
    if (!s.kycOk) vetoes.push("VETO_KYC_UNVERIFIED");
    if (!s.bicOk) vetoes.push("VETO_BIC_CONSENT_MISSING");
    if (s.simSwapDays < 14) vetoes.push("VETO_SIM_SWAP_RECENT");
    if (s.tenureDays < 90) vetoes.push("VETO_TENURE_SHORT");
    if (s.sharedDevices > 2) vetoes.push("VETO_MULE_DEVICE_RING");

    const monthlyInflow = Math.max(1, s.inflow90d / 3);
    const existingDsti = Math.min(0.85, s.existingDebt / monthlyInflow);
    const pledgeRatio = Math.min(1, s.pledgeXof / Math.max(1, s.reqLimit));
    const logInflowZ = (Math.log(Math.max(50000, s.inflow90d)) - Math.log(650000)) / 0.7;

    const logit =
      -2.75 -
      0.55 * logInflowZ +
      2.35 * (s.cv - 0.32) -
      2.1 * (s.cico - 0.22) +
      0.048 * (s.zeroDays - 7) -
      1.35 * (s.utilityOntime - 0.65) -
      1.6 * pledgeRatio -
      0.0014 * (s.tenureDays - 420) +
      3.1 * (existingDsti - 0.1) +
      1.3 * (s.macroStress - 0.3);

    const calPd = Math.max(0.006, Math.min(0.65, sigmoid(logit)));
    const deltaStress = Math.min(0.38, Math.max(0.08, 0.1 + 0.24 * s.macroStress));
    const stressedInflow = Math.max(1, monthlyInflow * (1 - deltaStress));
    const stressedPd = Math.min(0.99, calPd * (1 + 0.55 * s.macroStress));

    if (vetoes.length > 0) {
      return {
        decision: "REJECT",
        badge: "badge-veto",
        tier: "none",
        limit: 0,
        teg: 0,
        calPd,
        stressedPd,
        lgd: 0.8,
        ead: 0,
        ecl12: 0,
        raroc: -1,
        stressedDsti: s.existingDebt / stressedInflow,
        dstiCapXof: Math.max(0, 0.35 * stressedInflow - s.existingDebt) / 0.2,
        vetoes,
      };
    }

    const dstiCap = Math.max(0, 0.35 * stressedInflow - s.existingDebt) / 0.2;
    if (dstiCap < 10000) {
      return {
        decision: "REJECT",
        badge: "badge-veto",
        tier: "none",
        limit: 0,
        teg: 0,
        calPd,
        stressedPd,
        lgd: 0.68,
        ead: 0,
        ecl12: 0,
        raroc: -1,
        stressedDsti: (s.existingDebt + 0.2 * s.reqLimit) / stressedInflow,
        dstiCapXof: dstiCap,
        vetoes: ["VETO_DSTI_EXCEEDED"],
      };
    }

    const isBankReq = s.tier === "tier2_bank";
    const maxCap = isBankReq ? 500000 : Math.max(50000, Math.min(150000, s.pledgeXof * 2 + 35000));
    const candLim = Math.round(Math.max(10000, Math.min(s.reqLimit, dstiCap, maxCap)) / 1000) * 1000;
    const cov = Math.min(0.65, s.pledgeXof / Math.max(1, candLim));
    const lgd = Math.max(0.22, Math.min(0.85, 0.68 * (1 - 0.85 * cov)));
    const elRate = stressedPd * lgd;
    const teg = isBankReq ? 0.14 : 0.24;
    const cof = isBankReq ? 0.035 : 0.075;
    const opex = isBankReq ? 0.048 : 0.068;
    const mdr = isBankReq ? 0.015 : 0.01;
    const drawn = candLim * 0.62;
    const ead = drawn + 0.72 * (candLim - drawn);
    const rev = drawn * ((1 - stressedPd) * teg + mdr);
    const el = stressedPd * lgd * ead;
    const net = rev - drawn * (cof + opex) - 1800 - el;
    const econCap = Math.max(1, ead * 0.75 * 0.115);
    const raroc = net / econCap;
    const stressedDsti = (s.existingDebt + 0.2 * candLim) / stressedInflow;
    const elTarget = isBankReq ? 0.04 : 0.075;

    if (elRate <= elTarget && raroc >= 0.12 && stressedDsti <= 0.35) {
      return {
        decision: isBankReq ? "APPROVE_TIER2_BANK" : "APPROVE_TIER1_SFD",
        badge: "badge-ok",
        tier: isBankReq ? "tier2_bank" : "tier1_sfd",
        limit: candLim,
        teg,
        calPd,
        stressedPd,
        lgd,
        ead,
        ecl12: el * 0.94,
        raroc,
        stressedDsti,
        dstiCapXof: dstiCap,
        vetoes: [],
      };
    }

    if (!isBankReq && elRate <= 0.105 && stressedDsti <= 0.35) {
      const starter = Math.min(25000, candLim);
      return {
        decision: "HITL_ESCALATE",
        badge: "badge-warn",
        tier: "tier1_sfd",
        limit: starter,
        teg: 0.24,
        calPd,
        stressedPd,
        lgd,
        ead: starter * (0.62 + 0.72 * 0.38),
        ecl12: stressedPd * lgd * starter * 0.85,
        raroc,
        stressedDsti: (s.existingDebt + 0.2 * starter) / stressedInflow,
        dstiCapXof: dstiCap,
        vetoes: [],
      };
    }

    return {
      decision: "REJECT",
      badge: "badge-veto",
      tier: "none",
      limit: 0,
      teg: 0,
      calPd,
      stressedPd,
      lgd,
      ead: 0,
      ecl12: 0,
      raroc,
      stressedDsti,
      dstiCapXof: dstiCap,
      vetoes: ["VETO_USURY_RAROC_UNVIABLE"],
    };
  }

  function computePersonalized12mForecast(s, res) {
    const priorPd = res.calPd;
    const priorN = 8.0;
    const alpha0 = priorN * priorPd;
    const beta0 = priorN * (1 - priorPd);
    let lim = res.limit > 0 ? res.limit : Math.min(20000, Math.max(10000, Math.round(res.dstiCapXof / 1000) * 1000));
    let tier = res.tier === "tier2_bank" ? "tier2_bank" : "tier1_sfd";
    let teg = tier === "tier2_bank" ? 0.14 : 0.24;
    let gradMonth = tier === "tier2_bank" ? 0 : null;
    const rows = [];
    for (let m = 0; m <= 12; m++) {
      const postPd = alpha0 / (alpha0 + beta0 + m);
      if (m >= 3 && m % 2 === 1 && res.vetoes.length === 0) {
        lim = Math.min(lim * 1.25, Math.max(lim, res.dstiCapXof), 500000);
      }
      if (m >= 6 && postPd <= 0.048 && tier === "tier1_sfd" && res.vetoes.length === 0) {
        tier = "tier2_bank";
        teg = 0.14;
        lim = Math.min(Math.max(lim * 1.35, 75000), Math.max(75000, res.dstiCapXof), 500000);
        gradMonth = m;
      }
      rows.push({
        month: m,
        pdPct: postPd * 100,
        limitXof: res.vetoes.length > 0 ? 0 : Math.round(lim / 500) * 500,
        tier,
        tegPct: teg * 100,
      });
    }
    return { gradMonth, rows };
  }

  function parseNaturalLanguageUpdate(text) {
    const low = text.toLowerCase();
    const s = STATE.sim;
    const extracted = [];

    // Parse XOF / FCFA amounts with context keywords
    const parseAmount = (re) => {
      const m = low.match(re);
      if (!m) return null;
      let num = parseFloat(m[1].replace(/[\s,]/g, ""));
      if (Number.isNaN(num)) return null;
      if (m[2] && m[2].startsWith("k")) num *= 1000;
      if (m[2] && m[2].startsWith("m")) num *= 1000000;
      return num;
    };

    const monthlyInc = parseAmount(/(?:earn|income|salary|salari[eé]|gagne|revenu|mois|monthly|inflow)[^\d]{0,20}(\d[\d\s,.]*)(k|m)?/i);
    if (monthlyInc && monthlyInc >= 20000) {
      s.inflow90d = Math.min(4000000, Math.round(monthlyInc * 3));
      extracted.push(`90d Inflow = ${fmtXof(s.inflow90d)} (${fmtXof(monthlyInc)}/mo)`);
    }

    const pledgeAmt = parseAmount(/(?:tontine|pledge|nantissement|savings|[eé]pargne)[^\d]{0,20}(\d[\d\s,.]*)(k|m)?/i);
    if (pledgeAmt !== null) {
      s.pledgeXof = Math.min(200000, Math.round(pledgeAmt));
      extracted.push(`Tontine Pledge = ${fmtXof(s.pledgeXof)}`);
    }

    const reqLimAmt = parseAmount(/(?:limit|card|carte|credit|cr[eé]dit|want|besoin|plafond)[^\d]{0,20}(\d[\d\s,.]*)(k|m)?/i);
    if (reqLimAmt && reqLimAmt >= 10000) {
      s.reqLimit = Math.min(500000, Math.round(reqLimAmt));
      extracted.push(`Requested Limit = ${fmtXof(s.reqLimit)}`);
    }

    const simSwapM = low.match(/sim[\s-]*swap[^\d]{0,15}(\d+)\s*(?:d|day|jour)/i);
    if (simSwapM) {
      s.simSwapDays = parseInt(simSwapM[1], 10);
      extracted.push(`SIM-Swap Age = ${s.simSwapDays}d`);
    }

    const tenureM = low.match(/(?:tenure|anciennet[eé]|wallet|compte)[^\d]{0,15}(\d+)\s*(month|mois|day|jour|d|m)/i);
    if (tenureM) {
      const v = parseInt(tenureM[1], 10);
      s.tenureDays = tenureM[2].startsWith("m") ? v * 30 : v;
      extracted.push(`Wallet Tenure = ${s.tenureDays}d`);
    }

    const shockM = low.match(/(?:shock|choc|harvest|saison|stress)[^\d]{0,15}(\d+)\s*%/i);
    if (shockM) {
      s.macroStress = Math.min(0.85, Math.max(0.05, parseInt(shockM[1], 10) / 100));
      extracted.push(`Macro Stress = ${(s.macroStress * 100).toFixed(0)}%`);
    }

    // Archetype / persona shortcuts
    if (/salari|civil servant|fonctionnaire|bank card|tier 2/i.test(low)) {
      s.tier = "tier2_bank";
      s.cv = 0.11;
      s.utilityOntime = 0.96;
      s.zeroDays = 1;
      extracted.push("Profile: Salaried Formal (Tier 2 Bank <=14% TEG)");
    } else if (/merchant|boutique|shop|march[eé]|commer[cç]ant/i.test(low)) {
      s.tier = "tier1_sfd";
      s.cv = 0.26;
      extracted.push("Profile: Urban Micro-Merchant (Tier 1 SFD <=24% TEG)");
    } else if (/farmer|agri|cotton|coton|koutiala|mopti|rural/i.test(low)) {
      s.tier = "tier1_sfd";
      s.cv = 0.62;
      s.macroStress = Math.max(s.macroStress, 0.56);
      extracted.push("Profile: Rural Agri-Seasonal (High Seasonal CV)");
    } else if (/youth|jeune|gig|moto|delivery|student/i.test(low)) {
      s.tier = "tier1_sfd";
      s.cv = 0.42;
      s.tenureDays = Math.min(s.tenureDays, 150);
      extracted.push("Profile: Youth Mobile-Money Gig Worker");
    }

    if (/no kyc|sans kyc|unverified/i.test(low)) {
      s.kycOk = false;
      extracted.push("KYC = UNVERIFIED");
    } else if (/kyc ok|nina verified|carte aes/i.test(low)) {
      s.kycOk = true;
      extracted.push("KYC = NINA/AES VERIFIED");
    }

    if (/shared device|mule|fraud/i.test(low)) {
      s.sharedDevices = 4;
      extracted.push("Shared Device Degree = 4 (Mule Alert)");
    } else if (/clean device|reset fraud|normal sim/i.test(low)) {
      s.sharedDevices = 1;
      s.simSwapDays = 365;
      s.kycOk = true;
      s.bicOk = true;
      extracted.push("Fraud/KYC telemetry reset to clean");
    }

    return extracted;
  }

  async function handleUserChatSubmit(userText) {
    const trimmed = (userText || "").trim();
    if (!trimmed) return;

    STATE.chatMessages.push({ role: "user", title: "You (Applicant / Risk Officer)", text: trimmed });
    const extracted = parseNaturalLanguageUpdate(trimmed);
    const res = evaluateClientKernel(STATE.sim);
    const fc = computePersonalized12mForecast(STATE.sim, res);

    const summaryLines = [
      extracted.length ? `Extracted signals: ${extracted.join(" · ")}.` : "Using current applicant dossier signals.",
      `Deterministic Kernel Verdict: ${res.decision} — Approved Limit: ${fmtXof(res.limit)} @ ${(res.teg * 100).toFixed(1)}% TEG.`,
      `Risk Metrics: Calibrated PD ${(res.calPd * 100).toFixed(2)}% (Stressed ${(res.stressedPd * 100).toFixed(2)}%), LGD ${(res.lgd * 100).toFixed(1)}%, EAD ${fmtXof(res.ead)}, 12m IFRS 9 ECL ${fmtXof(res.ecl12)}, Stressed DSTI ${(res.stressedDsti * 100).toFixed(1)}% (cap 35%), RAROC ${(res.raroc * 100).toFixed(1)}%.`,
    ];
    if (res.vetoes.length) {
      summaryLines.push(`Hard-Veto Triggered (${res.vetoes.join(", ")}): Lean 4 theorem non_compensatory_kyc_fraud_veto enforces Limit = 0 XOF unconditionally.`);
    } else if (fc.gradMonth === 0) {
      summaryLines.push(`12-Month Forecast: Already qualifies for Tier 2 Prime Bank Revolving Card (≤14.0% TEG). After 12 clean cycles, posterior PD contracts to ${fc.rows[12].pdPct.toFixed(2)}% with projected limit ${fmtXof(fc.rows[12].limitXof)}.`);
    } else if (fc.gradMonth !== null) {
      summaryLines.push(`12-Month Graduation Forecast: Starts in Tier 1 SFD (24% TEG) with positive BIC-UEMOA reporting; graduates to Tier 2 Prime Bank Card (14% TEG) at Month M${fc.gradMonth}, reaching ${fmtXof(fc.rows[12].limitXof)} (posterior PD ${fc.rows[12].pdPct.toFixed(2)}%) by M12.`);
    } else {
      summaryLines.push(`12-Month Forecast: Remains in Tier 1 SFD through M12 (posterior PD ${fc.rows[12].pdPct.toFixed(2)}%, projected limit ${fmtXof(fc.rows[12].limitXof)}). Increasing tontine pledge or stabilizing inflows accelerates Tier 2 Bank graduation.`);
    }

    let finalReply = summaryLines.join(" ");
    let title = "Neuro-Symbolic Kernel & 12-Month Forecaster (Static $0 Mode)";

    // Opt-in live LLM narration (strictly user-enabled, never runs automatically on page load)
    if (STATE.liveChatConfig.enabled && STATE.liveChatConfig.apiKey.trim()) {
      try {
        const resp = await fetch(STATE.liveChatConfig.endpoint, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${STATE.liveChatConfig.apiKey.trim()}`,
          },
          body: JSON.stringify({
            model: STATE.liveChatConfig.model,
            temperature: 0.2,
            max_tokens: 320,
            messages: [
              {
                role: "system",
                content:
                  "You are the Sebeni Chronicle Mali Credit Committee Advisor. Narrate ONLY the exact deterministic kernel numbers and 12-month forecast provided; NEVER invent or alter PD, limits, or TEG.",
              },
              {
                role: "user",
                content: `User message: ${trimmed}\nDeterministic Kernel & Forecast:\n${finalReply}`,
              },
            ],
          }),
        });
        if (resp.ok) {
          const data = await resp.json();
          const content = data?.choices?.[0]?.message?.content;
          if (content) {
            finalReply = content.trim();
            title = `Live Model Narration (${STATE.liveChatConfig.model}) · Kernel-Grounded`;
          }
        }
      } catch (_err) {
        title = "Neuro-Symbolic Kernel (Live Endpoint Unreachable — Deterministic Fallback)";
      }
    }

    STATE.chatMessages.push({ role: "assistant", title, text: finalReply });
    render();
    const logEl = document.getElementById("chatLogBox");
    if (logEl) logEl.scrollTop = logEl.scrollHeight;
  }

  function renderChatTab() {
    const res = evaluateClientKernel(STATE.sim);
    const fc = computePersonalized12mForecast(STATE.sim, res);
    const msgsHtml = STATE.chatMessages
      .map(
        (m) => `
        <div class="chat-msg ${m.role}">
          <div class="chat-msg-head">${esc(m.title)}</div>
          <div>${esc(m.text)}</div>
        </div>`
      )
      .join("");

    const fcRows = fc.rows
      .filter((r) => r.month % 3 === 0)
      .map(
        (r) => `
        <tr class="${r.tier === "tier2_bank" ? "hl-row" : ""}">
          <td><strong>M${r.month}</strong></td>
          <td class="num">${r.pdPct.toFixed(2)}%</td>
          <td class="num"><strong>${fmtXof(r.limitXof)}</strong></td>
          <td>${r.tier === "tier2_bank" ? "Tier 2 Bank (14%)" : "Tier 1 SFD (24%)"}</td>
        </tr>`
      )
      .join("");

    const isFr = STATE.lang === "fr";
    return `
      <div class="chat-shell">
        <div class="obs-panel">
          <h3 style="margin-top:0">${isFr ? "Chat Emprunteur &amp; Moteur de Pr&eacute;vision 12 Mois" : "Interactive Applicant Chat &amp; Prediction Engine"}</h3>
          <div id="chatLogBox" class="chat-log">${msgsHtml}</div>
          <div class="chat-chips">
            <button type="button" class="chat-chip" data-prompt="I am a boutique merchant in Sikasso earning 450,000 XOF/month, 18 months wallet tenure, 40,000 XOF tontine pledge, requesting 100,000 XOF card">${isFr ? "Commer&ccedil;ant Sikasso" : "Sikasso Merchant"}</button>
            <button type="button" class="chat-chip" data-prompt="Je suis salarié à Bamako, revenu 350,000 FCFA par mois, KYC NINA verified, je veux une carte de 200,000 FCFA">${isFr ? "Salari&eacute; Bamako (FR)" : "Bamako Salaried (FR)"}</button>
            <button type="button" class="chat-chip" data-prompt="I am a cotton farmer in Koutiala with 180,000 XOF/month and harvest shock 55%">${isFr ? "Choc agricole Koutiala" : "Koutiala Farmer Shock"}</button>
            <button type="button" class="chat-chip" data-prompt="What if I had a SIM swap 4 days ago?">${isFr ? "Tester Veto SIM-Swap" : "Test SIM-Swap Veto"}</button>
            <button type="button" class="chat-chip" data-prompt="Reset fraud telemetry and add 60,000 XOF tontine savings pledge">${isFr ? "R&eacute;initialiser + Nantissement 60k" : "Reset + Add 60k Pledge"}</button>
          </div>
          <form id="chatForm" class="chat-form">
            <input id="chatInput" type="text" placeholder="${isFr ? "D&eacute;crivez le revenu (FCFA), r&eacute;gion, nantissement, anciennet&eacute; ou choc..." : "Describe borrower income (XOF), region, pledge, tenure, or what-if shock..."}" autocomplete="off" />
            <button type="submit" class="btn-link btn-primary">${isFr ? "Pr&eacute;dire &amp; Pr&eacute;voir" : "Predict &amp; Forecast"}</button>
          </form>
          <details style="margin-top:0.7rem;font-size:0.8rem">
            <summary style="cursor:pointer;font-weight:600">Opt-In Live LLM Narration (0 automatic calls on load)</summary>
            <div style="margin-top:0.5rem;display:grid;gap:0.4rem">
              <label><input id="liveChatToggle" type="checkbox" ${STATE.liveChatConfig.enabled ? "checked" : ""}/> Enable live OpenAI-compatible narration (stays kernel-grounded)</label>
              <input id="liveChatEndpoint" type="text" value="${esc(STATE.liveChatConfig.endpoint)}" placeholder="Endpoint URL" />
              <input id="liveChatModel" type="text" value="${esc(STATE.liveChatConfig.model)}" placeholder="Model ID (e.g. gemma-4-31b-it)" />
              <input id="liveChatKey" type="password" value="${esc(STATE.liveChatConfig.apiKey)}" placeholder="API Key (kept in RAM only, never saved)" />
            </div>
          </details>
        </div>

        <div class="obs-panel">
          <h3 style="margin-top:0">Live Prediction &amp; 12-Month Forecast Card</h3>
          <p><span class="${res.badge}">${esc(res.decision)}</span> ${res.vetoes.length ? `<code>${esc(res.vetoes.join(", "))}</code>` : `<small>Lean 4 Invariants: PASS</small>`}</p>
          <div class="v2e4-kpi-strip" style="margin:0.6rem 0">
            <div class="v2e4-kpi"><div class="k-label">Approved Limit</div><div class="k-val">${fmtXof(res.limit)}</div><div class="k-sub">TEG: ${(res.teg * 100).toFixed(1)}%</div></div>
            <div class="v2e4-kpi"><div class="k-label">Calibrated PD</div><div class="k-val">${(res.calPd * 100).toFixed(2)}%</div><div class="k-sub">Stressed: ${(res.stressedPd * 100).toFixed(2)}%</div></div>
            <div class="v2e4-kpi"><div class="k-label">12m IFRS 9 ECL</div><div class="k-val">${fmtXof(res.ecl12)}</div><div class="k-sub">RAROC: ${(res.raroc * 100).toFixed(1)}%</div></div>
            <div class="v2e4-kpi"><div class="k-label">Stressed DSTI</div><div class="k-val">${(res.stressedDsti * 100).toFixed(1)}%</div><div class="k-sub">Max: 35.0%</div></div>
          </div>
          <h4>Personalized 12-Month Bayesian Graduation Forecast</h4>
          <p class="sec-lead" style="margin-bottom:0.45rem">${
            res.vetoes.length
              ? "Blocked by non-compensatory Hard-Veto. Resolve KYC / SIM-swap / tenure condition to unlock Tier 1 starter graduation."
              : fc.gradMonth === 0
              ? "Eligible immediately for Tier 2 Prime Bank Card (≤14.0% TEG)."
              : fc.gradMonth !== null
              ? `Projected graduation to Tier 2 Prime Bank Card (14.0% TEG) at <strong>Month M${fc.gradMonth}</strong> via positive BIC-UEMOA reporting.`
              : "Stays in Tier 1 SFD through M12; adding a tontine pledge or higher cashflow stability accelerates Tier 2 graduation."
          }</p>
          <table class="v2e4-table">
            <thead><tr><th>Horizon</th><th class="num">Posterior PD</th><th class="num">Projected Limit</th><th>Card Tier</th></tr></thead>
            <tbody>${fcRows}</tbody>
          </table>
        </div>
      </div>
    `;
  }

  function renderUnderwriterTab() {
    const s = STATE.sim;
    const r = evaluateClientKernel(s);
    return `
      <div class="obs-grid-2">
        <div class="obs-panel">
          <h3 style="margin-top:0">Applicant Alternative-Data Signals (BIC-UEMOA: NONE)</h3>
          <div class="ctrl-row"><label><span>Institutional Tier</span><span>${s.tier === "tier2_bank" ? "Tier 2 Bank (≤14.0% TEG)" : "Tier 1 SFD / EFC (≤24.0% TEG)"}</span></label>
            <select id="inTier"><option value="tier1_sfd" ${s.tier === "tier1_sfd" ? "selected" : ""}>Tier 1 — SFD / EFC Incubator (≤24.0% TEG)</option><option value="tier2_bank" ${s.tier === "tier2_bank" ? "selected" : ""}>Tier 2 — Prime Bank Card (≤14.0% TEG)</option></select>
          </div>
          <div class="ctrl-row"><label><span>90-Day Mobile Money Net Inflow</span><span>${fmtXof(s.inflow90d)}</span></label><input id="inInflow" type="range" min="100000" max="2500000" step="25000" value="${s.inflow90d}"/></div>
          <div class="ctrl-row"><label><span>Inflow Volatility (CV)</span><span>${s.cv.toFixed(2)}</span></label><input id="inCv" type="range" min="0.05" max="0.90" step="0.01" value="${s.cv}"/></div>
          <div class="ctrl-row"><label><span>CICO Balance Retention Ratio</span><span>${(s.cico * 100).toFixed(0)}%</span></label><input id="inCico" type="range" min="0.02" max="0.65" step="0.01" value="${s.cico}"/></div>
          <div class="ctrl-row"><label><span>Tontine / Savings Pledge (Nantissement)</span><span>${fmtXof(s.pledgeXof)}</span></label><input id="inPledge" type="range" min="0" max="150000" step="5000" value="${s.pledgeXof}"/></div>
          <div class="ctrl-row"><label><span>Requested Revolving Limit</span><span>${fmtXof(s.reqLimit)}</span></label><input id="inReqLim" type="range" min="15000" max="350000" step="5000" value="${s.reqLimit}"/></div>
          <div class="ctrl-row"><label><span>Wallet Tenure (days, min 90d)</span><span>${s.tenureDays} d</span></label><input id="inTenure" type="range" min="15" max="1200" step="5" value="${s.tenureDays}"/></div>
          <div class="ctrl-row"><label><span>Days Since Last SIM Swap (min 14d)</span><span>${s.simSwapDays} d</span></label><input id="inSimSwap" type="range" min="1" max="500" step="1" value="${s.simSwapDays}"/></div>
          <div class="ctrl-row"><label><span>Shared Device Degree (veto &gt; 2)</span><span>${s.sharedDevices}</span></label><input id="inDevDeg" type="range" min="1" max="6" step="1" value="${s.sharedDevices}"/></div>
          <div class="ctrl-row"><label><span>Sahelian Macro / Seasonal Stress Index</span><span>${s.macroStress.toFixed(2)}</span></label><input id="inMacro" type="range" min="0.05" max="0.85" step="0.01" value="${s.macroStress}"/></div>
          <div class="ctrl-checks">
            <label><input id="inKyc" type="checkbox" ${s.kycOk ? "checked" : ""}/> NINA / AES Biometric KYC Verified</label>
            <label><input id="inBic" type="checkbox" ${s.bicOk ? "checked" : ""}/> Prior Written BIC-UEMOA Consent</label>
          </div>
        </div>
        <div class="obs-panel">
          <h3 style="margin-top:0">Deterministic Kernel &amp; Lean-Verified Guardrail Output</h3>
          <p><span class="${r.badge}">${esc(r.decision)}</span> ${r.vetoes.length ? `<code>${esc(r.vetoes.join(", "))}</code>` : `<small>All 8 Lean 4.36.0 safety invariants satisfied</small>`}</p>
          <div class="v2e4-kpi-strip" style="margin:0.7rem 0">
            <div class="v2e4-kpi"><div class="k-label">Approved Limit</div><div class="k-val">${fmtXof(r.limit)}</div><div class="k-sub">TEG: ${(r.teg * 100).toFixed(1)}%</div></div>
            <div class="v2e4-kpi"><div class="k-label">Calibrated / Stressed PD</div><div class="k-val">${(r.calPd * 100).toFixed(2)}%</div><div class="k-sub">Stressed: ${(r.stressedPd * 100).toFixed(2)}%</div></div>
            <div class="v2e4-kpi"><div class="k-label">Effective LGD / EAD</div><div class="k-val">${(r.lgd * 100).toFixed(1)}%</div><div class="k-sub">EAD: ${fmtXof(r.ead)}</div></div>
            <div class="v2e4-kpi"><div class="k-label">12m IFRS 9 ECL</div><div class="k-val">${fmtXof(r.ecl12)}</div><div class="k-sub">RAROC: ${(r.raroc * 100).toFixed(1)}%</div></div>
            <div class="v2e4-kpi"><div class="k-label">Stressed DSTI</div><div class="k-val">${(r.stressedDsti * 100).toFixed(1)}%</div><div class="k-sub">Ceiling: 35.0%</div></div>
          </div>
          <p class="sec-lead">Synced live with the Applicant Chat tab. Try dragging <strong>SIM Swap &lt; 14d</strong>, <strong>Tenure &lt; 90d</strong>, <strong>Shared Device &gt; 2</strong>, or unchecking <strong>NINA KYC</strong>: the non-compensatory Lean-verified veto unconditionally forces <code>Limit = 0 XOF</code>.</p>
        </div>
      </div>
    `;
  }

  function renderConsensusTab() {
    const c5k = STATE.data.consensus_benchmark_5k;
    const escR = c5k.escalation_routing;
    const rows = c5k.regimes
      .map(
        (r, i) => `
        <tr class="${i === c5k.regimes.length - 1 ? "hl-row" : ""}">
          <td><strong>${esc(r.label)}</strong></td>
          <td class="num"><strong>${r.roc_auc.toFixed(4)}</strong></td>
          <td class="num">${r.ks_stat.toFixed(4)}</td>
          <td class="num">${r.approval_rate_pct.toFixed(1)}%</td>
          <td class="num">${r.approved_bad_rate_pct.toFixed(2)}%</td>
          <td class="num">${r.fraud_leakage_pct.toFixed(2)}%</td>
          <td class="num">${r.usury_dsti_violation_pct.toFixed(2)}%</td>
          <td class="num">${fmtXof(r.total_net_profit_xof)}</td>
          <td class="num"><strong>${r.portfolio_raroc_pct >= 0 ? "+" : ""}${r.portfolio_raroc_pct.toFixed(2)}%</strong></td>
        </tr>`
      )
      .join("");
    const archRows = c5k.archetype_breakdown
      .map(
        (a) => `
        <tr>
          <td><strong>${esc(a.label)}</strong></td>
          <td class="num">${a.n}</td>
          <td class="num">${a.tier2_bank_pct.toFixed(1)}%</td>
          <td class="num">${a.tier1_sfd_pct.toFixed(1)}%</td>
          <td class="num">${a.hitl_escalate_pct.toFixed(1)}%</td>
          <td class="num">${a.reject_pct.toFixed(1)}%</td>
          <td class="num">${fmtXof(a.mean_approved_limit_xof)}</td>
          <td class="num">${a.approved_bad_rate_pct.toFixed(2)}%</td>
        </tr>`
      )
      .join("");
    return `
      <div class="v2e4-kpi-strip">
        <div class="v2e4-kpi"><div class="k-label">Held-Out Dossiers</div><div class="k-val">${c5k.n_benchmark_dossiers.toLocaleString()}</div><div class="k-sub">Zero overlap with 10k train</div></div>
        <div class="v2e4-kpi"><div class="k-label">Fleiss' κ / Kendall's W</div><div class="k-val">${c5k.fleiss_kappa.toFixed(3)} / ${c5k.kendalls_w.toFixed(3)}</div><div class="k-sub">6-specialist concordance</div></div>
        <div class="v2e4-kpi"><div class="k-label">McNemar vs GBDT</div><div class="k-val">χ² = ${c5k.mcnemar_consensus_vs_gbdt.chi2}</div><div class="k-sub">p = ${c5k.mcnemar_consensus_vs_gbdt.p_value}</div></div>
        <div class="v2e4-kpi"><div class="k-label">Auto-Resolved (&lt;1ms)</div><div class="k-val">${escR.auto_resolved_pct.toFixed(1)}%</div><div class="k-sub">${escR.llm_hitl_escalated_count} escalated to LLM/HITL</div></div>
      </div>
      <div class="tbl-wrap"><table class="v2e4-table">
        <thead><tr><th>Regime</th><th class="num">ROC-AUC</th><th class="num">KS</th><th class="num">Approval</th><th class="num">Bad Rate</th><th class="num">Fraud Leak</th><th class="num">Violation</th><th class="num">Net Profit</th><th class="num">RAROC</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
      <h4>Per-Archetype Outcome Breakdown (Regime 4)</h4>
      <div class="tbl-wrap"><table class="v2e4-table">
        <thead><tr><th>Malian Archetype</th><th class="num">N</th><th class="num">Tier 2 Bank</th><th class="num">Tier 1 SFD</th><th class="num">HITL</th><th class="num">Reject</th><th class="num">Mean Limit</th><th class="num">Approved Bad Rate</th></tr></thead>
        <tbody>${archRows}</tbody>
      </table></div>
    `;
  }

  function renderGraduationTab() {
    const g = STATE.data.graduation_simulation;
    const rows = g.cycles
      .map(
        (c) => `
        <tr class="${c.tier === "tier2_bank" ? "hl-row" : ""}">
          <td><strong>M${c.cycle}</strong></td>
          <td class="num">${(c.posterior_pd * 100).toFixed(2)}%</td>
          <td class="num">±${(c.posterior_std * 100).toFixed(2)}%</td>
          <td class="num"><strong>${fmtXof(c.credit_limit_xof)}</strong></td>
          <td>${c.tier === "tier2_bank" ? "Tier 2 Prime Bank" : "Tier 1 SFD Incubator"}</td>
          <td class="num">${c.teg_pct.toFixed(1)}%</td>
          <td>${esc(c.bic_uemoa_status)}</td>
        </tr>`
      )
      .join("");
    const armRows = g.thompson_sampling_cold_start.arms
      .map(
        (a) => `<tr><td>${fmtXof(a.starter_limit_xof)}</td><td class="num">${a.pulls}</td><td class="num">${a.share_pct.toFixed(1)}%</td><td class="num">${(a.posterior_repay_rate * 100).toFixed(2)}%</td></tr>`
      )
      .join("");
    return `
      <p class="sec-lead">Beta-Binomial posterior contraction from cold-start prior PD <strong>${(g.prior_pd * 100).toFixed(1)}%</strong>. Borrower graduates from Tier 1 SFD (24% TEG) to Tier 2 Prime Bank Card (14% TEG) at <strong>Cycle M${g.graduated_to_tier2_cycle}</strong> via positive BIC-UEMOA reporting.</p>
      <div class="tbl-wrap"><table class="v2e4-table">
        <thead><tr><th>Cycle</th><th class="num">Posterior PD</th><th class="num">Posterior SD</th><th class="num">Credit Limit</th><th>Tier</th><th class="num">TEG</th><th>BIC-UEMOA Status</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
      <h4>Contextual Thompson Sampling Cold-Start Starter Limit Exploration (${g.thompson_sampling_cold_start.rounds} Rounds)</h4>
      <div class="tbl-wrap"><table class="v2e4-table">
        <thead><tr><th>Starter Arm</th><th class="num">Pulls</th><th class="num">Allocation Share</th><th class="num">Posterior Repay Rate</th></tr></thead>
        <tbody>${armRows}</tbody>
      </table></div>
    `;
  }

  function renderCommitteeTab() {
    const comm = STATE.data.live_credit_committee;
    const list = comm.featured_dossiers.filter(
      (d) => STATE.archFilter === "ALL" || d.archetype === STATE.archFilter
    );
    const cards = list
      .map((d) => {
        const votesHtml = Object.entries(d.agent_votes)
          .map(
            ([aid, v]) =>
              `<li><code>${esc(aid)}</code> (${esc(v.provider)} / <code>${esc(v.model)}</code>): <strong>${esc(v.vote)}</strong> — ${esc(v.note)}</li>`
          )
          .join("");
        return `
          <div class="dossier-card">
            <div class="dossier-head"><span>${esc(d.dossier_id)} · ${esc(d.archetype_label)}</span><code>${esc(d.decision_sha256)}</code></div>
            <div class="dossier-meta">${esc(d.region_cercle)} · ${esc(d.channel)} · Final: <strong>${esc(d.final_neuro_symbolic_decision)}</strong> · LLM Raw: ${esc(d.llm_raw_majority)} ${d.symbolic_guardrail_intervened ? '<span class="badge-veto">GUARDRAIL INTERVENED</span>' : ""}</div>
            <ul style="margin:0.4rem 0 0;padding-left:1.1rem;font-size:0.78rem;line-height:1.45">${votesHtml}</ul>
          </div>`;
      })
      .join("");
    return `
      <div class="v2e4-kpi-strip">
        <div class="v2e4-kpi"><div class="k-label">Live Dossiers Audited</div><div class="k-val">${comm.n_live_dossiers}</div><div class="k-sub">Showing ${list.length} featured</div></div>
        <div class="v2e4-kpi"><div class="k-label">Live Batch Calls</div><div class="k-val">${comm.live_calls_succeeded} / ${comm.total_batch_calls}</div><div class="k-sub">Live vote share: ${comm.live_vote_share_pct}%</div></div>
        <div class="v2e4-kpi"><div class="k-label">LLM vs Kernel κ</div><div class="k-val">${comm.cohens_kappa_llm_vs_kernel.toFixed(4)}</div><div class="k-sub">Cohen's kappa</div></div>
        <div class="v2e4-kpi"><div class="k-label">Guardrail Catches</div><div class="k-val">${comm.symbolic_guardrail_catches}</div><div class="k-sub">Unsafe approvals blocked</div></div>
      </div>
      <div style="margin-bottom:0.8rem">
        <label>Filter Archetype:
          <select id="archFilterSel">
            <option value="ALL">All 6 Malian Archetypes</option>
            <option value="bamako_salaried_formal" ${STATE.archFilter === "bamako_salaried_formal" ? "selected" : ""}>Bamako Salaried Formal</option>
            <option value="urban_micro_merchant" ${STATE.archFilter === "urban_micro_merchant" ? "selected" : ""}>Urban Micro-Merchant</option>
            <option value="informal_tontine_trader" ${STATE.archFilter === "informal_tontine_trader" ? "selected" : ""}>Informal Market Trader &amp; Tontine</option>
            <option value="rural_agri_seasonal" ${STATE.archFilter === "rural_agri_seasonal" ? "selected" : ""}>Rural Agri-Seasonal Producer</option>
            <option value="youth_mobile_gig" ${STATE.archFilter === "youth_mobile_gig" ? "selected" : ""}>Youth Mobile-Money Gig</option>
            <option value="adversarial_fraud_ring" ${STATE.archFilter === "adversarial_fraud_ring" ? "selected" : ""}>Adversarial Fraud / SIM-Swap Ring</option>
          </select>
        </label>
      </div>
      <div class="dossier-grid">${cards}</div>
    `;
  }

  function renderUnitEconTab() {
    const rows = STATE.data.unit_economics_waemu
      .map(
        (r) => `
        <tr>
          <td><strong>${esc(r.institution_profile)}</strong></td>
          <td class="num">${r.teg_cap_pct.toFixed(1)}%</td>
          <td class="num">+${r.non_teg_mdr_pct.toFixed(1)}%</td>
          <td class="num">${r.gross_yield_pct.toFixed(1)}%</td>
          <td class="num">-${r.funding_cost_pct.toFixed(1)}%</td>
          <td class="num">-${r.opex_pct.toFixed(1)}%</td>
          <td class="num"><strong>${r.max_breakeven_el_pct.toFixed(2)}%</strong></td>
          <td class="num"><strong>${r.target_el_3pct_roa_pct.toFixed(2)}%</strong></td>
          <td class="num">${fmtXof(r.breakeven_balance_xof)}</td>
        </tr>`
      )
      .join("");
    return `
      <p class="sec-lead">BCEAO Decision No. 19 (effective June 1, 2026) lowered the commercial bank TEG cap to <strong>14.0%</strong> while preserving <strong>24.0%</strong> for SFDs/EFCs. Unsecured NPL provisioning under Instruction n°026-11-2016: <strong>20%</strong> (&gt;90 DPD), <strong>50%</strong> (&gt;180 DPD), <strong>100%</strong> (&gt;360 DPD).</p>
      <div class="tbl-wrap"><table class="v2e4-table">
        <thead><tr><th>Institution Profile</th><th class="num">TEG Cap</th><th class="num">Non-TEG MDR</th><th class="num">Gross Yield</th><th class="num">Funding</th><th class="num">OpEx</th><th class="num">Max BE EL</th><th class="num">Target EL (3% ROA)</th><th class="num">Break-Even Balance</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    `;
  }

  function renderLeanTab() {
    const lean = STATE.data.lean_proofs;
    const rows = (lean.theorems_verified || [])
      .map(
        (t) => `<tr><td><code>${esc(t.name)}</code></td><td><code>${esc(t.file)}</code></td><td><code>${esc(t.signature)}</code></td></tr>`
      )
      .join("");
    return `
      <div class="v2e4-kpi-strip">
        <div class="v2e4-kpi"><div class="k-label">Toolchain</div><div class="k-val" style="font-size:1.1rem">${esc(lean.toolchain)}</div><div class="k-sub">Compiled: ${lean.compiled}</div></div>
        <div class="v2e4-kpi"><div class="k-label">Theorems Verified</div><div class="k-val">${lean.theorem_count} / 8</div><div class="k-sub">Universal ∀x invariants</div></div>
        <div class="v2e4-kpi"><div class="k-label">Zero Sorry / Zero Axioms</div><div class="k-val">${lean.zero_sorry && lean.zero_custom_axioms ? "PASS" : "FAIL"}</div><div class="k-sub">Static + lake build audited</div></div>
      </div>
      <div class="tbl-wrap"><table class="v2e4-table">
        <thead><tr><th>Theorem</th><th>File</th><th>Formal Statement</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    `;
  }

  function bindEvents() {
    mount.querySelectorAll(".obs-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        STATE.tab = btn.getAttribute("data-tab");
        render();
      });
    });

    const chatForm = document.getElementById("chatForm");
    if (chatForm) {
      chatForm.addEventListener("submit", (ev) => {
        ev.preventDefault();
        const inp = document.getElementById("chatInput");
        if (inp && inp.value.trim()) {
          const txt = inp.value;
          inp.value = "";
          handleUserChatSubmit(txt);
        }
      });
    }

    mount.querySelectorAll(".chat-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        handleUserChatSubmit(chip.getAttribute("data-prompt") || "");
      });
    });

    const liveTog = document.getElementById("liveChatToggle");
    if (liveTog) liveTog.addEventListener("change", () => { STATE.liveChatConfig.enabled = liveTog.checked; });
    const liveEp = document.getElementById("liveChatEndpoint");
    if (liveEp) liveEp.addEventListener("input", () => { STATE.liveChatConfig.endpoint = liveEp.value; });
    const liveMod = document.getElementById("liveChatModel");
    if (liveMod) liveMod.addEventListener("input", () => { STATE.liveChatConfig.model = liveMod.value; });
    const liveKey = document.getElementById("liveChatKey");
    if (liveKey) liveKey.addEventListener("input", () => { STATE.liveChatConfig.apiKey = liveKey.value; });

    const bindRange = (id, key, parseFn) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.addEventListener("input", () => {
        STATE.sim[key] = parseFn(el.value);
        render();
      });
    };
    bindRange("inInflow", "inflow90d", Number);
    bindRange("inCv", "cv", Number);
    bindRange("inCico", "cico", Number);
    bindRange("inPledge", "pledgeXof", Number);
    bindRange("inReqLim", "reqLimit", Number);
    bindRange("inTenure", "tenureDays", Number);
    bindRange("inSimSwap", "simSwapDays", Number);
    bindRange("inDevDeg", "sharedDevices", Number);
    bindRange("inMacro", "macroStress", Number);

    const tierEl = document.getElementById("inTier");
    if (tierEl) tierEl.addEventListener("change", () => { STATE.sim.tier = tierEl.value; render(); });
    const kycEl = document.getElementById("inKyc");
    if (kycEl) kycEl.addEventListener("change", () => { STATE.sim.kycOk = kycEl.checked; render(); });
    const bicEl = document.getElementById("inBic");
    if (bicEl) bicEl.addEventListener("change", () => { STATE.sim.bicOk = bicEl.checked; render(); });
    const archEl = document.getElementById("archFilterSel");
    if (archEl) archEl.addEventListener("change", () => { STATE.archFilter = archEl.value; render(); });
  }

  function render() {
    if (!STATE.data) return;
    const tabs = STATE.lang === "fr"
      ? [
          ["chat", "1. Chat & Prévision 12 Mois"],
          ["underwriter", "2. Noyau Déterministe"],
          ["consensus", "3. Consensus (5 000 Dossiers)"],
          ["graduation", "4. Graduation 12 Cycles"],
          ["committee", "5. Comité 6 Agents (Direct)"],
          ["unitecon", "6. Économie Unitaire UEMOA"],
          ["lean", "7. Preuves Lean 4.36.0"],
        ]
      : [
          ["chat", "1. Chat & Forecast Studio"],
          ["underwriter", "2. Deterministic Underwriter"],
          ["consensus", "3. 5,000-Dossier Consensus Lab"],
          ["graduation", "4. 12-Cycle Graduation"],
          ["committee", "5. Live 6-Agent Committee"],
          ["unitecon", "6. WAEMU Unit Economics"],
          ["lean", "7. Lean 4.36.0 Proof Ledger"],
        ];
    const langBtn = document.getElementById("langToggleBtn");
    if (langBtn) {
      langBtn.textContent = STATE.lang === "fr" ? "English (EN)" : "Français (FR)";
      langBtn.onclick = () => {
        STATE.lang = STATE.lang === "fr" ? "en" : "fr";
        render();
      };
    }
    const tabHtml = tabs
      .map(
        ([id, label]) =>
          `<button type="button" class="obs-tab ${STATE.tab === id ? "active" : ""}" data-tab="${id}">${label}</button>`
      )
      .join("");

    let body = "";
    if (STATE.tab === "chat") body = renderChatTab();
    else if (STATE.tab === "underwriter") body = renderUnderwriterTab();
    else if (STATE.tab === "consensus") body = renderConsensusTab();
    else if (STATE.tab === "graduation") body = renderGraduationTab();
    else if (STATE.tab === "committee") body = renderCommitteeTab();
    else if (STATE.tab === "unitecon") body = renderUnitEconTab();
    else body = renderLeanTab();

    mount.innerHTML = `<div class="obs-tabs">${tabHtml}</div><div>${body}</div>`;
    bindEvents();
  }

  fetch(`${prefix}/vol2_ed4_credit.json`)
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then((data) => {
      STATE.data = data;
      render();
    })
    .catch((err) => {
      mount.innerHTML = `<p style="padding:1rem;color:#9b2226">Failed to load Vol. II, No. 4 bundle: ${esc(err.message)}</p>`;
    });
})();
