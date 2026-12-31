from datetime import datetime
from pathlib import Path


class AstraVerificationEngine:

    def verify_finding(self, finding, evidence):
        if not isinstance(finding, str) or not finding.strip():
            return {
                "status": "inconclusive",
                "reason": "Invalid finding."
            }

        if not evidence:
            return {
                "status": "inconclusive",
                "reason": "Evidence is required."
            }

        return {
            "status": "pending",
            "finding": finding,
            "evidence": evidence,
            "reason": "Evidence recorded. Independent verification required.",
            "checked_at": datetime.now().isoformat()
        }

    def evaluate_test(self, expected, actual):
        passed = expected == actual

        return {
            "status": "verified" if passed else "failed",
            "expected": expected,
            "actual": actual,
            "checked_at": datetime.now().isoformat()
        }

    def verify_task_result(self, result):
        if not isinstance(result, dict):
            return {
                "status": "inconclusive",
                "reason": "Invalid result format."
            }

        if result.get("status") not in ("success", "completed"):
            return {
                "status": "failed",
                "reason": "Task did not complete successfully."
            }

        file_path = result.get("file")

        if file_path:
            path = Path(file_path)

            if not path.is_file():
                return {
                    "status": "failed",
                    "reason": "Expected output file does not exist."
                }

            if path.stat().st_size == 0:
                return {
                    "status": "failed",
                    "reason": "Output file is empty."
                }

            return {
                "status": "verified",
                "reason": "Output file independently checked.",
                "file": str(path),
                "checked_at": datetime.now().isoformat()
            }

        if result.get("verified") is True:
            return {
                "status": "verified",
                "reason": "Explicit verification passed."
            }

        return {
            "status": "pending",
            "reason": "Independent verification is missing."
        }
