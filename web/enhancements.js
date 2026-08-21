(() => {
  "use strict";

  let latest = null;
  let speaking = false;
  const status = document.querySelector("#action-status");

  function setPreference(name, enabled) {
    document.body.classList.toggle(name, enabled);
    localStorage.setItem(`aegis:${name}`, String(enabled));
    const button = document.querySelector(`#${name === "large-text" ? "text" : name === "high-contrast" ? "contrast" : "simple"}-toggle`);
    if (button) button.setAttribute("aria-pressed", String(enabled));
  }

  ["simple-view", "large-text", "high-contrast"].forEach((name) => {
    setPreference(name, localStorage.getItem(`aegis:${name}`) === "true");
  });

  document.querySelector("#simple-toggle")?.addEventListener("click", (event) => {
    setPreference("simple-view", event.currentTarget.getAttribute("aria-pressed") !== "true");
  });
  document.querySelector("#text-toggle")?.addEventListener("click", (event) => {
    setPreference("large-text", event.currentTarget.getAttribute("aria-pressed") !== "true");
  });
  document.querySelector("#contrast-toggle")?.addEventListener("click", (event) => {
    setPreference("high-contrast", event.currentTarget.getAttribute("aria-pressed") !== "true");
  });

  document.addEventListener("aegis:assessment", (event) => {
    latest = event.detail;
    if (status) status.textContent = "Assessment ready.";
  });

  function readableSummary() {
    if (!latest) return "No assessment is ready yet.";
    const level = latest.score.risk_level;
    const steps = latest.safety_steps.map((step, index) => `Step ${index + 1}: ${step}`).join(" ");
    return `Aegis assessment ${latest.assessment_id}. ${level} risk. ${latest.narrative.summary} ${latest.escalation_reason} ${steps}`;
  }

  document.querySelector("#read-button")?.addEventListener("click", (event) => {
    if (!("speechSynthesis" in window)) {
      if (status) status.textContent = "Read-aloud is not supported by this browser.";
      return;
    }
    if (speaking) {
      speechSynthesis.cancel();
      speaking = false;
      event.currentTarget.textContent = "Read this aloud";
      if (status) status.textContent = "Reading stopped.";
      return;
    }
    const utterance = new SpeechSynthesisUtterance(readableSummary());
    utterance.rate = 0.9;
    utterance.onend = () => {
      speaking = false;
      event.currentTarget.textContent = "Read this aloud";
    };
    speechSynthesis.speak(utterance);
    speaking = true;
    event.currentTarget.textContent = "Stop reading";
    if (status) status.textContent = "Reading assessment aloud.";
  });

  document.querySelector("#copy-button")?.addEventListener("click", async () => {
    if (!latest) {
      if (status) status.textContent = "Run an assessment first.";
      return;
    }
    try {
      await navigator.clipboard.writeText(readableSummary());
      if (status) status.textContent = "A privacy-minimized summary was copied.";
    } catch {
      if (status) status.textContent = "Copy was blocked; use Print action plan instead.";
    }
  });

  document.querySelector("#print-button")?.addEventListener("click", () => window.print());
  document.querySelector("#dialog-print")?.addEventListener("click", () => window.print());

  const dialog = document.querySelector("#help-dialog");
  document.querySelector("#help-now-button")?.addEventListener("click", () => dialog?.showModal());
  dialog?.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => navigator.serviceWorker.register("service-worker.js").catch(() => {}));
  }
})();
