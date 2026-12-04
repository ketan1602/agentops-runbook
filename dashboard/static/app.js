(function () {
  "use strict";

  const page = document.currentScript.dataset.page;
  const NOT_RUN = "No live run yet";
  const MODE_FIELDS = [
    ["runs", "Runs"],
    ["correct_share", "Correct share"],
    ["silent_misses", "Silent misses"],
    ["excluded_sector_approvals", "Excluded-sector approvals"],
    ["harness_success_rate", "Harness success"],
    ["p99_latency_ms", "p99 latency (ms)"],
    ["standard_detection_minutes", "Standard monitoring: detected after (min)"],
    ["agentops_detection_minutes", "AgentOps SLOs: detected after (min)"],
    ["agentops_slos_breached", "SLOs breached"],
  ];

  function text(el, value) {
    el.textContent = value;
  }

  function detection(minutes) {
    return minutes === null || minutes === undefined ? "not detected in horizon" : `${minutes} min`;
  }

  function cell(value, key) {
    if (key.endsWith("_minutes")) return detection(value);
    if (Array.isArray(value)) return value.length ? value.join(", ") : "none";
    return value === null || value === undefined ? NOT_RUN : String(value);
  }

  function renderMode(name, summary) {
    const card = document.createElement("div");
    card.className = "panel mt-16";
    const title = document.createElement("div");
    title.className = "card-title";
    text(title, name);
    card.appendChild(title);
    if (summary === null) {
      const none = document.createElement("div");
      none.className = "text-muted";
      text(none, NOT_RUN);
      card.appendChild(none);
      return card;
    }
    MODE_FIELDS.forEach(([key, label]) => {
      const row = document.createElement("div");
      row.className = "metric-row";
      const k = document.createElement("span");
      k.className = "metric-label";
      text(k, label);
      const v = document.createElement("span");
      v.className = "metric-value";
      text(v, cell(summary[key], key));
      row.append(k, v);
      card.appendChild(row);
    });
    return card;
  }

  async function load() {
    const status = document.getElementById("status");
    let data;
    try {
      const res = await fetch("/api/metrics/data");
      data = await res.json();
    } catch (err) {
      text(status, "Could not load results");
      return;
    }
    const live = data.status === "live";
    text(status, live ? "Live run results" : NOT_RUN);
    if (page !== "metrics") return;
    const modes = document.getElementById("modes");
    if (!live) return;
    Object.entries(data.modes).forEach(([name, summary]) => modes.appendChild(renderMode(name, summary)));
  }

  load();
})();
