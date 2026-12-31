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

        research_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        record = {
            "id": research_id,
            "objective": objective,
            "status": "created",
            "created_at": datetime.now().isoformat(),
            "questions": [],
            "hypotheses": [],
            "findings": [],
            "sources": []
        }

        self._save(record)

        return record

    def add_question(self, research_id, question):

        record = self.load(research_id)

        if not record:
            return False

        record["questions"].append({
            "question": question,
            "status": "open"
        })

        self._save(record)
        return True

    def add_hypothesis(self, research_id, hypothesis):

        record = self.load(research_id)

        if not record:
            return False

        record["hypotheses"].append({
            "hypothesis": hypothesis,
            "status": "untested"
        })

        self._save(record)
        return True

    def add_finding(self, research_id, finding, evidence=None,
                    status="unverified"):

        if status not in ("unverified", "confirmed", "rejected"):
            return False

        record = self.load(research_id)

        if not record:
            return False

        record["findings"].append({
            "finding": finding,
            "evidence": evidence or [],
            "status": status,
            "recorded_at": datetime.now().isoformat()
        })

        self._save(record)
        return True

    def add_source(self, research_id, source, description=""):

        record = self.load(research_id)

        if not record:
            return False

        record["sources"].append({
            "source": source,
            "description": description,
            "recorded_at": datetime.now().isoformat()
        })

        self._save(record)
        return True

    def load(self, research_id):

        path = self.research_dir / f"{research_id}.json"

        if not path.is_file():
            return None

        try:
            with path.open("r", encoding="utf-8") as file:
                return json.load(file)
        except (OSError, json.JSONDecodeError):
            return None

    def _save(self, record):

        path = self.research_dir / f"{record['id']}.json"
        temporary = path.with_suffix(".tmp")

        with temporary.open("w", encoding="utf-8") as file:
            json.dump(record, file, indent=2, ensure_ascii=False)

        temporary.replace(path)

    def report(self, research_id):

        record = self.load(research_id)

        if not record:
            return "Research record not found."

        confirmed = [
            item for item in record["findings"]
            if item["status"] == "confirmed"
        ]

        unverified = [
            item for item in record["findings"]
            if item["status"] == "unverified"
        ]

        rejected = [
            item for item in record["findings"]
            if item["status"] == "rejected"
        ]

        return "\n".join([
            "ASTRA RESEARCH REPORT",
            f"ID: {record['id']}",
            f"Objective: {record['objective']}",
            f"Status: {record['status']}",
            "",
            f"Research Questions: {len(record['questions'])}",
            f"Hypotheses: {len(record['hypotheses'])}",
            f"Sources: {len(record['sources'])}",
            "",
            f"Confirmed Findings: {len(confirmed)}",
            f"Unverified Findings: {len(unverified)}",
            f"Rejected Findings: {len(rejected)}",
            "",
            "FINDINGS:",
            *[
                f"[{item['status'].upper()}] {item['finding']}"
                for item in record["findings"]
            ]
        ])
