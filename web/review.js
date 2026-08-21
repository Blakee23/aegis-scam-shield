(() => {
  "use strict";
  const queue = document.querySelector("#queue");
  const status = document.querySelector("#queue-status");
  const errorBox = document.querySelector("#queue-error");
  let assessments = [];

  function node(tag, className, value) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (value !== undefined) element.textContent = value;
    return element;
  }

  async function api(path, options = {}) {
    if (window.AegisStatic?.enabled) return window.AegisStatic.api(path, options);
    const response = await fetch(path.replace(/^\//, ""), {headers: {"Content-Type": "application/json"}, ...options});
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Request failed");
    return payload;
  }

  function render() {
    const openOnly = document.querySelector("#open-only").checked;
    const visible = assessments.filter((item) => !openOnly || (item.escalation_required && !item.review));
    queue.replaceChildren();
    status.textContent = `${visible.length} CASE${visible.length === 1 ? "" : "S"} IN VIEW`;
    if (!visible.length) {
      queue.append(node("div", "queue-empty", "No assessments match this view. The review queue is clear."));
      return;
    }
    visible.forEach((item) => {
      const card = node("article", "queue-card");
      const header = document.createElement("header");
      const title = node("h2", "", `${item.score.risk_level} risk · ${item.score.total_score}/100`);
      const meta = node("span", "queue-meta", `${item.assessment_id} · ${new Date(item.created_at).toLocaleString()}`);
      header.append(title, meta);
      card.append(header, node("p", "queue-summary", item.narrative.summary), node("p", "", item.escalation_reason));

      const details = document.createElement("details");
      const summary = node("summary", "", "View safety plan and evidence");
      const steps = document.createElement("ol");
      item.safety_steps.forEach((step) => steps.append(node("li", "", step)));
      const evidence = node("p", "queue-meta", item.indicators.map((signal) => signal.label).join(" · ") || "No indicators matched");
      details.append(summary, steps, evidence);
      card.append(details);

      if (item.review) {
        card.append(node("p", "review-status", `Closed by ${item.review.reviewer}: ${item.review.decision.replaceAll("_", " ")}`));
      } else if (item.escalation_required) {
        const form = document.createElement("form");
        form.innerHTML = '<input name="reviewer" required minlength="2" placeholder="Reviewer name or role"><select name="decision"><option value="needs_follow_up">Needs follow-up</option><option value="confirmed_scam">Confirmed scam</option><option value="likely_safe">Likely safe</option></select><input name="notes" maxlength="1000" placeholder="Review note"><button type="submit">Record disposition</button>';
        form.addEventListener("submit", async (event) => {
          event.preventDefault();
          const button = form.querySelector("button");
          button.disabled = true;
          try {
            const body = Object.fromEntries(new FormData(form).entries());
            const updated = await api(`/api/assessments/${item.assessment_id}/review`, {method: "POST", body: JSON.stringify(body)});
            assessments = assessments.map((candidate) => candidate.assessment_id === updated.assessment_id ? updated : candidate);
            render();
          } catch (error) {
            errorBox.textContent = error.message;
            button.disabled = false;
          }
        });
        card.append(form);
      }
      queue.append(card);
    });
  }

  async function loadQueue() {
    errorBox.textContent = "";
    status.textContent = "LOADING QUEUE";
    try {
      const payload = await api("/api/assessments?limit=100");
      assessments = payload.assessments;
      render();
    } catch (error) {
      errorBox.textContent = error.message;
      status.textContent = "QUEUE UNAVAILABLE";
    }
  }

  document.querySelector("#open-only").addEventListener("change", render);
  document.querySelector("#refresh-queue").addEventListener("click", loadQueue);
  loadQueue();
})();
