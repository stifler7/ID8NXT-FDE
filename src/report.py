"""Generate JSON and human-readable Markdown outputs for all processed messages."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from .triage import TriageDecision

_PRIORITY_ORDER = [
    ("P0_ESCALATE", "P0 — Urgent Human Escalations (NEVER Auto-Reply)"),
    ("P1_HUMAN_ACTION", "P1 — Needs Human Action / Live System / PII Handling"),
    ("P2_DRAFT_READY", "P2 — Grounded Drafts Ready for 1-Click Approval"),
    ("P3_NON_SUPPORT", "P3 — Non-Support Filtered / Routed Out"),
]


def write_outputs(
    decisions: list[TriageDecision],
    out_dir: Path,
    elapsed_ms: float,
    exported_at: str,
) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "triage_results.json"
    md_path = out_dir / "triage_report.md"

    priority_counts = Counter(d.priority for d in decisions)
    auto_candidates = sum(1 for d in decisions if d.auto_send_candidate_after_shadow)
    pii_messages = [d.id for d in decisions if d.pii_detected]

    payload: dict[str, Any] = {
        "summary": {
            "total_messages": len(decisions),
            "exported_at": exported_at,
            "runtime_ms": round(elapsed_ms, 2),
            "auto_send_allowed_week1": 0,
            "auto_send_candidates_after_shadow": auto_candidates,
            "pii_redacted_message_ids": pii_messages,
            "counts_by_priority": {k: priority_counts.get(k, 0) for k, _ in _PRIORITY_ORDER},
        },
        "results": [d.to_dict() for d in decisions],
    }

    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(
        _render_markdown(decisions, payload["summary"]),
        encoding="utf-8",
    )
    return json_path, md_path


def _render_markdown(decisions: list[TriageDecision], summary: dict[str, Any]) -> str:
    lines: list[str] = [
        "# Kelvin Home Appliances — Inbox Triage & Draft Report",
        "",
        f"- **Messages processed:** {summary['total_messages']}",
        f"- **Ticket export timestamp:** `{summary['exported_at']}`",
        f"- **Runtime:** {summary['runtime_ms']} ms (deterministic, $0 API cost)",
        f"- **Auto-send enabled in Week 1:** {summary['auto_send_allowed_week1']} (draft-only shadow mode)",
        f"- **Future auto-send candidates (post-shadow, verified future visits):** {summary['auto_send_candidates_after_shadow']} / {summary['total_messages']}",
        f"- **PII redacted before processing:** {', '.join(summary['pii_redacted_message_ids']) or 'none'}",
        "",
        "## Queue Breakdown",
        "",
        "| Priority | Count | Share |",
        "|---|---:|---:|",
    ]

    total = max(summary["total_messages"], 1)
    for key, label in _PRIORITY_ORDER:
        cnt = summary["counts_by_priority"][key]
        pct = round(100.0 * cnt / total, 1)
        lines.append(f"| `{key}` — {label.split(' — ', 1)[1]} | {cnt} | {pct}% |")

    lines.append("")

    for key, heading in _PRIORITY_ORDER:
        group = [d for d in decisions if d.priority == key]
        lines.append(f"## {heading} ({len(group)})")
        lines.append("")
        for d in group:
            ticket_info = d.ticket_id or d.order_id or "none"
            flags = ", ".join(d.risk_flags) if d.risk_flags else "none"
            lines.append(f"### `{d.id}` ({d.received[11:16]}) — {d.subject}")
            lines.append(
                f"- **Route:** `{d.route}` | **Ref:** `{ticket_info}` (`{d.lookup_state}`) | "
                f"**Lang:** `{d.language}` | **Flags:** `{flags}`"
            )
            lines.append(f"- **Reason:** {d.reason}")
            lines.append(f"- **Redacted message:** {d.redacted_body}")
            if d.internal_note:
                lines.append(f"- **Ops action:** {d.internal_note}")
            if d.draft_reply:
                lines.append("- **Proposed draft (human approval required):**")
                lines.append("```text")
                lines.append(d.draft_reply)
                lines.append("```")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"
