from pathlib import Path


class AstraTaskIntelligence:

    def analyze(self, objective, context=None):
        objective = objective.strip()
        text = objective.lower()
        context = context or {}

        task_type = self._classify(text)

        project_path = context.get("project_path")
        needs_clarification = False
        question = None

        if task_type in ("code_audit", "code_change") and not project_path:
            needs_clarification = True
            question = "Project ka folder path kya hai?"

        steps = self._build_steps(task_type)

        return {
            "goal": objective,
            "task_type": task_type,
            "needs_clarification": needs_clarification,
            "question": question,
            "steps": steps,
            "required_permissions": self._permissions(task_type),
            "project_path": str(project_path) if project_path else None
        }

    def _classify(self, text):

        if any(x in text for x in [
            "audit code", "code audit", "security audit",
            "find bugs", "bug find", "vulnerability"
        ]):
            return "code_audit"

        if any(x in text for x in [
            "edit file", "change code", "modify code",
            "fix code", "update file"
        ]):
            return "code_change"

        if any(x in text for x in [
            "research", "search", "investigate",
            "find information"
        ]):
            return "research"

        if any(x in text for x in [
            "create file", "make file", "write file"
        ]):
            return "file_operation"

        return "general"

    def _build_steps(self, task_type):

        plans = {
            "code_audit": [
                "Identify the project and its structure.",
                "Inspect source files without modifying them.",
                "Check for potential bugs and security weaknesses.",
                "Record findings with file and line references.",
                "Prepare a report and recommended fixes."
            ],
            "code_change": [
                "Identify the target project and files.",
                "Understand the requested changes.",
                "Prepare a safe modification plan.",
                "Apply approved changes.",
                "Verify the result."
            ],
            "research": [
                "Understand the research objective.",
                "Identify reliable information sources.",
                "Collect relevant information.",
                "Cross-check important facts.",
                "Prepare a concise report."
            ],
            "file_operation": [
                "Identify the target file and location.",
                "Understand the requested operation.",
                "Check whether the operation is authorized.",
                "Perform the approved operation.",
                "Verify the result."
            ],
            "general": [
                "Understand the objective.",
                "Identify available information.",
                "Determine the required steps.",
                "Complete the task.",
                "Verify the result."
            ]
        }

        return plans[task_type]

    def _permissions(self, task_type):

        if task_type == "code_audit":
            return ["Read access to the user's authorized project"]

        if task_type == "code_change":
            return ["Read access", "Explicit approval before modifications"]

        if task_type == "file_operation":
            return ["Access to the specified file", "Approval for changes"]

        if task_type == "research":
            return ["Permission to access selected information sources"]

        return ["Approval before consequential external actions"]

    def format_plan(self, result):

        lines = [
            "ASTRA TASK ANALYSIS",
            f"Goal: {result['goal']}",
            f"Type: {result['task_type']}",
            "",
            "Execution Plan:"
        ]

        for i, step in enumerate(result["steps"], 1):
            lines.append(f"{i}. {step}")

        if result["needs_clarification"]:
            lines.extend(["", "Required Information:", result["question"]])

        return "\n".join(lines)
