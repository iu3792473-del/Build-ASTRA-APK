class AstraToolRegistry:

    def __init__(self):
        self.tools = {}

    def register(self, name, description, handler,
                 requires_approval=True):

        if name in self.tools:
            return False

        self.tools[name] = {
            "name": name,
            "description": description,
            "handler": handler,
            "requires_approval": requires_approval,
            "enabled": True
        }

        return True

    def list_tools(self):

        return [
            {
                "name": tool["name"],
                "description": tool["description"],
                "requires_approval": tool["requires_approval"],
                "enabled": tool["enabled"]
            }
            for tool in self.tools.values()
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
            return {
                "status": "error",
                "message": "Tool not found."
            }

        if not tool["enabled"]:
            return {
                "status": "error",
                "message": "Tool is disabled."
            }

        if tool["requires_approval"] and not approved:
            return {
                "status": "approval_required",
                "message": "User approval required."
            }

        try:
            result = tool["handler"](arguments or {})

            return {
                "status": "success",
                "result": result
            }

        except Exception as error:
            return {
                "status": "error",
                "message": str(error)
            }
