class AstraToolRegistry:

    def __init__(self):
        self.tools = {}

    def register(self, name, description, handler,
                 requires_approval=True):

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Valid tool name required.")

        if not callable(handler):
            raise ValueError("Tool handler must be callable.")

        if name in self.tools:
            return False

        self.tools[name] = {
            "name": name,
            "description": str(description),
            "handler": handler,
            "requires_approval": bool(requires_approval),
            "enabled": True
        }
        return True

    def list_tools(self):
        return [
            {
                "name": t["name"],
                "description": t["description"],
                "requires_approval": t["requires_approval"],
                "enabled": t["enabled"]
            }
            for t in self.tools.values()
        ]

    def get_tool(self, name):
        return self.tools.get(name)

    def enable(self, name):
        if name not in self.tools:
            return False
        self.tools[name]["enabled"] = True
        return True

    def disable(self, name):
        if name not in self.tools:
            return False
        self.tools[name]["enabled"] = False
        return True

    def execute(self, name, arguments=None, approved=False):
        tool = self.tools.get(name)

        if not tool:
            return {"status": "error", "message": "Tool not found."}

        if not tool["enabled"]:
            return {"status": "error", "message": "Tool is disabled."}

        if tool["requires_approval"] and not approved:
            return {
                "status": "approval_required",
                "message": "User approval required.",
                "tool": name
            }

        if arguments is None:
            arguments = {}

        if not isinstance(arguments, dict):
            return {
                "status": "error",
                "message": "Tool arguments must be a dictionary."
            }

        try:
            result = tool["handler"](arguments)
            return {"status": "success", "result": result}
        except Exception as error:
            return {
                "status": "error",
                "message": str(error),
                "tool": name
            }

    def execute_plan(self, plan, arguments_by_tool=None,
                     approved_tools=None):

        if not isinstance(plan, dict) or plan.get("status") != "planned":
            return {"status": "error", "message": "Invalid execution plan."}

        steps = plan.get("steps")
        if not isinstance(steps, list) or not steps:
            return {"status": "error", "message": "Plan has no steps."}

        if len(steps) > 10:
            return {"status": "error", "message": "Plan exceeds step limit."}

        arguments_by_tool = arguments_by_tool or {}
        approved_tools = set(approved_tools or [])
        results = []

        for step in steps:
            name = step.get("tool")

            if not isinstance(name, str):
                return {"status": "error", "results": results,
                        "message": "Invalid tool step."}

            result = self.execute(
                name,
                arguments_by_tool.get(name, {}),
                approved=(name in approved_tools)
            )

            results.append({"tool": name, "result": result})

            if result["status"] != "success":
                return {
                    "status": "stopped",
                    "results": results,
                    "stopped_at": name,
                    "reason": result["status"]
                }

        return {"status": "completed", "results": results}
