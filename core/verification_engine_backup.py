from datetime import datetime


class AstraVerificationEngine:

    VALID_STATUSES = {
        "pending",
        "verified",
        "failed",
        "inconclusive"
    }

    def verify_finding(self, finding, evidence):
        if not finding or not isinstance(finding, str):
            return {
                "status": "inconclusive",
                "reason": "Invalid finding."
            }

        if not evidence:
            return {
                "status": "inconclusive",
                "reason": "No supporting evidence provided."
            }

        return {
            "status": "pending",
            "finding": finding,
            "evidence": evidence,
            "reason": "Evidence recorded; independent verification is still required.",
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

        if result.get("status") != "success":
            return {
                "status": "failed",
                "reason": "Task did not report successful completion."
            }

        if result.get("verified") is True:
            return {
                "status": "verified",
                "reason": "Task contains an explicit verification result."
            }

        return {
            "status": "pending",
            "reason": "Success was reported, but independent verification is missing."
        }
