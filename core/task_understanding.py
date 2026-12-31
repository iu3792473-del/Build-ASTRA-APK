class AstraTaskUnderstanding:

    def analyze(self, objective, task_intelligence, context=None):
        if not isinstance(objective, str) or not objective.strip():
            return {"status": "error", "message": "Invalid objective."}

        result = task_intelligence.analyze(
            objective.strip(), context or {}
        )

        return {
            "status": "understood",
            "objective": objective.strip(),
            "task_type": result.get("task_type", "general"),
            "needs_clarification": result.get(
                "needs_clarification", False
            ),
            "question": result.get("question"),
            "steps": result.get("steps", []),
            "required_permissions": result.get(
                "required_permissions", []
            ),
            "raw_analysis": result
        }
