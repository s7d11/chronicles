// 3-Beat Call-and-Answer Proverbial Duel Controller (Grand Marché Showcase)

export class ProverbialDuel {
  constructor(modalEls, audioBus, dusuRig, onBanner) {
    this.els = modalEls;
    this.audioBus = audioBus;
    this.dusuRig = dusuRig;
    this.onBanner = onBanner;
    this.active = false;
    this.completed = false;
    this.roundIdx = 0;
    this.node = null;
  }

  start(duelNode, onVictory) {
    if (this.active || this.completed) return;
    this.active = true;
    this.node = duelNode;
    this.roundIdx = 0;
    this.onVictory = onVictory;
    this._renderRound();
    this.els.modal.classList.add("open");
  }

  _renderRound() {
    const rd = this.node.rounds[this.roundIdx];
    this.els.title.textContent = `Proverbial Duel · Beat ${this.roundIdx + 1} / ${this.node.rounds.length}`;
    this.els.prompt.textContent = rd.call;
    this.els.feedback.textContent = "";
    this.els.choices.innerHTML = "";
    this.audioBus.playVoiceStem(rd.audio, 330 + this.roundIdx * 45);

    for (const opt of rd.options) {
      const btn = document.createElement("button");
      btn.className = "mk-choice-btn";
      btn.textContent = opt.text;
      btn.addEventListener("click", () => {
        if (opt.correct) {
          this.audioBus.playCueChime(523.25 + this.roundIdx * 55);
          if (this.dusuRig) this.dusuRig.root.position.x += 0.65;
          this.els.feedback.textContent = "Clean counter! Dusu steps back in respect.";
          this.roundIdx += 1;
          if (this.roundIdx >= this.node.rounds.length) {
            this.completed = true;
            this.active = false;
            setTimeout(() => {
              this.els.modal.classList.remove("open");
              this.onBanner("Proverbial Duel Won! Dusu steps aside — the Grand Marché path is yours.", 5200);
              if (this.onVictory) this.onVictory();
            }, 850);
          } else {
            setTimeout(() => this._renderRound(), 650);
          }
        } else {
          this.audioBus.playCueChime(210);
          this.els.feedback.textContent = "Dusu catches the slip — steady your breath and answer cleanly.";
        }
      });
      this.els.choices.appendChild(btn);
    }
  }
}
