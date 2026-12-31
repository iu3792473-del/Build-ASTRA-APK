from datetime import datetime


class AstraSelfCorrectionEngine:

    def __init__(self, max_retries=3):
        self.max_retries = max_retries
        self.history = []

    def analyze_error(self, error, context=None):

        message = str(error).strip()
        context = context or {}

        if not message:
            return {
                "status": "error",
                "reason": "Empty error message."
            }

        text = message.lower()

        if "timeout" in text:
            category = "timeout"
            cause = "Operation exceeded its allowed time."
            action = "Review timeout settings and reduce task complexity."

        elif "permission" in text or "access denied" in text:
            category = "permission"
            cause = "Required permission is unavailable."
            action = "Review permissions and request authorized access."

        elif "not found" in text or "no such file" in text:
            category = "missing_resource"
            cause = "A required file or resource was not found."
            action = "Check the resource path and availability."

        elif "syntaxerror" in text or "indentationerror" in text:
            category = "code_error"
            cause = "The code contains a syntax or indentation problem."
            action = "Inspect the reported line and correct the code."

        elif "connection" in text or "network" in text:
            category = "network"
            cause = "A network operation may have failed."
            action = "Check connectivity and retry only if appropriate."

        else:
            category = "unknown"
            cause = "The error needs further investigation."
            action = "Collect diagnostic information before changing anything."

        result = {
            "status": "analyzed",
            "category": category,
            "error": message,
            "possible_cause": cause,
            "recommended_action": action,
            "context": context,
            "analyzed_at": datetime.now().isoformat()
        }

        self.history.append(result)
        return result

    def create_recovery_plan(self, analysis):

        if not isinstance(analysis, dict):
            return {
                "status": "error",
                "message": "Invalid error analysis."
            }

        if analysis.get("status") != "analyzed":
            return {
                "status": "error",
                "message": "Error must be analyzed first."
            }

        return {
            "status": "pending_approval",
            "category": analysis["category"],
            "steps": [
                "Preserve the original error and logs.",
                "Inspect the suspected cause.",
                analysis["recommended_action"],
                "Run a controlled verification test.",
                "Record the result."
            ],
            "automatic_execution": False,
            "created_at": datetime.now().isoformat()
        }

    def can_retry(self, retry_count, previous_status):

        if not isinstance(retry_count, int) or retry_count < 0:
            return False

        if retry_count >= self.max_retries:
            return False

        return previous_status in ("failed", "inconclusive")

    def report(self):

        return {
            "total_errors_analyzed": len(self.history),
            "recent_errors": self.history[-10:]
        }
