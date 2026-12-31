class AstraReasoningEngine:

    def analyze(self, objective, context=None, task_analysis=None):

        context = context or {}
        task_analysis = task_analysis or {}

        facts = context.get("relevant_facts", [])
        steps = task_analysis.get("steps", [])

        known = []
        unknown = []
        decisions = []

        if facts:
            known.extend(facts)
        else:
            unknown.append("Relevant background information is unavailable.")

        if task_analysis.get("needs_clarification"):
            unknown.append(task_analysis.get("question"))

        if not steps:
            decisions.append("Break the objective into smaller steps.")
        else:
            decisions.append("Follow the proposed task sequence.")

        if unknown:
            status = "needs_clarification"
            recommendation = "Collect missing information before proceeding."
        else:
            status = "ready_to_plan"
            recommendation = "Proceed with the proposed plan after reviewing permissions."

        return {
            "objective": objective,
            "status": status,
            "known_facts": known,
            "unknowns": unknown,
            "decisions": decisions,
            "recommended_action": recommendation,
            "steps": steps
        }

    def format_analysis(self, result):

        lines = [
            "ASTRA REASONING REPORT",
            f"Objective: {result['objective']}",
            f"Status: {result['status']}",
            "",
            "Known Facts:"
        ]

        lines.extend(
            f"- {fact}" for fact in result["known_facts"]
        )

        lines.extend(["", "Unknown Information:"])

        lines.extend(
            f"- {item}" for item in result["unknowns"]
        )

        lines.extend(["", "Decisions:"])

        lines.extend(
            f"- {item}" for item in result["decisions"]
        )

        lines.extend([
            "",
            "Recommended Action:",
            result["recommended_action"]
        ])

        return "\n".join(lines)
