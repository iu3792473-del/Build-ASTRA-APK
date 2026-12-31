import re


class AstraMultiToolPlanner:

    def __init__(self, selector):
        self.selector = selector

    def create_plan(self, objective, tools):

        if not isinstance(objective, str) or not objective.strip():
            return {"status": "error", "message": "Objective is required."}

        if not isinstance(tools, list):
            return {"status": "error", "message": "Tools must be a list."}

        keywords = {
            "audit": ["audit", "scan", "review", "inspect", "security"],
            "research": ["research", "investigate", "study"],
            "testing": ["test", "testing", "validate", "check"],
            "verification": ["verify", "verification", "confirm", "evidence"],
            "report": ["report", "document", "summarize"]
        }

        text = objective.lower()
        stages = [
            stage for stage, terms in keywords.items()
            if any(re.search(r"\\b" + re.escape(term) + r"\\b", text)
                   for term in terms)
        ]

        if not stages:
            stages = ["general"]

        selected = []
        unavailable = []

        for stage in stages:
            result = self.selector.select(stage, tools)

            if result.get("status") == "selected":
                name = result.get("selected_tool")
                tool = next(
                    (item for item in tools if item.get("name") == name),
                    None
                )

                if tool and name not in selected:
                    selected.append(tool)
            else:
                unavailable.append(stage)

        steps = [
            {
                "step": index,
                "tool": tool["name"],
                "requires_approval": tool.get("requires_approval", True),
                "execution": "not_started"
            }
            for index, tool in enumerate(selected, start=1)
        ]

        return {
            "status": "planned" if steps else "no_tools",
            "objective": objective,
            "stages": stages,
            "steps": steps,
            "unavailable_stages": unavailable,
            "execution_started": False
        }
