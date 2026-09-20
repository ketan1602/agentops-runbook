// AgentOps Runbook — Dashboard JS
// Shared nav active state, demo handler, metrics/eval data loaders.

// --- Nav: mark active link by current path ---
(function () {
  const path = window.location.pathname;
  document.querySelectorAll('.nav-links a').forEach(a => {
    a.classList.toggle('active', a.getAttribute('href') === path);
  });
})();

// --- Demo page: run simulation and render two panels ---
const demoForm = document.getElementById('demo-form');
if (demoForm) {
  demoForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = document.getElementById('run-btn');
    btn.disabled = true;
    btn.textContent = 'Running...';

    const fd = new FormData(demoForm);
    const resp = await fetch('/api/demo/run', { method: 'POST', body: fd });
    const data = await resp.json();

    document.getElementById('results').style.display = 'block';

    // Standard monitoring panel (always green)
    const sm = data.standard_monitoring;
    document.getElementById('std-cpu').textContent = sm.cpu_pct + '%';
    document.getElementById('std-mem').textContent = sm.memory_pct + '%';
    document.getElementById('std-err').textContent = sm.http_error_rate_pct + '%';
    document.getElementById('std-lat').textContent = sm.p99_latency_ms + 'ms';

    // AgentOps SLO panel
    const slos = data.agentops_slos;
    const sloEl = document.getElementById('slo-status');
    if (slos.slo_ok) {
      sloEl.innerHTML = '<div class="alert alert-success">All SLOs passing</div>';
    } else {
      const rows = slos.violations.map(v =>
        `<div class="alert alert-error" style="margin-bottom:8px">
          <strong>${v.name}</strong>: ${v.actual} (threshold ${v.threshold})<br>
          <span style="font-size:12px">${v.description}</span>
        </div>`
      ).join('');
      sloEl.innerHTML = rows;
    }

    btn.disabled = false;
    btn.textContent = 'Run Simulation';
  });
}

// --- Metrics page: load charts and stats ---
(function () {
  const el = document.getElementById('detection-gap-chart');
  if (!el) return;
  fetch('/api/metrics/data').then(r => r.json()).then(data => {
    document.getElementById('std-missed').textContent = data.standard_monitoring_missed + '/5';
    document.getElementById('slo-detected').textContent = data.agent_slo_detected + '/5';
    document.getElementById('avg-detect').textContent = data.avg_detection_minutes_agent_slo + ' min';
    document.getElementById('detection-gap-chart').innerHTML = data.charts.detection_gap;
    document.getElementById('mttr-chart').innerHTML = data.charts.mttr;
    document.getElementById('fleet-slo-chart').innerHTML = data.charts.fleet_slo;
  });
})();

// --- Eval page: load fleet SLO baseline table ---
(function () {
  const statusEl = document.getElementById('eval-status');
  if (!statusEl) return;
  fetch('/api/eval/data').then(r => r.json()).then(data => {
    statusEl.style.display = 'none';
    document.getElementById('eval-content').style.display = 'block';
    const slos = ['intent_fidelity', 'goal_completion_rate', 'escalation_rate'];
    const tbody = document.getElementById('eval-table-body');
    const isOk = (name, val) => {
      if (name === 'escalation_rate') return val <= data.thresholds[name];
      return val >= data.thresholds[name];
    };
    tbody.innerHTML = slos.map(name => {
      const val = data[name];
      const thr = data.thresholds[name];
      const ok = isOk(name, val);
      const badge = ok
        ? '<span class="badge badge-success">OK</span>'
        : '<span class="badge badge-error">VIOLATION</span>';
      return `<tr>
        <td>${name}</td>
        <td class="${ok ? 'text-success' : 'text-error'}">${(val * 100).toFixed(0)}%</td>
        <td class="text-muted">${(thr * 100).toFixed(0)}%</td>
        <td>${badge}</td>
      </tr>`;
    }).join('');
  });
})();
