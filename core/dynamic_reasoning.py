class AstraDynamicReasoning:

    def select_approach(self, task_type, complexity):
        level = complexity.get("level", "simple")

        approaches = {
            "research": [
                "investigative_analysis",
                "evidence_cross_check",
                "source_evaluation"
            ],
            "code_audit": [
                "static_analysis",
                "risk_analysis",
                "verification"
            ],
            "code_change": [
                "impact_analysis",
                "implementation_analysis",
                "regression_check"
            ],
            "file_operation": [
                "path_validation",
                "permission_check",
                "result_verification"
            ],
            "general": [
                "analytical_reasoning",
                "alternative_comparison",
                "result_check"
            ]
        }

        selected = approaches.get(
            task_type, approaches["general"]
        )

        if level == "simple":
            selected = selected[:1]

        return {
            "primary": selected[0],
            "approaches": selected,
            "mode": "multi_approach" if len(selected) > 1 else "focused"
        }

    def decompose(self, objective, task_data, complexity):
        steps = task_data.get("steps", [])

        if not isinstance(steps, list):
            steps = []

        steps = [
            str(step).strip()
            for step in steps
            if str(step).strip()
        ]

        if not steps:
            steps = [
                "Analyze the objective",
                "Identify required information",
                "Perform the main task",
                "Verify the result"
            ]

        return {
            "objective": objective,
            "required": complexity.get(
                "requires_decomposition", False
            ),
            "step_count": len(steps),
            "steps": steps
        }

    def analyze(self, objective, task_data, understood, complexity):
        task_type = task_data.get("task_type", "general")

        approach = self.select_approach(task_type, complexity)
        decomposition = self.decompose(
            objective, task_data, complexity
        )

        clarification = bool(
            understood.get("needs_clarification", False)
        )

        return {
            "status": "needs_clarification" if clarification else "ready",
            "task_type": task_type,
            "approach": approach,
            "decomposition": decomposition,
            "reasoning_tracks": [
                {
                    "name": name,
                    "status": "proposed"
                }
                for name in approach["approaches"]
            ],
            "limitations": [
                "Reasoning tracks are proposed independently; "
                "they are not parallel execution."
            ]
        }
