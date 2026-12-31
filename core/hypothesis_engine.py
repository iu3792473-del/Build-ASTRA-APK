from datetime import datetime
from pathlib import Path
import json
import uuid


class AstraHypothesisEngine:

    VALID_STATUSES = {
        "untested",
        "testing",
        "verified",
        "rejected",
        "inconclusive"
    }

    def __init__(self):
        self.data_dir = Path.home() / "ASTRA" / "hypotheses"
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def create(self, research_id, hypothesis, criteria=None):

        if not isinstance(hypothesis, str) or not hypothesis.strip():
            return {
                "status": "error",
                "message": "A valid hypothesis is required."
            }

        record_id = uuid.uuid4().hex[:12]

        record = {
            "id": record_id,
            "research_id": str(research_id),
            "hypothesis": hypothesis.strip(),
            "test_criteria": criteria or [],
            "status": "untested",
            "evidence": [],
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }

        self._save(record)

        return {
            "status": "created",
            "id": record_id,
            "hypothesis": record["hypothesis"]
        }

    def load(self, hypothesis_id):

        path = self.data_dir / f"{hypothesis_id}.json"

        if not path.is_file():
            return None

        try:
            with path.open("r", encoding="utf-8") as file:
                return json.load(file)
        except (OSError, json.JSONDecodeError):
            return None

    def add_criteria(self, hypothesis_id, criterion):

        record = self.load(hypothesis_id)

        if not record or not isinstance(criterion, str):
            return False

        if not criterion.strip():
            return False

        record["test_criteria"].append(criterion.strip())
        self._save(record)
        return True

    def add_evidence(self, hypothesis_id, evidence):

        record = self.load(hypothesis_id)

        if not record or not isinstance(evidence, str):
            return False

        if not evidence.strip():
            return False

        record["evidence"].append({
            "description": evidence.strip(),
            "recorded_at": datetime.now().isoformat()
        })

        self._save(record)
        return True

    def update_status(self, hypothesis_id, status):

        if status not in self.VALID_STATUSES:
            return False

        record = self.load(hypothesis_id)

        if not record:
            return False

        if status == "verified" and not record["evidence"]:
            return False

        record["status"] = status
        self._save(record)
        return True

    def list_hypotheses(self, research_id):

        records = []

        for path in self.data_dir.glob("*.json"):
            record = self.load(path.stem)

            if record and record["research_id"] == str(research_id):
                records.append(record)

        return sorted(
            records,
            key=lambda item: item["created_at"]
        )

    def _save(self, record):

        record["updated_at"] = datetime.now().isoformat()

        path = self.data_dir / f"{record['id']}.json"
        temporary = path.with_suffix(".tmp")

        with temporary.open("w", encoding="utf-8") as file:
            json.dump(record, file, indent=2, ensure_ascii=False)

        temporary.replace(path)
