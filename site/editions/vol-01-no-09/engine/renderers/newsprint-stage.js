/**
 * Light Newsprint DOM Stage Renderer (Delivery layer).
 * Renders Bambara-first narrative prose, toggleable bilingual glosses, Sebeni morpheme
 * pills, choices, morphotactic gates, and proverbial duels without leaking DOM logic
 * into core runtime modules.
 */

function el(tag, className, textContent) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (textContent !== undefined && textContent !== null) node.textContent = String(textContent);
  return node;
}

export class NewsprintStageRenderer {
  /**
   * @param {{ showGlosses?: boolean, audio?: { playStem?: Function, playChime?: Function } }} [options]
   */
  constructor(options = {}) {
    this._container = null;
    this._runtime = null;
    this._unsub = null;
    this._showGlosses = options.showGlosses !== false;
    this._audio = options.audio || null;
  }

  setShowGlosses(visible) {
    this._showGlosses = Boolean(visible);
    if (this._runtime) {
      this.render(this._runtime.getSnapshot());
    }
  }

  setAudioAdapter(audio) {
    this._audio = audio || null;
  }

  mount(container, runtime) {
    this.unmount();
    this._container = container;
    this._runtime = runtime;
    this._unsub = runtime.subscribe((event) => {
      if (event && event.snapshot) {
        this.render(event.snapshot);
      }
    });
    this.render(runtime.getSnapshot());
    return this;
  }

  unmount() {
    if (this._unsub) {
      this._unsub();
      this._unsub = null;
    }
    if (this._container) {
      this._container.replaceChildren();
    }
    this._container = null;
    this._runtime = null;
  }

  render(snapshot) {
    if (!this._container || !this._runtime) {
      return;
    }
    const scene = this._runtime.getCurrentScene();
    const world = this._runtime.getWorld();
    if (!scene) {
      return;
    }

    const root = el("article", "m13-stage");

    // Header: district + title + optional speaker & audio button
    const header = el("header", "m13-stage-header");
    if (scene.district) {
      header.appendChild(el("div", "m13-district-kicker", scene.district));
    }
    const titleRow = el("div", "m13-title-row");
    titleRow.appendChild(el("h2", "m13-scene-title", scene.title));
    if (scene.audio && this._audio && typeof this._audio.playStem === "function") {
      const audioBtn = el("button", "m13-btn m13-btn-audio", "▶ Lamɛn");
      audioBtn.type = "button";
      audioBtn.addEventListener("click", () => this._audio.playStem(scene.audio));
      titleRow.appendChild(audioBtn);
    }
    header.appendChild(titleRow);

    if (scene.speakerId) {
      const speaker = world.characters.find((c) => c.id === scene.speakerId);
      if (speaker) {
        header.appendChild(
          el("div", "m13-speaker-line", `${speaker.name}${speaker.role ? ` — ${speaker.role}` : ""}`)
        );
      }
    }
    root.appendChild(header);

    // Feedback banner from last gate/duel interaction
    if (snapshot.lastFeedback && snapshot.lastFeedback.text) {
      const fb = el(
        "div",
        `m13-feedback m13-feedback-${snapshot.lastFeedback.kind === "success" ? "ok" : "err"}`,
        snapshot.lastFeedback.text
      );
      root.appendChild(fb);
    }

    // Prose paragraphs (Bambara-first, optional gloss)
    const body = el("div", "m13-prose");
    for (const para of scene.paragraphs || []) {
      const block = el("div", "m13-para-block");
      const p = el("p", "m13-para-text", para.text);
      if (para.audio && this._audio && typeof this._audio.playStem === "function") {
        const inlinePlay = el("button", "m13-inline-audio", "♪");
        inlinePlay.type = "button";
        inlinePlay.title = "Play Bambara speech stem";
        inlinePlay.addEventListener("click", () => this._audio.playStem(para.audio));
        p.appendChild(document.createTextNode(" "));
        p.appendChild(inlinePlay);
      }
      block.appendChild(p);
      if (this._showGlosses && para.gloss) {
        block.appendChild(el("p", "m13-para-gloss", para.gloss));
      }
      body.appendChild(block);
    }
    root.appendChild(body);

    // Sebeni morpheme pills
    if (Array.isArray(scene.morphemes) && scene.morphemes.length > 0) {
      const morphBox = el("div", "m13-morphemes");
      for (const m of scene.morphemes) {
        const pill = el("span", "m13-morph-pill");
        pill.appendChild(el("strong", "", m.form));
        if (Array.isArray(m.morphs) && m.morphs.length > 0) {
          pill.appendChild(el("span", "m13-morph-parts", ` = ${m.morphs.join(" + ")}`));
        }
        if (this._showGlosses && m.gloss) {
          pill.appendChild(el("em", "m13-morph-gloss", ` (${m.gloss})`));
        }
        morphBox.appendChild(pill);
      }
      root.appendChild(morphBox);
    }

    // Active Morphotactic Gate
    if (scene.gate) {
      root.appendChild(this._renderGate(scene.gate));
    }

    // Active Proverbial Duel
    if (scene.duel) {
      root.appendChild(this._renderDuel(scene.duel, snapshot.duelState));
    }

    // Choices
    const choices = this._runtime.getAvailableChoices();
    if (choices.length > 0) {
      const nav = el("div", "m13-choices");
      for (const choice of choices) {
        const btn = el("button", "m13-choice-btn");
        btn.type = "button";
        btn.appendChild(el("span", "m13-choice-label", choice.label));
        if (this._showGlosses && choice.gloss) {
          btn.appendChild(el("span", "m13-choice-gloss", choice.gloss));
        }
        btn.addEventListener("click", () => {
          this._runtime.choose(choice.id);
        });
        nav.appendChild(btn);
      }
      root.appendChild(nav);
    }

    // Ending banner
    if (scene.ending) {
      const endBox = el("div", "m13-ending-banner");
      endBox.appendChild(el("strong", "", "Dafalen — Journey Complete"));
      const replayBtn = el("button", "m13-btn", "Daminɛ tuguni (Replay)");
      replayBtn.type = "button";
      replayBtn.addEventListener("click", () => this._runtime.start());
      endBox.appendChild(replayBtn);
      root.appendChild(endBox);
    }

    this._container.replaceChildren(root);
  }

