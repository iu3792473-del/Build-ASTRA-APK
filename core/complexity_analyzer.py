class AstraComplexityAnalyzer:

    def analyze(self, objective, task_analysis=None):
        text = objective.lower()
        task_analysis = task_analysis or {}
        steps = task_analysis.get("steps", [])

        indicators = [
            "multiple", "complex", "complete", "entire",
            "automatically", "research", "analyze",
            "compare", "build", "develop", "integrate",
            "test", "verify", "investigate"
        ]

        score = min(
            10,
            len(steps) + sum(1 for word in indicators if word in text)
        )

        if score <= 2:
            level = "simple"
        elif score <= 5:
            level = "moderate"
        else:
            level = "complex"

        return {
            "score": score,
            "level": level,
            "step_count": len(steps),
            "requires_decomposition": level == "complex"
        }
