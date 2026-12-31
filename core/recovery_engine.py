from datetime import datetime

class AstraRecoveryEngine:
    def __init__(self, max_retries=3):
        self.max_retries = max(1, min(int(max_retries), 3))

    def analyze_error(self, error):
        message = str(error).lower()
        if "timeout" in message or "timed out" in message:
            kind, action = "timeout", "Retry once after checking the operation state."
        elif "permission" in message or "denied" in message:
            kind, action = "permission", "Stop and request the required authorization."
        elif "not found" in message or "no such file" in message:
            kind, action = "missing_resource", "Check the path or resource name; do not create replacements blindly."
        elif "syntax" in message or "traceback" in message or "typeerror" in message:
            kind, action = "code_error", "Inspect the reported file and line, then prepare a reviewed patch."
        elif "network" in message or "connection" in message:
            kind, action = "network", "Check connectivity and retry only if the operation is safe and idempotent."
        else:
            kind, action = "unknown", "Stop automatic recovery and inspect the error manually."
        return {
            "status": "recovery_recommended",
            "error_type": kind,
            "recommended_action": action,
            "max_retries": self.max_retries,
            "automatic_retry": False,
            "created_at": datetime.now().isoformat()
        }
