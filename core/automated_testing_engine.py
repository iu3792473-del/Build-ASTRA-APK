from datetime import datetime
from pathlib import Path
import json
import uuid


class AstraAutomatedTestingEngine:

    def __init__(self):
        self.test_dir = Path.home() / "ASTRA" / "test_results"
        self.test_dir.mkdir(parents=True, exist_ok=True)

    def create_test(self, name, expected, actual=None):

        if not isinstance(name, str) or not name.strip():
            return {"status": "error", "message": "Test name required."}

        test_id = uuid.uuid4().hex[:12]

        record = {
            "id": test_id,
            "name": name.strip(),
            "expected": expected,
            "actual": actual,
            "status": "pending",
            "created_at": datetime.now().isoformat()
        }

        self._save(record)

        return {
            "status": "created",
            "test_id": test_id,
            "name": record["name"]
        }

    def run_test(self, test_id, actual):

        record = self.load(test_id)

        if not record:
            return {"status": "error", "message": "Test not found."}

        if record["status"] != "pending":
            return {"status": "error", "message": "Test already executed."}

        record["actual"] = actual

        record["status"] = (
            "passed"
            if record["expected"] == actual
            else "failed"
        )

        record["completed_at"] = datetime.now().isoformat()
        self._save(record)

        return {
            "status": record["status"],
            "test_id": test_id,
            "expected": record["expected"],
            "actual": actual
        }

    def load(self, test_id):

        path = self.test_dir / f"{test_id}.json"

        if not path.is_file():
            return None

        try:
            with path.open("r", encoding="utf-8") as file:
                return json.load(file)
        except (OSError, json.JSONDecodeError):
            return None

    def _save(self, record):

        path = self.test_dir / f"{record['id']}.json"
        temporary = path.with_suffix(".tmp")

        with temporary.open("w", encoding="utf-8") as file:
            json.dump(record, file, indent=2, ensure_ascii=False)

        temporary.replace(path)

    def report(self):

        records = []

        for path in self.test_dir.glob("*.json"):
            record = self.load(path.stem)

            if record:
                records.append(record)

        return {
            "total": len(records),
            "passed": sum(r["status"] == "passed" for r in records),
            "failed": sum(r["status"] == "failed" for r in records),
            "pending": sum(r["status"] == "pending" for r in records),
            "tests": records
        }
