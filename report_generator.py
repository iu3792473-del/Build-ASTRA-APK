"""
report_generator.py
=====================
Produces a responsible-disclosure-style report from CONFIRMED hypotheses
only. Anything not CONFIRMED is listed separately as "unverified leads" so
it is never presented to a developer as a found bug.
"""

from __future__ import annotations
from datetime import datetime, timezone
from hypothesis_engine import Hypothesis, HypothesisStatus


def generate_report(target_name: str, hypotheses: list[Hypothesis]) -> str:
    confirmed = [h for h in hypotheses if h.status == HypothesisStatus.CONFIRMED]
    in_progress = [h for h in hypotheses if h.status == HypothesisStatus.VALIDATION_IN_PROGRESS]
    unverified = [h for h in hypotheses if h.status == HypothesisStatus.UNVERIFIED]
    refuted = [h for h in hypotheses if h.status == HypothesisStatus.REFUTED]

    lines = [
        f"# Security Findings Report — {target_name}",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        f"Confirmed issues: {len(confirmed)} | In progress: {len(in_progress)} | "
        f"Unverified leads: {len(unverified)} | Refuted: {len(refuted)}",
        "",
    ]

    if confirmed:
        lines.append("## Confirmed Findings")
        for i, h in enumerate(confirmed, 1):
            lines.extend(_format_finding(i, h))
    else:
        lines.append("## Confirmed Findings\n(none yet — see unverified leads below)\n")

    if in_progress:
        lines.append("## Findings Under Active Verification")
        for i, h in enumerate(in_progress, 1):
            lines.extend(_format_finding(i, h, brief=True))

    if unverified:
        lines.append("## Unverified Leads (NOT confirmed bugs — do not disclose as findings)")
        for i, h in enumerate(unverified, 1):
            lines.append(f"{i}. [{h.category.value}] {h.hypothesis} (component: {h.affected_component}, "
                         f"confidence: {h.confidence:.2f})")
        lines.append("")

    if refuted:
        lines.append(f"## Refuted ({len(refuted)})")
        lines.append("Hypotheses tested and found NOT to reproduce. Kept for audit trail / avoiding re-testing.")
        for h in refuted:
            lines.append(f"- {h.hypothesis}")
        lines.append("")

    return "\n".join(lines)


def _format_finding(i: int, h: Hypothesis, brief: bool = False) -> list[str]:
    out = [
        f"### {i}. {h.hypothesis}",
        f"- **Component:** {h.affected_component}",
        f"- **Category:** {h.category.value}",
        f"- **Expected invariant violated:** {h.expected_invariant}",
    ]
    if not brief:
        out += [
            f"- **Preconditions:** {', '.join(h.preconditions) or 'none recorded'}",
            f"- **Evidence for:** {', '.join(h.evidence_for) or 'none recorded'}",
            f"- **Evidence against:** {', '.join(h.evidence_against) or 'none recorded'}",
            f"- **How it was validated:** {h.validation_method}",
        ]
    out += [f"- **Confidence:** {h.confidence:.2f}", ""]
    return out