  _renderGate(gate) {
    const box = el("section", "m13-gate");
    box.appendChild(el("h3", "m13-gate-title", `${gate.title} (${gate.mechanic})`));
    box.appendChild(el("p", "m13-gate-prompt", gate.prompt));
    if (this._showGlosses && gate.promptGloss) {
      box.appendChild(el("p", "m13-para-gloss", gate.promptGloss));
    }
    const opts = el("div", "m13-gate-options");
    for (const opt of gate.options) {
      const btn = el("button", "m13-choice-btn m13-gate-btn");
      btn.type = "button";
      btn.appendChild(el("span", "m13-choice-label", opt.label));
      if (this._showGlosses && opt.gloss) {
        btn.appendChild(el("span", "m13-choice-gloss", opt.gloss));
      }
      btn.addEventListener("click", () => {
        const nextSnap = this._runtime.submitGate(opt.id);
        if (this._audio && typeof this._audio.playChime === "function") {
          this._audio.playChime(nextSnap.lastFeedback?.kind === "success" ? "ok" : "err");
        }
      });
      opts.appendChild(btn);
    }
    box.appendChild(opts);
    return box;
  }

  _renderDuel(duel, duelState) {
    const box = el("section", "m13-duel");
    const roundIdx = duelState ? duelState.roundIndex : 0;
    const round = duel.rounds[roundIdx] || duel.rounds[0];
    box.appendChild(
      el("h3", "m13-duel-title", `${duel.title} — Beat ${Math.min(roundIdx + 1, duel.rounds.length)}/${duel.rounds.length}`)
    );
    if (duel.intro) {
      box.appendChild(el("p", "m13-duel-intro", duel.intro));
    }
    if (round) {
      const callRow = el("div", "m13-duel-call");
      callRow.appendChild(el("p", "m13-para-text", round.call));
      if (this._showGlosses && round.callGloss) {
        callRow.appendChild(el("p", "m13-para-gloss", round.callGloss));
      }
      if (round.audio && this._audio && typeof this._audio.playStem === "function") {
        const playBtn = el("button", "m13-btn m13-btn-audio", "▶ Lamɛn Ntalen");
        playBtn.type = "button";
        playBtn.addEventListener("click", () => this._audio.playStem(round.audio));
        callRow.appendChild(playBtn);
      }
      box.appendChild(callRow);

      const opts = el("div", "m13-duel-options");
      for (const opt of round.options) {
        const btn = el("button", "m13-choice-btn m13-duel-btn");
        btn.type = "button";
        btn.appendChild(el("span", "m13-choice-label", opt.text));
        if (this._showGlosses && opt.gloss) {
          btn.appendChild(el("span", "m13-choice-gloss", opt.gloss));
        }
        btn.addEventListener("click", () => {
          this._runtime.submitDuelOption(opt.id);
        });
        opts.appendChild(btn);
      }
      box.appendChild(opts);
    }
    return box;
  }
}
