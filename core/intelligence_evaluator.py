class AstraIntelligenceEvaluator:

    def evaluate(self, analysis):
        if not isinstance(analysis, dict):
            return {
                "status": "invalid",
                "issues": ["Analysis must be a dictionary."],
                "complete": False
            }

        issues = []

        understanding = analysis.get("task_understanding", {})
        task_analysis = analysis.get("task_analysis", {})

        task_type = (
            analysis.get("task_type")
            or understanding.get("task_type")
            or task_analysis.get("task_type")
        )

        objective = (
            analysis.get("objective")
            or understanding.get("objective")
            or task_analysis.get("goal")
        )

        if analysis.get("status") == "error":
            issues.append("Core analysis returned an error.")

        if not objective:
            issues.append("Objective is missing.")

        if not task_type:
            issues.append("Task type is missing.")

        if understanding.get("needs_clarification"):
            issues.append("Task needs clarification.")

        return {
            "status": "needs_attention" if issues else "passed",
            "issues": issues,
            "complete": not bool(issues)
        }
