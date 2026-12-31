
from datetime import datetime
from pathlib import Path
import json


class AstraResearchEngine:

    def __init__(self):
        self.research_dir = Path.home() / "ASTRA" / "research"
        self.research_dir.mkdir(parents=True, exist_ok=True)

    def create_research(self, objective):
        objective = objective.strip()

        if not objective:
            return {
                "status": "error",
                "message": "Research objective is required."
            }

        research_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

        record = {
            "id": research_id,
            "objective": objective,
            "status": "created",
            "created_at": datetime.now().isoformat(),
            "questions": [],
            "hypotheses": [],
            "findings": [],
            "sources": [],
            "activity_log": []
        }

        self._save(record)
        return record

    def load(self, research_id):
        if not isinstance(research_id, str):
            return None

        if not research_id or Path(research_id).name != research_id:
            return None

        path = self.research_dir / f"{research_id}.json"

        if not path.is_file():
            return None

        try:
            with path.open("r", encoding="utf-8") as file:
                record = json.load(file)

            for key in (
                "questions", "hypotheses", "findings",
                "sources", "activity_log"
            ):
                if not isinstance(record.get(key, []), list):
                    record[key] = []

            return record

        except (OSError, json.JSONDecodeError):
            return None

    def _save(self, record):
        path = self.research_dir / f"{record['id']}.json"
        temporary = path.with_suffix(".tmp")

        with temporary.open("w", encoding="utf-8") as file:
            json.dump(record, file, indent=2, ensure_ascii=False)

        temporary.replace(path)

    def _log(self, record, action, details=""):
        record.setdefault("activity_log", []).append({
            "action": action,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })

    def add_question(self, research_id, question):
        record = self.load(research_id)

        if not record or not isinstance(question, str) or not question.strip():
            return False

        record["questions"].append({
            "question": question.strip(),
            "status": "open",
            "created_at": datetime.now().isoformat()
        })

        self._log(record, "question_added", question)
        self._save(record)
        return True

    def add_hypothesis(self, research_id, hypothesis):
        record = self.load(research_id)

        if not record or not isinstance(hypothesis, str) or not hypothesis.strip():
            return False

        record["hypotheses"].append({
            "hypothesis": hypothesis.strip(),
            "status": "untested",
            "evidence_ids": [],
            "created_at": datetime.now().isoformat()
        })

        self._log(record, "hypothesis_added", hypothesis)
        self._save(record)
        return True

    def add_source(self, research_id, source, description="",
                   source_type="unspecified", reliability="unassessed"):

        record = self.load(research_id)

        if not record or not isinstance(source, str) or not source.strip():
            return False

        item = {
            "id": len(record["sources"]) + 1,
            "source": source.strip(),
            "description": str(description),
            "source_type": str(source_type),
            "reliability": str(reliability),
            "assessment_status": "unassessed",
            "recorded_at": datetime.now().isoformat()
        }

        record["sources"].append(item)
        self._log(record, "source_added", source)
        self._save(record)
        return True

    def add_finding(self, research_id, finding, evidence=None,
                    status="unverified"):

        if status not in ("unverified", "confirmed", "rejected"):
            return False

        # A finding cannot be manually marked confirmed without review.
        if status == "confirmed":
            return False

        record = self.load(research_id)

        if not record or not isinstance(finding, str) or not finding.strip():
            return False

        if not isinstance(evidence, list):
            evidence = [str(evidence)] if evidence else []

        record["findings"].append({
            "id": len(record["findings"]) + 1,
            "finding": finding.strip(),
            "evidence": evidence,
            "status": status,
            "verification": {
                "reviewed": False,
                "reason": "Awaiting evidence review."
            },
            "recorded_at": datetime.now().isoformat()
        })

        self._log(record, "finding_added", finding)
        self._save(record)
        return True

    def add_evidence(self, research_id, finding_id,
                     source_id, details):

        record = self.load(research_id)

        if not record:
            return False

        finding = next(
            (x for x in record["findings"] if x.get("id") == finding_id),
            None
        )

        source = next(
            (x for x in record["sources"] if x.get("id") == source_id),
            None
        )

        if not finding or not source or not isinstance(details, str) or not details.strip():
            return False

        finding.setdefault("evidence", []).append({
            "source_id": source_id,
            "details": details.strip(),
            "recorded_at": datetime.now().isoformat()
        })

        self._log(record, "evidence_added", f"Finding {finding_id}")
        self._save(record)
        return True

    def evaluate_finding(self, research_id, finding_id):
        record = self.load(research_id)

        if not record:
            return {"status": "error", "reason": "Research not found"}

        finding = next(
            (x for x in record["findings"] if x.get("id") == finding_id),
            None
        )

        if not finding:
            return {"status": "error", "reason": "Finding not found"}

        evidence = finding.get("evidence", [])
        valid_sources = []

        for item in evidence:
            if not isinstance(item, dict):
                continue

            source_id = item.get("source_id")
            source = next(
                (s for s in record["sources"] if s.get("id") == source_id),
                None
            )

            if source and item.get("details", "").strip():
                valid_sources.append(source)

        if not valid_sources:
            finding["verification"] = {
                "reviewed": True,
                "reason": "No linked source evidence available."
            }
            finding["status"] = "unverified"
            self._save(record)

            return {
                "status": "unverified",
                "reason": "No linked source evidence available."
            }

        finding["verification"] = {
            "reviewed": True,
            "reason": "Evidence links exist; independent truth assessment is still required.",
            "linked_sources": len(valid_sources)
        }

        finding["status"] = "unverified"
        self._save(record)

        return {
            "status": "pending_independent_review",
            "linked_sources": len(valid_sources),
            "verified": False
        }

    def evaluate_hypothesis(self, research_id, hypothesis_id):
        record = self.load(research_id)

        if not record:
            return {"status": "error", "reason": "Research not found"}

        if not 1 <= hypothesis_id <= len(record["hypotheses"]):
            return {"status": "error", "reason": "Hypothesis not found"}

        hypothesis = record["hypotheses"][hypothesis_id - 1]

        linked = [
            item for item in record["findings"]
            if item.get("status") == "confirmed"
        ]

        hypothesis["status"] = (
            "evidence_available_for_review" if linked else "untested"
        )

        self._save(record)

        return {
            "hypothesis": hypothesis["hypothesis"],
            "status": hypothesis["status"],
            "confirmed_findings": len(linked)
        }

    def progress(self, research_id):
        record = self.load(research_id)

        if not record:
            return {"status": "error", "reason": "Research not found"}

        findings = record["findings"]

        return {
            "research_id": research_id,
            "questions": len(record["questions"]),
            "hypotheses": len(record["hypotheses"]),
            "sources": len(record["sources"]),
            "findings": len(findings),
            "confirmed": sum(x.get("status") == "confirmed" for x in findings),
            "unverified": sum(x.get("status") == "unverified" for x in findings),
            "rejected": sum(x.get("status") == "rejected" for x in findings)
        }

    def report(self, research_id):
        record = self.load(research_id)

        if not record:
            return "Research record not found."

        progress = self.progress(research_id)
        lines = [
            "ASTRA RESEARCH INTELLIGENCE REPORT",
            f"ID: {record['id']}",
            f"Objective: {record['objective']}",
            f"Status: {record['status']}",
            "",
            "RESEARCH PROGRESS",
            f"Questions: {progress['questions']}",
            f"Hypotheses: {progress['hypotheses']}",
            f"Sources: {progress['sources']}",
            f"Findings: {progress['findings']}",
            f"Confirmed: {progress['confirmed']}",
            f"Unverified: {progress['unverified']}",
            f"Rejected: {progress['rejected']}",
            "",
            "QUESTIONS"
        ]

        lines.extend(
            f"- {x}" for x in record.get("questions", [])
        )

        lines.extend(["", "HYPOTHESES"])
        lines.extend(
            f"[{x.get('status', 'untested').upper()}] {x.get('hypothesis', '')}"
            for x in record.get("hypotheses", [])
        )

        lines.extend(["", "FINDINGS"])
        sources = {
            x.get("id"): x for x in record.get("sources", [])
        }

        for finding in record.get("findings", []):
            lines.append(
                f"[{finding.get('status', 'unverified').upper()}] "
                f"{finding.get('finding', '')}"
            )
            evidence_items = finding.get("evidence", [])

            if not evidence_items:
                lines.append("  Evidence: Not provided.")
                continue

            for item in evidence_items:
                if isinstance(item, dict):
                    source_id = item.get("source_id")
                    source = sources.get(source_id, {})
                    lines.append(
                        f"  Evidence: {item.get('details', str(item))}"
                    )
                    if source:
                        lines.append(
                            f"  Source: {source.get('source', 'Unknown')} "
                            f"({source.get('description', '')})"
                        )
                else:
                    lines.append(f"  Evidence: {item}")

        lines.extend(["", "SOURCES"])
        for source in record.get("sources", []):
            lines.append(
                f"[{source.get('reliability', 'unassessed')}] "
                f"{source.get('source', 'Unknown')}: "
                f"{source.get('description', '')}"
            )

        lines.extend([
            "",
            "LIMITATIONS",
            "- Stored evidence is not independently verified automatically.",
            "- Missing evidence must not be treated as confirmed fact.",
            "- Hypotheses remain separate from confirmed findings.",
            "",
            "CONCLUSION: Independent evidence review required."
        ])

        return "\\n".join(lines)
