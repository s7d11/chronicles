// Knotted Memory-Cord (Opt-in Learner Layer) & IndexedDB Hidden Learner Model
// Unlocks strictly after clearing the first bùlon gate (Decision #4).

const DB_NAME = "mande_karato_learner_v1";
const STORE = "morphemes";

export class MemoryCord {
  constructor(lessonGraph, audioBus) {
    this.lessonGraph = lessonGraph;
    this.audioBus = audioBus;
    this.unlocked = false;
    this.collectedIds = new Set();
    this.btn = document.getElementById("cordBtn");
    this.drawer = document.getElementById("cordDrawer");
    this.listEl = document.getElementById("cordList");
    this.slowChk = document.getElementById("slowLoopChk");

    this.btn.addEventListener("click", () => {
      if (!this.unlocked) return;
      this.drawer.classList.toggle("open");
      this.render();
    });
    document.getElementById("cordClose").addEventListener("click", () => {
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
      this.listEl.innerHTML = "<p style='opacity:.7'>No clauses knotted yet.</p>";
      return;
    }
    for (const node of nodes) {
      const card = document.createElement("div");
      card.className = "cord-item";
      const line = node.bamanankan || node.promptBamanankan || "";
      const tokensHtml = (node.tokens || [])
        .map((t) => `<span class="morph-pill">${t.form} <em>(${t.morphs.join(" + ")} · ${t.gloss.join(", ")})</em></span>`)
        .join(" ");
      const mdf = node.mdfRef ? `<div class="mdf-ref">bam.dict: <code>\\lx ${node.mdfRef.lx}</code> — ${node.mdfRef.gf}</div>` : "";
      card.innerHTML = `
        <div class="cord-head"><strong>${node.speaker}</strong><button class="replay-btn">Play</button></div>
        <div class="cord-bam">${line}</div>
        <div class="cord-morphs">${tokensHtml}</div>
        ${mdf}
      `;
      card.querySelector(".replay-btn").addEventListener("click", () => {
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
