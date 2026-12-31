class AstraMultiToolPlanner:

    STAGE_TERMS = {
        "audit": ["audit", "scan", "review", "inspect", "security"],
        "research": ["research", "investigate", "study"],
        "testing": ["test", "testing", "validate", "check"],
        "verification": ["verify", "verification", "confirm", "evidence"],
        "report": ["report", "document", "summarize"]
    }

    PRIORITY = {
        "audit": ["code_audit"],
        "research": ["research_create", "research_load"],
        "testing": ["test_create", "test_run"],
        "verification": ["verify_finding", "verify_test", "verify_task"],
        "report": ["research_report", "test_report"]
    }

    def __init__(self, selector):
        self.selector = selector

    def create_plan(self, objective, tools):
        if not isinstance(objective, str) or not objective.strip():
            return {"status": "error", "message": "Objective is required."}

        if not isinstance(tools, list):
            return {"status": "error", "message": "Tools must be a list."}

        text = objective.lower()
        stages = [
            stage for stage, terms in self.STAGE_TERMS.items()
            if any(term in text for term in terms)
        ]

        if not stages:
            stages = ["general"]

        available = {
            item.get("name"): item for item in tools
            if isinstance(item, dict) and item.get("enabled", True)
        }

        selected = []
        unavailable = []

        for stage in stages:
            chosen = None

            for name in self.PRIORITY.get(stage, []):
                if name in available:
                    chosen = available[name]
                    break

            if chosen is None:
                result = self.selector.select(stage, tools)
                if result.get("status") == "selected":
                    chosen = available.get(result.get("selected_tool"))

            if chosen is None:
                unavailable.append(stage)
                continue

            if chosen["name"] not in [x["name"] for x in selected]:
                selected.append(chosen)

        steps = [
            {
                "step": index,
                "tool": item["name"],
                "requires_approval": item.get("requires_approval", True),
                "execution": "not_started",
                "arguments_required": {
                    "research_create": ["objective"],
                    "research_load": ["research_id"],
                    "test_create": ["name", "expected"],
                    "test_run": ["test_id", "actual"],
                    "verify_finding": ["finding", "evidence"],
                    "verify_test": ["expected", "actual"],
                    "verify_task": ["result"],
                    "research_report": ["research_id"]
                }.get(item["name"], [])
            }
            for index, item in enumerate(selected, start=1)
        ]

        return {
            "status": "planned" if steps else "no_tools",
            "objective": objective,
            "stages": stages,
            "steps": steps,
            "unavailable_stages": unavailable,
            "execution_started": False
        }
