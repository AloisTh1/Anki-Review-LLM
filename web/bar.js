// The bar sits next to #qa, not inside it, so redrawing the question keeps what you typed.
window.ARL = (() => {
  const LABELS = { correct: "Correct", partial: "Partly right", wrong: "Wrong" };
  let bar;
  const el = (cls) => bar.querySelector(".arl-" + cls);

  function build() {
    bar = document.createElement("div");
    bar.id = "arl";
    bar.innerHTML = `
      <textarea class="arl-box" rows="2" aria-label="Your answer"></textarea>
      <div class="arl-buttons">
        <button class="arl-toggle"></button>
        <button class="arl-reword"></button>
        <button class="arl-reject">Bad wording</button>
      </div>
      <div class="arl-status" role="status"></div>`;
    document.getElementById("qa").after(bar);
    for (const name of ["toggle", "reword", "reject"]) {
      el(name).onclick = (e) => {
        e.currentTarget.blur(); // or the next Space would press the button instead of showing the answer
        pycmd("arl:" + name);
      };
    }
    el("box").onkeydown = (e) => {
      e.stopPropagation();
      if (e.key === "Escape") el("box").blur();
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        el("box").blur();
        pycmd("ans");
      }
    };
  }

  const status = (text, verdict = "") => {
    el("status").textContent = text;
    el("status").dataset.verdict = verdict;
  };
  const hint = (key) => (key ? ` (${key})` : "");

  return {
    hide() {
      if (bar) bar.hidden = true;
    },
    question(canReword, canAnswer, keys) {
      if (!bar) build();
      bar.hidden = !canReword && !canAnswer;
      el("buttons").hidden = !canReword;
      el("toggle").title = "Switch wording" + hint(keys.toggle);
      el("reword").title = "Ask for another wording" + hint(keys.reword);
      el("box").hidden = !canAnswer;
      el("box").readOnly = false;
      el("box").value = "";
      el("box").placeholder = "Your answer, in your own words" + hint(keys.answer);
      status("");
    },
    update(hasWording, reworded, waiting, text) {
      el("toggle").hidden = !hasWording;
      el("toggle").textContent = reworded ? "Show original" : "Show reworded";
      el("reject").hidden = !reworded;
      el("reword").disabled = waiting;
      el("reword").textContent = waiting ? "Rewording…" : "Reword";
      status(text);
    },
    focus() {
      if (!el("box").hidden) el("box").focus();
    },
    // Called when the answer appears; returns what was typed.
    answer() {
      const typed = el("box").hidden ? "" : el("box").value.trim();
      el("buttons").hidden = true;
      el("box").readOnly = true;
      el("box").hidden = !typed;
      status(typed ? "Checking your answer…" : "");
      return typed;
    },
    feedback(verdict, reason) {
      status([LABELS[verdict], reason].filter(Boolean).join(": "), verdict);
    },
  };
})();
