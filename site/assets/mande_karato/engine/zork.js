// Zork + Sebeni Bamanankan Interactive Command Console & Quick-Verb Chips

export class ZorkConsole {
  constructor(rootEl, onCommand) {
    this.logEl = rootEl.querySelector(".mk-zork-log");
    this.chipsEl = rootEl.querySelector(".mk-chips");
    this.form = rootEl.querySelector(".mk-zork-form");
    this.input = rootEl.querySelector(".mk-zork-input");
    this.onCommand = onCommand;

    this.form.addEventListener("submit", (e) => {
      e.preventDefault();
      const raw = this.input.value.trim();
      if (!raw) return;
      this.input.value = "";
      this.log(`> ${raw}`, "cmd");
      this.onCommand(raw);
    });
  }

  log(text, cls = "") {
    const div = document.createElement("div");
    div.className = "mk-zork-entry" + (cls ? " " + cls : "");
    div.textContent = text;
    this.logEl.appendChild(div);
    this.logEl.scrollTop = this.logEl.scrollHeight;
  }

  setChips(chips) {
    this.chipsEl.innerHTML = "";
    for (const ch of chips) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "mk-chip" + (ch.sebeni ? " sebeni" : "");
      btn.textContent = ch.label;
      btn.addEventListener("click", () => {
        this.log(`> ${ch.cmd}`, "cmd");
        this.onCommand(ch.cmd);
      });
      this.chipsEl.appendChild(btn);
    }
  }
}
