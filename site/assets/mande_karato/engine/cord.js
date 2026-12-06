// Knotted Memory-Cord (Opt-in Learner Layer) & IndexedDB Hidden Learner Model

const DB_NAME = "mande_karato_ed8_learner_v1";
const STORE = "morphemes";

export class MemoryCord {
  constructor(rootEl, lessonGraph, audioBus) {
    this.lessonGraph = lessonGraph;
    this.audioBus = audioBus;
    this.unlocked = false;
    this.collectedIds = new Set();

    this.btn = rootEl.querySelector(".mk-cord-btn");
    this.drawer = rootEl.querySelector(".mk-cord-drawer");
    this.listEl = rootEl.querySelector(".mk-cord-list");
    this.slowChk = rootEl.querySelector(".mk-slow-chk");

    this.btn.addEventListener("click", () => {
      if (!this.unlocked) return;
      this.drawer.classList.toggle("open");
      this.render();
    });
    rootEl.querySelector(".mk-cord-close").addEventListener("click", () => {
      this.drawer.classList.remove("open");
    });
    this.slowChk.addEventListener("change", () => {
      this.audioBus.slowMode = this.slowChk.checked;
    });
  }

  recordExposure(nodeId) {
    this.collectedIds.add(nodeId);
    this._persistLocal(nodeId);
    if (this.drawer.classList.contains("open")) this.render();
  }

  unlockAfterFirstBlon() {
    if (this.unlocked) return;
    this.unlocked = true;
    this.btn.disabled = false;
    this.btn.classList.add("unlocked");
    this.btn.textContent = "Knotted Cord · Open";
    this.audioBus.playCueChime(523.25);
  }

  render() {
    const nodes = this.lessonGraph.nodes.filter((n) => this.collectedIds.has(n.id));
    this.listEl.innerHTML = "";
    if (!nodes.length) {
      this.listEl.innerHTML = "<p style='opacity:.7;font-size:.84rem'>No clauses knotted yet.</p>";
      return;
    }
    for (const node of nodes) {
      const card = document.createElement("div");
      card.className = "mk-cord-item";
      const line = node.bamanankan || node.promptBamanankan || "";
      const tokensHtml = (node.tokens || [])
        .map((t) => `<span class="mk-morph-pill">${t.form} <em>(${t.morphs.join(" + ")} · ${t.gloss.join(", ")})</em></span>`)
        .join(" ");
      const mdf = node.mdfRef ? `<div class="mk-mdf-ref">bam.dict: <code>\\lx ${node.mdfRef.lx}</code> — ${node.mdfRef.gf}</div>` : "";
      card.innerHTML = `
        <div class="mk-cord-head"><strong>${node.speaker}</strong><button class="mk-btn-sm mk-replay">Play</button></div>
        <div class="mk-cord-bam">${line}</div>
        <div>${tokensHtml}</div>
        ${mdf}
      `;
      card.querySelector(".mk-replay").addEventListener("click", () => {
        this.audioBus.playVoiceStem(node.audio, 392);
      });
      this.listEl.appendChild(card);
    }
  }

  _persistLocal(nodeId) {
    if (!window.indexedDB) return;
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => {
      if (!req.result.objectStoreNames.contains(STORE)) {
        req.result.createObjectStore(STORE, { keyPath: "id" });
      }
    };
    req.onsuccess = () => {
      const db = req.result;
      const tx = db.transaction(STORE, "readwrite");
      tx.objectStore(STORE).put({ id: nodeId, seenAt: Date.now() });
    };
  }
}
