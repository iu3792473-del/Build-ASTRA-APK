class AstraReasoningController:

    STRATEGIES = {
        "code_audit": "analytical",
        "code_change": "sequential",
        "research": "investigative",
        "file_operation": "procedural",
        "general": "adaptive"
    }

    def select_strategy(self, task_type, complexity):
        strategy = self.STRATEGIES.get(task_type, "adaptive")

        if complexity.get("level") == "complex":
            strategy = "multi_stage_" + strategy

        return {
            "strategy": strategy,
            "task_type": task_type,
            "complexity": complexity.get("level", "unknown"),
            "reason": "Selected using task type and complexity."
        }
