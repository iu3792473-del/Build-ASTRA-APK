"""Markdown report generator."""
from pathlib import Path
from datetime import datetime

class ReportGenerator:
    def write(self, output_dir, objective, hypotheses, poc_results, verification):
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = out / f"advanced_research_{stamp}.md"
        lines = [
            "# ASTRA Advanced Game Security Research Report", "",
            f"- Generated: {datetime.now().isoformat(timespec='seconds')}",
            f"- Objective: {objective}",
            "- Scope: offline analysis / local synthetic simulation", "",
            "## Executive summary", "",
            f"- Hypotheses generated: {len(hypotheses)}",
            f"- Local PoC scenarios executed: {len(poc_results)}",
            f"- Local simulation verification: {verification.get('status', 'NOT_RUN')}", "",
            "## Hypotheses (unverified unless explicitly stated)", ""
        ]
        for h in hypotheses:
            lines += [f"### {h['title']}", h["rationale"],
                      f"- Evidence needed: {h['evidence_needed']}",
                      f"- Safe test: {h['safe_local_test']}",
                      f"- Confidence: {h['confidence']}", ""]
        lines += ["## Local PoC results", ""]
        for result in poc_results:
            lines += [f"### {result['scenario']}",
                      f"- Candidate: {result['finding_candidate']}"]
            for check in result["checks"]:
                lines.append(f"- {check['check']}: {'PASS' if check['passed'] else 'FAIL'} "
                             f"(expected={check['expected']}; actual={check['actual']})")
            lines.append("")
        lines += ["## Verification", "",
                  f"- Status: {verification.get('status')}",
                  f"- Repeat consistent: {verification.get('independent_repeat_consistent')}",
                  f"- Limitation: {verification.get('limitations')}", "",
                  "## Remediation guidance", "",
                  "- Enforce authoritative server-side validation for sensitive state.",
                  "- Apply atomic transaction handling and idempotency controls.",
                  "- Re-check authorization on every sensitive operation.",
                  "- Validate state transitions on the server, not only in the client.",
                  "- Log security-relevant events and alert on inconsistent state.", "",
                  "## Important limitation", "",
                  "A local simulation finding is not evidence of a vulnerability in a live game. "
                  "Validate only in an explicitly authorized staging environment."
        ]
        path.write_text("\\n".join(lines), encoding="utf-8")
        return str(path)
