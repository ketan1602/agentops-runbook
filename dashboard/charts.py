"""Server-side SVG chart generators for the AgentOps dashboard."""
from __future__ import annotations


def detection_gap_chart() -> str:
    """Two-bar SVG: Standard Monitoring (0/5) vs AgentOps SLOs (5/5)."""
    return """<svg viewBox="0 0 400 220" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-width:400px">
  <style>text{font-family:-apple-system,sans-serif;fill:#e2e8f0}</style>
  <text x="200" y="20" text-anchor="middle" font-size="13" font-weight="600">Detection Comparison</text>
  <rect x="60" y="40" width="100" height="130" fill="#2a2d3a" rx="4"/>
  <rect x="60" y="155" width="100" height="15" fill="#ef4444" rx="2"/>
  <text x="110" y="148" text-anchor="middle" font-size="24" font-weight="700" fill="#ef4444">0/5</text>
  <text x="110" y="195" text-anchor="middle" font-size="11" fill="#6b7280">Standard</text>
  <text x="110" y="210" text-anchor="middle" font-size="11" fill="#6b7280">Monitoring</text>
  <rect x="240" y="40" width="100" height="130" fill="#2a2d3a" rx="4"/>
  <rect x="240" y="40" width="100" height="130" fill="#22c55e" rx="4" opacity="0.2"/>
  <rect x="240" y="155" width="100" height="15" fill="#22c55e" rx="2"/>
  <text x="290" y="148" text-anchor="middle" font-size="24" font-weight="700" fill="#22c55e">5/5</text>
  <text x="290" y="195" text-anchor="middle" font-size="11" fill="#6b7280">AgentOps</text>
  <text x="290" y="210" text-anchor="middle" font-size="11" fill="#6b7280">SLOs</text>
</svg>"""


def mttr_chart() -> str:
    """Horizontal bar chart: 5 failure modes with MTTR in minutes."""
    modes = [
        ("retry_loop", 4), ("goal_drift", 6), ("tool_storm", 3),
        ("queue_saturation", 7), ("memory_corruption", 8),
    ]
    max_val = 10
    bars = ""
    for idx, (name, minutes) in enumerate(modes):
        y = 30 + idx * 34
        w = int((minutes / max_val) * 200)
        bars += (
            f'<text x="4" y="{y + 13}" font-size="11" fill="#6b7280">{name.replace("_", " ")}</text>'
            f'<rect x="140" y="{y}" width="{w}" height="20" fill="#6366f1" rx="3"/>'
            f'<text x="{140 + w + 6}" y="{y + 14}" font-size="11" fill="#e2e8f0">{minutes}m</text>'
        )
    return f"""<svg viewBox="0 0 400 210" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-width:400px">
  <style>text{{font-family:-apple-system,sans-serif}}</style>
  <text x="200" y="16" text-anchor="middle" font-size="13" font-weight="600" fill="#e2e8f0">MTTR by Failure Mode</text>
  {bars}
</svg>"""


def fleet_slo_chart() -> str:
    """Three stat callout SVG: intent_fidelity, goal_completion, escalation."""
    stats = [
        ("Intent Fidelity", "97%", "#22c55e"),
        ("Goal Completion", "99%", "#22c55e"),
        ("Escalation Rate", "8%", "#22c55e"),
    ]
    cells = ""
    for idx, (label, value, color) in enumerate(stats):
        x = 10 + idx * 130
        cells += (
            f'<rect x="{x}" y="10" width="120" height="80" fill="#1a1d27" stroke="#2a2d3a" rx="6"/>'
            f'<text x="{x + 60}" y="42" text-anchor="middle" font-size="22" font-weight="700" fill="{color}">{value}</text>'
            f'<text x="{x + 60}" y="72" text-anchor="middle" font-size="10" fill="#6b7280">{label}</text>'
        )
    return f"""<svg viewBox="0 0 400 100" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-width:400px">
  <style>text{{font-family:-apple-system,sans-serif}}</style>
  {cells}
</svg>"""
