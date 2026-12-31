class AstraMultiToolPlanner:

    def __init__(self, selector):
        self.selector = selector

    def create_plan(self, objective, tools):

        if not isinstance(objective, str) or not objective.strip():
            return {
                "status": "error",
                "message": "Objective is required."
            }

        if not isinstance(tools, list):
            return {
                "status": "error",
                "message": "Tools must be a list."
            }

        keywords = {
            "audit": ["audit", "scan", "review", "inspect"],
            "research": ["research", "investigate", "study"],
            "testing": ["test", "validate", "check"],
            "verification": ["verify", "confirm", "evidence"],
            "report": ["report", "document", "summarize"]
        }

        text = objective.lower()
        stages = []

        for stage, terms in keywords.items():
            if any(term in text for term in terms):
                stages.append(stage)

        if not stages:
            stages = ["general"]

        selected = []
        unavailable = []

        for stage in stages:

            result = self.selector.select(stage, tools)

            if result["status"] == "selected":
                name = result["selected_tool"]

                if name not in selected:
                    selected.append(name)
            else:
                unavailable.append(stage)

        steps = []

        for index, name in enumerate(selected, start=1):
            steps.append({
                "step": index,
                "tool": name,
                "requires_approval": True,
                "execution": "not_started"
            })

        return {
            "status": "planned" if steps else "no_tools",
            "objective": objective,
            "stages": stages,
            "steps": steps,
            "unavailable_stages": unavailable,
            "execution_started": False
        }
